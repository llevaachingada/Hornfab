"""Lane B metrics tests — the 2026-12-01 adversarial-correction acceptance set.

Every fixture here is synthetic or a literal copy of the *recorded* on-axis dB curves of the two
regression cases, so this file is hermetic: no solver, no GPU, no Boundary Lab, no file IO and no
dependence on Lane A's record builder changing.

What is pinned (P0-1 .. P0-10):
* raw vs masked ripple regression on ``case-98b4310e`` (21.763746 / 0.376672 dB) and
  ``case-7dee2536`` (14.261579 / 0.419827 dB);
* filtered branch slopes differ from the summed tilt and are labelled SIMULATED;
* normalized directivity removes a spectral tilt and refuses behind an on-axis null;
* a 3- and a 4-sample-in-window case refuse with a named token;
* EQ demand above the cap is visible with its residual;
* a missing objective marks a POINT incomplete instead of emptying the axis;
* no winner when no point is admissible; gain AND delay boundary flags;
* negative-polarity rows exist and are ranked;
* the null detector's sign and worst-direction selection are audited;
* a second run is byte-identical.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import crossover_study as X  # noqa: E402

_GRID = np.unique(np.concatenate([
    np.geomspace(100.0, 10000.0, 49), np.array(X.ALLOWED_CROSSOVERS_HZ)]))

#: The two recorded cases' stored frequency grids (identical, 17 samples 526.6 .. 2281.1 Hz).
RECORDED_FREQS = np.array([
    526.6, 577.1, 632.5, 693.1, 759.7, 832.6, 912.4, 1000.0, 1096.0, 1201.1, 1316.4,
    1442.7, 1581.1, 1732.9, 1899.1, 2081.4, 2281.1])

#: ``case-98b4310e`` point ``xo800|LR4|pos|g-21.00|d-0.500``: on-axis dB relative to the band max.
RECORDED_DB_98B4310E = np.array([
    -6.528203302895804, -1.8422986952316478, -23.606044901479855, -2.5842340173760974,
    -2.7196893488243816, -3.0963617550719853, -2.9697919563959374, -2.870112196801294,
    -2.8693949485350956, -2.0853257417841498, -1.2178693277609511, -1.1638801723155012,
    -1.4018501561040857, -0.999638369764206, -0.4823536728717883, 0.0, -0.3949108681620288])

#: ``case-7dee2536`` point ``xo800|LR4|pos|g-18.00|d-0.500``: same quantity.
RECORDED_DB_7DEE2536 = np.array([
    -6.378973768851772, -4.264210365411724, -18.5257890062269, -4.369476282457594,
    -4.7125837575642535, -4.939553334561417, -4.529523118504592, -4.519726099393903,
    -4.915302515077023, -3.650595409097992, -2.077455476337054, -1.4932467497498028,
    -1.4384059609566364, -1.5981383058732188, -1.6341088371469468, -0.4741626202448934, 0.0])

#: The bracketed stored nulls the studies masked (577.1 / 632.5 / 693.1 and 1899.1 / 2081.4 /
#: 2281.1 Hz): excluded from the masked diagnostic only.
RECORDED_EXCLUDED_HZ = np.array([577.1, 632.5, 693.1, 1899.1, 2081.4, 2281.1])

RECORDED_BAND_HZ = (526.6, 2281.1)

GEOM = "synthetic-geometry"


# --------------------------------------------------------------------------- fixtures

class Plan:
    """A minimal StagePlanV1 stand-in: only the fields this lane reads."""

    def __init__(self, candidate_id: str = "metrics-cand", plan_id: str = "metrics-plan"):
        self.candidate_id = candidate_id
        self._plan_id = plan_id

    def to_dict(self) -> dict:
        return {"candidate_id": self.candidate_id, "plan_id": self._plan_id,
                "asset_id": "asset", "spec_id": "spec",
                "case_dir": "system_runs/system/synthetic/case", "horn_physical_solve_id": None,
                "horn_mesh_sha256": None, "horn_design_hash": None, "pose_geometry_id": None,
                "full_domain_mesh_path": None, "source_group": None}

    def plan_id(self) -> str:
        return self._plan_id


def _basis() -> C.SourceBasis:
    return C.SourceBasis(per_input="V_rms", distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
                         angular_frame="synthetic_probe", source_geometry_hash=GEOM)


def _direction(elevation_deg: float = 0.0, azimuth_deg: float = 0.0):
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    return (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))


def _response(woofer: np.ndarray, horn: np.ndarray, *, freqs: np.ndarray = _GRID,
              direction=_direction()) -> C.SystemResponse:
    basis = _basis()
    return C.SystemResponse(
        frequencies_hz=np.asarray(freqs, dtype=np.float64),
        excitation_names=("woofer", "horn"),
        p_by_excitation={"woofer": np.asarray(woofer, dtype=np.complex128)[:, None],
                         "horn": np.asarray(horn, dtype=np.complex128)[:, None]},
        excitation_bases={"woofer": basis, "horn": basis},
        p_total=None, magnitude_screen=None,
        observation_directions=np.asarray([direction], dtype=np.float64),
        observation_angles_deg=None, fidelity="COUPLED_VENTED_FEM_BEM_LEM",
        physics_provenance={"source": "synthetic_metrics_test"},
        data_quality={"quality": "SYNTHETIC"})


def _flat_pair(*, woofer_db: float = 0.0, horn_delay_ms: float = 0.0,
               freqs: np.ndarray = _GRID):
    woofer = np.full(freqs.shape, 10.0 ** (woofer_db / 20.0) + 0.0j)
    horn = np.exp(-1j * 2.0 * np.pi * freqs * horn_delay_ms * 1e-3)
    return woofer, horn


def _excluded_mask(freqs: np.ndarray) -> np.ndarray:
    return np.isin(np.round(freqs, 6), np.round(RECORDED_EXCLUDED_HZ, 6))


def _admit(freqs: np.ndarray, fc: float, band: tuple[float, float],
           excluded: np.ndarray | None = None) -> dict:
    excluded = (np.zeros(freqs.shape, dtype=bool) if excluded is None
                else np.asarray(excluded, dtype=bool))
    db = np.zeros(freqs.shape, dtype=np.float64)
    lo, hi = fc * 2.0 ** -0.5, fc * 2.0 ** 0.5
    return X._admissibility(
        fc=fc, band_hz=band,
        xo_stats=X._window_stats(freqs, lo, hi, fc=fc),
        common_stats=X._window_stats(freqs, band[0], band[1], fc=fc),
        xo_block=X._ripple_block(freqs=freqs, db=db, lo=lo, hi=hi, excluded=excluded, fc=fc,
                                 meaning="test"),
        null_flag={"sparse": False})


# --------------------------------------------------------------------------- P0-1 raw/masked

@pytest.mark.parametrize("db, raw_expected, masked_expected", [
    (RECORDED_DB_98B4310E, 21.763746206248207, 0.3766724062476037),
    (RECORDED_DB_7DEE2536, 14.261578640815177, 0.41982723516751363),
])
def test_raw_and_masked_ripple_regression_on_the_recorded_cases(db, raw_expected,
                                                               masked_expected) -> None:
    """The v2 metric must reproduce the recorded raw/masked pair byte-for-byte (P0-1)."""
    excluded = _excluded_mask(RECORDED_FREQS)
    block = X._ripple_block(freqs=RECORDED_FREQS, db=db, lo=800.0 * 2.0 ** -0.5,
                            hi=800.0 * 2.0 ** 0.5, excluded=excluded, fc=800.0,
                            meaning="crossover_window")
    assert block["raw_db"] == pytest.approx(raw_expected, abs=1e-9)
    assert block["masked_db"] == pytest.approx(masked_expected, abs=1e-9)
    # The masked value is a diagnostic: the raw list keeps every sample, the kept list is exact.
    assert block["n_samples"] == 8
    assert block["n_kept"] == 5
    assert block["samples_hz"] == [577.1, 632.5, 693.1, 759.7, 832.6, 912.4, 1000.0, 1096.0]
    assert block["masked_hz"] == [577.1, 632.5, 693.1]
    assert block["kept_hz"] == [759.7, 832.6, 912.4, 1000.0, 1096.0]
    assert block["delta_db"] == pytest.approx(raw_expected - masked_expected, abs=1e-9)
    assert block["primary"] == "raw" and block["masked_role"] == "diagnostic"
    assert block["coverage_fraction"] < 1.0 and block["max_gap_oct"] <= X.MAX_XO_GAP_OCT
    # A 5-sample masked window is never allowed to speak for the 8 recorded samples.
    assert block["raw_db"] > 10.0 * block["masked_db"]


def test_regression_fixtures_match_the_recorded_numbers() -> None:
    """The constants carried in the module are the acceptance numbers, not an aspiration."""
    assert X.REGRESSION_FIXTURES["case-98b4310e"]["xo_ripple_raw_db"] == 21.763746206248207
    assert X.REGRESSION_FIXTURES["case-98b4310e"]["xo_ripple_db"] == 0.3766724062476037
    assert X.REGRESSION_FIXTURES["case-7dee2536"]["xo_ripple_raw_db"] == 14.261578640815177
    assert X.REGRESSION_FIXTURES["case-7dee2536"]["xo_ripple_db"] == 0.41982723516751363


# --------------------------------------------------------------------------- P0-3 slopes

def test_branch_slopes_differ_from_the_sum_tilt_and_are_labelled() -> None:
    """A known LR4 HP/LP pair: the branches are steep, the summed tilt is ~0 (P0-3)."""
    study = X.run_crossover_study(_response(*_flat_pair()), Plan(),
                                  crossovers_hz=(1000.0,), levels=(0.0,), delays_ms=(0.0,))
    metrics = study.points[0].metrics
    branches = metrics["branch_slopes"]
    tilt = metrics["acoustic_slopes"]
    assert branches["label"] == "SIMULATED"
    assert branches["is_measurement"] is False
    assert branches["status"] == "MEASURED"
    # The horn branch rises through its high-pass, the woofer branch falls through its low-pass.
    assert branches["horn_highpass_db_oct"] > 12.0
    assert branches["woofer_lowpass_db_oct"] < -12.0
    # The summed response is an allpass: its tilt is ~0, i.e. NOT a branch slope.
    assert abs(tilt["highpass_db_oct"]) < 0.1
    assert abs(tilt["lowpass_db_oct"]) < 0.1
    assert abs(branches["horn_highpass_db_oct"] - tilt["highpass_db_oct"]) > 10.0
    # The legacy field keeps its old numbers but says what it is and what supersedes it.
    assert tilt["meaning"] == "TOTAL_RESPONSE_TILT"
    assert tilt["superseded_by"] == "branch_slopes"
    assert branches["sum_tilt_highpass_db_oct"] == pytest.approx(tilt["highpass_db_oct"])
    assert branches["sum_tilt_lowpass_db_oct"] == pytest.approx(tilt["lowpass_db_oct"])
    # Each branch entry carries its own window, so a refusal is attributable.
    assert branches["horn_highpass"]["window_hz"] == [500.0, 1000.0]
    assert branches["woofer_lowpass"]["window_hz"] == [1000.0, 2000.0]


def test_branch_slope_is_unavailable_outside_the_declared_band() -> None:
    """A skirt window that crosses the band edge refuses with a token instead of fitting."""
    freqs = np.unique(np.concatenate([np.linspace(700.0, 1400.0, 15),
                                      np.array([1000.0])]))
    woofer = np.ones(freqs.shape, dtype=np.complex128)
    horn = np.ones(freqs.shape, dtype=np.complex128)
    study = X.run_crossover_study(_response(woofer, horn, freqs=freqs), Plan(),
                                  crossovers_hz=(800.0,), levels=(0.0,), delays_ms=(0.0,))
    branches = study.points[0].metrics["branch_slopes"]
    assert branches["horn_highpass"]["status"] == "UNAVAILABLE"
    assert branches["horn_highpass"]["reason"] == X.SLOPE_WINDOW_EDGE
    assert branches["horn_highpass_db_oct"] is None


# --------------------------------------------------------------------------- P0-4 directivity

def _totals(freqs: np.ndarray, extra: dict[str, np.ndarray]) -> tuple[dict, dict]:
    totals_pa = {"on_axis": None, **{k: v.astype(np.complex128)[:, None]
                                     for k, v in extra.items()}}
    totals_pa["on_axis"] = extra["on_axis"].astype(np.complex128)[:, None]
    totals_db = {k: (20.0 * np.log10(np.maximum(np.abs(v), 1e-30))).reshape(-1)
                 for k, v in totals_pa.items()}
    return totals_pa, totals_db


def test_normalized_directivity_removes_a_synthetic_spectral_tilt() -> None:
    """Flat directivity + a 6 dB tilt must report a ~0 transition, not a 6 dB step (P0-4)."""
    freqs = np.geomspace(500.0, 2000.0, 61)
    tilt = (freqs / 500.0) ** 0.5                    # +3 dB/oct across the whole band
    on_axis = tilt
    off_axis = 0.5 * tilt                            # a constant -6.02 dB, i.e. flat directivity
    totals_pa, totals_db = _totals(freqs, {"on_axis": on_axis, "v+20": off_axis})
    band = np.ones(freqs.shape, dtype=bool)
    result = X._normalized_directivity(
        freqs=freqs, totals_pa=totals_pa, totals_db=totals_db, on_axis_label="on_axis",
        window=["v+20"], fc=1000.0, band=band, excluded=np.zeros(freqs.shape, dtype=bool))
    assert result["status"] == "MEASURED"
    assert result["normalized_transition_db"] == pytest.approx(0.0, abs=1e-9)
    assert result["transition_abs_db"] == pytest.approx(0.0, abs=1e-9)
    # The diagnostic per-direction step is also ~0 (there is no directivity change).
    assert result["per_direction"]["v+20"]["step_db"] == pytest.approx(0.0, abs=1e-9)
    # The legacy raw-level step WOULD report the tilt as directivity: that is the defect.
    low = (freqs >= 500.0) & (freqs <= 1000.0)
    high = (freqs >= 1000.0) & (freqs <= 2000.0)
    raw_low = float(np.mean(totals_db["v+20"][low]))
    raw_high = float(np.mean(totals_db["v+20"][high]))
    assert abs(raw_high - raw_low) > 1.0
    assert result["method"].startswith("D(theta,f) = 20 log10(|P(theta,f)| / |P(reference,f)|)")


def test_normalized_directivity_refuses_behind_an_on_axis_null() -> None:
    """Dividing by an on-axis null would invent directivity: refuse with its token (P0-4)."""
    freqs = np.geomspace(500.0, 2000.0, 61)
    on_axis = np.ones(freqs.shape, dtype=np.complex128)
    on_axis[20] = 1e-8                              # a spectral null inside the low skirt
    off_axis = np.full(freqs.shape, 0.5, dtype=np.complex128)
    totals_pa, totals_db = _totals(freqs, {"on_axis": np.abs(on_axis),
                                           "v+20": np.abs(off_axis)})
    totals_pa["on_axis"] = on_axis[:, None]
    band = np.ones(freqs.shape, dtype=bool)
    result = X._normalized_directivity(
        freqs=freqs, totals_pa=totals_pa, totals_db=totals_db, on_axis_label="on_axis",
        window=["v+20"], fc=1000.0, band=band, excluded=np.zeros(freqs.shape, dtype=bool))
    assert result["status"] == "UNAVAILABLE"
    assert result["reason"] == X.DIRECTIVITY_ON_AXIS_NULL
    assert result["on_axis_null"]["detected"] is True
    assert result["normalized_transition_db"] is None


def test_normalized_directivity_refuses_a_shallow_notch_as_the_axis_reference() -> None:
    """A 7.7 dB on-axis notch is not a real axis response (P0-4).

    The old guard only rejected samples 60 dB below the band maximum, so this notch passed and
    every off-axis level at that frequency was divided by the notch: it looked 7.7 dB louder
    than the true directivity (a gain where the design has one). The local-dip rule now refuses.
    """
    freqs = np.geomspace(500.0, 2000.0, 61)
    notch_depth_db = 7.7
    on_axis = np.ones(freqs.shape, dtype=np.complex128)
    on_axis[20] = 10.0 ** (-notch_depth_db / 20.0)   # inside the low skirt (500 .. 1000 Hz)
    off_axis = np.full(freqs.shape, 0.5, dtype=np.complex128)   # a true -6.02 dB, flat
    totals_pa, totals_db = _totals(freqs, {"on_axis": np.abs(on_axis),
                                           "v+20": np.abs(off_axis)})
    totals_pa["on_axis"] = on_axis[:, None]
    band = np.ones(freqs.shape, dtype=bool)
    result = X._normalized_directivity(
        freqs=freqs, totals_pa=totals_pa, totals_db=totals_db, on_axis_label="on_axis",
        window=["v+20"], fc=1000.0, band=band, excluded=np.zeros(freqs.shape, dtype=bool))
    assert result["status"] == "UNAVAILABLE"
    assert result["reason"] == X.DIRECTIVITY_ON_AXIS_NULL
    assert result["on_axis_null"]["detected"] is True
    assert result["on_axis_null"]["frequencies_hz"] == [pytest.approx(float(freqs[20]))]
    assert result["on_axis_null"]["notches"][0]["depth_db"] == pytest.approx(notch_depth_db)
    assert result["normalized_transition_db"] is None


def test_directivity_without_an_off_axis_direction_is_explicitly_unavailable() -> None:
    freqs = np.geomspace(500.0, 2000.0, 21)
    totals_pa = {"on_axis": np.ones((freqs.size, 1), dtype=np.complex128)}
    totals_db = {"on_axis": np.zeros(freqs.size)}
    result = X._normalized_directivity(
        freqs=freqs, totals_pa=totals_pa, totals_db=totals_db, on_axis_label="on_axis",
        window=[], fc=1000.0, band=np.ones(freqs.shape, dtype=bool),
        excluded=np.zeros(freqs.shape, dtype=bool))
    assert result["status"] == "UNAVAILABLE"
    assert result["reason"] == X.DIRECTIVITY_NO_OFF_AXIS


# --------------------------------------------------------------------------- P0-2 admissibility

def test_admissibility_refuses_a_three_sample_window_with_its_token() -> None:
    freqs = np.array([700.0, 900.0, 1100.0])
    result = _admit(freqs, 800.0, (400.0, 1600.0))
    assert result["status"] == "REFUSED"
    assert X.XO_WINDOW_TOO_SPARSE in result["tokens"]
    assert result["claim"] is not None
    assert result["masked_is_not_an_admission_criterion"] is True
    assert result["xo_window"]["n_samples"] == 3


def test_admissibility_refuses_the_four_sample_sparse_case_with_its_tokens() -> None:
    """The recorded ``case-dedea434`` shape: 700/1000/1050/1100 Hz, no sample at 800 Hz (P0-2)."""
    freqs = np.array([700.0, 1000.0, 1050.0, 1100.0, 1150.0, 1250.0, 1400.0])
    result = _admit(freqs, 800.0, (700.0, 1400.0))
    assert result["status"] == "REFUSED"
    assert X.XO_WINDOW_TOO_SPARSE in result["tokens"]
    assert X.XO_WINDOW_NO_SAMPLE_NEAR_FC in result["tokens"]
    assert X.XO_WINDOW_SKIRT_UNRESOLVED in result["tokens"]
    assert X.XO_WINDOW_GAP_UNRESOLVED in result["tokens"]
    assert X.COMMON_BAND_GAP_UNRESOLVED in result["tokens"]
    assert result["xo_window"]["n_samples"] == 4
    assert result["xo_window"]["nearest_sample_oct"] > X.NEAR_FC_OCT


def test_admissibility_accepts_the_recorded_eight_sample_window() -> None:
    """The ``case-98b4310e`` 800 Hz window has 8 raw samples and a resolved grid."""
    result = _admit(RECORDED_FREQS, 800.0, RECORDED_BAND_HZ, _excluded_mask(RECORDED_FREQS))
    assert result["status"] == "ADMISSIBLE"
    assert result["tokens"] == []
    assert result["xo_window"]["n_samples"] == 8
    assert result["xo_window"]["n_below_fc"] >= X.MIN_XO_SIDE_SAMPLES
    assert result["xo_window"]["n_above_fc"] >= X.MIN_XO_SIDE_SAMPLES
    assert result["xo_window"]["max_gap_oct"] <= X.MAX_XO_GAP_OCT


def test_a_sparse_null_window_cannot_claim_the_absence_of_a_null() -> None:
    sparse = np.array([700.0, 1000.0, 1050.0, 1100.0])
    detector = X._null_detector(
        freqs=sparse,
        totals_db={"on_axis": np.zeros(sparse.size),
                   "v+30": np.zeros(sparse.size)},
        on_axis_label="on_axis", window=["v+30"], fc=800.0)
    assert detector["sparse"] is True
    assert detector["status"] == "SCREEN_ONLY"
    assert detector["token"] == X.NULL_DETECTOR_SPARSE
    assert detector["proves_absence"] is False
    assert detector["n_samples"] == 4


# --------------------------------------------------------------------------- P0-6 EQ demand

def test_eq_uncapped_above_cap_is_visible_with_its_residual() -> None:
    freqs = np.geomspace(500.0, 2500.0, 41)
    on_axis_db = np.zeros(freqs.shape)
    # A 12 dB hole several samples wide so third-octave smoothing cannot average it away.
    on_axis_db[freqs.size // 2 - 2: freqs.size // 2 + 3] = -12.0
    demand = X._eq_demand(freqs=freqs, on_axis_db=on_axis_db,
                          band=np.ones(freqs.shape, dtype=bool), ranges=C.DspRanges())
    assert demand["status"] == "MEASURED"
    assert demand["cap_db"] == pytest.approx(3.0)
    assert demand["uncapped_max_boost_db"] > 10.0
    assert demand["feasible_max_boost_db"] == pytest.approx(3.0)
    assert demand["residual_after_cap_db"] == pytest.approx(
        demand["uncapped_max_boost_db"] - 3.0)
    assert demand["clipped"] is True
    assert demand["clipped_frequencies_hz"]


def test_eq_demand_within_the_cap_has_no_residual() -> None:
    freqs = np.geomspace(500.0, 2500.0, 41)
    on_axis_db = np.zeros(freqs.shape)
    demand = X._eq_demand(freqs=freqs, on_axis_db=on_axis_db,
                          band=np.ones(freqs.shape, dtype=bool), ranges=C.DspRanges())
    assert demand["uncapped_max_boost_db"] == pytest.approx(0.0, abs=1e-12)
    assert demand["residual_after_cap_db"] == pytest.approx(0.0)
    assert demand["clipped"] is False
    assert demand["clipped_frequencies_hz"] == []


# --------------------------------------------------------------------------- P0-8 ranking

def _sparse_study():
    freqs = np.array([700.0, 1000.0, 1050.0, 1100.0, 1150.0, 1250.0, 1400.0])
    woofer = np.ones(freqs.shape, dtype=np.complex128)
    horn = np.ones(freqs.shape, dtype=np.complex128)
    return X.run_crossover_study(_response(woofer, horn, freqs=freqs), Plan(),
                                 crossovers_hz=(700.0, 800.0), levels=(0.0,),
                                 delays_ms=(0.0,))


def test_missing_objective_marks_the_point_incomplete_and_keeps_the_axis() -> None:
    """``case-dedea434`` lost the whole ripple axis in v1; v2 keeps it (P0-8)."""
    study = _sparse_study()
    ranking = study.ranking
    assert "xo_ripple_db" in ranking["axes"]
    assert "xo_ripple_db" not in ranking["axes_omitted"]
    assert ranking["axes_missing_counts"]["xo_ripple_db"] == 1
    assert ranking["completeness"]["incomplete_count"] == 1
    assert ranking["completeness"]["complete_rows"] == 1
    row = ranking["completeness"]["incomplete_rows"][0]
    assert row["missing_axes"] == ["xo_ripple_db"]
    assert "xo_ripple_db" in row["row_id"] or row["row_id"].startswith("xo700")
    # The axis is still displayed, and the incomplete row is excluded from feasibility while the
    # complete row stays eligible for Pareto ranking.
    assert "xo_ripple_db" in ranking["display_axes"]
    assert row["row_id"] not in ranking["feasible_rows"]
    assert ranking["missing_objective_policy"].startswith("a missing required objective")


def test_no_winner_when_no_point_is_admissible_and_boundaries_are_flagged() -> None:
    """A 4-sample window cannot name a winner; both gain and delay edges are flagged (P0-2)."""
    woofer, horn = _flat_pair(woofer_db=-20.0, horn_delay_ms=0.5)
    study = X.run_crossover_study(_response(woofer, horn), Plan(),
                                  crossovers_hz=(1000.0,), delays_ms=(-0.5, 0.0, 0.5))
    ranking = study.ranking
    assert ranking["admissible_rows"] == []
    assert ranking["winner"] is None
    assert ranking["admissible_winner"] is None
    assert "no admissible point" in ranking["winner_status"]
    assert ranking["gain_edge"]["pinned"] is True
    assert ranking["gain_edge"]["token"] == X.GAIN_EDGE_TOKEN
    assert ranking["delay_edge"]["pinned"] is True
    assert ranking["delay_edge"]["token"] == X.DELAY_EDGE_TOKEN
    assert ranking["best_point"] is None


def test_top_k_is_a_diversity_shortlist_not_a_row_id_cut() -> None:
    """The shortlist spreads over the DSP parameters instead of taking the first k row ids."""
    ids = ["r0", "r1", "r2", "r3", "r4", "r5"]
    by_id = {}
    plan = [(-6.0, -0.5), (-3.0, -0.5), (0.0, 0.0), (-6.0, 0.5), (-3.0, 0.0), (0.0, 0.5)]
    for index, (gain, delay) in enumerate(plan):
        by_id[ids[index]] = {
            "sort_key": (1000.0, "LR4", 1.0, gain, delay),
            "raw_metrics": {"common_band_ripple_raw_db": 10.0 - index,
                            "xo_ripple_raw_db": 10.0 - index},
        }
    chosen = X._diverse_top_k(ids, by_id, 3, ranges=C.DspRanges(),
                              delay_grid=(-0.5, 0.0, 0.5), order_grid=("LR4",))
    assert len(chosen) == 3
    assert len(set(chosen)) == 3
    assert chosen[0] == "r5"                     # seed: lowest raw common-band ripple
    assert chosen != ids[:3]
    study = X.run_crossover_study(_response(*_flat_pair()), Plan(), crossovers_hz=(800.0,),
                                  levels=(-6.0, 0.0), delays_ms=(0.0,), top_k=5)
    assert "diversity" in study.ranking["top_k_policy"]
    assert len(study.ranking["top_k"]) == min(
        5, len(study.ranking["pareto_frontier"] or study.ranking["feasible_rows"]))


def test_negative_polarity_rows_exist_and_are_ranked() -> None:
    """A +1-only grid cannot make a polarity claim; both rows must be present (P0-9)."""
    study = X.run_crossover_study(_response(*_flat_pair()), Plan(), crossovers_hz=(1000.0,),
                                  levels=(0.0,), delays_ms=(0.0,),
                                  polarities=(1.0, -1.0))
    polarities = sorted({point.polarity_woofer for point in study.points})
    assert polarities == [-1.0, 1.0]
    assert len(study.points) == 2
    rows = {row["row_id"]: row for row in json.loads(study.ranking["report"]["json"])["rows"]}
    assert set(rows) == {"xo1000|LR4|pos|g+0.00|d+0.000",
                         "xo1000|LR4|neg|g+0.00|d+0.000"}
    negative = rows["xo1000|LR4|neg|g+0.00|d+0.000"]
    assert negative["numeric_axes"]["xo_ripple_db"] is not None
    # The wrong polarity is a deep null: ranked, dominated, and visibly worse.
    assert negative["pareto"] is False
    assert negative["numeric_axes"]["xo_ripple_db"] > 100.0
    assert "xo1000|LR4|neg|g+0.00|d+0.000" in study.ranking["feasible_rows"]
    assert study.validity["polarity_grid"] == [1.0, -1.0]
    assert "cannot make a polarity claim" in study.validity["polarity_note"]


# --------------------------------------------------------------------------- P0-7 null detector

def test_null_detector_reports_a_positive_dip_and_the_deepest_direction() -> None:
    """The recorded JSON listed the *shallower* direction as worst; the sign is now explicit."""
    freqs = np.geomspace(500.0, 1600.0, 41)
    on_axis = np.zeros(freqs.shape)
    shallow = np.zeros(freqs.shape)
    shallow[20] = -4.0
    deep = np.zeros(freqs.shape)
    deep[22] = -12.0
    detector = X._null_detector(
        freqs=freqs, totals_db={"on_axis": on_axis, "v-30": shallow, "v+30": deep},
        on_axis_label="on_axis", window=["v+30", "v-30"], fc=1000.0)
    assert detector["status"] == "FAIL: vertical/oblique null"
    assert detector["worst_direction"] == "v+30"
    assert detector["worst_dip_db"] > 10.0
    assert detector["worst_dip_db"] == pytest.approx(
        12.0 - 12.0 / detector["n_samples"], abs=1e-6)
    assert detector["dips_db"]["v+30"] > detector["dips_db"]["v-30"] > 0.0
    assert detector["dips"]["v-30"] > 0.0
    assert "positive dB" in detector["sign_convention"]
    assert detector["proves_absence"] is False      # a FAIL proves presence, not absence
    assert detector["worst_freq_hz"] == pytest.approx(freqs[22])


def test_null_detector_pass_is_a_measured_not_an_assumed_result() -> None:
    freqs = np.geomspace(500.0, 1600.0, 41)
    on_axis = np.zeros(freqs.shape)
    flat_off = np.zeros(freqs.shape)
    detector = X._null_detector(
        freqs=freqs, totals_db={"on_axis": on_axis, "v+30": flat_off},
        on_axis_label="on_axis", window=["v+30"], fc=1000.0)
    assert detector["status"] == "PASS"
    assert detector["worst_dip_db"] == 0.0
    assert detector["n_samples"] >= X.MIN_NULL_SAMPLES


def test_a_rough_on_axis_never_produces_a_null_verdict() -> None:
    freqs = np.geomspace(500.0, 1600.0, 41)
    on_axis = np.zeros(freqs.shape)
    on_axis[15] = -20.0
    off = np.zeros(freqs.shape)
    detector = X._null_detector(
        freqs=freqs, totals_db={"on_axis": on_axis, "v+30": off},
        on_axis_label="on_axis", window=["v+30"], fc=1000.0)
    assert detector["status"] == "SCREEN_ONLY"
    assert detector["worst_direction"] is None
    assert detector["proves_absence"] is False


# --------------------------------------------------------------------------- P0-5 seat variation

def test_seat_variation_is_per_frequency_with_the_worst_angle() -> None:
    freqs = np.geomspace(500.0, 1600.0, 41)
    on_axis = np.ones((freqs.size, 1), dtype=np.complex128)
    up = np.full((freqs.size, 1), 0.5, dtype=np.complex128)
    down = np.full((freqs.size, 1), 0.5, dtype=np.complex128)
    down[15] = 0.05                                 # a frequency-local seat cancellation
    totals_pa = {"on_axis": on_axis, "v+30": up, "v-30": down}
    mask = np.ones(freqs.shape, dtype=bool)
    seat = X._seat_variation_block(freqs=freqs, totals_pa=totals_pa, on_axis_label="on_axis",
                                   window=["v+30", "v-30"], mask=mask)
    assert seat["status"] == "MEASURED"
    assert seat["worst_db"] == pytest.approx(20.0, abs=1e-6)
    assert seat["p50_db"] == pytest.approx(0.0)
    assert seat["p90_db"] == pytest.approx(0.0)
    assert seat["worst_freq_hz"] == pytest.approx(freqs[15])
    assert seat["worst_angle_deg"]["low_direction"] == "v-30"
    assert "mean over directions would hide" in seat["note"]
    coverage = X._coverage_loss(totals_pa=totals_pa, on_axis_label="on_axis",
                                window=["v+30", "v-30"], mask=mask)
    # Coverage loss is the median level offset (robust); the single deep frequency would
    # contaminate the mean, which is reported separately instead of being called coverage.
    assert coverage["per_direction_db"]["v-30"] == pytest.approx(-6.0206, abs=1e-3)
    assert coverage["per_direction_mean_db"]["v-30"] < -6.4
    assert coverage["worst_db"] == pytest.approx(-6.0206, abs=1e-3)
    assert coverage["statistic"].startswith("median")


# --------------------------------------------------------------------------- determinism

def test_v2_metrics_replay_is_byte_identical() -> None:
    first = _sparse_study()
    second = _sparse_study()
    assert first.to_json() == second.to_json()
    assert first.to_dict()["metrics_schema"] == X.METRICS_SCHEMA
    assert first.to_dict()["study_revision"] == X.STUDY_REVISION
    assert first.validity["metrics_schema"] == X.METRICS_SCHEMA
