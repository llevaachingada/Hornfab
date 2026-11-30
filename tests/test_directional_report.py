"""Synthetic witnesses for the RX report, without a solver or mesh."""

from dataclasses import replace

import numpy as np
import pytest

from hornlab_search.metrics.directional_report import compare_observation_radii, directional_report
from hornlab_search.metrics.evidence import canonical_json
from hornlab_search.solve.base import balloon_dirs_from_angles
from hornlab_search.types import Response


def _response(pattern, *, nt=73, nphi=64, freqs=(1000.0, 2000.0, 4000.0)):
    theta = np.linspace(0.0, 180.0, nt)
    phi = np.arange(nphi) * (360.0 / nphi)
    dirs = balloon_dirs_from_angles(np.repeat(theta, nphi), np.tile(phi, nt))
    angles = np.linspace(-90.0, 90.0, 73)

    def levels(t, p):
        return np.asarray([pattern(np.deg2rad(t), np.deg2rad(p), f) for f in freqs]) + 82.0

    spl = levels(theta[:, None], phi[None, :]).reshape(len(freqs), -1)
    return Response(
        np.array(freqs), angles, angles,
        levels(np.abs(angles), np.where(angles < 0.0, 180.0, 0.0)),
        levels(np.abs(angles), np.where(angles < 0.0, 270.0, 90.0)),
        dirs, spl, np.full(len(freqs), 0.9 + 0.3j),
        meta={"balloon_grid": [nt, nphi], "distance_m": 2.0},
    )


def _omni(theta, phi, _freq):
    return np.zeros_like(theta + phi)


def _smooth(theta, phi, _freq):
    return -20.0 * (1.0 - np.cos(theta)) + np.zeros_like(phi)


def test_omni_has_zero_di_no_detached_peaks_and_censored_coverage():
    report = directional_report(_response(_omni))
    balloon = report["balloon"]
    assert balloon["di"]["di_db"] == pytest.approx([0.0] * 3, abs=1e-12)
    assert balloon["lobes"]["6.0"]["island_count"] == [0, 0, 0]
    assert np.sum(balloon["quadrature_sr"]) == pytest.approx(4*np.pi)
    assert balloon["rows"][0]["coverage"]["6.0"]["45.0"]["status"] == "censored"
    assert balloon["rows"][0]["ellipse"]["fit"] is None
    assert balloon["spectra"]["stored"]["adjacent_levels_weighted_pearson"][0]["correlation"] is None
    assert report["loading"]["port_reference"]["z_imag"] == pytest.approx([0.3] * 3)
    canonical_json(report)


def test_axisymmetric_lobe_has_no_azimuth_harmonics_and_width_converges():
    coarse = directional_report(_response(_smooth, nt=17))["balloon"]
    fine = directional_report(_response(_smooth, nt=73))["balloon"]
    analytic_width = 2.0 * np.rad2deg(np.arccos(1.0 + np.log10(0.5)))
    row = fine["rows"][0]
    for metric in row["harmonics"]["30.0"]["coefficients_db"].values():
        assert metric["amplitude"] == pytest.approx(0.0, abs=1e-12)
    width_coarse = coarse["rows"][0]["coverage"]["6.0"]["0.0"]["width_deg"]
    width_fine = row["coverage"]["6.0"]["45.0"]["width_deg"]
    assert abs(width_fine - analytic_width) < abs(width_coarse - analytic_width)
    assert width_fine == pytest.approx(analytic_width, abs=0.04)
    assert row["ellipse"]["fit"]["major_azimuth_deg"] is None


def test_rotated_ellipse_fit_and_predeclared_target_residual():
    major, minor, rotation = 42.0, 26.0, 27.0
    a, b = np.tan(np.deg2rad([major, minor]))

    def pattern(theta, phi, _freq):
        ref = phi - np.deg2rad(rotation)
        r2 = np.tan(np.minimum(theta, np.deg2rad(84.0)))**2
        shaped = 20.0 * np.log10(0.5) * r2 * (np.cos(ref)**2 / a**2 + np.sin(ref)**2 / b**2)
        return np.where(theta <= np.pi/2, shaped, -100.0)

    row = directional_report(_response(pattern, nt=145), target_ellipse=(major, minor, rotation))["balloon"]["rows"][0]
    ellipse = row["ellipse"]
    assert ellipse["status"] == "valid"
    assert ellipse["fit"]["semi_axes_deg"] == pytest.approx([major, minor], abs=0.03)
    assert ellipse["fit"]["major_azimuth_deg"] == pytest.approx(rotation, abs=0.03)
    assert np.max(np.abs(ellipse["target"]["residual_deg"])) < 0.03
    assert row["harmonics"]["30.0"]["coefficients_db"]["2"]["amplitude"] > 1.0


