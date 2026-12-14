from dataclasses import replace
import math

import pytest

from hornlab_search.meh.drivers import ConeDriver
from hornlab_search.system import bass_reference as br
from hornlab_search.system.contracts import VentedBoxRanges


def driver():
    return ConeDriver(name="fixture", re_ohm=6, le_h=0, bl_tm=12, sd_m2=.05,
                      xmax_m=.01, p_aes_w=300, fs_hz=35, rms_kg_s=2,
                      mms_kg=.1, cms_m_per_n=.0002, cutout_mm=250,
                      frame_od_mm=300, depth_mm=120, source="test")


def test_rectangular_grid_saves_feasible_geometry_before_square_pruning():
    d = driver()
    ranges = VentedBoxRanges(external_width_mm_range=(360, 500),
        external_height_mm_range=(470, 700), external_depth_mm_range=(220, 320),
        net_volume_l_range=(60, 60), tuning_hz_range=(45, 45),
        port_throat_area_cm2_range=(60, 60), port_type="round_straight")
    old = br.feasible_boxes(d, ranges)
    assert old and old[0].external_depth_mm > ranges.external_depth_mm_range[1]
    ledger = {}
    points = br.rectangular_boxes(d, ranges, limit_boxes=64, ledger=ledger)
    assert points and ledger["feasible_rectangles"] >= len(points)
    assert len({(p.external_width_mm, p.external_height_mm, p.external_depth_mm)
                for p in points}) == len(points)
    assert any(360 < p.external_width_mm < 500 and 470 < p.external_height_mm < 700
               for p in points)
    for p in points:
        assert 360 <= p.external_width_mm <= 500
        assert 470 <= p.external_height_mm <= 700
        assert 220 - 1e-9 <= p.external_depth_mm <= 320 + 1e-9
        assert p.external_width_mm - 36 >= 320
        assert p.external_height_mm - 36 >= 320
        assert p.external_depth_mm - 36 >= 140
        assert br.port_neck_length_mm(p) <= p.external_depth_mm - 36 - 60 + 1e-9
        gross = ((p.external_width_mm - 36) * (p.external_height_mm - 36)
                 * (p.external_depth_mm - 36) / 1e6)
        assert gross == pytest.approx(p.fits["gross_volume_l"])
        assert gross == pytest.approx(p.net_volume_l + p.fits["non_port_displacement_l"]
                                      + p.fits["port_neck_displacement_l"])
        assert p.fits["physical_fit"] == "partial"
        assert p.fits["port_exit_fit"] == "unknown"
        assert p.fits["flare_geometry"] == "not_modeled"


def test_determinism_lf_diversity_explicit_displacement_and_limit():
    d = driver()
    ranges = VentedBoxRanges(external_depth_mm_range=(220, 570))
    ledger = {}
    points = br.rectangular_boxes(d, ranges, limit_boxes=12, displacement_l=4, ledger=ledger)
    assert points == br.rectangular_boxes(d, ranges, limit_boxes=12, displacement_l=4)
    assert len(points) == 12 and ledger["truncated"]
    assert len({p.net_volume_l for p in points}) > 2
    assert len({p.requested_tuning_hz for p in points}) > 2
    assert len({round(p.external_width_mm / p.external_height_mm, 4) for p in points}) > 3
    assert all(p.fits["non_port_displacement_l"] == 4 for p in points)
    assert len(br.rectangular_boxes(d, ranges, limit_boxes=1)) == 1


def test_refusals_and_unavailable_actual_geometry():
    d = driver()
    with pytest.raises(ValueError, match="frame"):
        br.rectangular_boxes(replace(d, frame_od_mm=None), VentedBoxRanges())
    with pytest.raises(ValueError, match="slot"):
        br.rectangular_boxes(d, VentedBoxRanges(port_type="slot"))
    with pytest.raises(ValueError, match="vented"):
        br.rectangular_boxes(d, VentedBoxRanges(kind="sealed"))
    with pytest.raises(ValueError, match="displacement"):
        br.rectangular_boxes(d, VentedBoxRanges(), displacement_l=-1)
    with pytest.raises(ValueError, match="limit_boxes"):
        br.rectangular_boxes(d, VentedBoxRanges(), limit_boxes=0)
    ledger = {}
    assert br.rectangular_boxes(d, VentedBoxRanges(external_width_mm_range=(200, 250)),
                                ledger=ledger) == []
    assert ledger["refusal_counts"]["dimension_bounds_or_driver"] == 1


