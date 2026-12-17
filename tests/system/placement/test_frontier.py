"""WP7a 4.5: CPU-only geometry frontiers for dedea434 / Home A-B, v1 vs v2.

No BEM, no solver, no mesh generation.  The dossier poses are reproduced exactly (the
WP7a root-cause row 6 numbers) and the v2 exact distance shrinks every one of them.
"""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.system import assembly_pose as AP
from hornlab_search.system.boundarylab import collision as K
from hornlab_search.system.placement import (
    Cabinet,
    DEFAULT_POLICY,
    DriverGeometry,
    FrontierRequest,
    SupportGeometry,
    dz_bounds,
    fixed_pose_control,
    run_frontier,
)

from placement_fixtures import frustum_surface, home_surface

CABINET = Cabinet(width_mm=420.0, height_mm=620.0, depth_mm=420.0, wall_mm=18.0)
DRIVER_12 = DriverGeometry(driver_id="faitalpro_12pr300", frame_od_mm=315.2,
                           cutout_mm=283.0, depth_mm=140.6, moving_diameter_mm=260.5,
                           xmax_mm=4.92, port_position="rear",
                           source="examples/systems/driver_geometry/faitalpro_12pr300.yaml")
SUPPORT = SupportGeometry(model="support_unverified", note="owner D1: no mass record")


def _request(which: str, *, clearance: str = "v2", dz=None, y_w=(140.0,),
             frame: bool = False) -> FrontierRequest:
    return FrontierRequest(
        horn=home_surface(which), cabinet=CABINET, driver=DRIVER_12, compression=None,
        support=SUPPORT, clearance=clearance, dz_mm=dz, y_w_mm=y_w,
        include_frame=frame, include_motor=False, include_compression=False,
        label=f"HOME-{which}")


# --------------------------------------------------------------- signed depth / ledger

def test_dz_bounds_are_signed_and_reach_rearward() -> None:
    req = _request("A", dz=(-300.0,))
    lo, hi = dz_bounds(req)
    assert hi == pytest.approx(-269.61, abs=1e-3)      # P_fwd = 0: mouth flush
    assert lo < -400.0                                  # rear at the cabinet back plane
    assert lo < hi


def test_frontier_keeps_the_infeasible_ledger_and_never_clamps_dz() -> None:
    # dz=+50 puts every horn point in front of the baffle plane: no horn part over the top.
    req = _request("A", dz=(50.0,), y_w=(140.0,))
    result = run_frontier(req)
    assert not result.candidates
    assert result.ledger and "no horn part remains over the cabinet top" in \
        result.ledger[0]["reason"]


def test_rearward_rows_are_present() -> None:
    req = _request("A", dz=(-380.0, -340.0, -300.0), y_w=(140.0,))
    result = run_frontier(req)
    assert result.candidates
    assert all(c.pose["dz_mm"] < -260.0 for c in result.candidates)
    assert min(c.pose["dz_mm"] for c in result.candidates) == pytest.approx(-380.0)


# --------------------------------------------------------------- coarse-to-fine vs dense

def test_frontier_matches_a_dense_one_mm_scan() -> None:
    coarse = run_frontier(_request("A", dz=(-280.0, -270.0, -260.0), y_w=(140.0,)))
    dense_dz = tuple(float(v) for v in np.arange(-280.0, -259.0, 1.0))
    dense = run_frontier(_request("A", dz=dense_dz, y_w=(140.0,)))
    coarse_by_dz = {round(c.pose["dz_mm"], 6): c.pose["dy_mm"] for c in coarse.candidates}
    dense_by_dz = {round(c.pose["dz_mm"], 6): c.pose["dy_mm"] for c in dense.candidates}
    for dz in (-280.0, -270.0, -260.0):
        assert dz in coarse_by_dz and dz in dense_by_dz
        assert coarse_by_dz[dz] == pytest.approx(dense_by_dz[dz], abs=0.05)
    # the refinement must not lose a coarse row; extra rows are allowed but not required
    # when the status and s_y slope are smooth across the bracket.
    assert len(coarse.candidates) >= 3


# --------------------------------------------------------------- vertex-event refinement

def test_vertex_event_inside_a_coarse_bracket_is_evaluated() -> None:
    """The frustum mouth vertices enter the rear set at dz = c_req - 200 = -197 mm.

    A coarse grid of (-210, -190) contains that vertex event; the frontier must evaluate
    it (WP7a section 2.3 step 4), not interpolate across the jump.
    """
    import dataclasses

    policy = dataclasses.replace(DEFAULT_POLICY, forward_projection_mm=250.0)
    request = FrontierRequest(
        horn=frustum_surface(), cabinet=CABINET,
        driver=DRIVER_12, compression=None, support=SUPPORT, policy=policy,
        clearance="v2", dz_mm=(-200.0, -190.0), y_w_mm=(140.0,),
        include_frame=False, include_motor=False, include_compression=False)
    result = run_frontier(request)
    assert result.candidates
    near = [c for c in result.candidates if abs(c.pose["dz_mm"] + 197.0) <= 0.5]
    assert near, sorted(c.pose["dz_mm"] for c in result.candidates)
    # On the low side of the event all vertices are rear points -> dy ~ 273 mm; on the
    # high side the mouth vertices drop out -> dy ~ 403 mm.  The event row must be one of
    # the two, never an interpolated 338.
    assert near[0].pose["dy_mm"] < 300.0 or near[0].pose["dy_mm"] > 380.0


