"""A1/A2 support and failure-ordering fixtures for the opt-in ``home_w1_v1`` fitness.

The saved-response replay keeps a literal copy of the pre-A1 formulas and asserts that
the additive support keys leave the fitness and every pre-existing term numerically
identical.  ``runs/`` is a local archive, so only the replay test is gated on its
presence (the same convention as ``tests/test_brief_truth_replay.py``); every synthetic
fixture runs in the normal offline suite.

Nothing here changes ``home_w1_v1`` semantics, registers an objective version or ranks
F against native v11 J.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.metrics import home_measurement as hm
from hornlab_search.objective import PENALTY_FAILED, PENALTY_INVALID
from hornlab_search.search import fitness_transform as ft
from hornlab_search.search import home_fitness as hf
from hornlab_search.search import outcomes
from hornlab_search.search.evaluate import KIND_INVALID, KIND_SOLVE, _failure_penalty
from hornlab_search.types import Evaluation

ANGLES = np.arange(-90.0, 90.0 + 1e-9, 2.5)
FREQS = np.geomspace(300.0, 8000.0, 24)


def _plane(widths_deg) -> np.ndarray:
    """Parabolic-in-dB beam: exactly -6 dB at +/- width/2 at each frequency."""
    half = np.asarray(widths_deg, dtype=float)[:, None] / 2.0
    return 90.0 - 6.0 * (ANGLES[None, :] / half) ** 2


def _resp(h_widths, v_widths, re_z=1.0, freqs=FREQS, z_throat="default"):
    n = len(freqs)
    h = np.broadcast_to(np.asarray(h_widths, dtype=float), (n,)) if np.ndim(h_widths) == 0 else h_widths
    v = np.broadcast_to(np.asarray(v_widths, dtype=float), (n,)) if np.ndim(v_widths) == 0 else v_widths
    if isinstance(z_throat, str) and z_throat == "default":
        z_throat = np.full(n, re_z, dtype=complex)
    return SimpleNamespace(freqs_hz=np.asarray(freqs), h_angles_deg=ANGLES, v_angles_deg=ANGLES,
                           spl_h_db=_plane(h), spl_v_db=_plane(v), z_throat=z_throat)


# ---------------------------------------------------------------- frozen pre-A1 copy

_OLD_LOAD_BAND_HZ = (900.0, 5600.0)
_OLD_LOAD_THRESHOLD = 0.5
_OLD_LOAD_SCALE = 0.15
_OLD_FITNESS_ID = "home_w1_v1"
_OLD_FITNESS_CAP = 500.0
_OLD_UNMEASURED_FITNESS = 700.0
_OLD_RMS_SCALE_DEG = 3.0
_OLD_MISS_SCALE_DEG = 5.0
_OLD_MISS_WEIGHT = 2.0
_OLD_LOAD_WEIGHT = 1.0 / 3.0


def _old_finite(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _old_load_deficit(freqs_hz, z_throat):
    """Byte-for-byte copy of the pre-A1 ``home_fitness.load_deficit``."""
    if z_throat is None:
        return 0.0, None
    f = np.asarray(freqs_hz, dtype=float)
    re = np.real(np.asarray(z_throat))
    band = (f >= _OLD_LOAD_BAND_HZ[0]) & (f <= _OLD_LOAD_BAND_HZ[1]) & np.isfinite(re)
    if not band.any():
        return 0.0, None
    d = np.clip(_OLD_LOAD_THRESHOLD - re[band], 0.0, None)
    value = (0.6 * math.sqrt(float(np.mean(d * d))) + 0.4 * float(d.max())) / _OLD_LOAD_SCALE
    return float(value), float(re[band].min())


def _old_home_w1_fitness(resp, size_penalty: float = 0.0) -> tuple[float, dict]:
    """Byte-for-byte copy of the pre-A1 ``home_fitness.home_w1_fitness``."""
    m = hm.measure_home(h_freqs_hz=resp.freqs_hz, h_angles_deg=resp.h_angles_deg, h_spl_db=resp.spl_h_db,
                        v_freqs_hz=resp.freqs_hz, v_angles_deg=resp.v_angles_deg, v_spl_db=resp.spl_v_db,
                        policy=hm.HOME_POLICY_V1)
    terms: dict = {"fitness_id": _OLD_FITNESS_ID, "w1_profile_id": m.policy_id,
                   "w1_status": m.status}
    for name, plane in (("h", m.h), ("v", m.v)):
        terms[f"w1_{name}_status"] = plane.status
        terms[f"w1_{name}_mean_deg"] = _old_finite(plane.mean.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_rms_deg"] = _old_finite(plane.rms.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_miss_deg"] = _old_finite(plane.miss.value) if plane.status == hm.STATUS_VALID else None
    size = _old_finite(size_penalty) or 0.0
    key = hm.measurement_order_key(m)
    if key.worst_plane_rms_deg is None:
        terms.update({"fit_raw": _OLD_UNMEASURED_FITNESS, "fit_saturated": False, "fit_size": size,
                      "fit_reason": key.reason or m.reason})
        return _OLD_UNMEASURED_FITNESS, terms
    worst, sym = float(key.worst_plane_rms_deg), float(key.symmetric_rms_deg)
    a1 = 0.5 * worst / _OLD_RMS_SCALE_DEG + 0.5 * sym / _OLD_RMS_SCALE_DEG
    miss_h = terms["w1_h_miss_deg"] or 0.0
    miss_v = terms["w1_v_miss_deg"] or 0.0
    miss = _OLD_MISS_WEIGHT * ((miss_h / _OLD_MISS_SCALE_DEG) ** 2 + (miss_v / _OLD_MISS_SCALE_DEG) ** 2)
    load, min_re = _old_load_deficit(resp.freqs_hz, getattr(resp, "z_throat", None))
    raw = a1 + _OLD_LOAD_WEIGHT * load + miss + size
    fit = min(raw, _OLD_FITNESS_CAP)
    terms.update({"w1_worst_rms_deg": worst, "w1_sym_rms_deg": sym, "fit_A1": a1,
                  "fit_load": load, "fit_min_re_z": min_re, "fit_angle_miss": miss, "fit_size": size,
                  "fit_raw": raw, "fit_saturated": raw > _OLD_FITNESS_CAP})
    return float(fit), terms


def _assert_pre_existing_terms_equal(old: dict, new: dict) -> None:
    for key, old_value in old.items():
        assert key in new, f"pre-existing term {key!r} disappeared"
        new_value = new[key]
        if isinstance(old_value, float):
            assert isinstance(new_value, (int, float)) and not isinstance(new_value, bool)
            assert new_value == old_value, f"{key!r} drifted: {old_value!r} -> {new_value!r}"
        else:
            assert new_value == old_value, f"{key!r} drifted: {old_value!r} -> {new_value!r}"


# ---------------------------------------------------------------- typed load support

def test_support_missing_impedance_is_typed_not_a_zero_support():
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0, z_throat=None))
    assert terms["fit_load_status"] == hm.STATUS_MISSING
    assert terms["fit_load_n_band"] == 0
    assert terms["fit_load_n_finite"] == 0
    assert terms["fit_load_min_re_z"] is None
    assert terms["fit_load_support_reason"]
    # Numeric fallback is still the frozen home_w1_v1 value; it is not evidence of support.
    assert terms["fit_load"] == 0.0
    assert terms["fit_min_re_z"] is None
    old_fit, old_terms = _old_home_w1_fitness(_resp(80.0, 50.0, z_throat=None))
    assert fit == old_fit
    _assert_pre_existing_terms_equal(old_terms, terms)


def test_support_no_in_band_bins_is_unsupported():
    freqs = np.array([100.0, 200.0, 300.0, 400.0])
    support = hm.fit_input_support(freqs, np.ones(freqs.size, dtype=complex), 0.0,
                                   band_lo_hz=900.0, band_hi_hz=5600.0)
    assert support.load_status == hm.STATUS_UNSUPPORTED
    assert support.load_n_band_bins == 0
    assert support.load_n_finite == 0
    assert support.load_min_re_z is None
    assert "no stored frequency bin" in support.load_reason


def test_support_partial_nan_is_unsupported_not_a_zero_deficit():
    resp = _resp(80.0, 50.0)
    band = (resp.freqs_hz >= 900.0) & (resp.freqs_hz <= 5600.0)
    idx = np.flatnonzero(band)[:2]
    resp.z_throat = np.asarray(resp.z_throat).copy()
    resp.z_throat[idx] = np.nan + 1j * 0.0

    fit, terms = hf.home_w1_fitness(resp)
    n_band = int(band.sum())
    assert terms["fit_load_status"] == hm.STATUS_UNSUPPORTED
    assert terms["fit_load_n_band"] == n_band
    assert terms["fit_load_n_finite"] == n_band - idx.size
    assert "non-finite" in terms["fit_load_support_reason"]
    assert terms["fit_load_min_re_z"] == terms["fit_min_re_z"]
    old_fit, old_terms = _old_home_w1_fitness(resp)
    assert fit == old_fit
    _assert_pre_existing_terms_equal(old_terms, terms)
    assert terms["fit_min_re_z"] == old_terms["fit_min_re_z"]


def test_support_all_nan_impedance_is_unsupported():
    resp = _resp(80.0, 50.0)
    resp.z_throat = np.full(resp.freqs_hz.size, np.nan + 0j, dtype=complex)
    fit, terms = hf.home_w1_fitness(resp)
    assert terms["fit_load_status"] == hm.STATUS_UNSUPPORTED
    assert terms["fit_load_n_finite"] == 0
    assert terms["fit_load_min_re_z"] is None
    assert terms["fit_min_re_z"] is None
    assert terms["fit_load"] == 0.0
    old_fit, old_terms = _old_home_w1_fitness(resp)
    assert fit == old_fit
    _assert_pre_existing_terms_equal(old_terms, terms)


def test_support_full_finite_impedance_is_valid_and_min_re_matches():
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0, re_z=0.35))
    n_band = int(((FREQS >= 900.0) & (FREQS <= 5600.0)).sum())
    assert terms["fit_load_status"] == hm.STATUS_VALID
    assert terms["fit_load_n_band"] == terms["fit_load_n_finite"] == n_band
    assert terms["fit_load_support_reason"] == ""
    assert terms["fit_load_min_re_z"] == pytest.approx(0.35, abs=1e-12)
    assert terms["fit_min_re_z"] == pytest.approx(0.35, abs=1e-12)
    assert terms["fit_load"] == pytest.approx(1.0, abs=1e-12)
    assert fit == pytest.approx(1.0 / 3.0, abs=1e-12)


def test_support_shape_mismatch_is_failed_and_does_not_raise():
    support = hm.fit_input_support(np.array([900.0, 1000.0, 2000.0]),
                                   np.ones(2, dtype=complex), 0.0,
                                   band_lo_hz=900.0, band_hi_hz=5600.0)
    assert support.load_status == hm.STATUS_FAILED
    assert support.load_n_band_bins == 0
    assert support.load_min_re_z is None
    assert "equal length" in support.load_reason


def test_support_non_numeric_impedance_is_failed_not_raised():
    for bad in (["a", "b"], {"x": 1}):
        support = hm.fit_input_support(np.array([900.0, 1000.0]), bad, 0.0,
                                       band_lo_hz=900.0, band_hi_hz=5600.0)
        assert support.load_status == hm.STATUS_FAILED
        assert support.load_n_band_bins == 0
        assert support.load_min_re_z is None
        assert "not numeric" in support.load_reason


def test_support_rejects_an_invalid_band_argument():
    with pytest.raises(ValueError):
        hm.fit_input_support(FREQS, np.ones(FREQS.size, dtype=complex), 0.0,
                             band_lo_hz=5600.0, band_hi_hz=900.0)


# ---------------------------------------------------------------- typed size support

def test_size_penalty_nonfinite_is_typed_and_still_zero():
    for bad in (float("nan"), float("inf"), float("-inf")):
        fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=bad)
        assert terms["fit_size_status"] == hm.STATUS_FAILED
        assert terms["fit_size"] == 0.0
        assert "non-finite" in terms["fit_size_support_reason"]
        old_fit, old_terms = _old_home_w1_fitness(_resp(80.0, 50.0), size_penalty=bad)
        assert fit == old_fit
        _assert_pre_existing_terms_equal(old_terms, terms)


def test_size_penalty_missing_and_finite_are_typed():
    _, missing = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=None)
    assert missing["fit_size_status"] == hm.STATUS_MISSING
    assert missing["fit_size"] == 0.0
    _, finite = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=0.25)
    assert finite["fit_size_status"] == hm.STATUS_VALID
    assert finite["fit_size"] == pytest.approx(0.25, abs=1e-12)


# ---------------------------------------------------------------- failure ordering

def test_failure_order_is_cap_unmeasured_then_evaluator_penalty():
    assert hf.FITNESS_CAP == 500.0
    assert hf.UNMEASURED_FITNESS == 700.0
    assert PENALTY_FAILED == PENALTY_INVALID == 1000.0
    assert hf.FITNESS_CAP < hf.UNMEASURED_FITNESS < PENALTY_FAILED

    capped, capped_terms = hf.home_w1_fitness(_resp(80.0, 50.0), size_penalty=10_000.0)
    assert capped == hf.FITNESS_CAP
    assert capped_terms["fit_raw"] > hf.FITNESS_CAP
    assert capped_terms["fit_saturated"] is True

    short = np.geomspace(300.0, 1200.0, 6)
    unmeasured, unmeasured_terms = hf.home_w1_fitness(_resp(80.0, 50.0, freqs=short))
    assert unmeasured == hf.UNMEASURED_FITNESS
    assert unmeasured_terms["fit_raw"] == hf.UNMEASURED_FITNESS

    assert _failure_penalty(KIND_INVALID, None, None) == PENALTY_INVALID
    assert _failure_penalty(KIND_SOLVE, None, None) == PENALTY_FAILED


def test_unmeasured_row_keeps_700_even_with_a_load_deficit():
    short = np.geomspace(300.0, 1200.0, 6)
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0, re_z=0.2, freqs=short))
    assert fit == hf.UNMEASURED_FITNESS
    assert "fit_load" not in terms          # the load term is never added to an unmeasured row
    assert terms["fit_load_status"] == hm.STATUS_VALID
    assert terms["fit_load_min_re_z"] == pytest.approx(0.2, abs=1e-12)


def _evaluation(error: str = "", terms: dict | None = None) -> Evaluation:
    return Evaluation(design_hash="0123456789ab", design=None, mesh_hash="", solve_hash="",
                      objective=0.0, terms=dict(terms or {}), metrics=None, mesh=None,
                      outcome=None, error=error)


def test_invalid_geometry_and_solver_failures_are_not_complete_rows():
    geometry = outcomes.classify(_evaluation("invalid_geometry: mouth is inverted"))
    assert geometry.category == outcomes.CATEGORY_GEOMETRY
    assert geometry.complete is False
    assert geometry.deterministic_refusal is True

    solve = outcomes.classify(_evaluation("solve_failed: backend returned no response"))
    assert solve.category == outcomes.CATEGORY_TRANSIENT
    assert solve.complete is False
    assert solve.retry_same_candidate is True


def test_unmeasured_gate_is_not_a_complete_score_but_measured_gate_is():
    unmeasured = outcomes.classify(_evaluation("", {"gate_failed": True}))
    assert unmeasured.category == outcomes.CATEGORY_METRIC
    assert unmeasured.complete is False

    measured = outcomes.classify(_evaluation("", {"gate_failed": True, "gate_measured": True}))
    assert measured.category == outcomes.CATEGORY_MEASURED_GATE
    assert measured.complete is True


def test_unmeasured_home_row_is_not_admitted_or_promotable():
    short = np.geomspace(300.0, 1200.0, 6)
    home = hm.measure_home(
        h_freqs_hz=short, h_angles_deg=ANGLES, h_spl_db=_plane(np.full(short.size, 80.0)),
        v_freqs_hz=short, v_angles_deg=ANGLES, v_spl_db=_plane(np.full(short.size, 50.0)),
        policy=hm.HOME_POLICY_V1,
    )
    assert home.status == hm.STATUS_UNSUPPORTED
    admission = ft.admit_home_measurement(home, size_ok=True, fidelity_ok=True)
    assert admission.status == "refused"
    assert admission.admitted is False
    with pytest.raises(ValueError):
        hm.measurement_order_key(home).sort_key()


# ---------------------------------------------------------------- A2 labels

def test_terms_keep_fitness_identity_and_never_impersonate_j_v11():
    _, terms = hf.home_w1_fitness(_resp(80.0, 50.0))
    assert terms["fitness_id"] == hf.FITNESS_ID == "home_w1_v1"
    assert terms["w1_profile_id"] == hm.measurement_profile_id(hm.HOME_POLICY_V1)
    assert "J_v11" not in terms          # the evaluator owns the native-v11 label

    native_j = 1234.5
    merged = {**{"J_acoustic": native_j, "J_v11": native_j}, **terms, "J_v11": float(native_j)}
    assert merged["J_v11"] == native_j
    assert merged["fitness_id"] == "home_w1_v1"
    assert merged["fit_raw"] != merged["J_v11"]

    _, unmeasured = hf.home_w1_fitness(_resp(80.0, 50.0, freqs=np.geomspace(300.0, 1200.0, 6)))
    assert unmeasured["fitness_id"] == "home_w1_v1"
    assert "J_v11" not in unmeasured


# ---------------------------------------------------------------- saved-response replay

#: The real 2026-12-11 P1 / neck-screen cohort: five multi-row runs plus the twelve
#: single-row neck runs. 127 responses were stored when this was written; the multi-row runs then
#: continued overnight (669 on 2026-12-22). Every stored response is replayed; 127 is the floor.
_COHORT_RUNS = (
    "20261211T002017Z-screen-ad8ae2",
    "20261211T003653Z-screen-b5551e",
    "20261211T011003Z-screen-24eb2d",
    "20261211T013215Z-screen-07c25c",
    "20261211T013344Z-screen-8a646a",
    "20261211T013521Z-screen-31309e",
    "20261211T013703Z-screen-65dd69",
    "20261211T013856Z-screen-e2a689",
    "20261211T014048Z-screen-d921a8",
    "20261211T014213Z-screen-b75ba6",
    "20261211T014352Z-screen-2709d2",
    "20261211T014532Z-screen-d67d15",
    "20261211T014717Z-screen-23be51",
    "20261211T014902Z-screen-5e0490",
    "20261211T015045Z-screen-5467b1",
    "20261211T015220Z-screen-0b19f9",
    "20261211T022459Z-screen-c0ec91",
)
_RUNS_ROOT = Path(__file__).resolve().parents[1] / "runs"
_COHORT_RESPONSES = tuple(
    path
    for run in _COHORT_RUNS
    for path in sorted((_RUNS_ROOT / run).glob("designs/*/response.npz"))
)


def _recorded_terms(run: str) -> dict[str, dict]:
    path = _RUNS_ROOT / run / "search.ndjson"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    return {str(row["design_hash"]): (row.get("terms") or {}) for row in rows}


@pytest.mark.skipif(not _COHORT_RESPONSES,
                    reason="requires the local 2026-12-11 campaign responses (runs/ is not in the checkout)")
def test_replay_equality_on_all_saved_cohort_responses():
    assert len(_COHORT_RESPONSES) >= 127
    recorded = {run: _recorded_terms(run) for run in _COHORT_RUNS}
    checked_fitness_rows = 0
    for path in _COHORT_RESPONSES:
        run = path.parents[2].name
        design_hash = path.parent.name
        with np.load(path, allow_pickle=False) as npz:
            freqs = np.asarray(npz["freqs_hz"], dtype=float)
            resp = SimpleNamespace(
                freqs_hz=freqs,
                h_angles_deg=np.asarray(npz["h_angles_deg"]),
                v_angles_deg=np.asarray(npz["v_angles_deg"]),
                spl_h_db=np.asarray(npz["spl_h_db"]),
                spl_v_db=np.asarray(npz["spl_v_db"]),
                z_throat=np.asarray(npz["z_throat"]),
            )
        row_terms = recorded[run][design_hash]
        size_penalty = row_terms.get("size_penalty", 0.0)
        old_fit, old_terms = _old_home_w1_fitness(resp, size_penalty=size_penalty)
        new_fit, new_terms = hf.home_w1_fitness(resp, size_penalty=size_penalty)

        assert new_fit == old_fit, f"{run}/{design_hash}: fitness drifted"
        _assert_pre_existing_terms_equal(old_terms, new_terms)
        assert new_terms["fit_load_status"] == hm.STATUS_VALID
        assert new_terms["fit_load_n_band"] == new_terms["fit_load_n_finite"] == 15
        assert new_terms["fit_load_support_reason"] == ""
        assert new_terms["fit_load_min_re_z"] == new_terms["fit_min_re_z"]

        if row_terms.get("fitness_id"):
            checked_fitness_rows += 1
            assert row_terms["fitness_id"] == hf.FITNESS_ID
            assert row_terms["fit_load"] == new_terms["fit_load"]
            assert row_terms["fit_size"] == new_terms["fit_size"]
            assert row_terms["fit_raw"] == pytest.approx(new_terms["fit_raw"], rel=0.0, abs=1e-12)
            assert "J_v11" in row_terms
            assert np.isfinite(row_terms["J_v11"])
    assert checked_fitness_rows >= 85  # 485 on 2026-12-22, see _COHORT_RUNS
