from dataclasses import replace

import pytest

from hornlab_search.system import contracts as C, woofer_seed as W
from hornlab_search.system.bass_reference import rectangular_boxes
from hornlab_search.system.placement.preview import (panel_pose, inspect_frontier,
                                                    freestanding_policy_for)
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



# ---------------------------------------------------------- surface-backed predicates
# Task (2026-12-14): every mechanical statement about a pose is its own predicate on the
# placed stored surface.  Penetration, sub-c_req clearance, the moving sweep, support and
# structural stability keep separate statuses; front-view silhouette overlap is a note.

_POSE = {"horn_y_mm": 0.0, "horn_z_mm": 0.0, "woofer_y_mm": 132.0}


def _surface_inputs():
    driver = W.load_driver_catalog(["faitalpro_12pr300"]).entries[0].driver
    box = rectangular_boxes(driver.cone, C.VentedBoxRanges(
        external_width_mm_range=(420, 420), external_height_mm_range=(620, 620),
        external_depth_mm_range=(260, 570), net_volume_l_range=(85, 85),
        tuning_hz_range=(45, 45), port_throat_area_cm2_range=(65, 65)))[0]
    ranges = C.AssemblyRanges()
    return driver, box, ranges, freestanding_policy_for(ranges, box.external_height_mm)


def test_penetration_is_fail_with_surface_and_witness_distance():
    """A real 3-D solid penetration is FAIL, with the offending surface and witness."""
    from placement_fixtures import box_surface
    from hornlab_search.system.placement.preview import SURFACE_PREDICATES, \
        surface_pose_predicates

    driver, box, ranges, policy = _surface_inputs()
    # A closed probe strictly inside the 420x620x424 mm cabinet (x +-50, y -280..-220,
    # z -200..-100), clear of the woofer-frame prism centred at y_w = 132 mm.
    deep = surface_pose_predicates(
        box_surface(lo=(-0.05, -0.28, -0.20), hi=(0.05, -0.22, -0.10)),
        mesh_sha256="probe", design_hash="probe", driver=driver, box=box,
        pose=_POSE, ranges=ranges, policy=policy)
    assert deep["status"] == "FAIL"
    assert set(deep["statuses"]) == set(SURFACE_PREDICATES)
    collision = deep["predicates"]["collision"]
    assert collision["status"] == "FAIL" and collision["contract_status"] == "VIOLATION"
    assert collision["offending_surface"] == "cabinet"
    witness = collision["witness"]
    assert witness["solid"] == "cabinet" and witness["intersecting"] is True
    assert witness["min_distance_mm"] == pytest.approx(0.0, abs=1e-9)
    assert witness["required_gap_mm"] == pytest.approx(3.0)   # c_req, no new threshold
    assert witness["exact"] is True and witness["method"] == "exact_triangle_box_v2"
    assert witness["witness_horn_mm"] == pytest.approx([-50.0, -280.0, -200.0])
    assert witness["witness_solid_mm"] == pytest.approx(witness["witness_horn_mm"])
    # The other predicates are independent: no sub-c_req solid besides the penetration.
    assert deep["predicates"]["clearance"]["status"] == "PASS"


def test_clearance_below_c_req_is_fail_with_the_measured_clearance():
    from placement_fixtures import box_surface
    from hornlab_search.system.placement.preview import surface_pose_predicates

    driver, box, ranges, policy = _surface_inputs()
    # 2 mm above the cabinet top face (y = 310 mm), 22 mm clear of the woofer frame.
    deep = surface_pose_predicates(
        box_surface(lo=(-0.05, 0.312, -0.05), hi=(0.05, 0.320, 0.0)),
        mesh_sha256="probe", design_hash="probe", driver=driver, box=box,
        pose=_POSE, ranges=ranges, policy=policy)
    assert deep["status"] == "FAIL"
    clearance = deep["predicates"]["clearance"]
    assert clearance["status"] == "FAIL" and clearance["contract_status"] == "VIOLATION"
    assert clearance["measured_clearance_mm"] == pytest.approx(2.0, abs=1e-6)
    assert clearance["c_req_mm"] == pytest.approx(3.0)
    assert clearance["below_solids"] == ["cabinet"]
    assert clearance["witness"]["witness_horn_mm"] == pytest.approx([-50.0, 312.0, -50.0])
    assert clearance["witness"]["witness_solid_mm"] == pytest.approx([-50.0, 310.0, -50.0])
    # Finite overlap is absent, so collision itself is not the failing predicate.
    assert deep["predicates"]["collision"]["status"] == "PASS"


def test_silhouette_overlap_is_a_note_never_a_collision():
    from placement_fixtures import box_surface
    from hornlab_search.system.placement.preview import surface_pose_predicates

    driver, box, ranges, policy = _surface_inputs()
    # A plate 16-19 mm in front of the baffle, in front of the moving cone (r 130.25 mm).
    deep = surface_pose_predicates(
        box_surface(lo=(-0.06, 0.130, 0.016), hi=(0.06, 0.270, 0.019)),
        mesh_sha256="probe", design_hash="probe", driver=driver, box=box,
        pose=_POSE, ranges=ranges, policy=policy)
    silhouette = deep["notes"]["silhouette_overlap"]
    assert silhouette["overlap_fraction"] > 0.0
    assert silhouette["is_collision"] is False
    assert "silhouette_overlap" not in deep["statuses"]
    assert "silhouette_overlap" not in deep["predicates"]
    # Physically clear: the collision predicate passes and no status is driven by the note.
    assert deep["predicates"]["collision"]["status"] == "PASS"
    assert deep["predicates"]["clearance"]["status"] == "PASS"


