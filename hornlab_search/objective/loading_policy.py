"""Research-only loading-policy evaluator (WP4).

This module makes existing loading rules explicit and comparable.  It is *additive* and
**research-only**: nothing here is wired into the objective, a gate, a brief default or a
production score.  It reproduces four distinct legacy/research semantics verbatim instead of
collapsing them into one "canonical" gate:

``legacy_v7_load``
    The v7/v10/v11 objective ``load`` term (``scalar_v7._load_v7``): first LFP20 crossing with
    ``_first_crossing_hz``, ``max(0, log2(ratio * LFP20 / F_X)) + max(0, floor - min Re z)``
    over ``[F_X, min(band_hi, f11)]``.
``legacy_gate_audit``
    ``tools/rescore/gate_audit.gate_loading``: its own ``crossing_freq`` semantics (all-finite
    grid, resolved-low note), the hard ``min(8000, band_hi)`` cap, and explicit loaded-hi
    precedence.
``legacy_bb_h_rule5``
    The bb_h study rule (``docs/evidence/cd_backbone_2026-11-25/analyze.py:129``): ``min Re z``
    over stored ``f >= 880`` with **no upper cap**, against ``control_min - 0.1``.
``research_bounded``
    A bounded research policy with an explicit band, floor/onset rules, coverage and
    uncertainty.  This is the only profile that follows the new gate contract strictly
    (missing data never PASSes).

Conventions
-----------
* Positive margin = violation.
* ``margin_lo = g - uncertainty``, ``margin_hi = g + uncertainty`` (equal when zero).
* PASS only when ``margin_hi <= 0`` and every required data/validity/coverage condition holds.
* FAIL when ``margin_lo > 0``; otherwise UNRESOLVED.
* NOT_APPLICABLE only by explicit policy exclusion (``uncertainty["excluded"]``), never because
  data are missing.
* Missing values are ``None`` + a reason, never ``0``.  Nothing is clipped.

The module consumes :class:`hornlab_search.metrics.loading.LoadingResult` and never
recomputes its metrics into a second source of truth.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

from ..metrics.evidence import artifact_id
from ..metrics.loading import (
    LoadingResult,
    first_crossing,
    first_contiguous_interval,
    integrated_deficit,
    sustained_onset_bounded,
)
from .scalar_v7 import _first_crossing_hz, _load_v7, _resolve_f11_hz, NAN_TERM_FILL

__all__ = [
    "LoadingPolicySpec",
    "GateOutcome",
    "GATE_HARD_BAND_HI_HZ",
    "BB_H_WINDOW_LO_HZ",
    "BB_H_FLOOR_OFFSET",
    "evaluate_loading_policy",
    "aggregate_outcomes",
    "legacy_v7_policy",
    "legacy_gate_audit_policy",
    "legacy_bb_h_rule5_policy",
    "research_bounded_policy",
    "policy_payload",
    "policy_fingerprint",
    "policy_to_dict",
    "v7_reference_penalty",
    "v7_reference_diagnostics",
    "assert_v7_stored_parity",
    "gate_audit_reference",
    "assert_gate_audit_parity",
]

#: ``gate_audit`` hard-codes this cap; the v7 objective does not.
GATE_HARD_BAND_HI_HZ = 8000.0
#: ``analyze.py:129`` filters at 880 Hz although the rule is named "from 900 Hz".
BB_H_WINDOW_LO_HZ = 880.0
#: ``control_min_re_z - 0.1``.
BB_H_FLOOR_OFFSET = 0.1

#: Constants mirrored from ``tools/rescore/gate_audit.py``.  They are *not* imported from the
#: tool at module import time: the legacy adapter owns an explicit replica so the audit can
#: compare the replica with the tool under ``importlib`` without treating ``tools`` as a package.
GATE_LFP_RE_Z = 0.20
GATE_LFP_CROSSOVER_RATIO = 1.6
GATE_LOADED_RE_Z = 0.50

Status = Literal["PASS", "FAIL", "UNRESOLVED", "NOT_APPLICABLE"]
LegacyProfile = Literal["v7_load", "gate_audit", "bb_h_rule5", "research_bounded"]


# --------------------------------------------------------------------------- data model


@dataclass(frozen=True)
class LoadingPolicySpec:
    """One explicit loading policy (legacy or research)."""

    policy_id: str
    name: str
    physical_intent: str
    provenance: dict
    crossover_hz: float
    evaluation_band_hz: tuple[float, float]
    source_validity_band_hz: tuple[float, float] | None
    onset_rule: Literal["first", "sustained", "none"]
    lfp_threshold: float | None
    onset_ratio: float | None
    r_floor: float | None
    r_floor_mode: Literal["absolute", "relative_control"]
    control_min_r: float | None
    upper_bound_policy: Literal["explicit", "driver_f11", "stored_f11", "band_hi"]
    upper_bound_hz: float | None
    sustained: dict
    uncertainty: dict
    driver_model_tier_required: str | None
    driver_model_tier_available: str | None
    output_protection_assumptions: dict
    legacy_profile: LegacyProfile


@dataclass(frozen=True)
class GateOutcome:
    """One gate decision with an explicit margin interval and support record."""

    status: Status
    margin_lo: float | None
    margin_hi: float | None
    observed: float | None
    threshold: float | None
    unit: str
    binding_hz: float | None
    support: str
    coverage: dict
    data_quality: dict
    policy_id: str
    reasons: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "margin_lo": _finite_or_none(self.margin_lo),
            "margin_hi": _finite_or_none(self.margin_hi),
            "observed": _finite_or_none(self.observed),
            "threshold": _finite_or_none(self.threshold),
            "unit": self.unit,
            "binding_hz": _finite_or_none(self.binding_hz),
            "support": self.support,
            "coverage": _plain(self.coverage),
            "data_quality": _plain(self.data_quality),
            "policy_id": self.policy_id,
            "reasons": list(self.reasons),
        }


# --------------------------------------------------------------------------- small helpers


def _finite_or_none(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _plain(obj):
    """JSON-safe rendering; non-finite -> None (the reason is carried alongside)."""
    if obj is None or isinstance(obj, (str, bool)):
        return obj
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        number = float(obj)
        return number if math.isfinite(number) else None
    if isinstance(obj, np.ndarray):
        return [_plain(v) for v in obj.tolist()]
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return str(obj)


def _uncertainty(policy: LoadingPolicySpec) -> float:
    raw = (policy.uncertainty or {}).get("margin_abs", 0.0)
    value = _finite_or_none(raw)
    if value is None or value < 0.0:
        return 0.0
    return float(value)


def _decision(g: float, uncertainty: float) -> tuple[float, float, Status, tuple[str, ...]]:
    """Apply the plan's margin-interval semantics to a scalar violation margin ``g``."""
    lo = float(g) - float(uncertainty)
    hi = float(g) + float(uncertainty)
    if hi <= 0.0:
        return lo, hi, "PASS", ()
    if lo > 0.0:
        return lo, hi, "FAIL", ("positive_margin",)
    return lo, hi, "UNRESOLVED", ("uncertainty_straddles_zero",)


