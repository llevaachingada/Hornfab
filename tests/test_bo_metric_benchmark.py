"""C6 offline benchmark utilities: slates, metrics, pilot decision (CPU, no torch)."""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.bo import metric_benchmark as mb


def _row(i, vec=None, comps=None, cost=0.0):
    v = np.array([0.1 + 0.01 * i, 0.2 + 0.005 * i]) if vec is None else np.asarray(vec)
    c = [0.1 * (j + 1) + 0.01 * i for j in range(6)] if comps is None else comps
    return {"physical_id": f"p{i}", "vector": v, "vector_digest": f"d{i}",
            "acoustic_components": c, "size_cost": cost,
            "created_utc": f"2026-12-10T00:{i // 60:02d}:{i % 60:02d}Z",
            "total": float(sum(c) + cost)}


def test_dedupe_drops_exact_duplicates_and_quarantines_conflicts():
    a = _row(0)
    dup = dict(a)
    conflict = dict(a, total=a["total"] + 1.0, acoustic_components=[x + 1 for x in a["components"]]
                   if "components" in a else [x + 1 for x in a["acoustic_components"]])
    conflict["vector_digest"] = a["vector_digest"]
    out, info = mb.dedupe_rows([a, dup, conflict, _row(1)])
    assert [r["physical_id"] for r in out] == ["p1"]
    assert "d0" in info["conflicts"] and "p0" in info["conflicts"]
    assert info["duplicates"] == ["d0"]
    out2, info2 = mb.dedupe_rows([a, dup, _row(1)])
    assert len(out2) == 2 and info2["duplicates"] == ["d0"] and info2["conflicts"] == []


def test_make_slates_forward_chronological_and_disjoint():
    rows = [_row(i) for i in range(100)]
    shuffled = list(reversed(rows))  # arbitrary input order must not define chronology
    slates = mb.make_slates(shuffled, slate_size=20, min_train=20, n_slates=3)
    assert len(slates) == 3
    seen_test = set()
    for s in slates:
        assert s["n_train"] == 20 + 20 * s["slate_index"]
        assert s["n_test"] == 20
        ids = {r["physical_id"] for r in s["test"]}
        assert not (ids & seen_test)
        seen_test |= ids
        assert s["train"][-1]["created_utc"] <= s["test"][0]["created_utc"]
        assert s["train"][-1]["physical_id"] != s["test"][0]["physical_id"]
    assert len(mb.make_slates(rows[:40], slate_size=20, min_train=20, n_slates=3)) == 1
    assert mb.make_slates(rows[:39], slate_size=20, min_train=20, n_slates=3) == []
    with pytest.raises(ValueError):
        mb.make_slates([{"physical_id": "x", "vector": np.array([0.1, 0.2])}],
                       slate_size=1, min_train=1, n_slates=1)


def test_slate_metrics_hand_computed():
    actual = [5.0, 4.0, 3.0, 2.0, 1.0]
    # scores rank index 1 first (actual 4), then index 0 (5), then 2,3,4
    scores = [0.8, 0.9, 0.7, 0.6, 0.5]
    m = mb.slate_metrics(actual=actual, scores=scores, k_values=(1, 2))
    assert m["best_at_1"] == pytest.approx(4.0)
    assert m["regret_at_1"] == pytest.approx(3.0)
    assert m["best_at_2"] == pytest.approx(4.0)
    assert m["top1_actual"] == pytest.approx(4.0)
    assert m["nonfinite_scores"] == 0
    # perfect ranking gives zero regret and Spearman 1
    perfect = mb.slate_metrics(actual=actual, scores=[-a for a in actual])
    assert perfect["regret_at_1"] == 0.0
    assert perfect["spearman_scores_vs_neg_actual"] == pytest.approx(1.0)
    # predicted/coverage metrics
    p = mb.slate_metrics(actual=actual, scores=scores, predicted=[4.5, 4.2, 3.1, 2.2, 1.1],
                         pred_sd=[0.5] * 5)
    assert p["mae_predicted_vs_actual"] == pytest.approx(
        np.mean([0.5, 0.2, 0.1, 0.2, 0.1]))
    assert p["interval_coverage_90"] == pytest.approx(1.0)
    assert p["interval_width_90_mean"] == pytest.approx(2 * 1.645 * 0.5)
    assert "latent" in p["interval_label"]


