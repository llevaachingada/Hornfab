"""Compare directional_report sidecars for a matched cohort (report-only, CPU, no solve).

Reads <report_dir>/<case>.json written by ``python -m tools.analysis.directional_report`` and writes
  table.csv   one row per case x frequency: DI, -3/-6/-10 dB full widths at phi 0/22.5/45/67.5/90 (phi 0 = H),
              ellipse semi-axes + rms residual at -6 dB, phi-harmonics a2/a4/a6 (dB) at theta 30/45, Re/Im z_throat,
              -6 dB main-lobe solid angle and island count, axis level at unit velocity
  summary.json band means (xo 600-1200, mid 1200-4000, hf 4000-8000) and deltas vs the control
  cohort.png  common-scale plots: widths by azimuth, DI, a4@45, ellipse residual, Re z, axis level; plus deltas vs control
Widths are on the stored 16x32 balloon (12 deg polar / 11.25 deg azimuth spacing): screening resolution only.

    .venv\\Scripts\\python.exe tools/analysis/directional_cohort_compare.py REPORT_DIR --control E6_replay --cases A B C
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

PHIS = ("0.0", "22.5", "45.0", "67.5", "90.0")
BANDS = {"xo": (600, 1200), "mid": (1200, 4000), "hf": (4000, 8000.1)}


def _get(d, *keys, default=np.nan):
    for k in keys:
        if not isinstance(d, dict) or d.get(k) is None:
            return default
        d = d[k]
    return d


def rows_for(case, rep):
    b = rep["balloon"]
    f = np.asarray(rep["freqs_hz"], float)
    pr = rep["loading"]["port_reference"]
    out = []
    for i, fi in enumerate(f):
        r = b["rows"][i]
        row = {"case": case, "f_hz": fi, "di_db": np.nan if b["di"]["di_db"][i] is None else b["di"]["di_db"][i],
               "axis_db_unit_v": b["axis_db_at_unit_velocity"][i],
               "re_z": np.nan if pr["R"][i] is None else pr["R"][i], "im_z": np.nan if pr["X"][i] is None else pr["X"][i],
               "lobe6_sr": b["lobes"]["6.0"]["main_solid_angle_sr"][i],
               "lobe6_islands": b["lobes"]["6.0"]["island_count"][i]}
        for drop in ("3.0", "6.0", "10.0"):
            for p in PHIS:
                c = _get(r, "coverage", drop, p)
                row[f"w{drop[:-2]}_{p}"] = c.get("width_deg", np.nan) if isinstance(c, dict) and c.get("status") == "valid" else np.nan
        e = _get(r, "ellipse", default={})
        fit = (e.get("fit") if isinstance(e, dict) else None) or {}
        sa = fit.get("semi_axes_deg", [np.nan, np.nan])
        row.update(ell_major=sa[0], ell_minor=sa[1], ell_rms=fit.get("rms_residual_deg", np.nan))
        for th in ("30.0", "45.0"):
            for n in ("2", "4", "6"):
                row[f"a{n}_t{th[:-2]}"] = _get(r, "harmonics", th, "coefficients_db", n, "cos")
        out.append(row)
    return out


def band_means(rows):
    f = np.array([r["f_hz"] for r in rows])
    res = {}
    for name, (lo, hi) in BANDS.items():
        m = (f >= lo) & (f < hi)
        res[name] = {k: float(np.nanmean([r[k] for r, s in zip(rows, m) if s]))
                     for k in rows[0] if k not in ("case", "f_hz")}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report_dir")
    ap.add_argument("--control", required=True)
    ap.add_argument("--cases", nargs="+", required=True)
    a = ap.parse_args()
    rd = Path(a.report_dir)
    cases = [a.control] + [c for c in a.cases if c != a.control]
    allrows = {c: rows_for(c, json.loads((rd / f"{c}.json").read_text())) for c in cases}
    with open(rd / "table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(allrows[cases[0]][0]))
        w.writeheader()
        for c in cases:
            w.writerows(allrows[c])
    bm = {c: band_means(allrows[c]) for c in cases}
    delta = {c: {b: {k: bm[c][b][k] - bm[a.control][b][k] for k in bm[c][b]} for b in BANDS} for c in cases[1:]}
    (rd / "summary.json").write_text(json.dumps({"control": a.control, "band_means": bm, "delta_vs_control": delta,
                                                 "bands_hz": BANDS}, indent=1) + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f = np.array([r["f_hz"] for r in allrows[cases[0]]])
    cols = plt.cm.tab10(np.arange(len(cases)))
    panels = [("w6_0.0", "-6 dB width H (phi 0)"), ("w6_45.0", "-6 dB width 45 deg"), ("w6_90.0", "-6 dB width V (phi 90)"),
              ("w6_22.5", "-6 dB width 22.5 deg"), ("w6_67.5", "-6 dB width 67.5 deg"), ("di_db", "DI (dB, balloon)"),
              ("a4_t45", "phi-harmonic a4 at theta 45 (dB)"), ("ell_rms", "-6 dB ellipse rms residual (deg)"),
              ("re_z", "Re z_throat / rho c"), ("axis_db_unit_v", "axis dB at unit velocity")]
    fig, ax = plt.subplots(4, 5, figsize=(24, 15))
    for k, (key, title) in enumerate(panels):
        top, bot = ax[2 * (k // 5), k % 5], ax[2 * (k // 5) + 1, k % 5]
        ref = np.array([r[key] for r in allrows[a.control]], float)
        for c, col in zip(cases, cols):
            y = np.array([r[key] for r in allrows[c]], float)
            top.semilogx(f, y, "o-", ms=3, color=col, lw=2.2 if c == a.control else 1.2, label=c)
            if c != a.control:
                bot.semilogx(f, y - ref, "o-", ms=3, color=col)
        bot.axhline(0, color="k", lw=0.8)
        top.set_title(title, fontsize=9)
        bot.set_title(f"delta vs {a.control}", fontsize=8)
        for x in (top, bot):
            x.grid(alpha=0.3, which="both")
            x.axvspan(600, 1200, color="0.9", zorder=0)
    ax[0, 0].legend(fontsize=7)
    fig.suptitle("Matched 8 kHz screen, 16x32 balloon at 10 m, quarter symmetry, ideal source (grey: 600-1200 Hz)")
    fig.tight_layout()
    fig.savefig(rd / "cohort.png", dpi=90)
    for c in cases[1:]:
        print(c, {b: {k: round(delta[c][b][k], 2) for k in ("w6_0.0", "w6_45.0", "w6_90.0", "di_db", "a4_t45", "ell_rms", "re_z")}
                  for b in BANDS})


if __name__ == "__main__":
    main()
