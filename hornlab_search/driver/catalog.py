"""Verified driver/exit registry (WP2, 2026-11-27).

This module is the single source of truth for *published* compression-driver data used by the
report-only driver coupling layer. It deliberately separates four concerns:

* :class:`DriverIdentity` - manufacturing identity, impedance variant and provenance.
* :class:`InterfaceSpec` - the mechanical/acoustic exit seen by the horn mesh. **Downstream lane D
  reads this class**; every field is documented below and must be treated as the authoritative
  throat interface (never infer an actual diameter from a nominal inch class).
* :class:`DriverModelSpec` - P12 lumped-model parameters. Only values the manufacturer actually
  published are stored under ``published``; anything absent is listed in ``unavailable`` and stays
  null/absent. No parameter is ever borrowed from another driver.
* :class:`DriverLimitSpec` - published crossover, power, sensitivity and frequency-range limits,
  each with its exact condition text.

The catalog is data-driven: one YAML file per driver/variant under ``drivers/catalog`` with the
exact schema ``hornfab_driver_catalog_v1``. Unknown keys are rejected at every level so a typo can
never silently become a fabricated parameter.

Hard rules encoded here:

* 8 ohm and 16 ohm variants are distinct identities; never mix them.
* Coaxial/multiport architectures refuse scalar coupling (:class:`UnsupportedArchitecture`).
* ``as_compression_driver`` maps only published P12 fields and raises
  :class:`DriverModelIncomplete` with the missing keys otherwise.
* ``interface_matches_response`` compares an *actual* exit diameter (or an area-equivalent
  diameter with ``shape_verified=False``), never a nominal inch class.
* ``f11_hz`` uses the actual exit diameter and the first non-planar circular-duct cut-on
  (``ka = 1.84118``).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import yaml

from . import compression as _compression
from .compression import CompressionDriver

__all__ = [
    "DRIVERS_CATALOG",
    "SCHEMA_ID",
    "DriverSpec",
    "DriverIdentity",
    "InterfaceSpec",
    "DriverModelSpec",
    "DriverLimitSpec",
    "InterfaceMatch",
    "DriverCatalogError",
    "DriverModelIncomplete",
    "UnsupportedArchitecture",
    "load_catalog",
    "load_driver",
    "validate_driver_spec",
    "as_compression_driver",
    "interface_matches_response",
    "cache_reusable",
    "f11_hz",
]

SCHEMA_ID = "hornfab_driver_catalog_v1"

#: Default catalog directory (``<repo>/drivers/catalog``).
DRIVERS_CATALOG = Path(__file__).resolve().parents[2] / "drivers" / "catalog"

ARCHITECTURES = (
    "single_diaphragm_dome",
    "single_diaphragm_annular",
    "coaxial_multiport",
    "unknown",
)

EXIT_ANGLE_CONVENTIONS = ("half", "full", "combined_exit", "unknown")

#: Evidence-origin grades from plan section 3.3.
EVIDENCE_GRADES = (
    "published",
    "repo_reported",
    "replayed",
    "new_solve",
    "inferred",
    "unresolved",
)

#: Absolute diameter tolerance used to decide whether an interface "matches" (mm).
MATCH_TOLERANCE_MM = 0.5

#: First zero of J1' -> first non-planar circular-duct cut-on, ka = 1.84118...
_CUT_ON_KA = 1.8411837813406593

#: Comparison key: fields of InterfaceSpec that fix the horn/source mesh interface. A change to any
#: of these invalidates a cached driver-coupled result; a motor-parameter change does not.
_INTERFACE_MESH_FIELDS = (
    "actual_exit_diameter_mm",
    "exit_angle_deg",
    "exit_angle_convention",
    "adaptation_throat",
    "adaptation_throat_length_mm",
    "mounting",
)

_TOP_KEYS = frozenset({"schema", "identity", "interface", "model", "limits", "notes"})
_IDENTITY_KEYS = frozenset(
    {
        "manufacturer",
        "model",
        "variant",
        "impedance_ohm",
        "architecture",
        "source_url",
        "source_retrieved_utc",
        "source_revision",
        "evidence_grade",
    }
)
_INTERFACE_KEYS = frozenset(
    {
        "nominal_exit",
        "actual_exit_diameter_mm",
        "exit_angle_deg",
        "exit_angle_convention",
        "adaptation_throat",
        "adaptation_throat_length_mm",
        "mounting",
        "reference_plane",
        "port_velocity_basis",
    }
)
_MODEL_KEYS = frozenset({"published", "fitted", "assumed", "unavailable", "p12_complete"})
_LIMIT_KEYS = frozenset(
    {
        "min_crossover_hz",
        "min_crossover_filter",
        "min_crossover_condition",
        "power_aes_w",
        "power_condition",
        "sensitivity_db",
        "sensitivity_condition",
        "frequency_range_hz",
        "xmax_mm",
        "calibrated_validity_band_hz",
    }
)

#: Numeric keys accepted by :class:`CompressionDriver`, reused so catalog parameter names can
#: never drift from the P12 model schema.
_P12_NUMERIC = frozenset(
    k
    for k in _compression.driver_fields()
    if k not in {"name", "source", "notes", "use", "kind", "published_sensitivity_condition"}
)


class DriverCatalogError(ValueError):
    """Base class for catalog/data errors."""


class DriverModelIncomplete(DriverCatalogError):
    """Raised when a driver has no complete set of published P12 model parameters."""

    def __init__(self, missing: list[str] | tuple[str, ...], *, variant: str = ""):
        self.missing = tuple(sorted(missing))
        self.variant = variant
        where = f" for {variant}" if variant else ""
        super().__init__(
            f"driver P12 model incomplete{where}; missing published parameter(s): "
            f"{list(self.missing)}"
        )


class UnsupportedArchitecture(DriverCatalogError):
    """Raised when scalar coupling is requested for a coaxial/multiport driver."""


@dataclass(frozen=True)
class DriverIdentity:
    """Manufacturing identity and provenance for one driver/variant.

    ``impedance_ohm`` is the rated nominal impedance; 8 ohm and 16 ohm variants are separate
    identities and must never be swapped or averaged. ``evidence_grade`` is ``"published"`` only
    when the values come from a manufacturer page or PDF.
    """

    manufacturer: str
    model: str
    variant: str
    impedance_ohm: float
    architecture: str
    source_url: str
    source_retrieved_utc: str
    source_revision: str
    evidence_grade: str


@dataclass(frozen=True)
class InterfaceSpec:
    """The driver exit as it meets a horn/source mesh.

    Downstream lane D reads these fields directly. Meanings:

    * ``nominal_exit`` - manufacturer's inch class (``"1.4 in"``). **Never** converted to an
      actual diameter.
    * ``actual_exit_diameter_mm`` - measured/published exit diameter in mm; ``None`` when
      unresolved. This is the only diameter used for ``f11_hz`` and interface matching.
    * ``exit_angle_deg`` - published exit/adaptation angle in degrees, or ``None``.
    * ``exit_angle_convention`` - one of ``"half"``, ``"full"``, ``"combined_exit"``, ``"unknown"``;
      describes what ``exit_angle_deg`` measures. ``"combined_exit"`` marks a manufacturer
      "Combined Exit" statement (angle not a scalar cone angle).
    * ``adaptation_throat`` - ``"none"`` when the exit is the phase-plug exit, ``"conical"`` for a
      published conical adaptation, or ``"unknown"``.
    * ``adaptation_throat_length_mm`` - published adaptation length in mm, or ``None``.
    * ``mounting`` - published bolt pattern text, or ``"unpublished"``.
    * ``reference_plane`` - what the exit diameter refers to (catalog convention: the driver exit).
    * ``port_velocity_basis`` - published velocity basis, normally ``"unknown"``.
    """

    nominal_exit: str
    actual_exit_diameter_mm: float | None
    exit_angle_deg: float | None
    exit_angle_convention: str
    adaptation_throat: str
    adaptation_throat_length_mm: float | None
    mounting: str
    reference_plane: str
    port_velocity_basis: str


@dataclass(frozen=True)
class DriverModelSpec:
    """P12 lumped-model parameters, split by provenance.

    Only ``published`` values may feed :meth:`DriverSpec.as_compression_driver`. ``fitted`` and
    ``assumed`` are recorded but never silently used as published. ``unavailable`` lists the
    required P12 keys that have no published value; ``p12_complete`` is true only when the required
    set is fully published.
    """

    published: Mapping[str, float]
    fitted: Mapping[str, float]
    assumed: Mapping[str, float]
    unavailable: tuple[str, ...]
    p12_complete: bool


@dataclass(frozen=True)
class DriverLimitSpec:
    """Published operational limits, each paired with its exact condition text."""

    min_crossover_hz: float | None
    min_crossover_filter: str | None
    min_crossover_condition: str | None
    power_aes_w: float | None
    power_condition: str | None
    sensitivity_db: float | None
    sensitivity_condition: str | None
    frequency_range_hz: tuple[float, float] | None
    xmax_mm: float | None
    calibrated_validity_band_hz: tuple[float, float] | None


@dataclass(frozen=True)
class InterfaceMatch:
    """Result of comparing a driver's actual exit to a response/source-port interface."""

    matched: bool
    method: str
    driver_actual_exit_diameter_mm: float | None
    response_diameter_mm: float | None
    delta_mm: float | None
    tolerance_mm: float
    shape_verified: bool
    reason: str


