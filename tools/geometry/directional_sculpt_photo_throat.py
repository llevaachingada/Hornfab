"""E6 photo-driven V channel and short versus extended rounded H pinch, CPU geometry only."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.interpolate import BPoly, CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hornlab_search.design.generators import grid
from hornlab_search.mesh.grid_build import source_cap_provenance
from tools.geometry import directional_sculpt_v3 as preview
from tools.geometry.directional_sculpt_vneck import save_dense

SCHEMA = "directional-sculpt-photo-throat-trial"
CASES = {"V_channel": "none", "V_channel_H_round": "short", "V_channel_H_long": "long"}
V_BREAKS = (4.0, 18.0, 28.0, 36.0)
H_BREAKS = (8.0, 32.0, 68.0)
H_WAIST_MM = 10.5
H_TAIL_END_MM = 168.0
blend = preview.prior.K._S


def endpoint(spline, z):
    return [float(spline(z, nu=i)) for i in range(3)]


def channel(baseline):
    start, entry, shoulder, end = V_BREAKS
    slope = 0.035
    end_radius = float(baseline(shoulder)) + 0.8
    return BPoly.from_derivatives(V_BREAKS, [endpoint(baseline, start),
                                  [end_radius - slope * (shoulder - entry), slope, 0],
                                  [end_radius, slope, 0], endpoint(baseline, end)])


def waist(baseline, mode):
    start, waist_z, end = H_BREAKS
    tail = 2.2 if mode == "long" else 0.0
    tip = endpoint(baseline, end)
    tip[0] -= tail
    return BPoly.from_derivatives(H_BREAKS, [endpoint(baseline, start),
                                  [H_WAIST_MM, 0.0, 0.008], tip])


def difference(z, base, shape):
    result = np.zeros_like(z)
    active = (shape.x[0] < z) & (z < shape.x[-1])
    result[active] = shape(z[active]) - base(z[active])
    return result


def axes_and_modifier(info, mode):
    h0 = CubicSpline(*info[0]["dense_forward"])
    v0 = CubicSpline(*info[-1]["dense_forward"])
    v = channel(v0)
    check_v = np.linspace(V_BREAKS[0], V_BREAKS[-1], 3001)
    if (v(check_v) - v0(check_v)).min() < -1e-8 or v(check_v, nu=1).min() <= 0:
        raise ValueError("the V channel moved inward or reversed the axial flare")
    h = waist(h0, mode) if mode != "none" else None

    def modify(z, r, psi):
        if psi > np.pi / 4:
            weight = blend((psi - np.pi / 4) / (np.pi / 4))
            return weight * difference(z, v0, v)
        if h is None or psi == np.pi / 4:
            return np.zeros_like(z)
        weight = 1.0 - blend(psi / (np.pi / 4))
        delta = difference(z, h0, h)
        if mode == "long":
            tail = (z >= H_BREAKS[-1]) & (z < H_TAIL_END_MM)
            delta[tail] = -2.2 * (1.0 - blend((z[tail] - 105.0) / (H_TAIL_END_MM - 105.0)))
        soften = 0.48 * blend((z - 8.0) / 21.0) * (1.0 - blend((z - 43.0) / 25.0))
        active = soften > 0
        delta[active] -= soften[active] * (r[active] - h0(z[active]))
        return weight * delta

    return h0, v0, h, v, modify


def build_trial(case_dir, cid, mode, parent, cfg, parent_sha):
    geo, baseline, base_outer, psi, info, join, spec = parent
    case_dir.mkdir()
    r0, wall, angle = float(spec["r0"]), float(spec["wall_thickness_mm"]), float(spec["entry"]["angle_deg"])
    rec = dict(id=cid, status="refused", schema=SCHEMA, control="E6_replay", resolved_spec=spec,
               parent_rows_sha256=parent_sha, core_join_station=join, source_auto_angle_deg=angle,
               source_cap=source_cap_provenance(cfg, angle), mesh_f_max_hz=8000.0, mesh_epw=6.0,
               tool_sha256=preview.digest(__file__), photo_throat={"v_channel_breaks_mm": V_BREAKS, "h_mode": mode})
    try:
        h0, v0, h, v, modify = axes_and_modifier(info, mode)
        inner = baseline.copy()
        forward = []
        for i, (row, p) in enumerate(zip(info, psi)):
            z, r = row["dense_forward"]
            new = r + modify(z, r, p)
            if np.min(new) <= 0 or (p >= np.pi / 4 and np.min(np.diff(new)) < -1e-8):
                raise ValueError("the trial creates a nonpositive radius or a reverse V-side flare")
            forward.append((z, new))
            inner_row = inner[i, :join + 1]
            r_grid = np.hypot(inner_row[:, 0], inner_row[:, 1])
            delta = modify(inner_row[:, 2], r_grid, p)
            changed = delta != 0
            inner_row[changed, :2] *= (1.0 + delta[changed] / r_grid[changed])[:, None]
        outer = grid.grid_outer_points(inner, wall, check=False)
        gap = grid.check_self_approach(inner, outer, wall)
        source_equal = np.array_equal(inner[:, 0], baseline[:, 0]) and np.array_equal(outer[:, 0], base_outer[:, 0])
        return_equal = np.array_equal(inner[:, join:], baseline[:, join:]) and np.array_equal(outer[:, join:], base_outer[:, join:])
        if not (source_equal and return_equal and np.array_equal(inner[len(psi)//2], baseline[len(psi)//2])):
            raise ValueError("the trial changed a frozen source, return or 45 degree row")
        desc, arrays = preview.prior.descriptors(inner, outer, psi, r0)
        np.savez_compressed(case_dir / "rows.npz", inner=inner, outer=outer, **arrays)
        save_dense(case_dir / "dense_forward.npz", psi, forward)
        h_z = np.array([60.0, 100.0, 140.0, 168.0])
        check_v = np.linspace(V_BREAKS[0], V_BREAKS[-1], 2001)
        rec.update(status="built", descriptors=desc, source_grid_equal=True, return_grids_equal=True,
                   min_self_approach_grid_proxy_mm=float(gap), rows_sha256=preview.digest(case_dir / "rows.npz"),
                   h_waist_radius_mm=float(forward[0][1].min()),
                   h_radial_change=dict(zip(map(str, h_z), modify(h_z, h0(h_z), 0.0).tolist())),
                   h_waist_curvature_per_mm=float(h(32, nu=2) if h else h0(32, nu=2)),
                   v_max_relief_mm=float((v(check_v) - v0(check_v)).max()))
        mesh, _ = preview.prior.mesh_geo({"inner_points": inner, "outer_points": outer,
                                        "meta": dict(geo["meta"], rows_type=SCHEMA),
                                        "wall_thickness_mm": wall},
                                       cfg, case_dir / "mesh", "verify", 6, 0.5, 8000)
        sha = preview.digest(case_dir / "mesh" / "mesh.msh")
        rec.update(status="meshed", n_triangles=mesh.n_triangles, throat_res_scale=0.5,
                   mesh_sha256=sha, mesh_sha16=sha[:16], achieved_res_mm=mesh.res_mm)
    except (RuntimeError, ValueError) as exc:
        rec.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (case_dir / "case.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print(f"{cid}: {rec['status']} | H waist r {rec.get('h_waist_radius_mm', 0):.3f} mm | "
          f"H change @100 mm {rec.get('h_radial_change', {}).get('100.0', 0):.3f} mm | "
          f"{rec.get('n_triangles', 'no')} triangles | {rec.get('error', '')}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bank", type=Path)
    ap.add_argument("reference", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    bank = yaml.safe_load(args.bank.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == "E6_replay")
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo, inner, outer, psi, info, join, _ = preview.build(case)
    reference = args.reference / "rows.npz"
    with np.load(reference) as saved:
        if not np.array_equal(inner, saved["inner"]) or not np.array_equal(outer, saved["outer"]):
            raise ValueError("E6 station grids disagree with the archived parent")
    args.out.mkdir(parents=True, exist_ok=False)
    parent = geo, inner, outer, psi, info, join, case["spec"]
    manifest = {cid: build_trial(args.out / cid, cid, mode, parent, cfg, preview.digest(reference))
                for cid, mode in CASES.items()}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return int(any(r["status"] != "meshed" for r in manifest.values()))


if __name__ == "__main__":
    raise SystemExit(main())