# --------------------------------------------------------------- real driver envelope

def test_real_frame_not_the_demo_diameter() -> None:
    req = _request("A", dz=(-300.0,), frame=True)
    solids, missing = req.solids(dy_mm=400.0, dz_mm=-300.0, y_w_mm=140.0)
    by_name = {name: solid for name, solid, _gap in solids}
    assert "woofer_frame" in by_name
    assert by_name["woofer_frame"].radius_mm == pytest.approx(157.6, abs=1e-9)
    assert by_name["woofer_frame"].radius_mm != pytest.approx(130.5)   # Sd demo value
    # 620/2 - 315.2/2 - 3 = 149.4 mm, not the 176.5 mm the demo diameter would allow.
    assert req.max_legal_y_w_mm() == pytest.approx(149.4, abs=1e-9)
    with_compression = _request("A", dz=(-300.0,), frame=True)
    with_compression = FrontierRequest(
        horn=with_compression.horn, cabinet=with_compression.cabinet,
        driver=with_compression.driver, compression=None,
        support=with_compression.support, clearance="v2", dz_mm=(-300.0,),
        y_w_mm=(140.0,), include_frame=True, include_motor=False,
        include_compression=True)
    _solids, missing2 = with_compression.solids(dy_mm=400.0, dz_mm=-300.0, y_w_mm=140.0)
    assert "compression_driver" in {name for name, _why in missing2}


# --------------------------------------------------------------- dossier reproduction

DOSSIER = {
    "A": {  # dz: (v1 clearance mm, v2 upper bound from WP7a, spacing mm)
        -100.0: (3.800, 2.629, 220.05),
        -50.0: (3.757, 3.50, 202.21),
        0.0: (3.000, 3.00, 194.00),
    },
    "B": {
        -100.0: (3.651, 2.60, 228.30),
        -50.0: (3.044, 2.101, 203.12),
        0.0: (3.000, 3.00, 194.00),
    },
}


def test_dossier_points_reproduce_and_v2_shrinks_them() -> None:
    box = CABINET.box()
    cabinet = {"external_width_mm": CABINET.width_mm, "external_height_mm": CABINET.height_mm,
               "external_depth_mm": CABINET.depth_mm}
    for which, rows in DOSSIER.items():
        horn = home_surface(which)
        points_mm = horn.points * 1e3
        for dz, (v1_expected, v2_bound, spacing) in rows.items():
            dy = AP.min_legal_dy_mm(points_mm, dz_mm=dz, cabinet=cabinet, clearance_mm=3.0)
            placed = K.transform_surface(horn, translation_mm=(0.0, dy, dz))
            v1 = K.triangle_surface_box_distance(placed, box, cutoff_m=0.05)
            v2 = K.triangle_surface_box_distance_v2(placed, box, cutoff_m=0.05)
            assert dy - 140.0 == pytest.approx(spacing, abs=0.01), (which, dz)
            assert v1["min_distance_m"] * 1e3 == pytest.approx(v1_expected, abs=2e-3), \
                (which, dz, v1["min_distance_m"] * 1e3)
            assert v2["min_distance_m"] * 1e3 <= v2_bound + 1e-3, (which, dz)
            assert v2["min_distance_m"] <= v1["min_distance_m"] + 1e-12


def test_v2_frontier_is_not_lower_than_v1() -> None:
    v1 = run_frontier(_request("A", clearance="v1", dz=(-300.0,), y_w=(140.0,)))
    v2 = run_frontier(_request("A", clearance="v2", dz=(-300.0,), y_w=(140.0,)))
    assert v1.candidates and v2.candidates
    assert v2.candidates[0].pose["dy_mm"] >= v1.candidates[0].pose["dy_mm"] - 1e-9
    for candidate in (v1.candidates[0], v2.candidates[0]):
        clearance = candidate.clearance["solids"]["cabinet"]["min_distance_mm"]
        assert clearance + 1e-9 >= DEFAULT_POLICY.c_req_mm
    assert v1.candidates[0].clearance_method == "exact_triangle_box_v1"
    assert v2.candidates[0].clearance_method == "exact_triangle_box_v2"


# --------------------------------------------------------------- fixed-pose controls

def test_abx_flush_pose_is_a_labelled_control() -> None:
    for which in ("A", "B"):
        horn = home_surface(which)
        z_max = float((horn.points[:, 2] * 1e3).max())
        request = _request(which, dz=(-z_max,), y_w=(140.0,))
        dy = AP.min_legal_dy_mm(
            horn.points * 1e3, dz_mm=-z_max,
            cabinet={"external_width_mm": CABINET.width_mm,
                     "external_height_mm": CABINET.height_mm,
                     "external_depth_mm": CABINET.depth_mm},
            clearance_mm=3.0)
        candidate = fixed_pose_control(request, dy_mm=float(dy), dz_mm=-z_max,
                                       y_w_mm=140.0)
        assert candidate.placement_status == "fixed_pose_control"
        assert candidate.placement_policy_id == "fixed_rim_gap_20mm_mouth_flush_v0"
        assert candidate.pose["mouth_z_mm"] == pytest.approx(0.0, abs=1e-6)