def test_each_predicate_keeps_its_own_status_and_absent_evidence_is_unproven():
    from placement_fixtures import box_surface
    from hornlab_search.system.placement.preview import SURFACE_PREDICATES, \
        surface_pose_predicates

    driver, box, ranges, policy = _surface_inputs()
    deep = surface_pose_predicates(
        box_surface(lo=(-0.05, -0.28, -0.20), hi=(0.05, -0.22, -0.10)),
        mesh_sha256="probe", design_hash="probe", driver=driver, box=box,
        pose=_POSE, ranges=ranges, policy=policy)
    statuses = deep["statuses"]
    assert set(statuses) == set(SURFACE_PREDICATES)
    # FAIL from the measured penetration, never from absent evidence.
    assert statuses["collision"] == "FAIL"
    # Absent evidence stays UNPROVEN even while another predicate fails.
    assert statuses["support"] == "UNPROVEN"
    assert statuses["structural_stability"] == "UNPROVEN"
    assert statuses["excursion"] == "UNPROVEN"
    assert deep["unresolved_solids"] == ["woofer_motor", "compression_driver"]
    assert deep["status"] == "FAIL"       # a measured violation dominates UNPROVEN
    assert deep["predicates"]["support"]["witness"]["reason"]


def test_panel_pose_surface_wiring_and_unchanged_legacy_control(inputs):
    from placement_fixtures import box_surface
    from hornlab_search.system.placement.preview import SURFACE_PREDICATES

    env, driver, box, bounds = inputs
    legacy = panel_pose(env, driver, box, bounds)
    assert legacy["status"] == "UNPROVEN" and "surface_predicates" not in legacy
    assert set(legacy) == {
        "woofer_y_mm", "port_y_mm", "horn_y_mm", "horn_z_mm",
        "within_frontier_depth", "horn_x_mm", "woofer_x_mm", "port_x_mm",
        "mouth_z_mm", "vertical_spacing_mm", "origin_distance_mm",
        "port_length_mm", "port_lip_mm", "port_wall_mm", "clearance_mm", "status"}
    # Without a surface the freestanding pose stays UNPROVEN (never a physical badge).
    free = panel_pose(env, driver, box, bounds, profile="freestanding")
    assert free["status"] == "UNPROVEN" and "surface_predicates" not in free
    # With a surface the same pose carries its own per-predicate statuses.
    backed = panel_pose(env, driver, box, bounds, profile="freestanding",
                        surface=home_surface("A"), mesh_sha256="fixture",
                        design_hash="test")
    body = backed["surface_predicates"]
    assert set(body["statuses"]) == set(SURFACE_PREDICATES)
    assert body["predicates"]["collision"]["status"] == "PASS"
    assert body["predicates"]["clearance"]["status"] == "PASS"
    assert body["unresolved_solids"] == ["woofer_motor", "compression_driver"]
    assert backed["status"] == body["status"] == "UNPROVEN"
    assert all("surface_predicates" in variant for variant in backed["variants"])
    assert backed["qualification"]["excursion_status"] == "UNPROVEN"
    # A pose the real surface refuses fails through the same wiring: dy is derived from
    # the envelope, so a probe whose material sits 2 mm above the cabinet top is a
    # clearance failure the envelope screen cannot see.
    probe = box_surface(lo=(-0.05, -0.148, -0.05), hi=(0.05, -0.138, 0.0))
    refused = panel_pose(env, driver, box, bounds, profile="freestanding",
                         surface=probe, mesh_sha256="probe", design_hash="probe")
    assert refused["status"] == "FAIL"
    clearance = refused["surface_predicates"]["predicates"]["clearance"]
    assert clearance["status"] == "FAIL"
    assert clearance["measured_clearance_mm"] == pytest.approx(2.0, abs=1e-6)
    assert refused["qualification"]["mechanical_clearance_status"] == "FAIL"
    # The legacy flush profile has no surface-backed path; it refuses rather than
    # silently changing historical control poses.
    with pytest.raises(C.DataQualityError, match="legacy flush"):
        panel_pose(env, driver, box, bounds, surface=home_surface("A"))


def test_inspect_frontier_reports_independent_predicates_per_pose(inputs):
    from hornlab_search.system.placement.preview import SURFACE_PREDICATES

    env, driver, box, bounds = inputs
    bounds = replace(bounds, horn_mounting_offset_z_mm_range=(-270, -270))
    p = panel_pose(env, driver, box, bounds)
    result = inspect_frontier(home_surface("A"), "fixture", "test", driver, box, p, bounds)
    rows = [result["fixed"], *result["frontier"]]
    assert rows
    for row in rows:
        body = row["surface_predicates"]
        assert set(body["statuses"]) == set(SURFACE_PREDICATES)
        assert body["pose_id"] == row["pose_id"]
        # The split never promotes a pose: F1's own status still bounds the collision view.
        assert body["predicates"]["collision"]["predicate_status"] == row["predicates"]["F1"]
