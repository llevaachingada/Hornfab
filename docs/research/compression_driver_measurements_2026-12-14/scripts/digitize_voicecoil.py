"""Digitize Voice Coil Test Bench figures (B&C DH450-8, BMS 5530ND).

Evidence class: independent laboratory measurement charts (Vance Dickason, Voice Coil).
Axes are calibrated from the printed frame and tick labels; the coloured curves are traced with
gridline masking and continuity tracking. Uncertainty is the line-thickness/axis-reading bound
plus a conservative reading allowance; see DIGITIZATION_METHOD.md.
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


def groups(idx, gap):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= gap:
            out[-1].append(i)
        else:
            out.append([i])
    return out


def frame_and_grid(a: np.ndarray):
    h, w, _ = a.shape
    gray = a.mean(axis=2)
    dark = gray < 150
    rc = dark.sum(axis=1)
    cc = dark.sum(axis=0)
    rows = [i for i in range(h) if rc[i] > w * 0.45]
    cols = [i for i in range(w) if cc[i] > h * 0.35]
    top, bot, left, right = rows[0], rows[-1], cols[0], cols[-1]
    grid_rows = set()
    row_idx = [y for y in range(top + 2, bot - 1) if rc[y] > (right - left) * 0.5]
    for g in groups(row_idx, 3):
        lo, hi = g[0], g[-1]
        if hi - lo < 12:
            grid_rows.update(range(lo - 2, hi + 3))
    grid_cols = set()
    col_idx = [x for x in range(left + 2, right - 1) if cc[x] > (bot - top) * 0.5]
    for g in groups(col_idx, 3):
        lo, hi = g[0], g[-1]
        if hi - lo < 12:
            grid_cols.update(range(lo - 2, hi + 3))
    return top, bot, left, right, grid_rows, grid_cols


def clusters_per_column(mask: np.ndarray, left: int, right: int, top: int, bot: int):
    out = {}
    for x in range(left + 2, right - 2):
        idx = np.where(mask[top + 2:bot - 1, x])[0]
        if len(idx) == 0:
            continue
        cl = [(g[0] + top + 2, g[-1] + top + 2) for g in groups(idx, 2) if len(g) >= 1]
        out[x] = cl
    return out


def track_curve(clusters: dict[int, list[tuple[int, int]]], start_pick, max_jump=12.0, smooth=0.0):
    """Gap-aware greedy tracking of the most continuous curve through column clusters."""
    xs = sorted(clusters)
    if not xs:
        return np.array([]), np.array([])
    y = None
    slope = 0.0
    last_x = None
    path_x, path_y = [], []
    for x in xs:
        cands = [((c0 + c1) / 2, c1 - c0 + 1) for c0, c1 in clusters[x]]
        if not cands:
            continue
        if y is None:
            best = min(cands, key=lambda t: abs(t[0] - start_pick))
            if abs(best[0] - start_pick) > 40:
                continue
            y = best[0]
            last_x = x
            path_x.append(x); path_y.append(y)
            continue
        dx = x - last_x
        pred = y + slope * dx
        tol = max_jump + 1.5 * dx
        near = [c for c in cands if abs(c[0] - pred) <= tol]
        if not near:
            continue
        best = min(near, key=lambda t: abs(t[0] - pred))
        new_y = best[0]
        if dx > 0:
            inst = (new_y - y) / dx
            slope = 0.7 * slope + 0.3 * max(-1.5, min(1.5, inst))
        y = new_y if smooth <= 0 else (1 - smooth) * new_y + smooth * y
        last_x = x
        path_x.append(x); path_y.append(y)
    return np.array(path_x, dtype=float), np.array(path_y, dtype=float)


def bottom_labels(a, top, bot, left, right, thr=130):
    dark = a.mean(axis=2) < thr
    bm = dark[bot + 2: bot + 42, :]
    col = bm.sum(axis=0)
    idx = np.where(col > 0)[0]
    return [(g[0], g[-1]) for g in groups(idx, 10) if g[-1] - g[0] >= 8 and g[0] >= left - 25 and g[-1] <= right + 25]


def left_labels(a, top, bot, left, right, thr=130):
    dark = a.mean(axis=2) < thr
    lm = dark[:, max(0, left - 48): left - 3]
    row = lm.sum(axis=1)
    idx = np.where(row > 0)[0]
    out = []
    for g in groups(idx, 5):
        if g[-1] - g[0] >= 8 and top - 15 <= g[0] <= bot + 15:
            out.append(((g[0] + g[-1]) / 2))
    return out


def fine_spl(path: Path, dataset: str, model: str, tick_values: list[float]):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    top, bot, left, right, gres, gces = frame_and_grid(a)
    gray = a.mean(axis=2)
    mask = gray < 120
    for r in gres:
        if 0 <= r < mask.shape[0]:
            mask[r, :] = False
    for c in gces:
        if 0 <= c < mask.shape[1]:
            mask[:, c] = False
    # mask corner logos in the top 65 px (brand marks, not data)
    mask[top:top + 62, :left + 220] = False
    mask[top:top + 62, right - 220:] = False
    cl = clusters_per_column(mask, left, right, top, bot)
    # start from the first columns that carry a candidate (logos are masked out)
    xs = sorted(cl)
    start = None
    for x in xs:
        if cl[x]:
            start = float(np.median([(c0 + c1) / 2 for c0, c1 in cl[x]]))
            break
    if start is None:
        raise SystemExit(f"{dataset}: no trace pixels found")
    xcol, ycol = track_curve(cl, start, max_jump=10.0)
    # calibration x from bottom labels
    labs = bottom_labels(a, top, bot, left, right)
    centers = [(g0 + g1) / 2 for g0, g1 in labs]
    if len(centers) != len(tick_values):
        raise SystemExit(f"{dataset}: expected {len(tick_values)} x labels, found {len(centers)}: {centers}")
    cal_x = cd.fit_linear([(c, np.log10(v)) for c, v in zip(centers, tick_values)])
    # calibrate y: top frame = max label, bottom frame = min label (60..120 dB for FINE R+D)
    y_top_val, y_bot_val = 120.0, 60.0
    cal_y = cd.fit_linear([(top, y_top_val), (bot, y_bot_val)])
    logf = cd.apply_linear(cal_x, xcol)
    freq = 10 ** logf
    spl = cd.apply_linear(cal_y, ycol)
    order = np.argsort(freq)
    freq, spl = freq[order], spl[order]
    # limit to declared tick range
    lohz, hihz = min(tick_values), max(tick_values)
    grid = cd.log_ticks(lohz, hihz, per_decade=12)
    vals = np.interp(np.log10(grid), np.log10(freq), spl)
    unc = 0.6
    rows = [dict(dataset=dataset, model=model, quantity="SPL_dB", unit="dB",
                 frequency_hz=round(float(f), 3), value=round(float(v), 3), uncertainty=unc,
                 evidence_class="digitized_plot",
                 fixture="Voice Coil Test Bench (free-air + named horn; see MEASUREMENT_CONDITIONS.md)")
            for f, v in zip(grid, vals)]
    cd.write_csv(OUT / f"{dataset}.csv", rows,
                 ["dataset", "model", "quantity", "unit", "frequency_hz", "value", "uncertainty",
                  "evidence_class", "fixture"])
    print(dataset, "points", len(rows), "min", round(float(vals.min()), 1), "at",
          round(float(grid[vals.argmin()]), 0), "max", round(float(vals.max()), 1), "at",
          round(float(grid[vals.argmax()]), 0))
    return {
        "dataset": dataset, "file": f"{dataset}.csv", "source_image": str(path.relative_to(nc.RESEARCH)),
        "source_sha256": nc.sha256_hex(path.read_bytes()),
        "x_cal": f"log10f={cal_x[0]:.6f}+{cal_x[1]:.6f}*px",
        "y_cal": f"dB={cal_y[0]:.6f}+{cal_y[1]:.6f}*px",
        "points": len(rows),
        "min_db": round(float(vals.min()), 2), "min_at_hz": round(float(grid[vals.argmin()]), 1),
        "max_db": round(float(vals.max()), 2), "max_at_hz": round(float(grid[vals.argmax()]), 1),
    }


def lms_impedance(path: Path, dataset: str, model: str, x_lo_hz: float, x_hi_hz: float, y_values: list[float]):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    top, bot, left, right, gres, gces = frame_and_grid(a)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gray = a.mean(axis=2)
    sat = np.max(a, axis=2) - np.min(a, axis=2)
    # black solid (loaded) curve: dark & neutral; blue curve: dark blue. Keep inside frame.
    black = (gray < 85) & (sat < 35)
    blue = (b - r > 35) & (b > 80) & (b - g > 15) & (gray < 190)
    # Anti-aliased edges of the blue trace can still pass the neutral test (sat < 35). Remove any
    # pixel that carries a blue cast; true neutral black has b-r ~ 0, so no dilation is needed.
    black &= ~((b - r > 8) & (b - g > 2))
    black[bot - 75:, right - 150:] = False  # LMS logo watermark, not a curve
    blue[bot - 75:, right - 150:] = False
    for m in (black, blue):
        for rr in gres:
            if 0 <= rr < m.shape[0]:
                m[rr, :] = False
        for cc in gces:
            if 0 <= cc < m.shape[1]:
                m[:, cc] = False
        m[:top + 2, :] = False; m[bot - 1:, :] = False
        m[:, :left + 2] = False; m[:, right - 1:] = False
    # y calibration from left labels (log ohm)
    centers = left_labels(a, top, bot, left, right, thr=150)
    if len(centers) != len(y_values):
        raise SystemExit(f"{dataset}: expected {len(y_values)} y labels, found {len(centers)}: {centers}")
    cal_y = cd.fit_linear([(c, np.log10(v)) for c, v in zip(sorted(centers), sorted(y_values, reverse=True))])
    cal_x = cd.fit_linear([(left, np.log10(x_lo_hz)), (right, np.log10(x_hi_hz))])
    ledger = []
    for name, mask in (("loaded_or_solid", black), ("free_or_blue", blue)):
        # Per-column vertical midrange of all pixels of that colour. The curves are single
        # traces of one colour each, so this is robust at steep segments and crossings; the
        # article's printed extrema (loaded minimum, free-air resonance) are the validation
        # anchors. See DIGITIZATION_METHOD.md for the accepted uncertainty.
        xs, ys, spans = [], [], []
        for x in range(left + 3, right - 3):
            idx = np.where(mask[top + 2:bot - 2, x])[0]
            if len(idx) == 0:
                continue
            xs.append(x)
            ys.append((idx.min() + idx.max()) / 2 + top + 2)
            spans.append(float(idx.max() - idx.min() + 1))
        if len(xs) < 30:
            continue
        xcol = np.array(xs, dtype=float)
        ycol = np.array(ys, dtype=float)
        logf = cd.apply_linear(cal_x, xcol)
        logo = cd.apply_linear(cal_y, ycol)
        order = np.argsort(logf)
        logf, logo = logf[order], logo[order]
        span_sorted = np.array(spans, dtype=float)[order]
        grid = cd.log_ticks(10.0, x_hi_hz, per_decade=12)
        z = 10 ** np.interp(np.log10(grid), logf, logo)
        span_r = np.interp(np.log10(grid), logf, span_sorted)
        dec_per_px = abs(cal_y[1])
        unc = [round(0.3 + (10 ** (dec_per_px * max(0.0, s - 2.0) / 2) - 1) * v, 3)
               for v, s in zip(z, span_r)]
        ds = f"{dataset}_{name}"
        rows = [dict(dataset=ds, model=model, quantity="impedance_ohm_magnitude", unit="ohm",
                     frequency_hz=round(float(f), 3), value=round(float(v), 3), uncertainty=u,
                     evidence_class="digitized_plot",
                     fixture="Voice Coil Test Bench; loaded = on named horn; free = without horn")
                for f, v, u in zip(grid, z, unc)]
        cd.write_csv(OUT / f"{ds}.csv", rows,
                     ["dataset", "model", "quantity", "unit", "frequency_hz", "value", "uncertainty",
                      "evidence_class", "fixture"])
        print(ds, "points", len(rows), "min", round(float(z.min()), 2), "at", round(float(grid[z.argmin()]), 0),
              "max", round(float(z.max()), 2), "at", round(float(grid[z.argmax()]), 0))
        ledger.append({
            "dataset": ds, "file": f"{ds}.csv", "source_image": str(path.relative_to(nc.RESEARCH)),
            "source_sha256": nc.sha256_hex(path.read_bytes()),
            "x_cal": f"log10f={cal_x[0]:.6f}+{cal_x[1]:.6f}*px",
            "y_cal": f"log10ohm={cal_y[0]:.6f}+{cal_y[1]:.6f}*px",
            "points": len(rows),
            "min_ohm": round(float(z.min()), 3),
            "min_at_hz": round(float(grid[z.argmin()]), 1),
            "max_ohm": round(float(z.max()), 3),
            "max_at_hz": round(float(grid[z.argmax()]), 1),
        })
    return ledger


def main() -> int:
    base = nc.CACHE / "audioxpress_bcdh450"
    bms = nc.CACHE / "audioxpress_bms5530nd"
    ledger = []
    ledger.append(fine_spl(base / "20241111070131_Figure4-BCSpeakers-DH450-8-driver.jpg",
                           "bcdh450_voicecoil_onaxis_fr", "DH450-8",
                           [500, 1000, 2000, 5000, 10000]))
    ledger.append(fine_spl(bms / "20200225174148_Figure2-BMS-5530.png",
                           "bms5530nd_voicecoil_onaxis_fr", "5530ND",
                           [500, 1000, 2000, 5000, 10000, 20000]))
    ledger.extend(lms_impedance(base / "20241111070110_Figure3-BCSpeakers-DH450-8-driver.jpg",
                                "bcdh450_voicecoil_impedance", "DH450-8", 10.0, 40000.0,
                                [200, 100, 50, 20, 10, 5, 2, 1]))
    ledger.extend(lms_impedance(bms / "20200225174147_Figure1-BMS-5530.png",
                                "bms5530nd_voicecoil_impedance", "5530ND", 10.0, 20000.0,
                                [100, 50, 20, 10, 5, 2, 1]))
    (OUT / "voicecoil_digitization_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
