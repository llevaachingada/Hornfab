"""``hf_report_v1``: HF deviation, collapse, censoring and seam deltas.

Synthetic polars only; no solver.  The legacy grid is the real 24-point Home screen
grid so the ``HOME_POLICY_V1`` support rules (bracketing, gap cap) are exercised as
they are in a run.  A beam is linear in dB versus angle, so the -6 dB (half-pressure)
crossing lands exactly on ``+/- width/2`` and the expected widths are exact.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.metrics import hf_report as hr
from hornlab_search.metrics.di import di_from_balloon
from hornlab_search.search import hf_profiles as hp

ANGLES = np.arange(-90.0, 90.0 + 1e-9, 1.0)
DROP_DB = -20.0 * np.log10(0.5)          # the exact half-pressure threshold

#: The run's 24-point Home screen grid (250-8000 Hz); 900 and 8000 are exact endpoints.
LEGACY_FREQS = [250.0, 315.0, 400.0, 500.0, 643.33, 827.75, 900.0, 1065.04, 1200.0,
                1370.35, 1550.0, 1763.18, 2000.0, 2268.63, 2573.0, 2918.96, 3311.0,
                3755.72, 4260.0, 4832.36, 5500.0, 6217.63, 7000.0, 8000.0]


def _cut(widths_deg) -> np.ndarray:
    half = np.asarray(widths_deg, dtype=float)[:, None] / 2.0
    return 90.0 - DROP_DB * np.abs(ANGLES)[None, :] / half


def _balloon(n_freq: int):
    dirs = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]])
    levels = 94.0 - 6.0 * np.abs(dirs[:, 2])[None, :] * np.ones((n_freq, 1))
    return levels, dirs


def _resp(freqs, widths_h, widths_v, *, n_dof=5000, wall=1.0, balloon=False,
          backend="beat_cuda", meta=None):
    h = np.broadcast_to(np.asarray(widths_h, dtype=float), (len(freqs),))
    v = np.broadcast_to(np.asarray(widths_v, dtype=float), (len(freqs),))
    meta = dict(meta or {})
    if wall is not None:
        meta["solve_seconds"] = wall
    kwargs = {}
    if balloon:
        levels, dirs = _balloon(len(freqs))
        kwargs = {"spl_balloon_db": levels, "balloon_dirs": dirs}
    return SimpleNamespace(
        freqs_hz=np.asarray(freqs, dtype=float), h_angles_deg=ANGLES, v_angles_deg=ANGLES,
        spl_h_db=_cut(h), spl_v_db=_cut(v), n_dof=n_dof, meta=meta, backend=backend,
        **kwargs)


def _legacy(legacy_freqs=LEGACY_FREQS):
    return _resp(legacy_freqs, np.full(len(legacy_freqs), 80.0),
                 np.full(len(legacy_freqs), 50.0))


def _bands(prof: hp.HFProfile, h_widths=80.0, v_widths=50.0):
    out = {}
    for band in hp.hf_bands(prof):
        out[band.name] = _resp(band.freqs_hz, h_widths, v_widths)
    return out


EXT = hp.hf18k_ext_draft(6, 6)


def test_constant_hf_beam_has_zero_deviation():
    report = hr.compute(_legacy(), _bands(EXT), EXT)
    assert report["report_id"] == "hf_report_v1"
    assert report["status"] == hr.HF_STATUS_OK
    assert report["material_failure"] is False
    for plane in ("h", "v"):
        p = report["planes"][plane]
        assert p["status"] == hr.HF_STATUS_OK
        assert p["rms_deg"] == pytest.approx(0.0, abs=1e-9)
        assert p["collapse"] is False
        assert p["n_valid_bins"] == 8
    assert report["planes"]["h"]["min_width_deg"] == pytest.approx(80.0, abs=1e-9)
    assert report["planes"]["v"]["min_width_deg"] == pytest.approx(50.0, abs=1e-9)
    assert report["stack"]["n_samples"] == 8
    assert report["stack"]["dedup"] == [{"hz": 12699.21, "kept_band": "A",
                                         "dropped_band": "B"}]


def test_single_sample_v_collapse_at_9k_is_material_failure():
    v_widths = np.array([50.0, 27.0, 50.0, 50.0, 50.0, 50.0, 50.0, 50.0])
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, v_widths[:5])
    b = _resp(hp.EXT_BAND_B_FREQS_HZ, 80.0, [50.0, 50.0, 50.0, 50.0])
    report = hr.compute(_legacy(), {"A": a, "B": b}, EXT)
    v = report["planes"]["v"]
    assert v["collapse"] is True
    # HF18K §4.4 worked check: a single-sample collapse to 27 deg gives hf_rms_V = 8.7 deg.
    assert v["rms_deg"] == pytest.approx(8.7, abs=0.05)
    assert v["max_abs_dev_deg"] == pytest.approx(23.0, abs=1e-9)
    assert v["max_abs_dev_hz"] == pytest.approx(8979.7, abs=1e-9)
    assert report["material_failure"] is True
    assert "hf_collapse:v" in report["material_failure_reasons"]
    assert any(reason.startswith("hf_rms>6deg:v")
               for reason in report["material_failure_reasons"])


def test_censored_bin_uses_the_lower_bound_and_is_not_a_width():
    v_widths = np.full(5, 50.0)
    v_widths[3] = 1e6                      # no -6 dB crossing: open tail, censored
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, v_widths)
    report = hr.compute(_legacy(), {"A": a, "B": _bands(EXT)["B"]}, EXT)
    v = report["planes"]["v"]
    censored = [b for b in v["bins"] if b["kind"] == "censored_lower_bound"]
    assert len(censored) == 1
    assert censored[0]["hz"] == pytest.approx(11313.71, abs=1e-9)
    assert censored[0]["width_deg"] is None
    assert censored[0]["lower_bound_deg"] == pytest.approx(180.0, abs=1e-9)
    assert censored[0]["dev_deg"] == pytest.approx(130.0, abs=1e-9)   # 180 - 50
    assert v["n_censored_bins_used"] == 1
    assert v["min_width_deg"] == pytest.approx(50.0, abs=1e-9)        # censored never a width
    assert v["collapse"] is False                                     # not a valid width
    assert v["rms_deg"] == pytest.approx(130.0 / math.sqrt(7.0), rel=1e-6)


def test_censored_without_a_lower_bound_is_excluded_not_zero():
    # One HF sample loses its upper side to the -120 dB sentinel before the crossing: the
    # bin is censored with NO lower bound.  It must be excluded, never counted as a width
    # or as a zero deviation.
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0)
    a.spl_h_db[2, ANGLES > 0.0] = -120.0
    report = hr.compute(_legacy(), {"A": a, "B": _bands(EXT)["B"]}, EXT)
    h = report["planes"]["h"]
    excluded = [b for b in h["bins"] if b["kind"] == "excluded"]
    assert len(excluded) == 1
    assert excluded[0]["hz"] == pytest.approx(10079.37, abs=1e-9)
    assert excluded[0]["dev_deg"] is None
    assert h["n_excluded_bins"] == 1
    assert h["n_censored_bins_used"] == 0
    assert h["rms_deg"] == pytest.approx(0.0, abs=1e-9)   # the seven valid bins are exact


def test_unmeasured_plane_is_a_status_never_a_number():
    short = _resp([8000.0, 9000.0], 80.0, 50.0)
    report = hr.compute(_legacy(), short, EXT)
    assert report["status"] == hr.HF_STATUS_PLANE_UNMEASURED
    for plane in ("h", "v"):
        p = report["planes"][plane]
        assert p["status"] == hr.HF_STATUS_PLANE_UNMEASURED
        assert p["rms_deg"] is None
        assert p["min_width_deg"] is None
        assert p["collapse"] is None
    assert report["material_failure"] is True
    assert "hf_plane_unmeasured:h" in report["material_failure_reasons"]


def test_missing_legacy_8k_makes_the_low_seam_not_assessable():
    legacy = _legacy(LEGACY_FREQS[:-1])          # grid ends at 7000 Hz
    report = hr.compute(legacy, _bands(EXT), EXT)
    assert report["seam"]["low"]["status"] == "not_assessable"
    assert "not valid" in report["seam"]["low"]["reason"]
    assert report["seam"]["low"]["delta_h_deg"] is None
    assert report["planes"]["h"]["rms_deg"] is None
    assert report["planes"]["v"]["status"] == hr.HF_STATUS_PLANE_UNMEASURED


def test_seam_ab_compares_band_b_with_band_a_at_12699():
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0)
    b = _resp(hp.EXT_BAND_B_FREQS_HZ, 80.0, [53.0, 50.0, 50.0, 50.0])
    report = hr.compute(_legacy(), {"A": a, "B": b}, EXT)
    seam = report["seam"]["ab"]
    assert seam["status"] == "assessable"
    assert seam["hz"] == pytest.approx(12699.21, abs=1e-9)
    assert seam["delta_v_deg"] == pytest.approx(3.0, abs=1e-9)
    assert seam["delta_h_deg"] == pytest.approx(0.0, abs=1e-9)
    assert report["seam"]["low"]["status"] == "assessable"
    assert report["seam"]["low"]["delta_v_deg"] == pytest.approx(0.0, abs=1e-9)


def test_band_metadata_carries_dof_and_solver_wall_time():
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0, n_dof=6300, wall=1.25,
              backend="beat_cuda")
    b = _resp(hp.EXT_BAND_B_FREQS_HZ, 80.0, 50.0, n_dof=12600, wall=2.5,
              backend="beat_cuda")
    report = hr.compute(_legacy(), {"A": a, "B": b}, EXT)
    bands = {band["name"]: band for band in report["bands"]}
    assert bands["A"]["n_dof"] == 6300
    assert bands["A"]["wall_s"] == pytest.approx(1.25)
    assert bands["B"]["n_dof"] == 12600
    assert bands["B"]["wall_s"] == pytest.approx(2.5)
    assert bands["A"]["source_model"] == "beat_cuda"
    assert bands["A"]["freqs_match_profile"] is True
    assert report["source_model"] == "beat_cuda"
    assert report["dof_max"] == 23000


def test_dof_above_the_profile_guard_is_refused():
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0, n_dof=23001)
    report = hr.compute(_legacy(), {"A": a, "B": _bands(EXT)["B"]}, EXT)
    assert report["status"] == hr.HF_STATUS_BAND_REFUSED_DOF
    assert report["bands"][0]["status"] == hr.HF_STATUS_BAND_REFUSED_DOF
    assert "exceeds the profile dof_max" in report["bands"][0]["reason"]


def test_balloon_di_matches_the_existing_kernel():
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0, balloon=True)
    b = _resp(hp.EXT_BAND_B_FREQS_HZ, 80.0, 50.0, balloon=True)
    report = hr.compute(_legacy(), {"A": a, "B": b}, EXT)
    assert report["di_source"] == "balloon"
    assert len(report["di_db"]) == 8
    expected = di_from_balloon(a.spl_balloon_db[0], float(a.spl_h_db[0, 90]))
    assert report["di_db"][0]["di_db"] == pytest.approx(expected, abs=1e-12)
    assert report["di_db"][0]["status"] == "ok"


def test_profile_with_zero_balloon_points_reports_not_requested():
    rough = hp.rough_full_draft(4, 6, 6)
    report = hr.compute(_legacy(), _bands(rough), rough)
    assert report["di_source"] == "not_assessable"
    assert report["di_db"][0]["status"] == "not_requested"
    assert report["di_db"][0]["di_db"] is None


def test_above_cuton_fraction_uses_the_pinned_01_coefficient():
    report = hr.compute(_legacy(), _bands(EXT), EXT, throat_radius_m=0.0254)
    cuton = 3.8317 * 343.0 / (2.0 * math.pi * 0.0254)
    assert report["above_cuton_hz"] == pytest.approx(cuton, abs=1e-9)
    assert report["above_cuton_frac"] == pytest.approx(7.0 / 8.0, abs=1e-12)
    assert report["above_cuton_status"] == "ok"
    assert report["above_cuton_source"] == "argument"


def test_above_cuton_without_a_throat_radius_is_not_assessable():
    report = hr.compute(_legacy(), _bands(EXT), EXT)
    assert report["above_cuton_frac"] is None
    assert report["above_cuton_status"] == "not_assessable"
    assert report["above_cuton_source"] == "missing"


def test_single_stacked_response_has_no_ab_seam_or_per_band_dof():
    stacked = _resp(hp.EXT_FREQS_HZ, 80.0, 50.0, n_dof=12600)
    report = hr.compute(_legacy(), stacked, EXT)
    assert report["form"] == "single"
    assert report["status"] == hr.HF_STATUS_OK
    assert report["seam"]["ab"]["status"] == "not_assessable"
    assert "stacked response" in report["seam"]["ab"]["reason"]
    assert report["bands"][0]["n_dof"] is None
    assert report["bands"][1]["n_dof"] is None
    assert report["planes"]["h"]["rms_deg"] == pytest.approx(0.0, abs=1e-9)


def test_named_sequence_pairs_by_band_name_in_any_order():
    a = _resp(hp.EXT_BAND_A_FREQS_HZ, 80.0, 50.0)
    b = _resp(hp.EXT_BAND_B_FREQS_HZ, 80.0, 50.0)
    report = hr.compute(_legacy(), [("B", b), ("A", a)], EXT)
    assert report["form"] == "sequence_named"
    assert report["status"] == hr.HF_STATUS_OK
    assert report["stack"]["n_samples"] == 8


def test_mapping_value_must_be_a_response():
    with pytest.raises(ValueError, match="not a response-like object"):
        hr.compute(_legacy(), {"A": "response.npz", "B": None}, EXT)


def test_absent_hf_response_is_not_evaluated_not_zero():
    report = hr.compute(_legacy(), None, EXT)
    assert report["status"] == hr.HF_STATUS_NOT_EVALUATED
    for plane in ("h", "v"):
        assert report["planes"][plane]["status"] == hr.HF_STATUS_PLANE_UNMEASURED
        assert report["planes"][plane]["rms_deg"] is None
    assert report["material_failure"] is True
    assert all(b["status"] == hr.HF_STATUS_NOT_EVALUATED for b in report["bands"])


def test_frequency_mismatch_is_not_evaluated():
    short_a = _resp(hp.EXT_BAND_A_FREQS_HZ[:-1], 80.0, 50.0)
    report = hr.compute(_legacy(), {"A": short_a, "B": _bands(EXT)["B"]}, EXT)
    assert report["status"] == hr.HF_STATUS_NOT_EVALUATED
    a_band = report["bands"][0]
    assert a_band["status"] == hr.HF_STATUS_NOT_EVALUATED
    assert a_band["freqs_match_profile"] is False


def test_audit_profile_samples_include_the_three_offgrid_points():
    audit = hp.hf18k_audit_draft(7)
    report = hr.compute(_legacy(), _bands(audit), audit)
    freqs = report["stack"]["freqs_hz"]
    assert len(freqs) == 32
    for pinned in (8850.96, 11814.61, 15770.61):
        assert any(abs(f - pinned) < 1e-9 for f in freqs)
    assert report["planes"]["h"]["n_valid_bins"] == 32
    assert report["planes"]["h"]["rms_deg"] == pytest.approx(0.0, abs=1e-9)


def test_worst_status_rank_and_taxonomy():
    assert hr.worst_status([hr.HF_STATUS_OK]) == hr.HF_STATUS_OK
    assert hr.worst_status([hr.HF_STATUS_OK, hr.HF_STATUS_PLANE_UNMEASURED]) \
        == hr.HF_STATUS_PLANE_UNMEASURED
    assert hr.worst_status([hr.HF_STATUS_SEAM_FAIL, hr.HF_STATUS_SOLVE_FAILED]) \
        == hr.HF_STATUS_SOLVE_FAILED
    with pytest.raises(ValueError, match="unknown HF status"):
        hr.worst_status([hr.HF_STATUS_OK, "hf_made_up"])


def test_report_constants_are_pinned():
    assert hr.REPORT_ID == "hf_report_v1"
    assert hr.HF_RMS_LIMIT_DEG == 6.0
    assert hr.COLLAPSE_MARGIN_DEG == 10.0
    assert hr.CUTON_COEFFICIENT_01 == 3.8317


def test_report_is_strict_json_without_nan_or_inf():
    import json
    report = hr.compute(_legacy(), _bands(EXT), EXT, throat_radius_m=0.0254)
    text = json.dumps(report, allow_nan=False)
    assert "NaN" not in text and "Infinity" not in text
    assert json.loads(text)["report_id"] == "hf_report_v1"


def test_compute_requires_a_profile():
    with pytest.raises(TypeError):
        hr.compute(_legacy(), _bands(EXT), "hf18k_ext_draft")