def _band(freqs: np.ndarray, lo: float, hi: float):
    """Clip a requested band to sampled support; returns (lo, hi, has_span)."""
    lo_eff = max(float(lo), float(freqs[0]))
    hi_eff = min(float(hi), float(freqs[-1]))
    return lo_eff, hi_eff, hi_eff >= lo_eff


def _missing_segments(freqs: np.ndarray, r: np.ndarray, lo: float, hi: float) -> list:
    """Contiguous frequency intervals inside ``[lo, hi]`` with no finite Re(z) sample."""
    f = np.asarray(freqs, dtype=float)
    values = np.asarray(r, dtype=float)
    segments: list[list[float]] = []
    if not (math.isfinite(float(lo)) and math.isfinite(float(hi))) or hi <= lo:
        return [[float(lo), _finite_or_none(hi)]] if math.isfinite(float(lo)) else []
    if lo < float(f[0]):
        segments.append([float(lo), float(min(float(f[0]), hi))])
    if hi > float(f[-1]):
        segments.append([float(max(float(f[-1]), lo)), float(hi)])
    lo_eff = max(float(lo), float(f[0]))
    hi_eff = min(float(hi), float(f[-1]))
    if hi_eff < lo_eff:
        return segments
    in_band = (f >= lo_eff) & (f <= hi_eff)
    finite = np.isfinite(values) & in_band
    indices = np.flatnonzero(in_band)
    run_start = None
    for index in indices:
        if not finite[index]:
            if run_start is None:
                run_start = int(index)
        elif run_start is not None:
            segments.append([float(f[run_start]), float(f[int(index) - 1])])
            run_start = None
    if run_start is not None:
        segments.append([float(f[run_start]), float(f[int(indices[-1])])])
    return segments


def _coverage(freqs: np.ndarray, r: np.ndarray, lo: float, hi: float) -> dict:
    """Finite-sample and span coverage of ``[lo, hi]`` over the stored grid."""
    lo_eff, hi_eff, has_span = _band(freqs, lo, hi)
    if not has_span or hi <= lo:
        return {
            "requested_band_hz": [float(lo), _finite_or_none(hi)],
            "clipped_band_hz": None,
            "n_samples": 0,
            "n_finite": 0,
            "finite_fraction": 0.0,
            "span_fraction": 0.0,
            "missing_segments_hz": [[float(lo), _finite_or_none(hi)]],
            "reason": "evaluation_band_outside_sampled_support",
        }
    in_band = (freqs >= lo_eff) & (freqs <= hi_eff)
    n_samples = int(np.count_nonzero(in_band))
    finite = np.isfinite(r) & in_band
    n_finite = int(np.count_nonzero(finite))
    requested_span = math.log(float(hi) / float(lo)) if hi > lo else 0.0
    covered_span = math.log(float(hi_eff) / float(lo_eff)) if hi_eff > lo_eff else 0.0
    span_fraction = (covered_span / requested_span) if requested_span > 0.0 else 0.0
    return {
        "requested_band_hz": [float(lo), _finite_or_none(hi)],
        "clipped_band_hz": [float(lo_eff), float(hi_eff)],
        "n_samples": n_samples,
        "n_finite": n_finite,
        "finite_fraction": (float(n_finite) / n_samples) if n_samples else 0.0,
        "span_fraction": float(span_fraction),
        "missing_segments_hz": _missing_segments(freqs, r, lo, hi),
        "reason": None,
    }


def _resolve_floor(policy: LoadingPolicySpec) -> tuple[float | None, str | None]:
    """Absolute or control-relative Re(z) floor; missing control data stays unresolved."""
    if policy.r_floor_mode == "absolute":
        floor = _finite_or_none(policy.r_floor)
        if floor is None:
            return None, "r_floor_missing"
        return float(floor), None
    control = _finite_or_none(policy.control_min_r)
    offset = _finite_or_none(policy.r_floor)
    if control is None:
        return None, "control_min_r_missing"
    if offset is None:
        return None, "r_floor_offset_missing"
    return float(control) - float(offset), None


def _outcome(
    policy: LoadingPolicySpec,
    status: Status,
    *,
    margin_lo=None,
    margin_hi=None,
    observed=None,
    threshold=None,
    unit="Re(z)",
    binding_hz=None,
    support="",
    coverage=None,
    data_quality=None,
    reasons=(),
) -> GateOutcome:
    return GateOutcome(
        status=status,
        margin_lo=_finite_or_none(margin_lo),
        margin_hi=_finite_or_none(margin_hi),
        observed=_finite_or_none(observed),
        threshold=_finite_or_none(threshold),
        unit=unit,
        binding_hz=_finite_or_none(binding_hz),
        support=support,
        coverage=dict(coverage or {}),
        data_quality=dict(data_quality or {}),
        policy_id=policy.policy_id,
        reasons=tuple(str(reason) for reason in reasons),
    )


# --------------------------------------------------------------------------- policy hashing


def policy_payload(policy: LoadingPolicySpec) -> dict:
    """Deterministic JSON-safe payload for an evidence id.

    ``evaluation_band_hz`` may be unbounded (the bb_h profile).  A non-finite bound is rendered
    as ``None`` plus an explicit ``unbounded`` marker rather than a NaN/Infinity token.
    """
    lo, hi = policy.evaluation_band_hz
    band = [float(lo), _finite_or_none(hi)]
    unbounded = []
    if not math.isfinite(float(hi)):
        unbounded.append("evaluation_band_hi")
    validity = policy.source_validity_band_hz
    return {
        "policy_id": policy.policy_id,
        "name": policy.name,
        "physical_intent": policy.physical_intent,
        "provenance": _plain(policy.provenance),
        "crossover_hz": _finite_or_none(policy.crossover_hz),
        "evaluation_band_hz": band,
        "unbounded": unbounded,
        "source_validity_band_hz": None if validity is None
        else [_finite_or_none(validity[0]), _finite_or_none(validity[1])],
        "onset_rule": policy.onset_rule,
        "lfp_threshold": _finite_or_none(policy.lfp_threshold),
        "onset_ratio": _finite_or_none(policy.onset_ratio),
        "r_floor": _finite_or_none(policy.r_floor),
        "r_floor_mode": policy.r_floor_mode,
        "control_min_r": _finite_or_none(policy.control_min_r),
        "upper_bound_policy": policy.upper_bound_policy,
        "upper_bound_hz": _finite_or_none(policy.upper_bound_hz),
        "sustained": _plain(policy.sustained),
        "uncertainty": _plain(policy.uncertainty),
        "driver_model_tier_required": policy.driver_model_tier_required,
        "driver_model_tier_available": policy.driver_model_tier_available,
        "output_protection_assumptions": _plain(policy.output_protection_assumptions),
        "legacy_profile": policy.legacy_profile,
    }


