"""WP1 loading/source-port tests (plan section WP1 "Tests (minimum)", 1-15).

Every test is a real assertion; nothing is skipped or weakened.  The h065 stored-response
test is CPU-only and reads the already-solved ``response.npz``.
"""
from __future__ import annotations

import ast
import math
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.metrics.evidence import canonical_json
from hornlab_search.metrics.loading import (
    LoadingMeasurementSpec,
    SourcePortSpec,
    accepted_power_proxy,
    balloon_quadrature,
    build_loading_result,
    deficit_quantiles,
    duration_below,
    first_contiguous_interval,
    first_crossing,
    integrated_deficit,
    measurement_id,
    passivity_margin,
    plane_wave_mismatch,
    power_generalized,
    power_uniform_normal,
    spherical_wave_impedance,
    sustained_onset_bounded,
    validate_frequency_grid,
)
from hornlab_search.solve.cache import load_response
from hornlab_search.system.contracts import TIME_CONVENTION, SourceBasis
from hornlab_search.types import Response

REPO_ROOT = Path(__file__).resolve().parents[1]
H065_RESPONSE = (
    REPO_ROOT / "runs" / "20261125T131111Z-verify-1f727a" / "designs"
    / "aaccb6c1b730" / "response.npz"
)


def _resp(freqs, *, z=None, spl_balloon=None, balloon_dirs=None, p_balloon=None, meta=None):
    f = np.asarray(freqs, dtype=float)
    n = f.size
    return Response(
        freqs_hz=f,
        h_angles_deg=np.array([0.0]),
        v_angles_deg=np.array([0.0]),
        spl_h_db=np.zeros((n, 1)),
        spl_v_db=np.zeros((n, 1)),
        balloon_dirs=None if balloon_dirs is None else np.asarray(balloon_dirs, dtype=float),
        spl_balloon_db=None if spl_balloon is None else np.asarray(spl_balloon, dtype=float),
        z_throat=None if z is None else np.asarray(z, dtype=complex),
        p_balloon=None if p_balloon is None else np.asarray(p_balloon, dtype=complex),
        meta={} if meta is None else dict(meta),
    )


def _sphere_dirs(n_theta: int, n_phi: int) -> np.ndarray:
    theta = np.linspace(0.0, math.pi, n_theta)
    phi = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
    theta_grid, phi_grid = np.meshgrid(theta, phi, indexing="ij")
    return np.stack(
        [
            np.sin(theta_grid) * np.cos(phi_grid),
            np.sin(theta_grid) * np.sin(phi_grid),
            np.cos(theta_grid),
        ],
        axis=-1,
    ).reshape(-1, 3)


def _spec_for(resp, **overrides):
    return SourcePortSpec.from_response(resp, **overrides)


# --------------------------------------------------------------------------- 1-3 physics


def test_straight_duct_is_matched():
    z = np.array([1.0 + 0.0j, 1.0 + 0.0j])
    assert np.allclose(np.real(z), 1.0)
    assert np.allclose(np.imag(z), 0.0)
    assert plane_wave_mismatch(z)[0] == pytest.approx(0.0)
    assert accepted_power_proxy(z)[0] == pytest.approx(1.0)


def test_spherical_outgoing_at_half_kr():
    z = spherical_wave_impedance(0.5)  # synthetic engineering reference, not a measured horn
    assert complex(z).real == pytest.approx(0.2)
    assert complex(z).imag == pytest.approx(0.4)
    mismatch = float(plane_wave_mismatch(z))
    assert mismatch == pytest.approx(math.sqrt(0.5))
    assert float(accepted_power_proxy(z)) == pytest.approx(0.5)


def test_rigid_reactive_termination_accepts_no_power():
    z = np.array([1.0j])
    assert float(np.real(z[0])) == pytest.approx(0.0)
    assert float(plane_wave_mismatch(z)[0]) == pytest.approx(1.0)
    assert float(accepted_power_proxy(z)[0]) == pytest.approx(0.0)


# --------------------------------------------------------------------------- 4-7 power/basis


