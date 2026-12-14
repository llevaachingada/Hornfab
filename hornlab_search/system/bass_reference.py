"""LF bass reference for the system package: a thin wrapper over ``tools/bassbox.py``.

There is **no second lumped model here**. ``tools/bassbox.py`` is loaded by path (the same
pattern as ``tests/test_bassbox.py::_load_tool``) and every number is produced by its
already-fixed functions: :class:`~bassbox.Box`, :func:`~bassbox.evaluate`,
:func:`~bassbox.max_spl`, :func:`~bassbox.port_effective_length` and
:func:`~bassbox.box_dimensions_mm`. The non-unit-voltage ``z_in`` bug is fixed there (SYS-01);
this module relies on the fixed behaviour.

What this later adds is the *feasible-enclosure search contract*:

* :func:`feasible_boxes` sweeps ``net_volume_l x tuning_hz x port throat area`` and derives the
  port **neck length** from :func:`bassbox.port_effective_length`. Fb is an outcome of
  (Vb, requested fb, area) and is recorded on the contract as
  ``derived_tuning_hz`` / ``derived_effective_port_length_m``. A candidate is rejected with the
  same geometric rules ``bassbox`` uses (neck shorter than 20 mm, neck longer than the cabinet's
  usable internal depth, or the cabinet too shallow behind the driver).
* :func:`box_point_to_bassbox` turns one :class:`contracts.BoxPoint` back into a
  :class:`bassbox.Box` â€” no hidden state.
* :func:`lf_report_row` returns one ``REPORT_AXES`` ``"lf_headroom"`` row using the box tool's
  own conventions (1 m, half space, 2.83 V datasheet reference; targets 112 dB @ 40 Hz and
  118 dB over 63-120 Hz) and its own limiting-factor names (``"xmax"``, ``"p_aes"``, ``"port"``).

Port type at this tier
----------------------
``round_flared`` and ``round_straight`` are treated as an **area-equivalent round port** with
``bassbox``'s default ``n_end`` (two radiating mouths for a free-standing box). The passive
``port_nfr`` field is carried on :class:`contracts.BoxPoint` but **ignored** at this tier; every
row carries ``nfr_ignored_at_lf_tier: True``.

Port end conditions, effective vs physical length
-------------------------------------------------
The implicit ``bassbox.N_END * 0.85 r_eq`` is named here as an explicit, versioned end-condition
model (:data:`PORT_END_MODEL_VERSION`): :data:`END_CONDITION_VARIANTS` gives
``both_flanged`` (2 x 0.85 r), ``one_flanged_one_unflanged`` (0.85 r + 0.61 r) and
``both_unflanged`` (2 x 0.61 r). ``both_flanged`` is the default **because it is today's
behaviour**: every existing control keeps its numbers and every point records the variant that
produced it, so a historical run cannot be re-read under a new assumption by accident.

The acoustic requirement and the build are separate quantities:

* ``L_eff = c^2 S / ((2 pi Fb)^2 V_net)`` - set by (V_net, Fb, reference area).
* ``L_physical = L_eff - deltaL`` with ``deltaL = sum(end coefficients) * r_eq``.
* A duct of varying cross-section is described by its inertance ``integral dx/A(x)``; at a
  reference area ``S_ref`` its equivalent length is ``S_ref integral dx/A(x)`` plus ``deltaL``.

The **displaced volume never uses** ``L_eff``: it comes from the outer geometry (throat area,
tube wall, flare/section profile) so port air and cabinet air are not counted twice. The
historical straight-neck-air convention (throat area x physical neck) stays the default
(:data:`PORT_DISPLACEMENT_MODEL_V1`); a wall/flare profile is opt-in
(:data:`PORT_DISPLACEMENT_MODEL_V2`), and the model used is always recorded.

Everything here is still an LF **screen**. Fb is reported with an explicit uncertainty band from
the end-condition variants at the *built* neck length; excursion margin and port velocity remain
separate screens and 40/63 Hz alone is never a safe-output claim. Geometric fit stays
``"partial"``: port exit, flare geometry, component clearance and construction are not modelled.

This is an LF **screening** module: it models no port turbulence/noise, no cone breakup and no
installed (baffle/horn/room) loading beyond the free-standing half-space box model.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Sequence

import numpy as np

from hornlab_search.meh.drivers import ConeDriver
from hornlab_search.system.contracts import BoxPoint, VentedBoxRanges

__all__ = [
    "bassbox",
    "feasible_boxes",
    "rectangular_boxes",
    "box_point_to_bassbox",
    "evaluate",
    "port_neck_length_mm",
    "lf_report_row",
    "LF_FREQS_HZ",
    "PORT_END_MODEL_VERSION",
    "END_CONDITION_VARIANTS",
    "DEFAULT_PORT_END_VARIANT",
    "FLANGED_END_COEFF",
    "UNFLANGED_END_COEFF",
    "PORT_DISPLACEMENT_MODEL_V1",
    "PORT_DISPLACEMENT_MODEL_V2",
    "PortSection",
    "end_condition_coefficient",
    "end_correction_m",
    "equivalent_bassbox_n_end",
    "port_effective_length_m",
    "port_physical_length_m",
    "section_inertance_inv_area_per_m",
    "port_section_physical_length_equivalent_m",
    "port_section_effective_length_m",
    "port_physical_displacement_l",
    "built_port_geometry",
    "control_box_sensitivity",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
BASSBOX_PATH = REPO_ROOT / "tools" / "bassbox.py"

#: Mirrors ``tools/bassbox.py``'s internal 241-point 20-200 Hz logarithmic grid. This is a
#: sampling grid, not a model; the acoustics still come from ``bassbox.evaluate``.
LF_FREQS_HZ = np.geomspace(20.0, 200.0, 241)

#: Deterministic screening grid sizes (endpoints included). Small enough for CPU-only sweeps.
_N_VOLUME = 7
_N_TUNING = 7
_N_AREA = 5

#: Same short-neck screen ``bassbox.design_vented`` applies; shorter necks are not buildable.
_MIN_PORT_NECK_MM = 20.0
#: Same rear clearance ``bassbox._assess`` applies: internal depth >= driver depth + 20 mm.
_REAR_CLEARANCE_MM = 20.0


def _load_bassbox() -> ModuleType:
    """Import ``tools/bassbox.py`` by path (``tools/`` is a scripts dir, not a package)."""
    name = "hornlab_system_bassbox"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, BASSBOX_PATH)
    if spec is None or spec.loader is None:  # pragma: no cover - impossible when the file exists
        raise ImportError(f"cannot load tools/bassbox.py at {BASSBOX_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bassbox = _load_bassbox()


# ------------------------------------------------------- port end conditions / lengths / geometry

#: Version of the port end-condition model. Replaces the single implicit ``N_END * 0.85`` in
#: :mod:`tools/bassbox.py` with two named per-mouth coefficients summed into ``deltaL``.
PORT_END_MODEL_VERSION = "port_end_conditions_v1"

#: Per-mouth end-correction coefficient ``deltaL = coeff * r_eq``.
FLANGED_END_COEFF = 0.85
UNFLANGED_END_COEFF = 0.61

#: Named end-condition variants: (inside mouth coefficient, outside mouth coefficient).
END_CONDITION_VARIANTS: dict[str, tuple[float, float]] = {
    "both_flanged": (FLANGED_END_COEFF, FLANGED_END_COEFF),
    "one_flanged_one_unflanged": (FLANGED_END_COEFF, UNFLANGED_END_COEFF),
    "both_unflanged": (UNFLANGED_END_COEFF, UNFLANGED_END_COEFF),
}

#: Historical default and therefore the default here: ``bassbox.N_END = 2`` mouths at
#: ``0.85 r_eq`` each. Keeping it the default means every existing control reproduces exactly.
DEFAULT_PORT_END_VARIANT = "both_flanged"

#: ``straight_neck_air_v1``: displaced volume = throat air area x physical neck length (today's
#: expression: no tube wall, no flare). ``port_outer_geometry_v2``: displaced volume from the
#: outer duct geometry (tube wall and declared sections). Neither model ever uses ``L_eff``.
PORT_DISPLACEMENT_MODEL_V1 = "straight_neck_air_v1"
PORT_DISPLACEMENT_MODEL_V2 = "port_outer_geometry_v2"


def _end_coefficients(variant: str | None) -> tuple[float, float]:
    """Validated ``(inside, outside)`` end-correction coefficients for ``variant``."""
    name = DEFAULT_PORT_END_VARIANT if variant is None else variant
    try:
        return END_CONDITION_VARIANTS[name]
    except (KeyError, TypeError):
        raise ValueError(
            f"unknown port end-condition variant {name!r}; expected one of "
            f"{sorted(END_CONDITION_VARIANTS)}") from None


def end_condition_coefficient(variant: str | None = None) -> float:
    """Sum of the per-mouth end-correction coefficients (``1.7`` for the historical default)."""
    inside, outside = _end_coefficients(variant)
    return inside + outside


def end_correction_m(r_eq_m: float, *, variant: str | None = None) -> float:
    """``deltaL = sum(coeff) * r_eq`` [m]: the acoustic end correction for one variant."""
    if not (math.isfinite(r_eq_m) and r_eq_m > 0.0):
        raise ValueError(f"port equivalent radius must be finite and > 0 m, got {r_eq_m!r}")
    return end_condition_coefficient(variant) * float(r_eq_m)


def equivalent_bassbox_n_end(variant: str | None = None) -> float:
    """``n_end`` that makes ``bassbox.Box.l_eff_m`` reproduce this variant exactly."""
    return end_condition_coefficient(variant) / FLANGED_END_COEFF


def port_effective_length_m(net_volume_l: float, tuning_hz: float,
                            reference_area_cm2: float) -> float:
    """``L_eff = c^2 S / ((2 pi Fb)^2 V_net)`` [m], the acoustic length requirement.

    The same law as :func:`bassbox.port_effective_length`; written out here because the split
    below (``L_physical = L_eff - deltaL``) needs the requirement and the build kept apart.
    """
    for name, value in (("net_volume_l", net_volume_l), ("tuning_hz", tuning_hz),
                        ("reference_area_cm2", reference_area_cm2)):
        if not (math.isfinite(float(value)) and float(value) > 0.0):
            raise ValueError(f"{name} must be finite and > 0, got {value!r}")
    c = float(bassbox.C_AIR)
    s_m2 = float(reference_area_cm2) * 1e-4
    v_m3 = float(net_volume_l) * 1e-3
    return c * c * s_m2 / ((2.0 * math.pi * float(tuning_hz)) ** 2 * v_m3)


def port_physical_length_m(l_eff_m: float, r_eq_m: float, *,
                           variant: str | None = None) -> float:
    """``L_physical = L_eff - deltaL`` [m]; <= 0 means no buildable neck at that area/variant."""
    if not (math.isfinite(l_eff_m) and l_eff_m > 0.0):
        raise ValueError(f"effective port length must be finite and > 0 m, got {l_eff_m!r}")
    return float(l_eff_m) - end_correction_m(r_eq_m, variant=variant)


@dataclass(frozen=True)
class PortSection:
    """One axial slice of a port duct: length [mm] and *air* cross-section [cm2].

    A straight neck is one section; a flare or a stepped duct is several, and the inertance is
    ``integral dx/A(x)`` over them. Cross-sections are the air path (the tube wall is a separate
    displacement input), so a declared profile is a partial-fit hypothesis, not CAD geometry.
    """

    length_mm: float
    area_cm2: float

    def __post_init__(self) -> None:
        for name in ("length_mm", "area_cm2"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value > 0.0):
                raise ValueError(f"port section {name} must be finite and > 0, got {value!r}")


def _as_sections(sections: Sequence[PortSection]) -> tuple[PortSection, ...]:
    seq = tuple(sections)
    if not seq:
        raise ValueError("at least one port section is required")
    for section in seq:
        if not isinstance(section, PortSection):
            raise TypeError(
                f"port sections must be PortSection, got {type(section).__name__}")
    return seq


def section_inertance_inv_area_per_m(sections: Sequence[PortSection]) -> float:
    """``integral dx/A(x)`` [1/m] over piecewise-constant sections.

    ``length_mm / area_cm2`` is ``10 /m`` exactly (1 mm / 1 cm2 = 1e-3 m / 1e-4 m2), so the
    piecewise-constant integral is exact, not a quadrature estimate.
    """
    return sum(10.0 * section.length_mm / section.area_cm2
               for section in _as_sections(sections))


def port_section_physical_length_equivalent_m(
        sections: Sequence[PortSection], *, reference_area_cm2: float) -> float:
    """The duct's inertance expressed as a length [m] at ``reference_area_cm2``.

    ``L_inertance = S_ref * integral dx/A(x)``. A uniform duct at the reference area returns its
    own geometric length; a duct that is wider anywhere returns less, and a narrower one more.
    """
    reference_area_cm2 = _positive_reference_area(reference_area_cm2)
    return (reference_area_cm2 * 1e-4
            * section_inertance_inv_area_per_m(sections))


def port_section_effective_length_m(
        sections: Sequence[PortSection], *, reference_area_cm2: float,
        variant: str | None = None) -> float:
    """``S_ref integral dx/A(x) + deltaL`` [m]: the ``L_eff`` a built duct actually provides."""
    reference_area_cm2 = _positive_reference_area(reference_area_cm2)
    r_eq_m = math.sqrt(reference_area_cm2 * 1e-4 / math.pi)
    return (port_section_physical_length_equivalent_m(
                sections, reference_area_cm2=reference_area_cm2)
            + end_correction_m(r_eq_m, variant=variant))


def _positive_reference_area(reference_area_cm2: float) -> float:
    if not (math.isfinite(reference_area_cm2) and reference_area_cm2 > 0.0):
        raise ValueError(
            f"reference_area_cm2 must be finite and > 0, got {reference_area_cm2!r}")
    return float(reference_area_cm2)


def port_physical_displacement_l(sections: Sequence[PortSection], *,
                                 tube_wall_mm: float = 0.0) -> float:
    """Displaced volume [L] from the **outer** duct geometry: air plus tube wall.

    Each slice contributes ``pi (r + t)^2 * dx``; ``1 m2 * 1 mm = 1 L``, so the arithmetic is
    literally ``pi r_outer^2 * length_mm``. ``L_eff`` is deliberately absent: the end correction
    is acoustic, not solid, and charging it as volume would count the same air twice.
    """
    if not (math.isfinite(tube_wall_mm) and tube_wall_mm >= 0.0):
        raise ValueError(f"tube_wall_mm must be finite and nonnegative, got {tube_wall_mm!r}")
    total_l = 0.0
    for section in _as_sections(sections):
        r_outer_m = math.sqrt(section.area_cm2 * 1e-4 / math.pi) + float(tube_wall_mm) * 1e-3
        total_l += math.pi * r_outer_m * r_outer_m * section.length_mm
    return total_l


def built_port_geometry(
    net_volume_l: float,
    tuning_hz: float,
    sections: Sequence[PortSection],
    *,
    reference_area_cm2: float,
    port_end_variant: str | None = None,
    tube_wall_mm: float = 0.0,
) -> dict[str, Any]:
    """Effective/physical split, inertance and displaced volume for one **built** port profile.

    ``l_eff_required_m`` is the acoustic requirement from (V_net, Fb, S_ref); ``deltaL`` is the
    named end-condition correction; ``l_physical_required_m`` is the equivalent length the duct
    must provide. The declared sections provide ``l_physical_equivalent_m`` and hence a tuning
    ``tuning_provided_hz`` (``tuning_shift_hz`` is its offset from the request).

    ``displaced_volume_l`` comes from the outer geometry only. Everything is PARTIAL: the section
    profile and tube wall are caller-declared, the flare end correction is not modelled beyond
    the section areas, and exit clearance/construction are unchecked.
    """
    variant = DEFAULT_PORT_END_VARIANT if port_end_variant is None else port_end_variant
    inside, outside = _end_coefficients(variant)
    reference_area_cm2 = _positive_reference_area(reference_area_cm2)
    segments = _as_sections(sections)
    r_ref_m = math.sqrt(reference_area_cm2 * 1e-4 / math.pi)
    l_eff_required = port_effective_length_m(net_volume_l, tuning_hz, reference_area_cm2)
    delta_l = end_correction_m(r_ref_m, variant=variant)
    l_phys_required = l_eff_required - delta_l
    l_phys_equivalent = port_section_physical_length_equivalent_m(
        segments, reference_area_cm2=reference_area_cm2)
    l_eff_provided = l_phys_equivalent + delta_l
    tuning_provided = float(bassbox.port_tuning_hz(
        float(net_volume_l) * 1e-3, reference_area_cm2 * 1e-4, l_eff_provided))
    model = (PORT_DISPLACEMENT_MODEL_V2 if float(tube_wall_mm) > 0.0
             else PORT_DISPLACEMENT_MODEL_V1)
    return {
        "port_end_model": PORT_END_MODEL_VERSION,
        "port_end_variant": variant,
        "port_end_coefficients": [float(inside), float(outside)],
        "port_end_correction_m": delta_l,
        "reference_area_cm2": reference_area_cm2,
        "net_volume_l": float(net_volume_l),
        "l_eff_required_m": l_eff_required,
        "l_physical_required_m": l_phys_required,
        "section_inertance_inv_area_per_m": section_inertance_inv_area_per_m(segments),
        "l_physical_equivalent_m": l_phys_equivalent,
        "l_eff_provided_m": l_eff_provided,
        "geometry_residual_m": l_phys_equivalent - l_phys_required,
        "tuning_provided_hz": tuning_provided,
        "tuning_shift_hz": tuning_provided - float(tuning_hz),
        "displaced_volume_l": port_physical_displacement_l(
            segments, tube_wall_mm=float(tube_wall_mm)),
        "displacement_model": model,
        "tube_wall_mm": float(tube_wall_mm),
        "physical_fit": "partial",
        "port_exit_fit": "unknown",
        "flare_geometry": "declared_sections_not_verified",
    }


def _point_variant(point: BoxPoint, variant: str | None) -> str:
    """Variant for a point: explicit argument, else the point's record, else the default."""
    if variant is not None:
        _end_coefficients(variant)
        return variant
    fits = getattr(point, "fits", None) or {}
    recorded = fits.get("port_end_variant")
    return DEFAULT_PORT_END_VARIANT if recorded is None else str(recorded)


