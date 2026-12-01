"""Can our expression vocabulary represent ATH CORE's wall-angle law?

CORE: a(p) = 5 + 35*sf(4,12,15,16,1,0.618,p) - 15*cos(p)^10, with the Gielis superformula
sf(theta) = (|cos(m*theta/4)/a|^n2 + |sin(m*theta/4)/b|^n3)^(-1/n1).

The pinned importer evaluates cos/sin/pow but has no `sf` call. This script measures how well
cos-power series inside the *existing* vocabulary approximate the published law, in degrees.
It is analysis only: it does not feed a generator or claim a meshed surface.
"""

from __future__ import annotations

import json

import numpy as np
from scipy.optimize import least_squares

M, N1, N2, N3, A, B = 4, 12, 15, 16, 1.0, 0.618
P = np.linspace(0.0, np.pi / 2, 721)


def sf(theta: np.ndarray) -> np.ndarray:
    return (
        np.abs(np.cos(M * theta / 4.0) / A) ** N2
        + np.abs(np.sin(M * theta / 4.0) / B) ** N3
    ) ** (-1.0 / N1)


def law(p: np.ndarray) -> np.ndarray:
    return 5.0 + 35.0 * sf(p) - 15.0 * np.cos(p) ** 10


def report(name: str, model: np.ndarray) -> dict:
    d = model - law(P)
    return {
        "model": name,
        "max_abs_deg": float(np.abs(d).max()),
        "rms_deg": float(np.sqrt(np.mean(d**2))),
        "at_mouth_mm_order": float(np.abs(d).max() * np.pi / 180.0 * 260.0),
    }


def main() -> None:
    y = law(P)

    # M1: constant + cos(2p)^2 + cos(p)^10  (all legal in the current evaluator)
    X1 = np.c_[np.ones_like(P), np.cos(2 * P) ** 2, np.cos(P) ** 10]
    c1, *_ = np.linalg.lstsq(X1, y, rcond=None)

    # M2: Fourier cosine series, 1..4 harmonics of 2p (legal: cos(k*2*p))
    fourier = []
    for k in range(1, 13):
        X = np.c_[[np.ones_like(P)] + [np.cos(2 * j * P) for j in range(1, k + 1)]].T
        c, *_ = np.linalg.lstsq(X, y, rcond=None)
        fourier.append(report(f"cos-series k<={k}", X @ c))

    # M3: c0 + c1*cos(p)^n, n optimised (legal expression, nonlinear fit outside the mesher)
    def resid(theta):
        c0, c1, n = theta
        return c0 + c1 * np.cos(P) ** n - y

    sol = least_squares(resid, x0=[24.0, 10.0, 8.0], bounds=([0, -200, 0.5], [60, 200, 40]))
    m3 = report("c0 + c1*cos(p)^n", sol.x[0] + sol.x[1] * np.cos(P) ** sol.x[2])
    m3["params"] = [float(v) for v in sol.x]

    out = {
        "law": "5 + 35*sf(4,12,15,16,1,0.618,p) - 15*cos(p)^10",
        "law_range_deg": [float(y.min()), float(y.max())],
        "M1_const_cos2_cos10": {**report("c0+c1*cos(2p)^2+c2*cos(p)^10", X1 @ c1),
                                "params": [float(v) for v in c1]},
        "M2_fourier": fourier,
        "M3_cos_power": m3,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

