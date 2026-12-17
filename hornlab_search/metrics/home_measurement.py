"""Home two-way plane measurement kernel (W1, research profile).

Pure numpy.  No I/O, no database, no ranking and no production-objective change.

The kernel measures one connected main-lobe width per frequency from a signed polar cut
and reduces a clipped band to a log-frequency trapezoid mean, RMS wobble about that mean,
and a separate angle miss.  It follows the 2026-12-09 architecture decisions D2/D3 and
SCORING_REVIEW section A:

* bands H 900-8000 Hz and V 1600-8000 Hz are resolved per plane;
* frequency support needs at least three real in-band bins, both band endpoints bracketed
  by real bins, and every full raw log-frequency gap (including the bracket around a
  clipped endpoint) no larger than the screening cap;
* only a missing boundary width is inserted, by linear interpolation in log2(f) between
  its two real neighbours; interiors are never densified or bridged;
* the level threshold is the exact half-pressure constant from ``metrics/polar.py`` and
  crossings are linear in dB versus angle;
* a connected main lobe uses the first signed crossing each side.  Disconnected islands
  are counted and flagged, never merged.  A missing side or open tail is ``censored`` and
  keeps a lower bound only;
* the trapezoid weights are normalised on the clipped grid; statistics are centred at the
  first width so a constant series is exactly zero wobble;
* the ordering key is ``(max(rms_H, rms_V), sqrt((rms_H^2 + rms_V^2) / 2), artifact)``:
  equal plane influence, worst plane first, and no tie-break by closeness to 80/50 deg.

Statuses are explicit and mutually exclusive: ``valid``, ``censored``, ``missing``,
``unsupported`` and ``failed``.  A value is never a fill or a sentinel.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .evidence import artifact_id as _artifact_id
from .polar import DB_FLOOR, _threshold_db

__all__ = [
    "STATUS_VALID", "STATUS_CENSORED", "STATUS_MISSING", "STATUS_UNSUPPORTED",
    "STATUS_FAILED", "STATUSES",
    "PlanePolicy", "HomePolicy", "HOME_POLICY_V1",
    "Quantity", "BandSupport", "PlaneMeasurement", "HomeMeasurement", "HomeOrderKey",
    "FitInputSupport",
    "measure_plane", "measure_home", "measurement_profile_payload",
    "measurement_profile_id", "measurement_order_key", "fit_input_support",
]

STATUS_VALID = "valid"
STATUS_CENSORED = "censored"
STATUS_MISSING = "missing"
STATUS_UNSUPPORTED = "unsupported"
STATUS_FAILED = "failed"
STATUSES = (STATUS_VALID, STATUS_CENSORED, STATUS_MISSING, STATUS_UNSUPPORTED, STATUS_FAILED)

_ANGLE_TOL = 1e-9
_FREQ_RTOL = 1e-9
_KERNEL_VERSION = "home-measurement-v1"
_WORST_STATUS_ORDER = {
    STATUS_FAILED: 0,
    STATUS_UNSUPPORTED: 1,
    STATUS_MISSING: 2,
    STATUS_CENSORED: 3,
    STATUS_VALID: 4,
}


def _close(x: float, y: float, *, rtol: float = _FREQ_RTOL) -> bool:
    """Tolerance for an exact stored boundary sample."""
    return abs(float(x) - float(y)) <= rtol * max(1.0, abs(float(x)), abs(float(y)))


def _finite_or_none(x) -> float | None:
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


@dataclass(frozen=True)
class PlanePolicy:
    """Resolved policy for one plane.

    ``comment`` and ``source_path`` are provenance annotations and are deliberately not
    part of :func:`measurement_profile_id`.
    """

    band_lo_hz: float
    band_hi_hz: float
    angle_lo_deg: float
    angle_hi_deg: float
    drop_db: float = 6.0
    min_bins: int = 3
    max_gap_oct: float = 0.5
    comment: str = ""
    source_path: str = ""

    def __post_init__(self) -> None:
        values = (self.band_lo_hz, self.band_hi_hz, self.angle_lo_deg, self.angle_hi_deg,
                  self.drop_db, self.max_gap_oct)
        if not all(math.isfinite(float(v)) for v in values):
            raise ValueError("PlanePolicy: numeric fields must be finite")
        if self.band_lo_hz <= 0.0:
            raise ValueError("PlanePolicy: band_lo_hz must be positive")
        if self.band_hi_hz <= self.band_lo_hz:
            raise ValueError("PlanePolicy: band_hi_hz must exceed band_lo_hz")
        if self.angle_hi_deg <= self.angle_lo_deg:
            raise ValueError("PlanePolicy: angle_hi_deg must exceed angle_lo_deg")
        if self.drop_db <= 0.0:
            raise ValueError("PlanePolicy: drop_db must be positive")
        if int(self.min_bins) != self.min_bins or self.min_bins < 3:
            raise ValueError("PlanePolicy: min_bins must be an integer >= 3")
        if self.max_gap_oct <= 0.0:
            raise ValueError("PlanePolicy: max_gap_oct must be positive")


@dataclass(frozen=True)
class HomePolicy:
    """Resolved Home profile: independent H and V plane policies plus kernel identity."""

    h: PlanePolicy
    v: PlanePolicy
    kernel_version: str = _KERNEL_VERSION
    comment: str = ""
    source_path: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.h, PlanePolicy) or not isinstance(self.v, PlanePolicy):
            raise TypeError("HomePolicy: h and v must be PlanePolicy")
        if not str(self.kernel_version):
            raise ValueError("HomePolicy: kernel_version must not be empty")


#: The 80 x 50 Home profile.  The legacy Explorer 880/1568 Hz policy is a different,
#: recorded profile and is never silently substituted for this one.
HOME_POLICY_V1 = HomePolicy(
    h=PlanePolicy(900.0, 8000.0, 75.0, 85.0),
    v=PlanePolicy(1600.0, 8000.0, 45.0, 55.0),
)


@dataclass(frozen=True)
class Quantity:
    """One measured output.  ``value`` is None whenever ``status`` is not ``valid``."""

    value: float | None
    unit: str
    status: str
    reason: str = ""


@dataclass(frozen=True)
class BandSupport:
    """Evidence that the stored frequency grid supports the requested band."""

    status: str
    reason: str
    band_lo_hz: float
    band_hi_hz: float
    n_in_band_bins: int = 0
    n_grid_bins: int = 0
    observed_span_oct: float = 0.0
    max_internal_gap_oct: float = 0.0
    max_full_gap_oct: float = 0.0
    edge_gap_oct: tuple[float, float] = (0.0, 0.0)
    interpolated_edges: tuple[bool, bool] = (False, False)
    bracket_lo_hz: float | None = None
    bracket_hi_hz: float | None = None


@dataclass(frozen=True)
class PlaneMeasurement:
    """Immutable measurement record for one plane.

    ``bin_*`` tuples follow the clipped grid: the requested lower boundary when it was
    interpolated, every real in-band bin, then the requested upper boundary when it was
    interpolated.  ``bin_widths_deg[i]`` is None for a censored bin; its lower bound is in
    ``bin_lower_bounds_deg[i]``.  ``bin_outermost_widths_deg`` and ``bin_island_counts``
    are diagnostics and never feed the statistics.
    """

    plane: str
    status: str
    reason: str
    policy_id: str
    band_lo_hz: float
    band_hi_hz: float
    angle_lo_deg: float
    angle_hi_deg: float
    drop_db: float
    threshold_db: float
    mean: Quantity
    rms: Quantity
    miss: Quantity
    largest_abs_residual: Quantity
    largest_abs_residual_hz: float | None
    support: BandSupport
    bin_freqs_hz: tuple[float, ...] = ()
    bin_weights: tuple[float, ...] = ()
    bin_widths_deg: tuple[float | None, ...] = ()
    bin_statuses: tuple[str, ...] = ()
    bin_lower_bounds_deg: tuple[float | None, ...] = ()
    bin_outermost_widths_deg: tuple[float | None, ...] = ()
    bin_island_counts: tuple[int, ...] = ()
    multilobe: bool = False
    island_count: int = 0
    n_bins_used: int = 0
    n_censored_bins: int = 0


@dataclass(frozen=True)
class HomeOrderKey:
    """Symmetric Home ordering key for two valid planes.

    The third element is stable artifact identity for pagination only.  Native J, replay
    J, loading, CD and size are deliberately absent.
    """

    status: str
    worst_plane_rms_deg: float | None
    symmetric_rms_deg: float | None
    artifact_id: str = ""
    reason: str = ""

    def sort_key(self) -> tuple[float, float, str]:
        if self.status != STATUS_VALID:
            raise ValueError(f"HomeOrderKey: cannot sort status {self.status!r}: {self.reason}")
        assert self.worst_plane_rms_deg is not None
        assert self.symmetric_rms_deg is not None
        return (self.worst_plane_rms_deg, self.symmetric_rms_deg, self.artifact_id)


@dataclass(frozen=True)
class HomeMeasurement:
    """H and V measurement records from one independently resolved profile."""

    h: PlaneMeasurement
    v: PlaneMeasurement
    status: str
    reason: str
    policy_id: str
    kernel_version: str

    def order_key(self, artifact_id: str = "") -> HomeOrderKey:
        return measurement_order_key(self, artifact_id=artifact_id)


# ------------------------------------------------------------------ fit input support

@dataclass(frozen=True)
class FitInputSupport:
    """Typed support for the two scalar inputs of the Home search fitness.

    ``load_*`` describes the throat-load integral over the caller's stored grid;
    ``size_*`` describes the caller-supplied soft size penalty.  Statuses reuse the
    measurement taxonomy: absent input is ``missing``, malformed input is ``failed``,
    and a grid that cannot support the full integral is ``unsupported``.  A load record
    is ``valid`` only when at least one stored bin is in band and *every* stored
    in-band Re(z_throat) sample is finite, so a missing or partially finite impedance
    vector can never be read as a genuine zero deficit.  This is a completeness rule
    over the stored grid, not a new acoustic threshold.
    """

    load_status: str
    load_reason: str
    load_band_lo_hz: float
    load_band_hi_hz: float
    load_n_band_bins: int
    load_n_finite: int
    load_min_re_z: float | None
    size_status: str
    size_reason: str
    size_value: float | None


def fit_input_support(freqs_hz, z_throat, size_penalty, *,
                      band_lo_hz: float, band_hi_hz: float) -> FitInputSupport:
    """Return typed load/size support for one candidate fitness evaluation.

    The caller supplies the resolved load band (``fit_input_support`` owns no default
    band) and the exact size penalty already used by the fitness.  This function never
    raises on a malformed response: it returns a typed record whose status is one of
    :data:`STATUSES`.  A non-valid status means the numeric fitness fallback must not be
    read as evidence about the missing input.
    """
    lo = float(band_lo_hz)
    hi = float(band_hi_hz)
    if not (math.isfinite(lo) and math.isfinite(hi) and lo < hi):
        raise ValueError("fit_input_support: band_lo_hz/band_hi_hz must be finite and increasing")

    load_status = STATUS_VALID
    load_reason = ""
    n_band = 0
    n_finite = 0
    min_re: float | None = None

    if z_throat is None:
        load_status = STATUS_MISSING
        load_reason = "no z_throat on the response"
    else:
        try:
            f = np.asarray(freqs_hz, dtype=float)
            z = np.asarray(z_throat)
            re = np.asarray(np.real(z), dtype=float)
        except (TypeError, ValueError, AttributeError) as exc:
            load_status = STATUS_FAILED
            load_reason = f"impedance input is not numeric: {exc}"
        else:
            if f.ndim != 1 or re.ndim != 1 or f.size != re.size:
                load_status = STATUS_FAILED
                load_reason = (
                    f"freqs_hz and Re(z_throat) must be 1-D with equal length; got "
                    f"{f.shape} and {re.shape}"
                )
            elif f.size == 0:
                load_status = STATUS_MISSING
                load_reason = "empty frequency/impedance input"
            else:
                band = (f >= lo) & (f <= hi)
                n_band = int(band.sum())
                if n_band == 0:
                    load_status = STATUS_UNSUPPORTED
                    load_reason = f"no stored frequency bin inside {lo:g}-{hi:g} Hz"
                else:
                    finite = np.isfinite(re[band])
                    n_finite = int(finite.sum())
                    if n_finite:
                        min_re = float(re[band][finite].min())
                    if n_finite == 0:
                        load_status = STATUS_UNSUPPORTED
                        load_reason = (
                            f"no finite Re(z_throat) sample inside {lo:g}-{hi:g} Hz"
                        )
                    elif n_finite < n_band:
                        load_status = STATUS_UNSUPPORTED
                        load_reason = (
                            f"{n_band - n_finite} of {n_band} in-band Re(z_throat) samples "
                            f"are non-finite; full stored-grid support is required"
                        )

    size_status = STATUS_VALID
    size_reason = ""
    size_value: float | None = None
    if size_penalty is None:
        size_status = STATUS_MISSING
        size_reason = "size_penalty is absent; fitness uses 0"
    else:
        try:
            raw_size = float(size_penalty)
        except (TypeError, ValueError):
            size_status = STATUS_FAILED
            size_reason = "size_penalty is not numeric; fitness uses 0"
        else:
            if not math.isfinite(raw_size):
                size_status = STATUS_FAILED
                size_reason = f"size_penalty {raw_size!r} is non-finite; fitness uses 0"
            else:
                size_value = float(raw_size)

    return FitInputSupport(
        load_status=load_status, load_reason=load_reason,
        load_band_lo_hz=lo, load_band_hi_hz=hi,
        load_n_band_bins=int(n_band), load_n_finite=int(n_finite),
        load_min_re_z=min_re,
        size_status=size_status, size_reason=size_reason, size_value=size_value,
    )


# ------------------------------------------------------------------ profile identity

def _plane_policy_payload(policy: PlanePolicy) -> dict:
    return {
        "band_lo_hz": float(policy.band_lo_hz),
        "band_hi_hz": float(policy.band_hi_hz),
        "angle_lo_deg": float(policy.angle_lo_deg),
        "angle_hi_deg": float(policy.angle_hi_deg),
        "drop_db": float(policy.drop_db),
        "min_bins": int(policy.min_bins),
        "max_gap_oct": float(policy.max_gap_oct),
    }


def measurement_profile_payload(policy: HomePolicy) -> dict:
    """Canonical content that defines the measurement profile.

    Paths, comments and display labels are excluded.  A change to the kernel version,
    a band, an angle window, the threshold or the support policy changes the id.
    """
    if not isinstance(policy, HomePolicy):
        raise TypeError("measurement_profile_payload: HomePolicy required")
    return {
        "kernel": str(policy.kernel_version),
        "weighting": "log2_frequency_trapezoid_normalized",
        "reference": "on_axis_per_frequency",
        "crossing": "first_connected_signed_side",
        "boundary": "interpolate_missing_width_in_log2_frequency",
        "threshold": "half_pressure_for_6db_else_literal",
        "statistics": "mean_rms_about_own_mean_no_clamp",
        "planes": {
            "h": _plane_policy_payload(policy.h),
            "v": _plane_policy_payload(policy.v),
        },
    }


def measurement_profile_id(policy: HomePolicy) -> str:
    """Domain-separated content id for a resolved Home measurement policy."""
    return _artifact_id("hf.measurement_profile", measurement_profile_payload(policy))


def _plane_policy_id(policy: PlanePolicy) -> str:
    return _artifact_id("hf.home_plane_policy", _plane_policy_payload(policy))


# ------------------------------------------------------------------ low-level helpers

@dataclass(frozen=True)
class _SupportPlan:
    support: BandSupport
    left_idx: int | None
    right_idx: int | None
    first_in: int | None
    last_in: int | None
    left_exact: bool
    right_exact: bool


def _bad_support(policy: PlanePolicy, status: str, reason: str) -> _SupportPlan:
    return _SupportPlan(
        support=BandSupport(status=status, reason=reason, band_lo_hz=float(policy.band_lo_hz),
                            band_hi_hz=float(policy.band_hi_hz)),
        left_idx=None, right_idx=None, first_in=None, last_in=None,
        left_exact=False, right_exact=False,
    )


def _build_support(freqs: np.ndarray, policy: PlanePolicy) -> _SupportPlan:
    """Check the raw frequency bracket and full gaps before any clipping.

    The left/right bracket indices are the immediate real neighbours of a missing band
    endpoint.  ``max_full_gap_oct`` covers the whole raw interval from a bracket to the
    first in-band bin, which the legacy Explorer helper checks only inside the band.
    """
    lo, hi = float(policy.band_lo_hz), float(policy.band_hi_hz)
    n = int(freqs.size)
    if n < 2:
        return _bad_support(policy, STATUS_UNSUPPORTED, "fewer than two stored frequency bins")

    i_lo = int(np.searchsorted(freqs, lo, side="left"))
    left_exact = i_lo < n and _close(float(freqs[i_lo]), lo)
    if left_exact:
        left_idx = first_in = i_lo
    else:
        left_idx = i_lo - 1
        first_in = i_lo
        if left_idx < 0 or first_in >= n:
            return _bad_support(
                policy, STATUS_UNSUPPORTED,
                f"stored grid {float(freqs[0]):g}-{float(freqs[-1]):g} Hz does not bracket "
                f"the lower band edge {lo:g} Hz",
            )

    i_hi = int(np.searchsorted(freqs, hi, side="left"))
    right_exact = i_hi < n and _close(float(freqs[i_hi]), hi)
    if right_exact:
        right_idx = last_in = i_hi
    else:
        right_idx = i_hi
        last_in = i_hi - 1
        if right_idx >= n or last_in < 0:
            return _bad_support(
                policy, STATUS_UNSUPPORTED,
                f"stored grid {float(freqs[0]):g}-{float(freqs[-1]):g} Hz does not bracket "
                f"the upper band edge {hi:g} Hz",
            )

    if first_in > last_in:
        return _bad_support(
            policy, STATUS_UNSUPPORTED,
            f"no real stored bin inside {lo:g}-{hi:g} Hz",
        )
    n_in = int(last_in - first_in + 1)
    if n_in < int(policy.min_bins):
        return _bad_support(
            policy, STATUS_UNSUPPORTED,
            f"only {n_in} real stored bin(s) inside {lo:g}-{hi:g} Hz "
            f"(minimum {int(policy.min_bins)})",
        )

    segment = freqs[left_idx:right_idx + 1]
    gaps = np.diff(np.log2(segment))
    max_full_gap = float(gaps.max()) if gaps.size else 0.0
    if max_full_gap > float(policy.max_gap_oct) * (1.0 + 1e-12):
        return _bad_support(
            policy, STATUS_UNSUPPORTED,
            f"largest full raw log-frequency gap {max_full_gap:.3f} oct exceeds the "
            f"{float(policy.max_gap_oct):g} oct screening cap",
        )

    in_band = freqs[first_in:last_in + 1]
    internal_gaps = np.diff(np.log2(in_band))
    max_internal = float(internal_gaps.max()) if internal_gaps.size else 0.0
    observed_span = float(math.log2(float(in_band[-1]) / float(in_band[0])))
    edge_lo = 0.0 if left_exact else float(math.log2(float(in_band[0]) / lo))
    edge_hi = 0.0 if right_exact else float(math.log2(hi / float(in_band[-1])))
    n_grid = n_in + (0 if left_exact else 1) + (0 if right_exact else 1)
    support = BandSupport(
        status=STATUS_VALID,
        reason="",
        band_lo_hz=lo,
        band_hi_hz=hi,
        n_in_band_bins=n_in,
        n_grid_bins=n_grid,
        observed_span_oct=observed_span,
        max_internal_gap_oct=max_internal,
        max_full_gap_oct=max_full_gap,
        edge_gap_oct=(edge_lo, edge_hi),
        interpolated_edges=(not left_exact, not right_exact),
        bracket_lo_hz=float(freqs[left_idx]),
        bracket_hi_hz=float(freqs[right_idx]),
    )
    return _SupportPlan(support=support, left_idx=left_idx, right_idx=right_idx,
                        first_in=first_in, last_in=last_in,
                        left_exact=left_exact, right_exact=right_exact)


@dataclass(frozen=True)
class _CutWidth:
    status: str
    width_deg: float | None
    reason: str
    lower_bound_deg: float | None = None
    outermost_width_deg: float | None = None
    island_count: int = 0


def _first_crossing(angles: np.ndarray, levels: np.ndarray, measured: np.ndarray,
                    i0: int, step: int, threshold: float) -> tuple[float | None, int | None, str]:
    """First inside -> outside crossing outward from the on-axis sample.

    Returns ``(crossing_deg, first_outside_index, reason)``.  A None crossing is censored.
    """
    j = i0
    while True:
        j2 = j + step
        if j2 < 0 or j2 >= angles.size:
            return None, None, "open tail: the pattern has not crossed the threshold at the angle-grid edge"
        if not measured[j2]:
            return None, None, "non-finite or -120 dB sentinel sample before the first crossing"
        inside = levels[j2] >= threshold
        if not inside:
            x0, x1 = (j2, j) if j2 < j else (j, j2)
            t = (threshold - levels[x0]) / (levels[x1] - levels[x0])
            crossing = float(angles[x0] + t * (angles[x1] - angles[x0]))
            return crossing, j2, ""
        j = j2


def _outermost_crossing(angles: np.ndarray, levels: np.ndarray, measured: np.ndarray,
                        i0: int, step: int, threshold: float) -> float | None:
    """Outermost inside -> outside crossing for diagnostics, or None if open."""
    last: float | None = None
    j = i0
    while True:
        j2 = j + step
        if j2 < 0 or j2 >= angles.size or not measured[j2]:
            return last
        inside = levels[j2] >= threshold
        if not inside and levels[j] >= threshold:
            x0, x1 = (j2, j) if j2 < j else (j, j2)
            t = (threshold - levels[x0]) / (levels[x1] - levels[x0])
            last = float(angles[x0] + t * (angles[x1] - angles[x0]))
        j = j2


def _count_islands(angles: np.ndarray, levels: np.ndarray, measured: np.ndarray,
                   start: int, step: int, threshold: float) -> int:
    """Count extra inside runs beyond the first outside sample on one side."""
    count = 0
    prev_inside = False
    j = start
    while 0 <= j < angles.size:
        if not measured[j]:
            break
        inside = levels[j] >= threshold
        if inside and not prev_inside:
            count += 1
        prev_inside = inside
        j += step
    return count


def _width_at(angles: np.ndarray, spl_row: np.ndarray, i0: int,
              drop_db: float) -> _CutWidth:
    """Connected first-crossing width from one signed cut."""
    threshold = _threshold_db(drop_db)
    raw = np.asarray(spl_row, dtype=float)
    if not np.isfinite(raw[i0]) or raw[i0] <= DB_FLOOR:
        return _CutWidth(STATUS_FAILED, None, "on-axis level is non-finite or the sentinel floor")
    measured = np.isfinite(raw) & (raw > DB_FLOOR)
    levels = raw - raw[i0]

    lower, lower_out, lower_reason = _first_crossing(angles, levels, measured, i0, -1, threshold)
    upper, upper_out, upper_reason = _first_crossing(angles, levels, measured, i0, 1, threshold)

    if lower is None or upper is None:
        lower_bound = None
        if lower is not None and upper is None and "open tail" in upper_reason:
            lower_bound = max(0.0, float(angles[-1]) - lower)
        elif upper is not None and lower is None and "open tail" in lower_reason:
            lower_bound = max(0.0, upper - float(angles[0]))
        elif lower is None and upper is None and "open tail" in lower_reason and "open tail" in upper_reason:
            lower_bound = max(0.0, float(angles[-1]) - float(angles[0]))
        reason = lower_reason or upper_reason
        return _CutWidth(STATUS_CENSORED, None, reason, lower_bound_deg=lower_bound)

    width = float(upper - lower)
    if not math.isfinite(width) or width < 0.0:
        return _CutWidth(STATUS_FAILED, None, "non-finite or negative connected width")

    islands = 0
    outermost_lower = _outermost_crossing(angles, levels, measured, i0, -1, threshold)
    outermost_upper = _outermost_crossing(angles, levels, measured, i0, 1, threshold)
    if lower_out is not None:
        islands += _count_islands(angles, levels, measured, lower_out - 1, -1, threshold)
    if upper_out is not None:
        islands += _count_islands(angles, levels, measured, upper_out + 1, 1, threshold)
    outermost = None
    if outermost_lower is not None and outermost_upper is not None:
        outermost = float(outermost_upper - outermost_lower)
    return _CutWidth(STATUS_VALID, width, "", lower_bound_deg=width,
                     outermost_width_deg=outermost, island_count=int(islands))


def _quantity_none(unit: str, status: str, reason: str) -> Quantity:
    return Quantity(value=None, unit=unit, status=status, reason=reason)


def _failed_plane(plane: str, policy: PlanePolicy, status: str, reason: str) -> PlaneMeasurement:
    support = BandSupport(status=status, reason=reason, band_lo_hz=float(policy.band_lo_hz),
                          band_hi_hz=float(policy.band_hi_hz))
    return PlaneMeasurement(
        plane=plane, status=status, reason=reason, policy_id=_plane_policy_id(policy),
        band_lo_hz=float(policy.band_lo_hz), band_hi_hz=float(policy.band_hi_hz),
        angle_lo_deg=float(policy.angle_lo_deg), angle_hi_deg=float(policy.angle_hi_deg),
        drop_db=float(policy.drop_db), threshold_db=float(_threshold_db(policy.drop_db)),
        mean=_quantity_none("deg", status, reason),
        rms=_quantity_none("deg", status, reason),
        miss=_quantity_none("deg", status, reason),
        largest_abs_residual=_quantity_none("deg", status, reason),
        largest_abs_residual_hz=None, support=support,
    )


# ------------------------------------------------------------------ public measurement

def measure_plane(freqs_hz, angles_deg, spl_db, policy: PlanePolicy,
                  *, plane: str = "h") -> PlaneMeasurement:
    """Measure one plane from a signed cut family.

    ``spl_db`` has shape ``(n_freq, n_angle)`` and contains absolute levels in dB.  The
    on-axis sample is the per-frequency reference.  Invalid data returns a typed record,
    never a fill; an invalid *policy* raises at ``PlanePolicy`` construction.
    """
    if not isinstance(policy, PlanePolicy):
        raise TypeError("measure_plane: PlanePolicy required")
    plane = str(plane)

    try:
        f = np.asarray(freqs_hz, dtype=float)
        a = np.asarray(angles_deg, dtype=float)
        s = np.asarray(spl_db, dtype=float)
    except (TypeError, ValueError) as exc:
        return _failed_plane(plane, policy, STATUS_FAILED, f"input is not numeric: {exc}")

    if f.size == 0 or a.size == 0 or s.size == 0:
        return _failed_plane(plane, policy, STATUS_MISSING, "empty frequency, angle or level input")
    if f.ndim != 1 or a.ndim != 1 or s.ndim != 2:
        return _failed_plane(plane, policy, STATUS_FAILED,
                             f"expected 1-D frequencies/angles and 2-D levels; got "
                             f"{f.shape}, {a.shape}, {s.shape}")
    if s.shape != (f.size, a.size):
        return _failed_plane(plane, policy, STATUS_FAILED,
                             f"level shape {s.shape} does not match frequencies {f.size} x "
                             f"angles {a.size}")
    if np.any(~np.isfinite(f)) or np.any(f <= 0.0) or np.any(np.diff(f) <= 0.0):
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "frequencies must be finite, positive and strictly increasing")
    if np.any(~np.isfinite(a)) or np.any(np.diff(a) <= 0.0):
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "angles must be finite and strictly ascending")
    if a.size < 3:
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "need at least three angular samples including 0 deg")
    i0 = int(np.argmin(np.abs(a)))
    if abs(float(a[i0])) > _ANGLE_TOL:
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "no exact 0-degree on-axis sample")
    if not (np.any(a < 0.0) and np.any(a > 0.0)):
        return _failed_plane(plane, policy, STATUS_UNSUPPORTED,
                             "angular support does not extend to both sides of 0 deg")

    plan = _build_support(f, policy)
    support = plan.support
    if support.status != STATUS_VALID:
        return _failed_plane(plane, policy, support.status, support.reason)

    assert plan.left_idx is not None and plan.right_idx is not None
    assert plan.first_in is not None and plan.last_in is not None
    widths: dict[int, _CutWidth] = {}
    for idx in range(plan.left_idx, plan.right_idx + 1):
        cut = _width_at(a, s[idx], i0, policy.drop_db)
        if cut.status == STATUS_FAILED:
            return _failed_plane(
                plane, policy, STATUS_FAILED,
                f"cut at {float(f[idx]):g} Hz is invalid: {cut.reason}",
            )
        widths[idx] = cut

    in_band_cuts = [widths[i] for i in range(plan.first_in, plan.last_in + 1)]
    in_band_censored = [i for i, cut in zip(range(plan.first_in, plan.last_in + 1), in_band_cuts)
                        if cut.status != STATUS_VALID]

    interpolated_left = interpolated_right = None
    boundary_issue: str | None = None
    if not plan.left_exact:
        left = widths[plan.left_idx]
        right = widths[plan.first_in]
        if left.status != STATUS_VALID or right.status != STATUS_VALID:
            boundary_issue = (
                f"lower boundary bracket {float(f[plan.left_idx]):g}-"
                f"{float(f[plan.first_in]):g} Hz cannot be interpolated: "
                f"a bracket width is censored"
            )
        else:
            t = ((math.log2(float(policy.band_lo_hz)) - math.log2(float(f[plan.left_idx]))) /
                 (math.log2(float(f[plan.first_in])) - math.log2(float(f[plan.left_idx]))))
            interpolated_left = float(left.width_deg + t * (right.width_deg - left.width_deg))
    if not plan.right_exact:
        left = widths[plan.last_in]
        right = widths[plan.right_idx]
        if left.status != STATUS_VALID or right.status != STATUS_VALID:
            boundary_issue = (
                f"upper boundary bracket {float(f[plan.last_in]):g}-"
                f"{float(f[plan.right_idx]):g} Hz cannot be interpolated: "
                f"a bracket width is censored"
            )
        else:
            t = ((math.log2(float(policy.band_hi_hz)) - math.log2(float(f[plan.last_in]))) /
                 (math.log2(float(f[plan.right_idx])) - math.log2(float(f[plan.last_in]))))
            interpolated_right = float(left.width_deg + t * (right.width_deg - left.width_deg))

    grid_freqs: list[float] = []
    grid_widths: list[float | None] = []
    grid_statuses: list[str] = []
    grid_lower: list[float | None] = []
    grid_outer: list[float | None] = []
    grid_islands: list[int] = []

    def append_bin(freq: float, width: float | None, status: str,
                   lower_bound: float | None, outermost: float | None, islands: int) -> None:
        if grid_freqs and not (freq > grid_freqs[-1]):
            raise AssertionError("clipped grid is not strictly increasing")
        grid_freqs.append(float(freq))
        grid_widths.append(None if width is None else float(width))
        grid_statuses.append(status)
        grid_lower.append(None if lower_bound is None else float(lower_bound))
        grid_outer.append(None if outermost is None else float(outermost))
        grid_islands.append(int(islands))

    if not plan.left_exact:
        append_bin(float(policy.band_lo_hz), interpolated_left,
                   STATUS_VALID if interpolated_left is not None else STATUS_CENSORED,
                   None if interpolated_left is None else interpolated_left, None, 0)
    for idx in range(plan.first_in, plan.last_in + 1):
        cut = widths[idx]
        append_bin(float(f[idx]), cut.width_deg, cut.status, cut.lower_bound_deg,
                   cut.outermost_width_deg, cut.island_count)
    if not plan.right_exact:
        append_bin(float(policy.band_hi_hz), interpolated_right,
                   STATUS_VALID if interpolated_right is not None else STATUS_CENSORED,
                   None if interpolated_right is None else interpolated_right, None, 0)

    grid_f = np.asarray(grid_freqs, dtype=float)
    d = np.diff(np.log2(grid_f))
    if d.size == 0 or np.any(d <= 0.0):
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "clipped grid has fewer than two distinct frequencies")
    w = np.zeros_like(grid_f)
    w[:-1] += d / 2.0
    w[1:] += d / 2.0
    total = float(d.sum())
    if not math.isfinite(total) or total <= 0.0:
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "clipped log-frequency span is not positive")
    w /= total
    if np.any(~np.isfinite(w)) or abs(float(w.sum()) - 1.0) > 1e-12:
        return _failed_plane(plane, policy, STATUS_FAILED,
                             "log-frequency weights are not finite and normalised")

    n_censored = sum(1 for value in grid_widths if value is None)
    multilobe = any(count > 0 for count in grid_islands)
    island_count = int(sum(grid_islands))
    reason = ""
    status = STATUS_VALID
    if in_band_censored or n_censored or boundary_issue is not None:
        status = STATUS_CENSORED
        idx = int(in_band_censored[0]) if in_band_censored else None
        if idx is not None:
            cut = widths[idx]
            reason = f"width at {float(f[idx]):g} Hz is censored: {cut.reason}"
        elif boundary_issue is not None:
            reason = boundary_issue
        else:
            reason = "a required boundary width is censored"
    elif multilobe:
        reason = (f"{island_count} disconnected lobe island(s) beyond the connected main "
                  f"lobe; default promotion pending review")

    mean = rms = miss = largest = _quantity_none("deg", status, reason)
    largest_hz: float | None = None
    if status == STATUS_VALID:
        values = np.asarray(grid_widths, dtype=float)
        if np.any(~np.isfinite(values)):
            return _failed_plane(plane, policy, STATUS_FAILED,
                                 "valid widths contain a non-finite value")
        # Centre arithmetic at the first width so a constant series is exactly zero wobble.
        base = float(values[0])
        delta = values - base
        mean_delta = float(np.dot(w, delta))
        mu = float(base + mean_delta)
        residual = delta - mean_delta
        variance = float(np.dot(w, residual * residual))
        if variance < 0.0 and variance > -1e-15:
            variance = 0.0
        sigma = float(math.sqrt(variance))
        if not (math.isfinite(mu) and math.isfinite(sigma)):
            return _failed_plane(plane, policy, STATUS_FAILED,
                                 "mean or RMS is not finite")
        miss_value = max(float(policy.angle_lo_deg) - mu, 0.0,
                         mu - float(policy.angle_hi_deg))
        j = int(np.argmax(np.abs(residual)))
        largest_value = float(abs(residual[j]))
        largest_hz = float(grid_f[j])
        mean = Quantity(mu, "deg", STATUS_VALID, "")
        rms = Quantity(sigma, "deg", STATUS_VALID, "")
        miss = Quantity(float(miss_value), "deg", STATUS_VALID, "")
        largest = Quantity(largest_value, "deg", STATUS_VALID, "")

    support = replace(support, n_grid_bins=int(len(grid_freqs)))
    return PlaneMeasurement(
        plane=plane, status=status, reason=reason, policy_id=_plane_policy_id(policy),
        band_lo_hz=float(policy.band_lo_hz), band_hi_hz=float(policy.band_hi_hz),
        angle_lo_deg=float(policy.angle_lo_deg), angle_hi_deg=float(policy.angle_hi_deg),
        drop_db=float(policy.drop_db), threshold_db=float(_threshold_db(policy.drop_db)),
        mean=mean, rms=rms, miss=miss, largest_abs_residual=largest,
        largest_abs_residual_hz=largest_hz, support=support,
        bin_freqs_hz=tuple(grid_freqs),
        bin_weights=tuple(float(x) for x in w),
        bin_widths_deg=tuple(grid_widths),
        bin_statuses=tuple(grid_statuses),
        bin_lower_bounds_deg=tuple(grid_lower),
        bin_outermost_widths_deg=tuple(grid_outer),
        bin_island_counts=tuple(grid_islands),
        multilobe=multilobe,
        island_count=island_count,
        n_bins_used=int(len(grid_freqs)),
        n_censored_bins=int(n_censored),
    )


def measure_home(*, h_freqs_hz, h_angles_deg, h_spl_db,
                 v_freqs_hz, v_angles_deg, v_spl_db,
                 policy: HomePolicy) -> HomeMeasurement:
    """Measure H and V independently and report the worst plane status.

    ``policy`` is required: this module ships a named :data:`HOME_POLICY_V1` profile but
    never substitutes it for a caller's unresolved brief.  Passing the same stored
    frequency/angle grid to both planes is normal, but the two calls are independent: one
    band may be supported while the other is not.
    """
    if not isinstance(policy, HomePolicy):
        raise TypeError("measure_home: HomePolicy required")
    h = measure_plane(h_freqs_hz, h_angles_deg, h_spl_db, policy.h, plane="h")
    v = measure_plane(v_freqs_hz, v_angles_deg, v_spl_db, policy.v, plane="v")
    status = min((h.status, v.status), key=lambda s: _WORST_STATUS_ORDER.get(s, 0))
    reasons = [f"{p.plane}: {p.reason}" for p in (h, v) if p.reason]
    return HomeMeasurement(h=h, v=v, status=status, reason="; ".join(reasons),
                           policy_id=measurement_profile_id(policy),
                           kernel_version=str(policy.kernel_version))


def measurement_order_key(measurement: HomeMeasurement, *, artifact_id: str = "") -> HomeOrderKey:
    """Symmetric worst-plane-first key for two valid planes.

    Admission (angle windows, size, fidelity) is a separate product policy; this key is
    defined only for measurements whose H and V records are valid.  It never breaks a tie
    by closeness to 80 or 50 deg.
    """
    if not isinstance(measurement, HomeMeasurement):
        raise TypeError("measurement_order_key: HomeMeasurement required")
    h_rms = _finite_or_none(measurement.h.rms.value)
    v_rms = _finite_or_none(measurement.v.rms.value)
    if measurement.h.status != STATUS_VALID or measurement.v.status != STATUS_VALID:
        status = min((measurement.h.status, measurement.v.status),
                     key=lambda s: _WORST_STATUS_ORDER.get(s, 0))
        return HomeOrderKey(status=status, worst_plane_rms_deg=None,
                            symmetric_rms_deg=None, artifact_id=str(artifact_id),
                            reason=measurement.reason or "plane measurement is not valid")
    if h_rms is None or v_rms is None:
        return HomeOrderKey(status=STATUS_FAILED, worst_plane_rms_deg=None,
                            symmetric_rms_deg=None, artifact_id=str(artifact_id),
                            reason="valid plane has no finite RMS")
    worst = max(h_rms, v_rms)
    symmetric = math.sqrt((h_rms * h_rms + v_rms * v_rms) / 2.0)
    if not (math.isfinite(worst) and math.isfinite(symmetric)):
        return HomeOrderKey(status=STATUS_FAILED, worst_plane_rms_deg=None,
                            symmetric_rms_deg=None, artifact_id=str(artifact_id),
                            reason="order key is not finite")
    return HomeOrderKey(status=STATUS_VALID, worst_plane_rms_deg=float(worst),
                        symmetric_rms_deg=float(symmetric),
                        artifact_id=str(artifact_id), reason="")