def _variant_box_kwargs(variant: str) -> dict[str, float]:
    """``bassbox.Box`` kwargs for a variant: empty for the default (identical old call)."""
    if variant == DEFAULT_PORT_END_VARIANT:
        return {}
    return {"n_end": equivalent_bassbox_n_end(variant)}


def _port_model_record(
    *,
    variant: str,
    net_volume_l: float,
    port_area_cm2: float,
    l_eff_m: float,
    neck_mm: float,
    displacement_l: float,
    displacement_model: str,
    tuning_hz: float,
) -> dict[str, Any]:
    """The recorded port-model block shared by both box searches.

    Fb uncertainty is the spread of the *built* neck length across the named end-condition
    variants. It is reported, never thresholded, and it is not mixed into the excursion or port
    velocity screens (which stay at 40/63 Hz and are not a safe-output claim).
    """
    s_port_m2 = float(port_area_cm2) * 1e-4
    r_eq_m = math.sqrt(s_port_m2 / math.pi)
    coefficient = end_condition_coefficient(variant)
    by_variant = {
        name: float(bassbox.port_tuning_hz(
            float(net_volume_l) * 1e-3, s_port_m2,
            float(neck_mm) * 1e-3 + end_correction_m(r_eq_m, variant=name)))
        for name in END_CONDITION_VARIANTS
    }
    # The chosen variant's own Box value, so the record agrees with derived_tuning_hz exactly.
    by_variant[variant] = float(tuning_hz)
    return {
        "port_end_model": PORT_END_MODEL_VERSION,
        "port_end_variant": variant,
        "port_end_coefficient": coefficient,
        "port_end_correction_mm": coefficient * r_eq_m * 1e3,
        "port_effective_length_m": float(l_eff_m),
        "port_physical_length_mm": float(neck_mm),
        "port_physical_displacement_l": float(displacement_l),
        "port_displacement_model": displacement_model,
        "tuning_hz_by_end_variant": by_variant,
        "tuning_uncertainty_hz": max(by_variant.values()) - min(by_variant.values()),
        "tuning_uncertainty_basis": (
            "end-condition variant spread at the built neck length; not a build tolerance"),
        "safe_output_claim": False,
        "safe_output_basis": (
            "40/63 Hz screening only; excursion margin and port speed stay separate screens"),
    }


