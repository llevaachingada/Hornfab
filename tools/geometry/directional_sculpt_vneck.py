"""CPU-only E6 vertical neck and shoulder geometries on the frozen E6 point grid."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.interpolate import BPoly, CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hornlab_search.mesh import grid_build
from tools.geometry import directional_sculpt_v3 as preview

SCHEMA = "directional-sculpt-e6-vneck-trial"
CASES = {"V14": (14.0, 36.0), "V21": (21.0, 45.0), "V26": (26.0, 54.0)}
ONSET_DEG = 67.5


def neck_curve(parent, r0, slope, neck, end):
    """Match radius, slope and curvature of the two meridians at the shoulder ends."""
    if not 0 < neck < end < parent.x[-1]:
        raise ValueError("neck and shoulder must fit within the forward core")
    return BPoly.from_derivatives(
        [neck, end],
        [[r0 + slope * neck, slope, 0.0], [parent(end, nu=j) for j in range(3)]],
        extrapolate=False,
    )


def adjust(z, r, shoulder, weight, r0, slope):
    r_new = r.copy()
    neck, end = shoulder.x
    straight = (0 < z) & (z < neck)
    blend = (neck <= z) & (z < end)
    r_new[straight] += weight * (r0 + slope * z[straight] - r[straight])
    r_new[blend] += weight * (shoulder(z[blend]) - r[blend])
    return r_new


def neck_rows(base, azimuths, info, join, r0, angle, neck, end):
    """Keep the archived station coordinates and replace radii only within the support."""
    if len(base) != len(azimuths) or len(base) != len(info):
        raise ValueError("parent grids and dense profiles must have the same meridians")
    inner = base.copy()
    slope = math.tan(math.radians(angle))
    weights = preview.prior.K._S((azimuths - math.radians(ONSET_DEG)) /
                                  math.radians(90 - ONSET_DEG))
    forward, stats = [], []
    for i, (weight, record) in enumerate(zip(weights, info)):
        zf, rf = record["dense_forward"]
        if weight == 0:
            forward.append((zf, rf))
            continue
        parent = CubicSpline(zf, rf, extrapolate=False)
        shoulder = neck_curve(parent, r0, slope, neck, end)
        z = np.linspace(neck, end, 1001)
        dr = (1 - weight) * parent(z, nu=1) + weight * shoulder(z, nu=1)
        if dr.min() <= 0:
            raise ValueError("vertical shoulder reversed radial expansion")
        if weight == 1:
            curvature = shoulder(z, nu=2) / (1 + dr ** 2) ** 1.5
            stats.append({"peak_vertical_deg": float(np.degrees(np.arctan(dr.max()))),
                          "peak_vertical_angle_z_mm": float(z[np.argmax(dr)]),
                          "peak_abs_shoulder_curvature_per_mm": float(np.abs(curvature).max())})
        sub = inner[i, :join + 1]
        radius = np.hypot(sub[:, 0], sub[:, 1])
        r = adjust(sub[:, 2], radius, shoulder, weight, r0, slope)
        changed = r != radius
        sub[changed, :2] *= (r[changed] / radius[changed])[:, None]
        forward.append((zf, adjust(zf, rf, shoulder, weight, r0, slope)))
    return inner, forward, stats[0]


def save_dense(path, psi, forward):
    n = max(len(z) for z, _ in forward)
    coordinates = np.full((2, len(forward), n), np.nan)
    for i, (z, r) in enumerate(forward):
        coordinates[:, i, :len(z)] = [z, r]
    np.savez_compressed(path, z_mm=coordinates[0], r_mm=coordinates[1], psi_rad=psi)


def build_trial(out, cid, bounds, base, cfg, archive_sha):
    geo, old_inner, old_outer, psi, info, join, spec = base
    r0 = float(spec["r0"])
    wall = float(spec["wall_thickness_mm"])
    angle = float(spec["entry"]["angle_deg"])
    out.mkdir()
    params = {"v_neck_end_mm": bounds[0], "shoulder_end_mm": bounds[1],
              "azimuth_onset_deg": ONSET_DEG, "entrance_angle_deg": angle}
    record = dict(id=cid, schema=SCHEMA, status="refused", control="E6_replay", resolved_spec=spec,
                  vneck=params, mesh_epw=6.0, mesh_f_max_hz=8000.0, core_join_station=join,
                  source_cap=grid_build.source_cap_provenance(cfg, angle), source_auto_angle_deg=angle,
                  parent_rows_sha256=archive_sha, tool_sha256=preview.digest(__file__))
    try:
        inner, forward, shoulder = neck_rows(old_inner, psi, info, join, r0, angle, *bounds)
        outer = preview.prior.grid.grid_outer_points(inner, wall, check=False)
        gap = preview.prior.grid.check_self_approach(inner, outer, wall)
        descriptors, arrays = preview.prior.descriptors(inner, outer, psi, r0)
        np.savez_compressed(out / "rows.npz", inner=inner, outer=outer, **arrays)
        save_dense(out / "dense_forward.npz", psi, forward)
        ref, ref_arrays = preview.prior.descriptors(old_inner, old_outer, psi, r0)
        delta = np.linalg.norm(inner - old_inner, axis=-1)
        area_loss = 1.0 - arrays["area"] / ref_arrays["area"]
        record.update(status="built", descriptors=descriptors, shoulder=shoulder,
                      min_self_approach_grid_proxy_mm=float(gap),
                      max_inner_delta_mm=float(delta.max()),
                      max_area_loss_fraction=float(area_loss.max()),
                      max_area_loss_z_mm=float(arrays["z"][area_loss.argmax()]),
                      h_waist_mm=descriptors["min_r_over_r0"] * r0,
                      radii_v_at_0_10_20_30_45_60_mm=np.interp([0, 10, 20, 30, 45, 60], *forward[-1]).tolist(),
                      source_grid_equal=bool(np.array_equal(inner[:, 0], old_inner[:, 0])),
                      h_and_diagonals_equal=bool(np.array_equal(inner[psi <= math.radians(ONSET_DEG)],
                                                            old_inner[psi <= math.radians(ONSET_DEG)])),
                      return_grids_equal=bool(np.array_equal(inner[:, join:], old_inner[:, join:]) and
                                             np.array_equal(outer[:, join:], old_outer[:, join:])),
                      downstream_inner_equal=bool(np.array_equal(inner[old_inner[..., 2] >= bounds[1]],
                                                              old_inner[old_inner[..., 2] >= bounds[1]])),
                      parent_h_waist_mm=ref["min_r_over_r0"] * r0,
                      rows_sha256=preview.digest(out / "rows.npz"),
                      dense_forward_sha256=preview.digest(out / "dense_forward.npz"))
        if not all(record[key] for key in ("source_grid_equal", "h_and_diagonals_equal",
                                           "return_grids_equal", "downstream_inner_equal")):
            raise ValueError("trial changed frozen E6 geometry outside its support")
        meta = dict(geo["meta"], rows_type=SCHEMA, source_auto_angle_deg=angle)
        mesh, _ = preview.prior.mesh_geo({"inner_points": inner, "outer_points": outer,
                                        "meta": meta, "wall_thickness_mm": wall},
                                       cfg, out / "mesh", "verify", 6, 0.5, 8000)
        sha = preview.digest(out / "mesh" / "mesh.msh")
        record.update(status="meshed", n_triangles=mesh.n_triangles, throat_res_scale=0.5,
                      mesh_sha256=sha, mesh_sha16=sha[:16], achieved_res_mm=mesh.res_mm)
    except (RuntimeError, ValueError) as exc:
        record.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (out / "case.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"{cid}: {record['status']} | triangles {record.get('n_triangles')} | "
          f"area loss {record.get('max_area_loss_fraction', 0):.2%} | "
          f"V angle {record.get('shoulder', {}).get('peak_vertical_deg', 0):.2f}° | "
          f"{record.get('error', '')}", flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path, help="v3 bank containing the frozen E6_replay recipe")
    parser.add_argument("reference", type=Path, help="archived E6_replay case directory")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bank = yaml.safe_load(args.bank.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == "E6_replay")
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    geo, inner, outer, psi, info, join, _ = preview.build(case)
    reference = args.reference / "rows.npz"
    with np.load(reference) as saved:
        if not (np.array_equal(inner, saved["inner"]) and np.array_equal(outer, saved["outer"])):
            raise ValueError("E6 parent no longer reproduces the archived station grids")
    args.out.mkdir(parents=True, exist_ok=False)
    base = geo, inner, outer, psi, info, join, case["spec"]
    result = {cid: build_trial(args.out / cid, cid, bounds, base, cfg, preview.digest(reference))
              for cid, bounds in CASES.items()}
    (args.out / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return int(any(c["status"] != "meshed" for c in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
