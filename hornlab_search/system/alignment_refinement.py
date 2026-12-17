"""Bounded CPU delay/gain refinement of installed crossover alignment on stored fields.

Read-only escalation layer over :mod:`speaker_score` and :mod:`alignment_study` (the senior CPU
replay of 2026-12-15). It calls no solver, touches no hardware and changes nothing that selects a
candidate:

* **Continuous scoring is untouched.** No score id, weight, objective version, ``L_spk`` formula
  or selection rule changes, and no case/run/cache byte is written. The refinement is
  *reporting/escalation before any discard decision*: a horn is never retired on one coarse
  setting alone, and a coarse close miss is reported with its refined margin.
* **Signs are physical after conjugating the stored fields.** Stored fields are ``exp(-i w t)``
  (``solve/phasor.py``) and ``system/dsp.py`` filters are ``exp(+j w t)``. The grid therefore
  conjugates the fields and applies the delay to the **woofer** branch, exactly as
  ``runs/analysis/senior_alignment_2026-12-15/dsp_replay.py`` does: ``woofer_delay_ms > 0`` means
  the **woofer arrives later** than the horn (a throat behind the cone needs it).
  ``horn_gain_db`` is relative to the branch normalisation at ``fc`` (0 dB = equal on-axis
  level), never an absolute drive level.
* **Ideal-source fields only.** The drive is unit acceleration on ideal surfaces at one
  observation distance. A fitted delay or gain is a research/DSP replay value, never a hardware
  setting.

What is bounded, and what is not
--------------------------------
The grid is the senior replay's, unchanged:

``coarse``    delay grid ``tau + arange(-28, 29) * 0.025 ms`` (``tau`` from
              :func:`speaker_score.phase_delay_tau`), gains ``arange(-18, 19) * 0.25 dB``, every
              :data:`speaker_score.CROSSOVER_TYPES` slope; limits seated cancellation 3 dB,
              on-axis ripple 3 dB, vertical drop 6 dB; the robust margin is the worst over the
              25-point tolerance footprint (+-0.05 ms, +-0.5 dB) and is re-checked exactly at the
              winner with :func:`alignment_study.sys18_with_gate`.
``refined``   only for a close miss (``-close_miss_db <= coarse margin < 0``) or ``force=True``:
              slope fixed to the coarse seed, delay seed ``+-72 * 0.00125 ms``, gain seed
              ``+-40 * 0.025 dB`` clipped to ``|gain| <= 4.5 dB``; the footprint is subsampled
              every 20th delay / 10th gain, then verified exactly at the fine winner.

**This is a compute bound, not a discovery gate.** A far miss keeps its coarse margin and status
(``coarse_miss_far_not_refined``); a pass keeps ``coarse_robust_pass``. No new hard threshold is
introduced anywhere.
"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
from scipy.ndimage import maximum_filter

from . import alignment_study as al
from . import dsp
from . import speaker_score as ss

REFINEMENT_ID = "alignment_refinement_v1"

#: Senior replay fcs and the SYS-18 window width (the reference ``alignment_study`` uses).
FCS_HZ: tuple[float, ...] = (850.0, 875.0, 900.0, 1000.0)
MAX_DEG = 20.0

#: Acceptance limits, unchanged from the senior replay: seated cancellation 3 dB, on-axis ripple
#: 3 dB, vertical drop 6 dB. ``margin_db`` is positive when all three hold at every tolerance
#: point; ``limiting_metric`` names the one that binds.
LIMIT_SEATED_LOSS_DB = 3.0
LIMIT_ON_AXIS_RIPPLE_DB = 3.0
LIMIT_VERTICAL_DROP_DB = 6.0

#: Coarse grid (offsets around the phase-rule seed; positive delay = woofer later).
COARSE_DELAY_OFFSETS_MS: tuple[float, ...] = tuple(float(v) for v in np.arange(-28, 29) * 0.025)
COARSE_GAIN_DB: tuple[float, ...] = tuple(float(v) for v in np.arange(-18, 19) * 0.25)
COARSE_FOOTPRINT_DELAY_HALF = 2          # 2 * 0.025 ms = +-0.05 ms
COARSE_FOOTPRINT_GAIN_HALF = 2           # 2 * 0.25 dB = +-0.5 dB

#: Exact 25-point tolerance footprint.
TOLERANCE_DELAY_MS = 0.05
TOLERANCE_GAIN_DB = 0.5
TOLERANCE_POINTS = 5

#: Fine grid (senior ``fine_delay.py``), and its subsampled tolerance footprint.
FINE_DELAY_STEP_MS = 0.00125
FINE_DELAY_HALF_STEPS = 72               # +-0.09 ms
FINE_GAIN_STEP_DB = 0.025
FINE_GAIN_HALF_STEPS = 40                # +-1.0 dB around the seed
FINE_GAIN_ABS_MAX_DB = 4.5               # relative to branch normalisation
FINE_FOOTPRINT_DELAY_HALF = 40           # 40 * 0.00125 ms = +-0.05 ms
FINE_FOOTPRINT_GAIN_HALF = 20            # 20 * 0.025 dB = +-0.5 dB
FINE_FOOTPRINT_DELAY_STRIDE = 20
FINE_FOOTPRINT_GAIN_STRIDE = 10

#: Default close-miss window: refine a miss whose robust margin is within 0.55 dB of passing.
CLOSE_MISS_DB = 0.55

#: Status vocabulary. ``unsupported`` is NOT a miss: the case cannot be judged at all.
COARSE_ROBUST_PASS = "coarse_robust_pass"
REFINED_PASS = "refined_pass"
REFINED_MISS = "refined_miss"
COARSE_MISS_FAR = "coarse_miss_far_not_refined"
UNSUPPORTED = "unsupported"

_METRIC_NAMES = ("seated_loss", "on_axis_ripple", "vertical_drop")


class RefinementInconsistent(RuntimeError):
    """The grid estimate and the exact 25-point verification disagree: a code bug, not a case."""


# --------------------------------------------------------------------------- band helpers

def _band_masks(freqs, fc: float) -> tuple[np.ndarray, np.ndarray]:
    """SYS-18 crossover band (``fc * 2**+-0.5``) and the wide overlap band (``fc * 2**+-1``)."""
    f = np.asarray(freqs, float)
    return ((f >= float(fc) * 2.0 ** -0.5) & (f <= float(fc) * 2.0 ** 0.5),
            (f >= float(fc) * 2.0 ** -1.0) & (f <= float(fc) * 2.0 ** 1.0))


def limiting_field(metrics: Mapping[str, np.ndarray]) -> np.ndarray:
    """Per-point ``max(loss - 3, ripple - 3, drop - 6)``: <= 0 means the point passes."""
    return np.maximum.reduce([
        np.asarray(metrics["loss"], float) - LIMIT_SEATED_LOSS_DB,
        np.asarray(metrics["ripple"], float) - LIMIT_ON_AXIS_RIPPLE_DB,
        np.asarray(metrics["drop"], float) - LIMIT_VERTICAL_DROP_DB,
    ])


def robust_field(lim: np.ndarray, *, half_delay: int, half_gain: int,
                 stride_delay: int = 1, stride_gain: int = 1) -> tuple[np.ndarray, tuple[int, int]]:
    """Worst limiting value over the tolerance footprint, cropped to complete windows.

    Returns ``(robust, (half_delay, half_gain))``; ``robust[i, j]`` is the worst value over the
    footprint centred on ``lim[i + half_delay, j + half_gain]``.
    """
    lim = np.asarray(lim, float)
    if lim.ndim != 2:
        raise ValueError(f"the limiting field must be 2-D (delay x gain), got {lim.shape}")
    footprint = np.zeros((2 * int(half_delay) + 1, 2 * int(half_gain) + 1), bool)
    footprint[::int(stride_delay), ::int(stride_gain)] = True
    if lim.shape[0] <= 2 * half_delay or lim.shape[1] <= 2 * half_gain:
        raise ValueError(f"grid {lim.shape} has no complete {footprint.shape} footprint")
    robust = maximum_filter(lim, footprint=footprint)
    return robust[half_delay:-half_delay, half_gain:-half_gain], (int(half_delay), int(half_gain))


def tolerance_offsets() -> tuple[np.ndarray, np.ndarray]:
    """The exact 25-point tolerance grid: +-0.05 ms in 5 steps, +-0.5 dB in 5 steps."""
    return (np.linspace(-TOLERANCE_DELAY_MS, TOLERANCE_DELAY_MS, TOLERANCE_POINTS),
            np.linspace(-TOLERANCE_GAIN_DB, TOLERANCE_GAIN_DB, TOLERANCE_POINTS))


def _worst_point(loss, ripple, drop) -> dict:
    """Worst-over-tolerances reading: per-column maxima plus the binding metric.

    ``worst`` reports the maximum of each metric over the 25 tolerance points (the senior
    replay's ``np.max(rows, axis=0)`` convention, so a quiet but non-binding metric is not
    hidden). ``limiting_metric`` is the metric with the largest residual
    ``max(loss - 3, ripple - 3, drop - 6)`` at the point that sets ``margin_db``.
    """
    loss = np.asarray(loss, float).ravel()
    ripple = np.asarray(ripple, float).ravel()
    drop = np.asarray(drop, float).ravel()
    residual = np.stack([loss - LIMIT_SEATED_LOSS_DB,
                         ripple - LIMIT_ON_AXIS_RIPPLE_DB,
                         drop - LIMIT_VERTICAL_DROP_DB], axis=1)
    point, metric = divmod(int(np.argmax(residual)), residual.shape[1])
    return {
        "margin_db": -float(residual[point, metric]),
        "worst": {"loss_db": float(loss.max()), "ripple_db": float(ripple.max()),
                  "drop_db": float(drop.max())},
        "limiting_metric": _METRIC_NAMES[metric],
    }


# --------------------------------------------------------------------------- the field surface

class FieldSurface:
    """Stored-field adapter: band metrics over a grid, and the exact gated verification.

    Both halves read one stored case through :func:`speaker_score._prepare_case`; neither calls a
    solver. The grid half is vectorised (the senior coarse scan) and the exact half is the
    production primitives (:func:`alignment_study.sys18_with_gate`,
    :func:`alignment_study.on_axis_ripple_db`, :func:`alignment_study._zone_floor`).
    """

    def __init__(self, ctx: Mapping[str, Any]):
        if not isinstance(ctx, Mapping) or "inst" not in ctx:
            raise ValueError("a prepared case context with 'inst' is required")
        self.ctx = ctx

    # ---- seeds -----------------------------------------------------------
    def delay_seed_ms(self, fc: float) -> float:
        """The stored phase-rule delay at ``fc`` (the coarse grid is centred on it)."""
        inst = self.ctx["inst"]
        f = np.asarray(inst["freqs"], float)
        i0 = int(inst["i0"])
        return float(ss.phase_delay_tau(f, np.asarray(inst["p_horn"])[:, i0],
                                        np.asarray(inst["p_woofer"])[:, i0], float(fc))["tau_ms"])

    # ---- grid metrics ----------------------------------------------------
    def _branches(self, fc: float, slope: str):
        inst = self.ctx["inst"]
        f = np.asarray(inst["freqs"], float)
        i0 = int(inst["i0"])
        bank = dsp.filter_bank(ss._point(al._choice(float(fc), slope, 0.0)), f)
        level_h = ss._level_at_fc(np.asarray(inst["p_horn"]), f, float(fc), i0)[0]
        level_w = ss._level_at_fc(np.asarray(inst["p_woofer"]), f, float(fc), i0)[0]
        # Conjugated stored fields: the +jwt filter frame then carries a physical delay sign.
        horn = np.conj(np.asarray(inst["p_horn"])) * level_h * bank["horn"][:, None]
        woofer = np.conj(np.asarray(inst["p_woofer"])) * level_w * bank["woofer"][:, None]
        return f, horn, woofer

    def metrics(self, fc: float, slope: str, delays_ms, gains_db) -> dict[str, np.ndarray]:
        """``loss`` / ``ripple`` / ``drop`` for every (delay, gain) pair, bands at ``fc``."""
        delays = np.atleast_1d(np.asarray(delays_ms, float))
        gains = np.atleast_1d(np.asarray(gains_db, float))
        f, horn, woofer = self._branches(fc, slope)
        band, wide = _band_masks(f, fc)
        seated = al._indices(self.ctx["inst"], "seated")
        dirs = [col for _, col in al._sys18_direction_columns(self.ctx["inst"], MAX_DEG)]

        def amplitudes(mask, columns):
            h = horn[mask][:, columns]
            w = woofer[mask][:, columns]
            shift = np.exp(-2j * np.pi * 1.0e-3 * delays[:, None, None] * f[mask][None, :, None])
            delayed = w[None, :, :] * shift
            gained = (10.0 ** (gains / 20.0))[:, None, None] * h[None, :, :]
            magnitude = np.abs(delayed[:, None, :, :] + gained[None, :, :, :])
            coherent = np.abs(gained)[None, :, :, :] + np.abs(w)[None, None, :, :]
            return magnitude, coherent

        magnitude, coherent = amplitudes(wide, seated)
        loss = -20.0 * np.log10((magnitude / coherent).min(axis=(2, 3)))
        wide_mag = 20.0 * np.log10(amplitudes(band, dirs)[0])
        on_axis = wide_mag[:, :, :, 0]
        return {"loss": loss,
                "ripple": np.ptp(on_axis, axis=2),
                "drop": on_axis.mean(axis=2) - wide_mag[:, :, :, 1:].min(axis=(2, 3))}

    # ---- exact verification ---------------------------------------------
    def exact(self, fc: float, slope: str, delays_ms, gains_db) -> dict[str, Any]:
        """Exact production-primitive reading for every (delay, gain) pair, with its gate."""
        delays = np.atleast_1d(np.asarray(delays_ms, float))
        gains = np.atleast_1d(np.asarray(gains_db, float))
        if delays.shape != gains.shape:
            raise ValueError(f"delays {delays.shape} and gains {gains.shape} must pair up")
        inst = self.ctx["inst"]
        f = np.asarray(inst["freqs"], float)
        i0 = int(inst["i0"])
        band, _ = _band_masks(f, fc)
        on_axis = int(np.asarray(inst["obs"].horizontal)[i0])
        off_axis = [col for _, col in al._sys18_direction_columns(inst, MAX_DEG)][1:]
        level_h = ss._level_at_fc(np.asarray(inst["p_horn"]), f, float(fc), i0)[0]
        level_w = ss._level_at_fc(np.asarray(inst["p_woofer"]), f, float(fc), i0)[0]
        horn_stored = np.conj(np.asarray(inst["p_horn"])) * level_h
        woofer_stored = np.conj(np.asarray(inst["p_woofer"])) * level_w
        out: dict[str, Any] = {"loss": [], "ripple": [], "drop": [], "support": [], "verdict": []}
        for delay, gain in zip(delays, gains):
            point = dataclasses.replace(
                ss._point(al._choice(float(fc), slope, 0.0)),
                relative_delay_ms=-float(delay), gain_db_horn=float(gain))
            bank = dsp.filter_bank(point, f)
            h = horn_stored * bank["horn"][:, None]
            w = woofer_stored * bank["woofer"][:, None]
            gate = al.sys18_with_gate(self.ctx, h + w, float(fc), MAX_DEG)
            db = 20.0 * np.log10(np.maximum(np.abs((h + w)[band]), 1.0e-30))
            out["loss"].append(-al._zone_floor(self.ctx, h, w, float(fc))["seated"])
            out["ripple"].append(al.on_axis_ripple_db(self.ctx, h + w, float(fc)))
            out["drop"].append(float(db[:, on_axis].mean() - db[:, off_axis].min()))
            out["support"].append(gate["support"].get("overall"))
            out["verdict"].append(gate["verdict"].get("verdict"))
        return {k: (np.asarray(v, float) if k in ("loss", "ripple", "drop") else v)
                for k, v in out.items()}


# --------------------------------------------------------------------------- scans

def _check_agreement(grid_margin: float, exact_margin: float, where: str) -> None:
    """The tolerance footprint must reproduce the exact 25-point worst margin."""
    if abs(float(grid_margin) - float(exact_margin)) > 1e-6:
        raise RefinementInconsistent(
            f"{where}: grid margin {grid_margin:.9f} dB and exact 25-point margin "
            f"{exact_margin:.9f} dB disagree by more than 1e-6 dB")


def _scan(fc: float, surface, slope: str, delays: np.ndarray, gains: np.ndarray, *,
          half_delay: int, half_gain: int, stride_delay: int = 1,
          stride_gain: int = 1) -> dict:
    """Worst tolerance footprint over one slope's grid; returns its winner and margin."""
    lim = limiting_field(surface.metrics(fc, slope, delays, gains))
    robust, (crop_delay, crop_gain) = robust_field(
        lim, half_delay=half_delay, half_gain=half_gain,
        stride_delay=stride_delay, stride_gain=stride_gain)
    i, j = np.unravel_index(int(np.argmin(robust)), robust.shape)
    return {"slope": slope, "margin_db": -float(robust[i, j]),
            "woofer_delay_ms": float(delays[i + crop_delay]),
            "horn_gain_db": float(gains[j + crop_gain])}


