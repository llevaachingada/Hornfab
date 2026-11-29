"""Directional-sculpt v2: emitted-mesh fidelity vs the analytic point grid, and native-BLD CAD parity (CPU).

(i) model -> (ii) emitted point grid (rows.npz) -> (iii) built mesh: for every meshed case the mesh is sliced on the
H (y = 0.25 mm), 45 deg (offset 0.05 mm) and V (x = 0.25 mm) meridian planes and each analytic grid station on that
meridian (forward wall AND return) is measured to the nearest mesh-section segment. The section is taken 0.25 mm off
the mirror plane, so the analytic row is compared at the same offset by evaluating rho on the row itself; residual
< ~0.05 mm comes from that offset. (iv) solver convergence is NOT measured here.

R2 parity: the kernel's native-BLD rows vs the sectioned ST260-BLD CAD (runs/throat_sculpt_2026-11-25/reference/
bld_stl/angular_radii.npz, git-ignored, local only) for z 0..50 mm in both orientations.

    .venv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_fidelity.py runs/directional_sculpt_v2_2026-11-28 --out docs/evidence/directional_sculpt_v2_2026-11-28/fidelity.json
"""
import argparse
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "gc", ROOT / "docs/evidence/cd_backbone_geometry_check_2026-11-28/geometry_check.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)
CAD = ROOT / "runs/throat_sculpt_2026-11-25/reference/bld_stl/angular_radii.npz"


def throat_mesh_stats(bank: Path, cid: str, xyz, wall, d) -> dict:
    """Element size on the INNER wall around the waist and through z < 4 d, elements across the waist chord, and
    elements per wavelength there at 8 / 12 / 16 kHz (c = 343 m/s). Inner-wall triangles = centroid within 1.5 mm
    of the analytic inner radius at its (z, psi) (the outer shell sits 3 mm off)."""
    desc = json.loads((bank / cid / "case.json").read_text())["descriptors"]
    r0 = float(desc["r0_mm"])
    psis = np.arctan2(d["inner"][:, 0, 1], d["inner"][:, 0, 0])
    T = xyz[wall]
    cen = T.mean(axis=1)
    edge = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
    zc, pc = cen[:, 2], np.arctan2(np.abs(cen[:, 1]), np.abs(cen[:, 0]))
    rc = np.hypot(cen[:, 0], cen[:, 1])
    ok = (zc > 0) & (zc < float(d["z"][-1]))
    r_an = np.full(len(cen), np.nan)
    for k in np.where(ok)[0]:
        j = int(np.argmin(np.abs(psis - pc[k])))
        r_an[k] = np.interp(zc[k], d["z"], d["R"][j])
    inner = ok & (np.abs(rc - r_an) < 1.5)
    zone4 = inner & (zc < 8 * r0)
    zw, pw = float(desc["waist_z_mm"]), np.radians(float(desc["waist_psi_deg"]))
    waist = inner & (np.abs(zc - zw) < max(5.0, 0.3 * r0)) & (np.abs(pc - pw) < np.radians(20))
    e4 = edge[zone4]
    ew = edge[waist] if waist.any() else e4
    lam = {f: 343000.0 / f for f in (8000, 12000, 16000)}
    return {"n_inner_tri_z_lt_4d": int(zone4.sum()), "edge_mm_z_lt_4d_median": float(np.median(e4)),
            "edge_mm_z_lt_4d_p95": float(np.percentile(e4, 95)), "edge_mm_at_waist_max": float(ew.max()),
            "waist_chord_mm": float(2 * desc["min_r_over_r0"] * r0),
            "elements_across_waist_chord": float(2 * desc["min_r_over_r0"] * r0 / ew.max()),
            "epw_at_waist": {str(f): float(l / ew.max()) for f, l in lam.items()},
            "epw_z_lt_4d_p95": {str(f): float(l / np.percentile(e4, 95)) for f, l in lam.items()}}


