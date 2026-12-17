"""Lane C crossover study tests — analytic LR4, alignment, nulls, refusals, identity.

Every fixture here is synthetic and built in this file (the dispatch's requirement until Lane A's
adapter and Lane B's plan land): no solver, no GPU, no Boundary Lab, no file IO.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.meh import dsp as meh_dsp  # noqa: E402
from hornlab_search.system import calibration as CAL  # noqa: E402
from hornlab_search.system import combine  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import crossover_study as X  # noqa: E402
from hornlab_search.system import dsp as sys_dsp  # noqa: E402
from hornlab_search.system import reference  # noqa: E402

# A stored grid that contains every allowed crossover centre exactly (no interpolation).
_BASE_GRID = np.unique(np.concatenate([
    np.geomspace(100.0, 10000.0, 49), np.array(X.ALLOWED_CROSSOVERS_HZ)]))
FREQS = _BASE_GRID
GEOM = "synthetic-geometry"


# --------------------------------------------------------------------------- fixtures

class Plan:
    """A minimal StagePlanV1 stand-in: only the fields this lane reads."""

    def __init__(self, candidate_id: str = "cand-1", plan_id: str = "plan-1"):
        self.candidate_id = candidate_id
        self._plan_id = plan_id

    def to_dict(self) -> dict:
        return {
            "candidate_id": self.candidate_id,
            "plan_id": self._plan_id,
            "asset_id": "asset-1",
            "spec_id": "spec-1",
            "case_dir": "system_runs/system/synthetic/case-1",
            "horn_physical_solve_id": "solve-1",
            "horn_mesh_sha256": "a" * 64,
            "horn_design_hash": "design-1",
            "pose_geometry_id": "pose-1",
            "full_domain_mesh_path": None,
            "source_group": "SD1D1001",
        }

    def plan_id(self) -> str:
        return self._plan_id


def _basis(per_input: str = "V_rms", distance_m: float = 2.0) -> C.SourceBasis:
    return C.SourceBasis(per_input=per_input, distance_m=distance_m,
                         origin_xyz_m=(0.0, 0.0, 0.0),
                         angular_frame="synthetic_probe",
                         source_geometry_hash=GEOM)


def _direction(elevation_deg: float = 0.0, azimuth_deg: float = 0.0):
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    return (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))


def _response(woofer: np.ndarray, horn: np.ndarray, *,
              direction=_direction(),
              per_input: tuple[str, str] = ("V_rms", "V_rms"),
              calibration: dict | None = None,
              fidelity: str = "COUPLED_VENTED_FEM_BEM_LEM",
              freqs: np.ndarray = FREQS) -> C.SystemResponse:
    fields = {"woofer": np.asarray(woofer, dtype=np.complex128)[:, None],
              "horn": np.asarray(horn, dtype=np.complex128)[:, None]}
    bases = {"woofer": _basis(per_input[0]), "horn": _basis(per_input[1])}
    provenance: dict = {"source": "synthetic_test_fixture"}
    if calibration is not None:
        provenance["calibration"] = calibration
    return C.SystemResponse(
        frequencies_hz=np.asarray(freqs, dtype=np.float64),
        excitation_names=("woofer", "horn"),
        p_by_excitation=fields,
        excitation_bases=bases,
        p_total=None, magnitude_screen=None,
        observation_directions=np.asarray([direction], dtype=np.float64),
        observation_angles_deg=None,
        fidelity=fidelity,
        physics_provenance=provenance,
        data_quality={"quality": "SYNTHETIC"},
    )


def _flat_pair(*, woofer_db: float = 0.0, horn_delay_ms: float = 0.0):
    woofer = np.full(FREQS.shape, 10.0 ** (woofer_db / 20.0) + 0.0j)
    horn = np.exp(-1j * 2.0 * np.pi * FREQS * horn_delay_ms * 1e-3)
    return woofer, horn


def _calibration_record(*, band=(500.0, 2300.0), quality="DRIVER_INFORMED",
                        calibration_id="cal-0001") -> dict:
    return {
        "calibration_id": calibration_id,
        "quality": quality,
        "validity_band_hz": [float(band[0]), float(band[1])],
        "reference_v_rms": 2.83,
        "polarity": 1,
        "time_convention": C.TIME_CONVENTION,
        "assumptions": {"baffle": "declared non-ideal", "delay": "included"},
        "identities": {"case_id": "cand-1", "solve_id": "solve-1"},
    }


def _point_id_of(study: X.CrossoverStudyV1, suffix: str) -> X.CrossoverPointV1:
    matches = [p for p in study.points if p.point_id.endswith(suffix)]
    assert len(matches) == 1, [p.point_id for p in study.points]
    return matches[0]


def _sample_index(freq_hz: float) -> int:
    return int(np.argmin(np.abs(FREQS - float(freq_hz))))


# --------------------------------------------------------------------------- analytic LR4

def test_analytic_lr4_sum_is_an_allpass_with_zero_ripple() -> None:
    """lp4 + hp4 is unity at every frequency, so an aligned flat pair sums flat."""
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,))
    assert len(study.points) == 1
    point = study.points[0]
    assert point.metrics["xo_ripple_db"] == pytest.approx(0.0, abs=1e-9)
    assert point.metrics["xo_ripple_raw_db"] == pytest.approx(0.0, abs=1e-9)
    # The acoustic slope of a null-free allpass sum is ~0 dB/oct on both sides.
    assert point.metrics["acoustic_slopes"]["highpass_db_oct"] == pytest.approx(0.0, abs=1e-6)
    assert point.metrics["acoustic_slopes"]["lowpass_db_oct"] == pytest.approx(0.0, abs=1e-6)
    # And no boost is required to flatten it.
    assert point.metrics["eq_max_boost_db"] == pytest.approx(0.0, abs=1e-9)

    # Cross-check the filter bank itself against the closed form at the crossover.
    bank = meh_dsp.lr(np.array([1000.0]), 1000.0, 4, "lp") + \
        meh_dsp.lr(np.array([1000.0]), 1000.0, 4, "hp")
    assert abs(complex(bank[0])) == pytest.approx(1.0, abs=1e-12)


def test_wrong_polarity_produces_a_deep_crossover_null() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,), polarities=(-1.0,))
    point = study.points[0]
    index = _sample_index(1000.0)
    assert point.curves_db_rel["on_axis"][index] < -60.0
    assert point.metrics["xo_ripple_db"] > 100.0          # the null dominates the raw ripple
    # Axial-only data cannot judge a vertical/oblique null: that is explicit, not a pass.
    assert point.axis_status["crossover_physics"] == "SCREEN_ONLY"
    assert point.metrics["null_flag"]["detail"].startswith("no declared off-axis")


def test_gain_and_delay_grid_finds_the_known_alignment() -> None:
    """Horn 0.5 ms late and 6 dB hot: the exact optimum is g=-6.00 dB / d=-0.500 ms."""
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,),
                                  levels=(-6.0, -3.0, 0.0), delays_ms=(-0.5, 0.0, 0.5))
    best = min(study.points, key=lambda p: p.metrics["xo_ripple_db"])
    assert (best.gain_db_horn, best.relative_delay_ms) == pytest.approx((-6.0, -0.5))
    assert best.metrics["xo_ripple_db"] == pytest.approx(0.0, abs=1e-9)
    others = [p for p in study.points if p is not best]
    assert min(p.metrics["xo_ripple_db"] for p in others) > 0.5


def test_default_gain_grid_scans_the_full_contract_range() -> None:
    """No three-value slice: the default levels are the whole DspRanges gain range."""
    ranges = C.DspRanges()
    study = X.run_crossover_study(_response(*_flat_pair()), Plan(),
                                  crossovers_hz=(1000.0,), delays_ms=(0.0,))
    gains = sorted({p.gain_db_horn for p in study.points})
    assert gains[0] == ranges.gain_db_range[0]
    assert gains[-1] == ranges.gain_db_range[1]
    assert len(gains) == int(round((ranges.gain_db_range[1] - ranges.gain_db_range[0])
                                   / X.DEFAULT_GAIN_STEP_DB)) + 1


def test_edge_pinned_optimum_is_labelled_and_is_not_a_best_point() -> None:
    """A band that needs -20 dB but a range that stops at -12 dB must say GAIN_EDGE_PINNED."""
    woofer, horn = _flat_pair(woofer_db=-20.0)
    study = X.run_crossover_study(_response(woofer, horn), Plan(),
                                  crossovers_hz=(1000.0,), delays_ms=(0.0,))
    edge = study.ranking["gain_edge"]
    assert edge["pinned"] is True
    assert edge["token"] == X.GAIN_EDGE_TOKEN == "GAIN_EDGE_PINNED"
    assert edge["min_ripple_gain_db_horn"] == float(C.DspRanges().gain_db_range[0])
    assert study.ranking["best_point"] is None
    assert "GAIN_EDGE_PINNED" in study.ranking["best_status"]
    # The measured level offset (comparable) still tells a reader what the band needs: the horn
    # is 20 dB louder, so the balance gain is -20 dB, outside the contract range.
    required = study.ranking["required_level_offsets"]["by_fc"]["1000"]
    assert required["channel_level_offset_db"] == pytest.approx(20.0, abs=0.5)
    assert required["balance_gain_db_horn"] == pytest.approx(-20.0, abs=0.5)
    assert required["balance_gain_within_dsp_range"] is False
    # The scan (deliberately wider than the contract range) still measures the per-case ripple
    # optimum at -20 dB; only the DSP *grid* stops at -12, which is why the grid point is pinned.
    assert required["ripple_optimal_gain_db_horn"] == pytest.approx(-20.0, abs=0.5)
    assert required["ripple_optimal_comparable_across_cases"] is False
    # The two columns are different estimators and their references are stated in the report.
    offsets = study.ranking["required_level_offsets"]
    assert "20 log10" in offsets["definitions"]["channel_level_offset_db"]
    assert "NOT comparable" in offsets["comparability"]["ripple_optimal_gain_db_horn"]
    markdown = X.study_to_report_markdown(study)
    assert "GAIN_EDGE_PINNED" in markdown
    assert "Measured channel level offset per crossover" in markdown


def test_widened_gain_range_yields_an_interior_optimum() -> None:
    """The owner's widened research range makes the same band's optimum expressible."""
    woofer, horn = _flat_pair(woofer_db=-20.0)
    ranges = C.DspRanges(gain_db_range=(-30.0, 0.0))
    study = X.run_crossover_study(_response(woofer, horn), Plan(),
                                  crossovers_hz=(1000.0,), delays_ms=(0.0,), ranges=ranges,
                                  ranges_source={"spec": "test.yaml", "spec_id": "spec-x"})
    assert study.ranking["gain_edge"]["pinned"] is False
    assert study.ranking["gain_edge"]["token"] is None
    assert study.ranking["best_point"] is not None
    winner = next(p for p in study.points if p.point_id == study.ranking["best_point"])
    assert winner.gain_db_horn == pytest.approx(-20.0, abs=1.0)
    assert study.validity["gain_range_db"] == [-30.0, 0.0]
    assert study.validity["gain_range_source"]["spec_id"] == "spec-x"
    # The default (library) range still pins the identical band.
    default = X.run_crossover_study(_response(woofer, horn), Plan(),
                                    crossovers_hz=(1000.0,), delays_ms=(0.0,))
    assert default.ranking["gain_edge"]["pinned"] is True
    assert default.validity["gain_range_db"] == list(C.DspRanges().gain_db_range)
    assert default.validity["gain_range_source"]["spec"] is None


def test_cli_ranges_reads_the_spec_dsp_block_and_refuses_a_missing_spec(tmp_path: Path) -> None:
    """The CLI range comes from the parsed spec; a missing spec is a typed refusal."""
    import yaml

    source = Path(__file__).resolve().parents[2] / X.DEFAULT_SPEC_REL
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    data["dsp"]["gain_db_range"] = [-30.0, 0.0]
    widened = tmp_path / "widened.yaml"
    widened.write_text(yaml.safe_dump(data), encoding="utf-8")

    ranges, provenance = X._cli_ranges(tmp_path, "widened.yaml")
    assert list(ranges.gain_db_range) == [-30.0, 0.0]
    assert provenance["spec_id"] == data["experiment_id"]
    assert provenance["gain_db_range"] == [-30.0, 0.0]
    assert len(X._default_levels(ranges)) == 31

    with pytest.raises(C.SchemaError, match="CROSSOVER_SPEC_MISSING"):
        X._cli_ranges(tmp_path, "absent.yaml")


def test_cli_isolation_one_refused_case_does_not_abort_the_run(tmp_path: Path,
                                                              monkeypatch: pytest.MonkeyPatch) -> None:
    """A sparse case is listed with its token; the admissible case still gets a report."""
    store = tmp_path / "system_runs"
    out = tmp_path / "out"
    records_root = tmp_path / "records"
    for name, exp in (("20260101T000001Z-good", "expA"), ("20260101T000002Z-sparse", "expB")):
        (store / "system" / exp / name / "run").mkdir(parents=True)
        rec = records_root / name
        rec.mkdir(parents=True)
        (rec / "on_axis.json").write_text(json.dumps(
            {"channels": {"woofer": {}, "horn": {}}, "validity_band_hz": [500.0, 2300.0]}),
            encoding="utf-8")

    spec = Path(__file__).resolve().parents[2] / X.DEFAULT_SPEC_REL
    real_run_case_study = X.run_case_study

    def fake(case_dir, records, **kwargs):
        if "sparse" in Path(case_dir).name:
            raise C.DataQualityError(
                "CROSSOVER_BAND_INSUFFICIENT: only 3 stored samples lie inside the declared "
                "band [500, 2300] Hz")
        fixture = X.synthetic_fixture()
        return X.run_crossover_study(fixture["response"], fixture["plan"],
                                     observations=fixture["observations"],
                                     crossovers_hz=(1000.0,), levels=(0.0,), delays_ms=(0.0,))

    monkeypatch.setattr(X, "run_case_study", fake)
    try:
        code = X.main(["--spec", str(spec), "--root", str(tmp_path), "--store", str(store),
                       "--out", str(out),
                       "--calibration-dir", str(records_root), "--no-synthetic",
                       "--case", "expA/20260101T000001Z-good",
                       "--case", "expB/20260101T000002Z-sparse"])
    finally:
        monkeypatch.setattr(X, "run_case_study", real_run_case_study)

    assert code == 0
    assert (out / "crossover_study_synthetic-fixture.md").is_file()
    refusals = json.loads((out / "case_refusals.json").read_text(encoding="utf-8"))
    assert len(refusals["refusals"]) == 1
    row = refusals["refusals"][0]
    assert row["case"] == "expB/20260101T000002Z-sparse"
    assert row["refused"] is True
    assert row["token"] == "CROSSOVER_BAND_INSUFFICIENT"
    assert row["samples_in_band"] is None or row["samples_in_band"] >= 0
    assert "only 3 stored samples" in row["reason"]
    pairing = json.loads((out / "pairing_funnel.json").read_text(encoding="utf-8"))
    assert [r["case"] for r in pairing["case_refusals"]] == ["expB/20260101T000002Z-sparse"]
    assert pairing["case_run"]["refused"] == ["expB/20260101T000002Z-sparse"]
    assert len(pairing["case_run"]["studied"]) == 1


def test_cli_all_refused_exits_one(tmp_path: Path,
                                   monkeypatch: pytest.MonkeyPatch) -> None:
    store = tmp_path / "system_runs"
    out = tmp_path / "out"
    records_root = tmp_path / "records"
    for name, exp in (("20260101T000003Z-a", "expA"), ("20260101T000004Z-b", "expB")):
        (store / "system" / exp / name / "run").mkdir(parents=True)
        rec = records_root / name
        rec.mkdir(parents=True)
        (rec / "on_axis.json").write_text(json.dumps(
            {"channels": {"woofer": {}, "horn": {}}, "validity_band_hz": [500.0, 2300.0]}),
            encoding="utf-8")

    def fake(case_dir, records, **kwargs):
        raise C.DataQualityError("CROSSOVER_BAND_INSUFFICIENT: only 2 stored samples")

    monkeypatch.setattr(X, "run_case_study", fake)
    code = X.main(["--spec", str(Path(__file__).resolve().parents[2] / X.DEFAULT_SPEC_REL),
                   "--root", str(tmp_path), "--store", str(store), "--out", str(out),
                   "--calibration-dir", str(records_root), "--no-synthetic", "--no-pairing",
                   "--case", "expA/20260101T000003Z-a", "--case", "expB/20260101T000004Z-b"])
    assert code == 1
    refusals = json.loads((out / "case_refusals.json").read_text(encoding="utf-8"))
    assert len(refusals["refusals"]) == 2
    assert {r["token"] for r in refusals["refusals"]} == {"CROSSOVER_BAND_INSUFFICIENT"}


def test_cli_does_not_swallow_an_unexpected_exception(tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the typed refusals are isolated; a genuine bug must still surface."""
    store = tmp_path / "system_runs"
    records_root = tmp_path / "records"
    (store / "system" / "expA" / "20260101T000005Z-a" / "run").mkdir(parents=True)
    rec = records_root / "20260101T000005Z-a"
    rec.mkdir(parents=True)
    (rec / "on_axis.json").write_text(json.dumps(
        {"channels": {"woofer": {}, "horn": {}}, "validity_band_hz": [500.0, 2300.0]}),
        encoding="utf-8")

    def broken(case_dir, records, **kwargs):
        raise KeyError("xo_ripple_db")

    monkeypatch.setattr(X, "run_case_study", broken)
    with pytest.raises(KeyError, match="xo_ripple_db"):
        X.main(["--spec", str(Path(__file__).resolve().parents[2] / X.DEFAULT_SPEC_REL),
                "--root", str(tmp_path), "--store", str(store), "--out", str(tmp_path / "o"),
                "--calibration-dir", str(records_root), "--no-synthetic", "--no-pairing",
                "--case", "expA/20260101T000005Z-a"])


