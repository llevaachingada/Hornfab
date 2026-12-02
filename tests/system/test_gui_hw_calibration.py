"""Calibration catalogue: admission by the case's own response, refusal, and band narrowing.

The solved run is the committed BL headless fixture, so this is hermetic: no solver, no mesher, no
GPU, no Boundary Lab import, no network.  Two cases are built from copies of the same fixture; only
the *bytes* of ``compiled-system.json`` differ, which is what moves the case's
``source_geometry_hash`` and therefore its calibration identity.

Every record is a real ``CalibrationRecord`` built from the copied fixture response through
``CalibrationRecord``/``to_dict`` -- nothing here posts a hand-written record to the catalogue.

Not covered offline: a Lane A builder writing a full real record set into a live store (that needs
the 2026-11-30 replay on real solved cases), and the GUI wiring (``hw_dsp.js``) that consumes
``default_calibration_id``.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw_calibration as CAT  # noqa: E402
from hornlab_search.gui import data_hw_dsp as DSPP  # noqa: E402
from hornlab_search.system import calibration as CAL  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import provenance  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as R  # noqa: E402

FIXTURE_RUN = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"
KEY = "bl_src/20261119T000000Z-solved-1-aaaa"
OTHER_KEY = "bl_src/20261119T000000Z-solved-2-bbbb"


# --------------------------------------------------------------------------- fixture

def _declare_probe_distance(case: Path) -> None:
    """Give the copied fixture's probe domain one declared 2 m radius (a real case does).

    ``bl_results`` derives ``distance_m`` from the stored point radius and the fixture's probe
    points are not equidistant; scaling them to a single radius is a test-local fix of the copied
    fixture, not a protocol change.
    """
    path = case / "run" / "domains.npz"
    data = dict(np.load(path))
    key = "d0002_c_0000"
    points = np.asarray(data[key], dtype=np.float64)
    norms = np.linalg.norm(points, axis=1)
    data[key] = points / norms[:, None] * 2.0
    np.savez(path, **data)


def _write_case(store: Path, key: str, *, compiled_indent: int = 2) -> Path:
    """One solved case: stage manifest + a copy of the committed headless run.

    The woofer port is relabelled ``voltage`` (the same mutation the preview tests use) so both
    channel references exist, and the two cases get different ``compiled-system.json`` bytes so
    their ``source_geometry_hash`` differs.
    """
    case = store / "system" / key
    case.mkdir(parents=True)
    provenance.write_manifest(case, {"kind": "bl_motor_stage_project",
                                     "project_sha256": "cd" * 32,
                                     "result": {"ok": True}})
    shutil.copytree(FIXTURE_RUN, case / "run")
    compiled = case / "run" / "compiled-system.json"
    body = json.loads(compiled.read_text(encoding="utf-8"))
    for port in body.get("excitation_ports", []):
        if port.get("id") == "excitation:woofer":
            port["kind"] = "voltage"
    compiled.write_text(json.dumps(body, indent=compiled_indent), encoding="utf-8")
    _declare_probe_distance(case)
    return case


@pytest.fixture()
def env(tmp_path: Path):
    root = tmp_path / "repo"
    store = root / "system_runs"
    case = _write_case(store, KEY)
    other = _write_case(store, OTHER_KEY, compiled_indent=4)
    (store / "system" / "calibrations").mkdir(parents=True)
    return root, store, case, other


# --------------------------------------------------------------------------- records

def _record_payload(fixture_case: Path, *, band=(100.0, 200.0), grid=None,
                    quality="APPROXIMATION", interpolation="exact") -> dict:
    """A real Lane A ``CalibrationRecord`` for this case's own point-probe response."""
    result = R.read_bl_headless_result(fixture_case / "run")
    domain = next(d for d in result.domain_ids()
                  if result.observation_sets[d].kind == "point_probe")
    response = R.to_system_response(result, domain, fidelity="INSTALLED_EXTERIOR_BEM")
    freqs = tuple(float(f) for f in
                  (grid if grid is not None else np.asarray(result.frequencies_hz)))
    count = len(freqs)
    channels = {
        name: {
            "input_unit": response.excitation_bases[name].per_input,
            "output_unit": "Pa",
            "target_per_input": "V_rms",
            "freq_hz": list(freqs),
            "transfer_re": [1.0] * count,
            "transfer_im": [0.0] * count,
        }
        for name in response.excitation_names
    }
    bl = response.physics_provenance.get("bl_result") or {}
    record = CAL.CalibrationRecord(
        kind="user_complex",
        channels=channels,
        frequencies_hz=freqs,
        reference_v_rms=1.0,
        polarity=1,
        time_convention=C.TIME_CONVENTION,
        validity_band_hz=tuple(float(v) for v in band),
        quality=quality,
        provenance={"source": "test"},
        identities={
            "case_id": "fixture-case",
            "project_id": str(bl.get("project_sha256")),
            "solve_id": str(bl.get("manifest_sha256")),
            "source_geometry_hash": str(bl.get("source_geometry_hash")),
            "domain_id": domain,
        },
        assumptions={"transfer": "unit scalar"},
        interpolation=interpolation,
    )
    return record.to_dict()


