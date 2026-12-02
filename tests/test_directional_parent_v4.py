"""v4 downstream construction: neutral parity, diagonal policies, bracketed area compensation (2026-12-01)."""
from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from hornlab_search.design.generators import _directional_sculpt_v2 as v2
from hornlab_search.design.generators import _directional_sculpt_v4 as v4
from hornlab_search.design.generators import directional_parent_family as v1
from hornlab_search.design.generators import directional_parent_v4_family as fam
from hornlab_search.design.generators.registry import GeneratorError


def spec(downstream=None, policy="d1_45"):
    s = {
        "r0": 18.0, "wall_thickness_mm": 3.0, "n_phi": 49, "n_core": 140, "n_ret": 40,
        "station_gamma": 1.35, "join_deg": 72.0,
        "entry": {"length_mm": 6.0, "angle_deg": 2.0},
        "return": {"rho_mm": 30.0, "end_deg": 200.0, "blend_mm": 12.0},
        "laws": {"R": {"superellipse": {"a": 200.0, "b": 155.0, "n": 2.0}},
                 "a": {"anchors": [40.0, 37.0, 31.9, 27.55, 25.0]},
                 "a0": {"anchors": [8.0, 8.0, 8.0, 8.0, 8.0], "pinch": {"amp": 30.0, "pow": 4.0, "axis": "h"}},
                 "k": 2.5, "q": 3.0, "r": 0.25, "m": 0.82, "b": 0.29},
        "slot": {"depth_h_mm": 25.0, "depth_v_mm": 0.0, "recover_mm": 70.0, "pow": 2.0, "k": 1.0},
        "diagonal_policy": policy,
    }
    if downstream is not None:
        s["downstream"] = downstream
    return s


def block(s, policy="d1_45"):
    ps = copy.deepcopy(s)
    ps["diagonal_policy"] = policy
    return {"name": "grid", "span": "quarter", "wall_thickness_mm": 3.0,
            "rows": {"type": fam.KIND, "parent_spec": ps, "parent_id": "v4_test"}, "knobs": {}}


