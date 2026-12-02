"""P7 crossover preview: per-channel filtered curves, locked sum, no combine call.

The solved run is the committed BL headless fixture, so this is hermetic: no solver, no GPU, no
Boundary Lab.  The DSP point/ranges come from the committed example spec, never a JS constant.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw_dsp as DSPP  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import provenance  # noqa: E402

FIXTURE_RUN = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"
KEY = "bl_src/20261119T000000Z-solved-1-aaaa"


@pytest.fixture()
def env(tmp_path: Path):
    root = tmp_path / "repo"
    store = root / "system_runs"
    case = store / "system" / KEY
    case.mkdir(parents=True)
    provenance.write_manifest(case, {"kind": "bl_motor_stage_project",
                                     "project_sha256": "cd" * 32,
                                     "result": {"ok": True}})
    shutil.copytree(FIXTURE_RUN, case / "run")
    # The committed fixture is a pure-horn basis; label the woofer port as voltage so the
    # preview exercises both channel references (the same mutation the compare tests use).
    compiled = case / "run" / "compiled-system.json"
    body = json.loads(compiled.read_text(encoding="utf-8"))
    for port in body.get("excitation_ports", []):
        if port.get("id") == "excitation:woofer":
            port["kind"] = "voltage"
    compiled.write_text(json.dumps(body, indent=2), encoding="utf-8")
    # A real solve declares its observation distance; the fixture's probe points are not
    # equidistant, which the real frame guard would refuse for the honest "no distance" reason.
    _declare_probe_distance(case)
    return root, store


def _keys(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key
            yield from _keys(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _keys(value)


def test_preview_is_per_channel_and_never_summed(env) -> None:
    root, store = env
    out = DSPP.hw_dsp_preview(root, store, KEY)
    assert out["ok"] is True
    assert out["frequencies_hz"] == [100.0, 200.0]
    assert {c["channel"] for c in out["channels"]} == {"woofer", "horn"}
    assert len(out["channels"]) == 2
    for channel in out["channels"]:
        assert len(channel["spl_db"]) == len(channel["phase_deg"]) == \
            len(channel["phase_unwrapped_deg"]) == 2
        assert channel["per_input"] in ("V_rms", "normal_velocity_mps")
    assert out["verdicts"][0]["ok"] is True
    assert out["locked"]["locked"] is True and out["locked"]["decision"] == 3
    assert "Woofer: Pa per 2.83 V" in out["locked"]["reason"]
    assert out["captions"] == list(DSPP.CAPTIONS)
    # No summed or combined DATA field exists (the locked panel is a value, not a curve).
    bad = [k for k in _keys(out)
           if any(token in k.lower() for token in ("sum", "combined", "p_total"))]
    assert bad == [], bad


def test_combine_is_never_called(env, monkeypatch: pytest.MonkeyPatch) -> None:
    root, store = env
    from hornlab_search.system import combine

    def boom(*args, **kwargs):
        raise AssertionError("the crossover preview must never combine channels")

    monkeypatch.setattr(combine, "combine", boom)
    monkeypatch.setattr(combine, "recombine_with_dsp", boom)
    out = DSPP.hw_dsp_preview(root, store, KEY)
    assert out["ok"] is True and len(out["channels"]) == 2


def test_a_crossover_type_outside_the_spec_is_refused(env) -> None:
    root, store = env
    out = DSPP.hw_dsp_preview(root, store, KEY, {"point": {"crossover_type": "LR2"}})
    assert out["ok"] is False and out["channels"] == []
    assert "LR2" in out["verdicts"][0]["detail"]


def test_an_out_of_range_xo_is_refused(env) -> None:
    root, store = env
    out = DSPP.hw_dsp_preview(root, store, KEY, {"point": {"xo_hz": 5000.0}})
    assert out["ok"] is False and out["channels"] == []
    assert "outside" in out["verdicts"][0]["detail"]


def test_partial_point_uses_the_spec_defaults(env) -> None:
    root, store = env
    out = DSPP.hw_dsp_preview(root, store, KEY, {"point": {"xo_hz": 800.0}})
    assert out["ok"] is True
    point = out["dsp"]["point"]
    assert point["xo_hz"] == 800.0
    assert point["crossover_type"] == "LR4"          # the committed spec's only allowed type
    assert out["dsp"]["source"] == DSPP.DEFAULT_SPEC_REL.as_posix()


# --------------------------------------------------------------------------- calibration gate

def _declare_probe_distance(case: Path) -> None:
    """Give the committed fixture's probe domain a declared 2 m radius (A real case does).

    ``bl_results`` derives ``distance_m`` from the stored point radius; the fixture's probe points
    are not equidistant, so the real calibration/combine frame guard would refuse them for the
    honest reason "no declared distance". Scaling the copied points to one radius is a test-local
    fix of the fixture, not a protocol change.
    """
    path = case / "run" / "domains.npz"
    data = dict(np.load(path))
    key = "d0002_c_0000"
    points = np.asarray(data[key], dtype=np.float64)
    norms = np.linalg.norm(points, axis=1)
    data[key] = points / norms[:, None] * 2.0
    np.savez(path, **data)


def _real_record(fixture_case: Path, *, band=(100.0, 200.0), quality="APPROXIMATION",
                 calibration_id_payload=None) -> dict:
    """Build a real Lane A ``CalibrationRecord`` for the fixture run and return its payload."""
    from hornlab_search.system import calibration as CAL
    from hornlab_search.system.boundarylab import bl_results as R

    result = R.read_bl_headless_result(fixture_case / "run")
    response = R.to_system_response(result, "observation:probe:on_axis",
                                    fidelity="INSTALLED_EXTERIOR_BEM")
    freqs = tuple(float(f) for f in np.asarray(result.frequencies_hz))
    n = len(freqs)
    channels = {
        name: {
            "input_unit": response.excitation_bases[name].per_input,
            "output_unit": "Pa",
            "target_per_input": "V_rms",
            "freq_hz": list(freqs),
            "transfer_re": [1.0] * n,
            "transfer_im": [0.0] * n,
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
        provenance={"source": "test", **dict(calibration_id_payload or {})},
        identities={
            "case_id": "fixture-case",
            "project_id": str(bl.get("project_sha256")),
            "solve_id": str(bl.get("manifest_sha256")),
            "source_geometry_hash": str(bl.get("source_geometry_hash")),
            "domain_id": "observation:probe:on_axis",
        },
        assumptions={"transfer": "unit scalar"},
        interpolation="exact",
    )
    return record.to_dict()


def test_uncalibrated_case_returns_the_honest_disabled_state_with_a_reason(env) -> None:
    root, store = env
    out = DSPP.hw_dsp_preview(root, store, KEY)
    assert out["ok"] is True and len(out["channels"]) == 2
    assert out["editable"] is False
    assert out["admission"]["admitted"] is False
    assert out["admission"]["reason_code"] == DSPP.LOCKED_CODE
    assert out["admission"]["requires"] == DSPP.ADMISSION_REQUIRES
    assert "Pa per 1 m/s" in out["admission"]["reason"]
    assert out["locked"]["locked"] is True
    assert out["locked"]["reason_code"] == DSPP.LOCKED_CODE
    assert out["labels"]["calibration_state"] == "UNCALIBRATED"
    assert out["labels"]["numerical_uncertainty"]["status"] == "UNKNOWN"
    assert out["labels"]["observed_band_hz"] is None
    assert "calibrated_total" not in out


def test_a_real_calibration_record_unlocks_the_labelled_cpu_sum(env) -> None:
    root, store = env
    case = store / "system" / KEY
    payload = _real_record(case, quality="APPROXIMATION")
    out = DSPP.hw_dsp_preview(root, store, KEY, {"calibration": payload})
    assert out["ok"] is True
    assert out["admission"]["admitted"] is True, out["admission"]
    assert out["admission"]["reason_code"] == "CALIBRATION_RECORD_VALIDATED"
    assert out["editable"] is True
    assert out["locked"]["locked"] is False
    total = out["calibrated_total"]
    assert total["cpu_only"] is True and total["solver_invoked"] is False
    assert len(total["level_db"]) == 2 and len(total["phase_deg"]) == 2
    assert out["labels"]["calibration_state"] == "CALIBRATED"
    assert out["labels"]["calibration_quality"] == "APPROXIMATION"
    assert out["labels"]["observed_band_hz"] == [100.0, 200.0]
    from hornlab_search.system import calibration as CAL

    assert out["calibration"]["calibration_id"] == CAL.calibration_id(
        CAL.CalibrationRecord.from_dict(payload))
    assert {v["check"] for v in out["verdicts"]} >= {"validate_dsp_point",
                                                     "calibration_record", "coherent_sum"}


def test_a_record_outside_the_validity_band_is_refused_by_lane_a(env) -> None:
    root, store = env
    case = store / "system" / KEY
    payload = _real_record(case, band=(150.0, 170.0))
    out = DSPP.hw_dsp_preview(root, store, KEY, {"calibration": payload})
    assert out["ok"] is True and len(out["channels"]) == 2   # per-channel charts stay
    assert out["admission"]["admitted"] is False
    assert out["admission"]["reason_code"] == "CALIBRATION_RECORD_REFUSED"
    assert "CALIBRATION_OUT_OF_BAND" in out["admission"]["reason"]
    assert out["locked"]["locked"] is True
    assert "calibrated_total" not in out

def test_measured_quality_is_labelled_measured_and_not_smuggled(env) -> None:
    root, store = env
    case = store / "system" / KEY
    payload = _real_record(case, quality="MEASURED")
    out = DSPP.hw_dsp_preview(root, store, KEY, {"calibration": payload})
    assert out["admission"]["admitted"] is True
    assert out["labels"]["calibration_quality"] == "MEASURED"
    assert "never a measurement" in " ".join(out["captions"])


def test_preview_never_invokes_a_solver_or_a_subprocess(env) -> None:
    import subprocess

    root, store = env
    case = store / "system" / KEY
    payload = _real_record(case)

    def boom(*args, **kwargs):
        raise AssertionError("the crossover preview must never launch a process or solver")

    original = (subprocess.run, subprocess.Popen, subprocess.check_output)
    subprocess.run = boom
    subprocess.Popen = boom
    subprocess.check_output = boom
    try:
        locked = DSPP.hw_dsp_preview(root, store, KEY)
        assert locked["ok"] is True
        unlocked = DSPP.hw_dsp_preview(root, store, KEY, {"calibration": payload})
    finally:
        subprocess.run, subprocess.Popen, subprocess.check_output = original
    assert unlocked["admission"]["admitted"] is True
    assert unlocked["calibrated_total"]["solver_invoked"] is False
