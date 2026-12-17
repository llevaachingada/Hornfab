"""C6 offline benchmark smoke on a tiny synthetic slate (real pinned CPU BoTorch)."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("gpytorch")
pytest.importorskip("botorch")
pytest.importorskip("linear_operator")

from hornlab_search.bo import metric_benchmark as mb  # noqa: E402

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _rows(n, offset=0.0, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        v = rng.uniform(0.05, 0.95, 2)
        base = 0.1 * offset + 0.3 * v[0] + 0.2 * v[1]
        comps = [base + 0.02 * j + 0.01 * (i % 3) for j in range(6)]
        u = 1.0 + 0.25 * v[0]
        cost = ((u - 1.0) / 0.05) ** 2
        rows.append({
            "physical_id": f"p{offset}-{i}", "design_hash": f"d{i}",
            "mesh_hash": f"m{i}", "vector": v, "vector_digest": f"{offset}-{i}",
            "acoustic_components": comps, "size_cost": float(cost),
            "total": float(sum(comps) + cost), "size_utilization": float(u),
            "width_mm": 500.0 * u, "height_mm": 400.0, "depth_mm": 300.0,
            "soft_penalty": SOFT,
        })
    return rows


def test_evaluate_slate_runs_all_methods_on_tiny_slate():
    train = _rows(12, 0.0, seed=1)
    test = _rows(6, 1.0, seed=2)
    res = mb.evaluate_slate(train, test, seed=0, sample_shape=32, chunk_size=4)
    assert res["status"] == "ok", res
    assert res["scale_fit_status" if False else "scalar_fit_status"] == "ok"
    assert res["composite_fit_status"] == "ok"
    for method in mb.METHODS:
        assert method in res["methods"]
        m = res["methods"][method]
        assert m["status"] == "ok", (method, m)
        assert m["n"] == 6
        assert np.isfinite(m["regret_at_1"])
        assert 0.0 <= m["top_decile_recall"] <= 1.0
    comp = res["methods"][mb.SIZE_AWARE_METHOD]
    assert comp["status"] == "ok" and comp["n"] == 6
    # posterior-mean composite exposes predicted total, acoustic mean, exact size and intervals
    pm = res["methods"]["composite_posterior_mean"]
    assert "acoustic_mean" in pm and "size_cost" in pm and "predicted" in pm
    assert "mae_predicted_vs_actual" in pm
    assert "interval_coverage_90" in pm and "interval_width_90_mean" in pm
    # exact size cost + acoustic mean reconstruct the predicted total
    assert np.allclose(np.asarray(pm["predicted"]),
                       np.asarray(pm["acoustic_mean"]) + np.asarray(pm["size_cost"]),
                       atol=1e-12)
    # aggregate + decision (insufficient data -> NOT TESTED)
    agg = mb.aggregate_results([res])
    assert agg["methods"][mb.SIZE_AWARE_METHOD]["n_ok"] == 1
    dec = mb.pilot_decision([res], training_rows_max=12)
    assert dec["status"] == "NOT TESTED"
    assert any("training_rows_below_150" in r for r in dec["reasons"])
