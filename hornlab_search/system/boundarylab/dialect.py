"""What a Boundary Lab number means in HornFab's terms, and back. The only place these conversions live.

| Quantity          | HornFab                                    | Boundary Lab / BEAT                          |
|-------------------|--------------------------------------------|----------------------------------------------|
| Time sign         | ``exp(-i w t)``                            | ``exp(+i w t)``                              |
| Drive             | unit normal acceleration, 1 m/s2           | unit normal velocity, 1 m/s                  |
| Throat impedance  | mean pressure / (rho c v), dimensionless   | force / velocity, N s/m, all mirrored copies |
| Air               | ``constants.RHO_AIR`` and ``C_AIR``        | per region; the window defaults to 1.21      |
| Sphere samples    | 16 x 32 theta-phi grid (512)               | equal-area points, any count                 |

Density is an exact linear factor for a rigid horn driven at a set velocity: pressure scales with rho and nothing else
changes. Sound speed is not, so a different one is refused, never corrected.

The sphere is not interpolated. Outside the horn the pressure on a sphere is a sum of spherical harmonics up to an order
set by horn size over wavelength, so enough samples fix it everywhere, the way samples fix a band-limited waveform.
:func:`sphere_fit` finds that sum and measures its own error on points it was not fitted to.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ...compare.mshio import blab_symmetry  # noqa: F401 - the symmetry row of the table, one source
from ...constants import C_AIR, RHO_AIR

#: Largest relative error (rms over the check points, any scored frequency) a rebuilt sphere may show.
SPHERE_TOL = 2e-3
#: Rows per unknown the fit must keep, so it can never bend itself through noise.
_ROWS_PER_UNKNOWN = 1.4
_ORDERS = (12, 18, 26, 36, 50, 68, 90, 116, 140)
#: Sphere samples below which no symmetry can be rebuilt at all: the lowest order with everything kept.
FEWEST = int(_ROWS_PER_UNKNOWN * (_ORDERS[0] + 1) ** 2) + 1


def _omega(freqs_hz) -> np.ndarray:
    return 2.0 * np.pi * np.asarray(freqs_hz, dtype=float)[:, None]


def pressure_from_bl(p, freqs_hz, rho_bl: float) -> np.ndarray:
    """(nf, n) pressure per 1 m/s in Boundary Lab's sign -> per 1 m/s2 in HornFab's sign and air."""
    return np.conj(np.asarray(p, dtype=complex)) / (-1j * _omega(freqs_hz)) * (RHO_AIR / float(rho_bl))


def pressure_to_bl(p, freqs_hz, rho_bl: float) -> np.ndarray:
    """Inverse of :func:`pressure_from_bl`."""
    return np.conj(np.asarray(p, dtype=complex)) * (1j * _omega(freqs_hz)) * (float(rho_bl) / RHO_AIR)


def impedance_from_bl(z, area_m2: float, rho_bl: float, c: float = C_AIR) -> np.ndarray:
    """(nf,) radiation impedance in N s/m over the FULL throat area -> HornFab's z / (rho c)."""
    return np.conj(np.asarray(z, dtype=complex)) / (float(rho_bl) * float(c) * float(area_m2))


def impedance_to_bl(z, area_m2: float, rho_bl: float, c: float = C_AIR) -> np.ndarray:
    """Inverse of :func:`impedance_from_bl`."""
    return np.conj(np.asarray(z, dtype=complex)) * (float(rho_bl) * float(c) * float(area_m2))


# ------------------------------------------------------------------ the sphere


def _n_unknowns(order: int, symmetry: str) -> int:
    per_m = [order - m + 1 for m in range(order + 1)]
    if symmetry == "xy":
        return sum(per_m[0::2])
    return sum(per_m) if symmetry == "x" else 2 * sum(per_m) - per_m[0]


