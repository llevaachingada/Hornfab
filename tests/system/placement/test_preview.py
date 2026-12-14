from dataclasses import replace

import pytest

from hornlab_search.system import contracts as C, woofer_seed as W
from hornlab_search.system.bass_reference import rectangular_boxes
from hornlab_search.system.placement.preview import panel_pose, inspect_frontier
from placement_fixtures import home_surface


@pytest.fixture
def inputs():
    driver = W.load_driver_catalog(["faitalpro_12pr300"]).entries[0].driver
    env = W.envelope_from_bbox_m((-.2, -.14, -.003, .2, .14, .26961),
                                 source="fixture", design_hash="test")
    box = rectangular_boxes(driver.cone, C.VentedBoxRanges(
        external_width_mm_range=(420, 420), external_height_mm_range=(620, 620),
        external_depth_mm_range=(260, 570), net_volume_l_range=(85, 85),
        tuning_hz_range=(45, 45), port_throat_area_cm2_range=(65, 65)))[0]
    return env, driver, box, C.AssemblyRanges()


def test_baffle_frame_and_signed_depth(inputs):
    env, driver, box, bounds = inputs
    p = panel_pose(*inputs)
    assert p["status"] == "UNPROVEN"
    assert p["woofer_y_mm"] < 310 - 18 - 315.2 / 2 - 3
    assert p["woofer_y_mm"] >= 90
    assert p["port_y_mm"] < 0
    assert p["horn_z_mm"] == -80
    assert p["mouth_z_mm"] == pytest.approx(189.61)
    assert not p["within_frontier_depth"]
    assert p["vertical_spacing_mm"] == pytest.approx(310 + 140 + 10 - p["woofer_y_mm"])
    with pytest.raises(C.DataQualityError, match="depth policy"):
        inspect_frontier(home_surface("A"), "fixture", "test", driver, box, p, bounds)


def test_exact_control_never_turns_missing_solids_into_pass(inputs):
    env, driver, box, bounds = inputs
    bounds = replace(bounds, horn_mounting_offset_z_mm_range=(-270, -270))
    p = panel_pose(env, driver, box, bounds)
    result = inspect_frontier(home_surface("A"), "fixture", "test", driver, box, p, bounds)
    assert p["within_frontier_depth"]
    assert result["fixed"]["predicates"]["F3"] != "PASS"
    assert result["frontier"] or result["ledger"]
    assert all(c["status"] != "optimized_v1" for c in result["frontier"])
    bounds = replace(bounds, horn_mounting_offset_z_mm_range=(-270, 0))
    with pytest.raises(C.DataQualityError, match="fixed translation"):
        inspect_frontier(home_surface("A"), "fixture", "test", driver, box,
                         dict(p, horn_z_mm=0), bounds)


@pytest.mark.parametrize("changed", [
    dict(woofer_center_x_mm_range=(10, 11)), dict(woofer_center_y_mm_range=(190, 230)),
    dict(horn_layout="flush_baffle"),
])
def test_reject_incompatible_mount(inputs, changed):
    env, driver, box, bounds = inputs
    with pytest.raises(C.DataQualityError):
        panel_pose(env, driver, box, replace(bounds, **changed))


def test_no_demo_fallback(inputs):
    env, driver, box, bounds = inputs
    with pytest.raises(C.DataQualityError, match="unknown"):
        panel_pose(env, replace(driver, geometry_mm=None), box, bounds)


@pytest.mark.parametrize("centre", [(0., 0.), (25., 145.5), (-53., -100.)])
def test_prism_distance_witness_and_clipping_are_translation_invariant(centre):
    import numpy as np
    from hornlab_search.system.boundarylab.collision import surface_from_arrays
    from hornlab_search.system.placement.feasibility import Prism, triangle_prism_distance

    prism = Prism(centre, 100., -100., 0.)
    shift = np.array([*centre, 0.]) / 1000
    points = np.array([[0., .110, -.04], [.01, .125, -.04], [-.01, .125, -.03]]) + shift
    assert prism.point_distance_m(points)[0] == pytest.approx(.01)
    result = triangle_prism_distance(surface_from_arrays(points, [[0, 1, 2]]), prism)
    assert result["exact"] and result["min_distance_m"] == pytest.approx(.01)
    witness = np.subtract(result["witness_solid_m"], result["witness_horn_m"])
    assert np.linalg.norm(witness) == pytest.approx(.01)
    p = np.array([[-.2, 0., -.05], [-.2, .12, -.05], [0., 0., -.2], [-.2, 0., .1]]) + shift
    q = np.array([[.2, 0., -.05], [.2, .12, -.05], [0., 0., .1], [.2, 0., .1]]) + shift
    for a, b in ((p, q), (q, p)):
        assert prism.segment_intersects_m(a, b).tolist() == [True, False, True, False]


def test_boundary_grazing_chord_is_not_reversal_invariant():
    """Known degeneracy, pinned as-is: a chord exactly on a prism face is not reversal invariant.

    This is a closed-set touch degeneracy, documented rather than "fixed": the clip keeps the
    boundary (``t1 >= t0``), so a segment lying exactly on a face plane can report intersecting
    in one direction and not the other. Reversal is therefore NOT guaranteed for a chord that
    lies exactly on a face; do not read this as a general intersection asymmetry.

    The distance/witness path remains correct for the same edge: a triangle using it gives
    exact ``min_distance_m == 0.0`` with ``intersecting`` True, so F1/F2 decisions are
    unaffected. No tolerance is changed here; the behaviour is recorded so it cannot change
    silently.
    """
    import numpy as np
    from hornlab_search.system.boundarylab.collision import surface_from_arrays
    from hornlab_search.system.placement.feasibility import Prism, triangle_prism_distance

    prism = Prism((25., 145.5), 100., -100., 0.)
    a = np.array([[.025 - .2, .1455 + .1, -.05]])
    b = np.array([[.025 + .2, .1455 + .1, -.05]])
    assert prism.segment_intersects_m(a, b).tolist() == [True]
    assert prism.segment_intersects_m(b, a).tolist() == [False]
    assert prism.point_distance_m(np.array([[.025, .2455, -.05]])).tolist() == [0.0]
    result = triangle_prism_distance(
        surface_from_arrays(np.array([a[0], b[0], [.025, .1455 + .1, .05]]), [[0, 1, 2]]), prism)
    assert result["exact"] and result["min_distance_m"] == 0.0 and result["intersecting"]

