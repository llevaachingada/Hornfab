"""Deterministic filtering and Pareto reporting for the component library (2026-12-14).

Nothing here scores acoustics. It filters on declared, per-record facts (price, published minimum
crossover, published sensitivity, published body size, evidence completeness) and reports the
Pareto front over caller-chosen axes. Every exclusion carries a reason, and an unknown value is
never replaced by a guess, a zero price or a "typical" dimension: it is excluded from that axis
and reported as unknown.

Determinism: records are sorted by ``component_id`` before evaluation, ties on the frontier are
broken by ``component_id``, and the same inputs always return the same ordering.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

from .library import ComponentRecord

__all__ = [
    "AXES",
    "Objective",
    "FilterSpec",
    "Exclusion",
    "SelectionResult",
    "ParetoResult",
    "axis_value",
    "filter_components",
    "pareto_front",
]


def _mech(record: ComponentRecord, name: str) -> float | None:
    if record.mechanical is None:
        return None
    return getattr(record.mechanical, name)


def _cabinet(record: ComponentRecord, name: str) -> float | None:
    if record.cabinet is None:
        return None
    return getattr(record.cabinet, name)


#: Read-only axis resolvers. A resolver returns ``None`` for "unknown", never a substitute value.
AXES: dict[str, Callable[[ComponentRecord], float | None]] = {
    "price_usd": lambda r: r.price_usd,
    "physical_size_mm": lambda r: r.physical_size_mm,
    "body_od_mm": lambda r: _mech(r, "body_od_mm"),
    "body_depth_mm": lambda r: _mech(r, "body_depth_mm"),
    "frame_od_mm": lambda r: _cabinet(r, "frame_od_mm"),
    "cabinet_depth_mm": lambda r: _cabinet(r, "depth_mm"),
    "baffle_cutout_mm": lambda r: _cabinet(r, "cutout_mm"),
    "min_crossover_hz": lambda r: r.min_crossover_hz,
    "sensitivity_db": lambda r: r.sensitivity_db,
    # Headroom proxy. The only published headroom-like figure a compression driver has is its
    # conditional sensitivity; absolute driver-loaded level is unavailable because no catalog
    # driver publishes the P12 mechanical parameters. For a woofer this axis stays unknown.
    "headroom_db": (
        lambda r: r.sensitivity_db if r.kind == "compression_driver" else None
    ),
    "evidence_completeness": lambda r: r.evidence.completeness,
    "net_volume_l": lambda r: r.net_volume_l,
    "actual_exit_diameter_mm": (
        lambda r: None if r.interface is None else r.interface.actual_exit_diameter_mm
    ),
    "exit_angle_deg": lambda r: None if r.interface is None else r.interface.exit_angle_deg,
}


def axis_value(record: ComponentRecord, axis: str) -> float | None:
    try:
        resolver = AXES[axis]
    except KeyError:
        raise ValueError(f"unknown axis {axis!r}; known: {sorted(AXES)}") from None
    value = resolver(record)
    if value is None:
        return None
    if not math.isfinite(float(value)):
        return None
    return float(value)


@dataclass(frozen=True)
class Objective:
    """One Pareto axis and whether lower or higher is better."""

    axis: str
    direction: str = "min"

    def __post_init__(self) -> None:
        if self.axis not in AXES:
            raise ValueError(f"unknown axis {self.axis!r}; known: {sorted(AXES)}")
        if self.direction not in ("min", "max"):
            raise ValueError(f"direction must be 'min' or 'max', got {self.direction!r}")


@dataclass(frozen=True)
class FilterSpec:
    """Declarative selection filters. Empty tuple = no constraint on that field."""

    kinds: tuple[str, ...] = ()
    max_price_usd: float | None = None
    price_tiers: tuple[str, ...] = ()
    require_price: bool = False
    max_min_crossover_hz: float | None = None
    min_sensitivity_db: float | None = None
    max_physical_size_mm: float | None = None
    min_evidence_completeness: float = 0.0
    require_resolved_exit_angle: bool = False
    impedance_ohm: float | None = None
    availability_allow: tuple[str, ...] = ()

    def validate(self) -> None:
        for name in ("kinds", "price_tiers", "availability_allow"):
            value = getattr(self, name)
            if not isinstance(value, tuple) or any(not isinstance(x, str) for x in value):
                raise ValueError(f"FilterSpec.{name} must be a tuple of strings")
        for name in ("max_price_usd", "max_min_crossover_hz", "min_sensitivity_db",
                     "max_physical_size_mm", "impedance_ohm"):
            value = getattr(self, name)
            if value is not None and not (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(float(value))
            ):
                raise ValueError(f"FilterSpec.{name} must be a finite number or None")
        if not (0.0 <= float(self.min_evidence_completeness) <= 1.0):
            raise ValueError("FilterSpec.min_evidence_completeness must be within [0, 1]")


@dataclass(frozen=True)
class Exclusion:
    component_id: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class SelectionResult:
    included: tuple[ComponentRecord, ...]
    excluded: tuple[Exclusion, ...]

    def ids(self) -> tuple[str, ...]:
        return tuple(record.component_id for record in self.included)


def filter_components(
    records: Iterable[ComponentRecord], spec: FilterSpec | None = None
) -> SelectionResult:
    """Apply ``spec`` and return included records plus every exclusion with its reasons."""
    spec = spec or FilterSpec()
    spec.validate()
    included: list[ComponentRecord] = []
    excluded: list[Exclusion] = []
    for record in sorted(records, key=lambda r: r.component_id):
        reasons: list[str] = []
        if spec.kinds and record.kind not in spec.kinds:
            reasons.append(f"kind {record.kind!r} not requested")
        if spec.require_price and record.price_usd is None:
            reasons.append("price unknown (an unknown price is not a zero price)")
        if spec.price_tiers:
            tier = record.price_tier
            if tier is None:
                reasons.append("price tier unknown: no verified US price")
            elif tier not in spec.price_tiers:
                reasons.append(f"price tier {tier!r} not requested")
        if spec.max_price_usd is not None:
            price = record.price_usd
            if price is None:
                reasons.append("price unknown: cannot satisfy a price ceiling")
            elif price > float(spec.max_price_usd):
                reasons.append(
                    f"price {price:.2f} USD exceeds ceiling {float(spec.max_price_usd):.2f} USD"
                )
        if spec.max_min_crossover_hz is not None:
            xo = record.min_crossover_hz
            if xo is None:
                reasons.append("published minimum crossover unknown: cannot claim capability")
            elif xo > float(spec.max_min_crossover_hz):
                reasons.append(
                    f"published minimum crossover {xo:.0f} Hz exceeds "
                    f"{float(spec.max_min_crossover_hz):.0f} Hz"
                )
        if spec.min_sensitivity_db is not None:
            sens = record.sensitivity_db
            if sens is None:
                reasons.append("published sensitivity unknown")
            elif sens < float(spec.min_sensitivity_db):
                reasons.append(
                    f"published sensitivity {sens:.2f} dB below {float(spec.min_sensitivity_db):.2f} dB"
                )
        if spec.max_physical_size_mm is not None:
            size = record.physical_size_mm
            if size is None:
                reasons.append("published body size unknown")
            elif size > float(spec.max_physical_size_mm):
                reasons.append(
                    f"published body size {size:.1f} mm exceeds {float(spec.max_physical_size_mm):.1f} mm"
                )
        if record.evidence.completeness < float(spec.min_evidence_completeness):
            reasons.append(
                f"evidence completeness {record.evidence.completeness:.3f} below "
                f"{float(spec.min_evidence_completeness):.3f}"
            )
        if spec.require_resolved_exit_angle:
            iface = record.interface
            if iface is None:
                reasons.append("no exit interface (not a compression driver)")
            elif not iface.angle_is_canonical_scalar:
                reasons.append(
                    "published exit angle is absent or its half/full convention is unstated"
                )
        if spec.impedance_ohm is not None:
            if record.impedance_ohm is None:
                reasons.append("impedance unknown")
            elif abs(record.impedance_ohm - float(spec.impedance_ohm)) > 1e-9:
                reasons.append(
                    f"impedance {record.impedance_ohm:g} ohm is not {float(spec.impedance_ohm):g} ohm"
                )
        if spec.availability_allow and record.availability not in spec.availability_allow:
            reasons.append(f"availability {record.availability!r} not allowed")
        if reasons:
            excluded.append(Exclusion(record.component_id, tuple(reasons)))
        else:
            included.append(record)
    return SelectionResult(included=tuple(included), excluded=tuple(excluded))


@dataclass(frozen=True)
class ParetoPoint:
    component_id: str
    values: tuple[float, ...]


@dataclass(frozen=True)
class ParetoResult:
    objectives: tuple[Objective, ...]
    front: tuple[ParetoPoint, ...]
    dominated: tuple[tuple[str, tuple[str, ...]], ...]
    unknown: tuple[tuple[str, tuple[str, ...]], ...]

    def front_ids(self) -> tuple[str, ...]:
        return tuple(point.component_id for point in self.front)


def pareto_front(
    records: Iterable[ComponentRecord], objectives: Sequence[Objective]
) -> ParetoResult:
    """Non-dominated set over ``objectives``.

    A record with an unknown value on any objective is reported under ``unknown`` and never
    placed on the front (an unknown price does not dominate or get dominated).
    """
    objectives = tuple(objectives)
    if not objectives:
        raise ValueError("pareto_front requires at least one objective")
    points: list[ParetoPoint] = []
    unknown: list[tuple[str, tuple[str, ...]]] = []
    for record in sorted(records, key=lambda r: r.component_id):
        values: list[float] = []
        missing: list[str] = []
        for objective in objectives:
            value = axis_value(record, objective.axis)
            if value is None:
                missing.append(objective.axis)
                continue
            values.append(value if objective.direction == "min" else -value)
        if missing:
            unknown.append((record.component_id, tuple(missing)))
            continue
        points.append(ParetoPoint(record.component_id, tuple(values)))

    # Re-sort on the (normalised) objective tuple so the frontier order is data-driven and stable.
    points.sort(key=lambda point: (point.values, point.component_id))
    front: list[ParetoPoint] = []
    dominated: list[tuple[str, tuple[str, ...]]] = []
    for point in points:
        dominators = [
            other.component_id
            for other in points
            if other.component_id != point.component_id
            and all(a <= b for a, b in zip(other.values, point.values))
            and any(a < b for a, b in zip(other.values, point.values))
        ]
        if dominators:
            dominated.append((point.component_id, tuple(sorted(dominators))))
        else:
            front.append(point)
    return ParetoResult(
        objectives=objectives,
        front=tuple(front),
        dominated=tuple(dominated),
        unknown=tuple(unknown),
    )
