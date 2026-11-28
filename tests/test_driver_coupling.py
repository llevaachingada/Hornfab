"""Tier B driver-coupled comparison contracts (WP3, 2026-11-27).

Offline, CPU only, synthetic responses. The contracts pinned here:

* the complex on-axis pressure has the same magnitude as the existing ``spl_onaxis_db``;
* a known 1 ms delay appears **once** in the phase (single canonical conversion, no double
  conjugation);
* electrical input = coil/suspension loss + acoustic power through the complex outputs;
* peak is the declared crest factor times RMS (never a safe-SPL claim);
* 8 ohm and 16 ohm drivers are isolated (no shared state, no parameter bleed);
* coaxial/multiport and interface-diameter mismatches are refused;
* LR2/LR4/LR8 complex filters are available and LR4 ``lp + hp`` is unit magnitude;
* missing ``xmax``/power stays unresolved and no safe-SPL claim is emitted.
"""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.compare.hornfab_side import accel_to_canonical, canonical_to_accel
from hornlab_search.constants import REF_P
from hornlab_search.driver import CompressionDriver, drive
from hornlab_search.driver.catalog import (
    DRIVERS_CATALOG,
    InterfaceSpec,
    UnsupportedArchitecture,
    load_driver,
)
from hornlab_search.driver.coupling import (
    InterfaceMismatch,
    couple,
    filtered_transfer,
    headroom_scenarios,
    same_acoustic_target,
)
from hornlab_search.metrics.loading import SourcePortSpec
from hornlab_search.types import Response

BASE = {"name": "synthetic", "re_ohm": 6.0, "sd_cm2": 44.0, "mmd_g": 2.5, "fs_hz": 500.0,
        "qms": 4.0, "bl_tm": 16.0}
ANG = np.linspace(-90.0, 90.0, 73)


def make_response(freqs, z_bem, p_axis_per_accel, *, area_full=1.0e-3, distance_m=2.0,
                  with_phase=True) -> Response:
    f = np.asarray(freqs, dtype=float)
    p = np.full((f.size, ANG.size), 1e-9 + 0j)
    p[:, 36] = np.asarray(p_axis_per_accel, dtype=complex)
    spl = 20.0 * np.log10(np.abs(p) / REF_P)
    meta = {"physical_tag_areas_m2": {"1": 0.1, "2": area_full / 4.0}, "quadrants": "1",
            "distance_m": distance_m}
    return Response(freqs_hz=f, h_angles_deg=ANG, v_angles_deg=ANG, spl_h_db=spl, spl_v_db=spl,
                    balloon_dirs=None, spl_balloon_db=None,
                    z_throat=np.broadcast_to(np.asarray(z_bem, dtype=complex), f.shape).copy(),
                    p_h=p if with_phase else None, p_v=p if with_phase else None, meta=meta)


def interface(actual_mm=35.888, *, angle=None, convention="unknown", adaptation="none"):
    return InterfaceSpec(
        nominal_exit="1.4 in",
        actual_exit_diameter_mm=actual_mm,
        exit_angle_deg=angle,
        exit_angle_convention=convention,
        adaptation_throat=adaptation,
        adaptation_throat_length_mm=None,
        mounting="4 x M6",
        reference_plane="driver exit",
        port_velocity_basis="unknown",
    )


def source_of(resp):
    return SourcePortSpec.from_response(resp)


def test_complex_pressure_matches_spl_onaxis_db():
    d = CompressionDriver.from_dict(BASE)
    f = np.geomspace(300, 8000, 25)
    resp = make_response(f, 0.8 - 0.2j, 0.01)
    out = drive(d, resp, volts_rms=2.83)
    parity = 20.0 * np.log10(np.abs(out["p_axis_pa"]) / REF_P)
    np.testing.assert_allclose(parity, out["spl_onaxis_db"], rtol=0.0, atol=1e-10)
    # the additive complex throat velocity carries the existing magnitude unchanged
    np.testing.assert_allclose(np.abs(out["throat_velocity_mps_complex"]),
                               out["throat_velocity_mps"], rtol=0.0, atol=1e-15)


