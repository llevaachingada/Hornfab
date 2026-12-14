"""Crossover alignment comparison on stored installed fields (owner decisions D2-D4, 2026-12-14).

Report-only sidecar over :mod:`speaker_score`. It changes no score id, selection rule or stored
result, calls no solver and is not a product selector. It answers three questions about one case:

1. **Where is the sum cancelling?** :func:`cancellation_db` is ``20 log10 |Ph+Pw| / (|Ph|+|Pw|)``
   of the filtered branches. 0 dB is fully coherent, -3 dB is equal levels 90 degrees apart. A
   direction that is merely outside a driver's coverage does not read as a null.
2. **Where does that matter?** :data:`ZONES` keeps the seated window, the SYS-18 contract window,
   the coverage edge and the reflection region apart. Nothing outside the window is discarded.
3. **How much does the alignment rule matter?** :func:`compare_modes` evaluates

   ``fixed``        the v2 on-axis in-phase rule, unchanged (the historical control);
   ``constrained``  fc, slope, delay and horn gain searched, but only where the seated window keeps
                    at least :data:`WINDOW_FLOOR_DB` of coherence and the on-axis crossover ripple is
                    no worse than :data:`ON_AXIS_RIPPLE_MAX_DB` (the SYS-18 smoothness limit);
   ``free``         the same grid without the constraint: a lower bound, never a selection.

Phase convention
----------------
Stored fields are ``exp(-i w t)`` (``solve/phasor.py``); ``system/dsp.py`` filters are
``exp(+j w t)``. ``speaker_score`` applies the second to the first. With polarity-corrected
Linkwitz-Riley branches the HP/LP ratio is real, so conjugating the fields and negating the delay
gives the same magnitudes: ``L_spk`` is unaffected, but the **sign of the stored horn delay is
inverted**. A stored ``relative_delay_ms = +0.53`` is physically a 0.53 ms delay of the *woofer*,
which is what a throat sitting behind the cone needs. Results here therefore report
``woofer_delay_ms``. :func:`propagation_sign_check` tests the convention against geometry. The
equality fails as soon as a filter's branch ratio is complex (PEQ, unequal slopes): conjugate first.

The drive is unit acceleration on ideal surfaces. Delays are relative research values, not hardware
settings.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from . import dsp
from . import speaker_score as ss
from .score import flag_off_axis_cancellation

STUDY_ID = "alignment_study_v1"
FCS_HZ: tuple[float, ...] = ss.XO_FREQS_HZ            # 800-1200 Hz (D2)
REFERENCE_FC_HZ = 900.0                               # D2: the reference for horn comparisons
DELAY_SPAN_MS = 0.65                                  # about half a cycle at 800 Hz, either side
DELAY_STEP_MS = 0.05
HORN_GAINS_DB: tuple[float, ...] = (-2.0, 0.0, 2.0)
WINDOW_FLOOR_DB = -3.0
OVERLAP_OCT = 1.0
ON_AXIS_RIPPLE_MAX_DB = 3.0                           # same limit and half-octave band as SYS-18

#: (horizontal angles, vertical angles) in degrees.
ZONES: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {
    "seated": ((0, -10, 10, -20, 20, -30, 30), (-10, 10)),
    "sys18_contract": ((), (-20, -15, -10, 10, 15, 20)),
    "coverage_edge": ((), (-25, 25)),
    "reflection": ((), (-60, -50, -40, -30, 30, 40, 50, 60)),
}


def cancellation_db(p_horn, p_woofer) -> np.ndarray:
    """Coherence of two filtered branch pressures; -inf is avoided with a -200 dB floor."""
    h, w = np.asarray(p_horn, dtype=complex), np.asarray(p_woofer, dtype=complex)
    top = np.abs(h) + np.abs(w)
    if not np.all(np.isfinite(top)) or np.any(top <= 0.0):
        raise ValueError("cancellation needs finite, non-zero branch pressures")
    return 20.0 * np.log10(np.maximum(np.abs(h + w) / top, 1.0e-10))


def propagation_sign_check(ctx: Mapping[str, Any]) -> dict:
    """Does the woofer's vertical phase travel the way ``exp(-i w t)`` says it must?

    The cone sits below the frame origin, so an upward direction is farther from it. The phase
    between V+10 and V-10 has a known size and sign, which separates the two conventions without
    using any label in the file. Median absolute wrapped error in degrees for each convention.
    """
    inst, case = ctx["inst"], ctx["case"]
    f, ang = np.asarray(inst["freqs"], float), np.asarray(inst["angles"], float)
    v = np.asarray(inst["obs"].vertical)
    up, dn = (v[int(np.argmin(np.abs(ang - a)))] for a in (10.0, -10.0))
    y = float(case["cone_center_m"][1]) - float((case.get("frame_origin_m") or (0, 0, 0))[1])
    s = (f >= 300.0) & (f <= 900.0)
    p = np.asarray(inst["p_woofer"])
    got = np.angle(p[s, up] * np.conj(p[s, dn]))
    path = -2.0 * y * math.sin(math.radians(10.0))            # extra distance to the upper point
    want = 2.0 * np.pi * f[s] / 343.0 * path
    err = lambda sign: float(np.degrees(np.median(np.abs(np.angle(np.exp(1j * (got - sign * want)))))))
    return {"err_deg_exp_minus_iwt": err(+1.0), "err_deg_exp_plus_iwt": err(-1.0)}


def _indices(inst, zone: str) -> list[int]:
    ang = np.asarray(inst["angles"], float)
    out: list[int] = []
    for wanted, cut in zip(ZONES[zone], (inst["obs"].horizontal, inst["obs"].vertical)):
        for a in wanted:
            j = int(np.argmin(np.abs(ang - a)))
            if abs(ang[j] - a) > 0.51:
                raise ss.UnsupportedCurve(f"no stored sample at {a:g} deg for zone {zone}")
            out.append(int(np.asarray(cut)[j]))
    return out


def _branches(ctx, point, level_h, level_w) -> tuple[np.ndarray, np.ndarray]:
    inst = ctx["inst"]
    bank = dsp.filter_bank(point, inst["freqs"])
    return (np.asarray(inst["p_horn"]) * bank["horn"][:, None] * level_h,
            np.asarray(inst["p_woofer"]) * bank["woofer"][:, None] * level_w)


def _zone_floor(ctx, h, w, fc: float) -> dict[str, float]:
    f = np.asarray(ctx["inst"]["freqs"], float)
    s = (f >= fc * 2.0 ** -OVERLAP_OCT) & (f <= fc * 2.0 ** OVERLAP_OCT)
    return {z: float(cancellation_db(h[np.ix_(s, idx)], w[np.ix_(s, idx)]).min())
            for z, idx in ((z, _indices(ctx["inst"], z)) for z in ZONES)}


def on_axis_ripple_db(ctx, p_total, fc: float) -> float:
    inst = ctx["inst"]
    f = np.asarray(inst["freqs"], float)
    s = (f >= fc * 2.0 ** -0.5) & (f <= fc * 2.0 ** 0.5)
    return float(np.ptp(20.0 * np.log10(np.abs(p_total[s, np.asarray(inst["obs"].horizontal)[int(inst["i0"])]]))))


def sys18(ctx, p_total, fc: float, max_deg: float) -> dict:
    """The unmodified SYS-18 detector over every stored vertical angle up to ``max_deg``."""
    inst = ctx["inst"]
    ang, v = np.asarray(inst["angles"], float), np.asarray(inst["obs"].vertical)
    db = 20.0 * np.log10(np.maximum(np.abs(p_total) / 2.0e-5, 1.0e-30))
    resp = {"on_axis": db[:, np.asarray(inst["obs"].horizontal)[int(inst["i0"])]]}
    resp.update({f"v{a:+g}": db[:, v[j]] for j, a in enumerate(ang) if 0.0 < abs(a) <= max_deg + 1e-9})
    r = flag_off_axis_cancellation(resp, on_axis_key="on_axis",
                                   off_axis_keys=[k for k in resp if k != "on_axis"],
                                   freqs_hz=np.asarray(inst["freqs"], float), xo_hz=float(fc),
                                   max_off_axis_deg=float(max_deg))
    return {k: r[k] for k in ("status", "worst_drop_db", "worst_direction", "on_axis_ripple_db")}


def _choice(fc, slope, delay):
    return ss.CrossoverChoice(float(fc), slope, float(delay), float(ss.WOOFER_POLARITY[slope]))


def evaluate(ctx, fc: float, slope: str, stored_delay_ms: float, horn_gain_db: float = 0.0,
             *, details: bool = True) -> dict:
    """One setting. ``stored_delay_ms`` uses the historical sign; the result reports the physical one."""
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    level_h = ss._level_at_fc(inst["p_horn"], f, fc, i0)[0] * 10.0 ** (horn_gain_db / 20.0)
    level_w = ss._level_at_fc(inst["p_woofer"], f, fc, i0)[0]
    point = ss._point(_choice(fc, slope, stored_delay_ms))
    h, w = _branches(ctx, point, level_h, level_w)
    row = {"fc_hz": float(fc), "slope": slope, "woofer_delay_ms": float(stored_delay_ms),
           "horn_gain_db": float(horn_gain_db), "cancellation_floor_db": _zone_floor(ctx, h, w, fc),
           "on_axis_ripple_db": on_axis_ripple_db(ctx, h + w, fc)}
    if details:
        row["l_spk"] = float(ss._evaluate_point(
            point=point, response=ctx["response"], inst=inst, obs_hi=ctx["obs_hi"], stand=ctx["stand"],
            level_horn=level_h, level_woofer=level_w, seam_idx=f.size - 1)[0])
        row["sys18_20"], row["sys18_40"] = (sys18(ctx, h + w, fc, a) for a in (20.0, 40.0))
    return row


def compare_modes(case_dir, *, fcs: Sequence[float] = FCS_HZ, floor_db: float = WINDOW_FLOOR_DB,
                  horn_response=None) -> dict:
    """``fixed`` / ``constrained`` / ``free`` on one stored case, from one shared grid."""
    ctx = ss._prepare_case(case_dir, horn_response)
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    tau = {fc: ss.phase_delay_tau(f, np.asarray(inst["p_horn"])[:, i0],
                                  np.asarray(inst["p_woofer"])[:, i0], fc)["tau_ms"] for fc in fcs}
    key = lambda r: (r["l_spk"], r["fc_hz"], r["slope"], r["woofer_delay_ms"], r["horn_gain_db"])
    fixed = [evaluate(ctx, fc, s, tau[fc]) for fc in fcs for s in ss.CROSSOVER_TYPES]
    steps = np.arange(-DELAY_SPAN_MS, DELAY_SPAN_MS + 1e-9, DELAY_STEP_MS)
    grid = []
    for fc in fcs:
        for s in ss.CROSSOVER_TYPES:
            for g in HORN_GAINS_DB:
                grid.extend(_fast(ctx, fc, s, tau[fc] + d, g) for d in steps)
    ok = [r for r in grid if r["cancellation_floor_db"]["seated"] >= floor_db
          and r["on_axis_ripple_db"] <= ON_AXIS_RIPPLE_MAX_DB]
    redo = lambda r: evaluate(ctx, r["fc_hz"], r["slope"], r["woofer_delay_ms"], r["horn_gain_db"])
    ref = [r for r in fixed if r["fc_hz"] == REFERENCE_FC_HZ]
    return {
        "study_id": STUDY_ID, "case": ctx["case_dir"].name, "design_hash": ctx["case"].get("design_hash"),
        "box": ctx["case"].get("box"), "phase_check": propagation_sign_check(ctx), "floor_db": float(floor_db),
        "n_grid": len(grid), "n_admissible": len(ok),
        "fixed": min(fixed, key=key), "fixed_at_900": min(ref, key=key) if ref else None,
        "constrained": redo(min(ok, key=key)) if ok else None,
        "free": redo(min(grid, key=key)),
    }


def _fast(ctx, fc, slope, delay, gain) -> dict:
    """Grid row: score and zone floors, without the two SYS-18 tables."""
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    level_h = ss._level_at_fc(inst["p_horn"], f, fc, i0)[0] * 10.0 ** (gain / 20.0)
    level_w = ss._level_at_fc(inst["p_woofer"], f, fc, i0)[0]
    row = evaluate(ctx, fc, slope, delay, gain, details=False)
    row["l_spk"] = float(ss._evaluate_point(
        point=ss._point(_choice(fc, slope, delay)), response=ctx["response"], inst=inst,
        obs_hi=ctx["obs_hi"], stand=ctx["stand"], level_horn=level_h, level_woofer=level_w,
        seam_idx=f.size - 1)[0])
    return row
