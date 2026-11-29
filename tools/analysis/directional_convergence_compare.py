"""Mesh-convergence readout for E6 vs V_channel_H_round (report-only, CPU).

Reads directional_report sidecars for three mesh levels of each case and checks the tolerances that were declared
BEFORE the refined solves were read: -6 dB full width +/-3 deg (each of phi 0/22.5/45/67.5/90), DI +/-0.25 dB,
axis level at unit velocity +/-0.5 dB. Two questions are answered separately:
  (a) level convergence of each case: |L1 - L2|, |L2 - L3|, |L1 - L3| per frequency;
  (b) is the candidate-minus-control EFFECT (H_round - E6) stable across levels, i.e. larger than its own drift?
Writes convergence.json and convergence.png next to the sidecars.

    .venv\\Scripts\\python.exe tools/analysis/-m tools.analysis.directional_convergence_compare REPORT_DIR
"""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.analysis.directional_cohort_compare import rows_for

LEVELS = {"L1 epw6 ts0.5": "", "L2 epw8 ts0.5": "__epw8", "L3 epw10 ts0.75": "__epw10_ts0.75"}
CASES = ("E6_replay", "V_channel_H_round")
TOL = {"w6": 3.0, "di_db": 0.25, "axis_db_unit_v": 0.5}
KEYS = ["w6_0.0", "w6_22.5", "w6_45.0", "w6_67.5", "w6_90.0", "di_db", "axis_db_unit_v"]


def tol(k):
    return TOL["w6"] if k.startswith("w6") else TOL[k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report_dir")
    a = ap.parse_args()
    rd = Path(a.report_dir)
    data = {}
    for c in CASES:
        for lv, suf in LEVELS.items():
            rows = rows_for(c + suf, json.loads((rd / f"{c}{suf}.json").read_text()))
            data[(c, lv)] = {k: np.array([r[k] for r in rows], float) for k in KEYS}
            f = np.array([r["f_hz"] for r in rows])
    lv = list(LEVELS)
    out = {"tolerances_predeclared": TOL, "freqs_hz": f.tolist(), "levels": LEVELS, "level_drift": {}, "effect": {}}
    for c in CASES:
        out["level_drift"][c] = {}
        for i, j in ((0, 1), (1, 2), (0, 2)):
            d = {k: np.abs(data[(c, lv[i])][k] - data[(c, lv[j])][k]) for k in KEYS}
            out["level_drift"][c][f"{lv[i]} vs {lv[j]}"] = {
                k: {"max": float(np.nanmax(d[k])), "f_at_max": float(f[np.nanargmax(d[k])]),
                    "fails_hz": f[d[k] > tol(k)].tolist()} for k in KEYS}
    for L in lv:
        out["effect"][L] = {k: (data[(CASES[1], L)][k] - data[(CASES[0], L)][k]).tolist() for k in KEYS}
    eff = np.array([[out["effect"][L][k] for L in lv] for k in KEYS])   # key, level, freq
    out["effect_spread_across_levels"] = {k: (np.nanmax(eff[i], 0) - np.nanmin(eff[i], 0)).tolist() for i, k in enumerate(KEYS)}
    (rd / "convergence.json").write_text(json.dumps(out, indent=1) + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, len(KEYS), figsize=(4 * len(KEYS), 11))
    sty = {lv[0]: ":", lv[1]: "--", lv[2]: "-"}
    for i, k in enumerate(KEYS):
        for c, col in zip(CASES, ("tab:blue", "tab:red")):
            for L in lv:
                ax[0, i].semilogx(f, data[(c, L)][k], sty[L], color=col, marker="o", ms=2.5, label=f"{c} {L}")
                if L != lv[2]:
                    ax[1, i].semilogx(f, data[(c, L)][k] - data[(c, lv[2])][k], sty[L], color=col, marker="o", ms=2.5)
        for L in lv:
            ax[2, i].semilogx(f, out["effect"][L][k], sty[L], color="k", marker="o", ms=2.5, label=L)
        for r in (1, 2):
            ax[r, i].axhline(0, color="0.5", lw=0.7)
        ax[1, i].axhspan(-tol(k), tol(k), color="tab:green", alpha=0.12)
        ax[0, i].set_title(k, fontsize=9)
        ax[1, i].set_title(f"{k}: level minus L3 (green = predeclared tol)", fontsize=8)
        ax[2, i].set_title(f"{k}: effect H_round - E6 per level", fontsize=8)
        for r in range(3):
            ax[r, i].grid(alpha=0.3, which="both")
    ax[0, 0].legend(fontsize=6)
    ax[2, 0].legend(fontsize=7)
    fig.suptitle("Mesh convergence, same 18 frequencies / 16x32 balloon / solve ca3243f60c10 (blue E6, red V_channel_H_round)")
    fig.tight_layout()
    fig.savefig(rd / "convergence.png", dpi=85)
    for c in CASES:
        for pair, v in out["level_drift"][c].items():
            print(c, pair, {k: (round(v[k]["max"], 2), v[k]["f_at_max"], len(v[k]["fails_hz"])) for k in KEYS})


if __name__ == "__main__":
    main()
