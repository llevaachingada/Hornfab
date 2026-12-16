"""Fair offline benchmark for size-aware metric BO proposals (work order C6).

Deterministic finite-slate comparison on identical ordered holdout slates and identical
training rows.  Fits models through the existing pinned infrastructure (``metric_model`` /
``metric_objective`` / ``metric_size_acquisition``); no solver, mesher or GPU call.

Methods on each slate:
* ``scalar_total_gp_qlognei`` -- one-output GP on the actual total J/F + qLogNEI;
* ``acoustic_only_composite_qlognei`` -- six-output acoustic composite + qLogNEI (no size);
* ``size_aware_composite_qlognei`` -- six-output acoustic composite + exact size table;
* ``scalar_posterior_mean`` and ``composite_posterior_mean`` -- ranking by posterior mean;
* ``random`` and ``sobol`` -- deterministic finite-slate baselines.

The pilot decision rule is provisional research logic, not a production release.  Fewer than
three independent slates or fewer than 150 training rows yields ``NOT TESTED``, never a pass.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

BENCHMARK_SCHEMA = "metric-bo-offline-benchmark-v1"
DECISION_SCHEMA = "metric-bo-pilot-decision-v1"
PREREGISTERED_TOLERANCE = 0.0
SLATE_MIN_ROWS = 30
N_SLATES = 3
CONSERVATIVE_TRAIN_ROWS = 150
TOPDECILE_REGRESSION_LIMIT = 0.25
CPU_OVERHEAD_LIMIT_RATIO = 4.0

METHODS = (
    "scalar_total_gp_qlognei",
    "acoustic_only_composite_qlognei",
    "size_aware_composite_qlognei",
    "scalar_posterior_mean",
    "composite_posterior_mean",
    "random",
    "sobol",
)
SCALAR_METHOD = "scalar_total_gp_qlognei"
ACOUSTIC_METHOD = "acoustic_only_composite_qlognei"
SIZE_AWARE_METHOD = "size_aware_composite_qlognei"


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=float, allow_nan=False)


def dedupe_rows(rows: Iterable[Mapping]) -> tuple[list[dict], dict]:
    """Deduplicate physical observations and detect conflicting encoded vectors.

    Identity is tracked by both ``vector_digest`` and ``physical_id``: the same physical
    observation appearing twice is a duplicate; the same encoded vector or physical ID with
    different measurements is a conflict and all affected rows are quarantined.
    """
    out, by_vec, by_pid = [], {}, {}
    duplicates, conflicts = [], []
    sig_of = {
    }
    def _sig(row):
        return (
            tuple(round(float(v), 12) for v in (row.get("acoustic_components") or ())),
            None if row.get("size_cost") is None else round(float(row["size_cost"]), 12),
            None if row.get("total") is None else round(float(row["total"]), 12),
        )
    for row in rows:
        vec = str(row.get("vector_digest") or "")
        pid = str(row.get("physical_id") or "")
        sig = _sig(row)
        conflict = False
        if vec and vec in by_vec and by_vec[vec] != sig:
            conflicts.append(vec)
            conflict = True
        if pid and pid in by_pid and by_pid[pid] != sig:
            conflicts.append(pid)
            conflict = True
        if vec and vec in by_vec and by_vec[vec] == sig:
            duplicates.append(vec)
            continue
        if pid and pid in by_pid and by_pid[pid] == sig:
            duplicates.append(pid)
            continue
        if conflict:
            continue
        if vec:
            by_vec[vec] = sig
        if pid:
            by_pid[pid] = sig
        out.append(dict(row))
    if conflicts:
        bad_ids = set(conflicts)
        bad_vecs = {r["vector_digest"] for r in rows if r.get("vector_digest") in bad_ids}
        bad_pids = {r["physical_id"] for r in rows if r.get("physical_id") in bad_ids}
        out = [r for r in out
               if r.get("vector_digest") not in bad_ids
               and r.get("physical_id") not in bad_ids
               and r.get("vector_digest") not in bad_vecs
               and r.get("physical_id") not in bad_pids]
    return out, {"duplicates": sorted(set(duplicates)),
                 "conflicts": sorted(set(conflicts))}


def _parse_utc(value) -> float:
    from datetime import datetime
    if not isinstance(value, str) or not value.strip():
        raise ValueError("row has no created_utc; chronology cannot be assumed from order")
    text = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid created_utc {value!r}: {exc}") from exc
    if dt.tzinfo is None:
        raise ValueError(f"created_utc {value!r} is not timezone-aware")
    return dt.timestamp()


def sort_chronologically(rows: Sequence[Mapping]) -> list[dict]:
    """Sort explicit ISO timestamps first; equal timestamps keep stable input order."""
    decorated = []
    for i, row in enumerate(rows):
        ts = _parse_utc(row.get("created_utc"))
        decorated.append((ts, i, dict(row)))
    decorated.sort(key=lambda t: (t[0], t[1]))
    return [r for _, _, r in decorated]


def filter_near_duplicates(train: Sequence[Mapping], test: Sequence[Mapping], *,
                           tol: float | None = None) -> tuple[list[dict], list[dict]]:
    """Remove test rows within ``tol`` (inf-norm) of any training vector (leakage guard)."""
    from .data import NEAR_DUPLICATE_TOL
    limit = float(NEAR_DUPLICATE_TOL if tol is None else tol)
    train_vecs = np.asarray([r["vector"] for r in train], dtype=float)
    kept, removed = [], []
    for row in test:
        v = np.asarray(row["vector"], dtype=float)
        if train_vecs.size:
            dist = float(np.min(np.max(np.abs(train_vecs - v[None, :]), axis=1)))
            if dist <= limit:
                removed.append({"candidate_id": row.get("physical_id") or row.get("vector_digest"),
                                "distance": dist})
                continue
        kept.append(dict(row))
    return kept, removed


def make_slates(rows: Sequence[Mapping], *, slate_size: int = SLATE_MIN_ROWS,
                min_train: int = 40, n_slates: int = N_SLATES,
                near_duplicate_tol: float | None = None,
                require_chronology: bool = True) -> list[dict]:
    """Chronological forward slates with disjoint holdouts and leakage protection.

    Rows are explicitly sorted by ``created_utc`` (missing/invalid timestamps refuse); test
    rows within the near-duplicate tolerance of any training vector are removed and reported.
    """
    ordered = sort_chronologically(rows) if require_chronology else [dict(r) for r in rows]
    slates = []
    for s in range(int(n_slates)):
        start = int(min_train) + s * int(slate_size)
        stop = start + int(slate_size)
        if stop > len(ordered):
            break
        train = [dict(r) for r in ordered[:start]]
        test_raw = [dict(r) for r in ordered[start:stop]]
        test, removed = filter_near_duplicates(train, test_raw, tol=near_duplicate_tol)
        if len(test) < int(slate_size):
            # A slate with a leaked row is not silently enlarged; fewer rows are reported.
            pass
        slates.append({
            "slate_index": s,
            "train": train, "test": test,
            "n_train": start, "n_test": len(test),
            "requested_test": int(slate_size),
            "leakage_removed": removed,
            "chronology": [ordered[start]["created_utc"], ordered[stop - 1]["created_utc"]]
            if ordered and start < len(ordered) else [],
        })
    return slates


def _rank_order(scores: Sequence[float]) -> list[int]:
    arr = np.asarray(scores, dtype=float)
    finite = np.where(np.isfinite(arr), arr, -np.inf)
    # deterministic descending score, ties by original index
    return sorted(range(len(finite)), key=lambda i: (-float(finite[i]), i))


def _pearson(x, y) -> float | None:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 2 or np.std(x) == 0.0 or np.std(y) == 0.0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _rankdata(a):
    """Average ranks with ties handled correctly (1-based ranks, scipy-compatible)."""
    arr = np.asarray(a, dtype=float)
    order = np.argsort(arr, kind="mergesort")
    sorted_vals = arr[order]
    ranks = np.empty(arr.size, dtype=float)
    i = 0
    while i < arr.size:
        j = i + 1
        while j < arr.size and sorted_vals[j] == sorted_vals[i]:
            j += 1
        avg = 0.5 * (i + j - 1) + 1.0
        ranks[order[i:j]] = avg
        i = j
    return ranks


def spearman(x, y) -> float | None:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        return None
    rx, ry = _rankdata(x), _rankdata(y)
    return _pearson(rx, ry)


def slate_metrics(*, actual, scores, k_values=(1, 3, 5), predicted=None,
                  pred_sd=None) -> dict:
    """Selection metrics on one ordered finite slate (lower actual is better).

    Nonfinite acquisition scores are never ranked: the method is reported invalid.
    """
    act = np.asarray(actual, dtype=float)
    sc = np.asarray(scores, dtype=float)
    n = int(act.size)
    if n == 0:
        return {"n": 0, "valid": False, "reason": "empty_slate"}
    bad_scores = int(np.count_nonzero(~np.isfinite(sc)))
    bad_actual = int(np.count_nonzero(~np.isfinite(act)))
    if bad_scores or bad_actual:
        return {"n": n, "valid": False,
                "reason": "nonfinite_scores" if bad_scores else "nonfinite_actual",
                "nonfinite_scores": bad_scores, "nonfinite_actual": bad_actual}
    order = _rank_order(sc)
    best_actual = float(np.min(act))
    metrics: dict = {"n": n, "valid": True, "best_actual": best_actual}
    for k in k_values:
        kk = min(int(k), n)
        sel = act[order[:kk]]
        metrics[f"best_at_{k}"] = float(np.min(sel))
        metrics[f"regret_at_{k}"] = float(np.min(sel) - best_actual)
        metrics[f"median_actual_top{k}"] = float(np.median(sel))
    top_n = max(1, int(math.ceil(0.1 * n)))
    true_top = set(np.argsort(act, kind="mergesort")[:top_n].tolist())
    chosen_top = set(order[:top_n])
    metrics["top_decile_n"] = int(top_n)
    metrics["top_decile_recall"] = float(len(true_top & chosen_top) / top_n)
    metrics["top1_index"] = int(order[0])
    metrics["top1_actual"] = float(act[order[0]])
    rho = spearman(sc, -act)
    metrics["spearman_scores_vs_neg_actual"] = rho
    metrics["spearman_ties"] = bool(np.unique(sc).size < sc.size)
    metrics["nonfinite_scores"] = 0
    if predicted is not None:
        pred = np.asarray(predicted, dtype=float)
        metrics["mae_predicted_vs_actual"] = float(np.mean(np.abs(pred - act)))
        if pred_sd is not None:
            sd = np.asarray(pred_sd, dtype=float)
            covered = np.abs(pred - act) <= 1.645 * sd
            metrics["interval_coverage_90"] = float(np.mean(covered))
            metrics["interval_width_90_mean"] = float(np.mean(2.0 * 1.645 * sd))
            metrics["interval_label"] = "latent_posterior_90pct (observation noise excluded)"
    return metrics


# ------------------------------------------------------------------ model fitting helpers


@dataclass(frozen=True)
class ScalarFit:
    status: str
    reason: str
    detail: str | None = None
    model: Any = field(default=None, repr=False, compare=False)
    train_X: np.ndarray | None = field(default=None, repr=False, compare=False)
    model_hash: str = ""
    timing_s: float | None = None
    library_versions: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def fit_scalar_gp(X, y, *, seed: int = 0, max_iters: int | None = None) -> ScalarFit:
    """Fit the scalar total-J/F baseline GP using the existing pinned engine."""
    from .metric_model import (
        FIT_MAX_ITERS, _fit_one_output, _import_engine, library_versions)
    started = time.perf_counter()
    arr = np.asarray(X, dtype=np.float64)
    target = np.asarray(y, dtype=np.float64).reshape(-1, 1)
    if arr.ndim != 2 or target.shape[0] != arr.shape[0] or not (
            np.all(np.isfinite(arr)) and np.all(np.isfinite(target))):
        return ScalarFit(status="unavailable", reason="invalid_training_data",
                         timing_s=time.perf_counter() - started)
    engine, import_error = _import_engine()
    if engine is None:
        return ScalarFit(status="unavailable", reason="capability_missing",
                         detail=str(import_error),
                         timing_s=time.perf_counter() - started)
    torch = engine["torch"]
    try:
        from .model import NUM_THREADS
        torch.set_num_threads(NUM_THREADS)
    except Exception:  # noqa: BLE001
        pass
    try:
        record, model, warnings_seen = _fit_one_output(
            engine, torch.as_tensor(arr, dtype=torch.float64),
            torch.as_tensor(target, dtype=torch.float64), index=0, output_name="scalar_total",
            d=arr.shape[1], n=arr.shape[0], seed=int(seed),
            max_iters=int(FIT_MAX_ITERS if max_iters is None else max_iters))
        model.eval()
    except Exception as exc:  # noqa: BLE001
        return ScalarFit(status="unavailable", reason="output_fit_failed",
                         detail=f"{type(exc).__name__}: {exc}",
                         timing_s=time.perf_counter() - started)
    model_hash = hashlib.sha256(_canonical({
        "X": arr.tolist(), "y": target.reshape(-1).tolist(), "seed": int(seed),
        "record": record}).encode()).hexdigest()
    return ScalarFit(status="ok", reason="ok", model=model, train_X=arr.copy(),
                     model_hash=model_hash, timing_s=time.perf_counter() - started,
                     library_versions=library_versions())


def _posterior_mean_sd(model, X) -> tuple[np.ndarray, np.ndarray] | None:
    from .metric_model import _import_engine
    engine, _ = _import_engine()
    if engine is None:
        return None
    torch = engine["torch"]
    try:
        with torch.no_grad():
            post = model.posterior(torch.as_tensor(np.asarray(X, dtype=np.float64),
                                                   dtype=torch.float64))
            mean = post.mean.detach().cpu().numpy().astype(np.float64)
            var = post.variance.detach().cpu().numpy().astype(np.float64)
        return mean, np.sqrt(np.maximum(var, 0.0))
    except Exception:  # noqa: BLE001
        return None


def _rows_arrays(rows):
    X = np.asarray([r["vector"] for r in rows], dtype=np.float64)
    Y = np.asarray([r["acoustic_components"] for r in rows], dtype=np.float64)
    total = np.asarray([r["total"] for r in rows], dtype=np.float64)
    return X, Y, total


def _multi_artifact(X, Y, total, component_names):
    from .metric_contracts import MetricTrainingArtifact, sha256_json
    J = np.asarray(total, dtype=float).reshape(-1, 1)
    metadata = {"objective_version": 11, "component_names": list(component_names),
                "bounds_hash": "benchmark-bounds-v1"}
    checksum = sha256_json({"X": X.tolist(), "J": J.tolist(), "Y": Y.tolist(),
                            "metadata": metadata})
    return MetricTrainingArtifact(
        status="ok", objective_version=11,
        feature_names=tuple(f"x{i}" for i in range(X.shape[1])),
        component_names=tuple(component_names), X=X, J=J, Y_components=Y,
        observation_ids=tuple(f"train-{i:04d}" for i in range(X.shape[0])),
        selected_ids=tuple(f"train-{i:04d}" for i in range(X.shape[0])),
        metadata=metadata, checksum=checksum)


def evaluate_slate(train_rows: Sequence[Mapping], test_rows: Sequence[Mapping], *,
                   seed: int = 0, sample_shape: int = 128,
                   chunk_size: int = 64) -> dict:
    """Fit both models once and evaluate every method on one fixed ordered slate."""
    from .metric_contracts import V11_COMPONENT_NAMES
    from .metric_model import fit_metric_model
    from .metric_objective import build_metric_acquisition, evaluate_metric_candidates
    from .metric_size_acquisition import (
        build_size_aware_acquisition,
        evaluate_size_aware_candidates,
        evaluate_size_aware_slate,
        predict_size_aware_total,
    )
    from .metric_size_authority import (
        AUTHORITY_SOLVED_MESH,
        build_cost_table,
        record_from_measured_size,
    )
    from scipy.stats import qmc

    if len(train_rows) < 2 or not test_rows:
        return {"status": "unavailable", "reason": "insufficient_rows"}
    X_tr, Y_tr, J_tr = _rows_arrays(train_rows)
    X_te, Y_te, J_te = _rows_arrays(test_rows)
    # Immutable cost table for the entire slate (training baseline + test candidates).
    recs = []
    for row in list(train_rows) + list(test_rows):
        rec = {"status": "mesh_measured", "source": "solved_mesh_bbox",
               "accuracy": "mesh_bounds", "max_utilization": row.get("size_utilization"),
               "width_mm": row.get("width_mm"), "height_mm": row.get("height_mm"),
               "depth_mm": row.get("depth_mm")}
        recs.append(record_from_measured_size(
            vector=row["vector"], size_record=rec,
            soft_penalty=row.get("soft_penalty"),
            design_hash=str(row.get("design_hash") or ""),
            mesh_hash=str(row.get("mesh_hash") or ""),
            observation_id=str(row.get("physical_id") or ""),
            authority=AUTHORITY_SOLVED_MESH))
    try:
        table = build_cost_table(recs, soft_penalty=test_rows[0].get("soft_penalty"))
        for row in test_rows:
            hit = table.lookup(row["vector"])
            if not hit.ok:
                raise ValueError(f"cost table lookup failed: {hit.reason}")
    except Exception as exc:  # noqa: BLE001
        return {"status": "unavailable", "reason": "cost_table_invalid",
                "detail": f"{type(exc).__name__}: {exc}"}
    methods: dict = {}
    started = time.perf_counter()
    scalar = fit_scalar_gp(X_tr, J_tr, seed=seed)
    scalar_fit_s = time.perf_counter() - started
    started = time.perf_counter()
    # The composite artifact's J column is the acoustic component sum (same schema contract);
    # size cost is carried by the immutable cost table, never baked into the acoustic artifact.
    artifact = _multi_artifact(X_tr, Y_tr, Y_tr.sum(axis=1), V11_COMPONENT_NAMES)
    composite = fit_metric_model(artifact, seed=seed)
    composite_fit_s = time.perf_counter() - started
    if scalar.ok:
        t0 = time.perf_counter()
        acq = build_metric_acquisition(scalar, acq_seed=seed, sample_shape=sample_shape,
                                       X_baseline=X_tr)
        scores = evaluate_metric_candidates(acq, X_te, chunk_size=chunk_size) if acq.status == "ok" \
            else None
        methods[SCALAR_METHOD] = {
            "status": ("ok" if scores is not None and scores.ok else "unavailable"),
            "scores": None if scores is None or scores.values is None else scores.values.tolist(),
            "fit_s": scalar_fit_s, "proposal_s": time.perf_counter() - t0}
        mean_sd = _posterior_mean_sd(scalar.model, X_te)
        if mean_sd is not None:
            mean, sd = mean_sd
            methods["scalar_posterior_mean"] = {
                "status": "ok", "scores": (-mean.reshape(-1)).tolist(),
                "predicted": mean.reshape(-1).tolist(), "pred_sd": sd.reshape(-1).tolist(),
                "fit_s": scalar_fit_s, "proposal_s": None}
    if composite.ok:
        t0 = time.perf_counter()
        acoustic_acq = build_metric_acquisition(
            composite, acq_seed=seed, sample_shape=sample_shape, X_baseline=X_tr)
        acc_scores = (evaluate_metric_candidates(acoustic_acq, X_te, chunk_size=chunk_size)
                      if acoustic_acq.status == "ok" else None)
        methods[ACOUSTIC_METHOD] = {
            "status": ("ok" if acc_scores is not None and acc_scores.ok else "unavailable"),
            "scores": None if acc_scores is None or acc_scores.values is None
            else acc_scores.values.tolist(),
            "fit_s": composite_fit_s, "proposal_s": time.perf_counter() - t0}
        t0 = time.perf_counter()
        size_acq = build_size_aware_acquisition(
            composite, table, acq_seed=seed, sample_shape=sample_shape, X_baseline=X_tr)
        sz_scores = (evaluate_size_aware_candidates(size_acq, X_te, chunk_size=chunk_size)
                     if size_acq.ok else None)
        methods[SIZE_AWARE_METHOD] = {
            "status": ("ok" if sz_scores is not None and sz_scores.ok else "unavailable"),
            "reason": None if sz_scores is None or sz_scores.ok else sz_scores.reason,
            "scores": None if sz_scores is None or sz_scores.values is None
            else sz_scores.values.tolist(),
            "fit_s": composite_fit_s, "proposal_s": time.perf_counter() - t0}
        pred = predict_size_aware_total(composite, table, X_te)
        if pred["status"] == "ok":
            methods["composite_posterior_mean"] = {
                "status": "ok",
                "scores": (-pred["predicted_total_mean"]).tolist(),
                "predicted": pred["predicted_total_mean"].tolist(),
                "pred_sd": pred["predicted_total_sd"].tolist(),
                "acoustic_mean": pred["acoustic_mean"].tolist(),
                "size_cost": pred["size_cost"].tolist(),
                "fit_s": composite_fit_s, "proposal_s": None}
        slate = evaluate_size_aware_slate(
            composite, table, X_baseline=X_tr, X_candidates=X_te, acq_seed=seed,
            sample_shape=sample_shape, chunk_size=chunk_size)
        methods[ACOUSTIC_METHOD]["slate_status"] = slate.get("status")
    # deterministic baselines
    rng = np.random.default_rng(int(seed))
    methods["random"] = {"status": "ok", "scores": rng.random(len(test_rows)).tolist(),
                         "fit_s": 0.0, "proposal_s": 0.0}
    sobol = qmc.Sobol(d=1, scramble=True, seed=int(seed))
    methods["sobol"] = {"status": "ok",
                        "scores": sobol.random(len(test_rows)).reshape(-1).tolist(),
                        "fit_s": 0.0, "proposal_s": 0.0}

    out_methods = {}
    for name, payload in methods.items():
        entry = {"status": payload.get("status"),
                 "fit_s": payload.get("fit_s"), "proposal_s": payload.get("proposal_s")}
        if payload.get("scores") is not None:
            entry.update(slate_metrics(
                actual=J_te, scores=payload["scores"],
                predicted=payload.get("predicted"), pred_sd=payload.get("pred_sd")))
            entry["scores"] = payload["scores"]
            if payload.get("predicted") is not None:
                entry["predicted"] = payload["predicted"]
                entry["pred_sd"] = payload["pred_sd"]
            if payload.get("acoustic_mean") is not None:
                entry["acoustic_mean"] = payload["acoustic_mean"]
                entry["size_cost"] = payload["size_cost"]
        else:
            entry["reason"] = payload.get("reason") or "unavailable"
        out_methods[name] = entry
    return {
        "status": "ok", "seed": int(seed),
        "n_train": len(train_rows), "n_test": len(test_rows),
        "test_actual_total": J_te.tolist(),
        "table_id": table.table_id,
        "scalar_model_hash": scalar.model_hash,
        "composite_model_hash": composite.model_hash,
        "scalar_fit_status": scalar.status,
        "composite_fit_status": composite.status,
        "methods": out_methods,
    }


MODELING_IDENTITY_FIELDS = (
    "brief_content_hash", "objective_version", "fitness_id", "source", "mounting",
    "family", "family_implementation", "active_keys", "encoding_transform",
    "bounds_identity", "soft_penalty", "mesh_spec_hash", "solve_spec_hash",
    "grid_signature", "fidelity", "mode", "library_pins")
BOUNDS_ONLY_FIELDS = ("bounds_identity",)


def compare_modeling_identity(a: Mapping, b: Mapping) -> list[str]:
    """Fields on which two run contexts may not share one modelling cohort."""
    mismatches = []
    for field in MODELING_IDENTITY_FIELDS:
        if field in BOUNDS_ONLY_FIELDS:
            continue
        if a.get(field) != b.get(field):
            mismatches.append(field)
    return mismatches


def check_identity_group(identities: Sequence[Mapping], *,
                         allow_reencode_bounds: bool = False) -> dict:
    """Verify one compatible modelling identity; bounds-only differences need re-encoding."""
    if not identities:
        return {"compatible": False, "reason": "no_identities", "mismatches": [],
                "reencode_required": False}
    anchor = identities[0]
    all_mismatches: dict = {}
    bounds_differ = False
    for i, other in enumerate(identities[1:], start=1):
        mm = compare_modeling_identity(anchor, other)
        if mm:
            all_mismatches[f"run{i}"] = mm
        if anchor.get("bounds_identity") != other.get("bounds_identity"):
            bounds_differ = True
    active_keys_equal = all(a.get("active_keys") == anchor.get("active_keys")
                            for a in identities)
    if all_mismatches:
        return {"compatible": False, "reason": "modeling_identity_mismatch",
                "mismatches": all_mismatches, "reencode_required": False}
    if bounds_differ:
        if allow_reencode_bounds and active_keys_equal:
            return {"compatible": True, "reason": "bounds_differ_reencode_common_space",
                    "mismatches": {}, "reencode_required": True,
                    "anchor_bounds_identity": anchor.get("bounds_identity")}
        return {"compatible": False, "reason": "bounds_identity_mismatch_no_reencode",
                "mismatches": {"bounds_identity": ["differs"]}, "reencode_required": False}
    return {"compatible": True, "reason": "exact_identity_match", "mismatches": {},
            "reencode_required": False}


def paired_regret_summary(slate_results: Sequence[Mapping], *, k: int = 3) -> dict:
    """Median paired regret improvement (scalar - composite) across slates."""
    paired = []
    for s in slate_results:
        sc = (s.get("methods") or {}).get(SCALAR_METHOD) or {}
        sz = (s.get("methods") or {}).get(SIZE_AWARE_METHOD) or {}
        if sc.get("status") == "ok" and sz.get("status") == "ok" and sc.get("valid", True) \
                and sz.get("valid", True):
            paired.append({"slate_index": s.get("slate_index"),
                           "scalar_regret": float(sc.get(f"regret_at_{k}")),
                           "composite_regret": float(sz.get(f"regret_at_{k}")),
                           "improvement": float(sc.get(f"regret_at_{k}")
                                                - sz.get(f"regret_at_{k}"))})
    improvements = [p["improvement"] for p in paired]
    return {
        "schema": "metric-bo-paired-regret-v1", "k": int(k), "n_paired_slates": len(paired),
        "per_slate": paired,
        "median_paired_improvement": (float(np.median(improvements))
                                      if improvements else None),
        "wins": int(sum(1 for v in improvements if v > 1e-12)),
        "ties": int(sum(1 for v in improvements if abs(v) <= 1e-12)),
        "losses": int(sum(1 for v in improvements if v < -1e-12)),
    }


def training_size_sensitivity(slate_results_by_train: Mapping[int, Sequence[Mapping]]
                              ) -> dict:
    """Exploratory learning-curve table separated from formal cohort admission."""
    rows = {}
    for n_train in sorted(slate_results_by_train):
        results = list(slate_results_by_train[n_train])
        rows[str(n_train)] = {
            "n_train": int(n_train),
            "n_slates": len(results),
            "aggregate": aggregate_results(results),
            "paired_regret": paired_regret_summary(results),
            "exploratory_only": True,
        }
    return {"schema": "metric-bo-training-size-sensitivity-v1",
            "study_kind": "exploratory_training_size_sensitivity",
            "formal_cohort_admission": False,
            "rows": rows}


def aggregate_results(slate_results: Sequence[Mapping]) -> dict:
    """Aggregate per-method metrics across slates (mean/median of finite values)."""
    agg: dict = {"slates": len(slate_results), "methods": {}}
    for method in METHODS:
        entries = [s["methods"][method] for s in slate_results
                   if s.get("status") == "ok" and method in s.get("methods", {})]
        ok = [e for e in entries if e.get("status") == "ok" and e.get("n")
              and e.get("valid", True)]
        out: dict = {"n_slates": len(entries), "n_ok": len(ok)}
        if ok:
            keys = [k for k in ok[0] if k not in ("status", "scores", "predicted", "pred_sd",
                                                   "acoustic_mean", "size_cost", "reason",
                                                   "interval_label")]
            for key in keys:
                vals = [e[key] for e in ok if isinstance(e.get(key), (int, float))]
                if vals:
                    out[key] = {"mean": float(np.mean(vals)),
                                "median": float(np.median(vals))}
        agg["methods"][method] = out
    return agg


def pilot_decision(slate_results: Sequence[Mapping], *, training_rows_max: int,
                   preregistered_tolerance: float = PREREGISTERED_TOLERANCE,
                   fidelity_note: str = "exact same-fidelity comparison; no mixed screen/verify",
                   parity_ok: bool = True, independent_runs: int | None = None,
                   secondary_benefit: bool | None = None,
                   study_kind: str = "exploratory_training_size_sensitivity") -> dict:
    """Apply the provisional pilot decision rule; insufficient data is NOT TESTED.

    Correlated forward slates from one run are never reported as independent run-level
    validation.  ``secondary_benefit`` supports an explicit tie on median paired regret
    improvement (e.g. better MAE/calibration or measured-size authority benefit).
    """
    n_slates = len(slate_results)
    test_sizes = [int(s.get("n_test", 0)) for s in slate_results]
    reasons = []
    all_ok = all(
        s.get("status") == "ok"
        and s["methods"].get(SCALAR_METHOD, {}).get("status") == "ok"
        and s["methods"].get(SIZE_AWARE_METHOD, {}).get("status") == "ok"
        and s["methods"].get(ACOUSTIC_METHOD, {}).get("status") == "ok"
        and s["methods"].get(SCALAR_METHOD, {}).get("valid", True)
        and s["methods"].get(SIZE_AWARE_METHOD, {}).get("valid", True)
        and s["methods"].get(ACOUSTIC_METHOD, {}).get("valid", True)
        for s in slate_results)
    if not parity_ok:
        reasons.append("parity_or_identity_check_failed")
    if n_slates < N_SLATES:
        reasons.append(f"fewer_than_{N_SLATES}_slates")
    if any(sz < SLATE_MIN_ROWS for sz in test_sizes):
        reasons.append(f"slate_smaller_than_{SLATE_MIN_ROWS}")
    if int(training_rows_max) < CONSERVATIVE_TRAIN_ROWS:
        reasons.append(f"training_rows_below_{CONSERVATIVE_TRAIN_ROWS}")
    if not all_ok:
        reasons.append("method_fit_or_proposal_unavailable")
    validation_level = ("independent_run_level" if independent_runs is not None
                        and independent_runs >= 2 else "correlated_forward_slates_single_run")
    if reasons:
        return {"schema": DECISION_SCHEMA, "status": "NOT TESTED", "reasons": reasons,
                "n_slates": n_slates, "test_sizes": test_sizes,
                "training_rows_max": int(training_rows_max),
                "study_kind": study_kind, "formal_cohort_admission": False,
                "independent_runs": independent_runs,
                "validation_level": validation_level,
                "independent_run_level_validated": False,
                "preregistered_tolerance": float(preregistered_tolerance),
                "fidelity_note": fidelity_note, "promotion": "HOLD (not tested)"}
    no_worse = 0
    recall_ok = True
    overhead_ok = True
    per_slate = []
    for s in slate_results:
        sc = s["methods"][SCALAR_METHOD]
        sz = s["methods"][SIZE_AWARE_METHOD]
        no_worse_here = float(sz["best_at_3"]) <= float(sc["best_at_3"]) + preregistered_tolerance
        no_worse += int(no_worse_here)
        recall_reg = float(sc["top_decile_recall"]) - float(sz["top_decile_recall"])
        if recall_reg > TOPDECILE_REGRESSION_LIMIT:
            recall_ok = False
        sc_time = float(sc.get("fit_s") or 0.0) + float(sc.get("proposal_s") or 0.0)
        sz_time = float(sz.get("fit_s") or 0.0) + float(sz.get("proposal_s") or 0.0)
        if sc_time > 0.0 and sz_time > CPU_OVERHEAD_LIMIT_RATIO * sc_time:
            overhead_ok = False
        per_slate.append({"slate_index": s.get("slate_index"),
                          "composite_top3_no_worse": bool(no_worse_here),
                          "top_decile_recall_regression": float(recall_reg),
                          "scalar_time_s": sc_time, "size_aware_time_s": sz_time})
    paired = paired_regret_summary(slate_results, k=3)
    median_imp = paired["median_paired_improvement"]
    if secondary_benefit is None:
        # derive a secondary benefit from posterior-mean MAE improvement if available
        maes = []
        for s in slate_results:
            pm_c = (s.get("methods") or {}).get("composite_posterior_mean") or {}
            pm_s = (s.get("methods") or {}).get("scalar_posterior_mean") or {}
            if pm_c.get("mae_predicted_vs_actual") is not None \
                    and pm_s.get("mae_predicted_vs_actual") is not None:
                maes.append(float(pm_s["mae_predicted_vs_actual"])
                            - float(pm_c["mae_predicted_vs_actual"]))
        secondary_benefit = bool(maes and float(np.median(maes)) > 1e-12)
    regret_criterion = bool(
        (median_imp is not None and median_imp > 1e-12)
        or (median_imp is not None and abs(median_imp) <= 1e-12 and secondary_benefit))
    best_slates = no_worse >= max(2, len(slate_results) - 1)
    checks = {
        "parity_and_recovery_ok": bool(parity_ok),
        "composite_top3_no_worse_at_least_2_of_3": bool(best_slates),
        "top_decile_recall_no_catastrophic_regression": bool(recall_ok),
        "median_paired_regret_improvement_or_tie_secondary": bool(regret_criterion),
        "cpu_overhead_acceptable": bool(overhead_ok),
    }
    passed = all(checks.values())
    if passed and validation_level != "independent_run_level":
        status = "PASS_CORRELATED_SLATES_ONLY"
    else:
        status = "PASS_RESEARCH_ONLY" if passed else "HOLD"
    return {
        "schema": DECISION_SCHEMA,
        "status": status,
        "checks": checks, "per_slate": per_slate, "paired_regret": paired,
        "secondary_benefit": bool(secondary_benefit),
        "study_kind": study_kind, "formal_cohort_admission": False,
        "independent_runs": independent_runs,
        "validation_level": validation_level,
        "independent_run_level_validated": bool(
            passed and validation_level == "independent_run_level"),
        "preregistered_tolerance": float(preregistered_tolerance),
        "fidelity_note": fidelity_note,
        "promotion": ("research-only PASS; no production adoption without owner decision"
                      if passed else "HOLD; do not retune on opened slates"),
    }


__all__ = [
    "BENCHMARK_SCHEMA", "DECISION_SCHEMA", "PREREGISTERED_TOLERANCE", "SLATE_MIN_ROWS",
    "N_SLATES", "CONSERVATIVE_TRAIN_ROWS", "TOPDECILE_REGRESSION_LIMIT",
    "CPU_OVERHEAD_LIMIT_RATIO", "METHODS", "SCALAR_METHOD", "ACOUSTIC_METHOD",
    "SIZE_AWARE_METHOD", "ScalarFit", "dedupe_rows", "make_slates", "spearman",
    "slate_metrics", "fit_scalar_gp", "evaluate_slate", "aggregate_results",
    "pilot_decision", "MODELING_IDENTITY_FIELDS", "compare_modeling_identity",
    "check_identity_group", "sort_chronologically", "filter_near_duplicates",
    "paired_regret_summary", "training_size_sensitivity",
]
