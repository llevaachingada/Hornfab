"""Test an outward V recess and an independent reduction of the E6 H pinch."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hornlab_search.design.generators import grid
from hornlab_search.mesh.grid_build import source_cap_provenance
from tools.geometry import directional_sculpt_v3 as preview
from tools.geometry.directional_sculpt_vneck import save_dense

SCHEMA = "directional-sculpt-e6-relief-trial"
CASES = {"V_scoop_1": (1.0, 0.0), "V_scoop_1p6": (1.6, 0.0), "V_scoop_1p6_H_soft": (1.6, 2.0)}


def outward_patches(z, psi, v_depth, h_lift):
    """C2 rounded patches in axial and projected transverse coordinates, in mm."""
    v_transverse = 18.0 * np.cos(psi)
    h_transverse = 18.0 * np.sin(psi)
    v_profile = np.maximum(0.0, 1.0 - ((z - 17.5) / 13.0) ** 2 - (v_transverse / 12.0) ** 2) ** 3
    h_profile = np.maximum(0.0, 1.0 - ((z - 32.0) / 27.0) ** 2 - (h_transverse / 12.0) ** 2) ** 3
    return v_depth * v_profile, h_lift * h_profile


def offset_inner(base, psi, join, depth, lift):
    inner = base.copy()
    region = inner[:, :join + 1]
    radius = np.hypot(region[..., 0], region[..., 1])
    v_delta, h_delta = outward_patches(region[..., 2], psi[:, None], depth, lift)
    change = v_delta + h_delta
    where = change > 0
    region[where, :2] *= (1.0 + change[where] / radius[where])[:, None]
    return inner


def trial(parent, out, cid, bounds, cfg, baseline_hash):
    geo, base_inner, base_outer, psi, info, join, spec = parent
    out.mkdir()
    depth, lift = bounds
    wall, r0 = float(spec["wall_thickness_mm"]), float(spec["r0"])
    angle = float(spec["entry"]["angle_deg"])
    result = dict(id=cid, schema=SCHEMA, status="refused", control="E6_replay",
                  parent_rows_sha256=baseline_hash, resolved_spec=spec, core_join_station=join,
                  source_auto_angle_deg=angle, source_cap=source_cap_provenance(cfg, angle),
                  relief={"v_outward_peak_mm": depth, "h_outward_peak_mm": lift},
                  mesh_f_max_hz=8000.0, mesh_epw=6.0, tool_sha256=preview.digest(__file__))
    try:
        inner = offset_inner(base_inner, psi, join, depth, lift)
        # The relieved V wall moves into the shell. Rebuild only if the independent H lift changes the other wall.
        outer = (grid.grid_outer_points(offset_inner(base_inner, psi, join, 0.0, lift), wall, check=False)
                 if lift else base_outer.copy())
        gap = grid.check_self_approach(inner, outer, wall)
        forward = []
        for azimuth, row in zip(psi, info):
            z, r = row["dense_forward"]
            v, h = outward_patches(z, azimuth, depth, lift)
            if azimuth >= np.pi / 4 and np.any(np.diff((r + v + h)[z <= 30.5]) < 0):
                raise ValueError("vertical side of the recess introduces a local radial reversal")
            forward.append((z, r + v + h))
        desc, arrays = preview.prior.descriptors(inner, outer, psi, r0)
        np.savez_compressed(out / "rows.npz", inner=inner, outer=outer, **arrays)
        save_dense(out / "dense_forward.npz", psi, forward)
        source_equal = bool(np.array_equal(inner[:, 0], base_inner[:, 0]) and
                            np.array_equal(outer[:, 0], base_outer[:, 0]))
        returns_equal = bool(np.array_equal(inner[:, join:], base_inner[:, join:]) and
                             np.array_equal(outer[:, join:], base_outer[:, join:]))
        if not source_equal or not returns_equal:
            raise ValueError("relief changed the source ring or mouth return")
        result.update(status="built", descriptors=desc, source_grid_equal=source_equal,
                      return_grids_equal=returns_equal, min_self_approach_grid_proxy_mm=float(gap),
                      h_waist_radius_mm=float(forward[0][1].min()), rows_sha256=preview.digest(out / "rows.npz"))
        mesh, _ = preview.prior.mesh_geo({"inner_points": inner, "outer_points": outer,
                                        "meta": dict(geo["meta"], rows_type=SCHEMA),
                                        "wall_thickness_mm": wall},
                                       cfg, out / "mesh", "verify", 6, 0.5, 8000)
        sha = preview.digest(out / "mesh" / "mesh.msh")
        result.update(status="meshed", mesh_sha256=sha, mesh_sha16=sha[:16], throat_res_scale=0.5,
                      n_triangles=mesh.n_triangles, achieved_res_mm=mesh.res_mm)
    except (RuntimeError, ValueError) as exc:
        result.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (out / "case.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{cid}: {result['status']} | H waist radius {result.get('h_waist_radius_mm', 0):.3f} mm | "
          f"triangles {result.get('n_triangles')} | {result.get('error', '')}", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument("reference", type=Path, help="archived E6_replay case directory")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bank = yaml.safe_load(args.bank.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == "E6_replay")
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo, inner, outer, psi, info, join, _ = preview.build(case)
    reference = args.reference / "rows.npz"
    with np.load(reference) as saved:
        if not np.array_equal(inner, saved["inner"]) or not np.array_equal(outer, saved["outer"]):
            raise ValueError("E6 parent no longer reproduces the archived station grids")
    args.out.mkdir(parents=True, exist_ok=False)
    parent = geo, inner, outer, psi, info, join, case["spec"]
    manifest = {cid: trial(parent, args.out / cid, cid, values, cfg, preview.digest(reference))
                for cid, values in CASES.items()}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return int(any(c["status"] != "meshed" for c in manifest.values()))


if __name__ == "__main__":
    raise SystemExit(main())
