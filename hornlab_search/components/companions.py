"""Component-library companion data: economics and published body mechanics (2026-12-14).

Why this module exists
----------------------
The frozen production schemas cannot express two facts the component library needs:

* ``hornfab_driver_catalog_v1`` has no price, availability or replacement-part fields, and the
  C8 cone record has no body/terminal-clearance fields beyond cutout/frame/depth.
* Neither schema should grow for this: a price change must never alter an acoustic identity, and
  a body dimension must never be inferred from a cutout.

So both facts live in **companion** files with their own versioned schema, joined to a component
by ``component_id``. Nothing here is imported by the search, solver or scoring path, and nothing
here is ever folded into a driver identity or a score. Unknown stays unknown: a null price is
stored with a written reason, never estimated from another model, a different impedance variant
or a foreign-currency listing converted at an invented rate.

Evidence grades are explicit per row. A manufacturer page/PDF is
``manufacturer_store``; a retailer product page is ``retailer_listing``; a retailer figure that
was only visible in a search-result snippet is ``retailer_search_snippet`` and is recorded as
such, never promoted to an opened listing.
"""
from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

__all__ = [
    "COMPONENT_KINDS",
    "ECONOMICS_SCHEMA",
    "MECHANICAL_SCHEMA",
    "DEFAULT_ECONOMICS_PATH",
    "DEFAULT_MECHANICAL_PATH",
    "PRICE_TIERS",
    "PRICE_EVIDENCE",
    "AVAILABILITY",
    "CompanionDataError",
    "EconomicsRecord",
    "MechanicalRecord",
    "price_tier",
    "load_economics",
    "load_mechanical",
]

COMPONENT_KINDS = ("compression_driver", "woofer")

ECONOMICS_SCHEMA = "hornfab_component_economics_v1"
MECHANICAL_SCHEMA = "hornfab_component_mechanical_v1"

_REPO = Path(__file__).resolve().parents[2]
DEFAULT_ECONOMICS_PATH = _REPO / "drivers" / "market" / "economics_us_2026-12-14.yaml"
DEFAULT_MECHANICAL_PATH = _REPO / "drivers" / "market" / "mechanical_us_2026-12-14.yaml"

#: Lower-inclusive price tiers in US dollars: (name, low, high_exclusive).
PRICE_TIERS: tuple[tuple[str, float, float], ...] = (
    ("under_75", 0.0, 75.0),
    ("75_to_125", 75.0, 125.0),
    ("125_to_200", 125.0, 200.0),
    ("premium", 200.0, math.inf),
)

PRICE_EVIDENCE = (
    "manufacturer_store",
    "retailer_listing",
    "retailer_search_snippet",
    "third_party_marketplace",
)
AVAILABILITY = ("in_stock", "back_ordered", "discontinued", "unknown")

_ECONOMICS_KEYS = frozenset(
    {
        "component_id",
        "component_kind",
        "price_usd",
        "availability",
        "retailer",
        "sku",
        "source_url",
        "observed_utc",
        "evidence",
        "price_unverified_reason",
        "replacement_part",
        "replacement_source_url",
        "notes",
    }
)
_ECONOMICS_TOP = frozenset({"schema", "currency", "market", "retrieved_utc", "records"})

_MECHANICAL_KEYS = frozenset(
    {
        "component_id",
        "component_kind",
        "body_od_mm",
        "body_depth_mm",
        "weight_kg",
        "terminal_clearance_mm",
        "source_url",
        "observed_utc",
        "notes",
    }
)
_MECHANICAL_TOP = frozenset({"schema", "retrieved_utc", "records"})


class CompanionDataError(ValueError):
    """A companion file is malformed, ambiguous or internally inconsistent."""


def price_tier(price_usd: float | None) -> str | None:
    """Deterministic tier name for a verified US price; ``None`` when the price is unknown."""
    if price_usd is None:
        return None
    if not isinstance(price_usd, (int, float)) or isinstance(price_usd, bool):
        raise CompanionDataError(f"price must be numeric, got {price_usd!r}")
    value = float(price_usd)
    if not math.isfinite(value) or value <= 0.0:
        raise CompanionDataError(f"price must be positive and finite, got {price_usd!r}")
    for name, low, high in PRICE_TIERS:
        if low <= value < high:
            return name
    raise CompanionDataError(f"price {value!r} falls outside every declared tier")


