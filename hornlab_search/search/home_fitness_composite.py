"""Research-only Home fitness composite adapter (work order C4, 2026-12-16).

The existing Home fitness ``F = min(A1 + LOAD/3 + MISS + size, 500)`` is frozen; this module
does not change it.  It reads the canonical ``home_w1_v1`` / ``home_w1_12k7_v1`` terms that
:func:`hornlab_search.search.home_fitness.home_w1_fitness` writes, builds the three uncapped
acoustic components used for modelling:

    A1          = fit_A1
    LOAD_div3   = fit_load * LOAD_WEIGHT          (canonical 1/3 constant)
    MISS        = fit_angle_miss

and keeps the size cost separate (looked up through the immutable C2/C3 cost table).  A row
is training-eligible only when W1 is ``valid``, load and size support flags are ``valid`` and
all components are finite; a row whose missing impedance numerically scored ``fit_load = 0``
or whose missing size scored ``fit_size = 0`` is refused, never treated as a real zero.

For saturation, the model trains on the uncapped supported components; each MC sample applies
``min(..., FITNESS_CAP)`` separately and the saturation rate is reported.  Label
``home-fitness-composite-research-v1`` is evidence-only; no objective version or production
policy is registered.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np

from . import home_fitness as hf
from ..metrics import home_measurement as hm

LABEL = "home-fitness-composite-research-v1"
SCHEMA = "home-fitness-composite-row-v1"
IDENTITY_SCHEMA = "home-fitness-composite-identity-v1"
COMPONENT_NAMES = ("A1", "LOAD_div3", "MISS")
COMPONENT_SOURCE_TERMS = ("fit_A1", "fit_load", "fit_angle_miss")
STATUS_OK = "ok"
STATUS_REFUSED = "refused"
PARITY_ABS = 1e-9
PARITY_REL = 1e-9

REASON_INVALID_ROW = "invalid_row"
REASON_UNSUPPORTED_SCORE = "unsupported_score"
REASON_SCORE_ID_MISMATCH = "score_id_mismatch"
REASON_UNKNOWN_FITNESS = "unknown_fitness_id"
REASON_MISSING_TERM = "missing_term"
REASON_NONFINITE = "nonfinite_component"
REASON_W1_UNMEASURED = "w1_unmeasured"
REASON_LOAD_UNSUPPORTED = "load_support_not_valid"
REASON_SIZE_UNSUPPORTED = "size_support_not_valid"
REASON_RAW_PARITY = "raw_parity_mismatch"
REASON_SATURATION_FLAG = "saturation_flag_mismatch"
REASON_EVALUATOR_F = "evaluator_f_mismatch"
REASON_SIZE_MISMATCH = "size_cost_mismatch"
REASON_UNMEASURED = "unmeasured_fitness"
REASON_COMPONENT = "component_mismatch"
REASON_INSUFFICIENT_DATA = "insufficient_data"
REASON_CAPABILITY_MISSING = "capability_missing"
REASON_OUTPUT_FIT_FAILED = "output_fit_failed"
REASON_NONFINITE_POSTERIOR = "nonfinite_posterior"
REASON_MODEL_UNAVAILABLE = "model_unavailable"
REASON_INVALID_TABLE = "invalid_table"

_TERM_KEYS = ("fit_A1", "fit_load", "fit_angle_miss", "fit_size", "fit_raw")
_REFUSED_SCORE_MARKERS = ("speaker_value", "speaker_score_id", "speaker_l_spk", "L_spk")


def _finite(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _close(a: float, b: float) -> tuple[bool, float]:
    delta = abs(float(a) - float(b))
    tol = PARITY_ABS + PARITY_REL * max(1.0, abs(float(b)))
    return delta <= tol, delta


def measurement_identity(*, fitness_id: str, source: str = "", fidelity: str = "",
                         band: str = "", config_hash: str = "", encoding_hash: str = "",
                         size_policy_id: str = "",
                         soft_penalty: Mapping | None = None) -> dict:
    """Identity covering fitness id, W1 policy hash, bands, source/fidelity, encoding and caps."""
    if fitness_id not in hf.POLICIES:
        raise KeyError(f"unknown fitness_id {fitness_id!r}")
    policy = hf.POLICIES[fitness_id]
    soft = None if soft_penalty is None else {
        "weight": float(soft_penalty["weight"]),
        "tolerance": float(soft_penalty["tolerance"])}
    payload = {
        "schema": IDENTITY_SCHEMA, "label": LABEL, "fitness_id": fitness_id,
        "w1_profile_id": hm.measurement_profile_id(policy),
        "bands": {"h": [float(policy.h.band_lo_hz), float(policy.h.band_hi_hz)],
                  "v": [float(policy.v.band_lo_hz), float(policy.v.band_hi_hz)]},
        "load_band_hz": list(hf.LOAD_BAND_HZ),
        "component_names": list(COMPONENT_NAMES),
        "component_source_terms": list(COMPONENT_SOURCE_TERMS),
        "load_weight": float(hf.LOAD_WEIGHT),
        "fitness_cap": float(hf.FITNESS_CAP),
        "unmeasured_fitness": float(hf.UNMEASURED_FITNESS),
        "source": str(source), "fidelity": str(fidelity), "band": str(band),
        "config_hash": str(config_hash), "encoding_hash": str(encoding_hash),
        "size_policy_id": str(size_policy_id),
        "soft_penalty": soft,
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {"schema": IDENTITY_SCHEMA, "label": LABEL, "fitness_id": fitness_id,
            "w1_profile_id": payload["w1_profile_id"],
            "identity_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(), "payload": payload}


@dataclass(frozen=True)
class HomeCompositeRow:
    status: str
    reason: str = ""
    detail: str | None = None
    schema: str = SCHEMA
    label: str = LABEL
    fitness_id: str = ""
    w1_profile_id: str = ""
    w1_status: str = ""
    components: tuple[float, float, float] | None = None
    component_names: tuple[str, ...] = COMPONENT_NAMES
    acoustic_sum: float | None = None
    fit_load: float | None = None
    fit_size: float | None = None
    fit_raw: float | None = None
    fit_capped: float | None = None
    saturated: bool = False
    fit_load_status: str = ""
    fit_size_status: str = ""
    training_eligible: bool = False
    exclusion_reasons: tuple[str, ...] = ()
    observation_id: str = ""
    cache_note: str = ("F is the capped fitness; the model trains on uncapped supported "
                       "components and applies min(...,500) per MC sample; capped ties are not "
                       "re-ranked")

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    def to_dict(self) -> dict:
        return {
            "status": self.status, "reason": self.reason, "detail": self.detail,
            "schema": self.schema, "label": self.label, "fitness_id": self.fitness_id,
            "w1_profile_id": self.w1_profile_id, "w1_status": self.w1_status,
            "components": None if self.components is None else list(self.components),
            "component_names": list(self.component_names),
            "acoustic_sum": self.acoustic_sum, "fit_load": self.fit_load,
            "fit_size": self.fit_size, "fit_raw": self.fit_raw,
            "fit_capped": self.fit_capped, "saturated": bool(self.saturated),
            "fit_load_status": self.fit_load_status, "fit_size_status": self.fit_size_status,
            "training_eligible": bool(self.training_eligible),
            "exclusion_reasons": list(self.exclusion_reasons),
            "observation_id": self.observation_id, "cache_note": self.cache_note,
        }


def _refuse(reason: str, detail: str | None = None, *, fitness_id: str = "",
            observation_id: str = "") -> HomeCompositeRow:
    w1 = hm.measurement_profile_id(hf.POLICIES[fitness_id]) if fitness_id in hf.POLICIES else ""
    return HomeCompositeRow(status=STATUS_REFUSED, reason=reason, detail=detail,
                            fitness_id=fitness_id, w1_profile_id=w1,
                            observation_id=observation_id)


def extract_home_fitness_components(terms, *, fitness_id: str, evaluator_f=None,
                                    size_cost: float | None = None,
                                    observation_id: str = "") -> HomeCompositeRow:
    """Validate one Home fitness term row and return the three uncapped model components.

    ``terms`` is the evaluator term mapping written by ``home_w1_fitness``.  ``evaluator_f`` is
    the stored optimiser fitness (evaluator objective) when available; ``size_cost`` is the
    expected size penalty when the caller has the resolved size record.  Nothing is repaired.
    """
    if fitness_id not in hf.POLICIES:
        return _refuse(REASON_UNKNOWN_FITNESS, f"fitness_id={fitness_id!r}")
    w1_id = hm.measurement_profile_id(hf.POLICIES[fitness_id])
    if not isinstance(terms, Mapping):
        return _refuse(REASON_INVALID_ROW, f"terms is {type(terms).__name__}, not a mapping",
                       fitness_id=fitness_id, observation_id=observation_id)
    if any(key in terms for key in _REFUSED_SCORE_MARKERS):
        return _refuse(REASON_UNSUPPORTED_SCORE,
                       "speaker_v1/speaker terms are out of scope for the Home adapter",
                       fitness_id=fitness_id, observation_id=observation_id)
    if "fitness_id" not in terms:
        return _refuse(REASON_UNSUPPORTED_SCORE,
                       "term row has no fitness_id (plain v11 J or foreign score)",
                       fitness_id=fitness_id, observation_id=observation_id)
    if str(terms.get("fitness_id")) != fitness_id:
        return _refuse(REASON_SCORE_ID_MISMATCH,
                       f"row fitness_id {terms.get('fitness_id')!r} != requested {fitness_id!r}",
                       fitness_id=fitness_id, observation_id=observation_id)
    for key in ("w1_status", "fit_load_status", "fit_size_status"):
        if key not in terms:
            return _refuse(REASON_MISSING_TERM, f"missing term {key!r}",
                           fitness_id=fitness_id, observation_id=observation_id)
    if str(terms["w1_status"]) != hm.STATUS_VALID:
        return _refuse(REASON_W1_UNMEASURED,
                       f"w1_status={terms['w1_status']!r}; censored/missing/unsupported W1 is "
                       "never training data", fitness_id=fitness_id,
                       observation_id=observation_id)
    for plane in ("h", "v"):
        pstat = terms.get(f"w1_{plane}_status")
        if pstat is not None and str(pstat) != hm.STATUS_VALID:
            return _refuse(REASON_W1_UNMEASURED,
                           f"w1_{plane}_status={pstat!r}", fitness_id=fitness_id,
                           observation_id=observation_id)
    if "fit_raw" in terms and _finite(terms.get("fit_raw")) == hf.UNMEASURED_FITNESS:
        return _refuse(REASON_UNMEASURED, "unmeasured fitness sentinel (700) is never training "
                       "data", fitness_id=fitness_id, observation_id=observation_id)
    for key in _TERM_KEYS:
        if key not in terms:
            return _refuse(REASON_MISSING_TERM, f"missing term {key!r}",
                           fitness_id=fitness_id, observation_id=observation_id)
    values = {}
    for key in _TERM_KEYS:
        val = _finite(terms[key])
        if val is None:
            return _refuse(REASON_NONFINITE, f"{key}={terms[key]!r} is not finite",
                           fitness_id=fitness_id, observation_id=observation_id)
        values[key] = val
    load_status = str(terms["fit_load_status"])
    if load_status != hm.STATUS_VALID:
        return _refuse(REASON_LOAD_UNSUPPORTED,
                       f"fit_load_status={load_status!r}; a missing impedance that numerically "
                       "scores fit_load=0 is not a real zero", fitness_id=fitness_id,
                       observation_id=observation_id)
    size_status = str(terms["fit_size_status"])
    if size_status != hm.STATUS_VALID:
        return _refuse(REASON_SIZE_UNSUPPORTED, f"fit_size_status={size_status!r}",
                       fitness_id=fitness_id, observation_id=observation_id)
    if size_cost is not None:
        expected_size = _finite(size_cost)
        if expected_size is None:
            return _refuse(REASON_SIZE_MISMATCH, "expected size_cost is not finite",
                           fitness_id=fitness_id, observation_id=observation_id)
        ok, delta = _close(values["fit_size"], expected_size)
        if not ok:
            return _refuse(REASON_SIZE_MISMATCH,
                           f"fit_size {values['fit_size']!r} differs from expected "
                           f"size_cost {expected_size!r} by {delta!r}", fitness_id=fitness_id,
                           observation_id=observation_id)
    a1 = values["fit_A1"]
    load_scaled = float(hf.LOAD_WEIGHT) * values["fit_load"]
    miss = values["fit_angle_miss"]
    size = values["fit_size"]
    raw = a1 + load_scaled + miss + size
    try:
        stored_raw = float(terms["fit_raw"])
    except (TypeError, ValueError):
        stored_raw = float("nan")
    if not math.isfinite(stored_raw):
        return _refuse(REASON_NONFINITE, f"fit_raw={terms['fit_raw']!r}",
                       fitness_id=fitness_id, observation_id=observation_id)
    if stored_raw == hf.UNMEASURED_FITNESS:
        return _refuse(REASON_UNMEASURED, "unmeasured fitness sentinel (700) is never training "
                       "data", fitness_id=fitness_id, observation_id=observation_id)
    ok, delta = _close(raw, stored_raw)
    if not ok:
        return _refuse(REASON_RAW_PARITY,
                       f"reconstructed raw F {raw!r} differs from stored fit_raw "
                       f"{stored_raw!r} by {delta!r}", fitness_id=fitness_id,
                       observation_id=observation_id)
    capped = min(raw, hf.FITNESS_CAP)
    saturated = raw > hf.FITNESS_CAP
    if "fit_saturated" in terms and bool(terms["fit_saturated"]) != saturated:
        return _refuse(REASON_SATURATION_FLAG,
                       f"fit_saturated={terms['fit_saturated']!r} disagrees with raw>cap "
                       f"({saturated})", fitness_id=fitness_id, observation_id=observation_id)
    if evaluator_f is not None:
        ev = _finite(evaluator_f)
        if ev is None:
            return _refuse(REASON_EVALUATOR_F, f"evaluator F {evaluator_f!r} is not finite",
                           fitness_id=fitness_id, observation_id=observation_id)
        ok, delta = _close(capped, ev)
        if not ok:
            return _refuse(REASON_EVALUATOR_F,
                           f"capped F {capped!r} differs from evaluator F {ev!r} by {delta!r}",
                           fitness_id=fitness_id, observation_id=observation_id)
    exclusion: list[str] = []
    # optional row flags
    if terms.get("_cached") is True:
        exclusion.append("cached_row")
    if str(terms.get("_mode") or "").lower() == "verify":
        exclusion.append("verify_row")
    return HomeCompositeRow(
        status=STATUS_OK, reason="ok", fitness_id=fitness_id, w1_profile_id=w1_id,
        w1_status=str(terms["w1_status"]),
        components=(a1, load_scaled, miss), acoustic_sum=a1 + load_scaled + miss,
        fit_load=values["fit_load"], fit_size=size, fit_raw=raw, fit_capped=capped,
        saturated=bool(saturated), fit_load_status=load_status, fit_size_status=size_status,
        training_eligible=not exclusion, exclusion_reasons=tuple(exclusion),
        observation_id=observation_id)


def extract_home_fitness_evaluation(evaluation: Mapping, *, fitness_id: str,
                                    observation_id: str = "") -> HomeCompositeRow:
    """Read one stored evaluator row (``terms`` + ``objective`` + status flags)."""
    if not isinstance(evaluation, Mapping):
        return _refuse(REASON_INVALID_ROW, "evaluation is not a mapping", fitness_id=fitness_id)
    terms = evaluation.get("terms")
    if not isinstance(terms, Mapping):
        return _refuse(REASON_INVALID_ROW, "evaluation has no terms mapping",
                       fitness_id=fitness_id, observation_id=observation_id)
    terms2 = dict(terms)
    if evaluation.get("cached") is True:
        terms2["_cached"] = True
    if evaluation.get("mode") is not None:
        terms2["_mode"] = evaluation.get("mode")
    return extract_home_fitness_components(
        terms2, fitness_id=fitness_id,
        evaluator_f=evaluation.get("objective", evaluation.get("F")),
        observation_id=str(observation_id or evaluation.get("design_hash") or ""))


def extract_from_response(resp, *, fitness_id: str, size_penalty: float,
                          stored_terms: Mapping | None = None,
                          observation_id: str = "") -> HomeCompositeRow:
    """Canonical replay through ``home_w1_fitness`` then component extraction."""
    fit, terms = hf.home_w1_fitness(resp, float(size_penalty), fitness_id=fitness_id)
    if stored_terms is not None:
        for key in (*_TERM_KEYS, "fitness_id", "w1_status", "fit_load_status",
                    "fit_size_status"):
            if key in stored_terms and key in terms:
                a, b = stored_terms[key], terms[key]
                if isinstance(b, (int, float)) and not isinstance(b, bool):
                    fa, fb = _finite(a), _finite(b)
                    if fa is None or fb is None or not _close(fa, fb)[0]:
                        return _refuse(REASON_COMPONENT,
                                       f"stored {key}={a!r} differs from canonical replay "
                                       f"{b!r}", fitness_id=fitness_id,
                                       observation_id=observation_id)
                elif a != b:
                    return _refuse(REASON_COMPONENT,
                                   f"stored {key}={a!r} differs from canonical replay {b!r}",
                                   fitness_id=fitness_id, observation_id=observation_id)
        if "fit_raw" in stored_terms:
            fa, fb = _finite(stored_terms["fit_raw"]), _finite(terms["fit_raw"])
            if fa is None or fb is None or not _close(fa, fb)[0]:
                return _refuse(REASON_COMPONENT, "stored fit_raw differs from canonical replay",
                               fitness_id=fitness_id, observation_id=observation_id)
    return extract_home_fitness_components(terms, fitness_id=fitness_id, evaluator_f=fit,
                                           size_cost=float(size_penalty),
                                           observation_id=observation_id)


# ------------------------------------------------------------------ model / objective


def _torch():
    import torch
    return torch


def cap_home_samples(samples, size_cost, *, cap: float = hf.FITNESS_CAP) -> tuple:
    """Apply ``min(acoustic_sum + size_cost, cap)`` per MC sample; return (values, sat_mask)."""
    torch = _torch()
    acoustic = samples.sum(dim=-1)
    cost = size_cost
    if not isinstance(cost, torch.Tensor):
        cost = torch.as_tensor(cost, dtype=torch.float64, device=samples.device)
    pad = acoustic.ndim - cost.ndim
    cost = cost.reshape((1,) * pad + tuple(cost.shape))
    raw = acoustic + cost
    capped = torch.clamp(raw, max=float(cap))
    return capped, raw > float(cap)


@dataclass(frozen=True)
class HomeCompositeFitResult:
    status: str
    reason: str
    detail: str | None = None
    model: Any = field(default=None, repr=False, compare=False)
    output_names: tuple[str, ...] = COMPONENT_NAMES
    train_X: np.ndarray | None = field(default=None, repr=False, compare=False)
    d: int | None = None
    n: int | None = None
    n_eligible: int = 0
    n_refused: int = 0
    refusal_reasons: dict = field(default_factory=dict)
    saturation_rate: float = 0.0
    saturated_count: int = 0
    fitness_id: str = ""
    w1_profile_id: str = ""
    cap: float = hf.FITNESS_CAP
    model_hash: str = ""
    identity: dict = field(default_factory=dict)
    per_output: tuple[dict, ...] = ()
    library_versions: dict = field(default_factory=dict)
    seed: int = 0
    timing_s: float | None = None
    warnings: tuple[str, ...] = ()
    policy: str = LABEL

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK


def fit_home_fitness_model(X, rows, *, fitness_id: str, soft_penalty: Mapping | None = None,
                           source: str = "", fidelity: str = "", band: str = "",
                           config_hash: str = "", encoding_hash: str = "",
                           size_policy_id: str = "", seed: int = 0,
                           max_iters: int | None = None) -> HomeCompositeFitResult:
    """Fit three independent acoustic GPs (A1, LOAD/3, MISS) on eligible Home rows."""
    from ..bo.metric_model import (
        FIT_MAX_ITERS as DEFAULT_MAX_ITERS, LENGTHSCALE_LOWER, LENGTHSCALE_UPPER,
        MODEL_POLICY_VERSION, _fit_one_output, _import_engine, library_versions)
    started = time.perf_counter()
    versions = library_versions()
    if fitness_id not in hf.POLICIES:
        return HomeCompositeFitResult(status="unavailable", reason=REASON_UNKNOWN_FITNESS,
                                      fitness_id=str(fitness_id), seed=int(seed))
    try:
        arr = np.asarray(X, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return HomeCompositeFitResult(status="unavailable", reason=REASON_INVALID_ROW,
                                      detail=str(exc), fitness_id=fitness_id, seed=int(seed))
    row_list = list(rows)
    if arr.ndim != 2 or arr.shape[0] != len(row_list) or not np.all(np.isfinite(arr)):
        return HomeCompositeFitResult(
            status="unavailable", reason=REASON_INVALID_ROW,
            detail=f"X shape {arr.shape} does not match {len(row_list)} rows or is nonfinite",
            fitness_id=fitness_id, seed=int(seed))
    eligible_X, eligible_Y, refusal_reasons = [], [], {}
    saturated = 0
    for i, row in enumerate(row_list):
        if isinstance(row, Mapping):
            row = extract_home_fitness_components(
                row.get("terms", row), fitness_id=fitness_id,
                evaluator_f=row.get("objective", row.get("F")),
                observation_id=str(row.get("observation_id", i)))
        if not getattr(row, "ok", False):
            refusal_reasons[row.reason] = refusal_reasons.get(row.reason, 0) + 1
            continue
        if not row.training_eligible:
            for r in row.exclusion_reasons:
                refusal_reasons[r] = refusal_reasons.get(r, 0) + 1
            continue
        eligible_X.append(arr[i])
        eligible_Y.append(row.components)
        saturated += int(bool(row.saturated))
    if len(eligible_X) < 2:
        return HomeCompositeFitResult(
            status="unavailable", reason=REASON_INSUFFICIENT_DATA,
            detail=f"need at least two eligible Home rows, got {len(eligible_X)}",
            fitness_id=fitness_id, n_refused=len(row_list) - len(eligible_X),
            refusal_reasons=refusal_reasons, seed=int(seed))
    X_use = np.asarray(eligible_X, dtype=np.float64)
    Y = np.asarray(eligible_Y, dtype=np.float64)
    n, d = X_use.shape
    engine, import_error = _import_engine()
    if engine is None:
        return HomeCompositeFitResult(status="unavailable", reason=REASON_CAPABILITY_MISSING,
                                      detail=f"optional BoTorch engine is unavailable: "
                                             f"{import_error}", fitness_id=fitness_id,
                                      d=d, n=n, seed=int(seed))
    torch = engine["torch"]
    try:
        from ..bo.model import NUM_THREADS
        torch.set_num_threads(NUM_THREADS)
    except Exception:  # noqa: BLE001
        pass
    X_t = torch.as_tensor(X_use, dtype=torch.float64)
    models, records, warnings_seen = [], [], []
    iters = int(DEFAULT_MAX_ITERS if max_iters is None else max_iters)
    for idx, name in enumerate(COMPONENT_NAMES):
        y_t = torch.as_tensor(Y[:, idx:idx + 1], dtype=torch.float64)
        try:
            record, output_model, w = _fit_one_output(
                engine, X_t, y_t, index=idx, output_name=name, d=d, n=n,
                seed=int(seed), max_iters=iters)
        except Exception as exc:  # noqa: BLE001
            return HomeCompositeFitResult(
                status="unavailable", reason=f"{REASON_OUTPUT_FIT_FAILED}:{name}",
                detail=f"{type(exc).__name__}: {exc}", fitness_id=fitness_id,
                d=d, n=n, n_eligible=n, n_refused=len(row_list) - n,
                refusal_reasons=refusal_reasons, seed=int(seed))
        records.append(record)
        records[-1]["model_policy_version"] = MODEL_POLICY_VERSION
        models.append(output_model)
        warnings_seen.extend(w)
    try:
        model = engine["ModelListGP"](*models)
        model.eval()
        with torch.no_grad():
            post = model.posterior(X_t, observation_noise=False)
            mean = post.mean.detach().cpu().numpy()
            var = post.variance.detach().cpu().numpy()
        if mean.shape != (n, 3) or var.shape != (n, 3) or not (
                np.all(np.isfinite(mean)) and np.all(np.isfinite(var))):
            raise RuntimeError("nonfinite or malformed posterior")
    except Exception as exc:  # noqa: BLE001
        return HomeCompositeFitResult(
            status="unavailable", reason=REASON_NONFINITE_POSTERIOR,
            detail=f"{type(exc).__name__}: {exc}", fitness_id=fitness_id, d=d, n=n,
            n_eligible=n, refusal_reasons=refusal_reasons, seed=int(seed))
    model_payload = {
        "label": LABEL, "fitness_id": fitness_id, "components": list(COMPONENT_NAMES),
        "X": X_use.tolist(), "Y": Y.tolist(), "seed": int(seed), "records": records,
    }
    model_hash = hashlib.sha256(
        json.dumps(model_payload, sort_keys=True, separators=(",", ":"),
                   default=str).encode()).hexdigest()
    identity = measurement_identity(
        fitness_id=fitness_id, source=source, fidelity=fidelity, band=band,
        config_hash=config_hash, encoding_hash=encoding_hash,
        size_policy_id=size_policy_id, soft_penalty=soft_penalty)
    identity = {**identity, "model_hash": model_hash,
                "cap": float(hf.FITNESS_CAP)}
    return HomeCompositeFitResult(
        status=STATUS_OK, reason="ok", model=model, train_X=X_use.copy(), d=int(d), n=int(n),
        n_eligible=int(n), n_refused=len(row_list) - int(n), refusal_reasons=refusal_reasons,
        saturation_rate=float(saturated / max(1, n)), saturated_count=int(saturated),
        fitness_id=fitness_id, w1_profile_id=identity["w1_profile_id"],
        model_hash=model_hash, identity=identity, per_output=tuple(records),
        library_versions=versions, seed=int(seed),
        timing_s=time.perf_counter() - started, warnings=tuple(dict.fromkeys(warnings_seen)))


class HomeCompositeObjective:
    """``U = -min(sum(3 acoustic GPs) + size_cost(X), FITNESS_CAP)`` per MC sample."""

    def __init__(self, table, *, cap: float = hf.FITNESS_CAP, n_components: int = 3,
                 require_authority: str | None = "solved_mesh_bbox", policy: str = LABEL):
        from ..bo.metric_size_authority import CandidateCostTable, CostRecord  # noqa: F401
        if not isinstance(table, CandidateCostTable):
            raise ValueError(f"{REASON_INVALID_TABLE}: {type(table).__name__}")
        self.table = table
        self.cap = float(cap)
        self.n_components = int(n_components)
        self.require_authority = require_authority
        self.policy = policy
        self.table_id = table.table_id

    def __call__(self, samples, X=None):
        from ..bo.metric_size_acquisition import (
            REASON_INVALID_SAMPLES, REASON_N_COMPONENTS, REASON_SHAPE, REASON_DTYPE,
            SizeObjectiveUnavailable, lookup_vector_costs)
        torch = _torch()
        if not isinstance(samples, torch.Tensor) or samples.dtype != torch.float64:
            raise SizeObjectiveUnavailable(REASON_DTYPE, "samples must be a float64 tensor")
        if samples.ndim < 3 or X is None:
            raise SizeObjectiveUnavailable(REASON_SHAPE, "samples/inputs shape unsupported")
        if int(samples.shape[-1]) != self.n_components:
            raise SizeObjectiveUnavailable(REASON_N_COMPONENTS,
                                           f"expected {self.n_components} outputs")
        if int(X.shape[-2]) != int(samples.shape[-2]):
            raise SizeObjectiveUnavailable(REASON_SHAPE, "X q != samples q")
        X_np = X.detach().cpu().numpy().astype(np.float64, copy=False)
        costs, reason, detail = lookup_vector_costs(
            self.table, X_np.reshape(-1, X_np.shape[-1]),
            require_authority=self.require_authority)
        if reason is not None:
            raise SizeObjectiveUnavailable(reason, detail or "")
        cost = torch.as_tensor(costs.reshape(X_np.shape[:-1]), dtype=torch.float64,
                               device=samples.device)
        capped, _ = cap_home_samples(samples, cost, cap=self.cap)
        return -capped

    def sample_profile(self, samples, X):
        """Report capped values plus the per-sample saturation rate."""
        torch = _torch()
        from ..bo.metric_size_acquisition import lookup_vector_costs
        X_np = X.detach().cpu().numpy().astype(np.float64, copy=False)
        costs, reason, detail = lookup_vector_costs(
            self.table, X_np.reshape(-1, X_np.shape[-1]),
            require_authority=self.require_authority)
        if reason is not None:
            raise ValueError(f"{reason}: {detail}")
        cost = torch.as_tensor(costs.reshape(X_np.shape[:-1]), dtype=torch.float64,
                               device=samples.device)
        capped, sat = cap_home_samples(samples, cost, cap=self.cap)
        return {"capped": capped.detach().cpu().numpy(),
                "saturation_rate": float(sat.to(torch.float64).mean()),
                "raw": (samples.sum(dim=-1) + cost).detach().cpu().numpy()}


def predict_home_total(fit: HomeCompositeFitResult, table, X, *, seed: int = 0,
                       n_samples: int = 256) -> dict:
    """Posterior-mean acoustic components, exact size cost, raw/capped prediction, saturation."""
    from ..bo.metric_size_authority import CandidateCostTable
    from ..bo.metric_size_acquisition import lookup_vector_costs
    if not isinstance(table, CandidateCostTable):
        return {"status": "unavailable", "reason": REASON_INVALID_TABLE}
    if fit is None or fit.status != STATUS_OK or fit.model is None:
        return {"status": "unavailable", "reason": REASON_MODEL_UNAVAILABLE}
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim != 2 or not np.all(np.isfinite(arr)):
        return {"status": "unavailable", "reason": REASON_INVALID_ROW}
    costs, reason, detail = lookup_vector_costs(
        table, arr, require_authority="solved_mesh_bbox")
    if reason is not None:
        return {"status": "unavailable", "reason": reason, "detail": detail}
    torch = _torch()
    with torch.no_grad():
        post = fit.model.posterior(torch.as_tensor(arr, dtype=torch.float64))
        mean = post.mean.detach().cpu().numpy().astype(np.float64)
        samples = post.rsample(torch.Size([int(n_samples)]))
        obj = HomeCompositeObjective(table, cap=fit.cap)
        prof = obj.sample_profile(samples, torch.as_tensor(arr, dtype=torch.float64))
    acoustic_mean = mean.sum(axis=1)
    raw_mean = acoustic_mean + np.asarray(costs)
    capped_samples = prof["capped"]
    return {
        "status": STATUS_OK, "reason": "ok",
        "component_mean": mean, "acoustic_mean": acoustic_mean,
        "size_cost": np.asarray(costs, dtype=np.float64),
        "predicted_raw_mean": raw_mean,
        "predicted_capped_mc_mean": capped_samples.mean(axis=tuple(range(capped_samples.ndim - 1))),
        "mc_saturation_rate": prof["saturation_rate"],
        "table_id": table.table_id, "fitness_id": fit.fitness_id,
        "objective_policy": LABEL, "cap": float(fit.cap),
        "units": ("model prediction on uncapped components with per-MC-sample cap; not a solved "
                  "result; capped values tie and are not re-ranked")}


__all__ = [
    "LABEL", "SCHEMA", "IDENTITY_SCHEMA", "COMPONENT_NAMES", "COMPONENT_SOURCE_TERMS",
    "STATUS_OK", "STATUS_REFUSED", "REASON_INVALID_ROW", "REASON_UNSUPPORTED_SCORE",
    "REASON_SCORE_ID_MISMATCH", "REASON_UNKNOWN_FITNESS", "REASON_MISSING_TERM",
    "REASON_NONFINITE", "REASON_W1_UNMEASURED", "REASON_LOAD_UNSUPPORTED",
    "REASON_SIZE_UNSUPPORTED", "REASON_RAW_PARITY", "REASON_SATURATION_FLAG",
    "REASON_EVALUATOR_F", "REASON_SIZE_MISMATCH", "REASON_UNMEASURED", "REASON_COMPONENT",
    "measurement_identity", "HomeCompositeRow", "extract_home_fitness_components",
    "extract_home_fitness_evaluation", "extract_from_response", "cap_home_samples",
    "HomeCompositeFitResult", "fit_home_fitness_model", "HomeCompositeObjective",
    "predict_home_total",
]