def _fake_slate(idx, *, scalar_top3, comp_top3, scalar_recall=0.8, comp_recall=0.8,
                n_train=160, n_test=30):
    return {
        "status": "ok", "slate_index": idx, "n_train": n_train, "n_test": n_test,
        "methods": {
            mb.SCALAR_METHOD: {"status": "ok", "n": n_test, "best_at_3": scalar_top3,
                               "top_decile_recall": scalar_recall, "regret_at_3": 0.5,
                               "fit_s": 1.0, "proposal_s": 0.2},
            mb.SIZE_AWARE_METHOD: {"status": "ok", "n": n_test, "best_at_3": comp_top3,
                                   "top_decile_recall": comp_recall, "regret_at_3": 0.4,
                                   "fit_s": 2.0, "proposal_s": 0.4},
            mb.ACOUSTIC_METHOD: {"status": "ok", "n": n_test},
        },
    }


def test_pilot_decision_not_tested_when_rows_or_slates_short():
    slates = [_fake_slate(i, scalar_top3=3.0, comp_top3=3.0, n_train=100)
              for i in range(3)]
    d = mb.pilot_decision(slates, training_rows_max=100)
    assert d["status"] == "NOT TESTED"
    assert any("training_rows_below_150" in r for r in d["reasons"])
    d2 = mb.pilot_decision(slates[:2], training_rows_max=160)
    assert d2["status"] == "NOT TESTED"
    small = [_fake_slate(i, scalar_top3=3.0, comp_top3=3.0, n_test=20) for i in range(3)]
    assert mb.pilot_decision(small, training_rows_max=160)["status"] == "NOT TESTED"


def test_pilot_decision_pass_and_hold_paths():
    slates = [_fake_slate(i, scalar_top3=3.0, comp_top3=3.0) for i in range(3)]
    d = mb.pilot_decision(slates, training_rows_max=160, independent_runs=2)
    assert d["status"] == "PASS_RESEARCH_ONLY"
    assert all(d["checks"].values())
    assert d["validation_level"] == "independent_run_level"
    assert "no production adoption" in d["promotion"]
    # correlated forward slates from a single run are labelled, not promoted as run-level
    corr = mb.pilot_decision(slates, training_rows_max=160, independent_runs=1)
    assert corr["status"] == "PASS_CORRELATED_SLATES_ONLY"
    assert corr["validation_level"] == "correlated_forward_slates_single_run"
    assert corr["independent_run_level_validated"] is False
    # explicit tie on median paired regret requires a secondary benefit
    tied = [_fake_slate(i, scalar_top3=3.0, comp_top3=3.0) for i in range(3)]
    for s in tied:
        s["methods"][mb.SIZE_AWARE_METHOD]["regret_at_3"] = \
            s["methods"][mb.SCALAR_METHOD]["regret_at_3"]
    no_sec = mb.pilot_decision(tied, training_rows_max=160, independent_runs=2,
                               secondary_benefit=False)
    assert no_sec["checks"]["median_paired_regret_improvement_or_tie_secondary"] is False
    with_sec = mb.pilot_decision(tied, training_rows_max=160, independent_runs=2,
                                 secondary_benefit=True)
    assert with_sec["checks"]["median_paired_regret_improvement_or_tie_secondary"] is True
    # composite worse on 2 of 3 slates -> HOLD
    worse = [_fake_slate(0, scalar_top3=3.0, comp_top3=3.5),
             _fake_slate(1, scalar_top3=3.0, comp_top3=3.4),
             _fake_slate(2, scalar_top3=3.0, comp_top3=3.0)]
    d2 = mb.pilot_decision(worse, training_rows_max=160)
    assert d2["status"] == "HOLD"
    assert d2["checks"]["composite_top3_no_worse_at_least_2_of_3"] is False
    # catastrophic top-decile recall regression -> HOLD
    recall = [_fake_slate(i, scalar_top3=3.0, comp_top3=3.0, scalar_recall=0.9,
                          comp_recall=0.5) for i in range(3)]
    d3 = mb.pilot_decision(recall, training_rows_max=160)
    assert d3["status"] == "HOLD"
    assert d3["checks"]["top_decile_recall_no_catastrophic_regression"] is False


def test_aggregate_results_means_medians():
    slates = [_fake_slate(0, scalar_top3=3.0, comp_top3=3.0),
              _fake_slate(1, scalar_top3=4.0, comp_top3=3.0)]
    agg = mb.aggregate_results(slates)
    assert agg["slates"] == 2
    sc = agg["methods"][mb.SCALAR_METHOD]
    assert sc["n_ok"] == 2
    assert sc["best_at_3"]["mean"] == pytest.approx(3.5)
    assert sc["best_at_3"]["median"] == pytest.approx(3.5)
    assert agg["methods"][mb.SIZE_AWARE_METHOD]["best_at_3"]["mean"] == pytest.approx(3.0)
