"""WP7a 4.1: F1-F4 feasibility predicates, support/COM, keep-outs, fixed-pose controls.

Every predicate must return PASS / VIOLATION / UNPROVEN *with a witness* (R-12).  Missing
driver, compression-driver or support data is UNPROVEN, never PASS.
"""
from __future__ import annotations

import pytest

from hornlab_search.system.placement import (
    Cabinet,
    CompressionDriverGeometry,
    DEFAULT_POLICY,
    DriverGeometry,
    PASS,
    SupportGeometry,
    UNPROVEN,
    VIOLATION,
    evaluate_f1,
    evaluate_f2,
    evaluate_f3,
    evaluate_f4,
    mesh_volume_and_centroid,
    fixed_pose_control,
    FrontierRequest,
)
from hornlab_search.system.placement import feasibility as F

from placement_fixtures import box_surface, frustum_surface, home_surface

CABINET = Cabinet(width_mm=320.0, height_mm=500.0, depth_mm=360.0)
DRIVER = DriverGeometry(driver_id="synthetic-12", frame_od_mm=315.2, cutout_mm=283.0,
                        depth_mm=140.6, moving_diameter_mm=260.5, xmax_mm=4.92,
                        xmech_mm=5.0, surround_height_mm=12.0, port_position="rear")
DRIVER_NO_SURROUND = DriverGeometry(driver_id="synthetic-12", frame_od_mm=315.2,
                                    cutout_mm=283.0, depth_mm=140.6, xmax_mm=4.92,
                                    port_position="rear")
COMPRESSION = CompressionDriverGeometry(driver_id="syn-cd", body_diameter_mm=60.0,
                                        body_length_mm=80.0, mass_kg=1.2)
SUPPORT_SEATED = SupportGeometry(model="seated_contact",
                                 spacer_rect_mm=(-100.0, 100.0, -200.0, 0.0),
                                 spacer_height_mm=10.0, material_density_kg_m3=1000.0,
                                 mass_source="synthetic homogeneous solid")


def _placed(surface, dy, dz=0.0, *, dz_mm=None):
    from hornlab_search.system.boundarylab import collision

    dz_value = dz if dz_mm is None else dz_mm
    return collision.transform_surface(surface, translation_mm=(0.0, dy, dz_value))


def test_f1_pass_violation_unproven_with_witnesses() -> None:
    horn = frustum_surface()
    # v2 exact: at dy=273 the slanted lower wall is 2.515 mm from the box top-front edge,
    # below c_req, even though every horn vertex is 3.0 mm away.
    clear = evaluate_f1(_placed(horn, 274.5), [("cabinet", CABINET.box(), 3e-3)], method="v2")
    assert clear.status == PASS
    assert clear.witness["worst_solid"] == "cabinet"
    assert clear.witness["min_distance_mm"] > 3.0
    assert clear.witness["witness_horn_mm"] is not None

    bad = evaluate_f1(_placed(horn, 273.0), [("cabinet", CABINET.box(), 3e-3)], method="v2")
    assert bad.status == VIOLATION
    assert bad.measured["solids"]["cabinet"]["min_distance_mm"] < 3.0
    assert bad.witness["witness_solid_mm"] is not None

    missing = evaluate_f1(_placed(horn, 274.5), [("cabinet", CABINET.box(), 3e-3)],
                          method="v2", missing=[("compression_driver", "geometry missing")])
    assert missing.status == UNPROVEN
    assert "missing" in missing.witness


def test_f1_v1_replays_the_vertex_bound_false_pass() -> None:
    horn = frustum_surface()
    v1 = evaluate_f1(_placed(horn, 273.0), [("cabinet", CABINET.box(), 3e-3)], method="v1")
    v2 = evaluate_f1(_placed(horn, 273.0), [("cabinet", CABINET.box(), 3e-3)], method="v2")
    assert v1.status == PASS and v1.measured["solids"]["cabinet"]["min_distance_mm"] == \
        pytest.approx(3.0, abs=1e-6)
    assert v2.status == VIOLATION and v2.measured["solids"]["cabinet"]["min_distance_mm"] < 3.0