def coarse_search(fc: float, surface, *, slopes: Sequence[str] = ss.CROSSOVER_TYPES) -> dict:
    """The senior coarse scan: every slope, the full delay/gain grid, the 25-point footprint."""
    seed = float(surface.delay_seed_ms(fc))
    delays = seed + np.asarray(COARSE_DELAY_OFFSETS_MS, float)
    gains = np.asarray(COARSE_GAIN_DB, float)
    best: dict | None = None
    for slope in slopes:
        row = _scan(fc, surface, slope, delays, gains,
                    half_delay=COARSE_FOOTPRINT_DELAY_HALF,
                    half_gain=COARSE_FOOTPRINT_GAIN_HALF)
        if best is None or row["margin_db"] > best["margin_db"]:
            best = row
    assert best is not None, "at least one crossover slope is required"
    return best


def fine_search(fc: float, surface, seed_row: Mapping[str, Any]) -> dict:
    """Bounded fine refinement around the coarse winner (slope fixed), senior ``fine_delay``."""
    delays = (float(seed_row["woofer_delay_ms"])
              + np.arange(-FINE_DELAY_HALF_STEPS, FINE_DELAY_HALF_STEPS + 1) * FINE_DELAY_STEP_MS)
    gains_all = (float(seed_row["horn_gain_db"])
                 + np.arange(-FINE_GAIN_HALF_STEPS, FINE_GAIN_HALF_STEPS + 1) * FINE_GAIN_STEP_DB)
    gains = gains_all[np.abs(gains_all) <= FINE_GAIN_ABS_MAX_DB + 1e-5]
    return _scan(fc, surface, str(seed_row["slope"]), delays, gains,
                 half_delay=FINE_FOOTPRINT_DELAY_HALF, half_gain=FINE_FOOTPRINT_GAIN_HALF,
                 stride_delay=FINE_FOOTPRINT_DELAY_STRIDE,
                 stride_gain=FINE_FOOTPRINT_GAIN_STRIDE)


