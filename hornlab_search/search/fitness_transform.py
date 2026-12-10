"""Pure search rank transform and Home product-admission key (W2, research profile).

Two deliberately separate concerns:

* **Product admission/order** -- D3/SCORING_REVIEW section A.  Admit only measurements
  whose H and V records are valid and inside their allowed angle windows, whose data and
  crossing support pass the measurement kernel, and whose size/fidelity gates the caller
  supplies.  Rank admitted products lexicographically by worst-plane RMS, then symmetric
  RMS, then stable artifact identity.  This is a *selection* order, never a score.
* **Optimizer search fitness** -- D4.  pycma is rank-based, so a strictly monotone bounded
  transform of ``(class_rank, value)`` preserves every valid ordering while keeping every
  valid design strictly ahead of every typed failure.  Raw values stay unclipped and are
  stored separately.

This module registers no objective version and imports neither ``objective.versions`` nor
``objective.scalar_v11``.  It has no default scale and no default Home profile; callers
must pass the resolved measurement policy and calibration scale explicitly.  It is not
wired into the production objective, Explorer query or BO.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..metrics.home_measurement import (
    STATUS_VALID,
    HomeMeasurement,
    measurement_order_key,
)
from . import outcomes

__all__ = [
    "CLASS_COMPLETE", "CLASS_MEASURED_GATE", "CLASS_UNSUPPORTED",
    "CLASS_GEOMETRY", "CLASS_SOLVER",
    "class_rank", "SearchFitness", "valid_fitness", "fitness_for",
    "fitness_for_outcome", "fitness_for_evaluation",
    "ProductAdmission", "admit_home_measurement", "product_sort_key",
]

CLASS_COMPLETE = 0
CLASS_MEASURED_GATE = 1
CLASS_UNSUPPORTED = 2
CLASS_GEOMETRY = 3
CLASS_SOLVER = 4

_CLASS_RANK = {
    outcomes.CATEGORY_COMPLETE: CLASS_COMPLETE,
    outcomes.CATEGORY_MEASURED_GATE: CLASS_MEASURED_GATE,
    outcomes.CATEGORY_METRIC: CLASS_UNSUPPORTED,
    outcomes.CATEGORY_GEOMETRY: CLASS_GEOMETRY,
    outcomes.CATEGORY_ENVELOPE: CLASS_GEOMETRY,
    outcomes.CATEGORY_RESOURCE: CLASS_GEOMETRY,
    outcomes.CATEGORY_TRANSIENT: CLASS_SOLVER,
    outcomes.CATEGORY_UNKNOWN: CLASS_SOLVER,
}

_STATUS_VALID = "valid"
_STATUS_FAILURE = "failure"
_STATUS_INVALID = "invalid"

# Float64-only boundary guard for the inclusive angle windows.  This is not an acoustic
# tolerance: it only absorbs representation noise such as a measured mean of
# 44.99999999999999 against an inclusive 45 deg edge.  Values must still be reported
# unrounded, and a real miss is never hidden.
_ANGLE_EPS_DEG = 1e-9


def class_rank(category: str) -> int:
    """Rank of a typed outcome class; unknown text is treated as an unclassified failure."""
    return _CLASS_RANK.get(str(category), CLASS_SOLVER)


def _bounded(value: float, scale: float) -> float:
    """Strictly increasing map of ``value >= 0`` into ``[0, 999)``."""
    return 999.0 * (2.0 / math.pi) * math.atan(float(value) / float(scale))


@dataclass(frozen=True)
class SearchFitness:
    """One optimizer-facing rank key.

    ``fitness`` is bounded inside its class band and is strictly increasing in
    ``(class_rank, value)``.  ``value`` is the raw continuous value (J for a complete
    score, violation magnitude for a gate/failure); it is never clipped here.
    """

    category: str
    class_rank: int
    value: float | None
    scale: float | None
    fitness: float
    status: str
    reason: str = ""

    @property
    def is_valid(self) -> bool:
        return self.status == _STATUS_VALID

    def raw_key(self) -> tuple[int, float | None]:
        return (self.class_rank, self.value)


def _invalid(category: str, scale: float | None, reason: str) -> SearchFitness:
    return SearchFitness(
        category=str(category), class_rank=CLASS_SOLVER, value=None,
        scale=scale, fitness=float(CLASS_SOLVER * 1000), status=_STATUS_INVALID,
        reason=reason,
    )


def fitness_for(category: str, value, scale) -> SearchFitness:
    """Build one rank key from a typed category and its raw class value.

    A non-finite or negative value, or a non-positive/non-finite scale, is a typed
    ``invalid`` failure at the strictest class; it is never silently mapped to zero or a
    good score.  The caller must supply the scale frozen in its own profile.
    """
    category = str(category)
    rank = class_rank(category)
    try:
        scale_f = float(scale)
    except (TypeError, ValueError):
        return _invalid(category, None, "scale is not numeric")
    if not math.isfinite(scale_f) or scale_f <= 0.0:
        return _invalid(category, scale_f, "scale must be finite and positive")
    try:
        value_f = float(value)
    except (TypeError, ValueError):
        return _invalid(category, scale_f, "value is not numeric")
    if not math.isfinite(value_f):
        return _invalid(category, scale_f, "value is non-finite")
    if value_f < 0.0:
        return _invalid(category, scale_f, "value must be non-negative")

    bounded = _bounded(value_f, scale_f)
    if not math.isfinite(bounded):
        return _invalid(category, scale_f, "bounded transform is non-finite")
    status = _STATUS_VALID if rank <= CLASS_MEASURED_GATE else _STATUS_FAILURE
    return SearchFitness(
        category=category, class_rank=rank, value=value_f, scale=scale_f,
        fitness=float(rank * 1000 + bounded), status=status, reason="",
    )


def valid_fitness(value, scale) -> SearchFitness:
    """Convenience for an error-free complete score; the scale is caller-owned."""
    return fitness_for(outcomes.CATEGORY_COMPLETE, value, scale)


def fitness_for_outcome(outcome: outcomes.Outcome, value, scale) -> SearchFitness:
    """Rank one already-classified outcome; this never inspects J to re-label a failure."""
    if not isinstance(outcome, outcomes.Outcome):
        raise TypeError("fitness_for_outcome: Outcome required")
    return fitness_for(outcome.category, value, scale)


def fitness_for_evaluation(ev, scale) -> SearchFitness:
    """Rank one ``Evaluation`` through the existing frozen classifier.

    Only an error-free complete score contributes its objective value.  A measured gate
    must be ranked explicitly with :func:`fitness_for_outcome` and its own violation
    magnitude; this adapter deliberately does not guess one from J.  This is an adapter,
    not a production wiring.
    """
    outcome = outcomes.classify(ev)
    value = ev.objective if outcome.category == outcomes.CATEGORY_COMPLETE else 0.0
    return fitness_for(outcome.category, value, scale)


@dataclass(frozen=True)
class ProductAdmission:
    """Typed D3 admission result.  It carries no J, no score and no search fitness."""

    status: str
    reasons: tuple[str, ...]
    h_status: str
    v_status: str
    h_mean_deg: float | None
    v_mean_deg: float | None
    h_miss_deg: float | None
    v_miss_deg: float | None
    h_rms_deg: float | None
    v_rms_deg: float | None
    worst_plane_rms_deg: float | None
    symmetric_rms_deg: float | None
    multilobe: bool
    size_ok: bool
    fidelity_ok: bool
    measurement_profile_id: str

    @property
    def admitted(self) -> bool:
        return self.status == "admitted"

    def sort_key(self, artifact_id: str = "") -> tuple[float, float, str]:
        """Lexicographic product key; only an admitted row may be ordered."""
        if not self.admitted:
            raise ValueError(f"ProductAdmission: refused row cannot be sorted: {self.reasons}")
        assert self.worst_plane_rms_deg is not None
        assert self.symmetric_rms_deg is not None
        return (self.worst_plane_rms_deg, self.symmetric_rms_deg, str(artifact_id))


def _plane_value(plane, attr: str) -> float | None:
    quantity = getattr(plane, attr)
    return quantity.value


def admit_home_measurement(measurement: HomeMeasurement, *, size_ok: bool,
                           fidelity_ok: bool) -> ProductAdmission:
    """Apply D3 product admission to one measured H/V pair.

    ``size_ok`` and ``fidelity_ok`` are evidence gates owned by the caller (stored-mesh
    size and response/solve fidelity).  There is deliberately no permissive default: a
    product caller must pass the resolved evidence.
    """
    if not isinstance(measurement, HomeMeasurement):
        raise TypeError("admit_home_measurement: HomeMeasurement required")

    reasons: list[str] = []
    h, v = measurement.h, measurement.v
    h_mean = _plane_value(h, "mean")
    v_mean = _plane_value(v, "mean")
    h_miss = _plane_value(h, "miss")
    v_miss = _plane_value(v, "miss")
    h_rms = _plane_value(h, "rms")
    v_rms = _plane_value(v, "rms")

    for plane, mean, miss, rms in (("H", h_mean, h_miss, h_rms),
                                   ("V", v_mean, v_miss, v_rms)):
        if plane == "H":
            plane_status, plane_lo, plane_hi = h.status, h.angle_lo_deg, h.angle_hi_deg
        else:
            plane_status, plane_lo, plane_hi = v.status, v.angle_lo_deg, v.angle_hi_deg
        if plane_status != STATUS_VALID:
            reasons.append(f"{plane} measurement status is {plane_status}")
        if mean is None or miss is None or rms is None:
            reasons.append(f"{plane} has no finite mean, RMS or miss")
        elif miss > _ANGLE_EPS_DEG:
            reasons.append(
                f"{plane} mean {mean:.3f} deg is {miss:.3f} deg outside "
                f"[{plane_lo:g}, {plane_hi:g}] deg"
            )
        if rms is not None and not math.isfinite(float(rms)):
            reasons.append(f"{plane} RMS is non-finite")

    if h.multilobe or v.multilobe:
        reasons.append("a plane has disconnected lobe islands; default promotion pending review")
    if not bool(size_ok):
        reasons.append("stored-mesh product-size gate is not satisfied")
    if not bool(fidelity_ok):
        reasons.append("response/solve fidelity gate is not satisfied")

    order = measurement_order_key(measurement)
    if order.status == STATUS_VALID:
        worst = order.worst_plane_rms_deg
        symmetric = order.symmetric_rms_deg
    else:
        worst = symmetric = None

    status = "admitted" if not reasons else "refused"
    return ProductAdmission(
        status=status, reasons=tuple(reasons),
        h_status=h.status, v_status=v.status,
        h_mean_deg=h_mean, v_mean_deg=v_mean,
        h_miss_deg=h_miss, v_miss_deg=v_miss,
        h_rms_deg=h_rms, v_rms_deg=v_rms,
        worst_plane_rms_deg=None if worst is None else float(worst),
        symmetric_rms_deg=None if symmetric is None else float(symmetric),
        multilobe=bool(h.multilobe or v.multilobe),
        size_ok=bool(size_ok), fidelity_ok=bool(fidelity_ok),
        measurement_profile_id=measurement.policy_id,
    )


def product_sort_key(admission: ProductAdmission, artifact_id: str = "") -> tuple[float, float, str]:
    """Public name for the admitted-row lexicographic key."""
    return admission.sort_key(artifact_id)
