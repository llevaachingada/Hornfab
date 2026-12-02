"""Explicit calibration scenarios, installed-asset identity and scenario sensitivity (Lane A).

The 2026-12-01 adversarial correction found that the demo's single synthetic-driver record was
being read as if it established a system result. These tests pin the *additive* correction:

* every scenario label is user-visible, survives ``to_dict``/``from_dict`` and participates in
  ``calibration_id``; a legacy record (``scenario is None``) keeps its exact payload and id;
* ``RAW`` refuses a coherent sum and is never a record;
* the geometry/unit-normalized sandbox admits only one declared constant complex coefficient per
  channel and never claims an absolute SPL;
* a standalone horn impedance may not be applied to an installed asset with a different declared
  identity, and "no evidence" is a refusal, not a match;
* the sensitivity helper is deterministic, finite, refuses phase-less input and only ever emits
  relative levels with an explicit "2.83 V is not 1 W" note;
* the input ``SystemResponse`` arrays, bases and provenance are byte-identical after every path.

Offline and hermetic: synthetic float64 arrays, no solver, no mesh, no GPU, no case directory.
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.system import calibration as cal  # noqa: E402
from hornlab_search.system import combine as comb  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402

GRID = (500.0, 800.0, 1250.0, 2000.0)
BAND = (500.0, 2000.0)
BANDS = ((500.0, 800.0), (800.0, 1250.0), (1250.0, 2000.0))
IDENTITIES = {
    "case_id": "case-1",
    "project_id": "proj-1",
    "solve_id": "solve-1",
    "source_geometry_hash": "geom-1",
    "domain_id": "observation:horizontal-polar",
}
#: Identities consistent with the installed BL provenance used by the identity tests below.
INSTALLED_IDENTITIES = {
    "case_id": "case-1",
    "project_id": "proj-installed",
    "solve_id": "solve-installed",
    "source_geometry_hash": "geom-installed",
    "domain_id": "observation:horizontal-polar",
}


# --------------------------------------------------------------------------- fixtures

def _basis(per_input: str, geometry: str = "geom-1") -> C.SourceBasis:
    return C.SourceBasis(per_input=per_input, distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
                         angular_frame="cartesian_dirs", source_geometry_hash=geometry)


def _mixed_response(freqs=GRID, *, horn=None, woofer=None, geometry: str = "geom-1",
                    provenance: dict[str, Any] | None = None,
                    fidelity: str = "INSTALLED_EXTERIOR_BEM") -> C.SystemResponse:
    """Pa per 1 m/s (horn) next to Pa per declared voltage (woofer), one shared frame."""
    f = np.asarray(freqs, dtype=np.float64)
    horn_arr = (np.full((f.size, 1), 1e-3 + 0.0j) if horn is None
                else np.asarray(horn, dtype=np.complex128).reshape(f.size, -1))
    woofer_arr = (np.full((f.size, 2), 2e-3 + 0.0j) if woofer is None
                  else np.asarray(woofer, dtype=np.complex128).reshape(f.size, -1))
    return C.SystemResponse(
        frequencies_hz=f,
        excitation_names=("excitation:horn", "excitation:woofer"),
        p_by_excitation={"excitation:horn": horn_arr, "excitation:woofer": woofer_arr},
        excitation_bases={"excitation:horn": _basis("normal_velocity_mps", geometry),
                          "excitation:woofer": _basis("V_rms", geometry)},
        p_total=None,
        magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]),
        observation_angles_deg=None,
        fidelity=fidelity,
        physics_provenance=provenance or {},
        data_quality={"quality": "EXACT_COMPLEX"},
    )


def _channel(input_unit: str, transfer, *, freqs=GRID, target="V_rms",
             delay_ms=0.0, gain_db=0.0) -> dict[str, Any]:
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


def _record(*, freqs=GRID, band=BAND, kind="user_complex", quality="APPROXIMATION",
            scenario=None, horn_transfer=None, woofer_transfer=None,
            assumptions=None, provenance=None, interpolation="exact",
            identities=None) -> cal.CalibrationRecord:
    n = len(freqs)
    horn = np.ones(n) if horn_transfer is None else np.asarray(horn_transfer, dtype=complex)
    woofer = (np.full(n, 1.0 / 2.83) if woofer_transfer is None
              else np.asarray(woofer_transfer, dtype=complex))
    return cal.CalibrationRecord(
        kind=kind,
        channels={"excitation:horn": _channel("normal_velocity_mps", horn, freqs=freqs),
                  "excitation:woofer": _channel("V_rms", woofer, freqs=freqs)},
        frequencies_hz=tuple(freqs),
        reference_v_rms=1.0,
        polarity=1,
        time_convention=C.TIME_CONVENTION,
        validity_band_hz=band,
        quality=quality,
        provenance=provenance or {"method": "test"},
        identities=identities or dict(IDENTITIES),
        assumptions=assumptions or {"delay_ms": 0.0, "gain_db": 0.0},
        interpolation=interpolation,
        scenario=scenario,
    )


def _constant_coefficient(value: complex) -> dict[str, Any]:
    entry = {"re": float(value.real), "im": float(value.imag)}
    return {"excitation:horn": dict(entry), "excitation:woofer": dict(entry)}


def _record_for_scenario(scenario: str) -> cal.CalibrationRecord:
    """A minimal legal record for each record scenario (the round-trip fixture)."""
    if scenario == "GEOMETRY_NORMALIZED":
        return cal.unit_normalized_record(
            response=_mixed_response(), coefficient=0.5 - 0.25j, identities=IDENTITIES,
            validity_band_hz=BAND, description="unit test coefficient")
    quality = {"SYNTHETIC_DRIVER_SCENARIO": "APPROXIMATION",
               "REAL_DRIVER_INFORMED": "DRIVER_INFORMED",
               "MEASURED_VALIDATED": "MEASURED"}[scenario]
    provenance: dict[str, Any] = {
        "method": "test",
        "driver_transfer_source": ("synthetic" if scenario == "SYNTHETIC_DRIVER_SCENARIO"
                                   else "measured"),
    }
    if scenario == "MEASURED_VALIDATED":
        provenance["validation"] = {"method": "dual-channel measurement", "reference": "test"}
    return _record(kind="driver_informed", quality=quality, scenario=scenario,
                   provenance=provenance)


def _drive_result(freqs=GRID, *, velocity=0.5 + 0.0j) -> dict[str, Any]:
    vt = np.full(len(freqs), velocity, dtype=np.complex128)
    return {"freqs_hz": np.asarray(freqs, dtype=np.float64), "volts_rms": 1.0,
            "throat_velocity_mps_complex": vt, "throat_velocity_mps": np.abs(vt),
            "coupling_assumptions": {"time_convention": "exp(+j w t), rms"}}


DRIVER_PROVENANCE = {
    "impedance_provenance": "standalone_isolated_horn",
    "voltage_reference_v": 2.83,
    "driver_transfer_source": "synthetic",
    "driver_model_provenance": "demonstration constants; not manufacturer evidence",
}


def _synthetic_driver_record(response: C.SystemResponse, *, scenario="SYNTHETIC_DRIVER_SCENARIO",
                             impedance_source=None,
                             identities=None) -> cal.CalibrationRecord:
    return cal.driver_informed_record(
        drive_result=_drive_result(), frequencies_hz=GRID, driver_id="synthetic-hf",
        response=response, validity_band_hz=BAND, provenance=dict(DRIVER_PROVENANCE),
        identities=dict(identities or IDENTITIES), scenario=scenario,
        impedance_source=impedance_source)


def _installed_response() -> C.SystemResponse:
    """The mixed pair with Boundary Lab provenance and its channel bases agreeing on one asset."""
    return _mixed_response(geometry="geom-installed", provenance={
        "bl_result": {"source_geometry_hash": "geom-installed",
                      "manifest_sha256": "solve-installed",
                      "project_sha256": "proj-installed"}})


def _floats(value: Any):
    """Yield every real number inside a nested JSON-ish payload."""
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        yield float(value)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _floats(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _floats(item)


# --------------------------------------------------------------------------- vocabulary

def test_scenario_vocabulary_is_explicit_and_reuses_the_existing_quality_enum() -> None:
    assert cal.CALIBRATION_SCENARIOS == (
        "RAW", "GEOMETRY_NORMALIZED", "SYNTHETIC_DRIVER_SCENARIO",
        "REAL_DRIVER_INFORMED", "MEASURED_VALIDATED")
    assert cal.RECORD_SCENARIOS == cal.CALIBRATION_SCENARIOS[1:]
    for scenario in cal.CALIBRATION_SCENARIOS + (cal.SCENARIO_UNSPECIFIED,):
        spec = cal.scenario_spec(scenario)
        payload = spec.to_dict()
        assert payload["scenario"] == scenario
        assert payload["spl_policy"] in cal.SPL_POLICIES
        assert isinstance(payload["must_not_display"], list) and payload["must_not_display"]
    assert cal.scenario_spec("raw").sums_channels is False          # case-insensitive token
    assert cal.scenario_spec("GEOMETRY_NORMALIZED").allows_absolute_spl() is False
    assert cal.scenario_spec("SYNTHETIC_DRIVER_SCENARIO").allows_absolute_spl() is False
    assert cal.scenario_spec("REAL_DRIVER_INFORMED").spl_policy == "PER_VOLT_NOT_PER_WATT"
    assert cal.scenario_spec("MEASURED_VALIDATED").allows_absolute_spl() is True
    # No new quality enum was invented: the scenarios reuse the frozen vocabulary.
    assert set(cal.CALIBRATION_QUALITIES) == {"DRIVER_INFORMED", "APPROXIMATION", "MEASURED"}
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_UNKNOWN"):
        cal.scenario_spec("MADE_UP_SCENARIO")


def test_each_scenario_round_trips_and_participates_in_the_calibration_id() -> None:
    response = _mixed_response()
    seen: dict[str, str] = {}
    for scenario in cal.RECORD_SCENARIOS:
        record = _record_for_scenario(scenario)
        assert record.scenario == scenario
        payload = record.to_dict()
        assert payload["scenario"] == scenario
        again = cal.CalibrationRecord.from_dict(copy.deepcopy(payload))
        assert again.scenario == scenario
        assert again.to_dict() == payload
        assert cal.calibration_id(again) == cal.calibration_id(record)
        assert cal.calibration_id(record) == C.domain_sha16(cal.CALIBRATION_DOMAIN, payload)
        # The label itself is part of the identity: dropping it changes the id.
        without = {key: value for key, value in payload.items() if key != "scenario"}
        assert cal.calibration_id(record) != C.domain_sha16(cal.CALIBRATION_DOMAIN, without)
        # ... and the record still applies exactly as it did before the vocabulary existed.
        calibrated = cal.apply_calibration(response, record)
        provenance = calibrated.physics_provenance["calibration"]
        assert provenance["scenario"] == scenario
        assert provenance["scenario_spl_policy"] == cal.spl_policy_for(record)
        assert provenance["absolute_spl_allowed"] is (
            cal.scenario_spec(scenario).allows_absolute_spl())
        seen[scenario] = cal.calibration_id(record)
    assert len(set(seen.values())) == len(seen)

    # A legacy record (no scenario declared) keeps the exact payload it always had.
    legacy = _record()
    legacy_payload = legacy.to_dict()
    assert "scenario" not in legacy_payload
    assert cal.calibration_id(legacy) == C.domain_sha16(cal.CALIBRATION_DOMAIN, legacy_payload)
    assert cal.scenario_of(legacy) == cal.SCENARIO_UNSPECIFIED
    assert cal.spl_policy_for(legacy) == "RELATIVE_ONLY"
    assert cal.CalibrationRecord.from_dict(
        copy.deepcopy(legacy_payload)).to_dict() == legacy_payload

    # Inference never upgrades a synthetic model to a real/validated one.
    synthetic = _record(kind="driver_informed", quality="MEASURED",
                        provenance={"driver_transfer_source": "synthetic"})
    assert cal.scenario_of(synthetic) == "SYNTHETIC_DRIVER_SCENARIO"
    measured_only = _record(kind="driver_informed", quality="MEASURED",
                            provenance={"driver_transfer_source": "measured"})
    assert cal.scenario_of(measured_only) == "REAL_DRIVER_INFORMED"


# --------------------------------------------------------------------------- RAW

def test_raw_scenario_refuses_a_sum_and_is_never_a_record() -> None:
    response = _mixed_response()
    bank = {"excitation:horn": np.ones(4), "excitation:woofer": np.ones(4)}
    levels = {"excitation:horn": 1.0, "excitation:woofer": 1.0}
    with pytest.raises(C.IncompatibleBasis, match="per_input"):
        comb.combine(response, bank, levels)                    # unchanged refusal
    with pytest.raises(C.IncompatibleBasis, match="CALIBRATION_SCENARIO_NO_SUM"):
        cal.require_scenario_sum("RAW")
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_RAW_NOT_A_RECORD"):
        _record(scenario="RAW")
    assert cal.scenario_spec("RAW").sums_channels is False
    assert cal.scenario_spec("RAW").spl_policy == "NONE"
    spec = cal.require_scenario_sum(_record_for_scenario("SYNTHETIC_DRIVER_SCENARIO"))
    assert spec.scenario == "SYNTHETIC_DRIVER_SCENARIO"


# --------------------------------------------------------------------------- sandbox

def test_sandbox_admits_only_a_declared_coefficient_and_never_claims_absolute_spl() -> None:
    response = _mixed_response()
    coefficient = 0.25 - 0.5j
    record = cal.unit_normalized_record(
        response=response, coefficient=coefficient, identities=IDENTITIES,
        validity_band_hz=BAND, description="declared unit test coefficient")
    assert record.scenario == "GEOMETRY_NORMALIZED"
    assert record.kind == "user_complex" and record.quality == "APPROXIMATION"
    declared = record.assumptions["declared_coefficient"]["excitation:horn"]
    assert declared["re"] == pytest.approx(0.25)
    assert declared["im"] == pytest.approx(-0.5)
    assert cal.spl_policy_for(record) == "RELATIVE_ONLY"
    assert cal.scenario_spec("GEOMETRY_NORMALIZED").allows_absolute_spl() is False

    calibrated = cal.apply_calibration(response, record)
    assert calibrated.p_by_excitation is not None
    np.testing.assert_allclose(calibrated.p_by_excitation["excitation:horn"][:, 0],
                               np.full(len(GRID), 1e-3 * coefficient), rtol=0.0, atol=1e-18)
    provenance = calibrated.physics_provenance["calibration"]
    assert provenance["scenario"] == "GEOMETRY_NORMALIZED"
    assert provenance["scenario_spl_policy"] == "RELATIVE_ONLY"
    assert provenance["absolute_spl_allowed"] is False

    # No declared coefficient -> refused, not inferred.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_COEFFICIENT_UNDECLARED"):
        _record(scenario="GEOMETRY_NORMALIZED", kind="user_complex", quality="APPROXIMATION",
                assumptions={"delay_ms": 0.0, "gain_db": 0.0})
    # A frequency-dependent "transfer" is not a declared coefficient.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_COEFFICIENT_NOT_CONSTANT"):
        _record(scenario="GEOMETRY_NORMALIZED", kind="user_complex", quality="APPROXIMATION",
                horn_transfer=np.array([1.0, 1.1, 1.2, 1.3]),
                assumptions={"declared_coefficient": _constant_coefficient(1.0 + 0.0j)})
    # A declared coefficient that disagrees with the stored transfer is refused.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_COEFFICIENT_MISMATCH"):
        _record(scenario="GEOMETRY_NORMALIZED", kind="user_complex", quality="APPROXIMATION",
                assumptions={"declared_coefficient": _constant_coefficient(2.0 + 0.0j)})
    # A sandbox may not be promoted to MEASURED.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_QUALITY"):
        _record(scenario="GEOMETRY_NORMALIZED", kind="user_complex", quality="MEASURED",
                assumptions={"declared_coefficient": _constant_coefficient(1.0 + 0.0j)})
    # A fabricated driver_informed sandbox is refused by kind, too.
    with pytest.raises(C.DataQualityError, match="CALIBRATION_SCENARIO_KIND"):
        _record(scenario="GEOMETRY_NORMALIZED", kind="driver_informed",
                quality="APPROXIMATION",
                assumptions={"declared_coefficient": _constant_coefficient(1.0 + 0.0j)})


# --------------------------------------------------------------------------- installed asset

def test_installed_asset_identity_mismatch_is_refused_with_its_token() -> None:
    response = _installed_response()

    with pytest.raises(C.IncompatibleBasis, match=cal.INSTALLED_ASSET_TOKEN):
        cal.require_installed_asset_matches(
            impedance_source={"source_geometry_hash": "geom-9e02db06ecc3",
                              "design_hash": "9e02db06ecc3"},
            response=response)

    receipt = cal.require_installed_asset_matches(
        impedance_source={"source_geometry_hash": "geom-installed"}, response=response)
    assert receipt["verdict"] == "MATCHED"
    assert receipt["checked_keys"] == ["source_geometry_hash"]
    assert receipt["matched"]["source_geometry_hash"] == "geom-installed"

    # No shared key is "unverified", never a silent pass.
    with pytest.raises(C.DataQualityError, match=cal.INSTALLED_ASSET_UNVERIFIED_TOKEN):
        cal.require_installed_asset_matches(
            impedance_source={"design_hash": "9e02db06ecc3"}, response=response)
    with pytest.raises(C.DataQualityError, match=cal.INSTALLED_ASSET_UNVERIFIED_TOKEN):
        cal.require_installed_asset_matches(impedance_source={}, response=response)
    with pytest.raises(C.DataQualityError, match=cal.INSTALLED_ASSET_UNVERIFIED_TOKEN):
        cal.require_installed_asset_matches(
            impedance_source={"source_geometry_hash": "geom-installed"})

    # The case manifest's own identity may not contradict the response it belongs to.
    with pytest.raises(C.IncompatibleBasis, match=cal.INSTALLED_ASSET_TOKEN):
        cal.installed_asset_identity(response, expected_identities={"solve_id": "another-solve"})
    with pytest.raises(C.IncompatibleBasis, match=cal.INSTALLED_ASSET_TOKEN):
        cal.installed_asset_identity(response,
                                     expected_identities={"source_geometry_hash": "geom-other"})

    # Numeric physical identity is compared numerically (throat area), not as text.
    assert cal.require_installed_asset_matches(
        impedance_source={"throat_area_m2": 5.018405988911439e-4},
        installed_identity={"throat_area_m2": 0.0005018405988911439})["verdict"] == "MATCHED"
    with pytest.raises(C.IncompatibleBasis, match=cal.INSTALLED_ASSET_TOKEN):
        cal.require_installed_asset_matches(
            impedance_source={"throat_area_m2": 5.0e-4},
            installed_identity={"throat_area_m2": 5.1e-4})


def test_driver_bridge_checks_the_impedance_source_or_records_that_it_did_not() -> None:
    response = _installed_response()

    with pytest.raises(C.IncompatibleBasis, match=cal.INSTALLED_ASSET_TOKEN):
        _synthetic_driver_record(response, identities=INSTALLED_IDENTITIES,
                                 impedance_source={"source_geometry_hash": "geom-9e02db06ecc3"})

    matched = _synthetic_driver_record(
        response, identities=INSTALLED_IDENTITIES,
        impedance_source={"source_geometry_hash": "geom-installed"})
    assert matched.assumptions["installed_asset_check"]["verdict"] == "MATCHED"
    assert matched.assumptions["installed_asset_check"]["checked_keys"] == ["source_geometry_hash"]

    undeclared = _synthetic_driver_record(response, identities=INSTALLED_IDENTITIES)
    assert str(undeclared.assumptions["installed_asset_check"]).startswith("NOT_PERFORMED")

    # The legacy call (no scenario) is byte-identical: no new assumptions/provenance keys.
    legacy = cal.driver_informed_record(
        drive_result=_drive_result(), frequencies_hz=GRID, driver_id="synthetic-hf",
        response=response, validity_band_hz=BAND,
        provenance={"impedance_provenance": "standalone_isolated_horn",
                    "voltage_reference_v": 2.83},
        identities=dict(INSTALLED_IDENTITIES))
    assert legacy.scenario is None
    assert "installed_asset_check" not in legacy.assumptions
    assert "driver_transfer_source" not in legacy.provenance


# --------------------------------------------------------------------------- sensitivity

def test_scenario_sensitivity_is_deterministic_finite_and_never_absolute() -> None:
    response = _installed_response()
    record = _synthetic_driver_record(response, identities=INSTALLED_IDENTITIES)

    first = cal.scenario_sensitivity(response, record, bands_hz=BANDS)
    second = cal.scenario_sensitivity(response, record, bands_hz=BANDS)
    assert first == second

    numbers = list(_floats(first))
    assert numbers and all(math.isfinite(value) for value in numbers)
    assert first["scenario"] == "SYNTHETIC_DRIVER_SCENARIO"
    assert first["claim"] == "CONDITIONAL_ON_SCENARIO_ENVELOPE"
    assert first["stable_claim"] is None
    assert first["absolute_spl"] is False and first["watt_equivalent"] is False
    assert first["drive_reference"]["watt_equivalent"] is False
    assert first["drive_reference"]["reference_v_rms"] == 1.0
    assert "2.83" in first["drive_reference"]["note"]
    assert first["levels"]["absolute_spl"] is False
    assert "relative" in first["levels"]["unit"].lower()
    assert first["excitation"] == "excitation:horn"
    assert len(first["bands"]) == len(BANDS)
    for band in first["bands"]:
        assert band["samples"] >= 2
        assert band["level_spread_db"] >= 0.0
        assert band["residual_level_spread_db"] >= 0.0
        assert band["phase_spread_deg"] >= 0.0
        assert band["residual_phase_spread_deg"] >= 0.0
        assert band["absorbable_gain_db"] >= 0.0
    assert first["worst_band_hz"] in [list(band) for band in BANDS]

    # A degenerate envelope has one corner, so every spread is exactly zero.
    null_envelope = cal.ScenarioEnvelope(gain_db=(0.0, 0.0), delay_ms=(0.0, 0.0))
    null = cal.scenario_sensitivity(response, record, bands_hz=BANDS, envelope=null_envelope)
    assert null["envelope"]["corners"] == [[0.0, 0.0]]
    for band in null["bands"]:
        assert band["level_spread_db"] == pytest.approx(0.0, abs=1e-12)
        assert band["phase_spread_deg"] == pytest.approx(0.0, abs=1e-12)

    # A real delay envelope actually perturbs the case (spreads are not vacuously zero).
    delay = cal.ScenarioEnvelope(gain_db=(0.0, 0.0), delay_ms=(-0.5, 0.5))
    perturbed = cal.scenario_sensitivity(response, record, bands_hz=BANDS, envelope=delay)
    assert perturbed["max_level_spread_db"] > 0.0
    assert perturbed["max_residual_phase_spread_deg"] > 0.0

    # An envelope must contain the record's own (nominal) transfer.
    with pytest.raises(C.DataQualityError, match="SCENARIO_ENVELOPE_INVALID"):
        cal.ScenarioEnvelope(gain_db=(1.0, 3.0))
    with pytest.raises(C.DataQualityError, match="SCENARIO_ENVELOPE_INVALID"):
        cal.ScenarioEnvelope(delay_ms=(0.5, -0.5))
    with pytest.raises(C.DataQualityError, match="SCENARIO_BAND_EMPTY"):
        cal.scenario_sensitivity(response, record, bands_hz=[(1500.0, 1600.0)])
    with pytest.raises(C.DataQualityError, match="SCENARIO_OBSERVATION_INVALID"):
        cal.scenario_sensitivity(response, record, bands_hz=BANDS, observation_index=5)


def test_sensitivity_refuses_a_magnitude_only_record_and_a_magnitude_only_response() -> None:
    response = _installed_response()
    record = _synthetic_driver_record(response, identities=INSTALLED_IDENTITIES)

    screen = C.SystemResponse(
        frequencies_hz=np.asarray(GRID), excitation_names=(), p_by_excitation=None,
        excitation_bases={}, p_total=None, magnitude_screen=np.zeros((4, 2)),
        observation_directions=None, observation_angles_deg=None,
        fidelity="SCREEN_MAGNITUDE", data_quality={"quality": "MAGNITUDE_ONLY"})
    with pytest.raises(C.PhaseUnavailable, match="MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE"):
        cal.scenario_sensitivity(screen, record, bands_hz=BANDS)

    # The public constructor refuses a phase-less channel; simulate a hostile/legacy payload to
    # prove the helper itself re-checks rather than trusting the record's shape.
    broken = cal.CalibrationRecord.from_dict(copy.deepcopy(record.to_dict()))
    broken.channels["excitation:horn"].pop("transfer_im")
    with pytest.raises(C.PhaseUnavailable, match="MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE"):
        cal.scenario_sensitivity(response, broken, bands_hz=BANDS)


# --------------------------------------------------------------------------- purity

def test_input_response_and_record_are_byte_identical_after_every_path() -> None:
    response = _mixed_response(
        geometry="geom-installed",
        horn=np.array([[1e-3 + 1e-4j], [1.2e-3 - 2e-4j], [9e-4 + 0.0j], [8e-4 + 3e-4j]]),
        provenance={"bl_result": {"source_geometry_hash": "geom-installed",
                                  "manifest_sha256": "solve-installed",
                                  "project_sha256": "proj-installed"}})
    assert response.p_by_excitation is not None
    arrays_before = {name: (np.ascontiguousarray(arr).tobytes(), arr.shape, arr.dtype.str)
                     for name, arr in response.p_by_excitation.items()}
    freqs_before = response.frequencies_hz.tobytes()
    provenance_before = copy.deepcopy(dict(response.physics_provenance))
    quality_before = copy.deepcopy(dict(response.data_quality))
    bases_before = {name: (basis.per_input, basis.distance_m, basis.origin_xyz_m,
                           basis.angular_frame, basis.source_geometry_hash)
                    for name, basis in response.excitation_bases.items()}

    record = _synthetic_driver_record(
        response, identities=INSTALLED_IDENTITIES,
        impedance_source={"source_geometry_hash": "geom-installed"})
    record_payload = copy.deepcopy(record.to_dict())
    record_id = cal.calibration_id(record)

    cal.apply_calibration(response, record)
    sandbox = cal.unit_normalized_record(response=response, coefficient=0.5 + 0.0j,
                                         identities=INSTALLED_IDENTITIES, validity_band_hz=BAND)
    cal.apply_calibration(response, sandbox)
    cal.require_installed_asset_matches(
        impedance_source={"source_geometry_hash": "geom-installed"}, response=response)
    cal.installed_asset_identity(response)
    cal.scenario_sensitivity(response, record, bands_hz=BANDS)
    cal.require_scenario_sum(record)

    arrays_after = {name: (np.ascontiguousarray(arr).tobytes(), arr.shape, arr.dtype.str)
                    for name, arr in response.p_by_excitation.items()}
    assert arrays_after == arrays_before
    assert response.frequencies_hz.tobytes() == freqs_before
    assert dict(response.physics_provenance) == provenance_before
    assert dict(response.data_quality) == quality_before
    assert {name: (basis.per_input, basis.distance_m, basis.origin_xyz_m,
                   basis.angular_frame, basis.source_geometry_hash)
            for name, basis in response.excitation_bases.items()} == bases_before
    assert response.p_total is None

    assert cal.calibration_id(record) == record_id
    assert record.to_dict() == record_payload
