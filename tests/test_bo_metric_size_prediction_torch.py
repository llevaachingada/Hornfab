"""C8 torch tests: 7-output acoustic+utilization GP, per-sample nonlinear penalty, acquisition."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("gpytorch")
pytest.importorskip("botorch")
pytest.importorskip("linear_operator")

from hornlab_search.bo import metric_size_prediction as sp  # noqa: E402
from hornlab_search.bo.metric_objective import evaluate_metric_candidates  # noqa: E402

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _rows(n=30, seed=1, offset=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        v = rng.uniform(0.0, 1.0, 2)
        u = max(0.5, 0.85 + 0.45 * v[0] + 0.1 * rng.normal())
        comps = [0.2 + 0.3 * v[0] + 0.1 * v[1] + 0.02 * j for j in range(6)]
        rows.append({
            "physical_id": f"o{offset}-{i}", "vector": v, "vector_digest": f"v{offset}-{i}",
            "acoustic_components": comps, "size_utilization": float(u),
            "width_mm": 500.0 * u, "height_mm": 400.0 * (0.9 + 0.2 * v[1]),
            "depth_mm": 300.0 * u, "size_cost": 0.0,
            "total": float(sum(comps)), "soft_penalty": SOFT,
            "created_utc": f"2026-12-10T00:{i // 60:02d}:{i % 60:02d}Z"})
    return rows


def _data(n=16, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.uniform(0.05, 0.95, (n, 2))
    Y = np.column_stack([0.15 + 0.2 * X[:, 0] + 0.1 * X[:, 1] + 0.02 * j for j in range(6)])
    u = 0.85 + 0.5 * X[:, 0] + 0.1 * X[:, 1]
    return X, Y, u


def test_objective_applies_penalty_per_sample_not_at_posterior_mean():
    import torch
    obj = sp.PredictedSizeCompositeObjective(SOFT)
    # two samples at q=1: acoustic sum 1.0; utilization either 0.5 (0 penalty) or 1.5 (100)
    samples = torch.tensor([[[0.1, 0.1, 0.1, 0.1, 0.1, 0.5, 0.5]],
                            [[0.1, 0.1, 0.1, 0.1, 0.1, 0.5, 1.5]]], dtype=torch.float64)
    # shape is (sample? , q, m): make explicit (s=2, batch=1, q=1, m=7)
    samples = samples.reshape(2, 1, 1, 7)
    X = torch.zeros(1, 1, 2, dtype=torch.float64)
    util = obj(samples, X)
    # sample 0 utility = -(1.0+0) = -1; sample 1 = -(1.0+100) = -101
    assert float(util[0]) == pytest.approx(-1.0, abs=1e-12)
    assert float(util[1]) == pytest.approx(-101.0, abs=1e-12)
    # mean utility is not the utility of mean utilization (mean u=1.0 -> zero at mean)
    prof = obj.sample_profile(samples)
    assert prof["expected_nonlinear_penalty"][0] == pytest.approx(50.0, abs=1e-12)
    assert prof["penalty_at_posterior_mean"][0] == pytest.approx(
        float(sp.canonical_size_penalty_per_sample(np.array([1.0]), SOFT)[0]), abs=1e-12)
    assert prof["penalty_at_posterior_mean"][0] != pytest.approx(
        prof["expected_nonlinear_penalty"][0])


def test_size_prediction_error_calibration_and_no_holdout_leakage():
    train = _rows(30, seed=1, offset=0)
    test = _rows(12, seed=2, offset=1)
    res = sp.evaluate_size_prediction(train, test, target="max_utilization",
                                      soft_penalty=SOFT, seed=0)
    assert res["status"] == "ok", res
    assert res["authority"] == "predicted_size_gp"
    assert res["n_train"] == 30 and res["n_test"] == 12
    assert res["error"]["mae"] > 0.0 and res["error"]["rmse"] >= res["error"]["mae"] - 1e-9
    assert 0.0 <= res["calibration"]["coverage_90"] <= 1.0
    assert res["calibration"]["mean_width_90"] > 0.0
    assert len(res["penalty"]["expected_nonlinear_penalty"]) == 12
    pred_before = list(res["predicted_mean"])
    test2 = [dict(r, size_utilization=float(r["size_utilization"]) + 0.5) for r in test]
    res2 = sp.evaluate_size_prediction(train, test2, target="max_utilization",
                                       soft_penalty=SOFT, seed=0)
    assert res2["predicted_mean"] == pytest.approx(pred_before, abs=1e-10)
    assert res2["error"]["mae"] != pytest.approx(res["error"]["mae"], abs=1e-12)
    res_h = sp.evaluate_size_prediction(train, test, target="height_mm", seed=0)
    assert res_h["status"] == "ok" and res_h["target"] == "height_mm"
    assert sp.evaluate_size_prediction(train, test, target="bogus")["status"] == "unavailable"


def test_fit_seven_outputs_acquisition_and_uncertainty_prediction():
    X, Y, u = _data(18, seed=3)
    fit = sp.fit_acoustic_plus_size_model(X, Y, u, seed=0)
    assert fit.ok, fit.reason
    acq = sp.build_predicted_size_acquisition(fit, soft_penalty=SOFT, acq_seed=1,
                                              sample_shape=64, X_baseline=X)
    assert acq["status"] == "ok", acq
    assert acq["policy"] == sp.PREDICTED_POLICY_LABEL
    assert acq["size_authority"] == "predicted_size_gp"
    cand = X[:4] + 0.01
    scores = evaluate_metric_candidates(
        type("A", (), {"status": "ok", "acq": acq["acq"], "reason": "ok",
                       "acq_seed": 1})(), cand, chunk_size=2)
    assert scores.status == "ok" and np.all(np.isfinite(scores.values))
    pred = sp.predict_size_aware_with_uncertainty(fit, cand, soft_penalty=SOFT)
    assert pred["status"] == "ok"
    assert pred["size_authority"] == "predicted_size_gp"
    assert np.all(np.asarray(pred["utilization_sd"]) > 0.0)
    assert np.all(np.asarray(pred["expected_nonlinear_penalty"]) >= 0.0)
    assert np.allclose(pred["predicted_total_mean"],
                       np.asarray(pred["acoustic_mean"])
                       + np.asarray(pred["expected_nonlinear_penalty"]), atol=1e-12)
    assert sp.predict_size_aware_with_uncertainty(None, cand, soft_penalty=SOFT)["status"] \
        == "unavailable"
    assert sp.build_predicted_size_acquisition(None, soft_penalty=SOFT)["status"] \
        == "unavailable"