def test_f2_cone_keepout_violation_and_pass() -> None:
    horn = frustum_surface()
    bad = evaluate_f2(_placed(horn, 273.0), cabinet=CABINET, driver=DRIVER, y_w_mm=140.0,
                      policy=DEFAULT_POLICY)
    assert bad.measured["cone_keepout"]["status"] == VIOLATION
    assert bad.measured["cone_keepout"]["intersecting"] is True

    clear = evaluate_f2(_placed(horn, 300.0, dz_mm=-300.0), cabinet=CABINET,
                        driver=DRIVER, y_w_mm=140.0,
                        policy=DEFAULT_POLICY)
    assert clear.measured["cone_keepout"]["status"] == PASS


def test_f2_missing_surround_and_front_port_are_unproven() -> None:
    horn = frustum_surface()
    missing = evaluate_f2(_placed(horn, 274.5), cabinet=CABINET, driver=DRIVER_NO_SURROUND,
                          y_w_mm=140.0, policy=DEFAULT_POLICY)
    assert missing.measured["cone_keepout"]["status"] == UNPROVEN
    assert missing.status in (UNPROVEN, VIOLATION)

    front = DriverGeometry(driver_id="front-port", frame_od_mm=315.2, depth_mm=140.6,
                           xmax_mm=4.92, surround_height_mm=12.0,
                           port_position="front")
    front_result = evaluate_f2(_placed(horn, 300.0, dz_mm=-100.0), cabinet=CABINET,
                               driver=front, y_w_mm=140.0,
                               policy=DEFAULT_POLICY)
    assert front_result.measured["port_keepout"]["status"] == UNPROVEN


def test_f2_mouth_aperture_keepout() -> None:
    horn = frustum_surface()
    cabinet_obstacle = ("cabinet", CABINET.box())
    # Mouth plane driven behind the baffle: the cabinet then sits in the aperture prism.
    blocked = evaluate_f2(_placed(horn, 300.0, dz_mm=-250.0), cabinet=CABINET,
                          driver=DRIVER, y_w_mm=140.0,
                          policy=DEFAULT_POLICY, obstacles=[cabinet_obstacle])
    assert blocked.measured["aperture_keepout"]["status"] == VIOLATION

    open_front = evaluate_f2(_placed(horn, 300.0, dz_mm=0.0), cabinet=CABINET,
                             driver=DRIVER, y_w_mm=140.0,
                             policy=DEFAULT_POLICY, obstacles=[cabinet_obstacle])
    assert open_front.measured["aperture_keepout"]["status"] == PASS


def test_f3_seated_contact_admitted_and_com_margin_enforced() -> None:
    horn = box_surface(lo=(-0.1, -0.1, -0.15), hi=(0.1, 0.1, 0.05))
    volume = mesh_volume_and_centroid(horn)
    assert volume is not None
    admitted = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                           support=SUPPORT_SEATED, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                           policy=DEFAULT_POLICY)
    assert admitted.status == PASS, admitted.witness
    assert admitted.witness["inside_x"] is True and admitted.witness["inside_z"] is True

    shifted = SupportGeometry(model="seated_contact",
                              spacer_rect_mm=(-100.0, 100.0, -150.0, -50.0),
                              spacer_height_mm=10.0, material_density_kg_m3=1000.0)
    refused = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                          support=shifted, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                          policy=DEFAULT_POLICY)
    assert refused.status == VIOLATION
    assert refused.witness["inside_z"] is False


