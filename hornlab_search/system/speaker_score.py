"""Whole-loudspeaker score ``L_spk`` on stored installed two-way fields (Rev 6.2 S2, CPU only).

What this module is
-------------------
The fixed speaker score of ``docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md``
section 3.2, evaluated on a *stored* installed solve. It reads one case directory
(``case.json`` + ``fields.npz``), sums the horn and woofer channels through
:func:`hornlab_search.system.combine.combine` for each of the 15 candidate crossover points
(5 fc x 3 slopes), derives the CEA-2034-style curves, applies one common EQ and returns the
band-limited loss

    L_spk = 2.49*NBD_ON + 2.99*NBD_PIR + 2.32*R_PIR            (300 Hz - 8 kHz)

Lower is better.  ``L_spk`` is a **band-limited adaptation of Olive's terms, not a published
preference rating**, and it is **not complete system merit**: it says nothing about loudness,
distortion, headroom, bass extension (the box sets that), directivity targets or buildability.
It is never ranked against ``J`` or ``F``; the horn-only ``home_w1_v1`` value ``F`` is reported
beside it (``diagnostics["f_fitness"]``), never inside it.

Channel and port decisions
--------------------------
* One driver per channel: horn = source tag **2** (throat), woofer = source tag **3** (cone).
  The port (tag 4) is a third channel in the stored solve and is **excluded above 300 Hz**;
  no synthetic port term is added.  The stored drive is one surface at a time, unit normal
  acceleration, so the sum is a sum of driven-surface pressures, not a coupled radiation
  problem.  There is no port contribution anywhere in the score.  The declared
  :class:`SourceBasis.per_input` is ``"normal_velocity_mps"`` as pinned; no
  acceleration→velocity factor is applied (it is a common factor that would tilt every
  absolute curve, and the sum itself is unchanged by it).
* Each driver is normalised by its own on-axis **magnitude** at ``fc`` (a real scalar taken at
  the nearest stored 0 deg sample of the horizontal cut).  Phase is preserved.  The relative
  phase of the two unfiltered on-axis pressures sets the v2 horn delay
  (:func:`phase_delay_tau`); the normaliser stays a real magnitude so that phase is not
  overwritten.
* Polarity follows the slope rule verified numerically: ``LR2`` needs woofer polarity ``-1``
  (``lp - hp`` is all-pass), ``LR4``/``LR8`` need ``+1``.  The opposite-polarity ``L_spk`` of
  the selected point is computed and reported, never selected.

Delay rule (owner amendment 2026-12-11; supersedes the searched delay)
----------------------------------------------------------------------
There is **no free delay** in the score.  At each fc, ``phi(f) = unwrap(arg(W) - arg(H))`` is
fitted by least squares over the installed samples in 600-1600 Hz; ``tau_fit = -slope/(2*pi)``
is the group-delay difference (positive = the woofer is later, so the horn must be delayed).
The applied horn delay is the on-axis in-phase candidate
``tau_n = n/fc - phi(fc)/(2*pi*fc)`` nearest ``tau_fit``, with ``phi(fc)`` taken at the
installed grid sample nearest ``fc`` (recorded in the choice and diagnostics).  The grid is
therefore 5 fc x 3 slopes = 15 points.  A fine free-delay sweep (-2..+2 ms, 0.05 ms) is still
reported at the selected point as a **diagnostic only**; it never enters selection or
``L_spk``.  The current score id is ``speaker_l_spk_v2``.

Historical v1 (superseded, not produced by default): ``delay_rule='v1_search'`` reproduces the
frozen v1 definition (nominal 0.0, searched ±0.25 ms, 45 points, score id
``speaker_l_spk_v1``).  It exists for the frozen v1 evidence and is never returned by the v2
readout.

Curves (definitions follow ``boundary-lab/src/blab/spinorama.py``, pinned 15f9a89)
---------------------------------------------------------------------------------
* listening window: H 0,+-10,+-20,+-30 and V 0,+-10 (the pinned module's 9 curves: H 0 is the
  on-axis direction and is represented by V 0; both stored samples are bit-identical);
* early reflections: equal energy mean of five groups -- floor V -20,-30,-40; ceiling
  V +40,+50,+60; front H 0,+-10,+-20,+-30; side H +-40..+-80; rear |h| 90..180 taken from the
  3-D balloon.  The rear angles are evaluated on the horizontal meridian built from the
  balloon samples (only the balloon carries rear data); between native balloon samples the dB
  curve is interpolated in angle, complex fields are never interpolated;
* sound power: solid-angle weighted 3-D balloon.  The stored grid is theta-major and **not**
  equal-area, so ``sin(theta)`` quadrature weights are used (:func:`metrics.acoustic_v2.sphere_weights`);
* in-room: ``PIR = 0.12*LW + 0.44*ER + 0.44*SP`` in energy.

Curves are returned in **absolute dB SPL** (re 20 uPa, after the crossover normalisation), not
referred to the on-axis curve.  ``spinorama.py`` subtracts the per-frequency on-axis level for
display; doing that here would make ``NBD_ON`` identically zero, which contradicts Olive's
on-axis deviation term.  Every term below is invariant to a constant dB offset, so the only
effect of the convention is on the displayed values.

EQ
--
One common EQ flattens the 1/2-octave power-smoothed listening window, limited to +-6 dB, and
the same gain curve is added to all five curves.  It is applied to the PIR as well, because a
real design would equalise the system, and the score is of the equalised system.

Limits stated in every result
-----------------------------
* The installed solve stops at 4031.747 Hz.  Above that the horn-only curves come from the
  **standalone** horn response of the same design hash, spliced by concatenating the curve
  arrays at ``splice_seam_hz`` (no complex interpolation, no field merge).  The standalone
  response is a different solve (often a different mesh tier), its balloon is smaller
  (512/1035 directions vs 2048), and it is a free-standing horn solve with
  ``source_motion='normal'`` while the installed assembly used ``axial``: cabinet/baffle
  effects on the horn above 4 kHz are not represented.  A single constant level offset is
  fitted so the horn-only on-axis curve is continuous at the seam.  The seam is a known
  limitation.
* Above ~4 kHz the spliced band has roughly one to five samples per half-octave depending on
  the standalone tier, so ``NBD`` there is under-sampled.  ``terms["l_spk_installed_only"]``
  repeats the identical terms over 300-4000 Hz with the **same full-band EQ** (a decomposition
  of the scored curves, not an independent score) so a reader can see how much of the score
  comes from the coarse region.
* The common EQ is derived over 300-8000 Hz and therefore partly from that coarse region;
  ``terms["eq_gain_db"]`` exposes it.  The EQ's +6 dB boost limit is reached in the top octave
  of every stored case (the spliced top is below the band mean), so the top octave is not fully
  flattened; its linear part is absorbed by ``R_PIR``, its curvature is not.
* The v2 delay rule needs at least three installed samples in 600-1600 Hz; a case whose grid
  does not cover that band is refused with a reason, never extrapolated.  The rule sets the two
  drivers in phase on-axis at fc, which is not the same as minimising the whole-band ``L_spk``:
  the free-delay diagnostic (reported, never selected) can be materially lower.  The chosen
  1/fc cycle is the one nearest the fitted group delay; both are recorded.

Report-only system facts (never in ``L_spk``)
---------------------------------------------
``diagnostics`` also carries, for the selected point: the installed -6 dB beamwidths over
700-4000 Hz (canonical :func:`metrics.polar.beamwidth_deg`), the SYS-18 magnitude-only
vertical/oblique null status over ``fc +- 0.5`` octave (``system.score.flag_off_axis_cancellation``;
``SCREEN_ONLY`` means it can neither show nor exclude a null and is never a pass), the driver
spacing components from the case geometry (throat-to-cone; the acoustic phase centre is not
modelled), throat loading at ``0.7*fc``, the horn-mesh size, and the **best free delay** from
the -2..+2 ms diagnostic sweep at the selected fc/slope.  None of these enters the score; a
better ``L_spk`` can still hide a crossover null, so the score alone must never promote a
speaker.
* ``find_cases()`` returns every ``case.json`` marked solved with ``fields.npz`` present.  A
  case whose standalone response is missing raises :class:`UnsupportedCurve` (never a silent
  drop or a guess); a case that is a repeat solve of another case is still returned and must
  be labelled as a repeat by the caller.

Nothing here calls a solver, writes a field, changes a frozen contract or defines an objective
version.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from hornlab_search.meh import dsp as meh_dsp
from hornlab_search.metrics.acoustic_v2 import sphere_weights
from hornlab_search.search.home_fitness import home_w1_fitness
from hornlab_search.system import combine, contracts, dsp

__all__ = [
    "SPEAKER_SCORE_ID",
    "LEGACY_SCORE_ID",
    "SCORE_DELAY_RULE_V2",
    "SCORE_DELAY_RULE_V1",
    "IN_PHASE_FIT_BAND_HZ",
    "XO_FREQS_HZ",
    "REPORT_ONLY_XO_HZ",
    "CROSSOVER_TYPES",
    "DELAYS_MS",
    "WOOFER_POLARITY",
    "SCORE_BAND_HZ",
    "INSTALLED_REPORT_BAND_HZ",
    "EQ_LIMIT_DB",
    "NBD_WEIGHTS",
    "PIR_WEIGHTS",
    "HORN_TAG",
    "WOOFER_TAG",
    "PORT_TAG",
    "SpeakerScoreError",
    "UnsupportedCurve",
    "SpeakerCurves",
    "CrossoverChoice",
    "ObservationSet",
    "SpeakerScore",
    "curves_from_total",
    "equalise_curves",
    "l_spk_from_curves",
    "phase_delay_tau",
    "score_case",
    "delay_sweep",
    "find_cases",
    "resolve_horn_response",
]

SPEAKER_SCORE_ID = "speaker_l_spk_v2"
LEGACY_SCORE_ID = "speaker_l_spk_v1"
SCORE_DELAY_RULE_V2 = "v2_phase_unwrap"
SCORE_DELAY_RULE_V1 = "v1_search"

#: Candidate crossovers of the search (section 3.2 item 5).
XO_FREQS_HZ: tuple[float, ...] = (800.0, 900.0, 1000.0, 1100.0, 1200.0)
#: Report-only crossover; never selected.
REPORT_ONLY_XO_HZ = 700.0
CROSSOVER_TYPES: tuple[str, ...] = ("LR2", "LR4", "LR8")
#: Free-delay diagnostic grid only (owner amendment 2026-12-11: never selected).
DELAYS_MS: tuple[float, ...] = (-0.25, 0.0, 0.25)

#: Owner amendment 2026-12-11 (plan 3.2-3.3): the horn delay is set so the unfiltered
#: installed horn and woofer pressures are in phase on-axis at fc, choosing the cycle nearest
#: the group-delay difference fitted over this band.  No free delay in the fitness.
IN_PHASE_FIT_BAND_HZ: tuple[float, float] = (600.0, 1600.0)

#: Woofer polarity per slope, verified numerically: only these signs make the LR sum all-pass
#: for the stored (identical-channel) case.  LR2: lp - hp; LR4/LR8: lp + hp.
WOOFER_POLARITY: dict[str, float] = {"LR2": -1.0, "LR4": 1.0, "LR8": 1.0}

SCORE_BAND_HZ = (300.0, 8000.0)
#: Report-only band with no standalone splice (the installed solve stops at 4031.747 Hz).
INSTALLED_REPORT_BAND_HZ = (300.0, 4000.0)

EQ_LIMIT_DB = 6.0
EQ_SMOOTHING_FRACTION = 0.5

#: Olive's coefficients in loss form (section 3.2 item 4).  ``R_PIR`` replaces his r^2
#: smoothness term; the original r^2 is reported as ``sm_r2_olive`` and is NOT in L_spk.
NBD_WEIGHTS = {"nbd_on": 2.49, "nbd_pir": 2.99, "r_pir": 2.32}
PIR_WEIGHTS = (0.12, 0.44, 0.44)

NBD_POINTS_PER_BAND = 10
NBD_BAND_FRACTION = 0.5

HORN_TAG = 2
WOOFER_TAG = 3
PORT_TAG = 4                      # present in the stored solve; excluded by decision

_SPL_REFERENCE_PA = 20.0e-6
_REPO_ROOT = Path(__file__).resolve().parents[2]
_PLANE_TOL = 1.0e-9

_CURVE_FIELDS = ("on_axis", "listening_window", "early_reflections", "sound_power", "in_room")


class SpeakerScoreError(ValueError):
    """The case cannot be scored for a stated reason (never a silent fallback)."""


class UnsupportedCurve(SpeakerScoreError):
    """A curve, normalisation or splice is unsupported by the stored data."""


@dataclass(frozen=True)
class SpeakerCurves:
    """CEA-2034-style curves in dB SPL (absolute, after the crossover normalisation)."""

    on_axis: np.ndarray
    listening_window: np.ndarray
    early_reflections: np.ndarray
    sound_power: np.ndarray
    in_room: np.ndarray

    def items(self) -> tuple[tuple[str, np.ndarray], ...]:
        return tuple((name, getattr(self, name)) for name in _CURVE_FIELDS)

    def shifted(self, gain_db: np.ndarray) -> "SpeakerCurves":
        return SpeakerCurves(*(getattr(self, name) + gain_db for name in _CURVE_FIELDS))


@dataclass(frozen=True)
class ObservationSet:
    """One shared observation set, split into its two cuts and the 3-D balloon.

    ``dirs`` is ``(nobs, 3)`` unit vectors; the three index arrays point into it.  The balloon
    weights are normalised solid-angle quadrature weights (they sum to 1).
    """

    dirs: np.ndarray
    horizontal: np.ndarray
    vertical: np.ndarray
    balloon: np.ndarray
    balloon_weights: np.ndarray
    balloon_grid: tuple[int, int] | None = None

    @classmethod
    def from_parts(
        cls,
        h_dirs: np.ndarray,
        v_dirs: np.ndarray,
        balloon_dirs: np.ndarray,
        *,
        balloon_layout: str | None = None,
    ) -> "ObservationSet":
        """Build the set from the two cut direction arrays and the stored balloon directions.

        The balloon must be a uniform theta-major grid whose declared layout says
        theta 0..180 from +Z, phi 0..360 from +X toward +Y and NOT equal-area; anything else
        raises :class:`UnsupportedCurve` instead of guessing weights.
        """
        h = _unit_dirs(h_dirs, "horizontal")
        v = _unit_dirs(v_dirs, "vertical")
        b = _unit_dirs(balloon_dirs, "balloon")
        if np.max(np.abs(h[:, 1])) > 1.0e-6:
            raise UnsupportedCurve("horizontal cut directions are not in the y=0 plane")
        if np.max(np.abs(v[:, 0])) > 1.0e-6:
            raise UnsupportedCurve("vertical cut directions are not in the x=0 plane")
        n_t, n_p = _balloon_grid(b, balloon_layout)
        weights = sphere_weights((n_t, n_p))
        n_h, n_v, n_b = h.shape[0], v.shape[0], b.shape[0]
        return cls(
            dirs=np.vstack([h, v, b]),
            horizontal=np.arange(n_h),
            vertical=np.arange(n_h, n_h + n_v),
            balloon=np.arange(n_h + n_v, n_h + n_v + n_b),
            balloon_weights=np.asarray(weights, dtype=float),
            balloon_grid=(n_t, n_p),
        )

    @classmethod
    def from_dirs(cls, dirs: np.ndarray) -> "ObservationSet":
        """Fallback for a bare direction array: classify the two planes geometrically.

        Samples on either cut plane are assigned to that cut; every other sample is treated as
        the 3-D balloon with ``sin(theta)`` weights.  This is exact for a full uniform balloon,
        but it cannot recover balloon samples that happen to lie in a cut plane, so
        :meth:`from_parts` is the supported path for scoring.
        """
        d = _unit_dirs(dirs, "observation")
        h_mask = np.abs(d[:, 1]) <= _PLANE_TOL
        v_mask = np.abs(d[:, 0]) <= _PLANE_TOL
        b_mask = ~(h_mask | v_mask)
        if not b_mask.any():
            raise UnsupportedCurve("no off-plane samples: the 3-D sound power is unsupported")
        theta = np.arccos(np.clip(d[b_mask, 2], -1.0, 1.0))
        w = np.sin(theta)
        if not np.isfinite(w).all() or float(w.sum()) <= 0.0:
            raise UnsupportedCurve("balloon sin(theta) weights are empty")
        return cls(
            dirs=d,
            horizontal=np.flatnonzero(h_mask),
            vertical=np.flatnonzero(v_mask),
            balloon=np.flatnonzero(b_mask),
            balloon_weights=w / w.sum(),
            balloon_grid=None,
        )


@dataclass(frozen=True)
class CrossoverChoice:
    """The selected DSP point (the pinned field names S3 imports).

    Two delay rules exist.  v2 (default, owner amendment 2026-12-11) derives
    ``relative_delay_ms`` from the two drivers' unfiltered on-axis phase difference: no search.
    ``tau_fit_ms``, ``phase_sample_hz`` and ``tau_cycle_n`` record that derivation.  The v1
    historical definition (``delay_rule='v1_search'``) searched nominal 0.0 ± 0.25 ms and uses
    ``delay_centre_ms`` / ``delay_offset_ms``; those fields are zero/legacy under v2.
    """

    xo_hz: float
    crossover_type: str
    relative_delay_ms: float
    polarity_woofer: float
    delay_centre_ms: float = 0.0
    delay_offset_ms: float = 0.0
    delay_rule: str = SCORE_DELAY_RULE_V2
    tau_fit_ms: float | None = None
    phase_sample_hz: float | None = None
    tau_cycle_n: int | None = None


@dataclass
class SpeakerScore:
    """One scored case.  ``terms`` carries the score terms; ``diagnostics`` the evidence."""

    freqs_hz: np.ndarray
    curves: SpeakerCurves
    choice: CrossoverChoice
    l_spk: float
    terms: dict
    runner_up: dict | None
    at_700: dict | None
    diagnostics: dict


# --------------------------------------------------------------------------- small helpers

def _unit_dirs(dirs, name: str) -> np.ndarray:
    d = np.asarray(dirs, dtype=float)
    if d.ndim != 2 or d.shape[1] != 3 or d.shape[0] == 0:
        raise UnsupportedCurve(f"{name} directions must be (n, 3), got {d.shape}")
    if not np.all(np.isfinite(d)):
        raise UnsupportedCurve(f"{name} directions contain non-finite values")
    norm = np.linalg.norm(d, axis=1, keepdims=True)
    if np.any(norm <= 0.0):
        raise UnsupportedCurve(f"{name} directions contain a zero vector")
    return d / norm


def _balloon_grid(dirs: np.ndarray, layout: str | None) -> tuple[int, int]:
    """Infer and verify the uniform theta-major balloon grid; weights need it."""
    text = "" if layout is None else str(layout).lower()
    if "theta-major" not in text or "not equal-area" not in text or "sin(theta)" not in text:
        raise UnsupportedCurve(
            "balloon layout is not the declared theta-major / not-equal-area / sin(theta) "
            f"convention: {layout!r}")
    theta = np.arccos(np.clip(dirs[:, 2], -1.0, 1.0))
    n_b = theta.size
    unique = np.unique(np.round(theta, 9))
    n_t = int(unique.size)
    if n_t < 3 or n_b % n_t:
        raise UnsupportedCurve(f"balloon directions ({n_b}) are not a uniform theta-major grid")
    n_p = n_b // n_t
    expected = np.repeat(np.linspace(0.0, np.pi, n_t), n_p)
    if float(np.max(np.abs(theta - expected))) > 1.0e-6:
        raise UnsupportedCurve(
            "balloon theta values are not a uniform 0..180 deg grid (theta-major)")
    return n_t, n_p


def _freqs(freqs_hz) -> np.ndarray:
    f = np.asarray(freqs_hz, dtype=float)
    if f.ndim != 1 or f.size < 2:
        raise SpeakerScoreError(f"freqs_hz must be 1-D with >= 2 samples, got {f.shape}")
    if not np.all(np.isfinite(f)) or np.any(f <= 0.0):
        raise SpeakerScoreError("freqs_hz must be finite and positive")
    if np.any(np.diff(f) <= 0.0):
        raise SpeakerScoreError("freqs_hz must be strictly ascending")
    return f


def _check_on_axis_planes(plane_0: np.ndarray, plane_1: np.ndarray, label: str) -> None:
    """The 0 deg sample lies in both cuts; unequal values mean the plane order is unproven."""
    a = np.asarray(plane_0)
    b = np.asarray(plane_1)
    if a.shape != b.shape:
        raise UnsupportedCurve(f"{label}: H/V plane shapes differ: {a.shape} vs {b.shape}")
    scale = max(float(np.max(np.abs(a))), 1.0e-30)
    if float(np.max(np.abs(a - b))) > 1.0e-6 * scale:
        raise UnsupportedCurve(
            f"{label}: the 0 deg horizontal and vertical samples differ; the stored plane "
            "order (horizontal, vertical) is not proven")


def _as_curves(curves) -> SpeakerCurves:
    if isinstance(curves, SpeakerCurves):
        return curves
    if isinstance(curves, Mapping):
        missing = [name for name in _CURVE_FIELDS if name not in curves]
        if missing:
            raise SpeakerScoreError(f"curves mapping is missing {missing}")
        return SpeakerCurves(*(np.asarray(curves[name], dtype=float) for name in _CURVE_FIELDS))
    try:
        return SpeakerCurves(*(np.asarray(getattr(curves, name), dtype=float)
                               for name in _CURVE_FIELDS))
    except AttributeError as exc:
        raise SpeakerScoreError(f"curves object lacks one of {_CURVE_FIELDS}") from exc


def _energy_mean_db(values: Sequence[np.ndarray], axis: int = 0) -> np.ndarray:
    power = np.vstack([10.0 ** (np.asarray(v, dtype=float) / 10.0) for v in values])
    return 10.0 * np.log10(np.mean(power, axis=axis))


def _weighted_energy_sum_db(values: Sequence[np.ndarray], weights: Sequence[float]) -> np.ndarray:
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    power = np.vstack([10.0 ** (np.asarray(v, dtype=float) / 10.0) for v in values])
    return 10.0 * np.log10(np.sum(power * w[:, None], axis=0))


class _PlaneSampler:
    """A dB curve on one great circle, deduplicated and interpolated linearly in angle."""

    def __init__(self, angles_deg: np.ndarray, db: np.ndarray):
        a = np.asarray(angles_deg, dtype=float)
        s = np.asarray(db, dtype=float)
        if a.ndim != 1 or s.ndim != 2 or s.shape[1] != a.size:
            raise UnsupportedCurve(f"plane sampler shape mismatch: {a.shape} vs {s.shape}")
        order = np.argsort(a, kind="stable")
        a = a[order]
        s = s[:, order]
        breaks = np.r_[True, np.diff(a) > _PLANE_TOL]
        starts = np.flatnonzero(breaks)
        power = 10.0 ** (s / 10.0)
        sums = np.add.reduceat(power, starts, axis=1)
        counts = np.diff(np.r_[starts, power.shape[1]])
        self.angles = a[starts]
        self.db = 10.0 * np.log10(sums / counts[None, :])
        self.n_freq = s.shape[0]

    def at(self, target_deg: float) -> np.ndarray:
        t = float(target_deg)
        if t < self.angles[0] - 1.0e-6 or t > self.angles[-1] + 1.0e-6:
            raise UnsupportedCurve(
                f"angle {t:g} deg is outside the plane support "
                f"[{self.angles[0]:g}, {self.angles[-1]:g}]")
        t = min(max(t, float(self.angles[0])), float(self.angles[-1]))
        return np.asarray([np.interp(t, self.angles, row) for row in self.db], dtype=float)


def _plane_angles(dirs: np.ndarray, plane: str) -> np.ndarray:
    if plane == "h":
        return np.degrees(np.arctan2(dirs[:, 0], dirs[:, 2]))
    return np.degrees(np.arctan2(dirs[:, 1], dirs[:, 2]))


# --------------------------------------------------------------------------- curves

def curves_from_total(p_total, dirs, freqs_hz) -> SpeakerCurves:
    """CEA-2034-style curves from one complex total pressure and its observation set.

    ``dirs`` is an :class:`ObservationSet` (the supported path) or a bare ``(nobs, 3)`` array
    (planes classified geometrically, see :meth:`ObservationSet.from_dirs`).  ``p_total`` is
    ``(nf, nobs)`` complex, Pa per the declared source basis.  Curves are absolute dB SPL.
    """
    obs = dirs if isinstance(dirs, ObservationSet) else ObservationSet.from_dirs(dirs)
    f = _freqs(freqs_hz)
    p = np.asarray(p_total)
    if p.ndim != 2 or p.shape[0] != f.size or p.shape[1] != obs.dirs.shape[0]:
        raise UnsupportedCurve(
            f"p_total {p.shape} does not match {f.size} frequencies and "
            f"{obs.dirs.shape[0]} observation directions")
    if not np.all(np.isfinite(p)):
        raise UnsupportedCurve("p_total contains non-finite values")
    db = 20.0 * np.log10(np.maximum(np.abs(p) / _SPL_REFERENCE_PA, 1.0e-30))

    h_indices = np.union1d(
        obs.horizontal,
        obs.balloon[np.abs(obs.dirs[obs.balloon, 1]) <= _PLANE_TOL])
    v_indices = np.union1d(
        obs.vertical,
        obs.balloon[np.abs(obs.dirs[obs.balloon, 0]) <= _PLANE_TOL])
    h = _PlaneSampler(_plane_angles(obs.dirs[h_indices], "h"), db[:, h_indices])
    v = _PlaneSampler(_plane_angles(obs.dirs[v_indices], "v"), db[:, v_indices])

    axis_mask = (np.abs(obs.dirs[:, 0]) <= _PLANE_TOL) & (np.abs(obs.dirs[:, 1]) <= _PLANE_TOL) \
        & (obs.dirs[:, 2] >= 1.0 - _PLANE_TOL)
    if not axis_mask.any():
        raise UnsupportedCurve("observation set has no +Z on-axis sample")
    on_axis = _energy_mean_db([db[:, j] for j in np.flatnonzero(axis_mask)])

    # spinorama.py's listening window: H +-10/20/30 and V -10/0/+10 (9 curves; the 0 deg
    # direction is V's 0 sample, which equals H's 0 sample in the stored field).
    listening = _energy_mean_db([
        h.at(-30.0), h.at(-20.0), h.at(-10.0), h.at(10.0), h.at(20.0), h.at(30.0),
        v.at(-10.0), v.at(0.0), v.at(10.0),
    ])

    floor = _energy_mean_db([v.at(-40.0), v.at(-30.0), v.at(-20.0)])
    ceiling = _energy_mean_db([v.at(40.0), v.at(50.0), v.at(60.0)])
    front = _energy_mean_db([
        h.at(-30.0), h.at(-20.0), h.at(-10.0), h.at(0.0),
        h.at(10.0), h.at(20.0), h.at(30.0),
    ])
    side = _energy_mean_db([h.at(float(a)) for a in (-80, -70, -60, -50, -40, 40, 50, 60, 70, 80)])
    rear = _energy_mean_db([h.at(float(a)) for a in (
        -170, -160, -150, -140, -130, -120, -110, -100, -90,
        90, 100, 110, 120, 130, 140, 150, 160, 170, 180,
    )])
    early = _energy_mean_db([floor, ceiling, front, side, rear])

    balloon_db = db[:, obs.balloon]
    w = np.asarray(obs.balloon_weights, dtype=float)
    if w.size != balloon_db.shape[1] or not np.all(np.isfinite(w)):
        raise UnsupportedCurve("balloon weights do not match the balloon samples")
    sound_power = 10.0 * np.log10(np.sum(10.0 ** (balloon_db / 10.0) * w[None, :], axis=1))

    in_room = _weighted_energy_sum_db([listening, early, sound_power], PIR_WEIGHTS)
    return SpeakerCurves(
        on_axis=on_axis, listening_window=listening, early_reflections=early,
        sound_power=sound_power, in_room=in_room,
    )


# --------------------------------------------------------------------------- EQ and loss

def equalise_curves(curves, freqs_hz) -> tuple[np.ndarray, SpeakerCurves]:
    """Return ``(eq_gain_db, equalised_curves)`` for the one common EQ.

    The gain curve is ``clip(mean(smoothed LW) - smoothed LW, -6, +6)`` dB over 300-8000 Hz,
    with ``smoothed`` the 1/2-octave power smoothing of :func:`meh.dsp.smooth_oct`.  All five
    curves get the identical gain array.
    """
    c = _as_curves(curves)
    f = _freqs(freqs_hz)
    for name, values in c.items():
        if values.shape != f.shape:
            raise SpeakerScoreError(f"curve {name!r} shape {values.shape} != freqs {f.shape}")
        if not np.all(np.isfinite(values)):
            raise SpeakerScoreError(f"curve {name!r} contains non-finite values")
    smoothed = meh_dsp.smooth_oct(f, c.listening_window, EQ_SMOOTHING_FRACTION)
    band = ((f >= SCORE_BAND_HZ[0]) & (f <= SCORE_BAND_HZ[1]) & np.isfinite(smoothed))
    if not band.any():
        raise UnsupportedCurve("the listening window has no finite sample in 300-8000 Hz")
    target = float(np.mean(smoothed[band]))
    finite = np.isfinite(smoothed)
    eq = np.zeros_like(f)
    eq[finite] = np.clip(target - smoothed[finite], -EQ_LIMIT_DB, EQ_LIMIT_DB)
    return eq, c.shifted(eq)


def _band_edges(lo: float, hi: float) -> list[tuple[float, float]]:
    edges = [float(lo)]
    ratio = 2.0 ** NBD_BAND_FRACTION
    while edges[-1] * ratio < hi:
        edges.append(edges[-1] * ratio)
    edges.append(float(hi))
    return list(zip(edges[:-1], edges[1:]))


def _band_samples(freqs: np.ndarray, db: np.ndarray, band: tuple[float, float]):
    lo, hi = float(band[0]), float(band[1])
    if freqs[0] > lo * (1.0 + 1.0e-9) or freqs[-1] < hi * (1.0 - 1.0e-9):
        raise UnsupportedCurve(
            f"curve support [{freqs[0]:g}, {freqs[-1]:g}] Hz does not cover the band "
            f"[{lo:g}, {hi:g}] Hz")
    bands = _band_edges(lo, hi)
    x = np.log10(freqs)
    out_f = np.empty(len(bands) * NBD_POINTS_PER_BAND, dtype=float)
    out_db = np.empty_like(out_f)
    for i, (a, b) in enumerate(bands):
        fq = np.geomspace(a, b, NBD_POINTS_PER_BAND)
        out_f[i * NBD_POINTS_PER_BAND:(i + 1) * NBD_POINTS_PER_BAND] = fq
        out_db[i * NBD_POINTS_PER_BAND:(i + 1) * NBD_POINTS_PER_BAND] = np.interp(
            np.log10(fq), x, db)
    return out_f, out_db, len(bands)


def _band_deviation_and_line(freqs: np.ndarray, db: np.ndarray, band: tuple[float, float]) -> dict:
    """NBD (mean absolute within-band deviation) and the straight-line fit of the same samples."""
    fq, values, n_bands = _band_samples(freqs, db, band)
    by_band = values.reshape(n_bands, NBD_POINTS_PER_BAND)
    deviations = np.abs(by_band - np.mean(by_band, axis=1, keepdims=True))
    nbd = float(np.mean(np.mean(deviations, axis=1)))

    x = np.log10(fq)
    design = np.column_stack([x, np.ones_like(x)])
    coef, *_ = np.linalg.lstsq(design, values, rcond=None)
    residual = values - design @ coef
    rms = float(np.sqrt(np.mean(residual * residual)))
    ss_res = float(np.sum(residual * residual))
    ss_tot = float(np.sum((values - np.mean(values)) ** 2))
    r2 = 1.0 if ss_tot <= 0.0 else float(1.0 - ss_res / ss_tot)
    return {"nbd": nbd, "rms_db": rms, "r2": r2, "slope_db_per_decade": float(coef[0]),
            "n_bands": int(n_bands)}


def l_spk_from_curves(curves, freqs_hz) -> tuple[float, dict]:
    """Pure loss for one curve set: ``2.49*NBD_ON + 2.99*NBD_PIR + 2.32*R_PIR``.

    The common EQ is computed and applied first.  ``terms`` also carries the Olive r^2 of the
    PIR straight-line fit (``sm_r2_olive``, reported, not scored) and the identical terms over
    the installed-only band (300-4000 Hz, no standalone splice).
    """
    f = _freqs(freqs_hz)
    eq, eq_curves = equalise_curves(curves, f)
    on = _band_deviation_and_line(f, eq_curves.on_axis, SCORE_BAND_HZ)
    pir = _band_deviation_and_line(f, eq_curves.in_room, SCORE_BAND_HZ)
    l_spk = (NBD_WEIGHTS["nbd_on"] * on["nbd"]
             + NBD_WEIGHTS["nbd_pir"] * pir["nbd"]
             + NBD_WEIGHTS["r_pir"] * pir["rms_db"])
    on_i = _band_deviation_and_line(f, eq_curves.on_axis, INSTALLED_REPORT_BAND_HZ)
    pir_i = _band_deviation_and_line(f, eq_curves.in_room, INSTALLED_REPORT_BAND_HZ)
    l_spk_i = (NBD_WEIGHTS["nbd_on"] * on_i["nbd"]
               + NBD_WEIGHTS["nbd_pir"] * pir_i["nbd"]
               + NBD_WEIGHTS["r_pir"] * pir_i["rms_db"])
    _, eq_at_bands, _ = _band_samples(f, eq, SCORE_BAND_HZ)
    terms = {
        "score_id": SPEAKER_SCORE_ID,
        "l_spk": float(l_spk),
        "l_spk_is_band_limited_adaptation": True,
        "not_a_published_preference_rating": True,
        "band_hz": list(SCORE_BAND_HZ),
        "weights": dict(NBD_WEIGHTS),
        "nbd_on": on["nbd"],
        "nbd_pir": pir["nbd"],
        "r_pir": pir["rms_db"],
        "sm_r2_olive": pir["r2"],
        "pir_slope_db_per_decade": pir["slope_db_per_decade"],
        "n_bands": pir["n_bands"],
        "eq_gain_db": eq,
        "eq_max_abs_db": float(np.max(np.abs(eq))),
        "eq_clipped_fraction": float(np.mean(np.abs(eq_at_bands) >= EQ_LIMIT_DB - 1.0e-12)),
        "l_spk_installed_only": float(l_spk_i),
        "installed_band_hz": list(INSTALLED_REPORT_BAND_HZ),
        "nbd_on_installed_only": on_i["nbd"],
        "nbd_pir_installed_only": pir_i["nbd"],
        "r_pir_installed_only": pir_i["rms_db"],
        "sm_r2_olive_installed_only": pir_i["r2"],
    }
    return float(l_spk), terms


# --------------------------------------------------------------------------- stored-case IO

def find_cases(root="system_runs") -> list[Path]:
    """Every solved ``case.json`` with ``fields.npz`` under ``root`` (sorted, deterministic)."""
    base = Path(root)
    if not base.exists():
        return []
    out: list[Path] = []
    for case_json in sorted(base.rglob("case.json")):
        case_dir = case_json.parent
        try:
            case = json.loads(case_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if str(case.get("status")) != "solved":
            continue
        if not (case_dir / "fields.npz").is_file():
            continue
        out.append(case_dir)
    return out


def _favorites() -> dict[str, dict]:
    path = _REPO_ROOT / "docs" / "favorites" / "FAVORITES.yaml"
    try:
        import yaml
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    out: dict[str, dict] = {}
    for entry in payload.get("favorites", []) or []:
        digest = entry.get("design_hash")
        if digest:
            out[str(digest)] = entry
    return out


def _run_dirs(case: Mapping[str, Any], favorites: Mapping[str, dict]) -> list[Path]:
    runs: list[Path] = []
    for key in ("leader_run", "run", "run_dir"):
        value = case.get(key)
        if isinstance(value, str) and value.strip():
            runs.append(_REPO_ROOT / "runs" / value.strip())
    fav = favorites.get(str(case.get("design_hash", "")))
    if fav:
        for tier in ("screen", "verify"):
            run_dir = ((fav.get("runs") or {}).get(tier) or {}).get("run_dir")
            if isinstance(run_dir, str) and run_dir.strip():
                runs.append(_REPO_ROOT / run_dir.strip())
    unique: list[Path] = []
    for run in runs:
        if run not in unique:
            unique.append(run)
    return unique


def _complete(design_dir: Path) -> bool:
    return (design_dir / "response.npz").is_file() and (design_dir / "metrics.json").is_file()


def resolve_horn_response(case: Mapping[str, Any]) -> tuple[Path, str]:
    """Find the standalone horn response directory for ``case``.

    Order (pinned): the case's own run record (``leader_run`` / ``run`` / ``run_dir``; for
    favourites the FAVORITES ``runs.<tier>.run_dir``), then ``<run>/verify/designs/<hash>``,
    then ``<run>/designs/<hash>``; finally the newest complete pair under
    ``runs/*/(verify/)designs/<hash>``.  The newest pair is the highest run-name timestamp,
    preferring ``verify`` within the same run.  Returns ``(design_dir, source_tag)``.
    """
    digest = str(case.get("design_hash", ""))
    if not digest:
        raise UnsupportedCurve("case.json has no design_hash")
    favorites = _favorites()
    for run in _run_dirs(case, favorites):
        for sub, tag in (("verify/designs", "run_verify"), ("designs", "run_designs")):
            design_dir = run / sub / digest
            if _complete(design_dir):
                return design_dir, tag
    candidates = [p for p in _REPO_ROOT.glob(f"runs/*/designs/{digest}") if _complete(p)]
    candidates += [p for p in _REPO_ROOT.glob(f"runs/*/verify/designs/{digest}") if _complete(p)]
    if not candidates:
        raise UnsupportedCurve(
            f"no standalone horn response (response.npz + metrics.json) for design {digest}")
    def _key(path: Path) -> tuple[str, int]:
        try:
            parts = path.relative_to(_REPO_ROOT).parts
        except ValueError:
            parts = path.parts
        run = parts[1] if len(parts) > 1 and parts[0] == "runs" else str(path.parents[1].name)
        return (run, 1 if "verify" in parts else 0)
    best = max(candidates, key=_key)
    return best, "glob_newest"