def policy_fingerprint(policy: LoadingPolicySpec) -> str:
    """Deterministic policy hash (domain-separated SHA-256[:16])."""
    return artifact_id("loading_policy", policy_payload(policy))


def policy_to_dict(policy: LoadingPolicySpec) -> dict:
    """Full policy description for evidence JSON/CSV."""
    payload = policy_payload(policy)
    payload["fingerprint"] = policy_fingerprint(policy)
    return payload


# --------------------------------------------------------------------------- legacy adapters


def legacy_v7_policy(target, params, metrics=None, *, policy_id="legacy_v7_load"
                      ) -> LoadingPolicySpec:
    """The v7/v10/v11 objective ``load`` term, using the *actual* run constants.

    ``loaded_re_z``, ``lfp_re_z`` and ``lfp_crossover_ratio`` come from ``params``.  The upper
    bound is resolved with :func:`scalar_v7._resolve_f11_hz` (explicit ``loaded_hi_hz``, then
    driver-exit f11, then the stored design f11) so a replay and this policy see the same
    window.  ``metrics`` is optional only for a target that carries an explicit/driver bound.
    """
    fx = float(target.f0_effective_hz())
    band_hi = float(target.band_hi_hz)
    f11 = _resolve_f11_hz(target, metrics) if metrics is not None else None
    explicit = getattr(target, "loaded_hi_hz", None)
    driver = getattr(target, "driver_exit_radius_mm", None)
    if f11 is not None:
        loaded_hi = min(band_hi, float(f11))
    else:
        loaded_hi = band_hi
    if explicit is not None and _finite_or_none(explicit) is not None:
        upper_policy = "explicit"
    elif driver is not None and _finite_or_none(driver) is not None:
        upper_policy = "driver_f11"
    elif f11 is not None:
        upper_policy = "stored_f11"
    else:
        upper_policy = "band_hi"
    return LoadingPolicySpec(
        policy_id=policy_id,
        name="v7/v10/v11 objective load term",
        physical_intent=(
            "Penalise a late LFP20 crossing relative to F_X and a Re(z) shortfall against an "
            "absolute floor over the driver-loaded window."
        ),
        provenance={
            "implementation": "hornlab_search/objective/scalar_v7.py::_load_v7",
            "lfp_crossing": "scalar_v7._first_crossing_hz (log2-f, linear in z)",
            "upper_bound": "scalar_v7._resolve_f11_hz precedence",
            "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md WP4",
        },
        crossover_hz=fx,
        evaluation_band_hz=(fx, loaded_hi),
        source_validity_band_hz=None,
        onset_rule="first",
        lfp_threshold=float(params.lfp_re_z),
        onset_ratio=float(params.lfp_crossover_ratio),
        r_floor=float(params.loaded_re_z),
        r_floor_mode="absolute",
        control_min_r=None,
        upper_bound_policy=upper_policy,
        upper_bound_hz=None if f11 is None else float(f11),
        sustained={},
        uncertainty={"margin_abs": 0.0, "source": "exact legacy arithmetic"},
        driver_model_tier_required=None,
        driver_model_tier_available=None,
        output_protection_assumptions={"clip": False},
        legacy_profile="v7_load",
    )


def _gate_resolve_f11(explicit, driver_f11, stored_f11) -> float | None:
    """Replica of ``gate_audit.resolve_f11_hz`` precedence (explicit, driver, stored)."""
    for candidate in (explicit, driver_f11, stored_f11):
        if candidate is not None:
            return candidate
    return None


def legacy_gate_audit_policy(f_x, band_hi, f11_hz=None, *, loaded_hi_hz=None,
                             f11_source=None,
                             policy_id="legacy_gate_audit") -> LoadingPolicySpec:
    """``gate_audit.gate_loading`` as an explicit policy.

    ``band_hi`` is the brief band; the gate hard-caps it at ``min(8000, band_hi)``.  ``f11_hz``
    is the *resolved* upper bound (explicit ``loaded_hi_hz``, then driver-exit f11, then stored
    design f11).  ``f11_source`` records which branch supplied it; the adapter also honours an
    explicit ``loaded_hi_hz`` passed directly.
    """
    gate_band_hi = min(GATE_HARD_BAND_HI_HZ, float(band_hi))
    if loaded_hi_hz is not None:
        upper_policy = "explicit"
        resolved = loaded_hi_hz
    elif f11_source == "driver_f11":
        upper_policy = "driver_f11"
        resolved = f11_hz
    elif f11_source == "stored_f11":
        upper_policy = "stored_f11"
        resolved = f11_hz
    elif f11_hz is not None:
        upper_policy = "driver_f11"
        resolved = f11_hz
    else:
        upper_policy = "band_hi"
        resolved = None
    return LoadingPolicySpec(
        policy_id=policy_id,
        name="gate_audit loading gate",
        physical_intent=(
            "Boolean legacy gate: LFP20 * 1.6 <= F_X and every solved Re(z) in the loaded "
            "window at or above 0.50."
        ),
        provenance={
            "implementation": "tools/rescore/gate_audit.py::gate_loading",
            "lfp_crossing": "gate_audit.crossing_freq (all-finite requirement, resolved-low note)",
            "band_hi": f"min({GATE_HARD_BAND_HI_HZ:g}, brief band_hi)",
            "upper_bound": "gate_audit.resolve_f11_hz precedence",
            "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md WP4",
        },
        crossover_hz=float(f_x),
        evaluation_band_hz=(float(f_x), gate_band_hi),
        source_validity_band_hz=None,
        onset_rule="first",
        lfp_threshold=GATE_LFP_RE_Z,
        onset_ratio=GATE_LFP_CROSSOVER_RATIO,
        r_floor=GATE_LOADED_RE_Z,
        r_floor_mode="absolute",
        control_min_r=None,
        upper_bound_policy=upper_policy,
        upper_bound_hz=None if resolved is None else float(resolved),
        sustained={},
        uncertainty={"margin_abs": 0.0, "source": "exact legacy gate arithmetic"},
        driver_model_tier_required=None,
        driver_model_tier_available=None,
        output_protection_assumptions={"clip": False, "unresolved_fails": True},
        legacy_profile="gate_audit",
    )


