"""Read-only component library for compact active two-way selection (2026-12-14).

What this is
------------
One joined, immutable view over the **production** driver catalogs plus the additive
``drivers/catalog_extensions`` records, with economics/mechanics companions attached. It does not
create a second driver database: extension records are parsed by the same
``hornlab_search.driver.catalog.load_driver`` and the same ``hornfab_driver_catalog_v1`` schema and
validator, and woofers come from the production ``woofer_seed.load_driver_catalog`` path.

The production catalog stays a frozen 18-anchor snapshot (``tests/test_driver_catalog.py`` asserts
it). Extension records are therefore additive files under their own root; promoting one into
``drivers/catalog`` is a deliberate parent decision (move the file + edit the snapshot test), not
something this module does at import time.

Separation the parent asked for, each on its own field block and never merged:

* identity          - ``component_id``/manufacturer/model/variant/impedance
* mechanical        - ``interface`` (exit) and ``cabinet`` (cutout/frame/depth) / ``mechanical``
* simulation source - ``simulation`` (published / fitted / assumed / unavailable, never mixed)
* calibration       - ``calibration`` (absent unless a measured or coupled transfer exists)
* alignment         - ``alignment`` (only ever set from a production ``BoxPoint``)
* economics         - ``economics`` (dated, evidence-graded, never part of an identity)
* evidence quality  - ``evidence`` (deterministic checklist, not a vibe score)

Hard rules encoded here:

* A published exit angle is never halved, doubled or converted; ``combined_exit`` and ``unknown``
  conventions stay unusable as a scalar cone angle.
* An actual exit diameter is never derived from a nominal inch class.
* An unknown price, dimension or parameter stays ``None`` and is listed as missing.
* Changing a price, retailer, availability or body dimension does not change ``identity_key``.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from ..driver import catalog as _catalog
from ..driver.catalog import DriverModelIncomplete, DriverSpec, UnsupportedArchitecture
from ..meh.drivers import ConeDriver
from ..system import woofer_seed as _woofer_seed
from .companions import (
    DEFAULT_ECONOMICS_PATH,
    DEFAULT_MECHANICAL_PATH,
    EconomicsRecord,
    MechanicalRecord,
    load_economics,
    load_mechanical,
)

__all__ = [
    "REPO_ROOT",
    "CATALOG_EXTENSION_ROOT",
    "COMPONENT_KINDS",
    "MechanicalInterface",
    "SimulationSource",
    "CalibrationStatus",
    "CabinetGeometry",
    "LowFrequencyAlignment",
    "EvidenceReport",
    "ComponentRecord",
    "ComponentLibrary",
    "ComponentLibraryError",
    "load_compression_library",
    "load_woofer_library",
    "load_component_library",
    "COMPRESSION_EVIDENCE_ITEMS",
    "WOOFER_EVIDENCE_ITEMS",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
#: Additive extension records parsed by the production schema/validator.
CATALOG_EXTENSION_ROOT = REPO_ROOT / "drivers" / "catalog_extensions"

COMPONENT_KINDS = ("compression_driver", "woofer")

#: What "evidence completeness" counts, per kind. A fully known record answers all of these.
COMPRESSION_EVIDENCE_ITEMS = (
    "identity_source",
    "actual_exit_diameter",
    "exit_angle_convention",
    "adaptation_throat",
    "mounting",
    "min_crossover",
    "power_rating",
    "sensitivity",
    "frequency_range",
    "body_dimensions",
    "price",
)
WOOFER_EVIDENCE_ITEMS = (
    "identity_source",
    "ts_fs",
    "ts_re",
    "ts_sd",
    "ts_xmax",
    "power_rating",
    "baffle_cutout",
    "frame_od",
    "mounting_depth",
    "price",
)


class ComponentLibraryError(ValueError):
    """The component library cannot be built unambiguously."""


# --------------------------------------------------------------------------------------- blocks
@dataclass(frozen=True)
class MechanicalInterface:
    """The exit as it meets a horn mesh. Every unresolved item is named, never defaulted."""

    nominal_exit: str
    actual_exit_diameter_mm: float | None
    exit_angle_deg: float | None
    exit_angle_convention: str
    adaptation_throat: str
    adaptation_throat_length_mm: float | None
    mounting: str
    unresolved: tuple[str, ...] = ()

    @property
    def angle_is_canonical_scalar(self) -> bool:
        """True only for a published half/full cone angle; ``combined_exit``/``unknown`` are not.

        This never converts a value. A published half angle stays the published half angle.
        """
        return self.exit_angle_deg is not None and self.exit_angle_convention in ("half", "full")

    @property
    def angle_is_usable_for_solid_construction(self) -> bool:
        """An angle can only size a throat if its convention is known; otherwise it is refused."""
        return self.angle_is_canonical_scalar


@dataclass(frozen=True)
class SimulationSource:
    """Which lumped model would be used and exactly which data would feed it."""

    kind: str  # "p12_lumped" | "ts_lumped"
    published: Mapping[str, float]
    fitted: Mapping[str, float]
    assumed: Mapping[str, float]
    unavailable: tuple[str, ...]
    complete: bool
    model_available: bool
    reason: str

    @property
    def uses_only_published(self) -> bool:
        return not self.fitted and not self.assumed


@dataclass(frozen=True)
class CalibrationStatus:
    """Measured/coupled complex transfer availability. Absent unless actually established."""

    has_measured_terminal_transfer: bool
    has_coupled_network_evidence: bool
    status: str
    reason: str


@dataclass(frozen=True)
class CabinetGeometry:
    """Published mounting geometry for a cone driver (never inferred from a cutout)."""

    cutout_mm: float | None
    frame_od_mm: float | None
    depth_mm: float | None
    complete_for_installed_bem: bool
    missing_fields: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class LowFrequencyAlignment:
    """One resolved production ``BoxPoint`` summary; never an invented alignment."""

    kind: str
    net_volume_l: float
    tuning_hz: float | None
    external_width_mm: float
    external_height_mm: float
    external_depth_mm: float
    wall_mm: float
    port_type: str
    port_throat_area_cm2: float | None
    port_neck_mm: float | None
    source: str


@dataclass(frozen=True)
class EvidenceReport:
    """Deterministic completeness report: the fraction of a fixed checklist that is known."""

    grade: str
    present: tuple[str, ...]
    missing: tuple[str, ...]
    required: tuple[str, ...]

    @property
    def completeness(self) -> float:
        if not self.required:
            return 0.0
        return len(self.present) / len(self.required)


@dataclass(frozen=True)
class ComponentRecord:
    """One selectable component: identity + separate blocks, nothing merged."""

    component_id: str
    kind: str
    manufacturer: str
    model: str
    variant: str
    impedance_ohm: float | None
    registry: str  # "production" | "extension" | "system_catalog"
    interface: MechanicalInterface | None
    simulation: SimulationSource
    calibration: CalibrationStatus
    cabinet: CabinetGeometry | None
    mechanical: MechanicalRecord | None
    alignment: LowFrequencyAlignment | None
    economics: EconomicsRecord | None
    evidence: EvidenceReport
    driver_spec: DriverSpec | None = None
    cone_driver: ConeDriver | None = None

    # -- economics views -------------------------------------------------------------------
    @property
    def price_usd(self) -> float | None:
        return None if self.economics is None else self.economics.price_usd

    @property
    def price_tier(self) -> str | None:
        return None if self.economics is None else self.economics.tier

    @property
    def availability(self) -> str:
        return "unknown" if self.economics is None else self.economics.availability

    # -- capability views ------------------------------------------------------------------
    @property
    def min_crossover_hz(self) -> float | None:
        if self.driver_spec is None:
            return None
        return self.driver_spec.limits.min_crossover_hz

    @property
    def sensitivity_db(self) -> float | None:
        if self.driver_spec is not None:
            return self.driver_spec.limits.sensitivity_db
        if self.cone_driver is not None:
            return self.cone_driver.sens_db_2v83
        return None

    @property
    def physical_size_mm(self) -> float | None:
        """Largest published body/face dimension; ``None`` when nothing is published."""
        if self.mechanical is not None:
            candidates = (self.mechanical.body_od_mm, self.mechanical.body_depth_mm)
            values = [v for v in candidates if v is not None]
            if values:
                return max(values)
        if self.cabinet is not None:
            values = [v for v in (self.cabinet.frame_od_mm, self.cabinet.depth_mm) if v is not None]
            if values:
                return max(values)
        return None

    @property
    def net_volume_l(self) -> float | None:
        return None if self.alignment is None else self.alignment.net_volume_l

    # -- identity -------------------------------------------------------------------------
    def identity_payload(self) -> dict:
        """The exact payload hashed into ``identity_key``. Contains no price or body data."""
        payload: dict = {
            "component_id": self.component_id,
            "kind": self.kind,
            "manufacturer": self.manufacturer,
            "model": self.model,
            "variant": self.variant,
            "impedance_ohm": self.impedance_ohm,
            "simulation": {
                "kind": self.simulation.kind,
                "published": dict(sorted(self.simulation.published.items())),
                "fitted": dict(sorted(self.simulation.fitted.items())),
                "assumed": dict(sorted(self.simulation.assumed.items())),
                "unavailable": list(self.simulation.unavailable),
            },
        }
        if self.interface is not None:
            payload["interface"] = {
                "nominal_exit": self.interface.nominal_exit,
                "actual_exit_diameter_mm": self.interface.actual_exit_diameter_mm,
                "exit_angle_deg": self.interface.exit_angle_deg,
                "exit_angle_convention": self.interface.exit_angle_convention,
                "adaptation_throat": self.interface.adaptation_throat,
                "adaptation_throat_length_mm": self.interface.adaptation_throat_length_mm,
                "mounting": self.interface.mounting,
            }
        if self.cabinet is not None:
            payload["cabinet"] = {
                "cutout_mm": self.cabinet.cutout_mm,
                "frame_od_mm": self.cabinet.frame_od_mm,
                "depth_mm": self.cabinet.depth_mm,
            }
        return payload

    @property
    def identity_key(self) -> str:
        blob = json.dumps(self.identity_payload(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

    def with_alignment(self, alignment: LowFrequencyAlignment | None) -> "ComponentRecord":
        return replace(self, alignment=alignment)

    def with_economics(self, economics: EconomicsRecord | None) -> "ComponentRecord":
        return replace(self, economics=economics)


@dataclass(frozen=True)
class ComponentLibrary:
    """Joined library: records plus the visible rejections that never silently disappear."""

    records: tuple[ComponentRecord, ...]
    rejected: tuple[dict, ...] = ()
    economics_path: str = ""
    mechanical_path: str = ""

    def by_id(self) -> dict[str, ComponentRecord]:
        return {record.component_id: record for record in self.records}

    def of_kind(self, kind: str) -> tuple[ComponentRecord, ...]:
        if kind not in COMPONENT_KINDS:
            raise ComponentLibraryError(f"unknown component kind {kind!r}")
        return tuple(record for record in self.records if record.kind == kind)


# ----------------------------------------------------------------------------------- builders
def _evidence(
    required: Sequence[str], present: Iterable[str], grade: str
) -> EvidenceReport:
    present_set = {name for name in present if name in required}
    missing = tuple(name for name in required if name not in present_set)
    return EvidenceReport(
        grade=grade,
        present=tuple(name for name in required if name in present_set),
        missing=missing,
        required=tuple(required),
    )


def _compression_record(
    spec: DriverSpec,
    registry: str,
    economics: EconomicsRecord | None,
    mechanical: MechanicalRecord | None,
) -> ComponentRecord:
    iface = spec.interface
    unresolved: list[str] = []
    if iface.actual_exit_diameter_mm is None:
        unresolved.append("actual_exit_diameter_mm")
    if iface.exit_angle_deg is None:
        unresolved.append("exit_angle_deg")
    if iface.exit_angle_convention == "unknown":
        unresolved.append("exit_angle_convention")
    if iface.adaptation_throat == "unknown":
        unresolved.append("adaptation_throat")
    if iface.adaptation_throat_length_mm is None:
        unresolved.append("adaptation_throat_length_mm")
    if iface.mounting == "unpublished":
        unresolved.append("mounting")

    model = spec.model
    try:
        spec.as_compression_driver()
        model_available, reason = True, "published P12 fields complete"
    except UnsupportedArchitecture as exc:
        model_available, reason = False, str(exc)
    except DriverModelIncomplete as exc:
        model_available, reason = False, str(exc)

    simulation = SimulationSource(
        kind="p12_lumped",
        published=dict(model.published),
        fitted=dict(model.fitted),
        assumed=dict(model.assumed),
        unavailable=tuple(model.unavailable),
        complete=bool(model.p12_complete),
        model_available=model_available,
        reason=reason,
    )
    calibration = CalibrationStatus(
        has_measured_terminal_transfer=False,
        has_coupled_network_evidence=False,
        status="absent",
        reason=(
            "the production compression-driver catalog stores published datasheet fields only; "
            "no measured or coupled complex terminal transfer exists for this record"
        ),
    )

    present: list[str] = []
    if spec.identity.source_url:
        present.append("identity_source")
    if iface.actual_exit_diameter_mm is not None:
        present.append("actual_exit_diameter")
    if iface.exit_angle_deg is not None and iface.exit_angle_convention != "unknown":
        present.append("exit_angle_convention")
    if iface.adaptation_throat != "unknown":
        present.append("adaptation_throat")
    if iface.mounting != "unpublished":
        present.append("mounting")
    if spec.limits.min_crossover_hz is not None:
        present.append("min_crossover")
    if spec.limits.power_aes_w is not None:
        present.append("power_rating")
    if spec.limits.sensitivity_db is not None:
        present.append("sensitivity")
    if spec.limits.frequency_range_hz is not None:
        present.append("frequency_range")
    if mechanical is not None and (
        mechanical.body_od_mm is not None or mechanical.body_depth_mm is not None
    ):
        present.append("body_dimensions")
    if economics is not None and economics.has_price:
        present.append("price")

    return ComponentRecord(
        component_id=spec.identity.variant,
        kind="compression_driver",
        manufacturer=spec.identity.manufacturer,
        model=spec.identity.model,
        variant=spec.identity.variant,
        impedance_ohm=spec.identity.impedance_ohm,
        registry=registry,
        interface=MechanicalInterface(
            nominal_exit=iface.nominal_exit,
            actual_exit_diameter_mm=iface.actual_exit_diameter_mm,
            exit_angle_deg=iface.exit_angle_deg,
            exit_angle_convention=iface.exit_angle_convention,
            adaptation_throat=iface.adaptation_throat,
            adaptation_throat_length_mm=iface.adaptation_throat_length_mm,
            mounting=iface.mounting,
            unresolved=tuple(unresolved),
        ),
        simulation=simulation,
        calibration=calibration,
        cabinet=None,
        mechanical=mechanical,
        alignment=None,
        economics=economics,
        evidence=_evidence(COMPRESSION_EVIDENCE_ITEMS, present, spec.identity.evidence_grade),
        driver_spec=spec,
    )


def _woofer_record(
    entry: _woofer_seed.DriverEntry,
    economics: EconomicsRecord | None,
    mechanical: MechanicalRecord | None,
) -> ComponentRecord:
    cone = entry.cone
    geometry = entry.driver.geometry_mm
    complete = bool(entry.driver.data_quality["has_full_geometry"])
    cabinet = CabinetGeometry(
        cutout_mm=cone.cutout_mm,
        frame_od_mm=cone.frame_od_mm,
        depth_mm=cone.depth_mm,
        complete_for_installed_bem=complete,
        missing_fields=tuple(entry.missing_geometry_fields),
        source=entry.geometry_file or "no geometry document",
    )
    published = {
        "fs_hz": cone.fs_hz,
        "re_ohm": cone.re_ohm,
        "le_h": cone.le_h,
        "bl_tm": cone.bl_tm,
        "sd_m2": cone.sd_m2,
        "xmax_m": cone.xmax_m,
        "p_aes_w": cone.p_aes_w,
        "qms": cone.qms,
        "mms_kg": cone.mms_kg,
        "cms_m_per_n": cone.cms_m_per_n,
        "vas_l": cone.vas_l,
    }
    if cone.mmd_kg is not None:
        published["mmd_kg"] = cone.mmd_kg
    if cone.sens_db_2v83 is not None:
        published["sens_db_2v83"] = cone.sens_db_2v83
    simulation = SimulationSource(
        kind="ts_lumped",
        published=published,
        fitted={},
        assumed={},
        unavailable=(),
        complete=True,
        model_available=True,
        reason="production C8 cone record loaded by meh.drivers.load_cone",
    )
    calibration = CalibrationStatus(
        has_measured_terminal_transfer=False,
        has_coupled_network_evidence=False,
        status="absent",
        reason="no measured or coupled terminal transfer is stored for this cone record",
    )

    present: list[str] = []
    if entry.source_urls:
        present.append("identity_source")
    if cone.fs_hz:
        present.append("ts_fs")
    if cone.re_ohm:
        present.append("ts_re")
    if cone.sd_m2:
        present.append("ts_sd")
    if cone.xmax_m:
        present.append("ts_xmax")
    if cone.p_aes_w:
        present.append("power_rating")
    if cone.cutout_mm is not None:
        present.append("baffle_cutout")
    if cone.frame_od_mm is not None:
        present.append("frame_od")
    if cone.depth_mm is not None:
        present.append("mounting_depth")
    if economics is not None and economics.has_price:
        present.append("price")

    return ComponentRecord(
        component_id=entry.driver_id,
        kind="woofer",
        manufacturer=_manufacturer_from_name(cone.name),
        model=cone.name,
        variant=entry.driver_id,
        # C8 publishes Re, not a rated nominal impedance: the nominal value stays unknown rather
        # than being equated with Re.
        impedance_ohm=None,
        registry="system_catalog",
        interface=None,
        simulation=simulation,
        calibration=calibration,
        cabinet=cabinet,
        mechanical=mechanical,
        alignment=None,
        economics=economics,
        evidence=_evidence(WOOFER_EVIDENCE_ITEMS, present, "published"),
        cone_driver=cone,
        # geometry block is the authoritative cabinet input; keep it visible
        driver_spec=None,
    )


def _manufacturer_from_name(name: str) -> str:
    """Split the sourced display name's maker prefix; never invent a maker when absent."""
    for maker in (
        "FaitalPRO",
        "Faital Pro",
        "B&C",
        "Beyma",
        "Celestion",
        "Eighteen Sound",
        "18 Sound",
        "PRV Audio",
        "Purifi",
        "PURIFI",
        "SB Acoustics",
        "Dayton Audio",
        "LaVoce",
        "RCF",
        "BMS",
        "JBL",
        "Selenium",
        "Eminence",
    ):
        if name.lower().startswith(maker.lower()):
            return maker
    return "unknown"