@dataclass(frozen=True)
class DriverSpec:
    """One catalog entry: identity + exit interface + P12 model + limits."""

    identity: DriverIdentity
    interface: InterfaceSpec
    model: DriverModelSpec
    limits: DriverLimitSpec
    notes: str = ""

    # -- adapters ---------------------------------------------------------------------------
    def as_compression_driver(self) -> CompressionDriver:
        """Return a :class:`CompressionDriver` built **only** from published P12 fields.

        Raises :class:`UnsupportedArchitecture` for coaxial/multiport drivers and
        :class:`DriverModelIncomplete` (with ``.missing``) when any required P12 field is absent.
        Nothing is filled from another driver, a bracket, or the interface diameter.
        """
        return as_compression_driver(self)

    def interface_matches_response(self, resp) -> InterfaceMatch:
        """Compare this driver's actual exit with a response or ``SourcePortSpec``-like object."""
        return interface_matches_response(self, resp)


# --------------------------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------------------------
def _require_mapping(value: Any, where: str) -> dict:
    if not isinstance(value, Mapping):
        raise DriverCatalogError(f"{where} must be a mapping, got {type(value).__name__}")
    return dict(value)


def _reject_unknown(mapping: Mapping[str, Any], allowed: frozenset[str], where: str) -> None:
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise DriverCatalogError(
            f"{where}: unknown key(s) {unknown} (allowed: {sorted(allowed)})"
        )
    missing = sorted(allowed - set(mapping))
    if missing:
        raise DriverCatalogError(f"{where}: missing required key(s) {missing}")


