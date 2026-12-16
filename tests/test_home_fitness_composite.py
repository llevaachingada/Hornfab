"""C4 Home fitness composite adapter: canonical term extraction and eligibility (CPU)."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.metrics import home_measurement as hm
from hornlab_search.search import home_fitness as hf
from hornlab_search.search import home_fitness_composite as hfc
from tests.test_home_fitness import ANGLES, FREQS, _plane, _resp

F12 = np.unique(np.concatenate([FREQS, np.geomspace(8000.0, hf.BAND_HI_12K7_HZ, 6)]))


def _terms(h_widths=80.0, v_widths=50.0, *, fitness_id=hf.FITNESS_ID, size=0.25, freqs=FREQS,
           re_z=1.0):
    resp = _resp(h_widths, v_widths, re_z=re_z, freqs=freqs)
    fit, terms = hf.home_w1_fitness(resp, size, fitness_id=fitness_id)
    return fit, terms, resp


def test_both_variants_extract_canonical_uncapped_components():
    for fid, freqs in ((hf.FITNESS_ID, FREQS), (hf.FITNESS_ID_12K7, F12)):
        fit, terms, resp = _terms(80.0, 50.0, fitness_id=fid, size=0.25, freqs=freqs)
        row = hfc.extract_home_fitness_components(terms, fitness_id=fid, evaluator_f=fit,
                                                 size_cost=0.25)
        assert row.ok, row.reason
        assert row.fitness_id == fid
        assert row.w1_profile_id == hm.measurement_profile_id(hf.POLICIES[fid])
        assert row.components == pytest.approx(
            (terms["fit_A1"], terms["fit_load"] / 3.0, terms["fit_angle_miss"]), abs=1e-12)
        assert row.acoustic_sum == pytest.approx(sum(row.components), abs=1e-12)
        assert row.fit_raw == pytest.approx(sum(row.components) + 0.25, abs=1e-9)
        assert row.fit_capped == pytest.approx(fit, abs=1e-12)
        assert row.saturated is False and row.training_eligible is True
        assert row.component_names == ("A1", "LOAD_div3", "MISS")


def test_cap_saturates_but_keeps_uncapped_components_trainable():
    fit, terms, _ = _terms(size=10_000.0)
    assert fit == hf.FITNESS_CAP and terms["fit_saturated"] is True
    row = hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID, evaluator_f=fit)
    assert row.ok
    assert row.fit_raw > hf.FITNESS_CAP
    assert row.fit_capped == hf.FITNESS_CAP
    assert row.saturated is True
    assert row.training_eligible is True
    assert sum(row.components) + row.fit_size == pytest.approx(row.fit_raw, abs=1e-9)


def test_missing_impedance_scoring_zero_load_is_refused():
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0, re_z=0.35), 0.0)
    assert terms["fit_load_status"] == hm.STATUS_VALID
    resp = _resp(80.0, 50.0)
    resp.z_throat = None
    fit2, terms2 = hf.home_w1_fitness(resp, 0.0)
    assert terms2["fit_load"] == 0.0  # numerically zero ...
    assert terms2["fit_load_status"] != hm.STATUS_VALID  # ... but not supported
    row = hfc.extract_home_fitness_components(terms2, fitness_id=hf.FITNESS_ID, evaluator_f=fit2)
    assert not row.ok and row.reason == hfc.REASON_LOAD_UNSUPPORTED


def test_missing_size_support_is_refused_even_when_numeric_zero():
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0), 0.0)
    assert terms["fit_size"] == 0.0 and terms["fit_size_status"] == hm.STATUS_VALID
    broken = dict(terms, fit_size_status=hm.STATUS_MISSING)
    row = hfc.extract_home_fitness_components(broken, fitness_id=hf.FITNESS_ID, evaluator_f=fit)
    assert not row.ok and row.reason == hfc.REASON_SIZE_UNSUPPORTED
    missing_key = {k: v for k, v in terms.items() if k != "fit_size_status"}
    row2 = hfc.extract_home_fitness_components(missing_key, fitness_id=hf.FITNESS_ID)
    assert row2.reason == hfc.REASON_MISSING_TERM


def test_asymmetric_beams_and_angle_miss_are_separate_components():
    fit, terms, _ = _terms(80.0, 60.0)
    row = hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID, evaluator_f=fit)
    assert row.ok
    assert row.components[0] == pytest.approx(0.0, abs=1e-6)  # constant H/V wobble zero
    assert row.components[2] > 0.0  # V outside 45-55 window charges MISS
    assert row.components[1] == pytest.approx(0.0, abs=1e-12)


def test_constant_47_equals_constant_50_and_wandering_45_55_is_worse():
    fit47, t47, _ = _terms(80.0, 47.0)
    fit50, t50, _ = _terms(80.0, 50.0)
    assert fit47 == pytest.approx(fit50, abs=1e-9)
    row47 = hfc.extract_home_fitness_components(t47, fitness_id=hf.FITNESS_ID)
    row50 = hfc.extract_home_fitness_components(t50, fitness_id=hf.FITNESS_ID)
    assert row47.components == pytest.approx(row50.components, abs=1e-9)
    wander = np.where(np.arange(len(FREQS)) % 2 == 0, 45.0, 55.0)
    fit_w, t_w, _ = _terms(80.0, wander)
    row_w = hfc.extract_home_fitness_components(t_w, fitness_id=hf.FITNESS_ID)
    assert row_w.ok and row_w.components[0] > row50.components[0] + 0.3
    # 45-55 wandering sits inside the window, so its miss is zero; wobble carries the penalty
    assert row_w.components[2] == pytest.approx(0.0, abs=1e-12)


def test_unsupported_hf_for_12k7_is_refused_not_extrapolated():
    fit, terms = hf.home_w1_fitness(_resp(80.0, 50.0, freqs=FREQS), 0.0,
                                    fitness_id=hf.FITNESS_ID_12K7)
    assert fit == hf.UNMEASURED_FITNESS
    row = hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID_12K7,
                                              evaluator_f=fit)
    assert not row.ok and row.reason in (hfc.REASON_W1_UNMEASURED, hfc.REASON_UNMEASURED)


def test_score_id_mismatch_and_foreign_scores_refused():
    fit, terms, _ = _terms(fitness_id=hf.FITNESS_ID)
    row = hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID_12K7)
    assert not row.ok and row.reason == hfc.REASON_SCORE_ID_MISMATCH
    plain_j = {"total": 3.2, "penalty": 0.0, "load": 0.2}
    r2 = hfc.extract_home_fitness_components(plain_j, fitness_id=hf.FITNESS_ID)
    assert r2.reason == hfc.REASON_UNSUPPORTED_SCORE
    speaker = dict(terms, speaker_value=12.0, speaker_score_id="speaker")
    r3 = hfc.extract_home_fitness_components(speaker, fitness_id=hf.FITNESS_ID)
    assert r3.reason == hfc.REASON_UNSUPPORTED_SCORE
    r4 = hfc.extract_home_fitness_components(terms, fitness_id="nope")
    assert r4.reason == hfc.REASON_UNKNOWN_FITNESS


def test_parity_and_evaluator_f_failures_are_refused():
    fit, terms, _ = _terms()
    bad = dict(terms, fit_A1=terms["fit_A1"] + 1.0)
    assert (hfc.extract_home_fitness_components(bad, fitness_id=hf.FITNESS_ID).reason
            == hfc.REASON_RAW_PARITY)
    assert (hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID,
                                                evaluator_f=fit + 1.0).reason
            == hfc.REASON_EVALUATOR_F)
    bad_flag = dict(terms, fit_saturated=True)
    assert (hfc.extract_home_fitness_components(bad_flag, fitness_id=hf.FITNESS_ID).reason
            == hfc.REASON_SATURATION_FLAG)
    nonfinite = dict(terms, fit_angle_miss=float("nan"))
    assert (hfc.extract_home_fitness_components(nonfinite, fitness_id=hf.FITNESS_ID).reason
            == hfc.REASON_NONFINITE)
    assert (hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID,
                                                size_cost=1.0).reason
            == hfc.REASON_SIZE_MISMATCH)


def test_canonical_replay_and_evaluation_row_adapter():
    fit, terms, resp = _terms(size=0.75)
    row = hfc.extract_from_response(resp, fitness_id=hf.FITNESS_ID, size_penalty=0.75,
                                    stored_terms=terms, observation_id="d1")
    assert row.ok
    direct = hfc.extract_home_fitness_components(terms, fitness_id=hf.FITNESS_ID,
                                                 evaluator_f=fit, size_cost=0.75)
    assert row.components == pytest.approx(direct.components, abs=1e-12)
    # a stored row that disagrees with canonical replay is refused
    bad = dict(terms, fit_A1=terms["fit_A1"] + 0.5)
    assert (hfc.extract_from_response(resp, fitness_id=hf.FITNESS_ID, size_penalty=0.75,
                                      stored_terms=bad).reason == hfc.REASON_COMPONENT)
    # evaluator row adapter and cached/verify exclusion
    ev = {"terms": terms, "objective": fit, "cached": True, "mode": "screen"}
    row_ev = hfc.extract_home_fitness_evaluation(ev, fitness_id=hf.FITNESS_ID,
                                                 observation_id="d2")
    assert row_ev.ok and row_ev.training_eligible is False
    assert "cached_row" in row_ev.exclusion_reasons
    verify = {"terms": terms, "objective": fit, "mode": "verify"}
    row_v = hfc.extract_home_fitness_evaluation(verify, fitness_id=hf.FITNESS_ID)
    assert row_v.ok and "verify_row" in row_v.exclusion_reasons


def test_measurement_identity_covers_fitness_w1_and_bands():
    a = hfc.measurement_identity(fitness_id=hf.FITNESS_ID, source="s", fidelity="screen",
                                 band="700-8000", config_hash="c", encoding_hash="e",
                                 size_policy_id="p", soft_penalty={"weight": 1.0, "tolerance": 0.05})
    b = hfc.measurement_identity(fitness_id=hf.FITNESS_ID_12K7, source="s", fidelity="screen",
                                 band="700-8000", config_hash="c", encoding_hash="e",
                                 size_policy_id="p", soft_penalty={"weight": 1.0, "tolerance": 0.05})
    assert a["identity_hash"] != b["identity_hash"]
    assert a["w1_profile_id"] != b["w1_profile_id"]
    assert a["payload"]["fitness_cap"] == 500.0
    assert a["payload"]["unmeasured_fitness"] == 700.0
    assert a["payload"]["bands"]["h"] == [900.0, 8000.0]
    assert b["payload"]["bands"]["h"][1] == hf.BAND_HI_12K7_HZ
    c = hfc.measurement_identity(fitness_id=hf.FITNESS_ID, source="s", fidelity="screen",
                                 band="700-8000", config_hash="c", encoding_hash="e",
                                 size_policy_id="p", soft_penalty={"weight": 2.0, "tolerance": 0.05})
    assert c["identity_hash"] != a["identity_hash"]