def test_one_millisecond_delay_enters_the_phase_once():
    tau = 1.0e-3
    f = np.array([1000.0, 1400.0])
    h0 = 1.0 + 0j
    h_v = h0 * np.exp(-1j * 2.0 * np.pi * f * tau)       # canonical Pa per 1 m/s
    p_h = canonical_to_accel(h_v, f)                     # stored exp(-i w t) per unit acceleration
    resp = make_response(f, 0.9 - 0.2j, p_h)
    d = CompressionDriver.from_dict(BASE)
    out = drive(d, resp, volts_rms=1.0)
    # divide out the throat velocity: what remains is H_v * (r / ref)
    recovered = out["p_axis_pa"] / out["throat_velocity_mps_complex"]
    ratio = recovered[1] / recovered[0]
    expected = np.exp(-1j * 2.0 * np.pi * (f[1] - f[0]) * tau)
    np.testing.assert_allclose(ratio, expected, rtol=0.0, atol=1e-12)
    # a doubled conversion or a second conjugation would change the sign of the phase
    assert np.angle(ratio) < 0.0


def test_no_double_conjugation_of_the_stored_pressure():
    d = CompressionDriver.from_dict(BASE)
    f = np.geomspace(300, 6000, 17)
    resp = make_response(f, 0.9 - 0.2j, 0.01 * np.exp(-0.3j * f))
    out = drive(d, resp, volts_rms=2.83)
    hv = accel_to_canonical(np.asarray(resp.p_h)[:, resp.axis_index], f)
    expect = hv * out["throat_velocity_mps_complex"] * (2.0 / 1.0)   # stored r=2 m, ref=1 m
    np.testing.assert_allclose(out["p_axis_pa"], expect, rtol=0.0, atol=1e-13)
    assert not np.allclose(out["p_axis_pa"], np.conj(expect), atol=1e-6)


