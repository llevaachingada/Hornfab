"""Driver-informed bridge + real Boundary Lab fixture tests (Lane A, 2026-11-30).

Three things are proved here that no other test can:

(a) a **calibrated** response whose channels all share one per-input unit sums through
    :func:`hornlab_search.system.combine.combine` with shared bases;
(b) the same pair **uncalibrated** is still refused, and the historical nominal per-input sum
    stays labelled nominal and unusable as a physical result;
(c) the nominal fallback (``reference._nominal_sum``) is reachable only from the uncalibrated
    reader path, never from a calibrated input.

The bridge arithmetic is checked against ``drive()``'s own complex on-axis pressure, so the
conversion is proved to happen exactly once (no second conjugation, no ``sqrt(2)``, no second
1/r factor).
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Mapping

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.compare.hornfab_side import accel_to_canonical  # noqa: E402
from hornlab_search.constants import C_AIR, REF_P, RHO_AIR  # noqa: E402
from hornlab_search.driver import CompressionDriver, drive  # noqa: E402
from hornlab_search.system import calibration as cal  # noqa: E402
from hornlab_search.system import combine as comb  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import reference as ref  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as R  # noqa: E402
from hornlab_search.types import Response  # noqa: E402

BL_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"
DOMAIN = "observation:horizontal-polar"

DRIVER = CompressionDriver.from_dict(
    {"name": "synthetic-hf", "re_ohm": 6.0, "sd_cm2": 44.0, "mmd_g": 2.5, "fs_hz": 500.0,
     "qms": 4.0, "bl_tm": 16.0})


# --------------------------------------------------------------------------- synthetic horn

def _horn_response(freqs, *, area_full=1.0e-3, distance_m=2.0) -> Response:
    """Deterministic HornFab-shaped Response: a monopole at ``distance_m`` from the throat."""
    f = np.asarray(freqs, dtype=np.float64)
    ang = np.linspace(-90.0, 90.0, 73)
    radius = float(distance_m)
    p_axis = RHO_AIR * area_full / (4.0 * math.pi * radius)
    p = np.full((f.size, ang.size), 1e-9 + 0j)
    p[:, 36] = p_axis
    spl = 20.0 * np.log10(np.abs(p) / REF_P)
    meta = {"physical_tag_areas_m2": {"1": 0.1, "2": area_full / 4.0}, "quadrants": "1",
            "distance_m": radius}
    return Response(freqs_hz=f, h_angles_deg=ang, v_angles_deg=ang, spl_h_db=spl, spl_v_db=spl,
                    balloon_dirs=None, spl_balloon_db=None,
                    z_throat=np.full(f.shape, 1.0 - 0.4j, dtype=complex),
                    p_h=p, p_v=p, meta=meta)


def _synthetic_response(freqs, *, horn_field=None, woofer_field=None,
                        distance_m=2.0) -> C.SystemResponse:
    """Two-channel response: horn Pa per 1 m/s, woofer Pa per 2.83 V, one shared frame."""
    f = np.asarray(freqs, dtype=np.float64)
    horn = (np.full((f.size, 1), 1e-3 + 0.0j) if horn_field is None
            else np.asarray(horn_field, dtype=np.complex128).reshape(f.size, -1))
    woofer = (np.full((f.size, 1), 2e-3 + 0.0j) if woofer_field is None
              else np.asarray(woofer_field, dtype=np.complex128).reshape(f.size, -1))
    basis = dict(distance_m=distance_m, origin_xyz_m=(0.0, 0.0, 0.0),
                 angular_frame="cartesian_dirs", source_geometry_hash="geom-1")
    return C.SystemResponse(
        frequencies_hz=f,
        excitation_names=("excitation:horn", "excitation:woofer"),
        p_by_excitation={"excitation:horn": horn, "excitation:woofer": woofer},
        excitation_bases={
            "excitation:horn": C.SourceBasis(per_input="normal_velocity_mps", **basis),
            "excitation:woofer": C.SourceBasis(per_input="V_rms", **basis),
        },
        p_total=None, magnitude_screen=None, observation_directions=None,
        observation_angles_deg=None, fidelity="SCREEN_COMPLEX_APPROX",
        physics_provenance={}, data_quality={"quality": "EXACT_COMPLEX"},
    )


IDENTITIES = {
    "case_id": "synthetic-case",
    "project_id": "synthetic-project",
    "solve_id": "synthetic-solve",
    "source_geometry_hash": "geom-1",
    "domain_id": DOMAIN,
}


def _drive_result(freqs, *, volts=2.83, velocity=None, response=None) -> dict[str, Any]:
    if response is None:
        response = _horn_response(freqs)
    out = drive(DRIVER, response, volts_rms=volts, ref_distance_m=float(
        (response.meta or {}).get("distance_m", 1.0)))
    if velocity is not None:
        velocity = np.asarray(velocity, dtype=np.complex128)
        out["throat_velocity_mps_complex"] = velocity
        out["throat_velocity_mps"] = np.abs(velocity)
    return out


# --------------------------------------------------------------------------- bridge arithmetic

def test_bridge_converts_once_and_matches_drive_complex_pressure() -> None:
    freqs = np.array([500.0, 800.0, 1200.0])
    horn = _horn_response(freqs, distance_m=2.0)
    out = _drive_result(freqs, response=horn)          # ref_distance_m == stored distance
    h_v = accel_to_canonical(np.asarray(horn.p_h)[:, horn.axis_index], freqs)

    response = _synthetic_response(freqs, horn_field=h_v)
    record = cal.driver_informed_record(
        drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name, response=response,
        validity_band_hz=(500.0, 1200.0),
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83, "coupling_assumptions": out["coupling_assumptions"]},
        identities=IDENTITIES)

    calibrated = cal.apply_calibration(response, record)
    assert calibrated.p_by_excitation is not None
    # Pa/(m/s) * (m/s)/V == Pa/V, and that is exactly drive()'s complex on-axis pressure per volt.
    np.testing.assert_allclose(calibrated.p_by_excitation["excitation:horn"][:, 0],
                               np.asarray(out["p_axis_pa"], dtype=complex) / out["volts_rms"],
                               rtol=1e-12, atol=0.0)
    # The magnitude path agrees with the complex path (one conversion, no hidden peak factor).
    np.testing.assert_allclose(
        np.abs(calibrated.p_by_excitation["excitation:horn"][:, 0]) * out["volts_rms"],
        REF_P * 10.0 ** (np.asarray(out["spl_onaxis_db"]) / 20.0), rtol=1e-12)
    assert record.kind == "driver_informed"
    assert record.channels["excitation:horn"]["input_unit"] == "normal_velocity_mps"
    # The woofer is rescaled from Pa per 2.83 V to Pa per 1 V, not left at 2.83 V.
    np.testing.assert_allclose(record.channels["excitation:woofer"]["transfer_re"],
                               np.full(3, 1.0 / 2.83))
    assert calibrated.p_by_excitation["excitation:woofer"][0, 0] == pytest.approx(
        2e-3 / 2.83, rel=1e-15)


def test_standalone_impedance_on_an_installed_field_is_labelled_an_approximation() -> None:
    freqs = np.array([500.0, 1000.0])
    out = _drive_result(freqs)
    response = _synthetic_response(freqs)
    response = C.SystemResponse(
        **{**{f: getattr(response, f) for f in response.__dataclass_fields__},
           "fidelity": "INSTALLED_EXTERIOR_BEM"})
    standalone = cal.driver_informed_record(
        drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name, response=response,
        validity_band_hz=(500.0, 1000.0),
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83},
        identities=IDENTITIES)
    assert standalone.quality == "APPROXIMATION"
    assert "APPROXIMATION" in standalone.assumptions["standalone_horn_impedance_on_installed_field"]
    assert standalone.assumptions["display_reference_v"] == 2.83
    assert standalone.reference_v_rms == 1.0

    in_situ = cal.driver_informed_record(
        drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name, response=response,
        validity_band_hz=(500.0, 1000.0),
        provenance={"impedance_provenance": "measured_in_situ",
                    "voltage_reference_v": 2.83},
        identities=IDENTITIES)
    assert in_situ.quality == "DRIVER_INFORMED"
    assert "standalone_horn_impedance_on_installed_field" not in in_situ.assumptions


def test_bounded_interpolation_record_states_the_axis_and_refuses_out_of_band() -> None:
    horn_freqs = np.array([500.0, 1000.0, 2000.0])
    out = _drive_result(horn_freqs)
    target = np.array([500.0, 778.0, 1000.0, 1600.0, 2000.0])
    response = _synthetic_response(target)
    record = cal.driver_informed_record(
        drive_result=out, frequencies_hz=horn_freqs, driver_id=DRIVER.name, response=response,
        validity_band_hz=(500.0, 2000.0),
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83, "interpolation": "bounded_linear_complex"},
        identities=IDENTITIES)
    assert record.interpolation == "bounded_linear_complex"
    assert "log10_hz" in record.assumptions["interpolation"]
    calibrated = cal.apply_calibration(response, record)
    assert calibrated.p_by_excitation is not None
    assert np.all(np.isfinite(calibrated.p_by_excitation["excitation:horn"]))

    # Exact mode with two different grids is refused, never silently resampled.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_GRID_MISMATCH"):
        cal.driver_informed_record(
            drive_result=out, frequencies_hz=horn_freqs, driver_id=DRIVER.name,
            response=response, validity_band_hz=(500.0, 2000.0),
            provenance={"impedance_provenance": "standalone_isolated_horn",
                        "voltage_reference_v": 2.83},
            identities=IDENTITIES)


# --------------------------------------------------------------------------- bridge refusals

def test_bridge_refuses_missing_complex_velocity() -> None:
    freqs = np.array([500.0, 1000.0])
    out = _drive_result(freqs)
    out.pop("throat_velocity_mps_complex")
    with pytest.raises(C.PhaseUnavailable, match="MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE"):
        cal.driver_informed_record(
            drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name,
            response=_synthetic_response(freqs), validity_band_hz=(500.0, 1000.0),
            provenance={"voltage_reference_v": 2.83}, identities=IDENTITIES)


def test_bridge_refuses_complex_magnitude_parity_failure() -> None:
    freqs = np.array([500.0, 1000.0])
    out = _drive_result(freqs)
    vt = np.asarray(out["throat_velocity_mps_complex"], dtype=complex)
    out["throat_velocity_mps"] = np.abs(vt) * 1.01          # 1 % disagreement
    with pytest.raises(C.DataQualityError, match="THROAT_VELOCITY_PARITY"):
        cal.driver_informed_record(
            drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name,
            response=_synthetic_response(freqs), validity_band_hz=(500.0, 1000.0),
            provenance={"voltage_reference_v": 2.83}, identities=IDENTITIES)


def test_bridge_refuses_an_undeclared_voltage_reference() -> None:
    freqs = np.array([500.0, 1000.0])
    out = _drive_result(freqs)
    with pytest.raises(C.DataQualityError, match="CALIBRATION_REFERENCE_UNKNOWN"):
        cal.driver_informed_record(
            drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name,
            response=_synthetic_response(freqs), validity_band_hz=(500.0, 1000.0),
            provenance={"impedance_provenance": "standalone_isolated_horn"},
            identities=IDENTITIES)


def test_bridge_refuses_an_ambiguous_velocity_channel_and_a_wrong_convention() -> None:
    freqs = np.array([500.0, 1000.0])
    out = _drive_result(freqs)
    response = _synthetic_response(freqs)
    both_velocity = C.SystemResponse(
        frequencies_hz=response.frequencies_hz,
        excitation_names=response.excitation_names,
        p_by_excitation=response.p_by_excitation,
        excitation_bases={
            "excitation:horn": response.excitation_bases["excitation:horn"],
            "excitation:woofer": C.SourceBasis(
                per_input="normal_velocity_mps",
                distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
                angular_frame="cartesian_dirs", source_geometry_hash="geom-1"),
        },
        p_total=None, magnitude_screen=None, observation_directions=None,
        observation_angles_deg=None, fidelity="SCREEN_COMPLEX_APPROX",
        physics_provenance={}, data_quality={"quality": "EXACT_COMPLEX"})
    with pytest.raises(C.DataQualityError, match="CALIBRATION_VELOCITY_CHANNEL_AMBIGUOUS"):
        cal.driver_informed_record(
            drive_result=out, frequencies_hz=freqs, driver_id=DRIVER.name,
            response=both_velocity, validity_band_hz=(500.0, 1000.0),
            provenance={"voltage_reference_v": 2.83}, identities=IDENTITIES)

    wrong = dict(out)
    wrong["coupling_assumptions"] = {**out["coupling_assumptions"],
                                     "time_convention": "exp(-j w t), rms"}
    with pytest.raises(C.IncompatibleBasis, match="time convention"):
        cal.driver_informed_record(
            drive_result=wrong, frequencies_hz=freqs, driver_id=DRIVER.name,
            response=response, validity_band_hz=(500.0, 1000.0),
            provenance={"voltage_reference_v": 2.83}, identities=IDENTITIES)


# --------------------------------------------------------------------------- real BL fixture

def _copy(tmp_path: Path) -> Path:
    target = tmp_path / "reference_run"
    shutil.copytree(BL_FIXTURE, target)
    return target


def _mutate_json(path: Path, mutate: Callable[[dict[str, Any]], object]) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    mutate(payload)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _mixed_result(tmp_path: Path) -> R.BLHeadlessResult:
    """The real fixture with the *woofer* port switched to voltage: the real mixed-unit case.

    The horn stays ``normal_velocity_mps`` (it is the channel a throat velocity can convert); the
    woofer becomes ``V_rms`` at Boundary Lab's 2.83 V reference.
    """
    root = _copy(tmp_path)
    _mutate_json(root / "compiled-system.json",
                 lambda payload: payload["excitation_ports"][0].__setitem__("kind", "voltage"))
    return R.read_bl_headless_result(root)


def _set_reference_voltage(root: Path, values: Mapping[int, float]) -> None:
    """Write ``diagnostics.transducer_reference_voltage_v`` the way Boundary Lab does."""
    for index, value in values.items():
        path = root / "frequencies" / f"{index:06d}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.setdefault("diagnostics", {})["transducer_reference_voltage_v"] = value
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _mixed_result_with_reference(tmp_path: Path,
                                 values: Mapping[int, float] | None) -> R.BLHeadlessResult:
    root = _copy(tmp_path)
    _mutate_json(root / "compiled-system.json",
                 lambda payload: payload["excitation_ports"][0].__setitem__("kind", "voltage"))
    if values:
        _set_reference_voltage(root, values)
    return R.read_bl_headless_result(root)


def _bridge_record(response: C.SystemResponse, result: R.BLHeadlessResult, *,
                   provenance: Mapping[str, Any]) -> cal.CalibrationRecord:
    freqs = np.asarray(result.frequencies_hz, dtype=float)
    vt = np.full(freqs.size, 1.0 + 0.0j)
    return cal.driver_informed_record(
        drive_result={"freqs_hz": freqs, "volts_rms": 1.0,
                      "throat_velocity_mps_complex": vt,
                      "throat_velocity_mps": np.abs(vt),
                      "coupling_assumptions": {"time_convention": "exp(+j w t), rms"}},
        frequencies_hz=freqs, driver_id="fixture-driver", response=response,
        validity_band_hz=(float(freqs.min()), float(freqs.max())),
        provenance=dict(provenance),
        identities={"case_id": "bl-fixture", "project_id": result.provenance.project_sha256,
                    "solve_id": result.provenance.manifest_sha256,
                    "source_geometry_hash": result.provenance.source_geometry_hash,
                    "domain_id": DOMAIN})


def test_bridge_uses_the_artifact_reference_without_a_caller_value(tmp_path: Path) -> None:
    """The value BL already records is the default: no caller may have to hand-parse raw JSON."""
    result = _mixed_result_with_reference(tmp_path, {0: 2.83, 1: 2.83})
    assert result.data_quality["transducer_reference_voltage_v"] == pytest.approx(2.83)
    assert result.data_quality["transducer_reference_voltage_v_status"] == "consistent"
    assert result.data_quality["transducer_reference_voltage_v_by_frequency"] == [2.83, 2.83]
    assert "transducer_reference_voltage_v" in result.data_quality["transducer_reference_voltage_v_source"]

    response = R.to_system_response(result, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    record = _bridge_record(response, result, provenance={
        "impedance_provenance": "standalone_isolated_horn"})

    assert record.channels["excitation:woofer"]["transfer_re"] == pytest.approx(
        [1.0 / 2.83, 1.0 / 2.83], rel=1e-12)
    assert record.assumptions["channel_reference_v"] == {"excitation:woofer": 2.83}
    assert record.assumptions["channel_reference_v_source"]["excitation:woofer"].startswith(
        "artifact:")
    assert record.assumptions["display_reference_v"] == 2.83
    assert record.reference_v_rms == 1.0


def test_bridge_refuses_missing_partial_or_inconsistent_artifact_reference(
        tmp_path: Path) -> None:
    absent = _mixed_result_with_reference(tmp_path / "absent", None)
    assert absent.data_quality["transducer_reference_voltage_v"] is None
    assert absent.data_quality["transducer_reference_voltage_v_status"] == "absent"
    response = R.to_system_response(absent, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    with pytest.raises(C.DataQualityError, match="CALIBRATION_REFERENCE_UNKNOWN"):
        _bridge_record(response, absent, provenance={"impedance_provenance": "standalone"})

    partial = _mixed_result_with_reference(tmp_path / "partial", {0: 2.83})
    assert partial.data_quality["transducer_reference_voltage_v_status"] == "partial"
    assert partial.data_quality["transducer_reference_voltage_v"] is None
    response = R.to_system_response(partial, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    with pytest.raises(C.DataQualityError, match="CALIBRATION_REFERENCE_INCONSISTENT"):
        _bridge_record(response, partial, provenance={
            "impedance_provenance": "standalone", "voltage_reference_v": 2.83})

    inconsistent = _mixed_result_with_reference(tmp_path / "inconsistent", {0: 2.83, 1: 4.0})
    assert inconsistent.data_quality["transducer_reference_voltage_v_status"] == "inconsistent"
    response = R.to_system_response(inconsistent, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    with pytest.raises(C.DataQualityError, match="CALIBRATION_REFERENCE_INCONSISTENT"):
        _bridge_record(response, inconsistent, provenance={
            "impedance_provenance": "standalone", "voltage_reference_v": 2.83})


def test_bridge_refuses_a_conflicting_explicit_reference(tmp_path: Path) -> None:
    result = _mixed_result_with_reference(tmp_path, {0: 2.83, 1: 2.83})
    response = R.to_system_response(result, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")

    with pytest.raises(C.DataQualityError, match="CALIBRATION_REFERENCE_CONFLICT"):
        _bridge_record(response, result, provenance={
            "impedance_provenance": "standalone", "voltage_reference_v": 1.0})

    confirmed = _bridge_record(response, result, provenance={
        "impedance_provenance": "standalone", "voltage_reference_v": 2.83})
    assert confirmed.assumptions["channel_reference_v_source"] == {
        "excitation:woofer": "caller_provenance"}
    assert confirmed.channels["excitation:woofer"]["transfer_re"] == pytest.approx(
        [1.0 / 2.83, 1.0 / 2.83], rel=1e-12)


def test_real_fixture_mixed_pair_is_refused_until_calibrated(tmp_path: Path) -> None:
    result = _mixed_result(tmp_path)
    response = R.to_system_response(result, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    assert {b.per_input for b in response.excitation_bases.values()} == {
        "normal_velocity_mps", "V_rms"}
    bank = {"excitation:horn": np.ones(result.frequencies_hz.size),
            "excitation:woofer": np.ones(result.frequencies_hz.size)}
    levels = {"excitation:horn": 1.0, "excitation:woofer": 1.0}

    with pytest.raises(C.IncompatibleBasis, match="per_input"):
        comb.combine(response, bank, levels)

    # A synthetic but self-consistent drive: one unit of throat velocity per volt.
    freqs = np.asarray(result.frequencies_hz, dtype=float)
    vt = np.full(freqs.size, 1.0 + 0.0j)
    drive_result = {"freqs_hz": freqs, "volts_rms": 1.0,
                    "throat_velocity_mps_complex": vt,
                    "throat_velocity_mps": np.abs(vt),
                    "coupling_assumptions": {"time_convention": "exp(+j w t), rms"}}
    identities = {"case_id": "bl-fixture", "project_id": result.provenance.project_sha256,
                  "solve_id": result.provenance.manifest_sha256,
                  "source_geometry_hash": result.provenance.source_geometry_hash,
                  "domain_id": DOMAIN}
    record = cal.driver_informed_record(
        drive_result=drive_result, frequencies_hz=freqs, driver_id="fixture-driver",
        response=response, validity_band_hz=(float(freqs.min()), float(freqs.max())),
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83, "assumptions": {"interpolation": "synthetic"}},
        identities=identities)

    calibrated = cal.apply_calibration(response, record)
    # (a) the calibrated pair sums through combine with shared bases.
    summed = comb.combine(calibrated, bank, levels)
    assert summed.p_total is not None
    assert {b.per_input for b in summed.excitation_bases.values()} == {"V_rms"}
    assert summed.excitation_bases["excitation:horn"].distance_m == \
        response.excitation_bases["excitation:horn"].distance_m
    assert summed.excitation_bases["excitation:horn"].origin_xyz_m == \
        response.excitation_bases["excitation:horn"].origin_xyz_m
    assert summed.excitation_bases["excitation:horn"].angular_frame == \
        response.excitation_bases["excitation:horn"].angular_frame
    assert summed.excitation_bases["excitation:horn"].source_geometry_hash == \
        response.excitation_bases["excitation:horn"].source_geometry_hash
    # Every pair is now compatible by value (the frame was always shared).
    ok, reason = (calibrated.excitation_bases["excitation:horn"]
                  .compatible_for_sum_with(calibrated.excitation_bases["excitation:woofer"]))
    assert ok is True, reason


def test_b_level_nominal_fallback_is_refused_and_calibration_never_reaches_it(
        tmp_path: Path) -> None:
    result = _mixed_result(tmp_path)
    column = ref.dsp_preset_columns((1000.0,))[0]

    # (b) the uncalibrated reader path falls back and labels the sum nominal ...
    nominal = ref.recompose_preset(result, DOMAIN, column)
    assert nominal.shared_sensitivity_reference is False
    assert nominal.basis_label == ref.SUM_BASIS_NOMINAL
    assert nominal.usable_as_physical is False
    assert "V_rms" in str(nominal.refusal_reason)
    assert "normal_velocity" in str(nominal.refusal_reason)
    # ... and that nominal sum can never be promoted to a physical result.
    with pytest.raises(ref.ReferenceError, match="REFERENCE_SUM_NOT_PHYSICAL"):
        ref.require_shared_sensitivity(nominal)

    # (c) the calibrated adapter cannot reach the nominal fallback: it never calls recompose_preset
    # (structural), and a calibrated pair produces a shared-basis sum that passes the same gate.
    source = Path(cal.__file__).read_text(encoding="utf-8")
    assert "recompose_preset" not in source and "_nominal_sum" not in source

    response = R.to_system_response(result, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    freqs = np.asarray(result.frequencies_hz, dtype=float)
    vt = np.full(freqs.size, 0.5 + 0.0j)
    record = cal.driver_informed_record(
        drive_result={"freqs_hz": freqs, "volts_rms": 1.0,
                      "throat_velocity_mps_complex": vt,
                      "throat_velocity_mps": np.abs(vt),
                      "coupling_assumptions": {"time_convention": "exp(+j w t), rms"}},
        frequencies_hz=freqs, driver_id="fixture-driver", response=response,
        validity_band_hz=(100.0, 200.0),
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83},
        identities={"case_id": "bl-fixture", "project_id": result.provenance.project_sha256,
                    "solve_id": result.provenance.manifest_sha256,
                    "source_geometry_hash": result.provenance.source_geometry_hash,
                    "domain_id": DOMAIN})
    calibrated = cal.apply_calibration(response, record)
    total = comb.combine(calibrated,
                         {"excitation:horn": np.ones(2), "excitation:woofer": np.ones(2)},
                         {"excitation:horn": 1.0, "excitation:woofer": 1.0}).p_total
    assert total is not None
    physical = ref.PresetSum(
        preset="calibrated", domain_id=DOMAIN, point=column.point,
        total_pa=np.asarray(total, dtype=np.complex128),
        per_input_by_excitation={"excitation:horn": "V_rms", "excitation:woofer": "V_rms"},
        shared_sensitivity_reference=True, refusal_reason=None)
    assert physical.basis_label == ref.SUM_BASIS_SHARED
    assert ref.require_shared_sensitivity(physical) is physical
    assert physical.usable_as_physical is True


def test_calibration_applies_no_extra_spatial_phase(tmp_path: Path) -> None:
    """Same-unit fixture (both ports normal velocity): an identity calibration changes nothing."""
    result = R.read_bl_headless_result(BL_FIXTURE)
    response = R.to_system_response(result, DOMAIN, fidelity="INSTALLED_EXTERIOR_BEM")
    bank = {"excitation:horn": np.ones(2), "excitation:woofer": np.ones(2)}
    levels = {"excitation:horn": 1.0, "excitation:woofer": 1.0}
    raw = comb.combine(response, bank, levels).p_total

    freqs = tuple(float(v) for v in result.frequencies_hz)
    channels = {
        name: {"input_unit": "normal_velocity_mps", "output_unit": "Pa",
               "target_per_input": "normal_velocity_mps", "freq_hz": list(freqs),
               "transfer_re": [1.0, 1.0], "transfer_im": [0.0, 0.0],
               "delay_ms": 0.0, "gain_db": 0.0}
        for name in response.excitation_names}
    record = cal.CalibrationRecord(
        kind="user_complex", channels=channels, frequencies_hz=freqs, reference_v_rms=1.0,
        polarity=1, time_convention=C.TIME_CONVENTION, validity_band_hz=(100.0, 200.0),
        quality="MEASURED", provenance={"method": "identity"},
        identities={"case_id": "bl-fixture", "project_id": result.provenance.project_sha256,
                    "solve_id": result.provenance.manifest_sha256,
                    "source_geometry_hash": result.provenance.source_geometry_hash,
                    "domain_id": DOMAIN},
        assumptions={"delay_ms": 0.0, "gain_db": 0.0})
    calibrated = cal.apply_calibration(response, record, target_per_input="normal_velocity_mps")
    out = comb.combine(calibrated, bank, levels).p_total
    assert out is not None and raw is not None
    # Unit transfer on both channels: identical complex total, no exp(-jkr) and no rms factor.
    np.testing.assert_array_equal(out, raw)


def test_bl_reader_guard_and_combiner_agree_on_the_value_level_frame() -> None:
    result = R.read_bl_headless_result(BL_FIXTURE)
    fields = result.fields_for(DOMAIN)
    assert R.require_shared_sensitivity_reference(fields) == "normal_velocity_mps"
    assert result.assert_shared_sensitivity_reference(DOMAIN) == "normal_velocity_mps"

    from dataclasses import replace
    shifted = replace(fields[1], basis=replace(fields[1].basis, distance_m=3.0))
    with pytest.raises(C.IncompatibleBasis, match="distance"):
        R.require_shared_sensitivity_reference((fields[0], shifted))