def _verify(fc: float, surface, slope: str, delay_ms: float, gain_db: float) -> dict:
    """The exact 25-point verification of one setting (production primitives, no solver)."""
    off_d, off_g = tolerance_offsets()
    dd, gg = np.meshgrid(float(delay_ms) + off_d, float(gain_db) + off_g, indexing="ij")
    result = surface.exact(fc, slope, dd.ravel(), gg.ravel())
    worst = _worst_point(result["loss"], result["ripple"], result["drop"])
    support = [None if s is None else str(s) for s in result["support"]]
    worst.update({"support": sorted({str(s) for s in support}),
                  "verdicts": sorted({str(v) for v in result["verdict"]}),
                  "all_supported": all(s == "SUPPORTED" for s in support)})
    return worst


def _nominal(fc: float, surface, slope: str, delay_ms: float, gain_db: float) -> dict:
    """The selected setting itself, with no tolerance perturbation."""
    result = surface.exact(fc, slope, [float(delay_ms)], [float(gain_db)])
    return {"seated_loss_db": float(result["loss"][0]),
            "ripple_db": float(result["ripple"][0]),
            "drop_db": float(result["drop"][0])}


def _row(fc: float, *, slope=None, coarse=None, refined=None, selected_nominal=None,
         worst=None, margin_db=None, limiting_metric=None, status: str = UNSUPPORTED,
         reason: str = "") -> dict:
    """One per-fc row. ``selected_nominal`` is the winner's own metrics (no perturbation)."""
    return {"fc": float(fc), "slope": slope, "coarse": coarse, "refined": refined,
            "selected_nominal": selected_nominal, "worst": worst,
            "margin_db": None if margin_db is None else float(margin_db),
            "limiting_metric": limiting_metric, "status": status, "reason": reason}


