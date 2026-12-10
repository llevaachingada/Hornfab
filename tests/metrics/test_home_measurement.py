"""Golden vectors and status tests for ``metrics.home_measurement`` (W1).

The vectors are written before the implementation decisions they pin:
SCORING_REVIEW section A (trapezoid weights, own-angle mean/RMS, no clamp) and the
2026-12-09 architecture plan section 2.2 (support, connected first crossings, typed
statuses).  No production data, database, GPU or archive is touched.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from hornlab_search.metrics.home_measurement import (
    DB_FLOOR,
    HOME_POLICY_V1,
    HomePolicy,
    PlanePolicy,
    STATUSES,
    STATUS_CENSORED,
    STATUS_FAILED,
    STATUS_MISSING,
    STATUS_UNSUPPORTED,
    STATUS_VALID,
    measure_home,
    measure_plane,
    measurement_order_key,
    measurement_profile_id,
    measurement_profile_payload,
)

HALF_PRESSURE_DB = 20.0 * np.log10(0.5)

# 0.25 deg is fine enough that every golden half-angle is either a sample or one linear
# interpolation away from one.
ANGLES = np.arange(-90.0, 90.0 + 0.25, 0.25)

# Three equally log-spaced in-band nodes with 0.5 octave gaps, bracketed by two real
# neighbours so the 0.5 octave screening cap is met and the weights are exactly 1/4, 1/2,
# 1/4.  The requested band is 1600-3200 Hz, not the Home 1600-8000 Hz band: this is the
# mathematical golden vector, not the production profile.
GOLD_FREQS = np.array([1200.0, 1600.0, 1600.0 * math.sqrt(2.0), 3200.0, 4000.0])
GOLD_POLICY = PlanePolicy(1600.0, 3200.0, 45.0, 55.0)


def cut(width_deg: float, angles: np.ndarray = ANGLES) -> np.ndarray:
    """Linear-in-angle dB cut whose half-pressure crossings are at +/- width/2."""
    return HALF_PRESSURE_DB * np.abs(angles) / (0.5 * float(width_deg))


def spl(widths, angles: np.ndarray = ANGLES, base_db: float = 94.0) -> np.ndarray:
    return np.vstack([base_db + cut(float(width), angles) for width in widths])


def assert_quantity(quantity, value, status: str = STATUS_VALID) -> None:
    assert quantity.status == status
    if value is None:
        assert quantity.value is None
    else:
        assert quantity.value == pytest.approx(value, abs=1e-9)


# ------------------------------------------------------------------ golden statistics

def test_three_equal_log_nodes_have_quarter_half_quarter_weights_and_own_angle_stats():
    widths = [50.0, 45.0, 55.0, 45.0, 50.0]
    measured = measure_plane(GOLD_FREQS, ANGLES, spl(widths), GOLD_POLICY, plane="v")

    assert measured.status == STATUS_VALID
    assert measured.bin_freqs_hz == pytest.approx(tuple(GOLD_FREQS[1:4]), abs=1e-12)
    assert measured.bin_weights == pytest.approx((0.25, 0.5, 0.25), abs=1e-12)
    # [45, 55, 45] about its own mean: 50 +/- 5, never clamped to the window.
    assert_quantity(measured.mean, 50.0)
    assert_quantity(measured.rms, 5.0)
    assert_quantity(measured.miss, 0.0)
    assert_quantity(measured.largest_abs_residual, 5.0)
    # The two end residuals tie at 5 deg; the first (lowest-frequency) bin is recorded.
    assert measured.largest_abs_residual_hz == pytest.approx(1600.0)


def test_constant_angles_tie_in_the_order_key():
    keys = []
    for angle in (45.0, 46.0, 50.0, 55.0):
        home = measure_home(
            h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES, h_spl_db=spl([angle] * len(GOLD_FREQS)),
            v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES, v_spl_db=spl([angle] * len(GOLD_FREQS)),
            policy=HomePolicy(h=GOLD_POLICY, v=GOLD_POLICY),
        )
        assert home.status == STATUS_VALID
        assert_quantity(home.h.mean, angle)
        assert_quantity(home.h.rms, 0.0)
        keys.append(measurement_order_key(home).sort_key())
    assert len(set(keys)) == 1


def test_constant_56_is_valid_but_carries_a_one_degree_miss():
    measured = measure_plane(GOLD_FREQS, ANGLES, spl([56.0] * len(GOLD_FREQS)), GOLD_POLICY, plane="v")
    assert measured.status == STATUS_VALID
    assert_quantity(measured.mean, 56.0)
    assert_quantity(measured.rms, 0.0)
    assert_quantity(measured.miss, 1.0)


def test_h_75_85_75_and_v_45_55_45_have_equal_wobble_and_keys():
    exact_grid = np.array([900.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                           3150.0, 4000.0, 5000.0, 6300.0, 8000.0])
    home = measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES,
        h_spl_db=spl([80.0, 75.0, 85.0, 75.0, 80.0]),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES,
        v_spl_db=spl([50.0, 45.0, 55.0, 45.0, 50.0]),
        policy=HomePolicy(h=GOLD_POLICY, v=GOLD_POLICY),
    )
    assert home.status == STATUS_VALID
    assert_quantity(home.h.mean, 80.0)
    assert_quantity(home.v.mean, 50.0)
    assert_quantity(home.h.rms, 5.0)
    assert_quantity(home.v.rms, 5.0)
    key = measurement_order_key(home)
    assert key.status == STATUS_VALID
    assert key.worst_plane_rms_deg == pytest.approx(5.0)
    assert key.symmetric_rms_deg == pytest.approx(5.0)
    # The exact-grid variable is unused beyond documenting the default band grid; keep a
    # concrete check that the default Home grid supports both bands.
    for policy in (HOME_POLICY_V1.h, HOME_POLICY_V1.v):
        probe = measure_plane(exact_grid, ANGLES, spl([80.0] * exact_grid.size), policy)
        assert probe.status == STATUS_VALID


def test_swapping_plane_residuals_preserves_worst_and_symmetric_keys():
    policy = HomePolicy(h=GOLD_POLICY, v=GOLD_POLICY)
    a = 3.0
    one = measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES,
        h_spl_db=spl([75.0, 75.0 + a, 75.0 - a, 75.0 + a, 75.0]),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES,
        v_spl_db=spl([45.0, 45.0 + a, 45.0 - a, 45.0 + a, 45.0]),
        policy=policy,
    )
    two = measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES,
        h_spl_db=spl([75.0, 75.0 + a, 75.0 - a, 75.0 + a, 75.0]),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES,
        v_spl_db=spl([45.0, 45.0 - a, 45.0 + a, 45.0 - a, 45.0]),
        policy=policy,
    )
    assert measurement_order_key(one).sort_key() == measurement_order_key(two).sort_key()


def test_worst_plane_orders_before_symmetric_rms():
    policy = HomePolicy(h=GOLD_POLICY, v=GOLD_POLICY)
    # In-band residual pattern [a, -a, a] on the three equal-weight nodes gives RMS a.
    def widths(mean, a):
        return [mean, mean + a, mean - a, mean + a, mean]

    narrow_h = measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES,
        h_spl_db=spl(widths(50.0, 2.6)),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES,
        v_spl_db=spl(widths(50.0, 0.5)),
        policy=policy,
    )
    balanced = measure_home(
        h_freqs_hz=GOLD_FREQS, h_angles_deg=ANGLES,
        h_spl_db=spl(widths(50.0, 2.5)),
        v_freqs_hz=GOLD_FREQS, v_angles_deg=ANGLES,
        v_spl_db=spl(widths(45.0, 2.4)),
        policy=policy,
    )
    assert_quantity(narrow_h.h.rms, 2.6)
    assert_quantity(narrow_h.v.rms, 0.5)
    assert_quantity(balanced.h.rms, 2.5)
    assert_quantity(balanced.v.rms, 2.4)
    k1 = measurement_order_key(narrow_h).sort_key()
    k2 = measurement_order_key(balanced).sort_key()
    assert k2[0] == pytest.approx(2.5)
    assert k2[0] < k1[0] == pytest.approx(2.6)
    # The symmetric RMS actually disagrees; worst plane still wins.
    assert k2[1] > k1[1]


def test_nonuniform_log_grid_uses_trapezoid_weights():
    # A math-only policy (3-octave cap) so the unequal 1/2-octave spacing is supported.
    policy = PlanePolicy(1000.0, 8000.0, 45.0, 55.0, max_gap_oct=3.0)
    freqs = np.array([1000.0, 2000.0, 8000.0])
    measured = measure_plane(freqs, ANGLES, spl([40.0, 50.0, 70.0]), policy)
    assert measured.status == STATUS_VALID
    assert measured.bin_weights == pytest.approx((1.0 / 6.0, 0.5, 1.0 / 3.0), abs=1e-12)
    assert_quantity(measured.mean, 55.0)
    assert_quantity(measured.rms, math.sqrt(125.0))


def test_extra_samples_in_a_flat_segment_preserve_the_integral():
    policy = PlanePolicy(1000.0, 4000.0, 45.0, 55.0, max_gap_oct=3.0)
    base = measure_plane(np.array([1000.0, 2000.0, 4000.0]), ANGLES,
                         spl([50.0, 50.0, 50.0]), policy)
    dense = measure_plane(np.array([1000.0, 1500.0, 2000.0, 3000.0, 4000.0]), ANGLES,
                          spl([50.0] * 5), policy)
    assert base.status == dense.status == STATUS_VALID
    assert_quantity(base.mean, 50.0)
    assert_quantity(dense.mean, 50.0)
    assert_quantity(base.rms, 0.0)
    assert_quantity(dense.rms, 0.0)
    assert sum(dense.bin_weights) == pytest.approx(1.0, abs=1e-12)


def test_sharp_interior_excursion_is_preserved():
    policy = PlanePolicy(1000.0, 4000.0, 45.0, 55.0, max_gap_oct=3.0)
    measured = measure_plane(np.array([1000.0, 2000.0, 4000.0]), ANGLES,
                             spl([50.0, 70.0, 50.0]), policy)
    assert_quantity(measured.mean, 60.0)
    assert_quantity(measured.rms, 10.0)
    assert_quantity(measured.largest_abs_residual, 10.0)
    assert measured.largest_abs_residual_hz == pytest.approx(1000.0)  # first of two ties


# ------------------------------------------------------------------ frequency support

HOME_H_GRID = np.array([900.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                        3150.0, 4000.0, 5000.0, 6300.0, 8000.0])


def test_exact_band_edges_are_not_interpolated():
    measured = measure_plane(HOME_H_GRID, ANGLES, spl([80.0] * HOME_H_GRID.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_VALID
    assert measured.support.interpolated_edges == (False, False)
    assert measured.support.edge_gap_oct == pytest.approx((0.0, 0.0))
    assert measured.support.n_in_band_bins == HOME_H_GRID.size
    assert measured.support.n_grid_bins == HOME_H_GRID.size


def test_missing_band_edges_interpolate_only_the_boundary():
    freqs = np.array([800.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                      3150.0, 4000.0, 5000.0, 6300.0, 7000.0, 9000.0])
    measured = measure_plane(freqs, ANGLES, spl([80.0] * freqs.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_VALID
    assert measured.support.interpolated_edges == (True, True)
    assert measured.support.bracket_lo_hz == pytest.approx(800.0)
    assert measured.support.bracket_hi_hz == pytest.approx(9000.0)
    assert measured.support.n_in_band_bins == 10
    assert measured.support.n_grid_bins == 12
    assert measured.bin_freqs_hz[0] == pytest.approx(900.0)
    assert measured.bin_freqs_hz[-1] == pytest.approx(8000.0)
    assert sum(measured.bin_weights) == pytest.approx(1.0, abs=1e-12)
    assert_quantity(measured.mean, 80.0)
    assert_quantity(measured.rms, 0.0)


def test_bad_outer_bracket_is_rejected_before_clipping():
    freqs = np.array([500.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                      3150.0, 4000.0, 5000.0, 6300.0, 7000.0, 8000.0])
    measured = measure_plane(freqs, ANGLES, spl([80.0] * freqs.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_UNSUPPORTED
    assert "gap" in measured.reason
    assert measured.mean.value is None


def test_internal_gap_is_rejected():
    freqs = np.array([900.0, 1000.0, 2000.0, 2500.0, 3150.0,
                      4000.0, 5000.0, 6300.0, 8000.0])
    measured = measure_plane(freqs, ANGLES, spl([80.0] * freqs.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_UNSUPPORTED
    assert "gap" in measured.reason


def test_fewer_than_three_real_in_band_bins_is_unsupported():
    freqs = np.array([800.0, 900.0, 1600.0, 9000.0])
    measured = measure_plane(freqs, ANGLES, spl([80.0] * freqs.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_UNSUPPORTED
    assert "minimum 3" in measured.reason


def test_missing_right_bracket_is_not_extrapolated():
    freqs = HOME_H_GRID[:-1]  # ends at 7000 Hz
    measured = measure_plane(freqs, ANGLES, spl([80.0] * freqs.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_UNSUPPORTED
    assert "upper band edge" in measured.reason


def test_censored_boundary_bracket_is_a_support_side_censor():
    # Lower edge 900 Hz is exact; upper edge 8000 Hz is interpolated from 7000 and 9000.
    # The 9000 Hz bracket itself has an open tail, so the boundary width cannot be inserted.
    freqs = np.array([900.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0,
                      3150.0, 4000.0, 5000.0, 6300.0, 7000.0, 9000.0])
    rows = [94.0 + cut(80.0) for _ in freqs[:-1]]
    rows.append(94.0 - 0.05 * np.abs(ANGLES))
    measured = measure_plane(freqs, ANGLES, np.vstack(rows), HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_CENSORED
    assert "upper boundary bracket" in measured.reason
    assert measured.bin_widths_deg[-1] is None
    assert measured.bin_lower_bounds_deg[-1] is None


# ------------------------------------------------------------------ angular and crossing admission

def test_missing_angular_side_is_unsupported():
    angles = np.arange(0.0, 90.0 + 0.25, 0.25)
    measured = measure_plane(HOME_H_GRID, angles, spl([80.0] * HOME_H_GRID.size, angles),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_UNSUPPORTED
    assert "both sides" in measured.reason


def test_absent_on_axis_sample_is_failed():
    angles = np.array([-10.0, -5.0, 5.0, 10.0])
    measured = measure_plane(HOME_H_GRID, angles, spl([80.0] * HOME_H_GRID.size, angles),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_FAILED
    assert "0-degree" in measured.reason


def test_nonfinite_on_axis_is_failed():
    levels = spl([80.0] * HOME_H_GRID.size)
    levels[0, int(np.argmin(np.abs(ANGLES)))] = np.nan
    measured = measure_plane(HOME_H_GRID, ANGLES, levels, HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_FAILED
    assert "on-axis" in measured.reason


def test_open_tail_is_censored_with_a_lower_bound():
    levels = np.vstack([94.0 - 0.05 * np.abs(ANGLES) for _ in HOME_H_GRID])
    measured = measure_plane(HOME_H_GRID, ANGLES, levels, HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_CENSORED
    assert measured.mean.value is None
    assert measured.rms.value is None
    assert measured.bin_widths_deg[0] is None
    assert measured.bin_lower_bounds_deg[0] == pytest.approx(180.0)


def test_one_open_side_keeps_the_measured_side_lower_bound():
    levels = 94.0 + np.where(ANGLES < 0.0, -0.05 * np.abs(ANGLES),
                             HALF_PRESSURE_DB * np.abs(ANGLES) / 25.0)
    measured = measure_plane(HOME_H_GRID, ANGLES,
                             np.vstack([levels] * HOME_H_GRID.size),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_CENSORED
    # upper crossing 25 deg, lower grid edge -90 deg: a lower bound is 115 deg.
    assert measured.bin_lower_bounds_deg[0] == pytest.approx(115.0, abs=1e-9)


def test_sentinel_fill_is_not_used_as_measured_evidence():
    levels = np.vstack([94.0 + cut(50.0) for _ in HOME_H_GRID])
    levels[:, ANGLES >= 25.0] = DB_FLOOR
    measured = measure_plane(HOME_H_GRID, ANGLES, levels, HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_CENSORED
    assert "sentinel" in measured.reason or "non-finite" in measured.reason


def test_connected_main_lobe_is_retained_with_disconnected_lobe_flags():
    def multi(angles):
        lobe = 12.0 * np.exp(-((np.abs(angles) - 60.0) / 4.0) ** 2)
        return 94.0 + cut(50.0, angles) + lobe

    levels = np.vstack([multi(ANGLES) for _ in HOME_H_GRID])
    measured = measure_plane(HOME_H_GRID, ANGLES, levels, HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_VALID
    assert measured.multilobe
    assert measured.bin_island_counts[0] == 2  # one symmetric island on each side
    assert measured.bin_widths_deg[0] == pytest.approx(50.0, abs=1e-9)
    assert measured.bin_outermost_widths_deg[0] > 70.0
    assert "pending review" in measured.reason


def test_same_side_second_crossing_is_counted_not_merged():
    def asymmetric(angles):
        lobe = np.where(angles > 0.0,
                        12.0 * np.exp(-((angles - 60.0) / 4.0) ** 2), 0.0)
        return 94.0 + cut(50.0, angles) + lobe

    levels = np.vstack([asymmetric(ANGLES) for _ in HOME_H_GRID])
    measured = measure_plane(HOME_H_GRID, ANGLES, levels, HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_VALID
    assert measured.multilobe
    assert measured.bin_island_counts[0] == 1
    assert measured.bin_widths_deg[0] == pytest.approx(50.0, abs=1e-9)
    assert measured.bin_outermost_widths_deg[0] > 70.0


def test_angular_resolution_is_not_substituted_for_frequency_support():
    # A supported frequency band with a coarse angular grid can still locate a crossing
    # only by linear interpolation; it never invents an angular sample.
    angles = np.arange(-90.0, 90.0 + 1.0, 1.0)
    measured = measure_plane(HOME_H_GRID, angles, spl([80.0] * HOME_H_GRID.size, angles),
                             HOME_POLICY_V1.h, plane="h")
    assert measured.status == STATUS_VALID
    assert_quantity(measured.mean, 80.0)


# ------------------------------------------------------------------ independent planes and identity

def test_below_knee_bins_are_masked_out_of_the_vertical_statistics():
    widths_low = [70.0, 80.0, 90.0]
    widths_in = [50.0] * 8
    other_low = [120.0, 30.0, 100.0]
    first = measure_plane(HOME_H_GRID, ANGLES, spl(widths_low + widths_in),
                          HOME_POLICY_V1.v, plane="v")
    second = measure_plane(HOME_H_GRID, ANGLES, spl(other_low + widths_in),
                           HOME_POLICY_V1.v, plane="v")
    assert first.status == STATUS_VALID
    assert_quantity(first.mean, 50.0)
    assert_quantity(first.rms, 0.0)
    assert first.bin_freqs_hz[0] == pytest.approx(1600.0)
    # Changing only below-knee values must not change the record at all.
    assert first == second


def test_h_and_v_bands_are_independently_supported():
    h_freqs = HOME_H_GRID
    v_freqs = HOME_H_GRID[:7]  # ends at 6300 Hz, no bracket for the 8000 Hz edge
    home = measure_home(
        h_freqs_hz=h_freqs, h_angles_deg=ANGLES, h_spl_db=spl([80.0] * h_freqs.size),
        v_freqs_hz=v_freqs, v_angles_deg=ANGLES, v_spl_db=spl([50.0] * v_freqs.size),
        policy=HOME_POLICY_V1,
    )
    assert home.h.status == STATUS_VALID
    assert home.v.status == STATUS_UNSUPPORTED
    assert home.status == STATUS_UNSUPPORTED
    assert "v:" in home.reason


def test_profile_id_is_path_and_comment_neutral():
    base = HomePolicy(
        h=PlanePolicy(900.0, 8000.0, 75.0, 85.0, comment="first", source_path="C:/a/b"),
        v=PlanePolicy(1600.0, 8000.0, 45.0, 55.0, comment="first", source_path="C:/a/b"),
        comment="first", source_path="C:/a/b",
    )
    other = HomePolicy(
        h=PlanePolicy(900.0, 8000.0, 75.0, 85.0, comment="different", source_path="D:/x/y"),
        v=PlanePolicy(1600.0, 8000.0, 45.0, 55.0, comment="different", source_path="D:/x/y"),
        comment="different", source_path="D:/x/y",
    )
    assert measurement_profile_id(base) == measurement_profile_id(other)
    payload = measurement_profile_payload(base)
    assert "comment" not in payload and "source_path" not in payload
    changed = HomePolicy(
        h=PlanePolicy(900.0, 8100.0, 75.0, 85.0),
        v=PlanePolicy(1600.0, 8000.0, 45.0, 55.0),
    )
    assert measurement_profile_id(base) != measurement_profile_id(changed)

    # The same numeric data under comment-only differences also measures identically.
    plane_base = PlanePolicy(1600.0, 3200.0, 45.0, 55.0,
                             comment="first", source_path="C:/a/b")
    plane_other = PlanePolicy(1600.0, 3200.0, 45.0, 55.0,
                              comment="different", source_path="D:/x/y")
    one = measure_plane(GOLD_FREQS, ANGLES, spl([50.0] * len(GOLD_FREQS)),
                        plane_base, plane="h")
    two = measure_plane(GOLD_FREQS, ANGLES, spl([50.0] * len(GOLD_FREQS)),
                        plane_other, plane="h")
    assert one == two


def test_every_status_is_from_the_declared_taxonomy_and_no_fill_is_returned():
    bad = measure_plane(HOME_H_GRID, ANGLES, np.full((HOME_H_GRID.size, ANGLES.size), np.nan),
                        HOME_POLICY_V1.h, plane="h")
    assert bad.status in STATUSES
    assert bad.mean.value is None
    assert bad.rms.value is None
    missing = measure_plane([], [], [], HOME_POLICY_V1.h, plane="h")
    assert missing.status == STATUS_MISSING
    assert missing.mean.value is None