def test_negative_re_z_is_flagged_not_clipped():
    freqs = np.array([100.0, 200.0])
    resp = _resp(freqs, z=[-0.5 + 0.0j, 0.8 + 0.0j])
    spec = _spec_for(resp, driven_area_m2=0.01)
    result = build_loading_result(resp, spec, LoadingMeasurementSpec())
    assert result.r[0] == pytest.approx(-0.5)
    assert result.quality["negative_re_z_count"] == 1
    assert result.quality["negative_re_z_present"] is True
    assert "negative_re_z_present_not_clipped" in result.warnings
    # mismatch = |-1.5/0.5| = 3, accepted = 1 - 9 = -8: visible, not clipped to [0, 1].
    assert result.reflection_mismatch is not None
    assert result.accepted_power_proxy is not None
    assert result.reflection_mismatch[0] == pytest.approx(3.0)
    assert result.accepted_power_proxy[0] == pytest.approx(-8.0)
    assert result.quality["accepted_proxy_inconsistent"] is True


def test_peak_and_rms_power_factor_two():
    area = 0.02
    z = np.array([1.0 + 0.0j])
    peak = power_uniform_normal(area, z, 1.0 + 0.0j, "peak")
    rms = power_uniform_normal(area, z, 1.0 + 0.0j, "rms")
    assert float(rms[0]) == pytest.approx(2.0 * float(peak[0]))

    q = np.array([1.0 + 0.0j])
    e = np.array([2.0 + 1.0j])
    assert float(power_generalized(q, e, "peak")) == pytest.approx(1.0)
    assert float(power_generalized(q, e, "rms")) == pytest.approx(2.0)


def test_area_scaling_fixed_velocity_and_fixed_volume_velocity():
    z = np.array([1.0 + 0.0j])
    p_small = float(power_uniform_normal(0.01, z, 1.0, "peak")[0])
    p_big = float(power_uniform_normal(0.02, z, 1.0, "peak")[0])
    assert p_big == pytest.approx(2.0 * p_small)

    volume_velocity = 1.0
    p_q_small = float(power_uniform_normal(0.01, z, volume_velocity / 0.01, "peak")[0])
    p_q_big = float(power_uniform_normal(0.02, z, volume_velocity / 0.02, "peak")[0])
    assert p_q_big == pytest.approx(0.5 * p_q_small)


def test_missing_area_is_unresolved_not_nominal():
    resp = _resp([100.0, 200.0], z=[1.0 + 0.0j, 1.0 + 0.0j])
    spec = _spec_for(resp)
    assert spec.driven_area_m2 is None
    assert "driven_area_m2" in spec.missing

    out = power_uniform_normal(None, np.array([1.0 + 0.0j]), 1.0, "peak")
    assert np.isnan(out).all()

    result = build_loading_result(resp, spec, LoadingMeasurementSpec())
    assert result.power["power_w"] is None
    assert result.power["reason"] is not None
    assert "driven_area_m2" in result.missing


# --------------------------------------------------------------------------- 8-10 grids / onsets


def test_frequency_grid_rejects_bad_grids():
    cases = {
        "unsorted": [200.0, 100.0],
        "duplicate": [100.0, 100.0],
        "nonpositive": [0.0, 100.0],
        "nan": [100.0, float("nan")],
        "infinite": [100.0, float("inf")],
        "single": [100.0],
    }
    for label, grid in cases.items():
        with pytest.raises(ValueError):
            validate_frequency_grid(grid)
    with pytest.raises(ValueError):
        validate_frequency_grid(np.array([[100.0, 200.0]]))