def _store_record(store: Path, name: str, payload: dict) -> str:
    """Write a record into ``<store>/system/calibrations/`` and return its contract id."""
    target = store / "system" / "calibrations" / f"{name}.json"
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return CAL.calibration_id(CAL.CalibrationRecord.from_dict(payload))


# --------------------------------------------------------------------------- 1. admission

def test_a_record_from_the_cases_own_response_is_admitted_and_is_the_default(env) -> None:
    root, store, case, _other = env
    payload = _record_payload(case)
    record_id = _store_record(store, "own", payload)

    out = CAT.hw_calibrations(root, store, KEY)

    assert out["case"] == KEY
    assert out["domain"] == "observation:probe:on_axis"
    assert out["admitted_count"] == 1 and out["refused_count"] == 0
    row = out["records"][0]
    assert row["calibration_id"] == record_id
    assert row["admitted"] is True and row["refusal"] is None
    assert row["file"] == "calibrations/own.json"
    assert row["quality"] == "APPROXIMATION"
    assert row["samples"] == 2 and len(out["frequency_grid_hz"]) == 2
    assert out["default_calibration_id"] == record_id
    # the catalogue reports the case's own probe, not a JS constant
    assert out["probe_id"] == "on_axis" and out["distance_m"] == pytest.approx(2.0, abs=1e-6)


# --------------------------------------------------------------------------- 2. refusal

def test_the_same_record_is_refused_for_a_different_case_with_the_contract_token(env) -> None:
    root, store, case, other = env
    payload = _record_payload(case)
    _store_record(store, "own", payload)

    out = CAT.hw_calibrations(root, store, OTHER_KEY)

    assert out["case"] == OTHER_KEY
    assert out["admitted_count"] == 0 and out["refused_count"] == 1
    row = out["records"][0]
    assert row["admitted"] is False
    assert out["default_calibration_id"] is None
    # the refusal is the contract's own reason, naming the dimension that disagreed
    assert row["refusal"]["type"] in ("IncompatibleBasis", "DataQualityError")
    assert "CALIBRATION_IDENTITY_MISMATCH" in row["refusal"]["reason"]
    assert "source_geometry_hash" in row["refusal"]["reason"]
    # the two cases do not share a calibration identity
    other_payload = _record_payload(other)
    assert CAL.calibration_id(CAL.CalibrationRecord.from_dict(other_payload)) \
        != row["calibration_id"]


# --------------------------------------------------------------------------- 3. resolve

def test_resolve_record_returns_the_stored_record_and_refuses_unknown_foreign_and_empty(env) -> None:
    root, store, case, _other = env
    payload = _record_payload(case)
    record_id = _store_record(store, "own", payload)

    resolved = CAT.resolve_record(root, store, KEY, record_id)
    assert resolved == payload                                 # the full stored record
    assert resolved["validity_band_hz"] == [100.0, 200.0]
    assert set(resolved["channels"]) == {"excitation:woofer", "excitation:horn"}

    with pytest.raises(CAT.CalibrationCatalogError, match="unknown calibration_id"):
        CAT.resolve_record(root, store, KEY, "0123456789abcdef")
    with pytest.raises(CAT.CalibrationCatalogError, match="does not apply to " + OTHER_KEY):
        CAT.resolve_record(root, store, OTHER_KEY, record_id)
    with pytest.raises(CAT.CalibrationCatalogError, match="calibration_id is empty"):
        CAT.resolve_record(root, store, KEY, "")


# --------------------------------------------------------------------------- 4. band / grid

