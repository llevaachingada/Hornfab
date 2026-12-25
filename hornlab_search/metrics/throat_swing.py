"""Load swing: how far a horn's throat load falls back after it has peaked, over the band a home two-way uses it in.

Sound that returns from the mouth, or from a step in the wall, makes throat resistance rise to a peak and then fall. The
load swing is the largest such fall, in dB of resistance, from 700 Hz to 8 kHz. For a cone moving at a fixed speed the
radiated power falls by the same number of dB. It needs no tuning: a rise never counts, and a horn whose resistance never
falls back reads 0.

700 Hz is the lowest frequency the home briefs score. Most strong peaks sit just under it, at the horn's own cut-off, where
the crossover already turns the horn down; such a peak counts only by what is left of it at 700 Hz (read off the straight
line between the two solved points around it, as the charts draw it) and is named separately in ``below``.

It is a description, not a verdict. No score uses it, a peak alone does not prove an echo (some flares overshoot on
their own), and a resonance narrower than the spacing of the solved points can hide, so ``gap_oct`` travels with the
number. Evidence and sources: ``docs/research/THROAT_RESONANCE_2026-12-24.md``.

NumPy only: the Explorer, the run page and the horn page all call this one definition.
"""
from __future__ import annotations

import numpy as np

#: The band searched. The top matches the band the held angles are measured to; the last stored bin may sit just over 8 kHz.
SWING_LO_HZ, SWING_HI_HZ = 700.0, 8100.0
#: How far up a solve must reach, the same rule as the held angles, or two horns are not read over the same band.
COVER_HI_HZ = 7500.0
MIN_POINTS = 5


def _band(f: np.ndarray) -> np.ndarray | None:
    """Grid positions above ``SWING_LO_HZ`` up to the top; None when the grid does not cover the band."""
    if not f.size or f.min() > SWING_LO_HZ or f.max() < COVER_HI_HZ:
        return None
    use = np.flatnonzero((f > SWING_LO_HZ) & (f <= SWING_HI_HZ))
    return use if use.size >= MIN_POINTS else None


def swing_rows(freqs, re_z) -> tuple[np.ndarray, ...] | None:
    """Per row of ``re_z``: swing in dB, then Hz and resistance of the point it falls from and of the one it falls to.

    A row with a missing or non-positive resistance in the band is NaN, never 0. None = the grid does not cover the band.
    """
    f, z = np.asarray(freqs, float), np.asarray(re_z, float)
    use = _band(f)
    if use is None:
        return None
    a, b = use[0] - 1, use[0]                                            # the solved points on either side of 700 Hz
    share = np.log(SWING_LO_HZ / f[a]) / np.log(f[b] / f[a])
    at, r = np.r_[SWING_LO_HZ, f[use]], np.c_[z[:, a] + share * (z[:, b] - z[:, a]), z[:, use]]
    ok = np.all(np.isfinite(r) & (r > 0), axis=1)
    level = 10.0 * np.log10(np.where(ok[:, None], r, 1.0))
    top = np.maximum.accumulate(level, axis=1)
    dip, row = np.argmax(top - level, axis=1), np.arange(len(level))
    peak = np.argmax(level == top[row, dip][:, None], axis=1)            # the first point at the height it falls from
    return np.where(ok, (top - level)[row, dip], np.nan), at[peak], r[row, peak], at[dip], r[row, dip]


def load_swing(freqs, re_z) -> dict:
    """One horn's load swing with the peak and dip it lies between, or ``{"reason": ...}`` when it cannot be read."""
    nums = lambda a: np.array([np.nan if v is None else v for v in (a if a is not None else [])], float)  # noqa: E731
    f, z = nums(freqs), nums(re_z)
    if not z.size or f.size != z.size or not np.all(np.isfinite(f)) or not np.any(np.isfinite(z)):
        return {"reason": "no stored throat resistance"}
    found = swing_rows(f, z[None, :])
    if found is None:
        return {"reason": f"solved {f.min():.0f}-{f.max():.0f} Hz, which does not cover 700 Hz-8 kHz"}
    db, peak_hz, peak, dip_hz, dip = (float(v[0]) for v in found)
    use = _band(f)
    near = np.r_[use[0] - 1, use]
    if not np.isfinite(db):
        return {"reason": "throat resistance missing at one or more frequencies in the band" if np.any(~np.isfinite(z[near]))
                else "throat resistance is zero or negative at one or more frequencies, which no passive horn can have"}
    out = {"db": db, "points": int(use.size), "gap_oct": float(np.diff(np.log2(f[near])).max())}
    if db > 0:
        out.update(peak_hz=peak_hz, peak=peak, dip_hz=dip_hz, dip=dip)
    under = np.flatnonzero((f <= SWING_LO_HZ) & np.isfinite(z))
    if db > 0 and peak_hz == SWING_LO_HZ and z[(top := under[np.argmax(z[under])])] > peak:
        out["below"] = {"hz": float(f[top]), "r": float(z[top])}
    return out