def test_limits_are_nested_prefixes_and_dimensions_are_strictly_bounded():
    d = driver()
    r = VentedBoxRanges()
    small = br.rectangular_boxes(d, r, limit_boxes=8)
    middle = br.rectangular_boxes(d, r, limit_boxes=14)
    large = br.rectangular_boxes(d, r, limit_boxes=64)
    assert small == middle[:8] == large[:8]
    assert middle == large[:14]
    for p in large:
        assert r.external_width_mm_range[0] <= p.external_width_mm <= r.external_width_mm_range[1]
        assert r.external_height_mm_range[0] <= p.external_height_mm <= r.external_height_mm_range[1]
        assert r.external_depth_mm_range[0] <= p.external_depth_mm <= r.external_depth_mm_range[1]


@pytest.mark.parametrize("quick,lf_cap,aspect_cap", [(True, 64, 4), (False, 245, 9)])
def test_mode_grid_caps_and_prefixes(quick, lf_cap, aspect_cap):
    d = driver()
    ranges = VentedBoxRanges()
    ledger = {}
    full = br.rectangular_boxes(d, ranges, quick=quick, limit_boxes=64, ledger=ledger)
    assert ledger["lf_grid_points"] == lf_cap
    assert ledger["rectangle_grid_points"] <= lf_cap * aspect_cap
    assert ledger["feasible_rectangles"] <= ledger["rectangle_grid_points"]
    assert len(full) <= 64
    assert br.rectangular_boxes(d, ranges, quick=quick, limit_boxes=8) == full[:8]
    assert br.rectangular_boxes(d, ranges, quick=quick, limit_boxes=14) == full[:14]
    assert br.rectangular_boxes(d, ranges, quick=quick, limit_boxes=64) == full


def test_quick_mode_negative_inputs():
    with pytest.raises(ValueError, match="quick"):
        br.rectangular_boxes(driver(), VentedBoxRanges(), quick=1)
    with pytest.raises(ValueError, match="frame"):
        br.rectangular_boxes(replace(driver(), frame_od_mm=None), VentedBoxRanges(), quick=True)
    ledger = {}
    assert br.rectangular_boxes(driver(), VentedBoxRanges(external_width_mm_range=(200, 250)), quick=True, ledger=ledger) == []
    assert ledger["refusal_counts"]["dimension_bounds_or_driver"] == 1


# --------------------------------------------------------- port end-condition model (A1a P1)

#: Captured from the module *before* the end-condition model existed (HEAD b5bdeea5 output).
#: The default variant must reproduce these floats exactly, not approximately.
LEGACY_DEFAULT_DEEP = [
    (510.0, 763.0198536319463, 260.0, 75.0, 41.666666666666664, 76.25,
     90.76196448859521, 0.6920599792255385, 77.19205997922553, 41.66666666666666),
    (356.0, 748.544978260083, 260.0, 48.333333333333336, 65.0, 138.75,
     89.50563663779569, 1.2418907083494153, 51.07522404168275, 64.99999999999999),
    (510.0, 470.0, 475.89069533530613, 88.33333333333334, 59.166666666666664, 170.0,
     38.77770283908791, 0.6592209482644945, 90.49255428159783, 59.16666666666665),
    (356.0, 603.6066550971825, 312.7264620190981, 48.333333333333336,
     41.666666666666664, 45.0, 95.47483142194731, 0.42963674139876296,
     50.262970074732095, 41.666666666666664),
    (433.0, 470.0, 407.80346583931237, 61.66666666666667, 53.33333333333333, 107.5,
     83.19319911769057, 0.8943268905151737, 64.06099355718185, 53.33333333333333),
    (356.0, 594.7680723069647, 570.0, 88.33333333333334, 30.0, 138.75,
     407.13188198059686, 5.648954862480782, 95.48228819581412, 29.999999999999993),
    (510.0, 660.0, 387.6814078804181, 101.66666666666667, 53.33333333333333, 170.0,
     50.132554739521716, 0.8522534305718692, 104.01892009723854, 53.33333333333332),
    (356.0, 471.1431529554102, 320.49605055543066, 35.0, 59.166666666666664, 138.75,
     224.49605055543066, 3.1148827014566005, 39.6148827014566, 59.16666666666665),
]
LEGACY_DEFAULT_QUICK = [
    (356.0, 470.0, 499.3232703370177, 61.66666666666667, 65.0, 170.0,
     69.39230104343214, 1.1796691177383465, 64.34633578440501, 64.99999999999999),
    (356.0, 512.0279227587991, 472.06903378403547, 61.66666666666667, 30.0,
     86.66666666666666, 376.0690337840354, 3.2592649594616403, 66.42593162612832,
     29.999999999999993),
    (510.0, 470.0, 479.01426582351536, 88.33333333333334, 53.33333333333333, 170.0,
     76.57584557746664, 1.301789374816933, 91.13512270815028, 53.33333333333332),
    (356.0, 546.8616516940349, 260.0, 35.0, 65.0, 45.0,
     26.34737631742641, 0.11856319342841885, 36.61856319342842, 64.99999999999999),
]


