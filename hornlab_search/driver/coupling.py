"""Tier B driver-coupled comparison (WP3, 2026-11-27; report-only, CPU).

This wrapper sits **above** :func:`driver.compression.drive` and never changes a magnitude. It
adds the complex/phasor view (current, throat volume velocity, per-angle pressure, electrical and
acoustic power), the equal-target requirement (voltage/current/excursion/EQ to reach a declared
SPL at a declared angle/distance) and complex Linkwitz-Riley filters.

Binding conventions (plan section 4):

* the drive model is engineering time ``exp(+j w t)`` with **rms** quantities;
* the stored BEM pressure is ``exp(-i w t)`` per unit normal acceleration, converted once by
  :func:`compare.hornfab_side.accel_to_canonical`; it is never conjugated a second time and no
  extra ``sqrt(2)`` is applied to a per-unit-amplitude transfer;
* a target SPL is a **scenario**, not a safe limit. Peak is ``rms * 10**(crest_db/20)``. Without
  calibrated ``xmax``/power/front-rear-chamber/two-port data the affected keys stay explicit in
  :attr:`CoupledResult.unresolved`; nothing is substituted with zero.

Refusals: coaxial/multiport driver specs raise :class:`UnsupportedArchitecture` (via
``as_compression_driver``); an interface diameter mismatch beyond the catalog tolerance raises
:class:`InterfaceMismatch`. An area-equivalent interface match is accepted but always carries
``shape_verified=False``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..compare.hornfab_side import accel_to_canonical
from ..constants import REF_P
from ..meh.dsp import lr
from .catalog import (
    MATCH_TOLERANCE_MM,
    DriverSpec,
    InterfaceMatch,
    InterfaceSpec,
    as_compression_driver,
    interface_matches_response,
)
from .compression import CompressionDriver, drive

__all__ = [
    "CouplingAssumptions",
    "CoupledResult",
    "InterfaceMismatch",
    "couple",
    "same_acoustic_target",
    "filtered_transfer",
    "headroom_scenarios",
    "match_interface",
    "LR_ORDERS",
]

#: Supported Linkwitz-Riley alignments and their orders.
LR_ORDERS = {"LR2": 2, "LR4": 4, "LR8": 8}


class InterfaceMismatch(ValueError):
    """Raised when the driver exit and the source interface differ beyond the catalog tolerance."""


@dataclass(frozen=True)
class CouplingAssumptions:
    """Model assumptions attached to a coupled result (never acoustic performance claims)."""

    cap_area_used_as_port_area: bool
    adapter_geometry: str | None
    phase_plug_model: str
    piston_model: bool
    modal_source: bool
    nonlinear_model: bool
    thermal_model: bool
    interface_match: str


@dataclass(frozen=True)
class CoupledResult:
    """One driver coupled to one stored horn response at one voltage."""

    driver_id: str
    response_id: str
    interface_match: str
    same_voltage: dict
    same_target: dict
    filters: dict
    assumptions: CouplingAssumptions
    unresolved: tuple[str, ...]


# ----------------------------------------------------------------------------------------------
# Interface matching (never the nominal inch class)
# ----------------------------------------------------------------------------------------------
def _response_diameter_mm(source) -> tuple[float | None, str, bool]:
    """Return ``(diameter_mm, method, shape_verified)`` for a SourcePortSpec/response-like object."""
    if source is None:
        return (None, "unresolved", False)
    diameter = getattr(source, "diameter_mm", None)
    if diameter is not None:
        try:
            d = float(diameter)
        except (TypeError, ValueError):
            d = float("nan")
        if math.isfinite(d) and d > 0.0:
            return (d, "declared_diameter", bool(getattr(source, "shape_verified", False)))
    area = getattr(source, "driven_area_m2", None)
    if area is None:
        area = getattr(source, "area_m2", None)
    if area is not None:
        try:
            a = float(area)
        except (TypeError, ValueError):
            a = float("nan")
        if math.isfinite(a) and a > 0.0:
            # An area-equivalent diameter is never a shape-verified interface.
            return (2.0 * math.sqrt(a / math.pi) * 1e3, "area_equivalent", False)
    return (None, "unresolved", False)


def match_interface(interface: InterfaceSpec, source) -> InterfaceMatch:
    """Compare ``interface.actual_exit_diameter_mm`` to a response/source-port interface."""
    if not isinstance(interface, InterfaceSpec):
        raise TypeError(f"interface must be an InterfaceSpec, got {type(interface).__name__}")
    driver_d = interface.actual_exit_diameter_mm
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
    response_d, method, verified = _response_diameter_mm(source)
    if response_d is None:
        return InterfaceMatch(
            matched=False,
            method="unresolved",
            driver_actual_exit_diameter_mm=float(driver_d),
            response_diameter_mm=None,
            delta_mm=None,
            tolerance_mm=MATCH_TOLERANCE_MM,
            shape_verified=False,
            reason="source interface has no declared diameter or usable driven area",
        )
    delta = abs(float(driver_d) - response_d)
    matched = delta <= MATCH_TOLERANCE_MM
    return InterfaceMatch(
        matched=matched,
        method=method,
        driver_actual_exit_diameter_mm=float(driver_d),
        response_diameter_mm=float(response_d),
        delta_mm=float(delta),
        tolerance_mm=MATCH_TOLERANCE_MM,
        shape_verified=verified,
        reason=(
            f"actual exit {driver_d:.3f} mm vs source {response_d:.3f} mm ({method}); "
            f"delta {delta:.3f} mm {'<=' if matched else '>'} {MATCH_TOLERANCE_MM:.3f} mm"
        ),
    )


def _resolve_match(
    spec: DriverSpec | None, interface: InterfaceSpec, source
) -> InterfaceMatch:
    if spec is not None and interface == spec.interface:
        return interface_matches_response(spec, source)
    return match_interface(interface, source)


# ----------------------------------------------------------------------------------------------
# Same-voltage pressure at angles
# ----------------------------------------------------------------------------------------------
def _pressure_by_angle(resp, f, vt, r, ref_distance_m):
    """Complex (or magnitude-only) pressure at every stored H angle for this throat velocity."""
    angles = np.asarray(resp.h_angles_deg, dtype=float)
    scale = r / float(ref_distance_m)
    if resp.p_h is not None:
        h_v = accel_to_canonical(np.asarray(resp.p_h, dtype=complex), f)      # Pa per 1 m/s
        p_complex = h_v * np.asarray(vt, dtype=complex)[:, None] * scale
        return angles, p_complex, np.abs(p_complex)
    # Magnitude-only: the stored dB is per unit normal acceleration; multiply by |j w v| = w |v|.
    w = 2.0 * np.pi * np.asarray(f, dtype=float)
    p_abs = (
        REF_P
        * 10.0 ** (np.asarray(resp.spl_h_db, dtype=float) / 20.0)
        * (w * np.abs(np.asarray(vt, dtype=complex)))[:, None]
        * scale
    )
    return angles, None, p_abs


def _spl_db(p_abs):
    with np.errstate(divide="ignore", invalid="ignore"):
        return 20.0 * np.log10(np.asarray(p_abs, dtype=float) / REF_P)


# ----------------------------------------------------------------------------------------------
# Equal-target scenario
# ----------------------------------------------------------------------------------------------
def _target_from_same_voltage(
    sv: dict,
    target_spl_db: float,
    angle_deg: float,
    distance_m: float,
    crest_factor_db: float,
) -> dict:
    f = np.asarray(sv["freqs_hz"], dtype=float)
    angles = np.asarray(sv["pressure_angles_deg"], dtype=float)
    idx = int(np.argmin(np.abs(angles - float(angle_deg))))
    spl_at_angle = np.asarray(sv["spl_by_angle_db"], dtype=float)[:, idx]
    ref = float(sv["ref_distance_m"])
    with np.errstate(divide="ignore", invalid="ignore"):
        # 1/r: a farther declared distance needs this much more source level at the reference.
        gain_db = float(target_spl_db) - spl_at_angle + 20.0 * math.log10(float(distance_m) / ref)
    gain_amp = 10.0 ** (gain_db / 20.0)
    crest = 10.0 ** (float(crest_factor_db) / 20.0)
    req_v = float(sv["volts_rms"]) * gain_amp
    req_i = np.abs(np.asarray(sv["current_a_rms_complex"])) * gain_amp
    req_x = np.asarray(sv["excursion_mm_peak"], dtype=float) * gain_amp
    req_q = np.abs(np.asarray(sv["volume_velocity_m3s_complex"])) * gain_amp
    req_p = np.asarray(sv["acoustic_power_w"], dtype=float) * gain_amp ** 2
    return {
        "target_spl_db": float(target_spl_db),
        "requested_angle_deg": float(angle_deg),
        "angle_deg": float(angles[idx]),
        "distance_m": float(distance_m),
        "ref_distance_m": ref,
        "freqs_hz": f,
        "gain_db": gain_db,
        "eq_boost_db": gain_db,
        "required_voltage_v_rms": req_v,
        "required_current_a_rms": req_i,
        "required_excursion_mm_peak": req_x,
        "required_volume_velocity_m3s": req_q,
        "required_acoustic_power_w": req_p,
        "crest_factor_db": float(crest_factor_db),
        "peak_voltage_v": req_v * crest,
        "peak_current_a": req_i * crest,
        "peak_excursion_mm": req_x * crest,
    }


def same_acoustic_target(
    result: CoupledResult,
    target_spl_db: float,
    angle_deg: float = 0.0,
    distance_m: float = 1.0,
    *,
    crest_factor_db: float = 12.0,
) -> dict:
    """Required drive to reach ``target_spl_db`` at ``angle_deg``/``distance_m`` (a scenario)."""
    return _target_from_same_voltage(
        result.same_voltage, target_spl_db, angle_deg, distance_m, crest_factor_db
    )


def headroom_scenarios(
    result: CoupledResult,
    targets_db: tuple[float, ...] = (95, 105, 110),
    *,
    angle_deg: float = 0.0,
    distance_m: float = 1.0,
    crest_factor_db: float = 12.0,
) -> dict:
    """Equal-target scenarios for several SPL targets; never a safe-SPL claim."""
    scenarios = {
        (str(int(t)) if float(t).is_integer() else str(t)): same_acoustic_target(
            result, t, angle_deg, distance_m, crest_factor_db=crest_factor_db
        )
        for t in targets_db
    }
    missing_limits = [k for k in ("xmax_mm", "power_aes_w") if k in result.unresolved]
    return {
        "scenarios": scenarios,
        "targets_db": [float(t) for t in targets_db],
        "angle_deg": float(angle_deg),
        "distance_m": float(distance_m),
        "crest_factor_db": float(crest_factor_db),
        "note": (
            "SPL targets are scenarios, not safe limits. Peak = rms * 10**(crest/20); no "
            "compression, thermal, distortion or excursion validation is performed."
        ),
        "safe_spl_claimed": False,
        "limits_available": not missing_limits,
        "missing_limit_keys": missing_limits,
    }


# ----------------------------------------------------------------------------------------------
# Complex Linkwitz-Riley filters
# ----------------------------------------------------------------------------------------------
def filtered_transfer(result: CoupledResult, crossover_hz: float, alignment: str = "LR4") -> dict:
    """Complex LR2/LR4/LR8 low-/high-pass applied to the on-axis complex pressure."""
    key = str(alignment).upper()
    if key not in LR_ORDERS:
        raise ValueError(f"alignment must be one of {sorted(LR_ORDERS)}, got {alignment!r}")
    order = LR_ORDERS[key]
    sv = result.same_voltage
    f = np.asarray(sv["freqs_hz"], dtype=float)
    low = lr(f, crossover_hz, order, "lp")
    high = lr(f, crossover_hz, order, "hp")
    p = sv.get("pressure_onaxis_pa_complex")
    p_low = p * low if p is not None else None
    p_high = p * high if p is not None else None
    sum_mag = np.abs(low + high)
    allpass = bool(np.allclose(sum_mag, 1.0, rtol=0.0, atol=1e-9))
    return {
        "crossover_hz": float(crossover_hz),
        "alignment": key,
        "order": order,
        "electrical_slope_db_per_oct": 6 * order,
        "acoustic_slope_note": (
            "Acoustic slope is not asserted here; it needs the driver+horn on-axis response."
        ),
        "lowpass": low,
        "highpass": high,
        "lowpass_plus_highpass_magnitude": sum_mag,
        "allpass_unit_magnitude": allpass,
        "polarity_note": (
            "LR2 lp+hp is not all-pass without a polarity/phase choice; LR4/LR8 lp+hp is unit "
            "magnitude."
        ),
        "pressure_onaxis_pa_complex": p,
        "filtered_lowpass_pressure_pa": p_low,
        "filtered_highpass_pressure_pa": p_high,
        "pressure_phase_available": p is not None,
    }


# ----------------------------------------------------------------------------------------------
# Coupling entry point
# ----------------------------------------------------------------------------------------------
def _unresolved(driver: CompressionDriver, resp, spec: DriverSpec | None, interface: InterfaceSpec):
    out: list[str] = []
    if driver.xmax_mm is None:
        out.append("xmax_mm")
    if driver.power_aes_w is None:
        out.append("power_aes_w")
    if driver.front_chamber_m3 <= 0.0:
        out.append("front_chamber_volume")
    if driver.rear_chamber_m3 is None and driver.rear_box_m3 is None:
        out.append("rear_chamber_volume")
    out.append("calibrated_two_port")
    if resp.p_h is None:
        out.append("pressure_phase")
    if spec is not None and spec.model.assumed:
        out.append("assumed_model_parameters")
    if interface.actual_exit_diameter_mm is None:
        out.append("driver_exit_diameter")
    return tuple(out)


def couple(
    driver: CompressionDriver | DriverSpec,
    resp,
    interface: InterfaceSpec,
    source,
    *,
    volts_rms: float = 2.83,
    ref_distance_m: float = 1.0,
) -> CoupledResult:
    """Couple one driver to one stored response at ``volts_rms``.

    ``driver`` may be a :class:`DriverSpec` (coaxial/incomplete specs are refused by
    ``as_compression_driver``) or a ready :class:`CompressionDriver`.
    """
    spec: DriverSpec | None = None
    if isinstance(driver, DriverSpec):
        spec = driver
        cd = as_compression_driver(driver)
    elif isinstance(driver, CompressionDriver):
        cd = driver
    else:
        raise TypeError(
            f"driver must be a CompressionDriver or DriverSpec, got {type(driver).__name__}"
        )

    match = _resolve_match(spec, interface, source)
    if (
        match.driver_actual_exit_diameter_mm is not None
        and match.response_diameter_mm is not None
        and not match.matched
    ):
        raise InterfaceMismatch(match.reason)

    out = drive(cd, resp, volts_rms=volts_rms, ref_distance_m=ref_distance_m)
    f = np.asarray(out["freqs_hz"], dtype=float)
    r = float((resp.meta or {}).get("distance_m", float("nan")))
    angles, p_complex, p_abs = _pressure_by_angle(
        resp, f, out["throat_velocity_mps_complex"], r, ref_distance_m
    )
    same_voltage = {
        "freqs_hz": f,
        "volts_rms": float(volts_rms),
        "ref_distance_m": float(ref_distance_m),
        "current_a_rms_complex": out["current_a_rms_complex"],
        "current_a_rms": np.abs(out["current_a_rms_complex"]),
        "input_impedance_ohm": out["z_in_ohm"],
        "electrical_power_w": out["electrical_power_w"],
        "apparent_power_va": out["apparent_power_va"],
        "power_factor": out["power_factor"],
        "throat_velocity_mps_complex": out["throat_velocity_mps_complex"],
        "volume_velocity_m3s_complex": out["throat_volume_velocity_m3s"],
        "diaphragm_velocity_mps_complex": out["diaphragm_velocity_mps_complex"],
        "excursion_mm_peak": out["excursion_mm_peak"],
        "acoustic_power_w": out["acoustic_power_w"],
        "efficiency_pct": out["efficiency_pct"],
        "spl_onaxis_db": out["spl_onaxis_db"],
        "pressure_onaxis_pa_complex": out["p_axis_pa"],
        "pressure_angles_deg": angles,
        "pressure_pa_abs_by_angle": p_abs,
        "pressure_pa_complex_by_angle": p_complex,
        "spl_by_angle_db": _spl_db(p_abs),
        "pressure_phase_available": p_complex is not None,
        "pressure_phase_reason": out["coupling_assumptions"]["pressure_phase_reason"],
    }

    interface_text = (
        f"{match.method}; matched={match.matched}; shape_verified={match.shape_verified}"
    )
    if match.response_diameter_mm is not None:
        interface_text += f"; source_diameter_mm={match.response_diameter_mm:.3f}"
    assumptions = CouplingAssumptions(
        cap_area_used_as_port_area=False,
        adapter_geometry=(
            None if interface.adaptation_throat == "none" else interface.adaptation_throat
        ),
        phase_plug_model=out["coupling_assumptions"]["phase_plug_model"],
        piston_model=True,
        modal_source=False,
        nonlinear_model=False,
        thermal_model=False,
        interface_match=interface_text,
    )
    unresolved = _unresolved(cd, resp, spec, interface)

    # Build the result first with an empty same_target, then fill the scenarios.
    placeholder = CoupledResult(
        driver_id=cd.name,
        response_id=str(
            getattr(source, "source_port_id", "")
            or (resp.meta or {}).get("design_hash", "")
            or ""
        ),
        interface_match=interface_text,
        same_voltage=same_voltage,
        same_target={},
        filters={},
        assumptions=assumptions,
        unresolved=unresolved,
    )
    same_target = headroom_scenarios(placeholder)
    return CoupledResult(
        driver_id=placeholder.driver_id,
        response_id=placeholder.response_id,
        interface_match=interface_text,
        same_voltage=same_voltage,
        same_target=same_target,
        filters={},
        assumptions=assumptions,
        unresolved=unresolved,
    )
