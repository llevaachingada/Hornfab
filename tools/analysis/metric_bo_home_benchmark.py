"""C11 Home fitness offline comparison: scalar F GP vs 4-component Home composite (CPU, bayes).

Uses archived home_w1_v1 screen runs (n420_d5f6_fit, hyb_ba_fit).  Chronology is explicit,
near-duplicate train/test leakage is filtered, and each cohort keeps its own identity.  Learning
curves use exploratory train sizes 40/70/100/150 (150 only when the cohort has enough rows).
Methods: scalar total-F GP qLogNEI, 4-component (A1, LOAD/3, MISS, size) capped composite qLogNEI,
scalar/composite posterior-mean controls, random and Sobol.  No GPU or solver call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hornlab_search.bo.metric_benchmark import (fit_scalar_gp, filter_near_duplicates,
                                                 sort_chronologically, slate_metrics,
                                                 dedupe_rows)
from hornlab_search.bo.metric_contracts import V11_COMPONENT_NAMES
from hornlab_search.bo.metric_objective import build_metric_acquisition, evaluate_metric_candidates
from hornlab_search.bo.metric_size_authority import vector_digest
from hornlab_search.bo.metric_size_prediction import canonical_size_penalty_per_sample
from hornlab_search.config import load_config
from hornlab_search.design.generated import design_from_recipe
from hornlab_search.design.space import DesignSpace
from hornlab_search.objective.replay import brief_from_config
from hornlab_search.search import home_fitness as hf
from hornlab_search.search import home_fitness_composite as hfc
from hornlab_search.studies.builders import _task_encoding


def _load_run(run_dir):
    from hornlab_search.bo.metric_model import fit_metric_model, _fit_one_output, _import_engine
    run = Path(run_dir)
    cfg = load_config(run / "config.yaml")
    brief = brief_from_config(run / "config.yaml")
    space = DesignSpace.from_config(cfg)
    proj = _task_encoding(space)
    fit_id = str(getattr(cfg.search, "fitness", "") or "")
    rows, refused = [], {}
    cache = {}
    for line in (run / "search.ndjson").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if not rec.get("ok") or rec.get("mode") not in (None, "screen"):
            continue
        terms = rec.get("terms") or {}
        if terms.get("fitness_id") != fit_id:
            continue
        res = hfc.extract_home_fitness_evaluation(
            {"terms": terms, "objective": rec.get("objective"), "cached": rec.get("cached"),
             "mode": rec.get("mode")}, fitness_id=fit_id,
            observation_id=f"{run.name}:{rec.get('design_hash')}")
        if not res.ok or not res.training_eligible:
            key = res.reason if not res.ok else ",".join(res.exclusion_reasons)
            refused[key] = refused.get(key, 0) + 1
            continue
        dh = rec.get("design_hash")
        if dh in cache:
            x = cache[dh]
        else:
            meta = json.loads((run / "designs" / str(dh) / "design.json")
                              .read_text(encoding="utf-8"))
            recipe = meta.get("generator")
            if not isinstance(recipe, dict) or not recipe:
                refused["no_recipe"] = refused.get("no_recipe", 0) + 1
                continue
            design = design_from_recipe(space, recipe, expected_design_hash=dh)
            x = proj.normalize_design(design, verify_round_trip=True)
            cache[dh] = x
        rows.append({
            "run_id": run.name, "physical_id": res.observation_id, "design_hash": dh,
            "vector": x, "vector_digest": vector_digest(x),
            "acoustic_components": list(res.components), "size_cost": float(res.fit_size),
            "total": float(res.fit_capped), "fit_raw": float(res.fit_raw),
            "created_utc": rec.get("created_utc"), "fitness_id": fit_id,
            "mode": rec.get("mode") or "screen", "ok": True,
        })
    unique, dd = dedupe_rows(rows)
    unique = sort_chronologically(unique)
    ident = {"brief_content_hash": brief.raw.get("config"), "fitness_id": fit_id,
             "objective_version": int(cfg.objective_version),
             "config_sha": json.loads((run / "run.json").read_text())["config_sha"],
             "encoding_dim": len(proj.active_keys), "family": cfg.family,
             "created_utc_range": [unique[0]["created_utc"], unique[-1]["created_utc"]]}
    return unique, {"run": run.name, "identity": ident, "refusals": refused,
                    "unique_rows": len(unique), "conflicts": dd["conflicts"]}


def _fit_home_component_model(X, Y4, seed=0):
    from hornlab_search.bo.metric_model import (_fit_one_output, _import_engine,
                                                library_versions)
    engine, err = _import_engine()
    if engine is None:
        return None, None
    torch = engine["torch"]
    X_t = torch.as_tensor(np.asarray(X, dtype=float), dtype=torch.float64)
    models = []
    names = ("A1", "LOAD_div3", "MISS", "fit_size")
    for j, name in enumerate(names):
        rec, m, _ = _fit_one_output(engine, X_t,
                                    torch.as_tensor(Y4[:, j:j + 1], dtype=torch.float64),
                                    index=j, output_name=name, d=X.shape[1], n=X.shape[0],
                                    seed=int(seed), max_iters=100)
        models.append(m)
    model = engine["ModelListGP"](*models)
    model.eval()

    from types import SimpleNamespace
    r = SimpleNamespace(
        status="ok", reason="ok", detail=None, train_X=np.asarray(X, dtype=float),
        model=model,
        model_hash=hashlib.sha256(json.dumps(np.asarray(Y4).tolist()).encode()).hexdigest(),
        artifact_checksum="", library_versions=library_versions(), timing_s=0.0)
    return r, torch


def _metrics(actual, scores, predicted=None, sd=None, fit_s=0.0):
    m = slate_metrics(actual=actual, scores=scores, predicted=predicted, pred_sd=sd)
    m["fit_s"] = fit_s
    return m


def _eval_cut(rows, n_train, n_test, seed=0, sample_shape=64):
    train = rows[:n_train]
    test_raw = rows[n_train:n_train + n_test]
    test, removed = filter_near_duplicates(train, test_raw)
    if not test:
        return {"status": "unavailable", "reason": "leakage_removed_all"}
    X_tr = np.asarray([r["vector"] for r in train])
    Y_tr = np.asarray([r["acoustic_components"] for r in train])
    J_tr = np.asarray([r["total"] for r in train])
    X_te = np.asarray([r["vector"] for r in test])
    J_te = np.asarray([r["total"] for r in test])
    t0 = time.perf_counter()
    scalar = fit_scalar_gp(X_tr, J_tr, seed=seed)
    scalar_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    comp_model, torch = _fit_home_component_model(
        X_tr, np.column_stack([Y_tr, np.asarray([r["size_cost"] for r in train])]), seed=seed)
    comp_s = time.perf_counter() - t0
    if not scalar.ok or comp_model is None:
        return {"status": "unavailable", "reason": "fit_failed"}
    from hornlab_search.bo.metric_benchmark import _posterior_mean_sd
    methods = {}
    acq_s = build_metric_acquisition(scalar, acq_seed=seed, sample_shape=sample_shape,
                                     X_baseline=X_tr)
    sc_scores = evaluate_metric_candidates(acq_s, X_te, chunk_size=32) if acq_s.status == "ok" \
        else None
    mean_sd_s = _posterior_mean_sd(scalar.model, X_te)
    methods["scalar_total_F_gp_qlognei"] = _metrics(
        J_te, sc_scores.values.tolist() if sc_scores is not None and sc_scores.ok else [np.nan] * len(J_te),
        fit_s=scalar_s)
    methods["scalar_posterior_mean"] = _metrics(
        J_te, (-mean_sd_s[0].reshape(-1)).tolist(), predicted=mean_sd_s[0].reshape(-1).tolist(),
        sd=mean_sd_s[1].reshape(-1).tolist(), fit_s=scalar_s)

    def obj(samples, X=None):
        return -torch.clamp(samples.sum(dim=-1), max=float(hf.FITNESS_CAP))
    acq_c = build_metric_acquisition(comp_model, acq_seed=seed, sample_shape=sample_shape,
                                     X_baseline=X_tr, objective_fn=obj,
                                     policy_override="home-fitness-composite-research-v1")
    c_scores = evaluate_metric_candidates(acq_c, X_te, chunk_size=32) if acq_c.status == "ok" \
        else None
    methods["home4_component_composite_qlognei"] = _metrics(
        J_te, c_scores.values.tolist() if c_scores is not None and c_scores.ok else [np.nan] * len(J_te),
        fit_s=comp_s)
    pred_c = _posterior_mean_sd(comp_model.model, X_te)
    raw_mean = pred_c[0].sum(axis=1)
    # cap at the posterior mean is a diagnostic; selection metric uses it as a control
    capped_mean = np.minimum(raw_mean, hf.FITNESS_CAP)
    methods["home4_composite_posterior_mean"] = _metrics(
        J_te, (-capped_mean).tolist(), predicted=capped_mean.tolist(), fit_s=comp_s)
    rng = np.random.default_rng(seed)
    methods["random"] = _metrics(J_te, rng.random(len(J_te)).tolist())
    from scipy.stats import qmc
    methods["sobol"] = _metrics(
        J_te, qmc.Sobol(d=1, scramble=True, seed=seed).random(len(J_te)).reshape(-1).tolist())
    return {"status": "ok", "n_train": n_train, "n_test": len(test),
            "leakage_removed": removed, "methods": methods}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--train-sizes", default="40,70,100,150")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    sizes = [int(x) for x in args.train_sizes.split(",")]
    cohorts = []
    for name, rd in (("n420_d5f6_fit", "runs/20261211T003653Z-screen-b5551e"),
                     ("hyb_ba_fit", "runs/20261211T144842Z-screen-f95f7c")):
        rows, manifest = _load_run(rd)
        curves = {}
        for n in sizes:
            if len(rows) < n + 30:
                curves[str(n)] = {"status": "unavailable", "reason": "insufficient_rows",
                                  "n_rows": len(rows)}
                continue
            curves[str(n)] = _eval_cut(rows, n, 30, seed=args.seed)
        cohorts.append({"name": name, "manifest": manifest, "curves": curves})
    report = {"schema": "home-fitness-offline-comparison-v1", "cohorts": cohorts,
              "note": ("exploratory learning-curve comparison on archived forward slates; "
                       "not independent run-level validation; predictive-size arm NOT TESTED "
                       "for Home fit_size in this pass; no promotion")}
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    summary = []
    for c in cohorts:
        curves = {}
        for k, v in c["curves"].items():
            methods = v.get("methods") or {}
            curves[k] = {
                "status": v.get("status"), "n_train": v.get("n_train"),
                "n_test": v.get("n_test"),
                "scalar_regret3": (methods.get("scalar_total_F_gp_qlognei") or {}).get(
                    "regret_at_3"),
                "home_regret3": (methods.get("home4_component_composite_qlognei") or {}).get(
                    "regret_at_3")}
        summary.append({"name": c["name"], "unique_rows": c["manifest"]["unique_rows"],
                        "curves": curves})
    print(json.dumps(summary, indent=1, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