def legacy_bb_h_rule5_policy(control_min_r, *, policy_id="legacy_bb_h_rule5"
                             ) -> LoadingPolicySpec:
    """The bb_h study rule: ``min Re z(f >= 880, no upper cap) >= control_min - 0.1``."""
    return LoadingPolicySpec(
        policy_id=policy_id,
        name="bb_h study rule 5",
        physical_intent=(
            "Control-relative loading screen used by the bb_h experiment: no stored Re(z) "
            "sample at or above 880 Hz may fall more than 0.1 below the control minimum."
        ),
        provenance={
            "implementation": "docs/evidence/cd_backbone_2026-11-25/analyze.py:129",
            "filter": f"f >= {BB_H_WINDOW_LO_HZ:g} Hz (named 'from 900 Hz')",
            "upper_cap": None,
            "floor": f"control_min_re_z - {BB_H_FLOOR_OFFSET:g}",
            "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md sections 2.2, WP4",
        },
        crossover_hz=BB_H_WINDOW_LO_HZ,
        evaluation_band_hz=(BB_H_WINDOW_LO_HZ, float("inf")),
        source_validity_band_hz=None,
        onset_rule="none",
        lfp_threshold=None,
        onset_ratio=None,
        r_floor=BB_H_FLOOR_OFFSET,
        r_floor_mode="relative_control",
        control_min_r=_finite_or_none(control_min_r),
        upper_bound_policy="band_hi",
        upper_bound_hz=None,
        sustained={},
        uncertainty={"margin_abs": 0.0, "source": "exact legacy study arithmetic"},
        driver_model_tier_required=None,
        driver_model_tier_available=None,
        output_protection_assumptions={"clip": False, "no_upper_cap": True},
        legacy_profile="bb_h_rule5",
    )


def research_bounded_policy(f_x, band_hi, *, r_floor: float | None = 0.50,
                            r_floor_mode="absolute",
                            control_min_r: float | None = None,
                            lfp_threshold: float | None = 0.20,
                            onset_ratio: float | None = 1.6,
                            onset_rule="first",
                            source_validity_band_hz: tuple[float, float] | None = None,
                            upper_bound_policy: Literal[
                                "explicit", "driver_f11", "stored_f11", "band_hi"
                            ] = "band_hi",
                            upper_bound_hz=None,
                            driver_model_tier_required=None,
                            driver_model_tier_available=None,
                            uncertainty=None, common_band_hz=None,
                            sustained=None, policy_id="research_bounded",
                            name="Bounded loading policy",
                            provenance=None) -> LoadingPolicySpec:
    """A bounded, uncertainty-aware research policy (never production wiring)."""
    if onset_rule not in ("first", "sustained", "none"):
        raise ValueError(f"unknown onset_rule {onset_rule!r}")
    if r_floor_mode not in ("absolute", "relative_control"):
        raise ValueError(f"unknown r_floor_mode {r_floor_mode!r}")
    unc = dict(uncertainty or {})
    if common_band_hz is not None:
        unc["common_band_hz"] = [float(common_band_hz[0]), float(common_band_hz[1])]
    return LoadingPolicySpec(
        policy_id=str(policy_id),
        name=str(name),
        physical_intent=(
            "Judge loading over an explicit common band with an explicit Re(z) floor and "
            "onset rule; missing data or a narrower window never counts as a pass."
        ),
        provenance=dict(provenance or {
            "implementation": "hornlab_search/objective/loading_policy.py",
            "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md WP4",
            "status": "research_only",
        }),
        crossover_hz=float(f_x),
        evaluation_band_hz=(float(f_x), float(band_hi)),
        source_validity_band_hz=None if source_validity_band_hz is None
        else (float(source_validity_band_hz[0]), float(source_validity_band_hz[1])),
        onset_rule=onset_rule,
        lfp_threshold=None if lfp_threshold is None else float(lfp_threshold),
        onset_ratio=None if onset_ratio is None else float(onset_ratio),
        r_floor=None if r_floor is None else float(r_floor),
        r_floor_mode=r_floor_mode,
        control_min_r=None if control_min_r is None else float(control_min_r),
        upper_bound_policy=upper_bound_policy,
        upper_bound_hz=None if upper_bound_hz is None else float(upper_bound_hz),
        sustained=dict(sustained or {}),
        uncertainty=unc,
        driver_model_tier_required=driver_model_tier_required,
        driver_model_tier_available=driver_model_tier_available,
        output_protection_assumptions={"clip": False, "research_only": True},
        legacy_profile="research_bounded",
    )


# --------------------------------------------------------------------------- legacy references


def v7_reference_penalty(metrics, target, params) -> float:
    """Exact reference value from the production ``_load_v7`` (never re-derived)."""
    return float(_load_v7(metrics, target, params)[0])


def v7_reference_diagnostics(metrics, target, params) -> dict:
    """Exact ``_load_v7`` diagnostics (LFP20, window, min Re(z))."""
    return dict(_load_v7(metrics, target, params)[1])


def _v7_raw_from_result(result: LoadingResult, policy: LoadingPolicySpec):
    """Re-derive the v7 raw penalty from a ``LoadingResult`` using the same semantics."""
    f = np.asarray(result.freqs_hz, dtype=float)
    r = np.asarray(result.r, dtype=float)
    fx = float(policy.crossover_hz)
    hi = float(policy.evaluation_band_hz[1])
    candidate = _finite_or_none(policy.upper_bound_hz)
    if candidate is not None and policy.upper_bound_policy != "band_hi":
        hi = min(hi, candidate)
    loaded = np.isfinite(r) & (f >= fx) & (f <= hi)
    if not loaded.any():
        return None, {"reason": "no finite Re(z) inside the loaded window",
                      "loaded_hi_hz": hi}
    rez_min = float(np.min(r[loaded]))
    threshold = policy.lfp_threshold
    ratio = policy.onset_ratio
    floor = policy.r_floor
    if threshold is None or ratio is None or floor is None:
        return None, {"reason": "legacy v7 constants are missing",
                      "loaded_hi_hz": hi, "rez_min_from_fx": rez_min}
    lfp20 = _first_crossing_hz(f, r, float(threshold))
    if lfp20 is None:
        return None, {"reason": "LFP20 unresolved above the stored grid",
                      "loaded_hi_hz": hi, "rez_min_from_fx": rez_min}
    lfp_pen = max(0.0, math.log2(lfp20 * float(ratio) / fx))
    rez_pen = max(0.0, float(floor) - rez_min)
    raw = lfp_pen + rez_pen
    if not math.isfinite(raw):
        return None, {"reason": "non-finite raw penalty", "loaded_hi_hz": hi}
    return float(raw), {
        "lfp20_hz": float(lfp20),
        "lfp_penalty": float(lfp_pen),
        "rez_penalty": float(rez_pen),
        "rez_min_from_fx": rez_min,
        "loaded_hi_hz": float(hi),
        "reason": None,
    }