BRIEF = {"driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0}}


def test_v4_neutral_parity_with_v2():
    s = spec()
    a, pa, ia, na = v4.build_rows(copy.deepcopy(s), 18.0)
    b, pb, ib, nb = v2.build_rows(copy.deepcopy(s), 18.0)
    assert na == nb and np.array_equal(pa, pb)
    assert len(a) == len(b)
    for (z1, r1), (z2, r2) in zip(a, b):
        assert np.array_equal(z1, z2) and np.array_equal(r1, r2)


def test_v4_family_neutral_parity_with_v1():
    inner4, outer4, meta4 = fam.build(block(spec()), BRIEF)
    inner1, outer1, meta1 = v1.build({"name": "grid", "span": "quarter", "wall_thickness_mm": 3.0,
                                      "rows": {"type": v1.KIND, "parent_spec": spec(), "parent_id": "v1_test"},
                                      "knobs": {}}, BRIEF)
    assert np.array_equal(inner4, inner1) and np.array_equal(outer4, outer1)
    assert meta4["min_self_approach_mm"] == pytest.approx(meta1["min_self_approach_mm"], rel=1e-12)
    assert meta4["diagonal_policy"] == "d1_45" and meta4["downstream"]["active"] is False


DOWN = {"v_amp_mm": 0.0, "h_amp_mm": -20.0, "z_centre_mm": 80.0, "width_mm": 20.0, "pow": 4.0, "cv": 0.0}


def test_policy_guard_is_the_only_difference():
    """The three policies differ only in which meridians may contract on the forward wall."""
    contracting = np.array([0.0, 1.0, 0.5, 0.6])  # a row with a reverse step
    expanding = np.array([0.0, 1.0, 2.0, 3.0])
    assert fam.guard_error(math.radians(50.0), contracting, "d1_45")
    assert fam.guard_error(math.radians(50.0), contracting, "v_protect_675") is None
    assert fam.guard_error(math.radians(70.0), contracting, "v_protect_675")
    assert fam.guard_error(math.radians(70.0), contracting, "physical_only") is None
    assert fam.guard_error(math.radians(30.0), contracting, "d1_45") is None
    for pol in fam.POLICIES:
        assert fam.guard_error(math.radians(80.0), expanding, pol) is None


def test_v4_builds_under_all_policies_with_a_mild_downstream_term():
    s = spec({"v_amp_mm": 2.0, "h_amp_mm": 0.0, "z_centre_mm": 80.0, "width_mm": 40.0, "pow": 2.0, "cv": 0.0})
    for pol in fam.POLICIES:
        inner, outer, meta = fam.build(block(s, pol), BRIEF)
        assert np.isfinite(inner).all() and meta["diagonal_policy"] == pol
        assert meta["downstream"]["active"] is True


def test_v_protect_675_refuses_a_near_v_reverse_flare():
    """A big V-plane bump reverses near V, which the 67.5 policy still forbids."""
    s = spec({"v_amp_mm": 20.0, "h_amp_mm": 0.0, "z_centre_mm": 80.0, "width_mm": 80.0, "pow": 2.0, "cv": 0.0})
    with pytest.raises(GeneratorError, match="reverse V-side flare"):
        fam.build(block(s, "v_protect_675"), BRIEF)
    fam.build(block(s, "physical_only"), BRIEF)


def test_area_compensation_is_bracketed_and_exact():
    s = spec({"v_amp_mm": 4.0, "h_amp_mm": 0.0, "z_centre_mm": 80.0, "width_mm": 40.0, "pow": 2.0, "cv": 1.0})
    h, audit = v4.solve_h_amp(copy.deepcopy(s), 18.0)
    assert h < 0.0 and audit["roots"]
    s["downstream"]["h_amp_mm"] = h
    check = v4.verify_compensation(copy.deepcopy(s), 18.0)
    assert check["ok"] and check["ratio_vs_unpinned"] == pytest.approx(1.0, abs=5e-4)
    # partial compensation sits between the free (v-only) and unpinned areas
    s["downstream"]["cv"] = 0.5
    s["downstream"]["h_amp_mm"] = 0.0
    h2, _ = v4.solve_h_amp(copy.deepcopy(s), 18.0)
    s["downstream"]["h_amp_mm"] = h2
    half = v4.verify_compensation(copy.deepcopy(s), 18.0)
    assert half["ok"]
    assert half["area_v_only_mm2"] > half["area_mm2"] > half["area_unpinned_mm2"]


def test_area_target_outside_bracket_raises():
    s = spec({"v_amp_mm": 4.0, "h_amp_mm": 0.0, "z_centre_mm": 80.0, "width_mm": 40.0, "pow": 2.0, "cv": 1.0})
    with pytest.raises(v4.AreaTargetUnreachable):
        v4.solve_h_amp(copy.deepcopy(s), 18.0, h_bounds=(0.0, 0.0))


def test_window_must_stay_inside_the_forward_wall():
    with pytest.raises(ValueError, match="source/entry"):
        v4.build_rows(copy.deepcopy(spec(dict(DOWN, z_centre_mm=5.0, width_mm=6.0))), 18.0)
    with pytest.raises(ValueError, match="join/return"):
        v4.build_rows(copy.deepcopy(spec(dict(DOWN, z_centre_mm=170.0, width_mm=40.0))), 18.0)


def test_descriptor_reports_policy_and_downstream():
    s = spec({"v_amp_mm": 2.0, "h_amp_mm": 0.0, "z_centre_mm": 80.0, "width_mm": 40.0, "pow": 2.0, "cv": 0.0}, policy="physical_only")
    _, _, meta = fam.build(block(s, "physical_only"), BRIEF)
    assert meta["diagonal_policy"] == "physical_only"
    assert meta["downstream"]["v_amp_mm"] == pytest.approx(2.0)