def _fingerprint(points):
    return [(p.external_width_mm, p.external_height_mm, p.external_depth_mm,
             p.net_volume_l, p.requested_tuning_hz, p.port_throat_area_cm2,
             br.port_neck_length_mm(p), p.fits["port_neck_displacement_l"],
             p.fits["gross_volume_l"], p.derived_tuning_hz) for p in points]


def test_legacy_default_is_byte_identical_to_the_pre_model_control():
    """The default variant *is* today's model: exact floats, no tolerance, no silent swap."""
    d = driver()
    deep = br.rectangular_boxes(d, VentedBoxRanges(), limit_boxes=8)
    quick = br.rectangular_boxes(d, VentedBoxRanges(), quick=True, limit_boxes=4)
    assert _fingerprint(deep) == LEGACY_DEFAULT_DEEP
    assert _fingerprint(quick) == LEGACY_DEFAULT_QUICK
    # Naming the default explicitly changes nothing.
    assert br.rectangular_boxes(d, VentedBoxRanges(), limit_boxes=8,
                                port_end_variant="both_flanged") == deep
    assert all(p.fits["port_end_variant"] == "both_flanged" for p in deep + quick)
    assert all(p.fits["port_end_model"] == br.PORT_END_MODEL_VERSION for p in deep + quick)
    assert all(p.fits["port_displacement_model"] == br.PORT_DISPLACEMENT_MODEL_V1
               for p in deep + quick)


def test_end_condition_model_identity_matches_the_historical_definition():
    assert br.FLANGED_END_COEFF == 0.85 and br.UNFLANGED_END_COEFF == 0.61
    assert br.DEFAULT_PORT_END_VARIANT == "both_flanged"
    assert set(br.END_CONDITION_VARIANTS) == {
        "both_flanged", "one_flanged_one_unflanged", "both_unflanged"}
    assert br.end_condition_coefficient() == 1.7
    assert br.end_condition_coefficient("one_flanged_one_unflanged") == 1.46
    assert br.end_condition_coefficient("both_unflanged") == 1.22
    # Exact equality (not approx): the default is literally bassbox's N_END * 0.85.
    assert br.equivalent_bassbox_n_end() == br.bassbox.N_END
    assert br.end_condition_coefficient() == br.bassbox.N_END * 0.85
    with pytest.raises(ValueError, match="end-condition variant"):
        br.end_condition_coefficient("both_varnished")


def test_volume_closure_closes_analytically_within_a_stated_tolerance():
    """gross - net - driver - port = 0 to 1e-9 relative, including the walled displacement model."""
    d = driver()
    for kwargs in ({}, {"displacement_l": 4.0}, {"port_tube_wall_mm": 3.0}):
        points = br.rectangular_boxes(d, VentedBoxRanges(), limit_boxes=14, **kwargs)
        assert points
        for p in points:
            gross = ((p.external_width_mm - 36) * (p.external_height_mm - 36)
                     * (p.external_depth_mm - 36) / 1e6)
            assert gross == pytest.approx(p.fits["gross_volume_l"], rel=1e-12)
            residual = (gross - p.net_volume_l - p.fits["non_port_displacement_l"]
                        - p.fits["port_neck_displacement_l"])
            assert abs(residual) <= 1e-9 * gross, (
                f"volume closure residual {residual!r} L exceeds 1e-9 relative")
            if kwargs.get("port_tube_wall_mm"):
                assert p.fits["port_displacement_model"] == br.PORT_DISPLACEMENT_MODEL_V2
                straight_air = (p.port_throat_area_cm2 * 1e-4
                                * p.fits["port_physical_length_mm"])
                assert p.fits["port_physical_displacement_l"] > straight_air > 0.0
                assert (p.fits["port_physical_displacement_l"]
                        == p.fits["port_neck_displacement_l"])
            else:
                assert p.fits["port_displacement_model"] == br.PORT_DISPLACEMENT_MODEL_V1


