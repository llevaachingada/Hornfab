"""Digitize PRV D290Py-B published curves (frequency response and impedance).

The PRV sheets are raster PNGs. Axis calibration comes from the printed tick labels, whose
centres were measured from the pixels and checked by an independent vision pass:

  frequency response : y 120/106/92/78/64/50 dB, x 200/500/1k/2k/5k/10k/20k
  impedance          : y 25/20/15/10/5/0 ohm, x 5/10/20/50/100/200/500/1k/2k/5k/10k/20k

The orange trace is isolated as the largest connected orange component (the smaller orange
components are the PRV watermark letters). The response sheet states "Measured at 2.83 V/1m";
the impedance sheet states "on WGP14-25 S" (waveguide). The absolute SPL is therefore tied to
that small waveguide, not to a PWT or a large horn.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chartdigit as cd  # noqa: E402
import netcache as nc  # noqa: E402

OUT = nc.RESEARCH / "data" / "digitized"


def orange_mask(a: np.ndarray) -> np.ndarray:
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 170) & (g > 80) & (g < 200) & (b < 110) & (r - b > 80)


def trace_component(mask: np.ndarray) -> np.ndarray:
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    if n == 0:
        raise SystemExit("no orange component")
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    big = int(np.argmax(sizes)) + 1
    return lab == big


def columns_of(mask: np.ndarray, left: int, right: int):
    xs, ys, spans = [], [], []
    for x in range(left + 2, right - 2):
        idx = np.where(mask[:, x])[0]
        if len(idx) == 0:
            continue
        xs.append(x)
        ys.append((idx.min() + idx.max()) / 2)
        spans.append(float(idx.max() - idx.min() + 1))
    return np.array(xs, float), np.array(ys, float), np.array(spans, float)


def run(name: str, file: str, quantity: str, unit: str, x_labels: list[float], x_centers: list[float],
        y_labels: list[float], y_centers: list[float], unc_per_px: float, base_unc: float, fixture: str):
    path = nc.CACHE / "prv_d290pyb" / file
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    mask = trace_component(orange_mask(a))
    xs, ys, spans = columns_of(mask, 0, a.shape[1])
    x_cal = cd.fit_linear([(c, np.log10(v)) for v, c in zip(x_labels, x_centers)])
    y_cal = cd.fit_linear([(c, v) for v, c in zip(y_labels, y_centers)])
    logf = cd.apply_linear(x_cal, xs)
    val = cd.apply_linear(y_cal, ys)
    order = np.argsort(logf)
    logf, val, spans = logf[order], val[order], spans[order]
    grid = cd.log_ticks(float(10 ** logf.min()), float(10 ** logf.max()), per_decade=12)
    vals = np.interp(np.log10(grid), logf, val)
    span_r = np.interp(np.log10(grid), logf, spans)
    rows = []
    for f, v, s in zip(grid, vals, span_r):
        u = round(base_unc + unc_per_px * max(0.0, s - 2.0), 3)
        rows.append(dict(dataset=f"prv_d290pyb_{name}", model="D290Py-B", quantity=quantity, unit=unit,
                         frequency_hz=round(float(f), 3), value=round(float(v), 3), uncertainty=u,
                         evidence_class="digitized_plot", fixture=fixture))
    fname = f"prv_d290pyb_{name}.csv"
    cd.write_csv(OUT / fname, rows, ["dataset", "model", "quantity", "unit", "frequency_hz", "value",
                                     "uncertainty", "evidence_class", "fixture"])
    print(fname, "n", len(rows), "f", round(float(grid[0]), 1), "..", round(float(grid[-1]), 1),
          "value", round(float(vals.min()), 2), "..", round(float(vals.max()), 2))
    return {
        "dataset": f"prv_d290pyb_{name}", "file": fname,
        "source_image": str(path.relative_to(nc.RESEARCH)),
        "source_sha256": nc.sha256_hex(path.read_bytes()),
        "x_cal": f"log10f={x_cal[0]:.6f}+{x_cal[1]:.6f}*px",
        "y_cal": f"value={y_cal[0]:.6f}+{y_cal[1]:.6f}*px",
        "value_range": [round(float(vals.min()), 3), round(float(vals.max()), 3)],
        "frequency_range_hz": [round(float(grid[0]), 1), round(float(grid[-1]), 1)],
    }


def main() -> int:
    ledger = []
    ledger.append(run(
        "fr", "PRV-Audio-D290Py-B-Frequency-Response.png", "SPL_dB", "dB",
        [200, 500, 1000, 2000, 5000, 10000, 20000],
        [117.0, 280.5, 400.0, 519.0, 676.5, 797.5, 916.0],
        [120, 106, 92, 78, 64, 50],
        [44.0, 148.5, 253.0, 356.5, 461.0, 565.0],
        unc_per_px=0.12, base_unc=0.4,
        fixture="PRV frequency-response sheet, 2.83 V/1 m on WGP14-25 waveguide",
    ))
    ledger.append(run(
        "z", "PRV-Audio-D290Py-B-Impedance.png", "impedance_ohm_magnitude", "ohm",
        [5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000],
        [129.5, 200.5, 266.0, 353.5, 420.0, 485.5, 572.0, 639.5, 705.0, 791.5, 858.0, 923.0],
        [25, 20, 15, 10, 5, 0],
        [49.0, 152.0, 255.0, 357.0, 459.5, 562.0],
        unc_per_px=0.02, base_unc=0.25,
        fixture="PRV impedance sheet, measured on WGP14-25 S waveguide",
    ))
    (OUT / "prv_digitization_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