def _number(value: Any, where: str, *, positive: bool = False, allow_none: bool = True) -> float | None:
    if value is None:
        if allow_none:
            return None
        raise DriverCatalogError(f"{where} must be a number, got null")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DriverCatalogError(f"{where} must be a number, got {value!r}")
    x = float(value)
    if not math.isfinite(x):
        raise DriverCatalogError(f"{where} must be finite, got {value!r}")
    if positive and x <= 0.0:
        raise DriverCatalogError(f"{where} must be > 0, got {value!r}")
    return x


def _required_number(value: Any, where: str, *, positive: bool = False) -> float:
    number = _number(value, where, positive=positive, allow_none=False)
    assert number is not None  # allow_none=False guarantees a float
    return number


def _string(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DriverCatalogError(f"{where} must be a non-empty string, got {value!r}")
    return value.strip()


def _optional_string(value: Any, where: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise DriverCatalogError(f"{where} must be a string or null, got {value!r}")
    return value.strip()


def _pair(value: Any, where: str, *, positive: bool) -> tuple[float, float] | None:
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise DriverCatalogError(f"{where} must be a two-element list, got {value!r}")
    lo = _required_number(value[0], f"{where}[0]", positive=positive)
    hi = _required_number(value[1], f"{where}[1]", positive=positive)
    if lo > hi:
        raise DriverCatalogError(f"{where} must be ascending, got {value!r}")
    return (lo, hi)


def _numeric_map(value: Any, where: str) -> dict[str, float]:
    if value is None:
        return {}
    mapping = _require_mapping(value, where)
    unknown = sorted(set(mapping) - _P12_NUMERIC)
    if unknown:
        raise DriverCatalogError(
            f"{where}: unknown P12 parameter(s) {unknown} "
            f"(known: {sorted(_P12_NUMERIC)})"
        )
    out: dict[str, float] = {}
    for key, raw in mapping.items():
        out[key] = _number(raw, f"{where}.{key}", positive=True, allow_none=False)  # type: ignore[assignment]
    return out


def _p12_missing(published: Mapping[str, float]) -> list[str]:
    """Required P12 keys absent from ``published`` (both alternatives reported when absent)."""
    have = set(published)
    missing: list[str] = []
    if "re_ohm" not in have:
        missing.append("re_ohm")
    if "sd_cm2" not in have:
        missing.append("sd_cm2")
    if not ({"mmd_g", "mms_g"} & have):
        missing.append("mmd_g")
    if not ({"fs_hz", "cms_mm_per_n"} & have):
        missing.extend(["fs_hz", "cms_mm_per_n"])
    if not ({"qms", "rms_kg_s"} & have or {"qts", "qes"} <= have):
        missing.append("qms")
    if not ({"bl_tm", "qes"} & have):
        missing.append("bl_tm")
    return missing


# --------------------------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------------------------
def load_driver(path: Path) -> DriverSpec:
    """Load and validate one ``hornfab_driver_catalog_v1`` YAML file."""
    path = Path(path)
    with path.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, Mapping):
        raise DriverCatalogError(f"{path}: top level must be a mapping")
    top = dict(raw)
    _reject_unknown(top, _TOP_KEYS, f"{path.name}")
    if top.get("schema") != SCHEMA_ID:
        raise DriverCatalogError(
            f"{path.name}: schema must be {SCHEMA_ID!r}, got {top.get('schema')!r}"
        )

    ident_raw = _require_mapping(top["identity"], f"{path.name}.identity")
    _reject_unknown(ident_raw, _IDENTITY_KEYS, f"{path.name}.identity")
    architecture = _string(ident_raw["architecture"], f"{path.name}.identity.architecture")
    if architecture not in ARCHITECTURES:
        raise DriverCatalogError(
            f"{path.name}.identity.architecture must be one of {ARCHITECTURES}, got {architecture!r}"
        )
    evidence_grade = _string(ident_raw["evidence_grade"], f"{path.name}.identity.evidence_grade")
    if evidence_grade not in EVIDENCE_GRADES:
        raise DriverCatalogError(
            f"{path.name}.identity.evidence_grade must be one of {EVIDENCE_GRADES}, "
            f"got {evidence_grade!r}"
        )
    identity = DriverIdentity(
        manufacturer=_string(ident_raw["manufacturer"], f"{path.name}.identity.manufacturer"),
        model=_string(ident_raw["model"], f"{path.name}.identity.model"),
        variant=_string(ident_raw["variant"], f"{path.name}.identity.variant"),
        impedance_ohm=_number(  # type: ignore[assignment]
            ident_raw["impedance_ohm"], f"{path.name}.identity.impedance_ohm",
            positive=True, allow_none=False,
        ),
        architecture=architecture,
        source_url=_string(ident_raw["source_url"], f"{path.name}.identity.source_url"),
        source_retrieved_utc=_string(
            ident_raw["source_retrieved_utc"], f"{path.name}.identity.source_retrieved_utc"
        ),
        source_revision=_string(
            ident_raw["source_revision"], f"{path.name}.identity.source_revision"
        ),
        evidence_grade=evidence_grade,
    )

    iface_raw = _require_mapping(top["interface"], f"{path.name}.interface")
    _reject_unknown(iface_raw, _INTERFACE_KEYS, f"{path.name}.interface")
    convention = _string(
        iface_raw["exit_angle_convention"], f"{path.name}.interface.exit_angle_convention"
    )
    if convention not in EXIT_ANGLE_CONVENTIONS:
        raise DriverCatalogError(
            f"{path.name}.interface.exit_angle_convention must be one of "
            f"{EXIT_ANGLE_CONVENTIONS}, got {convention!r}"
        )
    interface = InterfaceSpec(
        nominal_exit=_string(iface_raw["nominal_exit"], f"{path.name}.interface.nominal_exit"),
        actual_exit_diameter_mm=_number(
            iface_raw["actual_exit_diameter_mm"], f"{path.name}.interface.actual_exit_diameter_mm",
            positive=True,
        ),
        exit_angle_deg=_number(
            iface_raw["exit_angle_deg"], f"{path.name}.interface.exit_angle_deg", positive=True
        ),
        exit_angle_convention=convention,
        adaptation_throat=_string(
            iface_raw["adaptation_throat"], f"{path.name}.interface.adaptation_throat"
        ),
        adaptation_throat_length_mm=_number(
            iface_raw["adaptation_throat_length_mm"],
            f"{path.name}.interface.adaptation_throat_length_mm", positive=True,
        ),
        mounting=_string(iface_raw["mounting"], f"{path.name}.interface.mounting"),
        reference_plane=_string(
            iface_raw["reference_plane"], f"{path.name}.interface.reference_plane"
        ),
        port_velocity_basis=_string(
            iface_raw["port_velocity_basis"], f"{path.name}.interface.port_velocity_basis"
        ),
    )

    model_raw = _require_mapping(top["model"], f"{path.name}.model")
    _reject_unknown(model_raw, _MODEL_KEYS, f"{path.name}.model")
    published = _numeric_map(model_raw["published"], f"{path.name}.model.published")
    fitted = _numeric_map(model_raw["fitted"], f"{path.name}.model.fitted")
    assumed = _numeric_map(model_raw["assumed"], f"{path.name}.model.assumed")
    unavailable_raw = model_raw["unavailable"]
    if not isinstance(unavailable_raw, (list, tuple)):
        raise DriverCatalogError(f"{path.name}.model.unavailable must be a list")
    unavailable = tuple(
        _string(k, f"{path.name}.model.unavailable[]") for k in unavailable_raw
    )
    bad = sorted(set(unavailable) - _P12_NUMERIC)
    if bad:
        raise DriverCatalogError(
            f"{path.name}.model.unavailable: unknown P12 parameter(s) {bad}"
        )
    p12_complete = model_raw["p12_complete"]
    if not isinstance(p12_complete, bool):
        raise DriverCatalogError(f"{path.name}.model.p12_complete must be a boolean")
    model = DriverModelSpec(
        published=published,
        fitted=fitted,
        assumed=assumed,
        unavailable=unavailable,
        p12_complete=p12_complete,
    )

    limits_raw = _require_mapping(top["limits"], f"{path.name}.limits")
    _reject_unknown(limits_raw, _LIMIT_KEYS, f"{path.name}.limits")
    limits = DriverLimitSpec(
        min_crossover_hz=_number(
            limits_raw["min_crossover_hz"], f"{path.name}.limits.min_crossover_hz", positive=True
        ),
        min_crossover_filter=_optional_string(
            limits_raw["min_crossover_filter"], f"{path.name}.limits.min_crossover_filter"
        ),
        min_crossover_condition=_optional_string(
            limits_raw["min_crossover_condition"], f"{path.name}.limits.min_crossover_condition"
        ),
        power_aes_w=_number(
            limits_raw["power_aes_w"], f"{path.name}.limits.power_aes_w", positive=True
        ),
        power_condition=_optional_string(
            limits_raw["power_condition"], f"{path.name}.limits.power_condition"
        ),
        sensitivity_db=_number(
            limits_raw["sensitivity_db"], f"{path.name}.limits.sensitivity_db"
        ),
        sensitivity_condition=_optional_string(
            limits_raw["sensitivity_condition"], f"{path.name}.limits.sensitivity_condition"
        ),
        frequency_range_hz=_pair(
            limits_raw["frequency_range_hz"], f"{path.name}.limits.frequency_range_hz",
            positive=True,
        ),
        xmax_mm=_number(limits_raw["xmax_mm"], f"{path.name}.limits.xmax_mm", positive=True),
        calibrated_validity_band_hz=_pair(
            limits_raw["calibrated_validity_band_hz"],
            f"{path.name}.limits.calibrated_validity_band_hz", positive=True,
        ),
    )

    notes = top.get("notes") or ""
    if not isinstance(notes, str):
        raise DriverCatalogError(f"{path.name}.notes must be a string")
    spec = DriverSpec(
        identity=identity,
        interface=interface,
        model=model,
        limits=limits,
        notes=notes,
    )
    validate_driver_spec(spec)
    return spec


def load_catalog(root: Path = DRIVERS_CATALOG) -> dict[str, DriverSpec]:
    """Load every ``*.yaml`` under ``root``, keyed by ``identity.variant``.

    Raises on duplicate variants, unknown schema keys, or an empty catalog.
    """
    root = Path(root)
    if not root.is_dir():
        raise DriverCatalogError(f"driver catalog directory not found: {root}")
    catalog: dict[str, DriverSpec] = {}
    for path in sorted(root.glob("*.yaml")):
        spec = load_driver(path)
        key = spec.identity.variant
        if key in catalog:
            raise DriverCatalogError(
                f"duplicate driver variant {key!r} in {path.name} and an earlier file"
            )
        catalog[key] = spec
    if not catalog:
        raise DriverCatalogError(f"no driver YAML files found under {root}")
    return catalog


def validate_driver_spec(spec: DriverSpec) -> None:
    """Cross-field validation that a parsed :class:`DriverSpec` is internally consistent."""
    if not isinstance(spec, DriverSpec):
        raise TypeError(f"expected DriverSpec, got {type(spec).__name__}")
    ident, iface, model, limits = spec.identity, spec.interface, spec.model, spec.limits
    ident_variant = getattr(ident.variant, "strip", lambda: "")()
    if not ident_variant:
        raise DriverCatalogError("identity.variant must be non-empty")
    if ident.architecture not in ARCHITECTURES:
        raise DriverCatalogError(f"unknown architecture {ident.architecture!r}")
    if not math.isfinite(ident.impedance_ohm) or ident.impedance_ohm <= 0.0:
        raise DriverCatalogError("identity.impedance_ohm must be a positive finite number")
    if ident.evidence_grade not in EVIDENCE_GRADES:
        raise DriverCatalogError(f"unknown evidence_grade {ident.evidence_grade!r}")

    if iface.actual_exit_diameter_mm is not None and (
        not math.isfinite(iface.actual_exit_diameter_mm) or iface.actual_exit_diameter_mm <= 0.0
    ):
        raise DriverCatalogError("interface.actual_exit_diameter_mm must be positive when set")
    if iface.exit_angle_convention not in EXIT_ANGLE_CONVENTIONS:
        raise DriverCatalogError(
            f"unknown exit_angle_convention {iface.exit_angle_convention!r}"
        )

    for name, mapping in (
        ("published", model.published),
        ("fitted", model.fitted),
        ("assumed", model.assumed),
    ):
        unknown = sorted(set(mapping) - _P12_NUMERIC)
        if unknown:
            raise DriverCatalogError(f"model.{name}: unknown P12 parameter(s) {unknown}")
        for key, value in mapping.items():
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise DriverCatalogError(f"model.{name}.{key} must be numeric")
            if not math.isfinite(float(value)) or float(value) <= 0.0:
                raise DriverCatalogError(f"model.{name}.{key} must be positive and finite")

    missing = _p12_missing(model.published)
    if model.p12_complete != (not missing):
        raise DriverCatalogError(
            f"model.p12_complete={model.p12_complete} disagrees with published data "
            f"(missing: {sorted(missing)})"
        )
    # Declared unavailable keys must be genuinely absent from published data.
    declared_but_published = sorted(set(model.unavailable) & set(model.published))
    if declared_but_published:
        raise DriverCatalogError(
            f"model.unavailable lists keys that are published: {declared_but_published}"
        )
    # Every computed missing key must be declared unavailable, so a null always has a reason.
    undeclared = sorted(set(missing) - set(model.unavailable))
    if undeclared:
        raise DriverCatalogError(
            f"model.unavailable is missing required keys absent from published data: {undeclared}"
        )

    if limits.frequency_range_hz is not None:
        lo, hi = limits.frequency_range_hz
        if not (math.isfinite(lo) and math.isfinite(hi) and 0.0 < lo <= hi):
            raise DriverCatalogError("limits.frequency_range_hz must be ascending positive")
    if limits.min_crossover_hz is not None and limits.min_crossover_hz <= 0.0:
        raise DriverCatalogError("limits.min_crossover_hz must be positive when set")
    if limits.sensitivity_db is not None and not math.isfinite(limits.sensitivity_db):
        raise DriverCatalogError("limits.sensitivity_db must be finite when set")


def f11_hz(actual_exit_diameter_mm: float, c_m_s: float = 343.0) -> float:
    """First non-planar mode cut-on of a circular exit, in Hz.

    ``f11 = ka * c / (pi * d)`` with ``ka = 1.84118`` (first zero of ``J1'``) and ``d`` the
    **actual** diameter in metres. Never call this with a nominal inch class.
    """
    d = _required_number(actual_exit_diameter_mm, "actual_exit_diameter_mm", positive=True)
    c = _required_number(c_m_s, "c_m_s", positive=True)
    return _CUT_ON_KA * c / (math.pi * d * 1e-3)


def as_compression_driver(spec: DriverSpec) -> CompressionDriver:
    """Map published P12 fields to a :class:`CompressionDriver`; refuse incomplete/coaxial data."""
    if not isinstance(spec, DriverSpec):
        raise TypeError(f"expected DriverSpec, got {type(spec).__name__}")
    if spec.identity.architecture == "coaxial_multiport":
        raise UnsupportedArchitecture(
            f"{spec.identity.variant} is coaxial/multiport; scalar coupling is not defined"
        )
    missing = _p12_missing(spec.model.published)
    if missing:
        raise DriverModelIncomplete(missing, variant=spec.identity.variant)

    data: dict[str, Any] = {"name": spec.identity.variant}
    data.update(spec.model.published)
    iface = spec.interface
    limits = spec.limits
    if iface.actual_exit_diameter_mm is not None:
        data["exit_diameter_mm"] = float(iface.actual_exit_diameter_mm)
    data["nominal_impedance_ohm"] = float(spec.identity.impedance_ohm)
    if limits.min_crossover_hz is not None:
        data["min_crossover_hz"] = float(limits.min_crossover_hz)
    if limits.power_aes_w is not None:
        data["power_aes_w"] = float(limits.power_aes_w)
    if limits.sensitivity_db is not None:
        data["published_sensitivity_db"] = float(limits.sensitivity_db)
    if limits.sensitivity_condition:
        data["published_sensitivity_condition"] = limits.sensitivity_condition
    if limits.min_crossover_condition:
        data["notes"] = limits.min_crossover_condition
    return CompressionDriver.from_dict(data)


def _response_diameter_mm(resp) -> tuple[float | None, str, bool]:
    """Return ``(diameter_mm, method, shape_verified)`` for a response/source-port object."""
    if resp is None:
        return (None, "unresolved", False)

    diameter = getattr(resp, "diameter_mm", None)
    if diameter is not None:
        try:
            d = float(diameter)
        except (TypeError, ValueError):
            d = float("nan")
        if math.isfinite(d) and d > 0.0:
            verified = bool(getattr(resp, "shape_verified", False))
            return (d, "declared_diameter", verified)

    # A SourcePortSpec carries the driven throat area as ``driven_area_m2`` (not ``area_m2``);
    # read that first so a real source port with no declared diameter still matches by area.
    # ``projected_interface_area_m2`` is deliberately not used: it is not the driven throat area.
    area = getattr(resp, "driven_area_m2", None)
    if area is None:
        area = getattr(resp, "area_m2", None)
    if area is None:
        try:  # Response-like object: derive the throat area from its stored tag areas.
            from ..metrics.loudness import throat_area_m2

            area = throat_area_m2(resp)
        except Exception:
            area = None
    if area is not None:
        try:
            a = float(area)
        except (TypeError, ValueError):
            a = float("nan")
        if math.isfinite(a) and a > 0.0:
            # Area-equivalent diameter is never a shape-verified interface.
            return (2.0 * math.sqrt(a / math.pi) * 1e3, "area_equivalent", False)

    return (None, "unresolved", False)


def interface_matches_response(spec: DriverSpec, resp) -> InterfaceMatch:
    """Compare a driver's actual exit to a response/source-port interface.

    Resolution order (never the nominal inch class):

    1. ``resp.diameter_mm`` if known (declared diameter; honours ``resp.shape_verified``).
    2. ``resp.driven_area_m2`` (the ``SourcePortSpec`` driven throat area), then ``resp.area_m2``,
       then a stored response throat area, converted to an area-equivalent diameter with
       ``shape_verified=False``. ``projected_interface_area_m2`` and the nominal inch class are
       never used.
    3. Unresolved -> ``matched=False``.

    A match requires ``|driver_actual - response| <= MATCH_TOLERANCE_MM``.
    """
    if not isinstance(spec, DriverSpec):
        raise TypeError(f"expected DriverSpec, got {type(spec).__name__}")
    driver_d = spec.interface.actual_exit_diameter_mm
    if driver_d is None:
        return InterfaceMatch(
            matched=False,
            method="unresolved",
            driver_actual_exit_diameter_mm=None,
            response_diameter_mm=None,
            delta_mm=None,
            tolerance_mm=MATCH_TOLERANCE_MM,
            shape_verified=False,
            reason="driver actual exit diameter is null/unresolved",
        )
    response_d, method, verified = _response_diameter_mm(resp)
    if response_d is None:
        return InterfaceMatch(
            matched=False,
            method="unresolved",
            driver_actual_exit_diameter_mm=float(driver_d),
            response_diameter_mm=None,
            delta_mm=None,
            tolerance_mm=MATCH_TOLERANCE_MM,
            shape_verified=False,
            reason="response interface has no declared diameter or usable area",
        )
    delta = abs(float(driver_d) - response_d)
    matched = delta <= MATCH_TOLERANCE_MM
    return InterfaceMatch(
        matched=matched,
        method=method,
        driver_actual_exit_diameter_mm=float(driver_d),
        response_diameter_mm=response_d,
        delta_mm=delta,
        tolerance_mm=MATCH_TOLERANCE_MM,
        shape_verified=verified,
        reason=(
            f"actual exit {driver_d:.3f} mm vs response {response_d:.3f} mm "
            f"({method}); delta {delta:.3f} mm {'<=' if matched else '>'} "
            f"{MATCH_TOLERANCE_MM:.3f} mm"
        ),
    )


def _interface_signature(spec: DriverSpec) -> tuple:
    iface = spec.interface
    return tuple(getattr(iface, name) for name in _INTERFACE_MESH_FIELDS)


def cache_reusable(
    previous: DriverSpec, current: DriverSpec, interface_unchanged: bool
) -> tuple[bool, str]:
    """Whether a cached driver-coupled result can be reused.

    Reusable only when the caller confirms the geometry/mesh/solve/source/mount/medium/fidelity
    are unchanged **and** the catalog's mesh-interface fields agree. Different motor parameters
    (including an 8 ohm vs 16 ohm variant) on the same exact interface are reusable, because the
    scalar horn/source result does not depend on the motor. A new diameter, exit angle, adaptation
    throat, or mounting is not reusable. Coaxial/multiport drivers have no scalar cache.
    """
    for name, spec in (("previous", previous), ("current", current)):
        if not isinstance(spec, DriverSpec):
            raise TypeError(f"{name} must be a DriverSpec, got {type(spec).__name__}")
    if not interface_unchanged:
        return (
            False,
            "caller reports geometry/mesh/solve/source/mount/medium/fidelity or interface changed",
        )
    if previous.identity.architecture == "coaxial_multiport" or (
        current.identity.architecture == "coaxial_multiport"
    ):
        return (False, "coaxial/multiport architecture has no scalar interface cache")
    if _interface_signature(previous) != _interface_signature(current):
        changed = [
            name
            for name in _INTERFACE_MESH_FIELDS
            if getattr(previous.interface, name) != getattr(current.interface, name)
        ]
        return (False, f"catalog interface fields differ: {changed}")
    motor_changed = previous.model.published != current.model.published or (
        previous.identity.impedance_ohm != current.identity.impedance_ohm
    )
    detail = "motor/catalog parameters differ but the interface is identical" if motor_changed else (
        "identical driver and interface"
    )
    return (True, f"reusable: {detail}")
