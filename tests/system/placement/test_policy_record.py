"""WP7a 4.3: one digest-bearing placement policy record (D-06).

Every v1 value is in ``PlacementPolicy``.  Changing a field changes the digest; the
frontier must read the policy (a changed ``c_req`` moves the derived height), which is
the behavioural form of "no policy constant outside the record".
"""
from __future__ import annotations

import dataclasses

import pytest

from hornlab_search.system.placement import (
    DEFAULT_POLICY,
    PASS,
    PlacementPolicy,
    PredicateResult,
    dz_bounds,
    FrontierRequest,
    Cabinet,
    DriverGeometry,
    SupportGeometry,
    run_frontier,
)
from hornlab_search.system.placement.contract import PlacementPolicyError

from placement_fixtures import frustum_surface


def test_default_policy_matches_the_d06_table() -> None:
    p = DEFAULT_POLICY
    assert p.c_req_mm == 3.0
    assert p.cone_keepout_radius == "woofer_frame_outer_radius"
    assert p.cone_keepout_excursion_multiplier == 1.5
    assert set(p.port_positions_supported) == {"none", "rear"}
    assert p.forward_projection_mm == 0.0
    assert set(p.support_models_product_eligible) == {"seated_contact", "bracket_modeled"}
    assert p.com_margin_fraction == 0.20
    assert set(p.com_axes) == {"x", "z"}
    assert p.y_w_step_mm == 5.0 and p.dz_coarse_step_mm == 10.0
    assert p.dy_bisect_tol_mm == 0.01 and p.dz_refine_tol_mm == 0.5
    assert p.dy_scan_step_mm == 0.25
    # D-06: EPS margins / tie-break are not used until calibrated.
    assert p.eps_fidelity is None and p.tiebreak_order is None
    assert p.id == "geometry_first_placement_v1"


def test_policy_digest_is_stable_and_covers_every_field() -> None:
    assert DEFAULT_POLICY.digest() == "228a98ed82ca9e4a"
    base = DEFAULT_POLICY.digest()
    changes = {
        "c_req_mm": 3.5, "cone_keepout_radius": "other",
        "cone_keepout_excursion_multiplier": 2.0,
        "port_positions_supported": ("none",),
        "forward_projection_mm": 25.0,
        "support_models_product_eligible": ("seated_contact",),
        "com_margin_fraction": 0.25, "com_axes": ("x",),
        "support_solid_gap_mm": 1e-3, "y_w_step_mm": 2.0,
        "dz_coarse_step_mm": 5.0, "dy_bisect_tol_mm": 0.02,
        "dz_refine_tol_mm": 0.25, "dy_scan_step_mm": 0.5,
        "dy_confirm_offsets_mm": (0.2,), "rear_margin_mm": 5.0,
        "eps_fidelity": 0.1, "tiebreak_order": ("tau",), "delay_method_id": "x",
    }
    for name, value in changes.items():
        try:
            changed = dataclasses.replace(DEFAULT_POLICY, **{name: value})
        except PlacementPolicyError:
            # Invalid values are refused at construction (e.g. another cone-radius law
            # or a non-x/z COM axis set); that is the validation path, not a digest path.
            assert name in ("cone_keepout_radius", "com_axes")
            continue
        assert changed.digest() != base, name


def test_predicate_result_requires_a_witness_and_valid_status() -> None:
    with pytest.raises(PlacementPolicyError):
        PredicateResult(predicate="F1", status=PASS)
    with pytest.raises(PlacementPolicyError):
        PredicateResult(predicate="F1", status="MAYBE", witness={"x": 1})
    assert PredicateResult(predicate="F1", status=PASS, witness={"x": 1}).ok


def _request(policy: PlacementPolicy) -> FrontierRequest:
    return FrontierRequest(
        horn=frustum_surface(), cabinet=Cabinet(width_mm=320.0, height_mm=500.0,
                                               depth_mm=360.0),
        driver=DriverGeometry(driver_id="frame", frame_od_mm=315.2, depth_mm=140.6),
        compression=None,
        support=SupportGeometry(model="unmodeled_cantilever"),
        policy=policy, clearance="v2", dz_mm=(-300.0,), y_w_mm=(0.0,),
        include_frame=False, include_motor=False, include_compression=False)


def test_frontier_reads_c_req_from_the_policy_not_a_constant() -> None:
    strict = dataclasses.replace(DEFAULT_POLICY, c_req_mm=5.0)
    loose = run_frontier(_request(DEFAULT_POLICY))
    tighter = run_frontier(_request(strict))
    assert strict.digest() != DEFAULT_POLICY.digest()
    assert loose.candidates and tighter.candidates
    dy_loose = loose.candidates[0].pose["dy_mm"]
    dy_tight = tighter.candidates[0].pose["dy_mm"]
    assert dy_tight - dy_loose == pytest.approx(2.0, abs=0.05)
    assert tighter.candidates[0].placement_policy_digest == strict.digest()


def test_dz_bounds_use_forward_projection_zero_and_the_declared_rear_extent() -> None:
    req = _request(DEFAULT_POLICY)
    lo, hi = dz_bounds(req)
    assert hi == pytest.approx(-200.0)          # mouth flush: z_max = 200 mm
    assert lo == pytest.approx(-360.0)          # horn rear at the cabinet back plane
    assert lo < hi