def test_cli_max_points_default_covers_the_full_declared_grid() -> None:
    """The CLI sizes its ceiling from the spec grid, so a widened range is never truncated."""
    ranges = C.DspRanges(gain_db_range=(-30.0, 0.0))
    grid = (len(X.ALLOWED_CROSSOVERS_HZ) * len(ranges.crossover_types)
            * len(X._default_levels(ranges)) * len(X._default_delays(ranges)))
    assert grid == 465 > X.MAX_GRID_POINTS
    # A full-range study at that size is accepted; a deliberately smaller cap refuses loudly.
    study = X.run_crossover_study(_response(*_flat_pair()), Plan(), ranges=ranges,
                                  max_points=grid)
    assert len(study.points) == 465
    with pytest.raises(C.DataQualityError, match="CROSSOVER_GRID_TOO_LARGE"):
        X.run_crossover_study(_response(*_flat_pair()), Plan(), ranges=ranges, max_points=400)
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    study = X.run_crossover_study(_response(woofer, horn), Plan(),
                                  crossovers_hz=(1000.0,), delays_ms=(-0.5,))
    assert study.ranking["gain_edge"]["pinned"] is False
    assert study.ranking["gain_edge"]["token"] is None
    assert study.ranking["best_point"] is not None
    assert "best point" in X.study_to_report_markdown(study)


def test_slope_window_containing_a_stored_null_is_unavailable() -> None:
    """A stored dip inside the skirt window must refuse the slope, not be fitted as one."""
    woofer, horn = _flat_pair()
    null_index = _sample_index(1500.0)              # inside the fc=1000 lp skirt (1000..2000)
    woofer = np.array(woofer, copy=True)
    woofer[null_index] = woofer[null_index] * 10.0 ** (-60.0 / 20.0)
    study = X.run_crossover_study(_response(woofer, horn), Plan(),
                                  crossovers_hz=(1000.0,), levels=(0.0,), delays_ms=(0.0,))
    slopes = study.points[0].metrics["acoustic_slopes"]
    assert slopes["lowpass"]["status"] == "UNAVAILABLE"
    assert slopes["lowpass"]["reason"] == "SLOPE_WINDOW_NULL"
    assert slopes["lowpass_db_oct"] is None
    assert "null-masked stored sample" in slopes["lowpass"]["detail"]
    assert slopes["lowpass"]["window_hz"] == [1000.0, 2000.0]
    # The high-pass skirt (500..1000) holds no null and is still measurable, with its window
    # stated on the row.
    assert slopes["highpass"]["status"] == "MEASURED"
    assert slopes["highpass"]["window_hz"] == [500.0, 1000.0]
    assert slopes["highpass"]["n_samples"] >= X.MIN_SLOPE_SAMPLES
    markdown = X.study_to_report_markdown(study)
    assert "UNAVAILABLE: SLOPE_WINDOW_NULL" in markdown
    assert "[1000–2000 Hz" in markdown


