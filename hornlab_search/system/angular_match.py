"""Angular-match research overlay (WP1, lane C) — **not** a production objective.

This module is a named, versioned, independently-computable *research* overlay over saved
angular magnitude fields.  It deliberately does **not** edit, replace or rank
``system/compatibility.py``; it reuses the existing piston analytic reference
(:mod:`hornlab_search.system.piston`), the existing main-lobe / sphere / DI conventions in
:mod:`hornlab_search.metrics.acoustic_v2`, and the existing band selection in
:mod:`hornlab_search.system.compatibility`.

What it adds (all report-only, JSON-friendly; no optimiser, no threshold, no ranking):

* :class:`PatternRecord` — a frozen record of one plane's magnitude pattern relative to a
  **declared** reference, carrying an explicit support/unknown ledger.  It makes no phase claim.
* :func:`level_mismatch` — ``E_level = sqrt(weighted mean((D_a - D_b)^2))`` [dB] using
  log2-frequency trapezoid weights and angle-interval weights by default.  With caller-supplied
  uniform weights it is **bit-identical** to ``sqrt(compatibility.ShapeMismatch.e_shape_db2)``.
* :func:`slope_mismatch` — ``E_slope = sqrt(weighted mean((s_a - s_b)^2))`` [dB/oct] with local
  least-squares slopes fitted only on actually-supported, non-null samples inside a declared
  span; refuses with a typed reason when support is insufficient.
* :func:`main_lobe_transition` — per-frequency -6 dB width from ``acoustic_v2.main_lobe``, with
  censored sides kept as flagged lower bounds (never promoted to 180 deg), plus a log-frequency
  width slope fitted only inside one contiguous supported band.
* :func:`overlap_weight` / :func:`overlap_report` — the fixed-filter overlap weight
  ``w = 4ab/(a+b)^2`` with support, branch levels and a requested-vs-evaluated band check.
* :func:`case_report` — one JSON-serialisable report per case.

Honesty constraints encoded here:

* A magnitude-only pattern carries ``phase_claim=False`` and the report says ``no_phase_claim``.
* ``E_level`` uses the finite floor for deep nulls but records the null mask; a floored null is
  never reported as a measurement.
* No ranking across incompatible cohorts and no production objective are claimed.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from hornlab_search.metrics import acoustic_v2
from hornlab_search.system import compatibility as compat
from hornlab_search.system import piston

METHOD_VERSION = "angular_match.research_overlay.1"

__all__ = [
    "METHOD_VERSION",
    "PatternRecord",
    "LevelMismatch",
    "SlopeMismatch",
    "MainLobeTransition",
    "OverlapWeight",
    "log_frequency_weights",
    "direction_weights",
    "piston_record",
    "level_mismatch",
    "local_slopes",
    "slope_mismatch",
    "main_lobe_transition",
    "overlap_weight",
    "overlap_report",
    "plane_guard",
    "coverage_guard",
    "content_identity",
    "file_content_identity",
    "pattern_identity",
    "case_report",
]

#: Declared default maximum log2-frequency gap between consecutive supported samples in a local
#: slope fit.  0.35 octaves is a little looser than the 1/3-octave legacy band and is a *declared*
#: rule, not an inferred tolerance.
DEFAULT_MAX_GAP_OCT: float = 0.35
#: Minimum number of supported samples in one local slope fit.
DEFAULT_MIN_SLOPE_POINTS: int = 3
#: A branch more than this far below the other branch is labelled starved in an overlap report.
DEFAULT_STARVATION_FLOOR_DB: float = -30.0


# --------------------------------------------------------------------------- JSON helpers


def _jsonable(value: Any) -> Any:
    """Recursively convert numpy/scalar values; non-finite floats become ``None``."""
    if isinstance(value, np.ndarray):
        return [_jsonable(v) for v in value.tolist()]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        value = float(value)
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if value is None or isinstance(value, (str, int)):
        return value
    return str(value)


# --------------------------------------------------------------------------- pattern record


@dataclass(frozen=True, eq=False)
class PatternRecord:
    """One plane's magnitude pattern relative to a *declared* reference (no phase claim).

    ``levels_db`` is ``(n_freqs, n_dirs)`` and already relative to ``reference`` with a finite
    floor applied.  ``null_mask`` is the separate, honest record of deep nulls.  ``support`` and
    ``unknown`` are explicit ledgers so a downstream study cannot silently promote a proxy.
    """

    plane: str
    freqs_hz: np.ndarray
    angles_deg: np.ndarray
    levels_db: np.ndarray
    null_mask: np.ndarray
    reference: str
    source: str
    fidelity: str
    asset_id: str = ""
    reference_status: str = "declared"   # "declared" | "null" | "absent" | "unreliable"
    floor_db: float = compat.REPORT_FLOOR_DB
    support: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    phase_claim: bool = False             # must stay False for magnitude-only input

    @property
    def n_freqs(self) -> int:
        return int(np.shape(self.levels_db)[0]) if np.ndim(self.levels_db) == 2 else 0

    @property
    def n_dirs(self) -> int:
        return int(np.shape(self.levels_db)[1]) if np.ndim(self.levels_db) == 2 else 0

    @classmethod
    def from_fingerprint(
        cls,
        fingerprint: compat.HornFingerprint,
        *,
        reference: str = "on_axis_sample",
        source: str | None = None,
        fidelity: str = "SCREEN_MAGNITUDE level-only",
    ) -> "PatternRecord":
        """Wrap an existing :class:`compat.HornFingerprint` without re-normalising it."""
        return cls(
            plane=str(fingerprint.plane),
            freqs_hz=np.asarray(fingerprint.freqs_hz, dtype=float).reshape(-1),
            angles_deg=np.asarray(fingerprint.angles_deg, dtype=float).reshape(-1),
            levels_db=np.asarray(fingerprint.levels_db, dtype=float),
            null_mask=np.asarray(fingerprint.null_mask, dtype=bool),
            reference=str(reference),
            source=str(fingerprint.source if source is None else source),
            fidelity=str(fidelity),
            asset_id=str(fingerprint.asset_id),
            floor_db=float(compat.REPORT_FLOOR_DB),
            support=(
                "relative_level_db_re_on_axis_samples",
                "stored_frequency_grid",
                "stored_angle_grid",
            ),
            unknown=("phase", "absolute_spl", "source_geometry", "calibration"),
        )

    def summary(self) -> dict[str, Any]:
        return _jsonable({
            "plane": self.plane,
            "n_freqs": self.n_freqs,
            "n_dirs": self.n_dirs,
            "freq_lo_hz": None if self.freqs_hz.size == 0 else float(self.freqs_hz[0]),
            "freq_hi_hz": None if self.freqs_hz.size == 0 else float(self.freqs_hz[-1]),
            "angle_min_deg": None if self.angles_deg.size == 0 else float(self.angles_deg.min()),
            "angle_max_deg": None if self.angles_deg.size == 0 else float(self.angles_deg.max()),
            "reference": self.reference,
            "reference_status": self.reference_status,
            "source": self.source,
            "fidelity": self.fidelity,
            "asset_id": self.asset_id,
            "floor_db": float(self.floor_db),
            "null_count": int(np.count_nonzero(self.null_mask))
            if np.ndim(self.null_mask) == 2 else 0,
            "support": list(self.support),
            "unknown": list(self.unknown),
            "phase_claim": bool(self.phase_claim),
        })

    def to_dict(self) -> dict[str, Any]:
        payload = self.summary()
        payload["freqs_hz"] = _jsonable(self.freqs_hz)
        payload["angles_deg"] = _jsonable(self.angles_deg)
        payload["levels_db"] = _jsonable(self.levels_db)
        payload["null_mask"] = _jsonable(self.null_mask.astype(int))
        return payload


def piston_record(
    plane: str,
    freqs_hz: Any,
    angles_deg: Any,
    a_m: float,
    *,
    c: float | None = None,
    floor_db: float = piston.REPORT_FLOOR_DB,
) -> PatternRecord:
    """Build an :class:`PatternRecord` from the analytic piston (``ANALYTIC_PISTON``)."""
    plane_key = str(plane).upper()
    if plane_key not in ("H", "V"):
        raise ValueError(f"plane must be 'H' or 'V', got {plane!r}")
    f = np.asarray(freqs_hz, dtype=float).reshape(-1)
    a = np.asarray(angles_deg, dtype=float).reshape(-1)
    if f.size < 1 or a.size < 1:
        raise ValueError("piston_record needs at least one frequency and one angle")
    order = np.argsort(a, kind="stable")
    a = a[order]
    f_eval = f[:, None]
    a_eval = a[None, :]
    report = piston.relative_report(f_eval, a_m, a_eval, c=c, floor_db=floor_db)
    return PatternRecord(
        plane=plane_key,
        freqs_hz=f,
        angles_deg=a,
        levels_db=np.asarray(report["level_db"], dtype=float),
        null_mask=np.asarray(report["null_mask"], dtype=bool),
        reference="on_axis_0deg",
        source="analytic_piston",
        fidelity="ANALYTIC_PISTON",
        asset_id=f"ANALYTIC_PISTON:a={float(a_m):.12g}",
        floor_db=float(floor_db),
        support=(
            "closed_form_2_J1_x_over_x",
            "infinite_rigid_baffle",
            "axis_limit_D_0_equals_1",
            "finite_floor",
        ),
        unknown=(
            "phase",
            "cone_breakup",
            "finite_baffle_diffraction",
            "surround",
            "real_driver_geometry",
            "absolute_spl",
        ),
    )


# --------------------------------------------------------------------------- weight rules


def _resolve_weights(values: Any, n: int, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float).reshape(-1)
    if arr.size != n:
        raise ValueError(f"{name} weights length {arr.size} != {n}")
    if np.any(~np.isfinite(arr)) or np.any(arr < 0.0):
        raise ValueError(f"{name} weights must be finite and >= 0")
    if float(arr.sum()) <= 0.0:
        raise ValueError(f"{name} weights must not all be zero")
    return arr


def log_frequency_weights(
    freqs_hz: Any,
    weights: Any | None = None,
) -> np.ndarray:
    """Trapezoid vertex weights in ``log2(f)`` (sum is the supported log-band width).

    ``freqs_hz`` must be strictly increasing.  A caller-supplied array/mapping overrides this
    declared rule; the caller is then responsible for the weight rule and it is recorded as
    ``caller_supplied`` in the report.
    """
    f = np.asarray(freqs_hz, dtype=float).reshape(-1)
    if weights is not None:
        return _resolve_weights(weights, f.size, "frequency")
    if f.size == 0:
        raise ValueError("frequency axis is empty")
    if np.any(~np.isfinite(f)) or np.any(f <= 0.0):
        raise ValueError("frequency axis must be finite and > 0")
    if f.size > 1 and np.any(np.diff(f) <= 0.0):
        raise ValueError("frequency axis must be strictly increasing")
    if f.size == 1:
        return np.ones(1, dtype=float)
    lf = np.log2(f)
    w = np.empty_like(lf)
    w[0] = (lf[1] - lf[0]) / 2.0
    w[-1] = (lf[-1] - lf[-2]) / 2.0
    if f.size > 2:
        w[1:-1] = (lf[2:] - lf[:-2]) / 2.0
    return w


def direction_weights(
    angles_deg: Any,
    weights: Any | None = None,
) -> np.ndarray:
    """Trapezoid vertex weights over the declared angular interval (degrees).

    This is an interval weight on a cut, **not** an equal-area sphere weight.  For a full-sphere
    DI use :func:`hornlab_search.metrics.acoustic_v2.balloon_di` / ``sphere_weights`` instead;
    H/V cuts are never called CTA-compliant spin here.
    """
    a = np.asarray(angles_deg, dtype=float).reshape(-1)
    if weights is not None:
        return _resolve_weights(weights, a.size, "direction")
    if a.size == 0:
        raise ValueError("angle axis is empty")
    if np.any(~np.isfinite(a)):
        raise ValueError("angle axis must be finite")
    if a.size > 1 and np.any(np.diff(a) <= 0.0):
        raise ValueError("angle axis must be strictly increasing")
    if a.size == 1:
        return np.ones(1, dtype=float)
    w = np.empty_like(a)
    w[0] = (a[1] - a[0]) / 2.0
    w[-1] = (a[-1] - a[-2]) / 2.0
    if a.size > 2:
        w[1:-1] = (a[2:] - a[:-2]) / 2.0
    return w


# --------------------------------------------------------------------------- validation


def _record_reasons(record: PatternRecord, *, need_zero: bool = False) -> tuple[str, ...]:
    reasons: list[str] = []
    if bool(record.phase_claim):
        reasons.append(
            "PHASE_CLAIM_REFUSED: this overlay is magnitude-only; no phase is claimed or imputed")
    if not str(record.reference).strip():
        reasons.append("REFERENCE_ABSENT: a declared reference identity is required")
    if record.reference_status != "declared":
        reasons.append(
            f"REFERENCE_{str(record.reference_status).upper()}: reference is not usable "
            "(null/absent/unreliable); refusing instead of re-normalising")
    f = np.asarray(record.freqs_hz, dtype=float).reshape(-1)
    a = np.asarray(record.angles_deg, dtype=float).reshape(-1)
    levels = np.asarray(record.levels_db, dtype=float)
    null = np.asarray(record.null_mask, dtype=bool)
    if f.size == 0 or a.size == 0:
        reasons.append("EMPTY_GRID: frequency or angle axis is empty")
        return tuple(reasons)
    if np.any(~np.isfinite(f)) or np.any(f <= 0.0):
        reasons.append("NONFINITE_OR_NONPOSITIVE_FREQUENCY")
    elif f.size > 1 and np.any(np.diff(f) <= 0.0):
        reasons.append("GRID_NOT_SORTED: frequency axis must be strictly increasing")
    if np.any(~np.isfinite(a)):
        reasons.append("NONFINITE_ANGLE")
    elif a.size > 1 and np.any(np.diff(a) <= 0.0):
        reasons.append("GRID_NOT_SORTED: angle axis must be strictly increasing")
    if levels.ndim != 2 or levels.shape != (f.size, a.size):
        reasons.append(
            f"SHAPE_MISMATCH: levels_db {levels.shape} != (n_freqs, n_dirs)=({f.size}, {a.size})")
    elif np.any(~np.isfinite(levels)):
        reasons.append("NONFINITE_LEVELS: floored pattern must be finite everywhere")
    if null.shape != levels.shape:
        reasons.append(f"SHAPE_MISMATCH: null_mask {null.shape} != levels_db {levels.shape}")
    if not (math.isfinite(float(record.floor_db))):
        reasons.append("INVALID_FLOOR: floor_db must be finite")
    if need_zero:
        zero = np.flatnonzero(np.abs(a) < 1e-9)
        if zero.size != 1:
            reasons.append(
                "MISSING_ZERO_DEGREE_SAMPLE: main-lobe analysis needs exactly one 0 deg sample")
    return tuple(reasons)


# --------------------------------------------------------------------------- E_level


@dataclass(frozen=True, eq=False)
class LevelMismatch:
    e_level_db2: float | None
    e_level_db: float | None
    n_freqs: int
    n_dirs: int
    band_hz: tuple[float, float] | None
    freq_weight_rule: str
    dir_weight_rule: str
    freq_weight_sum: float | None
    dir_weight_sum: float | None
    null_fraction: float | None
    support: tuple[str, ...]
    unknown: tuple[str, ...]
    accepted: bool
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "e_level_db2": self.e_level_db2,
            "e_level_db": self.e_level_db,
            "n_freqs": self.n_freqs,
            "n_dirs": self.n_dirs,
            "band_hz": self.band_hz,
            "freq_weight_rule": self.freq_weight_rule,
            "dir_weight_rule": self.dir_weight_rule,
            "freq_weight_sum": self.freq_weight_sum,
            "dir_weight_sum": self.dir_weight_sum,
            "null_fraction": self.null_fraction,
            "support": list(self.support),
            "unknown": list(self.unknown),
            "accepted": self.accepted,
            "reasons": list(self.reasons),
        })


def _refused_level(n_freqs: int, n_dirs: int, band_hz: tuple[float, float] | None,
                   reasons: Sequence[str], support: Sequence[str],
                   unknown: Sequence[str]) -> LevelMismatch:
    return LevelMismatch(
        e_level_db2=None, e_level_db=None, n_freqs=int(n_freqs), n_dirs=int(n_dirs),
        band_hz=band_hz, freq_weight_rule="not_evaluated", dir_weight_rule="not_evaluated",
        freq_weight_sum=None, dir_weight_sum=None, null_fraction=None,
        support=tuple(support), unknown=tuple(unknown), accepted=False,
        reasons=tuple(str(r) for r in reasons))


def _band_indices(
    record: PatternRecord,
    band: compat.BandSelection | None,
    f_band_hz: tuple[float, float] | None,
    min_freqs: int,
) -> tuple[list[int], tuple[float, float] | None, tuple[str, ...]]:
    f = np.asarray(record.freqs_hz, dtype=float).reshape(-1)
    if band is not None:
        idx = [int(i) for i in band.freq_indices]
        reasons = list(band.reasons)
        if idx:
            selected = f[idx]
            if not np.array_equal(selected, np.asarray(band.freqs_hz, dtype=float)):
                reasons.append("BAND_RECORD_MISMATCH: band indices do not address this record grid")
        return idx, (float(band.f_lo_hz), float(band.f_hi_hz)), tuple(reasons)
    if f_band_hz is None:
        idx = [int(i) for i in range(f.size)]
        return idx, (float(f[0]), float(f[-1])) if f.size else None, ()
    lo, hi = float(f_band_hz[0]), float(f_band_hz[1])
    if not (math.isfinite(lo) and math.isfinite(hi) and lo > 0.0 and hi >= lo):
        return [], (lo, hi), ("UNSUPPORTED_FREQUENCY_BAND: invalid requested span",)
    idx = [i for i, x in enumerate(f) if math.isfinite(x) and lo <= x <= hi]
    reasons: list[str] = []
    if len(idx) < int(min_freqs):
        reasons.append(
            f"UNSUPPORTED_FREQUENCY_BAND: only {len(idx)} stored frequency sample(s) inside "
            f"[{lo:.6g}, {hi:.6g}] Hz (need >= {int(min_freqs)}); refused instead of "
            "interpolating or widening the band")
    return idx, (lo, hi), tuple(reasons)


def level_mismatch(
    pattern: PatternRecord,
    *,
    a_m: float | None = None,
    reference: PatternRecord | None = None,
    band: compat.BandSelection | None = None,
    f_band_hz: tuple[float, float] | None = None,
    min_freqs: int = compat.DEFAULT_MIN_BAND_FREQS,
    freq_weights: Any | None = None,
    dir_weights: Any | None = None,
    c: float | None = None,
) -> LevelMismatch:
    """``E_level`` between ``pattern`` and either the analytic piston or another record.

    Exactly one of ``a_m`` (analytic piston) or ``reference`` (a second :class:`PatternRecord`)
    must be supplied.  The weighted mean is computed in dB² (never dB-power averaging):

        E_level = sqrt( sum_i w_f[i] * (sum_j w_d[j] (D_a - D_b)^2 / sum_j w_d[j]) / sum_i w_f[i] )

    With caller-supplied uniform weights and the same band/piston radius this is bit-identical to
    ``sqrt(compatibility.ShapeMismatch.e_shape_db2)`` (proven in the tests).
    """
    if (a_m is None) == (reference is None):
        raise ValueError("supply exactly one of a_m or reference")

    support = tuple(pattern.support)
    unknown = tuple(pattern.unknown)
    reasons = list(_record_reasons(pattern))
    idx, band_hz, band_reasons = _band_indices(pattern, band, f_band_hz, int(min_freqs))
    reasons.extend(band_reasons)
    if reasons or not idx:
        return _refused_level(len(idx), pattern.n_dirs, band_hz, reasons, support, unknown)

    freqs = np.asarray([pattern.freqs_hz[i] for i in idx], dtype=float)
    levels = np.asarray(pattern.levels_db, dtype=float)[idx, :]
    null = np.asarray(pattern.null_mask, dtype=bool)[idx, :]

    if reference is not None:
        ref_reasons = list(_record_reasons(reference))
        if not np.array_equal(np.asarray(reference.freqs_hz, dtype=float).reshape(-1),
                              np.asarray(pattern.freqs_hz, dtype=float).reshape(-1)):
            ref_reasons.append("REFERENCE_GRID_MISMATCH: frequency grids differ")
        if not np.array_equal(np.asarray(reference.angles_deg, dtype=float).reshape(-1),
                              np.asarray(pattern.angles_deg, dtype=float).reshape(-1)):
            ref_reasons.append("REFERENCE_GRID_MISMATCH: angle grids differ")
        if ref_reasons:
            return _refused_level(len(idx), pattern.n_dirs, band_hz, reasons + ref_reasons,
                                  support, unknown)
        ref_levels = np.asarray(reference.levels_db, dtype=float)[idx, :]
        diff = levels - ref_levels
        null_any = null | np.asarray(reference.null_mask, dtype=bool)[idx, :]
        support = support + tuple(f"reference:{reference.fidelity}")
        unknown = unknown + tuple(reference.unknown)
        weight_source = "record_reference"
    else:
        piston_report = piston.relative_report(freqs, float(a_m), pattern.angles_deg, c=c)
        piston_levels = np.asarray(piston_report["level_db"], dtype=float)
        diff = levels - piston_levels
        null_any = null | np.asarray(piston_report["null_mask"], dtype=bool)
        support = support + ("reference:ANALYTIC_PISTON",)
        weight_source = "analytic_piston"

    if np.any(~np.isfinite(diff)):
        return _refused_level(len(idx), pattern.n_dirs, band_hz,
                              reasons + ["NONFINITE_DIFFERENCE: dB difference is not finite"],
                              support, unknown)

    wf = log_frequency_weights(freqs, freq_weights)
    wd = direction_weights(pattern.angles_deg, dir_weights)
    per_freq = (np.square(diff) * wd[None, :]).sum(axis=1) / float(wd.sum())
    e2 = float((per_freq * wf).sum() / float(wf.sum()))

    null_fraction = float(np.mean(null_any)) if null_any.size else None
    return LevelMismatch(
        e_level_db2=e2,
        e_level_db=math.sqrt(e2),
        n_freqs=int(freqs.size),
        n_dirs=int(pattern.n_dirs),
        band_hz=band_hz,
        freq_weight_rule="caller_supplied" if freq_weights is not None else "log2_trapezoid",
        dir_weight_rule="caller_supplied" if dir_weights is not None else "interval_trapezoid_deg",
        freq_weight_sum=float(wf.sum()),
        dir_weight_sum=float(wd.sum()),
        null_fraction=null_fraction,
        support=tuple(dict.fromkeys(support + (f"weights:{weight_source}",))),
        unknown=tuple(dict.fromkeys(unknown)),
        accepted=True,
        reasons=tuple(reasons),
    )


# --------------------------------------------------------------------------- E_slope


@dataclass(frozen=True, eq=False)
class _SpectrumSlope:
    angle_deg: float
    slope_db_per_oct: float | None
    intercept_db: float | None
    n_points: int
    residual_db: float | None
    supported: bool
    reason: str | None


def _spectrum_slope(
    freqs: np.ndarray,
    levels: np.ndarray,
    null: np.ndarray,
    *,
    f_span_hz: tuple[float, float],
    max_gap_oct: float,
    min_points: int,
) -> _SpectrumSlope:
    lo, hi = float(f_span_hz[0]), float(f_span_hz[1])
    ok = (freqs >= lo) & (freqs <= hi) & np.isfinite(freqs) & np.isfinite(levels) & (~null)
    idx = np.nonzero(ok)[0]
    if idx.size < int(min_points):
        return _SpectrumSlope(
            angle_deg=math.nan, slope_db_per_oct=None, intercept_db=None,
            n_points=int(idx.size), residual_db=None, supported=False,
            reason=(f"INSUFFICIENT_SLOPE_SUPPORT: only {idx.size} supported sample(s) in "
                    f"[{lo:.6g}, {hi:.6g}] Hz (need >= {int(min_points)})"))
    lf = np.log2(freqs[idx])
    gaps = np.diff(lf)
    if np.any(gaps <= 0.0):
        return _SpectrumSlope(
            angle_deg=math.nan, slope_db_per_oct=None, intercept_db=None,
            n_points=int(idx.size), residual_db=None, supported=False,
            reason="GRID_NOT_MONOTONE: supported frequencies are not strictly increasing")
    if np.any(gaps > float(max_gap_oct)):
        worst = float(np.max(gaps))
        return _SpectrumSlope(
            angle_deg=math.nan, slope_db_per_oct=None, intercept_db=None,
            n_points=int(idx.size), residual_db=None, supported=False,
            reason=(f"MAX_GAP_EXCEEDED: {worst:.4f} oct between supported samples > "
                    f"declared {float(max_gap_oct):.4f}; no interpolation"))
    design = np.vstack([lf, np.ones_like(lf)]).T
    coef, _residuals, _rank, _sv = np.linalg.lstsq(design, levels[idx], rcond=None)
    fit = design @ coef
    residual = float(np.sqrt(np.mean(np.square(levels[idx] - fit))))
    return _SpectrumSlope(
        angle_deg=math.nan, slope_db_per_oct=float(coef[0]), intercept_db=float(coef[1]),
        n_points=int(idx.size), residual_db=residual, supported=True, reason=None)


def local_slopes(
    record: PatternRecord,
    *,
    f_span_hz: tuple[float, float],
    max_gap_oct: float = DEFAULT_MAX_GAP_OCT,
    min_points: int = DEFAULT_MIN_SLOPE_POINTS,
) -> tuple[_SpectrumSlope, ...]:
    """Per-angle local log2-frequency slopes, fitted only on supported non-null samples."""
    reasons = _record_reasons(record)
    if reasons:
        raise ValueError("; ".join(reasons))
    freqs = np.asarray(record.freqs_hz, dtype=float).reshape(-1)
    levels = np.asarray(record.levels_db, dtype=float)
    null = np.asarray(record.null_mask, dtype=bool)
    out: list[_SpectrumSlope] = []
    for j, angle in enumerate(np.asarray(record.angles_deg, dtype=float).reshape(-1)):
        fit = _spectrum_slope(freqs, levels[:, j], null[:, j],
                              f_span_hz=f_span_hz, max_gap_oct=max_gap_oct,
                              min_points=min_points)
        out.append(_SpectrumSlope(
            angle_deg=float(angle), slope_db_per_oct=fit.slope_db_per_oct,
            intercept_db=fit.intercept_db, n_points=fit.n_points,
            residual_db=fit.residual_db, supported=fit.supported, reason=fit.reason))
    return tuple(out)


@dataclass(frozen=True, eq=False)
class SlopeMismatch:
    e_slope_db_per_oct: float | None
    fit_residual_db: float | None
    n_points: int
    n_angles: int
    f_span_hz: tuple[float, float]
    max_gap_oct: float
    min_points: int
    weight_rule: str
    support: tuple[str, ...]
    unknown: tuple[str, ...]
    accepted: bool
    reasons: tuple[str, ...]
    refused_angles: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "e_slope_db_per_oct": self.e_slope_db_per_oct,
            "fit_residual_db": self.fit_residual_db,
            "n_points": self.n_points,
            "n_angles": self.n_angles,
            "f_span_hz": self.f_span_hz,
            "max_gap_oct": self.max_gap_oct,
            "min_points": self.min_points,
            "weight_rule": self.weight_rule,
            "support": list(self.support),
            "unknown": list(self.unknown),
            "accepted": self.accepted,
            "reasons": list(self.reasons),
            "refused_angles": list(self.refused_angles),
        })


def slope_mismatch(
    pattern: PatternRecord,
    reference: PatternRecord,
    *,
    f_span_hz: tuple[float, float],
    max_gap_oct: float = DEFAULT_MAX_GAP_OCT,
    min_points: int = DEFAULT_MIN_SLOPE_POINTS,
    dir_weights: Any | None = None,
) -> SlopeMismatch:
    """``E_slope`` between two patterns' local ``dD/dlog2(f)`` over a declared span.

    Both patterns must share the same frequency and angle grids.  A fit is made per common angle
    on supported (finite, non-null) stored samples only; an angle whose support is insufficient
    is reported as a typed refusal rather than interpolated or treated as zero.
    """
    reasons = list(_record_reasons(pattern))
    ref_reasons = list(_record_reasons(reference))
    f_a = np.asarray(pattern.freqs_hz, dtype=float).reshape(-1)
    f_b = np.asarray(reference.freqs_hz, dtype=float).reshape(-1)
    a_a = np.asarray(pattern.angles_deg, dtype=float).reshape(-1)
    a_b = np.asarray(reference.angles_deg, dtype=float).reshape(-1)
    if not np.array_equal(f_a, f_b):
        ref_reasons.append("REFERENCE_GRID_MISMATCH: frequency grids differ")
    if not np.array_equal(a_a, a_b):
        ref_reasons.append("REFERENCE_GRID_MISMATCH: angle grids differ")
    lo, hi = float(f_span_hz[0]), float(f_span_hz[1])
    if not (math.isfinite(lo) and math.isfinite(hi) and lo > 0.0 and hi > lo):
        ref_reasons.append("UNSUPPORTED_FREQUENCY_BAND: invalid slope span")

    if reasons or ref_reasons:
        return SlopeMismatch(
            e_slope_db_per_oct=None, fit_residual_db=None, n_points=0, n_angles=0,
            f_span_hz=(lo, hi), max_gap_oct=float(max_gap_oct), min_points=int(min_points),
            weight_rule="not_evaluated",
            support=tuple(dict.fromkeys(pattern.support + reference.support)),
            unknown=tuple(dict.fromkeys(pattern.unknown + reference.unknown)),
            accepted=False, reasons=tuple(reasons + ref_reasons), refused_angles=())

    fits_a = local_slopes(pattern, f_span_hz=(lo, hi), max_gap_oct=max_gap_oct,
                          min_points=min_points)
    fits_b = local_slopes(reference, f_span_hz=(lo, hi), max_gap_oct=max_gap_oct,
                          min_points=min_points)

    common_slopes: list[float] = []
    common_angles: list[float] = []
    residuals: list[float] = []
    n_points = 0
    refused: list[str] = []
    for fit_a, fit_b in zip(fits_a, fits_b):
        angle = float(fit_a.angle_deg)
        if fit_a.supported and fit_b.supported:
            common_angles.append(angle)
            common_slopes.append(float(fit_a.slope_db_per_oct - fit_b.slope_db_per_oct))
            residuals.extend([float(fit_a.residual_db), float(fit_b.residual_db)])
            n_points += int(fit_a.n_points) + int(fit_b.n_points)
        else:
            why = fit_a.reason or fit_b.reason or "unsupported"
            refused.append(f"{angle:g} deg: {why}")

    if not common_angles:
        return SlopeMismatch(
            e_slope_db_per_oct=None, fit_residual_db=None, n_points=0, n_angles=0,
            f_span_hz=(lo, hi), max_gap_oct=float(max_gap_oct), min_points=int(min_points),
            weight_rule="not_evaluated",
            support=tuple(dict.fromkeys(pattern.support + reference.support
                                        + ("slope:least_squares_log2f",))),
            unknown=tuple(dict.fromkeys(pattern.unknown + reference.unknown)),
            accepted=False,
            reasons=("INSUFFICIENT_SLOPE_SUPPORT: no common angle has a supported local fit "
                     "in the declared span",),
            refused_angles=tuple(refused))

    angles_arr = np.asarray(common_angles, dtype=float)
    wd = direction_weights(angles_arr, dir_weights)
    slopes_arr = np.asarray(common_slopes, dtype=float)
    e = float(math.sqrt(float((np.square(slopes_arr) * wd).sum() / float(wd.sum()))))
    residual = float(np.sqrt(np.mean(np.square(residuals)))) if residuals else None
    return SlopeMismatch(
        e_slope_db_per_oct=e,
        fit_residual_db=residual,
        n_points=int(n_points),
        n_angles=int(angles_arr.size),
        f_span_hz=(lo, hi),
        max_gap_oct=float(max_gap_oct),
        min_points=int(min_points),
        weight_rule="caller_supplied" if dir_weights is not None else "interval_trapezoid_deg",
        support=tuple(dict.fromkeys(pattern.support + reference.support
                                    + ("slope:least_squares_log2f", "no_interpolation"))),
        unknown=tuple(dict.fromkeys(pattern.unknown + reference.unknown)),
        accepted=True,
        reasons=(),
        refused_angles=tuple(refused),
    )


# --------------------------------------------------------------------------- main-lobe transition


@dataclass(frozen=True, eq=False)
class MainLobeTransition:
    frequencies_hz: tuple[float, ...]
    width_deg: tuple[float, ...]
    status: tuple[str, ...]
    censored_lower_bound_hz: tuple[float, ...]
    onset_hz: float | None
    supported_band_hz: tuple[float, float] | None
    width_slope_deg_per_oct: float | None
    fit_residual_deg: float | None
    n_points: int
    monotonicity: str | None
    curvature: str | None
    support: tuple[str, ...]
    unknown: tuple[str, ...]
    accepted: bool
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "frequencies_hz": self.frequencies_hz,
            "width_deg": self.width_deg,
            "status": self.status,
            "censored_lower_bound_hz": self.censored_lower_bound_hz,
            "onset_hz": self.onset_hz,
            "supported_band_hz": self.supported_band_hz,
            "width_slope_deg_per_oct": self.width_slope_deg_per_oct,
            "fit_residual_deg": self.fit_residual_deg,
            "n_points": self.n_points,
            "monotonicity": self.monotonicity,
            "curvature": self.curvature,
            "support": list(self.support),
            "unknown": list(self.unknown),
            "accepted": self.accepted,
            "reasons": list(self.reasons),
            "censored_is_not_180deg": True,
        })


def _sign_word(values: np.ndarray) -> str:
    if values.size == 0:
        return "undefined"
    tol = 1e-9
    pos = np.any(values > tol)
    neg = np.any(values < -tol)
    if pos and not neg:
        return "nondecreasing"
    if neg and not pos:
        return "nonincreasing"
    if not pos and not neg:
        return "flat"
    return "nonmonotone"


def main_lobe_transition(
    record: PatternRecord,
    *,
    drop_db: float = 6.0,
    max_gap_oct: float = DEFAULT_MAX_GAP_OCT,
    min_points: int = DEFAULT_MIN_SLOPE_POINTS,
    f_span_hz: tuple[float, float] | None = None,
) -> MainLobeTransition:
    """Per-frequency main-lobe -6 dB width and a contiguous supported-band width slope.

    ``width_deg`` is the full width from ``acoustic_v2.main_lobe``.  When a side is censored the
    returned number is the sampled range edge = a **lower bound** (``status == "censored"``), never
    a 180 deg measurement.  The log-frequency width slope is fitted only on one contiguous run of
    ``valid`` samples with no nulls and no gaps larger than ``max_gap_oct``; censored or null
    samples break the run and are never interpolated through.
    """
    reasons = list(_record_reasons(record, need_zero=True))
    if not (math.isfinite(float(drop_db)) and 0.0 < float(drop_db) < 120.0):
        raise ValueError(f"drop_db must be finite and in (0, 120), got {drop_db!r}")
    freqs = np.asarray(record.freqs_hz, dtype=float).reshape(-1)
    angles = np.asarray(record.angles_deg, dtype=float).reshape(-1)
    levels = np.asarray(record.levels_db, dtype=float)
    spans = tuple(record.support)
    unknown = tuple(record.unknown)

    if reasons:
        return MainLobeTransition(
            frequencies_hz=tuple(float(x) for x in freqs), width_deg=(),
            status=(), censored_lower_bound_hz=(), onset_hz=None, supported_band_hz=None,
            width_slope_deg_per_oct=None, fit_residual_deg=None, n_points=0,
            monotonicity=None, curvature=None, support=spans + ("main_lobe:acoustic_v2",),
            unknown=unknown, accepted=False, reasons=tuple(reasons))

    lo = float(freqs[0]) if f_span_hz is None else float(f_span_hz[0])
    hi = float(freqs[-1]) if f_span_hz is None else float(f_span_hz[1])

    widths: list[float] = []
    status: list[str] = []
    for i in range(freqs.size):
        res = acoustic_v2.main_lobe(angles, levels[i, :], drop_db=float(drop_db))
        widths.append(float(res["width_deg"]))
        status.append(str(res["status"]))

    supported = np.asarray(
        [st == "valid" and math.isfinite(w) for st, w in zip(status, widths)], dtype=bool)
    in_span = (freqs >= lo) & (freqs <= hi)
    usable = supported & in_span

    # Longest contiguous run of usable samples with no log-frequency gap above the declaration.
    def _runs() -> list[list[int]]:
        runs: list[list[int]] = []
        current: list[int] = []
        for i in range(freqs.size):
            if not usable[i]:
                if current:
                    runs.append(current)
                    current = []
                continue
            if current:
                gap = math.log2(freqs[i]) - math.log2(freqs[current[-1]])
                if gap > float(max_gap_oct):
                    runs.append(current)
                    current = []
            current.append(int(i))
        if current:
            runs.append(current)
        return runs

    runs = _runs()
    run = max(runs, key=lambda r: (len(r),
                                   math.log2(freqs[r[-1]]) - math.log2(freqs[r[0]]))) if runs else []
    censored = tuple(float(freqs[i]) for i in range(freqs.size)
                     if status[i] != "valid" and in_span[i])

    if len(run) < int(min_points):
        return MainLobeTransition(
            frequencies_hz=tuple(float(x) for x in freqs),
            width_deg=tuple(widths), status=tuple(status),
            censored_lower_bound_hz=censored, onset_hz=None, supported_band_hz=None,
            width_slope_deg_per_oct=None, fit_residual_deg=None, n_points=int(len(run)),
            monotonicity=None, curvature=None,
            support=spans + ("main_lobe:acoustic_v2", "censored_reported_as_lower_bound"),
            unknown=unknown, accepted=False,
            reasons=(f"INSUFFICIENT_MAIN_LOBE_SUPPORT: longest contiguous supported run has "
                     f"{len(run)} point(s) (need >= {int(min_points)}) in "
                     f"[{lo:.6g}, {hi:.6g}] Hz",))

    r = np.asarray(run, dtype=int)
    lf = np.log2(freqs[r])
    w = np.asarray([widths[i] for i in r], dtype=float)
    design = np.vstack([lf, np.ones_like(lf)]).T
    coef, _res, _rank, _sv = np.linalg.lstsq(design, w, rcond=None)
    fit = design @ coef
    residual = float(np.sqrt(np.mean(np.square(w - fit))))
    diffs = np.diff(w)
    second = np.diff(w, n=2)
    monotonicity = _sign_word(diffs)
    if second.size == 0:
        curvature = "undefined"
    else:
        curvature = _sign_word(second)

    return MainLobeTransition(
        frequencies_hz=tuple(float(x) for x in freqs),
        width_deg=tuple(widths), status=tuple(status),
        censored_lower_bound_hz=censored,
        onset_hz=float(freqs[r[0]]),
        supported_band_hz=(float(freqs[r[0]]), float(freqs[r[-1]])),
        width_slope_deg_per_oct=float(coef[0]),
        fit_residual_deg=residual,
        n_points=int(r.size),
        monotonicity=monotonicity,
        curvature=curvature,
        support=spans + ("main_lobe:acoustic_v2", "censored_reported_as_lower_bound",
                         "fit:contiguous_supported_band", "no_interpolation"),
        unknown=unknown,
        accepted=True,
        reasons=(),
    )


# --------------------------------------------------------------------------- overlap weight


@dataclass(frozen=True, eq=False)
class OverlapWeight:
    weight: float
    branch_a_db: float | None
    branch_b_db: float | None
    support_a: bool
    support_b: bool
    requested_band_hz: tuple[float, float] | None
    evaluated_band_hz: tuple[float, float] | None
    band_matches_requested: bool | None
    starved_branch: str | None
    flags: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "weight": self.weight,
            "branch_a_db": self.branch_a_db,
            "branch_b_db": self.branch_b_db,
            "support_a": self.support_a,
            "support_b": self.support_b,
            "requested_band_hz": self.requested_band_hz,
            "evaluated_band_hz": self.evaluated_band_hz,
            "band_matches_requested": self.band_matches_requested,
            "starved_branch": self.starved_branch,
            "flags": list(self.flags),
        })


def _bands_match(a: tuple[float, float] | None, b: tuple[float, float] | None) -> bool | None:
    if a is None or b is None:
        return None
    return bool(np.isclose(a[0], b[0], rtol=1e-9, atol=0.0)
                and np.isclose(a[1], b[1], rtol=1e-9, atol=0.0))


def overlap_weight(
    branch_a_db: float | None,
    branch_b_db: float | None,
    *,
    support_a: bool = True,
    support_b: bool = True,
    requested_band_hz: tuple[float, float] | None = None,
    evaluated_band_hz: tuple[float, float] | None = None,
    starvation_floor_db: float = DEFAULT_STARVATION_FLOOR_DB,
) -> OverlapWeight:
    """Fixed-filter overlap weight ``w = 4ab/(a+b)^2`` from branch levels in dB.

    Returns ``w = 0`` whenever either branch is unsupported, non-finite or non-positive, and
    always carries both branch levels and support flags so a starved branch cannot be hidden.
    The band check compares the *requested* band with the *evaluated* band.
    """
    flags: list[str] = []
    if not support_a:
        flags.append("BRANCH_A_UNSUPPORTED")
    if not support_b:
        flags.append("BRANCH_B_UNSUPPORTED")
    a_db = None if branch_a_db is None else float(branch_a_db)
    b_db = None if branch_b_db is None else float(branch_b_db)
    if a_db is None or not math.isfinite(a_db):
        flags.append("BRANCH_A_NONFINITE")
        support_a = False
    if b_db is None or not math.isfinite(b_db):
        flags.append("BRANCH_B_NONFINITE")
        support_b = False

    matches = _bands_match(requested_band_hz, evaluated_band_hz)
    if matches is False:
        flags.append("EVALUATED_BAND_DIFFERS_FROM_REQUESTED")

    starved: str | None = None
    if support_a and support_b and a_db is not None and b_db is not None:
        if min(a_db, b_db) < float(starvation_floor_db):
            starved = "A" if a_db < b_db else "B"
            flags.append(f"BRANCH_STARVED_{starved}")

    if not (support_a and support_b):
        return OverlapWeight(
            weight=0.0, branch_a_db=a_db, branch_b_db=b_db,
            support_a=bool(support_a), support_b=bool(support_b),
            requested_band_hz=requested_band_hz, evaluated_band_hz=evaluated_band_hz,
            band_matches_requested=matches, starved_branch=starved, flags=tuple(flags))

    a = 10.0 ** (float(a_db) / 20.0)
    b = 10.0 ** (float(b_db) / 20.0)
    if a <= 0.0 or b <= 0.0:
        flags.append("NONPOSITIVE_MAGNITUDE")
        return OverlapWeight(
            weight=0.0, branch_a_db=a_db, branch_b_db=b_db,
            support_a=True, support_b=True,
            requested_band_hz=requested_band_hz, evaluated_band_hz=evaluated_band_hz,
            band_matches_requested=matches, starved_branch=starved, flags=tuple(flags))

    weight = float(4.0 * a * b / (a + b) ** 2)
    return OverlapWeight(
        weight=weight, branch_a_db=a_db, branch_b_db=b_db,
        support_a=True, support_b=True,
        requested_band_hz=requested_band_hz, evaluated_band_hz=evaluated_band_hz,
        band_matches_requested=matches, starved_branch=starved, flags=tuple(flags))


def overlap_report(
    branch_a_db: Sequence[float] | np.ndarray,
    branch_b_db: Sequence[float] | np.ndarray,
    *,
    support_a: Sequence[bool] | np.ndarray | None = None,
    support_b: Sequence[bool] | np.ndarray | None = None,
    requested_band_hz: tuple[float, float] | None = None,
    evaluated_band_hz: tuple[float, float] | None = None,
    starvation_floor_db: float = DEFAULT_STARVATION_FLOOR_DB,
) -> dict[str, Any]:
    """Per-frequency overlap weight series plus branch levels/support and a band check."""
    a = np.asarray(branch_a_db, dtype=float).reshape(-1)
    b = np.asarray(branch_b_db, dtype=float).reshape(-1)
    if a.size != b.size:
        raise ValueError("branch level arrays must be the same length")
    sa = np.ones(a.size, dtype=bool) if support_a is None else np.asarray(support_a, bool).reshape(-1)
    sb = np.ones(b.size, dtype=bool) if support_b is None else np.asarray(support_b, bool).reshape(-1)
    if sa.size != a.size or sb.size != a.size:
        raise ValueError("support arrays must match the branch level length")
    per = [overlap_weight(a[i], b[i], support_a=bool(sa[i]), support_b=bool(sb[i]),
                          starvation_floor_db=starvation_floor_db)
           for i in range(a.size)]
    weights = np.asarray([p.weight for p in per], dtype=float)
    matches = _bands_match(requested_band_hz, evaluated_band_hz)
    flags = sorted({flag for p in per for flag in p.flags})
    if matches is False and "EVALUATED_BAND_DIFFERS_FROM_REQUESTED" not in flags:
        flags.append("EVALUATED_BAND_DIFFERS_FROM_REQUESTED")
    starved = sorted({p.starved_branch for p in per if p.starved_branch})
    return _jsonable({
        "weight": weights,
        "weight_mean": float(weights.mean()) if weights.size else None,
        "weight_min": float(weights.min()) if weights.size else None,
        "branch_a_db": a,
        "branch_b_db": b,
        "support_a": sa,
        "support_b": sb,
        "n_supported": int(np.count_nonzero(sa & sb)),
        "requested_band_hz": requested_band_hz,
        "evaluated_band_hz": evaluated_band_hz,
        "band_matches_requested": matches,
        "starved_branches": starved,
        "flags": flags,
        "formula": "4ab/(a+b)^2 with a=10**(a_db/20), b=10**(b_db/20)",
    })


# --------------------------------------------------------------------------- guards / identity


def plane_guard(record: PatternRecord, expected_plane: str) -> tuple[str, ...]:
    """Flag a swapped/mislabelled plane (H vs V) before it can be scored silently."""
    expected = str(expected_plane).upper()
    flags: list[str] = []
    if expected not in ("H", "V"):
        raise ValueError(f"expected_plane must be 'H' or 'V', got {expected_plane!r}")
    if str(record.plane).upper() != expected:
        flags.append(f"PLANE_SWAP: record plane {record.plane!r} != expected {expected!r}")
    return tuple(flags)


def coverage_guard(
    record: PatternRecord,
    *,
    declared_full_width_deg: float | None = None,
    tol_deg: float = 1e-9,
) -> tuple[str, ...]:
    """Flag half-angle/full-angle confusion and an asymmetric cut grid.

    If ``declared_full_width_deg`` is given, the grid must reach at least ``half`` of it on both
    sides; a grid that reaches only the half-width is the classic doubled/halved-angle bug.
    """
    flags: list[str] = []
    a = np.asarray(record.angles_deg, dtype=float).reshape(-1)
    if a.size == 0:
        return ("EMPTY_ANGLE_GRID",)
    if np.max(np.abs(a + a[::-1])) > 1e-9:
        flags.append("ASYMMETRIC_ANGLE_GRID: cut is not symmetric about 0 deg")
    if declared_full_width_deg is not None:
        half = float(declared_full_width_deg) / 2.0
        reach = float(np.max(np.abs(a)))
        if reach < half - float(tol_deg):
            flags.append(
                f"HALF_ANGLE_MISMATCH: grid reaches only {reach:g} deg but a declared full "
                f"width of {float(declared_full_width_deg):g} deg needs +/-{half:g} deg")
    return tuple(flags)


def content_identity(payload: bytes) -> str:
    """SHA-256 of raw bytes; the same bytes at a new path/mtime keep the same identity."""
    return hashlib.sha256(bytes(payload)).hexdigest()


def file_content_identity(path: str | Path) -> str:
    return content_identity(Path(path).read_bytes())


def pattern_identity(record: PatternRecord) -> str:
    """Content identity of a pattern record (grids, levels, nulls and labels), not its path."""
    h = hashlib.sha256()
    h.update(METHOD_VERSION.encode("utf-8"))
    h.update(str(record.plane).encode("utf-8"))
    for arr, dtype in ((record.freqs_hz, "<f8"), (record.angles_deg, "<f8"),
                       (record.levels_db, "<f8")):
        h.update(np.ascontiguousarray(np.asarray(arr, dtype=dtype)).tobytes())
    h.update(np.ascontiguousarray(np.asarray(record.null_mask, dtype=np.uint8)).tobytes())
    for text in (record.reference, record.reference_status, record.source,
                 record.fidelity, record.asset_id):
        h.update(str(text).encode("utf-8"))
        h.update(b"\x00")
    h.update(str(float(record.floor_db)).encode("ascii"))
    return h.hexdigest()


# --------------------------------------------------------------------------- one-case report


def case_report(
    pattern: PatternRecord,
    *,
    a_m: float | None = None,
    reference: PatternRecord | None = None,
    band: compat.BandSelection | None = None,
    f_band_hz: tuple[float, float] | None = None,
    f_span_hz: tuple[float, float] | None = None,
    freq_weights: Any | None = None,
    dir_weights: Any | None = None,
    max_gap_oct: float = DEFAULT_MAX_GAP_OCT,
    min_points: int = DEFAULT_MIN_SLOPE_POINTS,
    c: float | None = None,
    overlap: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Serialize one comparison case (level + slope + main lobe + optional overlap).

    The report explicitly carries ``no_phase_claim``, ``no_ranking_claim`` and
    ``no_production_objective``.  It is JSON-safe (``json.dumps(..., allow_nan=False)`` works).
    """
    if reference is None:
        if a_m is None:
            raise ValueError("case_report needs a_m or a reference record")
        ref = piston_record(pattern.plane, pattern.freqs_hz, pattern.angles_deg, float(a_m), c=c)
        ref_identity = f"ANALYTIC_PISTON:a={float(a_m):.12g}"
        ref_fidelity = "ANALYTIC_PISTON"
    else:
        ref = reference
        ref_identity = reference.reference
        ref_fidelity = reference.fidelity

    span = f_span_hz
    if span is None:
        if band is not None:
            span = (float(band.f_lo_hz), float(band.f_hi_hz))
        elif f_band_hz is not None:
            span = (float(f_band_hz[0]), float(f_band_hz[1]))
        else:
            span = (float(pattern.freqs_hz[0]), float(pattern.freqs_hz[-1]))

    level = level_mismatch(
        pattern, a_m=None if reference is not None else a_m, reference=reference,
        band=band, f_band_hz=f_band_hz, freq_weights=freq_weights,
        dir_weights=dir_weights, c=c)
    slope = slope_mismatch(
        pattern, ref, f_span_hz=span, max_gap_oct=max_gap_oct,
        min_points=min_points, dir_weights=dir_weights)
    main = main_lobe_transition(
        pattern, max_gap_oct=max_gap_oct, min_points=min_points, f_span_hz=span)

    support = tuple(dict.fromkeys(pattern.support + ref.support))
    unknown = tuple(dict.fromkeys(pattern.unknown + ref.unknown))
    return _jsonable({
        "metric": METHOD_VERSION,
        "plane": pattern.plane,
        "pattern": pattern.summary(),
        "reference": {
            "identity": ref_identity,
            "fidelity": ref_fidelity,
            "record": ref.summary(),
        },
        "band_hz": None if band is None else [float(band.f_lo_hz), float(band.f_hi_hz)],
        "f_span_hz": [float(span[0]), float(span[1])],
        "level": level.to_dict(),
        "slope": slope.to_dict(),
        "main_lobe": main.to_dict(),
        "overlap": _jsonable(overlap) if overlap is not None else None,
        "support": list(support),
        "unknown": list(unknown),
        "identity": pattern_identity(pattern),
        "no_phase_claim": True,
        "phase_claimed": False,
        "no_ranking_claim": True,
        "no_production_objective": True,
        "cohort_note": ("compare only within the same distance/source/fidelity/grid; "
                        "this report makes no archive ranking claim"),
    })
