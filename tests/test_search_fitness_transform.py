"""Tests for the W2 search rank transform and Home product admission.

No production objective, no versions.py entry, no GPU and no database.  The golden
ordering vectors come from the 2026-12-09 architecture plan D3/D4 and SCORING_REVIEW A.
"""
from __future__ import annotations

import dataclasses
import inspect
import math
import subprocess
import sys

import numpy as np
import pytest

from hornlab_search.search import fitness_transform as ft
from hornlab_search.search import outcomes
from hornlab_search.types import Evaluation
from hornlab_search.metrics import home_measurement as hm

HALF_PRESSURE_DB = 20.0 * np.log10(0.5)
ANGLES = np.arange(-90.0, 90.0 + 0.25, 0.25)
HOME_H_GRID = np.array([900.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                        3150.0, 4000.0, 5000.0, 6300.0, 8000.0])
GOLD_FREQS = np.array([1200.0, 1600.0, 1600.0 * math.sqrt(2.0), 3200.0, 4000.0])
GOLD_POLICY = hm.PlanePolicy(1600.0, 3200.0, 45.0, 55.0)


def cut(width_deg: float, angles: np.ndarray = ANGLES) -> np.ndarray:
    return HALF_PRESSURE_DB * np.abs(angles) / (0.5 * float(width_deg))


def spl(widths, angles: np.ndarray = ANGLES) -> np.ndarray:
    return np.vstack([94.0 + cut(float(width), angles) for width in widths])


def home_for(h_widths, v_widths, policy=hm.HOME_POLICY_V1):
    return hm.measure_home(
        h_freqs_hz=HOME_H_GRID, h_angles_deg=ANGLES, h_spl_db=spl(h_widths),
        v_freqs_hz=HOME_H_GRID, v_angles_deg=ANGLES, v_spl_db=spl(v_widths),
        policy=policy,
    )


def admitted_home():
    return home_for([80.0] * HOME_H_GRID.size, [50.0] * HOME_H_GRID.size)


def admit(home, **overrides):
    kwargs = {"size_ok": True, "fidelity_ok": True}
    kwargs.update(overrides)
    return ft.admit_home_measurement(home, **kwargs)


def custom_home(h_widths, v_widths, policy=hm.HomePolicy(h=GOLD_POLICY, v=GOLD_POLICY)):
    return hm.measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES, h_spl_db=spl(h_widths),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES, v_spl_db=spl(v_widths),
        policy=policy,
    )


# ------------------------------------------------------------------ rank transform

def test_class_ranks_match_the_typed_outcome_order():
    assert ft.class_rank(outcomes.CATEGORY_COMPLETE) == ft.CLASS_COMPLETE == 0
    assert ft.class_rank(outcomes.CATEGORY_MEASURED_GATE) == ft.CLASS_MEASURED_GATE == 1
    assert ft.class_rank(outcomes.CATEGORY_METRIC) == ft.CLASS_UNSUPPORTED == 2
    assert ft.class_rank(outcomes.CATEGORY_GEOMETRY) == ft.CLASS_GEOMETRY == 3
    assert ft.class_rank(outcomes.CATEGORY_ENVELOPE) == ft.CLASS_GEOMETRY == 3
    assert ft.class_rank(outcomes.CATEGORY_RESOURCE) == ft.CLASS_GEOMETRY == 3
    assert ft.class_rank(outcomes.CATEGORY_TRANSIENT) == ft.CLASS_SOLVER == 4
    assert ft.class_rank(outcomes.CATEGORY_UNKNOWN) == ft.CLASS_SOLVER == 4
    assert ft.class_rank("not_a_class") == ft.CLASS_SOLVER == 4


def test_no_valid_score_can_lose_to_a_measured_gate_or_failure():
    complete = ft.valid_fitness(1e6, 1.0)
    assert complete.status == "valid"
    assert complete.fitness < 1000.0
    for category in (outcomes.CATEGORY_MEASURED_GATE, outcomes.CATEGORY_METRIC,
                     outcomes.CATEGORY_GEOMETRY, outcomes.CATEGORY_ENVELOPE,
                     outcomes.CATEGORY_RESOURCE, outcomes.CATEGORY_TRANSIENT,
                     outcomes.CATEGORY_UNKNOWN):
        other = ft.fitness_for(category, 0.0, 1.0)
        assert complete.fitness < other.fitness


def test_adjacent_class_bands_never_overlap():
    for category, next_category in (
        (outcomes.CATEGORY_COMPLETE, outcomes.CATEGORY_MEASURED_GATE),
        (outcomes.CATEGORY_MEASURED_GATE, outcomes.CATEGORY_METRIC),
        (outcomes.CATEGORY_METRIC, outcomes.CATEGORY_GEOMETRY),
        (outcomes.CATEGORY_GEOMETRY, outcomes.CATEGORY_TRANSIENT),
    ):
        top = ft.fitness_for(category, 1e12, 1.0)
        bottom = ft.fitness_for(next_category, 0.0, 1.0)
        assert top.fitness < bottom.fitness


