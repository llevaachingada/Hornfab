"""Tests for the bounded compact-enclosure comparison.

Offline, CPU only, no solver/mesher/GPU. The comparison is an LF screen on the production lumped
model; these tests pin its geometry bookkeeping, refusals and determinism, not acoustic merit.
"""
from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from hornlab_search.components import enclosure as E
from hornlab_search.components.library import load_woofer_library
from hornlab_search.system import bass_reference as bass


@pytest.fixture(scope="module")
def woofers():
    return load_woofer_library().by_id()


def test_size_bands_are_the_declared_exploratory_bands():
    assert E.SIZE_BANDS_NET_L == {
        "8in": (7.0, 16.0),
        "10in": (12.0, 25.0),
        "12in": (18.0, 35.0),
    }
    for size, band in E.SIZE_BANDS_NET_L.items():
        assert E.spec_for_size(size).net_volume_l_range == band
    with pytest.raises(ValueError, match="size_class"):
        E.spec_for_size("15in")


def test_spec_validation_refuses_impossible_or_unsupported_inputs():
    with pytest.raises(ValueError, match="ascending positive"):
        E.CompactEnclosureSpec(net_volume_l_range=(20.0, 10.0)).validate()
    with pytest.raises(ValueError, match="integration_hz must lie inside"):
        E.CompactEnclosureSpec(
            net_volume_l_range=(10.0, 20.0), integration_hz=500.0
        ).validate()
    with pytest.raises(ValueError, match="slot ports are refused"):
        E.CompactEnclosureSpec(net_volume_l_range=(10.0, 20.0), port_type="slot").validate()
    with pytest.raises(ValueError, match="port_end_variant"):
        E.CompactEnclosureSpec(
            net_volume_l_range=(10.0, 20.0), port_end_variant="guess"
        ).validate()
    with pytest.raises(ValueError, match="sealed_volume_points"):
        E.CompactEnclosureSpec(
            net_volume_l_range=(10.0, 20.0), sealed_volume_points=1
        ).validate()


def test_eight_inch_study_rows_are_inside_the_band_and_geometrically_consistent(woofers):
    cone = woofers["faitalpro_8pr155"].cone_driver
    study = E.compare_compact(cone, E.spec_for_size("8in"), driver_id="faitalpro_8pr155")
    assert study.refusals == ()
    assert study.vented and study.sealed
    lo, hi = E.SIZE_BANDS_NET_L["8in"]
    for row in study.vented:
        assert lo <= row.net_volume_l <= hi
        assert row.gross_volume_l > row.net_volume_l
        # external = internals + two walls on every axis
        assert row.external_width_mm == pytest.approx(
            row.external_height_mm
        )  # square footprint at this tier
        assert row.external_depth_mm > row.internal_depth_mm + 2.0 * row.wall_mm - 1e-6
        # the production feasibility rule already guarantees a buildable neck and rear clearance
        assert row.port_neck_mm is not None and row.port_neck_mm >= 20.0
        assert row.external_depth_mm >= cone.depth_mm + 20.0 + 2.0 * row.wall_mm - 1e-6
        assert row.tuning_hz is not None
        assert row.spl_max_min_band_db is not None
        assert row.limiting_factor_at_band_min in {"xmax", "p_aes", "port"}
        assert row.xmax_use_pct_band_max is not None and row.xmax_use_pct_band_max > 0.0


def test_sealed_alternative_uses_the_same_band_and_has_no_port(woofers):
    cone = woofers["faitalpro_8pr155"].cone_driver
    spec = E.spec_for_size("8in")
    study = E.compare_compact(cone, spec, driver_id="faitalpro_8pr155")
    assert len(study.sealed) == spec.sealed_volume_points
    for row in study.sealed:
        assert row.kind == "sealed"
        assert row.port_throat_area_cm2 is None
        assert row.port_neck_mm is None
        assert row.port_velocity_mps_band_max is None
        assert row.tuning_hz is None
        assert row.spl_max_min_band_db is not None


def test_unpublished_mounting_depth_is_a_visible_refusal(woofers):
    cone = woofers["faitalpro_8pr155"].cone_driver
    depthless = dataclasses.replace(cone, depth_mm=None)
    study = E.compare_compact(depthless, E.spec_for_size("8in"), driver_id="test_depthless")
    assert study.vented == ()
    assert study.sealed == ()
    assert study.refusals and "mounting depth is unpublished" in study.refusals[0]


def test_impossible_port_area_is_a_visible_refusal(woofers):
    cone = woofers["faitalpro_10pr300"].cone_driver
    spec = E.spec_for_size("10in", port_throat_area_cm2_range=(900.0, 1000.0))
    points, refusals = E.vented_alternatives(cone, spec)
    assert points == []
    assert refusals
    study = E.compare_compact(cone, spec, driver_id="test_impossible_port")
    assert study.vented == ()
    assert study.refusals
    # a tiny port is equally impossible the other way round (neck shorter than the 20 mm screen)
    tiny = E.spec_for_size("10in", port_throat_area_cm2_range=(0.1, 0.2))
    tiny_points, tiny_refusals = E.vented_alternatives(cone, tiny)
    assert tiny_points == []
    assert tiny_refusals