def test_slope_window_outside_the_band_is_unavailable_not_a_band_wide_fit() -> None:
    """fc/2..fc that crosses the calibrated band edge is refused, never fitted band-wide."""
    woofer, horn = _flat_pair()
    response = _response(woofer, horn, calibration=_calibration_record(band=(900.0, 2300.0)))
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,))
    slopes = study.points[0].metrics["acoustic_slopes"]
    assert slopes["highpass"]["status"] == "UNAVAILABLE"
    assert slopes["highpass"]["reason"] == "SLOPE_WINDOW_EDGE"
    assert slopes["lowpass"]["status"] == "MEASURED"


# --------------------------------------------------------------------------- off-axis

def test_off_axis_null_is_caught_while_the_axial_sum_looks_good() -> None:
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    on_axis = _response(woofer, horn)
    vertical = _response(woofer, -horn, direction=_direction(elevation_deg=20.0))
    study = X.run_crossover_study(
        on_axis, Plan(), crossovers_hz=(1000.0,), levels=(-6.0,), delays_ms=(-0.5,),
        observations={"on_axis": on_axis, "v+20": vertical})
    point = study.points[0]
    assert point.metrics["xo_ripple_db"] == pytest.approx(0.0, abs=1e-9)
    assert point.metrics["null_flag"]["status"] == "FAIL: vertical/oblique null"
    assert point.metrics["vertical_cancel_worst_db"] == X.MAX_CANCEL_DEFICIT_DB
    assert point.metrics["vertical_cancel_p90_db"] > 10.0
    assert point.axis_status["crossover_physics"] == "FAIL: vertical/oblique null"
    # The documented references are named, never implicit.
    assert set(point.metrics["cancel_reference"]) == {"energy", "single_channel", "window"}
    # A vertical-null row can be Pareto but never the sole winner.
    assert study.ranking["winner"] is None
    assert study.ranking["admissible_rows"] == []


def test_healthy_window_has_no_null_and_no_penalty() -> None:
    woofer, horn = _flat_pair()
    on_axis = _response(woofer, horn)
    vertical = _response(0.5 * woofer, 0.5 * horn, direction=_direction(elevation_deg=20.0))
    study = X.run_crossover_study(
        on_axis, Plan(), crossovers_hz=(1000.0,), levels=(0.0,), delays_ms=(0.0,),
        observations={"on_axis": on_axis, "v+20": vertical})
    point = study.points[0]
    assert point.metrics["null_flag"]["status"] == "PASS"
    assert point.metrics["vertical_cancel_worst_db"] == pytest.approx(0.0, abs=1e-6)


# --------------------------------------------------------------------------- determinism / identity

def test_replay_is_byte_identical_and_case_identity_ignores_dsp() -> None:
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    response = _response(woofer, horn)
    first = X.run_crossover_study(response, Plan())
    second = X.run_crossover_study(response, Plan())
    assert first.to_json() == second.to_json()
    assert first.validity["identities"] == second.validity["identities"]

    other = X.run_crossover_study(response, Plan(), crossovers_hz=(800.0, 1200.0),
                                  levels=(0.0,), delays_ms=(0.0,))
    # DSP moved the derived analysis id ...
    assert other.validity["identities"]["analysis_id"] != \
        first.validity["identities"]["analysis_id"]
    # ... and left every source/solve/physics echo byte-identical.
    assert other.validity["identities"]["case_identity"] == \
        first.validity["identities"]["case_identity"]
    assert other.plan_id == first.plan_id and other.candidate_id == first.candidate_id
    assert X.case_identity(Plan()) == X.case_identity(Plan(plan_id="different-plan"))
    assert X.case_identity(Plan()) != X.case_identity(Plan(candidate_id="cand-2"))


def test_study_never_mutates_the_input_arrays() -> None:
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    response = _response(woofer, horn)
    before = {name: np.array(values, copy=True)
              for name, values in response.p_by_excitation.items()}
    X.run_crossover_study(response, Plan())
    for name, values in before.items():
        assert np.array_equal(response.p_by_excitation[name], values)
    assert response.p_total is None


# --------------------------------------------------------------------------- refusals

def test_phase_less_response_is_refused() -> None:
    magnitude_only = C.SystemResponse(
        frequencies_hz=FREQS, excitation_names=(), p_by_excitation=None,
        excitation_bases={}, p_total=None,
        magnitude_screen=np.ones(FREQS.shape), observation_directions=None,
        observation_angles_deg=None, fidelity="SCREEN_MAGNITUDE")
    with pytest.raises(C.PhaseUnavailable, match="CROSSOVER_PHASE_UNAVAILABLE"):
        X.run_crossover_study(magnitude_only, Plan())


def test_mixed_per_input_references_without_a_calibration_are_refused() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn, per_input=("V_rms", "normal_velocity_mps"))
    with pytest.raises(C.IncompatibleBasis, match=X.TOKEN_CALIBRATION_REQUIRED):
        X.run_crossover_study(response, Plan())


def test_single_channel_response_is_refused() -> None:
    woofer, _horn = _flat_pair()
    one = C.SystemResponse(
        frequencies_hz=FREQS, excitation_names=("woofer",),
        p_by_excitation={"woofer": woofer[:, None]},
        excitation_bases={"woofer": _basis()}, p_total=None, magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]), observation_angles_deg=None,
        fidelity="COUPLED_VENTED_FEM_BEM_LEM")
    with pytest.raises(C.DataQualityError, match="CROSSOVER_CHANNEL_MISSING"):
        X.run_crossover_study(one, Plan())


def test_missing_sphere_is_refused_only_when_sound_power_is_required() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,),
                                  levels=(0.0,), delays_ms=(0.0,))
    assert study.validity["sound_power"]["status"] == "UNAVAILABLE"
    assert study.validity["sound_power"]["token"] == X.TOKEN_NO_SPHERE
    assert "CTA-2034" in json_free_text(study.validity["sound_power"])
    with pytest.raises(C.DataQualityError, match=X.TOKEN_NO_SPHERE):
        X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                              delays_ms=(0.0,), require_sound_power=True)


def test_crossovers_outside_the_allowed_set_or_band_are_refused() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    with pytest.raises(C.DataQualityError, match="CROSSOVER_NOT_IN_ALLOWED_SET"):
        X.run_crossover_study(response, Plan(), crossovers_hz=(950.0,), levels=(0.0,),
                              delays_ms=(0.0,))
    calibrated = _response(woofer, horn, calibration=_calibration_record(band=(800.0, 1100.0)))
    with pytest.raises(C.DataQualityError, match="CROSSOVER_OUT_OF_BAND"):
        X.run_crossover_study(calibrated, Plan(), crossovers_hz=(1200.0,), levels=(0.0,),
                              delays_ms=(0.0,))


def test_observation_off_the_study_grid_is_refused_not_interpolated() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    shifted = np.geomspace(101.0, 9999.0, FREQS.size)
    off_grid = _response(woofer, horn, freqs=shifted)
    with pytest.raises(C.SchemaError, match="CROSSOVER_GRID_MISMATCH"):
        X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                              delays_ms=(0.0,),
                              observations={"on_axis": response, "v+20": off_grid})


def test_grid_over_the_bounded_ceiling_is_refused() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    with pytest.raises(C.DataQualityError, match="CROSSOVER_GRID_TOO_LARGE"):
        X.run_crossover_study(response, Plan(), max_points=10)


def test_a_nominal_reference_sum_is_refused_and_a_shared_one_is_admitted() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    point = C.DspPoint(crossover_type="LR4", xo_hz=1000.0, gain_db_woofer=0.0,
                       gain_db_horn=0.0, relative_delay_ms=0.0, polarity_woofer=1.0,
                       peq_bands_woofer=())
    nominal = reference.PresetSum(
        preset="lr4_1000_base", domain_id="on_axis", point=point,
        total_pa=np.ones((FREQS.size, 1), dtype=np.complex128),
        per_input_by_excitation={"woofer": "V_rms", "horn": "normal_velocity_mps"},
        shared_sensitivity_reference=False, refusal_reason="mixed references")
    with pytest.raises(reference.ReferenceError) as excinfo:
        X.run_crossover_study(response, Plan(), reference_sum=nominal)
    assert excinfo.value.token == "REFERENCE_SUM_NOT_PHYSICAL"

    shared = reference.PresetSum(
        preset="lr4_1000_base", domain_id="on_axis", point=point,
        total_pa=np.exp(-1j * 2.0 * np.pi * FREQS * 0.0)[:, None],
        per_input_by_excitation={"woofer": "V_rms", "horn": "V_rms"},
        shared_sensitivity_reference=True, refusal_reason=None)
    study = X.run_crossover_study(response, Plan(), reference_sum=shared)
    assert len(study.points) == 1
    assert study.points[0].point_id == "xo1000|LR4|pos|g+0.00|d+0.000"


# --------------------------------------------------------------------------- calibration record

def test_calibration_record_sets_state_band_and_status_token() -> None:
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    response = _response(woofer, horn, calibration=_calibration_record())
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(700.0, 1200.0),
                                  levels=(-6.0,), delays_ms=(-0.5,))
    assert study.calibration_id == "cal-0001"
    assert study.validity["calibration_state"] == X.TOKEN_CALIBRATED
    assert study.validity["calibration_quality"] == "DRIVER_INFORMED"
    assert study.validity["report_status"]["report_status"] == "DRIVER_INFORMED"
    assert study.validity["band_hz"] == [500.0, 2300.0]
    assert len(study.points) == 2


def test_measured_and_screen_tokens_stay_separate() -> None:
    woofer, horn = _flat_pair()
    measured = _response(woofer, horn,
                         calibration=_calibration_record(quality="MEASURED"))
    study = X.run_crossover_study(measured, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,))
    assert study.validity["report_status"]["report_status"] == "MEASURED"
    assert study.validity["model_fidelity"] == "COUPLED_VENTED_FEM_BEM_LEM"
    # A shared-basis response without a record is an installed proxy, never "measured".
    shared = X.run_crossover_study(_response(woofer, horn), Plan(), crossovers_hz=(1000.0,),
                                   levels=(0.0,), delays_ms=(0.0,))
    assert shared.validity["report_status"]["report_status"] == "INSTALLED_PROXY"
    assert shared.validity["calibration_quality"] == X.TOKEN_UNKNOWN


def test_unknown_quality_token_is_refused() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn, calibration=_calibration_record(quality="SCREEN"))
    with pytest.raises(C.DataQualityError, match="CROSSOVER_CALIBRATION_QUALITY_REFUSED"):
        X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                              delays_ms=(0.0,))


# --------------------------------------------------------------------------- null handling

