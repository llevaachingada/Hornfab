"""CPU-only installed-field DSP replay for the HornFab GUI (handoff §5, slice B).

Free of GUI and worker concerns: prepare a verified stored case once, then evaluate editable
DSP points against its retained complex fields.  No solver, mesher or job is ever touched here.

Conventions (verified against the four reference cases and all seven ``settings.json`` anchors):

* Stored producer fields are ``exp(-iwt)`` (``solve/phasor.py``); bush filters in
  ``system/dsp.py`` are ``exp(+jwt)``.  The complete horn and woofer pressures are conjugated
  **once at prepare time**; nothing is conjugated after filtering (a complex PEQ ratio would
  otherwise flip the delay sign silently).
* The GUI point names a *physical* channel: ``delay_channel`` + positive ``delay_ms``.
  ``DspPoint.relative_delay_ms`` delays the **horn**, so a woofer delay maps to
  ``relative_delay_ms = -delay_ms`` and a horn delay to ``+delay_ms``.  Internally the signed
  form is woofer-positive; tolerance perturbations cross zero by switching channel, never by
  clamping.  The historical stored ``alignment_study`` delay is *not* applied on top.
* Level policy is ``relative_at_nearest_xo_sample`` (the ``speaker_score._level_at_fc`` rule):
  each branch is scaled so its on-axis magnitude at the native sample nearest ``xo_hz`` is unity
  before the horn trim.  That is a research normalisation, not a calibrated SPL.
* ``_prepare_case`` is deliberately not used: it requires the standalone HF response.  Installed
  replay needs only the installed field (``_load_case`` + ``_validate_installed``).
* A support-gate verdict of ``NOT_APPLICABLE`` (e.g. ripple > 3 dB) makes the vertical drop
  *unavailable*, never zero and never a pass.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from . import alignment_study as al
from . import contracts
from . import dsp
from . import speaker_score as ss

__all__ = [
    "LIMIT_RIPPLE_DB", "LIMIT_SEATED_LOSS_DB", "LIMIT_VERTICAL_DROP_DB", "REPLAY_ID",
    "ReplayPoint", "ReplayRefusal", "align_phase_point", "dsp_ranges", "evaluate_point",
    "fit_search", "point_digest", "point_from_dict", "point_to_dict", "prepare_case",
    "validate_point",
]

REPLAY_ID = "installed_replay_v1"
LIMIT_SEATED_LOSS_DB = 3.0
LIMIT_ON_AXIS_RIPPLE_DB = 3.0
LIMIT_VERTICAL_DROP_DB = 6.0
_TOL_DELAY_MS = (-0.05, -0.025, 0.0, 0.025, 0.05)
_TOL_GAIN_DB = (-0.5, -0.25, 0.0, 0.25, 0.5)
_NORMALIZATION = "relative_at_nearest_xo_sample"


class ReplayRefusal(ValueError):
    """Typed replay refusal: stable code, operator sentence, one remedy."""

    def __init__(self, code: str, message: str, remedy: str = "") -> None:
        super().__init__(message)
        self.code = str(code)
        self.message = str(message)
        self.remedy = str(remedy)

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "remedy": self.remedy}


@dataclass(frozen=True)
class ReplayPoint:
    """GUI-visible DSP point.  Delay is a positive magnitude on a named physical channel."""

    xo_hz: float
    slope: str
    delay_channel: str            # "woofer" | "horn"
    delay_ms: float               # >= 0
    horn_gain_db: float
    woofer_polarity: float        # +1 | -1
    woofer_peq: tuple[tuple[float, float, float], ...] = ()
    normalization: str = _NORMALIZATION

    @property
    def signed_woofer_delay_ms(self) -> float:
        """Woofer-positive signed delay: +delay on the woofer, -delay on the horn."""
        return float(self.delay_ms) if self.delay_channel == "woofer" else -float(self.delay_ms)


def dsp_ranges() -> dict:
    """Explicit GUI research ranges (frozen ``contracts`` defaults are not edited or reused)."""
    return {
        "xo_hz": [700.0, 1300.0],
        "slopes": ["LR2", "LR4", "LR8"],
        "horn_gain_db": [-12.0, 6.0],
        "delay_ms": [0.0, 1.5],
        "delay_channels": ["woofer", "horn"],
        "woofer_polarity": [1, -1],
        "recommended_polarity": {k: float(v) for k, v in ss.WOOFER_POLARITY.items()},
        "peq": {"max_bands": 2, "max_boost_db": 6.0, "gain_db": "cuts unlimited, boost <= max"},
        "normalization": [_NORMALIZATION],
        "tolerance": {"delay_offsets_ms": list(_TOL_DELAY_MS), "gain_offsets_db": list(_TOL_GAIN_DB)},
        "limits_db": {"seated_loss": LIMIT_SEATED_LOSS_DB, "on_axis_ripple": LIMIT_ON_AXIS_RIPPLE_DB,
                      "vertical_drop": LIMIT_VERTICAL_DROP_DB},
        "fit_xo_candidates_hz": [850.0, 875.0, 900.0, 1000.0],
    }


def default_point() -> dict:
    return point_to_dict(ReplayPoint(xo_hz=900.0, slope="LR8", delay_channel="woofer",
                                     delay_ms=0.0, horn_gain_db=0.0,
                                     woofer_polarity=float(ss.WOOFER_POLARITY["LR8"])))


def _finite_number(value, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ReplayRefusal("REFUSED_RANGE", f"{name} must be a number, got {value!r}",
                            "enter a finite number") from None
    if not math.isfinite(number):
        raise ReplayRefusal("REFUSED_RANGE", f"{name} must be finite", "enter a finite number")
    return number


def point_from_dict(raw) -> ReplayPoint:
    if not isinstance(raw, dict):
        raise ReplayRefusal("REFUSED_RANGE", "point must be an object",
                            "send the DSP point fields from the workspace controls")
    point = ReplayPoint(
        xo_hz=_finite_number(raw.get("xo_hz", 900.0), "xo_hz"),
        slope=str(raw.get("slope") or "LR8"),
        delay_channel=str(raw.get("delay_channel") or "woofer"),
        delay_ms=_finite_number(raw.get("delay_ms", 0.0), "delay_ms"),
        horn_gain_db=_finite_number(raw.get("horn_gain_db", 0.0), "horn_gain_db"),
        woofer_polarity=_finite_number(raw.get("woofer_polarity", 1.0), "woofer_polarity"),
        woofer_peq=tuple(
            (float(b[0]), float(b[1]), float(b[2]))
            for b in (raw.get("woofer_peq") or [])
            if isinstance(b, (list, tuple)) and len(b) == 3) if isinstance(raw.get("woofer_peq"), list) else (),
        normalization=str(raw.get("normalization") or _NORMALIZATION),
    )
    return validate_point(point)


def validate_point(point: ReplayPoint) -> ReplayPoint:
    """Finite/range validation with explicit refusals — no silent clipping, no reset."""
    ranges = dsp_ranges()
    if point.slope not in ranges["slopes"]:
        raise ReplayRefusal("REFUSED_RANGE", f"slope {point.slope!r} is not supported",
                            f"choose one of {ranges['slopes']}")
    if point.delay_channel not in ranges["delay_channels"]:
        raise ReplayRefusal("REFUSED_RANGE", f"delay_channel {point.delay_channel!r} is not supported",
                            "choose 'woofer' or 'horn'")
    lo, hi = ranges["xo_hz"]
    if not (lo <= point.xo_hz <= hi):
        raise ReplayRefusal("REFUSED_RANGE", f"crossover {point.xo_hz:g} Hz outside [{lo:g}, {hi:g}]",
                            "pick a crossover inside the supported range")
    lo, hi = ranges["horn_gain_db"]
    if not (lo <= point.horn_gain_db <= hi):
        raise ReplayRefusal("REFUSED_RANGE", f"horn gain {point.horn_gain_db:g} dB outside [{lo:g}, {hi:g}]",
                            "keep the horn trim inside the supported range")
    lo, hi = ranges["delay_ms"]
    if not (lo <= point.delay_ms <= hi):
        raise ReplayRefusal("REFUSED_RANGE", f"delay {point.delay_ms:g} ms outside [{lo:g}, {hi:g}]",
                            "keep the delay magnitude inside the supported range (sign lives in the channel)")
    if point.woofer_polarity not in (1.0, -1.0):
        raise ReplayRefusal("REFUSED_RANGE", "woofer_polarity must be +1 or -1",
                            "use the Polarity control (+1 / −1)")
    if point.normalization != _NORMALIZATION:
        raise ReplayRefusal("REFUSED_RANGE", f"normalization {point.normalization!r} is not supported",
                            f"the replay policies here are {[_NORMALIZATION]}")
    if len(point.woofer_peq) > ranges["peq"]["max_bands"]:
        raise ReplayRefusal("REFUSED_RANGE", f"{len(point.woofer_peq)} PEQ bands exceed the supported maximum",
                            "keep at most two woofer PEQ bands")
    for fc, gain, q in point.woofer_peq:
        if not (math.isfinite(fc) and fc > 0 and math.isfinite(q) and q > 0 and math.isfinite(gain)):
            raise ReplayRefusal("REFUSED_RANGE", "PEQ rows need finite fc > 0, gain and Q > 0",
                                "fix the PEQ row values")
        if gain > ranges["peq"]["max_boost_db"]:
            raise ReplayRefusal("REFUSED_RANGE", f"PEQ boost {gain:g} dB exceeds +{ranges['peq']['max_boost_db']:g} dB",
                                "reduce the PEQ boost (cuts are unlimited)")
    return point


def point_to_dict(point: ReplayPoint) -> dict:
    return {
        "xo_hz": float(point.xo_hz), "slope": point.slope,
        "delay_channel": point.delay_channel, "delay_ms": float(point.delay_ms),
        "horn_gain_db": float(point.horn_gain_db),
        "woofer_polarity": int(point.woofer_polarity),
        "woofer_peq": [[float(fc), float(g), float(q)] for fc, g, q in point.woofer_peq],
        "normalization": point.normalization,
        "signed_woofer_delay_ms": point.signed_woofer_delay_ms,
        "recommended_polarity": float(ss.WOOFER_POLARITY[point.slope]),
        "polarity_override": float(point.woofer_polarity) != float(ss.WOOFER_POLARITY[point.slope]),
    }


def point_digest(point: ReplayPoint) -> str:
    body = {k: v for k, v in point_to_dict(point).items()
            if k not in ("recommended_polarity", "polarity_override", "signed_woofer_delay_ms")}
    # Canonical zero: a zero physical delay has no channel.
    if body["delay_ms"] == 0.0:
        body["delay_channel"] = "woofer"
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _dsp_point(point: ReplayPoint) -> contracts.DspPoint:
    return contracts.DspPoint(
        crossover_type=point.slope, xo_hz=float(point.xo_hz),
        gain_db_woofer=0.0, gain_db_horn=float(point.horn_gain_db),
        relative_delay_ms=-point.signed_woofer_delay_ms,   # horn delay = -woofer-positive
        polarity_woofer=float(point.woofer_polarity),
        peq_bands_woofer=tuple(point.woofer_peq),
    )


# --------------------------------------------------------------------------- prepare once


_PREPARED: dict[tuple[str, str], dict] = {}


def prepare_case(case_dir: Path) -> dict:
    """Load + validate + conjugate once.  Cached by (physical identity, fields hash)."""
    case_dir = Path(case_dir)
    case, data, _ = ss._load_case(case_dir)
    key = (str(case.get("physical_identity") or ""), str(case.get("fields_sha256") or ""))
    cached = _PREPARED.get(key)
    if cached is not None and cached["case_dir"] == case_dir.resolve():
        return cached
    inst = ss._validate_installed(data, case)
    freqs = np.asarray(inst["freqs"], dtype=float)
    angles = np.asarray(inst["angles"], dtype=float)
    on_col = int(np.asarray(inst["obs"].horizontal)[int(inst["i0"])])
    vert_cols_full = np.asarray(inst["obs"].vertical)
    vert_mask = np.abs(angles) <= 20.0 + 1e-9
    ctx = {
        "case_dir": case_dir.resolve(), "case": case, "inst": inst,
        "freqs": freqs, "angles": angles, "on_col": on_col,
        "H0": np.conj(np.asarray(inst["p_horn"], dtype=np.complex128)),
        "W0": np.conj(np.asarray(inst["p_woofer"], dtype=np.complex128)),
        "vert_angles": angles[vert_mask],
        "vert_cols": [int(vert_cols_full[j]) for j in np.nonzero(vert_mask)[0]],
        "key": key,
    }
    if len(_PREPARED) >= 4:
        _PREPARED.pop(next(iter(_PREPARED)))
    _PREPARED[key] = ctx
    return ctx


def _branches(ctx: dict, point: ReplayPoint):
    f = ctx["freqs"]
    lh, sample_hz = ss._level_at_fc(ctx["H0"], f, point.xo_hz, ctx["on_col"])
    lw, _ = ss._level_at_fc(ctx["W0"], f, point.xo_hz, ctx["on_col"])
    bank = dsp.filter_bank(_dsp_point(point), f)
    h = ctx["H0"] * lh * bank["horn"][:, None]
    w = ctx["W0"] * lw * bank["woofer"][:, None]
    return h, w, h + w, sample_hz


def _metrics(ctx: dict, point: ReplayPoint, h, w, total):
    actx = {"inst": ctx["inst"], "case": ctx["case"]}
    fc = float(point.xo_hz)
    loss = -float(al._zone_floor(actx, h, w, fc)["seated"])
    ripple = float(al.on_axis_ripple_db(actx, total, fc))
    gate = al.sys18_with_gate(actx, total, fc, 20.0)
    raw = gate["raw"]
    verdict_obj = gate.get("verdict")
    verdict = str(verdict_obj.get("verdict")) if isinstance(verdict_obj, dict) else str(verdict_obj)
    # Vertical drop (the anchor/margin definition): on-axis band mean minus the off-axis band
    # minimum inside ±20°, fc·2^±0.5 — the same band the SYS-18 detector uses, without its
    # smoothing.  The detector's own smoothed reading is carried beside it as
    # ``detector_raw_drop_db``; the support gate qualifies either reading separately.  A gate
    # verdict of NOT_APPLICABLE never becomes 0 dB and never a pass.
    f = ctx["freqs"]
    band = (f >= fc * 2.0 ** -0.5) & (f <= fc * 2.0 ** 0.5)
    drop = None
    drop_reason = None
    if np.any(band) and ctx["vert_cols"]:
        db = 20.0 * np.log10(np.maximum(np.abs(total), 1e-30))
        drop = float(db[np.ix_(band, [ctx["on_col"]])].mean()
                     - db[np.ix_(band, ctx["vert_cols"])].min())
    else:
        drop_reason = "no native samples in the crossover band for the vertical drop"
    return {
        "seated_loss_db": loss, "ripple_db": ripple, "vertical_drop_db": drop,
        "detector_raw_drop_db": float(raw["worst_drop_db"]) if raw.get("worst_drop_db") is not None else None,
        "drop_unavailable_reason": drop_reason,
        "drop_qualified": verdict == "PASS" and drop is not None,
        "gate_verdict": verdict, "gate_support": _jsonable(gate.get("support")),
        "raw_status": raw.get("status"), "worst_direction": raw.get("worst_direction"),
    }


def _nominal_margin(metrics: dict) -> float | None:
    heads = [LIMIT_SEATED_LOSS_DB - metrics["seated_loss_db"],
             LIMIT_ON_AXIS_RIPPLE_DB - metrics["ripple_db"]]
    if metrics["vertical_drop_db"] is not None:
        heads.append(LIMIT_VERTICAL_DROP_DB - metrics["vertical_drop_db"])
    return min(heads) if heads else None


def _perturb(point: ReplayPoint, delay_offset_ms: float, gain_offset_db: float) -> ReplayPoint:
    signed = point.signed_woofer_delay_ms + delay_offset_ms
    return replace(point,
                   delay_channel="woofer" if signed >= 0 else "horn",
                   delay_ms=abs(signed),
                   horn_gain_db=float(point.horn_gain_db) + gain_offset_db)


def _envelope(ctx: dict, point: ReplayPoint, total):
    """Reference-image envelope: lowest in-band level per signed angle, own on-axis mean removed."""
    f = ctx["freqs"]
    fc = float(point.xo_hz)
    band = (f >= fc * 2.0 ** -0.5) & (f <= fc * 2.0 ** 0.5)
    if not np.any(band):
        return None, band
    db = 20.0 * np.log10(np.maximum(np.abs(total), 1e-30))
    means = db[band][:, ctx["on_col"]].mean()
    cols = [ctx["on_col"]] + ctx["vert_cols"]
    env = db[np.ix_(band, cols)].min(axis=0) - means
    return env, band


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (np.floating, float)):
        out = float(value)
        return out if math.isfinite(out) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    return value


def evaluate_point(ctx: dict, point: ReplayPoint, *, detail: str = "preview") -> dict:
    """Evaluate one point.  ``detail='preview'`` (nominal series) or ``'check'`` (+ 25 corners)."""
    if detail not in ("preview", "check"):
        raise ReplayRefusal("REFUSED_RANGE", f"detail {detail!r} is not supported",
                            "use detail=preview or detail=check")
    validate_point(point)
    f = ctx["freqs"]
    h, w, total, sample_hz = _branches(ctx, point, )
    nominal = _metrics(ctx, point, h, w, total)
    result: dict = {
        "point": point_to_dict(point), "point_digest": point_digest(point),
        "policy_id": REPLAY_ID, "normalization_sample_hz": sample_hz,
        "metrics": _metric_records(nominal),
        "nominal_margin_db": _nominal_margin(nominal),
        "gate": {"verdict": nominal["gate_verdict"], "support": nominal["gate_support"],
                 "raw_status": nominal["raw_status"]},
        "warnings": [],
    }
    if point_to_dict(point)["polarity_override"]:
        result["warnings"].append(
            "woofer polarity differs from the recommended setting for this slope (explicit override)")
    if detail == "preview":
        result["series"] = _series(ctx, point, h, w, total)
        result["tolerance"] = {"status": "not_evaluated",
                               "note": "run Check tolerances for the 25-point result"}
        nom_env, _ = _envelope(ctx, point, total)
        if nom_env is not None:
            result["vertical"] = {
                "angles_deg": [0.0] + [float(a) for a in ctx["vert_angles"]],
                "nominal_envelope_db": [round(float(v), 4) for v in nom_env],
                "worst_envelope_db": None,
                "limit_db": -LIMIT_VERTICAL_DROP_DB,
                "unit": "dB relative to own on-axis band mean (lower envelope)",
            }
        return result
    # Full 25-point check: signed delay perturbations switch channel across zero.
    worst = {"seated_loss_db": -math.inf, "ripple_db": -math.inf, "vertical_drop_db": -math.inf}
    drop_seen = False
    drop_missing = 0
    worst_witness = None
    envelopes = []
    for d_off in _TOL_DELAY_MS:
        for g_off in _TOL_GAIN_DB:
            corner = _perturb(point, d_off, g_off)
            try:
                validate_point(corner)
            except ReplayRefusal:
                result["warnings"].append(
                    f"tolerance corner (delay {d_off:+g} ms, gain {g_off:+g} dB) is out of range and was not clamped")
                continue
            ch, cw, ct, _ = _branches(ctx, corner)
            m = _metrics(ctx, corner, ch, cw, ct)
            for key in ("seated_loss_db", "ripple_db"):
                if m[key] > worst[key]:
                    worst[key] = m[key]
            if m["vertical_drop_db"] is None or not m["drop_qualified"]:
                drop_missing += 1
            if m["vertical_drop_db"] is not None:
                drop_seen = True
                if m["vertical_drop_db"] > worst["vertical_drop_db"]:
                    worst["vertical_drop_db"] = m["vertical_drop_db"]
                    worst_witness = {"delay_offset_ms": d_off, "gain_offset_db": g_off,
                                     "worst_direction": m["worst_direction"]}
            env, _ = _envelope(ctx, corner, ct)
            envelopes.append(env)
    robust: dict = {}
    for key, limit in (("seated_loss_db", LIMIT_SEATED_LOSS_DB), ("ripple_db", LIMIT_ON_AXIS_RIPPLE_DB)):
        robust[key] = {"value_db": float(worst[key]) if math.isfinite(worst[key]) else None,
                       "unit": "dB", "limit_db": limit,
                       "margin_db": (limit - float(worst[key])) if math.isfinite(worst[key]) else None}
    if drop_seen:
        margin = LIMIT_VERTICAL_DROP_DB - float(worst["vertical_drop_db"])
        robust["vertical_drop_db"] = {"value_db": float(worst["vertical_drop_db"]), "unit": "dB",
                                      "limit_db": LIMIT_VERTICAL_DROP_DB, "margin_db": margin,
                                      "worst_direction": worst_witness["worst_direction"] if worst_witness else None,
                                      "perturbation": {k: worst_witness[k] for k in ("delay_offset_ms", "gain_offset_db")} if worst_witness else None,
                                      "incomplete_corners": drop_missing}
    else:
        robust["vertical_drop_db"] = {"value_db": None, "unit": "dB", "limit_db": LIMIT_VERTICAL_DROP_DB,
                                      "margin_db": None, "unavailable_reason":
                                      "vertical drop unavailable at every tolerance corner (support gate)"}
    margins = [r["margin_db"] for r in robust.values() if r["margin_db"] is not None]
    overall_margin = min(margins) if margins else None
    if overall_margin is not None and overall_margin < 0:
        status = "known_failed"
    elif (overall_margin is not None and overall_margin >= 0 and drop_seen and drop_missing == 0
          and nominal["gate_verdict"] == "PASS"):
        status = "pass"
    else:
        status = "undetermined"
    result["tolerance"] = {
        "status": status, "overall_margin_db": overall_margin,
        "points_evaluated": int(sum(1 for _ in envelopes)),
        "nominal": _metric_records(nominal), "robust_worst": robust,
        "limits_db": {"seated_loss": LIMIT_SEATED_LOSS_DB, "ripple": LIMIT_ON_AXIS_RIPPLE_DB,
                      "vertical_drop": LIMIT_VERTICAL_DROP_DB},
        "note": "worst per metric across the 25 gain/delay perturbations; display rounding never changes a verdict",
    }
    result["series"] = _series(ctx, point, h, w, total)
    nom_env, _ = _envelope(ctx, point, total)
    if nom_env is not None and envelopes:
        finite = [e for e in envelopes if e is not None]
        worst_env = np.min(np.vstack(finite), axis=0) if finite else None
        angles_env = [0.0] + [float(a) for a in ctx["vert_angles"]]
        result["vertical"] = {
            "angles_deg": angles_env,
            "nominal_envelope_db": [round(float(v), 4) for v in nom_env],
            "worst_envelope_db": [round(float(v), 4) for v in worst_env] if worst_env is not None else None,
            "limit_db": -LIMIT_VERTICAL_DROP_DB,
            "unit": "dB relative to each setting's own on-axis band mean (lower envelope)",
        }
    return result


def _metric_records(m: dict) -> dict:
    def rec(value, limit, unavailable=None):
        return {"value_db": value, "unit": "dB", "limit_db": limit,
                "margin_db": (limit - value) if value is not None else None,
                "unavailable_reason": unavailable}
    drop = rec(m["vertical_drop_db"], LIMIT_VERTICAL_DROP_DB, m["drop_unavailable_reason"])
    drop["qualified"] = bool(m.get("drop_qualified"))
    drop["gate_verdict"] = m.get("gate_verdict")
    drop["worst_direction"] = m.get("worst_direction")
    return {
        "seated_loss": rec(m["seated_loss_db"], LIMIT_SEATED_LOSS_DB),
        "on_axis_ripple": rec(m["ripple_db"], LIMIT_ON_AXIS_RIPPLE_DB),
        "vertical_drop": drop,
    }


def _series(ctx: dict, point: ReplayPoint, h, w, total) -> dict:
    f = ctx["freqs"]
    on = ctx["on_col"]
    ref_idx = int(np.argmin(np.abs(f - point.xo_hz)))
    ref_mag = float(np.abs(total[ref_idx, on])) or 1.0

    def rel(values):
        return [round(float(20.0 * math.log10(max(abs(v), 1e-30) / ref_mag)), 4) for v in values]

    canc = al.cancellation_db(h[:, on], w[:, on])
    phase = []
    for i in range(len(f)):
        if canc[i] < -25.0:
            phase.append(None)    # phase at a null is not evidence
        else:
            phase.append(round(float(np.degrees(np.angle(w[i, on] * np.conj(h[i, on])))), 3))
    crossing = _branch_crossing(ctx, h, w, point)
    cuts = {}
    for angle, col in zip(ctx["vert_angles"], ctx["vert_cols"]):
        if abs(angle) in (10.0, 20.0):
            cuts[f"v{angle:+g}"] = rel(total[:, col])
    return {
        "freqs_hz": [float(v) for v in f],
        "level_reference": {"description": "on-axis total magnitude at the native sample nearest xo_hz",
                            "sample_hz": float(f[ref_idx])},
        "on_axis": {"total_db": rel(total[:, on]), "horn_db": rel(h[:, on]), "woofer_db": rel(w[:, on]),
                    "relative_phase_deg": phase, "cancellation_db": [round(float(v), 4) for v in canc]},
        "vertical_cuts_db": cuts,
        "acoustic_crossing_hz": crossing,
        "angles_deg": [float(a) for a in ctx["vert_angles"]],
    }


def _branch_crossing(ctx: dict, h, w, point: ReplayPoint):
    f = ctx["freqs"]
    on = ctx["on_col"]
    ratio = np.abs(h[:, on]) - np.abs(w[:, on])
    crossings = []
    for i in range(len(f) - 1):
        if ratio[i] == 0.0 or ratio[i] * ratio[i + 1] < 0:
            t = abs(ratio[i]) / (abs(ratio[i]) + abs(ratio[i + 1])) if (abs(ratio[i]) + abs(ratio[i + 1])) else 0.0
            crossings.append(float(f[i] + t * (f[i + 1] - f[i])))
    if not crossings:
        return {"hz": None, "note": "no crossing in supported band"}
    nearest = min(crossings, key=lambda c: abs(c - point.xo_hz))
    return {"hz": nearest, "all_hz": crossings, "requested_xo_hz": float(point.xo_hz),
            "nearest_sample_hz": float(f[int(np.argmin(np.abs(f - point.xo_hz)))])}


# --------------------------------------------------------------------------- fit


def align_phase_point(ctx: dict, point: ReplayPoint) -> ReplayPoint:
    """Nearest on-axis phase-aligned delay for this slope/fc (physical channel form)."""
    f = ctx["freqs"]
    on = ctx["on_col"]
    tau = ss.phase_delay_tau(f, ctx["H0"][:, on], ctx["W0"][:, on], float(point.xo_hz))
    signed_woofer = -float(tau["tau_ms"])     # tau_ms = horn delay that aligns; woofer-positive is its negative
    return replace(point,
                   delay_channel="woofer" if signed_woofer >= 0 else "horn",
                   delay_ms=abs(signed_woofer))


def fit_search(ctx: dict, incumbent: ReplayPoint, *, budget: int = 240,
               slopes=("LR2", "LR4", "LR8"), xo_candidates=None) -> dict:
    """Bounded CPU refinement.  Searches nominal margin, verifies the winner on all 25 corners.

    Returns the best *verified* point seen plus the incumbent's verified result side by side.
    Never applies anything; the caller decides.
    """
    budget = max(10, min(int(budget), 2000))
    evaluated = 0
    best_point: ReplayPoint | None = None
    best_margin = -math.inf

    def nominal_margin(candidate: ReplayPoint) -> float:
        nonlocal evaluated, best_point, best_margin
        validate_point(candidate)
        evaluated += 1
        h, w, total, _ = _branches(ctx, candidate)
        margin = _nominal_margin(_metrics(ctx, candidate, h, w, total))
        if margin is not None and margin > best_margin:
            best_margin, best_point = margin, candidate
        return margin if margin is not None else -math.inf

    # Incumbent first, then phase-aligned seeds per slope/fc, then local coordinate refinement.
    nominal_margin(incumbent)
    xo_options = list(xo_candidates or dsp_ranges()["fit_xo_candidates_hz"])
    if incumbent.xo_hz not in xo_options:
        xo_options.append(float(incumbent.xo_hz))
    seeds: list[ReplayPoint] = []
    for slope in slopes:
        if evaluated > budget:
            break
        for xo in xo_options:
            if evaluated > budget:
                break
            seed = replace(incumbent, slope=slope, xo_hz=float(xo),
                           woofer_polarity=float(ss.WOOFER_POLARITY[slope]),
                           woofer_peq=incumbent.woofer_peq)
            try:
                seed = align_phase_point(ctx, seed)
                validate_point(seed)
            except ReplayRefusal:
                continue
            seeds.append(seed)
            nominal_margin(seed)
    if best_point is not None:
        # Coordinate refinement at fine steps (delay 0.00125 ms, gain 0.025 dB) around the winner.
        current = best_point
        improved = True
        while improved and evaluated <= budget:
            improved = False
            for d_off in (-0.025, -0.0125, -0.00125, 0.00125, 0.0125, 0.025):
                if evaluated > budget:
                    break
                cand = _perturb(current, d_off, 0.0)
                try:
                    validate_point(cand)
                except ReplayRefusal:
                    continue
                if nominal_margin(cand) > best_margin + 1e-9:
                    current, improved = cand, True
            for g_off in (-0.25, -0.025, 0.025, 0.25):
                if evaluated > budget:
                    break
                cand = _perturb(current, 0.0, g_off)
                try:
                    cand = replace(cand, horn_gain_db=float(cand.horn_gain_db))
                    validate_point(cand)
                except ReplayRefusal:
                    continue
                if nominal_margin(cand) > best_margin + 1e-9:
                    current, improved = cand, True
    incumbent_check = evaluate_point(ctx, incumbent, detail="check")
    candidate_check = evaluate_point(ctx, best_point, detail="check") if best_point else None
    return {
        "policy_id": REPLAY_ID, "budget": budget, "evaluated": evaluated,
        "status": "budget_exhausted" if evaluated > budget else "complete",
        "incumbent": {"point": point_to_dict(incumbent),
                      "overall_margin_db": incumbent_check["tolerance"]["overall_margin_db"],
                      "status": incumbent_check["tolerance"]["status"]},
        "candidate": ({"point": point_to_dict(best_point),
                       "overall_margin_db": candidate_check["tolerance"]["overall_margin_db"],
                       "status": candidate_check["tolerance"]["status"],
                       "tolerance": candidate_check["tolerance"]} if candidate_check else None),
        "note": "searched on nominal margin, winner verified on all 25 corners; not applied",
    }