def test_electrical_acoustic_power_conservation():
    d = CompressionDriver.from_dict(BASE)
    f = np.geomspace(300, 6000, 25)
    out = drive(d, make_response(f, 0.9 - 0.2j, 0.01), volts_rms=2.83)
    i = out["current_a_rms_complex"]
    v = out["diaphragm_velocity_mps_complex"]
    losses = np.abs(i) ** 2 * d.re_ohm + d.rms_kg_s * np.abs(v) ** 2
    np.testing.assert_allclose(out["electrical_power_w"] - losses, out["acoustic_power_w"],
                               rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(out["power_factor"],
                               out["electrical_power_w"] / out["apparent_power_va"],
                               rtol=0.0, atol=1e-15)
    assert np.all(out["power_factor"] > 0.0) and np.all(out["power_factor"] <= 1.0 + 1e-12)


def _coupled(driver=None, *, volts_rms=2.83):
    d = driver or CompressionDriver.from_dict(BASE)
    f = np.geomspace(200, 8000, 25)
    resp = make_response(f, 0.9 - 0.2j, 0.01)
    src = source_of(resp)
    return couple(d, resp, interface(), src, volts_rms=volts_rms), resp


def test_peak_is_crest_factor_times_rms_and_no_safe_spl_claim():
    res, _ = _coupled()
    sc = headroom_scenarios(res, targets_db=(105,), crest_factor_db=12.0)
    s = sc["scenarios"]["105"]
    crest = 10.0 ** (12.0 / 20.0)
    np.testing.assert_allclose(s["peak_voltage_v"], s["required_voltage_v_rms"] * crest)
    np.testing.assert_allclose(s["peak_current_a"], s["required_current_a_rms"] * crest)
    np.testing.assert_allclose(
        20.0 * np.log10(s["peak_voltage_v"] / s["required_voltage_v_rms"]), 12.0, atol=1e-12
    )
    assert sc["safe_spl_claimed"] is False
    assert sc["limits_available"] is False
    assert "xmax_mm" in res.unresolved and "power_aes_w" in res.unresolved


def test_missing_limits_are_unresolved_not_zero():
    res, _ = _coupled()
    assert "calibrated_two_port" in res.unresolved
    assert "front_chamber_volume" in res.unresolved
    sc = headroom_scenarios(res)
    assert sc["safe_spl_claimed"] is False
    assert set(sc["missing_limit_keys"]) == {"xmax_mm", "power_aes_w"}
    assert set(sc["scenarios"]) == {"95", "105", "110"}


def test_eight_and_sixteen_ohm_drivers_are_isolated():
    f = np.geomspace(200, 8000, 25)
    resp = make_response(f, 0.9 - 0.2j, 0.01)
    src = source_of(resp)
    d8 = CompressionDriver.from_dict({**BASE, "name": "eight", "re_ohm": 6.8,
                                      "nominal_impedance_ohm": 8})
    d16 = CompressionDriver.from_dict({**BASE, "name": "sixteen", "re_ohm": 13.0,
                                       "nominal_impedance_ohm": 16})
    r8a = couple(d8, resp, interface(), src)
    r16 = couple(d16, resp, interface(), src)
    r8b = couple(d8, resp, interface(), src)          # re-coupling 8 ohm must reproduce it
    assert r8a.driver_id != r16.driver_id
    assert not np.allclose(np.abs(r8a.same_voltage["current_a_rms_complex"]),
                           np.abs(r16.same_voltage["current_a_rms_complex"]))
    assert np.all(np.abs(r8a.same_voltage["current_a_rms_complex"])
                  > np.abs(r16.same_voltage["current_a_rms_complex"]))
    np.testing.assert_array_equal(r8a.same_voltage["current_a_rms_complex"],
                                  r8b.same_voltage["current_a_rms_complex"])
    # the 8 ohm Re must not leak into the 16 ohm result: they differ by their own Re
    assert np.allclose(np.real(r8a.same_voltage["input_impedance_ohm"]),
                       np.real(r8b.same_voltage["input_impedance_ohm"]))


def test_coaxial_multiport_is_refused():
    bms = load_driver(DRIVERS_CATALOG / "bms_4590_8.yaml")
    f = np.geomspace(500, 5000, 9)
    resp = make_response(f, 0.9 - 0.2j, 0.01)
    with pytest.raises(UnsupportedArchitecture):
        couple(bms, resp, bms.interface, source_of(resp))


def test_interface_diameter_mismatch_is_refused():
    f = np.geomspace(500, 5000, 9)
    resp = make_response(f, 0.9 - 0.2j, 0.01)
    d = CompressionDriver.from_dict(BASE)
    two_inch = interface(actual_mm=50.8, adaptation="conical")
    with pytest.raises(InterfaceMismatch):
        couple(d, resp, two_inch, source_of(resp))
    # an area-equivalent match is accepted but never shape-verified
    res = couple(d, resp, interface(), source_of(resp))
    assert "shape_verified=False" in res.interface_match
    assert res.assumptions.cap_area_used_as_port_area is False


def test_lr_filters_are_complex_and_lr4_is_allpass():
    res, _ = _coupled()
    f = res.same_voltage["freqs_hz"]
    for alignment in ("LR2", "LR4", "LR8"):
        ft = filtered_transfer(res, 1000.0, alignment)
        assert np.iscomplexobj(ft["lowpass"]) and np.iscomplexobj(ft["highpass"])
        assert ft["lowpass"].shape == f.shape and ft["highpass"].shape == f.shape
        assert ft["electrical_slope_db_per_oct"] == 6 * ft["order"]
    lr4 = filtered_transfer(res, 1000.0, "LR4")
    np.testing.assert_allclose(np.abs(lr4["lowpass_plus_highpass_magnitude"]), 1.0,
                               rtol=0.0, atol=1e-9)
    assert lr4["allpass_unit_magnitude"] is True
    lr8 = filtered_transfer(res, 1000.0, "LR8")
    np.testing.assert_allclose(np.abs(lr8["lowpass_plus_highpass_magnitude"]), 1.0,
                               rtol=0.0, atol=1e-9)
    with pytest.raises(ValueError):
        filtered_transfer(res, 1000.0, "LR3")


def test_magnitude_only_response_still_yields_same_voltage_but_no_phase():
    f = np.geomspace(300, 6000, 17)
    phased = make_response(f, 0.9 - 0.2j, 0.01, with_phase=True)
    mag_only = make_response(f, 0.9 - 0.2j, 0.01, with_phase=False)
    d = CompressionDriver.from_dict(BASE)
    a, b = drive(d, phased), drive(d, mag_only)
    np.testing.assert_allclose(a["spl_onaxis_db"], b["spl_onaxis_db"], rtol=0.0, atol=1e-12)
    assert b["p_axis_pa"] is None
    assert b["coupling_assumptions"]["pressure_phase_reason"]
    res = couple(d, mag_only, interface(), source_of(mag_only))
    assert res.same_voltage["pressure_phase_available"] is False
    assert res.same_voltage["pressure_onaxis_pa_complex"] is None
    assert "pressure_phase" in res.unresolved
    # the same-target scenario still works from the magnitude-only angle data
    s = same_acoustic_target(res, 105.0)
    assert np.all(np.isfinite(s["required_voltage_v_rms"]))
