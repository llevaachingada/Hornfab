"""C4 Home composite model tests: 3 GPs, cap per MC sample, size lookup, identity."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("gpytorch")
pytest.importorskip("botorch")
pytest.importorskip("linear_operator")

from hornlab_search.bo.metric_size_acquisition import SizeObjectiveUnavailable  # noqa: E402
from hornlab_search.bo.metric_size_authority import (  # noqa: E402
    AUTHORITY_SOLVED_MESH,
    build_cost_table,
    record_from_measured_size,
)
from hornlab_search.search import home_fitness as hf  # noqa: E402
from hornlab_search.search import home_fitness_composite as hfc  # noqa: E402
from tests.test_home_fitness import _resp  # noqa: E402

SOFT = {"weight": 1.0, "tolerance": 0.05}


def _training_rows(n=9, *, size=0.0, re_z=None):
    rng = np.random.default_rng(11)
    X = rng.uniform(0.05, 0.95, (n, 2))
    rows = []
    for i in range(n):
        h = 76.0 + 8.0 * X[i, 0]
        v = 45.0 + 10.0 * X[i, 1]
        z = float(re_z[i]) if re_z is not None else float(0.25 + 0.7 * X[i, 0])
        resp = _resp(h, v, re_z=z)
        fit, terms = hf.home_w1_fitness(resp, size)
        rows.append(hfc.extract_home_fitness_components(
            terms, fitness_id=hf.FITNESS_ID, evaluator_f=fit, observation_id=f"obs-{i}"))
    return X, rows


def _table(X, *, zero=False):
    recs = []
    for v in np.asarray(X, dtype=np.float64):
        u = 1.0 if zero else 1.0 + 0.2 * float(v[0])
        rec = {"status": "mesh_measured", "source": "solved_mesh_bbox",
               "accuracy": "mesh_bounds", "width_mm": 500.0 * u, "height_mm": 400.0,
               "depth_mm": 300.0, "max_utilization": u}
        recs.append(record_from_measured_size(
            vector=v, size_record=rec, soft_penalty=SOFT, design_hash="dh", mesh_hash="mh",
            authority=AUTHORITY_SOLVED_MESH))
    return build_cost_table(recs, soft_penalty=SOFT)


def test_fit_three_outputs_and_identity():
    X, rows = _training_rows(n=9, re_z=[0.35] * 9)  # load term nonzero across rows
    assert all(r.ok for r in rows)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT,
                                     source="test", fidelity="screen", band="700-8000",
                                     config_hash="cfg", encoding_hash="enc",
                                     size_policy_id="pol-a", seed=0)
    assert fit.ok, fit.reason
    assert fit.output_names == hfc.COMPONENT_NAMES
    assert fit.n_eligible == 9 and fit.n_refused == 0
    assert fit.fitness_id == hf.FITNESS_ID
    assert fit.identity["payload"]["fitness_id"] == hf.FITNESS_ID
    assert fit.identity["payload"]["fitness_cap"] == 500.0
    assert fit.identity["payload"]["w1_profile_id"] == fit.w1_profile_id
    assert fit.identity["model_hash"] == fit.model_hash
    assert fit.saturation_rate == 0.0
    # refit identical
    refit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT,
                                       source="test", fidelity="screen", band="700-8000",
                                       config_hash="cfg", encoding_hash="enc",
                                       size_policy_id="pol-a", seed=0)
    assert refit.ok and refit.model_hash == fit.model_hash


def test_refused_rows_are_counted_not_trained():
    X, rows = _training_rows(n=6)
    rows[0] = hfc.extract_home_fitness_components(
        {"fitness_id": hf.FITNESS_ID}, fitness_id=hf.FITNESS_ID)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT)
    assert fit.ok and fit.n_eligible == 5 and fit.n_refused == 1
    assert sum(fit.refusal_reasons.values()) == 1


def test_cap_applied_per_mc_sample_and_capped_ties_not_reranked():
    import torch
    X, rows = _training_rows(n=6)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT)
    assert fit.ok
    table = _table(X)
    obj = hfc.HomeCompositeObjective(table, cap=hf.FITNESS_CAP)
    # two points whose acoustic sums are both >> cap: both capped at 500 -> identical utility
    samples = torch.tensor([[[200.0, 200.0, 200.0], [210.0, 210.0, 210.0]]],
                           dtype=torch.float64)
    pts = torch.as_tensor(X[:2], dtype=torch.float64).reshape(1, 2, 2)
    util = obj(samples, pts)
    assert float(util.reshape(-1)[0]) == pytest.approx(-hf.FITNESS_CAP, abs=1e-12)
    assert float(util.reshape(-1)[1]) == pytest.approx(-hf.FITNESS_CAP, abs=1e-12)
    assert float(util.reshape(-1)[0]) == float(util.reshape(-1)[1])
    prof = obj.sample_profile(samples, pts)
    assert prof["saturation_rate"] == 1.0
    assert np.allclose(prof["capped"], hf.FITNESS_CAP)
    # uncapped values are ordered normally
    low = torch.tensor([[[0.1, 0.1, 0.1], [0.2, 0.2, 0.2]]], dtype=torch.float64)
    util_low = obj(low, pts)
    assert float(util_low.reshape(-1)[0]) > float(util_low.reshape(-1)[1])  # lower raw wins


def test_missing_size_key_and_size_cost_enter_objective():
    import torch
    X, rows = _training_rows(n=6)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT)
    table = _table(X)
    obj = hfc.HomeCompositeObjective(table)
    samples = torch.full((1, 1, 3), 0.2, dtype=torch.float64)
    pts = torch.as_tensor(X[:1], dtype=torch.float64).reshape(1, 1, 2)
    val = float(obj(samples, pts).reshape(-1)[0])
    cost = table.lookup(X[0]).record.cost
    assert val == pytest.approx(-(0.6 + cost), abs=1e-12)
    missing = torch.tensor([[[0.99, 0.01]]], dtype=torch.float64)
    with pytest.raises(SizeObjectiveUnavailable) as exc:
        obj(samples, missing)
    assert exc.value.reason == "missing_vector"
    with pytest.raises(ValueError):
        hfc.HomeCompositeObjective("not-a-table")


def test_predict_home_total_cap_and_saturation_profile():
    X, rows = _training_rows(n=6)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT)
    table = _table(X)
    pred = hfc.predict_home_total(fit, table, X[:3], seed=0, n_samples=64)
    assert pred["status"] == "ok"
    assert pred["predicted_raw_mean"] == pytest.approx(
        pred["acoustic_mean"] + pred["size_cost"], abs=1e-12)
    assert np.all(pred["predicted_capped_mc_mean"] <= hf.FITNESS_CAP + 1e-12)
    assert 0.0 <= pred["mc_saturation_rate"] <= 1.0
    assert pred["fitness_id"] == hf.FITNESS_ID
    assert pred["objective_policy"] == hfc.LABEL
    missing = np.array([[0.99, 0.01]])
    assert hfc.predict_home_total(fit, table, missing)["reason"] == "missing_vector"


def test_saturated_training_rows_report_saturation_rate():
    X, rows = _training_rows(n=6, size=10_000.0)
    assert all(r.saturated and r.ok for r in rows)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID, soft_penalty=SOFT)
    assert fit.ok and fit.saturation_rate == 1.0 and fit.saturated_count == 6


def test_12k7_fitness_id_fits_separately_and_identity_differs():
    F = np.unique(np.concatenate([np.geomspace(300.0, 8000.0, 24),
                                  np.geomspace(8000.0, hf.BAND_HI_12K7_HZ, 6)]))
    rng = np.random.default_rng(5)
    X = rng.uniform(0.05, 0.95, (7, 2))
    rows = []
    for i in range(7):
        resp = _resp(76.0 + 8.0 * X[i, 0], 45.0 + 10.0 * X[i, 1],
                     re_z=float(0.25 + 0.7 * X[i, 0]), freqs=F)
        fitf, terms = hf.home_w1_fitness(resp, 0.0, fitness_id=hf.FITNESS_ID_12K7)
        rows.append(hfc.extract_home_fitness_components(
            terms, fitness_id=hf.FITNESS_ID_12K7, evaluator_f=fitf))
    assert all(r.ok for r in rows)
    fit = hfc.fit_home_fitness_model(X, rows, fitness_id=hf.FITNESS_ID_12K7,
                                     soft_penalty=SOFT, source="test")
    assert fit.ok and fit.fitness_id == hf.FITNESS_ID_12K7
    assert fit.identity["payload"]["bands"]["h"][1] == hf.BAND_HI_12K7_HZ
    v1 = hfc.measurement_identity(fitness_id=hf.FITNESS_ID)
    assert fit.identity["identity_hash"] != v1["identity_hash"] or fit.identity["payload"] != v1["payload"]
