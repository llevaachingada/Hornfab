"""Rev 6.2 S2 speaker-score tests (CPU only, no solver, no stored runs required).

Every test is hermetic: synthetic fields and one synthetic case directory in ``tmp_path``.
The analytic expectations are written down here rather than discovered from the run.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.constants import C_AIR
from hornlab_search.system import combine, contracts, dsp
from hornlab_search.system.speaker_score import (
    EQ_LIMIT_DB,
    SPEAKER_SCORE_ID,
    ObservationSet,
    SpeakerCurves,
    SpeakerScoreError,
    UnsupportedCurve,
    curves_from_total,
    delay_sweep,
    equalise_curves,
    find_cases,
    l_spk_from_curves,
    phase_delay_tau,
    score_case,
)
from conftest import requires_local_path

BALLOON_LAYOUT = (
    "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; "
    "NOT equal-area: weight by sin(theta)"
)
ANGLE_CONVENTION = "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical"


# --------------------------------------------------------------------------- helpers

def _basis(geometry: str = "synthetic-assembly") -> contracts.SourceBasis:
    return contracts.SourceBasis(
        per_input="normal_velocity_mps",
        distance_m=10.0,
        origin_xyz_m=(0.0, 0.0, 0.0),
        angular_frame="cartesian_dirs",
        source_geometry_hash=geometry,
    )


def _response(freqs, dirs, fields, names=("horn", "woofer"), geometry="synthetic-assembly"):
    basis = _basis(geometry)
    return contracts.SystemResponse(
        frequencies_hz=np.asarray(freqs, dtype=float),
        excitation_names=tuple(names),
        p_by_excitation={name: np.asarray(fields[name]) for name in names},
        excitation_bases={name: basis for name in names},
        p_total=None,
        magnitude_screen=None,
        observation_directions=np.asarray(dirs, dtype=float),
        observation_angles_deg=None,
        fidelity="INSTALLED_EXTERIOR_BEM",
        data_quality={"quality": "COMPLEX"},
    )


def _random_field(rng, nf: int, nobs: int, scale: float = 1.0e-3) -> np.ndarray:
    return scale * (rng.normal(size=(nf, nobs)) + 1j * rng.normal(size=(nf, nobs)))


def _cut_dirs(angles_deg):
    a = np.radians(np.asarray(angles_deg, dtype=float))
    h = np.column_stack([np.sin(a), np.zeros_like(a), np.cos(a)])
    v = np.column_stack([np.zeros_like(a), np.sin(a), np.cos(a)])
    return h, v


def _balloon_dirs(n_theta: int = 4, n_phi: int = 8):
    theta = np.linspace(0.0, np.pi, n_theta)
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)
    t, p = np.meshgrid(theta, phi, indexing="ij")
    return np.column_stack([
        np.sin(t.ravel()) * np.cos(p.ravel()),
        np.sin(t.ravel()) * np.sin(p.ravel()),
        np.cos(t.ravel()),
    ])


def _field(freqs, dirs, kind: str) -> np.ndarray:
    z = np.clip(np.asarray(dirs, dtype=float)[:, 2], -1.0, 1.0)
    if kind == "horn":
        pattern = (0.5 + 0.5 * z) ** 2
    elif kind == "woofer":
        pattern = 0.5 + 0.5 * z
    else:                                            # port channel: unused by the score
        pattern = 0.2 + 0.1 * z
    base = 1.0e-3 * (np.asarray(freqs, dtype=float)[:, None] / 1000.0) ** (-0.2)
    phase = np.exp(-1j * 2.0 * np.pi * np.asarray(freqs, dtype=float)[:, None] * 7.0e-5)
    return base * pattern[None, :] * phase


def _write_synthetic_case(tmp_path: Path) -> tuple[Path, Path]:
    """Write one installed case and one standalone response; return (case_dir, design_dir)."""
    angles = np.arange(-90.0, 90.0 + 0.1, 2.5)
    h_dirs, v_dirs = _cut_dirs(angles)
    b_dirs = _balloon_dirs()
    f_lo = np.geomspace(300.0, 4000.0, 25)
    f_hi = np.geomspace(4200.0, 8000.0, 6)

    pressure = np.zeros((f_lo.size, 3, 2, angles.size), dtype=np.complex128)
    balloon = np.zeros((f_lo.size, 3, b_dirs.shape[0]), dtype=np.complex128)
    for tag, kind in enumerate(("horn", "woofer", "port")):
        pressure[:, tag, 0, :] = _field(f_lo, h_dirs, kind)
        pressure[:, tag, 1, :] = _field(f_lo, v_dirs, kind)
        balloon[:, tag, :] = _field(f_lo, b_dirs, kind)
    impedance = np.zeros((f_lo.size, 3, 3), dtype=np.complex128)
    for tag in range(3):
        impedance[:, tag, tag] = 0.15 + 0.05j

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    np.savez_compressed(
        case_dir / "fields.npz",
        freqs_hz=f_lo, angles_deg=angles, channel_tags=np.array([2, 3, 4]),
        pressure=pressure.astype(np.complex64),
        balloon_dirs=b_dirs, balloon_pressure=balloon.astype(np.complex64),
        impedance=impedance,
    )
    case = {
        "schema": "test-speaker-score-v1", "horn": "SYNTH", "box": "12in",
        "design_hash": "deadbeefcafe", "status": "solved", "distance_m": 10.0,
        "frame_origin_m": [0.0, 0.0, 0.0], "elements_per_wavelength": 6.0,
        "mesh": {"sha256": "synthetic-mesh-sha", "bbox_m": [-0.2, -0.3, -0.3, 0.2, 0.5, 0.0]},
        "box_parameters": {"width_m": 0.42, "height_m": 0.62, "depth_m": 0.42},
        "solver_meta": {"angle_convention": ANGLE_CONVENTION,
                        "balloon_layout": BALLOON_LAYOUT},
    }
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")

    p_h = _field(f_hi, h_dirs, "horn")
    p_v = _field(f_hi, v_dirs, "horn")
    p_b = _field(f_hi, b_dirs, "horn")
    design_dir = tmp_path / "design"
    design_dir.mkdir()
    meta = {"balloon_layout": BALLOON_LAYOUT, "angle_convention": ANGLE_CONVENTION,
            "distance_m": 10.0, "source_motion": "normal", "balloon_grid": [4, 8]}
    np.savez_compressed(
        design_dir / "response.npz",
        freqs_hz=f_hi, h_angles_deg=angles, v_angles_deg=angles,
        p_h=p_h, p_v=p_v, p_balloon=p_b, balloon_dirs=b_dirs,
        spl_h_db=20.0 * np.log10(np.abs(p_h) / 20.0e-6),
        spl_v_db=20.0 * np.log10(np.abs(p_v) / 20.0e-6),
        z_throat=np.full(f_hi.size, 0.7 - 0.1j),
        meta=np.array(json.dumps(meta)),
    )
    (design_dir / "metrics.json").write_text(
        json.dumps({"scalars": {"bw_h_mean_deg": 80.0, "bw_v_mean_deg": 55.0}}),
        encoding="utf-8")
    (design_dir / "design.json").write_text(
        json.dumps({"generator": {"knobs": {"g_height_mm": 300.0, "g_width_mm": 400.0}}}),
        encoding="utf-8")
    return case_dir, design_dir


# --------------------------------------------------------------------------- tests

def test_colocated_identical_sources_sum_flat_lr4():
    """Identical fields + LR4 (same polarity) must reproduce the single field exactly."""
    freqs = np.array([100.0, 300.0, 500.5, 800.0, 900.0, 1000.0, 2000.0, 5000.0, 8000.0])
    rng = np.random.default_rng(20261211)
    dirs = np.column_stack([
        np.linspace(-1.0, 1.0, 9),
        np.linspace(0.8, -0.8, 9),
        np.linspace(0.2, 0.4, 9),
    ])
    dirs = dirs / np.linalg.norm(dirs, axis=1, keepdims=True)
    p = _random_field(rng, freqs.size, dirs.shape[0])
    response = _response(freqs, dirs, {"horn": p, "woofer": p.copy()})
    bank = dsp.filter_bank(
        contracts.DspPoint("LR4", 900.0, 0.0, 0.0, 0.0, 1.0, ()), freqs)
    out = combine.combine(response, bank, {"horn": 1.0, "woofer": 1.0})
    ratio = np.abs(out.p_total) / np.abs(p)
    assert np.max(np.abs(ratio - 1.0)) <= 1.0e-9


def test_spaced_monopole_null_angle():
    """Two equal in-phase monopoles spaced d null at asin(c / (2 f d)) within 1 deg."""
    f = 2000.0
    d = 0.12
    radius = 10.0
    angles = np.linspace(0.05, 89.95, 1799)
    a = np.radians(angles)
    dirs = np.column_stack([np.sin(a), np.zeros_like(a), np.cos(a)])
    k = 2.0 * np.pi * f / C_AIR

    def _monopole(position):
        r = np.linalg.norm(radius * dirs - np.asarray(position)[None, :], axis=1)
        return np.exp(-1j * k * r) / r

    p_left = _monopole((+0.5 * d, 0.0, 0.0))[None, :]
    p_right = _monopole((-0.5 * d, 0.0, 0.0))[None, :]
    response = _response(np.array([f]), dirs, {"horn": p_left, "woofer": p_right})
    point = contracts.DspPoint("LR4", f, 0.0, 0.0, 0.0, 1.0, ())
    out = combine.combine(response, dsp.filter_bank(point, np.array([f])),
                          {"horn": 1.0, "woofer": 1.0})
    magnitude = np.abs(out.p_total[0])
    measured = float(angles[int(np.argmin(magnitude))])
    expected = float(np.degrees(np.arcsin(C_AIR / (2.0 * f * d))))
    assert abs(measured - expected) <= 1.0
    assert magnitude.min() < 0.02 * magnitude.max()      # a real null, not a wobble


def test_rescore_never_calls_solver(monkeypatch, tmp_path):
    """Re-scoring a stored case twice is deterministic and never touches a solver."""
    case_dir, design_dir = _write_synthetic_case(tmp_path)
    import hornlab_search.solve.base as solve_base
    import hornlab_search.solve.worker as solve_worker

    def _boom(*args, **kwargs):
        raise AssertionError("the speaker score must not call the solver")

    monkeypatch.setattr(solve_base, "get_backend", _boom)
    for name in ("install_handlers", "warm", "detach", "start_beat_worker", "shutdown",
                 "kill_tree", "recover_after_failure", "clear_stale_hosts", "mark_cold",
                 "note_solve_seconds", "solve_seconds"):
        if hasattr(solve_worker, name):
            monkeypatch.setattr(solve_worker, name, _boom)

    first = score_case(case_dir, horn_response=design_dir)
    second = score_case(case_dir, horn_response=design_dir)
    assert first.choice == second.choice
    assert first.l_spk == second.l_spk
    assert first.terms["nbd_on"] == second.terms["nbd_on"]
    for (name_a, a), (name_b, b) in zip(first.curves.items(), second.curves.items()):
        assert name_a == name_b
        assert np.array_equal(a, b)


def test_driver_order_independence():
    """Swapping the two excitation names must leave p_total bit-identical."""
    freqs = np.geomspace(300.0, 4000.0, 17)
    rng = np.random.default_rng(7)
    dirs = np.column_stack([
        np.linspace(-0.9, 0.9, 7), np.linspace(0.4, -0.4, 7), np.ones(7) * 0.3,
    ])
    dirs = dirs / np.linalg.norm(dirs, axis=1, keepdims=True)
    p_horn = _random_field(rng, freqs.size, dirs.shape[0])
    p_woofer = _random_field(rng, freqs.size, dirs.shape[0])
    point = contracts.DspPoint("LR4", 900.0, 0.0, 0.0, 0.25, 1.0, ())
    bank = dsp.filter_bank(point, freqs)

    a = _response(freqs, dirs, {"horn": p_horn, "woofer": p_woofer},
                  names=("horn", "woofer"))
    b = _response(freqs, dirs, {"woofer": p_woofer, "horn": p_horn},
                  names=("woofer", "horn"))
    out_a = combine.combine(a, bank, {"horn": 1.0, "woofer": 0.5})
    out_b = combine.combine(b, bank, {"woofer": 0.5, "horn": 1.0})
    assert out_a.p_total.tobytes() == out_b.p_total.tobytes()


def test_lr2_pinned_sign_no_dip_and_opposite_dips():
    """LR2 needs woofer polarity -1; +1 must dip more than 3 dB at fc."""
    freqs = np.array([200.0, 450.0, 800.0, 900.0, 1000.0, 1800.0, 4000.0])
    rng = np.random.default_rng(11)
    dirs = np.column_stack([np.linspace(-0.5, 0.5, 5), np.zeros(5), np.ones(5)])
    p = _random_field(rng, freqs.size, dirs.shape[0])
    response = _response(freqs, dirs, {"horn": p, "woofer": p})

    pinned = combine.combine(
        response, dsp.filter_bank(contracts.DspPoint("LR2", 900.0, 0.0, 0.0, 0.0, -1.0, ()), freqs),
        {"horn": 1.0, "woofer": 1.0})
    opposite = combine.combine(
        response, dsp.filter_bank(contracts.DspPoint("LR2", 900.0, 0.0, 0.0, 0.0, +1.0, ()), freqs),
        {"horn": 1.0, "woofer": 1.0})
    ratio_pinned = np.abs(pinned.p_total) / np.abs(p)
    assert np.max(np.abs(ratio_pinned - 1.0)) <= 1.0e-9
    fc = int(np.argmin(np.abs(freqs - 900.0)))
    ratio = float(np.abs(opposite.p_total[fc]).max() / np.abs(p[fc]).max())
    dip_db = 20.0 * np.log10(max(ratio, 1.0e-300))   # identical channels cancel exactly
    assert dip_db < -3.0


def test_nbd_and_r_pir_analytic():
    """Flat curves give NBD=0 and R_PIR=0; a pure tilt gives R_PIR~0 but NBD>0."""
    freqs = np.geomspace(40.0, 8000.0, 500)
    flat = SpeakerCurves(*[np.full_like(freqs, 85.0) for _ in range(5)])
    l_flat, terms_flat = l_spk_from_curves(flat, freqs)
    assert abs(l_flat) <= 1.0e-9
    assert terms_flat["nbd_on"] == 0.0
    assert terms_flat["nbd_pir"] == 0.0
    assert abs(terms_flat["r_pir"]) <= 1.0e-9
    assert terms_flat["sm_r2_olive"] == 1.0
    assert np.max(np.abs(terms_flat["eq_gain_db"])) == 0.0

    tilt_db = -3.0 * np.log10(freqs / 300.0) / np.log10(8000.0 / 300.0)
    tilt = SpeakerCurves(*[85.0 + tilt_db for _ in range(5)])
    l_tilt, terms_tilt = l_spk_from_curves(tilt, freqs)
    # A pure tilt is a straight line in log f: the best-fit residual is a tiny
    # finite-band/edge-window artefact (well below 0.02 dB against a 3 dB tilt), never a slope.
    assert terms_tilt["r_pir"] < 0.02
    assert terms_tilt["nbd_pir"] > 1.0e-3
    assert terms_tilt["sm_r2_olive"] < 1.0
    expected = (2.49 * terms_tilt["nbd_on"] + 2.99 * terms_tilt["nbd_pir"]
                + 2.32 * terms_tilt["r_pir"])
    assert abs(l_tilt - expected) <= 1.0e-12


def test_eq_limit_and_one_shared_gain_curve():
    """The common EQ is one curve, bounded by +-6 dB, and added to every curve."""
    freqs = np.geomspace(40.0, 8000.0, 500)
    peak = 20.0 * np.exp(-((np.log10(freqs) - 3.0) ** 2) / 0.002)
    curves = SpeakerCurves(
        on_axis=85.0 + peak, listening_window=85.0 + peak, early_reflections=85.0 + 0.5 * peak,
        sound_power=85.0 + 0.2 * peak, in_room=85.0 + 0.4 * peak,
    )
    eq, equalised = equalise_curves(curves, freqs)
    assert np.max(np.abs(eq)) <= EQ_LIMIT_DB + 1.0e-12
    assert np.min(eq) <= -EQ_LIMIT_DB + 1.0e-9          # the +20 dB peak must hit the cut limit
    for name, raw in curves.items():
        assert np.allclose(getattr(equalised, name) - raw, eq, rtol=0.0, atol=1.0e-12)


def test_curves_from_total_uniform_field():
    """A uniform field gives five identical flat curves at its absolute level."""
    angles = np.arange(-90.0, 90.0 + 0.1, 2.5)
    h_dirs, v_dirs = _cut_dirs(angles)
    b_dirs = _balloon_dirs()
    obs = ObservationSet.from_parts(h_dirs, v_dirs, b_dirs, balloon_layout=BALLOON_LAYOUT)
    p = np.full((3, obs.dirs.shape[0]), 1.0e-3 + 0.0j)
    curves = curves_from_total(p, obs, np.array([300.0, 1000.0, 8000.0]))
    expected = 20.0 * np.log10(1.0e-3 / 20.0e-6)
    for name, values in curves.items():
        assert np.allclose(values, expected, rtol=0.0, atol=1.0e-9), name


def test_rear_group_comes_from_the_balloon():
    """Lowering only the rear balloon samples must lower ER/SP and leave the on-axis alone."""
    angles = np.arange(-90.0, 90.0 + 0.1, 2.5)
    h_dirs, v_dirs = _cut_dirs(angles)
    b_dirs = _balloon_dirs()
    obs = ObservationSet.from_parts(h_dirs, v_dirs, b_dirs, balloon_layout=BALLOON_LAYOUT)
    from hornlab_search.system.speaker_score import curves_from_total

    p = np.ones((2, obs.dirs.shape[0]), dtype=np.complex128)
    rear = obs.balloon[b_dirs[:, 2] < 0.0]            # theta > 90 deg
    p[:, rear] = 10.0 ** (-20.0 / 20.0)               # -20 dB behind the speaker
    curves = curves_from_total(p, obs, np.array([300.0, 2000.0]))
    expected_level = 20.0 * np.log10(1.0 / 20.0e-6)
    assert np.allclose(curves.on_axis, expected_level, rtol=0.0, atol=1.0e-9)
    assert np.all(curves.early_reflections < expected_level - 0.5)
    assert np.all(curves.sound_power < expected_level - 0.5)


def test_find_cases_requires_solved_and_fields(tmp_path):
    """find_cases returns only solved cases with fields.npz (and is deterministic)."""
    good = tmp_path / "runs" / "good"
    good.mkdir(parents=True)
    (good / "case.json").write_text(json.dumps({"status": "solved"}), encoding="utf-8")
    (good / "fields.npz").write_bytes(b"")
    built = tmp_path / "runs" / "built"
    built.mkdir(parents=True)
    (built / "case.json").write_text(json.dumps({"status": "built"}), encoding="utf-8")
    (built / "fields.npz").write_bytes(b"")
    empty = tmp_path / "runs" / "empty"
    empty.mkdir(parents=True)
    (empty / "case.json").write_text(json.dumps({"status": "solved"}), encoding="utf-8")
    found = find_cases(tmp_path)
    assert found == [good]
    assert SPEAKER_SCORE_ID == "speaker_l_spk_v2"


def test_phase_delay_rule_returns_known_delay():
    """A pure synthetic delay is recovered and the cycle nearest tau_fit is chosen.

    The grid includes the exact fc samples so the rule's nearest-sample step does not rescale
    the pure delay; the non-exact-sample behaviour is covered by the real cases and by the
    constant-phase test.
    """
    freqs = np.unique(np.concatenate([np.geomspace(600.0, 1600.0, 18),
                                      np.array([800.0, 1100.0])]))
    for tau0_ms, fc in ((0.0, 800.0), (+0.5, 800.0), (-0.7, 1100.0)):
        horn = np.ones_like(freqs, dtype=np.complex128)
        woofer = horn * np.exp(-1j * 2.0 * np.pi * freqs * (tau0_ms * 1.0e-3))
        assert np.allclose(np.abs(woofer), np.abs(horn), rtol=0.0, atol=1.0e-15)
        result = phase_delay_tau(freqs, horn, woofer, fc)
        assert result["sample_hz"] == fc
        assert abs(result["tau_ms"] - tau0_ms) <= 1.0e-9, (tau0_ms, fc, result)
        assert abs(result["tau_fit_ms"] - tau0_ms) <= 1.0e-9
        assert result["cycle_n"] == 0
        assert abs(result["cycle_period_ms"] - 1000.0 / fc) <= 1.0e-12


def test_phase_delay_rule_picks_nearest_cycle_with_phase_offset():
    """With a constant phase offset the rule still chooses the cycle nearest tau_fit."""
    freqs = np.unique(np.concatenate([np.geomspace(600.0, 1600.0, 18),
                                      np.array([800.0])]))
    horn = np.ones_like(freqs, dtype=np.complex128)
    phi0 = 4.0
    tau0 = 0.5e-3
    woofer = np.exp(-1j * 2.0 * np.pi * freqs * tau0 + 1j * phi0)
    result = phase_delay_tau(freqs, horn, woofer, 800.0)
    phi_fc = phi0 - 2.0 * np.pi * 800.0 * tau0
    expected_n = int(round(800.0 * tau0 + phi_fc / (2.0 * np.pi)))
    expected_tau_ms = (expected_n / 800.0 - phi_fc / (2.0 * np.pi * 800.0)) * 1000.0
    assert result["cycle_n"] == expected_n
    assert abs(result["tau_ms"] - expected_tau_ms) <= 1.0e-9
    assert abs(result["tau_fit_ms"] - 0.5) <= 1.0e-9


def test_phase_delay_rule_constant_phase_offset_nearest_zero():
    """A constant phase offset is no delay: the chosen tau is the cycle nearest zero."""
    freqs = np.geomspace(600.0, 1600.0, 18)
    horn = np.ones_like(freqs, dtype=np.complex128)
    woofer = horn * np.exp(1j * 0.9)
    for fc in (800.0, 1100.0):
        result = phase_delay_tau(freqs, horn, woofer, fc)
        assert abs(result["tau_fit_ms"]) <= 1.0e-9
        assert abs(result["tau_ms"]) <= 1000.0 / (2.0 * fc) + 1.0e-9


def test_phase_delay_rule_refuses_grid_without_600_1600():
    """The rule refuses rather than extrapolating when the fit band is not covered."""
    freqs = np.array([200.0, 300.0, 400.0])
    ones = np.ones(3, dtype=np.complex128)
    with pytest.raises(UnsupportedCurve):
        phase_delay_tau(freqs, ones, ones, 800.0)


def test_v2_default_is_15_point_grid(tmp_path):
    """v2 has no delay search: 15 points, no delay column, rule provenance, diagnostic sweep."""
    case_dir, design_dir = _write_synthetic_case(tmp_path)
    score = score_case(case_dir, horn_response=design_dir)
    assert score.terms["score_id"] == "speaker_l_spk_v2"
    assert score.diagnostics["score_id"] == "speaker_l_spk_v2"
    assert score.choice.delay_rule == "v2_phase_unwrap"
    assert len(score.diagnostics["combo_table"]) == 15
    assert all("relative_delay_ms" not in row for row in score.diagnostics["combo_table"])
    rule = score.diagnostics["delay_rule"]
    assert rule["rule"] == "v2_phase_unwrap"
    assert rule["fit_band_hz"] == [600.0, 1600.0]
    assert rule["selected"]["sample_hz"] > 0.0
    assert rule["best_free_delay"]["is_diagnostic"] is True
    assert rule["best_free_delay"]["enters_l_spk"] is False
    assert rule["best_free_delay"]["enters_selection"] is False
    with pytest.raises(SpeakerScoreError):
        score_case(case_dir, horn_response=design_dir,
                   delay_offsets_ms=(-0.5, 0.0, 0.5))


def test_v1_historical_definition_is_reachable(tmp_path):
    """The superseded v1 search remains reachable for the frozen evidence, never by default."""
    case_dir, design_dir = _write_synthetic_case(tmp_path)
    score = score_case(case_dir, horn_response=design_dir, delay_rule="v1_search")
    assert score.terms["score_id"] == "speaker_l_spk_v1"
    assert score.diagnostics["score_id"] == "speaker_l_spk_v1"
    assert score.choice.delay_rule == "v1_search"
    assert len(score.diagnostics["combo_table"]) == 45


def test_delay_sweep_matches_score_at_selected_delay(tmp_path):
    """delay_sweep uses the same curves/EQ machinery: its selected-delay row equals L_spk."""
    case_dir, design_dir = _write_synthetic_case(tmp_path)
    score = score_case(case_dir, horn_response=design_dir)
    sweep = delay_sweep(
        case_dir, fc_hz=score.choice.xo_hz, crossover_type=score.choice.crossover_type,
        delays_ms=(-0.25, 0.0, 0.25), horn_response=design_dir)
    row = min(sweep["rows"],
              key=lambda item: abs(item["delay_ms"] - score.choice.relative_delay_ms))
    assert abs(row["delay_ms"] - score.choice.relative_delay_ms) <= 1.0e-12
    assert row["l_spk"] == score.l_spk


def test_installed_epw_prefers_horn_epw(tmp_path):
    """The horn_epw label is authoritative; the stale raw field is recorded, score unchanged."""
    case_dir, design_dir = _write_synthetic_case(tmp_path)
    baseline = score_case(case_dir, horn_response=design_dir)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    case["horn_epw"] = 8.0
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    score = score_case(case_dir, horn_response=design_dir)
    assert score.diagnostics["installed_epw"] == 8.0
    assert score.diagnostics["installed_epw_recorded"] == 6.0
    assert "stale" in score.diagnostics["installed_epw_note"]
    assert score.l_spk == baseline.l_spk
    assert score.choice == baseline.choice
    for (name_a, a), (name_b, b) in zip(score.curves.items(), baseline.curves.items()):
        assert name_a == name_b
        assert np.array_equal(a, b)


@requires_local_path("system_runs/home_next_2026-12-09_epw8/cases/HOME-A__12in")
def test_home_next_epw_label_and_score_identity():
    """HOME-A__12in: the stale 6.0 label must not move its exact v2 score; the label is 8.0."""
    repo = Path(__file__).resolve().parents[1]
    score = score_case(repo / "system_runs/home_next_2026-12-09_epw8/cases/HOME-A__12in")
    assert score.l_spk == 2.8607400398890763
    assert score.diagnostics["installed_epw"] == 8.0
    assert score.diagnostics["installed_epw_recorded"] == 6.0
    assert score.diagnostics["installed_epw_note"]


CASE_JSON_DIR = Path(__file__).resolve().parents[1] / (
    "docs/evidence/campaign_rev6_2026-12-12/speaker/cases")


def _frozen_case_dirs() -> list[str]:
    """Every stored case the frozen v1 records name; the fixture bundle carries only one of them."""
    records = (json.loads(p.read_text(encoding="utf-8")) for p in sorted(CASE_JSON_DIR.glob("*.json")))
    return [r["case"] for r in records if r.get("frozen_38")]


@requires_local_path(*_frozen_case_dirs())
def test_stored_case_json_reproduces_in_v1_historical_mode():
    """The 38 frozen v1 per-case JSONs reproduce exactly through the historical v1 path.

    The default is now v2 (owner amendment 2026-12-11); this test pins that the superseded v1
    definition is still reachable and numerically unchanged, so the old evidence remains
    auditable.  Additive choice keys are allowed; every pre-existing number and array must be
    identical.
    """
    repo = Path(__file__).resolve().parents[1]
    frozen = []
    for path in sorted(CASE_JSON_DIR.glob("*.json")):
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored.get("frozen_38"):
            frozen.append((path, stored))
    assert len(frozen) == 38, f"expected 38 frozen case JSONs, found {len(frozen)}"
    for path, stored in frozen:
        score = score_case(repo / stored["case"], delay_rule="v1_search")
        label = path.name
        assert score.l_spk == stored["l_spk"], label
        for key in ("xo_hz", "crossover_type", "relative_delay_ms", "polarity_woofer"):
            assert getattr(score.choice, key) == stored["choice"][key], (label, key)
        assert score.choice.delay_centre_ms == 0.0
        assert score.choice.delay_offset_ms == stored["choice"]["relative_delay_ms"]
        assert np.array_equal(score.freqs_hz, np.asarray(stored["freqs_hz"])), label
        for name in ("on_axis", "listening_window", "early_reflections", "sound_power",
                     "in_room"):
            assert np.array_equal(getattr(score.curves, name),
                                  np.asarray(stored["curves"][name])), (label, name)
        for key, value in stored["terms"].items():
            fresh = score.terms[key]
            if isinstance(value, list):
                assert np.array_equal(np.asarray(fresh), np.asarray(value)), (label, key)
            else:
                assert fresh == value, (label, key)
        for key, value in (stored["runner_up"] or {}).items():
            assert score.runner_up[key] == value, (label, "runner_up", key)
        for key, value in (stored["at_700"] or {}).items():
            assert score.at_700[key] == value, (label, "at_700", key)
        for key, value in stored["diagnostics"].items():
            if key in ("case_dir", "standalone_response"):
                continue
            fresh = score.diagnostics[key]
            if key == "at_700" and isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    assert score.diagnostics["at_700"][sub_key] == sub_value, (
                        label, "diagnostics.at_700", sub_key)
                continue
            if key in ("installed_balloon_grid", "standalone_balloon_grid",
                       "high_balloon_grid") and fresh is not None:
                fresh = list(fresh)
            assert fresh == value, (label, "diagnostics", key)
