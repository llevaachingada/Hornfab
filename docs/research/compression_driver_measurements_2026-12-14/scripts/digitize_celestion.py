"""Digitize Celestion CDX1-1720 / CDX1-1425 published curve charts.

Each chart is 1000x414 px with a single plot frame (x = 20 Hz..20 kHz, log). Two red traces share
the frame: the upper one is SPL on the left axis and the lower one is impedance magnitude on the
right axis. Axis labels are printed but not extractable, so the frame and the tick ladder printed in
MEASUREMENT_CONDITIONS.md are the calibration.

The 1425 PWT chart prints its SPL axis 40 dB above the other three sheets (90..160 dB instead of
50..120 dB); that offset is recorded, not removed, and PWT SPL must not be compared with horn SPL.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chartdigit as cd  # noqa: E402
import netcache as nc  # noqa: E402

OUT = nc.RESEARCH / "data" / "digitized"

CHARTS = [
    # dataset, file, model, condition, spl_axis (bottom, top), note
    ("celestion_cdx1_1720_pwt", "celestion_cdx1_1720/CDX1-1720_PWT_curve-1.jpg", "CDX1-1720",
     "PWT", (50.0, 120.0), ""),
    ("celestion_cdx1_1720_horn", "celestion_cdx1_1720/CDX1-1720_curve-1.jpg", "CDX1-1720",
     "horn (model not printed)", (50.0, 120.0), ""),
    ("celestion_cdx1_1425_pwt", "celestion_cdx1_1425/CDX1-1425_PWT_curve-1.jpg", "CDX1-1425",
     "PWT", (90.0, 160.0), "SPL axis printed 40 dB above the horn sheets; absolute level not comparable"),
    ("celestion_cdx1_1425_horn", "celestion_cdx1_1425/CDX1-1425_curve-1.jpg", "CDX1-1425",
     "horn (model not printed)", (50.0, 120.0), ""),
]


def clusters(idx, gap=2):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= gap:
            out[-1].append(i)
        else:
            out.append([i])
    return [(c[0], c[-1]) for c in out]


def frame(a, left_hint=72, right_hint=927, top_hint=34, bot_hint=375):
    g = a.mean(axis=2)
    d = g < 160
    rc = d.sum(axis=1)
    cc = d.sum(axis=0)
    rows = [i for i in range(a.shape[0]) if rc[i] > a.shape[1] * 0.5]
    cols = [i for i in range(a.shape[1]) if cc[i] > a.shape[0] * 0.5]
    top = rows[0] if rows else top_hint
    bot = rows[-1] if rows else bot_hint
    left = cols[0] if cols else left_hint
    right = cols[-1] if cols else right_hint
    return top, bot, left, right


def track_pair(columns, top, bot):
    """Track SPL (upper) and impedance (lower) traces through per-column red clusters."""
    xs = sorted(columns)
    if not xs:
        return np.array([]), np.array([]), np.array([]), np.array([])
    # seed: first column with two clusters at least 8 px apart
    sp = None
    zp = None
    spl_x, spl_y, z_x, z_y = [], [], [], []
    state = {"spl": None, "z": None, "spl_slope": 0.0, "z_slope": 0.0, "spl_x": None, "z_x": None}
    for x in xs:
        cl = columns[x]
        mids = [((c0 + c1) / 2, c1 - c0 + 1) for c0, c1 in cl]
        if state["spl"] is None or state["z"] is None:
            if len(mids) >= 2 and (cl[-1][0] - cl[0][1]) >= 8:
                state["spl"] = mids[0][0]
                state["z"] = mids[-1][0]
                state["spl_x"] = state["z_x"] = x
                spl_x.append(x); spl_y.append(state["spl"])
                z_x.append(x); z_y.append(state["z"])
            continue
        dx = x - state["spl_x"]
        used = set()
        for key, xlist, ylist in (("spl", spl_x, spl_y), ("z", z_x, z_y)):
            pred = state[key] + state[key + "_slope"] * dx
            tol = 7.0 + 0.8 * max(1, dx)
            cand = [i for i, (m, w) in enumerate(mids) if i not in used and abs(m - pred) <= tol]
            if not cand:
                continue
            # prefer the cluster closest to the prediction; ties resolved by position
            best = min(cand, key=lambda i: abs(mids[i][0] - pred))
            used.add(best)
            new_y = mids[best][0]
            if dx > 0:
                inst = (new_y - state[key]) / dx
                state[key + "_slope"] = 0.75 * state[key + "_slope"] + 0.25 * max(-1.2, min(1.2, inst))
            state[key] = new_y
            state[key + "_x"] = x
            xlist.append(x)
            ylist.append(new_y)
        # keep slope clocks aligned for the next column
        if used:
            state["spl_x"] = state["z_x"] = x
    return (np.array(spl_x, float), np.array(spl_y, float),
            np.array(z_x, float), np.array(z_y, float))


def digitize(dataset, rel, model, condition, spl_axis, note):
    path = nc.CACHE / rel
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    top, bot, left, right = frame(a)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r - g > 28) & (r - b > 28) & (r > 120)
    red[:top + 2, :] = False
    red[bot - 1:, :] = False
    red[:, :left + 2] = False
    red[:, right - 1:] = False
    columns = {}
    for x in range(left + 3, right - 3):
        idx = np.where(red[top + 2:bot - 2, x])[0]
        if len(idx) == 0:
            continue
        cl = [(c0 + top + 2, c1 + top + 2) for c0, c1 in clusters(idx) if (c1 - c0) >= 0]
        if cl:
            columns[x] = cl
    sx, sy, zx, zy = track_pair(columns, top, bot)
    if len(sx) < 40 or len(zx) < 40:
        raise SystemExit(f"{dataset}: traces too short spl={len(sx)} z={len(zx)}")

    x_cal = cd.fit_linear([(left, np.log10(20.0)), (right, np.log10(20000.0))])
    spl_cal = cd.fit_linear([(bot, spl_axis[0]), (top, spl_axis[1])])
    z_cal = cd.fit_linear([(bot, 0.0), (top, 70.0)])

    def sample(xs, ys, cal):
        logf = cd.apply_linear(x_cal, xs)
        vals = cd.apply_linear(cal, ys)
        order = np.argsort(logf)
        logf, vals = logf[order], vals[order]
        # Only report the span the trace actually covers; do not extrapolate flat tails.
        fmin, fmax = float(10 ** logf.min()), float(10 ** logf.max())
        grid = cd.log_ticks(fmin, fmax, per_decade=12)
        v = np.interp(np.log10(grid), logf, vals)
        return grid, v

    f_spl, v_spl = sample(sx, sy, spl_cal)
    f_z, v_z = sample(zx, zy, z_cal)
    rows = []
    for f, v in zip(f_spl, v_spl):
        rows.append(dict(dataset=dataset + "_spl", model=model, quantity="SPL_dB", unit="dB",
                         frequency_hz=round(float(f), 3), value=round(float(v), 3), uncertainty=0.8,
                         evidence_class="digitized_plot",
                         fixture=f"Celestion published {condition} chart; see MEASUREMENT_CONDITIONS.md"))
    cd.write_csv(OUT / f"{dataset}_spl.csv", rows,
                 ["dataset", "model", "quantity", "unit", "frequency_hz", "value", "uncertainty",
                  "evidence_class", "fixture"])
    rows = []
    for f, v in zip(f_z, v_z):
        rows.append(dict(dataset=dataset + "_z", model=model, quantity="impedance_ohm_magnitude",
                         unit="ohm", frequency_hz=round(float(f), 3), value=round(float(v), 3),
                         uncertainty=round(0.4 + 0.03 * v, 3), evidence_class="digitized_plot",
                         fixture=f"Celestion published {condition} chart; right axis 0-70 ohm"))
    cd.write_csv(OUT / f"{dataset}_z.csv", rows,
                 ["dataset", "model", "quantity", "unit", "frequency_hz", "value", "uncertainty",
                  "evidence_class", "fixture"])
    print(dataset, "spl", len(rows), "range", round(float(v_spl.min()), 1), round(float(v_spl.max()), 1),
          "| z", round(float(v_z.min()), 2), round(float(v_z.max()), 2))
    return {
        "dataset": dataset, "source_image": str(path.relative_to(nc.RESEARCH)),
        "source_sha256": nc.sha256_hex(path.read_bytes()),
        "model": model, "condition": condition, "note": note,
        "frame": [top, bot, left, right],
        "x_cal": f"log10f={x_cal[0]:.6f}+{x_cal[1]:.6f}*px",
        "spl_cal": f"dB={spl_cal[0]:.6f}+{spl_cal[1]:.6f}*px",
        "z_cal": f"ohm={z_cal[0]:.6f}+{z_cal[1]:.6f}*px",
        "spl_range_db": [round(float(v_spl.min()), 2), round(float(v_spl.max()), 2)],
        "z_range_ohm": [round(float(v_z.min()), 2), round(float(v_z.max()), 2)],
    }


def main() -> int:
    ledger = [digitize(*c) for c in CHARTS]
    (OUT / "celestion_digitization_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
