"""Study browser: bounded summaries, bounded curves, bounded Pareto table and the compare verdict.

The report here is a small hand-written ``system.crossover_study_v1`` JSON: the stored reports are
3-4 MB each (465 DSP points plus the markdown body) and must not be copied into tests, so this file
writes only the fields ``data_hw_study`` reads -- 230 synthetic points with real metric keys, a
ranking block and a validity block.  Nothing recomputes a number: every value is copied from the JSON.

No CPU solve, no GPU, no mesher, no network: the module only reads the store.

Not covered offline: a real generated report (its 465 points, the markdown body and the
``comparison_point`` block a replay writes), and the Chrome UI that renders these views.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw_study as STUDY  # noqa: E402

FREQS = (100.0, 125.0, 160.0, 200.0)
POINT_COUNT = 230
CASE_KEY = "bl_src/20261119T000000Z-solved-1-aaaa"
CALIBRATION_ID = "0123456789abcdef"


# --------------------------------------------------------------------------- synthetic report

def _point(index: int, freqs=FREQS) -> dict:
    """One DSP point with the metric keys the browser copies; ``eq_max_boost_db`` is absent on
    the fourth point so a missing metric can be seen to stay missing."""
    metrics = {
        "xo_band_hz": [float(freqs[0]), float(freqs[-1])],
        "xo_ripple_db": round(0.05 * index, 3),
        "xo_ripple_null_masked": False,
        "vertical_cancel_p90_db": round(-1.0 - 0.01 * index, 3),
        "seat_variation_db": round(0.5 + 0.001 * index, 4),
        "directivity_step_abs_db": round(0.2 + 0.002 * index, 4),
    }
    if index != 3:
        metrics["eq_max_boost_db"] = round(0.75 + 0.003 * index, 4)
    return {
        "point_id": f"P{index:03d}",
        "fc_hz": float(600 + index),
        "order": "LR4",
        "polarity_woofer": 1.0,
        "gain_db_horn": 0.0,
        "relative_delay_ms": 0.0,
        "metrics": metrics,
        "curves_db_rel": {"on_axis": [0.0, -0.1, 0.1, 0.0],
                          "vertical_20": [-1.0, -1.2, -0.9, -1.1]},
        "axis_status": {"crossover_physics": "SCREEN", "sum_ripple": "PASS"},
    }


def _report(*, band=(100.0, 200.0), quality="APPROXIMATION", freqs=FREQS,
            case_key=CASE_KEY) -> dict:
    points = [_point(index, freqs) for index in range(1, POINT_COUNT + 1)]
    per_input = {"excitation:woofer": "V_rms", "excitation:horn": "V_rms"}
    return {
        "schema": "system.crossover_study_v1",
        "candidate_id": "cand-1",
        "plan_id": "plan-1",
        "calibration_id": CALIBRATION_ID,
        "frequencies_hz": [float(f) for f in freqs],
        "observation_labels": ["on_axis", "vertical_20"],
        "points": points,
        "ranking": {
            "axes": ["xo_ripple_db", "vertical_cancel_p90_db"],
            "directions": {"on_axis": "on_axis", "vertical": ["vertical_20"]},
            "top_k": 5,
            "best_point": "P229",
            "best_status": "SCREEN",
            "winner": "P229",
            "winner_is": "best_point",
            "winner_status": "PROVISIONAL",
            "admissible_winner": "P230",
            "admissible_rows": ["P229", "P230"],
            "pareto_frontier": [point["point_id"] for point in points],
            "constraints": {"min_gain_db": -6.0},
            "required_level_offsets": {"on_axis": 0.0},
            "null_handling": {"depth_threshold_db": 12.0, "interpolated": False},
            "identities": {"analysis_id": "analysis-1", "candidate_id": "cand-1"},
        },
        "validity": {
            "case_key": case_key,
            "candidate_id": "cand-1",
            "plan_id": "plan-1",
            "calibration_id": CALIBRATION_ID,
            "band_hz": [float(band[0]), float(band[1])],
            "stored_frequencies_hz": [float(f) for f in freqs],
            "study_domain": "system.crossover_study_v1",
            "calibration_state": "CALIBRATED",
            "calibration_quality": quality,
            "calibration_per_input": per_input,
            "on_axis_label": "on_axis",
            "angular_window_deg": {"vertical": [-20.0, 20.0],
                                   "horizontal": [-30.0, 30.0],
                                   "min_off_axis_deg": 10.0},
            "model_fidelity": "INSTALLED_EXTERIOR_BEM",
            "gain_range_db": [-6.0, 6.0],
            "headroom_excursion": {"status": "UNAVAILABLE"},
            "sound_power": {"status": "UNAVAILABLE"},
            "numerical_confidence": {"status": "SINGLE_MESH"},
            "null_handling": {"depth_threshold_db": 12.0, "interpolated": False},
            "curves": [
                {"label": "on_axis", "domain_id": "observation:probe:on_axis",
                 "azimuth_deg": 0.0, "elevation_deg": 0.0, "per_input": per_input,
                 "calibration_id": CALIBRATION_ID, "angular_frame": "az_el",
                 "sum_basis": "calibrated per-input V_rms",
                 "distance_m": {"excitation:woofer": 2.0, "excitation:horn": 2.0}},
                {"label": "vertical_20", "domain_id": "observation:vertical-polar",
                 "azimuth_deg": 0.0, "elevation_deg": -20.0, "per_input": per_input,
                 "calibration_id": CALIBRATION_ID, "angular_frame": "az_el",
                 "sum_basis": "calibrated per-input V_rms",
                 "distance_m": {"excitation:woofer": 2.0, "excitation:horn": 2.0}},
            ],
        },
    }


def _write(store: Path, name: str, payload: dict, *, folder: str = "crossover_study_fixture") -> str:
    path = store / "system" / folder / f"crossover_study_{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    return path.relative_to(store).as_posix()


@pytest.fixture()
def env(tmp_path: Path):
    root = tmp_path / "repo"
    store = root / "system_runs"
    rel = _write(store, "synthetic", _report())
    return SimpleNamespace(root=root, store=store, rel=rel)


# --------------------------------------------------------------------------- 1. summary rows

def test_hw_studies_summarises_the_report_with_counts_band_quality_and_best_point(env) -> None:
    out = STUDY.hw_studies(env.root, env.store)

    assert out["count"] == 1 and out["skipped"] == []
    row = out["studies"][0]
    assert row["file"] == env.rel
    assert row["schema"] == "system.crossover_study_v1"
    assert row["case_key"] == CASE_KEY
    assert row["band_hz"] == [100.0, 200.0]
    assert row["calibration_quality"] == "APPROXIMATION"
    assert row["best_point"] == "P229" and row["best_status"] == "SCREEN"
    assert row["points"] == POINT_COUNT
    assert row["pareto"] == POINT_COUNT
    assert row["frequencies"] == len(FREQS)
    assert row["observation_labels"] == ["on_axis", "vertical_20"]
    assert row["model_fidelity"] == "INSTALLED_EXTERIOR_BEM"


# --------------------------------------------------------------------------- 2. detail bounds

def test_hw_study_detail_serves_curves_only_for_the_requested_points(env) -> None:
    requested = ["P001", "P002", "P003", "P004", "P005", "P006"]

    out = STUDY.hw_study_detail(env.root, env.store, env.rel, points=requested)

    assert out["requested_curve_points"] == requested[:STUDY.MAX_CURVE_POINTS]
    assert out["curves_served_for"] == ["P001", "P002", "P003", "P004"]
    # best_point and admissible_winner are always shipped, but never with their curves
    assert out["points"]["P229"]["point_id"] == "P229"
    assert out["points"]["P230"]["point_id"] == "P230"
    assert "curves_db_rel" not in out["points"]["P229"]
    assert "curves_db_rel" not in out["points"]["P230"]
    assert out["points"]["P001"]["curves_db_rel"] == {"on_axis": [0.0, -0.1, 0.1, 0.0],
                                                      "vertical_20": [-1.0, -1.2, -0.9, -1.1]}
    assert out["points"]["P001"]["metrics"]["xo_ripple_db"] == 0.05
    assert out["points"]["P001"]["fc_hz"] == 601.0
    assert set(out["points"]) == {"P229", "P230", "P001", "P002", "P003", "P004"}
    assert out["limits"] == {"max_detail_points": STUDY.MAX_DETAIL_POINTS,
                             "max_curve_points": STUDY.MAX_CURVE_POINTS,
                             "max_pareto_rows": STUDY.MAX_PARETO_ROWS}


def test_hw_study_detail_caps_the_pareto_table_and_copies_metrics_verbatim(env) -> None:
    out = STUDY.hw_study_detail(env.root, env.store, env.rel, points=["P001"])

    assert out["counts"] == {"points": POINT_COUNT, "pareto": POINT_COUNT}
    assert len(out["ranking"]["pareto_frontier"]) == STUDY.MAX_PARETO_ROWS
    rows = out["ranking"]["pareto_rows"]
    assert len(rows) == STUDY.MAX_PARETO_ROWS

    source = _report()["points"]
    by_id = {point["point_id"]: point for point in source}
    for row in rows:
        metrics = by_id[row["point_id"]]["metrics"]
        for axis in STUDY.PARETO_AXES:
            assert row[axis] == metrics.get(axis), (row["point_id"], axis)
    # an absent metric stays absent (None), it is never derived or defaulted to 0.0
    assert rows[2]["point_id"] == "P003" and rows[2]["eq_max_boost_db"] is None
    assert rows[3]["point_id"] == "P004" and rows[3]["eq_max_boost_db"] == 0.762
    assert rows[0]["xo_ripple_db"] == 0.05


def test_hw_study_detail_reports_an_unknown_point_id_without_adding_a_key(env) -> None:
    out = STUDY.hw_study_detail(env.root, env.store, env.rel,
                                points=["P001", "no-such-point"])

    assert out["unknown_point_ids"] == ["no-such-point"]
    assert out["curves_served_for"] == ["P001"]
    assert "no-such-point" not in out["points"]
    assert set(out["points"]) == {"P229", "P230", "P001"}


def test_hw_study_detail_trims_the_bulky_validity_and_curve_fields(env) -> None:
    out = STUDY.hw_study_detail(env.root, env.store, env.rel)

    curves = out["validity"]["curves"]
    assert [entry["label"] for entry in curves] == ["on_axis", "vertical_20"]
    for entry in curves:
        assert set(entry) == set(STUDY.CURVE_FIELDS)
        assert "distance_m" not in entry            # summarised, not duplicated per curve
    assert out["frequencies_hz"] == [float(f) for f in FREQS]
    assert out["ranking"]["best_point"] == "P229"
    assert "report" not in out["ranking"]          # the markdown body is never shipped


# --------------------------------------------------------------------------- 3. containment

def test_hw_study_detail_refuses_a_path_outside_the_store(env, tmp_path: Path) -> None:
    outside = env.root / "outside.json"
    outside.write_text(json.dumps(_report()), encoding="utf-8")

    with pytest.raises(STUDY.StudyBrowseError, match="must be store-relative"):
        STUDY.hw_study_detail(env.root, env.store, "../outside.json")
    with pytest.raises(STUDY.StudyBrowseError, match="must be store-relative"):
        STUDY.hw_study_detail(env.root, env.store, "system/../../outside.json")
    with pytest.raises(STUDY.StudyBrowseError, match="inside the store"):
        STUDY.hw_study_detail(env.root, env.store, str(outside))
    # the same report inside the store is served
    assert STUDY.hw_study_detail(env.root, env.store, env.rel)["file"] == env.rel


# --------------------------------------------------------------------------- 4. compare

def test_hw_study_compare_accepts_two_compatible_reports(env) -> None:
    twin = _write(env.store, "twin", _report(), folder="crossover_study_twin")

    out = STUDY.hw_study_compare(env.root, env.store, [env.rel, twin])

    assert out["compatible"] is True and out["reasons"] == []
    assert out["files"] == [env.rel, twin]
    assert out["common_frequencies_hz"] == [float(f) for f in FREQS]
    assert [entry["band_hz"] for entry in out["studies"]] == [[100.0, 200.0], [100.0, 200.0]]
    assert out["studies"][0]["per_input"]["excitation:woofer"] == "V_rms"


@pytest.mark.parametrize("overrides, expected", [
    ({"band": (90.0, 200.0)}, "different valid bands"),
    ({"quality": "MEASURED"}, "calibration quality classes"),
    ({"freqs": (100.0, 125.0, 160.0, 250.0)}, "different frequency grids"),
])
def test_hw_study_compare_refuses_each_mismatched_dimension(env, overrides, expected) -> None:
    variant = _write(env.store, "variant", _report(**overrides), folder="crossover_study_variant")

    out = STUDY.hw_study_compare(env.root, env.store, [env.rel, variant])

    assert out["compatible"] is False
    assert len(out["reasons"]) == 1, out["reasons"]
    assert expected in out["reasons"][0]
    # the numbers are still reported beside the refusal; they are never ranked together
    assert out["studies"][0]["summary"]["best_point"] == "P229"


def test_hw_study_compare_needs_two_and_allows_at_most_four_reports(env) -> None:
    with pytest.raises(STUDY.StudyBrowseError, match="at least two"):
        STUDY.hw_study_compare(env.root, env.store, [env.rel])
    with pytest.raises(STUDY.StudyBrowseError, match="at least two"):
        STUDY.hw_study_compare(env.root, env.store, [])

    five = [_write(env.store, f"copy{index}", _report(), folder=f"crossover_study_copy{index}")
            for index in range(1, 6)]
    with pytest.raises(STUDY.StudyBrowseError, match="at most 4"):
        STUDY.hw_study_compare(env.root, env.store, five)
    assert len(STUDY.hw_study_compare(env.root, env.store, five[:4])["files"]) == 4