def _load_standalone(design_dir: Path, case: Mapping[str, Any]) -> dict:
    path = design_dir / "response.npz"
    with np.load(path) as z:
        required = ("freqs_hz", "h_angles_deg", "v_angles_deg", "p_h", "p_v",
                    "p_balloon", "balloon_dirs", "spl_h_db", "spl_v_db", "z_throat")
        missing = [key for key in required if key not in z.files]
        if missing:
            raise UnsupportedCurve(f"{path}: standalone response lacks {missing}")
        data = {key: z[key] for key in required if key != "meta"}
        meta_raw = z["meta"] if "meta" in z.files else None
    meta: dict = {}
    if meta_raw is not None:
        try:
            text = meta_raw.item() if hasattr(meta_raw, "item") else str(meta_raw)
            meta = json.loads(text)
        except (ValueError, TypeError):
            meta = {}
    solver_meta = dict(case.get("solver_meta") or {})
    case_layout = solver_meta.get("balloon_layout")
    stand_layout = meta.get("balloon_layout")
    if not stand_layout:
        raise UnsupportedCurve(f"{path}: no balloon_layout in the standalone solver meta")
    if case_layout and str(stand_layout) != str(case_layout):
        raise UnsupportedCurve(
            f"{path}: standalone balloon_layout differs from the installed case: "
            f"{stand_layout!r} vs {case_layout!r}")
    stand_angle = str(meta.get("angle_convention", ""))
    if "-90..+90" not in stand_angle:
        raise UnsupportedCurve(
            f"{path}: standalone angle_convention is not the ascending -90..+90 cut convention")
    distance = float(case["distance_m"])
    stand_distance = meta.get("distance_m")
    if stand_distance is not None and abs(float(stand_distance) - distance) > 1.0e-9:
        raise UnsupportedCurve(
            f"{path}: standalone observation distance {stand_distance} m differs from the "
            f"installed case's {distance} m; the levels are not one shared frame")
    data["meta"] = meta
    return data