def test_valid_fitness_is_bounded_and_strictly_monotone():
    values = [0.0, 1.0, 10.0, 1e3, 1e6]
    fits = [ft.valid_fitness(value, 1.0).fitness for value in values]
    assert all(0.0 <= fit < 1000.0 for fit in fits)
    assert all(later > earlier for earlier, later in zip(fits, fits[1:]))


def test_order_is_preserved_for_ten_thousand_random_pairs():
    rng = np.random.default_rng(20261209)
    values = 10.0 ** rng.uniform(-2.0, 4.0, 10_000)
    order = np.argsort(values)
    fits = np.array([ft.valid_fitness(float(values[i]), 1.0).fitness for i in order])
    assert np.all(np.diff(fits) > 0.0)


def test_failure_fitness_stays_inside_its_class_band():
    for category in (outcomes.CATEGORY_METRIC, outcomes.CATEGORY_GEOMETRY,
                     outcomes.CATEGORY_TRANSIENT):
        rank = ft.class_rank(category)
        for value in (0.0, 0.1, 10.0, 1e6):
            result = ft.fitness_for(category, value, 1.0)
            assert result.status == "failure"
            assert rank * 1000.0 <= result.fitness < (rank + 1) * 1000.0


def test_measured_gate_value_is_kept_not_silently_zeroed():
    result = ft.fitness_for(outcomes.CATEGORY_MEASURED_GATE, 5.0, 1.0)
    assert result.status == "valid"
    assert result.value == pytest.approx(5.0)
    assert 1000.0 <= result.fitness < 2000.0


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_nonfinite_value_is_a_typed_invalid_failure(bad):
    result = ft.fitness_for(outcomes.CATEGORY_COMPLETE, bad, 1.0)
    assert result.status == "invalid"
    assert result.class_rank == ft.CLASS_SOLVER
    assert result.value is None
    assert result.fitness == pytest.approx(4000.0)


def test_negative_or_nonfinite_scale_is_a_typed_invalid_failure():
    for bad in (0.0, -1.0, math.nan, math.inf):
        result = ft.fitness_for(outcomes.CATEGORY_COMPLETE, 1.0, bad)
        assert result.status == "invalid"
        assert result.class_rank == ft.CLASS_SOLVER
        assert result.fitness == pytest.approx(4000.0)


def test_negative_value_is_invalid_not_mapped_to_a_good_score():
    result = ft.valid_fitness(-0.1, 1.0)
    assert result.status == "invalid"
    assert result.fitness == pytest.approx(4000.0)


def test_scale_is_required_explicitly():
    assert inspect.signature(ft.valid_fitness).parameters["scale"].default is inspect.Parameter.empty
    assert inspect.signature(ft.fitness_for).parameters["scale"].default is inspect.Parameter.empty


def test_fitness_from_evaluation_uses_the_frozen_classifier():
    good = Evaluation(design_hash="", design=None, mesh_hash="", solve_hash="",
                      objective=2.5, terms={}, metrics=None, mesh=None, outcome=None)
    result = ft.fitness_for_evaluation(good, 1.0)
    assert result.status == "valid"
    assert result.value == pytest.approx(2.5)

    bad = Evaluation(design_hash="", design=None, mesh_hash="", solve_hash="",
                     objective=1000.0, terms={}, metrics=None, mesh=None, outcome=None,
                     error="solve_failed: boom")
    failed = ft.fitness_for_evaluation(bad, 1.0)
    assert failed.status == "failure"
    assert failed.class_rank == ft.CLASS_SOLVER
    assert failed.value == 0.0

    good.objective = math.nan
    invalid = ft.fitness_for_evaluation(good, 1.0)
    assert invalid.status == "invalid"
    assert invalid.fitness == pytest.approx(4000.0)


def test_module_does_not_pull_the_production_objective_or_version_registry():
    assert "VERSION" not in dir(ft)
    assert not any(name.startswith("DEFAULT") for name in dir(ft))
    code = (
        "import sys; import hornlab_search.search.fitness_transform; "
        "print(int(any(k.endswith('objective.versions') or k.endswith('objective.scalar_v11') "
        "for k in sys.modules)))"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            check=True)
    assert result.stdout.strip() == "0", result.stdout + result.stderr


# ------------------------------------------------------------------ product admission