def _load_compression_specs(
    roots: Sequence[Path],
) -> tuple[list[tuple[DriverSpec, str]], list[dict]]:
    specs: list[tuple[DriverSpec, str]] = []
    rejected: list[dict] = []
    seen: dict[str, str] = {}
    for index, root in enumerate(roots):
        registry = "production" if index == 0 else "extension"
        root = Path(root)
        if not root.is_dir():
            if index == 0:
                raise ComponentLibraryError(f"production catalog directory not found: {root}")
            continue
        for path in sorted(root.glob("*.yaml")):
            try:
                spec = _catalog.load_driver(path)
            except _catalog.DriverCatalogError as exc:
                rejected.append(
                    {"component_id": path.stem, "registry": registry, "reason": str(exc)}
                )
                continue
            variant = spec.identity.variant
            if variant in seen:
                raise ComponentLibraryError(
                    f"duplicate driver variant {variant!r} in {path.name} and an earlier record "
                    f"({seen[variant]}); extension records must not shadow the production catalog"
                )
            seen[variant] = f"{registry}:{path.name}"
            specs.append((spec, registry))
    return specs, rejected


def load_compression_library(
    *,
    roots: Sequence[Path] | None = None,
    economics_path: Path | str = DEFAULT_ECONOMICS_PATH,
    mechanical_path: Path | str = DEFAULT_MECHANICAL_PATH,
) -> ComponentLibrary:
    """Join production + extension compression-driver records with their companions."""
    if roots is None:
        roots = (_catalog.DRIVERS_CATALOG, CATALOG_EXTENSION_ROOT)
    economics = load_economics(economics_path)
    mechanical = load_mechanical(mechanical_path)
    specs, rejected = _load_compression_specs(roots)
    records: list[ComponentRecord] = []
    for spec, registry in specs:
        variant = spec.identity.variant
        eco = economics.get(variant)
        if eco is not None and eco.component_kind != "compression_driver":
            raise ComponentLibraryError(
                f"economics row {variant!r} is declared {eco.component_kind!r}, "
                "not compression_driver"
            )
        mech = mechanical.get(variant)
        if mech is not None and mech.component_kind != "compression_driver":
            raise ComponentLibraryError(
                f"mechanical row {variant!r} is declared {mech.component_kind!r}, "
                "not compression_driver"
            )
        records.append(_compression_record(spec, registry, eco, mech))
    records.sort(key=lambda r: r.component_id)
    return ComponentLibrary(
        records=tuple(records),
        rejected=tuple(rejected),
        economics_path=str(economics_path),
        mechanical_path=str(mechanical_path),
    )