def test_crossing_semantics_and_nan_never_bridged():
    f = np.array([100.0, 200.0, 400.0, 800.0])

    initial = first_crossing(f, np.array([0.6, 0.7, 0.8, 0.9]), 0.5)
    assert initial.support == "censored_low"
    assert initial.hz == pytest.approx(100.0)
    assert initial.bracket_hz is None

    never = first_crossing(f, np.array([0.1, 0.2, 0.3, 0.4]), 0.5)
    assert never.support == "unresolved_above"
    assert never.hz is None
    assert never.bracket_hz is None

    nan_gap = first_crossing(f, np.array([0.1, np.nan, 0.9, 0.9]), 0.5)
    assert nan_gap.support == "unresolved_above"
    assert nan_gap.hz is None
    assert nan_gap.bracket_hz is None

    missing = first_crossing(f, np.array([np.nan, np.nan, np.nan, np.nan]), 0.5)
    assert missing.support == "missing"
    assert missing.hz is None

    bracket = first_crossing(np.array([100.0, 200.0]), np.array([0.0, 1.0]), 0.5)
    assert bracket.support == "interpolated"
    assert bracket.hz == pytest.approx(math.sqrt(100.0 * 200.0))
    assert bracket.bracket_hz == (100.0, 200.0)

    no_extrapolation = first_crossing(np.array([100.0, 200.0]), np.array([0.1, 0.2]), 0.5)
    assert no_extrapolation.support == "unresolved_above"
    assert no_extrapolation.hz is None


def test_sustained_onset_bounded_semantics():
    f = np.array([100.0, 200.0, 400.0, 800.0])

    end_only = sustained_onset_bounded(
        f, np.array([False, False, False, True]), 800.0, 0.0, 1.0
    )
    assert end_only.status == "not_reached"
    assert end_only.onset_hz is None

    short_f = np.array([100.0, 200.0 * 2 ** -0.5, 200.0, 400.0 * 2 ** -0.5, 400.0])
    short = sustained_onset_bounded(
        short_f, np.array([False, False, False, True, True]), 400.0, 0.6, 1.0
    )
    assert short.status == "not_reached"
    assert short.largest_gap_octaves == pytest.approx(0.5)

    gap_f = np.array([100.0, 200.0, 400.0, 800.0, 3200.0])
    gap = sustained_onset_bounded(
        gap_f, np.full(gap_f.size, True), 3200.0, 0.5, 1.0
    )
    assert gap.status == "unresolved_gap"
    assert gap.largest_gap_octaves == pytest.approx(2.0)
    assert gap.onset_hz is None

    censored = sustained_onset_bounded(
        f, np.full(f.size, True), 800.0, 0.5, 1.0
    )
    assert censored.status == "censored_low"
    assert censored.onset_hz == pytest.approx(100.0)
    assert censored.bracket_hz is None

    valid = sustained_onset_bounded(
        f, np.array([False, False, True, True]), 800.0, 0.5, 1.0
    )
    assert valid.status == "valid"
    assert valid.onset_hz == pytest.approx(400.0)
    assert valid.bracket_hz == (200.0, 400.0)

    does_not_reach_hi = sustained_onset_bounded(
        f, np.array([True, True, True, False]), 800.0, 0.5, 1.0
    )
    assert does_not_reach_hi.status == "not_reached"

    interval = first_contiguous_interval(
        np.array([100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0]),
        np.array([False, False, True, True, False, True]),
        min_dwell_octaves=0.1,
    )
    assert interval["status"] == "valid"
    assert interval["onset_hz"] == pytest.approx(400.0)
    assert interval["end_hz"] == pytest.approx(800.0)
    assert interval["bracket_hz"] == (200.0, 400.0)


# --------------------------------------------------------------------------- 11 deficits


def test_integrated_deficit_and_quantiles_analytic():
    f = np.array([100.0, 200.0, 400.0, 800.0])
    r = np.full(4, 0.2)
    out = integrated_deficit(f, r, 100.0, 800.0, 0.5)
    assert out["integrated_deficit"] == pytest.approx(0.3 * math.log(8.0))
    assert out["mean_deficit"] == pytest.approx(0.3)
    assert out["worst_deficit"] == pytest.approx(0.3)
    assert out["coverage_fraction"] == pytest.approx(1.0)
    assert out["n_samples"] == 4
    assert out["reason"] is None

    gapped_r = np.array([0.2, 0.2, np.nan, 0.2])
    gapped = integrated_deficit(f, gapped_r, 100.0, 800.0, 0.5)
    assert gapped["integrated_deficit"] == pytest.approx(0.3 * math.log(2.0))
    assert gapped["mean_deficit"] == pytest.approx(0.3)
    assert gapped["coverage_fraction"] == pytest.approx(math.log(2.0) / math.log(8.0))
    assert gapped["n_samples"] == 3

    quantiles = deficit_quantiles(f, r, 100.0, 800.0, 0.5)
    assert quantiles["q0.5"] == pytest.approx(0.3)
    assert quantiles["q0.9"] == pytest.approx(0.3)
    assert quantiles["q0.95"] == pytest.approx(0.3)

    duration = duration_below(f, r, 0.5, 100.0, 800.0)
    assert duration["duration_octaves"] == pytest.approx(3.0)
    assert duration["fraction_of_requested"] == pytest.approx(1.0)