def test_stored_null_is_bracketed_masked_and_reported() -> None:
    woofer, horn = _flat_pair()
    null_index = _sample_index(900.0)
    woofer = np.array(woofer, copy=True)
    woofer[null_index] = woofer[null_index] * 10.0 ** (-40.0 / 20.0)
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(900.0,), levels=(0.0,),
                                  delays_ms=(0.0,))
    point = study.points[0]
    assert [entry["channel"] for entry in point.metrics["nulls"]] == ["woofer"]
    entry = point.metrics["nulls"][0]
    assert entry["freq_hz"] == pytest.approx(FREQS[null_index])
    assert entry["bracket_hz"][0] < entry["freq_hz"] < entry["bracket_hz"][1]
    assert entry["resolved"] is False
    # The masked aggregate excludes the null (and its bracket); the raw one keeps it.
    assert point.metrics["xo_ripple_null_masked"] is True
    assert point.metrics["xo_ripple_raw_db"] > point.metrics["xo_ripple_db"] + 5.0
    excluded = study.validity["null_handling"]["excluded_frequencies_hz"]
    assert FREQS[null_index] in excluded
    assert study.validity["null_handling"]["interpolated"] is False
    assert study.ranking["null_handling"]["nulls_are_reported_separately"] is True


# --------------------------------------------------------------------------- sphere / sound power

def _fibonacci_sphere(count: int = 1024) -> np.ndarray:
    index = np.arange(count, dtype=np.float64) + 0.5
    z = 1.0 - 2.0 * index / count
    phi = index * np.pi * (3.0 - math.sqrt(5.0))
    radius = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    return np.stack([radius * np.cos(phi), radius * np.sin(phi), z], axis=1)


def _sphere_result(freqs: np.ndarray):
    directions = _fibonacci_sphere()
    points_m = directions * 2.0
    observation = SimpleNamespace(domain_id="observation:sphere",
                                 kind="spherical_observation", points_m=points_m,
                                 distance_m=2.0)
    pattern = 0.5 * (1.0 + directions[:, 2])
    p_pa = np.tile(pattern.astype(np.complex128), (freqs.size, 1))
    fields = tuple(
        SimpleNamespace(excitation_id=name, observation=observation, p_pa=p_pa.copy(),
                        basis=SimpleNamespace(per_input="V_rms"))
        for name in ("woofer", "horn"))
    return SimpleNamespace(
        frequencies_hz=np.asarray(freqs, dtype=np.float64),
        excitation_ids=("woofer", "horn"),
        observation_sets={"observation:sphere": observation},
        fields=fields, data_quality={})


def test_spherical_observation_gives_per_excitation_di_and_never_a_combined_di() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,), sphere=_sphere_result(FREQS))
    power = study.validity["sound_power"]
    assert power["status"] == "AVAILABLE"
    assert power["quadrature"] == "equal_area_fibonacci"
    assert set(power["per_excitation"]) == {"woofer", "horn"}
    for entry in power["per_excitation"].values():
        assert entry["per_input"] == "V_rms"
        assert entry["di_db"] == pytest.approx([4.7712] * FREQS.size, abs=1e-2)
    assert power["combined_di"]["status"] == "UNAVAILABLE"
    assert "not CTA-2034" in power["standard"]


# --------------------------------------------------------------------------- report

def test_report_markdown_is_deterministic_and_labelled() -> None:
    woofer, horn = _flat_pair(woofer_db=-6.0, horn_delay_ms=0.5)
    response = _response(woofer, horn, calibration=_calibration_record())
    study = X.run_crossover_study(response, Plan())
    markdown = X.study_to_report_markdown(study)
    assert markdown == X.study_to_report_markdown(study)
    for token in ("report-only", "DRIVER_INFORMED", "case_identity", "analysis_id",
                  "not a measurement", "CTA-2034", "acoustic HP dB/oct",
                  "vertical cancel worst dB", "headroom", "sound power"):
        assert token in markdown, token
    assert "crossover alignment only" in markdown


def test_bl_excitation_ids_route_to_the_right_dsp_channel() -> None:
    """The real cases name their ports vented/voltage + excitation:horn, not woofer/horn."""
    flat = np.ones(FREQS.shape, dtype=np.complex128)
    woofer = flat.copy()                 # loud, low-passed
    horn = 1e-3 * flat                   # 60 dB quieter, high-passed
    basis = _basis()
    response = C.SystemResponse(
        frequencies_hz=FREQS, excitation_names=("vented/voltage", "excitation:horn"),
        p_by_excitation={"vented/voltage": woofer[:, None], "excitation:horn": horn[:, None]},
        excitation_bases={"vented/voltage": basis, "excitation:horn": basis},
        p_total=None, magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]), observation_angles_deg=None,
        fidelity="COUPLED_VENTED_FEM_BEM_LEM")
    assert X.channel_for_excitation("vented/voltage") == "woofer"
    assert X.channel_for_excitation("excitation:horn") == "horn"
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,), levels=(0.0,),
                                  delays_ms=(0.0,))
    curve = np.asarray(study.points[0].curves_db_rel["on_axis"])
    below = curve[FREQS < 500.0]
    # If the voltage port had been routed to the high-pass, this band would be ~-60 dB.
    assert float(np.max(below)) == pytest.approx(0.0, abs=1e-6)
    assert float(np.max(curve[FREQS > 4000.0])) < -40.0
    with pytest.raises(C.DataQualityError, match="CROSSOVER_CHANNEL_UNRECOGNISED"):
        X.channel_for_excitation("observation:mystery")


def test_multi_direction_observation_expands_to_labelled_curves() -> None:
    woofer, horn = _flat_pair()
    cut = np.stack([horn, horn, horn], axis=1)
    directions = np.array([_direction(), _direction(elevation_deg=10.0),
                           _direction(elevation_deg=-10.0)])
    response = C.SystemResponse(
        frequencies_hz=FREQS, excitation_names=("woofer", "horn"),
        p_by_excitation={"woofer": np.stack([woofer, woofer, woofer], axis=1),
                         "horn": cut},
        excitation_bases={"woofer": _basis(), "horn": _basis()},
        p_total=None, magnitude_screen=None, observation_directions=directions,
        observation_angles_deg=None, fidelity="COUPLED_VENTED_FEM_BEM_LEM")
    study = X.run_crossover_study(response, Plan(), crossovers_hz=(1000.0,),
                                  levels=(0.0,), delays_ms=(0.0,))
    assert len(study.observation_labels) == 3
    assert study.observation_labels[0].endswith("el+0.0")
    declared = study.validity["angular_validity"]["declared_directions"]
    assert len(declared) == 3
    assert study.validity["angular_window_deg"]["declared_vertical_labels"]


def json_free_text(value) -> str:
    import json
    return json.dumps(value, sort_keys=True, default=str)


# --------------------------------------------------------------------------- real adapter

def test_band_slice_drops_samples_and_never_interpolates() -> None:
    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    sliced, dropped = X.band_slice(response, (500.0, 2300.0))
    assert np.all(sliced.frequencies_hz >= 500.0) and np.all(sliced.frequencies_hz <= 2300.0)
    # Every kept frequency is a stored sample; the dropped ones are listed, not resampled.
    assert set(np.round(sliced.frequencies_hz, 9)) <= set(np.round(FREQS, 9))
    assert set(np.round(dropped, 9)) == set(np.round(FREQS, 9)) - set(
        np.round(sliced.frequencies_hz, 9))
    assert sliced.frequencies_hz.size + len(dropped) == FREQS.size
    assert response.frequencies_hz.size == FREQS.size        # input untouched
    with pytest.raises(C.DataQualityError, match="CROSSOVER_BAND_INSUFFICIENT"):
        X.band_slice(response, (101.0, 102.0))


def _fixture_case(tmp_path: Path) -> Path:
    """Copy the committed BL headless fixture and declare its probe at 2 m."""
    import json
    import shutil

    source = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"
    case = tmp_path / "system_runs" / "system" / "fixture" / "20260101T000000Z-case"
    case.mkdir(parents=True)
    shutil.copytree(source, case / "run")
    compiled = case / "run" / "compiled-system.json"
    body = json.loads(compiled.read_text(encoding="utf-8"))
    for port in body.get("excitation_ports", []):
        if port.get("id") == "excitation:woofer":
            port["kind"] = "voltage"
    compiled.write_text(json.dumps(body, indent=2), encoding="utf-8")
    domains = dict(np.load(case / "run" / "domains.npz"))
    points = np.asarray(domains["d0002_c_0000"], dtype=np.float64)
    domains["d0002_c_0000"] = points / np.linalg.norm(points, axis=1)[:, None] * 2.0
    np.savez(case / "run" / "domains.npz", **domains)
    return case


def _fixture_record(case: Path, *, quality: str = "APPROXIMATION"):
    from hornlab_search.system import calibration as CAL
    from hornlab_search.system.boundarylab import bl_results as R

    result = R.read_bl_headless_result(case / "run")
    response = R.to_system_response(result, "observation:probe:on_axis",
                                    fidelity="INSTALLED_EXTERIOR_BEM")
    freqs = tuple(float(f) for f in np.asarray(result.frequencies_hz))
    n = len(freqs)
    bl = response.physics_provenance.get("bl_result") or {}
    return CAL.CalibrationRecord(
        kind="user_complex",
        channels={name: {"input_unit": response.excitation_bases[name].per_input,
                         "output_unit": "Pa", "target_per_input": "V_rms",
                         "freq_hz": list(freqs), "transfer_re": [1.0] * n,
                         "transfer_im": [0.0] * n}
                  for name in response.excitation_names},
        frequencies_hz=freqs, reference_v_rms=1.0, polarity=1,
        time_convention=C.TIME_CONVENTION, validity_band_hz=(100.0, 200.0),
        quality=quality, provenance={"source": "test"},
        identities={"case_id": "fixture",
                    "project_id": str(bl.get("project_sha256")),
                    "solve_id": str(bl.get("manifest_sha256")),
                    "source_geometry_hash": str(bl.get("source_geometry_hash")),
                    "domain_id": "observation:probe:on_axis"},
        assumptions={"transfer": "unit scalar"})


