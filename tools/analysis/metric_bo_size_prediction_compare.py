"""C8 bounded research comparison: scalar vs oracle-size vs predicted-size arms (CPU, bayes runtime).

Reads an archived ordinary-v11 size5 cohort through the C7 identity/chronology loader, splits
chronologically (first 60% train / last 40% test), and reports:
* predictability/calibration of max_utilization and W/H/D targets (holdout exact values are
  evaluation-only and never used to fit the deployable predictor);
* selection metrics on the same test pool for arm A (scalar total GP), arm B (acoustic GP +
  exact archived size = oracle upper reference) and arm C (acoustic GP + predicted size with
  per-sample nonlinear penalty expectation);
* two-stage shortlist reconciliation (broad predicted ranking -> shortlist -> measured mesh
  geometry) with shortlist recall and selection regret;
* near-boundary / oversized subset diagnostics and disclosed shortages.
No solver, mesher or GPU call.  Descriptor-residual arm D is reported unavailable when the
archived family has no cheap surface descriptor in the cohort rows.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metric_bo_benchmark import load_cohort  # noqa: E402
from hornlab_search.bo import metric_size_prediction as sp  # noqa: E402
from hornlab_search.bo.metric_benchmark import (  # noqa: E402
    _multi_artifact,
    _posterior_mean_sd,
    fit_scalar_gp,
    slate_metrics,
)
from hornlab_search.bo.metric_contracts import V11_COMPONENT_NAMES  # noqa: E402
from hornlab_search.bo.metric_model import fit_metric_model  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", required=True, help="NAME=run_dir[,run_dir...]")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--train-fraction", type=float, default=0.6)
    ap.add_argument("--shortlist-n", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    name, paths = args.cohort.split("=", 1)
    run_dirs = [Path(p.strip()) for p in paths.split(",") if p.strip()]
    rows, manifest = load_cohort(run_dirs)
    if len(rows) < 10:
        print(json.dumps({"status": "unavailable", "reason": "cohort_too_small",
                          "manifest": manifest}, indent=1, default=str))
        return 1
    cut = max(4, min(len(rows) - 4, int(len(rows) * args.train_fraction)))
    train, test = rows[:cut], rows[cut:]
    soft = test[0].get("soft_penalty") or {"weight": 1.0, "tolerance": 0.05}
    X_tr = np.asarray([r["vector"] for r in train], dtype=float)
    Y_tr = np.asarray([r["acoustic_components"] for r in train], dtype=float)
    J_tr = np.asarray([r["total"] for r in train], dtype=float)
    X_te = np.asarray([r["vector"] for r in test], dtype=float)
    actual = np.asarray([r["total"] for r in test], dtype=float)
    exact_u = np.asarray([r["size_utilization"] for r in test], dtype=float)
    exact_cost = np.asarray([r["size_cost"] for r in test], dtype=float)
    t0 = time.perf_counter()
    scalar = fit_scalar_gp(X_tr, J_tr, seed=args.seed)
    scalar_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    artifact = _multi_artifact(X_tr, Y_tr, Y_tr.sum(axis=1), V11_COMPONENT_NAMES)
    composite = fit_metric_model(artifact, seed=args.seed)
    composite_s = time.perf_counter() - t0
    if not scalar.ok or not composite.ok:
        print(json.dumps({"status": "unavailable", "scalar": scalar.reason,
                          "composite": composite.reason}, indent=1))
        return 1
    mean_sd = _posterior_mean_sd(scalar.model, X_te)
    comp_sd = _posterior_mean_sd(composite.model, X_te)
    scalar_mean = mean_sd[0].reshape(-1)
    acoustic_mean = comp_sd[0][:, :6].sum(axis=1)
    # size target predictability
    targets = {}
    t0 = time.perf_counter()
    for target in sp.SIZE_TARGETS:
        res = sp.evaluate_size_prediction(train, test, target=target,
                                          soft_penalty=soft if target == "max_utilization"
                                          else None, seed=args.seed)
        targets[target] = res
    size_fit_s = time.perf_counter() - t0
    util_pred = sp.fit_size_target_gp(X_tr, np.asarray([r["size_utilization"] for r in train]),
                                      target="max_utilization", seed=args.seed)
    util_out = sp.predict_size_target(util_pred, X_te)
    u_mean, u_sd = util_out["mean"], util_out["sd"]
    expected_pen = sp.expected_size_penalty_gaussian(u_mean, u_sd, soft)
    pen_at_mean = np.atleast_1d(sp.canonical_size_penalty_per_sample(u_mean, soft))
    # arms on the same test pool
    t0 = time.perf_counter()
    arm_scalar = slate_metrics(actual=actual, scores=-scalar_mean, predicted=scalar_mean,
                               pred_sd=mean_sd[1].reshape(-1))
    scalar_acq_s = time.perf_counter() - t0
    arm_oracle = slate_metrics(actual=actual, scores=-(acoustic_mean + exact_cost),
                               predicted=acoustic_mean + exact_cost,
                               pred_sd=np.sqrt((comp_sd[1][:, :6] ** 2).sum(axis=1)))
    arm_pred = slate_metrics(actual=actual, scores=-(acoustic_mean + expected_pen),
                             predicted=acoustic_mean + expected_pen,
                             pred_sd=np.sqrt((comp_sd[1][:, :6] ** 2).sum(axis=1)))
    shortlist = sp.shortlist_reconcile(
        candidate_ids=[r["physical_id"] for r in test], acoustic_mean=acoustic_mean,
        predicted_utilization=u_mean, predicted_utilization_sd=u_sd, soft_penalty=soft,
        exact_utilization=exact_u, shortlist_n=args.shortlist_n)
    near_mask = exact_u >= 0.95
    near = {
        "n": int(near_mask.sum()), "n_oversize": int((exact_u > 1.05).sum()),
        "shortage": bool(near_mask.sum() < 5),
        "target_mae_near": (targets["max_utilization"]["error"]["mae"]
                            if targets["max_utilization"].get("status") == "ok" else None),
        "penalty_error_expected_on_near": (
            float(np.mean(np.abs(expected_pen - exact_cost)[near_mask]))
            if near_mask.any() else None),
        "penalty_error_at_mean_on_near": (
            float(np.mean(np.abs(pen_at_mean - exact_cost)[near_mask]))
            if near_mask.any() else None),
        "note": "near-boundary subset of the chronological holdout; shortages are disclosed",
    }
    report = {
        "schema": "metric-size5-prediction-comparison-v1",
        "cohort": name, "n_rows": len(rows), "n_train": len(train), "n_test": len(test),
        "soft_penalty": soft,
        "identity_check": manifest.get("identity_check"),
        "timing_s": {
            "scalar_fit": scalar_s, "composite_fit": composite_s,
            "size_target_fits": size_fit_s, "scalar_selection": scalar_acq_s,
            "note": "reported as absolute CPU seconds; archive scan time is separate",
        },
        "size_targets": targets,
        "arms": {
            "A_scalar_total_gp_posterior_mean": arm_scalar,
            "B_acoustic_gp_plus_exact_archived_size_oracle": arm_oracle,
            "C_acoustic_gp_plus_predicted_size": arm_pred,
            "D_descriptor_residual": {"status": "unavailable",
                                      "reason": "no cheap descriptor features in archived rows"},
        },
        "predicted_penalty": {
            "expected_nonlinear_penalty": expected_pen.tolist(),
            "penalty_at_posterior_mean": pen_at_mean.tolist(),
            "mean_abs_error_expected": float(np.mean(np.abs(expected_pen - exact_cost))),
            "mean_abs_error_at_mean": float(np.mean(np.abs(pen_at_mean - exact_cost))),
        },
        "shortlist": shortlist,
        "near_boundary": near,
        "note": ("exact archived holdout size is an upper-reference arm only; the deployable "
                 "predicted-size arm never sees holdout dimensions"),
    }
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=1, sort_keys=True, default=str) + "\n",
                            encoding="utf-8")
    print(json.dumps({
        "cohort": name, "n_train": len(train), "n_test": len(test),
        "targets_utilization": targets["max_utilization"].get("error") if targets[
            "max_utilization"].get("status") == "ok" else targets["max_utilization"],
        "arm_A": {k: arm_scalar.get(k) for k in ("best_at_1", "best_at_3", "regret_at_3",
                                                 "top_decile_recall", "mae_predicted_vs_actual")},
        "arm_B": {k: arm_oracle.get(k) for k in ("best_at_1", "best_at_3", "regret_at_3",
                                                 "top_decile_recall", "mae_predicted_vs_actual")},
        "arm_C": {k: arm_pred.get(k) for k in ("best_at_1", "best_at_3", "regret_at_3",
                                               "top_decile_recall", "mae_predicted_vs_actual")},
        "shortlist_recall": shortlist["reconciliation"].get("shortlist_recall"),
        "selected_regret": shortlist["reconciliation"].get("selected_regret"),
        "near_boundary": near,
    }, indent=1, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