def _load_case(case_dir: Path) -> tuple[dict, dict, dict, float]:
    case_dir = Path(case_dir)
    case_json = case_dir / "case.json"
    fields_path = case_dir / "fields.npz"
    if not case_json.is_file() or not fields_path.is_file():
        raise SpeakerScoreError(f"{case_dir}: case.json and fields.npz are both required")
    case = json.loads(case_json.read_text(encoding="utf-8"))
    if str(case.get("status")) != "solved":
        raise SpeakerScoreError(f"{case_dir}: status is {case.get('status')!r}, not solved")
    with np.load(fields_path) as z:
        data = {key: z[key] for key in z.files}
    return case, data, fields_path


def _validate_installed(data: Mapping[str, np.ndarray], case: Mapping[str, Any]) -> dict:
    required = ("freqs_hz", "angles_deg", "channel_tags", "pressure", "balloon_dirs",
                "balloon_pressure", "impedance")
    missing = [key for key in required if key not in data]
    if missing:
        raise UnsupportedCurve(f"fields.npz lacks {missing}")
    freqs = _freqs(data["freqs_hz"])
    angles = np.asarray(data["angles_deg"], dtype=float)
    if angles.ndim != 1 or angles.size < 3 or np.any(np.diff(angles) <= 0.0):
        raise UnsupportedCurve("angles_deg must be a strictly ascending 1-D grid")
    if not np.any(np.abs(angles) <= 1.0e-9):
        raise UnsupportedCurve("angles_deg has no 0 deg sample")
    pressure = np.asarray(data["pressure"])
    balloon = np.asarray(data["balloon_pressure"])
    dirs = np.asarray(data["balloon_dirs"], dtype=float)
    tags = [int(t) for t in np.asarray(data["channel_tags"]).ravel()]
    if pressure.ndim != 4 or pressure.shape[2] != 2:
        raise UnsupportedCurve(f"pressure must be (nf, ntags, 2, nangles), got {pressure.shape}")
    if balloon.ndim != 3 or balloon.shape[1] != pressure.shape[1]:
        raise UnsupportedCurve(f"balloon_pressure shape {balloon.shape} does not match pressure")
    if pressure.shape[0] != freqs.size or balloon.shape[0] != freqs.size:
        raise UnsupportedCurve("pressure/balloon frequency axis does not match freqs_hz")
    if pressure.shape[3] != angles.size:
        raise UnsupportedCurve("pressure angle axis does not match angles_deg")
    if HORN_TAG not in tags or WOOFER_TAG not in tags:
        raise UnsupportedCurve(f"channel_tags {tags} lack horn {HORN_TAG} and woofer {WOOFER_TAG}")
    solver_meta = dict(case.get("solver_meta") or {})
    convention = str(solver_meta.get("angle_convention", ""))
    if "horizontal" not in convention or "vertical" not in convention:
        raise UnsupportedCurve("solver_meta.angle_convention does not declare the H/V planes")
    layout = solver_meta.get("balloon_layout")
    obs = ObservationSet.from_parts(
        np.column_stack([np.sin(np.radians(angles)), np.zeros_like(angles),
                         np.cos(np.radians(angles))]),
        np.column_stack([np.zeros_like(angles), np.sin(np.radians(angles)),
                         np.cos(np.radians(angles))]),
        dirs,
        balloon_layout=layout,
    )
    i0 = int(np.argmin(np.abs(angles)))
    idx_horn = tags.index(HORN_TAG)
    idx_woofer = tags.index(WOOFER_TAG)
    for idx, tag in ((idx_horn, HORN_TAG), (idx_woofer, WOOFER_TAG)):
        _check_on_axis_planes(pressure[:, idx, 0, i0], pressure[:, idx, 1, i0],
                              f"installed tag {tag}")
    p_horn = np.concatenate([pressure[:, idx_horn, 0, :], pressure[:, idx_horn, 1, :],
                             balloon[:, idx_horn, :]], axis=1)
    p_woofer = np.concatenate([pressure[:, idx_woofer, 0, :], pressure[:, idx_woofer, 1, :],
                               balloon[:, idx_woofer, :]], axis=1)
    return {
        "freqs": freqs, "angles": angles, "obs": obs, "i0": i0,
        "idx_horn": idx_horn, "idx_woofer": idx_woofer,
        "pressure": pressure, "tags": tags,
        "impedance": np.asarray(data["impedance"]),
        "p_horn": p_horn.astype(np.complex128), "p_woofer": p_woofer.astype(np.complex128),
        "balloon_grid": obs.balloon_grid,
        "layout": layout,
    }