def test_lane_a_adapter_converts_a_sliced_synthetic_response() -> None:
    """The real adapter path: slice, then Lane A's apply_calibration, nothing re-derived here."""
    from hornlab_search.system import calibration as CAL

    woofer, horn = _flat_pair()
    response = _response(woofer, horn)
    band = (500.0, 2300.0)
    n = FREQS.size
    record = CAL.CalibrationRecord(
        kind="user_complex",
        channels={name: {"input_unit": basis.per_input, "output_unit": "Pa",
                         "target_per_input": "V_rms", "freq_hz": [float(f) for f in FREQS],
                         "transfer_re": [1.0] * n, "transfer_im": [0.0] * n}
                  for name, basis in response.excitation_bases.items()},
        frequencies_hz=tuple(float(f) for f in FREQS), reference_v_rms=1.0, polarity=1,
        time_convention=C.TIME_CONVENTION, validity_band_hz=band, quality="APPROXIMATION",
        provenance={"source": "test"},
        identities={"case_id": "synthetic", "project_id": "p", "solve_id": "s",
                    "source_geometry_hash": GEOM, "domain_id": "synthetic_probe"},
        assumptions={"transfer": "unit scalar"}, interpolation="bounded_linear_complex")
    sliced, dropped = X.band_slice(response, band)
    assert dropped and sliced.frequencies_hz.size == n - len(dropped)
    calibrated = CAL.apply_calibration(sliced, record)
    assert calibrated.frequencies_hz.shape == sliced.frequencies_hz.shape
    assert {basis.per_input for basis in calibrated.excitation_bases.values()} == {"V_rms"}
    assert calibrated.physics_provenance["calibration"]["calibration_id"] == \
        CAL.calibration_id(record)
    # A unit transfer keeps the stored pressure samples (RMS Pa per V) unchanged.
    for name in response.excitation_names:
        kept = np.isin(FREQS, sliced.frequencies_hz)
        np.testing.assert_allclose(calibrated.p_by_excitation[name],
                                   response.p_by_excitation[name][kept], rtol=1e-12)
    # The original response is untouched.
    assert response.p_total is None
    assert response.excitation_bases["horn"].per_input == "V_rms"


def test_real_case_study_refuses_a_case_with_too_few_in_band_samples(tmp_path: Path) -> None:
    """A 2-sample case cannot carry a crossover study; the refusal names the band, no fallback."""
    case = _fixture_case(tmp_path)
    record = _fixture_record(case)
    with pytest.raises(C.DataQualityError, match="CROSSOVER_BAND_INSUFFICIENT"):
        X.run_case_study(case, {"on_axis": record}, plan={"candidate_id": "case-fixture",
                                                          "plan_id": "plan-fixture"},
                         crossovers_hz=(700.0,), levels=(0.0,), delays_ms=(0.0,),
                         probes=(("on_axis", "observation:probe:on_axis"),),
                         allow_constant_transfer=True)


def test_unit_scalar_record_is_refused_unless_explicitly_opted_in(tmp_path: Path) -> None:
    """A frequency-flat transfer is an arbitrary relative level, never a calibration."""
    case = _fixture_case(tmp_path)
    record = _fixture_record(case)          # unit transfer: |T| = 1.0 on every channel
    assert X._transfer_is_frequency_flat(record) is True
    with pytest.raises(C.DataQualityError, match=X.CONSTANT_TRANSFER_TOKEN):
        X.run_case_study(case, {"on_axis": record},
                         plan={"candidate_id": "case-fixture", "plan_id": "plan-fixture"},
                         crossovers_hz=(700.0,), levels=(0.0,), delays_ms=(0.0,),
                         probes=(("on_axis", "observation:probe:on_axis"),))
    # With the explicit opt-in the guard is passed; the honest band refusal is what remains,
    # which proves the constant-transfer guard is the only thing that stopped the first call.
    with pytest.raises(C.DataQualityError, match="CROSSOVER_BAND_INSUFFICIENT"):
        X.run_case_study(case, {"on_axis": record},
                         plan={"candidate_id": "case-fixture", "plan_id": "plan-fixture"},
                         crossovers_hz=(700.0,), levels=(0.0,), delays_ms=(0.0,),
                         probes=(("on_axis", "observation:probe:on_axis"),),
                         allow_constant_transfer=True)


def test_a_frequency_shaped_record_is_not_treated_as_flat() -> None:
    from hornlab_search.system import calibration as CAL

    n = FREQS.size
    shaped = CAL.CalibrationRecord(
        kind="user_complex",
        channels={
            "woofer": {"input_unit": "V_rms", "output_unit": "Pa",
                       "target_per_input": "V_rms", "freq_hz": [float(f) for f in FREQS],
                       "transfer_re": [0.35] * n, "transfer_im": [0.0] * n},
            "horn": {"input_unit": "normal_velocity_mps", "output_unit": "Pa",
                     "target_per_input": "V_rms", "freq_hz": [float(f) for f in FREQS],
                     "transfer_re": [0.22 + 0.29 * i / (n - 1) for i in range(n)],
                     "transfer_im": [0.0] * n},
        },
        frequencies_hz=tuple(float(f) for f in FREQS), reference_v_rms=1.0, polarity=1,
        time_convention=C.TIME_CONVENTION, validity_band_hz=(500.0, 2300.0),
        quality="APPROXIMATION", provenance={"source": "test"},
        identities={"case_id": "synthetic", "project_id": "p", "solve_id": "s",
                    "source_geometry_hash": GEOM, "domain_id": "synthetic_probe"},
        assumptions={}, interpolation="bounded_linear_complex")
    assert X._transfer_is_frequency_flat(shaped) is False
    # A rescale-only channel (constant) beside a shaped one is fine: the set is not flat.
    assert X._transfer_is_frequency_flat(
        CAL.CalibrationRecord.from_dict({
            **shaped.to_dict(),
            "channels": {**shaped.to_dict()["channels"],
                         "woofer": {**shaped.to_dict()["channels"]["woofer"],
                                    "transfer_re": [0.353] * n}},
        })) is False


# --------------------------------------------------------------------------- terminal preview
#
# The terminal preview is exercised on synthetic fixtures only: no stored solve, no GPU, no
# Boundary Lab call. The "validated terminal" fixtures declare provenance values so the gate's
# accept/refuse logic is testable; they are contract fixtures, not evidence that such an
# artifact exists (none does in this checkout - see the diagnostic marker test).

_PREVIEW_FREQS = np.array([400.0, 500.0, 800.0, 1000.0, 2000.0, 2500.0])
_TERMINAL_BAND = (400.0, 2500.0)
_TERMINAL_GEOMETRY = "geom-terminal-1"
_TERMINAL_DOMAIN = "observation:probe:on_axis_2m"
_PINNED_BL_COMMIT = "15f9a89245a9adfec8c2f0006c164953ce381e58"
_PRODUCER_COMMIT = "0123456789abcdef0123456789abcdef01234567"

#: Per-test directory for the retained producer manifests the fixtures write.
_PRODUCER_STORE: Path | None = None
_ARTIFACT_SEQ = itertools.count(1)


@pytest.fixture(autouse=True)
def _terminal_producer_store(tmp_path: Path) -> Iterator[Path]:
    """Give every test its own directory for the retained producer artifacts it writes."""
    global _PRODUCER_STORE
    _PRODUCER_STORE = tmp_path
    try:
        yield tmp_path
    finally:
        _PRODUCER_STORE = None


def _retain_manifest(payload: dict) -> tuple[str, str]:
    """Write one retained producer manifest; return ``(path, sha256 of its own bytes)``."""
    assert _PRODUCER_STORE is not None, "the producer store fixture is not active"
    path = _PRODUCER_STORE / f"manifest-{next(_ARTIFACT_SEQ)}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return str(path), hashlib.sha256(path.read_bytes()).hexdigest()


def _terminal_identities(*, geometry: str = _TERMINAL_GEOMETRY,
                         domain: str = _TERMINAL_DOMAIN) -> dict:
    return {"case_id": "case-terminal-1", "project_id": "proj-terminal-1",
            "solve_id": "solve-terminal-1", "source_geometry_hash": geometry,
            "domain_id": domain}


def _terminal_basis(per_input: str, *, frame: str = _TERMINAL_DOMAIN,
                    geometry: str = _TERMINAL_GEOMETRY) -> C.SourceBasis:
    return C.SourceBasis(per_input=per_input, distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
                         angular_frame=frame, source_geometry_hash=geometry)


def _terminal_response(horn, woofer, *, per_input=("V_rms", "V_rms"),
                       provenance: dict | None = None,
                       fidelity: str = "COUPLED_VENTED_FEM_BEM_LEM",
                       geometry: str = _TERMINAL_GEOMETRY) -> C.SystemResponse:
    """Two excitation fields on the preview grid, one filter-able column per direction."""
    nf = _PREVIEW_FREQS.size
    h = np.asarray(horn, dtype=np.complex128)
    w = np.asarray(woofer, dtype=np.complex128)
    h = h.reshape(nf, 1) if h.ndim == 1 else h
    w = w.reshape(nf, 1) if w.ndim == 1 else w
    assert h.shape == w.shape and h.shape[0] == nf
    nobs = h.shape[1]
    frame = _TERMINAL_DOMAIN if nobs == 1 else "cartesian_dirs"
    if nobs == 1:
        directions = np.array([[0.0, 0.0, 1.0]])
    else:
        az = np.linspace(-0.6, 0.6, nobs)
        directions = np.stack([np.sin(az), np.zeros(nobs), np.cos(az)], axis=1)
    return C.SystemResponse(
        frequencies_hz=_PREVIEW_FREQS.copy(),
        excitation_names=("excitation:horn", "excitation:woofer"),
        p_by_excitation={"excitation:horn": h, "excitation:woofer": w},
        excitation_bases={"excitation:horn": _terminal_basis(per_input[0], frame=frame,
                                                             geometry=geometry),
                          "excitation:woofer": _terminal_basis(per_input[1], frame=frame,
                                                               geometry=geometry)},
        p_total=None, magnitude_screen=None,
        observation_directions=directions,
        observation_angles_deg=None,
        fidelity=fidelity,
        physics_provenance=dict(provenance or {}),
        data_quality={"quality": "SYNTHETIC"},
    )