def assert_v7_stored_parity(metrics, target, params, result: LoadingResult,
                            policy: LoadingPolicySpec) -> dict:
    """Assert this policy's raw penalty equals ``_load_v7`` on one stored row.

    Returns the shared diagnostics.  Raises ``AssertionError`` on any difference.  An
    unmeasurable legacy term (``NAN_TERM_FILL``) must map to ``None`` here, never to a number.
    """
    reference = float(_load_v7(metrics, target, params)[0])
    diag = v7_reference_diagnostics(metrics, target, params)
    raw, own = _v7_raw_from_result(result, policy)
    if reference == NAN_TERM_FILL:
        if raw is not None:
            raise AssertionError(
                f"v7 parity: reference is NAN_TERM_FILL but policy produced {raw!r}"
            )
    else:
        if raw is None or raw != reference:
            raise AssertionError(
                f"v7 parity: policy raw {raw!r} != _load_v7 {reference!r}"
            )
        ref_min = _finite_or_none(diag.get("rez_min_from_fx"))
        own_min = _finite_or_none(own.get("rez_min_from_fx"))
        if ref_min != own_min:
            raise AssertionError(
                f"v7 parity: policy min Re(z) {own_min!r} != _load_v7 {ref_min!r}"
            )
        ref_lfp = _finite_or_none(diag.get("lfp20_hz"))
        own_lfp = _finite_or_none(own.get("lfp20_hz"))
        if ref_lfp != own_lfp:
            raise AssertionError(
                f"v7 parity: policy LFP20 {own_lfp!r} != _load_v7 {ref_lfp!r}"
            )
    return {"reference": reference, "policy_raw": raw, "diagnostics": diag}


# --------------------------------------------------------------------------- gate_audit replica


def _gate_interp_log_f(freqs, values, x: float) -> float:
    """Replica of ``gate_audit.interp_log_f`` (no extrapolation)."""
    f = np.asarray(freqs, dtype=float)
    y = np.asarray(values, dtype=float)
    if f.size == 0 or f.size != y.size:
        return float("nan")
    try:
        x = float(x)
    except (TypeError, ValueError):
        return float("nan")
    if not math.isfinite(x) or x < f[0] or x > f[-1]:
        return float("nan")
    return float(np.interp(math.log(x), np.log(f), y))


def _gate_crossing(freqs, values, level: float):
    """Replica of ``gate_audit.crossing_freq`` (all-finite grid, resolved-low note)."""
    f = np.asarray(freqs, dtype=float)
    z = np.asarray(values, dtype=float)
    if f.size == 0 or f.size != z.size:
        return None, "no solved frequencies"
    if not np.isfinite(z).all():
        return None, "non-finite z_throat_real"
    if z[0] >= level:
        return float(f[0]), f"<= {f[0]:g}"
    for i in range(f.size - 1):
        if z[i] < level <= z[i + 1]:
            log_f = np.interp(
                level,
                [z[i], z[i + 1]],
                [math.log(f[i]), math.log(f[i + 1])],
            )
            return float(math.exp(log_f)), ""
    return None, (
        f"no upward crossing of {level:g} at or below the highest solved frequency "
        f"{f[-1]:g} Hz"
    )


def _gate_audit_arrays(freqs, z_real, f_x: float, f11_hz=None, band_hi=None) -> dict:
    """Array-level replica of ``gate_audit.gate_loading``; returns a plain dict."""
    f = np.asarray(freqs, dtype=float)
    z = None if z_real is None else np.asarray(z_real, dtype=float)
    hi = float("inf") if band_hi is None else float(band_hi)
    f11 = None
    if f11_hz is not None:
        try:
            candidate = float(f11_hz)
        except (TypeError, ValueError):
            candidate = float("nan")
        if math.isfinite(candidate) and candidate > 0.0:
            f11 = candidate
            hi = min(hi, f11)
    loaded_hi = hi if math.isfinite(hi) else None
    out = {
        "gate_passed": False,
        "gate_unresolved": True,
        "gate_reason": "",
        "gate_value": None,
        "lfp20_hz": None,
        "lfp50_hz": None,
        "lfp70_hz": None,
        "lfp20_note": "",
        "f11_hz": f11,
        "loaded_hi_hz": loaded_hi,
        "rez_at_fx": None,
        "rez_min_from_fx": None,
        "rez_min_hz": None,
    }
    if z is None or z.size != f.size or f.size == 0:
        out["gate_reason"] = "no usable z_throat_real"
        return out

    lfp20, note20 = _gate_crossing(f, z, GATE_LFP_RE_Z)
    lfp50, _ = _gate_crossing(f, z, 0.50)
    lfp70, _ = _gate_crossing(f, z, 0.70)
    rez_at_fx = _gate_interp_log_f(f, z, f_x)
    loaded = (f >= f_x) & (f <= hi)
    if loaded.any() and np.isfinite(z[loaded]).all():
        loaded_idx = np.flatnonzero(loaded)
        local = int(loaded_idx[int(np.argmin(z[loaded_idx]))])
        rez_min = float(z[local])
        rez_min_hz = float(f[local])
    else:
        rez_min = float("nan")
        rez_min_hz = None

    problems: list[str] = []
    unresolved = False
    if lfp20 is None:
        unresolved = True
        problems.append(f"LFP20 unresolved: {note20}")
    elif lfp20 * GATE_LFP_CROSSOVER_RATIO > f_x:
        problems.append(
            f"LFP20 {lfp20:.1f} Hz x {GATE_LFP_CROSSOVER_RATIO:g} = "
            f"{lfp20 * GATE_LFP_CROSSOVER_RATIO:.1f} Hz > F_X {f_x:g} Hz"
        )
    if hi < f_x:
        unresolved = True
        problems.append(f"loaded window ends at {hi:g} Hz, below F_X={f_x:g} Hz")
    elif not loaded.any():
        unresolved = True
        problems.append(f"no solved frequency in [{f_x:g}, {hi:g}] Hz")
    elif not np.isfinite(z[loaded]).all():
        unresolved = True
        problems.append(f"non-finite Re z in [{f_x:g}, {hi:g}] Hz")
    elif rez_min < GATE_LOADED_RE_Z:
        problems.append(
            f"Re z {rez_min:.3f} < {GATE_LOADED_RE_Z:g} in [{f_x:g}, {hi:g}] Hz"
        )

    out.update({
        "gate_passed": not problems,
        "gate_unresolved": unresolved,
        "gate_reason": "; ".join(problems),
        "gate_value": lfp20,
        "lfp20_hz": lfp20,
        "lfp50_hz": lfp50,
        "lfp70_hz": lfp70,
        "lfp20_note": note20,
        "rez_at_fx": rez_at_fx,
        "rez_min_from_fx": rez_min,
        "rez_min_hz": rez_min_hz,
    })
    return out


def gate_audit_reference(freqs, z_real, f_x: float, f11_hz=None, band_hi=None) -> dict:
    """Public array-level reference used by tests and the audit tool."""
    return _gate_audit_arrays(freqs, z_real, f_x, f11_hz=f11_hz, band_hi=band_hi)


