"""Emit the ATH CORE wall-angle law as a legal cos-series for the pinned importer.

Derived artefact, not the author script: the horn coefficients (L, r0, a0, n, s, q, s1, s2,
Morph) are the author's; only `a(p)` is replaced by a fitted cosine series because the importer
has no `sf(...)`. Roundover, rear shape and NAC are omitted (the importer refuses them), so the
result is a WALL-ONLY reconstruction of the horn up to the mouth.

Usage: python tools/ath_benchmark/emit_core_fit.py --harmonics 12 --out FILE.ath
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

M, N1, N2, N3, A, B = 4, 12, 15, 16, 1.0, 0.618
P = np.linspace(0.0, np.pi / 2, 2001)


def sf(theta):
    return (
        np.abs(np.cos(M * theta / 4.0) / A) ** N2
        + np.abs(np.sin(M * theta / 4.0) / B) ** N3
    ) ** (-1.0 / N1)


def law(p):
    return 5.0 + 35.0 * sf(p) - 15.0 * np.cos(p) ** 10


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--harmonics", type=int, default=12)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    y = law(P)
    X = np.column_stack([np.ones_like(P)] + [np.cos(2 * j * P) for j in range(1, args.harmonics + 1)])
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    terms = ["%.9f" % c[0]]
    for j, cj in enumerate(c[1:], start=1):
        terms.append(("%+.9f*cos(%d*p)" % (cj, 2 * j)))
    expr = " ".join(terms)
    residual = float(np.abs(X @ c - y).max())

    text = f"""; DERIVED WALL-ONLY RECONSTRUCTION -- NOT THE AUTHOR SCRIPT.
; Parent: ATH CORE free-standing (Marcel Batik, (C)2026, CC BY-4.0),
;   sha256 6394d750f11179bf8d8ed2b86145cc743d8a048ff86caefc99d2dc334de82623
; The author's a(p) uses sf(...), which this importer cannot evaluate. Here a(p) is a
; least-squares cosine series, max |d a| = {residual:.4f} deg over p in [0,90].
; Mesh.Roundover, Mesh.RearShape = 3 and NAC are omitted (refused by the importer).
; Every other coefficient is the author's, unchanged.
OSSE = {{
  L = 260
  r0 = 25.0
  a0 = 1.2
  a = {expr}
  n = 6.0 + 1.5*cos(p)^2
  q = 0.996
  s = 0.6 + 0.23*cos(p)^2
  s1 = 1.14
  s2 = 0.025
}}

Morph.TargetShape = 1
Morph.FixedPart = 0.0
Morph.Rate = 3.0
Morph.CornerRadius = 16.5

Mesh.Quadrants = 1234
Mesh.AngularSegments = 100
Mesh.LengthSegments = 20
Mesh.CornerSegments = 4

Mesh.ThroatResolution = 6
Mesh.MouthResolution = 11
Mesh.RearResolution = 25
Mesh.InterfaceResolution = 8
Mesh.WallThickness = 15

Mesh.SubdomainSlices =

ABEC.SimType = 2
"""
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {args.out}  max|da|={residual:.4f} deg  harmonics={args.harmonics}")


if __name__ == "__main__":
    main()