def _terminal_record(*, transfers: dict | None = None, inputs=("V_rms", "V_rms"),
                     kind: str = "user_complex", quality: str = "DRIVER_INFORMED",
                     scenario: str = "REAL_DRIVER_INFORMED",
                     provenance: dict | None = None,
                     identities: dict | None = None) -> "CAL.CalibrationRecord":
    nf = _PREVIEW_FREQS.size
    transfers = dict(transfers or {})
    channels = {}
    for name, unit in zip(("excitation:horn", "excitation:woofer"), inputs):
        transfer = np.broadcast_to(
            np.asarray(transfers.get(name, 1.0 + 0.0j), dtype=np.complex128).reshape(-1),
            (nf,))
        channels[name] = {
            "input_unit": unit, "output_unit": "Pa", "target_per_input": "V_rms",
            "freq_hz": [float(f) for f in _PREVIEW_FREQS],
            "transfer_re": [float(v.real) for v in transfer],
            "transfer_im": [float(v.imag) for v in transfer],
            "delay_ms": 0.0, "gain_db": 0.0,
        }
    declared = {"driver_transfer_source": "identified", "method": "synthetic test fixture"}
    declared.update(provenance or {})
    return CAL.CalibrationRecord(
        kind=kind, channels=channels, frequencies_hz=tuple(float(f) for f in _PREVIEW_FREQS),
        reference_v_rms=1.0, polarity=1, time_convention=C.TIME_CONVENTION,
        validity_band_hz=_TERMINAL_BAND, quality=quality, provenance=declared,
        identities=dict(identities or _terminal_identities()),
        assumptions={"delay_ms": 0.0, "gain_db": 0.0}, scenario=scenario)


def _unit_record(response: C.SystemResponse, *, band=_TERMINAL_BAND) -> "CAL.CalibrationRecord":
    """The declared unit sandbox record (relative-only; never a validated terminal claim)."""
    return CAL.unit_normalized_record(
        response=response, coefficient=1.0, identities=_terminal_identities(
            geometry=str(response.excitation_bases[response.excitation_names[0]]
                         .source_geometry_hash)),
        validity_band_hz=band, description="terminal-preview test fixture")


def _terminal_filters(*, horn_delay_ms: float = 0.0, woofer_delay_ms: float = 0.0,
                      woofer_gain: float = 1.0, woofer_polarity: float = 1.0,
                      phase_rad: float = 0.0) -> dict:
    f = _PREVIEW_FREQS
    horn = np.exp(-2j * np.pi * f * horn_delay_ms * 1e-3)
    woofer = woofer_gain * woofer_polarity * np.exp(
        -2j * np.pi * f * woofer_delay_ms * 1e-3 + 1j * phase_rad)
    return {"excitation:horn": horn, "excitation:woofer": woofer}


def _bl_provenance(*, solve_kind: str = "coupled_bem_fem", status: str = "complete",
                   reader_commit: str = _PINNED_BL_COMMIT,
                   conversions: tuple | None = None,
                   source_geometry_hash: str = _TERMINAL_GEOMETRY,
                   domain: str = _TERMINAL_DOMAIN,
                   digests: bool = True,
                   producer_commit: str | None = _PRODUCER_COMMIT,
                   retain: bool = True,
                   digest_mismatch: bool = False) -> dict:
    """A Boundary Lab result block whose producer commit is bound to a retained manifest.

    ``retain=False`` leaves the digests declared but retains nothing (the reader-commit-only
    counterexample). ``digest_mismatch=True`` declares a digest that the retained bytes do not
    hash to. ``producer_commit=None`` retains a manifest without the producer's own field.
    """
    manifest = "a" * 64 if digests else None
    compiled = "b" * 64 if digests else None
    if conversions is None:
        conversions = tuple(
            {"excitation_id": name, "from_per_input": "V_rms", "to_per_input": "V_rms",
             "to_unit": "Pa", "from_unit": "Pa", "factor": 1.0,
             "basis_declared_by": "compiled-system"}
            for name in ("excitation:horn", "excitation:woofer"))
    bl = {
        "status": status,
        "solve_kind": solve_kind,
        "manifest_sha256": manifest,
        "compiled_system_sha256": compiled,
        "project_sha256": "c" * 64,
        # The reader's installed revision: the pinned commit here, so an implementation that
        # substituted it for the producer's commit would pass silently.
        "bl_install_commit": reader_commit,
        "source_geometry_hash": source_geometry_hash,
        "source_pins": [["src/blab/system_solve.py", "215-230", "d" * 64]],
    }
    if digests and retain:
        payload = {"schema": "boundary-lab-headless-result", "schema_version": 2}
        if producer_commit is not None:
            payload["producer_commit"] = producer_commit
        path, digest = _retain_manifest(payload)
        bl["manifest_path"] = path
        bl["manifest_sha256"] = "f" * 64 if digest_mismatch else digest
    return {
        "source": "boundary_lab_headless_result",
        "domain": {"domain_id": domain},
        "bl_result": bl,
        "unit_conversion": list(conversions),
    }


def _validated_identities(provenance: dict) -> dict:
    bl = provenance["bl_result"]
    return {"case_id": "case-terminal-1", "project_id": bl["project_sha256"],
            "solve_id": bl["manifest_sha256"],
            "source_geometry_hash": bl["source_geometry_hash"],
            "domain_id": provenance["domain"]["domain_id"]}


def _motion_response(cone, port, horn, *, per_input=("normal_velocity_mps",
                                                    "normal_velocity_mps",
                                                    "normal_velocity_mps")):
    """Cone/port/horn unit-velocity fields, all in one declared frame."""
    nf = _PREVIEW_FREQS.size
    names = ("excitation:cone", "excitation:port", "excitation:horn")
    arrays = [np.asarray(values, dtype=np.complex128).reshape(nf, 1)
              for values in (cone, port, horn)]
    return C.SystemResponse(
        frequencies_hz=_PREVIEW_FREQS.copy(),
        excitation_names=names,
        p_by_excitation=dict(zip(names, arrays)),
        excitation_bases={name: _terminal_basis(per_input[index])
                          for index, name in enumerate(names)},
        p_total=None, magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]),
        observation_angles_deg=None,
        fidelity="COUPLED_VENTED_FEM_BEM_LEM",
        physics_provenance={"source": "synthetic_motion_fixture"},
        data_quality={"quality": "SYNTHETIC"},
    )


def test_terminal_preview_matches_an_analytic_complex_combination() -> None:
    f = _PREVIEW_FREQS
    horn = np.array([0.5 + 0.3j, 0.4 - 0.2j, 0.9 + 0.1j, 1.2 - 0.4j, 0.7 + 0.6j, 0.3 - 0.1j])
    woofer = np.array([1.1 + 0.0j, 1.0 - 0.1j, 0.8 + 0.2j, 0.6 - 0.3j, 0.5 + 0.4j, 0.4 + 0.2j])
    raw = _terminal_response(horn, woofer)
    record = _unit_record(raw)
    bank = _terminal_filters(horn_delay_ms=0.35, woofer_gain=0.25, phase_rad=np.pi / 3.0)

    out = X.preview_terminal_sum(raw, record, bank)

    expected = (horn * bank["excitation:horn"]
                + woofer * bank["excitation:woofer"])
    np.testing.assert_allclose(out.p_total[:, 0], expected, rtol=0.0, atol=1e-15)
    # Two independent terms: neither branch is a power sum and no level is added.
    assert not np.allclose(out.p_total[:, 0], horn * bank["excitation:horn"]
                           + np.abs(woofer * bank["excitation:woofer"]), atol=1e-6)
    assert out.p_total.shape == (f.size, 1)
    assert np.iscomplexobj(out.p_total)


def test_terminal_preview_applies_the_calibration_transfer_exactly_once() -> None:
    horn = np.linspace(0.3 + 0.2j, 1.1 - 0.4j, _PREVIEW_FREQS.size)
    woofer = np.linspace(1.2 + 0.0j, 0.4 + 0.3j, _PREVIEW_FREQS.size)
    raw = _terminal_response(horn, woofer)
    transfer = {"excitation:horn": 0.5 * np.exp(0.1j * np.arange(_PREVIEW_FREQS.size)),
                "excitation:woofer": np.linspace(0.9, 0.6, _PREVIEW_FREQS.size) * (1 - 0.2j)}
    record = _terminal_record(transfers=transfer)
    bank = _terminal_filters(horn_delay_ms=0.1, woofer_gain=0.8)

    out = X.preview_terminal_sum(raw, record, bank)

    t_h = transfer["excitation:horn"]
    t_w = transfer["excitation:woofer"]
    expected = (horn * t_h * bank["excitation:horn"]
                + woofer * t_w * bank["excitation:woofer"])
    np.testing.assert_allclose(out.p_total[:, 0], expected, rtol=0.0, atol=1e-15)
    # The transfer is applied once: a doubly applied transfer is a different number.
    squared = (horn * t_h ** 2 * bank["excitation:horn"]
               + woofer * t_w ** 2 * bank["excitation:woofer"])
    assert np.max(np.abs(out.p_total[:, 0] - squared)) > 1e-3
    assert out.physics_provenance["calibration"]["calibration_id"] == CAL.calibration_id(record)
    assert out.physics_provenance["calibration"]["input_basis"] == {
        "excitation:horn": "V_rms", "excitation:woofer": "V_rms"}
    assert out.data_quality["calibrated"] is True
    assert out.data_quality["calibration_quality"] == "DRIVER_INFORMED"


def test_woofer_terminal_adds_cone_and_port_once_and_moves_them_together() -> None:
    nf = _PREVIEW_FREQS.size
    cone = np.linspace(1.0 + 0.2j, 0.4 + 0.1j, nf)
    port = np.linspace(0.2 - 0.3j, 0.9 + 0.2j, nf)
    horn = np.full(nf, 0.7 + 0.1j)
    v_cone = np.linspace(0.05 + 0.01j, 0.02 - 0.004j, nf)
    v_port = np.linspace(-0.01 + 0.02j, 0.03 + 0.005j, nf)
    motion = _motion_response(cone, port, horn)

    combined = X.combine_woofer_terminal(
        motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
        cone_velocity_per_v=v_cone, port_velocity_per_v=v_port)

    assert combined.excitation_names == ("excitation:horn", "excitation:woofer")
    assert "excitation:port" not in combined.excitation_names
    assert "excitation:cone" not in combined.excitation_names
    expected = cone * v_cone + port * v_port
    np.testing.assert_allclose(combined.p_by_excitation["excitation:woofer"][:, 0],
                               expected, rtol=0.0, atol=1e-18)
    np.testing.assert_allclose(combined.p_by_excitation["excitation:horn"][:, 0],
                               horn, rtol=0.0, atol=0.0)
    assert combined.excitation_bases["excitation:woofer"].per_input == "V_rms"
    assert combined.excitation_bases["excitation:horn"].per_input == "normal_velocity_mps"
    block = combined.physics_provenance["woofer_terminal"]
    assert block["terms"] == ["cone", "port"]
    assert block["passive_terms_added_once"] is True
    assert block["network_provenance"] == "caller_declared"
    assert "no independent port" in block["moved_together"]

    # One woofer filter moves both passive terms together, exactly once.
    record = _unit_record(combined)
    f_w = np.exp(-2j * np.pi * _PREVIEW_FREQS * 0.42e-3)
    out = X.preview_terminal_sum(
        combined, record,
        {"excitation:horn": np.zeros(nf, dtype=np.complex128), "excitation:woofer": f_w})
    np.testing.assert_allclose(out.p_total[:, 0], f_w * expected, rtol=0.0, atol=1e-18)
    doubled = f_w * (2.0 * cone * v_cone + 2.0 * port * v_port)
    assert np.max(np.abs(out.p_total[:, 0] - doubled)) > 1e-3