def case_fidelity(bank: Path, cid: str) -> dict:
    d = dict(np.load(bank / cid / "rows.npz"))
    xyz, tri = G.load(bank / cid / "mesh" / "mesh.msh")
    wall = tri[1]
    psis = np.degrees(np.arctan2(d["inner"][:, 0, 1], d["inner"][:, 0, 0]))
    out = {}
    for psi in (0, 45, 90):
        j = int(np.argmin(np.abs(psis - psi)))
        row = d["inner"][j]
        P = np.column_stack([np.hypot(row[:, 0], row[:, 1]), row[:, 2]])       # (rho, z)
        lines = G.meridian(xyz, wall, psi)
        M = max(lines, key=len)
        dist = G.seg_dist(P, M)
        f = int(np.argmax(row[:, 2]))
        zf = row[: f + 1, 2]
        core = dist[: f + 1]
        near = core[zf < 4 * 2 * float(np.hypot(*row[0, :2]))]
        out[str(psi)] = {"rms_mm": float(np.sqrt(np.mean(dist ** 2))), "max_mm": float(dist.max()),
                         "core_rms_mm": float(np.sqrt(np.mean(core ** 2))), "core_max_mm": float(core.max()),
                         "throat_4d_max_mm": float(near.max()) if near.size else None,
                         "return_max_mm": float(dist[f:].max())}
    worst = max(v["max_mm"] for v in out.values())
    return {"per_meridian": out, "worst_max_mm": worst, "throat_mesh": throat_mesh_stats(bank, cid, xyz, wall, d),
            "worst_rms_mm": max(v["rms_mm"] for v in out.values())}


def bld_parity(bank: Path) -> dict:
    """Model parity: the kernel's native-BLD law evaluated at EXACTLY each CAD azimuth (no row interpolation)."""
    if not CAD.exists() or not (bank / "R2" / "case.json").exists():
        return {"status": "unavailable", "reason": "CAD (local-only) or the R2 case is not in this bank"}
    from hornlab_search.design.generators import _directional_sculpt_v2 as K
    cad = np.load(CAD)
    z_all, phi_all, r_all = cad["z_mm"], cad["phi_rad"], cad["r_mm"]
    laws = json.loads((bank / "R2" / "case.json").read_text())["resolved_spec"]["laws"]
    zsel = z_all <= 50.0
    res = {}
    for rot in (0.0, 0.5 * math.pi):
        errs, per = [], {}
        for k, ph in enumerate(phi_all):
            if ph > 0.5 * math.pi + 1e-9:
                continue
            q = math.atan2(abs(math.sin(ph + rot)), abs(math.cos(ph + rot)))
            t, z, r = K._rosse_dense(K.row_params(laws, q, 12.7))
            f = int(np.argmax(z))
            e = np.interp(z_all[zsel], z[: f + 1], r[: f + 1]) - r_all[zsel, k]
            errs.append(e)
            per[f"{math.degrees(ph):.1f}"] = float(np.sqrt(np.nanmean(e ** 2)))
        e = np.concatenate(errs)
        res[f"rot_{int(math.degrees(rot))}"] = {"rms_mm": float(np.sqrt(np.nanmean(e ** 2))),
                                                 "max_mm": float(np.nanmax(np.abs(e))), "n": int(np.isfinite(e).sum()),
                                                 "worst_azimuths": sorted(per.items(), key=lambda kv: -kv[1])[:3]}
    best = min(res.values(), key=lambda v: v["rms_mm"])
    return {"status": "measured", "z_range_mm": [0.0, 50.0], "by_rotation": res, "best": best,
            "note": "kernel law at each CAD azimuth (exact), z 0-50 mm; target ~0.1 mm RMS / 0.5 mm max (prior local "
                    "audit: 0.082 / 0.39 with the mesher's R-OSSE)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bank")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    bank = Path(a.bank)
    man = json.loads((bank / "manifest.json").read_text())
    res = {"bld_cad_parity": bld_parity(bank), "cases": {}}
    for cid, row in man.items():
        if row.get("status") != "meshed":
            continue
        try:
            res["cases"][cid] = case_fidelity(bank, cid)
        except Exception as exc:                 # noqa: BLE001
            res["cases"][cid] = {"error": f"{type(exc).__name__}: {exc}"}
        r = res["cases"][cid]
        tm = r.get("throat_mesh") or {}
        print(f"{cid:8s} rms {r.get('worst_rms_mm', 0):.3f} max {r.get('worst_max_mm', 0):.3f} | waist edge "
              f"{tm.get('edge_mm_at_waist_max', 0):.2f} mm, across chord {tm.get('elements_across_waist_chord', 0):.1f}, "
              f"epw@waist 12k {tm.get('epw_at_waist', {}).get('12000', 0):.1f} 16k {tm.get('epw_at_waist', {}).get('16000', 0):.1f} "
              f"| z<4d p95 edge {tm.get('edge_mm_z_lt_4d_p95', 0):.2f} {r.get('error', '')}", flush=True)
    print("BLD parity", json.dumps(res["bld_cad_parity"]))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
