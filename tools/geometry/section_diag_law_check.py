"""Plan 05 sec. 3 / step 7.3: does a section-built (superellipse) diagonal law clear the V5g refusal set? CPU only.

The refusal set is the 32-point scrambled Sobol (seed 77) of the 10 V5 knobs on the FAV-001 parent
(`scratch/dt_A5_true_waist_20261130/probe_v5g.py`; doc `rx_freestanding_2026-11-28/12_TRUE_WAIST_V5_2026-11-30.md` sec. 7):
32/32 refused by the monotone-shoulder rule, because an H crest on an H-major parent makes a mid-angle section maximum.

Section law tested here (no meridian crest): every z-slice is a superellipse
    r(psi) = (|cos psi / h|^n + |sin psi / v|^n)^(-1/n),   psi 0 = H
with h(z) = the V5 waist schedule (same depth, stations and Hermite shape as the commanded V5 point),
v(z) = parent V + v_relief * weight(z), and n(z) = min(n_fit_parent(z) + dn(diagonal_mm), n_mono(h/v)).
`n_mono(A)` is the largest exponent for which r(psi) is still monotone from H to V; capping n there makes the
monotone-shoulder rule hold BY CONSTRUCTION, so the guard is kept, not weakened. Reports how many of the 32 points
build, how often the cap binds (where the diagonal command is overridden), and the realised diagonal radius.

    .venv\\Scripts\\python.exe tools/geometry/section_diag_law_check.py --out docs/evidence/hf16k_section_diag_law_2026-12-01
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
from hornlab_search.design.generators import grid as G  # noqa: E402

CFG = ROOT / "examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav001_home700.yaml"
BOX = {"g_dt5_depth_frac": (0.05, 0.35), "g_dt5_waist_u": (0.06, 0.30), "g_dt5_onset_frac": (0.0, 0.85),
       "g_dt5_hold_u": (0.0, 0.10), "g_dt5_recovery_frac": (0.2, 0.8), "g_dt5_crest_radius_mm": (3.175, 12.0),
       "g_dt5_shoulder_deg": (28.0, 44.0), "g_dt5_diagonal_mm": (-3.0, 2.0), "g_dt5_v_relief_mm": (0.3, 3.0),
       "g_dt5_crest_growth": (0.0, 2.0)}
PSI = np.linspace(0.0, 0.5 * math.pi, 181)


def se(h, v, n, psi=PSI):
    return (np.abs(np.cos(psi) / h) ** n + np.abs(np.sin(psi) / v) ** n) ** (-1.0 / n)


def monotone(r, tol=1e-7):
    d = np.diff(r)
    return bool(np.all(d >= -tol) or np.all(d <= tol))


def n_mono(h, v):
    """Largest n in [1, 40] with r(psi) monotone H -> V (bisection; n -> 2 is always monotone)."""
    lo, hi = 2.0, 40.0
    if monotone(se(h, v, hi)):
        return hi
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if monotone(se(h, v, mid)) else (lo, mid)
    return lo


def n_fit(h, v, r45):
    """n such that the superellipse passes the measured 45-deg radius (bisection on [0.5, 40])."""
    f = lambda n: float(se(h, v, n, np.array([math.pi / 4]))[0]) - r45  # noqa: E731 - increasing in n
    lo, hi = 0.5, 40.0
    if f(lo) > 0:
        return lo
    if f(hi) < 0:
        return hi
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return 0.5 * (lo + hi)


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (10 - 15 * t + 6 * t * t)


def parent_sections():
    c = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    pg = {k: v for k, v in c["generator"].items() if k != "seed_policy"}
    inner, _ = G.rows_grid_points(pg, dict(c["seed_params"]), c["brief"])
    inner = np.asarray(inner)                                 # (n_phi, n_s, 3), row 0 = H, last = V
    z = inner[0, :, 2]
    fwd = np.concatenate([[True], np.diff(z) > 0])            # forward part of the H meridian only
    stop = int(np.argmin(fwd)) if not fwd.all() else z.size
    phis = np.arctan2(inner[:, 0, 1], inner[:, 0, 0])
    r = np.hypot(inner[..., 0], inner[..., 1])[:, :stop]
    return z[:stop], np.abs(phis), r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    z, phis, R = parent_sections()
    order = np.argsort(phis)
    phis, R = phis[order], R[order]
    if phis[0] > 1e-6:          # make row 0 = H (psi 0)
        phis = 0.5 * math.pi - phis
        order = np.argsort(phis)
        phis, R = phis[order], R[order]
    j45 = int(np.argmin(np.abs(phis - math.pi / 4)))
    rH, rV, r45 = R[0], R[-1], R[j45]
    nP = np.array([n_fit(h, v, d) for h, v, d in zip(rH, rV, r45)])
    parent_mono = [monotone(R[:, i]) for i in range(z.size)]
    src, end = float(z[0]), float(z[-1])
    span = end - src
    keys = list(BOX)
    xs = qmc.Sobol(len(keys), scramble=True, seed=77).random_base2(5)
    rows = []
    for x in xs:
        k = {kk: BOX[kk][0] + xi * (BOX[kk][1] - BOX[kk][0]) for kk, xi in zip(keys, x)}
        zc = src + k["g_dt5_waist_u"] * span
        zw, zh = zc - 0.5 * k["g_dt5_hold_u"] * span, zc + 0.5 * k["g_dt5_hold_u"] * span
        zon = src + k["g_dt5_onset_frac"] * (zw - src) * 0.999
        zrec = zh + k["g_dt5_recovery_frac"] * (end - zh)
        a_w = (1.0 - k["g_dt5_depth_frac"]) * float(np.interp(zw, z, rH))
        w = np.where(z < zw, smooth((z - zon) / max(zw - zon, 1e-9)),
                     np.where(z <= zh, 1.0, 1.0 - smooth((z - zh) / (zrec - zh))))
        h = rH + w * (np.minimum(a_w, rH) - rH)
        v = rV + w * k["g_dt5_v_relief_mm"]
        # diagonal command -> exponent change at the waist, scaled by the weight (mm per unit n ~ local slope)
        cap_bound, ok, r45_real, n_used = 0, True, [], []
        for i in range(z.size):
            n0 = nP[i]
            if w[i] > 0:
                dr = 1e-3
                slope = (se(h[i], v[i], n0 + dr, np.array([math.pi / 4]))[0]
                         - se(h[i], v[i], n0, np.array([math.pi / 4]))[0]) / dr
                n0 = n0 + w[i] * k["g_dt5_diagonal_mm"] / max(slope, 1e-6)
            nm = n_mono(h[i], v[i])
            n = min(max(n0, 1.0), nm)
            cap_bound += int(n0 > nm + 1e-9)
            r = se(h[i], v[i], n)
            ok &= bool(np.all(r > 0) and monotone(r))
            r45_real.append(float(se(h[i], v[i], n, np.array([math.pi / 4]))[0]))
            n_used.append(n)
        iw = int(np.argmin(np.abs(z - zc)))
        rows.append({"knobs": {kk: round(vv, 6) for kk, vv in k.items()}, "built_monotone": ok,
                     "waist_z_mm": round(zc, 1), "waist_h_mm": round(float(h[iw]), 2),
                     "waist_v_mm": round(float(v[iw]), 2), "waist_r45_mm": round(r45_real[iw], 2),
                     "waist_n": round(n_used[iw], 2), "waist_n_mono": round(n_mono(h[iw], v[iw]), 2),
                     "stations_cap_bound": cap_bound})
    summ = {"parent": str(CFG.relative_to(ROOT)), "n_stations": int(z.size),
            "parent_sections_monotone": int(sum(parent_mono)),
            "parent_n_fit_range": [round(float(nP.min()), 2), round(float(nP.max()), 2)],
            "valid": sum(r["built_monotone"] for r in rows), "of": len(rows),
            "points_where_cap_binds": sum(r["stations_cap_bound"] > 0 for r in rows)}
    (a.out / "section_diag_law.json").write_text(json.dumps({"summary": summ, "rows": rows}, indent=1),
                                                 encoding="utf-8")
    print(json.dumps(summ, indent=1))
    print("z_w  h    v    r45   n   n_mono cap")
    for r in rows:
        print(f"{r['waist_z_mm']:5} {r['waist_h_mm']:5} {r['waist_v_mm']:5} {r['waist_r45_mm']:5} {r['waist_n']:5}"
              f" {r['waist_n_mono']:5} {r['stations_cap_bound']}")


if __name__ == "__main__":
    main()
