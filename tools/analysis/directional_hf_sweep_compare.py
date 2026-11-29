"""4-12 kHz sweep readout: E6 vs V_channel_H_round on L3 (primary) and L2 (cross-check) meshes. Report-only, CPU.

Same predeclared tolerances as the 8 kHz convergence step (-6 dB width 3 deg, DI 0.25 dB, axis 0.5 dB) are applied
to |L2 - L3| per frequency. L3 (mouth 4.29 mm, throat 1.61 mm) is ~6.7 EPW at 12 kHz on the body; L2 (5.36 mm) ~5.3.
Writes hf_sweep.json / hf_sweep.png in REPORT_DIR.

    .venv\\Scripts\\python.exe -B -m tools.analysis.directional_hf_sweep_compare REPORT_DIR
"""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.analysis.directional_cohort_compare import rows_for

CASES = ("E6_replay", "V_channel_H_round")
LEVELS = {"L3": "__epw10_ts0.75", "L2": "__epw8"}
KEYS = ["w6_0.0", "w6_22.5", "w6_45.0", "w6_67.5", "w6_90.0", "w3_0.0", "w3_90.0", "di_db", "axis_db_unit_v"]
TOL = {"w": 3.0, "di_db": 0.25, "axis_db_unit_v": 0.5}


def tol(k):
    return TOL["w"] if k.startswith("w") else TOL[k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report_dir")
    a = ap.parse_args()
    rd = Path(a.report_dir)
    data = {}
    for c in CASES:
        for L, suf in LEVELS.items():
            rows = rows_for(c + suf, json.loads((rd / f"hf_{c}{suf}.json").read_text()))
            data[(c, L)] = {k: np.array([r[k] for r in rows], float) for k in KEYS}
            f = np.array([r["f_hz"] for r in rows])
    out = {"freqs_hz": f.tolist(), "tolerances_predeclared": TOL, "series": {}, "effect": {}, "L2_vs_L3": {}}
    for (c, L), v in data.items():
        out["series"][f"{c} {L}"] = {k: v[k].tolist() for k in KEYS}
    for L in LEVELS:
        out["effect"][L] = {k: (data[(CASES[1], L)][k] - data[(CASES[0], L)][k]).tolist() for k in KEYS}
    for c in CASES:
        d = {k: np.abs(data[(c, "L2")][k] - data[(c, "L3")][k]) for k in KEYS}
        out["L2_vs_L3"][c] = {k: {"max": float(np.nanmax(d[k])), "f_at_max": float(f[np.nanargmax(d[k])]),
                                  "fails_hz": f[d[k] > tol(k)].tolist()} for k in KEYS}
    (rd / "hf_sweep.json").write_text(json.dumps(out, indent=1) + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, len(KEYS), figsize=(3.6 * len(KEYS), 7.5))
    for i, k in enumerate(KEYS):
        for c, col in zip(CASES, ("tab:blue", "tab:red")):
            ax[0, i].plot(f / 1000, data[(c, "L3")][k], "o-", ms=3, color=col, label=f"{c} L3")
            ax[0, i].plot(f / 1000, data[(c, "L2")][k], "x--", ms=3, lw=0.8, color=col, label=f"{c} L2")
        for L, sty in (("L3", "o-"), ("L2", "x--")):
            ax[1, i].plot(f / 1000, out["effect"][L][k], sty, ms=3, color="k", label=L)
        ax[1, i].axhline(0, color="0.5", lw=0.7)
        ax[0, i].set_title(k, fontsize=9)
        ax[1, i].set_title(f"{k}: H_round - E6", fontsize=8)
        for r in (0, 1):
            ax[r, i].grid(alpha=0.3)
            ax[r, i].axvline(8.0, color="0.7", lw=0.8)
            ax[r, i].set_xlabel("kHz", fontsize=8)
    ax[0, 0].legend(fontsize=6)
    ax[1, 0].legend(fontsize=7)
    fig.suptitle("4-12 kHz sweep (solve 14daeb1450c9; 16x32 balloon at 10 m; ideal source; quarter symmetry). "
                 "Blue E6, red V_channel_H_round; solid L3, dashed L2; grey line = old 8 kHz screen limit")
    fig.tight_layout()
    fig.savefig(rd / "hf_sweep.png", dpi=85)
    for c in CASES:
        print(c, {k: (round(v["max"], 2), v["f_at_max"], len(v["fails_hz"])) for k, v in out["L2_vs_L3"][c].items()})


if __name__ == "__main__":
    main()