def test_impossible_volume_is_refused_before_any_geometry():
    d = driver()
    ledger = {}
    assert br.rectangular_boxes(d, VentedBoxRanges(net_volume_l_range=(1000.0, 1000.0)),
                                ledger=ledger) == []
    # 1000 L at 30-65 Hz needs an effective length shorter than the end correction itself.
    assert ledger["refusal_counts"] == {"short_port_neck": ledger["lf_grid_points"]}
    assert ledger["lf_grid_points"] == 35
    assert ledger["selected"] == 0
    # The model is recorded even when nothing survives, so a refusal cannot hide it.
    assert ledger["port_end_model"] == br.PORT_END_MODEL_VERSION
    assert ledger["port_end_variant"] == br.DEFAULT_PORT_END_VARIANT
    assert ledger["port_displacement_model"] == br.PORT_DISPLACEMENT_MODEL_V1


def test_end_condition_variants_move_the_build_not_the_tuning():
    """Same (V, Fb, area): deltaL/neck/gross order, tuning stays put, limits stay separate."""
    d = driver()
    ranges = VentedBoxRanges(net_volume_l_range=(60.0, 60.0), tuning_hz_range=(45.0, 45.0),
                             port_throat_area_cm2_range=(60.0, 60.0))
    names = ("both_flanged", "one_flanged_one_unflanged", "both_unflanged")
    got = {}
    for name in names:
        ledger = {}
        points = br.rectangular_boxes(d, ranges, limit_boxes=1, port_end_variant=name,
                                      ledger=ledger)
        assert len(points) == 1
        assert ledger["port_end_variant"] == name
        assert ledger["port_end_coefficient"] == br.end_condition_coefficient(name)
        # Deterministic under the same request.
        assert points == br.rectangular_boxes(d, ranges, limit_boxes=1, port_end_variant=name)
        got[name] = points[0]
    f, o, u = (got[name] for name in names)
    assert (f.fits["port_end_correction_mm"] > o.fits["port_end_correction_mm"]
            > u.fits["port_end_correction_mm"] > 0.0)
    assert (f.fits["port_physical_length_mm"] < o.fits["port_physical_length_mm"]
            < u.fits["port_physical_length_mm"])
    assert (f.fits["port_neck_displacement_l"] < o.fits["port_neck_displacement_l"]
            < u.fits["port_neck_displacement_l"])
    assert (f.fits["gross_volume_l"] < o.fits["gross_volume_l"]
            < u.fits["gross_volume_l"])
    for p in (f, o, u):
        # A longer neck is the same tuning: the variant is a build choice, not a retune.
        assert p.derived_tuning_hz == pytest.approx(45.0, rel=1e-12)
        assert p.fits["tuning_uncertainty_hz"] > 0.0
        assert set(p.fits["tuning_hz_by_end_variant"]) == set(br.END_CONDITION_VARIANTS)
        assert p.fits["port_end_correction_mm"] == pytest.approx(
            br.end_condition_coefficient(p.fits["port_end_variant"])
            * math.sqrt(60.0e-4 / math.pi) * 1e3, rel=1e-12)
    # Excursion margin and port speed are driven by the acoustics, which do not move here:
    # they are reported separately from the end-condition uncertainty, never folded into it.
    assert f.fits["excursion_margin_db"] == pytest.approx(o.fits["excursion_margin_db"], rel=1e-12)
    assert f.fits["excursion_margin_db"] == pytest.approx(u.fits["excursion_margin_db"], rel=1e-12)
    assert f.fits["port_velocity_mps_40hz"] == pytest.approx(u.fits["port_velocity_mps_40hz"],
                                                            rel=1e-12)
    assert f.fits["port_velocity_mps_63hz"] == pytest.approx(u.fits["port_velocity_mps_63hz"],
                                                            rel=1e-12)
    assert f.fits["safe_output_claim"] is False
    assert f.fits["physical_fit"] == "partial"
    uncertainty = f.fits["tuning_hz_by_end_variant"]
    assert (abs(uncertainty["both_flanged"] - uncertainty["both_unflanged"])
            == pytest.approx(f.fits["tuning_uncertainty_hz"], rel=1e-12))