def test_f3_missing_mass_density_or_spacer_is_unproven() -> None:
    horn = box_surface(lo=(-0.1, -0.1, -0.15), hi=(0.1, 0.1, 0.05))
    no_density = SupportGeometry(model="seated_contact",
                                 spacer_rect_mm=(-100.0, 100.0, -200.0, 0.0),
                                 spacer_height_mm=10.0)
    r1 = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                     support=no_density, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                     policy=DEFAULT_POLICY)
    assert r1.status == UNPROVEN

    no_spacer = SupportGeometry(model="seated_contact",
                                spacer_rect_mm=None, spacer_height_mm=None,
                                material_density_kg_m3=1000.0)
    r2 = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                     support=no_spacer, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                     policy=DEFAULT_POLICY)
    assert r2.status == UNPROVEN

    cantilever = SupportGeometry(model="unmodeled_cantilever")
    r3 = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                     support=cantilever, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                     policy=DEFAULT_POLICY)
    assert r3.status == UNPROVEN and r3.witness["model"] == "unmodeled_cantilever"


def test_f3_seated_label_without_a_filled_gap_is_refused() -> None:
    horn = box_surface(lo=(-0.1, -0.1, -0.15), hi=(0.1, 0.1, 0.05))
    wrong_height = SupportGeometry(model="seated_contact",
                                   spacer_rect_mm=(-100.0, 100.0, -200.0, 0.0),
                                   spacer_height_mm=5.0, material_density_kg_m3=1000.0)
    result = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
                         support=wrong_height, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                         policy=DEFAULT_POLICY)
    assert result.status == VIOLATION
    assert result.measured["needed_spacer_mm"] == pytest.approx(10.0, abs=1e-6)


def test_f3_bracket_modeled_contact() -> None:
    horn = box_surface(lo=(-0.1, -0.1, -0.15), hi=(0.1, 0.1, 0.05))
    bracket = SupportGeometry(model="bracket_modeled",
                              bracket_box_mm=(-50.0, 250.0, -100.0, 50.0, 260.0, 0.0))
    result = evaluate_f3(horn, cabinet=CABINET, driver=DRIVER, compression=None,
                         support=bracket, dy_mm=360.0, dz_mm=0.0, y_w_mm=140.0,
                         policy=DEFAULT_POLICY)
    assert result.status == PASS


def test_f4_excursion_envelope() -> None:
    horn = box_surface(lo=(-0.1, -0.1, -0.15), hi=(0.1, 0.1, 0.05))
    bad = evaluate_f4(horn, driver=DRIVER, dy_mm=273.0, dz_mm=0.0, y_w_mm=140.0,
                      policy=DEFAULT_POLICY)
    assert bad.status == VIOLATION
    clear = evaluate_f4(horn, driver=DRIVER, dy_mm=400.0, dz_mm=0.0, y_w_mm=140.0,
                        policy=DEFAULT_POLICY)
    assert clear.status == PASS
    unknown = evaluate_f4(horn, driver=DRIVER_NO_SURROUND, dy_mm=273.0, dz_mm=0.0,
                          y_w_mm=140.0, policy=DEFAULT_POLICY)
    assert unknown.status == UNPROVEN


def test_prism_is_circumscribed_and_witnessed() -> None:
    prism = F.Prism(centre_xy_mm=(0.0, 0.0), radius_mm=100.0, z0_mm=0.0, z1_mm=20.0,
                    sides=32)
    assert prism.tolerance_mm > 0.0
    assert prism.tolerance_mm < 0.5
    point = prism.point_distance_m([[0.0, 0.0, 0.01]])
    assert float(point[0]) == 0.0
    out = prism.point_distance_m([[0.0, 0.101, 0.01]])
    assert float(out[0]) == pytest.approx(0.001, abs=1e-12)


def test_fixed_pose_control_is_labelled_and_never_optimized() -> None:
    horn = frustum_surface()
    request = FrontierRequest(
        horn=horn, cabinet=CABINET, driver=DRIVER, compression=COMPRESSION,
        support=SUPPORT_SEATED, clearance="v2", label="frustum")
    candidate = fixed_pose_control(request, dy_mm=273.0, dz_mm=0.0, y_w_mm=140.0)
    assert candidate.placement_status == "fixed_pose_control"
    assert candidate.placement_policy_id == "fixed_rim_gap_20mm_mouth_flush_v0"
    assert candidate.to_dict()["kind"] == "placement_candidate_v1"
    assert candidate.predicates["F1"].status == VIOLATION