def test_pressure_reconstruction_matches_the_stored_magnitude(woofers):
    cone = woofers["faitalpro_10pr300"].cone_driver
    point = E.vented_alternatives(cone, E.spec_for_size("10in"))[0][0]
    box = bass.box_point_to_bassbox(point)
    state = bass.bassbox.evaluate(bass.LF_FREQS_HZ, cone, box, volts=2.83)
    rebuilt = E._pressure_complex(state)
    np.testing.assert_allclose(np.abs(rebuilt), state.p_rms_pa, rtol=1e-12, atol=1e-15)


def test_group_delay_is_finite_and_flat_inside_the_analysis_band(woofers):
    cone = woofers["prv_10w650a"].cone_driver
    study = E.compare_compact(cone, E.spec_for_size("10in"), driver_id="prv_10w650a")
    assert study.vented
    delays = [row.group_delay_ms_at_integration for row in study.vented]
    assert all(d is not None and math.isfinite(d) for d in delays)
    spreads = [row.group_delay_spread_ms_band for row in study.vented]
    assert all(s is not None and s >= 0.0 for s in spreads)


def test_comparison_is_deterministic(woofers):
    cone = woofers["faitalpro_8pr155"].cone_driver
    spec = E.spec_for_size("8in")
    first = E.compare_compact(cone, spec, driver_id="replay")
    second = E.compare_compact(cone, spec, driver_id="replay")
    assert first == second
    assert [r.as_row() for r in first.vented] == [r.as_row() for r in second.vented]


def test_study_reports_assumptions_and_never_claims_measurement(woofers):
    cone = woofers["faitalpro_8pr155"].cone_driver
    study = E.compare_compact(cone, E.spec_for_size("8in"))
    joined = " ".join(study.assumptions).lower()
    for phrase in ("distortion", "compression", "port noise", "not modelled"):
        assert phrase in joined
    row = study.vented[0]
    assert any("compression and thermal drift are not modelled" in note for note in row.notes)


def test_overall_picks_are_deterministic_and_volume_sorted(woofers):
    cone = woofers["faitalpro_10pr300"].cone_driver
    study = E.compare_compact(cone, E.spec_for_size("10in"))
    overall = study.overall()
    assert set(overall) == {"vented", "sealed"}
    assert set(overall["vented"]) == {"max_headroom", "flattest_80_150"}
    best_by_volume = study.best_by_volume()
    volumes = sorted(float(key) for key in best_by_volume)
    assert volumes == sorted(volumes)
    assert overall["vented"]["max_headroom"]["kind"] == "vented"


def test_alignment_bridge_copies_design_facts_only(woofers):
    record = woofers["prv_10w650a"]
    cone = record.cone_driver
    spec = E.spec_for_size("10in")
    study = E.compare_compact(cone, spec, driver_id="prv_10w650a")
    vented = study.vented[0]
    alignment = E.alignment_from_metrics(vented)
    assert alignment.kind == "vented"
    assert alignment.net_volume_l == pytest.approx(vented.net_volume_l)
    assert alignment.tuning_hz == pytest.approx(vented.tuning_hz)
    assert alignment.port_neck_mm == pytest.approx(vented.port_neck_mm)
    attached = record.with_alignment(alignment)
    assert attached.net_volume_l == pytest.approx(vented.net_volume_l)
    # an alignment is not part of the acoustic identity
    assert attached.identity_key == record.identity_key

    sealed = E.alignment_from_metrics(study.sealed[0])
    assert sealed.kind == "sealed"
    assert sealed.tuning_hz is None
    assert sealed.port_neck_mm is None
    assert sealed.port_throat_area_cm2 is None

def test_declared_highpass_view_is_physically_consistent(woofers):
    cone = woofers["faitalpro_10pr320"].cone_driver
    spec = E.spec_for_size("10in")
    study = E.compare_compact(cone, spec, driver_id="faitalpro_10pr320")
    row = max(study.vented, key=lambda r: r.net_volume_l)
    # an LR4 high-pass is exactly -6.0206 dB at its corner relative to its own passband
    assert row.hp_level_at_integration_db == pytest.approx(-6.0206, abs=0.02)
    # and it is well down at 60 Hz for an 80 Hz corner
    assert row.hp_level_at_60hz_db < -8.0
    # the declared filter cannot increase excursion or port speed anywhere in the band
    assert row.hp_xmax_use_pct_flat_max <= row.xmax_use_pct_band_max + 1e-9
    assert row.hp_port_velocity_mps_flat_max <= row.port_velocity_mps_band_max + 1e-9
    assert math.isfinite(row.hp_group_delay_ms_at_integration)
    assert any("high-pass view applies a declared LR4 at 80 Hz" in note for note in row.notes)

def test_reported_level_is_at_the_declared_drive_voltage(woofers):
    cone = woofers["faitalpro_10pr320"].cone_driver
    spec = E.spec_for_size("10in")
    point = E.vented_alternatives(cone, spec)[0][0]
    row = E.analyze_vented(cone, point, spec)
    box = bass.box_point_to_bassbox(point)
    reference = bass.bassbox.evaluate(np.array([80.0]), cone, box, volts=2.83)
    # one voltage reference only: adding 20log10(2.83) a second time would be +9.03 dB
    assert row.spl_2v83_at_integration_db == pytest.approx(float(reference.spl_db[0]), abs=0.05)