def test_tube_wall_switches_displacement_to_outer_geometry():
    """v2 displacement is the outer duct volume; the neck and the tuning do not change."""
    d = driver()
    ranges = VentedBoxRanges(net_volume_l_range=(60.0, 60.0), tuning_hz_range=(45.0, 45.0),
                             port_throat_area_cm2_range=(60.0, 60.0))
    plain = br.rectangular_boxes(d, ranges, limit_boxes=1)[0]
    walled = br.rectangular_boxes(d, ranges, limit_boxes=1, port_tube_wall_mm=3.0)[0]
    assert walled.fits["port_physical_length_mm"] == plain.fits["port_physical_length_mm"]
    assert walled.derived_tuning_hz == pytest.approx(plain.derived_tuning_hz, rel=1e-12)
    r_outer_m = math.sqrt(walled.port_throat_area_cm2 * 1e-4 / math.pi) + 3e-3
    expected = math.pi * r_outer_m ** 2 * walled.fits["port_physical_length_mm"]
    assert walled.fits["port_neck_displacement_l"] == pytest.approx(expected, rel=1e-12)
    assert walled.fits["port_neck_displacement_l"] > plain.fits["port_neck_displacement_l"]
    with pytest.raises(ValueError, match="port_tube_wall_mm"):
        br.rectangular_boxes(d, ranges, port_tube_wall_mm=-1.0)
    with pytest.raises(ValueError, match="end-condition variant"):
        br.rectangular_boxes(d, ranges, port_end_variant="both_flanged_ish")


def test_effective_length_is_separated_from_physical_and_never_sizes_displacement():
    l_eff = br.port_effective_length_m(60.0, 40.0, 100.0)
    assert l_eff == pytest.approx(br.bassbox.port_effective_length(0.060, 40.0, 0.010),
                                  rel=1e-12)
    r_eq = math.sqrt(100.0e-4 / math.pi)
    l_phys = br.port_physical_length_m(l_eff, r_eq)
    assert l_phys == pytest.approx(l_eff - br.end_condition_coefficient() * r_eq, rel=1e-12)
    assert 0.0 < l_phys < l_eff
    sections = (br.PortSection(l_phys * 1e3, 100.0),)
    displaced = br.port_physical_displacement_l(sections)
    assert displaced == pytest.approx(100.0 * l_phys * 1e3 * 1e-4, rel=1e-12)
    # Using L_eff here would overstate the gross box; the physical length must win.
    assert displaced < 100.0 * l_eff * 1e3 * 1e-4
    with pytest.raises(ValueError, match="effective port length"):
        br.port_physical_length_m(-1.0, r_eq)


def test_variable_section_inertance_is_monotone():
    ref = 28.2743388
    uniform = (br.PortSection(220.0, ref),)
    narrowed = (br.PortSection(110.0, ref), br.PortSection(110.0, ref / 2.0))
    flared = (br.PortSection(40.0, 40.0), br.PortSection(140.0, ref),
              br.PortSection(40.0, 40.0))
    i_uniform = br.section_inertance_inv_area_per_m(uniform)
    i_narrow = br.section_inertance_inv_area_per_m(narrowed)
    i_flared = br.section_inertance_inv_area_per_m(flared)
    assert i_narrow > i_uniform > i_flared > 0.0
    assert br.port_section_physical_length_equivalent_m(uniform, reference_area_cm2=ref) \
        == pytest.approx(0.22, rel=1e-12)
    areas = (14.0, ref, 60.0)
    equivalent = [br.port_section_physical_length_equivalent_m(
        (br.PortSection(220.0, a),), reference_area_cm2=ref) for a in areas]
    assert equivalent[0] > equivalent[1] > equivalent[2]
    # L_eff from a profile = S_ref * integral dx/A(x) + deltaL, exactly.
    l_eff = br.port_section_effective_length_m(uniform, reference_area_cm2=ref)
    assert l_eff == pytest.approx(
        0.22 + br.end_condition_coefficient() * math.sqrt(ref * 1e-4 / math.pi), rel=1e-12)
    # A duct built to the required physical length tunes to the request...
    reference = br.built_port_geometry(60.0, 40.0, uniform, reference_area_cm2=ref)
    required_m = reference["l_physical_required_m"]
    matched = br.built_port_geometry(
        60.0, 40.0, (br.PortSection(required_m * 1e3, ref),), reference_area_cm2=ref)
    assert matched["tuning_provided_hz"] == pytest.approx(40.0, rel=1e-9)
    assert matched["geometry_residual_m"] == pytest.approx(0.0, abs=1e-12)
    # ...and the same overall length flared at both ends is less inert, so it tunes higher.
    # The residual is reported, never turned into a pass/fail threshold.
    flared_same_length = (br.PortSection(0.2 * required_m * 1e3, 40.0),
                          br.PortSection(0.6 * required_m * 1e3, ref),
                          br.PortSection(0.2 * required_m * 1e3, 40.0))
    flared_built = br.built_port_geometry(60.0, 40.0, flared_same_length,
                                          reference_area_cm2=ref)
    assert flared_built["geometry_residual_m"] < 0.0
    assert flared_built["tuning_provided_hz"] > matched["tuning_provided_hz"]
    assert matched["l_eff_provided_m"] > flared_built["l_eff_provided_m"]
    assert matched["physical_fit"] == "partial"
    assert matched["flare_geometry"] == "declared_sections_not_verified"
    with pytest.raises(ValueError, match="area_cm2"):
        br.PortSection(10.0, 0.0)