def _basis(case: Mapping[str, Any]) -> contracts.SourceBasis:
    origin = case.get("frame_origin_m")
    if origin is None or len(origin) != 3:
        raise UnsupportedCurve("case.json has no frame_origin_m; the shared frame is not declared")
    distance = case.get("distance_m")
    if distance is None:
        raise UnsupportedCurve("case.json has no distance_m")
    mesh = case.get("mesh") or {}
    geometry = mesh.get("sha256") or mesh.get("mesh_sha256")
    if not geometry:
        geometry = contracts.domain_sha16("speaker.assembly", {
            "frame_origin_m": [float(v) for v in origin],
            "box": case.get("box"),
            "design_hash": case.get("design_hash"),
        })
    return contracts.SourceBasis(
        per_input="normal_velocity_mps",
        distance_m=float(distance),
        origin_xyz_m=tuple(float(v) for v in origin),
        angular_frame="cartesian_dirs",
        source_geometry_hash=str(geometry),
    )


# --------------------------------------------------------------------------- scoring

def _level_at_fc(p: np.ndarray, freqs: np.ndarray, fc: float, i0: int) -> tuple[float, float]:
    idx = int(np.argmin(np.abs(freqs - fc)))
    magnitude = float(np.abs(p[idx, i0]))
    if not math.isfinite(magnitude) or magnitude <= 0.0:
        raise UnsupportedCurve(f"on-axis magnitude at {freqs[idx]:g} Hz is not usable")
    return 1.0 / magnitude, float(freqs[idx])


def _evaluate_point(
    *,
    point: contracts.DspPoint,
    response: contracts.SystemResponse,
    inst: Mapping[str, Any],
    obs_hi: ObservationSet | None,
    stand: Mapping[str, Any] | None,
    level_horn: float,
    level_woofer: float,
    seam_idx: int,
    score_id: str = SPEAKER_SCORE_ID,
) -> tuple[float, dict, SpeakerCurves, np.ndarray, dict]:
    """One DSP point: install sum, high-band splice, EQ, L_spk.  Returns the scored curves."""
    bank = dsp.filter_bank(point, inst["freqs"])
    levels = {"horn": float(level_horn), "woofer": float(level_woofer)}
    summed = combine.combine(response, bank, levels)
    curves_inst = curves_from_total(summed.p_total, inst["obs"], inst["freqs"])

    if stand is None:
        raise UnsupportedCurve("the standalone horn response is required for the >4 kHz splice")
    sf = stand["freqs"]
    hi_mask = sf > inst["freqs"][seam_idx]
    if not hi_mask.any():
        raise UnsupportedCurve(
            f"standalone response max {sf[-1]:g} Hz is not above the installed seam "
            f"{inst['freqs'][seam_idx]:g} Hz")
    bank_hi = dsp.filter_bank(point, sf)
    p_hi = stand["p_obs"] * bank_hi["horn"][:, None] * float(level_horn)
    curves_hi = curves_from_total(p_hi, obs_hi, sf)
    j0 = int(np.flatnonzero(hi_mask)[0])

    seam_angle = inst["angles"][inst["i0"]]
    p_horn_seam = (inst["pressure"][seam_idx, inst["idx_horn"], 0, inst["i0"]]
                   * bank["horn"][seam_idx] * float(level_horn))
    seam_db = 20.0 * np.log10(max(float(np.abs(p_horn_seam)), 1.0e-30) / _SPL_REFERENCE_PA)
    delta_db = seam_db - float(curves_hi.on_axis[j0])
    curves = SpeakerCurves(*[
        np.concatenate([getattr(curves_inst, name), getattr(curves_hi, name)[hi_mask] + delta_db])
        for name in _CURVE_FIELDS
    ])
    f_out = np.concatenate([inst["freqs"], sf[hi_mask]])
    diag = {
        "splice_seam_hz": float(inst["freqs"][seam_idx]),
        "splice_first_hz": float(sf[j0]),
        "splice_solve_delta_db": float(delta_db),
        "n_high_freqs": int(np.count_nonzero(hi_mask)),
        "high_balloon_grid": obs_hi.balloon_grid,
        "seam_normalisation_angle_deg": float(seam_angle),
    }
    l_spk, terms = l_spk_from_curves(curves, f_out)
    terms["score_id"] = str(score_id)
    return l_spk, terms, curves, f_out, diag