def test_a_record_band_that_covers_no_solved_sample_is_refused_with_a_band_reason(env) -> None:
    root, store, case, _other = env
    narrow = _record_payload(case, band=(150.0, 170.0), grid=(150.0, 170.0))
    _store_record(store, "narrow", narrow)

    out = CAT.hw_calibrations(root, store, KEY)

    assert out["admitted_count"] == 0
    row = out["records"][0]
    assert row["admitted"] is False and out["default_calibration_id"] is None
    assert row["refusal"]["type"] == "DataQualityError"
    assert "CALIBRATION_OUT_OF_BAND" in row["refusal"]["reason"]
    assert "[150, 170] Hz" in row["refusal"]["reason"]


def test_a_record_on_a_different_frequency_grid_is_refused_with_a_grid_reason(env) -> None:
    root, store, case, _other = env
    denser = _record_payload(case, grid=(100.0, 150.0, 200.0))
    _store_record(store, "denser", denser)

    out = CAT.hw_calibrations(root, store, KEY)

    assert out["admitted_count"] == 0
    row = out["records"][0]
    assert row["admitted"] is False and out["default_calibration_id"] is None
    assert "CALIBRATION_GRID_MISMATCH" in row["refusal"]["reason"]
    # the refusal names the two grids rather than hiding the mismatch behind a generic failure
    assert "record grid (100.0, 150.0, 200.0)" in row["refusal"]["reason"]


# --------------------------------------------------------------------------- 5. containment

def test_the_catalogue_never_reads_outside_the_store(env) -> None:
    root, store, case, other = env
    inside_id = _store_record(store, "own", _record_payload(case))
    inside = store / "system" / "calibrations" / "own.json"
    assert inside.is_file()
    # a valid record written outside the store is never picked up, and a traversal-shaped id
    # cannot resolve to it either
    outside = root / "outside" / "record.json"
    outside.parent.mkdir(parents=True)
    outside_payload = _record_payload(other)
    foreign_id = CAL.calibration_id(CAL.CalibrationRecord.from_dict(outside_payload))
    outside.write_text(json.dumps(outside_payload, indent=2), encoding="utf-8")

    out = CAT.hw_calibrations(root, store, KEY)

    ids = [row["calibration_id"] for row in out["records"]]
    assert foreign_id not in ids          # only <store>/system paths are globbed, never ../up
    assert inside_id in ids
    assert all(not Path(row["file"]).is_absolute() for row in out["records"])

    with pytest.raises(CAT.CalibrationCatalogError, match="unknown calibration_id"):
        CAT.resolve_record(root, store, KEY, foreign_id)
    with pytest.raises(CAT.CalibrationCatalogError):
        CAT.resolve_record(root, store, KEY, "calibrations/../../outside/record.json")


# --------------------------------------------------------------------------- band_view

def test_a_narrower_band_still_admits_the_case_and_lists_the_dropped_samples(env) -> None:
    """The record's band (150-200 Hz) excludes the 100 Hz sample of the solved grid.

    ``hw_dsp_preview`` narrows the response with ``band_view`` instead of extrapolating, so the
    workbench unlocks on the honest in-band subset and reports what it dropped.  The record declares
    ``interpolation="bounded_linear_complex"`` because the sliced grid is a strict subset of the
    record grid, which ``interpolation="exact"`` refuses by design (CALIBRATION_GRID_MISMATCH).
    """
    root, store, case, _other = env
    payload = _record_payload(case, band=(150.0, 200.0),
                              interpolation="bounded_linear_complex")
    record_id = _store_record(store, "band", payload)

    catalogue = CAT.hw_calibrations(root, store, KEY)
    assert catalogue["admitted_count"] == 1
    assert catalogue["default_calibration_id"] == record_id

    out = DSPP.hw_dsp_preview(root, store, KEY, {"calibration": payload})
    assert out["ok"] is True
    assert out["admission"]["admitted"] is True
    assert out["frequencies_hz"] == [200.0]            # the in-band subset, not the full grid
    assert out["labels"]["band_restriction"]["band_hz"] == [150.0, 200.0]
    assert out["labels"]["band_restriction"]["dropped_frequencies_hz"] == [100.0]
    assert out["labels"]["observed_band_hz"] == [150.0, 200.0]
    assert len(out["calibrated_total"]["level_db"]) == 1
