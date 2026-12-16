"""Predictive size research and shortlist reconciliation (work order C8, 2026-12-16).

Measured and predicted size have distinct authority labels.  Predicted-size models are fit on
training rows only; holdout exact dimensions are used solely for evaluation and never exposed
to the deployable predictor.  The canonical nonlinear size5 formula is applied to posterior
**samples** (never only to a posterior mean).  No hard size or product-envelope gate is added.

Arms compared on the same pool/prior:
  A scalar total-fitness GP;
  B acoustic component GPs + exact archived size cost (oracle upper-reference arm);
  C acoustic component GPs + predicted size quantity (GP on utilization or W/H/D);
  D cheap geometry descriptors + residual correction (only when descriptors exist).
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from .metric_benchmark import ScalarFit, _rows_arrays, fit_scalar_gp, slate_metrics
from .metric_contracts import V11_COMPONENT_NAMES
from .metric_size_authority import (
    AUTHORITY_PREDICTED_SIZE,
    AUTHORITY_SOLVED_MESH,
    CandidateCostTable,
    CostRecord,
    build_cost_table,
    vector_digest,
)

PREDICTED_POLICY_LABEL = "metric-size5-predicted-research-v1"
AUTHORITY_PREDICTED = AUTHORITY_PREDICTED_SIZE
AUTHORITY_EXACT = AUTHORITY_SOLVED_MESH
SIZE_TARGETS = ("max_utilization", "width_mm", "height_mm", "depth_mm")


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


def canonical_size_penalty_per_sample(utilization, soft_penalty):
    """Apply ``w * (max(0, u - 1) / tol)^2`` elementwise (torch or numpy)."""
    if soft_penalty is None:
        try:
            import torch
            if isinstance(utilization, torch.Tensor):
                return utilization.new_zeros(utilization.shape)
        except Exception:  # noqa: BLE001
            pass
        return np.zeros_like(np.asarray(utilization, dtype=float))
    w = float(soft_penalty["weight"])
    t = float(soft_penalty["tolerance"])
    try:
        import torch
        if isinstance(utilization, torch.Tensor):
            over = torch.clamp(utilization - 1.0, min=0.0) / t
            return w * over * over
    except Exception:  # noqa: BLE001
        pass
    arr = np.asarray(utilization, dtype=float)
    over = np.clip(arr - 1.0, 0.0, None) / t
    return w * over * over


def expected_size_penalty_gaussian(mean_u, sd_u, soft_penalty) -> np.ndarray:
    """Closed-form E[w*((max(0,U-1))/t)^2] for U ~ N(mean, sd) (Gaussian posterior approx)."""
    if soft_penalty is None:
        return np.zeros_like(np.asarray(mean_u, dtype=float))
    from scipy.stats import norm
    mu = np.asarray(mean_u, dtype=float)
    sd = np.maximum(np.asarray(sd_u, dtype=float), 1e-12)
    w = float(soft_penalty["weight"])
    t = float(soft_penalty["tolerance"])
    z = (mu - 1.0) / sd
    # E[(U-1)_+^2] = (mu-1)^2 Phi(z) + 2(mu-1) sd phi(z) + sd^2 (z Phi(z) + phi(z))
    a = mu - 1.0
    term = (a * a + sd * sd) * norm.cdf(z) + a * sd * norm.pdf(z)
    return np.maximum(term, 0.0) * (w / (t * t))


def record_from_predicted_size(*, vector, utilization, soft_penalty,
                               use_sd: float | None = None,
                               design_hash: str = "", observation_id: str = "",
                               notes: str = "") -> CostRecord:
    """Predicted-size record (authority ``predicted_size_gp``), defensively copied."""
    u = float(utilization)
    if soft_penalty is None:
        cost = 0.0
    else:
        cost = float(canonical_size_penalty_per_sample(
            np.array([u], dtype=float), soft_penalty)[0])
    block = None if soft_penalty is None else {
        "weight": float(soft_penalty["weight"]),
        "tolerance": float(soft_penalty["tolerance"])}
    note = notes or (f"predicted utilization {u:.6g}; posterior sd "
                     f"{'unknown' if use_sd is None else format(float(use_sd), '.6g')}")
    return CostRecord(
        vector_digest=vector_digest(vector), design_hash=str(design_hash),
        mesh_hash="", authority=AUTHORITY_PREDICTED_SIZE,
        width_mm=None, height_mm=None, depth_mm=None, utilization=u, cost=cost,
        soft_penalty=block, observation_id=str(observation_id), notes=note)


# ------------------------------------------------------------------ predictive size GP / model


@dataclass(frozen=True)
class PredictedSizeFit:
    status: str
    reason: str
    target: str
    model: Any = field(default=None, repr=False, compare=False)
    train_X: np.ndarray | None = field(default=None, repr=False, compare=False)
    model_hash: str = ""
    timing_s: float | None = None

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def fit_size_target_gp(X, target_values, *, target: str = "max_utilization",
                       seed: int = 0) -> PredictedSizeFit:
    """Fit one independent GP to a size quantity (training rows only)."""
    started = time.perf_counter()
    if target not in SIZE_TARGETS:
        return PredictedSizeFit(status="unavailable", reason="unknown_target", target=target)
    fit = fit_scalar_gp(X, np.asarray(target_values, dtype=float), seed=seed)
    if not fit.ok:
        return PredictedSizeFit(status=fit.status, reason=fit.reason, target=target,
                                timing_s=time.perf_counter() - started)
    return PredictedSizeFit(status="ok", reason="ok", target=target, model=fit.model,
                            train_X=fit.train_X, model_hash=fit.model_hash,
                            timing_s=time.perf_counter() - started)


def predict_size_target(fit: PredictedSizeFit, X) -> dict:
    if fit is None or not fit.ok or fit.model is None:
        return {"status": "unavailable", "reason": getattr(fit, "reason", "model_unavailable")}
    from .metric_benchmark import _posterior_mean_sd
    out = _posterior_mean_sd(fit.model, X)
    if out is None:
        return {"status": "unavailable", "reason": "posterior_failed"}
    mean, sd = out
    return {"status": "ok", "target": fit.target, "mean": mean.reshape(-1),
            "sd": sd.reshape(-1), "authority": AUTHORITY_PREDICTED_SIZE,
            "model_hash": fit.model_hash}


def evaluate_size_prediction(train_rows, test_rows, *, target: str = "max_utilization",
                             soft_penalty=None, seed: int = 0) -> dict:
    """Out-of-sample size prediction error, calibration, penalty error and boundary class."""
    if target not in SIZE_TARGETS:
        return {"status": "unavailable", "reason": "unknown_target", "target": target}

    def _target(row, name):
        if name == "max_utilization":
            return float(row["size_utilization"])
        return float(row[name])

    train_X = np.asarray([r["vector"] for r in train_rows], dtype=float)
    train_y = np.asarray([_target(r, target) for r in train_rows], dtype=float)
    test_X = np.asarray([r["vector"] for r in test_rows], dtype=float)
    test_y = np.asarray([_target(r, target) for r in test_rows], dtype=float)
    fit = fit_size_target_gp(train_X, train_y, target=target, seed=seed)
    if not fit.ok:
        return {"status": "unavailable", "reason": fit.reason, "target": target}
    pred = predict_size_target(fit, test_X)
    mean, sd = pred["mean"], pred["sd"]
    from .metric_size_authority import classify_boundary
    err = mean - test_y
    abs_err = np.abs(err)
    coverage = float(np.mean(np.abs(err) <= 1.645 * sd)) if sd.size else None
    out = {
        "status": "ok", "target": target, "authority": AUTHORITY_PREDICTED_SIZE,
        "n_train": len(train_rows), "n_test": len(test_rows),
        "fit_s": fit.timing_s, "model_hash": fit.model_hash,
        "error": {"mean_signed": float(np.mean(err)), "mae": float(np.mean(abs_err)),
                  "rmse": float(math.sqrt(float(np.mean(err ** 2)))),
                  "abs_p50": float(np.median(abs_err)), "abs_p90": float(np.quantile(abs_err, 0.9)),
                  "abs_max": float(np.max(abs_err))},
        "calibration": {"coverage_90": coverage,
                        "mean_width_90": float(np.mean(2 * 1.645 * sd)),
                        "label": "latent GP posterior 90% interval"},
        "predicted_mean": mean.tolist(), "predicted_sd": sd.tolist(),
    }
    if target == "max_utilization" and soft_penalty is not None:
        exact_cost = np.atleast_1d(canonical_size_penalty_per_sample(test_y, soft_penalty))
        mean_penalty_cost = np.atleast_1d(canonical_size_penalty_per_sample(mean, soft_penalty))
        expected_cost = expected_size_penalty_gaussian(mean, sd, soft_penalty)
        out["penalty"] = {
            "exact_cost": exact_cost.tolist(),
            "penalty_at_posterior_mean": mean_penalty_cost.tolist(),
            "expected_nonlinear_penalty": expected_cost.tolist(),
            "mean_abs_error_at_mean": float(np.mean(np.abs(mean_penalty_cost - exact_cost))),
            "mean_abs_error_expected": float(np.mean(np.abs(expected_cost - exact_cost))),
            "note": ("canonical nonlinear penalty applied per posterior sample; the penalty at "
                     "the posterior mean is shown only as a diagnostic and is not substituted"),
        }
        pred_cls = [classify_boundary(v) for v in mean]
        true_cls = [classify_boundary(v) for v in test_y]
        out["boundary"] = {
            "classification_mismatch": int(sum(a != b for a, b in zip(pred_cls, true_cls))),
            "n": len(true_cls),
            "true_classes": _counts(true_cls), "predicted_classes": _counts(pred_cls),
            "near_or_beyond": int(sum(1 for v in test_y if v >= 0.95)),
        }
    return out


def _counts(values) -> dict:
    out: dict = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


# ------------------------------------------------------------------ acquisition with predicted size


def fit_acoustic_plus_size_model(X, Y6, utilization, *, seed: int = 0,
                                 max_iters: int | None = None):
    """Fit 6 acoustic GPs + 1 utilization GP into one ModelListGP (research-only 7 outputs)."""
    from .metric_model import FIT_MAX_ITERS, _fit_one_output, _import_engine, library_versions
    started = time.perf_counter()
    arr = np.asarray(X, dtype=float)
    Y = np.asarray(Y6, dtype=float)
    u = np.asarray(utilization, dtype=float).reshape(-1, 1)
    if arr.ndim != 2 or Y.ndim != 2 or Y.shape[0] != arr.shape[0] or u.shape[0] != arr.shape[0] \
            or Y.shape[1] != 6 or not (np.all(np.isfinite(arr)) and np.all(np.isfinite(Y))
                                       and np.all(np.isfinite(u))):
        return ScalarFit(status="unavailable", reason="invalid_training_data")
    engine, err = _import_engine()
    if engine is None:
        return ScalarFit(status="unavailable", reason="capability_missing", detail=str(err))
    torch = engine["torch"]
    try:
        from .model import NUM_THREADS
        torch.set_num_threads(NUM_THREADS)
    except Exception:  # noqa: BLE001
        pass
    X_t = torch.as_tensor(arr, dtype=torch.float64)
    names = tuple(V11_COMPONENT_NAMES) + ("max_utilization",)
    models, records = [], []
    for idx, name in enumerate(names):
        col = Y[:, idx:idx + 1] if idx < 6 else u
        try:
            rec, model, _ = _fit_one_output(
                engine, X_t, torch.as_tensor(col, dtype=torch.float64), index=idx,
                output_name=name, d=arr.shape[1], n=arr.shape[0], seed=int(seed),
                max_iters=int(FIT_MAX_ITERS if max_iters is None else max_iters))
        except Exception as exc:  # noqa: BLE001
            return ScalarFit(status="unavailable", reason="output_fit_failed",
                             detail=f"{name}: {type(exc).__name__}: {exc}")
        models.append(model)
        records.append(rec)
    model = engine["ModelListGP"](*models)
    model.eval()
    mh = hashlib.sha256(_canonical({"X": arr.tolist(), "Y": Y.tolist(),
                                    "u": u.reshape(-1).tolist(), "seed": int(seed),
                                    "records": records}).encode()).hexdigest()
    return ScalarFit(status="ok", reason="ok", model=model, train_X=arr.copy(),
                     model_hash=mh, timing_s=time.perf_counter() - started,
                     library_versions=library_versions())


class PredictedSizeCompositeObjective:
    """``U = -(sum(6 acoustic samples) + w*((max(0,u_sample-1))/t)^2)`` per MC sample."""

    def __init__(self, soft_penalty, *, n_components: int = 6, size_index: int = 6,
                 policy: str = PREDICTED_POLICY_LABEL):
        self.soft_penalty = None if soft_penalty is None else {
            "weight": float(soft_penalty["weight"]),
            "tolerance": float(soft_penalty["tolerance"])}
        self.n_components = int(n_components)
        self.size_index = int(size_index)
        self.policy = policy

    def __call__(self, samples, X=None):
        from .metric_size_acquisition import SizeObjectiveUnavailable, REASON_DTYPE, \
            REASON_SHAPE, REASON_N_COMPONENTS
        import torch
        if not isinstance(samples, torch.Tensor) or samples.dtype != torch.float64:
            raise SizeObjectiveUnavailable(REASON_DTYPE, "samples must be a float64 tensor")
        if samples.ndim < 3 or int(samples.shape[-1]) <= self.size_index:
            raise SizeObjectiveUnavailable(REASON_N_COMPONENTS,
                                           f"need {self.size_index + 1} outputs")
        acoustic = samples[..., :self.n_components].sum(dim=-1)
        u = samples[..., self.size_index]
        if self.soft_penalty is None:
            penalty = torch.zeros_like(u)
        else:
            over = torch.clamp(u - 1.0, min=0.0) / float(self.soft_penalty["tolerance"])
            penalty = float(self.soft_penalty["weight"]) * over * over
        return -(acoustic + penalty)

    def sample_profile(self, samples):
        """Report expected nonlinear penalty, penalty at mean, and per-sample spread."""
        u = samples[..., self.size_index]
        acoustic = samples[..., :self.n_components].sum(dim=-1)
        penalty = canonical_size_penalty_per_sample(u, self.soft_penalty)
        mean_u = u.mean(dim=0)
        penalty_at_mean = canonical_size_penalty_per_sample(
            mean_u, self.soft_penalty)
        return {
            "expected_nonlinear_penalty": penalty.mean(dim=0).detach().cpu().numpy(),
            "penalty_at_posterior_mean": penalty_at_mean.detach().cpu().numpy(),
            "utilization_mean": mean_u.detach().cpu().numpy(),
            "utilization_sd": u.std(dim=0).detach().cpu().numpy(),
            "acoustic_mean": acoustic.mean(dim=0).detach().cpu().numpy(),
        }


def build_predicted_size_acquisition(model_result, *, soft_penalty, acq_seed: int = 0,
                                     sample_shape: int = 128, X_baseline=None,
                                     X_pending=None) -> dict:
    """Build qLogNEI with predicted-size utility; tagged unavailable on failure."""
    from .metric_model import STATUS_OK
    from .metric_objective import build_metric_acquisition
    if model_result is None or getattr(model_result, "status", None) != STATUS_OK \
            or getattr(model_result, "model", None) is None:
        return {"status": "unavailable", "reason": "model_unavailable"}
    baseline = X_baseline if X_baseline is not None else getattr(model_result, "train_X", None)
    if baseline is None:
        return {"status": "unavailable", "reason": "no_baseline"}
    objective = PredictedSizeCompositeObjective(soft_penalty)
    try:
        acq = build_metric_acquisition(
            model_result, acq_seed=acq_seed, sample_shape=sample_shape,
            X_baseline=baseline, X_pending=X_pending, objective_fn=objective,
            policy_override=PREDICTED_POLICY_LABEL)
    except Exception as exc:  # noqa: BLE001
        return {"status": "unavailable", "reason": "acquisition_failed", "detail": str(exc)}
    if acq.status != STATUS_OK:
        return {"status": "unavailable", "reason": acq.reason, "detail": acq.detail}
    identity = hashlib.sha256(_canonical({
        "policy": PREDICTED_POLICY_LABEL, "soft_penalty": objective.soft_penalty,
        "model_hash": str(getattr(model_result, "model_hash", "")),
        "acq_seed": int(acq_seed), "sample_shape": int(sample_shape)}).encode()).hexdigest()
    return {"status": STATUS_OK, "reason": "ok", "acq": acq.acq,
            "acquisition_result": acq, "objective": objective,
            "policy": PREDICTED_POLICY_LABEL,
            "size_authority": AUTHORITY_PREDICTED_SIZE, "identity_hash": identity}


def predict_size_aware_with_uncertainty(model_result, X, *, soft_penalty,
                                        acq_seed: int = 0, n_samples: int = 256) -> dict:
    """Acoustic posterior + predicted utilization posterior + expected nonlinear penalty."""
    from .metric_benchmark import _posterior_mean_sd
    if model_result is None or getattr(model_result, "model", None) is None:
        return {"status": "unavailable", "reason": "model_unavailable"}
    arr = np.asarray(X, dtype=float)
    out = _posterior_mean_sd(model_result.model, arr)
    if out is None:
        return {"status": "unavailable", "reason": "posterior_failed"}
    mean, sd = out
    if mean.shape[1] != 7:
        return {"status": "unavailable", "reason": "component_mismatch"}
    acoustic_mean = mean[:, :6].sum(axis=1)
    u_mean, u_sd = mean[:, 6], sd[:, 6]
    expected_pen = expected_size_penalty_gaussian(u_mean, u_sd, soft_penalty)
    pen_mean = canonical_size_penalty_per_sample(u_mean, soft_penalty)
    return {
        "status": "ok", "size_authority": AUTHORITY_PREDICTED_SIZE,
        "acoustic_mean": acoustic_mean,
        "utilization_mean": u_mean, "utilization_sd": u_sd,
        "expected_nonlinear_penalty": expected_pen,
        "penalty_at_posterior_mean": np.asarray(pen_mean, dtype=float),
        "predicted_total_mean": acoustic_mean + expected_pen,
        "note": ("predicted total uses E[nonlinear penalty(U)] under the latent posterior; "
                 "penalty at the posterior mean is diagnostic only")}


# ------------------------------------------------------------------ residual correction (D)


def fit_descriptor_residual(descriptor_train, exact_train) -> dict:
    """Least-squares residual correction from cheap descriptor to exact size target."""
    d = np.asarray(descriptor_train, dtype=float)
    y = np.asarray(exact_train, dtype=float)
    if d.ndim == 1:
        d = d[:, None]
    if d.ndim != 2 or y.ndim != 1 or d.shape[0] != y.size or d.shape[0] < 2:
        return {"status": "unavailable", "reason": "insufficient_descriptor_rows"}
    A = np.column_stack([np.ones(d.shape[0]), d])
    coeff, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ coeff
    return {"status": "ok", "coefficients": coeff.tolist(),
            "residual_sd": float(np.std(resid, ddof=1)) if y.size > 2 else None}


def predict_with_descriptor_residual(model, descriptor) -> np.ndarray:
    d = np.asarray(descriptor, dtype=float)
    if d.ndim == 1:
        d = d[:, None]
    coeff = np.asarray(model["coefficients"], dtype=float)
    return coeff[0] + d @ coeff[1:]


# ------------------------------------------------------------------ two-stage shortlist


def shortlist_reconcile(*, candidate_ids: Sequence[str], acoustic_mean,
                        predicted_utilization, predicted_utilization_sd=None,
                        soft_penalty, exact_utilization=None, shortlist_n: int = 12,
                        acquisition_scores=None) -> dict:
    """Two-stage selection: broad predicted ranking -> small shortlist -> measured reconcile.

    Exact holdout utilization is supplied only for reconciliation evaluation and is never
    used to rank the broad pool or the predicted shortlist.  When ``exact_utilization`` is
    absent the result stays at the predicted-size stage (no fake measured authority).
    """
    ids = [str(c) for c in candidate_ids]
    n = len(ids)
    acoustic = np.asarray(acoustic_mean, dtype=float).reshape(-1)
    if acoustic.size != n:
        return {"status": "unavailable", "reason": "shape_mismatch"}
    u_pred = np.asarray(predicted_utilization, dtype=float).reshape(-1)
    if u_pred.size != n:
        return {"status": "unavailable", "reason": "shape_mismatch"}
    pred_pen = np.atleast_1d(canonical_size_penalty_per_sample(u_pred, soft_penalty))
    if predicted_utilization_sd is not None:
        expected_pen = expected_size_penalty_gaussian(
            u_pred, predicted_utilization_sd, soft_penalty)
    else:
        expected_pen = pred_pen
    broad_total = acoustic + expected_pen
    if acquisition_scores is not None:
        acq = np.asarray(acquisition_scores, dtype=float).reshape(-1)
        if acq.size != n or not np.all(np.isfinite(acq)):
            return {"status": "unavailable", "reason": "invalid_acquisition_scores"}
        broad_order = sorted(range(n), key=lambda i: (-float(acq[i]), ids[i]))
        ranking_basis = "acquisition_scores"
    else:
        broad_order = sorted(range(n), key=lambda i: (float(broad_total[i]), ids[i]))
        ranking_basis = "predicted_total_mean"
    k = max(1, min(int(shortlist_n), n))
    shortlist = broad_order[:k]
    result = {
        "status": "ok", "n_candidates": n, "shortlist_n": k,
        "broad_ranking_basis": ranking_basis,
        "shortlist_ids": [ids[i] for i in shortlist],
        "size_authority": AUTHORITY_PREDICTED_SIZE,
        "predicted": {
            "utilization_mean": u_pred.tolist(),
            "penalty_at_mean": pred_pen.tolist(),
            "expected_nonlinear_penalty": expected_pen.tolist(),
            "predicted_total_mean": broad_total.tolist(),
            "utilization_sd": (None if predicted_utilization_sd is None
                               else np.asarray(predicted_utilization_sd, dtype=float).tolist()),
        },
        "selected_predicted_stage": ids[broad_order[0]],
    }
    if exact_utilization is None:
        result["reconciliation"] = {
            "status": "not_measured", "reason": "no canonical mesh utilization supplied",
            "authority": None}
        return result
    u_exact = np.asarray(exact_utilization, dtype=float).reshape(-1)
    exact_pen = np.atleast_1d(canonical_size_penalty_per_sample(u_exact, soft_penalty))
    exact_total = acoustic + exact_pen
    true_best = float(np.min(exact_total))
    true_top_k = set(np.argsort(exact_total, kind="mergesort")[:k].tolist())
    shortlist_exact_best = float(np.min(exact_total[shortlist]))
    reconcile_order = sorted(shortlist, key=lambda i: (float(exact_total[i]), ids[i]))
    selected = reconcile_order[0]
    result["reconciliation"] = {
        "status": "ok", "size_authority": AUTHORITY_EXACT,
        "shortlist_recall": float(len(set(shortlist) & true_top_k) / k),
        "shortlist_best_actual_total": shortlist_exact_best,
        "selected_id": ids[selected],
        "selected_actual_total": float(exact_total[selected]),
        "selected_regret": float(exact_total[selected] - true_best),
        "broad_predicted_stage_regret": float(exact_total[broad_order[0]] - true_best),
        "reconcile_improved_rank": bool(exact_total[selected] <= exact_total[broad_order[0]]),
        "exact_utilization": u_exact.tolist(),
        "exact_penalty": exact_pen.tolist(),
        "exact_total": exact_total.tolist(),
    }
    return result


__all__ = [
    "PREDICTED_POLICY_LABEL", "AUTHORITY_PREDICTED", "AUTHORITY_EXACT", "SIZE_TARGETS",
    "canonical_size_penalty_per_sample", "expected_size_penalty_gaussian",
    "record_from_predicted_size", "PredictedSizeFit", "fit_size_target_gp",
    "predict_size_target", "evaluate_size_prediction", "fit_acoustic_plus_size_model",
    "PredictedSizeCompositeObjective", "build_predicted_size_acquisition",
    "predict_size_aware_with_uncertainty", "fit_descriptor_residual",
    "predict_with_descriptor_residual", "shortlist_reconcile",
]