def _point(choice: CrossoverChoice) -> contracts.DspPoint:
    return contracts.DspPoint(
        crossover_type=choice.crossover_type,
        xo_hz=choice.xo_hz,
        gain_db_woofer=0.0,
        gain_db_horn=0.0,
        relative_delay_ms=choice.relative_delay_ms,
        polarity_woofer=choice.polarity_woofer,
        peq_bands_woofer=(),
    )


def _installed_system_facts(inst: Mapping[str, Any], p_total: np.ndarray,
                            choice: CrossoverChoice) -> dict:
    """Installed -6 dB widths (canonical kernel) and the SYS-18 vertical-dip status.

    Both are magnitude-only readings of the selected total; they are reported next to the
    score and never enter it.  A sparse or high-ripple crossover band makes the SYS-18
    detector return ``SCREEN_ONLY`` (``proves_absence=False``), which is reported as such.
    """
    from hornlab_search.metrics.polar import beamwidth_deg
    from hornlab_search.system.score import flag_off_axis_cancellation

    f = np.asarray(inst["freqs"], dtype=float)
    angles = np.asarray(inst["angles"], dtype=float)
    h_idx = np.asarray(inst["obs"].horizontal)
    v_idx = np.asarray(inst["obs"].vertical)
    db = 20.0 * np.log10(np.maximum(np.abs(p_total) / _SPL_REFERENCE_PA, 1.0e-30))
    band = (f >= 700.0) & (f <= 4000.0)
    widths: dict[str, list[float]] = {}
    censored: dict[str, int] = {}
    for label, indices in (("h", h_idx), ("v", v_idx)):
        values: list[float] = []
        n_censored = 0
        for i in np.flatnonzero(band):
            width, n_crossings = beamwidth_deg(angles, db[i, indices])
            if n_crossings > 0:
                values.append(float(width))
            else:
                n_censored += 1
        widths[label] = values
        censored[label] = n_censored

    def _dir_index(angle_deg: float) -> int:
        return int(np.argmin(np.abs(angles - float(angle_deg))))

    i0 = int(inst["i0"])
    labels = ("v_m40", "v_m10", "v_p10", "v_p40")
    angles_by_label = {"v_m40": -40.0, "v_m10": -10.0, "v_p10": 10.0, "v_p40": 40.0}
    responses = {"on_axis": db[:, h_idx[i0]]}
    for label in labels:
        responses[label] = db[:, v_idx[_dir_index(angles_by_label[label])]]
    dips = flag_off_axis_cancellation(
        responses, on_axis_key="on_axis", off_axis_keys=labels,
        freqs_hz=f, xo_hz=float(choice.xo_hz),
        direction_angles_deg=angles_by_label, max_off_axis_deg=40.0,
    )
    return {
        "installed_beamwidth": {
            "band_hz": [700.0, 4000.0],
            "h_mean_deg": float(np.mean(widths["h"])) if widths["h"] else None,
            "h_n_valid": len(widths["h"]), "h_n_censored": censored["h"],
            "v_mean_deg": float(np.mean(widths["v"])) if widths["v"] else None,
            "v_n_valid": len(widths["v"]), "v_n_censored": censored["v"],
            "kernel": "metrics.polar.beamwidth_deg first/outermost -6 dB, 73-angle cut",
        },
        "crossover_dips": dips,
        "crossover_dips_raw": True,
        "crossover_dips_phase": "magnitude_only_no_phase_claim",
    }


def _driver_spacing_mm(case: Mapping[str, Any]) -> dict:
    """Geometric mouth-centre to cone-centre spacing in the case frame (no phase centre)."""
    translation = case.get("horn_translation_m")
    cone = case.get("cone_center_m")
    if translation is None or cone is None:
        return {"status": "unsupported", "reason": "case.json lacks horn/cone centres"}
    dx = (float(cone[0]) - float(translation[0])) * 1000.0
    dy = (float(cone[1]) - float(translation[1])) * 1000.0
    dz = (float(cone[2]) - float(translation[2])) * 1000.0
    return {
        "status": "computed_from_case_translation",
        "horizontal_mm": dx, "vertical_mm": dy, "axial_mm": dz,
        "mouth_plane_distance_mm": float(math.hypot(dx, dy)),
        "driver_distance_mm": float(math.sqrt(dx * dx + dy * dy + dz * dz)),
        "note": "horn mouth centre = horn_translation (x, y) with the mouth plane at z=0; "
                "axial = cone plane minus throat (the compression driver is at the throat). "
                "Geometric driver positions only; the acoustic phase centre is not modelled",
    }


def phase_delay_tau(freqs_hz, horn_on_axis, woofer_on_axis, fc_hz: float) -> dict:
    """Owner amendment 2026-12-11: the horn delay from the unfiltered on-axis phase difference.

    ``phi(f) = unwrap(arg(W) - arg(H))`` over the installed samples inside
    :data:`IN_PHASE_FIT_BAND_HZ`; a least-squares line gives ``tau_fit = -slope/(2*pi)``
    (seconds; positive = the woofer is later than the horn, so the horn must be delayed).  At
    ``fc`` the on-axis in-phase candidates are ``tau_n = n/fc - phi(fc)/(2*pi*fc)``; the one
    nearest ``tau_fit`` is returned.  ``phi(fc)`` uses the installed grid sample nearest ``fc``
    inside the fit band (recorded as ``sample_hz``); ``fc`` itself is never moved.

    Raises :class:`UnsupportedCurve` when the installed grid has fewer than three samples in
    the fit band: the rule cannot be evaluated there and the case must be listed, never
    guessed.
    """
    f = _freqs(freqs_hz)
    h = np.asarray(horn_on_axis, dtype=np.complex128)
    w = np.asarray(woofer_on_axis, dtype=np.complex128)
    if h.shape != f.shape or w.shape != f.shape:
        raise UnsupportedCurve(
            f"phase rule needs one on-axis sample per frequency: f {f.shape}, "
            f"horn {h.shape}, woofer {w.shape}")
    fc = float(fc_hz)
    if not math.isfinite(fc) or fc <= 0.0:
        raise SpeakerScoreError(f"fc_hz must be finite and > 0, got {fc_hz!r}")
    lo, hi = IN_PHASE_FIT_BAND_HZ
    band = (f >= float(lo)) & (f <= float(hi))
    if int(np.count_nonzero(band)) < 3:
        raise UnsupportedCurve(
            f"the installed grid has {int(np.count_nonzero(band))} samples in "
            f"{lo:g}-{hi:g} Hz; the v2 phase rule needs at least 3 and refuses rather than "
            "guessing")
    phi = np.unwrap(np.angle(w[band]) - np.angle(h[band]))
    slope, intercept = np.polyfit(f[band], phi, 1)
    tau_fit = -float(slope) / (2.0 * np.pi)
    band_indices = np.flatnonzero(band)
    nearest = int(np.argmin(np.abs(f[band_indices] - fc)))
    sample_hz = float(f[band_indices][nearest])
    phi_fc = float(phi[nearest])
    cycle_n = int(round(fc * tau_fit + phi_fc / (2.0 * np.pi)))
    tau = cycle_n / fc - phi_fc / (2.0 * np.pi * fc)
    return {
        "tau_s": float(tau),
        "tau_ms": float(tau * 1000.0),
        "tau_fit_ms": float(tau_fit * 1000.0),
        "sample_hz": sample_hz,
        "cycle_n": cycle_n,
        "phi_at_fc_rad": phi_fc,
        "fit_slope_rad_per_hz": float(slope),
        "fit_intercept_rad": float(intercept),
        "fit_band_hz": [float(lo), float(hi)],
        "n_band_samples": int(np.count_nonzero(band)),
        "cycle_period_ms": float(1000.0 / fc),
    }


def _prepare_case(case_dir, horn_response=None) -> dict:
    """Load one stored case and build the shared observation set and ``SystemResponse``.

    Pure preparation: no candidate is scored, no solver is called.  ``score_case`` and
    :func:`delay_sweep` share this so both use the same normalisation, splice inputs and
    observation set.
    """
    case_dir = Path(case_dir)
    case, data, _ = _load_case(case_dir)
    inst = _validate_installed(data, case)

    if horn_response is None:
        design_dir, source = resolve_horn_response(case)
    else:
        raw = Path(horn_response)
        design_dir, source = (raw.parent if raw.is_file() else raw), "explicit"
    stand_raw = _load_standalone(design_dir, case)
    stand = dict(stand_raw)
    obs_hi = ObservationSet.from_parts(
        np.column_stack([np.sin(np.radians(stand["h_angles_deg"])), np.zeros_like(stand["h_angles_deg"]),
                         np.cos(np.radians(stand["h_angles_deg"]))]),
        np.column_stack([np.zeros_like(stand["v_angles_deg"]), np.sin(np.radians(stand["v_angles_deg"])),
                         np.cos(np.radians(stand["v_angles_deg"]))]),
        stand["balloon_dirs"],
        balloon_layout=stand["meta"].get("balloon_layout"),
    )
    if stand["p_h"].shape[0] != stand["freqs_hz"].size:
        raise UnsupportedCurve("standalone p_h frequency axis does not match freqs_hz")
    h_ang = np.asarray(stand["h_angles_deg"], dtype=float)
    v_ang = np.asarray(stand["v_angles_deg"], dtype=float)
    ih0 = int(np.argmin(np.abs(h_ang)))
    iv0 = int(np.argmin(np.abs(v_ang)))
    if abs(float(h_ang[ih0])) > 1.0e-9 or abs(float(v_ang[iv0])) > 1.0e-9:
        raise UnsupportedCurve("standalone horn cut grids have no exact 0 deg sample")
    _check_on_axis_planes(stand["p_h"][:, ih0], stand["p_v"][:, iv0], "standalone horn")
    stand["freqs"] = _freqs(stand["freqs_hz"])
    stand["p_obs"] = np.concatenate([stand["p_h"], stand["p_v"], stand["p_balloon"]], axis=1)

    basis = _basis(case)
    response = contracts.SystemResponse(
        frequencies_hz=inst["freqs"],
        excitation_names=("horn", "woofer"),
        p_by_excitation={"horn": inst["p_horn"], "woofer": inst["p_woofer"]},
        excitation_bases={"horn": basis, "woofer": basis},
        p_total=None,
        magnitude_screen=None,
        observation_directions=inst["obs"].dirs,
        observation_angles_deg=None,
        fidelity="INSTALLED_EXTERIOR_BEM",
        physics_provenance={
            "case_dir": str(case_dir),
            "design_hash": case.get("design_hash"),
            "horn_tag": HORN_TAG,
            "woofer_tag": WOOFER_TAG,
            "port_tag_excluded": PORT_TAG,
        },
        data_quality={"quality": "COMPLEX", "phase": "complex_per_channel"},
    )
    return {
        "case_dir": case_dir, "case": case, "inst": inst, "stand": stand,
        "obs_hi": obs_hi, "response": response, "design_dir": design_dir, "source": source,
    }