def test_product_admission_accepts_a_supported_in_window_pair():
    home = admitted_home()
    admission = admit(home)
    assert admission.status == "admitted"
    assert admission.reasons == ()
    assert admission.h_mean_deg == pytest.approx(80.0)
    assert admission.v_mean_deg == pytest.approx(50.0)
    assert admission.worst_plane_rms_deg == pytest.approx(0.0)
    assert admission.symmetric_rms_deg == pytest.approx(0.0)
    assert admission.measurement_profile_id == home.policy_id
    assert ft.product_sort_key(admission, "artifact") == (0.0, 0.0, "artifact")


def test_product_admission_refuses_a_constant_out_of_window_angle():
    home = home_for([80.0] * HOME_H_GRID.size, [56.0] * HOME_H_GRID.size)
    admission = admit(home)
    assert admission.status == "refused"
    assert any("V mean" in reason and "1.000 deg outside" in reason
               for reason in admission.reasons)
    assert admission.worst_plane_rms_deg == pytest.approx(0.0)
    assert admission.symmetric_rms_deg == pytest.approx(0.0)
    with pytest.raises(ValueError):
        admission.sort_key()


def test_product_admission_refuses_a_censored_plane():
    censored = np.vstack([94.0 - 0.05 * np.abs(ANGLES) for _ in HOME_H_GRID])
    home = hm.measure_home(
        h_freqs_hz=HOME_H_GRID, h_angles_deg=ANGLES, h_spl_db=censored,
        v_freqs_hz=HOME_H_GRID, v_angles_deg=ANGLES,
        v_spl_db=spl([50.0] * HOME_H_GRID.size), policy=hm.HOME_POLICY_V1,
    )
    admission = admit(home)
    assert admission.status == "refused"
    assert any("H measurement status is censored" in reason for reason in admission.reasons)


def test_product_admission_refuses_disconnected_lobe_islands():
    def multi(angles):
        return 94.0 + cut(50.0, angles) + 12.0 * np.exp(-((np.abs(angles) - 60.0) / 4.0) ** 2)

    levels = np.vstack([multi(ANGLES) for _ in HOME_H_GRID])
    home = hm.measure_home(
        h_freqs_hz=HOME_H_GRID, h_angles_deg=ANGLES, h_spl_db=levels,
        v_freqs_hz=HOME_H_GRID, v_angles_deg=ANGLES,
        v_spl_db=spl([50.0] * HOME_H_GRID.size), policy=hm.HOME_POLICY_V1,
    )
    admission = admit(home)
    assert admission.status == "refused"
    assert admission.multilobe is True
    assert any("disconnected lobe" in reason for reason in admission.reasons)


def test_size_and_fidelity_gates_are_separate_explicit_refusals():
    home = admitted_home()
    for kwargs, expected in (
        ({"size_ok": False}, "product-size"),
        ({"fidelity_ok": False}, "fidelity"),
    ):
        admission = admit(home, **kwargs)
        assert admission.status == "refused"
        assert any(expected in reason for reason in admission.reasons)


def test_product_order_is_worst_plane_then_symmetric_rms():
    def widths(mean, amplitude):
        return [mean, mean + amplitude, mean - amplitude, mean + amplitude, mean]

    narrow_h = custom_home(widths(50.0, 2.6), widths(50.0, 0.5))
    balanced = custom_home(widths(50.0, 2.5), widths(45.0, 2.4))
    a = admit(narrow_h)
    b = admit(balanced)
    assert a.status == b.status == "admitted"
    ka = ft.product_sort_key(a, "a")
    kb = ft.product_sort_key(b, "b")
    assert kb[0] == pytest.approx(2.5)
    assert ka[0] == pytest.approx(2.6)
    assert kb[0] < ka[0]
    # The symmetric combined RMS disagrees, but the worst plane is the first key.
    assert kb[1] > ka[1]
    assert ka[2] == "a" and kb[2] == "b"
    # Product order reuses the measurement kernel's symmetric key, not a copy.
    assert ka[:2] == hm.measurement_order_key(narrow_h).sort_key()[:2]
    assert kb[:2] == hm.measurement_order_key(balanced).sort_key()[:2]


def test_equal_planes_tie_before_the_stable_artifact_id():
    home = admitted_home()
    admission = admit(home)
    assert admission.sort_key("a")[:2] == admission.sort_key("b")[:2]


def test_product_admission_carries_no_score_and_no_search_fitness():
    fields = {field.name for field in dataclasses.fields(ft.ProductAdmission)}
    assert not ({"j", "score", "fitness", "objective"} & fields)
    signature = inspect.signature(ft.admit_home_measurement)
    assert "j" not in signature.parameters
    assert "score" not in signature.parameters
    assert "fitness" not in signature.parameters

    # A product refusal and a valid optimizer value are independent facts.
    refused = admit(home_for([80.0] * HOME_H_GRID.size, [56.0] * HOME_H_GRID.size))
    assert refused.status == "refused"
    assert ft.valid_fitness(0.5, 1.0).status == "valid"