def test_control_box_sensitivity_table_is_consistent():
    for net_l, fb_hz, area_cm2 in ((60.0, 40.0, 100.0), (115.0, 32.0, 60.0)):
        rows = br.control_box_sensitivity(net_l, fb_hz, area_cm2)
        assert [row["variant"] for row in rows] == list(br.END_CONDITION_VARIANTS)
        assert {row["port_effective_length_m"] for row in rows} == {
            rows[0]["port_effective_length_m"]}
        assert rows[0]["port_end_correction_mm"] > rows[1]["port_end_correction_mm"] \
            > rows[2]["port_end_correction_mm"]
        assert rows[0]["port_physical_length_mm"] < rows[2]["port_physical_length_mm"]
        assert rows[0]["gross_volume_l"] < rows[2]["gross_volume_l"]
        for row in rows:
            assert row["gross_volume_l"] == pytest.approx(
                net_l + row["port_physical_displacement_l"], rel=1e-12)
            assert row["port_physical_length_mm"] == pytest.approx(
                (row["port_effective_length_m"] - row["port_end_correction_mm"] * 1e-3) * 1e3,
                rel=1e-12, abs=1e-9)
            assert row["physical_fit"] == "partial"


# 2026-11-22 CAD fixture, from docs/evidence/horn_over_cabinet_2026-11-22/vented_overrides.json:
# port_area_m2 0.002827433388, port_length_m 0.22, port_wall_m 0.003, port_roundover_m 0.008,
# driver_diameter_m 0.2, cone_depth_m 0.04. The evidence's [measured] gross-to-net reduction is
# 0.4251280283485883 L on candidates A/C/D (d2_numbers.md section 2).
CAD_FIXTURE_PORT_AREA_CM2 = 28.2743388
CAD_FIXTURE_PORT_LENGTH_MM = 220.0
CAD_FIXTURE_PORT_WALL_MM = 3.0
CAD_FIXTURE_DISPLACEMENT_L = 0.4251280283485883


def test_cad_fixture_2026_11_22_port_control():
    """Control on the fixture's port side, where the geometry is fully recorded.

    The [measured] 0.425128 L is BL's *solid* cone+port subtraction; this module's closure is
    an air-envelope one (throat air / outer duct), so equality with it is NOT TESTED - the CAD
    solid model is not available and is not invented here. What *is* pinned is the port-side
    arithmetic from the recorded mm/cm2 numbers, and the size of the convention gap.
    """
    sections = (br.PortSection(CAD_FIXTURE_PORT_LENGTH_MM, CAD_FIXTURE_PORT_AREA_CM2),)
    air_l = br.port_physical_displacement_l(sections)
    walled_l = br.port_physical_displacement_l(sections,
                                               tube_wall_mm=CAD_FIXTURE_PORT_WALL_MM)
    assert air_l == pytest.approx(0.6220354536, rel=1e-12)          # A * L, independently
    assert walled_l == pytest.approx(0.752662886955185, rel=1e-12)  # pi (r+t)^2 L
    assert walled_l - air_l == pytest.approx(0.13062743335518512, rel=1e-12)  # tube material
    # The module's air-envelope gross-to-net delta for the fixture's driver geometry:
    driver_l = 0.25 * (math.pi * 0.1 ** 2) * 40.0                  # 0.25 Sd depth, m2*mm = L
    assert driver_l + air_l == pytest.approx(0.9361947189589792, rel=1e-12)
    # Neither port number equals the [measured] 0.425128 L: the fixtures count different
    # things, which is exactly why the effective length may not size the displaced volume.
    assert CAD_FIXTURE_DISPLACEMENT_L < air_l < walled_l