def assert_gate_audit_parity(module, freqs, z_real, f_x: float, f11_hz=None,
                             band_hi=None) -> dict:
    """Assert the replica matches ``module.gate_loading`` exactly on one stored row."""
    reference = module.gate_loading(
        freqs, z_real, f_x, f11_hz=f11_hz, band_hi=band_hi
    )
    own = _gate_audit_arrays(freqs, z_real, f_x, f11_hz=f11_hz, band_hi=band_hi)
    checks = {
        "gate": (own["gate_passed"], reference.gate.passed),
        "unresolved": (own["gate_unresolved"], reference.gate.unresolved),
        "reason": (own["gate_reason"], reference.gate.reason),
        "value": (own["gate_value"], reference.gate.value),
        "lfp20_hz": (own["lfp20_hz"], reference.lfp20_hz),
        "lfp50_hz": (own["lfp50_hz"], reference.lfp50_hz),
        "lfp70_hz": (own["lfp70_hz"], reference.lfp70_hz),
        "lfp20_note": (own["lfp20_note"], reference.lfp20_note),
        "f11_hz": (own["f11_hz"], reference.f11_hz),
        "loaded_hi_hz": (own["loaded_hi_hz"], reference.loaded_hi_hz),
        "rez_at_fx": (own["rez_at_fx"], reference.rez_at_fx),
        "rez_min_from_fx": (own["rez_min_from_fx"], reference.rez_min_from_fx),
    }
    for name, (left, right) in checks.items():
        same = left == right
        if not same and isinstance(left, float) and isinstance(right, float):
            same = math.isclose(left, right, rel_tol=0.0, abs_tol=0.0)
        if not same:
            raise AssertionError(f"gate_audit parity {name}: {left!r} != {right!r}")
    return own


# --------------------------------------------------------------------------- evaluators


