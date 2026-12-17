"""Digitize FaitalPRO curve PDFs (frequency response + impedance) using exact text-bbox ticks.

The PDFs are vector graphics. We render at 300 dpi, calibrate both axes from the printed tick
labels extracted with pdftotext -bbox-layout, and trace the coloured curve pixels. Measurement
conditions: manufacturer datasheet curves; the horn/load condition is not printed on the curve
sheet and is therefore recorded as unspecified (magnitude evidence only).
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
import pdfutil  # noqa: E402

DPI = 300
SCALE = DPI / 72.0
MODELS = {
    "HF108": "faitalpro_hf108/HF108_curves_8.pdf",
    "HF1440": "faitalpro_hf1440/HF1440_curves_8.pdf",
    "HF146": "faitalpro_hf146/HF146_curves_16.pdf",
}


def parse_num(tok: str) -> float | None:
    t = tok.strip().upper().replace(",", ".")
    if t.endswith("K"):
        base = t[:-1]
        try:
            return float(base) * 1000.0
        except ValueError:
            return None
    try:
        return float(t)
    except ValueError:
        return None


def main() -> int:
    out_dir = nc.RESEARCH / "data" / "digitized"
    ledger = []
    for model, rel in MODELS.items():
        pdf = nc.CACHE / rel
        tmp = Path(r"C:/Users/hunte/AppData/Local/Temp/opencode/faital_bbox.html")
        boxes = pdfutil.text_boxes(pdf, tmp)
        # Frequency tick labels (K suffix) shared by both plots; match x positions per plot row band
        freq_words = []
        for x0, y0, x1, y1, tx in boxes:
            val = parse_num(tx)
            if val is None:
                continue
            if val in (200.0, 500.0, 1000.0, 2000.0, 5000.0, 10000.0, 20000.0) and 405 < y0 < 450:
                freq_words.append((val, (x0 + x1) / 2))
        # FR y labels: 20..120 dB in left column around y 130..445
        fr_y = []
        imp_y = []
        for x0, y0, x1, y1, tx in boxes:
            val = parse_num(tx)
            if val is None:
                continue
            if x1 < 72 and 130 < y0 < 445 and val >= 20 and val <= 130:
                fr_y.append((val, (y0 + y1) / 2))
            if x1 < 72 and 445 < y0 < 790 and val >= 0 and val <= 200:
                imp_y.append((val, (y0 + y1) / 2))
        if not (len(freq_words) >= 4 and len(fr_y) >= 4 and len(imp_y) >= 3):
            print(model, "calibration labels missing", len(freq_words), len(fr_y), len(imp_y))
            continue
        # x calibration in PDF points -> log10(f); convert to pixels via scale
        x_cal_pt = cd.fit_linear([(c * SCALE, np.log10(v)) for v, c in freq_words])
        fr_cal_pt = cd.fit_linear([(c * SCALE, v) for v, c in fr_y])
        imp_cal_pt = cd.fit_linear([(c * SCALE, v) for v, c in imp_y])
        x_cal = (x_cal_pt[0], x_cal_pt[1])
        fr_cal = fr_cal_pt
        imp_cal = imp_cal_pt

        png = pdfutil.render_png(pdf, Path(r"C:/Users/hunte/AppData/Local/Temp/opencode/faital_render") / model / "page",
                                 dpi=DPI)[0]
        arr = np.asarray(Image.open(png).convert("RGB")).astype(int)
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
        blue = (b > 140) & (b - r > 70) & (b - g > 40)
        # plot rectangles from axis extremes (in pixels)
        def px(cal, value):
            a, bb = cal
            return (value - a) / bb

        x_lo = int(round(px(x_cal, np.log10(200.0))))
        x_hi = int(round(px(x_cal, np.log10(20000.0))))
        fr_top = int(round(px(fr_cal, 120.0)))
        fr_bot = int(round(px(fr_cal, 20.0)))
        imp_top = int(round(px(imp_cal, 150.0)))
        imp_bot = int(round(px(imp_cal, 0.0)))
        # sanity check frame: plot width should be ~1250 px at 300 dpi
        print(model, "FR rect", x_lo, x_hi, fr_top, fr_bot, "IMP rect", imp_top, imp_bot)

        for kind, top, bot, cal, fname in (
            ("spl", fr_top, fr_bot, fr_cal, f"{model.lower()}_fr_digitized.csv"),
            ("impedance", imp_top, imp_bot, imp_cal, f"{model.lower()}_z_digitized.csv"),
        ):
            xcol, ycen, wid = cd.trace_trace(blue, x_lo, x_hi, min(top, bot), max(top, bot))
            if len(xcol) < 50:
                print("  no trace", kind, len(xcol))
                continue
            logf = cd.apply_linear(x_cal, xcol)
            freq = 10 ** logf
            value = cd.apply_linear(cal, ycen)
            grid = cd.log_ticks(max(freq.min(), 200.0), min(freq.max(), 20000.0), per_decade=12)
            vals = np.interp(np.log10(grid), np.log10(freq), value)
            # uncertainty: +/- half line thickness converted to y units plus 0.25 dB/axis rounding
            slope_y = abs(cal[1]) if cal[1] else None
            line_px = float(np.median(wid))
            if kind == "spl":
                unc = 0.5 * line_px * slope_y + 0.25
            else:
                unc = 0.5 * line_px * slope_y + (0.5 * max(1.0, 0.005 * abs(float(np.median(vals)))))
            rows = [
                {
                    "dataset": f"faitalpro_{model.lower()}_{kind}",
                    "model": model,
                    "quantity": "SPL_dB" if kind == "spl" else "impedance_ohm_magnitude",
                    "unit": "dB" if kind == "spl" else "ohm",
                    "frequency_hz": round(float(f), 3),
                    "value": round(float(v), 3),
                    "uncertainty": round(float(unc), 3),
                    "evidence_class": "digitized_plot_vector",
                    "fixture": "FaitalPRO datasheet curve sheet; measurement load/horn condition not printed",
                }
                for f, v in zip(grid, vals)
            ]
            cd.write_csv(out_dir / fname, rows, ["dataset", "model", "quantity", "unit", "frequency_hz",
                                                 "value", "uncertainty", "evidence_class", "fixture"])
            ledger.append({
                "dataset": f"faitalpro_{model.lower()}_{kind}", "file": fname,
                "source_pdf": rel, "source_png_page_sha": nc.sha256_hex(png.read_bytes()),
                "points": len(rows), "x_cal": f"log10f={x_cal[0]:.6f}+{x_cal[1]:.6f}*px",
                "y_cal": f"value={cal[0]:.6f}+{cal[1]:.6f}*px",
                "value_range": [float(vals.min()), float(vals.max())],
            })
            print("  wrote", fname, len(rows), "range", round(float(vals.min()), 1), round(float(vals.max()), 1))
    out = nc.RESEARCH / "data" / "digitized" / "faital_digitization_ledger.json"
    out.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
