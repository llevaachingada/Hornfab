"""Packet plots for the vocab-pilot owner review (CPU only; reads saved sweep reports + axis probes).

sweep   reads report/<case>.json (directional_report sidecars, 4-12 kHz solve 14daeb1450c9) for E6 and the three
        candidates and writes hf_sweep.png (E6 vs each candidate, widths/DI/axis + delta rows) and
        band_table.csv (absolute and delta band means; the bands are the ones the gates use).
probe   reads axis_probe.json (tools.analysis.directional_axis_probe, 4-12 kHz) and writes axis_probe.png
        (neck_min_db per frequency; 0 dB = on-axis neck node).

    .venv\\Scripts\\python.exe docs\\evidence\\directional_sculpt_vocab_pilot_2026-11-29\\sweep_plots.py sweep
    .venv\\Scripts\\python.exe docs\\evidence\\directional_sculpt_vocab_pilot_2026-11-29\\sweep_plots.py probe
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tools.analysis.directional_cohort_compare import rows_for  # noqa: E402
REPORT = HERE / "report"
CASES = ("E6_replay__epw10_ts0.75", "vw_aw60__epw10_ts0.75", "vw_ff_m0p6_r45__epw10_ts0.75",
         "vw_ff_p0p6_r0__epw10_ts0.75")
LABEL = {"E6_replay__epw10_ts0.75": "E6 (control)", "vw_aw60__epw10_ts0.75": "vw_aw60",
         "vw_ff_m0p6_r45__epw10_ts0.75": "vw_ff_m0p6_r45", "vw_ff_p0p6_r0__epw10_ts0.75": "vw_ff_p0p6_r0"}
COLORS = {"E6_replay__epw10_ts0.75": "0.15", "vw_aw60__epw10_ts0.75": "tab:blue",
          "vw_ff_m0p6_r45__epw10_ts0.75": "tab:red", "vw_ff_p0p6_r0__epw10_ts0.75": "tab:green"}
KEYS = ["w6_0.0", "w6_22.5", "w6_45.0", "w6_67.5", "w6_90.0", "w3_0.0", "w3_90.0", "di_db", "axis_db_unit_v"]
EXTRA = ["a4_t45", "ell_rms", "re_z"]
TITLE = {"w6_0.0": "-6 dB width H", "w6_22.5": "-6 dB width 22.5 deg", "w6_45.0": "-6 dB width 45 deg",
         "w6_67.5": "-6 dB width 67.5 deg", "w6_90.0": "-6 dB width V", "w3_0.0": "-3 dB width H",
         "w3_90.0": "-3 dB width V", "di_db": "DI (dB, balloon)", "axis_db_unit_v": "axis dB (unit velocity)"}
BANDS = ((4000.0, 5300.0), (5300.0, 7500.0), (7500.0, 8500.0), (8500.0, 10000.0), (10000.0, 12000.1))


def load():
    data = {}
    for c in CASES:
        rows = rows_for(c, json.loads((REPORT / f"{c}.json").read_text()))
        data[c] = {"f": np.array([r["f_hz"] for r in rows]),
                   **{k: np.array([r[k] for r in rows], float) for k in KEYS + EXTRA}}
    return data


def sweep():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = load()
    f = data[CASES[0]]["f"]
    fig, ax = plt.subplots(2, len(KEYS), figsize=(3.4 * len(KEYS), 7.6), squeeze=False)
    for i, k in enumerate(KEYS):
        for c in CASES:
            col = COLORS[c]
            lw = 2.0 if c == CASES[0] else 1.0
            ax[0, i].plot(f / 1000, data[c][k], "o-", ms=2.5, lw=lw, color=col, label=LABEL[c])
            if c != CASES[0]:
                ax[1, i].plot(f / 1000, data[c][k] - data[CASES[0]][k], "o-", ms=2.5, color=col, label=LABEL[c])
        ax[1, i].axhline(0, color="0.5", lw=0.7)
        for r in (0, 1):
            ax[r, i].grid(alpha=0.3)
            ax[r, i].axvspan(8.0, 10.0, color="0.92", zorder=0)
            ax[r, i].set_xlabel("kHz", fontsize=8)
        ax[0, i].set_title(TITLE[k], fontsize=9)
        ax[1, i].set_title(f"{TITLE[k]}: minus E6", fontsize=8)
    ax[0, 0].legend(fontsize=6.5)
    ax[1, 0].legend(fontsize=6.5)
    fig.suptitle("4-12 kHz sweep (solve 14daeb1450c9; L3 EPW 10 / throat 0.75; 16x32 balloon at 10 m; ideal "
                 "source; quarter symmetry). Grey band = 8-10 kHz beam band (G3/G4).", fontsize=10)
    fig.tight_layout()
    out = HERE / "hf_sweep.png"
    fig.savefig(out, dpi=85)
    print("wrote", out)

    with open(HERE / "band_table.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case", "band_hz", "w6_H_deg", "dW6_H_deg", "w6_V_deg", "dW6_V_deg", "w3_H_deg", "dW3_H_deg",
                    "di_db", "dDI_db", "axis_max_abs_delta_db"])
        for c in CASES:
            d = data[c]
            for lo, hi in BANDS:
                m = (f >= lo) & (f < hi)
                ref = data[CASES[0]]
                row = [LABEL[c], f"{lo/1000:.1f}-{hi/1000:.1f}"]
                for k in ("w6_0.0", "w6_90.0", "w3_0.0", "di_db"):
                    row.append(round(float(np.nanmean(d[k][m])), 3))
                    row.append(round(float(np.nanmean(d[k][m]) - np.nanmean(ref[k][m])), 3))
                row.append(round(float(np.nanmax(np.abs(d["axis_db_unit_v"][m] - ref["axis_db_unit_v"][m]))), 3))
                w.writerow(row)
    print("wrote", HERE / "band_table.csv")


def cohort():
    """Same 10 panels as tools.analysis.directional_cohort_compare, but titled for the 4-12 kHz sweep cohort
    (that tool's title and 600-1200 Hz shading assume a 250-8000 Hz screen set)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = load()
    f = data[CASES[0]]["f"]
    panels = [("w6_0.0", "-6 dB width H (phi 0)"), ("w6_22.5", "-6 dB width 22.5 deg"),
              ("w6_45.0", "-6 dB width 45 deg"), ("w6_67.5", "-6 dB width 67.5 deg"),
              ("w6_90.0", "-6 dB width V (phi 90)"), ("di_db", "DI (dB, balloon)"),
              ("a4_t45", "phi-harmonic a4 at theta 45 (dB)"), ("ell_rms", "-6 dB ellipse rms residual (deg)"),
              ("re_z", "Re z_throat / rho c"), ("axis_db_unit_v", "axis dB at unit velocity")]
    fig, ax = plt.subplots(4, 5, figsize=(24, 15))
    for k, (key, title) in enumerate(panels):
        top, bot = ax[2 * (k // 5), k % 5], ax[2 * (k // 5) + 1, k % 5]
        ref = data[CASES[0]][key]
        for c in CASES:
            top.plot(f / 1000, data[c][key], "o-", ms=3, color=COLORS[c], lw=2.2 if c == CASES[0] else 1.2,
                     label=LABEL[c])
            if c != CASES[0]:
                bot.plot(f / 1000, data[c][key] - ref, "o-", ms=3, color=COLORS[c])
        bot.axhline(0, color="k", lw=0.8)
        top.set_title(title, fontsize=9)
        bot.set_title(f"delta vs {LABEL[CASES[0]]}", fontsize=8)
        for x in (top, bot):
            x.grid(alpha=0.3)
            x.axvspan(8.0, 10.0, color="0.94", zorder=0)
            x.set_xlabel("kHz", fontsize=8)
    ax[0, 0].legend(fontsize=7)
    fig.suptitle("Vocab-pilot cohort, 4-12 kHz sweep (solve 14daeb1450c9; L3 EPW 10 / throat 0.75; 16x32 balloon "
                 "at 10 m; ideal source; quarter symmetry). Grey band = 8-10 kHz.", fontsize=10)
    fig.tight_layout()
    out = HERE / "cohort.png"
    fig.savefig(out, dpi=90)
    print("wrote", out)


def probe():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    res = json.loads((HERE / "axis_probe.json").read_text())
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for name in ("E6_replay__epw10_ts0.75", "vw_aw60__epw10_ts0.75", "vw_ff_m0p6_r45__epw10_ts0.75",
                 "vw_ff_p0p6_r0__epw10_ts0.75"):
        r = res[name]
        f = np.array([x["f_hz"] for x in r["per_freq"]]) / 1000
        m = np.array([x["neck_min_db"] for x in r["per_freq"]])
        lab = LABEL[name] + (f" (first node {r['first_node_hz']:.0f} Hz)" if r["first_node_hz"] else " (no node)")
        ax[0].plot(f, m, "o-", ms=3, color=COLORS[name], label=lab)
        ax[1].semilogx(f, m, "o-", ms=3, color=COLORS[name], label=lab)
    for a in ax:
        a.axhline(0, color="k", lw=0.9, ls="--")
        a.grid(alpha=0.3)
        a.set_xlabel("kHz")
        a.set_ylabel("neck min dB re 150-200 mm window")
        a.legend(fontsize=7)
    a = ax[0]
    a.set_title("axis probe 4-12 kHz (dashed = 0 dB node threshold)", fontsize=9)
    ax[1].set_title("same, log frequency", fontsize=9)
    ax[1].axvline(8.5, color="0.6", lw=0.9)
    fig.suptitle("On-axis neck probe, sweep traces (CPU, exact representation formula; z 2-80 mm vs mouth window)",
                 fontsize=9)
    fig.tight_layout()
    out = HERE / "axis_probe.png"
    fig.savefig(out, dpi=90)
    print("wrote", out)


if __name__ == "__main__":
    {"sweep": sweep, "probe": probe, "cohort": cohort}[sys.argv[1]]()
