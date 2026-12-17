"""Generic helpers for chart digitization (research only).

Coordinates: pixel column/row in the rendered image. Axis calibration is a linear fit between a
coordinate and a transformed value (log10 for frequency, identity for linear dB/ohm). All
calibrations are documented in DIGITIZATION_LEDGER.csv with the source image sha256.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np


def fit_linear(coord_to_value: list[tuple[float, float]]) -> tuple[float, float]:
    xs = np.array([c for c, _ in coord_to_value], dtype=float)
    ys = np.array([v for _, v in coord_to_value], dtype=float)
    b, a = np.polyfit(xs, ys, 1)
    return float(a), float(b)


def apply_linear(cal: tuple[float, float], coord) -> np.ndarray:
    a, b = cal
    return a + b * np.asarray(coord, dtype=float)


def trace_trace(mask: np.ndarray, x0: int, x1: int, y0: int, y1: int, *, min_pixels: int = 1):
    """Return (x_cols, y_centres, widths) of the coloured trace inside the plot rectangle."""
    sub = mask[y0:y1 + 1, x0:x1 + 1]
    xs, ys, ws = [], [], []
    for j in range(sub.shape[1]):
        idx = np.where(sub[:, j])[0]
        if len(idx) >= min_pixels:
            xs.append(x0 + j)
            ys.append(y0 + float(np.median(idx)))
            ws.append(len(idx))
    return np.array(xs), np.array(ys), np.array(ws)


def interp_log_freq(freq: np.ndarray, y: np.ndarray, grid: np.ndarray):
    order = np.argsort(freq)
    return np.interp(np.log10(grid), np.log10(freq[order]), y[order])


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def log_ticks(lo: float, hi: float, per_decade: int = 16) -> np.ndarray:
    return np.geomspace(lo, hi, int(round(math.log10(hi / lo) * per_decade)) + 1)
