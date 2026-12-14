"""Owner 2026-12-14 freestanding placement regressions (EXECUTE_FIRST handoff).

Front-view overlap is never a mechanical refusal; only finite 3-D penetration,
sub-clearance exact distance, or moving-sweep interference refuses.  Legacy
flush policy/digest/tests are untouched controls.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from hornlab_search.system import woofer_seed as W
from hornlab_search.system.boundarylab import collision
from hornlab_search.system.placement import (
    DEFAULT_POLICY,
    FREESTANDING_POLICY_ID,
    Cabinet,
    CompressionDriverGeometry,
    DriverGeometry,
    FrontierRequest,
    SupportGeometry,
    dz_bounds,
    evaluate_f2,
    evaluate_f4,
    freestanding_policy,
    run_frontier,
)
from hornlab_search.system.placement.contract import PlacementPolicyError

from placement_fixtures import box_surface, frustum_surface

CABINET = Cabinet(width_mm=320.0, height_mm=500.0, depth_mm=360.0)
# Woofer centre y=140 mm, moving radius 130 mm (top y=270 mm).  Finite sweep:
# xmech 5 + surround 7 + c_req 3 = z=15 mm.
DRIVER = DriverGeometry(driver_id="synthetic-12", frame_od_mm=315.2,
                        cutout_mm=260.0, depth_mm=140.6,
                        moving_diameter_mm=260.0, xmax_mm=4.92, xmech_mm=5.0,
                        surround_height_mm=7.0, port_position="rear")
POLICY = freestanding_policy(dz_bounds_mm=(-400.0, 200.0),
                             dy_bounds_mm=(0.0, 500.0))


def _plate(*, y_lo_mm=-5.0, y_hi_mm=5.0, z_lo_mm=77.0, z_hi_mm=80.0):
    return box_surface(lo=(-0.05, y_lo_mm / 1e3, z_lo_mm / 1e3),
                       hi=(0.05, y_hi_mm / 1e3, z_hi_mm / 1e3))


def _evaluate(surface, dy_mm, dz_mm=0.0, driver=DRIVER, policy=POLICY):
    placed = collision.transform_surface(
        surface, translation_mm=(0.0, dy_mm, dz_mm))
    f2 = evaluate_f2(placed, cabinet=CABINET, driver=driver, y_w_mm=140.0,
                     policy=policy)
    f4 = evaluate_f4(surface, driver=driver, dy_mm=dy_mm, dz_mm=dz_mm,
                     y_w_mm=140.0, policy=policy)
    return f2, f4


def test_legacy_policy_digest_and_id_are_preserved() -> None:
    assert DEFAULT_POLICY.digest() == "228a98ed82ca9e4a"
    assert DEFAULT_POLICY.id == "geometry_first_placement_v1"
    assert POLICY.id == FREESTANDING_POLICY_ID
    assert POLICY.digest() != DEFAULT_POLICY.digest()
    assert POLICY.payload()["cone_shadow_limit_fraction"] is None
    assert POLICY.payload()["visual_overlap_is_collision"] is False
    with pytest.raises(PlacementPolicyError):
        freestanding_policy(dz_bounds_mm=(10.0, 10.0), dy_bounds_mm=(0.0, 1.0))


def test_freestanding_dz_bounds_are_explicit_not_flush_or_rear_derived() -> None:
    req = FrontierRequest(
        horn=frustum_surface(), cabinet=CABINET, driver=DRIVER, compression=None,
        support=SupportGeometry(model="support_unverified"), policy=POLICY,
        clearance="v2", dz_mm=(80.0,), y_w_mm=(140.0,),
        include_frame=False, include_motor=False, include_compression=False)
    lo, hi = dz_bounds(req)
    assert (lo, hi) == (-400.0, 200.0)  # mouth forward of baffle is allowed


def test_handoff_synthetic_cone_overlap_passes_with_shadow() -> None:
    # Lip at y=260 mm (10 mm front-view overlap of cone top 270), z=80 mm,
    # finite sweep ends z=15 mm including clearance.
    f2, f4 = _evaluate(_plate(), dy_mm=265.0)
    assert f2.measured["cone_keepout"]["status"] == "PASS"
    assert f4.status == "PASS"
    assert f2.measured["cone_keepout"]["height_mm"] == pytest.approx(15.0)
    shadow = f2.measured["cone_shadow"]
    assert shadow["overlap_area_mm2"] > 0.0
    assert shadow["overlap_fraction"] > 0.0
    assert shadow["is_collision"] is False


def test_same_material_inside_sweep_is_violation() -> None:
    f2, f4 = _evaluate(_plate(z_lo_mm=2.0, z_hi_mm=5.0), dy_mm=265.0)
    assert f2.measured["cone_keepout"]["status"] == "VIOLATION"
    assert f4.status == "VIOLATION"


def test_no_overlap_control_has_zero_shadow_and_passes() -> None:
    f2, f4 = _evaluate(_plate(z_lo_mm=2.0, z_hi_mm=5.0), dy_mm=285.0)
    assert f4.status == "PASS"
    assert f2.measured["cone_shadow"]["overlap_area_mm2"] == 0.0


def test_exact_clearance_threshold_at_sweep_boundary() -> None:
    # Sweep prism already includes c_req (top z=15).  Touching it is a
    # violation; 1 mm beyond it (4 mm to the physical surround top) passes.
    _f2_top, f4_top = _evaluate(_plate(z_lo_mm=15.0, z_hi_mm=18.0), dy_mm=265.0)
    assert f4_top.status == "VIOLATION"
    _f2_past, f4_past = _evaluate(_plate(z_lo_mm=16.0, z_hi_mm=19.0), dy_mm=265.0)
    assert f4_past.status == "PASS"
    assert _f2_past.measured["cone_keepout"]["status"] == "PASS"


def test_triangle_interior_crosses_footprint_with_all_vertices_outside() -> None:
    points = np.array([[-0.20, 0.140, 0.010],
                       [0.20, 0.140, 0.010],
                       [0.0, 0.340, 0.010]])
    surface = collision.Surface(points=points, triangles=np.array([[0, 1, 2]]),
                                label="interior-crossing")
    # Every vertex is 200 mm from the cone centre (> 130 mm radius); the
    # triangle interior covers the centre at z=10 mm, inside the sweep.
    f2, f4 = _evaluate(surface, dy_mm=0.0)
    assert f2.measured["cone_keepout"]["status"] == "VIOLATION"
    assert f4.status == "VIOLATION"


def test_missing_surround_and_proxy_excursion_are_unproven_freestanding() -> None:
    no_surround = dataclasses.replace(DRIVER, driver_id="no-surround",
                                      surround_height_mm=None)
    f2, f4 = _evaluate(_plate(), dy_mm=265.0, driver=no_surround)
    assert f2.measured["cone_keepout"]["status"] == "UNPROVEN"
    assert f4.status == "UNPROVEN"

    proxy_only = dataclasses.replace(DRIVER, driver_id="proxy", xmech_mm=None)
    f2p, f4p = _evaluate(_plate(), dy_mm=265.0, driver=proxy_only)
    assert f2p.measured["cone_keepout"]["status"] == "UNPROVEN"
    assert "proxy" in f2p.measured["cone_keepout"]["reason"]
    assert f4p.status == "UNPROVEN"
    # Legacy keeps the historical 1.5*Xmax fallback (control only).
    f2l, _f4l = _evaluate(_plate(), dy_mm=265.0, driver=proxy_only,
                          policy=DEFAULT_POLICY)
    assert f2l.measured["cone_keepout"]["status"] == "PASS"
    assert f2l.measured["cone_keepout"]["excursion_source"] == "xmax_x1.5_proxy"


def test_f2_f4_agree_on_freestanding_sweep() -> None:
    for z_lo, expected in ((2.0, "VIOLATION"), (16.0, "PASS")):
        f2, f4 = _evaluate(_plate(z_lo_mm=z_lo, z_hi_mm=z_lo + 3.0), dy_mm=265.0)
        assert f2.measured["cone_keepout"]["status"] == f4.status == expected
        assert f4.measured["shared_with_F2"] is True


def test_woofer_seed_freestanding_aabb_overlap_is_not_a_refusal() -> None:
    envelope = W.envelope_from_bbox_m(
        (-0.116, -0.116, -0.003, 0.116, 0.116, 0.140),
        source="test", design_hash="freestanding-test")
    from hornlab_search.system import contracts as C
    box = C.BoxPoint(kind="vented", external_width_mm=320.0,
                     external_height_mm=500.0, external_depth_mm=360.0,
                     net_volume_l=40.0, wall_mm=18.0, port_type="none",
                     port_throat_area_cm2=0.0, port_nfr=0.0,
                     requested_tuning_hz=45.0,
                     derived_effective_port_length_m=0.0,
                     derived_tuning_hz=45.0, fits={})
    legacy = W.placement_legality(envelope, box, dy_mm=120.0, dz_mm=50.0,
                                  woofer_frame_radius_mm=157.6,
                                  woofer_rear_depth_mm=140.6,
                                  woofer_frame_center_y_mm=140.0)
    free = W.placement_legality(envelope, box, dy_mm=120.0, dz_mm=50.0,
                                woofer_frame_radius_mm=157.6,
                                woofer_rear_depth_mm=140.6,
                                woofer_frame_center_y_mm=140.0,
                                placement_policy="freestanding")
    assert legacy.status == "FAIL"
    # No stored surface: UNPROVEN (never PASS), but no AABB/spacing refusal.
    assert free.status == "UNPROVEN"
    assert free.reasons == ()
    assert any("broad-phase" in note for note in free.notes)


def test_frontier_freestanding_preserves_multiple_heights_and_forward_poses() -> None:
    req = FrontierRequest(
        horn=frustum_surface(), cabinet=CABINET, driver=DRIVER,
        compression=CompressionDriverGeometry(
            driver_id="syn-cd", body_diameter_mm=60.0, body_length_mm=80.0,
            mass_kg=1.2),
        support=SupportGeometry(model="support_unverified"), policy=POLICY,
        clearance="v2", dz_mm=(50.0,), dy_mm=(260.0, 300.0, 340.0),
        y_w_mm=(140.0,), include_frame=True, include_motor=False,
        include_compression=True, refine_dz=False)
    result = run_frontier(req)
    # dz=+50 puts every frustum point forward (min_legal_dy seed is None);
    # the poses are sampled, not discarded, and multiple heights survive.
    assert len(result.candidates) == 3
    assert {c.pose["dy_mm"] for c in result.candidates} == {260.0, 300.0, 340.0}
    assert all(c.placement_policy_id == FREESTANDING_POLICY_ID
               for c in result.candidates)
    by_dy = {c.pose["dy_mm"]: c for c in result.candidates}
    # Lowest sampled height genuinely penetrates cabinet/frame/sweep: refused,
    # never relabelled proxy_only despite missing motor/support data.
    assert by_dy[260.0].placement_status == "refused"
    assert by_dy[260.0].predicates["F1"].status == "VIOLATION"
    # Highest pose is clear of cabinet; support/driver data still UNPROVEN so
    # it is honestly proxy_only, not promoted.
    assert by_dy[340.0].predicates["F1"].status == "PASS"
    assert by_dy[340.0].placement_status == "proxy_only"
    for candidate in result.candidates:
        if "cone_shadow" in candidate.keepouts.get("rows", {}):
            assert candidate.keepouts["rows"]["cone_shadow"]["is_collision"] is False


def test_driver_body_checked_against_cabinet_not_own_horn() -> None:
    # Compression body prism (r=30, length 80) at dz=50/dy=260 overlaps the
    # cabinet box region behind the horn throat; F1 must report the body rows.
    req = FrontierRequest(
        horn=frustum_surface(), cabinet=CABINET, driver=DRIVER,
        compression=CompressionDriverGeometry(
            driver_id="syn-cd", body_diameter_mm=60.0, body_length_mm=80.0,
            mass_kg=1.2),
        support=SupportGeometry(model="support_unverified"), policy=POLICY,
        clearance="v2", dz_mm=(50.0,), dy_mm=(260.0,), y_w_mm=(140.0,),
        include_frame=True, include_motor=False, include_compression=True,
        refine_dz=False)
    candidate = run_frontier(req).candidates[0]
    solids = candidate.clearance["solids"]
    assert any(name.startswith("compression_body_vs_") for name in solids)
    assert "compression_driver" not in solids  # no horn-vs-own-driver row


def test_nov22_replay_evidence_classification() -> None:
    """Replay of the 2026-11-22 stored-mesh evidence (no fresh solve/meshing).

    ``measurements.json`` was produced by tools/system/freestanding_render.py
    from the stored lecleach_rollback_1in_v6 mesh at the recorded P1/P2b/P3/P2
    translations, with the exact cabinet-box v2 and frame-prism routines.
    Caveats from the Nov22 record stand: box solid vs compiled exterior mesh
    (P2b cabinet gap 10.44 mm here vs 10.000 mm recorded on the compiled
    exterior), area-equivalent moving-diameter proxy for the cone disc, and
    support unverified (no candidate is promoted).
    """
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[3] / "docs/evidence" \
        / "freestanding_placement_2026-12-14" / "measurements.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    by_name = {row["pose"]: row for row in data["poses"]}
    assert by_name["01_above_top_P1"]["verdict"] == "CLEAR"
    assert by_name["01_above_top_P1"]["cone_shadow"]["overlap_fraction"] == 0.0
    p2b = by_name["02_overhang_front_P2b"]
    assert p2b["verdict"] == "CLEAR"
    # Qualified reporting: cabinet/frame exact only, never a bare CLEAR.
    assert p2b["qualified_verdict"] == \
        "CLEAR_CABINET_FRAME_ONLY__SWEEP_SUPPORT_UNPROVEN"
    assert p2b["cabinet_clearance_mm"] >= 10.0
    assert p2b["frame_clearance_mm"] == pytest.approx(10.0, abs=1e-6)
    # Real stored candidate overlapping the cone projection, physically clear:
    # overlapping material sits >90 mm in front of the baffle plane.
    assert p2b["cone_shadow"]["overlap_fraction"] > 0.0
    assert p2b["min_z_mm_material_inside_cone_disc"] > 90.0
    assert by_name["03_cone_overlap_clear_P3"]["verdict"] == "CLEAR"
    assert by_name["03_cone_overlap_clear_P3"]["cabinet_clearance_mm"] == \
        pytest.approx(37.121, abs=0.01)
    p2 = by_name["04_true_collision_refused_P2"]
    assert p2["verdict"] == "REFUSED"
    assert p2["frame_intersecting"] is True


def test_preview_to_frontier_same_pose_no_flush_override() -> None:
    from hornlab_search.system.placement.preview import inspect_frontier
    from hornlab_search.system import contracts as C

    driver = W.load_driver_catalog(["faitalpro_12pr300"]).entries[0].driver
    box = C.BoxPoint(kind="vented", external_width_mm=420.0,
                     external_height_mm=620.0, external_depth_mm=420.0,
                     net_volume_l=85.0, wall_mm=18.0, port_type="round_flared",
                     port_throat_area_cm2=65.0, port_nfr=0.0,
                     requested_tuning_hz=45.0,
                     derived_effective_port_length_m=0.15,
                     derived_tuning_hz=45.0, fits={})
    ranges = C.AssemblyRanges(horn_mounting_offset_z_mm_range=(-100.0, 100.0))
    policy = freestanding_policy(dz_bounds_mm=(-100.0, 100.0),
                                 dy_bounds_mm=(-100.0, 600.0))
    pose = {"woofer_y_mm": 140.0, "horn_y_mm": 340.0, "horn_z_mm": 50.0}
    result = inspect_frontier(frustum_surface(), "fixture-sha", "fixture-hash",
                              driver, box, pose, ranges, policy=policy,
                              dy_mm_values=(340.0,), dz_mm_values=(50.0,))
    assert result["placement_profile"] == "freestanding"
    assert result["fixed"]["pose"]["dz_mm"] == 50.0
    assert result["fixed"]["placement_policy_id"] == FREESTANDING_POLICY_ID
    assert result["frontier"]
    assert all(c["pose"]["dz_mm"] == 50.0 for c in result["frontier"])
    assert result["cone_shadow"] is not None
