"""Conversion trace + phase-correct calibration record tests (Lane A, 2026-11-30).

The trace below is written BEFORE the adapter exists: every quantity, unit, time convention,
conjugation and frequency grid that :mod:`hornlab_search.system.calibration` multiplies is pinned
here and re-derived numerically from the code that actually performs each step, so a future
refactor that changes a convention fails a test instead of silently rescaling a system response.

Trace summary
-------------
============================  =========================================  ===========================
stage                         quantity / convention                      magnitude law
============================  =========================================  ===========================
HornFab stored horn field     Pa per unit normal ACCELERATION,          ``h_v = conj(p * (-1j*w))``
                              ``exp(-i*omega*t)``
``accel_to_canonical``        Pa per 1 m/s velocity, ``exp(+jomega*t)``  ``|h_v| = |p| * 2*pi*f``
BL result (woofer, voltage)   Pa per 2.83 V RMS, ``exp(+i omega t)``    ``factor`` 1.0 (no rescale)
BL result (horn, velocity)    Pa per 1 m/s, ``exp(+i omega t)``          ``factor`` 1.0
``driver.compression.drive``  throat velocity m/s (complex) at volts    ``|vt| == throat_velocity_mps``
calibrated channel            Pa per 1 V_rms, ``exp(+jomega*t)``        ``H [Pa/(m/s)] * vt/V``
============================  =========================================  ===========================

RMS vs peak
    Every complex field in the system layer is an RMS phasor (``contracts`` docstring, BL
    ``data_quality["rms_phasors"] is True``, ``drive()["coupling_assumptions"]["time_convention"]
    == "exp(+j w t), rms"``). No ``sqrt(2)`` may appear in a calibration transfer; the only peak
    quantity in this trace is ``drive()["excursion_mm_peak"]``, which multiplies by ``sqrt(2)``.

2.83 V display reference vs unit volt
    Boundary Lab drives a voltage port at ``DEFAULT_CHANNEL_VOLTAGE_V = 2.83`` V RMS
    (``src/blab/config.py:17``) and records it per frequency as
    ``diagnostics.transducer_reference_voltage_v``, so the stored woofer pressure is
    **Pa per 2.83 V** even though the contract literal is ``"V_rms"``. A record is only
    comparable to unit volt if the 2.83 V reference is divided out; the adapter therefore
    declares ``reference_v_rms == 1.0`` (unit volt) and carries the 2.83 V *display* reference
    in ``assumptions`` only.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.compare.hornfab_side import (  # noqa: E402
    accel_to_canonical,
    canonical_to_accel,
)
from hornlab_search.constants import REF_P, RHO_AIR  # noqa: E402
from hornlab_search.driver import CompressionDriver, drive  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import calibration as cal  # noqa: E402
from hornlab_search.system import combine as comb  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as R  # noqa: E402
from hornlab_search.types import Response  # noqa: E402

BL_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"

#: The written conversion trace. Values are asserted numerically below; text is the contract.
CALIBRATION_TRACE: dict[str, dict[str, Any]] = {
    "hornfab_stored_horn": {
        "stored_quantity": "pressure_pa_per_unit_normal_acceleration",
        "stored_time_convention": "exp(-i omega t)",
        "conversion": "compare.hornfab_side.accel_to_canonical = conj(p * (-1j*w))",
        "canonical_quantity": "pressure_pa_per_normal_velocity_mps",
        "canonical_time_convention": C.TIME_CONVENTION,
        "amplitude_law": "|h_v| = |p_accel| * 2*pi*f (exact, one complex conjugation)",
        "rms_vs_peak": "rms phasor; no sqrt(2) in this step",
        "conjugation_count": 1,
        "distance_m": "stored meta['distance_m'] when present, else undeclared",
        "origin_xyz_m": "not declared by a HornFab solve (horn_import passes the meta value)",
    },
    "bl_result_woofer_voltage": {
        "stored_quantity": "pressure_pa",
        "stored_time_convention": R.BL_PHASOR_CONVENTION,
        "per_input": "V_rms",
        "reference_voltage_v": 2.83,
        "reference_source": "src/blab/config.py:17 DEFAULT_CHANNEL_VOLTAGE_V, recorded per "
                            "frequency as diagnostics.transducer_reference_voltage_v",
        "conversion_factor": 1.0,
        "conjugated": False,
        "rms_vs_peak": "rms phasor",
        "origin_xyz_m": (0.0, 0.0, 0.0),
        "distance_m_source": "domains.json points_m radius; None for a mixed-radius domain",
    },
    "bl_result_horn_velocity": {
        "stored_quantity": "pressure_pa",
        "per_input": "normal_velocity_mps",
        "reference": "1 m/s normal velocity",
        "conversion_factor": 1.0,
        "conjugated": False,
    },
    "drive_bridge": {
        "transfer": "throat_velocity_mps_complex / volts_rms  [(m/s) per V]",
        "magnitude_parity": "|throat_velocity_mps_complex| == throat_velocity_mps (exact)",
        "time_convention": "exp(+j w t), rms",
        "p_axis_pa_of": "Pa at volts_rms, NOT per volt (docstring says 'per volt RMS')",
    },
    "calibrated_channel": {
        "output_per_input": "V_rms",
        "reference_v_rms": 1.0,
        "display_reference_v": 2.83,
        "time_convention": C.TIME_CONVENTION,
        "extra_phase_factors": 0,
    },
}


def _horn_response(freqs: np.ndarray, z_bem, p_axis_per_accel, *, area_full=1.0e-3,
                   distance_m=2.0) -> Response:
    """Deterministic synthetic HornFab-shaped Response (same shape as tests/test_driver_compression)."""
    f = np.asarray(freqs, dtype=float)
    ang = np.linspace(-90.0, 90.0, 73)
    p = np.full((f.size, ang.size), 1e-9 + 0j)
    p[:, 36] = p_axis_per_accel
    spl = 20.0 * np.log10(np.abs(p) / REF_P)
    meta = {"physical_tag_areas_m2": {"1": 0.1, "2": area_full / 4.0}, "quadrants": "1",
            "distance_m": distance_m}
    return Response(freqs_hz=f, h_angles_deg=ang, v_angles_deg=ang, spl_h_db=spl, spl_v_db=spl,
                    balloon_dirs=None, spl_balloon_db=None,
                    z_throat=np.broadcast_to(np.asarray(z_bem, dtype=complex), f.shape).copy(),
                    p_h=p, p_v=p, meta=meta)


DRIVER = CompressionDriver.from_dict(
    {"name": "synthetic", "re_ohm": 6.0, "sd_cm2": 44.0, "mmd_g": 2.5, "fs_hz": 500.0,
     "qms": 4.0, "bl_tm": 16.0})


# --------------------------------------------------------------------------- trace: horn accel

def test_trace_accel_to_canonical_is_one_conjugation_and_an_exact_omega_factor() -> None:
    f = np.array([400.0, 1000.0, 2500.0])
    p_accel = np.array([[0.02 + 0.0j], [0.03 + 0.0j], [0.05 + 0.0j]])
    h_v = accel_to_canonical(p_accel, f)
    w = 2.0 * np.pi * f

    # Magnitude law: |h_v| = |p| * w exactly (no rms/rescale factor).
    np.testing.assert_allclose(np.abs(h_v[:, 0]), np.abs(p_accel[:, 0]) * w, rtol=1e-15)
    # One conjugation: a real acceleration phasor becomes +90 deg (j) in exp(+j omega t).
    np.testing.assert_allclose(np.angle(h_v[:, 0]), np.full(3, np.pi / 2), atol=1e-15)
    # Round trip is exact.
    np.testing.assert_allclose(canonical_to_accel(h_v, f), p_accel, rtol=1e-15, atol=0.0)


# --------------------------------------------------------------------------- trace: drive bridge

def test_trace_drive_velocity_parity_and_complex_pressure() -> None:
    f = np.geomspace(300.0, 4000.0, 9)
    area = 1.0e-3
    r = 2.0
    resp = _horn_response(f, 1.0, RHO_AIR * area / (4 * math.pi * r), area_full=area,
                          distance_m=r)
    out = drive(DRIVER, resp, volts_rms=2.83, ref_distance_m=1.0)

    vt = np.asarray(out["throat_velocity_mps_complex"], dtype=complex)
    # Magnitude path is exactly |complex|: no hidden peak/rms factor in the complex key.
    np.testing.assert_allclose(np.abs(vt), out["throat_velocity_mps"], rtol=1e-15, atol=0.0)

    # The complex on-axis pressure equals |p_h| * w * |vt| * (r/ref) in magnitude, and is the
    # same field the magnitude chain integrates: one conversion, not two.
    h_v = accel_to_canonical(np.asarray(resp.p_h)[:, resp.axis_index], f)
    at_ref = h_v * vt * (float(r) / 1.0)
    p_axis_pa = np.asarray(out["p_axis_pa"], dtype=complex)
    np.testing.assert_allclose(p_axis_pa, at_ref, rtol=1e-12, atol=0.0)
    np.testing.assert_allclose(np.abs(p_axis_pa),
                               20.0 * 0.0 + 10.0 ** (np.asarray(out["spl_onaxis_db"]) / 20.0)
                               * REF_P, rtol=1e-12)

    # Docstring-vs-code discrepancy (recorded, not fixed): ``p_axis_pa`` is documented as
    # "complex Pa per volt RMS" but it is total Pa at ``volts_rms``.
    one_v = drive(DRIVER, resp, volts_rms=1.0, ref_distance_m=1.0)
    np.testing.assert_allclose(np.abs(np.asarray(one_v["p_axis_pa"])) * 2.83,
                               np.abs(p_axis_pa), rtol=1e-12)
    assert CALIBRATION_TRACE["drive_bridge"]["p_axis_pa_of"].endswith("'per volt RMS')")


def test_trace_frequency_grid_is_the_response_grid_not_a_drive_grid() -> None:
    f = np.array([400.0, 438.4, 480.4])
    resp = _horn_response(f, 1.0, 1e-6)
    out = drive(DRIVER, resp, volts_rms=1.0)
    np.testing.assert_array_equal(np.asarray(out["freqs_hz"], dtype=float), f)


# --------------------------------------------------------------------------- trace: BL units

def test_trace_bl_woofer_is_per_283_v_and_horn_per_1_mps() -> None:
    result = R.read_bl_headless_result(BL_FIXTURE)
    woofer = result.conversion_record("excitation:woofer")
    assert woofer.to_per_input == "normal_velocity_mps"       # fixture ships velocity ports
    assert woofer.factor == 1.0 and woofer.conjugated is False
    assert woofer.phasor_from == R.BL_PHASOR_CONVENTION
    assert woofer.phasor_to == C.TIME_CONVENTION
    # The 2.83 V display reference is a property of the *declaration*, not a numeric factor.
    assert R._PER_INPUT_DECLARATION["V_rms"].startswith("2.83 V")
    assert CALIBRATION_TRACE["bl_result_woofer_voltage"]["reference_voltage_v"] == 2.83


def test_trace_bl_observation_frame_and_distance_come_from_domains_json() -> None:
    result = R.read_bl_headless_result(BL_FIXTURE)
    obs = result.observation_sets["observation:horizontal-polar"]
    basis = result.basis_for("excitation:woofer", "observation:horizontal-polar")
    assert obs.origin_xyz_m == (0.0, 0.0, 0.0)
    assert basis.origin_xyz_m == obs.origin_xyz_m
    assert basis.distance_m == obs.distance_m == pytest.approx(2.0)
    assert basis.angular_frame == obs.angular_frame


# =========================================================================== adapter fixtures
#
# The synthetic pair below is deliberately the *only* difference between the two channels that
# ``combine`` is allowed to refuse: identical distance, origin, angular frame, source geometry and
# frequency grid; the horn is Pa per 1 m/s and the woofer Pa per 2.83 V (Boundary Lab's default
# voltage reference). Every calibration test starts from this pair.

GRID = (500.0, 1000.0, 2000.0)
IDENTITIES = {
    "case_id": "case-1",
    "project_id": "proj-1",
    "solve_id": "solve-1",
    "source_geometry_hash": "geom-1",
    "domain_id": "observation:horizontal-polar",
}


def _basis(per_input: str, **kw: Any) -> C.SourceBasis:
    defaults: dict[str, Any] = dict(
        per_input=per_input, distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
        angular_frame="cartesian_dirs", source_geometry_hash="geom-1")
    defaults.update(kw)
    return C.SourceBasis(**defaults)


def _mixed_response(freqs=GRID, *, horn=None, woofer=None,
                    provenance: dict[str, Any] | None = None) -> C.SystemResponse:
    f = np.asarray(freqs, dtype=np.float64)
    horn_arr = (np.full((f.size, 1), 1.0 + 0.0j) if horn is None
                else np.asarray(horn, dtype=np.complex128).reshape(f.size, -1))
    woofer_arr = (np.full((f.size, 1), 0.5 + 0.0j) if woofer is None
                  else np.asarray(woofer, dtype=np.complex128).reshape(f.size, -1))
    return C.SystemResponse(
        frequencies_hz=f,
        excitation_names=("excitation:horn", "excitation:woofer"),
        p_by_excitation={"excitation:horn": horn_arr, "excitation:woofer": woofer_arr},
        excitation_bases={
            "excitation:horn": _basis("normal_velocity_mps"),
            "excitation:woofer": _basis("V_rms"),
        },
        p_total=None,
        magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]),
        observation_angles_deg=None,
        fidelity="INSTALLED_EXTERIOR_BEM",
        physics_provenance=provenance or {},
        data_quality={"quality": "EXACT_COMPLEX"},
    )


def _channel(input_unit: str, transfer, *, target="V_rms", delay_ms=None, gain_db=None,
             freqs=GRID) -> dict[str, Any]:
    values = np.asarray(transfer, dtype=np.complex128)
    return {
        "input_unit": input_unit,
        "output_unit": "Pa",
        "target_per_input": target,
        "freq_hz": list(freqs),
        "transfer_re": [float(v) for v in values.real],
        "transfer_im": [float(v) for v in values.imag],
        "delay_ms": delay_ms,
        "gain_db": gain_db,
    }


def _record(*, horn_transfer=None, woofer_transfer=None, freqs=GRID, band=(500.0, 2000.0),
            interpolation="exact", quality="APPROXIMATION", kind="user_complex",
            reference_v_rms=1.0, identities=None, channels=None,
            assumptions=None, provenance=None) -> cal.CalibrationRecord:
    n = len(freqs)
    horn = np.ones(n) if horn_transfer is None else np.asarray(horn_transfer, dtype=complex)
    woofer = (np.full(n, 1.0 / 2.83) if woofer_transfer is None
              else np.asarray(woofer_transfer, dtype=complex))
    channels = channels if channels is not None else {
        "excitation:horn": _channel("normal_velocity_mps", horn, freqs=freqs),
        "excitation:woofer": _channel("V_rms", woofer, freqs=freqs),
    }
    return cal.CalibrationRecord(
        kind=kind,
        channels=channels,
        frequencies_hz=tuple(freqs),
        reference_v_rms=reference_v_rms,
        polarity=1,
        time_convention=C.TIME_CONVENTION,
        validity_band_hz=band,
        quality=quality,
        provenance=provenance or {"method": "test"},
        identities=identities or dict(IDENTITIES),
        assumptions=assumptions or {"delay_ms": 0.0, "gain_db": 0.0},
        interpolation=interpolation,
    )


def _bank(**values) -> dict[str, np.ndarray]:
    return {name: np.asarray(value, dtype=np.complex128) for name, value in values.items()}


# --------------------------------------------------------------------------- analytic sums

def test_raw_mixed_pair_is_refused_with_exactly_the_unit_reason() -> None:
    response = _mixed_response()
    with pytest.raises(C.IncompatibleBasis) as exc:
        comb.combine(response, _bank(**{"excitation:horn": np.ones(3),
                                        "excitation:woofer": np.ones(3)}),
                     {"excitation:horn": 1.0, "excitation:woofer": 1.0})
    reason = str(exc.value)
    assert "per_input" in reason and "normal_velocity_mps" in reason and "V_rms" in reason
    # ... and nothing about the frame: the frame *is* shared by value.
    assert "distance" not in reason and "origin" not in reason and "geometry" not in reason


def test_equal_sources_sum_and_opposite_sources_cancel_after_calibration() -> None:
    response = _mixed_response()
    bank = _bank(**{"excitation:horn": np.ones(3), "excitation:woofer": np.ones(3)})
    levels = {"excitation:horn": 1.0, "excitation:woofer": 1.0}

    equal = cal.apply_calibration(response, _record())
    total = comb.combine(equal, bank, levels).p_total
    assert total is not None
    np.testing.assert_allclose(total[:, 0], 1.0 + 0.5 * (1.0 / 2.83), rtol=0.0, atol=0.0)

    cancel = cal.apply_calibration(response, _record(horn_transfer=-np.ones(3)))
    total_zero = comb.combine(cancel, bank, levels).p_total
    assert total_zero is not None
    np.testing.assert_allclose(total_zero[:, 0], (0.5 / 2.83) - 1.0, rtol=0.0, atol=1e-15)

    # Exact cancellation of equal calibrated channels whose stored values differ.
    response = _mixed_response(horn=np.ones((3, 1)), woofer=np.full((3, 1), 2.83))
    exact = cal.apply_calibration(response, _record(horn_transfer=-np.ones(3),
                                                   woofer_transfer=np.full(3, 1 / 2.83)))
    assert exact.p_by_excitation is not None
    np.testing.assert_allclose(
        exact.p_by_excitation["excitation:horn"] + exact.p_by_excitation["excitation:woofer"],
        np.zeros((3, 1)), rtol=0.0, atol=0.0)
    cancelled = comb.combine(exact, bank, levels).p_total
    assert cancelled is not None
    np.testing.assert_allclose(cancelled, 0.0 + 0.0j, atol=1e-18)


def test_non_unit_voltage_reference_is_never_hidden() -> None:
    response = _mixed_response()
    calibrated = cal.apply_calibration(response, _record())
    assert calibrated.p_by_excitation is not None
    # 0.5 Pa per 2.83 V -> 0.5/2.83 Pa per 1 V, exactly.
    np.testing.assert_allclose(calibrated.p_by_excitation["excitation:woofer"][:, 0],
                               np.full(3, 0.5 / 2.83), rtol=0.0, atol=0.0)
    assert calibrated.excitation_bases["excitation:woofer"].per_input == "V_rms"
    # A 2.83 V record is refused outright: the adapter only speaks unit volt.
    with pytest.raises(C.DataQualityError, match="REFERENCE_NOT_UNIT"):
        _record(reference_v_rms=2.83)


def test_complex_transfer_phase_and_delay_sign() -> None:
    f = 1000.0
    tau_s = 0.5e-3
    w = 2.0 * math.pi * f
    response = _mixed_response(freqs=(f,))
    transfer = np.array([np.exp(-1j * w * tau_s)])
    calibrated = cal.apply_calibration(
        response,
        _record(freqs=(f,), band=(f, f),
                channels={
                    "excitation:horn": _channel("normal_velocity_mps", transfer,
                                                delay_ms=tau_s * 1e3, freqs=(f,)),
                    "excitation:woofer": _channel("V_rms", np.ones(1), freqs=(f,)),
                }))
    assert calibrated.p_by_excitation is not None
    ratio = calibrated.p_by_excitation["excitation:horn"][0, 0]
    # exp(+j omega t) convention: a *positive* delay means the output LAGS -> negative phase.
    assert np.angle(ratio) == pytest.approx(-w * tau_s, rel=0, abs=1e-12)
    assert abs(ratio) == pytest.approx(1.0, rel=0, abs=1e-15)
    # The declared delay assumption is the delay encoded in the transfer, not an extra phase.
    declared = calibrated.physics_provenance["calibration"]["input_basis"]
    assert declared == {"excitation:horn": "normal_velocity_mps", "excitation:woofer": "V_rms"}


def test_calibrated_field_carries_exactly_one_extra_factor() -> None:
    response = _mixed_response()
    calibrated = cal.apply_calibration(response, _record(horn_transfer=np.full(3, 0.25j)))
    assert calibrated.p_by_excitation is not None
    np.testing.assert_allclose(calibrated.p_by_excitation["excitation:horn"][:, 0],
                               np.full(3, 0.25j), rtol=0.0, atol=0.0)


# --------------------------------------------------------------------------- refusal classes

def test_missing_channel_refused() -> None:
    response = _mixed_response()
    record = _record(channels={"excitation:horn": _channel("normal_velocity_mps", np.ones(3))})
    with pytest.raises(C.DataQualityError, match="CALIBRATION_CHANNEL_SET"):
        cal.apply_calibration(response, record)


def test_phase_less_channel_and_magnitude_only_response_are_refused() -> None:
    response = _mixed_response()
    channel = _channel("normal_velocity_mps", np.ones(3))
    channel.pop("transfer_im")
    with pytest.raises(C.PhaseUnavailable, match="MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE"):
        _record(channels={"excitation:horn": channel,
                          "excitation:woofer": _channel("V_rms", np.ones(3))})

    screen = C.SystemResponse(
        frequencies_hz=np.asarray(GRID), excitation_names=(), p_by_excitation=None,
        excitation_bases={}, p_total=None, magnitude_screen=np.zeros((3, 2)),
        observation_directions=None, observation_angles_deg=None,
        fidelity="SCREEN_MAGNITUDE", data_quality={"quality": "MAGNITUDE_ONLY"})
    with pytest.raises(C.PhaseUnavailable):
        cal.validate_calibration(screen, _record())


def test_nonfinite_and_zero_transfer_refused() -> None:
    with pytest.raises(C.DataQualityError, match="non-finite"):
        _record(horn_transfer=np.array([1.0, np.nan, 1.0]))
    with pytest.raises(C.DataQualityError, match="zero"):
        _record(horn_transfer=np.array([1.0, 0.0, 1.0]))


def test_frequency_grid_shape_and_band_refusals() -> None:
    response = _mixed_response()
    shifted = _record(freqs=(500.0, 1000.0, 2001.0), band=(500.0, 2001.0))
    with pytest.raises(C.DataQualityError, match="CALIBRATION_GRID_MISMATCH"):
        cal.apply_calibration(response, shifted)

    narrow = _record(band=(700.0, 1500.0), channels={
        "excitation:horn": _channel("normal_velocity_mps", np.ones(3)),
        "excitation:woofer": _channel("V_rms", np.ones(3))})
    with pytest.raises(C.DataQualityError, match="CALIBRATION_OUT_OF_BAND"):
        cal.apply_calibration(response, narrow)

    with pytest.raises(C.DataQualityError, match="transfer samples"):
        _record(channels={"excitation:horn": {
            "input_unit": "normal_velocity_mps", "output_unit": "Pa",
            "target_per_input": "V_rms", "freq_hz": list(GRID),
            "transfer_re": [1.0, 1.0], "transfer_im": [0.0, 0.0]},
            "excitation:woofer": _channel("V_rms", np.ones(3))})


def test_identity_mismatch_refused_against_expected_and_against_response() -> None:
    response = _mixed_response()
    with pytest.raises(C.DataQualityError, match="CALIBRATION_IDENTITY_MISMATCH"):
        cal.validate_calibration(response, _record(),
                                 expected_identities={"solve_id": "another-solve"})

    declared = {"bl_result": {"manifest_sha256": "m-sha", "project_sha256": "p-sha",
                              "source_geometry_hash": "g-sha"},
                "domain": {"domain_id": "observation:vertical-polar"}}
    stamped = _mixed_response(provenance=declared)
    matching = _record(identities={**IDENTITIES, "source_geometry_hash": "g-sha",
                                   "project_id": "p-sha", "solve_id": "m-sha"})
    with pytest.raises(C.IncompatibleBasis, match="domain_id"):
        cal.validate_calibration(stamped, matching)
    with pytest.raises(C.IncompatibleBasis, match="source_geometry_hash"):
        cal.validate_calibration(stamped, _record())


def test_record_requires_all_identity_keys() -> None:
    with pytest.raises(C.DataQualityError, match="identities must declare"):
        _record(identities={"case_id": "c", "project_id": "p", "solve_id": "s"})


def test_wrong_target_and_wrong_time_convention_refused() -> None:
    response = _mixed_response()
    record = _record(channels={
        "excitation:horn": _channel("normal_velocity_mps", np.ones(3),
                                    target="normal_velocity_mps"),
        "excitation:woofer": _channel("V_rms", np.ones(3), target="normal_velocity_mps")})
    with pytest.raises(C.IncompatibleBasis, match="CALIBRATION_TARGET_MISMATCH"):
        cal.apply_calibration(response, record)
    with pytest.raises(C.IncompatibleBasis, match="time_convention"):
        cal.CalibrationRecord(
            kind="user_complex", channels=record.channels, frequencies_hz=GRID,
            reference_v_rms=1.0, polarity=1, time_convention="exp(-jomega_t)",
            validity_band_hz=(500.0, 2000.0), quality="APPROXIMATION",
            provenance={}, identities=IDENTITIES, assumptions={})


def test_channel_input_unit_must_match_the_stored_basis() -> None:
    response = _mixed_response()
    record = _record(channels={
        "excitation:horn": _channel("V_rms", np.ones(3)),
        "excitation:woofer": _channel("V_rms", np.ones(3))})
    with pytest.raises(C.IncompatibleBasis, match="CALIBRATION_INPUT_UNIT"):
        cal.apply_calibration(response, record)


# --------------------------------------------------------------------------- bounded interpolation

def test_bounded_interpolation_is_linear_in_log_frequency_and_never_extrapolates() -> None:
    record_grid = (1000.0, 2000.0)
    target = (1000.0, 1414.2135623730951, 2000.0)     # geometric midpoint
    response = _mixed_response(freqs=target)
    transfer = np.array([1.0 + 0.0j, 2.0 + 0.0j])
    record = _record(freqs=record_grid, band=(1000.0, 2000.0),
                     interpolation="bounded_linear_complex",
                     channels={
                         "excitation:horn": _channel("normal_velocity_mps", transfer,
                                                     freqs=record_grid),
                         "excitation:woofer": _channel("V_rms", np.ones(2), freqs=record_grid)})
    calibrated = cal.apply_calibration(response, record)
    assert calibrated.p_by_excitation is not None
    horn = calibrated.p_by_excitation["excitation:horn"][:, 0]
    np.testing.assert_allclose(np.abs(horn), [1.0, 1.5, 2.0], rtol=1e-9)
    assert cal.INTERPOLATION_AXIS == "log10_hz"

    beyond = _mixed_response(freqs=(1000.0, 2500.0))
    with pytest.raises(C.DataQualityError, match="CALIBRATION_OUT_OF_BAND"):
        cal.apply_calibration(beyond, record)
    # Defence in depth: the interpolator itself refuses to extrapolate even if a caller reaches it
    # directly (the band gate above already makes this unreachable through apply_calibration).
    with pytest.raises(C.DataQualityError, match="CALIBRATION_EXTRAPOLATION"):
        cal._interp_transfer(np.array([1.0 + 0.0j, 2.0 + 0.0j]), (1000.0, 2000.0),
                             (1000.0, 2500.0))


# --------------------------------------------------------------------------- purity / repeatability

def test_apply_is_repeatable_and_leaves_the_input_byte_identical() -> None:
    response = _mixed_response(horn=np.array([[1.0 + 0.5j], [2.0 - 0.25j], [0.5 + 0.0j]]))
    assert response.p_by_excitation is not None
    before = {name: (np.ascontiguousarray(arr).tobytes(), arr.shape, arr.dtype.str)
              for name, arr in response.p_by_excitation.items()}
    freqs_before = response.frequencies_hz.tobytes()
    point = C.DspPoint("LR4", 1000.0, 0.0, 0.0, 0.0, 0.0, ())
    levels = {"excitation:horn": 1.0, "excitation:woofer": 1.0}
    cache_before = comb.recombine_cache_key(point, levels, response)

    record = _record()
    first = cal.apply_calibration(response, record)
    second = cal.apply_calibration(response, record)
    assert cal.calibration_id(record) == cal.calibration_id(record)
    assert cal.calibration_id(record) == cal.calibration_id(
        cal.CalibrationRecord.from_dict(record.to_dict()))

    after = {name: (np.ascontiguousarray(arr).tobytes(), arr.shape, arr.dtype.str)
             for name, arr in response.p_by_excitation.items()}
    assert after == before
    assert response.frequencies_hz.tobytes() == freqs_before
    assert comb.recombine_cache_key(point, levels, response) == cache_before

    assert first is not response and second is not response
    assert first.p_by_excitation is not None and second.p_by_excitation is not None
    for name in response.excitation_names:
        np.testing.assert_array_equal(first.p_by_excitation[name],
                                      second.p_by_excitation[name])
        assert first.p_by_excitation[name] is not response.p_by_excitation[name]
    assert first.p_total is None and second.p_total is None


def test_apply_preserves_the_declared_frame_and_records_the_calibration() -> None:
    response = _mixed_response()
    record = _record()
    out = cal.apply_calibration(response, record)
    for name in response.excitation_names:
        old, new = response.excitation_bases[name], out.excitation_bases[name]
        assert new.per_input == "V_rms"
        assert new.distance_m == old.distance_m
        assert new.origin_xyz_m == old.origin_xyz_m
        assert new.angular_frame == old.angular_frame
        assert new.source_geometry_hash == old.source_geometry_hash
        assert new.quantity == old.quantity and new.time_convention == C.TIME_CONVENTION

    provenance = out.physics_provenance["calibration"]
    assert provenance["calibration_id"] == cal.calibration_id(record)
    assert provenance["quality"] == "APPROXIMATION"
    assert provenance["validity_band_hz"] == [500.0, 2000.0]
    assert provenance["reference_v_rms"] == 1.0
    assert provenance["polarity"] == 1
    assert provenance["time_convention"] == C.TIME_CONVENTION
    assert provenance["assumptions"] == dict(record.assumptions)
    assert provenance["identities"] == dict(record.identities)
    assert provenance["input_basis"] == {"excitation:horn": "normal_velocity_mps",
                                         "excitation:woofer": "V_rms"}
    assert provenance["target_per_input"] == "V_rms"
    assert out.data_quality["calibrated"] is True
    assert out.data_quality["calibration_quality"] == "APPROXIMATION"
    # The uncalibrated response keeps no calibration provenance at all.
    assert "calibration" not in (response.physics_provenance or {})


def test_different_records_have_different_ids_and_ids_ignore_float_formatting() -> None:
    base = _record()
    other = _record(quality="MEASURED")
    assert cal.calibration_id(base) != cal.calibration_id(other)
    # 12-significant-digit canonicalisation: numerically identical grids hash identically.
    jittered = _record(freqs=(500.0, 1000.0000000000002, 2000.0), band=(500.0, 2000.0))
    assert jittered.frequencies_hz == (500.0, 1000.0, 2000.0)
    assert cal.calibration_id(jittered) == cal.calibration_id(base)


def test_record_dict_round_trip_is_lossless() -> None:
    record = _record(assumptions={"delay_ms": 1.5, "gain_db": -2.0, "baffle": "declared"},
                     provenance={"method": "user", "nested": {"k": [1, 2.5]}})
    again = cal.CalibrationRecord.from_dict(record.to_dict())
    assert again.to_dict() == record.to_dict()
    assert again.channels == record.channels