def test_woofer_terminal_sealed_and_blocked_port_limits() -> None:
    nf = _PREVIEW_FREQS.size
    cone = np.linspace(0.8 + 0.1j, 0.3 - 0.2j, nf)
    port = np.linspace(0.4 + 0.3j, 0.9 - 0.1j, nf)
    horn = np.ones(nf, dtype=np.complex128)
    v_cone = np.linspace(0.06, 0.01, nf) + 0.0j
    motion = _motion_response(cone, port, horn)

    blocked = X.combine_woofer_terminal(
        motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
        cone_velocity_per_v=v_cone, port_velocity_per_v=np.zeros(nf))
    np.testing.assert_allclose(blocked.p_by_excitation["excitation:woofer"][:, 0],
                               cone * v_cone, rtol=0.0, atol=0.0)
    assert blocked.physics_provenance["woofer_terminal"]["terms"] == ["cone", "port"]

    sealed_motion = C.SystemResponse(
        frequencies_hz=_PREVIEW_FREQS.copy(),
        excitation_names=("excitation:cone", "excitation:horn"),
        p_by_excitation={"excitation:cone": cone[:, None], "excitation:horn": horn[:, None]},
        excitation_bases={
            "excitation:cone": _terminal_basis("normal_velocity_mps"),
            "excitation:horn": _terminal_basis("normal_velocity_mps")},
        p_total=None, magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]),
        observation_angles_deg=None, fidelity="COUPLED_VENTED_FEM_BEM_LEM",
        physics_provenance={"source": "synthetic_motion_fixture"},
        data_quality={"quality": "SYNTHETIC"})
    sealed = X.combine_woofer_terminal(
        sealed_motion, cone_excitation="excitation:cone", cone_velocity_per_v=v_cone)
    assert sealed.excitation_names == ("excitation:horn", "excitation:woofer")
    np.testing.assert_allclose(sealed.p_by_excitation["excitation:woofer"][:, 0],
                               cone * v_cone, rtol=0.0, atol=0.0)
    assert sealed.physics_provenance["woofer_terminal"]["branch"] == "sealed_or_blocked_port"

    # The port term vanishes continuously: each reduction brings the terminal to cone-only.
    previous = np.inf
    for scale in (1.0, 0.5, 0.1, 0.0):
        mixed = X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
            cone_velocity_per_v=v_cone, port_velocity_per_v=scale * np.linspace(-0.01, 0.03, nf))
        gap = float(np.max(np.abs(mixed.p_by_excitation["excitation:woofer"][:, 0]
                                  - cone * v_cone)))
        assert gap <= previous + 1e-18
        previous = gap
    assert previous == 0.0

    # Units and shapes are enforced, never rescaled silently.
    with pytest.raises(C.IncompatibleBasis, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            _motion_response(cone, port, horn, per_input=("V_rms", "normal_velocity_mps",
                                                         "normal_velocity_mps")),
            cone_excitation="excitation:cone", port_excitation="excitation:port",
            cone_velocity_per_v=v_cone, port_velocity_per_v=v_cone)
    with pytest.raises(C.DataQualityError, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
            cone_velocity_per_v=v_cone, port_velocity_per_v=np.ones(nf + 1))
    with pytest.raises(C.DataQualityError, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
            cone_velocity_per_v=v_cone, port_velocity_per_v=None)
    with pytest.raises(C.DataQualityError, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", cone_velocity_per_v=v_cone,
            port_velocity_per_v=v_cone)
    with pytest.raises(C.DataQualityError, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", port_excitation="excitation:cone",
            cone_velocity_per_v=v_cone, port_velocity_per_v=v_cone)
    with pytest.raises(C.DataQualityError, match=X.TOKEN_WOOFER_TERMINAL):
        X.combine_woofer_terminal(
            motion, cone_excitation="excitation:cone", port_excitation="excitation:port",
            cone_velocity_per_v=v_cone, port_velocity_per_v=v_cone,
            terminal_name="excitation:horn")


def test_terminal_preview_polarity_and_delay_signs() -> None:
    nf = _PREVIEW_FREQS.size
    horn = np.full(nf, 1.0 + 0.0j)
    woofer = np.full(nf, 1.0 + 0.0j)
    raw = _terminal_response(horn, woofer)
    record = _unit_record(raw)

    cancelled = X.preview_terminal_sum(
        raw, record,
        _terminal_filters(woofer_polarity=-1.0))
    np.testing.assert_allclose(cancelled.p_total, 0.0, atol=1e-15)

    tau_ms = 0.25
    delayed = X.preview_terminal_sum(raw, record, _terminal_filters(horn_delay_ms=tau_ms))
    expected = np.exp(-2j * np.pi * _PREVIEW_FREQS * tau_ms * 1e-3) + 1.0
    np.testing.assert_allclose(delayed.p_total[:, 0], expected, rtol=0.0, atol=1e-15)
    # The sign convention is the contract's exp(+j omega t): a positive delay is a negative
    # phase. At 1000 Hz a 0.25 ms delay is -90 deg, so the sum's phase is -45 deg.
    index = int(np.where(_PREVIEW_FREQS == 1000.0)[0][0])
    assert abs(np.angle(delayed.p_total[index, 0]) - (-np.pi / 4.0)) < 1e-12

    negative = X.preview_terminal_sum(raw, record, _terminal_filters(horn_delay_ms=-tau_ms))
    np.testing.assert_allclose(negative.p_total[:, 0], np.conj(expected), rtol=0.0, atol=1e-15)
    assert abs(np.angle(negative.p_total[index, 0]) - (np.pi / 4.0)) < 1e-12


def test_terminal_preview_applies_the_same_dsp_at_every_angle() -> None:
    nf = _PREVIEW_FREQS.size
    nobs = 5
    horn = np.stack([np.linspace(0.4 + 0.1j * j, 1.0 - 0.05j * j, nf) for j in range(nobs)],
                    axis=1)
    woofer = np.stack([np.linspace(1.0 - 0.1j * j, 0.5 + 0.02j * j, nf) for j in range(nobs)],
                      axis=1)
    raw = _terminal_response(horn, woofer)
    record = _unit_record(raw)
    bank = _terminal_filters(horn_delay_ms=0.2, woofer_gain=0.7)

    out = X.preview_terminal_sum(raw, record, bank)

    for j in range(nobs):
        np.testing.assert_allclose(
            out.p_total[:, j],
            horn[:, j] * bank["excitation:horn"] + woofer[:, j] * bank["excitation:woofer"],
            rtol=0.0, atol=1e-15)
    # A per-observation (per-angle) filter is not a terminal filter and is refused.
    with pytest.raises(C.DataQualityError, match="shared by all angles"):
        X.preview_terminal_sum(
            raw, record,
            {"excitation:horn": np.repeat(bank["excitation:horn"][:, None], nobs, axis=1),
             "excitation:woofer": bank["excitation:woofer"]})


def test_terminal_preview_refuses_an_independent_port_control() -> None:
    nf = _PREVIEW_FREQS.size
    raw = _terminal_response(np.full(nf, 0.5 + 0.0j), np.full(nf, 1.0 + 0.0j))
    record = _unit_record(raw)
    bank = _terminal_filters()
    port = np.exp(-2j * np.pi * _PREVIEW_FREQS * 0.1e-3)

    with pytest.raises(C.DataQualityError, match=X.TOKEN_INDEPENDENT_PORT):
        X.preview_terminal_sum(raw, record, {**bank, "excitation:port": port})
    with pytest.raises(C.DataQualityError, match=X.TOKEN_INDEPENDENT_PORT):
        X.preview_terminal_sum(
            _motion_response(np.ones(nf), np.ones(nf), np.ones(nf)), record, bank)
    with pytest.raises(C.DataQualityError, match="only horn and woofer terminals"):
        X.preview_terminal_sum(raw, record, {"excitation:horn": bank["excitation:horn"]})
    with pytest.raises(C.DataQualityError, match="transfer_basis"):
        X.preview_terminal_sum(raw, record, bank, transfer_basis="measured")


def test_terminal_preview_refuses_missing_or_wrong_passive_provenance() -> None:
    nf = _PREVIEW_FREQS.size
    horn = np.full(nf, 0.6 + 0.2j)
    woofer = np.full(nf, 1.0 - 0.1j)
    bank = _terminal_filters(horn_delay_ms=0.15, woofer_gain=0.5)

    # (1) No BL provenance and a relative-only sandbox record: unproven.
    plain = _terminal_response(horn, woofer)
    sandbox = _unit_record(plain)
    with pytest.raises(C.DataQualityError, match=X.TOKEN_TERMINAL_UNPROVEN):
        X.preview_terminal_sum(plain, sandbox, bank, transfer_basis="validated_terminal")

    # (2) A normal-velocity horn port is not a voltage terminal, whatever the name says.
    velocity_horn = _terminal_response(
        horn, woofer, per_input=("normal_velocity_mps", "V_rms"),
        provenance=_bl_provenance())
    with pytest.raises(C.DataQualityError, match=X.TOKEN_TERMINAL_UNPROVEN):
        X.preview_terminal_sum(
            velocity_horn,
            _terminal_record(identities=_validated_identities(_bl_provenance())),
            bank, transfer_basis="validated_terminal")

    # (3) An exterior (decoupled) solve, a partial result, a missing digest pair and a missing
    # terminal conversion are all present-but-wrong, not silently accepted.
    for provenance, token in (
        (_bl_provenance(solve_kind="exterior_bem"), X.TOKEN_TERMINAL_MISMATCH),
        (_bl_provenance(status="running"), X.TOKEN_TERMINAL_MISMATCH),
        (_bl_provenance(digests=False), X.TOKEN_TERMINAL_UNPROVEN),
        (_bl_provenance(conversions=()), X.TOKEN_TERMINAL_UNPROVEN),
    ):
        response = _terminal_response(horn, woofer, provenance=provenance)
        with pytest.raises(C.DataQualityError, match=token):
            X.preview_terminal_sum(
                response, _terminal_record(identities=_validated_identities(provenance)),
                bank, transfer_basis="validated_terminal")

    # (4) A drive()-style velocity conversion can never be a passive-inclusive terminal when no
    # coupled solve backs it.
    with pytest.raises(C.DataQualityError, match=X.TOKEN_TERMINAL_MISMATCH):
        X.preview_terminal_sum(
            _terminal_response(horn, woofer),
            _terminal_record(kind="driver_informed", quality="DRIVER_INFORMED"),
            bank, transfer_basis="validated_terminal")

    # (5) The diagnostic basis keeps the relative experiment but states the refusal: it never
    # claims a validated terminal transfer.
    out = X.preview_terminal_sum(plain, sandbox, bank)
    marker = out.physics_provenance["terminal_basis"]
    assert marker["basis"] == "diagnostic"
    assert marker["validated_terminal_transfer"] is False
    assert marker["token"] == X.TOKEN_TERMINAL_NOT_VALIDATED
    assert "normal-velocity horn port" in marker["reason"]
    assert marker["observed"]["per_input"] == {
        "excitation:horn": "V_rms", "excitation:woofer": "V_rms"}
    assert marker["observed"]["calibration_scenario"] == "GEOMETRY_NORMALIZED"
    assert X.TOKEN_INDEPENDENT_PORT in marker["port_control"]
    assert marker["grid"]["samples"] == nf


