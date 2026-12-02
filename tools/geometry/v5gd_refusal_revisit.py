"""Revisit the 32 FAV-001 V5g refusal cases with V5gd (shape guards -> diagnostics) on CONSTANT-Z sections. CPU only.

Methodology correction (senior 2026-12-01): grid rows share station INDICES, not z; at one index the meridians
differ by up to ~13 mm in z. Every section here is built by interpolating each meridian's forward wall r(z) onto
a common z grid, then measured in psi. Diagnostics per realised surface, each relative to the parent at the same z:
  * radial monotonicity H->V (count of z stations with a sign change), and stations the PARENT already has;
  * max outward / inward deviation from the parent at any psi (outward = a real bulge beyond the parent);
  * extra radial maxima in psi beyond the parent's;
  * convexity (min polar-curve signed curvature sign) - reentrant sections are allowed and only reported;
  * realised H waist (min rH, z) vs commanded.
Same Sobol points as `scratch/dt_A5_true_waist_20261130/probe_v5g.py` (seed 77, 10 knobs, 32 points).

    .venv\\Scripts\\python.exe tools/geometry/v5gd_refusal_revisit.py --out docs/evidence/hf16k_section_diag_law_2026-12-01
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.design.generators import directional_throat_v5gd_family as FD  # noqa: E402
from hornlab_search.design.generators import directional_throat_v5g_family as FG  # noqa: E402
from hornlab_search.design.generators import grid as G  # noqa: E402
from hornlab_search.design.generators.registry import GeneratorError  # noqa: E402

CFG = ROOT / "examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav001_home700.yaml"
BOX = {"g_dt5_depth_frac": (0.05, 0.35), "g_dt5_waist_u": (0.06, 0.30), "g_dt5_onset_frac": (0.0, 0.85),
       "g_dt5_hold_u": (0.0, 0.10), "g_dt5_recovery_frac": (0.2, 0.8), "g_dt5_crest_radius_mm": (3.175, 12.0),
       "g_dt5_shoulder_deg": (28.0, 44.0), "g_dt5_diagonal_mm": (-3.0, 2.0), "g_dt5_v_relief_mm": (0.3, 3.0),
       "g_dt5_crest_growth": (0.0, 2.0)}


def const_z_sections(inner, zg):
    """inner (n_phi, n_s, 3) -> psis, R (n_phi, nz) on constant z, forward part of each meridian only."""
    psis, R = [], []
    for row in inner:
        z = row[:, 2]
        r = np.hypot(row[:, 0], row[:, 1])
        fwd = np.concatenate([[True], np.diff(z) > 0])
        stop = int(np.argmin(fwd)) if not fwd.all() else z.size
        R.append(np.interp(zg, z[:stop], r[:stop], left=np.nan, right=np.nan))
        k = min(5, stop - 1)
        psis.append(math.atan2(abs(row[k, 1]), abs(row[k, 0])))
    psis = np.array(psis)
    o = np.argsort(psis)
    return psis[o], np.array(R)[o]


def station_z_spread(inner):
    z = inner[..., 2]
    n = min(int(np.argmax(np.diff(z[0]) <= 0)) or z.shape[1], z.shape[1])
    return float(np.max(z[:, :n].max(axis=0) - z[:, :n].min(axis=0)))


def sec_metrics(psis, r):
    d = np.diff(r)
    nonmono = bool(np.any(d > 1e-4) and np.any(d < -1e-4))
    interior_max = int(np.sum((r[1:-1] > r[:-2] + 1e-4) & (r[1:-1] > r[2:] + 1e-4)))
    # polar curvature sign: x = r cos, y = r sin; reentrant where the cross product changes sign
    x, y = r * np.cos(psis), r * np.sin(psis)
    dx, dy = np.gradient(x), np.gradient(y)
    ddx, ddy = np.gradient(dx), np.gradient(dy)
    cross = dx * ddy - dy * ddx
    reentrant = bool(np.any(cross < -1e-3 * np.max(np.abs(cross))))
    j45 = int(np.argmin(np.abs(psis - math.pi / 4)))
    return nonmono, interior_max, reentrant, float(r[j45] - max(r[0], r[-1]))


def surface_report(inner, parent_inner, zg):
    ps, R = const_z_sections(inner, zg)
    _, P = const_z_sections(parent_inner, zg)
    rows = []
    for i, z in enumerate(zg):
        if not (np.all(np.isfinite(R[:, i])) and np.all(np.isfinite(P[:, i]))):
            continue
        a = sec_metrics(ps, R[:, i])
        b = sec_metrics(ps, P[:, i])
        rows.append((z, a, b, float(np.max(R[:, i] - P[:, i])), float(np.min(R[:, i] - P[:, i]))))
    return {
        "stations": len(rows),
        "nonmonotone_stations": sum(r[1][0] for r in rows), "parent_nonmonotone_stations": sum(r[2][0] for r in rows),
        "new_nonmonotone_stations": sum(r[1][0] and not r[2][0] for r in rows),
        "extra_interior_maxima_max": max((r[1][1] - r[2][1] for r in rows), default=0),
        "reentrant_stations": sum(r[1][2] for r in rows), "parent_reentrant_stations": sum(r[2][2] for r in rows),
        "max_outward_vs_parent_mm": round(max((r[3] for r in rows), default=0.0), 2),
        "max_inward_vs_parent_mm": round(-min((r[4] for r in rows), default=0.0), 2),
        "_ps": ps, "_R": R,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    brief = c["brief"]
    pg = {k: v for k, v in c["generator"].items() if k != "seed_policy"}
    pk = dict(c["seed_params"])
    inner_p, _ = G.rows_grid_points(pg, pk, brief)
    inner_p = np.asarray(inner_p)
    zg = np.linspace(2.0, 140.0, 277)
    out = {"parent": str(CFG.relative_to(ROOT)), "parent_station_index_z_spread_mm": round(station_z_spread(inner_p), 2),
           "rows": []}
    keys = list(BOX)
    xs = qmc.Sobol(len(keys), scramble=True, seed=77).random_base2(5)
    for idx, x in enumerate(xs):
        k = {kk: round(BOX[kk][0] + xi * (BOX[kk][1] - BOX[kk][0]), 6) for kk, xi in zip(keys, x)}
        rec = {"i": idx, "knobs": k}
        for tag, fam in (("v5g", FG), ("v5gd", FD)):
            block = {"name": "grid", "span": "quarter", "wall_thickness_mm": pg.get("wall_thickness_mm", 3.0),
                     "rows": {"type": fam.KIND, "parent_grid": pg, "parent_knobs": pk, "parent_id": c["name"]}}
            try:
                g = fam.resolve_grid(fam.design_params(block, k, brief)["grid"], brief)
                rec[tag] = {"ok": True}
                if tag == "v5gd":
                    tw = g["meta"]["true_waist"]
                    rec[tag].update(commanded_waist_r_mm=round(tw["waist_radius_mm"], 2),
                                    commanded_waist_z_mm=round(tw["waist_z_mm"], 1),
                                    diagnostics=tw.get("shape_diagnostics", []),
                                    station_index_z_spread_mm=round(station_z_spread(np.asarray(g["inner_points"])), 2),
                                    **surface_report(np.asarray(g["inner_points"]), inner_p, zg))
                    ps_, R_ = rec[tag].pop("_ps"), rec[tag].pop("_R")
                    rec[tag]["realised_rH_at_commanded_z_mm"] = round(float(np.interp(tw["waist_z_mm"], zg, R_[0])), 2)
            except GeneratorError as e:
                rec[tag] = {"ok": False, "error": str(e)[:120]}
        out["rows"].append(rec)
        d = rec["v5gd"]
        print(idx, "v5g", "ok" if rec["v5g"]["ok"] else rec["v5g"]["error"][:45], "| v5gd",
              ("ok new_nonmono %s reentr %s/%s out %s in %s rH %s/%s" % (d["new_nonmonotone_stations"], d["reentrant_stations"],
               d["parent_reentrant_stations"], d["max_outward_vs_parent_mm"], d["max_inward_vs_parent_mm"],
               d["realised_rH_at_commanded_z_mm"], d["commanded_waist_r_mm"])) if d["ok"] else d["error"][:60])
    a.out.mkdir(parents=True, exist_ok=True)
    out["summary"] = {"v5g_valid": sum(r["v5g"]["ok"] for r in out["rows"]),
                      "v5gd_valid": sum(r["v5gd"]["ok"] for r in out["rows"]), "of": len(out["rows"])}
    (a.out / "v5gd_refusal_revisit.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out["summary"]), "parent station-index z spread", out["parent_station_index_z_spread_mm"])


if __name__ == "__main__":
    main()