def control_box_sensitivity(
    net_volume_l: float,
    tuning_hz: float,
    throat_area_cm2: float,
    *,
    driver_displacement_l: float = 0.0,
    variants: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Per-variant port geometry for one control box (straight neck, no tube wall).

    ``gross_volume_l = net + driver displacement + port physical displacement``. Fb is fixed by
    construction, so the variants move the *build* (neck length, gross volume), never the target
    tuning. These are screening numbers from the module's own model, not CAD or a measurement.
    """
    names = tuple(END_CONDITION_VARIANTS) if variants is None else tuple(variants)
    r_eq_m = math.sqrt(_positive_reference_area(throat_area_cm2) * 1e-4 / math.pi)
    l_eff_m = port_effective_length_m(net_volume_l, tuning_hz, throat_area_cm2)
    rows: list[dict[str, Any]] = []
    for name in names:
        delta_l = end_correction_m(r_eq_m, variant=name)
        l_phys_m = l_eff_m - delta_l
        displaced = (float(throat_area_cm2) * l_phys_m * 1e3 * 1e-4
                     if l_phys_m > 0.0 else 0.0)
        rows.append({
            "variant": name,
            "net_volume_l": float(net_volume_l),
            "gross_volume_l": float(net_volume_l) + float(driver_displacement_l) + displaced,
            "port_effective_length_m": l_eff_m,
            "port_end_correction_mm": delta_l * 1e3,
            "port_physical_length_mm": l_phys_m * 1e3,
            "port_physical_displacement_l": displaced,
            "port_end_model": PORT_END_MODEL_VERSION,
            "physical_fit": "partial",
        })
    return rows


# --------------------------------------------------------------------------- port geometry

def _grid(lo: float, hi: float, n: int) -> np.ndarray:
    if not (math.isfinite(lo) and math.isfinite(hi)):
        raise ValueError(f"range must be finite, got [{lo!r}, {hi!r}]")
    if lo > hi:
        raise ValueError(f"range must be lo <= hi, got [{lo!r}, {hi!r}]")
    return np.linspace(float(lo), float(hi), n) if lo != hi else np.array([float(lo)])


def port_neck_length_mm(point: BoxPoint, *, n_end: float | None = None,
                        variant: str | None = None) -> float:
    """Physical port **neck** length [mm] implied by ``point``'s derived effective length.

    ``L_eff = neck + sum(end coefficients) * r_eq``. ``variant`` overrides the point's recorded
    ``fits["port_end_variant"]``; a point with no record uses the historical default, so an older
    run keeps its old meaning. ``n_end`` is the legacy bassbox-style override
    (``n_end * 0.85 * r_eq``) and wins when supplied. Raises ``ValueError`` when the contract
    point has no derived effective length.
    """
    if point.derived_effective_port_length_m is None:
        raise ValueError(
            f"box point has no derived_effective_port_length_m; cannot recover neck length")
    if not (math.isfinite(point.port_throat_area_cm2) and point.port_throat_area_cm2 > 0.0):
        raise ValueError("port throat area must be finite and > 0")
    s_port_m2 = point.port_throat_area_cm2 * 1e-4
    r_eq_m = math.sqrt(s_port_m2 / math.pi)
    if n_end is not None:
        correction_m = float(n_end) * FLANGED_END_COEFF * r_eq_m
    else:
        correction_m = end_correction_m(
            r_eq_m, variant=_point_variant(point, variant))
    return (float(point.derived_effective_port_length_m) - correction_m) * 1e3


def box_point_to_bassbox(
    point: BoxPoint,
    *,
    q_leak: float | None = None,
    q_port: float | None = None,
    n_end: float | None = None,
    port_end_variant: str | None = None,
) -> Any:
    """Rebuild the exact :class:`bassbox.Box` a contract :class:`BoxPoint` describes.

    The optional ``q_leak``/``q_port``/``n_end`` overrides exist for the lossless textbook
    alignment test; production callers leave them at ``bassbox``'s defaults so a round-trip
    reproduces the box that produced the point. A point recorded under a non-default
    end-condition variant supplies the equivalent bassbox ``n_end`` so its acoustics match.
    """
    kwargs: dict[str, float] = {}
    if q_leak is not None:
        kwargs["q_leak"] = float(q_leak)
    if q_port is not None:
        kwargs["q_port"] = float(q_port)
    if n_end is not None:
        kwargs["n_end"] = float(n_end)
    else:
        name = _point_variant(point, port_end_variant)
        if name != DEFAULT_PORT_END_VARIANT:
            kwargs["n_end"] = equivalent_bassbox_n_end(name)

    vb_l = float(point.net_volume_l)
    if point.kind == "sealed":
        return bassbox.Box("sealed", vb_l, **kwargs)

    fb = point.derived_tuning_hz
    if fb is None:
        fb = point.requested_tuning_hz
    neck_mm = port_neck_length_mm(point, n_end=n_end, variant=port_end_variant)
    if not (math.isfinite(neck_mm) and neck_mm > 0.0):
        raise ValueError(
            f"derived port neck length must be > 0 mm, got {neck_mm!r}; "
            "check derived_effective_port_length_m / area")
    return bassbox.Box(
        "vented",
        vb_l,
        float(fb),
        float(point.port_throat_area_cm2),
        float(neck_mm),
        **kwargs,
    )


# --------------------------------------------------------------------------- feasibility

def _fits(cone: ConeDriver, box: Any) -> dict[str, Any]:
    """Feasibility/headroom flags for one buildable box (all numbers from ``bassbox``)."""
    # AES voltage ceiling = the p_aes_W / Re limit bassbox.max_spl uses.
    e_p = math.sqrt(cone.p_aes_w * cone.re_ohm)
    st40 = bassbox.evaluate([40.0], cone, box, volts=e_p)
    st63 = bassbox.evaluate([63.0], cone, box, volts=e_p)
    x40 = float(st40.x_peak_mm[0])
    if x40 > 0.0:
        excursion_margin_db = 20.0 * math.log10(cone.xmax_mm / x40)
    else:  # pragma: no cover - only a zero-drive box would hit this
        excursion_margin_db = float("inf")
    v40 = float(st40.port_v_peak_mps[0])
    v63 = float(st63.port_v_peak_mps[0])
    limit = float(bassbox.PORT_AIR_MPS_MAX)
    return {
        "excursion_margin_db": float(excursion_margin_db),
        "port_velocity_mps_40hz": v40,
        "port_velocity_mps_63hz": v63,
        "port_velocity_limit_mps": limit,
        "port_velocity_fits": bool(v40 <= limit and v63 <= limit),
        "neck_fits": True,
        "driver_rear_depth_fits": True,
        "nfr_ignored_at_lf_tier": True,
    }


def feasible_boxes(cone: ConeDriver, ranges: VentedBoxRanges, *,
                   port_end_variant: str = DEFAULT_PORT_END_VARIANT) -> list[BoxPoint]:
    """Deterministic feasible-vented-box grid for one driver.

    Sweeps ``net_volume_l_range x tuning_hz_range x port_throat_area_cm2_range``, derives the port
    neck from :func:`bassbox.port_effective_length` and rejects candidates with
    :func:`bassbox.box_dimensions_mm` exactly as the box tool does. A non-positive Vb is
    infeasible *before any score* (SYS-10) and simply produces no point.

    ``port_end_variant`` selects the named end-condition model
    (:data:`END_CONDITION_VARIANTS`); the default is the historical behaviour. The variant, the
    effective/physical split and the displaced-volume model are recorded on every point.

    Returns contract :class:`BoxPoint` objects with the derived length/tuning recorded and a
    ``fits`` mapping (excursion headroom, port velocity at 40/63 Hz, neck and rear-depth flags).
    Sealed ranges are refused: a sealed box has no port to derive.
    """
    if ranges.kind != "vented":
        raise ValueError(
            "feasible_boxes: only vented ranges; a sealed search has no port to derive "
            "(construct bassbox.Box('sealed', vb) directly)")
    if ranges.port_type == "slot":
        raise ValueError(
            "feasible_boxes: slot-port geometry is not modelled at the LF tier; use "
            "'round_flared' or 'round_straight' (both are treated as an area-equivalent "
            "round port)")
    ranges.validate()
    coefficient = end_condition_coefficient(port_end_variant)
    box_kwargs = _variant_box_kwargs(port_end_variant)
    if cone.depth_mm is None:  # C8 requires depth_mm, so this only defends a hand-built object
        raise ValueError("cone.depth_mm is required to check rear clearance")
    driver_depth_mm = float(cone.depth_mm)

    volumes = _grid(*ranges.net_volume_l_range, _N_VOLUME)
    tunings = _grid(*ranges.tuning_hz_range, _N_TUNING)
    areas = _grid(*ranges.port_throat_area_cm2_range, _N_AREA)

    points: list[BoxPoint] = []
    for vb in volumes:
        if not (math.isfinite(float(vb)) and float(vb) > 0.0):
            continue  # SYS-10: Vb = 0/NaN is infeasible before any score
        for fb in tunings:
            if not (math.isfinite(float(fb)) and float(fb) > 0.0):
                continue
            for area in areas:
                if not (math.isfinite(float(area)) and float(area) > 0.0):
                    continue
                s_port_m2 = float(area) * 1e-4
                l_eff_m = bassbox.port_effective_length(float(vb) * 1e-3, float(fb), s_port_m2)
                r_eq_m = math.sqrt(s_port_m2 / math.pi)
                neck_mm = (l_eff_m - coefficient * r_eq_m) * 1e3
                if neck_mm < _MIN_PORT_NECK_MM:
                    continue
                box = bassbox.Box("vented", float(vb), float(fb), float(area), float(neck_mm),
                                  **box_kwargs)
                cabinet = bassbox.box_dimensions_mm(cone, box, wall_mm=ranges.wall_mm)
                if neck_mm > cabinet.max_port_length_mm:
                    continue
                if cabinet.d_int_mm < driver_depth_mm + _REAR_CLEARANCE_MM:
                    continue

                fits = _fits(cone, box)
                port_l = s_port_m2 * neck_mm
                fits.update(_port_model_record(
                    variant=port_end_variant, net_volume_l=float(vb),
                    port_area_cm2=float(area), l_eff_m=float(l_eff_m),
                    neck_mm=float(neck_mm), displacement_l=float(port_l),
                    displacement_model=PORT_DISPLACEMENT_MODEL_V1,
                    tuning_hz=float(box.tuning_hz)))
                points.append(BoxPoint(
                    kind="vented",
                    external_width_mm=float(cabinet.ext_mm[0]),
                    external_height_mm=float(cabinet.ext_mm[1]),
                    external_depth_mm=float(cabinet.ext_mm[2]),
                    net_volume_l=float(vb),
                    wall_mm=float(ranges.wall_mm),
                    port_type=str(ranges.port_type),
                    port_throat_area_cm2=float(area),
                    # Carried for the contract but ignored at this tier (see module docstring).
                    port_nfr=float(ranges.port_nfr_range[0]),
                    requested_tuning_hz=float(fb),
                    derived_effective_port_length_m=float(l_eff_m),
                    derived_tuning_hz=float(box.tuning_hz),
                    fits=fits,
                ))
    return points


def rectangular_boxes(
    cone: ConeDriver,
    ranges: VentedBoxRanges,
    *,
    limit_boxes: int = 64,
    quick: bool = False,
    displacement_l: float | None = None,
    ledger: dict[str, Any] | None = None,
    port_end_variant: str = DEFAULT_PORT_END_VARIANT,
    port_tube_wall_mm: float = 0.0,
) -> list[BoxPoint]:
    """Sample bounded rectangular vented boxes before applying depth and neck checks.

    The LF model and effective-to-physical neck conversion are the existing bassbox
    model. ``displacement_l``, when supplied, is the *total non-port* internal
    displacement (driver, bracing and other contents); the straight neck volume is
    added once. Otherwise bassbox's estimated driver displacement is used and other
    displacement is unknown. End corrections are acoustic, not physical volume.

    ``port_end_variant`` names the end-condition model (:data:`END_CONDITION_VARIANTS`);
    the default ``both_flanged`` is the historical ``2 x 0.85 r_eq`` behaviour, so an
    existing control keeps its numbers. ``port_tube_wall_mm`` > 0 switches the displaced
    volume from the throat-air convention to the outer duct geometry (air + tube wall);
    the model used is recorded. The displaced volume is always built from the physical
    neck, never from ``L_eff``.

    These dimensions are only partial-fit hypotheses: a port exit, flares, clearance
    between components, service access, construction and actual displacement require
    independent checks. Flared ports are treated as an area-equivalent straight neck,
    not as a modeled flare. Missing actual frame/depth is refused.

    Candidates are selected round-robin across the LF grid, spreading each sampled
    group across rectangle aspect ratios; the limit is a display/computation budget,
    not a Pareto selection or a claim that the omitted candidates are inferior.
    Quick mode samples a 4×4×4 LF grid and 2×2 rectangle grid; the default
    deep mode uses 7×7×5 and 3×3. Prefixes are stable within each mode.
    ``ledger``, if provided, is populated with grid counts, truncation, the port
    end-condition model/variant and refusal counts.
    """
    if isinstance(limit_boxes, bool) or not isinstance(limit_boxes, int) or limit_boxes < 1:
        raise ValueError("limit_boxes must be a positive integer")
    if not isinstance(quick, bool):
        raise ValueError("quick must be a bool")
    ranges.validate()
    if ranges.kind != "vented":
        raise ValueError("rectangular_boxes supports vented boxes only")
    if ranges.port_type == "slot":
        raise ValueError("slot port geometry is not modeled")
    if cone.frame_od_mm is None or cone.depth_mm is None:
        raise ValueError("actual frame_od_mm and depth_mm are required")
    frame, depth, wall = float(cone.frame_od_mm), float(cone.depth_mm), float(ranges.wall_mm)
    if not all(math.isfinite(v) and v > 0 for v in (frame, depth, wall)):
        raise ValueError("frame, depth and wall must be finite and positive")
    if displacement_l is not None and (not math.isfinite(displacement_l) or displacement_l < 0):
        raise ValueError("displacement_l must be finite and nonnegative")
    end_coefficient = end_condition_coefficient(port_end_variant)
    box_kwargs = _variant_box_kwargs(port_end_variant)
    if not (math.isfinite(port_tube_wall_mm) and port_tube_wall_mm >= 0.0):
        raise ValueError("port_tube_wall_mm must be finite and nonnegative")
    displacement_model = (PORT_DISPLACEMENT_MODEL_V1 if port_tube_wall_mm == 0.0
                          else PORT_DISPLACEMENT_MODEL_V2)

    # Internal footprint leaves the same 10 mm clearance on each side as bassbox.
    w0 = max(ranges.external_width_mm_range[0] - 2 * wall, frame + 20.0)
    w1 = ranges.external_width_mm_range[1] - 2 * wall
    h0 = max(ranges.external_height_mm_range[0] - 2 * wall, frame + 20.0)
    h1 = ranges.external_height_mm_range[1] - 2 * wall
    d0 = max(ranges.external_depth_mm_range[0] - 2 * wall, depth + _REAR_CLEARANCE_MM)
    d1 = ranges.external_depth_mm_range[1] - 2 * wall
    if ledger is not None:
        ledger.clear()
        ledger.update(lf_grid_points=0, rectangle_grid_points=0, feasible_rectangles=0,
                      selected=0, truncated=False, refusal_counts={},
                      port_end_model=PORT_END_MODEL_VERSION,
                      port_end_variant=port_end_variant,
                      port_end_coefficient=end_coefficient,
                      port_displacement_model=displacement_model)
    counts: dict[str, int] = {}
    def refuse(reason: str) -> None:
        counts[reason] = counts.get(reason, 0) + 1
    if w0 > w1 or h0 > h1 or d0 > d1 or min(w0, h0, d0) <= 0:
        if ledger is not None:
            ledger["refusal_counts"] = {"dimension_bounds_or_driver": 1}
        return []
    n_volume, n_tuning, n_area = (4, 4, 4) if quick else (7, 7, 5)
    n_aspect = 2 if quick else 3
    groups: list[list[tuple[Any, ...]]] = []
    lf_count = rectangle_count = 0
    for vb in _grid(*ranges.net_volume_l_range, n_volume):
        for fb in _grid(*ranges.tuning_hz_range, n_tuning):
            for area in _grid(*ranges.port_throat_area_cm2_range, n_area):
                lf_count += 1
                if min(vb, fb, area) <= 0:
                    refuse("nonpositive_lf_parameter")
                    continue
                port_area = float(area) * 1e-4
                leff = float(bassbox.port_effective_length(float(vb) * 1e-3, float(fb), port_area))
                neck = (leff - end_coefficient * math.sqrt(port_area / math.pi)) * 1000
                if not math.isfinite(neck) or neck < _MIN_PORT_NECK_MM:
                    refuse("short_port_neck")
                    continue
                min_d = max(d0, neck + 60.0)
                if min_d > d1:
                    refuse("rear_or_neck_depth")
                    continue
                driver_l = (0.25 * cone.sd_m2 * depth if displacement_l is None
                            else float(displacement_l))
                # Displaced volume from the physical neck only. The default keeps the
                # historical straight-neck-air expression exactly; a declared tube wall
                # switches to the outer-geometry model. L_eff is never used here.
                port_l = (port_area * neck if port_tube_wall_mm == 0.0
                          else port_physical_displacement_l(
                              (PortSection(float(neck), float(area)),),
                              tube_wall_mm=float(port_tube_wall_mm)))
                gross = float(vb) + driver_l + port_l
                box = bassbox.Box("vented", float(vb), float(fb), float(area), neck,
                                  **box_kwargs)
                rows: list[tuple[Any, ...]] = []
                for w in _grid(float(w0), float(w1), n_aspect):
                    # Restrict the H interval analytically so a feasible interior is not
                    # missed merely because a square footprint had failed first.
                    low = max(h0, gross * 1e6 / (float(w) * d1))
                    high = min(h1, gross * 1e6 / (float(w) * min_d))
                    if low > high:
                        refuse("volume_depth_intersection")
                        continue
                    for h in _grid(float(low), float(high), n_aspect):
                        rectangle_count += 1
                        d = gross * 1e6 / (float(w) * float(h))
                        # Reject floating-point boundary spill, rather than emitting an
                        # out-of-bounds dimension or altering the volume by clamping.
                        if not (ranges.external_width_mm_range[0] <= float(w) + 2 * wall <= ranges.external_width_mm_range[1]
                                and ranges.external_height_mm_range[0] <= float(h) + 2 * wall <= ranges.external_height_mm_range[1]
                                and ranges.external_depth_mm_range[0] <= d + 2 * wall <= ranges.external_depth_mm_range[1]
                                and d >= min_d):
                            refuse("floating_boundary")
                            continue
                        rows.append((float(w), float(h), d, float(vb), float(fb),
                                     float(area), leff, float(neck), box, driver_l, port_l))
                if rows:
                    # Center, both extremes, then evenly distributed interior aspects.
                    rows.sort(key=lambda r: (r[0] / r[1], r[0], r[1]))
                    ordered = []
                    indices = list(range(len(rows)))
                    while indices:
                        if not ordered:
                            index = indices.pop(len(indices) // 2)
                        elif len(ordered) % 2:
                            index = indices.pop(0)
                        else:
                            index = indices.pop()
                        ordered.append(rows[index])
                    groups.append(ordered)
    # Breadth-first bisection is independent of the requested budget, so every
    # smaller result is an exact prefix of every larger result.
    group_indices: list[int] = []
    pending = [(0, len(groups) - 1)] if groups else []
    while pending:
        lo, hi = pending.pop(0)
        mid = (lo + hi) // 2
        group_indices.append(mid)
        if lo <= mid - 1:
            pending.append((lo, mid - 1))
        if mid + 1 <= hi:
            pending.append((mid + 1, hi))
    chosen: list[tuple[Any, ...]] = []
    level = 0
    while len(chosen) < limit_boxes:
        before = len(chosen)
        for position, i in enumerate(group_indices):
            if level < len(groups[i]):
                aspect_index = (position + level) % len(groups[i])
                chosen.append(groups[i][aspect_index])
                if len(chosen) == limit_boxes:
                    break
        if len(chosen) == before:
            break
        level += 1
    points = []
    for w, h, d, vb, fb, area, leff, neck_mm, box, driver_l, port_l in chosen:
        fits = _fits(cone, box)
        fits.update({"displacement_basis": "bassbox_driver_proxy_other_unknown" if displacement_l is None
                     else "caller_non_port_total", "non_port_displacement_l": driver_l,
                     "port_neck_displacement_l": port_l, "gross_volume_l": vb + driver_l + port_l,
                     "port_exit_fit": "unknown", "flare_geometry": "not_modeled",
                     "component_clearance": "unknown", "physical_fit": "partial"})
        fits.update(_port_model_record(
            variant=port_end_variant, net_volume_l=vb, port_area_cm2=area,
            l_eff_m=leff, neck_mm=neck_mm,
            displacement_l=port_l, displacement_model=displacement_model,
            tuning_hz=float(box.tuning_hz)))
        points.append(BoxPoint(kind="vented", external_width_mm=w + 2 * wall,
            external_height_mm=h + 2 * wall, external_depth_mm=d + 2 * wall,
            net_volume_l=vb, wall_mm=wall, port_type=str(ranges.port_type),
            port_throat_area_cm2=area, port_nfr=float(ranges.port_nfr_range[0]),
            requested_tuning_hz=fb, derived_effective_port_length_m=leff,
            derived_tuning_hz=float(box.tuning_hz), fits=fits))
    if ledger is not None:
        ledger.update(lf_grid_points=lf_count, rectangle_grid_points=rectangle_count,
                      feasible_rectangles=sum(map(len, groups)), selected=len(points),
                      truncated=sum(map(len, groups)) > len(points), refusal_counts=counts,
                      port_end_model=PORT_END_MODEL_VERSION,
                      port_end_variant=port_end_variant,
                      port_end_coefficient=end_coefficient,
                      port_displacement_model=displacement_model)
    return points


# --------------------------------------------------------------------------- evaluation / report

def evaluate(
    f: Any,
    cone: ConeDriver,
    point: BoxPoint,
    volts: float = 1.0,
    *,
    q_leak: float | None = None,
    q_port: float | None = None,
    n_end: float | None = None,
) -> Any:
    """``bassbox.evaluate`` for a contract :class:`BoxPoint` (identical Box, identical result)."""
    box = box_point_to_bassbox(point, q_leak=q_leak, q_port=q_port, n_end=n_end)
    return bassbox.evaluate(f, cone, box, volts=volts)


def _spl_at_db(spl: np.ndarray, f0: float) -> float:
    return float(bassbox._spl_at(LF_FREQS_HZ, spl, f0))


def lf_report_row(point: BoxPoint, cone: ConeDriver) -> dict[str, Any]:
    """One ``REPORT_AXES`` ``"lf_headroom"`` row for a feasible box.

    Conventions are the box tool's own: 1 m, half space, ``bassbox``'s 2.83 V datasheet
    reference, its 112 dB @ 40 Hz / 118 dB over 63-120 Hz targets, and its limiting-factor names
    (``"xmax"``, ``"p_aes"``, ``"port"``). ``f3_hz`` is the box tool's own -3 dB estimate.
    """
    box = box_point_to_bassbox(point)
    f = LF_FREQS_HZ
    state = bassbox.evaluate(f, cone, box, volts=1.0)
    lim = bassbox.max_spl(f, cone, box)
    spl_max = lim["spl_max_db"]
    band = bassbox.BAND_HZ
    band_mask = (f >= band[0]) & (f <= band[1])

    margin_40 = _spl_at_db(spl_max, 40.0) - float(bassbox.TARGET_40_DB)
    margin_band = (float(np.min(spl_max[band_mask])) - float(bassbox.TARGET_BAND_DB))
    limiting_40 = str(lim["limiting"][int(np.argmin(np.abs(f - 40.0)))])
    limiting_band = str(lim["limiting"][band_mask][int(np.argmin(spl_max[band_mask]))])
    f3_hz = float(bassbox._f3_hz(f, state.spl_db))

    e_p = math.sqrt(cone.p_aes_w * cone.re_ohm)
    st40 = bassbox.evaluate([40.0], cone, box, volts=e_p)
    st63 = bassbox.evaluate([63.0], cone, box, volts=e_p)

    return {
        "axis": "lf_headroom",
        "driver": cone.name,
        "kind": point.kind,
        "fidelity": "SCREEN_MAGNITUDE",
        "net_volume_l": float(point.net_volume_l),
        "tuning_hz": float(point.derived_tuning_hz
                           if point.derived_tuning_hz is not None
                           else point.requested_tuning_hz),
        "port_throat_area_cm2": float(point.port_throat_area_cm2),
        "f3_hz": f3_hz,
        "spl_max_40hz_db": _spl_at_db(spl_max, 40.0),
        "spl_max_63_120hz_min_db": float(np.min(spl_max[band_mask])),
        "margin_40hz_db": float(margin_40),
        "margin_63_120hz_db": float(margin_band),
        "limiting_40hz": limiting_40,
        "limiting_63_120hz": limiting_band,
        "port_velocity_mps_40hz": float(st40.port_v_peak_mps[0]),
        "port_velocity_mps_63hz": float(st63.port_v_peak_mps[0]),
        "spl_reference": "1 m half space (tools/bassbox.py convention)",
        "nfr_ignored_at_lf_tier": True,
    }


# --------------------------------------------------------------------------- control table

_CONTROL_BOXES = ((60.0, 40.0, 100.0), (115.0, 32.0, 60.0))


if __name__ == "__main__":  # pragma: no cover - manual sensitivity table, no model change
    header = (f"{'box':>16} {'variant':>26} {'net L':>7} {'gross L':>8} "
              f"{'L_eff m':>8} {'deltaL mm':>10} {'L_phys mm':>10} {'port L':>7}")
    print(header)
    print("-" * len(header))
    for net_l, fb_hz, area_cm2 in _CONTROL_BOXES:
        for row in control_box_sensitivity(net_l, fb_hz, area_cm2):
            print(f"{net_l:>5.0f} L /{fb_hz:>4.0f} Hz/{area_cm2:>5.0f}"
                  f" {row['variant']:>26} {row['net_volume_l']:>7.1f} "
                  f"{row['gross_volume_l']:>8.3f} {row['port_effective_length_m']:>8.4f} "
                  f"{row['port_end_correction_mm']:>10.2f} "
                  f"{row['port_physical_length_mm']:>10.2f} "
                  f"{row['port_physical_displacement_l']:>7.3f}")
    print()
    print("gross = net + driver displacement (0 here) + port physical displacement;")
    print("L_eff is fixed by (net, Fb, area); only the build moves between variants.")