# --------------------------------------------------------------------------- 12 balloon


def test_balloon_quadrature_validates_and_reports_unusable():
    n_theta, n_phi = 5, 4
    dirs = _sphere_dirs(n_theta, n_phi)
    meta = {
        "balloon_grid": [n_theta, n_phi],
        "balloon_layout": "theta-major; theta 0..180; phi 0..360; weight sin(theta)",
    }
    isotropic = _resp(
        [1000.0], spl_balloon=np.zeros((1, n_theta * n_phi)), balloon_dirs=dirs, meta=meta
    )
    out = balloon_quadrature(isotropic)
    assert out["status"] == "valid"
    assert out["sum_sr"] == pytest.approx(4.0 * math.pi, rel=1e-12)
    assert float(out["weights"].sum()) == pytest.approx(4.0 * math.pi)
    assert out["mean_power"][0] == pytest.approx(1.0)
    assert out["directivity_db"][0] == pytest.approx(0.0)

    n_theta, n_phi = 91, 4
    theta = np.linspace(0.0, math.pi, n_theta)
    hemisphere = np.where(theta <= 0.5 * math.pi + 1e-12, 0.0, -np.inf)
    field = np.repeat(hemisphere, n_phi)[None, :]
    directional = _resp(
        [1000.0],
        spl_balloon=field,
        balloon_dirs=_sphere_dirs(n_theta, n_phi),
        meta={
            "balloon_grid": [n_theta, n_phi],
            "balloon_layout": "theta-major; weight sin(theta)",
        },
    )
    directional_out = balloon_quadrature(directional)
    assert directional_out["status"] == "valid"
    assert directional_out["mean_power"][0] == pytest.approx(0.5, abs=0.01)
    assert directional_out["directivity_db"][0] == pytest.approx(3.0103, abs=0.1)

    near_zero = _resp(
        [1000.0], spl_balloon=np.full((1, n_theta * n_phi), -np.inf),
        balloon_dirs=_sphere_dirs(n_theta, n_phi),
        meta={"balloon_grid": [n_theta, n_phi]},
    )
    near_zero_out = balloon_quadrature(near_zero)
    assert near_zero_out["status"] == "invalid"
    assert np.isnan(near_zero_out["directivity_db"]).all()
    assert near_zero_out["mean_power"][0] == pytest.approx(0.0)

    missing = balloon_quadrature(_resp([1000.0]))
    assert missing["status"] == "missing"
    assert missing["weights"] is None

    arbitrary = _resp(
        [1000.0],
        spl_balloon=np.zeros((1, 4)),
        balloon_dirs=np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0],
                               [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]]),
        meta={},
    )
    arbitrary_out = balloon_quadrature(arbitrary)
    assert arbitrary_out["status"] == "unsupported"
    assert arbitrary_out["weights"] is None


# --------------------------------------------------------------------------- 13-15 contract


def test_passivity_margin_psd_and_negative_eigenvalue():
    psd = np.array([[2.0 + 0.0j, 0.0 + 0.0j], [0.0 + 0.0j, 3.0 + 0.0j]])
    good = passivity_margin(psd)
    assert good["valid"] is True
    assert good["all_valid"] is True
    assert good["min_eigenvalue"] == pytest.approx(2.0)

    indefinite = np.array([[1.0 + 0.0j, 2.0 + 0.0j], [2.0 + 0.0j, 1.0 + 0.0j]])
    bad = passivity_margin(indefinite)
    assert bad["valid"] is False
    assert bad["min_eigenvalue"] == pytest.approx(-1.0)  # not clipped to zero