def score_case(case_dir, *, horn_response=None, report_700: bool = True,
               delay_rule: str = SCORE_DELAY_RULE_V2,
               delay_centre_ms: float = 0.0,
               delay_offsets_ms: Sequence[float] = DELAYS_MS) -> SpeakerScore:
    """Score one stored installed solve.

    Default ``delay_rule='v2_phase_unwrap'`` (owner amendment 2026-12-11): the horn delay is
    the on-axis in-phase cycle at ``fc`` nearest the 600-1600 Hz phase-fit group delay.  There
    is **no delay search** in the score: the grid is 5 fc x 3 slopes = 15 points.  The
    ``delay_centre_ms``/``delay_offsets_ms`` arguments belong to the historical v1 definition
    and are refused under v2.

    ``delay_rule='v1_search'`` reproduces the superseded v1 definition (nominal 0.0, searched
    ±0.25 ms residual, 45 points) for the frozen v1 evidence; it is never the default and is
    not produced by the v2 readout.

    ``horn_response`` overrides the standalone horn response directory (or its
    ``response.npz`` path).  ``report_700`` adds the report-only point at 700 Hz under the same
    v2 rule; it is never selectable.
    """
    ctx = _prepare_case(case_dir, horn_response)
    if delay_rule == SCORE_DELAY_RULE_V2:
        if (float(delay_centre_ms) != 0.0
                or tuple(float(value) for value in delay_offsets_ms) != DELAYS_MS):
            raise SpeakerScoreError(
                "the v2 phase rule has no free delay: delay_centre_ms/delay_offsets_ms are "
                "v1-only. Use delay_rule='v1_search' for the historical definition.")
        return _score_v2(ctx, report_700=report_700)
    if delay_rule == SCORE_DELAY_RULE_V1:
        return _score_v1_search(ctx, delay_centre_ms=delay_centre_ms,
                                delay_offsets_ms=delay_offsets_ms, report_700=report_700)
    raise SpeakerScoreError(
        f"unknown delay_rule {delay_rule!r}; expected {SCORE_DELAY_RULE_V2!r} or "
        f"{SCORE_DELAY_RULE_V1!r}")


def _score_v1_search(ctx, *, delay_centre_ms: float, delay_offsets_ms: Sequence[float],
                     report_700: bool) -> SpeakerScore:
    """Historical v1 definition: nominal 0.0 +- searched 0.25 ms residual.  Not the default."""
    case_dir = ctx["case_dir"]
    case = ctx["case"]
    inst = ctx["inst"]
    stand = ctx["stand"]
    obs_hi = ctx["obs_hi"]
    response = ctx["response"]
    design_dir = ctx["design_dir"]
    source = ctx["source"]

    centre = float(delay_centre_ms)
    if not math.isfinite(centre):
        raise SpeakerScoreError(f"delay_centre_ms must be finite, got {delay_centre_ms!r}")
    offsets = tuple(float(value) for value in delay_offsets_ms)
    if not offsets:
        raise SpeakerScoreError("delay_offsets_ms must contain at least one offset")
    if not all(math.isfinite(value) for value in offsets):
        raise SpeakerScoreError(f"delay_offsets_ms must be finite, got {offsets!r}")
    if len(set(offsets)) != len(offsets):
        raise SpeakerScoreError(f"delay_offsets_ms must be unique, got {offsets!r}")
    relative_delays = tuple(centre + offset for offset in offsets)

    seam_idx = inst["freqs"].size - 1
    best: dict | None = None
    best_payload: tuple | None = None
    runner: dict | None = None
    table: list[dict] = []
    order = 0
    for xo in XO_FREQS_HZ:
        for ctype in CROSSOVER_TYPES:
            for offset in offsets:
                delay = centre + offset
                polarity = WOOFER_POLARITY[ctype]
                level_horn, norm_f = _level_at_fc(inst["p_horn"], inst["freqs"], xo, inst["i0"])
                level_woofer, _ = _level_at_fc(inst["p_woofer"], inst["freqs"], xo, inst["i0"])
                choice = CrossoverChoice(xo, ctype, float(delay), float(polarity),
                                         float(centre), float(offset),
                                         delay_rule=SCORE_DELAY_RULE_V1)
                l_spk, terms, curves, f_out, split = _evaluate_point(
                    point=_point(choice), response=response, inst=inst, obs_hi=obs_hi,
                    stand=stand, level_horn=level_horn, level_woofer=level_woofer,
                    seam_idx=seam_idx, score_id=LEGACY_SCORE_ID)
                row = {
                    "xo_hz": float(xo), "crossover_type": ctype,
                    "relative_delay_ms": float(delay), "polarity_woofer": float(polarity),
                    "l_spk": float(l_spk),
                    "l_spk_installed_only": float(terms["l_spk_installed_only"]),
                }
                table.append(row)
                payload = (row, terms, curves, f_out, split, choice,
                           level_horn, level_woofer, norm_f)
                if best is None or (row["l_spk"], order) < (best["l_spk"], best["_order"]):
                    if best is not None:
                        runner = best
                    best = dict(row, _order=order)
                    best_payload = payload
                elif runner is None or (row["l_spk"], order) < (runner["l_spk"], runner["_order"]):
                    runner = dict(row, _order=order)
                order += 1

    assert best is not None and best_payload is not None
    row, terms, curves, f_out, split, choice, level_horn, level_woofer, norm_f = best_payload
    l_spk = float(row["l_spk"])

    # The opposite polarity of the selected point: computed, reported, never selected.
    opposite = replace(choice, polarity_woofer=-1.0 * choice.polarity_woofer)
    l_opp, terms_opp, _, _, _ = _evaluate_point(
        point=_point(opposite), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
        level_horn=level_horn, level_woofer=level_woofer, seam_idx=seam_idx,
        score_id=LEGACY_SCORE_ID)
    terms["l_spk_opposite_polarity"] = float(l_opp)
    terms["opposite_polarity_is_not_selectable"] = True

    bank_best = dsp.filter_bank(_point(choice), inst["freqs"])
    summed_best = combine.combine(
        response, bank_best, {"horn": float(level_horn), "woofer": float(level_woofer)})
    system_facts = _installed_system_facts(inst, summed_best.p_total, choice)
    driver_spacing = _driver_spacing_mm(case)

    at_700 = None
    if report_700:
        best700: dict | None = None
        for ctype in CROSSOVER_TYPES:
            for offset in offsets:
                delay = centre + offset
                polarity = WOOFER_POLARITY[ctype]
                lh, f700 = _level_at_fc(inst["p_horn"], inst["freqs"], REPORT_ONLY_XO_HZ, inst["i0"])
                lw, _ = _level_at_fc(inst["p_woofer"], inst["freqs"], REPORT_ONLY_XO_HZ, inst["i0"])
                ch = CrossoverChoice(REPORT_ONLY_XO_HZ, ctype, float(delay), float(polarity),
                                     float(centre), float(offset),
                                     delay_rule=SCORE_DELAY_RULE_V1)
                l700, t700, _, _, _ = _evaluate_point(
                    point=_point(ch), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
                    level_horn=lh, level_woofer=lw, seam_idx=seam_idx,
                    score_id=LEGACY_SCORE_ID)
                if best700 is None or l700 < best700["l_spk"]:
                    best700 = {"xo_hz": REPORT_ONLY_XO_HZ, "crossover_type": ctype,
                               "relative_delay_ms": float(delay),
                               "polarity_woofer": float(polarity),
                               "delay_centre_ms": float(centre),
                               "delay_offset_ms": float(offset),
                               "l_spk": float(l700),
                               "l_spk_installed_only": float(t700["l_spk_installed_only"]),
                               "selected": False,
                               "normalisation_freq_hz": float(f700)}
        at_700 = best700

    resp_for_w1 = _SimpleResponse(stand)
    fitness, w1_terms = home_w1_fitness(resp_for_w1)
    loading = {
        "fit_load": w1_terms.get("fit_load"),
        "fit_min_re_z": w1_terms.get("fit_min_re_z"),
        "fit_load_status": w1_terms.get("fit_load_status"),
        "load_band_hz": [900.0, 5600.0],
        "re_z_07fc": _re_z_at(stand, 0.7 * choice.xo_hz),
        "re_z_07fc_standalone": _re_z_at(stand, 0.7 * choice.xo_hz),
        "re_z_07fc_installed": _re_z_installed(inst, 0.7 * choice.xo_hz),
        "re_z_at_07fc_freq_hz": 0.7 * choice.xo_hz,
        "note": "standalone = response z_throat (the W1/F source); installed = stored impedance "
                "self-term with the same normalisation. A difference is a mesh/assembly effect, "
                "not a new loading model.",
    }
    w1 = {key: value for key, value in w1_terms.items() if key.startswith(("w1_", "fit_"))}
    size = _size(case, design_dir)
    standalone_metrics = _metrics(design_dir)

    runner_up = None
    if runner is not None:
        runner_up = {key: value for key, value in runner.items() if not key.startswith("_")}
        runner_up["delta_l_spk"] = float(runner["l_spk"] - l_spk)

    diagnostics = {
        "case_dir": str(case_dir),
        "case_name": case_dir.name,
        "score_id": LEGACY_SCORE_ID,
        "horn": case.get("horn"),
        "box": case.get("box"),
        "design_hash": case.get("design_hash"),
        "installed_epw": case.get("elements_per_wavelength"),
        "standalone_response": str(design_dir),
        "standalone_source": source,
        "standalone_run_tier": _run_tier(design_dir),
        "standalone_source_motion": stand["meta"].get("source_motion"),
        "standalone_freq_count": int(stand["freqs"].size),
        "installed_balloon_grid": inst["balloon_grid"],
        "standalone_balloon_grid": obs_hi.balloon_grid,
        "normalisation": {
            "freq_hz": float(norm_f), "angle_deg": float(inst["angles"][inst["i0"]]),
            "horn_on_axis_magnitude": float(1.0 / level_horn),
            "woofer_on_axis_magnitude": float(1.0 / level_woofer),
            "complex_scaling": False,
        },
        "port_channel_excluded": True,
        "port_channel_tag": PORT_TAG,
        "woofer_channel_tags": [WOOFER_TAG],
        "polarity_rule": dict(WOOFER_POLARITY),
        "opposite_polarity_l_spk": float(l_opp),
        "delay_grid_ms": [float(value) for value in relative_delays],
        "delay_grid": {
            "centre_ms": float(centre),
            "offsets_ms": [float(value) for value in offsets],
            "relative_delays_ms": [float(value) for value in relative_delays],
            "selected_offset_ms": float(choice.delay_offset_ms),
            "selected_relative_delay_ms": float(choice.relative_delay_ms),
            "nominal_defined_by_plan": False,
            "note": "applied delay = centre + offset; the plan names no nominal, default 0.0",
        },
        "combo_table": table,
        "runner_up": runner_up,
        "at_700": at_700,
        "f_fitness": float(fitness),
        "w1": w1,
        "loading": loading,
        "size": size,
        "driver_spacing_mm": driver_spacing,
        "installed_beamwidth": system_facts["installed_beamwidth"],
        "crossover_dips": system_facts["crossover_dips"],
        "crossover_dips_raw": system_facts["crossover_dips_raw"],
        "crossover_dips_phase": system_facts["crossover_dips_phase"],
        "standalone_metrics_scalars": standalone_metrics,
        **split,
        "curve_convention": {
            "absolute_db_spl": True,
            "reference_pa": _SPL_REFERENCE_PA,
            "curves_are_equalised": True,
            "eq_limit_db": EQ_LIMIT_DB,
            "listening_window_curves": "H+-10/20/30 + V-10/0/+10 (spinorama.py 9-curve set)",
            "rear_group": "H meridian |angle| 90..180 from the 3-D balloon, dB-interpolated in angle",
            "sound_power_weighting": "sin(theta) solid angle, theta-major stored grid",
            "seam_is_a_known_limitation": True,
        },
    }
    return SpeakerScore(
        freqs_hz=np.asarray(f_out, dtype=float),
        curves=curves,
        choice=choice,
        l_spk=l_spk,
        terms=terms,
        runner_up=runner_up,
        at_700=at_700,
        diagnostics=diagnostics,
    )


