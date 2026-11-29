"""Build the frozen RX comparison controls and repaired native entries, CPU only."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.geometry import directional_sculpt_v2 as prior
from hornlab_search.design.generators import _directional_sculpt_v3 as native


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(case):
    spec = case["spec"]
    radius = float(spec["r0"])
    if not spec["return"].get("native"):
        native.validate(spec, radius)
        geo, _, psi, info, _, _ = prior.build_geometry(case)
        inner, outer, _ = geo.pop("_quarter")
        return geo, inner, outer, psi, info, spec["n_core"], prior.K.SCHEMA

    rows, psi, info, count = native.build_rows(spec, radius)
    if spec.get("entry") is None:
        raise ValueError("use archived R2/R3 for the unadapted native reference")
    wall = float(spec["wall_thickness_mm"])
    meta = {"family": "grid", "rows_type": native.SCHEMA,
            "source_auto_angle_deg": float(spec["entry"].get("angle_deg", 2)),
            "wall_thickness_mm": wall}
    inner, meta = prior.grid._build_rows_grid(rows, psi, count, meta, resample=False)
    outer = prior.grid.grid_outer_points(inner, wall)
    meta["min_self_approach_mm"] = float(prior.grid.check_self_approach(inner, outer, wall))
    geo = {"inner_points": inner, "outer_points": outer, "meta": meta, "wall_thickness_mm": wall}
    return geo, inner, outer, psi, info, None, native.SCHEMA


def describe(inner, outer, psi, info, radius, join):
    desc, arrays = prior.descriptors(inner, outer, psi, radius)
    forward = [row["dense_forward"] for row in info]
    i = min(range(len(forward)), key=lambda k: forward[k][1].min())
    z, r = forward[i]
    j = int(np.argmin(r))
    desc["dense_waist"] = {"r_over_r0": float(r[j] / radius), "z_mm": float(z[j]),
                           "psi_deg": float(np.degrees(psi[i]))}
    angles = []
    for z, r in forward:
        drdz = np.polynomial.polynomial.polyfit(z[:7], r[:7] - radius, 4)[1]
        angles.append(float(np.degrees(np.arctan(drdz))))
    desc["dense_entry_tangent_deg_range"] = [min(angles), max(angles)]
    if join is not None:
        desc["true_core_join_z_mm_range"] = [float(inner[:, join, 2].min()), float(inner[:, join, 2].max())]
    return desc, arrays, forward


def run_case(args, case, cfg, bank_path):
    case_dir = args.out / case["id"]
    case_dir.mkdir()
    row = {k: case[k] for k in ("id", "purpose", "control", "group") if k in case}
    row.update(resolved_spec=case["spec"], status="refused", bank_sha256=digest(bank_path))
    try:
        geo, inner, outer, psi, info, join, schema = build(case)
        desc, arrays, forward = describe(inner, outer, psi, info, case["spec"]["r0"], join)
        provenance_paths = [Path(__file__), Path(prior.__file__), Path(prior.K.__file__),
                            Path(native.__file__), Path(prior.grid.__file__)]
        from hornlab_mesher import profile_formulas
        from hornlab_search.mesh import grid_build

        provenance_paths += [Path(profile_formulas.__file__), Path(grid_build.__file__)]
        row.update(status="built", schema=schema, core_join_station=join, descriptors=desc,
                   source_auto_angle_deg=geo["meta"]["source_auto_angle_deg"],
                   source_cap=grid_build.source_cap_provenance(cfg, geo["meta"]["source_auto_angle_deg"]),
                   min_self_approach_grid_proxy_mm=geo["meta"]["min_self_approach_mm"],
                   code_sha256={path.name: digest(path) for path in provenance_paths})
        np.savez_compressed(case_dir / "rows.npz", inner=inner, outer=outer, **arrays)
        n = max(len(z) for z, _ in forward)
        padded = np.full((2, len(forward), n), np.nan)
        for i, (z, r) in enumerate(forward):
            padded[:, i, :len(z)] = [z, r]
        np.savez_compressed(case_dir / "dense_forward.npz", z_mm=padded[0], r_mm=padded[1], psi_rad=psi)
        row["rows_sha256"] = digest(case_dir / "rows.npz")
        if not args.no_mesh:
            attempts = []
            row.update(mesh_f_max_hz=args.fmax, mesh_epw=args.epw, throat_res_refused=attempts)
            for scale in dict.fromkeys([args.throat_scale, *[n for n in (0.75, 1.0) if n > args.throat_scale]]):
                try:
                    mesh, _ = prior.mesh_geo(geo, cfg, case_dir / f"attempt_{scale:g}", "verify",
                                             args.epw, scale, args.fmax)
                except Exception as exc:
                    attempts.append({"throat_res_scale": scale, "error": f"{type(exc).__name__}: {exc}"})
                    continue
                mesh_path = case_dir / f"attempt_{scale:g}" / "mesh.msh"
                mesh_out = case_dir / "mesh"
                mesh_out.mkdir()
                shutil.copy2(mesh_path, mesh_out / "mesh.msh")
                sha = digest(mesh_out / "mesh.msh")
                row.update(status="meshed", n_triangles=mesh.n_triangles, mesh_sha16=sha[:16], mesh_sha256=sha,
                           throat_res_scale=scale, achieved_res_mm=mesh.res_mm, mesh_bbox_m=mesh.bbox_m,
                           mesh_sidecar=str(mesh_path.parent.relative_to(case_dir) / "mesh_meta.json"))
                break
            else:
                raise ValueError("all requested mesh attempts refused; see throat_res_refused")
    except Exception as exc:
        row.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (case_dir / "case.json").write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    print(f"{row['id']}: {row['status']}  tri={row.get('n_triangles')}  scale={row.get('throat_res_scale')}"
          f"  {row.get('error', '')}", flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--no-mesh", action="store_true")
    parser.add_argument("--epw", default=6.0, type=float)
    parser.add_argument("--fmax", default=8000.0, type=float)
    parser.add_argument("--throat-scale", default=0.5, type=float)
    args = parser.parse_args()
    bank = yaml.safe_load(args.bank.read_text(encoding="utf-8"))
    cfg = prior.load_config(prior.ROOT / bank["mesh_config"])
    cases = {case["id"]: case for case in bank["cases"]}
    selected = {cid: cases[cid] for cid in args.only or cases}
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = {cid: run_case(args, case, cfg, args.bank) for cid, case in selected.items()}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return int(any(row["status"] == "refused" for row in manifest.values()))


if __name__ == "__main__":
    raise SystemExit(main())
