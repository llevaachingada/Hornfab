"""Solver-free, replayable physical loading labels and exploratory constraints (C5).

Reads the stored normalized specific impedance ``z_throat`` (``R = Re(z)``, ``X = Im(z)`` as
stored; no sign rewrite, no clipping).  It does not change ``metrics/loading.py``,
``metrics/reflection.py``, any objective weight, gate or threshold.

Bands:
* ``lf_700_1000``: 700-1000 Hz (~0.515 octave) exploratory low-frequency band;
* ``home_900_5600``: 900-5600 Hz (the current Home fitness load band).

An exploratory completeness label requires >= 3 real finite in-band samples, endpoint
support on both band edges from a real bracketing pair, and a maximum log-frequency gap
<= 0.25 octave.  Interpolation is never used to invent R/X values; sparse coverage is
reported (with ``complete=False`` and reasons), never silently dropped or filled.

The plane-wave mismatch ``|(z-1)/(z+1)|^2`` is a reference proxy, not a measured reflection.
The resistance constraint ``g = R_floor - min(R)`` follows the BoTorch convention that
negative constraint values are feasible; it is exploratory only and never a geometry refusal.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np

from .loading import plane_wave_mismatch, sustained_onset_bounded, validate_frequency_grid

SCHEMA = "loading-label-v1"
STATUS_OK = "ok"
STATUS_REFUSED = "refused"

BAND_LF = "lf_700_1000"
BAND_HOME = "home_900_5600"
BANDS = {BAND_LF: (700.0, 1000.0), BAND_HOME: (900.0, 5600.0)}
RESEARCH_THRESHOLDS = (0.2, 0.5, 0.7)
MIN_IN_BAND_SAMPLES = 3
MAX_LOG_GAP_OCT = 0.25
LABEL_REFERENCE = "plane_wave_normalized_specific_impedance_v1"
PROXY_ASSUMPTIONS = (
    "z is the stored normalized specific impedance at the solver cap; R=Re(z), X=Im(z) as "
    "stored; |Gamma|^2=|(z-1)/(z+1)|^2 is a plane-wave port reference proxy, not a measured "
    "reflection and not an absolute electrical impedance")

REASON_INVALID_INPUT = "invalid_input"
REASON_NO_SAMPLES = "no_finite_samples"
REASON_NONFINITE_GRID = "nonfinite_frequency_grid"


def _finite(x) -> float | None:
    if x is None or isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _log_trapezoid(f, values, x):
    """Log-frequency trapezoid mean of ``values`` on ``x``; None if fewer than two points."""
    if x.size < 2:
        return None
    logf = np.log2(f.astype(float))
    span = float(logf[-1] - logf[0])
    if span <= 0.0:
        return None
    vals = np.asarray(values, dtype=float)
    integral = 0.0
    for i in range(x.size - 1):
        w = float(logf[i + 1] - logf[i])
        if w <= 0.0:
            continue
        integral += 0.5 * (float(vals[i]) + float(vals[i + 1])) * w
    return float(integral / span)


def _bracket(freqs_valid, endpoint):
    """Nearest stored real samples bracketing ``endpoint`` (no extrapolation)."""
    below = freqs_valid[freqs_valid <= endpoint]
    above = freqs_valid[freqs_valid >= endpoint]
    lo = float(below[-1]) if below.size else None
    hi = float(above[0]) if above.size else None
    return lo, hi


@dataclass(frozen=True)
class LoadingLabel:
    status: str
    reason: str = ""
    detail: str | None = None
    schema: str = SCHEMA
    band_name: str = ""
    band_requested_hz: tuple[float, float] | None = None
    band_effective_hz: tuple[float, float] | None = None
    complete: bool = False
    completeness_reasons: tuple[str, ...] = ()
    n_stored_frequencies: int = 0
    n_in_band: int = 0
    n_finite_in_band: int = 0
    n_nonfinite_in_band: int = 0
    n_outside_band: int = 0
    sampled_frequencies_hz: tuple[float, ...] = ()
    bracket_lo_hz: tuple[float, float] | None = None
    bracket_hi_hz: tuple[float, float] | None = None
    endpoint_supported_lo: bool = False
    endpoint_supported_hi: bool = False
    max_log_gap_oct: float | None = None
    in_band_max_log_gap_oct: float | None = None
    min_r: float | None = None
    log_weighted_mean_r: float | None = None
    rms_abs_x: float | None = None
    max_abs_x: float | None = None
    x_min: float | None = None
    x_max: float | None = None
    negative_r_count: int = 0
    negative_r_flag: bool = False
    deficit: dict = field(default_factory=dict)
    sustained_onset: dict = field(default_factory=dict)
    plane_wave_proxy_rms: float | None = None
    plane_wave_proxy_max: float | None = None
    plane_wave_proxy_assumptions: str = PROXY_ASSUMPTIONS
    raw_freqs_hz: tuple[float, ...] = ()
    raw_r: tuple[float, ...] = ()
    raw_x: tuple[float, ...] = ()
    raw_checksum: str = ""
    source_identity: dict = field(default_factory=dict)
    sign_convention: str = "X = Im(z) as stored (reactive sign retained, never negated or clipped)"
    units: str = "normalized specific impedance z (dimensionless); R=Re(z), X=Im(z)"
    reference: str = LABEL_REFERENCE
    frequency_axis: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    def to_dict(self) -> dict:
        return {
            "status": self.status, "reason": self.reason, "detail": self.detail,
            "schema": self.schema, "band_name": self.band_name,
            "band_requested_hz": (None if self.band_requested_hz is None
                                  else list(self.band_requested_hz)),
            "band_effective_hz": (None if self.band_effective_hz is None
                                  else list(self.band_effective_hz)),
            "complete": bool(self.complete),
            "completeness_reasons": list(self.completeness_reasons),
            "n_stored_frequencies": self.n_stored_frequencies,
            "n_in_band": self.n_in_band, "n_finite_in_band": self.n_finite_in_band,
            "n_nonfinite_in_band": self.n_nonfinite_in_band,
            "n_outside_band": self.n_outside_band,
            "sampled_frequencies_hz": list(self.sampled_frequencies_hz),
            "bracket_lo_hz": None if self.bracket_lo_hz is None else list(self.bracket_lo_hz),
            "bracket_hi_hz": None if self.bracket_hi_hz is None else list(self.bracket_hi_hz),
            "endpoint_supported_lo": bool(self.endpoint_supported_lo),
            "endpoint_supported_hi": bool(self.endpoint_supported_hi),
            "max_log_gap_oct": self.max_log_gap_oct,
            "in_band_max_log_gap_oct": self.in_band_max_log_gap_oct,
            "min_r": self.min_r, "log_weighted_mean_r": self.log_weighted_mean_r,
            "rms_abs_x": self.rms_abs_x, "max_abs_x": self.max_abs_x,
            "x_min": self.x_min, "x_max": self.x_max,
            "negative_r_count": self.negative_r_count,
            "negative_r_flag": self.negative_r_flag,
            "deficit": self.deficit, "sustained_onset": self.sustained_onset,
            "plane_wave_proxy_rms": self.plane_wave_proxy_rms,
            "plane_wave_proxy_max": self.plane_wave_proxy_max,
            "plane_wave_proxy_assumptions": self.plane_wave_proxy_assumptions,
            "raw_freqs_hz": list(self.raw_freqs_hz), "raw_r": list(self.raw_r),
            "raw_x": list(self.raw_x), "raw_checksum": self.raw_checksum,
            "source_identity": dict(self.source_identity),
            "sign_convention": self.sign_convention, "units": self.units,
            "reference": self.reference, "frequency_axis": dict(self.frequency_axis),
        }


def loading_label_from_arrays(freqs_hz, z_throat, *, band: str = BAND_LF,
                              source_identity: Mapping | None = None,
                              min_dwell_octaves: float = 0.0,
                              max_log_gap_oct: float = MAX_LOG_GAP_OCT,
                              physical_frequency_factor: float | None = None) -> LoadingLabel:
    """Compute one replayable loading label from stored frequencies and complex z."""
    if band not in BANDS:
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_INVALID_INPUT,
                            detail=f"unknown band {band!r}")
    lo_req, hi_req = BANDS[band]
    ident = dict(source_identity or {})
    try:
        f_all = np.asarray(freqs_hz, dtype=float)
        z_all = np.asarray(z_throat)
        re_all = np.asarray(np.real(z_all), dtype=float)
        im_all = np.asarray(np.imag(z_all), dtype=float)
    except (TypeError, ValueError) as exc:
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_INVALID_INPUT,
                            detail=str(exc), band_name=band,
                            band_requested_hz=(lo_req, hi_req),
                            source_identity=ident)
    if f_all.ndim != 1 or re_all.shape != f_all.shape or im_all.shape != f_all.shape:
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_INVALID_INPUT,
                            detail="freqs_hz and z must be 1-D arrays of equal length",
                            band_name=band, band_requested_hz=(lo_req, hi_req),
                            source_identity=ident)
    if f_all.size < 2 or not np.all(np.isfinite(f_all)) or np.any(f_all <= 0.0):
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_NONFINITE_GRID,
                            detail="frequency grid must be finite, positive and >= 2 samples",
                            band_name=band, band_requested_hz=(lo_req, hi_req),
                            source_identity=ident)
    try:
        validate_frequency_grid(f_all)
    except ValueError as exc:
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_INVALID_INPUT,
                            detail=str(exc), band_name=band,
                            band_requested_hz=(lo_req, hi_req), source_identity=ident)
    # Frequency-axis provenance: caller-declared geometric scaling (e.g. x18) is recorded
    # explicitly; without a declared factor the stored grid is reported as stored (never guessed).
    if physical_frequency_factor is not None:
        try:
            factor = float(physical_frequency_factor)
        except (TypeError, ValueError):
            factor = float("nan")
        if not math.isfinite(factor) or factor <= 0.0:
            return LoadingLabel(status=STATUS_REFUSED, reason=REASON_INVALID_INPUT,
                                detail="physical_frequency_factor must be finite and positive",
                                band_name=band, band_requested_hz=(lo_req, hi_req))
        f_use = f_all * factor
        axis_info = {"stored_freqs_hz": [float(v) for v in f_all],
                     "physical_freqs_hz": [float(v) for v in f_use],
                     "physical_frequency_factor": factor,
                     "source": "caller_declared_geometric_scale",
                     "verified": False,
                     "note": ("factor supplied by caller; raw stored frequencies are preserved "
                              "and not rewritten")}
    else:
        f_use = f_all
        axis_info = {"stored_freqs_hz": [float(v) for v in f_all],
                     "physical_freqs_hz": None,
                     "physical_frequency_factor": 1.0,
                     "source": "stored_axis_not_scaled",
                     "verified": False,
                     "note": ("no physical frequency transform declared; labels use stored "
                              "frequencies and do not assume geometric similarity")}
    f_all = f_use
    finite_mask = np.isfinite(re_all) & np.isfinite(im_all)
    in_band = (f_all >= lo_req) & (f_all <= hi_req)
    n_in = int(in_band.sum())
    valid_in_band = in_band & finite_mask
    n_valid = int(valid_in_band.sum())
    n_nonfinite = n_in - n_valid
    reasons: list[str] = []
    if n_valid == 0:
        reasons.append("no_finite_in_band_samples")
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_NO_SAMPLES,
                            detail="no finite in-band impedance sample",
                            band_name=band, band_requested_hz=(lo_req, hi_req),
                            n_stored_frequencies=int(f_all.size), n_in_band=n_in,
                            n_finite_in_band=0, n_nonfinite_in_band=n_nonfinite,
                            completeness_reasons=tuple(reasons), source_identity=ident)
    f_valid = f_all[finite_mask]
    lo_br = _bracket(f_valid, lo_req)
    hi_br = _bracket(f_valid, hi_req)
    lo_ok = (lo_br[0] is not None and lo_br[1] is not None
             and lo_br[1] - lo_br[0] >= 0.0
             and (lo_br[0] == lo_br[1]
                  or math.log2(lo_br[1] / lo_br[0]) <= max_log_gap_oct + 1e-12))
    hi_ok = (hi_br[0] is not None and hi_br[1] is not None
             and hi_br[1] - hi_br[0] >= 0.0
             and (hi_br[0] == hi_br[1]
                  or math.log2(hi_br[1] / hi_br[0]) <= max_log_gap_oct + 1e-12))
    # Support window covering both brackets (for the max-gap check)
    support_lo = min(v for v in (lo_br[0], hi_br[0]) if v is not None)
    support_hi = max(v for v in (lo_br[1], hi_br[1]) if v is not None)
    support_freqs = f_valid[(f_valid >= support_lo) & (f_valid <= support_hi)]
    gaps_support = np.diff(np.log2(support_freqs)) if support_freqs.size >= 2 else np.array([])
    max_gap = float(gaps_support.max()) if gaps_support.size else None
    band_f = f_all[valid_in_band]
    gaps_band = np.diff(np.log2(band_f)) if band_f.size >= 2 else np.array([])
    in_band_gap = float(gaps_band.max()) if gaps_band.size else None
    if n_valid < MIN_IN_BAND_SAMPLES:
        reasons.append("fewer_than_3_finite_in_band_samples")
    if not lo_ok:
        reasons.append("endpoint_lo_unsupported_or_gap_too_large")
    if not hi_ok:
        reasons.append("endpoint_hi_unsupported_or_gap_too_large")
    if max_gap is not None and max_gap > max_log_gap_oct + 1e-12:
        reasons.append("max_log_gap_exceeds_0.25_octave")
    if n_nonfinite > 0:
        reasons.append("nonfinite_in_band_samples_excluded")
    complete = not reasons

    f = f_all[valid_in_band]
    r = re_all[valid_in_band]
    x = im_all[valid_in_band]
    min_r = float(r.min())
    mean_r = _log_trapezoid(f, r, np.arange(r.size))
    mean_x2 = _log_trapezoid(f, x * x, np.arange(x.size))
    rms_abs_x = math.sqrt(max(0.0, mean_x2)) if mean_x2 is not None else None
    deficit = {}
    for thr in RESEARCH_THRESHOLDS:
        d = np.clip(float(thr) - r, 0.0, None)
        deficit[f"{thr:g}"] = {
            "min_deficit": float(max(0.0, float(thr) - min_r)),
            "log_mean_deficit": _log_trapezoid(f, d, np.arange(d.size)),
            "fraction_below": float(np.mean(r < float(thr))),
            "n_below": int(np.count_nonzero(r < float(thr))),
            "exploratory_only": True}
    onset = {}
    for thr in RESEARCH_THRESHOLDS:
        mask = finite_mask & (re_all >= float(thr))
        # mask must be evaluated on the full stored grid and constrained to the requested band
        band_idx = (f_all >= lo_req) & (f_all <= hi_req)
        if not band_idx.any():
            onset[f"{thr:g}"] = {"status": "missing"}
            continue
        sub_f = f_all[band_idx]
        sub_mask = mask[band_idx]
        if sub_f.size < 2:
            onset[f"{thr:g}"] = {"status": "missing"}
            continue
        try:
            res = sustained_onset_bounded(sub_f, sub_mask, float(sub_f[-1]),
                                          float(min_dwell_octaves), float(max_log_gap_oct))
            onset[f"{thr:g}"] = res.to_dict()
        except Exception as exc:  # noqa: BLE001
            onset[f"{thr:g}"] = {"status": "missing", "detail": f"{type(exc).__name__}: {exc}"}
    z_valid = np.asarray(z_all, dtype=complex)[valid_in_band]
    try:
        # loading.plane_wave_mismatch returns |Gamma|; the requested proxy is |Gamma|^2.
        gamma = plane_wave_mismatch(z_valid)
        gamma2 = np.asarray(gamma, dtype=float) ** 2
        proxy_rms = (math.sqrt(float(np.mean(gamma2 ** 2)))
                     if gamma2.size else None)
        proxy_max = float(np.max(gamma2)) if gamma2.size else None
    except Exception:  # noqa: BLE001
        proxy_rms = None
        proxy_max = None
    payload = {
        "freqs_hz": [float(v) for v in f],
        "r": [float(v) for v in r],
        "x": [float(v) for v in x],
    }
    checksum = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    return LoadingLabel(
        status=STATUS_OK, reason="ok", band_name=band,
        band_requested_hz=(lo_req, hi_req),
        band_effective_hz=(float(f[0]), float(f[-1])),
        complete=bool(complete), completeness_reasons=tuple(reasons),
        n_stored_frequencies=int(f_all.size), n_in_band=n_in,
        n_finite_in_band=n_valid, n_nonfinite_in_band=n_nonfinite,
        n_outside_band=int(f_all.size - n_in),
        sampled_frequencies_hz=tuple(float(v) for v in f),
        bracket_lo_hz=None if lo_br == (None, None) else lo_br,
        bracket_hi_hz=None if hi_br == (None, None) else hi_br,
        endpoint_supported_lo=bool(lo_ok), endpoint_supported_hi=bool(hi_ok),
        max_log_gap_oct=max_gap, in_band_max_log_gap_oct=in_band_gap,
        min_r=min_r, log_weighted_mean_r=mean_r, rms_abs_x=rms_abs_x,
        max_abs_x=float(np.max(np.abs(x))), x_min=float(x.min()), x_max=float(x.max()),
        negative_r_count=int(np.count_nonzero(r < 0.0)),
        negative_r_flag=bool(np.any(r < 0.0)),
        deficit=deficit, sustained_onset=onset,
        plane_wave_proxy_rms=proxy_rms, plane_wave_proxy_max=proxy_max,
        raw_freqs_hz=tuple(float(v) for v in f), raw_r=tuple(float(v) for v in r),
        raw_x=tuple(float(v) for v in x), raw_checksum=checksum,
        source_identity=ident, frequency_axis=axis_info)


def loading_label_from_response(resp, *, band: str = BAND_LF,
                                source_identity: Mapping | None = None,
                                min_dwell_octaves: float = 0.0,
                                max_log_gap_oct: float = MAX_LOG_GAP_OCT,
                                physical_frequency_factor: float | None = None) -> LoadingLabel:
    """Read ``freqs_hz``/``z_throat`` from a stored ``Response`` (or mapping)."""
    ident = dict(source_identity or {})
    meta = getattr(resp, "meta", None) if not isinstance(resp, Mapping) else resp.get("meta")
    if isinstance(meta, dict):
        for key in ("physical_id", "solve_id", "mesh_hash", "design_hash"):
            if key in meta and key not in ident:
                ident[key] = meta[key]
    if isinstance(resp, Mapping):
        freqs = resp.get("freqs_hz")
        z = resp.get("z_throat")
    else:
        freqs = getattr(resp, "freqs_hz", None)
        z = getattr(resp, "z_throat", None)
    if z is None:
        return LoadingLabel(status=STATUS_REFUSED, reason=REASON_NO_SAMPLES,
                            detail="response has no z_throat",
                            band_name=band,
                            band_requested_hz=BANDS.get(band), source_identity=ident)
    return loading_label_from_arrays(freqs, z, band=band, source_identity=ident,
                                     min_dwell_octaves=min_dwell_octaves,
                                     max_log_gap_oct=max_log_gap_oct,
                                     physical_frequency_factor=physical_frequency_factor)


# ------------------------------------------------------------------ constraint + fractions


def resistance_g(min_r: float, floor: float) -> float:
    """``g = floor - min(R)``; BoTorch constraint convention: ``g <= 0`` is feasible."""
    return float(floor) - float(min_r)


def resistance_feasible(min_r: float, floor: float) -> bool:
    return resistance_g(min_r, floor) <= 0.0


class ResistanceConstraint:
    """BoTorch-style feasibility callable: negative ``g`` means feasible (tested sign)."""

    def __init__(self, floor: float):
        if not math.isfinite(float(floor)):
            raise ValueError("floor must be finite")
        self.floor = float(floor)
        self.exploratory_only = True

    def __call__(self, min_r_samples):
        import torch
        if not isinstance(min_r_samples, torch.Tensor):
            min_r_samples = torch.as_tensor(min_r_samples, dtype=torch.float64)
        return self.floor - min_r_samples

    def to_dict(self) -> dict:
        return {"floor": self.floor, "formula": "g = floor - min(R)",
                "feasible_when": "g <= 0 (negative is feasible)",
                "exploratory_only": True}


def feasible_set_summary(min_r_values, floor: float) -> dict:
    """Report feasibility count; a starved set is reported, the floor is never weakened."""
    arr = np.asarray(min_r_values, dtype=float)
    finite = np.isfinite(arr)
    g = float(floor) - arr[finite]
    feasible = g <= 0.0
    return {
        "floor": float(floor), "n": int(arr.size), "n_finite": int(finite.sum()),
        "n_feasible": int(feasible.sum()),
        "feasible_rate": (float(feasible.mean()) if finite.any() else None),
        "starved": bool(finite.any() and not feasible.any()),
        "message": ("no eligible feasible set at this exploratory floor" if finite.any()
                    and not feasible.any() else "ok"),
        "floor_weakened": False, "exploratory_only": True}


def loading_score_fractions(terms: Mapping, *, objective: float | None = None,
                            load_weight: float = 1.0) -> dict:
    """Report load contribution fractions in each separate scoring system (never compared).

    v11 acoustic contribution = ``load_weight * terms["load"]``; fractions are against
    ``terms["J_acoustic"]`` and ``objective`` (J_total).  The Home fitness fraction is
    ``(fit_load / 3) / fit_raw`` and is reported separately.  A zero/negative denominator
    yields ``None`` (no percentage is invented).
    """
    out: dict = {"exploratory_only": True,
                 "note": "fractions are separate per scoring system and are not comparable "
                         "across v11 J and Home F"}
    load_raw = _finite(terms.get("load"))
    if load_raw is not None:
        contrib = float(load_weight) * load_raw
        j_ac = _finite(terms.get("J_acoustic"))
        j_total = _finite(objective) if objective is not None else _finite(terms.get("total"))
        out["v11"] = {
            "load_contribution_w_times_term": contrib,
            "J_acoustic": j_ac, "J_total": j_total,
            "fraction_of_J_acoustic": (contrib / j_ac if j_ac is not None and j_ac > 0 else None),
            "fraction_of_Jtotal": (contrib / j_total if j_total is not None and j_total > 0
                                   else None),
        }
    fit_load = _finite(terms.get("fit_load"))
    fit_raw = _finite(terms.get("fit_raw"))
    if fit_load is not None and fit_raw is not None:
        contrib_f = float(fit_load) / 3.0
        out["home_fitness"] = {
            "load_contribution": contrib_f, "fit_raw": fit_raw,
            "fraction_of_raw_F": (contrib_f / fit_raw if fit_raw > 0 else None),
            "fitness_id": terms.get("fitness_id"),
        }
    return out


__all__ = [
    "SCHEMA", "STATUS_OK", "STATUS_REFUSED", "BAND_LF", "BAND_HOME", "BANDS",
    "RESEARCH_THRESHOLDS", "MIN_IN_BAND_SAMPLES", "MAX_LOG_GAP_OCT", "LABEL_REFERENCE",
    "PROXY_ASSUMPTIONS", "LoadingLabel", "loading_label_from_arrays",
    "loading_label_from_response", "resistance_g", "resistance_feasible",
    "ResistanceConstraint", "feasible_set_summary", "loading_score_fractions",
]