def test_fourfold_lobe_reports_signed_coefficients_and_spectral_notch():
    def pattern(theta, phi, freq):
        strength = {1000.0: 1.0, 2000.0: 20.0, 4000.0: 1.0}[freq]
        return _smooth(theta, phi, freq) + np.sin(theta)**2 * (2*np.cos(4*phi) - strength*np.sin(4*phi))

    balloon = directional_report(_response(pattern, nphi=65))["balloon"]
    sampled = balloon["rows"][0]["coverage"]["6.0"]["22.5"]
    assert sampled["phi_interpolation_bracket_deg"] == pytest.approx([360/65, 360/65])
    row = balloon["rows"][1]
    coeff = row["harmonics"]["30.0"]["coefficients_db"]
    assert coeff["4"]["cos"] == pytest.approx(0.5)
    assert coeff["4"]["sin"] == pytest.approx(-5.0)
    assert coeff["2"]["amplitude"] == pytest.approx(0.0, abs=1e-12)
    notch = balloon["spectra"]["stored"]["meridian_front_sectors"]["22.5/30_to_90_deg"]["deepest_notch"]
    assert notch["frequency_hz"] == pytest.approx(2000)
    assert notch["width_octaves"] > 0.0


def test_asymmetric_detached_peak_preserves_crossings_and_flags_contour():
    def pattern(theta, phi, _freq):
        return (-45.0*(1-np.cos(theta)) + 8.0*np.sin(theta)*np.cos(phi)
                + 36.0 * np.exp(-((theta-np.deg2rad(78))/0.10)**2) * ((1+np.cos(phi))/2)**8)

    balloon = directional_report(_response(pattern))["balloon"]
    row = balloon["rows"][0]
    h = row["coverage"]["6.0"]["0.0"]
    assert 0 < h["left_deg"] < h["right_deg"] < 45.0
    assert balloon["lobes"]["6.0"]["island_count"][0] == 1
    assert balloon["lobes"]["6.0"]["outside_peak_phi_deg"][0] == 0.0
    assert row["ellipse"]["status"] == "non_star_shaped_in_samples"


def test_nulls_and_invalid_axes_do_not_turn_into_valid_relative_metrics():
    resp = _response(_smooth)
    nphi = resp.meta["balloon_grid"][1]
    resp.spl_balloon_db[0, :nphi] -= 100
    resp.spl_balloon_db[1, 0] += 1
    balloon = directional_report(resp, null_floor_db=-70.0)["balloon"]
    assert [row["status"] for row in balloon["rows"]] == [
        "axis_reference_null", "invalid_nonfinite_field_or_inconsistent_poles", "valid"]
    assert balloon["di"]["di_db"][:2] == [None, None]
    assert balloon["mean_sphere_db_as_stored"][0] is not None
    assert balloon["spectra"]["stored"]["status"] == "null_censored"


def test_rear_pole_duplicates_have_no_effect_on_sphere_mean_but_spread_is_visible():
    resp = _response(_smooth)
    reference = directional_report(resp)["balloon"]
    resp.spl_balloon_db[0, -1] += 0.2
    changed = directional_report(resp)["balloon"]
    assert changed["rear_pole_inconsistency"] == [True, False, False]
    assert changed["pole_spread_db"]["rear"][0] == pytest.approx(0.2)
    assert changed["di"]["di_db"] == pytest.approx(reference["di"]["di_db"], abs=1e-12)


def test_unavailable_or_misordered_balloon_reports_reason_without_fake_di():
    resp = _response(_smooth)
    for changed, status in ((replace(resp, spl_balloon_db=None), "missing"),
                            (replace(resp, balloon_dirs=resp.balloon_dirs[:, [1, 0, 2]]), "unsupported")):
        balloon = directional_report(changed)["balloon"]
        assert balloon["status"] == status
        assert balloon["reason"]
        assert "di" not in balloon


def test_pattern_onset_requires_declared_target_and_does_not_count_censored_width():
    smooth = _response(_smooth)
    assert directional_report(smooth)["pattern_control_onset"]["status"] == "unavailable"
    target = {"H": (91.3, 0.4), "45.0": (91.3, 0.4)}
    for case, expected in ((smooth, "censored_low"), (_response(_omni), "not_reached")):
        onsets = directional_report(case, coverage_targets_deg=target)["pattern_control_onset"]["meridians"]
        assert onsets["H"]["status"] == expected
        assert onsets["45.0"]["status"] == expected


def test_radius_check_recovers_outgoing_spherical_wave_scale_and_phase():
    resp = _response(_smooth)
    k = 2.0 * np.pi * resp.freqs_hz / 343.0
    amplitude = 20e-6 * 10**(resp.spl_balloon_db / 20.0)
    a = replace(resp, p_balloon=amplitude * np.exp(2j*k[:, None]) / 2.0)
    b = replace(resp, p_balloon=amplitude * np.exp(10j*k[:, None]) / 10.0,
                meta={**resp.meta, "distance_m": 10.0})
    result = compare_observation_radii(a, b, origin_m=(0, 0, 0), sound_speed_m_s=343.0)
    assert result["status"] == "valid"
    assert result["radii_m"] == [2.0, 10.0]
    for row in result["rows"]:
        assert row["max_abs_db"] < 1e-12
        assert row["max_abs_phase_deg"] < 1e-12
    with pytest.raises(ValueError, match="identical stored frequencies"):
        compare_observation_radii(a, replace(b, freqs_hz=b.freqs_hz + 1),
                                  origin_m=(0, 0, 0), sound_speed_m_s=343.0)