def refine_fc(fc: float, surface, *, close_miss_db: float = CLOSE_MISS_DB,
              force: bool = False) -> dict:
    """Refine one crossover frequency of one prepared case.

    ``surface`` is any object with the :class:`FieldSurface` interface (``delay_seed_ms``,
    ``metrics``, ``exact``), which is what makes the grid/margin logic testable without fields.
    """
    fc = float(fc)
    coarse = coarse_search(fc, surface)
    slope = str(coarse["slope"])
    coarse_block = {"margin_db": float(coarse["margin_db"]),
                    "woofer_delay_ms": float(coarse["woofer_delay_ms"]),
                    "horn_gain_db": float(coarse["horn_gain_db"])}
    checked = _verify(fc, surface, slope, coarse_block["woofer_delay_ms"],
                      coarse_block["horn_gain_db"])
    _check_agreement(coarse_block["margin_db"], checked["margin_db"], f"{fc:g} Hz coarse winner")
    if not checked["all_supported"]:
        return _row(fc, slope=slope, coarse=coarse_block, worst=checked["worst"],
                    margin_db=coarse_block["margin_db"],
                    limiting_metric=checked["limiting_metric"], status=UNSUPPORTED,
                    reason=("the SYS-18 support gate is not SUPPORTED at every tolerance point: "
                            f"{', '.join(checked['support'])}"))

    margin = coarse_block["margin_db"]
    close_miss = -abs(float(close_miss_db)) <= margin < 0.0
    if not (force or close_miss):
        status = COARSE_ROBUST_PASS if margin >= 0.0 else COARSE_MISS_FAR
        return _row(fc, slope=slope, coarse=coarse_block,
                    selected_nominal=_nominal(fc, surface, slope,
                                              coarse_block["woofer_delay_ms"],
                                              coarse_block["horn_gain_db"]),
                    worst=checked["worst"], margin_db=margin,
                    limiting_metric=checked["limiting_metric"], status=status,
                    reason=("" if margin >= 0.0 else
                            f"coarse miss of {margin:.4f} dB is outside the "
                            f"{abs(float(close_miss_db)):g} dB close-miss window; not refined "
                            "(a compute bound, not a discovery gate)"))

    fine = fine_search(fc, surface, coarse_block | {"slope": slope})
    fine_block = {"margin_db": float(fine["margin_db"]),
                  "woofer_delay_ms": float(fine["woofer_delay_ms"]),
                  "horn_gain_db": float(fine["horn_gain_db"])}
    verified = _verify(fc, surface, slope, fine_block["woofer_delay_ms"],
                       fine_block["horn_gain_db"])
    _check_agreement(fine_block["margin_db"], verified["margin_db"], f"{fc:g} Hz fine winner")
    if not verified["all_supported"]:
        return _row(fc, slope=slope, coarse=coarse_block, refined=fine_block,
                    worst=verified["worst"], margin_db=fine_block["margin_db"],
                    limiting_metric=verified["limiting_metric"], status=UNSUPPORTED,
                    reason=("the SYS-18 support gate is not SUPPORTED at every refined "
                            f"tolerance point: {', '.join(verified['support'])}"))
    return _row(fc, slope=slope, coarse=coarse_block, refined=fine_block,
                selected_nominal=_nominal(fc, surface, slope, fine_block["woofer_delay_ms"],
                                          fine_block["horn_gain_db"]),
                worst=verified["worst"], margin_db=fine_block["margin_db"],
                limiting_metric=verified["limiting_metric"],
                status=REFINED_PASS if fine_block["margin_db"] >= 0.0 else REFINED_MISS)