def test_terminal_preview_accepts_only_a_proven_passive_inclusive_basis() -> None:
    nf = _PREVIEW_FREQS.size
    horn = np.full(nf, 0.6 + 0.2j)
    woofer = np.full(nf, 1.0 - 0.1j)
    bank = _terminal_filters(horn_delay_ms=0.15, woofer_gain=0.5)

    # A coupled Boundary Lab voltage port (contract fixture: the recorded provenance values a
    # real artifact would have to carry; this is not evidence that one exists).
    provenance = _bl_provenance()
    response = _terminal_response(horn, woofer, provenance=provenance)
    transfers = {"excitation:horn": 1.0 / 2.83 * np.exp(0.05j * np.arange(nf)),
                 "excitation:woofer": 1.0 / 2.83 + 0.0j}
    record = _terminal_record(transfers=transfers, quality="MEASURED",
                              scenario="MEASURED_VALIDATED",
                              provenance={"driver_transfer_source": "measured",
                                          "validation": {"method": "contract fixture"}},
                              identities=_validated_identities(provenance))

    out = X.preview_terminal_sum(response, record, bank, transfer_basis="validated_terminal")
    carried = out.physics_provenance["terminal_basis"]
    assert carried["basis"] == "validated_terminal"
    assert carried["source"] == "bl_coupled_voltage_port"
    assert carried["bl"]["solve_kind"] == "coupled_bem_fem"
    assert carried["bl"]["manifest_sha256"] == provenance["bl_result"]["manifest_sha256"]
    assert carried["bl"]["compiled_system_sha256"] == "b" * 64
    # The producer's commit is bound to the retained manifest's own bytes; the reader's installed
    # revision is recorded beside it as metadata and admits nothing.
    assert carried["bl"]["producer_commit"] == _PRODUCER_COMMIT
    assert carried["bl"]["producer_manifest_sha256"] == hashlib.sha256(
        Path(provenance["bl_result"]["manifest_path"]).read_bytes()).hexdigest()
    assert carried["bl"]["reader_commit_used"] == _PINNED_BL_COMMIT
    assert "bl_install_commit" not in carried["bl"]
    assert carried["grid"] == {"samples": nf, "first_hz": 400.0, "last_hz": 2500.0,
                               "interpolated": False}
    assert carried["terminals"]["excitation:horn"]["per_input"] == "V_rms"
    assert carried["calibration"]["calibration_id"] == CAL.calibration_id(record)
    assert len(carried["digest"]) == 16
    expected = (horn * transfers["excitation:horn"] * bank["excitation:horn"]
                + woofer * transfers["excitation:woofer"] * bank["excitation:woofer"])
    np.testing.assert_allclose(out.p_total[:, 0], expected, rtol=0.0, atol=1e-15)

    # A measured/identified complex transfer without BL provenance is the other accepted basis.
    measured = _terminal_record(transfers=transfers, quality="MEASURED",
                                scenario="MEASURED_VALIDATED",
                                provenance={"driver_transfer_source": "documented_physical_model",
                                            "validation": {"method": "contract fixture"}})
    out_measured = X.preview_terminal_sum(
        _terminal_response(horn, woofer), measured, bank, transfer_basis="validated_terminal")
    assert out_measured.physics_provenance["terminal_basis"]["source"] == (
        "measured_complex_terminal_transfer")

    # A synthetic driver scenario is relative-only: it is never upgraded to a terminal transfer.
    synthetic = _terminal_record(kind="driver_informed", quality="APPROXIMATION",
                                 scenario="SYNTHETIC_DRIVER_SCENARIO",
                                 provenance={"driver_transfer_source": "synthetic"})
    with pytest.raises(C.DataQualityError, match=X.TOKEN_TERMINAL_UNPROVEN):
        X.preview_terminal_sum(
            _terminal_response(horn, woofer), synthetic, bank,
            transfer_basis="validated_terminal")


def test_the_wired_gate_binds_the_producer_commit_and_refuses_reader_equality_alone() -> None:
    """The production gate (:func:`terminal_transfer_provenance`) and the helper agree."""
    from hornlab_search.system.boundarylab import bl_results as BL

    nf = _PREVIEW_FREQS.size
    horn = np.full(nf, 0.6 + 0.2j)
    woofer = np.full(nf, 1.0 - 0.1j)

    def gate(provenance: dict) -> dict:
        response = _terminal_response(horn, woofer, provenance=provenance)
        return X.terminal_transfer_provenance(
            response, _terminal_record(identities=_validated_identities(provenance)))

    # (a) reader-commit equality alone, retaining no manifest: REFUSED with the binding token.
    unbound = _bl_provenance(retain=False)
    assert unbound["bl_result"]["bl_install_commit"] == BL.BL_INSTALL_COMMIT == _PINNED_BL_COMMIT
    with pytest.raises(C.DataQualityError, match=CAL.TERMINAL_TOKEN_MANIFEST_MISSING):
        gate(unbound)

    # (b) an addressed manifest that is absent from disk: REFUSED.
    absent = _bl_provenance(retain=False)
    absent["bl_result"]["manifest_path"] = str(_PRODUCER_STORE / "never-written.json")
    with pytest.raises(C.DataQualityError, match=CAL.TERMINAL_TOKEN_MANIFEST_MISSING):
        gate(absent)

    # (c) bytes that do not hash to the declared digest: REFUSED.
    with pytest.raises(C.DataQualityError, match=CAL.TERMINAL_TOKEN_MANIFEST_DIGEST_MISMATCH):
        gate(_bl_provenance(digest_mismatch=True))

    # (d) a digest-clean manifest with no producer commit field: REFUSED.
    with pytest.raises(C.DataQualityError, match=CAL.TERMINAL_TOKEN_COMMIT_MISSING) as exc:
        gate(_bl_provenance(producer_commit=None))
    assert "BL_INSTALL_COMMIT is not a substitute" in str(exc.value)

    # (e) the bound producer commit: ADMITTED, and the reader's pin is metadata only.
    carried = gate(_bl_provenance())["bl"]
    assert carried["producer_commit"] == _PRODUCER_COMMIT != _PINNED_BL_COMMIT
    assert carried["reader_commit_used"] == _PINNED_BL_COMMIT

    # (f) the same rule for the helper, so the two cannot disagree.
    response = _terminal_response(horn, woofer, provenance=_bl_provenance(retain=False))
    record = _terminal_record(identities=_validated_identities(_bl_provenance(retain=False)))
    with pytest.raises(C.DataQualityError, match=CAL.TERMINAL_TOKEN_MANIFEST_MISSING):
        CAL.require_coupled_all_vrms_terminal(response, record)
    assert CAL.COUPLED_SOLVE_KINDS == X.TERMINAL_SOLVE_KINDS


def test_positive_terminal_replay_matches_the_frozen_v2_dsp_point() -> None:
    # Frozen v2 identity tokens (never edited by this lane).
    assert X.METRICS_SCHEMA == "crossover_metrics_v2"
    assert X.STUDY_DOMAIN == "system.crossover_study_v1"
    # The stored v2 study's regression fixture names this DSP point; the id scheme is frozen.
    assert X.point_id(800.0, "LR4", 1.0, -18.0, -0.5) == "xo800|LR4|pos|g-18.00|d-0.500"

    nf = FREQS.size
    horn = np.full(nf, 0.8 + 0.2j)
    woofer = np.full(nf, 1.0 - 0.15j)
    raw = C.SystemResponse(
        frequencies_hz=np.array(FREQS, dtype=np.float64),
        excitation_names=("excitation:horn", "excitation:woofer"),
        p_by_excitation={"excitation:horn": horn[:, None], "excitation:woofer": woofer[:, None]},
        excitation_bases={"excitation:horn": _terminal_basis("V_rms", frame="synthetic_probe"),
                          "excitation:woofer": _terminal_basis("V_rms",
                                                               frame="synthetic_probe")},
        p_total=None, magnitude_screen=None,
        observation_directions=np.array([[0.0, 0.0, 1.0]]),
        observation_angles_deg=None, fidelity="COUPLED_VENTED_FEM_BEM_LEM",
        physics_provenance={"source": "synthetic_test_fixture"},
        data_quality={"quality": "SYNTHETIC"})
    record = _unit_record(raw, band=(float(FREQS[0]), float(FREQS[-1])))

    point = C.DspPoint(crossover_type="LR4", xo_hz=800.0, gain_db_woofer=0.0,
                       gain_db_horn=-18.0, relative_delay_ms=-0.5, polarity_woofer=1.0)
    by_channel = sys_dsp.filter_bank(point, np.asarray(FREQS, dtype=np.float64))
    bank = {"excitation:horn": by_channel["horn"],
            "excitation:woofer": by_channel["woofer"]}
    engine = combine.combine(raw, bank, {name: 1.0 for name in raw.excitation_names})

    replayed = X.preview_terminal_sum(raw, record, bank)

    # The preview is the frozen v2 summation, applied once, byte for byte.
    np.testing.assert_array_equal(replayed.p_total, engine.p_total)
    np.testing.assert_allclose(
        replayed.p_total[:, 0],
        horn * bank["excitation:horn"] + woofer * bank["excitation:woofer"],
        rtol=0.0, atol=1e-13)
    assert replayed.physics_provenance["terminal_basis"]["validated_terminal_transfer"] is False