def test_deterministic_ids_and_null_reason_json():
    f = np.array([100.0, 200.0, 400.0])
    meta = {"physical_tag_areas_m2": {"2": 0.01}, "quadrants": "1"}
    resp = _resp(f, z=[1.0 + 0.0j, 1.0 + 0.0j, 1.0 + 0.0j], meta=meta)

    first = _spec_for(resp)
    second = _spec_for(resp)
    assert first.source_port_id == second.source_port_id

    spec = LoadingMeasurementSpec()
    mask = np.array([True, True, True])
    assert measurement_id(first.source_port_id, spec, mask) == measurement_id(
        first.source_port_id, spec, mask
    )
    assert measurement_id(first.source_port_id, LoadingMeasurementSpec(r_min=0.7), mask) != (
        measurement_id(first.source_port_id, spec, mask)
    )

    missing_resp = _resp(f, z=None)
    missing_spec = _spec_for(missing_resp)
    result = build_loading_result(missing_resp, missing_spec, LoadingMeasurementSpec())
    assert result.min_r["min_re_z"] is None
    assert result.min_r["reason"]
    assert "z_throat" in result.missing
    assert result.power["power_w"] is None
    assert result.power["reason"]
    text = canonical_json(result.to_dict())
    assert "NaN" not in text
    assert "Infinity" not in text
    assert "null" in text


def test_source_basis_adapter_round_trip():
    meta = {
        "physical_tag_areas_m2": {"2": 0.01},
        "quadrants": "12",
        "distance_m": 2.5,
        "source_geometry_hash": "abc123",
    }
    resp = _resp([100.0, 200.0], z=[1.0 + 0.0j, 1.0 + 0.0j], meta=meta)
    spec = _spec_for(resp)
    basis = spec.to_system_basis()
    assert isinstance(basis, SourceBasis)
    assert basis.per_input == "normal_velocity_mps"
    assert basis.time_convention == TIME_CONVENTION
    assert basis.distance_m == pytest.approx(2.5)
    assert basis.angular_frame == "hornfab_cuts_hv"
    assert basis.source_geometry_hash == "abc123"

    custom = SourceBasis(
        per_input="normal_velocity_mps",
        distance_m=1.0,
        origin_xyz_m=(0.0, 0.0, 0.0),
        angular_frame="hornfab_cuts_hv",
        source_geometry_hash="deadbeef",
    )
    overridden = SourcePortSpec.from_response(resp, canonical_basis=custom)
    assert overridden.to_system_basis() == custom
    assert custom.compatible_for_sum_with(custom)[0] is True


# --------------------------------------------------------------------------- acceptance


def test_h065_stored_response_builds_without_error():
    assert H065_RESPONSE.is_file(), f"missing h065 stored response: {H065_RESPONSE}"
    resp = load_response(H065_RESPONSE)
    assert resp.freqs_hz.size == 29
    spec = _spec_for(resp)
    result = build_loading_result(
        resp, spec, LoadingMeasurementSpec(evaluation_band_hz=(900.0, 5600.0))
    )
    assert result.z.shape == resp.freqs_hz.shape
    assert result.source_port_id == spec.source_port_id
    assert result.quality["energy_closure_status"] in ("valid", "partial")
    assert result.quality["balloon_quadrature"] == "valid"
    # Plan section 2.3: v11 lfp20 = 540.2390163088302 Hz, lfp50 = 722.8431599900839 Hz.
    assert result.crossings[0.2].hz == pytest.approx(540.2390163088302)
    assert result.crossings[0.5].hz == pytest.approx(722.8431599900839)
    # Plan section 2.3: v11 window [900, 5600] min Re z.
    assert result.min_r["min_re_z"] == pytest.approx(0.9948894300149006)
    assert result.min_r["coverage_fraction"] == pytest.approx(1.0)
    assert result.integrated_deficit == pytest.approx(0.0)
    assert canonical_json(result.to_dict())


def test_loading_module_has_no_solver_objective_or_mesher_imports():
    source = Path(
        __import__("hornlab_search.metrics.loading", fromlist=["__file__"]).__file__
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module:
                modules.append(node.module)
        elif isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
    forbidden = [
        module for module in modules
        if "solve" in module or "objective" in module or "mesh" in module
    ]
    assert forbidden == [], f"forbidden imports in loading.py: {forbidden}"