def _evaluate_v7(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome:
    coverage = _coverage(result.freqs_hz, result.r, policy.crossover_hz,
                         float(policy.evaluation_band_hz[1]))
    raw, diag = _v7_raw_from_result(result, policy)
    data_quality = {
        "legacy_profile": policy.legacy_profile,
        "lfp_threshold": policy.lfp_threshold,
        "onset_ratio": policy.onset_ratio,
        "loaded_re_z": policy.r_floor,
        "upper_bound_policy": policy.upper_bound_policy,
        "upper_bound_hz": policy.upper_bound_hz,
        **diag,
    }
    if raw is None:
        return _outcome(
            policy, "UNRESOLVED",
            support="exact_legacy_v7",
            coverage=coverage, data_quality=data_quality,
            reasons=(str(diag.get("reason") or "v7_raw_penalty_unmeasurable"),),
        )
    lo, hi, status, reasons = _decision(raw, _uncertainty(policy))
    return _outcome(
        policy, status,
        margin_lo=lo, margin_hi=hi, observed=raw, threshold=0.0,
        unit="raw_v7_load_penalty", binding_hz=_finite_or_none(diag.get("lfp20_hz")),
        support="exact_legacy_v7", coverage=coverage, data_quality=data_quality,
        reasons=reasons,
    )


def _evaluate_gate_audit(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome:
    band_hi = float(policy.evaluation_band_hz[1])
    f11 = policy.upper_bound_hz if policy.upper_bound_policy != "band_hi" else None
    ref = _gate_audit_arrays(result.freqs_hz, result.r, policy.crossover_hz,
                             f11_hz=f11, band_hi=band_hi)
    coverage = _coverage(result.freqs_hz, result.r, policy.crossover_hz,
                         float(ref["loaded_hi_hz"] or band_hi))
    data_quality = {
        "legacy_profile": policy.legacy_profile,
        "lfp20_hz": ref["lfp20_hz"],
        "lfp20_note": ref["lfp20_note"],
        "lfp50_hz": ref["lfp50_hz"],
        "lfp70_hz": ref["lfp70_hz"],
        "loaded_hi_hz": ref["loaded_hi_hz"],
        "rez_at_fx": ref["rez_at_fx"],
        "rez_min_from_fx": ref["rez_min_from_fx"],
        "rez_min_hz": ref["rez_min_hz"],
        "gate_reason": ref["gate_reason"],
        "unresolved_fails": True,
    }
    if ref["gate_unresolved"]:
        return _outcome(
            policy, "UNRESOLVED",
            support="exact_legacy_gate_audit", coverage=coverage,
            data_quality=data_quality,
            reasons=(ref["gate_reason"] or "legacy_gate_unresolved",),
        )
    lfp20 = _finite_or_none(ref["lfp20_hz"])
    rez_min = _finite_or_none(ref["rez_min_from_fx"])
    components = []
    if lfp20 is not None and policy.onset_ratio is not None:
        components.append(math.log2(lfp20 * float(policy.onset_ratio) / float(policy.crossover_hz)))
    if rez_min is not None and policy.r_floor is not None:
        components.append(float(policy.r_floor) - rez_min)
    if not components:
        return _outcome(
            policy, "UNRESOLVED",
            support="exact_legacy_gate_audit", coverage=coverage,
            data_quality=data_quality, reasons=("no_finite_component",),
        )
    g = max(components)
    lo, hi, status, reasons = _decision(g, _uncertainty(policy))
    if ref["gate_passed"]:
        status = "PASS" if hi <= 0.0 else "UNRESOLVED"
        reasons = () if status == "PASS" else ("uncertainty_straddles_zero",)
    else:
        status = "FAIL" if lo > 0.0 else "UNRESOLVED"
        reasons = ("positive_margin",) if status == "FAIL" else (
            "uncertainty_straddles_zero",)
    floor_component = (
        float(policy.r_floor) - rez_min
        if (rez_min is not None and policy.r_floor is not None) else None
    )
    if floor_component is not None and floor_component == g:
        binding_hz = _finite_or_none(ref["rez_min_hz"])
    else:
        binding_hz = _finite_or_none(ref["lfp20_hz"])
    return _outcome(
        policy, status,
        margin_lo=lo, margin_hi=hi, observed=g, threshold=0.0,
        unit="max(log2_onset_ratio, R_shortfall)",
        binding_hz=binding_hz,
        support="exact_legacy_gate_audit", coverage=coverage,
        data_quality={**data_quality, "components": components},
        reasons=reasons,
    )


def _evaluate_bb_h(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome:
    f = np.asarray(result.freqs_hz, dtype=float)
    r = np.asarray(result.r, dtype=float)
    floor, floor_reason = _resolve_floor(policy)
    sel = f >= BB_H_WINDOW_LO_HZ
    values = r[sel]
    finite = np.isfinite(values)
    n_samples = int(values.size)
    n_finite = int(np.count_nonzero(finite))
    coverage = {
        "requested_band_hz": [BB_H_WINDOW_LO_HZ, None],
        "upper_cap_hz": None,
        "n_samples": n_samples,
        "n_finite": n_finite,
        "finite_fraction": (n_finite / n_samples) if n_samples else 0.0,
        "missing_segments_hz": None if n_finite == n_samples else "below_880_or_nonfinite",
        "reason": None,
    }
    data_quality = {
        "legacy_profile": policy.legacy_profile,
        "filter_hz": BB_H_WINDOW_LO_HZ,
        "upper_cap_hz": None,
        "control_min_r": policy.control_min_r,
        "floor_offset_r": policy.r_floor,
        "floor": floor,
        "unbounded": True,
    }
    if floor is None:
        return _outcome(
            policy, "UNRESOLVED", support="exact_legacy_bb_h_rule5",
            coverage=coverage, data_quality=data_quality,
            reasons=(floor_reason or "floor_unresolved",),
        )
    if n_finite == 0:
        return _outcome(
            policy, "UNRESOLVED", support="exact_legacy_bb_h_rule5",
            coverage=coverage, data_quality=data_quality,
            reasons=("no_finite_re_z_at_or_above_880_hz",),
        )
    finite_idx = np.flatnonzero(finite)
    local = int(finite_idx[int(np.argmin(values[finite_idx]))])
    min_r = float(values[local])
    min_hz = float(f[sel][local])
    margin = float(floor) - min_r
    below = values < floor
    deficient = np.flatnonzero(below & finite)
    data_quality.update({
        "min_r": min_r,
        "min_r_hz": min_hz,
        "deficient_sample_count": int(deficient.size),
        "deficient_band_width_hz": (
            float(f[sel][deficient[-1]] - f[sel][deficient[0]]) if deficient.size else 0.0
        ),
    })
    lo, hi, status, reasons = _decision(margin, _uncertainty(policy))
    return _outcome(
        policy, status,
        margin_lo=lo, margin_hi=hi, observed=margin, threshold=0.0,
        unit="R_shortfall_vs_control_floor", binding_hz=min_hz,
        support="exact_legacy_bb_h_rule5", coverage=coverage,
        data_quality=data_quality, reasons=reasons,
    )


def _evaluate_research(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome:
    f = np.asarray(result.freqs_hz, dtype=float)
    r = np.asarray(result.r, dtype=float)
    lo_req = float(policy.evaluation_band_hz[0])
    hi_req = float(policy.evaluation_band_hz[1])
    if not math.isfinite(hi_req):
        hi_req = float(f[-1])
    if policy.upper_bound_hz is not None and policy.upper_bound_policy != "band_hi":
        hi_req = min(hi_req, float(policy.upper_bound_hz))
    coverage = _coverage(f, r, lo_req, hi_req)
    floor, floor_reason = _resolve_floor(policy)
    data_quality = {
        "legacy_profile": policy.legacy_profile,
        "r_floor": policy.r_floor,
        "r_floor_mode": policy.r_floor_mode,
        "control_min_r": policy.control_min_r,
        "floor": floor,
        "onset_rule": policy.onset_rule,
        "lfp_threshold": policy.lfp_threshold,
        "onset_ratio": policy.onset_ratio,
        "source_validity_band_hz": policy.source_validity_band_hz,
        "driver_model_tier_required": policy.driver_model_tier_required,
        "driver_model_tier_available": policy.driver_model_tier_available,
        "excluded": None,
    }
    reasons: list[str] = []

    # Explicit exclusion is the only route to NOT_APPLICABLE.
    excluded = (policy.uncertainty or {}).get("excluded")
    if excluded:
        data_quality["excluded"] = str(excluded)
        return _outcome(
            policy, "NOT_APPLICABLE", support="explicit_policy_exclusion",
            coverage=coverage, data_quality=data_quality,
            reasons=(str(excluded),),
        )

    common = (policy.uncertainty or {}).get("common_band_hz")
    if common is not None:
        common_lo, common_hi = float(common[0]), float(common[1])
        data_quality["common_band_hz"] = [common_lo, common_hi]
        data_quality["window_is_common_band"] = (
            abs(lo_req - common_lo) <= 1e-9 and abs(hi_req - common_hi) <= 1e-9
        )
        if lo_req > common_lo + 1e-9 or hi_req < common_hi - 1e-9:
            data_quality["shorter_window_not_rewarded"] = True
            return _outcome(
                policy, "UNRESOLVED", support="common_band_required",
                coverage=coverage, data_quality=data_quality,
                reasons=("evaluation_band_narrower_than_common_band",),
            )

    validity = policy.source_validity_band_hz
    if validity is not None:
        v_lo, v_hi = float(validity[0]), float(validity[1])
        missing_segments = []
        if lo_req < v_lo:
            missing_segments.append([lo_req, min(v_lo, hi_req)])
        if hi_req > v_hi:
            missing_segments.append([max(v_hi, lo_req), hi_req])
        data_quality["source_validity_missing_segments_hz"] = missing_segments
        if missing_segments:
            return _outcome(
                policy, "UNRESOLVED", support="source_validity_required",
                coverage=coverage, data_quality=data_quality,
                reasons=("evaluation_band_outside_source_validity",),
            )

    required = _finite_or_none(policy.driver_model_tier_required)
    if required is not None:
        available = policy.driver_model_tier_available
        if available != required:
            return _outcome(
                policy, "UNRESOLVED", support="driver_model_tier_required",
                coverage=coverage, data_quality=data_quality,
                reasons=("driver_model_tier_unavailable",),
            )

    min_coverage = _finite_or_none((policy.uncertainty or {}).get("min_coverage_fraction"))
    if min_coverage is None:
        min_coverage = 1.0
    data_quality["min_coverage_fraction"] = float(min_coverage)
    if coverage.get("reason") is not None:
        return _outcome(
            policy, "UNRESOLVED", support="bounded_research",
            coverage=coverage, data_quality=data_quality,
            reasons=(str(coverage["reason"]),),
        )
    span_fraction = float(coverage.get("span_fraction", 0.0))
    finite_fraction = float(coverage.get("finite_fraction", 0.0))
    if int(coverage.get("n_finite", 0)) != int(coverage.get("n_samples", 0)):
        return _outcome(
            policy, "UNRESOLVED", support="bounded_research",
            coverage=coverage, data_quality=data_quality,
            reasons=("non_finite_re_z_in_band",),
        )
    if span_fraction + 1e-12 < float(min_coverage) or finite_fraction + 1e-12 < float(min_coverage):
        return _outcome(
            policy, "UNRESOLVED", support="bounded_research",
            coverage=coverage, data_quality=data_quality,
            reasons=("coverage_below_required",),
        )

    lo_eff, hi_eff, has_span = _band(f, lo_req, hi_req)
    if not has_span:
        return _outcome(
            policy, "UNRESOLVED", support="bounded_research",
            coverage=coverage, data_quality=data_quality,
            reasons=("evaluation_band_outside_sampled_support",),
        )
    in_band = (f >= lo_eff) & (f <= hi_eff)
    usable = in_band & np.isfinite(r)
    components: list[float] = []
    binding_hz = None

    if floor is None:
        reasons.append(floor_reason or "floor_unresolved")
    else:
        worst_idx = int(np.flatnonzero(usable)[int(np.argmin(r[usable]))])
        min_r = float(r[worst_idx])
        deficit_mode = str((policy.uncertainty or {}).get("deficit_mode", "worst"))
        if deficit_mode == "integrated":
            integral = integrated_deficit(f, r, lo_eff, hi_eff, floor)
            mean_deficit = _finite_or_none(integral.get("mean_deficit"))
            g_floor = mean_deficit if mean_deficit is not None else None
            data_quality["deficit_mode"] = "integrated_mean"
            data_quality["integrated_deficit"] = integral.get("integrated_deficit")
        else:
            g_floor = float(floor) - min_r
            data_quality["deficit_mode"] = "worst"
        data_quality.update({
            "min_r": min_r,
            "min_r_hz": float(f[worst_idx]),
            "worst_deficit": max(0.0, float(floor) - min_r),
        })
        if g_floor is not None:
            components.append(float(g_floor))
            binding_hz = float(f[worst_idx])

    if policy.onset_rule != "none" and policy.lfp_threshold is not None \
            and policy.onset_ratio is not None:
        threshold = float(policy.lfp_threshold)
        if policy.onset_rule == "sustained":
            mask = np.isfinite(r) & (r >= threshold)
            cfg = dict(policy.sustained or {})
            onset = sustained_onset_bounded(
                f, mask, hi_eff,
                float(cfg.get("min_dwell_octaves", 0.5)),
                float(cfg.get("max_gap_octaves", 0.5)),
            )
            data_quality["sustained_onset"] = onset.to_dict()
            if onset.status not in ("valid", "censored_low") or onset.onset_hz is None:
                return _outcome(
                    policy, "UNRESOLVED", support="bounded_research",
                    coverage=coverage, data_quality=data_quality,
                    reasons=(f"onset_{onset.status}",),
                )
            onset_hz = float(onset.onset_hz)
            onset_support = onset.status
        else:
            crossing = first_crossing(f, r, threshold)
            data_quality["first_crossing"] = crossing.to_dict()
            if crossing.hz is None:
                return _outcome(
                    policy, "UNRESOLVED", support="bounded_research",
                    coverage=coverage, data_quality=data_quality,
                    reasons=(f"onset_{crossing.support}",),
                )
            onset_hz = float(crossing.hz)
            onset_support = crossing.support
        g_onset = math.log2(onset_hz * float(policy.onset_ratio) / float(policy.crossover_hz))
        components.append(float(g_onset))
        data_quality.update({
            "onset_hz": onset_hz,
            "onset_support": onset_support,
            "onset_ratio_hz": onset_hz * float(policy.onset_ratio),
        })
        if binding_hz is None:
            binding_hz = onset_hz

    if not components:
        return _outcome(
            policy, "UNRESOLVED", support="bounded_research",
            coverage=coverage, data_quality=data_quality,
            reasons=tuple(reasons) or ("no_research_constraint_configured",),
        )

    g = max(components)
    lo, hi, status, decision_reasons = _decision(g, _uncertainty(policy))
    all_reasons = tuple(reasons) + decision_reasons
    if reasons and status == "PASS":
        # A configured constraint that could not be evaluated is not a pass.
        status = "UNRESOLVED"
    data_quality["components"] = components
    return _outcome(
        policy, status,
        margin_lo=lo, margin_hi=hi, observed=g, threshold=0.0,
        unit="max(log2_onset_ratio, R_shortfall)",
        binding_hz=binding_hz,
        support="bounded_research", coverage=coverage,
        data_quality=data_quality, reasons=all_reasons,
    )


def evaluate_loading_policy(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome:
    """Evaluate ``policy`` against one stored :class:`LoadingResult`."""
    if not isinstance(result, LoadingResult):
        raise TypeError(f"result must be a LoadingResult, got {type(result)!r}")
    if not isinstance(policy, LoadingPolicySpec):
        raise TypeError(f"policy must be a LoadingPolicySpec, got {type(policy)!r}")
    if policy.legacy_profile == "v7_load":
        return _evaluate_v7(result, policy)
    if policy.legacy_profile == "gate_audit":
        return _evaluate_gate_audit(result, policy)
    if policy.legacy_profile == "bb_h_rule5":
        return _evaluate_bb_h(result, policy)
    if policy.legacy_profile == "research_bounded":
        return _evaluate_research(result, policy)
    raise ValueError(f"unknown legacy_profile {policy.legacy_profile!r}")


def aggregate_outcomes(outcomes: list[GateOutcome]) -> GateOutcome:
    """Aggregate required outcomes: any failure wins; all pass passes; else unresolved."""
    items = list(outcomes)
    if not items:
        return GateOutcome(
            status="NOT_APPLICABLE", margin_lo=None, margin_hi=None, observed=None,
            threshold=None, unit="aggregate", binding_hz=None, support="empty",
            coverage={}, data_quality={"n_outcomes": 0}, policy_id="aggregate",
            reasons=("no_outcomes",),
        )
    required = [o for o in items if o.status != "NOT_APPLICABLE"]
    if not required:
        return GateOutcome(
            status="NOT_APPLICABLE", margin_lo=None, margin_hi=None, observed=None,
            threshold=None, unit="aggregate", binding_hz=None,
            support="all_excluded", coverage={},
            data_quality={"n_outcomes": len(items), "n_required": 0},
            policy_id="aggregate", reasons=("all_outcomes_not_applicable",),
        )

    n_fail = sum(1 for o in required if o.status == "FAIL")
    n_unresolved = sum(1 for o in required if o.status == "UNRESOLVED")
    n_pass = sum(1 for o in required if o.status == "PASS")
    if n_fail:
        status: Status = "FAIL"
        reasons = ("required_failure",)
    elif n_unresolved:
        status = "UNRESOLVED"
        reasons = ("required_unresolved",)
    else:
        status = "PASS"
        reasons = ()

    los = [o.margin_lo for o in required if o.margin_lo is not None]
    his = [o.margin_hi for o in required if o.margin_hi is not None]
    observed = [o.observed for o in required if o.observed is not None]
    threshold = [o.threshold for o in required if o.threshold is not None]
    binding = [o for o in required if o.binding_hz is not None]
    return GateOutcome(
        status=status,
        margin_lo=max(los) if los else None,
        margin_hi=max(his) if his else None,
        observed=max(observed) if observed else None,
        threshold=max(threshold) if threshold else None,
        unit="aggregate_worst_margin",
        binding_hz=binding[0].binding_hz if binding else None,
        support="aggregate",
        coverage={
            "n_outcomes": len(items),
            "n_required": len(required),
            "n_pass": n_pass,
            "n_fail": n_fail,
            "n_unresolved": n_unresolved,
            "n_not_applicable": len(items) - len(required),
        },
        data_quality={"policy_ids": [o.policy_id for o in items],
                      "statuses": [o.status for o in items]},
        policy_id="aggregate",
        reasons=reasons,
    )