def harmonics(dirs, order: int, symmetry: str) -> np.ndarray:
    """(n, k) real spherical harmonics at unit vectors ``dirs``, keeping only the shapes ``symmetry`` allows.

    ``"xy"`` mirrors left-right and top-bottom, ``"x"`` left-right only, ``"off"`` keeps everything.
    """
    if symmetry not in ("xy", "x", "off"):
        raise ValueError(f"symmetry must be 'xy', 'x' or 'off', got {symmetry!r}")
    d = np.asarray(dirs, dtype=float)
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    x, s, phi = d[:, 2], np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 1], d[:, 0])
    out, pmm = [], np.full(len(x), np.sqrt(0.25 / np.pi))
    for m in range(order + 1):
        if m:
            pmm = pmm * s * np.sqrt((2 * m + 1) / (2 * m))
        if symmetry == "xy" and m % 2:
            continue
        col = [pmm, x * np.sqrt(2 * m + 3) * pmm]
        for n in range(m + 2, order + 1):
            a = np.sqrt((4 * n * n - 1) / (n * n - m * m))
            b = np.sqrt(((n - 1) ** 2 - m * m) / (4 * (n - 1) ** 2 - 1))
            col.append(a * (x * col[-1] - b * col[-2]))
        p = np.array(col[:order - m + 1]).T
        if symmetry != "x" or m % 2 == 0:
            out.append(p * np.cos(m * phi)[:, None])
        if m and (symmetry == "off" or (symmetry == "x" and m % 2)):
            out.append(p * np.sin(m * phi)[:, None])
    return np.hstack(out)


@dataclass(frozen=True)
class SphereFit:
    """The pressure on the whole sphere. ``error`` is per frequency, measured on points left out of the fit."""
    order: int
    symmetry: str
    coef: np.ndarray            # (k, nf)
    error: np.ndarray           # (nf,)

    def at(self, dirs) -> np.ndarray:
        """(nf, n) pressure at the unit vectors ``dirs``."""
        return (harmonics(dirs, self.order, self.symmetry) @ self.coef).T


def _least_squares(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Harmonics on evenly spread points are close to orthogonal, so the normal equations are safe and far faster.
    A sample set too uneven for that falls back to the slow, sturdy solver."""
    from scipy.linalg import LinAlgError, cho_factor, cho_solve
    try:
        return cho_solve(cho_factor(a.T @ a, lower=True), a.T @ b)
    except LinAlgError:
        return np.linalg.lstsq(a, b, rcond=None)[0]


def sphere_fit(dirs, p, symmetry: str, check_dirs, check_p) -> SphereFit:
    """Fit (nf, n) sphere samples; raise the order until the check points agree or the samples run out."""
    p, check_p = np.asarray(p, dtype=complex), np.asarray(check_p, dtype=complex)
    room = len(np.asarray(dirs)) / _ROWS_PER_UNKNOWN
    orders = [n for n in _ORDERS if _n_unknowns(n, symmetry) <= room]
    if not orders:
        raise ValueError(f"{len(np.asarray(dirs))} sphere samples are too few to rebuild the field")
    size = np.sqrt((np.abs(check_p) ** 2).mean(1))
    best = None
    for n in orders:
        coef = _least_squares(harmonics(dirs, n, symmetry), p.T)
        fit = SphereFit(n, symmetry, coef, np.zeros(0))
        err = np.sqrt((np.abs(fit.at(check_dirs) - check_p) ** 2).mean(1)) / size
        if best is None or err.max() < best.error.max():
            best = SphereFit(n, symmetry, coef, err)
        if best.error.max() < 0.05 * SPHERE_TOL:
            break
    return best


def sphere_step_deg(radius_m: float, f_max_hz: float, symmetry: str) -> float:
    """Boundary Lab's sphere spacing that lets :func:`sphere_fit` rebuild a horn this big up to ``f_max_hz``."""
    order = 2.0 * np.pi * float(f_max_hz) / C_AIR * float(radius_m) + 12.0
    need = next((n for n in _ORDERS if n >= order), _ORDERS[-1])
    points = 1.1 * _ROWS_PER_UNKNOWN * _n_unknowns(need, symmetry)
    return float(np.clip(np.floor(10.0 * np.degrees(np.sqrt(4.0 * np.pi / points))) / 10.0, 0.5, 10.0))