def load_woofer_library(
    *,
    stems: Sequence[str] | None = None,
    ts_dir: Path | str | None = None,
    geometry_dir: Path | str | None = None,
    economics_path: Path | str = DEFAULT_ECONOMICS_PATH,
    mechanical_path: Path | str = DEFAULT_MECHANICAL_PATH,
) -> ComponentLibrary:
    """Join the production C8 system catalog with its companions.

    ``stems`` defaults to the archived study cohort plus the additive compact candidates that
    this lane added; ``DEFAULT_DRIVER_STEMS`` itself is untouched.
    """
    economics = load_economics(economics_path)
    mechanical = load_mechanical(mechanical_path)
    wanted = tuple(stems) if stems is not None else _default_woofer_stems()
    result = _woofer_seed.load_driver_catalog(
        list(wanted), ts_dir=ts_dir, geometry_dir=geometry_dir
    )
    records: list[ComponentRecord] = []
    for entry in result.entries:
        eco = economics.get(entry.driver_id)
        if eco is not None and eco.component_kind != "woofer":
            raise ComponentLibraryError(
                f"economics row {entry.driver_id!r} is declared {eco.component_kind!r}, not woofer"
            )
        mech = mechanical.get(entry.driver_id)
        records.append(_woofer_record(entry, eco, mech))
    records.sort(key=lambda r: r.component_id)
    return ComponentLibrary(
        records=tuple(records),
        rejected=tuple(result.rejected),
        economics_path=str(economics_path),
        mechanical_path=str(mechanical_path),
    )