def _grid_id(freqs_hz) -> str:
    """The frequency-grid id (one definition: ``system/speaker_solve.grid_id``)."""
    from .speaker_solve import grid_id

    return grid_id(freqs_hz)


def _installed_epw(case: Mapping[str, Any]) -> tuple[float | None, float | None, str | None]:
    """The horn EPW actually used, the raw case field, and a note when they disagree.

    The ``home_next_2026-12-09_epw8`` staging records ``elements_per_wavelength: 6.0`` although
    its horn mesh is the EPW8 mesh (``horn_epw: 8.0``, byte-identical to the campaign case of
    the same design hash).  Prefer ``horn_epw``; the label never enters a curve or score.
    """
    def _number(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None

    recorded = _number(case.get("elements_per_wavelength"))
    horn = _number(case.get("horn_epw"))
    authoritative = horn if horn is not None else recorded
    note = None
    if horn is not None and recorded is not None and horn != recorded:
        note = (f"elements_per_wavelength={recorded:g} is stale for this staging; "
                f"horn_epw={horn:g} is the horn mesh actually used")
    return authoritative, recorded, note


def _score_v2(ctx, *, report_700: bool) -> SpeakerScore:
    """Owner amendment 2026-12-11: 15-point grid with the on-axis in-phase horn delay.

    No delay search: the delay at each fc is :func:`phase_delay_tau` and is applied to the
    horn.  The free-delay sweep is computed once at the selected point as a diagnostic and is
    never used for selection or in ``L_spk``.
    """
    case_dir = ctx["case_dir"]
    case = ctx["case"]
    inst = ctx["inst"]
    stand = ctx["stand"]
    obs_hi = ctx["obs_hi"]
    response = ctx["response"]
    design_dir = ctx["design_dir"]
    source = ctx["source"]

    freqs = np.asarray(inst["freqs"], dtype=float)
    i0 = int(inst["i0"])
    horn_on_axis = np.asarray(inst["p_horn"])[:, i0]
    woofer_on_axis = np.asarray(inst["p_woofer"])[:, i0]
    taus = {float(fc): phase_delay_tau(freqs, horn_on_axis, woofer_on_axis, fc)
            for fc in XO_FREQS_HZ}

    seam_idx = freqs.size - 1
    best: dict | None = None
    best_payload: tuple | None = None
    runner: dict | None = None
    table: list[dict] = []
    order = 0
    for xo in XO_FREQS_HZ:
        tau_info = taus[float(xo)]
        delay = float(tau_info["tau_ms"])
        level_horn, norm_f = _level_at_fc(inst["p_horn"], freqs, xo, i0)
        level_woofer, _ = _level_at_fc(inst["p_woofer"], freqs, xo, i0)
        for ctype in CROSSOVER_TYPES:
            polarity = float(WOOFER_POLARITY[ctype])
            choice = CrossoverChoice(
                xo, ctype, delay, polarity,
                delay_rule=SCORE_DELAY_RULE_V2,
                tau_fit_ms=float(tau_info["tau_fit_ms"]),
                phase_sample_hz=float(tau_info["sample_hz"]),
                tau_cycle_n=int(tau_info["cycle_n"]),
            )
            l_spk, terms, curves, f_out, split = _evaluate_point(
                point=_point(choice), response=response, inst=inst, obs_hi=obs_hi,
                stand=stand, level_horn=level_horn, level_woofer=level_woofer,
                seam_idx=seam_idx, score_id=SPEAKER_SCORE_ID)
            row = {
                "xo_hz": float(xo), "crossover_type": ctype,
                "l_spk": float(l_spk),
                "l_spk_installed_only": float(terms["l_spk_installed_only"]),
            }
            table.append(row)
            payload = (row, terms, curves, f_out, split, choice, level_horn, level_woofer,
                       norm_f, tau_info)
            if best is None or (row["l_spk"], order) < (best["l_spk"], best["_order"]):
                if best is not None:
                    runner = best
                best = dict(row, _order=order)
                best_payload = payload
            elif runner is None or (row["l_spk"], order) < (runner["l_spk"], runner["_order"]):
                runner = dict(row, _order=order)
            order += 1

    assert best is not None and best_payload is not None
    (row, terms, curves, f_out, split, choice, level_horn, level_woofer, norm_f,
     tau_info) = best_payload
    l_spk = float(row["l_spk"])

    # The opposite polarity of the selected point: computed, reported, never selected.
    opposite = replace(choice, polarity_woofer=-1.0 * choice.polarity_woofer)
    l_opp, _, _, _, _ = _evaluate_point(
        point=_point(opposite), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
        level_horn=level_horn, level_woofer=level_woofer, seam_idx=seam_idx,
        score_id=SPEAKER_SCORE_ID)
    terms["l_spk_opposite_polarity"] = float(l_opp)
    terms["opposite_polarity_is_not_selectable"] = True

    bank_best = dsp.filter_bank(_point(choice), freqs)
    summed_best = combine.combine(
        response, bank_best, {"horn": float(level_horn), "woofer": float(level_woofer)})
    system_facts = _installed_system_facts(inst, summed_best.p_total, choice)
    driver_spacing = _driver_spacing_mm(case)

    # Diagnostic only: best free delay at the selected fc/slope.  Never enters L_spk.
    free_delays = [round(-2.0 + 0.05 * index, 10) for index in range(81)]
    free_rows: list[tuple[float, float]] = []
    for delay in free_delays:
        probe = CrossoverChoice(choice.xo_hz, choice.crossover_type, float(delay),
                                float(choice.polarity_woofer),
                                delay_rule="diagnostic_free_delay")
        probe_l, _, _, _, _ = _evaluate_point(
            point=_point(probe), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
            level_horn=level_horn, level_woofer=level_woofer, seam_idx=seam_idx,
            score_id=SPEAKER_SCORE_ID)
        free_rows.append((float(delay), float(probe_l)))
    free_best = min(free_rows, key=lambda item: (item[1], abs(item[0])))
    best_free_delay = {
        "range_ms": [-2.0, 2.0], "step_ms": 0.05,
        "delay_ms": float(free_best[0]), "l_spk": float(free_best[1]),
        "selected_l_spk": float(l_spk),
        "penalty": float(l_spk - free_best[1]),
        "at_edge": bool(abs(free_best[0]) >= 2.0 - 1.0e-9),
        "is_diagnostic": True,
        "enters_selection": False,
        "enters_l_spk": False,
    }

    at_700 = None
    if report_700:
        tau700 = phase_delay_tau(freqs, horn_on_axis, woofer_on_axis, REPORT_ONLY_XO_HZ)
        best700: dict | None = None
        for ctype in CROSSOVER_TYPES:
            lh, f700 = _level_at_fc(inst["p_horn"], freqs, REPORT_ONLY_XO_HZ, i0)
            lw, _ = _level_at_fc(inst["p_woofer"], freqs, REPORT_ONLY_XO_HZ, i0)
            polarity = float(WOOFER_POLARITY[ctype])
            ch = CrossoverChoice(
                REPORT_ONLY_XO_HZ, ctype, float(tau700["tau_ms"]), polarity,
                delay_rule=SCORE_DELAY_RULE_V2,
                tau_fit_ms=float(tau700["tau_fit_ms"]),
                phase_sample_hz=float(tau700["sample_hz"]),
                tau_cycle_n=int(tau700["cycle_n"]),
            )
            l700, t700, _, _, _ = _evaluate_point(
                point=_point(ch), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
                level_horn=lh, level_woofer=lw, seam_idx=seam_idx,
                score_id=SPEAKER_SCORE_ID)
            if best700 is None or l700 < best700["l_spk"]:
                best700 = {
                    "xo_hz": REPORT_ONLY_XO_HZ, "crossover_type": ctype,
                    "relative_delay_ms": float(tau700["tau_ms"]),
                    "polarity_woofer": polarity,
                    "delay_rule": SCORE_DELAY_RULE_V2,
                    "tau_fit_ms": float(tau700["tau_fit_ms"]),
                    "phase_sample_hz": float(tau700["sample_hz"]),
                    "tau_cycle_n": int(tau700["cycle_n"]),
                    "l_spk": float(l700),
                    "l_spk_installed_only": float(t700["l_spk_installed_only"]),
                    "selected": False,
                    "normalisation_freq_hz": float(f700),
                }
        at_700 = best700

    resp_for_w1 = _SimpleResponse(stand)
    fitness, w1_terms = home_w1_fitness(resp_for_w1)
    loading = {
        "fit_load": w1_terms.get("fit_load"),
        "fit_min_re_z": w1_terms.get("fit_min_re_z"),
        "fit_load_status": w1_terms.get("fit_load_status"),
        "load_band_hz": [900.0, 5600.0],
        "re_z_07fc": _re_z_at(stand, 0.7 * choice.xo_hz),
        "re_z_07fc_standalone": _re_z_at(stand, 0.7 * choice.xo_hz),
        "re_z_07fc_installed": _re_z_installed(inst, 0.7 * choice.xo_hz),
        "re_z_at_07fc_freq_hz": 0.7 * choice.xo_hz,
        "note": "standalone = response z_throat (the W1/F source); installed = stored impedance "
                "self-term with the same normalisation. A difference is a mesh/assembly effect, "
                "not a new loading model.",
    }
    w1 = {key: value for key, value in w1_terms.items() if key.startswith(("w1_", "fit_"))}
    size = _size(case, design_dir)
    standalone_metrics = _metrics(design_dir)

    runner_up = None
    if runner is not None:
        runner_up = {key: value for key, value in runner.items() if not key.startswith("_")}
        runner_up["delta_l_spk"] = float(runner["l_spk"] - l_spk)
    installed_epw, installed_epw_recorded, installed_epw_note = _installed_epw(case)

    diagnostics = {
        "case_dir": str(case_dir),
        "case_name": case_dir.name,
        "score_id": SPEAKER_SCORE_ID,
        "horn": case.get("horn"),
        "box": case.get("box"),
        "design_hash": case.get("design_hash"),
        "installed_epw": installed_epw,
        "installed_epw_recorded": installed_epw_recorded,
        "installed_epw_note": installed_epw_note,
        "installed_grid": {"id": _grid_id(inst["freqs"]),
                           "n": int(len(inst["freqs"])),
                           "hz": [round(float(f), 3) for f in inst["freqs"]]},
        "standalone_response": str(design_dir),
        "standalone_source": source,
        "standalone_run_tier": _run_tier(design_dir),
        "standalone_source_motion": stand["meta"].get("source_motion"),
        "standalone_freq_count": int(stand["freqs"].size),
        "installed_balloon_grid": inst["balloon_grid"],
        "standalone_balloon_grid": obs_hi.balloon_grid,
        "normalisation": {
            "freq_hz": float(norm_f), "angle_deg": float(inst["angles"][i0]),
            "horn_on_axis_magnitude": float(1.0 / level_horn),
            "woofer_on_axis_magnitude": float(1.0 / level_woofer),
            "complex_scaling": False,
        },
        "port_channel_excluded": True,
        "port_channel_tag": PORT_TAG,
        "woofer_channel_tags": [WOOFER_TAG],
        "polarity_rule": dict(WOOFER_POLARITY),
        "opposite_polarity_l_spk": float(l_opp),
        "delay_rule": {
            "rule": SCORE_DELAY_RULE_V2,
            "fit_band_hz": [float(IN_PHASE_FIT_BAND_HZ[0]), float(IN_PHASE_FIT_BAND_HZ[1])],
            "per_fc": {f"{fc:g}": taus[float(fc)] for fc in XO_FREQS_HZ},
            "selected": dict(tau_info),
            "best_free_delay": best_free_delay,
            "best_free_delay_is_diagnostic": True,
            "note": "positive tau = woofer later than the horn, applied to the horn; no delay "
                    "search; the free-delay sweep is diagnostic only and never enters L_spk",
        },
        "combo_table": table,
        "runner_up": runner_up,
        "at_700": at_700,
        "f_fitness": float(fitness),
        "w1": w1,
        "loading": loading,
        "size": size,
        "driver_spacing_mm": driver_spacing,
        "installed_beamwidth": system_facts["installed_beamwidth"],
        "crossover_dips": system_facts["crossover_dips"],
        "crossover_dips_raw": system_facts["crossover_dips_raw"],
        "crossover_dips_phase": system_facts["crossover_dips_phase"],
        "standalone_metrics_scalars": standalone_metrics,
        **split,
        "curve_convention": {
            "absolute_db_spl": True,
            "reference_pa": _SPL_REFERENCE_PA,
            "curves_are_equalised": True,
            "eq_limit_db": EQ_LIMIT_DB,
            "listening_window_curves": "H+-10/20/30 + V-10/0/+10 (spinorama.py 9-curve set)",
            "rear_group": "H meridian |angle| 90..180 from the 3-D balloon, dB-interpolated in angle",
            "sound_power_weighting": "sin(theta) solid angle, theta-major stored grid",
            "seam_is_a_known_limitation": True,
        },
    }
    return SpeakerScore(
        freqs_hz=np.asarray(f_out, dtype=float),
        curves=curves,
        choice=choice,
        l_spk=l_spk,
        terms=terms,
        runner_up=runner_up,
        at_700=at_700,
        diagnostics=diagnostics,
    )


def delay_sweep(case_dir, *, fc_hz: float, crossover_type: str,
                delays_ms: Sequence[float], horn_response=None) -> dict:
    """``L_spk`` versus relative delay at one fixed fc/slope, on the scoring machinery.

    **Diagnostic only.**  This is the free-delay sweep requested by the owner; it is never a
    score input and never selected.  Delays may lie outside the v2 rule and outside the v1
    ``+-0.25 ms`` residual grid; that is how the truncation is measured.  The installed sum,
    curves, common EQ and ``L_spk`` are exactly those of :func:`score_case`; the only changed
    input is ``DspPoint.relative_delay_ms``.  No F/W1, beamwidth or SYS-18 work is done here.
    """
    fc = float(fc_hz)
    if not math.isfinite(fc) or fc <= 0.0:
        raise SpeakerScoreError(f"fc_hz must be finite and > 0, got {fc_hz!r}")
    ctype = str(crossover_type)
    if ctype not in CROSSOVER_TYPES:
        raise SpeakerScoreError(
            f"unsupported crossover_type {crossover_type!r}; expected one of {CROSSOVER_TYPES}")
    delays = tuple(float(value) for value in delays_ms)
    if not delays:
        raise SpeakerScoreError("delays_ms must contain at least one delay")
    if not all(math.isfinite(value) for value in delays):
        raise SpeakerScoreError(f"delays_ms must be finite, got {delays!r}")

    ctx = _prepare_case(case_dir, horn_response)
    inst = ctx["inst"]
    stand = ctx["stand"]
    obs_hi = ctx["obs_hi"]
    response = ctx["response"]
    polarity = float(WOOFER_POLARITY[ctype])
    level_horn, norm_freq = _level_at_fc(inst["p_horn"], inst["freqs"], fc, inst["i0"])
    level_woofer, _ = _level_at_fc(inst["p_woofer"], inst["freqs"], fc, inst["i0"])
    seam_idx = inst["freqs"].size - 1
    rows: list[dict] = []
    for delay in delays:
        choice = CrossoverChoice(fc, ctype, float(delay), polarity, 0.0, float(delay))
        l_spk, terms, _curves, _freqs, split = _evaluate_point(
            point=_point(choice), response=response, inst=inst, obs_hi=obs_hi, stand=stand,
            level_horn=level_horn, level_woofer=level_woofer, seam_idx=seam_idx)
        rows.append({
            "delay_ms": float(delay),
            "l_spk": float(l_spk),
            "l_spk_installed_only": float(terms["l_spk_installed_only"]),
            "nbd_on": terms["nbd_on"],
            "nbd_pir": terms["nbd_pir"],
            "r_pir": terms["r_pir"],
            "eq_max_abs_db": terms["eq_max_abs_db"],
            "splice_solve_delta_db": split["splice_solve_delta_db"],
        })
    return {
        "case": str(Path(case_dir)),
        "fc_hz": fc,
        "crossover_type": ctype,
        "polarity_woofer": polarity,
        "normalisation": {
            "freq_hz": float(norm_freq),
            "angle_deg": float(inst["angles"][inst["i0"]]),
            "horn_on_axis_magnitude": float(1.0 / level_horn),
            "woofer_on_axis_magnitude": float(1.0 / level_woofer),
            "complex_scaling": False,
        },
        "rows": rows,
    }


# --------------------------------------------------------------------------- readout helpers

class _SimpleResponse:
    """Attribute view of the standalone response for ``home_w1_fitness`` (no solver types)."""

    def __init__(self, stand: Mapping[str, Any]):
        self.freqs_hz = stand["freqs"]
        self.h_angles_deg = np.asarray(stand["h_angles_deg"], dtype=float)
        self.v_angles_deg = np.asarray(stand["v_angles_deg"], dtype=float)
        self.spl_h_db = np.asarray(stand["spl_h_db"], dtype=float)
        self.spl_v_db = np.asarray(stand["spl_v_db"], dtype=float)
        self.z_throat = np.asarray(stand["z_throat"], dtype=complex)


def _re_z_at(stand: Mapping[str, Any], target_hz: float) -> float | None:
    f = np.asarray(stand["freqs"], dtype=float)
    if not (f[0] <= target_hz <= f[-1]):
        return None
    re = np.real(np.asarray(stand["z_throat"], dtype=complex))
    return float(np.interp(math.log10(target_hz), np.log10(f), re))


def _re_z_installed(inst: Mapping[str, Any], target_hz: float) -> float | None:
    """Installed throat self-impedance at ``target_hz``, same normalisation as ``z_throat``.

    ``z = Z * (-j 2 pi f) / (rho c)`` is the conversion in ``solve/beat.py::_to_response``.
    The diagonal self-term of the stored impedance matrix is used; this is a cross-check of
    the standalone throat loading, not a second loading model.
    """
    from hornlab_search.constants import C_AIR, RHO_AIR
    f = np.asarray(inst["freqs"], dtype=float)
    if not (f[0] <= target_hz <= f[-1]):
        return None
    impedance = np.asarray(inst["impedance"])
    idx = int(inst["idx_horn"])
    if impedance.ndim != 3 or impedance.shape[1] <= idx or impedance.shape[2] <= idx:
        return None
    z = impedance[:, idx, idx] * (-1j * 2.0 * np.pi * f) / (RHO_AIR * C_AIR)
    re = np.real(z)
    if not np.all(np.isfinite(re)):
        return None
    return float(np.interp(math.log10(target_hz), np.log10(f), re))


def _run_tier(design_dir: Path) -> str | None:
    """The standalone run's name (carries screen/verify tier); never inferred beyond the path."""
    try:
        parts = design_dir.relative_to(_REPO_ROOT).parts
    except ValueError:
        parts = design_dir.parts
    if len(parts) > 1 and parts[0] == "runs":
        return parts[1]
    return None


def _metrics(design_dir: Path) -> dict:
    path = design_dir / "metrics.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    scalars = dict(payload.get("scalars") or {})
    keep = ("bw_h_mean_deg", "bw_v_mean_deg", "di_mean_db", "di_slope_db_per_dec",
            "spdi_mean_db", "spdi_range_db", "flatness_db", "ripple_mean_db",
            "lw_minus_on_axis_mean_db", "f_break_h_hz", "f_break_v_hz", "f_load_hz",
            "z_mean_band", "z_ripple", "n_multilobe_h", "n_multilobe_v")
    return {key: scalars.get(key) for key in keep}


def _size(case: Mapping[str, Any], design_dir: Path) -> dict:
    horn_h = horn_w = None
    source = "unsupported"
    design_json = design_dir / "design.json"
    try:
        design = json.loads(design_json.read_text(encoding="utf-8"))
        knobs = ((design.get("generator") or {}).get("knobs") or {})
        horn_h = knobs.get("g_height_mm")
        horn_w = knobs.get("g_width_mm")
        if horn_h is not None and horn_w is not None:
            source = "design.json generator.knobs (mouth)"
    except (OSError, json.JSONDecodeError):
        pass
    if horn_h is None or horn_w is None:
        try:
            meta = json.loads((design_dir / "mesh_meta.json").read_text(encoding="utf-8"))
            grid_meta = ((meta.get("grid") or {}).get("meta") or {})
            horn_h = grid_meta.get("mouth_h_mm", horn_h)
            horn_w = grid_meta.get("mouth_w_mm", horn_w)
            if horn_h is not None and horn_w is not None:
                source = "mesh_meta.json grid.meta (mouth)"
        except (OSError, json.JSONDecodeError):
            pass
    mesh_extent = None
    if horn_h is None or horn_w is None:
        mesh_extent = _horn_mesh_extent_mm(design_dir / "mesh.msh")
        if mesh_extent is not None:
            horn_h = mesh_extent["height_mm"]
            horn_w = mesh_extent["width_mm"]
            source = ("horn mesh bbox (quarter mirrored x2)" if mesh_extent["mirrored_quarter"]
                      else "horn mesh bbox")
    box = dict(case.get("box_parameters") or {})
    bbox = (case.get("mesh") or {}).get("bbox_m")
    return {
        "horn_height_mm": None if horn_h is None else float(horn_h),
        "horn_width_mm": None if horn_w is None else float(horn_w),
        "horn_depth_mm": None if mesh_extent is None else float(mesh_extent["depth_mm"]),
        "horn_mesh_mirrored_quarter": None if mesh_extent is None else bool(mesh_extent["mirrored_quarter"]),
        "cabinet_mm": {
            "width": None if box.get("width_m") is None else 1000.0 * float(box["width_m"]),
            "height": None if box.get("height_m") is None else 1000.0 * float(box["height_m"]),
            "depth": None if box.get("depth_m") is None else 1000.0 * float(box["depth_m"]),
        },
        "assembly_bbox_mm": None if not bbox else [1000.0 * float(v) for v in bbox],
        "source": source,
    }


def _horn_mesh_extent_mm(mesh_path: Path) -> dict | None:
    """Bounding box of a Gmsh 2.2 ASCII node block, mirrored if it is a quarter mesh.

    The stored horn meshes are quarter models: the symmetry planes sit at x=0 and y=0, so a
    full mouth is twice the x/y extent.  Only coordinates are read; this is not a mesh reader
    for solving and it never writes a mesh.  Any other format returns ``None`` (unsupported).
    """
    try:
        lines = mesh_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    try:
        start = lines.index("$MeshFormat")
        fmt = lines[start + 1].split()
        if not fmt or not fmt[0].startswith("2.") or len(fmt) < 2 or fmt[1] != "0":
            return None
        node_start = lines.index("$Nodes")
        count = int(lines[node_start + 1])
        lo = np.full(3, np.inf)
        hi = np.full(3, -np.inf)
        for k in range(count):
            parts = lines[node_start + 2 + k].split()
            if len(parts) < 4:
                return None
            xyz = (float(parts[1]), float(parts[2]), float(parts[3]))
            for axis in range(3):
                lo[axis] = min(lo[axis], xyz[axis])
                hi[axis] = max(hi[axis], xyz[axis])
    except (ValueError, IndexError):
        return None
    if not (np.all(np.isfinite(lo)) and np.all(np.isfinite(hi))):
        return None
    mirrored = bool(abs(lo[0]) <= 1.0e-9 and abs(lo[1]) <= 1.0e-9)
    factor = 2.0 if mirrored else 1.0
    return {
        "width_mm": factor * float(hi[0] - lo[0]) * 1000.0,
        "height_mm": factor * float(hi[1] - lo[1]) * 1000.0,
        "depth_mm": float(hi[2] - lo[2]) * 1000.0,
        "mirrored_quarter": mirrored,
    }
