"""WP6 R0 retrospective reflection tests (plan "WP5 + WP6 R0", minimum list).

Every assertion is real; nothing is skipped or weakened.  No solve, mesher, GPU or IFFT is
involved.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from hornlab_search.metrics import loading
from hornlab_search.metrics.loading import (
    SourcePortSpec,
    accepted_power_proxy,
    plane_wave_mismatch,
    spherical_wave_impedance,
)
from hornlab_search.metrics.reflection import (
    ReflectionMeasurementSpec,
    accepted_power_proxy as reflection_accepted_power_proxy,
    plane_wave_mismatch as reflection_plane_wave_mismatch,
    port_reflection,
    port_reflection_diagnostic,
    reflection_result,
    spherical_wave_impedance as reflection_spherical_wave_impedance,
    translate_reflection_phase,
)
from hornlab_search.types import Response

RHO = 1.2
C = 343.0


def _response(z_throat, freqs=None) -> Response:
    freqs = (
        np.array([300.0, 400.0, 500.0, 700.0, 900.0, 1200.0])
        if freqs is None
        else np.asarray(freqs, dtype=float)
    )
    n = freqs.size
    angles = np.array([-90.0, 0.0, 90.0])
    return Response(
        freqs_hz=freqs,
        h_angles_deg=angles,
        v_angles_deg=angles,
        spl_h_db=np.zeros((n, angles.size)),
        spl_v_db=np.zeros((n, angles.size)),
        balloon_dirs=None,
        spl_balloon_db=None,
        z_throat=None if z_throat is None else np.asarray(z_throat, dtype=complex),
        meta={},
    )


def _source(resp: Response) -> SourcePortSpec:
    return SourcePortSpec.from_response(resp)


def _keys(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key
            yield from _keys(value)
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            yield from _keys(value)


# --------------------------------------------------------------------------- re-export contract


def test_reference_metrics_are_loading_implementations():
    assert reflection_plane_wave_mismatch is loading.plane_wave_mismatch
    assert reflection_accepted_power_proxy is loading.accepted_power_proxy
    assert reflection_spherical_wave_impedance is loading.spherical_wave_impedance
    z = np.array([0.5 + 0.2j, 1.0 + 0.0j])
    assert np.array_equal(plane_wave_mismatch(z), loading.plane_wave_mismatch(z))
    assert np.array_equal(accepted_power_proxy(z), loading.accepted_power_proxy(z))
    assert np.array_equal(
        spherical_wave_impedance(np.array([0.5, 1.0])),
        loading.spherical_wave_impedance(np.array([0.5, 1.0])),
    )


# --------------------------------------------------------------------------- reference cases


def test_straight_duct_unity():
    z = np.array([1.0 + 0.0j])
    assert plane_wave_mismatch(z)[0] == 0.0
    assert accepted_power_proxy(z)[0] == 1.0

    area = 0.001
    z0 = RHO * C / area
    q = np.array([1.0 + 0.0j])
    p = z0 * q  # z = Z / Z0 = 1
    result = port_reflection_diagnostic(p, q, area, RHO, C)
    assert result["reason"] is None
    assert np.allclose(result["z"], np.array([1.0 + 0.0j]))
    assert np.allclose(result["gamma"], np.array([0.0 + 0.0j]))

    gamma = port_reflection(p, q, area, RHO, C)
    assert isinstance(gamma, np.ndarray)
    assert np.allclose(gamma, np.array([0.0 + 0.0j]))


def test_reactive_termination():
    z = np.array([1.0j])
    assert math.isclose(float(plane_wave_mismatch(z)[0]), 1.0)
    assert math.isclose(float(accepted_power_proxy(z)[0]), 0.0)

    area = 0.001
    z0 = RHO * C / area
    q = np.array([1.0 + 0.0j])
    p = 1.0j * z0 * q
    result = port_reflection_diagnostic(p, q, area, RHO, C)
    assert result["reason"] is None
    assert np.allclose(result["z"], np.array([1.0j]))
    assert math.isclose(float(plane_wave_mismatch(result["z"])[0]), 1.0)
    assert math.isclose(float(accepted_power_proxy(result["z"])[0]), 0.0)


def test_outgoing_sphere_at_kr_half():
    z = spherical_wave_impedance(0.5)
    assert np.allclose(z, 0.2 + 0.4j)
    assert math.isclose(float(np.real(z)), 0.2)
    assert math.isclose(float(np.imag(z)), 0.4)
    # The plane-wave proxy is 0.5 despite there being no incoming spherical mode.
    assert math.isclose(float(plane_wave_mismatch(z)), math.sqrt(0.5))
    assert math.isclose(float(accepted_power_proxy(z)), 0.5)


# --------------------------------------------------------------------------- port reflection


def test_port_reflection_formula_and_denominator_floor():
    area = 0.002
    z0 = RHO * C / area
    q = np.array([1.0 + 0.0j, 2.0 + 0.0j])
    target = np.array([0.7 + 0.3j, 1.2 - 0.4j])
    p = target * z0 * q
    result = port_reflection_diagnostic(p, q, area, RHO, C)
    assert result["reason"] is None
    assert not np.any(result["invalid_mask"])
    assert np.allclose(result["z"], target)
    assert np.allclose(result["gamma"], (target - 1.0) / (target + 1.0))

    # Public R0 API: an ndarray of the same gamma, with NaN (not zero) on an invalid sample.
    gamma = port_reflection(p, q, area, RHO, C)
    assert isinstance(gamma, np.ndarray)
    assert np.allclose(gamma, (target - 1.0) / (target + 1.0))
    mixed = port_reflection(
        np.array([z0 + 0.0j, 1.0 + 0.0j]),
        np.array([1.0 + 0.0j, 0.0 + 0.0j]),
        area, RHO, C,
    )
    assert isinstance(mixed, np.ndarray)
    assert np.allclose(mixed[0], 0.0)
    assert np.isnan(mixed[1])

    # q = 0 -> z is infinite/undefined; the result must be NaN + reason, never zero.
    zero_q = port_reflection_diagnostic(
        np.array([1.0 + 0.0j]), np.array([0.0 + 0.0j]), area, RHO, C
    )
    assert np.all(np.isnan(zero_q["gamma"]))
    assert np.all(np.isnan(zero_q["z"]))
    assert zero_q["reason"] is not None
    assert zero_q["invalid_mask"].all()

    # z + 1 = 0 -> the documented denominator floor refuses the fraction.
    at_minus_one = port_reflection_diagnostic(
        np.array([-z0 + 0.0j]), np.array([1.0 + 0.0j]), area, RHO, C
    )
    assert np.all(np.isnan(at_minus_one["gamma"]))
    assert at_minus_one["reason"] is not None

    # Missing/invalid geometry or medium yields NaN + reason, never a fabricated zero.
    invalid_medium = port_reflection_diagnostic(
        np.array([1.0 + 0.0j]), np.array([1.0 + 0.0j]), area, 0.0, C
    )
    assert np.all(np.isnan(invalid_medium["gamma"]))
    assert invalid_medium["reason"] is not None


# --------------------------------------------------------------------------- phase translation


def test_phase_translation_magnitude_unchanged():
    gamma = np.array([0.2 + 0.1j, -0.5 + 0.3j, 0.0 + 0.0j])
    freqs = np.array([500.0, 1000.0, 2000.0])
    distance = 0.3
    out = translate_reflection_phase(gamma, freqs, distance, C, plane_mode_verified=True)

    assert np.allclose(np.abs(out), np.abs(gamma))
    k = 2.0 * math.pi * freqs / C
    assert np.allclose(out, gamma * np.exp(-2j * k * distance))
    assert not np.allclose(out, gamma)

    # Two round trips compose; magnitude is still unchanged.
    twice = translate_reflection_phase(out, freqs, distance, C, plane_mode_verified=True)
    assert np.allclose(np.abs(twice), np.abs(gamma))
    assert np.allclose(twice, gamma * np.exp(-4j * k * distance))


def test_phase_translation_refuses_unverified_plane_mode():
    gamma = np.array([0.2 + 0.1j])
    freqs = np.array([800.0])
    with pytest.raises(ValueError, match="plane_mode_verified"):
        translate_reflection_phase(gamma, freqs, 0.1, C, plane_mode_verified=False)


# --------------------------------------------------------------------------- result model


def test_reflection_result_labels_and_no_time_domain_output():
    resp = _response(np.ones(6, dtype=complex))
    result = reflection_result(
        resp, _source(resp), ReflectionMeasurementSpec(evaluation_band_hz=(450.0, 900.0))
    )

    assert result["labels"] == {
        "proxy_only": True,
        "port_mode_verified": False,
        "sparse_grid": True,
        "impulse_available": False,
    }
    # The R0 output must not carry any impulse/group-delay/transient data key.  The label
    # ``impulse_available=False`` is the explicit statement that no impulse exists.
    forbidden = ("impulse_response", "group_delay", "group delay", "etc", "csd",
                 "first_bounce", "causal_localization", "reflectance")
    bad = [key for key in _keys(result)
           if any(token in key.lower() for token in forbidden)
           and key != "impulse_available"]
    assert bad == []
    assert "impulse_available" in result["labels"]
    assert result["labels"]["impulse_available"] is False


def test_missing_z_is_null_with_reason_not_zero():
    resp = _response(None)
    result = reflection_result(
        resp, _source(resp), ReflectionMeasurementSpec(evaluation_band_hz=(450.0, 900.0))
    )
    assert "z_throat" in result["missing"]
    assert result["reasons"]["z_throat"]
    assert all(value is None for value in result["R"])
    assert all(value is None for value in result["X"])
    assert all(value is None for value in result["reflection_mismatch"])
    assert all(value is None for value in result["accepted_power_proxy"])
    assert 0.0 not in [value for value in result["R"] if value is not None]


def test_non_finite_sample_stays_null():
    z = np.ones(6, dtype=complex)
    z[2] = np.nan + 1j * np.nan
    resp = _response(z)
    result = reflection_result(
        resp, _source(resp), ReflectionMeasurementSpec(evaluation_band_hz=(450.0, 900.0))
    )
    assert result["R"][2] is None
    assert result["X"][2] is None
    assert result["reflection_mismatch"][2] is None
    assert result["accepted_power_proxy"][2] is None
    assert result["coverage"]["n_finite_re_z"] == 5


def test_band_outside_support_is_unresolved_not_extrapolated():
    resp = _response(np.ones(6, dtype=complex))  # 300..1200 Hz
    result = reflection_result(
        resp, _source(resp), ReflectionMeasurementSpec(evaluation_band_hz=(100.0, 200.0))
    )
    assert result["evaluation_band"]["clipped_hz"] is None
    assert "evaluation_band" in result["missing"]
    assert result["evaluation_band"]["n_samples"] == 0
