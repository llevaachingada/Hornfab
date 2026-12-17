"""Constancy profile: split the judged W1 band at its geometric centre and compare the mean
-6 dB width of the low and high halves (CPU, read-only).

The owner rule requires ONE constant angle, not merely a mean inside 75-85 / 45-55. The official
W1 statistic is the RMS about the log-frequency mean; this diagnostic adds the sign and size of any
slow low-to-high drift that an RMS alone hides. It is a diagnostic, not a new threshold.

Output: data/constancy_profile.csv
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"

import sys
sys.path.insert(0, str(ROOT))
from hornlab_search.metrics.home_measurement import HOME_POLICY_V1, measure_home  # noqa: E402

CANDIDATES = [
    ("e914", "runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736"),
    ("0e53", "runs/20261211T144842Z-screen-f95f7c/designs/0e53d881a4a2"),
    ("4086_verify", "runs/20261211T144842Z-screen-f95f7c/verify/designs/4086770a3c43"),
    ("5f97_verify", "runs/20261211T144842Z-screen-f95f7c/verify/designs/5f97d52b0b2d"),
    ("570c", "runs/20261116T145634Z-screen-e4c778/verify/designs/570c5fce85a0"),
    ("4b1c", "runs/20261116T093400Z-screen-56681d/verify/designs/4b1ce3e8b146"),
    ("34c1", "runs/20261201T002755Z-screen-4fbb0f/designs/34c1edbce8ec"),
    ("0998", "runs/20261203T023110Z-screen-a1df06/verify/designs/099892745abd"),
    ("9dbd", "runs/20261212T033943Z-screen-e1d1be/designs/9dbd798a252a"),
    ("11f1", "runs/20261212T033943Z-screen-e1d1be/designs/11f1bdb1a69f"),
    ("0bd4", "runs/20261212T033943Z-screen-e1d1be/designs/0bd4e9795ca3"),
    ("b867", "runs/20261212T033943Z-screen-e1d1be/verify/designs/b8675f98dee6"),
]


def half_means(plane):
    freqs = list(plane.bin_freqs_hz)
    widths = list(plane.bin_widths_deg)
    lo, hi = plane.band_lo_hz, plane.band_hi_hz
    mid = math.sqrt(lo * hi)
    lows = [w for f, w in zip(freqs, widths) if w is not None and lo <= f < mid]
    highs = [w for f, w in zip(freqs, widths) if w is not None and mid <= f <= hi]
    ml = sum(lows) / len(lows) if lows else None
    mh = sum(highs) / len(highs) if highs else None
    return ml, mh, len(lows), len(highs)


def main():
    rows = []
    for label, rel in CANDIDATES:
        p = ROOT / rel / "response.npz"
        try:
            z = np.load(p, allow_pickle=False)
            m = measure_home(
                h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
                v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                policy=HOME_POLICY_V1,
            )
        except Exception as exc:
            rows.append({"label": label, "status": "error", "reason": repr(exc)[:120]})
            continue
        row = {
            "label": label,
            "status": m.status,
            "h_mean_deg": m.h.mean.value if m.h.mean.value is not None else None,
            "h_rms_deg": m.h.rms.value if m.h.rms.value is not None else None,
            "v_mean_deg": m.v.mean.value if m.v.mean.value is not None else None,
            "v_rms_deg": m.v.rms.value if m.v.rms.value is not None else None,
            "h_largest_residual_deg": m.h.largest_abs_residual.value if m.h.largest_abs_residual.value is not None else None,
            "v_largest_residual_deg": m.v.largest_abs_residual.value if m.v.largest_abs_residual.value is not None else None,
        }
        for plane, tag in ((m.h, "h"), (m.v, "v")):
            ml, mh, nl, nh = half_means(plane)
            row[f"{tag}_low_half_mean_deg"] = ml
            row[f"{tag}_high_half_mean_deg"] = mh
            row[f"{tag}_drift_deg"] = (mh - ml) if (ml is not None and mh is not None) else None
            row[f"{tag}_n_low"] = nl
            row[f"{tag}_n_high"] = nh
        rows.append(row)

    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with (DATA / "constancy_profile.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r.get("status") == "valid":
            print(f"{r['label']:11s} H {r['h_mean_deg']:6.2f} rms {r['h_rms_deg']:4.2f} "
                  f"drift {r['h_drift_deg']:+5.2f} (max res {r['h_largest_residual_deg']:4.2f}) | "
                  f"V {r['v_mean_deg']:6.2f} rms {r['v_rms_deg']:4.2f} drift {r['v_drift_deg']:+5.2f} "
                  f"(max res {r['v_largest_residual_deg']:4.2f})")
        else:
            print(r["label"], r.get("status"), r.get("reason"))


if __name__ == "__main__":
    main()