def refine_case(case_dir, fcs: Iterable[float] = FCS_HZ, *, close_miss_db: float = CLOSE_MISS_DB,
                force: bool = False) -> dict:
    """Bounded coarse+refined alignment report for one stored installed case.

    Never raises for a missing field set, a malformed record or unsupported support: that is a
    row with ``status == "unsupported"`` and a reason, distinct from an acoustic miss. A genuine
    self-inconsistency (:class:`RefinementInconsistent`) does raise: it is a code bug.
    """
    case = Path(case_dir)
    out: dict[str, Any] = {"refinement_id": REFINEMENT_ID, "case_dir": str(case),
                           "fcs": [float(f) for f in fcs],
                           "close_miss_db": float(close_miss_db), "force": bool(force),
                           "rows": []}
    try:
        surface = FieldSurface(ss._prepare_case(case))
    except Exception as exc:  # noqa: BLE001 - a case that cannot be read is unsupported, not a miss
        reason = f"{type(exc).__name__}: {exc}"[:800]
        for fc in out["fcs"]:
            out["rows"].append(_row(fc, status=UNSUPPORTED, reason=reason))
        return out
    for fc in out["fcs"]:
        try:
            out["rows"].append(refine_fc(fc, surface, close_miss_db=close_miss_db, force=force))
        except (ss.UnsupportedCurve, KeyError, ValueError) as exc:
            out["rows"].append(_row(fc, status=UNSUPPORTED,
                                    reason=f"{type(exc).__name__}: {exc}"[:800]))
    return out


def _main(argv: Sequence[str]) -> int:
    """``python -m hornlab_search.system.alignment_refinement CASE [FC ...]`` -> JSON on stdout."""
    if len(argv) < 2:
        print("usage: alignment_refinement.py CASE_DIR [FC ...]", file=sys.stderr)
        return 2
    case = argv[1]
    fcs = tuple(float(a) for a in argv[2:]) or FCS_HZ
    print(json.dumps(refine_case(case, fcs, force=True), indent=1))
    return 0


if __name__ == "__main__":  # pragma: no cover - the replay entry point
    raise SystemExit(_main(sys.argv))