def _default_woofer_stems() -> tuple[str, ...]:
    extra = ("faitalpro_8pr155", "prv_10w650a")
    stems = list(_woofer_seed.DEFAULT_DRIVER_STEMS)
    stems.extend(stem for stem in extra if stem not in stems)
    return tuple(stems)


def load_component_library(
    *,
    compression_roots: Sequence[Path] | None = None,
    woofer_stems: Sequence[str] | None = None,
    economics_path: Path | str = DEFAULT_ECONOMICS_PATH,
    mechanical_path: Path | str = DEFAULT_MECHANICAL_PATH,
) -> ComponentLibrary:
    """Both kinds in one library, sorted by ``(kind, component_id)`` for deterministic replay."""
    drivers = load_compression_library(
        roots=compression_roots,
        economics_path=economics_path,
        mechanical_path=mechanical_path,
    )
    woofers = load_woofer_library(
        stems=woofer_stems,
        economics_path=economics_path,
        mechanical_path=mechanical_path,
    )
    records = sorted(drivers.records + woofers.records, key=lambda r: (r.kind, r.component_id))
    return ComponentLibrary(
        records=tuple(records),
        rejected=drivers.rejected + woofers.rejected,
        economics_path=str(economics_path),
        mechanical_path=str(mechanical_path),
    )
