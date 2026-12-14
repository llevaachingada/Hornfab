"""Export predicted curves from a stored horn response (Lane B build-package artefact).

Reads a design's `response.npz` (screen-class BEM response), writes a CSV next to the design's
package folder and prints a markdown table: on-axis level relative to the 350-8000 Hz mean, H/V
-6 dB beamwidth, and the balloon DI. CPU only; no solve.

Usage:
    .venv\\Scripts\\python.exe tools\\analysis\\rev6_predicted_curves.py --design <dir> --out <csv>
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import numpy as np

from hornlab_search.metrics.di import di_from_balloon
from hornlab_search.metrics.polar import beamwidth_deg
from hornlab_search.solve import cache as solve_cache


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True, type=Path, help="design dir holding response.npz")
    ap.add_argument("--out", required=True, type=Path, help="CSV to write")
    ap.add_argument("--label", default=None)
    args = ap.parse_args()

    resp = solve_cache.load_response(args.design / "response.npz")
    freqs = np.asarray(resp.freqs_hz, dtype=float)
    h_ang = np.asarray(resp.h_angles_deg, dtype=float)
    v_ang = np.asarray(resp.v_angles_deg, dtype=float)
    spl_h = np.asarray(resp.spl_h_db, dtype=float)
    spl_v = np.asarray(resp.spl_v_db, dtype=float)

    axis_h = np.abs(h_ang) < 1e-9
    axis_v = np.abs(v_ang) < 1e-9
    axis_index = np.flatnonzero(axis_h)[0] if axis_h.any() else int(np.argmin(np.abs(h_ang)))
    axis_index_v = np.flatnonzero(axis_v)[0] if axis_v.any() else int(np.argmin(np.abs(v_ang)))
    on_axis = spl_h[:, axis_index]

    band = (freqs >= 350.0 - 1e-9) & (freqs <= 8000.0 + 1e-9)
    ref = float(np.mean(on_axis[band])) if band.any() else float(np.mean(on_axis))

    balloon = getattr(resp, "spl_balloon_db", None)
    dirs = getattr(resp, "balloon_dirs", None)
    di = []
    for k in range(len(freqs)):
        if balloon is None:
            di.append(float("nan"))
            continue
        di.append(di_from_balloon(np.asarray(balloon)[k], on_axis[k]))
    # equal-area (Fibonacci) balloon: weights=None is the contract's own assumption; a
    # theta-weight comparison is printed once as a sanity check, never used as the value.
    if balloon is not None and dirs is not None:
        z = np.asarray(dirs, dtype=float)[:, 2]
        theta = np.degrees(np.arccos(np.clip(z, -1.0, 1.0)))
        w = np.sin(np.radians(theta))
        d0 = di_from_balloon(np.asarray(balloon)[0], on_axis[0])
        dw = di_from_balloon(np.asarray(balloon)[0], on_axis[0], weights=w)
        print(f"# DI weight sanity at {freqs[0]:.0f} Hz: equal-area {d0:.2f} dB, "
              f"sin-theta {dw:.2f} dB")

    rows = []
    for k, f in enumerate(freqs):
        bw_h = beamwidth_deg(h_ang, spl_h[k], drop_db=6.0)
        bw_v = beamwidth_deg(v_ang, spl_v[k], drop_db=6.0)
        rows.append({
            "freq_hz": f,
            "on_axis_db_rel": on_axis[k] - ref,
            "v_on_axis_db_rel": spl_v[k, axis_index_v] - ref,
            "bw_h_deg": bw_h[0] if bw_h else float("nan"),
            "bw_v_deg": bw_v[0] if bw_v else float("nan"),
            "di_db": di[k],
        })

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        wri = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wri.writeheader()
        for r in rows:
            wri.writerow({k: ("" if isinstance(v, float) and not math.isfinite(v) else
                              (f"{v:.4f}" if isinstance(v, float) else v)) for k, v in r.items()})

    label = args.label or args.design.name
    print(f"# {label}  ({len(freqs)} frequencies, {len(h_ang)} H angles, {len(v_ang)} V angles)")
    print(f"# on-axis reference = mean over 350-8000 Hz; CSV -> {args.out}")
    print("| f (Hz) | on-axis (dB rel) | H bw -6 dB | V bw -6 dB | DI (dB) |")
    print("|---:|---:|---:|---:|---:|")
    for f in (500, 900, 1600, 3150, 6300, 8000):
        k = int(np.argmin(np.abs(freqs - f)))
        r = rows[k]
        print(f"| {freqs[k]:.0f} | {r['on_axis_db_rel']:+.2f} | {r['bw_h_deg']:.1f} | "
              f"{r['bw_v_deg']:.1f} | {r['di_db']:.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