def _require_mapping(value: Any, where: str) -> dict:
    if not isinstance(value, Mapping):
        raise CompanionDataError(f"{where} must be a mapping, got {type(value).__name__}")
    return dict(value)


def _reject_unknown(mapping: Mapping[str, Any], allowed: frozenset[str], where: str) -> None:
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise CompanionDataError(f"{where}: unknown key(s) {unknown}")
    missing = sorted(allowed - set(mapping))
    if missing:
        raise CompanionDataError(f"{where}: missing required key(s) {missing}")


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CompanionDataError(f"{where} must be a non-empty string, got {value!r}")
    return value.strip()


def _optional_text(value: Any, where: str) -> str | None:
    if value is None:
        return None
    return _text(value, where)


def _positive(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CompanionDataError(f"{where} must be a number, got {value!r}")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise CompanionDataError(f"{where} must be positive and finite, got {value!r}")
    return number


def _optional_positive(value: Any, where: str) -> float | None:
    if value is None:
        return None
    return _positive(value, where)


def _iso_date(value: Any, where: str) -> str:
    text = _text(value, where)
    try:
        _dt.date.fromisoformat(text)
    except ValueError as exc:  # noqa: PERF203 - one clear error is the point
        raise CompanionDataError(f"{where} must be an ISO date (YYYY-MM-DD), got {text!r}") from exc
    return text


def _kind(value: Any, where: str) -> str:
    text = _text(value, where)
    if text not in COMPONENT_KINDS:
        raise CompanionDataError(f"{where} must be one of {COMPONENT_KINDS}, got {text!r}")
    return text


def _url(value: Any, where: str) -> str:
    text = _text(value, where)
    if not text.startswith(("https://", "http://")):
        raise CompanionDataError(f"{where} must be an http(s) URL, got {text!r}")
    return text


def _load_yaml(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise CompanionDataError(f"companion file not found: {path}")
    with path.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    top = _require_mapping(raw, path.name)
    records = top.get("records")
    if not isinstance(records, list) or not records:
        raise CompanionDataError(f"{path.name}: records must be a non-empty list")
    return top


@dataclass(frozen=True)
class EconomicsRecord:
    """One dated US price observation. Never part of an acoustic identity.

    ``price_usd is None`` is a recorded unknown and requires ``price_unverified_reason``.
    ``retailer``/``sku`` may be null only when no retailer listing was opened.
    """

    component_id: str
    component_kind: str
    price_usd: float | None
    availability: str
    retailer: str | None
    sku: str | None
    source_url: str
    observed_utc: str
    evidence: str
    price_unverified_reason: str | None
    replacement_part: str | None
    replacement_source_url: str | None
    notes: str

    @property
    def tier(self) -> str | None:
        return price_tier(self.price_usd)

    @property
    def has_price(self) -> bool:
        return self.price_usd is not None


@dataclass(frozen=True)
class MechanicalRecord:
    """Published body mechanics that the frozen schemas cannot carry.

    All values are the manufacturer's own published figures. ``terminal_clearance_mm`` is null
    whenever the manufacturer does not publish it (common), which stays unknown.
    """

    component_id: str
    component_kind: str
    body_od_mm: float | None
    body_depth_mm: float | None
    weight_kg: float | None
    terminal_clearance_mm: float | None
    source_url: str
    observed_utc: str
    notes: str


def _economics_record(raw: Mapping[str, Any], where: str, currency: str) -> EconomicsRecord:
    entry = _require_mapping(raw, where)
    _reject_unknown(entry, _ECONOMICS_KEYS, where)
    component_id = _text(entry["component_id"], f"{where}.component_id")
    kind = _kind(entry["component_kind"], f"{where}.component_kind")
    price = entry["price_usd"]
    reason = _optional_text(entry["price_unverified_reason"], f"{where}.price_unverified_reason")
    if price is None:
        if not reason:
            raise CompanionDataError(
                f"{where}: a null price requires price_unverified_reason (unknown is not zero)"
            )
    else:
        price = _positive(price, f"{where}.price_usd")
        if reason:
            raise CompanionDataError(f"{where}: a verified price must not carry an unverified reason")
    availability = _text(entry["availability"], f"{where}.availability")
    if availability not in AVAILABILITY:
        raise CompanionDataError(
            f"{where}.availability must be one of {AVAILABILITY}, got {availability!r}"
        )
    evidence = _text(entry["evidence"], f"{where}.evidence")
    if evidence not in PRICE_EVIDENCE:
        raise CompanionDataError(f"{where}.evidence must be one of {PRICE_EVIDENCE}")
    if currency != "USD":
        raise CompanionDataError(f"{where}: only USD economics are supported, got {currency!r}")
    return EconomicsRecord(
        component_id=component_id,
        component_kind=kind,
        price_usd=price,
        availability=availability,
        retailer=_optional_text(entry["retailer"], f"{where}.retailer"),
        sku=_optional_text(entry["sku"], f"{where}.sku"),
        source_url=_url(entry["source_url"], f"{where}.source_url"),
        observed_utc=_iso_date(entry["observed_utc"], f"{where}.observed_utc"),
        evidence=evidence,
        price_unverified_reason=reason,
        replacement_part=_optional_text(entry["replacement_part"], f"{where}.replacement_part"),
        replacement_source_url=(
            None
            if entry["replacement_source_url"] is None
            else _url(entry["replacement_source_url"], f"{where}.replacement_source_url")
        ),
        notes="" if entry["notes"] is None else str(entry["notes"]),
    )


def load_economics(path: Path | str = DEFAULT_ECONOMICS_PATH) -> dict[str, EconomicsRecord]:
    """Load and validate one ``hornfab_component_economics_v1`` file, keyed by component id."""
    top = _load_yaml(Path(path))
    _reject_unknown(top, _ECONOMICS_TOP, Path(path).name)
    if top.get("schema") != ECONOMICS_SCHEMA:
        raise CompanionDataError(
            f"{Path(path).name}: schema must be {ECONOMICS_SCHEMA!r}, got {top.get('schema')!r}"
        )
    currency = _text(top.get("currency"), f"{Path(path).name}.currency")
    market = _text(top.get("market"), f"{Path(path).name}.market")
    if not market:
        raise CompanionDataError(f"{Path(path).name}.market must be non-empty")
    _iso_date(top.get("retrieved_utc"), f"{Path(path).name}.retrieved_utc")
    out: dict[str, EconomicsRecord] = {}
    for index, raw in enumerate(top["records"]):
        record = _economics_record(raw, f"{Path(path).name}.records[{index}]", currency)
        if record.component_id in out:
            raise CompanionDataError(
                f"{Path(path).name}: duplicate economics row for {record.component_id!r}"
            )
        out[record.component_id] = record
    return out


def load_mechanical(path: Path | str = DEFAULT_MECHANICAL_PATH) -> dict[str, MechanicalRecord]:
    """Load and validate one ``hornfab_component_mechanical_v1`` file, keyed by component id."""
    top = _load_yaml(Path(path))
    _reject_unknown(top, _MECHANICAL_TOP, Path(path).name)
    if top.get("schema") != MECHANICAL_SCHEMA:
        raise CompanionDataError(
            f"{Path(path).name}: schema must be {MECHANICAL_SCHEMA!r}, got {top.get('schema')!r}"
        )
    _iso_date(top.get("retrieved_utc"), f"{Path(path).name}.retrieved_utc")
    out: dict[str, MechanicalRecord] = {}
    for index, raw in enumerate(top["records"]):
        where = f"{Path(path).name}.records[{index}]"
        entry = _require_mapping(raw, where)
        _reject_unknown(entry, _MECHANICAL_KEYS, where)
        record = MechanicalRecord(
            component_id=_text(entry["component_id"], f"{where}.component_id"),
            component_kind=_kind(entry["component_kind"], f"{where}.component_kind"),
            body_od_mm=_optional_positive(entry["body_od_mm"], f"{where}.body_od_mm"),
            body_depth_mm=_optional_positive(entry["body_depth_mm"], f"{where}.body_depth_mm"),
            weight_kg=_optional_positive(entry["weight_kg"], f"{where}.weight_kg"),
            terminal_clearance_mm=_optional_positive(
                entry["terminal_clearance_mm"], f"{where}.terminal_clearance_mm"
            ),
            source_url=_url(entry["source_url"], f"{where}.source_url"),
            observed_utc=_iso_date(entry["observed_utc"], f"{where}.observed_utc"),
            notes="" if entry["notes"] is None else str(entry["notes"]),
        )
        if record.component_id in out:
            raise CompanionDataError(
                f"{Path(path).name}: duplicate mechanical row for {record.component_id!r}"
            )
        out[record.component_id] = record
    return out
