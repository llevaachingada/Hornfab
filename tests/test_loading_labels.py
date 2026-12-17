"""C5 solver-free loading labels and exploratory resistance constraint (CPU)."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.metrics import loading_labels as ll

DENSE_F = np.geomspace(500.0, 8000.0, 60)


def _z_at(f, r=None, x=None):
    f = np.asarray(f, dtype=float)
    rr = np.broadcast_to(np.asarray(0.6 if r is None else r, dtype=float), f.shape).copy()
    xx = np.broadcast_to(np.asarray(0.15 if x is None else x, dtype=float), f.shape).copy()
    return rr + 1j * xx


def test_complete_dense_label_reports_all_required_fields():
    f = DENSE_F
    r = 0.35 + 0.4 * (f - f[0]) / (f[-1] - f[0])
    x = np.where(f < 800.0, -0.5, 0.8)
    lab = ll.loading_label_from_arrays(f, _z_at(f, r, x), band=ll.BAND_LF,
                                       source_identity={"run_id": "r1"})
    assert lab.ok and lab.complete is True and lab.completeness_reasons == ()
    assert lab.band_name == ll.BAND_LF
    in_band = (f >= 700.0) & (f <= 1000.0)
    assert lab.n_finite_in_band == int(in_band.sum())
    assert lab.n_in_band == lab.n_finite_in_band and lab.n_nonfinite_in_band == 0
    assert lab.sampled_frequencies_hz == tuple(float(v) for v in f[in_band])
    assert lab.min_r == pytest.approx(float(r[in_band].min()))
    assert lab.max_abs_x == pytest.approx(float(np.abs(x[in_band]).max()))
    assert lab.x_min < 0.0 < lab.x_max
    assert lab.rms_abs_x is not None and lab.rms_abs_x > 0.0
    assert lab.log_weighted_mean_r is not None
    assert lab.endpoint_supported_lo and lab.endpoint_supported_hi
    assert lab.max_log_gap_oct <= ll.MAX_LOG_GAP_OCT
    assert set(lab.deficit) == {"0.2", "0.5", "0.7"}
    assert lab.deficit["0.5"]["exploratory_only"] is True
    assert "0.5" in lab.sustained_onset
    assert lab.negative_r_flag is False and lab.negative_r_count == 0
    assert lab.raw_checksum and len(lab.raw_checksum) == 64
    assert lab.source_identity == {"run_id": "r1"}
    # replayable: identical bytes -> identical checksum
    lab2 = ll.loading_label_from_arrays(f, _z_at(f, r, x), band=ll.BAND_LF)
    assert lab2.raw_checksum == lab.raw_checksum
    assert lab.to_dict()["raw_r"] == pytest.approx(list(lab.raw_r))


def test_coarse_grid_is_reported_sparse_not_complete_and_not_filled():
    f = np.geomspace(500.0, 8000.0, 12)
    lab = ll.loading_label_from_arrays(f, _z_at(f, r=0.4, x=0.1), band=ll.BAND_LF)
    assert lab.ok
    assert lab.complete is False
    assert any("fewer_than_3" in r or "endpoint" in r or "max_log_gap" in r
               for r in lab.completeness_reasons)
    # raw values are only the real samples inside the band; nothing interpolated
    in_band = (f >= 700.0) & (f <= 1000.0)
    assert lab.raw_freqs_hz == tuple(float(v) for v in f[in_band])
    assert "interpolated" not in " ".join(lab.completeness_reasons)


def test_no_extrapolation_at_unsupported_endpoint():
    f = np.geomspace(900.0, 8000.0, 40)
    lab = ll.loading_label_from_arrays(f, _z_at(f), band=ll.BAND_LF)
    assert lab.ok and lab.complete is False
    assert lab.endpoint_supported_lo is False
    assert "endpoint_lo_unsupported_or_gap_too_large" in lab.completeness_reasons
    # no lower bracket exists -> no fabricated 700 Hz value
    assert lab.bracket_lo_hz[0] is None
    assert lab.band_effective_hz[0] == pytest.approx(900.0)


def test_no_in_band_samples_refused_and_nonfinite_counted():
    f = np.geomspace(100.0, 500.0, 10)
    lab = ll.loading_label_from_arrays(f, _z_at(f), band=ll.BAND_LF)
    assert not lab.ok and lab.reason == ll.REASON_NO_SAMPLES
    z = _z_at(DENSE_F, r=0.6, x=0.2).astype(complex)
    idx = int(np.flatnonzero((DENSE_F >= 700.0) & (DENSE_F <= 1000.0))[1])
    z[idx] = complex(float("nan"), 0.0)
    lab2 = ll.loading_label_from_arrays(DENSE_F, z, band=ll.BAND_LF)
    assert lab2.ok and lab2.n_nonfinite_in_band >= 1
    assert lab2.n_finite_in_band < lab2.n_in_band
    assert "nonfinite_in_band_samples_excluded" in lab2.completeness_reasons
    assert lab2.complete is False


def test_negative_r_is_flagged_never_clipped_and_x_sign_retained():
    f = DENSE_F
    r = np.where(f > 850.0, -0.2, 0.6)
    x = -0.75
    lab = ll.loading_label_from_arrays(f, _z_at(f, r, x), band=ll.BAND_LF)
    assert lab.ok and lab.negative_r_flag is True
    assert lab.negative_r_count == int(((f >= 700.0) & (f <= 1000.0) & (f > 850.0)).sum())
    assert lab.min_r == pytest.approx(-0.2)
    assert lab.x_min == pytest.approx(-0.75) and lab.x_max == pytest.approx(-0.75)


def test_bands_are_separate():
    f = DENSE_F
    z = _z_at(f, r=0.55, x=0.05)
    lf = ll.loading_label_from_arrays(f, z, band=ll.BAND_LF)
    home = ll.loading_label_from_arrays(f, z, band=ll.BAND_HOME)
    assert lf.band_name != home.band_name
    assert lf.n_in_band < home.n_in_band
    lo_eff, hi_eff = home.band_effective_hz
    assert 900.0 <= lo_eff < hi_eff <= 5600.0
    assert home.endpoint_supported_lo and home.endpoint_supported_hi
    assert home.bracket_lo_hz[0] <= 900.0 <= home.bracket_lo_hz[1]
    assert home.bracket_hi_hz[0] <= 5600.0 <= home.bracket_hi_hz[1]
    assert ll.loading_label_from_arrays(f, z, band="other").reason == ll.REASON_INVALID_INPUT


def test_plane_wave_proxy_is_labelled_not_true_reflection():
    f = DENSE_F
    matched = ll.loading_label_from_arrays(f, _z_at(f, r=1.0, x=0.0), band=ll.BAND_LF)
    assert matched.plane_wave_proxy_max == pytest.approx(0.0, abs=1e-12)
    hard = ll.loading_label_from_arrays(f, _z_at(f, r=0.0, x=0.0), band=ll.BAND_LF)
    assert hard.plane_wave_proxy_max == pytest.approx(1.0, abs=1e-12)
    assert "proxy" in hard.plane_wave_proxy_assumptions
    assert "not a measured reflection" in hard.plane_wave_proxy_assumptions
    assert "X = Im(z) as stored" in hard.sign_convention


def test_resistance_constraint_sign_convention_and_starvation():
    torch = pytest.importorskip("torch")
    assert ll.resistance_g(0.3, 0.5) == pytest.approx(0.2)
    assert ll.resistance_feasible(0.3, 0.5) is False
    assert ll.resistance_g(0.6, 0.5) == pytest.approx(-0.1)
    assert ll.resistance_feasible(0.6, 0.5) is True
    cons = ll.ResistanceConstraint(0.5)
    vals = cons(torch.tensor([0.3, 0.5, 0.7], dtype=torch.float64))
    assert vals.tolist() == pytest.approx([0.2, 0.0, -0.2])
    assert cons.exploratory_only is True
    starved = ll.feasible_set_summary([0.1, 0.2, 0.3], 0.5)
    assert starved["starved"] is True and starved["n_feasible"] == 0
    assert "no eligible feasible set" in starved["message"]
    assert starved["floor_weakened"] is False
    ok = ll.feasible_set_summary([0.4, 0.6, 0.8], 0.5)
    assert ok["n_feasible"] == 2 and ok["starved"] is False


def test_score_fractions_kept_separate_per_scoring_system():
    terms = {"load": 2.0, "J_acoustic": 10.0, "total": 10.0, "fit_load": 1.5,
             "fit_raw": 6.0, "fitness_id": "home_w1_v1"}
    fr = ll.loading_score_fractions(terms, objective=12.0, load_weight=1.0)
    assert fr["v11"]["load_contribution_w_times_term"] == pytest.approx(2.0)
    assert fr["v11"]["fraction_of_J_acoustic"] == pytest.approx(0.2)
    assert fr["v11"]["fraction_of_Jtotal"] == pytest.approx(2.0 / 12.0)
    assert fr["home_fitness"]["load_contribution"] == pytest.approx(0.5)
    assert fr["home_fitness"]["fraction_of_raw_F"] == pytest.approx(0.5 / 6.0)
    assert "not comparable" in fr["note"]
    zero = ll.loading_score_fractions({"load": 1.0, "J_acoustic": 0.0, "fit_load": 0.0,
                                       "fit_raw": 0.0}, objective=0.0)
    assert zero["v11"]["fraction_of_J_acoustic"] is None
    assert zero["v11"]["fraction_of_Jtotal"] is None
    assert zero["home_fitness"]["fraction_of_raw_F"] is None


def test_response_adapter_reads_meta_and_handles_missing_z():
    f = DENSE_F
    resp = SimpleNamespace(freqs_hz=f, z_throat=_z_at(f),
                           meta={"physical_id": "p1", "design_hash": "d1"})
    lab = ll.loading_label_from_response(resp, band=ll.BAND_HOME)
    assert lab.ok and lab.complete is True
    assert lab.source_identity["physical_id"] == "p1"
    missing = SimpleNamespace(freqs_hz=f, z_throat=None, meta={})
    out = ll.loading_label_from_response(missing, band=ll.BAND_LF)
    assert not out.ok and out.reason == ll.REASON_NO_SAMPLES
