"""Digitize the RCF CD350 acoustic-measurement page (cd350_profile_251526.pdf).

The page is monochrome vector art rendered at 300 dpi: one plot frame, SPL on the left axis
(80..120 dB, labels every 10 dB), impedance on the right axis (0..80 ohm), x 100 Hz..20 kHz log.
Two thin black curves, no legend.

Only the SPL trace is published. The second trace maps to 2.4..27 ohm on the printed 0..80 ohm
axis, which conflicts with the datasheet's printed 6.5 ohm minimum impedance; the impedance
scale/identity is unresolved and no impedance magnitude is emitted (see DIGITIZATION_METHOD.md).

Frame and label ladder (300 dpi pixels): x 598 (100 Hz) .. 1915 (20 kHz); y 1141.5 (120 dB) ..
1810 (80 dB). The 5 dB horizontal gridlines sit every ~83.5 px and are masked before tracing.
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
PNG = Path(r"C:/Users/hunte/AppData/Local/Temp/opencode/rcf251526/hi-1.png")
PDF = nc.CACHE / "rcf_cd350" / "cd350_profile_251526.pdf"


def clusters(idx, gap=2):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= gap:
            out[-1].append(i)
        else:
            out.append([i])
    return [(c[0], c[-1]) for c in out]


def main() -> int:
    a = np.asarray(Image.open(PNG).convert("RGB")).astype(int)
    g = a.mean(axis=2)
    h, w = g.shape
    d = g < 170
    rc = d.sum(axis=1)
    cc = d.sum(axis=0)
    top = min(y for y in range(1100, 1200) if rc[y] > w * 0.5)
    bot = max(y for y in range(1750, 1850) if rc[y] > w * 0.5)
    left = min(x for x in range(560, 640) if cc[x] > 600)
    right = max(x for x in range(1880, 1950) if cc[x] > 600)
    grid_rows = [y for y in range(top, bot + 1) if rc[y] > w * 0.5]
    grid_cols = [x for x in range(left, right + 1) if cc[x] > 600]
    print("frame", top, bot, left, right, "grid", len(grid_rows), len(grid_cols))

    mask = g < 110
    for y in grid_rows:
        mask[max(0, y - 2):y + 3, :] = False
    for x in grid_cols:
        mask[:, max(0, x - 2):x + 3] = False
    mask[:top + 2, :] = False
    mask[bot - 1:, :] = False
    mask[:, :left + 2] = False
    mask[:, right - 1:] = False

    x_cal = cd.fit_linear([(left, np.log10(100.0)), (1170, np.log10(1000.0)),
                           (1742, np.log10(10000.0)), (right, np.log10(20000.0))])
    spl_cal = cd.fit_linear([(1141.5, 120.0), (bot, 80.0)])
    z_cal = cd.fit_linear([(1141.5, 80.0), (bot, 0.0)])

    # Per-column assignment: in this chart the SPL trace is always above the second trace, and
    # columns with a single cluster are the low-frequency region where SPL is below the frame
    # floor. Use only columns with two separated clusters, take the upper one as SPL.
    spl_x, spl_y = [], []
    for x in range(left + 3, right - 12):
        idx = np.where(mask[top + 2:bot - 2, x])[0]
        if len(idx) == 0:
            continue
        cl = [(c0 + top + 2, c1 + top + 2) for c0, c1 in clusters(idx)]
        if len(cl) < 2 or (cl[-1][0] - cl[0][1]) < 8:
            continue
        ymid = (cl[0][0] + cl[0][1]) / 2
        if ymid < top + 6:  # frame/legend remnant at the top edge
            continue
        spl_x.append(x)
        spl_y.append(ymid)
    out = {"spl": (spl_x, spl_y)}

    ledger = []
    # Only the SPL trace is published. The second trace maps to 2.4..27 ohm on the printed
    # 0..80 ohm axis, which conflicts with the datasheet's printed 6.5 ohm minimum; the
    # impedance scale/identity is unresolved and no impedance magnitude is emitted.
    for key, cal, quantity, unit, base_unc in (
        ("spl", spl_cal, "SPL_dB", "dB", 0.5),
    ):
        xcol = np.array(out[key][0], float)
        ycol = np.array(out[key][1], float)
        logf = cd.apply_linear(x_cal, xcol)
        val = cd.apply_linear(cal, ycol)
        # Drop the clipped start: keep points from the first column where the SPL trace is
        # clearly above the 80 dB axis floor (the low-frequency tail is below the frame).
        keep = val > 81.0
        logf, val = logf[keep], val[keep]
        order = np.argsort(logf)
        logf, val = logf[order], val[order]
        fmin, fmax = float(10 ** logf.min()), float(10 ** logf.max())
        grid = cd.log_ticks(fmin, fmax, per_decade=12)
        v = np.interp(np.log10(grid), logf, val)
        ds = f"rcf_cd350_{key}"
        rows = [dict(dataset=ds, model="CD350", quantity=quantity, unit=unit,
                     frequency_hz=round(float(f), 3), value=round(float(x), 3), uncertainty=base_unc,
                     evidence_class="digitized_plot",
                     fixture="RCF acoustic-measurement page; SPL 1 W/1 m axis; load/horn not printed")
                for f, x in zip(grid, v)]
        cd.write_csv(OUT / f"{ds}.csv", rows,
                     ["dataset", "model", "quantity", "unit", "frequency_hz", "value", "uncertainty",
                      "evidence_class", "fixture"])
        print(ds, "n", len(rows), "f", round(fmin, 1), "..", round(fmax, 1),
              "value", round(float(v.min()), 2), "..", round(float(v.max()), 2))
        ledger.append({"dataset": ds, "source_pdf": str(PDF.relative_to(nc.RESEARCH)),
                       "source_pdf_sha256": nc.sha256_hex(PDF.read_bytes()),
                       "rendered_png_sha256": nc.sha256_hex(PNG.read_bytes()),
                       "x_cal": f"log10f={x_cal[0]:.6f}+{x_cal[1]:.6f}*px",
                       "y_cal": f"value={cal[0]:.6f}+{cal[1]:.6f}*px",
                       "points": len(rows),
                       "value_range": [round(float(v.min()), 3), round(float(v.max()), 3)],
                       "withheld": "impedance trace: maps to 2.4..27 ohm vs printed 6.5 ohm minimum; unresolved"})
    (OUT / "rcf_cd350_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
