"""Deterministic CPU crossover study on a **calibrated** two-channel response.

Scope (Lane C, interface freeze 2026-11-30 §C)
---------------------------------------------
This module owns exactly one job: given a two-channel :class:`contracts.SystemResponse`
whose per-channel sensitivity bases are physically comparable (Lane A's
:func:`calibration.apply_calibration` output, or a response that already declares one shared
per-input reference), evaluate a *bounded, deterministic* grid of analog Linkwitz-Riley
crossovers with the existing :func:`hornlab_search.system.dsp.filter_bank` /
:func:`hornlab_search.system.combine.recombine_with_dsp` pair, and report honest metrics.

It never starts a solver, never calls a mesher, never generates a new case and never changes a
case/physics identity. DSP edits move :func:`analysis_identity` only; :func:`case_identity`
stays byte-identical because it is a pure echo of the source solve hashes.

What is deliberately absent
---------------------------
* No optimizer framework (no BoTorch, no CMA-ES, no scipy.optimize). The grid is a bounded
  Cartesian product and is refused above :data:`MAX_GRID_POINTS`.
* No interpolation: every metric is evaluated on the stored frequency samples and the stored
  observation directions. A sparse cut is never labelled sound power, CTA-2034 or Spinorama.
* No absolute SPL claim: curves are dB *relative to the on-axis band maximum* of the same
  point (`spl_reference` in the validity block records that). Absolute sensitivity still
  belongs to the calibration record that Lane A validated. A combined result is never
  labelled sensitivity, dB/W or measured performance.
* No nominal per-input sum: :func:`admit_reference_sum` re-uses the parent-owned
  :func:`reference.require_shared_sensitivity` guard, and
  :func:`run_crossover_study` refuses a nominal :class:`reference.PresetSum` with the parent's
  ``REFERENCE_SUM_NOT_PHYSICAL`` token.

Acoustic vs electrical slope, and the 2026-12-01 correction
----------------------------------------------------------
The ``order``/``xo_hz`` fields name the *electrical* analog prototype. The report therefore
also fits the acoustic skirts one octave either side of the crossover. Two different quantities
are reported and must never be confused (adversarial correction P0-3):

``branch_slopes``
    the **filtered branch** slopes: the high-pass from the coherent horn branch
    (``H_horn * F_hp``) and the low-pass from the coherent woofer branch
    (``W_woofer * F_lp``). Labelled ``SIMULATED`` - a CPU recombination of stored complex
    fields, never a measurement.
``acoustic_slopes``
    the **total-response tilt**: the slope of the summed on-axis curve over the same windows.
    Its legacy ``highpass``/``lowpass`` keys are retained for byte compatibility, but the dict
    now says ``meaning = TOTAL_RESPONSE_TILT`` and ``superseded_by = branch_slopes``: a summed
    response that is flat reports 0 dB/oct on both sides, which is not a branch slope.

Metrics schema (adversarial correction P0-1 .. P0-10)
----------------------------------------------------
``METRICS_SCHEMA = "crossover_metrics_v2"``. The container ``STUDY_DOMAIN`` stays
``system.crossover_study_v1`` (frozen interface freeze section C); the *interpretation* of the
metrics is versioned separately, and a v2 report is written as a NEW revision file alongside the
historic one (never rewritten in place). RAW is primary: every point carries the raw sampled
crossover ripple, the null-masked value only as a diagnostic, the exact kept/masked frequency
lists, the sample counts and the bracketed coverage. Masked values are never an admission
criterion. A point with too few raw samples across both skirts or near the crossover refuses a
strong claim with a named token instead of producing a 3-sample "optimum".

Null handling (explicit, declared)
----------------------------------
A deep interference null in the *stored channel* data moves with the mesh and the frequency
grid (R6), so it must not silently dominate an aggregate. Every aggregate is therefore reported
twice: raw, and null-masked. The mask is built from the raw per-channel on-axis curves
(:data:`NULL_DEPTH_DB` below the band median, with its stored bracket samples) and is reported
as a bracketed location, never interpolated. A crossover-induced null in the *summed* response
is **not** masked — that null is the phenomenon being measured.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from hornlab_search.meh import dsp as meh_dsp
from hornlab_search.system import balloon_metrics
from hornlab_search.system import combine
from hornlab_search.system import contracts as C
from hornlab_search.system import dsp as DSP
from hornlab_search.system import score

__all__ = [
    "ALLOWED_CROSSOVERS_HZ",
    "CASE_PROBES",
    "CROSSOVER_AXES",
    "CROSSOVER_POLICY",
    "CrossoverPointV1",
    "CrossoverStudyV1",
    "EXTERNAL_CALIBRATION_BAND",
    "EXTERNAL_NULL_FINDING",
    "MAX_CANCEL_DEFICIT_DB",
    "MAX_GRID_POINTS",
    "NULL_DEPTH_DB",
    "STUDY_DOMAIN",
    "TERMINAL_SOLVE_KINDS",
    "TERMINAL_TRANSFER_BASES",
    "TERMINAL_TRANSFER_SOURCES",
    "TOKEN_INDEPENDENT_PORT",
    "TOKEN_TERMINAL_MISMATCH",
    "TOKEN_TERMINAL_NOT_VALIDATED",
    "TOKEN_TERMINAL_UNPROVEN",
    "TOKEN_WOOFER_TERMINAL",
    "admit_reference_sum",
    "analysis_identity",
    "audit_to_markdown",
    "audit_uncalibrated_case",
    "band_slice",
    "case_identity",
    "channel_for_excitation",
    "combine_woofer_terminal",
    "plan_from_case",
    "preview_terminal_sum",
    "run_case_study",
    "run_crossover_study",
    "study_to_report_markdown",
    "synthetic_fixture",
    "terminal_transfer_provenance",
]

#: Domain separation for the derived report identity (never a horn or physics id).
STUDY_DOMAIN = "system.crossover_study_v1"

#: Metrics interpretation schema. ``STUDY_DOMAIN`` is the frozen container; this field versions
#: the *meaning* of the numbers, and the v2 revision file carries it explicitly.
METRICS_SCHEMA = "crossover_metrics_v2"

#: Revision id used in the v2 report file name and the superseding header.
STUDY_REVISION = "v2"

#: The only crossover centres this lane is allowed to search (handoff §6 item 2).
ALLOWED_CROSSOVERS_HZ: tuple[float, ...] = (700.0, 800.0, 900.0, 1000.0, 1200.0)

#: Bounded grid ceiling: a study is a small deterministic sweep, not an optimizer.
MAX_GRID_POINTS = 400

#: Policy string folded into :func:`analysis_identity`. Bumped with the metrics schema: the same
#: case/DSP grid now yields a different (raw-primary) interpretation, so a v1 analysis id must
#: never be compared with a v2 one.
CROSSOVER_POLICY = ("crossover_study_v2:analog-LR-baseline+declared-grid+stored-samples"
                    "+raw-primary+fixed-comparison-band")

#: Report axes. Every one is a published, documented quantity below; none is a system J.
#: ``vertical_cancel_p90_db`` (not the single worst sample) is the ranking axis: the worst
#: sample is still reported, and a worst-sample null sets ``crossover_physics`` to FAIL, which
#: makes that row ineligible for a sole winner (the existing :mod:`score` convention).
CROSSOVER_AXES: tuple[str, ...] = (
    "xo_ripple_db",
    "vertical_cancel_p90_db",
    "seat_variation_db",
    "eq_max_boost_db",
    "directivity_step_abs_db",
)

#: A min-ripple point sitting on ``DspRanges.gain_db_range`` boundary means the *range* cannot
#: reach the balancing level: it is labelled, never presented as a best point.
GAIN_EDGE_TOKEN = "GAIN_EDGE_PINNED"

#: A min-ripple point sitting on the *scanned* delay grid boundary means the scan cannot bracket
#: the phase-alignment optimum: the scanned minimum is labelled, never called an interior optimum.
DELAY_EDGE_TOKEN = "DELAY_EDGE_PINNED"

#: Raw-sample adequacy (adversarial correction P0-2). A crossover window must hold at least this
#: many stored samples, at least :data:`MIN_XO_SIDE_SAMPLES` on each skirt, one sample within
#: :data:`NEAR_FC_OCT` octave of ``fc``, and no bracketed gap wider than :data:`MAX_XO_GAP_OCT`.
MIN_XO_WINDOW_SAMPLES = 5
MIN_XO_SIDE_SAMPLES = 2
NEAR_FC_OCT = 1.0 / 6.0
MAX_XO_GAP_OCT = 1.0 / 3.0

#: Named refusal tokens carried by a point whose metrics cannot carry a strong claim.
XO_WINDOW_OUTSIDE_BAND = "XO_WINDOW_OUTSIDE_BAND"
XO_WINDOW_TOO_SPARSE = "XO_WINDOW_TOO_SPARSE"
XO_WINDOW_SKIRT_UNRESOLVED = "XO_WINDOW_SKIRT_UNRESOLVED"
XO_WINDOW_NO_SAMPLE_NEAR_FC = "XO_WINDOW_NO_SAMPLE_NEAR_FC"
XO_WINDOW_GAP_UNRESOLVED = "XO_WINDOW_GAP_UNRESOLVED"
COMMON_BAND_TOO_SPARSE = "COMMON_BAND_TOO_SPARSE"
COMMON_BAND_GAP_UNRESOLVED = "COMMON_BAND_GAP_UNRESOLVED"
RAW_RIPPLE_UNAVAILABLE = "RAW_RIPPLE_UNAVAILABLE"
NULL_DETECTOR_SPARSE = "NULL_DETECTOR_SPARSE_IN_WINDOW"
DIRECTIVITY_NO_OFF_AXIS = "DIRECTIVITY_NO_OFF_AXIS_WINDOW"
DIRECTIVITY_ON_AXIS_NULL = "DIRECTIVITY_ON_AXIS_NULL"
SLOPE_WINDOW_EDGE = "SLOPE_WINDOW_EDGE"
SLOPE_WINDOW_NULL = "SLOPE_WINDOW_NULL"
SLOPE_WINDOW_SPARSE = "SLOPE_WINDOW_SPARSE"

#: Null-detector relevance and depth (audited 2026-12-01). A dip is measured *below that
#: direction's own crossover-band mean*, so a constant coverage offset is not a null, and the
#: sign is positive = deeper. Fewer than :data:`MIN_NULL_SAMPLES` stored samples in the window
#: makes the detector unable to claim absence of a null.
MIN_NULL_SAMPLES = 5
NULL_SMOOTHNESS_DB = 3.0
NULL_DIP_DB = 6.0

#: An on-axis sample this far below the on-axis band maximum is a spectral null: a normalized
#: angular response divided by it would invent directivity, so the transition is refused.
ON_AXIS_NULL_DEPTH_DB = 60.0

#: Local delay refinement (adversarial correction P0-9). A 0.5 ms coarse step is 144 deg of
#: phase at 800 Hz, so the coarse grid cannot resolve time alignment; a bounded local scan at
#: :data:`FINE_DELAY_STEP_MS` reports where the phase alignment actually is.
FINE_DELAY_STEP_MS = 0.02
FINE_DELAY_HALF_SPAN_MS = 0.10
MAX_DELAY_REFINEMENTS = 5

#: Read-only regression fixtures (adversarial correction section 1 / P0-1). The v2 report must
#: reproduce these raw/masked pairs for the recorded points; they are the acceptance numbers,
#: not a target to tune toward.
REGRESSION_FIXTURES: Mapping[str, Mapping[str, Any]] = {
    "case-98b4310e": {
        "point_id": "xo800|LR4|pos|g-21.00|d-0.500",
        "xo_ripple_raw_db": 21.763746206248207,
        "xo_ripple_db": 0.3766724062476037,
    },
    "case-7dee2536": {
        "point_id": "xo800|LR4|pos|g-18.00|d-0.500",
        "xo_ripple_raw_db": 14.261578640815177,
        "xo_ripple_db": 0.41982723516751363,
    },
}

#: Gain scan used to *measure* the level offset a crossover band needs. Deliberately wider than
#: ``DspRanges.gain_db_range``: this is a measurement of what is required, not a candidate scan.
REQUIRED_OFFSET_SCAN_DB: tuple[float, float] = (-36.0, 12.0)
REQUIRED_OFFSET_STEP_DB = 0.5

#: A record whose every channel transfer is frequency-flat is a rescale, not a calibration.
CONSTANT_TRANSFER_TOKEN = "CROSSOVER_CONSTANT_TRANSFER_REFUSED"
CONSTANT_TRANSFER_TOL = 1e-9

#: Carried on every report that consumes a Lane A record: no reader may infer a driver-informed
#: result from an APPROXIMATION record.
DRIVER_MODEL_NOTE = (
    "the compression-driver model is a declared SYNTHETIC demonstration input (no real 1-inch "
    "throat driver T/S model exists), so the record is quality APPROXIMATION — never "
    "driver-informed, never manufacturer evidence")

#: Display-only status column: a FAIL row (vertical/oblique null) can be Pareto but never wins.
CROSSOVER_STATUS_AXIS = "crossover_physics"

#: Fixed axis directions: the report prefers a flatter (null-masked) sum, less cancellation,
#: less seat variation, less required boost and a smaller directivity step.
CROSSOVER_AXIS_DIRECTIONS: Mapping[str, str] = {
    "xo_ripple_db": "-",
    "vertical_cancel_p90_db": "-",
    "seat_variation_db": "-",
    "eq_max_boost_db": "-",
    "directivity_step_abs_db": "-",
}

DEFAULT_LEVELS_DB: tuple[float, ...] = (-6.0, -3.0, 0.0)
DEFAULT_DELAYS_MS: tuple[float, ...] = (-0.5, 0.0, 0.5)
#: Polarity grid the CLI scans (adversarial correction P0-9: a +1-only grid makes no polarity
#: claim). Kept out of the library default so a caller's explicit grid is never silently doubled.
DEFAULT_POLARITIES: tuple[float, ...] = (1.0, -1.0)
#: Gain step used when the caller does not supply levels: the FULL ``DspRanges.gain_db_range``
#: is scanned at this step (never three hand-picked levels, which pins an optimum to an edge of
#: the chosen slice instead of the contract range).
DEFAULT_GAIN_STEP_DB = 1.0

#: A stored sample this far below its channel's band median is reported as a bracketed null.
NULL_DEPTH_DB = 15.0
#: It must also be a local minimum this far below both stored neighbours (a monotonic LF
#: roll-off such as a horn channel near the band edge is not a null).
NULL_LOCAL_DIP_DB = 6.0
#: The same local-dip rule applies to the on-axis reference of the normalized directivity: a
#: shallow notch is not a real axis response, and dividing by it inflates every off-axis level at
#: that frequency by the notch depth (a 7.7 dB notch passed the 60 dB band-max guard and made
#: off-axis levels look like gains). A real axis response has no local minimum this deep.
ON_AXIS_NOTCH_DIP_DB = NULL_LOCAL_DIP_DB
#: How many stored samples on each side of a null are excluded from masked aggregates.
NULL_BRACKET_SAMPLES = 1
#: Null-masked in-band ripple above which a point is not *admissible* (it stays in the report).
XO_RIPPLE_ADMISSIBLE_DB = 1.0
#: A numerical cancellation is reported at this cap instead of inf/NaN (see :func:`_deficit_db`).
MAX_CANCEL_DEFICIT_DB = 120.0

#: dB floor used when a coherent total lands on a numerical null.
_DB_FLOOR = 1e-30
#: Minimum off-axis elevation/azimuth magnitude (deg) for a direction to count as off-axis.
_MIN_OFF_AXIS_DEG = 5.0
#: Upper bound of the declared listening window used for the vertical/horizontal metrics.
_MAX_VERTICAL_DEG = 35.0
_MAX_HORIZONTAL_DEG = 45.0

#: Calibration-quality tokens that may carry a physical coherent sum.
_ACCEPTED_QUALITY = ("DRIVER_INFORMED", "APPROXIMATION", "MEASURED")

#: Explicit status tokens. ``UNKNOWN`` is always spelled out, never inferred.
TOKEN_CALIBRATED = "CALIBRATED"
TOKEN_SHARED_SENSITIVITY = "SHARED_SENSITIVITY_REFERENCE"
TOKEN_SCREEN = "SCREEN"
TOKEN_UNKNOWN = "UNKNOWN"
TOKEN_NO_SPHERE = "NO_SPHERICAL_DOMAIN"
TOKEN_HEADROOM = "HEADROOM_EXCURSION_UNAVAILABLE"
TOKEN_CALIBRATION_REQUIRED = "CROSSOVER_CALIBRATION_REQUIRED"

#: Parent read-only finding, 2026-11-30, **not** a CalibrationRecord field. Lane A's horn
#: transfer comes from a saved 12-point 500-5500 Hz screen run and refuses BL samples outside
#: this band. Recorded here so the audit can mark out-of-band samples instead of presenting
#: them as valid system response; when a real record lands the study uses the record's own
#: ``validity_band_hz`` and never this constant.
EXTERNAL_CALIBRATION_BAND: dict[str, Any] = {
    "band_hz": [500.0, 2299.72],
    "source": "parent read-only finding 2026-11-30 (Lane A transfer 500-5500 Hz, "
              "zero exact overlap with the BL grid)",
    "is_calibration_record_field": False,
}

#: Parent read-only finding, 2026-11-30: a deep coupling null near 1077 Hz in the November 22
#: study, bracketed only by the 1000 / 1096 Hz samples. Reported as a bracketed location.
EXTERNAL_NULL_FINDING: dict[str, Any] = {
    "freq_near_hz": 1077.0,
    "bracket_hz": [1000.0, 1096.0],
    "source": "parent read-only finding 2026-11-30 (November 22 study)",
    "resolved_by_this_grid": False,
    "action": "reported as a bracketed location; no interpolation, no null shaping",
}

#: The two read-only real cases named by the dispatch (21 frequencies, 400-2500 Hz).
REAL_CASES: tuple[tuple[str, str], ...] = (
    ("hf_overhang_2026-11-22", "20261122T212531Z-assembly-21700-98b4310e"),
    ("hf_overhang_2026-11-22", "20261122T212630Z-assembly-36576-7dee2536"),
)

_AUDIT_PROBES: tuple[str, ...] = (
    "observation:probe:on_axis_2m",
    "observation:probe:up30_2m",
    "observation:probe:down30_2m",
    "observation:probe:horz_right_2m",
    "observation:probe:horz_left_2m",
)


# --------------------------------------------------------------------------- datatypes

@dataclass(frozen=True)
class CrossoverPointV1:
    """One evaluated DSP point: electrical setting + its measured acoustic consequences.

    ``metrics`` values are ``float``, ``None`` (explicitly undetermined) or a small mapping
    (``headroom_excursion``, ``null_flag``, ``nulls``, ``alignment``). A ``None`` is never
    replaced by zero. ``curves_db_rel`` maps observation label -> dB relative to the on-axis
    band maximum of the same point (the documented reference lives in the validity block).
    """

    fc_hz: float
    order: str
    polarity_woofer: float
    gain_db_horn: float
    relative_delay_ms: float
    metrics: Mapping[str, Any]
    curves_db_rel: Mapping[str, tuple[float, ...]]
    axis_status: Mapping[str, str]

    @property
    def point_id(self) -> str:
        return point_id(self.fc_hz, self.order, self.polarity_woofer,
                        self.gain_db_horn, self.relative_delay_ms)

    def to_dict(self) -> dict[str, Any]:
        return {
            "point_id": self.point_id,
            "fc_hz": float(self.fc_hz),
            "order": self.order,
            "polarity_woofer": float(self.polarity_woofer),
            "gain_db_horn": float(self.gain_db_horn),
            "relative_delay_ms": float(self.relative_delay_ms),
            "metrics": _jsonable(self.metrics),
            "curves_db_rel": {key: [float(v) for v in values]
                              for key, values in self.curves_db_rel.items()},
            "axis_status": dict(self.axis_status),
        }


@dataclass(frozen=True)
class CrossoverStudyV1:
    """The frozen study record (interface freeze 2026-11-30 §C): seven fields, no more.

    Identity material lives inside ``ranking["identities"]`` / ``validity["identities"]`` so no
    second schema is introduced.
    """

    candidate_id: str
    plan_id: str
    calibration_id: str
    frequencies_hz: np.ndarray
    observation_labels: tuple[str, ...]
    points: tuple[CrossoverPointV1, ...]
    ranking: Mapping[str, Any]
    validity: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": STUDY_DOMAIN,
            "metrics_schema": METRICS_SCHEMA,
            "study_revision": STUDY_REVISION,
            "candidate_id": self.candidate_id,
            "plan_id": self.plan_id,
            "calibration_id": self.calibration_id,
            "frequencies_hz": [float(f) for f in self.frequencies_hz],
            "observation_labels": list(self.observation_labels),
            "points": [point.to_dict() for point in self.points],
            "ranking": _jsonable(self.ranking),
            "validity": _jsonable(self.validity),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False) + "\n"

    def write(self, out_dir: str | Path, *, revision: str | None = None,
              supersedes: Mapping[str, Any] | None = None) -> dict[str, str]:
        """Write the report; ``revision`` selects a NEW revision file name (never rewrites v1).

        ``supersedes`` records, inside the report itself and its markdown header, exactly which
        historic file this revision supersedes. A historic report is never overwritten: the CLI
        writes the revision beside it and leaves the v1 bytes untouched.
        """
        root = Path(out_dir)
        root.mkdir(parents=True, exist_ok=True)
        study = self
        if supersedes is not None:
            study = dataclasses.replace(
                self, validity={**dict(self.validity), "supersedes": dict(supersedes)})
        stem = f"crossover_study_{study.candidate_id or 'unknown'}"
        if revision:
            stem = f"crossover_study_{revision}_{study.candidate_id or 'unknown'}"
        json_path = root / f"{stem}.json"
        md_path = root / f"{stem}.md"
        json_path.write_text(study.to_json(), encoding="utf-8")
        md_path.write_text(study_to_report_markdown(study), encoding="utf-8")
        return {"json": str(json_path), "markdown": str(md_path)}


# --------------------------------------------------------------------------- small helpers

def point_id(fc_hz: float, order: str, polarity: float, gain_db: float,
             delay_ms: float) -> str:
    """Deterministic, human-readable point id (stable across replays)."""
    sign = "neg" if float(polarity) < 0.0 else "pos"
    return f"xo{float(fc_hz):g}|{order}|{sign}|g{float(gain_db):+.2f}|d{float(delay_ms):+.3f}"


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return [_jsonable(v) for v in value.tolist()]
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _db(values: np.ndarray) -> np.ndarray:
    magnitude = np.abs(np.asarray(values, dtype=np.complex128))
    return 20.0 * np.log10(np.maximum(magnitude, _DB_FLOOR))


def _finite(values: np.ndarray) -> np.ndarray:
    return np.asarray([v for v in np.asarray(values, dtype=np.float64) if math.isfinite(v)])


def _band_mask(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (freqs >= float(lo)) & (freqs <= float(hi))


def _slope_db_per_octave(freqs: np.ndarray, db: np.ndarray) -> float | None:
    """Least-squares dB-per-octave slope on the supplied samples (no interpolation)."""
    mask = np.isfinite(freqs) & np.isfinite(db) & (freqs > 0.0)
    if int(np.count_nonzero(mask)) < 2:
        return None
    x = np.log2(np.asarray(freqs, dtype=np.float64)[mask])
    y = np.asarray(db, dtype=np.float64)[mask]
    if float(np.ptp(x)) <= 0.0:
        return None
    slope, _intercept = np.polyfit(x, y, 1)
    return float(slope)


def _angles_from_direction(vector: np.ndarray) -> tuple[float, float]:
    """``(azimuth_deg, elevation_deg)`` of one stored direction (+Z is on axis)."""
    vec = np.asarray(vector, dtype=np.float64).reshape(3)
    norm = float(np.linalg.norm(vec))
    if not math.isfinite(norm) or norm <= 0.0:
        raise C.DataQualityError(
            "CROSSOVER_OBSERVATION_DIRECTION_INVALID: zero/non-finite observation direction; "
            "no angle can be declared")
    unit = vec / norm
    elevation = math.degrees(math.asin(max(-1.0, min(1.0, float(unit[1])))))
    azimuth = math.degrees(math.atan2(float(unit[0]), float(unit[2])))
    return (azimuth, elevation)


def _default_levels(ranges: C.DspRanges) -> tuple[float, ...]:
    """Every step of the declared gain range (the whole contract range, not a slice).

    A three-value slice silently pins a "best" point to its own edge; scanning the full
    ``gain_db_range`` at :data:`DEFAULT_GAIN_STEP_DB` lets :data:`GAIN_EDGE_TOKEN` distinguish
    "the range cannot reach the balancing level" from "the optimum is interior".
    """
    lo, hi = float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1])
    steps = int(round((hi - lo) / DEFAULT_GAIN_STEP_DB))
    values = [lo + index * DEFAULT_GAIN_STEP_DB for index in range(steps + 1)]
    if values and abs(values[-1] - hi) > 1e-9:
        values.append(hi)
    return tuple(round(v, 9) for v in values)


def _default_delays(ranges: C.DspRanges) -> tuple[float, ...]:
    lo, hi = (float(ranges.relative_delay_ms_range[0]),
              float(ranges.relative_delay_ms_range[1]))
    values = [v for v in DEFAULT_DELAYS_MS if lo <= v <= hi]
    if lo <= 0.0 <= hi and 0.0 not in values:
        values.append(0.0)
    if not values:
        values = [0.5 * (lo + hi)]
    return tuple(sorted(set(values)))


# --------------------------------------------------------------------------- identity

def _plan_payload(plan: Any) -> Mapping[str, Any]:
    if isinstance(plan, Mapping):
        return dict(plan)
    to_dict = getattr(plan, "to_dict", None)
    if callable(to_dict):
        payload = to_dict()
        if isinstance(payload, Mapping):
            return dict(payload)
    raise C.DataQualityError(
        "CROSSOVER_PLAN_INVALID: plan must be a StagePlanV1 (to_dict) or a mapping")


def _plan_id(plan: Any, payload: Mapping[str, Any]) -> str:
    method = getattr(plan, "plan_id", None)
    if callable(method):
        value = method()
        if value:
            return str(value)
    declared = payload.get("plan_id")
    if declared:
        return str(declared)
    raise C.DataQualityError(
        "CROSSOVER_PLAN_ID_MISSING: the stage plan exposes no plan_id(); a derived report "
        "identity cannot be built without it")


def case_identity(plan: Any) -> str:
    """Hash of the *source* solve identity only — never of DSP.

    The echoed fields are the ones the freeze hands over: the horn physical solve id, mesh
    sha256, horn design hash, immutable case directory, asset/spec ids and the pose geometry id.
    Editing a crossover must leave this string byte-identical.
    """
    payload = _plan_payload(plan)
    return C.domain_sha16("system.crossover_case_v1", {
        "candidate_id": payload.get("candidate_id"),
        "asset_id": payload.get("asset_id"),
        "spec_id": payload.get("spec_id"),
        "case_dir": payload.get("case_dir"),
        "horn_physical_solve_id": payload.get("horn_physical_solve_id"),
        "horn_mesh_sha256": payload.get("horn_mesh_sha256"),
        "horn_design_hash": payload.get("horn_design_hash"),
        "pose_geometry_id": payload.get("pose_geometry_id"),
        "full_domain_mesh_path": payload.get("full_domain_mesh_path"),
        "source_group": payload.get("source_group"),
    })


def analysis_identity(*, case_id: str, calibration_id: str,
                      domain_ids: Sequence[str], policy: str,
                      crossovers_hz: Sequence[float], levels_db: Sequence[float],
                      delays_ms: Sequence[float], orders: Sequence[str],
                      polarities: Sequence[float]) -> str:
    """Derived report identity: case + calibration + observation domains + DSP + policy.

    This is the id a DSP edit is allowed to move. The case/physical-solve id is not.
    """
    return C.system_analysis_id({
        "crossover_case_id": str(case_id),
        "calibration_id": str(calibration_id),
        "domain_ids": sorted(str(d) for d in domain_ids),
        "policy": str(policy),
        "crossovers_hz": sorted(float(v) for v in crossovers_hz),
        "levels_db": sorted(float(v) for v in levels_db),
        "delays_ms": sorted(float(v) for v in delays_ms),
        "orders": sorted(str(v) for v in orders),
        "polarities": sorted(float(v) for v in polarities),
        "system_objective_version": int(C.SYSTEM_OBJECTIVE_VERSION),
    })


# --------------------------------------------------------------------------- admission

def admit_reference_sum(total: Any):
    """Pass a shared-sensitivity reference sum through; refuse a nominal per-input sum.

    Thin re-export of the parent-owned guard so every crossover/ranking path in this lane has a
    single call site: :func:`hornlab_search.system.reference.require_shared_sensitivity` raises
    ``ReferenceError(REFERENCE_SUM_NOT_PHYSICAL)`` for a nominal sum.
    """
    from hornlab_search.system import reference

    return reference.require_shared_sensitivity(total)


def band_slice(response: C.SystemResponse,
               band_hz: Sequence[float]) -> tuple[C.SystemResponse, list[float]]:
    """Restrict ``response`` to a declared validity band by **dropping** samples.

    Lane A's :func:`calibration.validate_calibration` refuses a response with any sample outside
    the record's band, so a real case must be sliced to the samples the record actually covers.
    This is a pure column selection on the stored frequency axis: no interpolation, no
    extrapolation and no new samples. The dropped frequencies are returned so a report can list
    them instead of pretending the band is wider than it is.
    """
    low, high = float(band_hz[0]), float(band_hz[1])
    freqs = np.asarray(response.frequencies_hz, dtype=np.float64)
    keep = (freqs >= low) & (freqs <= high)
    if int(np.count_nonzero(keep)) < 4:
        raise C.DataQualityError(
            f"CROSSOVER_BAND_INSUFFICIENT: only {int(np.count_nonzero(keep))} stored samples lie "
            f"inside the declared band [{low:g}, {high:g}] Hz")
    dropped = [float(f) for f in freqs[~keep]]
    if response.p_by_excitation is None:
        raise C.PhaseUnavailable(
            "CROSSOVER_PHASE_UNAVAILABLE: a magnitude-only response cannot be band-sliced into a "
            "coherent study")
    sliced = C.SystemResponse(
        frequencies_hz=freqs[keep].copy(),
        excitation_names=tuple(response.excitation_names),
        p_by_excitation={name: np.ascontiguousarray(np.asarray(values, dtype=np.complex128)[keep])
                         for name, values in response.p_by_excitation.items()},
        excitation_bases=dict(response.excitation_bases),
        p_total=None,
        magnitude_screen=response.magnitude_screen,
        observation_directions=response.observation_directions,
        observation_angles_deg=response.observation_angles_deg,
        fidelity=response.fidelity,
        physics_provenance=dict(response.physics_provenance or {}),
        data_quality={**dict(response.data_quality or {}),
                      "crossover_band_slice": {"band_hz": [low, high],
                                               "dropped_frequencies_hz": dropped}},
    )
    return sliced, dropped


def _answer_metadata(response: C.SystemResponse) -> dict[str, Any]:
    """Calibration state of one response: calibrated, shared-basis, or refused."""
    provenance = dict(response.physics_provenance or {})
    calibration = provenance.get("calibration")
    bases = dict(response.excitation_bases or {})
    per_input = {name: getattr(basis, "per_input", None) for name, basis in bases.items()}
    names = tuple(response.excitation_names)

    if isinstance(calibration, Mapping) and calibration.get("calibration_id"):
        quality = str(calibration.get("quality") or TOKEN_UNKNOWN).upper()
        if quality not in _ACCEPTED_QUALITY:
            raise C.DataQualityError(
                "CROSSOVER_CALIBRATION_QUALITY_REFUSED: calibration "
                f"{calibration.get('calibration_id')!r} declares quality {quality!r}; "
                f"accepted qualities are {_ACCEPTED_QUALITY}")
        band = calibration.get("validity_band_hz")
        return {
            "state": TOKEN_CALIBRATED,
            "calibration_id": str(calibration["calibration_id"]),
            "quality": quality,
            "validity_band_hz": None if band is None else [float(band[0]), float(band[1])],
            "per_input": per_input,
            "reference_v_rms": calibration.get("reference_v_rms"),
            "polarity": calibration.get("polarity"),
            "assumptions": calibration.get("assumptions"),
            "identities": calibration.get("identities"),
            "source": "physics_provenance.calibration",
        }

    if len(names) < 2:
        raise C.DataQualityError(
            "CROSSOVER_CHANNEL_MISSING: a coherent crossover needs two independent excitations, "
            f"got {names!r}")
    distinct = {per_input.get(name) for name in names}
    if len(distinct) != 1:
        raise C.IncompatibleBasis(
            f"{TOKEN_CALIBRATION_REQUIRED}: the stored excitations carry different per-input "
            f"references {per_input!r}; a coherent crossover/ranking sum needs Lane A's "
            "validated CalibrationRecord (apply_calibration) or one shared sensitivity basis. "
            "A nominal per-input sum is refused.")
    missing = [name for name in names if name not in bases]
    if missing:
        raise C.IncompatibleBasis(
            f"CROSSOVER_BASIS_MISSING: excitations {missing} declare no SourceBasis")
    reference_basis = bases[names[0]]
    for name in names[1:]:
        ok, reason = reference_basis.compatible_for_sum_with(bases[name])
        if not ok:
            raise C.IncompatibleBasis(
                f"{TOKEN_CALIBRATION_REQUIRED}: bases cannot prove one shared observation "
                f"frame ({reason}); a coherent crossover sum is refused")
    return {
        "state": TOKEN_SHARED_SENSITIVITY,
        "calibration_id": "",
        "quality": TOKEN_UNKNOWN,
        "validity_band_hz": None,
        "per_input": per_input,
        "reference_v_rms": None,
        "polarity": None,
        "assumptions": None,
        "identities": dict((response.physics_provenance or {}).get("identities") or {}),
        "data_quality": str(dict(response.data_quality or {}).get("quality") or TOKEN_UNKNOWN),
        "source": "response.excitation_bases",
    }


# --------------------------------------------------------------------------- observations

@dataclass(frozen=True)
class _Curve:
    """One declared observation curve: a single stored direction with its own bases."""

    label: str
    domain_id: str
    azimuth_deg: float
    elevation_deg: float
    fields: Mapping[str, np.ndarray]      # name -> (nf, 1) complex128
    bases: Mapping[str, C.SourceBasis]
    per_input: Mapping[str, str]
    calibration_id: str | None = None


def _prepare_observations(response: C.SystemResponse,
                          observations: Mapping[str, C.SystemResponse] | None,
                          on_axis_label: str,
                          ) -> list[_Curve]:
    """Expand the declared observations into one curve per stored direction.

    A response with ``nobs > 1`` (a stored H/V cut) is expanded to one curve per stored
    direction, labelled with that direction's azimuth/elevation. Nothing is interpolated: each
    curve is exactly one stored sample column.
    """
    if observations is None:
        base: dict[str, C.SystemResponse] = {on_axis_label: response}
    else:
        base = {str(key): value for key, value in observations.items()}
        # ``response_calibrated`` IS the on-axis reference of this call (frozen signature), so it
        # is always present under the on-axis label even when the caller lists only off-axis
        # observations.
        base.setdefault(on_axis_label, response)
    if not base:
        raise C.DataQualityError("CROSSOVER_OBSERVATION_MISSING: no observation declared")

    grid = np.asarray(response.frequencies_hz, dtype=np.float64)
    curves: list[_Curve] = []
    for label in sorted(base):
        obs = base[label]
        if obs.p_by_excitation is None:
            raise C.PhaseUnavailable(
                "CROSSOVER_PHASE_UNAVAILABLE: observation "
                f"{label!r} carries no complex fields; a crossover study refuses to impute phase")
        freq = np.asarray(obs.frequencies_hz, dtype=np.float64)
        if freq.shape != grid.shape or not np.array_equal(freq, grid):
            raise C.SchemaError(
                f"CROSSOVER_GRID_MISMATCH: observation {label!r} is not on the study frequency "
                "grid; interpolation is forbidden (refused instead of resampled)")
        if tuple(obs.excitation_names) != tuple(response.excitation_names):
            raise C.SchemaError(
                f"CROSSOVER_EXCITATION_MISMATCH: observation {label!r} declares "
                f"{tuple(obs.excitation_names)!r}, expected "
                f"{tuple(response.excitation_names)!r}")
        if not obs.excitation_bases:
            raise C.IncompatibleBasis(
                f"CROSSOVER_BASIS_MISSING: observation {label!r} declares no SourceBasis")
        bases = dict(obs.excitation_bases)
        reference_basis = bases[tuple(obs.excitation_names)[0]]
        for name in tuple(obs.excitation_names)[1:]:
            ok, reason = reference_basis.compatible_for_sum_with(bases[name])
            if not ok:
                raise C.IncompatibleBasis(
                    f"{TOKEN_CALIBRATION_REQUIRED}: observation {label!r} cannot prove one "
                    f"shared frame ({reason})")
        if tuple(sorted(bases[name].per_input for name in bases)) != \
                tuple(sorted(response.excitation_bases[name].per_input for name in bases)):
            raise C.IncompatibleBasis(
                f"CROSSOVER_BASIS_MISMATCH: observation {label!r} declares different per-input "
                "references than the on-axis response; a single study needs one admission")

        domain_id = str((obs.data_quality or {}).get("domain_id") or label)
        per_input = {name: bases[name].per_input for name in bases}
        fields = {name: np.asarray(values, dtype=np.complex128)
                  for name, values in obs.p_by_excitation.items()}
        count = int(next(iter(fields.values())).shape[1])
        directions = obs.observation_directions
        if directions is None or np.asarray(directions).shape[0] != count:
            raise C.SchemaError(
                f"CROSSOVER_ANGLE_UNDECLARED: observation {label!r} carries {count} samples but "
                "no matching observation_directions; the angular window cannot be declared and "
                "is refused rather than assumed")
        grid_dirs = np.asarray(directions, dtype=np.float64)
        calibration_id = None
        declared_calibration = dict(obs.physics_provenance or {}).get("calibration")
        if isinstance(declared_calibration, Mapping):
            calibration_id = declared_calibration.get("calibration_id")
        for index in range(count):
            azimuth, elevation = _angles_from_direction(grid_dirs[index])
            curves.append(_Curve(
                label=(label if count == 1 else
                       f"{label}#{index}|az{azimuth:+.1f}el{elevation:+.1f}"),
                domain_id=domain_id, azimuth_deg=azimuth, elevation_deg=elevation,
                fields={name: values[:, index:index + 1] for name, values in fields.items()},
                bases=bases, per_input=per_input,
                calibration_id=(None if calibration_id is None else str(calibration_id))))
    curves.sort(key=lambda curve: curve.label)
    if len({curve.label for curve in curves}) != len(curves):
        raise C.SchemaError("CROSSOVER_LABEL_COLLISION: two observations share one label")
    return curves


# --------------------------------------------------------------------------- metrics

def _resolve_on_axis(by_label: Mapping[str, _Curve], on_axis_label: str) -> str:
    """The curve that is the on-axis reference: the named one, else the +Z direction."""
    if on_axis_label in by_label:
        return on_axis_label
    candidates = [curve for curve in by_label.values()
                  if abs(curve.azimuth_deg) <= 1e-3 and abs(curve.elevation_deg) <= 1e-3]
    if len(candidates) == 1:
        return candidates[0].label
    raise C.DataQualityError(
        f"CROSSOVER_ON_AXIS_MISSING: no stored direction is on +Z (|az|,|el| <= 1e-3 deg) and "
        f"the literal label {on_axis_label!r} is absent; the on-axis reference cannot be "
        "guessed")


def _window_labels(curves: Sequence[_Curve], on_axis_label: str,
                   vertical: bool) -> list[str]:
    labels: list[str] = []
    for curve in curves:
        if curve.label == on_axis_label:
            continue
        if vertical:
            if (abs(curve.elevation_deg) >= _MIN_OFF_AXIS_DEG
                    and abs(curve.elevation_deg) <= _MAX_VERTICAL_DEG
                    and abs(curve.azimuth_deg) <= _MAX_HORIZONTAL_DEG):
                labels.append(curve.label)
        else:
            if (abs(curve.azimuth_deg) >= _MIN_OFF_AXIS_DEG
                    and abs(curve.azimuth_deg) <= _MAX_HORIZONTAL_DEG
                    and abs(curve.elevation_deg) <= _MAX_VERTICAL_DEG):
                labels.append(curve.label)
    return labels


#: Minimum stored samples inside a slope window; fewer makes the fit meaningless.
MIN_SLOPE_SAMPLES = 3


def _skirt_fit(freqs: np.ndarray, db: np.ndarray, lo: float, hi: float, *,
               band_hz: Sequence[float], excluded: np.ndarray) -> dict[str, Any]:
    """Least-squares dB/octave fit on the stored samples of one skirt window.

    Refused (reported ``UNAVAILABLE`` with a named token, never a number) when the window is not
    strictly inside the declared band, contains a null-masked stored sample, or holds fewer than
    :data:`MIN_SLOPE_SAMPLES` samples. The same routine serves the summed tilt and the filtered
    branches, so the two can never drift apart.
    """
    low_band, high_band = float(band_hz[0]), float(band_hz[1])
    window = (float(lo), float(hi))
    inside = _band_mask(freqs, lo, hi)
    result: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "window_hz": [window[0], window[1]],
        "n_samples": int(np.count_nonzero(inside)),
        "slope_db_oct": None,
        "reason": None,
    }
    if window[0] < low_band - 1e-9 or window[1] > high_band + 1e-9:
        result["reason"] = SLOPE_WINDOW_EDGE
        result["detail"] = (
            f"window {window[0]:g}-{window[1]:g} Hz is not inside the declared band "
            f"[{low_band:g}, {high_band:g}] Hz; a band-limited fit is not a skirt slope")
        return result
    excluded = np.asarray(excluded, dtype=bool)
    if np.any(excluded & inside):
        hits = [float(freqs[i]) for i in np.nonzero(excluded & inside)[0]]
        result["reason"] = SLOPE_WINDOW_NULL
        result["detail"] = (f"window contains null-masked stored sample(s) {hits} Hz; a "
                            "stored dip would be fitted as a slope")
        return result
    if result["n_samples"] < MIN_SLOPE_SAMPLES:
        result["reason"] = SLOPE_WINDOW_SPARSE
        result["detail"] = (f"{result['n_samples']} stored sample(s) in the window; "
                            f"{MIN_SLOPE_SAMPLES} are needed")
        return result
    slope = _slope_db_per_octave(freqs[inside], db[inside])
    if slope is None:
        result["reason"] = SLOPE_WINDOW_SPARSE
        result["detail"] = "the fit is degenerate"
        return result
    result.update({"status": "MEASURED", "slope_db_oct": float(slope)})
    return result


def _acoustic_slopes(freqs: np.ndarray, db_on_axis: np.ndarray, fc: float, *,
                     band_hz: Sequence[float], excluded: np.ndarray) -> dict[str, Any]:
    """**Total-response tilt** one octave either side of ``fc`` (legacy meaning, relabelled).

    This is the slope of the *summed* on-axis curve, not of a filtered branch: a flat allpass sum
    reports 0 dB/oct on both sides. It is kept because historic v1 reports used it, but the dict
    says ``meaning = TOTAL_RESPONSE_TILT`` and points at :func:`_branch_slopes`; the report never
    presents these numbers as acoustic branch slopes.
    """
    highpass = _skirt_fit(freqs, db_on_axis, fc / 2.0, fc, band_hz=band_hz, excluded=excluded)
    lowpass = _skirt_fit(freqs, db_on_axis, fc, 2.0 * fc, band_hz=band_hz, excluded=excluded)
    return {
        "highpass": highpass,
        "lowpass": lowpass,
        "highpass_db_oct": highpass["slope_db_oct"],
        "lowpass_db_oct": lowpass["slope_db_oct"],
        "status": ("MEASURED" if highpass["status"] == lowpass["status"] == "MEASURED"
                   else "UNAVAILABLE"),
        "meaning": "TOTAL_RESPONSE_TILT",
        "superseded_by": "branch_slopes",
        "label": "SUM_TILT",
        "note": ("slope of the summed on-axis response, NOT a filtered branch: a flat allpass "
                 "sum reports 0 dB/oct. Read branch_slopes for the acoustic HP/LP"),
        "method": "least squares of dB vs log2(f) on the stored samples inside fc/2..fc and "
                  "fc..2fc; refused when the window touches the band edge, contains a stored "
                  "null, or is too sparse",
    }


def _branch_slopes(*, freqs: np.ndarray, fc: float, band_hz: Sequence[float],
                   excluded: np.ndarray, horn_db: np.ndarray, woofer_db: np.ndarray,
                   sum_db: np.ndarray) -> dict[str, Any]:
    """Filtered **branch** slopes: horn high-pass and woofer low-pass (labelled SIMULATED).

    ``horn_db`` is ``20 log10|H_horn * F_hp|`` and ``woofer_db`` is ``20 log10|W_woofer * F_lp|``
    for this DSP point; the summed tilt over the same windows is carried beside them so the v1
    confusion (sum tilt reported as an acoustic branch) cannot recur.
    """
    horn_hp = _skirt_fit(freqs, horn_db, fc / 2.0, fc, band_hz=band_hz, excluded=excluded)
    woofer_lp = _skirt_fit(freqs, woofer_db, fc, 2.0 * fc, band_hz=band_hz, excluded=excluded)
    tilt_hp = _skirt_fit(freqs, sum_db, fc / 2.0, fc, band_hz=band_hz, excluded=excluded)
    tilt_lp = _skirt_fit(freqs, sum_db, fc, 2.0 * fc, band_hz=band_hz, excluded=excluded)
    for entry in (horn_hp, woofer_lp, tilt_hp, tilt_lp):
        entry["label"] = "SIMULATED"
    return {
        "horn_highpass": horn_hp,
        "woofer_lowpass": woofer_lp,
        "sum_tilt_highpass": tilt_hp,
        "sum_tilt_lowpass": tilt_lp,
        "horn_highpass_db_oct": horn_hp["slope_db_oct"],
        "woofer_lowpass_db_oct": woofer_lp["slope_db_oct"],
        "sum_tilt_highpass_db_oct": tilt_hp["slope_db_oct"],
        "sum_tilt_lowpass_db_oct": tilt_lp["slope_db_oct"],
        "status": ("MEASURED" if horn_hp["status"] == woofer_lp["status"] == "MEASURED"
                   else "UNAVAILABLE"),
        "label": "SIMULATED",
        "is_measurement": False,
        "method": ("least squares of dB vs log2(f) on the stored samples of the FILTERED horn "
                   "branch (fc/2..fc) and the FILTERED woofer branch (fc..2fc); the summed tilt "
                   "over the same windows is reported beside it"),
        "note": ("branch magnitudes from the same CPU recombination as the sum; SIMULATED, not "
                 "measured acoustics"),
    }


def _window_stats(freqs: np.ndarray, lo: float, hi: float, *, fc: float) -> dict[str, Any]:
    """Stored-sample adequacy of one frequency window: counts, gaps, coverage, skirts."""
    inside = _band_mask(freqs, lo, hi)
    values = np.asarray(freqs, dtype=np.float64)[inside]
    n = int(values.size)
    span = (math.log2(float(hi) / float(lo))
            if (float(lo) > 0.0 and float(hi) > float(lo)) else 0.0)
    gaps = np.diff(np.log2(values)) if n > 1 else np.zeros(0, dtype=np.float64)
    max_gap = float(np.max(gaps)) if gaps.size else float(span)
    covered = float(np.sum(gaps[gaps <= MAX_XO_GAP_OCT])) if gaps.size else 0.0
    coverage = float(min(1.0, covered / span)) if span > 0.0 else 1.0
    below = int(np.count_nonzero(values < float(fc) * (1.0 - 1e-12)))
    above = int(np.count_nonzero(values > float(fc) * (1.0 + 1e-12)))
    nearest = float(np.min(np.abs(np.log2(values / float(fc))))) if n else None
    return {
        "band_hz": [float(lo), float(hi)],
        "span_oct": float(span),
        "n_samples": n,
        "samples_hz": [float(v) for v in values],
        "n_below_fc": below,
        "n_above_fc": above,
        "nearest_sample_oct": nearest,
        "max_gap_oct": float(max_gap),
        "coverage_fraction": coverage,
        "coverage_definition": (
            "fraction of the window's octave span bracketed by stored samples at most "
            f"{MAX_XO_GAP_OCT:.4f} octave apart; edge margins are not counted (conservative)"),
        "minimum_samples": MIN_XO_WINDOW_SAMPLES,
        "minimum_side_samples": MIN_XO_SIDE_SAMPLES,
        "near_fc_oct": NEAR_FC_OCT,
        "max_gap_limit_oct": MAX_XO_GAP_OCT,
    }


def _ripple_block(*, freqs: np.ndarray, db: np.ndarray, lo: float, hi: float,
                  excluded: np.ndarray, fc: float, meaning: str) -> dict[str, Any]:
    """Raw **and** null-masked peak-to-peak ripple of one band, with both sample lists.

    ``raw_db`` is the primary quantity and the only one an admission may use. ``masked_db`` is a
    diagnostic that drops the bracketed stored-null samples; it is never allowed to admit a point
    whose raw samples say otherwise.
    """
    excluded = np.asarray(excluded, dtype=bool)
    band = _band_mask(freqs, lo, hi)
    kept = band & ~excluded
    stats = _window_stats(freqs, lo, hi, fc=fc)
    raw = _ptp(db[band])
    masked = _ptp(db[kept])
    masked_hz = [float(f) for f in freqs[band & excluded]]
    return {
        "band_hz": [float(lo), float(hi)],
        "meaning": str(meaning),
        "raw_db": raw,
        "masked_db": masked,
        "delta_db": (None if raw is None or masked is None else float(raw - masked)),
        "n_samples": int(np.count_nonzero(band)),
        "n_kept": int(np.count_nonzero(kept)),
        "samples_hz": stats["samples_hz"],
        "kept_hz": [float(f) for f in freqs[kept]],
        "masked_hz": masked_hz,
        "mask_reason": (None if not masked_hz else
                        "stored per-channel null sample(s) and their +/-1 bracket are excluded "
                        "from the masked diagnostic ONLY; the raw list is complete and primary"),
        "coverage_fraction": stats["coverage_fraction"],
        "max_gap_oct": stats["max_gap_oct"],
        "n_below_fc": stats["n_below_fc"],
        "n_above_fc": stats["n_above_fc"],
        "nearest_sample_oct": stats["nearest_sample_oct"],
        "status": "OK" if raw is not None else "UNAVAILABLE",
        "primary": "raw",
        "masked_role": "diagnostic",
    }


def _admissibility(*, fc: float, band_hz: Sequence[float], xo_stats: Mapping[str, Any],
                   common_stats: Mapping[str, Any], xo_block: Mapping[str, Any],
                   null_flag: Mapping[str, Any]) -> dict[str, Any]:
    """Whether this point's RAW samples can carry a strong crossover claim at all (P0-2)."""
    tokens: list[str] = []

    def _add(token: str) -> None:
        if token not in tokens:
            tokens.append(token)

    lo, hi = float(xo_block["band_hz"][0]), float(xo_block["band_hz"][1])
    if lo < float(band_hz[0]) - 1e-9 or hi > float(band_hz[1]) + 1e-9:
        _add(XO_WINDOW_OUTSIDE_BAND)
    if int(xo_stats["n_samples"]) < MIN_XO_WINDOW_SAMPLES:
        _add(XO_WINDOW_TOO_SPARSE)
    if (int(xo_stats["n_below_fc"]) < MIN_XO_SIDE_SAMPLES
            or int(xo_stats["n_above_fc"]) < MIN_XO_SIDE_SAMPLES):
        _add(XO_WINDOW_SKIRT_UNRESOLVED)
    nearest = xo_stats.get("nearest_sample_oct")
    if nearest is None or float(nearest) > NEAR_FC_OCT:
        _add(XO_WINDOW_NO_SAMPLE_NEAR_FC)
    if int(xo_stats["n_samples"]) >= 2 and float(xo_stats["max_gap_oct"]) > MAX_XO_GAP_OCT:
        _add(XO_WINDOW_GAP_UNRESOLVED)
    if int(common_stats["n_samples"]) < MIN_XO_WINDOW_SAMPLES:
        _add(COMMON_BAND_TOO_SPARSE)
    if (int(common_stats["n_samples"]) >= 2
            and float(common_stats["max_gap_oct"]) > MAX_XO_GAP_OCT):
        _add(COMMON_BAND_GAP_UNRESOLVED)
    if xo_block.get("raw_db") is None:
        _add(RAW_RIPPLE_UNAVAILABLE)
    if bool(null_flag.get("sparse")):
        _add(NULL_DETECTOR_SPARSE)
    status = "REFUSED" if tokens else "ADMISSIBLE"
    return {
        "status": status,
        "tokens": tokens,
        "strong_claim_refused": bool(tokens),
        "claim": (None if not tokens else
                  "no crossover optimum, no best point and no admission claim from this grid; "
                  "the raw sample lists above are the evidence"),
        "primary_metric": "xo_ripple.raw_db",
        "masked_is_not_an_admission_criterion": True,
        "thresholds": {
            "min_window_samples": MIN_XO_WINDOW_SAMPLES,
            "min_side_samples": MIN_XO_SIDE_SAMPLES,
            "near_fc_oct": NEAR_FC_OCT,
            "max_gap_oct": MAX_XO_GAP_OCT,
        },
        "xo_window": dict(xo_stats),
        "common_band": dict(common_stats),
        "fc_hz": float(fc),
    }


def _on_axis_notches(freqs: np.ndarray, reference_db: np.ndarray,
                     mask: np.ndarray) -> list[dict[str, Any]]:
    """Stored on-axis samples inside ``mask`` that are local notches, with their depth.

    A sample this far below *both* stored neighbours (:data:`ON_AXIS_NOTCH_DIP_DB`) is a notch,
    not a real axis response; the neighbours must themselves be finite. Edge samples have no
    two-sided bracket and are never flagged here (the 60 dB band-max guard still covers them).
    """
    ref = np.asarray(reference_db, dtype=np.float64)
    hits: list[dict[str, Any]] = []
    for i in np.nonzero(mask)[0]:
        if i <= 0 or i >= ref.size - 1:
            continue
        left, right, centre = ref[i - 1], ref[i + 1], ref[i]
        if not (np.isfinite(left) and np.isfinite(right) and np.isfinite(centre)):
            continue
        depth = float(min(left, right) - centre)
        if depth >= ON_AXIS_NOTCH_DIP_DB:
            hits.append({"index": int(i), "frequency_hz": float(freqs[i]),
                         "depth_db": depth})
    return hits


def _normalized_directivity(*, freqs: np.ndarray, totals_pa: Mapping[str, np.ndarray],
                            totals_db: Mapping[str, np.ndarray], on_axis_label: str,
                            window: Sequence[str], fc: float, band: np.ndarray,
                            excluded: np.ndarray) -> dict[str, Any]:
    """``D(theta,f) = 20 log10(|P(theta,f)| / |P(ref,f)|)`` and its crossover transition (P0-4).

    Removing the on-axis frequency response at every frequency is what makes this a directivity
    measure: a globally tilted but perfectly omni response reports ~0 dB. A division by an on-axis
    null would invent directivity, so the transition is refused when the on-axis curve has a
    spectral null -- deep (:data:`ON_AXIS_NULL_DEPTH_DB`) or a shallow local *notch*
    (:data:`ON_AXIS_NOTCH_DIP_DB`; a notch is not a real axis response) -- inside either skirt
    window.
    """
    low_hz, high_hz = fc / 2.0, 2.0 * fc
    result: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "method": "D(theta,f) = 20 log10(|P(theta,f)| / |P(reference,f)|), per stored frequency",
        "reference_label": on_axis_label,
        "low_window_hz": [low_hz, fc],
        "high_window_hz": [fc, high_hz],
        "normalized_transition_db": None,
        "transition_abs_db": None,
        "per_direction": {},
        "on_axis_null": {"detected": False, "threshold_db": ON_AXIS_NULL_DEPTH_DB,
                         "frequencies_hz": []},
        "reason": None,
        "detail": None,
        "legacy_field": "directivity_step_db (raw directional levels, superseded)",
    }
    if not window:
        result["reason"] = DIRECTIVITY_NO_OFF_AXIS
        result["detail"] = ("no declared off-axis direction inside the angular window; a "
                            "horizontal/vertical cut is required and none is inferred")
        return result
    # `D(theta,f)` is a ratio at the SAME frequency, so a stored per-channel null does not
    # invalidate it the way it invalidates an aggregate ripple; the on-axis null guard below is
    # what protects the division. Masking the bracket samples here would silently delete the
    # low skirt of the lowest crossover.
    low = _band_mask(freqs, low_hz, fc) & band
    high = _band_mask(freqs, fc, high_hz) & band
    if int(np.count_nonzero(low)) < 2 or int(np.count_nonzero(high)) < 2:
        result["reason"] = SLOPE_WINDOW_SPARSE
        result["detail"] = ("the crossover skirt window holds fewer than 2 usable stored "
                            "samples; a transition cannot be fitted")
        return result
    reference = np.abs(np.asarray(totals_pa[on_axis_label], dtype=np.complex128)[:, 0])
    reference_db = np.asarray(totals_db[on_axis_label], dtype=np.float64)
    band_ref = _finite(reference_db[band])
    if band_ref.size:
        null_mask = reference_db < (float(np.max(band_ref)) - ON_AXIS_NULL_DEPTH_DB)
        hits = [float(freqs[i]) for i in np.nonzero(null_mask & (low | high))[0]]
        notches = _on_axis_notches(freqs, reference_db, low | high)
        if hits or notches:
            result["on_axis_null"] = {
                "detected": True,
                "threshold_db": ON_AXIS_NULL_DEPTH_DB,
                "notch_dip_db": ON_AXIS_NOTCH_DIP_DB,
                "frequencies_hz": hits or [n["frequency_hz"] for n in notches],
                "notches": notches,
            }
            result["reason"] = DIRECTIVITY_ON_AXIS_NULL
            result["detail"] = (
                "the on-axis response is a null or a local notch inside the skirt window; "
                "dividing by it would invent directivity, so no normalized transition is "
                "reported")
            return result
    denominator = np.maximum(reference, _DB_FLOOR)
    low_idx = np.nonzero(low)[0]
    high_idx = np.nonzero(high)[0]
    per_direction: dict[str, Any] = {}
    pooled_low: list[np.ndarray] = []
    pooled_high: list[np.ndarray] = []
    for label in window:
        field = np.abs(np.asarray(totals_pa[label], dtype=np.complex128)[:, 0])
        normalized_db = 20.0 * np.log10(np.maximum(field, _DB_FLOOR) / denominator)
        low_mean = _ptp_mean(normalized_db[low_idx])
        high_mean = _ptp_mean(normalized_db[high_idx])
        per_direction[label] = {
            "low_mean_db": low_mean,
            "high_mean_db": high_mean,
            "step_db": (None if low_mean is None or high_mean is None
                        else float(high_mean - low_mean)),
        }
        pooled_low.append(normalized_db[low_idx])
        pooled_high.append(normalized_db[high_idx])
    low_all = _ptp_mean(np.concatenate(pooled_low)) if pooled_low else None
    high_all = _ptp_mean(np.concatenate(pooled_high)) if pooled_high else None
    if low_all is None or high_all is None:
        result["per_direction"] = per_direction
        result["reason"] = SLOPE_WINDOW_SPARSE
        result["detail"] = "no finite normalized samples in one of the skirt windows"
        return result
    step = float(high_all - low_all)
    result.update({
        "status": "MEASURED",
        "normalized_transition_db": step,
        "transition_abs_db": abs(step),
        "pooled_low_mean_db": float(low_all),
        "pooled_high_mean_db": float(high_all),
        "per_direction": per_direction,
        "meaning": "how the off-axis response changes through the crossover, after removing the "
                   "on-axis frequency response",
    })
    return result


def _ptp_mean(values: np.ndarray) -> float | None:
    finite = _finite(values)
    return float(np.mean(finite)) if finite.size else None


def _seat_variation_block(*, freqs: np.ndarray, totals_pa: Mapping[str, np.ndarray],
                          on_axis_label: str, window: Sequence[str],
                          mask: np.ndarray) -> dict[str, Any]:
    """Per-frequency seat-to-seat spread across the actual probes (P0-5).

    At each stored frequency the spread is ``max_theta D - min_theta D`` over the declared
    directions, where ``D`` is the normalized angular response. That is a real per-frequency
    variation, not a mean-of-means; the coverage loss (mean ``D`` per direction) is reported
    separately so the two cannot be confused.
    """
    indices = np.nonzero(np.asarray(mask, dtype=bool))[0]
    out: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "metric": "per-frequency spread of D(theta,f) across the declared probe directions",
        "worst_db": None, "p50_db": None, "p90_db": None, "p95_db": None,
        "worst_angle_deg": None, "worst_freq_hz": None,
        "n_samples": int(indices.size), "directions": list(window),
        "coverage_loss_db": {},
        "worst_coverage_loss_db": None,
        "note": ("per-frequency across probes, worst + quantiles; a mean over directions would "
                 "hide a frequency-local cancellation"),
    }
    if not window or indices.size < 1:
        out["reason"] = DIRECTIVITY_NO_OFF_AXIS
        return out
    reference = np.maximum(np.abs(np.asarray(totals_pa[on_axis_label],
                                            dtype=np.complex128)[:, 0]), _DB_FLOOR)
    spread: list[float] = []
    worst = None
    for index in indices:
        values = {}
        for label in window:
            field = abs(complex(np.asarray(totals_pa[label], dtype=np.complex128)[index, 0]))
            values[label] = 20.0 * math.log10(max(field, _DB_FLOOR) / float(reference[index]))
        high_label = max(values, key=lambda k: (values[k], k))
        low_label = min(values, key=lambda k: (values[k], k))
        value = float(values[high_label] - values[low_label])
        spread.append(value)
        key = (value, float(freqs[index]), low_label)
        if worst is None or key > worst[0]:
            worst = (key, low_label, high_label, float(freqs[index]), value)
    array = np.asarray(spread, dtype=np.float64)
    out.update({
        "status": "MEASURED",
        "worst_db": float(np.max(array)),
        "p50_db": float(np.percentile(array, 50)),
        "p90_db": float(np.percentile(array, 90)),
        "p95_db": float(np.percentile(array, 95)),
    })
    if worst is not None:
        _key, low_label, high_label, freq_hz, value = worst
        out["worst_freq_hz"] = freq_hz
        out["worst_angle_deg"] = {"low_direction": low_label, "high_direction": high_label}
    return out


def _coverage_loss(*, totals_pa: Mapping[str, np.ndarray], on_axis_label: str,
                   window: Sequence[str], mask: np.ndarray) -> dict[str, Any]:
    """Mean normalized angular response per direction: coverage loss, not cancellation."""
    indices = np.nonzero(np.asarray(mask, dtype=bool))[0]
    if not window or indices.size == 0:
        return {"status": "UNAVAILABLE", "reason": DIRECTIVITY_NO_OFF_AXIS, "per_direction_db": {}}
    reference = np.maximum(np.abs(np.asarray(totals_pa[on_axis_label],
                                            dtype=np.complex128)[:, 0]), _DB_FLOOR)
    per_direction: dict[str, float] = {}
    per_direction_mean: dict[str, float] = {}
    for label in window:
        field = np.abs(np.asarray(totals_pa[label], dtype=np.complex128)[:, 0])
        normalized_db = 20.0 * np.log10(np.maximum(field, _DB_FLOOR) / reference)
        finite = _finite(normalized_db[indices])
        if finite.size:
            # The MEDIAN is the coverage loss: a single deep frequency does not drag a coverage
            # statement, and its depth is reported by the null detector / seat spread instead.
            per_direction[label] = float(np.median(finite))
            per_direction_mean[label] = float(np.mean(finite))
    worst = min(per_direction.values()) if per_direction else None
    return {
        "status": "MEASURED" if per_direction else "UNAVAILABLE",
        "per_direction_db": per_direction,
        "per_direction_mean_db": per_direction_mean,
        "worst_db": worst,
        "statistic": "median over the crossover window (robust to a frequency-local null)",
        "mean_is_contaminated_by_local_dips": True,
        "meaning": ("median D(theta,f) over the crossover window: a level/coverage loss, NOT an "
                    "inter-channel cancellation"),
        "incoherent_reference": ("a coherent sum can never exceed the incoherent channel-power "
                                 "sum; the deficit against that sum is vertical_cancel_*"),
    }


def _eq_demand(*, freqs: np.ndarray, on_axis_db: np.ndarray, band: np.ndarray,
               ranges: C.DspRanges) -> dict[str, Any]:
    """Uncapped EQ requirement, the feasible (capped) one and the residual after the cap (P0-6)."""
    out: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "band_hz": None,
        "smoothing_octaves": 1.0 / 3.0,
        "uncapped_max_boost_db": None,
        "uncapped_max_cut_db": None,
        "cap_db": float(ranges.peq_max_boost_db),
        "feasible_max_boost_db": None,
        "residual_after_cap_db": None,
        "clipped": False,
        "clipped_frequencies_hz": [],
        "method": ("third-octave power smoothing of the on-axis curve, demand = band mean - "
                   "smoothed level; the boost cap is applied only to the feasible number, so a "
                   "clipped requirement stays visible"),
    }
    if int(np.count_nonzero(band)) < 3:
        out["reason"] = SLOPE_WINDOW_SPARSE
        return out
    smooth = meh_dsp.smooth_oct(freqs[band], on_axis_db[band], 1.0 / 3.0)
    finite = np.isfinite(smooth)
    if not np.any(finite):
        out["reason"] = SLOPE_WINDOW_SPARSE
        return out
    demand = float(np.mean(smooth[finite])) - smooth
    boost = max(0.0, float(np.max(demand[finite])))
    cut = min(0.0, float(np.min(demand[finite])))
    cap = float(ranges.peq_max_boost_db)
    feasible = min(boost, cap)
    residual = max(0.0, boost - cap)
    clipped_hz = [float(f) for f, value in zip(freqs[band][finite], demand[finite])
                  if value > cap + 1e-12]
    out.update({
        "status": "MEASURED",
        "band_hz": [float(freqs[band][0]), float(freqs[band][-1])],
        "uncapped_max_boost_db": boost,
        "uncapped_max_cut_db": cut,
        "feasible_max_boost_db": feasible,
        "residual_after_cap_db": residual,
        "clipped": bool(residual > 1e-9),
        "clipped_frequencies_hz": clipped_hz,
    })
    return out


def _null_detector(*, freqs: np.ndarray, totals_db: Mapping[str, np.ndarray],
                   on_axis_label: str, window: Sequence[str], fc: float) -> dict[str, Any]:
    """Off-axis cancellation detector with an audited sign and worst-direction selection (P0-7).

    A dip is measured **below that direction's own crossover-band mean** and reported POSITIVE, so
    the deeper dip has the larger value and ``worst = max(dips)`` is the worst direction. The v1
    report of ``case-dedea434`` listed ``v-30`` (-2.946 dB, the *shallower* of the two) as worst
    while ``v+30`` reached -4.793 dB; that came from feeding the raw normalized minima into a
    ``max``. The sign convention is stated on every result, and a window with fewer than
    :data:`MIN_NULL_SAMPLES` stored samples cannot claim the absence of a null.
    """
    low_hz, high_hz = fc * 2.0 ** -0.5, fc * 2.0 ** 0.5
    band = _band_mask(freqs, low_hz, high_hz)
    n_samples = int(np.count_nonzero(band))
    out: dict[str, Any] = {
        "status": "SCREEN_ONLY",
        "axis": "crossover_physics",
        "band_hz": [float(low_hz), float(high_hz)],
        "n_samples": n_samples,
        "threshold_db": NULL_DIP_DB,
        "smoothness_db": NULL_SMOOTHNESS_DB,
        "worst_direction": None,
        "worst_dip_db": 0.0,
        "worst_freq_hz": None,
        "dips_db": {},
        "dips": {},
        "on_axis_ripple_db": None,
        "sign_convention": ("positive dB = dip below that direction's own crossover-band mean; "
                            "worst = max(dip), so a deeper null has a larger value"),
        "reference": "per-direction crossover-band mean (removes a constant coverage offset)",
        "sparse": False,
        "proves_absence": False,
        "minimum_samples": MIN_NULL_SAMPLES,
        "detail": None,
        "supersedes": ("v1 score.flag_off_axis_cancellation sign/selection; recorded case-"
                       "dedea434 listed the shallower v-30 as worst"),
    }
    if not window:
        out["detail"] = "no declared off-axis observation; on-axis only"
        out["worst_drop_db"] = 0.0
        return out
    if n_samples < MIN_NULL_SAMPLES:
        out["status"] = "SCREEN_ONLY"
        out["sparse"] = True
        out["token"] = NULL_DETECTOR_SPARSE
        out["worst_drop_db"] = 0.0
        out["detail"] = (f"only {n_samples} stored sample(s) inside the crossover band "
                         f"[{low_hz:g}, {high_hz:g}] Hz (minimum {MIN_NULL_SAMPLES}); a sparse "
                         "window can neither show nor exclude a narrow null")
        return out
    on_values = np.asarray(totals_db[on_axis_label], dtype=np.float64)[band]
    on_ripple = _ptp(on_values)
    out["on_axis_ripple_db"] = on_ripple
    if on_ripple is None or float(on_ripple) > NULL_SMOOTHNESS_DB:
        out["worst_drop_db"] = 0.0
        out["detail"] = (f"on-axis ripple {on_ripple:.3f} dB exceeds smoothness "
                         f"{NULL_SMOOTHNESS_DB:.3f} dB; null detector not applicable"
                         if on_ripple is not None else
                         "too few finite on-axis samples to judge smoothness")
        return out
    dips: dict[str, float] = {}
    worst: tuple[float, str, float] | None = None
    for label in window:
        values = np.asarray(totals_db[label], dtype=np.float64)[band]
        finite = values[np.isfinite(values)]
        if finite.size == 0:
            continue
        deviation = finite - float(np.mean(finite))
        dip = float(max(0.0, -float(np.min(deviation))))
        dips[label] = dip
        index = int(np.argmin(deviation))
        freq = float(np.asarray(freqs, dtype=np.float64)[band][np.isfinite(values)][index])
        if worst is None or (dip, label) > (worst[0], worst[1]):
            worst = (dip, label, freq)
    out["dips_db"] = dict(sorted(dips.items()))
    out["dips"] = dict(sorted(dips.items()))
    if worst is not None:
        out["worst_direction"] = worst[1]
        out["worst_dip_db"] = float(worst[0])
        out["worst_freq_hz"] = float(worst[2])
        out["worst_drop_db"] = float(worst[0])
    if worst is not None and float(worst[0]) > NULL_DIP_DB:
        out["status"] = "FAIL: vertical/oblique null"
        out["detail"] = (f"on-axis smooth (ripple {on_ripple:.3f} dB) but {worst[1]} dips "
                         f"{worst[0]:.3f} dB > {NULL_DIP_DB:.3f} dB below its own band mean in "
                         "the crossover band")
    else:
        out["status"] = "PASS"
        out["proves_absence"] = True
        out["detail"] = "no off-axis dip exceeds the threshold in the crossover band"
    return out


def _phase_alignment_seed(*, freqs: np.ndarray, curve: _Curve, fc: float) -> dict[str, Any]:
    """Analytic relative-delay seed from the unfiltered channel phases at the nearest sample."""
    names = tuple(sorted(curve.fields))
    channels = {}
    for name in names:
        channels[channel_for_excitation(name)] = name
    if set(channels) != {"horn", "woofer"}:
        return {"status": "UNAVAILABLE", "reason": "needs one horn and one woofer excitation"}
    index = int(np.argmin(np.abs(np.asarray(freqs, dtype=np.float64) - float(fc))))
    horn = complex(np.asarray(curve.fields[channels["horn"]][index, 0], dtype=np.complex128))
    woofer = complex(np.asarray(curve.fields[channels["woofer"]][index, 0], dtype=np.complex128))
    if abs(horn) <= 0.0 or abs(woofer) <= 0.0:
        return {"status": "UNAVAILABLE", "reason": "a channel is zero at the crossover sample"}
    # Contract sign (contracts.DspPoint, dsp.filter_bank): ``relative_delay_ms`` delays the
    # HORN (positive = horn later) as exp(-j 2 pi f tau).  Under exp(+j omega t) a horn that
    # LEADS by tau carries phase +2 pi f tau, so the seed is arg(horn) - arg(woofer).  The
    # former arg(w) - arg(h) was the opposite sign (WP7a section 3.1 row 11 / D-06).
    delta = math.atan2(horn.imag, horn.real) - math.atan2(woofer.imag, woofer.real)
    delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
    delay_ms = math.degrees(delta) / (360.0 * float(fc)) * 1e3
    return {
        "status": "MEASURED",
        "freq_hz": float(np.asarray(freqs, dtype=np.float64)[index]),
        "relative_delay_ms": float(delay_ms),
        "source": ("unfiltered calibrated channel phases at the stored sample nearest fc; a "
                   "seed for where to look, not an optimum; sign matches DspPoint"),
        "phase_deg_per_ms": float(360.0 * float(fc) * 1e-3),
    }


def _refine_delay(*, freqs: np.ndarray, curve: _Curve,
                  candidates: Sequence[Mapping[str, Any]],
                  ranges: C.DspRanges) -> dict[str, Any]:
    """Bounded local delay scan at :data:`FINE_DELAY_STEP_MS` around each coarse candidate."""
    lo, hi = float(ranges.relative_delay_ms_range[0]), float(ranges.relative_delay_ms_range[1])
    out: dict[str, Any] = {
        "status": "MEASURED",
        "fine_step_ms": FINE_DELAY_STEP_MS,
        "half_span_ms": FINE_DELAY_HALF_SPAN_MS,
        "delay_range_ms": [lo, hi],
        "coarse_step_ms": float("nan"),
        "coarse_step_phase_deg": {},
        "argument": ("a coarse delay step is a phase step: 0.5 ms at 800 Hz is 144 deg of phase, "
                     "so a 3-value delay grid is not a time alignment"),
        "candidates": [],
        "note": ("local diagnostic only; it adds no grid points to the study and cannot promote "
                 "a point into the admissible set"),
    }
    for candidate in list(candidates)[:MAX_DELAY_REFINEMENTS]:
        fc = float(candidate["fc_hz"])
        base = C.DspPoint(crossover_type=str(candidate["order"]), xo_hz=fc,
                          gain_db_woofer=0.0, gain_db_horn=float(candidate["gain_db_horn"]),
                          relative_delay_ms=float(candidate["relative_delay_ms"]),
                          polarity_woofer=float(candidate["polarity_woofer"]),
                          peq_bands_woofer=())
        window = _band_mask(freqs, fc * 2.0 ** -0.5, fc * 2.0 ** 0.5)
        start = max(lo, float(candidate["relative_delay_ms"]) - FINE_DELAY_HALF_SPAN_MS)
        stop = min(hi, float(candidate["relative_delay_ms"]) + FINE_DELAY_HALF_SPAN_MS)
        steps = int(math.floor((stop - start) / FINE_DELAY_STEP_MS + 1e-9))
        best: tuple[float, float] | None = None
        for step in range(steps + 1):
            delay = round(start + step * FINE_DELAY_STEP_MS, 9)
            point = dataclasses.replace(base, relative_delay_ms=float(delay))
            raw_bank = DSP.filter_bank(point, freqs, ranges=ranges)
            bank = {name: raw_bank[channel_for_excitation(name)] for name in curve.fields}
            total = combine.combine(
                _curve_response(curve, freqs), bank,
                {name: 1.0 for name in curve.fields}).p_total
            if total is None:  # pragma: no cover - combine sets p_total on success
                continue
            ripple = _ptp(_db(np.asarray(total, dtype=np.complex128)[:, 0])[window])
            if ripple is None:
                continue
            if best is None or ripple < best[0] - 1e-12:
                best = (float(ripple), float(delay))
        out["candidates"].append({
            "fc_hz": fc,
            "order": str(candidate["order"]),
            "polarity_woofer": float(candidate["polarity_woofer"]),
            "gain_db_horn": float(candidate["gain_db_horn"]),
            "coarse_delay_ms": float(candidate["relative_delay_ms"]),
            "coarse_raw_ripple_db": float(candidate["raw_ripple_db"]),
            "fine_best_delay_ms": None if best is None else best[1],
            "fine_raw_ripple_db": None if best is None else best[0],
            "improvement_db": (None if best is None
                               else float(candidate["raw_ripple_db"]) - best[0]),
            "refinement_clipped_to_dsp_range": bool(
                start <= lo + 1e-12 or stop >= hi - 1e-12),
        })
    return out


def _deficit_db(reference_power: np.ndarray, total_power: np.ndarray) -> np.ndarray:
    """``10 log10(reference_power / total_power)``, clipped at 0 dB and at a declared cap.

    A coherent sum cannot exceed the incoherent channel-power sum into the *same* direction
    only in the LR2 (power-complementary) sense; for an allpass-summing LR4 the ratio is below
    unity near the crossover, so 0 dB is a floor, not an equality. A numerical null is reported
    at :data:`MAX_CANCEL_DEFICIT_DB` (a 120 dB cancellation), never as inf/NaN: silently dropping
    the deepest sample would hide exactly the defect the metric exists to find.
    """
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(total_power > _DB_FLOOR ** 2,
                         reference_power / np.maximum(total_power, _DB_FLOOR ** 2),
                         np.nan)
    out = 10.0 * np.log10(np.maximum(ratio, 1.0))
    null = np.isnan(out) & (np.asarray(reference_power) > 0.0)
    out[null] = MAX_CANCEL_DEFICIT_DB
    return out


def _bracketed_nulls(freqs: np.ndarray, channel_db: Mapping[str, np.ndarray],
                     band: np.ndarray) -> list[dict[str, Any]]:
    """Stored per-channel nulls: deep **and** a local minimum, with their stored bracket samples.

    A sample must be more than :data:`NULL_DEPTH_DB` below the channel's band median *and* at
    least :data:`NULL_LOCAL_DIP_DB` below both stored neighbours, so a monotonic low-frequency
    roll-off (a horn channel at the band edge is 20+ dB down yet not a null) is not mislabelled as
    a cancellation and does not mask legitimate samples.
    """
    indices = np.nonzero(band)[0]
    entries: list[dict[str, Any]] = []
    if indices.size < 3:
        return entries
    band_freqs = freqs[indices]
    for name in sorted(channel_db):
        values = np.asarray(channel_db[name], dtype=np.float64)[indices]
        finite = np.isfinite(values)
        if int(np.count_nonzero(finite)) < 3:
            continue
        median = float(np.median(values[finite]))
        for position in range(1, values.size - 1):
            value = values[position]
            left = values[position - 1]
            right = values[position + 1]
            if not (math.isfinite(value) and math.isfinite(left) and math.isfinite(right)):
                continue
            if value > median - NULL_DEPTH_DB:
                continue
            if value > min(left, right) - NULL_LOCAL_DIP_DB:
                continue
            entries.append({
                "channel": name,
                "freq_hz": float(band_freqs[position]),
                "bracket_hz": [float(band_freqs[position - 1]),
                               float(band_freqs[position + 1])],
                "depth_below_band_median_db": float(median - value),
                "local_dip_db": float(min(left, right) - value),
                "resolved": False,
                "note": "bracketed stored sample; its true depth/position are not resolved by "
                        "this grid and are never interpolated",
            })
    entries.sort(key=lambda item: (item["freq_hz"], item["channel"]))
    return entries


def _null_excluded_mask(freqs: np.ndarray, nulls: Sequence[Mapping[str, Any]]) -> np.ndarray:
    excluded = np.zeros(freqs.shape, dtype=bool)
    for entry in nulls:
        index = int(np.argmin(np.abs(freqs - float(entry["freq_hz"]))))
        lo = max(0, index - NULL_BRACKET_SAMPLES)
        hi = min(freqs.size, index + NULL_BRACKET_SAMPLES + 1)
        excluded[lo:hi] = True
    return excluded


# --------------------------------------------------------------------------- channel routing

def channel_for_excitation(name: str) -> str:
    """Map a Boundary Lab excitation id to the DSP channel it drives.

    Mirrors the documented mapping in the parent-owned :mod:`hornlab_search.system.reference`
    (``horn`` takes the high-pass, the voltage/vented driver port the low-pass). A public helper
    on :mod:`hornlab_search.system.dsp` would remove this duplication; that module is not owned
    by this lane, so the mapping is repeated here and reported as an integration request.
    """
    lowered = str(name).lower()
    if "horn" in lowered:
        return "horn"
    if any(token in lowered for token in ("woofer", "voltage", "driver", "vented")):
        return "woofer"
    raise C.DataQualityError(
        f"CROSSOVER_CHANNEL_UNRECOGNISED: excitation {name!r} is neither a horn nor a "
        "woofer/voltage port; a crossover cannot be routed to an unknown channel")


# --------------------------------------------------------------------------- the study

#: The two closed terminal-transfer source bases of :func:`preview_terminal_sum`.
#: ``diagnostic`` is the existing relative two-terminal replay (no validated terminal claim);
#: ``validated_terminal`` additionally requires evidence that each stored field already is a
#: passive-inclusive **voltage-terminal** transfer. No new contract key is introduced: the check
#: reads the Boundary Lab result provenance (:mod:`boundarylab.bl_results`) and the frozen
#: calibration vocabulary only.
TERMINAL_TRANSFER_BASES: tuple[str, ...] = ("diagnostic", "validated_terminal")

#: Refusal tokens (messages are ``"<TOKEN>: detail"``), so a caller/test can match a reason.
TOKEN_TERMINAL_UNPROVEN = "CROSSOVER_TERMINAL_TRANSFER_UNPROVEN"
TOKEN_TERMINAL_MISMATCH = "CROSSOVER_TERMINAL_TRANSFER_MISMATCH"
TOKEN_TERMINAL_NOT_VALIDATED = "CROSSOVER_TERMINAL_TRANSFER_NOT_VALIDATED"
TOKEN_INDEPENDENT_PORT = "CROSSOVER_INDEPENDENT_PORT_REFUSED"
TOKEN_WOOFER_TERMINAL = "CROSSOVER_WOOFER_TERMINAL_INVALID"

#: Boundary Lab solve kinds whose voltage-port column already carries the coupled driver,
#: cabinet and port (the passive network is inside the solve, not a post-hoc matrix).
TERMINAL_SOLVE_KINDS: tuple[str, ...] = ("coupled_bem_fem", "coupled_fem_bem_lem")

#: Real (non-synthetic) declared sources of a complex terminal transfer. ``synthetic`` is
#: deliberately absent: a synthetic driver model cannot prove a passive-inclusive terminal.
TERMINAL_TRANSFER_SOURCES: tuple[str, ...] = (
    "measured", "identified", "documented_physical_model")

#: Scenario level policies that can carry a per-volt terminal claim (frozen calibration
#: vocabulary: ``PER_VOLT_NOT_PER_WATT`` / ``PER_VOLT_VALIDATED``). A relative-only sandbox
#: (``GEOMETRY_NORMALIZED`` / ``SYNTHETIC_DRIVER_SCENARIO`` / legacy ``UNSPECIFIED``) cannot.
_TERMINAL_SPL_POLICIES: tuple[str, ...] = ("PER_VOLT_NOT_PER_WATT", "PER_VOLT_VALIDATED")


def _hex_digest(value: Any) -> str | None:
    """Return ``value`` when it is a 64-hex digest, else ``None`` (never a guessed digest)."""
    text = str(value or "")
    return text if len(text) == 64 and all(c in "0123456789abcdef" for c in text.lower()) else None


def terminal_transfer_provenance(response: C.SystemResponse,
                                 record: Any) -> dict[str, Any]:
    """Validate and return the passive-inclusive terminal-transfer provenance, or refuse.

    This is the **only** accepted source basis for a validated terminal claim. It refuses with
    :data:`TOKEN_TERMINAL_UNPROVEN` when no artifact proves the basis and with
    :data:`TOKEN_TERMINAL_MISMATCH` when an artifact is present but says something else (a
    normal-velocity port, an uncoupled solve, a partial result, a relative-only calibration
    scenario, a frequency-flat unit rescale); a producer commit that is
    not bound to the bytes of the manifest the result addresses is refused with the calibration
    helper's own token (``CALIBRATION_TERMINAL_PRODUCER_MANIFEST_MISSING`` / ``_UNREADABLE`` /
    ``_DIGEST_MISMATCH`` / ``_PRODUCER_COMMIT_MISSING`` / ``_PRODUCER_COMMIT_INVALID``). Names are
    never accepted as evidence; the checks read the recorded port basis, solve kind, digests,
    manifest bytes and scenario.

    Accepted bases, both of which must declare one target per volt:

    * ``bl_coupled_voltage_port`` — a ``boundary_lab_headless_result`` whose ``bl_result`` says
      ``status: complete``, ``solve_kind`` in :data:`TERMINAL_SOLVE_KINDS``, carries the manifest
      and compiled-system digests, the source pins, and a recorded ``unit_conversion`` per
      excitation with ``to_per_input == "V_rms"``. The producer commit is not taken from the
      block and never from this machine's installed Boundary Lab revision: it is read from the
      retained manifest the block addresses by digest, through
      :func:`calibration.require_coupled_all_vrms_terminal` (the single implementation of that
      rule, so this gate and that helper cannot disagree). ``bl_install_commit`` is recorded as
      ``reader_commit_used`` metadata only and admits nothing. The coupled solve then includes the
      passive driver/cabinet/port network by construction (it is not re-derived here).
    * ``measured_complex_terminal_transfer`` — a ``user_complex`` calibration record whose
      declared ``driver_transfer_source`` is real (measured/identified/documented physical
      model), with every channel declared ``input_unit == "V_rms"``.

    Both cases additionally require every response excitation to be Pa per ``V_rms`` and the
    record to validate against the response grid, band, frame and identities
    (:func:`calibration.validate_calibration`), so a calibration, frame or grid mismatch cannot
    pass. Nothing here fits a transfer, interpolates or averages.
    """
    from . import calibration

    if not isinstance(record, calibration.CalibrationRecord):
        raise C.DataQualityError(
            f"{TOKEN_TERMINAL_UNPROVEN}: a validated terminal basis needs an explicit "
            f"CalibrationRecord scenario, got {type(record).__name__}")
    names = tuple(str(name) for name in (response.excitation_names or ()))
    if not names:
        raise C.DataQualityError(f"{TOKEN_TERMINAL_UNPROVEN}: the response declares no terminals")
    for name in names:
        basis = dict(response.excitation_bases or {}).get(name)
        per_input = getattr(basis, "per_input", None)
        if per_input != "V_rms":
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_UNPROVEN}: terminal {name!r} is stored Pa per {per_input!r}, "
                "not a voltage terminal; a normal-velocity port needs an actual motor/throat "
                "load mapping before it can be called a terminal transfer")
    if str(response.fidelity) == "SCREEN_MAGNITUDE":
        raise C.DataQualityError(
            f"{TOKEN_TERMINAL_UNPROVEN}: a magnitude-only screen carries no complex terminal "
            "transfer")

    spec = calibration.require_scenario_sum(record)
    if spec.spl_policy not in _TERMINAL_SPL_POLICIES:
        raise C.DataQualityError(
            f"{TOKEN_TERMINAL_UNPROVEN}: calibration scenario {spec.scenario!r} has level policy "
            f"{spec.spl_policy!r}; a passive-inclusive terminal transfer needs one of "
            f"{list(_TERMINAL_SPL_POLICIES)} (declared per 1 V RMS), not a relative-only sandbox")

    # Grid, band, identities and the channel set are the frozen calibration contract's check.
    calibration.validate_calibration(response, record)
    channels = dict(record.channels)
    for name in names:
        channel = dict(channels.get(name) or {})
        if str(channel.get("input_unit")) != "V_rms":
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_MISMATCH}: calibration channel {name!r} declares "
                f"input_unit {channel.get('input_unit')!r}, not 'V_rms'")

    prov = dict(response.physics_provenance or {})
    payload: dict[str, Any] = {
        "basis": "validated_terminal",
        "terminals": {
            name: {
                "per_input": "V_rms",
                "input_unit": "V_rms",
                "angular_frame": getattr(response.excitation_bases[name], "angular_frame", None),
                "distance_m": getattr(response.excitation_bases[name], "distance_m", None),
                "origin_xyz_m": getattr(response.excitation_bases[name], "origin_xyz_m", None),
                "source_geometry_hash": getattr(
                    response.excitation_bases[name], "source_geometry_hash", None),
            }
            for name in names
        },
        "grid": {
            "samples": int(np.asarray(response.frequencies_hz).size),
            "first_hz": float(np.asarray(response.frequencies_hz)[0]),
            "last_hz": float(np.asarray(response.frequencies_hz)[-1]),
            "interpolated": False,
        },
        "calibration": {
            "calibration_id": calibration.calibration_id(record),
            "kind": record.kind,
            "quality": record.quality,
            "scenario": spec.scenario,
            "spl_policy": spec.spl_policy,
            "validity_band_hz": list(record.validity_band_hz),
        },
        "passive_effects": (
            "declared inside the stored terminal transfer; this preview applies the recorded "
            "transfer once and models no network of its own"),
    }

    if prov.get("source") == "boundary_lab_headless_result":
        bl = prov.get("bl_result")
        if not isinstance(bl, Mapping):
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_UNPROVEN}: a Boundary Lab response declares no bl_result "
                "block, so its port basis, solve kind and digests cannot be audited")
        if str(bl.get("status")) != "complete":
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_MISMATCH}: bl_result.status is {bl.get('status')!r}, not "
                "'complete'; an incomplete result is not a terminal transfer")
        solve_kind = str(bl.get("solve_kind") or "")
        if solve_kind not in TERMINAL_SOLVE_KINDS:
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_MISMATCH}: bl_result.solve_kind {solve_kind!r} is not one of "
                f"{list(TERMINAL_SOLVE_KINDS)}; an exterior/decoupled solve does not carry the "
                "passive terminal network")
        manifest = _hex_digest(bl.get("manifest_sha256"))
        compiled = _hex_digest(bl.get("compiled_system_sha256"))
        if not manifest or not compiled:
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_UNPROVEN}: bl_result lacks the manifest/compiled-system "
                "sha256 digests that identify the solved artifact")
        # The reader's installed revision is metadata about THIS machine, never an admission.
        reader_commit = str(bl.get("bl_install_commit") or "")
        if not tuple(bl.get("source_pins") or ()):
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_UNPROVEN}: bl_result records no source pins, so the schema the "
                "ports were read with is unattributable")
        conversions = {str(entry.get("excitation_id")): entry
                       for entry in (prov.get("unit_conversion") or ())
                       if isinstance(entry, Mapping)}
        for name in names:
            entry = conversions.get(name)
            if entry is None:
                raise C.DataQualityError(
                    f"{TOKEN_TERMINAL_UNPROVEN}: no recorded unit conversion for terminal "
                    f"{name!r}; the stored basis cannot be proven to be Pa per V_rms")
            if (str(entry.get("from_per_input")) != "V_rms"
                    or str(entry.get("to_per_input")) != "V_rms"
                    or str(entry.get("to_unit")) != "Pa"):
                raise C.DataQualityError(
                    f"{TOKEN_TERMINAL_MISMATCH}: terminal {name!r} was converted "
                    f"{entry.get('from_per_input')!r} -> {entry.get('to_per_input')!r} "
                    f"{entry.get('to_unit')!r}; a validated terminal needs V_rms -> V_rms Pa")
        # The wired gate delegates the producer-commit rule to the calibration helper, so this
        # path and `calibration.require_coupled_all_vrms_terminal` cannot disagree: the commit is
        # read from the manifest the result itself addresses by digest, and a caller string or
        # `bl_install_commit == BL_INSTALL_COMMIT` admits nothing.  Its refusals propagate with
        # their own specific tokens (CALIBRATION_TERMINAL_PRODUCER_MANIFEST_*).
        admission = calibration.require_coupled_all_vrms_terminal(response, record)
        payload["source"] = "bl_coupled_voltage_port"
        payload["bl"] = {
            "manifest_sha256": manifest,
            "compiled_system_sha256": compiled,
            "solve_kind": solve_kind,
            "producer_manifest_kind": admission["producer"]["manifest_kind"],
            "producer_manifest_path": admission["producer"]["manifest_path"],
            "producer_manifest_sha256": admission["producer"]["manifest_sha256"],
            "producer_commit": admission["producer"]["commit"],
            # Metadata only: the revision this checkout has installed. Never an admission input.
            "reader_commit_used": reader_commit,
            "source_geometry_hash": bl.get("source_geometry_hash"),
            "project_sha256": bl.get("project_sha256"),
        }
    else:
        if str(record.kind) != "user_complex":
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_MISMATCH}: a {record.kind!r} record converts a drive() velocity "
                "channel, so it cannot prove a passive-inclusive terminal transfer; declare a "
                "measured/identified complex terminal transfer instead")
        if str(record.quality) not in ("DRIVER_INFORMED", "MEASURED"):
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_MISMATCH}: calibration quality {record.quality!r} cannot carry a "
                "terminal claim")
        source = str(dict(record.provenance or {}).get("driver_transfer_source") or "").lower()
        if source not in TERMINAL_TRANSFER_SOURCES:
            raise C.DataQualityError(
                f"{TOKEN_TERMINAL_UNPROVEN}: no declared real driver_transfer_source "
                f"({source or None!r}); accepted: {list(TERMINAL_TRANSFER_SOURCES)}")
        payload["source"] = "measured_complex_terminal_transfer"
        payload["driver_transfer_source"] = source

    payload["digest"] = C.domain_sha16("system.terminal_transfer_v1", payload)
    return payload


def _require_single_terminal_filter(name: str, values: Any, nf: int) -> np.ndarray:
    """One finite, frequency-only complex filter per terminal (never per observation)."""
    a = np.asarray(values)
    if (a.shape not in ((nf,), (nf, 1)) or a.dtype.kind not in "fci"
            or not np.isfinite(a).all()):
        raise C.DataQualityError(
            f"expected one finite filter per terminal, shared by all angles (terminal {name!r}, "
            f"shape {a.shape})")
    return a.reshape(nf).astype(np.complex128)


def preview_terminal_sum(response: C.SystemResponse, record, filters: Mapping[str, Any], *,
                         transfer_basis: str = "diagnostic"):
    """Offline two-terminal preview using the existing calibration and sum gates.

    Exactly one finite, frequency-only filter per terminal (``excitation:horn`` /
    ``excitation:woofer``) is admitted and it applies identically to every observation
    direction. A separate port excitation or filter is refused
    (:data:`TOKEN_INDEPENDENT_PORT`): a vented woofer is one electrical terminal whose cone and
    port move together, not two independently equalised sources. A second calibration is refused.

    ``transfer_basis`` selects what the caller may claim:

    ``"diagnostic"`` (default)
        The existing relative experiment. The returned provenance carries an explicit
        ``terminal_basis`` block saying ``validated_terminal_transfer: False`` and why, so the
        numbers are never presented as a validated terminal transfer.
    ``"validated_terminal"``
        :func:`terminal_transfer_provenance` must prove a passive-inclusive voltage-terminal
        basis; otherwise the call refuses (:data:`TOKEN_TERMINAL_UNPROVEN` /
        :data:`TOKEN_TERMINAL_MISMATCH`). Its provenance is carried into the preview result.

    Each stored field is used exactly once: ``p_total = H_h*T_h*F_h + H_w*T_w*F_w`` with the
    record's complex transfers applied once by :func:`calibration.apply_calibration` and no
    second normalisation, level or EQ knob. This makes no realizability or physical claim.
    """
    from . import calibration

    if transfer_basis not in TERMINAL_TRANSFER_BASES:
        raise C.DataQualityError(
            f"transfer_basis must be one of {list(TERMINAL_TRANSFER_BASES)}, got "
            f"{transfer_basis!r}")

    terminals = {"excitation:horn", "excitation:woofer"}
    names = tuple(str(name) for name in (response.excitation_names or ()))
    extra_filters = sorted(set(filters) - terminals)
    extra_terminals = sorted(set(names) - terminals)
    if extra_filters or extra_terminals:
        raise C.DataQualityError(
            f"{TOKEN_INDEPENDENT_PORT}: the preview admits only {sorted(terminals)}; got filters "
            f"{extra_filters or []} and excitations {extra_terminals or []}. A separate port "
            "basis needs a validated upstream network and is refused here; the woofer cone and "
            "port are one terminal (see combine_woofer_terminal)")
    if set(names) != terminals or set(filters) != terminals:
        raise C.DataQualityError(
            "expected only horn and woofer terminals, no independent port "
            f"(response {sorted(names)}, filters {sorted(filters)})")
    if "calibration" in dict(response.physics_provenance or {}):
        raise C.DataQualityError("refusing a second calibration")
    if not isinstance(record, calibration.CalibrationRecord) or not record.scenario:
        raise C.DataQualityError("explicit calibration scenario required")
    calibration.require_scenario_sum(record)

    validated = (terminal_transfer_provenance(response, record)
                 if transfer_basis == "validated_terminal" else None)

    nf = len(response.frequencies_hz)
    bank = {name: _require_single_terminal_filter(name, values, nf)
            for name, values in filters.items()}
    calibrated = calibration.apply_calibration(response, record)
    combined = combine.combine(calibrated, bank, {name: 1.0 for name in bank})

    provenance = dict(combined.physics_provenance or {})
    if validated is not None:
        provenance["terminal_basis"] = validated
    else:
        provenance["terminal_basis"] = {
            "basis": "diagnostic",
            "validated_terminal_transfer": False,
            "token": TOKEN_TERMINAL_NOT_VALIDATED,
            "reason": (
                "no stored artifact in this checkout proves a passive-inclusive voltage-terminal "
                "transfer for BOTH terminals: every stored Boundary Lab assembly solves a "
                "normal-velocity horn port beside a voltage woofer port, so the horn channel "
                "would need an actual motor/throat load mapping. These numbers are a relative "
                "two-terminal experiment, never a validated terminal transfer"),
            "observed": {
                "per_input": {
                    name: getattr(dict(response.excitation_bases or {}).get(name),
                                  "per_input", None)
                    for name in sorted(terminals)},
                "bl_solve_kind": (dict(dict(response.physics_provenance or {})
                                       .get("bl_result") or {}).get("solve_kind")),
                "calibration_scenario": calibration.scenario_of(record),
                "calibration_quality": record.quality,
            },
            "terminals": sorted(terminals),
            "filters": ("one finite frequency-only transfer per terminal, identical for every "
                        "observation direction"),
            "port_control": (f"{TOKEN_INDEPENDENT_PORT}: a separate port excitation is not a "
                             "terminal"),
            "grid": {"samples": int(nf), "interpolated": False},
        }
    return dataclasses.replace(combined, physics_provenance=provenance)


def _per_volt_velocity(value: Any, nf: int, what: str) -> np.ndarray:
    """One finite complex per-volt surface velocity, ``(m/s)/V``, broadcast over observations."""
    array = np.asarray(value, dtype=np.complex128)
    if array.shape not in ((nf,), (nf, 1)):
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: {what} must be ({nf},) or ({nf}, 1), got {array.shape}")
    if not np.isfinite(array).all():
        raise C.DataQualityError(f"{TOKEN_WOOFER_TERMINAL}: {what} contains non-finite values")
    return array.reshape(nf, 1)


def combine_woofer_terminal(response: C.SystemResponse, *,
                            cone_excitation: str,
                            cone_velocity_per_v: Any,
                            port_excitation: str | None = None,
                            port_velocity_per_v: Any = None,
                            terminal_name: str = "excitation:woofer") -> C.SystemResponse:
    """Build one woofer voltage terminal from its cone and port motion:

    ``H_w = H_cone * v_cone/V + H_port * v_port/V`` in matching units.

    ``H_cone``/``H_port`` are Pa per normal velocity (``normal_velocity_mps``); ``v/V`` are the
    complex per-volt surface velocities (``(m/s)/V``, shape ``(nf,)`` or ``(nf, 1)``, broadcast
    over observations), so each term is Pa per 1 V RMS and the two add once.
    ``port_excitation=None`` is the sealed/blocked-port branch (no port field, no
    port term), and a zero port velocity is the blocked-port limit. Every other excitation (the
    horn) is carried through unchanged and the new terminal is appended, so the caller ends with
    exactly one woofer terminal.

    The cone and port fields must share one observation frame and source geometry (the frozen
    :meth:`contracts.SourceBasis.compatible_for_sum_with` values, via
    :func:`contracts.require_compatible_bases`). No network is fitted, no matrix is assembled, no
    provisional/B1 operator is used: the per-volt velocities are declared by the caller and
    recorded as such. The result carries one terminal and therefore one filter; there is no
    independent port EQ, gain or phase knob, and no second normalisation.
    """
    if response.p_by_excitation is None or not response.excitation_names:
        raise C.PhaseUnavailable(
            "coherent woofer-terminal combination refused: MAGNITUDE_ONLY / "
            "PHASE_ALIGNMENT_UNAVAILABLE")
    fields = dict(response.p_by_excitation)
    names = tuple(str(name) for name in response.excitation_names)
    if cone_excitation not in names:
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: cone excitation {cone_excitation!r} is not one of "
            f"{list(names)}")
    if port_excitation is not None:
        if port_excitation == cone_excitation:
            raise C.DataQualityError(
                f"{TOKEN_WOOFER_TERMINAL}: cone and port must be two fields, got "
                f"{cone_excitation!r} twice (a field added twice is not two passive terms)")
        if port_excitation not in names:
            raise C.DataQualityError(
                f"{TOKEN_WOOFER_TERMINAL}: port excitation {port_excitation!r} is not one of "
                f"{list(names)}")
        if port_velocity_per_v is None:
            raise C.DataQualityError(
                f"{TOKEN_WOOFER_TERMINAL}: a port field needs its per-volt surface velocity")
    elif port_velocity_per_v is not None:
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: port velocities were supplied without a port excitation")
    if terminal_name in names:
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: terminal {terminal_name!r} already exists; refusing to "
            "overwrite a stored field")

    bases = dict(response.excitation_bases or {})
    used = [cone_excitation] + ([port_excitation] if port_excitation is not None else [])
    for name in used:
        basis = bases.get(name)
        per_input = getattr(basis, "per_input", None)
        if per_input != "normal_velocity_mps":
            raise C.IncompatibleBasis(
                f"{TOKEN_WOOFER_TERMINAL}: {name!r} is Pa per {per_input!r}; the cone/port "
                "combination needs two Pa per normal-velocity fields multiplied by (m/s)/V "
                "per-volt velocities (matching units, no rescaling)")
    if port_excitation is not None:
        C.require_compatible_bases(bases, tuple(used))

    cone = np.asarray(fields[cone_excitation], dtype=np.complex128)
    if cone.ndim != 2:
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: field {cone_excitation!r} must be (nf, nobs), got "
            f"{cone.shape}")
    nf, nobs = cone.shape
    if cone.shape[0] != np.asarray(response.frequencies_hz).size:
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: {cone_excitation!r} frequency axis does not match the "
            "response grid")
    if not np.isfinite(cone).all():
        raise C.DataQualityError(
            f"{TOKEN_WOOFER_TERMINAL}: field {cone_excitation!r} contains non-finite values")

    terms: dict[str, np.ndarray] = {
        "cone": cone * _per_volt_velocity(cone_velocity_per_v, nf, "cone_velocity_per_v")}
    if port_excitation is not None:
        port = np.asarray(fields[port_excitation], dtype=np.complex128)
        if port.shape != cone.shape:
            raise C.DataQualityError(
                f"{TOKEN_WOOFER_TERMINAL}: port field shape {port.shape} != cone field shape "
                f"{cone.shape}; the two terms share one observation set")
        if not np.isfinite(port).all():
            raise C.DataQualityError(
                f"{TOKEN_WOOFER_TERMINAL}: field {port_excitation!r} contains non-finite values")
        terms["port"] = port * _per_volt_velocity(
            port_velocity_per_v, nf, "port_velocity_per_v")

    terminal = terms["cone"]
    if "port" in terms:
        terminal = terminal + terms["port"]        # each passive term exactly once

    cone_basis = bases[cone_excitation]
    terminal_basis = C.SourceBasis(
        per_input="V_rms",
        time_convention=cone_basis.time_convention,
        quantity=cone_basis.quantity,
        distance_m=cone_basis.distance_m,
        origin_xyz_m=cone_basis.origin_xyz_m,
        angular_frame=cone_basis.angular_frame,
        source_geometry_hash=cone_basis.source_geometry_hash,
    )
    kept = [name for name in names if name not in used]
    out_fields = {name: fields[name] for name in kept}
    out_fields[terminal_name] = np.ascontiguousarray(terminal, dtype=np.complex128)
    out_bases = {name: bases[name] for name in kept}
    out_bases[terminal_name] = terminal_basis

    provenance = dict(response.physics_provenance or {})
    provenance["woofer_terminal"] = {
        "cone_excitation": cone_excitation,
        "port_excitation": port_excitation,
        "terminal": terminal_name,
        "terms": list(terms),
        "expression": "H_w = H_cone*v_cone/V + H_port*v_port/V",
        "units": {
            "fields": "Pa per normal_velocity_mps",
            "velocities": "(m/s) per V_rms",
            "terminal": "Pa per 1 V_rms",
        },
        "network_provenance": "caller_declared",
        "moved_together": "one terminal, one filter: no independent port EQ/gain/phase control",
        "passive_terms_added_once": True,
        "n_velocity_samples": int(nf),
    }
    if port_excitation is None:
        provenance["woofer_terminal"]["branch"] = "sealed_or_blocked_port"
    data_quality = dict(response.data_quality or {})
    data_quality["woofer_terminal"] = {
        "terms": list(terms), "network_provenance": "caller_declared"}

    return dataclasses.replace(
        response,
        excitation_names=tuple(kept) + (terminal_name,),
        p_by_excitation=out_fields,
        excitation_bases=out_bases,
        p_total=None,
        magnitude_screen=None,
        physics_provenance=provenance,
        data_quality=data_quality,
    )


def run_crossover_study(response_calibrated: C.SystemResponse,
                        plan: Any,
                        *,
                        crossovers_hz: Sequence[float] = ALLOWED_CROSSOVERS_HZ,
                        levels: Sequence[float] | None = None,
                        top_k: int = 5,
                        delays_ms: Sequence[float] | None = None,
                        orders: Sequence[str] | None = None,
                        polarities: Sequence[float] = (1.0,),
                        ranges: C.DspRanges | None = None,
                        ranges_source: Mapping[str, Any] | None = None,
                        observations: Mapping[str, C.SystemResponse] | None = None,
                        on_axis_label: str = "on_axis",
                        sphere: Any = None,
                        require_sound_power: bool = False,
                        reference_sum: Any = None,
                        max_points: int = MAX_GRID_POINTS,
                        ) -> CrossoverStudyV1:
    """Evaluate the bounded crossover grid on one calibrated two-channel response.

    The grid is ``crossovers x orders x polarities x levels x delays`` (Cartesian,
    deterministic, refused above ``max_points``). Each point is scored by coherent
    recombination of the *same* stored complex fields (:func:`combine.recombine_with_dsp`), so
    no file IO or solver runs per point and no case identity can move.

    Refusals (existing exception types only):

    * :class:`contracts.PhaseUnavailable` — magnitude-only / phase-less observations;
    * :class:`contracts.IncompatibleBasis` — mixed per-input references with no calibration
      record, or bases that cannot prove one shared observation frame;
    * :class:`contracts.DataQualityError` — missing candidate/plan identity, no two channels,
      too few stored samples in the usable band, an out-of-allowed-set crossover, an oversized
      grid, or a requested-but-absent sphere;
    * :class:`contracts.SchemaError` — an observation off the study grid (no interpolation) or a
      DSP point outside ``ranges``;
    * :class:`reference.ReferenceError` — a nominal (non-physical) ``reference_sum``.
    """
    if ranges is None:
        ranges = C.DspRanges()
    ranges.validate()
    if response_calibrated.p_by_excitation is None:
        raise C.PhaseUnavailable(
            "CROSSOVER_PHASE_UNAVAILABLE: the response has no complex fields; a crossover "
            "study refuses to impute phase or derive a null from magnitudes")
    if str(response_calibrated.fidelity).upper() == "SCREEN_MAGNITUDE":
        raise C.PhaseUnavailable(
            "CROSSOVER_PHASE_UNAVAILABLE: fidelity SCREEN_MAGNITUDE carries no phase")

    plan_payload = _plan_payload(plan)
    plan_id = _plan_id(plan, plan_payload)
    calibration = _answer_metadata(response_calibrated)
    calibration_id = calibration["calibration_id"]

    candidate_id = str(plan_payload.get("candidate_id")
                       or (calibration.get("identities") or {}).get("case_id") or "")
    if not candidate_id:
        raise C.DataQualityError(
            "CROSSOVER_CANDIDATE_ID_MISSING: neither the stage plan nor the calibration "
            "identities declare a candidate_id; a study must carry it through")
    case_id = case_identity(plan)

    freqs = np.asarray(response_calibrated.frequencies_hz, dtype=np.float64)
    if freqs.ndim != 1 or freqs.size < 4 or not np.all(np.isfinite(freqs)):
        raise C.DataQualityError(
            f"CROSSOVER_GRID_INVALID: the study needs >=4 finite stored frequencies, "
            f"got {freqs.size}")
    if np.any(np.diff(freqs) <= 0.0):
        raise C.DataQualityError("CROSSOVER_GRID_INVALID: frequencies must be strictly increasing")

    band_lo, band_hi = float(freqs[0]), float(freqs[-1])
    declared_band = calibration.get("validity_band_hz")
    if declared_band:
        band_lo = max(band_lo, float(declared_band[0]))
        band_hi = min(band_hi, float(declared_band[1]))
    band_hz = (band_lo, band_hi)
    band = _band_mask(freqs, band_lo, band_hi)
    if int(np.count_nonzero(band)) < 4:
        raise C.DataQualityError(
            f"CROSSOVER_BAND_INSUFFICIENT: only {int(np.count_nonzero(band))} stored samples "
            f"lie inside the usable band [{band_lo:g}, {band_hi:g}] Hz; no extrapolation")

    requested = tuple(float(fc) for fc in crossovers_hz)
    if not requested:
        raise C.DataQualityError("CROSSOVER_GRID_INVALID: crossovers_hz is empty")
    out_of_band = [fc for fc in requested if not (band_lo <= fc <= band_hi)]
    if out_of_band:
        raise C.DataQualityError(
            f"CROSSOVER_OUT_OF_BAND: crossover(s) {out_of_band} lie outside the usable band "
            f"[{band_lo:g}, {band_hi:g}] Hz; refusing to score an unsolved crossover")
    outside_allowed = [fc for fc in requested if not any(
        math.isclose(fc, allowed, rel_tol=1e-9) for allowed in ALLOWED_CROSSOVERS_HZ)]
    if outside_allowed:
        raise C.DataQualityError(
            f"CROSSOVER_NOT_IN_ALLOWED_SET: {outside_allowed} are outside the permitted set "
            f"{ALLOWED_CROSSOVERS_HZ}")

    # One FIXED band for cross-candidate comparison (P0-2): independent of each point's own
    # fc/2..2fc window, so a narrower point window cannot buy a smaller ripple.
    comparison_lo = max(float(band_lo), min(requested) * 2.0 ** -0.5)
    comparison_hi = min(float(band_hi), max(requested) * 2.0 ** 0.5)
    if not (comparison_hi > comparison_lo):
        raise C.DataQualityError(
            f"CROSSOVER_COMPARISON_BAND_INVALID: the common comparison band "
            f"[{comparison_lo:g}, {comparison_hi:g}] Hz is empty; candidate crossovers cannot be "
            "compared on a common band")
    comparison_band_hz = (comparison_lo, comparison_hi)

    order_grid = tuple(str(o) for o in (orders or ranges.crossover_types))
    bad_orders = [order for order in order_grid if order not in DSP.LR_ORDERS]
    if bad_orders:
        raise C.SchemaError(f"unsupported crossover_type {bad_orders}; expected "
                            f"{sorted(DSP.LR_ORDERS)}")
    level_grid = tuple(float(v) for v in (levels if levels is not None
                                          else _default_levels(ranges)))
    delay_grid = tuple(float(v) for v in (delays_ms if delays_ms is not None
                                          else _default_delays(ranges)))
    polarity_grid = tuple(float(v) for v in polarities)

    points_count = (len(requested) * len(order_grid) * len(polarity_grid)
                    * len(level_grid) * len(delay_grid))
    if points_count <= 0:
        raise C.DataQualityError("CROSSOVER_GRID_INVALID: the grid is empty")
    if points_count > int(max_points):
        raise C.DataQualityError(
            f"CROSSOVER_GRID_TOO_LARGE: {points_count} points exceeds max_points={max_points}; "
            "this lane runs a bounded deterministic grid, not an optimizer")

    curves = _prepare_observations(response_calibrated, observations, on_axis_label)
    by_label = {curve.label: curve for curve in curves}
    on_axis_label = _resolve_on_axis(by_label, on_axis_label)

    # Optional parent-owned reference sum: only a shared-sensitivity sum may enter a study.
    preset_point: C.DspPoint | None = None
    preset_total: np.ndarray | None = None
    if reference_sum is not None:
        admitted = admit_reference_sum(reference_sum)
        preset_point = admitted.point
        preset_total = np.asarray(admitted.total_pa, dtype=np.complex128)
        if preset_total.ndim != 2 or preset_total.shape[1] != 1:
            raise C.SchemaError(
                "CROSSOVER_REFERENCE_SHAPE: an admitted reference sum must be (nf, 1) for a "
                "crossover study")
        if preset_total.shape[0] != freqs.size:
            raise C.SchemaError(
                "CROSSOVER_REFERENCE_GRID_MISMATCH: the admitted reference sum is not on the "
                "study frequency grid; interpolation is forbidden")

    sound_power = _sound_power(sphere, require_sound_power=require_sound_power)

    # Stored nulls are a property of the raw channels, not of a DSP point: detect once.
    channel_db = {name: _db(by_label[on_axis_label].fields[name][:, 0])
                  for name in by_label[on_axis_label].fields}
    nulls = _bracketed_nulls(freqs, channel_db, band)
    excluded = _null_excluded_mask(freqs, nulls)

    points: list[CrossoverPointV1] = []
    for fc in requested:
        for order in order_grid:
            for polarity in polarity_grid:
                for gain in level_grid:
                    for delay in delay_grid:
                        point = C.DspPoint(
                            crossover_type=order, xo_hz=float(fc),
                            gain_db_woofer=0.0, gain_db_horn=float(gain),
                            relative_delay_ms=float(delay),
                            polarity_woofer=float(polarity), peq_bands_woofer=(),
                        )
                        if preset_point is not None and point != preset_point:
                            continue
                        points.append(_evaluate_point(
                            point, freqs=freqs, band=band, band_hz=band_hz,
                            comparison_band_hz=comparison_band_hz,
                            excluded=excluded, nulls=nulls, curves=by_label,
                            on_axis_label=on_axis_label, ranges=ranges,
                            preset_total=preset_total))

    if not points:
        raise C.DataQualityError(
            "CROSSOVER_GRID_INVALID: the admitted reference sum's DSP point is not on the "
            "requested grid")

    domain_ids = sorted({curve.domain_id for curve in curves})
    required_offsets = _required_level_offsets(
        freqs=freqs, band=band, excluded=excluded, curve=by_label[on_axis_label],
        fc_list=requested, delays_ms=delay_grid, ranges=ranges, order=order_grid[0])

    def _raw_sort(point: CrossoverPointV1) -> tuple[Any, ...]:
        raw = point.metrics.get("xo_ripple_raw_db")
        return ((0.0, float(raw)) if _is_finite_number(raw) else (1.0, 0.0), point.point_id)

    refinement_candidates: list[dict[str, Any]] = []
    seen_candidates: set[tuple[Any, ...]] = set()
    for candidate in sorted(points, key=_raw_sort):
        if len(refinement_candidates) >= MAX_DELAY_REFINEMENTS:
            break
        admissibility = candidate.metrics.get("admissibility") or {}
        raw = candidate.metrics.get("xo_ripple_raw_db")
        if str(admissibility.get("status")) != "ADMISSIBLE" or not _is_finite_number(raw):
            continue
        key = (float(candidate.fc_hz), candidate.order, float(candidate.polarity_woofer))
        if key in seen_candidates:
            continue
        seen_candidates.add(key)
        refinement_candidates.append({
            "fc_hz": float(candidate.fc_hz),
            "order": candidate.order,
            "polarity_woofer": float(candidate.polarity_woofer),
            "gain_db_horn": float(candidate.gain_db_horn),
            "relative_delay_ms": float(candidate.relative_delay_ms),
            "raw_ripple_db": float(raw),
        })
    delay_refinement: dict[str, Any] = (
        _refine_delay(freqs=freqs, curve=by_label[on_axis_label],
                      candidates=refinement_candidates, ranges=ranges)
        if refinement_candidates else {
            "status": "UNAVAILABLE",
            "reason": ("no point with a finite raw ripple on a resolved grid; a phase-resolved "
                       "delay scan is not run on a grid that cannot support it"),
        })

    coarse_gaps = [float(second) - float(first)
                   for first, second in zip(delay_grid, delay_grid[1:])]
    coarse_step = min(coarse_gaps) if coarse_gaps else 0.0
    delay_resolution = {
        "coarse_delays_ms": [float(v) for v in delay_grid],
        "coarse_step_ms": float(coarse_step),
        "fine_step_ms": FINE_DELAY_STEP_MS,
        "phase_deg_per_ms": {f"{float(fc):g}": float(360.0 * float(fc) * 1e-3)
                             for fc in requested},
        "coarse_step_phase_deg": {f"{float(fc):g}": float(360.0 * float(fc) * 1e-3 * coarse_step)
                                  for fc in requested},
        "argument": ("a delay step is a phase step: 0.5 ms at 800 Hz is 144 deg, so a 3-value "
                     "coarse delay grid is not a time alignment. The local refinement below is "
                     "phase-resolved (0.02 ms) and is a diagnostic: it adds no grid points and "
                     "never promotes a point into the admissible set"),
        "refined": bool(refinement_candidates),
    }
    gain_baseline = {
        "gain_db_woofer": 0.0,
        "gain_db_horn_at_reference": 0.0,
        "gain_range_db": [float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1])],
        "definition": ("every scanned point keeps gain_db_woofer=0 and scans gain_db_horn over "
                       "the declared range; 0 dB is the calibrated Pa-per-V_rms basis of each "
                       "channel, so the baseline is the stored basis, not a placement. The level "
                       "the crossover NEEDS is required_level_offsets.balance_gain_db_horn"),
        "by_fc_balance_gain_db_horn": (
            {str(key): value.get("balance_gain_db_horn")
             for key, value in sorted((required_offsets.get("by_fc") or {}).items())
             if isinstance(value, Mapping)}
            if required_offsets.get("status") == "MEASURED" else {}),
    }
    ranking = _rank(points, top_k=int(top_k), case_id=case_id,
                    calibration_id=calibration_id, domain_ids=domain_ids,
                    requested=requested, level_grid=level_grid, delay_grid=delay_grid,
                    order_grid=order_grid, polarity_grid=polarity_grid,
                    ranges=ranges, required_offsets=required_offsets,
                    comparison_band_hz=comparison_band_hz,
                    delay_refinement=delay_refinement,
                    gain_baseline=gain_baseline,
                    delay_resolution=delay_resolution)
    validity = _validity(
        case_id=case_id, plan_id=plan_id, candidate_id=candidate_id,
        calibration=calibration, calibration_id=calibration_id, band_hz=band_hz,
        freqs=freqs, curves=curves, on_axis_label=on_axis_label, nulls=nulls,
        quality_tokens=_quality_tokens(response_calibrated, calibration),
        sound_power=sound_power, ranking=ranking, ranges=ranges,
        ranges_source=ranges_source, comparison_band_hz=comparison_band_hz,
        polarity_grid=polarity_grid, delay_resolution=delay_resolution,
        gain_baseline=gain_baseline)
    return CrossoverStudyV1(
        candidate_id=candidate_id,
        plan_id=plan_id,
        calibration_id=calibration_id,
        frequencies_hz=freqs.copy(),
        observation_labels=tuple(curve.label for curve in curves),
        points=tuple(points),
        ranking=ranking,
        validity=validity,
    )


def _sound_power(sphere: Any, *, require_sound_power: bool) -> dict[str, Any]:
    """Per-excitation DI/power only from a valid common spherical observation."""
    if sphere is None:
        if require_sound_power:
            raise C.DataQualityError(
                f"{TOKEN_NO_SPHERE}: require_sound_power=True but no spherical observation was "
                "supplied; a directivity index cannot be computed from probes or cuts")
        return {
            "status": "UNAVAILABLE",
            "token": TOKEN_NO_SPHERE,
            "reason": "no full-sphere (equal-area) observation was supplied; a sparse cut or "
                      "probe is not a sound-power measurement and is never labelled "
                      "CTA-2034/Spinorama",
            "combined_di": {"status": "UNAVAILABLE",
                            "reason": "per-excitation only: the combined total mixes channel "
                                      "bases"},
        }
    try:
        per_excitation = balloon_metrics.per_excitation_metrics(sphere)
    except ValueError as exc:
        raise C.DataQualityError(f"CROSSOVER_SPHERE_REFUSED: {exc}") from None
    return {
        "status": "AVAILABLE",
        "token": balloon_metrics.DI_SOURCE,
        "quadrature": balloon_metrics.QUADRATURE,
        "per_excitation": {
            name: {
                "per_input": values["per_input"],
                "di_db": [float(v) for v in np.asarray(values["di_db"], dtype=np.float64)],
                "power_pa2": [float(v) for v in np.asarray(values["power_pa2"],
                                                           dtype=np.float64)],
                "axis_source": values["axis_source"],
                "domain_id": values["domain_id"],
                "distance_m": values["distance_m"],
            }
            for name, values in per_excitation.items()
        },
        "combined_di": {"status": "UNAVAILABLE",
                        "reason": "DI is per excitation; summing two different per-input bases "
                                  "into one DI is refused (balloon_metrics rule)"},
        "standard": "none: not CTA-2034, not Spinorama",
    }


def _curve_response(curve: _Curve, freqs: np.ndarray) -> C.SystemResponse:
    return C.SystemResponse(
        frequencies_hz=np.asarray(freqs, dtype=np.float64),
        excitation_names=tuple(sorted(curve.fields)),
        p_by_excitation={name: np.asarray(values, dtype=np.complex128)
                         for name, values in curve.fields.items()},
        excitation_bases=dict(curve.bases),
        p_total=None, magnitude_screen=None,
        observation_directions=None, observation_angles_deg=None,
        fidelity="COUPLED_VENTED_FEM_BEM_LEM",
    )


def _evaluate_point(point: C.DspPoint, *, freqs: np.ndarray, band: np.ndarray,
                    band_hz: Sequence[float], comparison_band_hz: Sequence[float],
                    excluded: np.ndarray,
                    nulls: Sequence[Mapping[str, Any]],
                    curves: Mapping[str, _Curve], on_axis_label: str,
                    ranges: C.DspRanges,
                    preset_total: np.ndarray | None) -> CrossoverPointV1:
    DSP.validate_dsp_point(point, ranges)
    raw_bank = DSP.filter_bank(point, freqs, ranges=ranges)
    names = tuple(sorted(next(iter(curves.values())).fields))
    bank = {name: raw_bank[channel_for_excitation(name)] for name in names}

    totals_pa: dict[str, np.ndarray] = {}
    for label in sorted(curves):
        curve = curves[label]
        levels = {name: 1.0 for name in curve.fields}
        if preset_total is not None and label == on_axis_label:
            total = preset_total
        else:
            total = combine.combine(_curve_response(curve, freqs), bank, levels).p_total
        if total is None:  # pragma: no cover - combine sets p_total on success
            raise C.DataQualityError("CROSSOVER_SUM_FAILED: combine returned no total")
        totals_pa[label] = np.asarray(total, dtype=np.complex128)

    on_axis_total = totals_pa[on_axis_label][:, 0]
    on_axis_db = _db(on_axis_total)
    band_db = _finite(on_axis_db[band])
    reference = float(np.max(band_db)) if band_db.size else float(np.max(_finite(on_axis_db)))
    totals_db = {label: _db(values[:, 0]) - reference for label, values in totals_pa.items()}

    # Filtered *branch* levels for the acoustic slope columns (P0-3): the horn branch is the
    # coherent sum of the horn-routed excitations after F_hp; the woofer branch likewise after
    # F_lp. Nothing is re-derived from the summed response.
    curve_on_axis = curves[on_axis_label]
    horn_branch = np.zeros(freqs.shape, dtype=np.complex128)
    woofer_branch = np.zeros(freqs.shape, dtype=np.complex128)
    for name in names:
        term = np.asarray(curve_on_axis.fields[name][:, 0], dtype=np.complex128) \
            * np.asarray(bank[name], dtype=np.complex128)
        if channel_for_excitation(name) == "horn":
            horn_branch = horn_branch + term
        else:
            woofer_branch = woofer_branch + term
    horn_db = _db(horn_branch)
    woofer_db = _db(woofer_branch)

    metrics = _metrics_for_point(
        point=point, freqs=freqs, band=band, band_hz=band_hz,
        comparison_band_hz=comparison_band_hz, excluded=excluded, nulls=nulls,
        on_axis_db=on_axis_db, horn_db=horn_db, woofer_db=woofer_db,
        totals_db=totals_db, totals_pa=totals_pa, curves=curves,
        on_axis_label=on_axis_label, bank=bank, ranges=ranges)

    ripple_raw = metrics.get("xo_ripple_raw_db")
    admitted = str((metrics.get("admissibility") or {}).get("status")) == "ADMISSIBLE"
    if not admitted:
        # A sparse/unresolved grid cannot carry a ripple PASS, however small the number looks.
        sum_ripple = "REFUSED"
    elif ripple_raw is None:
        sum_ripple = TOKEN_SCREEN
    else:
        sum_ripple = ("PASS" if float(ripple_raw) <= XO_RIPPLE_ADMISSIBLE_DB else "SCREEN")
    axis_status = {
        "crossover_physics": str(metrics["null_flag"].get("status") or TOKEN_SCREEN),
        "sum_ripple": sum_ripple,
    }
    return CrossoverPointV1(
        fc_hz=float(point.xo_hz), order=point.crossover_type,
        polarity_woofer=float(point.polarity_woofer),
        gain_db_horn=float(point.gain_db_horn),
        relative_delay_ms=float(point.relative_delay_ms),
        metrics=metrics, curves_db_rel={label: tuple(float(v) for v in values)
                                        for label, values in totals_db.items()},
        axis_status=axis_status,
    )


def _metrics_for_point(*, point: C.DspPoint, freqs: np.ndarray, band: np.ndarray,
                       band_hz: Sequence[float], comparison_band_hz: Sequence[float],
                       excluded: np.ndarray,
                       nulls: Sequence[Mapping[str, Any]],
                       on_axis_db: np.ndarray, horn_db: np.ndarray, woofer_db: np.ndarray,
                       totals_db: Mapping[str, np.ndarray],
                       totals_pa: Mapping[str, np.ndarray],
                       curves: Mapping[str, _Curve], on_axis_label: str,
                       bank: Mapping[str, np.ndarray],
                       ranges: C.DspRanges) -> dict[str, Any]:
    fc = float(point.xo_hz)
    xo_lo, xo_hi = fc * 2.0 ** -0.5, fc * 2.0 ** 0.5
    comparison_lo, comparison_hi = float(comparison_band_hz[0]), float(comparison_band_hz[1])
    xo_band = _band_mask(freqs, xo_lo, xo_hi) & band
    kept = xo_band & ~excluded

    vertical = _window_labels(list(curves.values()), on_axis_label, vertical=True)
    horizontal = _window_labels(list(curves.values()), on_axis_label, vertical=False)
    window = sorted(set(vertical) | set(horizontal))

    xo_block = _ripple_block(freqs=freqs, db=on_axis_db, lo=xo_lo, hi=xo_hi,
                             excluded=excluded, fc=fc,
                             meaning="crossover_window (this point's own fc/2..2fc window)")
    common_block = _ripple_block(freqs=freqs, db=on_axis_db, lo=comparison_lo, hi=comparison_hi,
                                 excluded=excluded, fc=fc,
                                 meaning="fixed_comparison_band (independent of this point's "
                                         "own XO window)")
    xo_stats = _window_stats(freqs, xo_lo, xo_hi, fc=fc)
    common_stats = _window_stats(freqs, comparison_lo, comparison_hi, fc=fc)
    null_flag = _null_detector(freqs=freqs, totals_db=totals_db, on_axis_label=on_axis_label,
                               window=window, fc=fc)
    admissibility = _admissibility(fc=fc, band_hz=band_hz, xo_stats=xo_stats,
                                   common_stats=common_stats, xo_block=xo_block,
                                   null_flag=null_flag)
    directivity = _normalized_directivity(
        freqs=freqs, totals_pa=totals_pa, totals_db=totals_db, on_axis_label=on_axis_label,
        window=window, fc=fc, band=band, excluded=excluded)
    seat = _seat_variation_block(freqs=freqs, totals_pa=totals_pa,
                                 on_axis_label=on_axis_label, window=window, mask=kept)
    coverage = _coverage_loss(totals_pa=totals_pa, on_axis_label=on_axis_label,
                              window=window, mask=kept)
    eq = _eq_demand(freqs=freqs, on_axis_db=on_axis_db, band=band & ~excluded, ranges=ranges)

    metrics: dict[str, Any] = {
        "metrics_schema": METRICS_SCHEMA,
        "xo_band_hz": [float(xo_lo), float(xo_hi)],
        "comparison_band_hz": [comparison_lo, comparison_hi],
        # RAW is the primary quantity (P0-1). ``xo_ripple_db`` keeps its v1 name and masked
        # meaning so historic comparisons stay possible, and is explicitly a diagnostic.
        "xo_ripple_raw_db": xo_block["raw_db"],
        "xo_ripple_db": xo_block["masked_db"],
        "xo_ripple_masked_db": xo_block["masked_db"],
        "xo_ripple_null_masked": bool(np.any(np.asarray(excluded, dtype=bool) & xo_band)),
        "xo_ripple_primary": "raw",
        "xo_ripple": xo_block,
        "common_band_ripple_raw_db": common_block["raw_db"],
        "common_band_ripple_masked_db": common_block["masked_db"],
        "common_band_ripple": common_block,
        "admissibility": admissibility,
        "vertical_cancel_worst_db": None,
        "vertical_cancel_p90_db": None,
        "single_channel_cancel_worst_db": None,
        "directivity": directivity,
        "directivity_transition_db": directivity.get("normalized_transition_db"),
        "directivity_step_abs_db": directivity.get("transition_abs_db"),
        "directivity_step_db": None,
        "directivity_step_legacy_abs_db": None,
        "seat_variation_db": seat.get("worst_db"),
        "seat_variation": seat,
        "coverage_and_cancellation": {"coverage_loss": coverage},
        "eq_max_boost_db": eq.get("uncapped_max_boost_db"),
        "eq_max_boost_uncapped_db": eq.get("uncapped_max_boost_db"),
        "eq_max_boost_feasible_db": eq.get("feasible_max_boost_db"),
        "eq_max_cut_db": eq.get("uncapped_max_cut_db"),
        "eq_demand": eq,
        "headroom_excursion": {
            "status": "UNAVAILABLE",
            "token": TOKEN_HEADROOM,
            "reason": "the response carries no excursion/thermal or power input, so headroom "
                      "and excursion are not computed and no nonlinear claim is made",
        },
        "null_flag": dict(null_flag),
        "nulls": [dict(entry) for entry in nulls],
        "branch_slopes": _branch_slopes(freqs=freqs, fc=fc, band_hz=band_hz, excluded=excluded,
                                        horn_db=horn_db, woofer_db=woofer_db,
                                        sum_db=on_axis_db),
        "acoustic_slopes": _acoustic_slopes(freqs, on_axis_db, fc, band_hz=band_hz,
                                            excluded=excluded),
        "electrical_order": point.crossover_type,
        "alignment": {
            "crossover_type": point.crossover_type,
            "gain_db_horn": float(point.gain_db_horn),
            "gain_db_woofer": float(point.gain_db_woofer),
            "relative_delay_ms": float(point.relative_delay_ms),
            "polarity_woofer": float(point.polarity_woofer),
            "delay_phase_deg_per_ms_at_fc": float(360.0 * fc * 1e-3),
            "analytic_phase_alignment": _phase_alignment_seed(
                freqs=freqs, curve=curves[on_axis_label], fc=fc),
        },
    }

    # --- cancellation against the documented energy / single-channel references
    def _direction_deficits(label: str) -> tuple[np.ndarray, np.ndarray]:
        """``(energy_deficit_db, single_channel_deficit_db)`` at one stored direction."""
        curve = curves[label]
        channel_power = np.stack([
            np.abs(np.asarray(curve.fields[name][:, 0], dtype=np.complex128)
                   * np.asarray(bank[name], dtype=np.complex128)) ** 2
            for name in sorted(curve.fields)], axis=0)
        total_power = np.abs(
            np.asarray(totals_pa[label][:, 0], dtype=np.complex128)) ** 2
        return (_deficit_db(np.sum(channel_power, axis=0), total_power),
                _deficit_db(np.max(channel_power, axis=0), total_power))

    if vertical:
        energy = np.stack([_direction_deficits(label)[0][kept] for label in vertical], axis=0)
        flat = energy[np.isfinite(energy)]
        if flat.size:
            metrics["vertical_cancel_worst_db"] = float(np.max(flat))
            metrics["vertical_cancel_p90_db"] = float(np.percentile(flat, 90))
        single = np.stack([_direction_deficits(label)[1][kept] for label in vertical], axis=0)
        flat_single = single[np.isfinite(single)]
        if flat_single.size:
            metrics["single_channel_cancel_worst_db"] = float(np.max(flat_single))
        metrics["cancel_reference"] = {
            "energy": "per direction: incoherent sum of that direction's per-channel powers "
                      "(10 log10(sum_k |p_k|^2 / |sum_k p_k|^2)); 0 dB is a floor, and a "
                      f"numerical null is reported at the {MAX_CANCEL_DEFICIT_DB:g} dB cap",
            "single_channel": "per direction: strongest channel power / total power: "
                              "10 log10(max_k |p_k|^2 / |sum_k p_k|^2)",
            "window": vertical,
        }
    else:
        metrics["cancel_reference"] = {
            "status": "UNAVAILABLE",
            "token": "NO_VERTICAL_WINDOW",
            "reason": "no stored off-axis vertical direction inside the declared window; a "
                      "vertical cancellation cannot be claimed",
        }
    metrics["coverage_and_cancellation"] = {
        "coverage_loss": coverage,
        "coherent_cancel_worst_db": metrics["vertical_cancel_worst_db"],
        "coherent_cancel_p90_db": metrics["vertical_cancel_p90_db"],
        "incoherent_reference": (
            "per direction the incoherent channel-power sum; the coherent deficit against it is "
            "the cancellation, while coverage_loss is a level difference"),
        "separation_note": ("coverage loss (mean normalized angular level) and coherent "
                            "inter-channel cancellation (deficit against the incoherent power "
                            "sum) are reported separately; neither is inferred from the other"),
        "window": window,
    }

    # --- legacy raw-level directivity step, kept but marked superseded (never silently changed)
    if window:
        low = _band_mask(freqs, fc / 2.0, fc) & band & ~excluded
        high = _band_mask(freqs, fc, 2.0 * fc) & band & ~excluded
        low_means = [float(np.mean(_finite(totals_db[label][low])))
                     for label in window if _finite(totals_db[label][low]).size]
        high_means = [float(np.mean(_finite(totals_db[label][high])))
                      for label in window if _finite(totals_db[label][high]).size]
        if low_means and high_means:
            step = float(np.mean(high_means) - np.mean(low_means))
            metrics["directivity_step_db"] = step
            metrics["directivity_step_legacy_abs_db"] = abs(step)
            metrics["directivity_step_legacy"] = {
                "value_db": step,
                "meaning": "LEGACY_RAW_DIRECTIONAL_LEVEL_STEP",
                "superseded_by": "directivity.normalized_transition_db",
                "why_superseded": ("raw directional levels still contain the on-axis frequency "
                                   "response, so a spectral tilt is reported as a directivity "
                                   "step; the v2 axis uses the normalized transition"),
            }
    return metrics


def _ptp(values: np.ndarray) -> float | None:
    finite = _finite(values)
    return float(np.ptp(finite)) if finite.size >= 2 else None


def _required_level_offsets(*, freqs: np.ndarray, band: np.ndarray, excluded: np.ndarray,
                            curve: _Curve, fc_list: Sequence[float],
                            delays_ms: Sequence[float], ranges: C.DspRanges,
                            order: str) -> dict[str, Any]:
    """Measure the *level* offset between the two calibrated channels around each crossover.

    Two different quantities are reported and they must not be confused:

    ``channel_level_offset_db``
        ``20 log10( mean_{f in W(fc)} |H_horn(f)| / mean_{f in W(fc)} |W_woofer(f)| )``
        with ``W(fc) = [fc/2, fc] + [fc, 2fc]`` (the two one-octave skirts, band- and
        null-masked). ``H`` and ``W`` are the **calibrated** channel fields multiplied by the
        horn/woofer analog filters at 0 dB, so both are Pa per 1 V_rms of their own input after
        Lane A's conversion: a fixed physical reference. Comparable across cases **only while
        the records share that reference** (same declared voltage reference and the same horn
        transfer construction) — :data:`OFFSET_COMPARABILITY_NOTE` states this, and the field
        ``reference`` records the per-case values so a reader can check it.
    ``balance_gain_db_horn``
        ``-channel_level_offset_db``: the horn gain that makes the two channels equally loud in
        the band. This is the level a crossover would need; ``within_dsp_gain_range`` says
        whether ``DspRanges.gain_db_range`` can express it.
    ``ripple_optimal_gain_db_horn``
        The gain that minimises the *peak-to-peak ripple of the summed response* in the band
        (scanned over :data:`REQUIRED_OFFSET_SCAN_DB` at 0.5 dB, minimax). It depends on the
        relative shape and phase, not only the level, so it is **per-case only** and
        ``comparable_across_cases`` is False: it must never be subtracted from the offset column
        or read as a placement sensitivity.
    """
    names = tuple(sorted(curve.fields))
    if len(names) != 2:
        return {"status": "UNAVAILABLE",
                "reason": f"needs exactly two excitations, got {list(names)}"}
    channels = {}
    for name in names:
        channels[channel_for_excitation(name)] = name
    if set(channels) != {"horn", "woofer"}:
        return {"status": "UNAVAILABLE",
                "reason": f"cannot map excitations {list(names)} to a horn/woofer pair"}
    horn_field = np.asarray(curve.fields[channels["horn"]][:, 0], dtype=np.complex128)
    woofer_field = np.asarray(curve.fields[channels["woofer"]][:, 0], dtype=np.complex128)

    lo, hi = REQUIRED_OFFSET_SCAN_DB
    steps = int(round((hi - lo) / REQUIRED_OFFSET_STEP_DB))
    gains = np.array([lo + index * REQUIRED_OFFSET_STEP_DB for index in range(steps + 1)])
    factors = 10.0 ** (gains / 20.0)
    gain_range = (float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1]))
    # The offset is reported at ONE fixed delay (the declared delay closest to 0 ms) so it is a
    # comparable condition; the ripple optimum keeps its own best delay.
    reference_delay = min((float(d) for d in delays_ms), key=abs)

    pairs: list[dict[str, Any]] = []
    for fc in fc_list:
        xo = _band_mask(freqs, float(fc) * 2.0 ** -0.5, float(fc) * 2.0 ** 0.5) & band & ~excluded
        if int(np.count_nonzero(xo)) < 2:
            pairs.append({"fc_hz": float(fc), "status": "BAND_TOO_SPARSE",
                          "n_samples": int(np.count_nonzero(xo))})
            continue
        offset_pair: dict[str, Any] | None = None
        for delay in delays_ms:
            point = C.DspPoint(
                crossover_type=str(order), xo_hz=float(fc), gain_db_woofer=0.0,
                gain_db_horn=0.0, relative_delay_ms=float(delay), polarity_woofer=1.0,
                peq_bands_woofer=())
            bank = DSP.filter_bank(point, freqs)
            horn = horn_field * np.asarray(bank["horn"], dtype=np.complex128)
            woofer = woofer_field * np.asarray(bank["woofer"], dtype=np.complex128)
            best_gain = None
            best_ripple = None
            for factor, gain in zip(factors, gains):
                magnitude = np.abs(woofer + factor * horn)
                db = 20.0 * np.log10(np.maximum(magnitude, _DB_FLOOR))
                ripple = _ptp(db[xo])
                if ripple is None:
                    continue
                if best_ripple is None or ripple < best_ripple - 1e-12:
                    best_ripple, best_gain = ripple, float(gain)
            horn_level = float(np.mean(np.abs(horn[xo])))
            woofer_level = float(np.mean(np.abs(woofer[xo])))
            offset = (20.0 * math.log10(horn_level / woofer_level)
                      if horn_level > 0.0 and woofer_level > 0.0 else None)
            entry = {
                "fc_hz": float(fc),
                "delay_ms": float(delay),
                "status": "MEASURED",
                "ripple_optimal_gain_db_horn": best_gain,
                "ripple_db_at_ripple_optimal": best_ripple,
                "channel_level_offset_db": (None if offset is None else float(offset)),
                "is_reference_delay": bool(abs(float(delay) - reference_delay) <= 1e-12),
            }
            pairs.append(entry)
            if entry["is_reference_delay"]:
                offset_pair = entry

    by_fc: dict[str, Any] = {}
    for fc in fc_list:
        candidates = [p for p in pairs
                      if p.get("fc_hz") == float(fc) and p.get("status") == "MEASURED"]
        if not candidates:
            by_fc[f"{float(fc):g}"] = {"fc_hz": float(fc), "status": "UNAVAILABLE"}
            continue
        best_ripple = min(candidates,
                          key=lambda p: (p["ripple_db_at_ripple_optimal"], abs(p["delay_ms"]),
                                         p["delay_ms"]))
        offset_entry = next((p for p in candidates if p["is_reference_delay"]), best_ripple)
        offset = offset_entry["channel_level_offset_db"]
        balance = None if offset is None else -float(offset)
        by_fc[f"{float(fc):g}"] = {
            "fc_hz": float(fc),
            "status": "MEASURED",
            "reference_delay_ms": float(offset_entry["delay_ms"]),
            "channel_level_offset_db": offset,
            "balance_gain_db_horn": balance,
            "balance_gain_within_dsp_range": (None if balance is None else bool(
                gain_range[0] <= balance <= gain_range[1])),
            "ripple_optimal_gain_db_horn": best_ripple["ripple_optimal_gain_db_horn"],
            "ripple_db_at_ripple_optimal": best_ripple["ripple_db_at_ripple_optimal"],
            "ripple_optimal_delay_ms": best_ripple["delay_ms"],
            "ripple_optimal_comparable_across_cases": False,
        }
    return {
        "status": "MEASURED",
        "scan": {"gain_db": list(REQUIRED_OFFSET_SCAN_DB), "step_db": REQUIRED_OFFSET_STEP_DB,
                 "wider_than_dsp_range": True},
        "definitions": {
            "channel_level_offset_db": (
                "20 log10( mean|H_horn*F_hp| / mean|W_woofer*F_lp| ) over [fc/2,fc]+[fc,2fc], "
                "band- and null-masked, filters at 0 dB; both channels in the calibrated "
                "Pa per 1 V_rms basis, i.e. one fixed physical reference per record set"),
            "balance_gain_db_horn": "-(channel_level_offset_db): the horn gain that matches the "
                                    "two channel levels in the band",
            "ripple_optimal_gain_db_horn": (
                "gain minimising the peak-to-peak ripple of the summed response in the band "
                "(minimax, scanned over the wider range); depends on relative shape/phase, so "
                "it is per-case only"),
        },
        "comparability": {
            "channel_level_offset_db": "comparable across cases while the records share the "
                                       "declared voltage reference and horn-transfer "
                                       "construction (see reference per case)",
            "balance_gain_db_horn": "same as channel_level_offset_db (sign flipped)",
            "ripple_optimal_gain_db_horn": "NOT comparable across cases; never subtract it from "
                                           "the offset column",
            "reference": {
                "calibrated_per_input": dict(curve.per_input),
                "dsp_gain_range_db": [gain_range[0], gain_range[1]],
            },
        },
        "dsp_gain_range_db": [gain_range[0], gain_range[1]],
        "by_fc": by_fc,
        "pairs": pairs,
    }


# --------------------------------------------------------------------------- ranking / validity

def _rank(points: Sequence[CrossoverPointV1], *, top_k: int, case_id: str,
          calibration_id: str, domain_ids: Sequence[str], requested: Sequence[float],
          level_grid: Sequence[float], delay_grid: Sequence[float],
          order_grid: Sequence[str], polarity_grid: Sequence[float],
          ranges: C.DspRanges,
          required_offsets: Mapping[str, Any],
          comparison_band_hz: Sequence[float],
          delay_refinement: Mapping[str, Any] | None = None,
          gain_baseline: Mapping[str, Any] | None = None,
          delay_resolution: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Report-only ranking: feasibility first, Pareto only among complete valid points.

    Adversarial correction P0-8: a point missing a required objective is marked INCOMPLETE for
    that point; the axis is dropped only when no point supplies it (a structurally unassessable
    objective, e.g. no off-axis window). The v1 code dropped the whole ripple axis as soon as one
    point lacked it (``case-dedea434`` lost its only near-smooth point that way). No winner is
    named unless exactly one point is admissible, and ``top_k`` is a deliberate-diversity
    shortlist, never a lexicographic best-of.
    """
    axes: list[str] = []
    omitted: dict[str, Any] = {}
    missing_counts: dict[str, int] = {}
    for axis in CROSSOVER_AXES:
        values = [p.metrics.get(axis) for p in points]
        missing_counts[axis] = sum(1 for value in values if not _is_finite_number(value))
        if any(_is_finite_number(value) for value in values):
            axes.append(axis)
        else:
            omitted[axis] = {
                "reason": "no point supplies a finite value for this axis; the objective is not "
                          "assessable on this response (not a per-point incompleteness)",
                "missing_count": len(points),
            }

    gain_lo, gain_hi = float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1])
    delay_lo, delay_hi = float(min(delay_grid)), float(max(delay_grid))

    rows: list[dict[str, Any]] = []
    all_rows: list[dict[str, Any]] = []
    for point in points:
        metrics = point.metrics
        missing = [axis for axis in axes if not _is_finite_number(metrics.get(axis))]
        admissibility = metrics.get("admissibility") or {}
        metrics_admissible = str(admissibility.get("status")) == "ADMISSIBLE"
        physics = str(point.axis_status.get(CROSSOVER_STATUS_AXIS))
        physics_ok = physics != "FAIL: vertical/oblique null"
        complete = not missing
        gain_interior = (abs(float(point.gain_db_horn) - gain_lo) > 1e-9
                         and abs(float(point.gain_db_horn) - gain_hi) > 1e-9)
        delay_interior = (float(point.relative_delay_ms) - delay_lo > 1e-9
                          and delay_hi - float(point.relative_delay_ms) > 1e-9)
        raw_common = metrics.get("common_band_ripple_raw_db")
        raw_within = _is_finite_number(raw_common) and float(raw_common) <= XO_RIPPLE_ADMISSIBLE_DB
        row = {
            "row_id": point.point_id,
            "sort_key": (float(point.fc_hz), point.order, float(point.polarity_woofer),
                         float(point.gain_db_horn), float(point.relative_delay_ms)),
            "numeric_axes": {axis: metrics.get(axis) for axis in axes},
            "axis_directions": dict(CROSSOVER_AXIS_DIRECTIONS),
            "feasibility": {
                "metrics_admissible": bool(metrics_admissible),
                "crossover_physics_not_failed": bool(physics_ok),
                "complete": bool(complete),
            },
            "completeness": {"complete": bool(complete), "missing_axes": missing},
            "interiority": {"gain_interior": bool(gain_interior),
                            "delay_interior": bool(delay_interior)},
            "raw_metrics": {
                "xo_ripple_raw_db": metrics.get("xo_ripple_raw_db"),
                "xo_ripple_masked_db": metrics.get("xo_ripple_masked_db"),
                "common_band_ripple_raw_db": raw_common,
                "admissibility_status": admissibility.get("status"),
                "admissibility_tokens": list(admissibility.get("tokens") or []),
            },
            "fidelity": "SCREEN_COMPLEX_APPROX",
            "data_quality": {"null_flag": physics},
            "crossover_physics": physics,
            "status": "SCREEN",
        }
        all_rows.append(row)
        if all(row["feasibility"].values()):
            rows.append(row)

    incomplete_rows = [
        {"row_id": row["row_id"], "missing_axes": row["completeness"]["missing_axes"]}
        for row in all_rows if not row["completeness"]["complete"]
    ]
    feasible_rows = [row["row_id"] for row in all_rows if all(row["feasibility"].values())]

    frontier: list[str] = []
    report = {"markdown": "", "json": ""}
    if rows:
        display_axes = tuple(axes) + (CROSSOVER_STATUS_AXIS,)
        report = score.render_report(rows, axes=display_axes)
        frontier = list(json.loads(report["json"])["pareto_frontier"])
    else:
        display_axes = tuple(axes) + (CROSSOVER_STATUS_AXIS,)

    by_id = {row["row_id"]: row for row in all_rows}
    usable: list[str] = []
    for row in all_rows:
        metrics = row["raw_metrics"]
        if not all(row["feasibility"].values()):
            continue
        if not row["interiority"]["gain_interior"] or not row["interiority"]["delay_interior"]:
            continue
        raw_common = metrics["common_band_ripple_raw_db"]
        raw_window = metrics["xo_ripple_raw_db"]
        if not _is_finite_number(raw_common) or not _is_finite_number(raw_window):
            continue
        if float(raw_common) > XO_RIPPLE_ADMISSIBLE_DB:
            continue
        if float(raw_window) > XO_RIPPLE_ADMISSIBLE_DB:
            continue
        usable.append(row["row_id"])
    usable.sort(key=lambda rid: (float(by_id[rid]["raw_metrics"]["common_band_ripple_raw_db"]),
                                 rid))

    # --- gain edge: a min-RAW-ripple point on the gain boundary is not a best point.
    graded = [p for p in points if _is_finite_number(p.metrics.get("xo_ripple_raw_db"))]
    min_point = min(graded, key=lambda p: (float(p.metrics["xo_ripple_raw_db"]),
                                           p.fc_hz, p.point_id)) if graded else None
    pinned = bool(min_point is not None and (
        abs(float(min_point.gain_db_horn) - gain_lo) <= 1e-9
        or abs(float(min_point.gain_db_horn) - gain_hi) <= 1e-9))
    required_at_fc = None
    if min_point is not None:
        required_at_fc = (required_offsets.get("by_fc") or {}).get(f"{min_point.fc_hz:g}")
    gain_edge = {
        "metric": "xo_ripple_raw_db",
        "pinned": pinned,
        "token": GAIN_EDGE_TOKEN if pinned else None,
        "at_declared_range_edge": pinned,
        "min_ripple_point_id": None if min_point is None else min_point.point_id,
        "min_ripple_db": (None if min_point is None
                          else float(min_point.metrics["xo_ripple_raw_db"])),
        "min_ripple_masked_db": (None if min_point is None
                                 else min_point.metrics.get("xo_ripple_masked_db")),
        "min_ripple_gain_db_horn": None if min_point is None
        else float(min_point.gain_db_horn),
        "gain_range_db": [gain_lo, gain_hi],
        "channel_level_offset_at_that_fc_db": (
            None if not isinstance(required_at_fc, Mapping)
            else required_at_fc.get("channel_level_offset_db")),
        "balance_gain_at_that_fc_db": (
            None if not isinstance(required_at_fc, Mapping)
            else required_at_fc.get("balance_gain_db_horn")),
        "ripple_optimal_gain_at_that_fc_db": (
            None if not isinstance(required_at_fc, Mapping)
            else required_at_fc.get("ripple_optimal_gain_db_horn")),
        "why": ("the lowest-raw-ripple scanned gain is the range boundary, so the gain that "
                "would flatten the summed band is outside DspRanges; the min-ripple row is "
                "reported but never as a best point (see required_level_offsets for the level "
                "offset and the per-case ripple optimum)") if pinned
        else "the lowest-raw-ripple scanned gain is interior to DspRanges.gain_db_range",
    }

    # --- delay edge: a min-ripple point on the *scanned delay grid* boundary is labelled.
    delay_pinned = bool(min_point is not None and (
        abs(float(min_point.relative_delay_ms) - delay_lo) <= 1e-9
        or abs(float(min_point.relative_delay_ms) - delay_hi) <= 1e-9))
    delay_edge = {
        "metric": "xo_ripple_raw_db",
        "pinned": delay_pinned,
        "token": DELAY_EDGE_TOKEN if delay_pinned else None,
        "at_scanned_grid_edge": delay_pinned,
        "at_declared_range_edge": bool(min_point is not None and (
            abs(float(min_point.relative_delay_ms) - float(ranges.relative_delay_ms_range[0]))
            <= 1e-9
            or abs(float(min_point.relative_delay_ms)
                   - float(ranges.relative_delay_ms_range[1])) <= 1e-9)),
        "min_ripple_delay_ms": (None if min_point is None
                                else float(min_point.relative_delay_ms)),
        "scanned_delay_grid_ms": [float(v) for v in delay_grid],
        "declared_delay_range_ms": [float(ranges.relative_delay_ms_range[0]),
                                    float(ranges.relative_delay_ms_range[1])],
        "why": ("the lowest-raw-ripple scanned delay is the edge of the scanned grid, so the "
                "phase-alignment optimum is not bracketed by this grid; the row is reported as "
                "a scanned minimum, never as an interior time alignment") if delay_pinned
        else "the lowest-raw-ripple scanned delay is interior to the scanned delay grid",
    }

    # --- best point: BOTH raw ripples inside the cap, on an admissible grid, interior gain.
    # The delay boundary is labelled on the chosen row rather than used to suppress it, because
    # a caller can legitimately scan a single delay (the CLI pass-1 probe does).
    candidates: list[CrossoverPointV1] = []
    for point in graded:
        admissibility_point = point.metrics.get("admissibility") or {}
        if str(admissibility_point.get("status")) != "ADMISSIBLE":
            continue
        if (abs(float(point.gain_db_horn) - gain_lo) <= 1e-9
                or abs(float(point.gain_db_horn) - gain_hi) <= 1e-9):
            continue
        raw = point.metrics.get("xo_ripple_raw_db")
        common = point.metrics.get("common_band_ripple_raw_db")
        if not (_is_finite_number(raw) and _is_finite_number(common)):
            continue
        if float(raw) > XO_RIPPLE_ADMISSIBLE_DB or float(common) > XO_RIPPLE_ADMISSIBLE_DB:
            continue
        candidates.append(point)
    best = (min(candidates, key=lambda p: (float(p.metrics["common_band_ripple_raw_db"]),
                                           float(p.metrics["xo_ripple_raw_db"]),
                                           p.point_id)) if candidates else None)
    best_point = None if best is None else best.point_id
    if best is not None:
        best_note = ("min-raw-ripple point with BOTH the own-window and the common-band raw "
                     "ripple inside the admission cap, on an admissible grid and interior to "
                     "the declared gain range; a crossover alignment, never a speaker ranking")
        if (abs(float(best.relative_delay_ms) - delay_lo) <= 1e-9
                or abs(float(best.relative_delay_ms) - delay_hi) <= 1e-9):
            best_note += (f"; {DELAY_EDGE_TOKEN}: its delay is the edge of the scanned grid, "
                          "so it is not an interior time-alignment optimum")
    elif pinned:
        best_note = ("GAIN_EDGE_PINNED: no best point - the required level is outside "
                     "DspRanges.gain_db_range")
    else:
        best_note = ("no point meets the raw-ripple admission cap on a resolved grid; the "
                     "min-raw-ripple row is still reported in gain_edge")

    # --- top_k: deliberate diversity over the Pareto frontier, not row_id order.
    pool = frontier or usable
    top = _diverse_top_k(pool, by_id, int(top_k), ranges=ranges,
                         delay_grid=delay_grid, order_grid=order_grid)

    if not usable:
        tokens: dict[str, int] = {}
        for row in all_rows:
            for token in row["raw_metrics"]["admissibility_tokens"]:
                tokens[str(token)] = tokens.get(str(token), 0) + 1
        blocking = sorted(tokens.items(), key=lambda item: (-item[1], item[0]))[:4]
        winner_status = (
            "no admissible point: no scanned point is both feasible and complete with a raw "
            "common-band ripple <= " f"{XO_RIPPLE_ADMISSIBLE_DB:g} dB on an interior grid"
            + ("" if not blocking else
               " (most common refusals: "
               + ", ".join(f"{token} x{count}" for token, count in blocking) + ")"))
    elif len(usable) == 1:
        winner_status = "exactly one admissible point on a resolved interior grid"
    else:
        winner_status = (f"{len(usable)} admissible points; no sole winner is named")
    winner = usable[0] if len(usable) == 1 else None

    return {
        "axes": list(axes),
        "display_axes": list(display_axes),
        "axes_omitted": omitted,
        "axes_missing_counts": missing_counts,
        "missing_objective_policy": ("a missing required objective marks that POINT incomplete; "
                                     "the axis is dropped only when no point can supply it"),
        "directions": {axis: CROSSOVER_AXIS_DIRECTIONS[axis] for axis in axes},
        "constraints": {
            "xo_ripple_db_max": XO_RIPPLE_ADMISSIBLE_DB,
            "xo_ripple_metric": ("common_band_ripple_raw_db (RAW; the masked value is a "
                                 "diagnostic and never an admission criterion)"),
            "comparison_band_hz": [float(comparison_band_hz[0]), float(comparison_band_hz[1])],
            "require_crossover_physics": "not FAIL: vertical/oblique null",
            "require_metrics_admissible": (f">= {MIN_XO_WINDOW_SAMPLES} raw samples in the XO "
                                           f"window, >= {MIN_XO_SIDE_SAMPLES} per skirt, a "
                                           f"sample within {NEAR_FC_OCT:.3f} oct of fc, no gap "
                                           f"> {MAX_XO_GAP_OCT:.4f} oct"),
            "require_interior_gain": "gain_db_horn strictly inside DspRanges.gain_db_range",
            "require_interior_delay": "relative_delay_ms strictly inside the scanned delay grid",
            "note": "Pareto membership is a metrics statement; admissibility additionally "
                    "requires the raw ripple cap and a resolved interior grid",
        },
        "completeness": {
            "assessable_axes": list(axes),
            "complete_rows": sum(1 for row in all_rows
                                 if row["completeness"]["complete"]),
            "incomplete_rows": incomplete_rows[:60],
            "incomplete_count": len(incomplete_rows),
        },
        "feasible_rows": feasible_rows,
        "admissible_rows": usable,
        "admissible_winner": (usable[0] if len(usable) == 1 else None),
        "best_point": best_point,
        "best_status": best_note,
        "gain_edge": gain_edge,
        "delay_edge": delay_edge,
        "gain_baseline": dict(gain_baseline or {}),
        "delay_resolution": dict(delay_resolution or {}),
        "delay_refinement": dict(delay_refinement or {"status": "UNAVAILABLE"}),
        "required_level_offsets": dict(required_offsets),
        "pareto_frontier": frontier,
        "pareto_basis": ("Pareto over feasible, complete points on the assessable axes only"),
        "top_k": top,
        "top_k_policy": (f"deliberate-diversity shortlist of at most {int(top_k)} feasible rows: "
                         "greedy farthest-point over normalised (fc, order, polarity, gain, "
                         "delay); a shortlist for inspection, never a ranking"),
        "winner": winner,
        "winner_status": winner_status,
        "winner_is": "crossover alignment only - never a speaker ranking",
        "system_objective_version": int(C.SYSTEM_OBJECTIVE_VERSION),
        "null_handling": _null_handling(),
        "report": {"markdown": report["markdown"], "json": report["json"]},
        "identities": _identities(case_id=case_id, calibration_id=calibration_id,
                                  domain_ids=domain_ids, requested=requested,
                                  level_grid=level_grid, delay_grid=delay_grid,
                                  order_grid=order_grid, polarity_grid=polarity_grid),
    }


def _diverse_top_k(ids: Sequence[str], by_id: Mapping[str, Mapping[str, Any]], k: int, *,
                   ranges: C.DspRanges, delay_grid: Sequence[float],
                   order_grid: Sequence[str]) -> list[str]:
    """Deterministic farthest-point shortlist over the declared DSP parameters."""
    ordered = [str(rid) for rid in ids]
    if k <= 0 or not ordered:
        return []
    if len(ordered) <= k:
        return ordered[:k]
    order_index = {name: float(index) for index, name in enumerate(order_grid)}

    def vector(rid: str) -> tuple[float, ...]:
        row = by_id[rid]
        key = row["sort_key"]
        fc, order, polarity, gain, delay = key
        return (
            math.log2(float(fc)) if float(fc) > 0.0 else 0.0,
            order_index.get(str(order), 0.0),
            float(polarity),
            float(gain),
            float(delay),
        )

    pool = [vector(rid) for rid in ordered]
    spans = []
    for index in range(len(pool[0])):
        values = [vec[index] for vec in pool]
        lo, hi = min(values), max(values)
        spans.append((hi - lo) if hi > lo else 1.0)

    def distance(a: tuple[float, ...], b: tuple[float, ...]) -> float:
        return math.sqrt(sum(((x - y) / span) ** 2 for x, y, span in zip(a, b, spans)))

    # The seed is the lowest raw common-band ripple (deterministic, and the honest place to look
    # first); the rest is pure diversity.
    seed = min(ordered, key=lambda rid: (
        float(by_id[rid]["raw_metrics"]["common_band_ripple_raw_db"]
              if _is_finite_number(by_id[rid]["raw_metrics"]["common_band_ripple_raw_db"])
              else float("inf")), rid))
    selected = [seed]
    remaining = [rid for rid in ordered if rid != seed]
    while len(selected) < min(int(k), len(ordered)) and remaining:
        best: tuple[float, str] | None = None
        for rid in remaining:
            nearest = min(distance(vector(rid), vector(chosen)) for chosen in selected)
            key = (-nearest, rid)
            if best is None or key < best:
                best = key
        assert best is not None
        selected.append(best[1])
        remaining.remove(best[1])
    return selected


def _is_finite_number(value: Any) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _sum_basis_label() -> str:
    from hornlab_search.system import reference

    return reference.SUM_BASIS_SHARED


def _external_null_entry(band_hz: Sequence[float]) -> dict[str, Any]:
    low, high = float(band_hz[0]), float(band_hz[1])
    bracket = EXTERNAL_NULL_FINDING["bracket_hz"]
    return {
        **{key: value for key, value in EXTERNAL_NULL_FINDING.items()},
        "in_study_band": bool(low <= float(bracket[0]) and float(bracket[1]) <= high),
    }


def _null_handling() -> dict[str, Any]:
    return {
        "rule": "aggregates are reported raw and null-masked; a stored per-channel sample "
                f">= {NULL_DEPTH_DB:g} dB below its band median is a bracketed null, and "
                f"+-{NULL_BRACKET_SAMPLES} stored sample(s) around it are excluded from the "
                "ranking axes; crossover-induced nulls in the summed response are not masked",
        "nulls_are_reported_separately": True,
    }


def _identities(*, case_id: str, calibration_id: str, domain_ids: Sequence[str],
                requested: Sequence[float], level_grid: Sequence[float],
                delay_grid: Sequence[float], order_grid: Sequence[str],
                polarity_grid: Sequence[float]) -> dict[str, Any]:
    return {
        "case_identity": case_id,
        "analysis_id": analysis_identity(
            case_id=case_id, calibration_id=calibration_id, domain_ids=domain_ids,
            policy=CROSSOVER_POLICY, crossovers_hz=requested, levels_db=level_grid,
            delays_ms=delay_grid, orders=order_grid, polarities=polarity_grid),
        "calibration_id": calibration_id,
        "domains": list(domain_ids),
        "orders": [str(v) for v in order_grid],
        "polarities": [float(v) for v in polarity_grid],
        "crossovers_hz": [float(v) for v in requested],
        "levels_db": [float(v) for v in level_grid],
        "delays_ms": [float(v) for v in delay_grid],
    }


def _quality_tokens(response: C.SystemResponse,
                    calibration: Mapping[str, Any]) -> dict[str, Any]:
    state = str(calibration.get("state"))
    quality = str(calibration.get("quality") or TOKEN_UNKNOWN)
    if state == TOKEN_CALIBRATED and quality == "MEASURED":
        status = "MEASURED"
    elif state == TOKEN_CALIBRATED and quality == "DRIVER_INFORMED":
        status = "DRIVER_INFORMED"
    elif state == TOKEN_CALIBRATED:
        status = "APPROXIMATION"
    elif state == TOKEN_SHARED_SENSITIVITY:
        status = "INSTALLED_PROXY"
    else:  # pragma: no cover - _answer_metadata refuses every other state
        status = TOKEN_UNKNOWN
    return {
        "report_status": status,
        "allowed_status_tokens": ["SCREEN", "INSTALLED_PROXY", "DRIVER_INFORMED",
                                  "MEASURED", TOKEN_UNKNOWN],
        "fidelity": str(response.fidelity),
        "calibration_quality": quality if state == TOKEN_CALIBRATED else TOKEN_UNKNOWN,
        "note": ("no status token is a measurement claim unless it is MEASURED and the record "
                 "says so; UNKNOWN is always spelled out"),
    }


def _validity(*, case_id: str, plan_id: str, candidate_id: str,
              calibration: Mapping[str, Any], calibration_id: str,
              band_hz: tuple[float, float], freqs: np.ndarray,
              curves: Sequence[_Curve], on_axis_label: str,
              nulls: Sequence[Mapping[str, Any]], quality_tokens: Mapping[str, Any],
              sound_power: Mapping[str, Any],
              ranking: Mapping[str, Any],
              ranges: C.DspRanges,
              ranges_source: Mapping[str, Any] | None = None,
              comparison_band_hz: Sequence[float] | None = None,
              polarity_grid: Sequence[float] = (1.0,),
              delay_resolution: Mapping[str, Any] | None = None,
              gain_baseline: Mapping[str, Any] | None = None) -> dict[str, Any]:
    vertical = _window_labels(curves, on_axis_label, vertical=True)
    horizontal = _window_labels(curves, on_axis_label, vertical=False)
    gain_lo, gain_hi = float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1])
    return {
        "metrics_schema": METRICS_SCHEMA,
        "study_revision": STUDY_REVISION,
        "band_hz": [float(band_hz[0]), float(band_hz[1])],
        "comparison_band_hz": (None if comparison_band_hz is None else
                               [float(comparison_band_hz[0]), float(comparison_band_hz[1])]),
        "comparison_band_rule": (
            "intersection of the declared band with [min(fc)*2^-0.5, max(fc)*2^0.5] over the "
            "REQUESTED crossover set; the same band for every point, so candidate crossovers are "
            "compared on one grid independent of each point's own XO window"),
        "stored_frequencies_hz": [float(f) for f in freqs],
        "no_frequency_interpolation": True,
        "on_axis_label": on_axis_label,
        "gain_range_db": [gain_lo, gain_hi],
        "gain_range_source": dict(ranges_source or {
            "spec": None,
            "spec_id": None,
            "note": "contracts.DspRanges defaults (library call; no spec supplied)",
        }),
        "angular_window_deg": {
            "vertical": [-_MAX_VERTICAL_DEG, _MAX_VERTICAL_DEG],
            "horizontal": [-_MAX_HORIZONTAL_DEG, _MAX_HORIZONTAL_DEG],
            "min_off_axis_deg": _MIN_OFF_AXIS_DEG,
            "declared_vertical_labels": vertical,
            "declared_horizontal_labels": horizontal,
        },
        "angular_validity": {
            "declared_directions": {curve.label: [float(curve.azimuth_deg),
                                                  float(curve.elevation_deg)]
                                    for curve in curves},
            "interpolated": False,
            "sparse_cuts_are_not_spinorama": True,
        },
        "spl_reference": ("dB relative to the on-axis band maximum of the same DSP point; an "
                          "absolute SPL/sensitivity/dB-per-watt claim needs the calibration "
                          "record's declared reference and is never made here"),
        "calibration_state": str(calibration.get("state")),
        "calibration_quality": str(calibration.get("quality") or TOKEN_UNKNOWN),
        "calibration_source": calibration.get("source"),
        "calibration_per_input": dict(calibration.get("per_input") or {}),
        "response_data_quality": calibration.get("data_quality"),
        "sum_basis": _sum_basis_label(),
        "sum_basis_source": ("every excited channel shares one per-input basis after admission "
                            "(Lane A apply_calibration or a stored shared sensitivity basis); a "
                            "nominal per-input sum never reaches this study"),
        "curves": [
            {
                "label": curve.label,
                "domain_id": curve.domain_id,
                "per_input": dict(curve.per_input),
                "distance_m": {name: basis.distance_m for name, basis in curve.bases.items()},
                "angular_frame": {name: basis.angular_frame
                                  for name, basis in curve.bases.items()},
                "source_geometry_hash": {name: basis.source_geometry_hash
                                         for name, basis in curve.bases.items()},
                "azimuth_deg": float(curve.azimuth_deg),
                "elevation_deg": float(curve.elevation_deg),
                "calibration_id": curve.calibration_id,
                "sum_basis": _sum_basis_label(),
            }
            for curve in curves
        ],
        "external_null_findings": [_external_null_entry(band_hz)],
        "reference_v_rms": calibration.get("reference_v_rms"),
        "calibration_polarity": calibration.get("polarity"),
        "calibration_assumptions": calibration.get("assumptions"),
        "model_fidelity": str(quality_tokens.get("fidelity")),
        "report_status": quality_tokens,
        "numerical_confidence": {
            "status": "SINGLE_MESH",
            "reason": ("one solved mesh and one stored frequency grid per case; mesh/frequency "
                       "convergence at nulls is not established (R6), so small dB differences "
                       "and crossover rankings at nulls are not defensible"),
            "precision_note": "float32/float64 control bounded at 0.0029 dB on one mesh (R9)",
        },
        "stored_nulls": [dict(entry) for entry in nulls],
        "null_handling": {
            "depth_threshold_db": NULL_DEPTH_DB,
            "bracket_samples": NULL_BRACKET_SAMPLES,
            "excluded_frequencies_hz": [float(freqs[i]) for i in
                                        np.nonzero(_null_excluded_mask(freqs, nulls))[0]],
            "interpolated": False,
        },
        "sound_power": dict(sound_power),
        "headroom_excursion": {"status": "UNAVAILABLE", "token": TOKEN_HEADROOM},
        "identities": {
            "candidate_id": candidate_id,
            "plan_id": plan_id,
            "calibration_id": calibration_id,
            "case_identity": case_id,
            "analysis_id": str(ranking.get("identities", {}).get("analysis_id")),
        },
        "admission": {
            "primary_metric": "xo_ripple_raw_db / common_band_ripple_raw_db",
            "masked_role": ("diagnostic only; a null-masked value is never an admission "
                            "criterion and is never the headline number"),
            "xo_ripple_db_max": XO_RIPPLE_ADMISSIBLE_DB,
            "min_window_samples": MIN_XO_WINDOW_SAMPLES,
            "min_side_samples": MIN_XO_SIDE_SAMPLES,
            "near_fc_oct": NEAR_FC_OCT,
            "max_gap_oct": MAX_XO_GAP_OCT,
            "min_null_samples": MIN_NULL_SAMPLES,
            "tokens": sorted([
                XO_WINDOW_OUTSIDE_BAND, XO_WINDOW_TOO_SPARSE, XO_WINDOW_SKIRT_UNRESOLVED,
                XO_WINDOW_NO_SAMPLE_NEAR_FC, XO_WINDOW_GAP_UNRESOLVED, COMMON_BAND_TOO_SPARSE,
                COMMON_BAND_GAP_UNRESOLVED, RAW_RIPPLE_UNAVAILABLE, NULL_DETECTOR_SPARSE,
                DIRECTIVITY_NO_OFF_AXIS, DIRECTIVITY_ON_AXIS_NULL, SLOPE_WINDOW_EDGE,
                SLOPE_WINDOW_NULL, SLOPE_WINDOW_SPARSE, GAIN_EDGE_TOKEN, DELAY_EDGE_TOKEN,
            ]),
        },
        "polarity_grid": [float(v) for v in polarity_grid],
        "order_grid": [str(v) for v in ranking.get("identities", {}).get("orders", [])] or None,
        "order_grid_source": (
            "the spec's dsp.crossover_types (the only types contracts.validate_dsp_point accepts "
            "for this range); LR2/LR4/LR8 are implemented - a study that declares them scans them"),
        "polarity_note": (
            "a +1-only grid cannot make a polarity claim; the CLI scans both polarities and each "
            "row states its own polarity_woofer"),
        "delay_resolution": dict(delay_resolution or {}),
        "gain_baseline": dict(gain_baseline or {}),
        "regression_fixtures": {key: dict(value)
                                for key, value in REGRESSION_FIXTURES.items()},
        "policy": CROSSOVER_POLICY,
        "study_domain": STUDY_DOMAIN,
    }


# --------------------------------------------------------------------------- reporting

def study_to_report_markdown(study: CrossoverStudyV1) -> str:
    """Deterministic Markdown report for one study (same bytes on every replay)."""
    validity = study.validity
    ranking = study.ranking
    band = validity.get("band_hz") or [None, None]
    status = dict(validity.get("report_status") or {})
    identities = dict(validity.get("identities") or {})
    window = validity["angular_window_deg"]
    comparison_band = validity.get("comparison_band_hz") or [None, None]
    admission = dict(validity.get("admission") or {})
    lines = [
        f"# Crossover study (report-only) - revision {validity.get('study_revision', STUDY_REVISION)}"
        f" / {validity.get('metrics_schema', METRICS_SCHEMA)}", "",
    ]
    supersedes = validity.get("supersedes")
    if isinstance(supersedes, Mapping):
        lines.extend([
            f"**SUPERSEDES `{supersedes.get('superseded_file')}` / "
            f"`{supersedes.get('superseded_markdown')}`.** {supersedes.get('reason')}", "",
            "The historic report is left byte-identical and remains retrievable; this file is a "
            "NEW revision beside it, never a rewrite in place.", "",
        ])
    lines.extend([
        f"candidate_id: {study.candidate_id}  ",
        f"plan_id: {study.plan_id}  ",
        f"calibration_id: {study.calibration_id or '(none: shared sensitivity basis)'}  ",
        f"report_status: {status.get('report_status', TOKEN_UNKNOWN)}  ",
        f"fidelity: {validity.get('model_fidelity')}  ",
        f"calibration_state: {validity.get('calibration_state')} / "
        f"{validity.get('calibration_quality')}  ",
        f"band_hz: {band[0]} .. {band[1]}  ",
        f"common comparison band_hz: {comparison_band[0]} .. {comparison_band[1]}  ",
        f"observations: {', '.join(study.observation_labels)}  ",
        f"case_identity: {identities.get('case_identity')}  ",
        f"analysis_id: {identities.get('analysis_id')}", "",
        "**A CPU recombination of stored complex fields, not a measurement, not a sensitivity "
        "or dB/W figure, and not a system or product ranking.**", "",
        "**Framing (read before any number).** The conclusions this report supports are "
        "RELATIONAL: which crossover frequency reduces the vertical cancellation, which polarity "
        "is correct, what gain/delay minimises a null, how the filtered acoustic branches differ "
        "between two crossover frequencies, and whether an off-axis null persists while the "
        "on-axis curve looks good. They are robust to a smooth scalar transfer difference between "
        "the channels. Absolute SPL, sensitivity and dB/W are WITHHELD: no complete "
        "compression-driver motor model exists for the 1-inch throat, so a calibrated record here "
        "can only be an APPROXIMATION whose horn transfer is synthetic-shaped while the installed "
        "fields, frame, phases and geometry are real.", "",
        "**RAW IS PRIMARY (revision v2).** Every row states the RAW sampled peak-to-peak ripple "
        "over its crossover window and over the fixed comparison band. The null-masked value is a "
        "diagnostic reported beside it (with the exact kept/masked frequency lists in the JSON); "
        "it is never an admission criterion and never the headline number.", "",
        "## Validity", "",
        f"- calibration_id: `{study.calibration_id or '(none: shared sensitivity basis)'}`"
        + (" (composite set id; per-probe ids below)" if validity.get("calibration_id_set")
           else "")
        + f"; plan_id: `{study.plan_id}`; candidate_id: `{study.candidate_id}`",
        f"- sum basis: `{validity.get('sum_basis')}` ({validity.get('sum_basis_source')})",
        f"- gain range: {validity.get('gain_range_db')} dB from "
        f"`{(validity.get('gain_range_source') or {}).get('spec') or 'contracts defaults'}`"
        + (f" (spec_id `{(validity.get('gain_range_source') or {}).get('spec_id')}`)"
           if (validity.get("gain_range_source") or {}).get("spec_id") else "")
        + f"; scanned at {DEFAULT_GAIN_STEP_DB:g} dB steps",
        *([f"- run policy: {validity['run_policy']}"] if validity.get("run_policy") else []),
        f"- polarity grid: {validity.get('polarity_grid')} - {validity.get('polarity_note')}",
        f"- frequency use: {len(study.frequencies_hz)} stored response samples; no interpolation "
        "in the recombination",
        f"- common comparison band: {validity.get('comparison_band_rule')}",
        f"- admission: raw ripple <= {admission.get('xo_ripple_db_max')} dB AND >= "
        f"{admission.get('min_window_samples')} raw samples in the XO window, >= "
        f"{admission.get('min_side_samples')} per skirt, a sample within "
        f"{admission.get('near_fc_oct')} oct of fc and no gap > {admission.get('max_gap_oct')} "
        "oct; the masked value is diagnostic only",
    ])
    transfer = validity.get("calibration_transfer")
    if isinstance(transfer, Mapping) and transfer.get("interpolation") is not None:
        record_samples = transfer.get("record_samples") or {}
        response_samples = transfer.get("response_samples") or {}
        lines.append(
            f"- calibration transfer: `{transfer.get('interpolation')}` "
            f"({transfer.get('axis') or 'log10 f'}), "
            f"{sorted(set(record_samples.values()))} transfer sample(s) -> "
            f"{sorted(set(response_samples.values()))} response sample(s), band "
            f"{_fmt((transfer.get('band_hz') or [None, None])[0])}-"
            f"{_fmt((transfer.get('band_hz') or [None, None])[1])} Hz; see `calibration_id`. "
            "The transfer interpolation is Lane A's; the recombination itself adds none")
    else:
        lines.append("- calibration transfer: none (shared sensitivity basis, no record)")
    restriction = validity.get("band_restriction") or {}
    dropped = sorted({f for values in (restriction.get("dropped_frequencies_hz") or {}).values()
                      for f in values})
    if dropped:
        lines.append(
            f"- out-of-band stored samples refused (dropped, never extrapolated): "
            f"{', '.join(f'{f:g}' for f in dropped)} Hz")
    lines.extend([
        f"- angular window: vertical {window['vertical']}, horizontal {window['horizontal']}",
        f"- vertical directions inspected: "
        f"{', '.join(window['declared_vertical_labels']) or '(none declared)'}",
        f"- level reference: {validity.get('spl_reference')}",
        f"- numerical confidence: {validity['numerical_confidence']['status']} - "
        f"{validity['numerical_confidence']['reason']}",
        f"- headroom/excursion: {validity['headroom_excursion']['status']}",
        f"- sound power: {validity['sound_power']['status']} "
        f"({validity['sound_power'].get('reason') or validity['sound_power'].get('standard')})",
        "",
        "### Per-curve basis",
        "",
        "| curve | domain | per-input | distance m | frame | source geometry | sum basis |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    for entry in validity.get("curves") or []:
        distances = sorted({str(v) for v in (entry.get("distance_m") or {}).values()})
        frames = sorted({str(v) for v in (entry.get("angular_frame") or {}).values()})
        geoms = sorted({str(v) for v in (entry.get("source_geometry_hash") or {}).values()})
        per_input = sorted({str(v) for v in (entry.get("per_input") or {}).values()})
        lines.append(
            f"| {entry.get('label')} | {entry.get('domain_id')} | {', '.join(per_input)} | "
            f"{', '.join(distances)} | {', '.join(frames)} | {', '.join(geoms)} | "
            f"{entry.get('sum_basis')} |")
    for finding in validity.get("external_null_findings") or []:
        state = "inside" if finding.get("in_study_band") else "outside"
        lines.append("")
        lines.append(
            f"**Bracketed null ({state} this band):** near {finding['freq_near_hz']:g} Hz, "
            f"bracketed only by the stored samples "
            f"{finding['bracket_hz'][0]:g} / {finding['bracket_hz'][1]:g} Hz. Reported as a "
            "bracketed location; not interpolated to a shape, not shaped by any DSP point "
            f"({finding['source']}).")
    per_probe = validity.get("calibration_ids") or {}
    if per_probe:
        ownership = validity.get("calibration_domains") or {}
        curve_ids = {entry.get("label"): entry.get("calibration_id")
                     for entry in validity.get("curves") or []}
        quality = ", ".join(validity.get("quality_tokens") or [TOKEN_UNKNOWN])
        lines.extend([
            "",
            "## Calibration used (per probe)", "",
            f"- quality: **{quality}** · state: {validity.get('calibration_state')}",
            f"- records source: `{validity.get('records_source') or 'supplied by caller'}`",
            f"- driver model: {validity.get('driver_model_note') or DRIVER_MODEL_NOTE}",
            "",
            "| probe | domain | calibration_id | curve calibration_id |",
            "| --- | --- | --- | --- |",
        ])
        for label in sorted(per_probe):
            lines.append(
                f"| {label} | {ownership.get(label) or '-'} | `{per_probe[label]}` | "
                f"`{curve_ids.get(label) or '-'}` |")
        source = str(validity.get("records_source") or "")
        if "lane_a_builder" in source:
            lines.extend([
                "",
                "**Record provenance (read this).** The stored record set (`index.json`) covers "
                "the case it declares, so this case's records were produced by Lane A's own "
                "builder at run time (`build_record(case_dir, domain_id)`), not read from a "
                "stored set: a record is accepted only for the case/domain it declares. Lane A "
                "can emit a second per-case `index.json` if both lanes agree it is needed; this "
                "report does not create one.",
            ])
    stored_nulls = validity.get("stored_nulls") or []
    if stored_nulls:
        lines.extend(["", "- stored nulls (bracketed, never interpolated): " + "; ".join(
            f"{entry['channel']} @ {entry['freq_hz']:g} Hz "
            f"(bracket {entry['bracket_hz'][0]:g}-{entry['bracket_hz'][1]:g} Hz, "
            f"{entry['depth_below_band_median_db']:.1f} dB below band median)"
            for entry in stored_nulls)])
        lines.append(f"- null handling: {ranking['null_handling']['rule']}")
    lines.extend([
        "",
        "## Ranking (report-only)", "",
        f"- axes: {', '.join(ranking['axes']) or '(none assessable)'}",
        f"- axes not assessable anywhere: "
        f"{', '.join(sorted(ranking.get('axes_omitted') or {})) or '(none)'}",
        f"- missing objectives per axis (points): {ranking.get('axes_missing_counts')}",
        f"- completeness: {ranking['completeness']['complete_rows']} complete, "
        f"{ranking['completeness']['incomplete_count']} incomplete "
        f"(policy: {ranking.get('missing_objective_policy')})",
        f"- feasible rows: {len(ranking.get('feasible_rows') or [])}",
        f"- pareto_frontier ({ranking.get('pareto_basis')}): "
        f"{len(ranking.get('pareto_frontier') or [])} row(s)",
        f"- top_k ({ranking['top_k_policy']}): {', '.join(ranking['top_k']) or '(none)'}",
        f"- winner: {ranking['winner'] or '(none)'} ({ranking['winner_status']})",
        f"- winner_is: {ranking['winner_is']}",
        f"- best point: {ranking.get('best_point') or '(none)'} "
        f"({ranking.get('best_status')})",
        f"- admissible rows (raw common-band ripple <= {admission.get('xo_ripple_db_max')} dB, "
        f"resolved interior grid, physics not FAIL): "
        f"{', '.join(ranking.get('admissible_rows') or []) or '(none)'}",
    ])
    edge = ranking.get("gain_edge") or {}
    if edge.get("pinned"):
        lines.extend([
            "",
            f"**`{edge['token']}` - the lowest-raw-ripple scanned gain is the boundary of "
            f"DspRanges.gain_db_range {edge['gain_range_db']} at "
            f"{edge['min_ripple_gain_db_horn']:+.2f} dB (point {edge['min_ripple_point_id']}).** "
            f"At that crossover the measured level offset is "
            f"{_fmt(edge.get('channel_level_offset_at_that_fc_db'))} dB "
            f"(balance gain {_fmt(edge.get('balance_gain_at_that_fc_db'))} dB) and the per-case "
            f"ripple-optimal gain is {_fmt(edge.get('ripple_optimal_gain_at_that_fc_db'))} dB; "
            "the offset is outside the contract range, so no scanned point balances the band and "
            "the min-ripple row is a measurement of the range's limit, not a best crossover.",
        ])
    delay_edge = ranking.get("delay_edge") or {}
    if delay_edge.get("pinned"):
        lines.extend([
            "",
            f"**`{delay_edge['token']}` - the lowest-raw-ripple scanned delay "
            f"({_fmt(delay_edge.get('min_ripple_delay_ms'))} ms) is the edge of the SCANNED delay "
            f"grid {delay_edge.get('scanned_delay_grid_ms')}.** {delay_edge.get('why')}. "
            "The coarse step is not a time alignment (see delay resolution).",
        ])
    resolution = validity.get("delay_resolution") or {}
    if resolution:
        lines.extend([
            "",
            "## Delay resolution", "",
            f"- coarse delay grid: {resolution.get('coarse_delays_ms')} ms "
            f"(step {resolution.get('coarse_step_ms')} ms)",
            f"- phase per ms and per coarse step by crossover: "
            f"{resolution.get('phase_deg_per_ms')} deg/ms, "
            f"{resolution.get('coarse_step_phase_deg')} deg/step",
            f"- {resolution.get('argument')}",
        ])
        refinement = ranking.get("delay_refinement") or {}
        if refinement.get("status") == "MEASURED":
            lines.extend(["", "| fc Hz | polarity | gain dB | coarse delay ms | coarse raw ripple "
                              "dB | fine best delay ms | fine raw ripple dB | improvement dB |",
                          "|---:|---|---:|---:|---:|---:|---:|---:|"])
            for entry in refinement.get("candidates") or []:
                lines.append(
                    f"| {entry['fc_hz']:g} | {entry['polarity_woofer']:+.0f} | "
                    f"{_fmt(entry['gain_db_horn'])} | {_fmt(entry['coarse_delay_ms'])} | "
                    f"{_fmt(entry['coarse_raw_ripple_db'])} | "
                    f"{_fmt(entry.get('fine_best_delay_ms'))} | "
                    f"{_fmt(entry.get('fine_raw_ripple_db'))} | "
                    f"{_fmt(entry.get('improvement_db'))} |")
            lines.append(
                f"- local scan at {refinement.get('fine_step_ms')} ms within +-"
                f"{refinement.get('half_span_ms')} ms of the coarse minimum; "
                f"{refinement.get('note')}")
        else:
            lines.append(f"- refinement: UNAVAILABLE ({refinement.get('reason')})")
    baseline = validity.get("gain_baseline") or {}
    if baseline:
        lines.extend([
            "",
            "## Gain baseline", "",
            f"- gain_db_woofer {baseline.get('gain_db_woofer')} dB, "
            f"gain_db_horn reference {baseline.get('gain_db_horn_at_reference')} dB: "
            f"{baseline.get('definition')}",
            f"- per-fc balance gain: {baseline.get('by_fc_balance_gain_db_horn')}",
        ])
    required = ranking.get("required_level_offsets") or {}
    if required.get("status") == "MEASURED":
        definitions = required.get("definitions") or {}
        comparability = required.get("comparability") or {}
        lines.extend([
            "",
            "## Measured channel level offset per crossover", "",
            f"- `channel_level_offset_db` = {definitions.get('channel_level_offset_db')}",
            f"- `balance_gain_db_horn` = {definitions.get('balance_gain_db_horn')}",
            f"- `ripple_optimal_gain_db_horn` = {definitions.get('ripple_optimal_gain_db_horn')}",
            f"- comparability: offset/balance - {comparability.get('channel_level_offset_db')}; "
            f"ripple-optimal - {comparability.get('ripple_optimal_gain_db_horn')}",
            f"- sample window per row is fc/2 ... 2fc, band- and null-masked; scan "
            f"{required['scan']['gain_db'][0]:+g} ... {required['scan']['gain_db'][1]:+g} dB at "
            f"{required['scan']['step_db']:g} dB; DSP range {required['dsp_gain_range_db']}", "",
            "| fc Hz | level offset dB (horn-woofer) | balance gain dB | balance inside DspRanges "
            "| ripple-optimal gain dB (per-case, not comparable) | ripple at that gain dB | "
            "offset delay ms |",
            "|---:|---:|---:|---|---:|---:|---:|",
        ])
        for key in sorted(required["by_fc"], key=float):
            entry = required["by_fc"][key]
            if entry.get("status") != "MEASURED":
                lines.append(f"| {key} | - | - | - | - | - | - |")
                continue
            lines.append(
                f"| {entry['fc_hz']:g} | {_fmt(entry['channel_level_offset_db'])} | "
                f"{_fmt(entry['balance_gain_db_horn'])} | "
                f"{entry['balance_gain_within_dsp_range']} | "
                f"{_fmt(entry['ripple_optimal_gain_db_horn'])} | "
                f"{_fmt(entry['ripple_db_at_ripple_optimal'])} | "
                f"{_fmt(entry['reference_delay_ms'])} |")
        best_id = ranking.get("best_point")
        if best_id:
            best = next((p for p in study.points if p.point_id == best_id), None)
            entry = required["by_fc"].get(f"{best.fc_hz:g}") if best else None
            if best is not None and isinstance(entry, Mapping):
                offset = entry.get("channel_level_offset_db")
                delta = (None if offset is None else float(best.gain_db_horn) + float(offset))
                lines.extend([
                    "",
                    f"- best point vs the level offset at its own fc: gain "
                    f"{_fmt(best.gain_db_horn)} dB + offset {_fmt(offset)} dB = "
                    f"{_fmt(delta)} dB. A small residual means the ripple optimum and the "
                    "level match agree; a larger one means the band's shape/phase (horn rise, "
                    "stored dips), not the level, sets the ripple minimum.",
                ])
    comp = validity.get("comparison_point")
    if isinstance(comp, Mapping):
        measured = comp.get("measured") or {}
        lines.extend([
            "",
            "## Controlled install-to-install comparison point", "",
            f"- fc {_fmt(comp.get('fc_hz'))} Hz · horn gain "
            f"{_fmt(comp.get('gain_db_horn'))} dB · delay {_fmt(comp.get('relative_delay_ms'))} ms "
            f"· woofer polarity {_fmt(comp.get('polarity_woofer'))}",
            f"- why: {comp.get('why')}",
            f"- per-case measured level offset at fc {_fmt(comp.get('fc_hz'))}: "
            f"{comp.get('per_case_channel_level_offset_db')} dB",
            f"- per-case ripple-optimal gain (NOT comparable across cases): "
            f"{comp.get('per_case_ripple_optimal_gain_db')} dB",
            f"- mean level offset before clamping: {_fmt(comp.get('mean_level_offset_db'))} dB "
            f"(range {comp.get('gain_range_db')}); the point above is the closest achievable "
            "common level and is applied identically to both installs",
        ])
        if measured:
            lines.append(
                f"- measured at this point: raw ripple {_fmt(measured.get('xo_ripple_raw_db'))} "
                f"dB (masked {_fmt(measured.get('xo_ripple_db'))}), vertical cancel "
                f"p90 {_fmt(measured.get('vertical_cancel_p90_db'))} dB / worst "
                f"{_fmt(measured.get('vertical_cancel_worst_db'))} dB, seat "
                f"{_fmt(measured.get('seat_variation_db'))} dB, EQ boost "
                f"{_fmt(measured.get('eq_max_boost_db'))} dB, null flag "
                f"{measured.get('null_flag')}")
        else:
            lines.append("- measured at this point: the point is not on this study's grid")
    lines.extend([
        "",
        "| point | raw ripple dB (PRIMARY) | masked dB (diagnostic) | n/kept | coverage | "
        "admissibility | acoustic HP dB/oct (horn branch, SIMULATED) | acoustic LP dB/oct "
        "(woofer branch, SIMULATED) | sum tilt HP/LP dB/oct | vertical cancel worst dB | p90 dB | "
        "seat worst dB | EQ boost uncapped dB | feasible dB | residual dB | null flag |",
        "|---|---:|---:|---|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ])
    for point in study.points:
        metrics = point.metrics
        branches = metrics.get("branch_slopes") or {}
        slopes = metrics.get("acoustic_slopes") or {}
        ripple = metrics.get("xo_ripple") or {}
        admission_point = metrics.get("admissibility") or {}
        tokens = ",".join(admission_point.get("tokens") or [])
        admissibility_cell = ("ADMISSIBLE" if admission_point.get("status") == "ADMISSIBLE"
                              else f"REFUSED[{tokens}]")
        eq = metrics.get("eq_demand") or {}
        lines.append(
            f"| {point.point_id} | {_fmt(metrics.get('xo_ripple_raw_db'))} | "
            f"{_fmt(metrics.get('xo_ripple_db'))} | "
            f"{ripple.get('n_samples')}/{ripple.get('n_kept')} | "
            f"{_fmt(ripple.get('coverage_fraction'))} | {admissibility_cell} | "
            f"{_slope_cell(branches.get('horn_highpass'))} | "
            f"{_slope_cell(branches.get('woofer_lowpass'))} | "
            f"{_fmt(slopes.get('highpass_db_oct'))}/{_fmt(slopes.get('lowpass_db_oct'))} | "
            f"{_fmt(metrics.get('vertical_cancel_worst_db'))} | "
            f"{_fmt(metrics.get('vertical_cancel_p90_db'))} | "
            f"{_fmt(metrics.get('seat_variation_db'))} | "
            f"{_fmt(metrics.get('eq_max_boost_db'))} | "
            f"{_fmt(metrics.get('eq_max_boost_feasible_db'))} | "
            f"{_fmt(eq.get('residual_after_cap_db'))} | "
            f"{point.axis_status.get('crossover_physics')} |")
    lines.extend([
        "",
        "## What this does not claim", "",
        "- an electrical LR4 is not an acoustic LR4: the acoustic HP/LP columns are the FILTERED "
        "BRANCH slopes (SIMULATED); the sum tilt is a separate column",
        "- the masked ripple is a diagnostic; the raw column is what the samples say",
        "- a normalized directivity transition needs an off-axis direction and a non-null on-axis "
        "reference; the legacy raw-level step is reported in the JSON as superseded",
        "- a null-detector PASS needs enough stored samples in the window; a sparse window proves "
        "neither a null nor its absence",
        "- no sound power, DI, CTA-2034 or Spinorama claim from probes or sparse cuts",
        "- no excursion, thermal or headroom claim (inputs absent)",
        "- no sensitivity, dB/W or measured-performance claim for the combined result",
        "- no ranking of the loudspeaker; only crossover alignments on one stored response",
        "",
    ])
    return "\n".join(lines)


def _fmt(value: Any) -> str:
    if value is None:
        return "-"
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return str(value)


def _slope_cell(entry: Any) -> str:
    """One slope cell: the number with its window, or UNAVAILABLE with the refusal token."""
    if not isinstance(entry, Mapping):
        return "-"
    window = entry.get("window_hz")
    window_text = "-" if not window else f"{window[0]:g}–{window[1]:g} Hz"
    if entry.get("status") != "MEASURED":
        reason = entry.get("reason") or "UNAVAILABLE"
        return f"UNAVAILABLE: {reason} [{window_text}, n={entry.get('n_samples')}]"
    return f"{_fmt(entry.get('slope_db_oct'))} [{window_text}, n={entry.get('n_samples')}]"


# --------------------------------------------------------------------------- real-case study

_FIDELITY_BY_SOLVE_KIND = {
    "coupled_bem_fem": "COUPLED_VENTED_FEM_BEM_LEM",
    "exterior_bem": "INSTALLED_EXTERIOR_BEM",
}

#: Probe domains used for the installed case's declared angular window (on-axis plus +-30 deg).
CASE_PROBES: tuple[tuple[str, str], ...] = (
    ("on_axis", "observation:probe:on_axis_2m"),
    ("v+30", "observation:probe:up30_2m"),
    ("v-30", "observation:probe:down30_2m"),
    ("h+30", "observation:probe:horz_right_2m"),
    ("h-30", "observation:probe:horz_left_2m"),
)


def plan_from_case(case_dir: str | Path, *, fallback_candidate_id: str | None = None) -> dict:
    """Echo one solved case's recorded identity into the plan shape this lane reads.

    Nothing is invented: the candidate id comes from the case's own seed/adapter record, the
    mesh/design hashes and the case path come from its manifest. ``plan_id`` is a **derived echo**
    (domain-separated) so it is attributable and stable; pass Lane B's real ``StagePlanV1`` JSON
    to :func:`run_case_study` when it exists and this echo is not used.
    """
    case = Path(case_dir)
    payload: dict[str, Any] = {}
    manifest = case / "manifest.json"
    if manifest.is_file():
        raw = json.loads(manifest.read_text(encoding="utf-8")).get("payload") or {}
        for key, value in raw.items():
            if isinstance(value, str) and value[:1] in "{[":
                try:
                    payload[key] = json.loads(value)
                    continue
                except ValueError:
                    pass
            payload[key] = value
    seed: dict[str, Any] = {}
    adapter = case / "adapter_spec.json"
    if adapter.is_file():
        raw = json.loads(adapter.read_text(encoding="utf-8"))
        if isinstance(raw.get("seed"), dict):
            seed = raw["seed"]

    result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    horn = result.get("horn") if isinstance(result.get("horn"), dict) else {}
    spec = payload.get("spec") if isinstance(payload.get("spec"), dict) else {}
    pose = spec.get("pose") if isinstance(spec.get("pose"), dict) else {}
    mesh_sha = horn.get("mesh_sha256")
    design_hash = pose.get("horn_design_hash")
    seeded = seed.get("candidate_id")
    candidate_id = str(seeded or (payload.get("candidate_id") or "")
                       or (fallback_candidate_id or ""))
    body = {
        "candidate_id": candidate_id or None,
        "candidate_id_source": ("adapter_spec.seed" if seeded
                                else ("manifest" if payload.get("candidate_id")
                                      else ("caller_supplied_case_label"
                                            if fallback_candidate_id else "MISSING"))),
        "asset_id": seed.get("asset_id") or pose.get("horn_design_hash"),
        "spec_id": payload.get("case_name"),
        "case_dir": str(case),
        "horn_physical_solve_id": None,
        "horn_mesh_sha256": mesh_sha,
        "horn_design_hash": design_hash,
        "pose_geometry_id": pose.get("geometry_id"),
        "full_domain_mesh_path": None,
        "source_group": spec.get("horn", {}).get("source_group")
        if isinstance(spec.get("horn"), dict) else None,
        "plan_id_source": "derived_echo_of_recorded_case_identity",
        "seed_source_path": seed.get("source_path"),
        "seed_source_sha256": seed.get("source_sha256"),
    }
    body["plan_id"] = C.domain_sha16("system.crossover_case_plan_echo_v1", body)
    return body


def _transfer_is_frequency_flat(record: Any) -> bool:
    """True when every channel's |T| is constant across its grid (a rescale, not a calibration)."""
    channels = dict(getattr(record, "channels", {}) or {})
    if not channels:
        return True
    for channel in channels.values():
        re = np.asarray(channel.get("transfer_re", []), dtype=np.float64)
        im = np.asarray(channel.get("transfer_im", []), dtype=np.float64)
        magnitude = np.hypot(re, im)
        if magnitude.size < 2:
            continue
        scale = max(1.0, float(np.max(magnitude)))
        if float(np.ptp(magnitude)) > CONSTANT_TRANSFER_TOL * scale:
            return False
    return True


def run_case_study(case_dir: str | Path,
                   calibration: Any,
                   *,
                   plan: Any | None = None,
                   crossovers_hz: Sequence[float] = ALLOWED_CROSSOVERS_HZ,
                   levels: Sequence[float] | None = None,
                   delays_ms: Sequence[float] | None = None,
                   polarities: Sequence[float] = (1.0,),
                   top_k: int = 5,
                   ranges: C.DspRanges | None = None,
                   ranges_source: Mapping[str, Any] | None = None,
                   max_points: int = MAX_GRID_POINTS,
                   probes: Sequence[tuple[str, str]] = CASE_PROBES,
                   sphere: Any = None,
                   comparison_point: Mapping[str, Any] | None = None,
                   run_policy: str | None = None,
                   allow_constant_transfer: bool = False,
                   ) -> CrossoverStudyV1:
    """Run the study on a **real** solved case through Lane A's calibration adapter.

    ``calibration`` is either one record (applied to the on-axis probe only, so the study has no
    vertical window and says so) or a mapping ``probe label -> record``. Lane A binds a record to
    the observation domain it was validated on (``identities["domain_id"]``), so a multi-probe
    study needs one record per probe; a probe without a record is skipped and the skip reason is
    recorded, never silently calibrated with someone else's record.

    All records must share one band and one grid (a study has one frequency axis). The stored
    response is sliced to that band with :func:`band_slice`, which drops samples and never
    interpolates. This function never derives a transfer: Lane A builds the records.
    """
    from hornlab_search.system import calibration as CAL
    from hornlab_search.system.boundarylab import bl_results as R

    case = Path(case_dir)
    if not (case / "run").is_dir():
        raise C.DataQualityError(f"CROSSOVER_CASE_MISSING: {case} has no solved run directory")

    def _as_record(value: Any):
        if isinstance(value, CAL.CalibrationRecord):
            return value
        if isinstance(value, Mapping) and "channels" in value:
            return CAL.CalibrationRecord.from_dict(dict(value))
        raise C.DataQualityError(
            "CROSSOVER_CALIBRATION_INVALID: pass a CalibrationRecord (or its to_dict payload) "
            f"or a mapping probe label -> record, got {type(value).__name__}")

    if isinstance(calibration, Mapping) and "channels" not in calibration:
        records = {str(label): _as_record(value)
                   for label, value in calibration.items()}
    else:
        records = {"on_axis": _as_record(calibration)}
    if "on_axis" not in records:
        raise C.DataQualityError(
            "CROSSOVER_ON_AXIS_MISSING: the calibration mapping declares no 'on_axis' record")
    for label, record in records.items():
        quality = str(record.quality)
        if quality not in _ACCEPTED_QUALITY:
            raise C.DataQualityError(
                f"{TOKEN_CALIBRATION_REQUIRED}: case {case.name} has no calibration at "
                f"APPROXIMATION or better (record {label!r} quality {quality!r}); refused by "
                "name — there is no nominal-sum fallback")
        if _transfer_is_frequency_flat(record) and not allow_constant_transfer:
            raise C.DataQualityError(
                f"{CONSTANT_TRANSFER_TOKEN}: record {label!r} has a frequency-flat |T| on every "
                "channel, i.e. an arbitrary relative horn/woofer level. Such a record cannot "
                "support a crossover alignment or a best point; pass "
                "allow_constant_transfer=True only for a deliberate sensitivity study, and never "
                "quote its optimum as a result")

    bands = {tuple(float(v) for v in record.validity_band_hz)
             for record in records.values()}
    if len(bands) != 1:
        raise C.DataQualityError(
            f"CROSSOVER_CALIBRATION_BAND_MISMATCH: records declare different validity bands "
            f"{sorted(bands)}; one study has one frequency axis")
    band = bands.pop()
    plan_payload = dict(plan) if isinstance(plan, Mapping) else plan_from_case(case)
    if not plan_payload.get("candidate_id"):
        raise C.DataQualityError(
            "CROSSOVER_CANDIDATE_ID_MISSING: the case record declares no candidate_id and none "
            "was supplied (pass a plan with the candidate label you want attributed)")

    result = R.read_bl_headless_result(case / "run")
    fidelity = _FIDELITY_BY_SOLVE_KIND.get(str(result.provenance.solve_kind),
                                           "SCREEN_COMPLEX_APPROX")
    calibrated: dict[str, C.SystemResponse] = {}
    dropped: dict[str, list[float]] = {}
    skipped: dict[str, str] = {}
    for label, domain in probes:
        if domain not in result.observation_sets:
            skipped[label] = f"domain {domain!r} is not in the result"
            continue
        record = records.get(label)
        if record is None:
            skipped[label] = "no calibration record for this probe domain"
            continue
        response = R.to_system_response(result, domain, fidelity=fidelity)
        sliced, dropped[label] = band_slice(response, band)
        if (dropped[label] and str(record.interpolation) == "exact"
                and tuple(sliced.frequencies_hz) != tuple(record.frequencies_hz)):
            raise C.DataQualityError(
                "CROSSOVER_RECORD_GRID_EXACT: the case stores samples outside the record's "
                f"validity band {band} (dropped {dropped[label]} Hz), so the sliced response no "
                "longer equals the record grid. Declare interpolation='bounded_linear_complex' "
                "on the record (Lane A's documented bounded mode) or build the record on the "
                "already-sliced grid; this study never resamples a solve itself.")
        # Lane A owns validation; apply_calibration re-validates internally.
        calibrated[label] = CAL.apply_calibration(sliced, record)
    if "on_axis" not in calibrated:
        raise C.DataQualityError(
            f"CROSSOVER_ON_AXIS_MISSING: the on-axis probe was not calibrated "
            f"({skipped.get('on_axis')}); a crossover study needs a declared on-axis reference")
    on_axis = calibrated["on_axis"]
    observations = {label: value for label, value in calibrated.items() if label != "on_axis"}
    study = run_crossover_study(
        on_axis, plan_payload, crossovers_hz=crossovers_hz, levels=levels, delays_ms=delays_ms,
        polarities=polarities, top_k=top_k, ranges=ranges, ranges_source=ranges_source,
        observations=observations, sphere=sphere, max_points=max_points)
    identifiers = {label: CAL.calibration_id(record) for label, record in records.items()}
    study_id = (next(iter(identifiers.values())) if len(identifiers) == 1 else
                C.domain_sha16("system.crossover_calibration_set_v1", identifiers))
    validity = dict(study.validity)
    validity["band_restriction"] = {
        "band_hz": [band[0], band[1]],
        "interpolated": False,
        "applied_by": "calibration.validate_calibration refuses out-of-band stored samples",
        "dropped_frequencies_hz": {label: values for label, values in sorted(dropped.items())},
        "note": "stored samples outside the record's band are dropped and listed, never "
                "extrapolated and never re-sampled",
    }
    validity["calibration_ids"] = identifiers
    validity["calibration_id_set"] = len(identifiers) > 1
    validity["calibration_domains"] = {
        label: domain for label, domain in probes if label in calibrated}
    validity["calibration_transfer"] = {
        "interpolation": sorted({str(records[label].interpolation) for label in calibrated}),
        "axis": "log10_hz" if any(str(records[label].interpolation) == "bounded_linear_complex"
                                  for label in calibrated) else "exact grid",
        "record_samples": {label: len(records[label].frequencies_hz) for label in calibrated},
        "response_samples": {label: len(dropped[label]) + len(calibrated[label].frequencies_hz)
                             for label in calibrated},
        "band_hz": [float(band[0]), float(band[1])],
        "note": "Lane A's transfer interpolation happens once inside apply_calibration; the "
                "recombination never interpolates",
    }
    if len({str(records[label].interpolation) for label in calibrated}) == 1:
        validity["calibration_transfer"]["interpolation"] = \
            str(records[next(iter(calibrated))].interpolation)
    # Enrich the offset comparability block with each record's own declared reference, so a
    # reader can check that the cross-case comparison is against the same physical reference.
    ranking = dict(study.ranking)
    offsets = dict(ranking.get("required_level_offsets") or {})
    if offsets.get("status") == "MEASURED":
        comparability = dict(offsets.get("comparability") or {})
        reference = dict(comparability.get("reference") or {})
        reference.update({
            "record_reference_v_rms": sorted({float(records[label].reference_v_rms)
                                              for label in calibrated}),
            "record_display_reference_v": sorted({
                str((records[label].assumptions or {}).get("display_reference_v"))
                for label in calibrated}),
            "record_quality": sorted({str(records[label].quality) for label in calibrated}),
            "record_calibration_ids": dict(identifiers),
        })
        comparability["reference"] = reference
        offsets["comparability"] = comparability
        ranking["required_level_offsets"] = offsets
    study = dataclasses.replace(study, ranking=ranking)
    validity["driver_model_note"] = DRIVER_MODEL_NOTE
    validity["quality_tokens"] = sorted({str(records[label].quality) for label in calibrated})
    validity["probes_used"] = sorted(calibrated)
    validity["probes_skipped"] = dict(sorted(skipped.items()))
    validity["plan_id_source"] = plan_payload.get("plan_id_source", "supplied")
    validity["candidate_id_source"] = plan_payload.get("candidate_id_source", "supplied")
    validity["case_key"] = f"{case.parent.name}/{case.name}"
    if run_policy:
        validity["run_policy"] = str(run_policy)
    if comparison_point is not None:
        wanted = {
            "fc_hz": float(comparison_point["fc_hz"]),
            "gain_db_horn": float(comparison_point["gain_db_horn"]),
            "relative_delay_ms": float(comparison_point.get("relative_delay_ms", 0.0)),
            "polarity_woofer": float(comparison_point.get("polarity_woofer", 1.0)),
        }
        match = next((point for point in study.points
                      if math.isclose(point.fc_hz, wanted["fc_hz"], rel_tol=1e-9)
                      and math.isclose(point.gain_db_horn, wanted["gain_db_horn"], abs_tol=1e-9)
                      and math.isclose(point.relative_delay_ms, wanted["relative_delay_ms"],
                                       abs_tol=1e-9)
                      and math.isclose(point.polarity_woofer,
                                       wanted["polarity_woofer"], abs_tol=1e-9)), None)
        validity["comparison_point"] = {
            **{key: value for key, value in comparison_point.items()
               if key not in ("fc_hz", "gain_db_horn", "relative_delay_ms",
                              "polarity_woofer", "why")},
            **wanted,
            "point_id": None if match is None else match.point_id,
            "present_on_grid": match is not None,
            "why": comparison_point.get("why"),
            "measured": (None if match is None else {
                "xo_ripple_db": match.metrics.get("xo_ripple_db"),
                "xo_ripple_raw_db": match.metrics.get("xo_ripple_raw_db"),
                "vertical_cancel_worst_db": match.metrics.get("vertical_cancel_worst_db"),
                "vertical_cancel_p90_db": match.metrics.get("vertical_cancel_p90_db"),
                "seat_variation_db": match.metrics.get("seat_variation_db"),
                "eq_max_boost_db": match.metrics.get("eq_max_boost_db"),
                "directivity_step_abs_db": match.metrics.get("directivity_step_abs_db"),
                "acoustic_slopes": match.metrics.get("acoustic_slopes"),
                "null_flag": match.axis_status.get("crossover_physics"),
            }),
        }
    return dataclasses.replace(study, validity=validity, calibration_id=study_id)


# --------------------------------------------------------------------------- real-case audit

def audit_uncalibrated_case(case_dir: str | Path, *,
                            xo_hz: float = 1000.0) -> dict[str, Any]:
    """Read-only audit of one solved case that has **no** calibration record.

    It answers the question the freeze asks of this lane: exactly what can and cannot be said
    about such a case before Lane A's adapter lands. Per-excitation curves, their relative
    phase, the out-of-band samples and the refusal of a nominal sum are recorded; no coherent
    total is produced.
    """
    from hornlab_search.system.boundarylab import bl_results as R

    case = Path(case_dir)
    result = R.read_bl_headless_result(case / "run")
    freqs = np.asarray(result.frequencies_hz, dtype=np.float64)
    external_band = (float(EXTERNAL_CALIBRATION_BAND["band_hz"][0]),
                     float(EXTERNAL_CALIBRATION_BAND["band_hz"][1]))

    per_probe: dict[str, Any] = {}
    for probe in _AUDIT_PROBES:
        if probe not in result.observation_sets:
            per_probe[probe] = {"status": "MISSING"}
            continue
        response = R.to_system_response(result, probe, fidelity="COUPLED_VENTED_FEM_BEM_LEM")
        fields = {name: np.asarray(values[:, 0], dtype=np.complex128)
                  for name, values in (response.p_by_excitation or {}).items()}
        names = sorted(fields)
        levels = {name: [float(v) for v in _db(fields[name])] for name in names}
        phase = None
        if len(names) == 2:
            delta = np.angle(fields[names[0]]) - np.angle(fields[names[1]])
            phase = [float(v) for v in np.degrees(np.angle(np.exp(1j * delta)))]
        per_probe[probe] = {
            "status": "READ",
            "per_input": {name: response.excitation_bases[name].per_input for name in names},
            "distance_m": {name: response.excitation_bases[name].distance_m for name in names},
            "source_geometry_hash": {name: response.excitation_bases[name].source_geometry_hash
                                     for name in names},
            "level_db_per_input": levels,
            "phase_delta_deg": phase,
            "phase_delta_convention": (
                f"{names[0]} minus {names[1]}, wrapped to (-180, 180]; a relative channel phase, "
                "not an SPL or sensitivity claim" if len(names) == 2 else None),
        }

    # A coherent recombination must refuse: two different per-input references, no record.
    on_axis = R.to_system_response(result, _AUDIT_PROBES[0],
                                   fidelity="COUPLED_VENTED_FEM_BEM_LEM")
    point = C.DspPoint(crossover_type="LR4", xo_hz=float(xo_hz), gain_db_woofer=0.0,
                       gain_db_horn=0.0, relative_delay_ms=0.0, polarity_woofer=1.0,
                       peq_bands_woofer=())
    try:
        combine.recombine_with_dsp(on_axis, point,
                                   {name: 1.0 for name in on_axis.excitation_names})
        refusal: dict[str, Any] = {"combined": True}
    except (C.IncompatibleBasis, C.DataQualityError, C.PhaseUnavailable) as exc:
        refusal = {"combined": False, "type": type(exc).__name__, "detail": str(exc)}

    from hornlab_search.system import reference

    preset: dict[str, Any]
    try:
        column = reference.dsp_preset_columns((float(xo_hz),))[0]
        total = reference.recompose_preset(result, _AUDIT_PROBES[0], column)
        preset = {"preset": total.preset, "basis_label": total.basis_label,
                  "usable_as_physical": total.usable_as_physical,
                  "shared_sensitivity_reference": total.shared_sensitivity_reference,
                  "refusal_reason": total.refusal_reason}
        try:
            admit_reference_sum(total)
            preset["admitted"] = True
        except BaseException as exc:  # reference.ReferenceError
            preset["admitted"] = False
            preset["admission_token"] = getattr(exc, "token", "REFERENCE_SUM_NOT_PHYSICAL")
            preset["admission_detail"] = str(exc)
    except BaseException as exc:  # noqa: BLE001 - the audit records, never crashes
        preset = {"status": "UNAVAILABLE", "detail": f"{type(exc).__name__}: {exc}"}

    payload: dict[str, Any] = {}
    manifest_path = case / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            raw = manifest.get("payload") or {}
            for key, value in raw.items():
                if isinstance(value, str) and value[:1] in "{[":
                    try:
                        payload[key] = json.loads(value)
                        continue
                    except ValueError:
                        pass
                payload[key] = value
        except (OSError, ValueError):
            payload = {}

    horn_mesh_sha = None
    if isinstance(payload.get("result"), dict):
        horn = payload["result"].get("horn")
        if isinstance(horn, dict):
            horn_mesh_sha = horn.get("mesh_sha256")

    return {
        "schema": "hornlab.system.crossover_audit.v1",
        "case_key": f"{case.parent.name}/{case.name}",
        "case_dir": str(case),
        "read_only": True,
        "frequencies_hz": [float(f) for f in freqs],
        "samples_in_external_band": [
            {"freq_hz": float(f),
             "in_band": bool(external_band[0] <= float(f) <= external_band[1])}
            for f in freqs],
        "external_calibration_band": dict(EXTERNAL_CALIBRATION_BAND),
        "external_null_findings": [dict(EXTERNAL_NULL_FINDING)],
        "excitations": list(result.excitation_ids),
        "solve_kind": result.provenance.solve_kind,
        "horn_mesh_sha256": horn_mesh_sha,
        "status": "REFUSED_NO_CALIBRATION",
        "token": TOKEN_CALIBRATION_REQUIRED,
        "coherent_sum": refusal,
        "reference_preset": preset,
        "probes": per_probe,
        "requirements_for_a_crossover_study": [
            "a validated CalibrationRecord (Lane A) making both channels Pa/V_rms on one grid",
            "a validated StagePlanV1 (Lane B) carrying candidate_id/plan_id",
            "a declared angular window (on-axis plus at least one vertical direction)",
            "a stored frequency grid containing the requested crossover centre(s)",
        ],
        "note": ("No coherent total, no sound power and no ranking is produced for this case. "
                 "The curves are per-excitation and keep their own declared per-input basis; "
                 "the combined result would still not be a sensitivity, dB/W or measurement."),
    }


def audit_to_markdown(audit: Mapping[str, Any]) -> str:
    excitations = list(audit["excitations"])
    band = audit["external_calibration_band"]
    out = [
        "# Crossover evidence audit (no calibration record)", "",
        f"case: `{audit['case_key']}`  ",
        f"status: `{audit['status']}` / `{audit['token']}`  ",
        f"solve_kind: {audit['solve_kind']}  ",
        f"horn_mesh_sha256: `{audit.get('horn_mesh_sha256')}`  ",
        f"frequencies: {len(audit['frequencies_hz'])} stored samples "
        f"({audit['frequencies_hz'][0]:g} .. {audit['frequencies_hz'][-1]:g} Hz)  ",
        f"excitations: {', '.join(excitations)}", "",
        "## Declared band (external finding, not a CalibrationRecord field)", "",
        f"- band_hz: {band['band_hz'][0]:g} .. {band['band_hz'][1]:g}",
        f"- source: {band['source']}",
        "- samples outside that band are marked below and must not be presented as valid "
        "system response", "",
        "| f Hz | in declared band |",
        "|---:|---|",
    ]
    for sample in audit["samples_in_external_band"]:
        out.append(f"| {sample['freq_hz']:g} | {'yes' if sample['in_band'] else '**NO**'} |")
    out.extend(["", "## Coherent sum refusal", "",
                f"- type: `{audit['coherent_sum'].get('type')}`",
                f"- detail: {audit['coherent_sum'].get('detail')}", "",
                "## Reference preset admission", "",
                f"- basis_label: `{audit['reference_preset'].get('basis_label')}`",
                f"- usable_as_physical: {audit['reference_preset'].get('usable_as_physical')}",
                f"- admitted: {audit['reference_preset'].get('admitted')}"
                + (f" (`{audit['reference_preset'].get('admission_token')}`)"
                   if audit['reference_preset'].get('admission_token') else ""), "",
                "## Unresolved null (external finding)", ""])
    for finding in audit["external_null_findings"]:
        out.append(f"- near {finding['freq_near_hz']:g} Hz, bracket "
                   f"{finding['bracket_hz'][0]:g}-{finding['bracket_hz'][1]:g} Hz: "
                   f"{finding['action']} ({finding['source']})")
    out.extend(["", "## Per-excitation evidence (per declared input, not summed)", "",
                "| probe | " + " | ".join(excitations) + " | phase delta deg |",
                "|---|" + "---|" * len(excitations) + "---|"])
    for probe in _AUDIT_PROBES:
        row = audit["probes"].get(probe) or {}
        if row.get("status") != "READ":
            out.append(f"| {probe} | " + " | ".join("-" for _ in excitations) + " | - |")
            continue
        cells = []
        for name in excitations:
            values = row["level_db_per_input"].get(name) or []
            cells.append(f"{min(values):.2f}..{max(values):.2f}" if values else "-")
        phase = row.get("phase_delta_deg")
        phase_text = "-" if not phase else f"{min(phase):.0f}..{max(phase):.0f}"
        out.append(f"| {probe} | " + " | ".join(cells) + f" | {phase_text} |")
    out.extend(["", "## Requirements before a crossover study", ""])
    out.extend(f"- {item}" for item in audit["requirements_for_a_crossover_study"])
    out.extend(["", audit["note"], ""])
    return "\n".join(out)


# --------------------------------------------------------------------------- CLI

DEFAULT_SPEC_REL = "examples/systems/two_way_80x50_700_research.yaml"
CASE_REFUSALS_JSON = "case_refusals.json"

#: Printed in the CLI summary and in every CLI study report header.
EXIT_RULE_NOTE = (
    "a refused case is listed (case_refusals.json / pairing_funnel.json) and never aborts the "
    "run; the CLI exits 0 while at least one case produced a report and 1 only if every case "
    "was refused")

#: The typed refusals a *single case* may raise without taking the run down. A bare Exception is
#: deliberately not caught: a genuine bug must still surface.
_CASE_REFUSALS = (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable,
                  C.SchemaError)


def _case_refusal_types() -> tuple[type[BaseException], ...]:
    """``_CASE_REFUSALS`` plus the parent-owned ``ReferenceError`` (imported lazily)."""
    from hornlab_search.system import reference

    return _CASE_REFUSALS + (reference.ReferenceError,)


def _case_token(exc: BaseException) -> str:
    """The exact refusal token: ``ReferenceError.token`` or the message's leading token."""
    token = getattr(exc, "token", None)
    if token:
        return str(token)
    text = str(exc)
    head = text.split(":", 1)[0].strip()
    return head if head.isupper() or "_" in head else type(exc).__name__


def _run_frequencies(case_dir: Path) -> list[float]:
    """Stored frequency list from the run manifest (no BL import, no solve)."""
    path = case_dir / "run" / "manifest.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    freqs = data.get("frequencies_hz") or []
    out: list[float] = []
    for value in freqs if isinstance(freqs, list) else []:
        try:
            out.append(float(value))
        except (TypeError, ValueError):
            continue
    return out


def _refusal_record(item: Mapping[str, Any], exc: BaseException,
                    out_dir: Path | None = None) -> dict[str, Any]:
    """``{case, refused, token, samples_in_band, reason}`` for one isolated case refusal."""
    case_dir = Path(item["case_dir"])
    band = None
    first = next(iter((item.get("records") or {}).values()), None)
    raw_band = None
    if isinstance(first, Mapping):
        raw_band = first.get("validity_band_hz")
    elif first is not None:
        raw_band = getattr(first, "validity_band_hz", None)
    band = None
    if raw_band is not None:
        try:
            band = tuple(float(v) for v in raw_band)
        except (TypeError, ValueError):
            band = None
    freqs = _run_frequencies(case_dir)
    samples = (None if band is None else
               sum(1 for f in freqs if band[0] <= f <= band[1]))
    stale: list[str] = []
    if out_dir is not None and out_dir.is_dir():
        suffix = item["name"].split("-")[-1]
        stale = sorted(p.name for p in out_dir.glob(f"crossover_study_*{suffix}*.md"))
    return {
        "case": f"{item['experiment']}/{item['name']}",
        "case_dir": str(case_dir),
        "refused": True,
        "token": _case_token(exc),
        "error_type": type(exc).__name__,
        "samples_in_band": samples,
        "stored_frequencies": len(freqs) or None,
        "band_hz": None if band is None else [band[0], band[1]],
        "records_source": item.get("source"),
        "stale_report_present": stale,
        "stale_report_note": ("an older report for this case is still on disk and is NOT "
                              "refreshed; read case_refusals.json before trusting it")
        if stale else None,
        "reason": str(exc),
    }


def _cli_ranges(root: Path, spec_path: str | None) -> tuple[C.DspRanges, dict[str, Any]]:
    """The studied ``DspRanges`` for the CLI: the spec's dsp block, else the contract defaults.

    The spec is parsed by the existing :func:`contracts.parse_system_spec_dict` (no second
    parser). A missing or invalid spec is a typed refusal, never a silent fallback to the code
    defaults — a wider research range must come from the spec the owner widened.
    """
    import yaml

    if spec_path is None:
        return C.DspRanges(), {"spec": None, "spec_id": None,
                               "note": "no --spec given; contracts.DspRanges defaults"}
    path = Path(spec_path)
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        raise C.SchemaError(
            f"CROSSOVER_SPEC_MISSING: spec {path} does not exist; pass --spec with an existing "
            "system spec (no silent fallback to the contract defaults)")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError) as exc:
        raise C.SchemaError(f"CROSSOVER_SPEC_INVALID: cannot read spec {path}: {exc}") from None
    try:
        spec = C.parse_system_spec_dict(data)
    except (C.SchemaError, ValueError) as exc:
        raise C.SchemaError(f"CROSSOVER_SPEC_INVALID: spec {path} does not parse: {exc}") from None
    ranges = spec.dsp
    ranges.validate()
    return ranges, {
        "spec": str(path),
        "spec_id": spec.experiment_id,
        "gain_db_range": [float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1])],
        "xo_hz_range": [float(v) for v in ranges.xo_hz_range],
        "note": "gain range read from the spec's dsp block",
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m hornlab_search.system.crossover_study",
        description="Write real-case crossover evidence audits and/or a synthetic replay.")
    parser.add_argument("--root", default=".", help="repository root (default: cwd)")
    parser.add_argument("--store", default="system_runs",
                        help="system store (default: system_runs)")
    parser.add_argument("--out", default=None,
                        help="output directory "
                             "(default: <store>/system/crossover_study_2026-11-30)")
    parser.add_argument("--case", action="append", default=None,
                        help="experiment/case under <store>/system; repeatable")
    parser.add_argument("--no-audit", action="store_true", help="skip the real-case audits")
    parser.add_argument("--no-synthetic", action="store_true", help="skip the synthetic replay")
    parser.add_argument("--no-pairing", action="store_true",
                        help="skip the read-only pairing-funnel ledger")
    parser.add_argument("--calibration-dir", default=None,
                        help="directory (or parent of <case_name>/ directories) holding Lane A "
                             "CalibrationRecord JSONs, with or without index.json; a case with "
                             "records is studied (otherwise it gets the read-only evidence audit)")
    parser.add_argument("--record-builder", default=None,
                        help="Lane A builder script exposing build_record(case_dir, domain_id); "
                             "used only for a case that has no stored records. Default: "
                             "docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py")
    parser.add_argument("--allow-constant-transfer", action="store_true",
                        help="permit a frequency-flat (unit-scalar) record on purpose; its "
                             "optimum must never be quoted as a result")
    parser.add_argument("--spec", default=DEFAULT_SPEC_REL,
                        help="system spec whose dsp block supplies the studied ranges "
                             f"(default: {DEFAULT_SPEC_REL})")
    parser.add_argument("--max-points", type=int, default=None,
                        help="hard ceiling on evaluated points (default: the full declared "
                             "grid size for the spec's ranges, so nothing is truncated); a "
                             "smaller value refuses rather than dropping points")
    parser.add_argument("--no-fail-fast", action="store_true",
                        help="accepted for clarity (this is already the default): one refused "
                             "case is listed, never fatal")
    args = parser.parse_args(list(argv) if argv is not None else None)

    root = Path(args.root)
    store = Path(args.store)
    try:
        ranges, ranges_source = _cli_ranges(root, args.spec)
    except C.SchemaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out_dir = Path(args.out) if args.out else store / "system" / "crossover_study_2026-11-30"
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    grid_size = (len(ALLOWED_CROSSOVERS_HZ) * max(1, len(ranges.crossover_types))
                 * len(DEFAULT_POLARITIES)
                 * len(_default_levels(ranges)) * len(_default_delays(ranges)))
    max_points = int(args.max_points) if args.max_points is not None else grid_size
    print(f"gain range {list(ranges.gain_db_range)} dB from {ranges_source.get('spec') or 'defaults'}"
          f" ({grid_size} grid points, max_points={max_points})")
    print(f"exit rule: 0 while at least one case produces a report (refusals are listed), "
          f"1 only if every case was refused — {EXIT_RULE_NOTE}")
    refusals: list[dict[str, Any]] = []
    reported: list[str] = []

    pairing: dict[str, Any] | None = None
    if not args.no_pairing:
        from hornlab_search.system import funnel

        ledger = funnel.build_ledger(store.parent)
        pairing = funnel.pairing_funnel(ledger, root=store.parent)

    if not args.no_audit:
        if args.case:
            keys = [tuple(key.split("/", 1)) for key in args.case]
        else:
            keys = [k for k in REAL_CASES
                    if (store / "system" / k[0] / k[1] / "run").is_dir()]
        builder = (Path(args.record_builder) if args.record_builder else
                   root / "docs/evidence/horn_woofer_system_2026-11-30/replay_calibration.py")

        # Pass 1: which cases have records, and what level offset does 1000 Hz need in each?
        prepared: list[dict[str, Any]] = []
        for experiment, name in keys:
            case_dir = store / "system" / experiment / name
            if not (case_dir / "run").is_dir():
                print(f"skip {experiment}/{name}: no solved run")
                continue
            pool: dict[str, dict] = {}
            if args.calibration_dir:
                base = Path(args.calibration_dir)
                pool = _load_records(base / name)
                if not pool:
                    pool = _load_records(base)
                if pool and (base / "index.json").is_file():
                    index = json.loads((base / "index.json").read_text(encoding="utf-8"))
                    if index.get("case_dir") and Path(index["case_dir"]).name != name:
                        pool = {}          # a record set belongs to the case it declares
            records = records_for_probes(pool, CASE_PROBES)
            source = "stored_records" if records else "none"
            if not records and builder.is_file():
                try:
                    records = _records_from_lane_a_builder(case_dir, CASE_PROBES, builder)
                    source = f"lane_a_builder:{builder.name}"
                except Exception as exc:  # noqa: BLE001 - fall back to the audit, named
                    print(f"record builder skipped for {name}: {type(exc).__name__}: {exc}")
                    records = {}
            prepared.append({"experiment": experiment, "name": name, "case_dir": case_dir,
                             "records": records, "source": source})

        common_point: dict[str, Any] | None = None
        required: dict[str, Any] = {}
        for item in prepared:
            if not item["records"]:
                continue
            try:
                probe = run_case_study(
                    item["case_dir"], item["records"], crossovers_hz=(1000.0,), levels=(0.0,),
                    delays_ms=DEFAULT_DELAYS_MS, top_k=1, polarities=DEFAULT_POLARITIES,
                    plan=plan_from_case(
                        item["case_dir"],
                        fallback_candidate_id=f"case-{item['name'].split('-')[-1]}"),
                    ranges=ranges, ranges_source=ranges_source,
                    allow_constant_transfer=args.allow_constant_transfer)
            except _case_refusal_types() as exc:
                # One inadmissible case must not abort the run, but it must be recorded.
                refusal = _refusal_record(item, exc, out_dir)
                refusals.append(refusal)
                print(f"refused {item['name']}: {refusal['token']} — {refusal['reason']}")
                item["refused"] = refusal
                continue
            by_fc = probe.ranking["required_level_offsets"]["by_fc"]["1000"]
            required[item["name"]] = by_fc
        offsets = [by_fc.get("channel_level_offset_db") for by_fc in required.values()
                   if by_fc.get("channel_level_offset_db") is not None]
        if len(required) >= 2 and offsets:
            lo, hi = (float(ranges.gain_db_range[0]), float(ranges.gain_db_range[1]))
            # The common gain is the horn attenuation that matches the mean measured level
            # offset (a comparable quantity), clamped into the declared range.
            mean_offset = float(sum(offsets) / len(offsets))
            target = -mean_offset
            common_point = {
                "fc_hz": 1000.0,
                "gain_db_horn": float(min(max(round(target), float(lo)), float(hi))),
                "relative_delay_ms": 0.0,
                "polarity_woofer": 1.0,
                "why": ("one declared level/delay for both installs: minus the mean measured "
                        "1000 Hz channel level offset (the comparable quantity), rounded to 1 dB "
                        "and clamped into DspRanges.gain_db_range, with 0 ms delay and normal "
                        "polarity. It is not optimal for either install, so the install-to-install "
                        "difference is the placement, not an optimum contest."),
                "per_case_channel_level_offset_db": {
                    name: by_fc.get("channel_level_offset_db")
                    for name, by_fc in sorted(required.items())},
                "per_case_ripple_optimal_gain_db": {
                    name: by_fc.get("ripple_optimal_gain_db_horn")
                    for name, by_fc in sorted(required.items())},
                "mean_level_offset_db": mean_offset,
                "gain_range_db": [float(lo), float(hi)],
            }
            print(f"common comparison point: gain {common_point['gain_db_horn']:+.1f} dB, "
                  f"delay 0.0 ms, fc 1000 Hz (mean level offset {mean_offset:+.2f} dB)")

        # Pass 2: the authoritative study per case.
        for item in prepared:
            case_dir = item["case_dir"]
            name = item["name"]
            if item.get("refused"):
                continue
            try:
                if item["records"]:
                    plan = plan_from_case(case_dir,
                                          fallback_candidate_id=f"case-{name.split('-')[-1]}")
                    study = run_case_study(
                        case_dir, item["records"], plan=plan, comparison_point=common_point,
                        ranges=ranges, ranges_source=ranges_source, max_points=max_points,
                        run_policy=EXIT_RULE_NOTE, polarities=DEFAULT_POLARITIES,
                        allow_constant_transfer=args.allow_constant_transfer)
                    study = _tag_revision(study, out_dir)
                    paths = study.write(out_dir, revision=STUDY_REVISION,
                                        supersedes=study.validity.get("supersedes"))
                    written.extend([Path(paths["json"]).name, Path(paths["markdown"]).name])
                    legacy = _write_legacy_if_absent(study, out_dir)
                    if legacy:
                        written.append(legacy)
                    reported.append(name)
                    summary = study.ranking.get("best_point") or "no admissible best point"
                    print(f"wrote {Path(paths['markdown']).name} "
                          f"({len(study.points)} points, "
                          f"{study.validity['report_status']['report_status']}, "
                          f"records={item['source']}, best={summary}, "
                          f"winner={study.ranking.get('winner') or 'none'}, "
                          f"admissible={len(study.ranking.get('admissible_rows') or [])}, "
                          f"legacy_name={'written' if legacy else 'left untouched'})")
                    print(_key_numbers(study))
                    continue
                audit = audit_uncalibrated_case(case_dir)
            except _case_refusal_types() as exc:
                refusal = _refusal_record(item, exc, out_dir)
                refusals.append(refusal)
                print(f"refused {name}: {refusal['token']} — {refusal['reason']}")
                continue
            stem = f"crossover_audit_{name}"
            (out_dir / f"{stem}.json").write_text(
                json.dumps(_jsonable(audit), indent=2, sort_keys=True) + "\n",
                encoding="utf-8")
            (out_dir / f"{stem}.md").write_text(audit_to_markdown(audit), encoding="utf-8")
            written.extend([f"{stem}.json", f"{stem}.md"])
            reported.append(name)
            print(f"wrote {stem}.md ({audit['status']})")

        if refusals:
            (out_dir / CASE_REFUSALS_JSON).write_text(
                json.dumps({"schema": "hornlab.system.crossover_case_refusals.v1",
                            "exit_rule": EXIT_RULE_NOTE,
                            "refusals": _jsonable(refusals)}, indent=2, sort_keys=True) + "\n",
                encoding="utf-8")

    if pairing is not None:
        from hornlab_search.system import funnel

        if refusals:
            pairing = {**pairing, "case_refusals": _jsonable(refusals),
                       "case_run": {"studied": reported, "refused": [r["case"] for r in refusals],
                                    "exit_rule": EXIT_RULE_NOTE}}
        paths = funnel.write_pairing(pairing, out_dir)
        written.extend([Path(paths["json"]).name, Path(paths["markdown"]).name])
        print(f"wrote {Path(paths['markdown']).name} "
              f"({pairing['counts']['carried']}/{pairing['counts']['shortlist_rows']} carried)")

    if not args.no_synthetic:
        fixture = synthetic_fixture()
        study = run_crossover_study(fixture["response"], fixture["plan"],
                                    observations=fixture["observations"],
                                    ranges=ranges, ranges_source=ranges_source,
                                    max_points=max_points, polarities=DEFAULT_POLARITIES)
        study = _tag_revision(study, out_dir)
        paths = study.write(out_dir, revision=STUDY_REVISION,
                            supersedes=study.validity.get("supersedes"))
        written.extend([Path(paths["json"]).name, Path(paths["markdown"]).name])
        legacy = _write_legacy_if_absent(study, out_dir)
        if legacy:
            written.append(legacy)
        print(f"wrote {Path(paths['markdown']).name} ({len(study.points)} points, "
              f"legacy_name={'written' if legacy else 'left untouched'})")

    print(f"out: {out_dir} ({len(written)} files)")
    if not args.no_audit:
        total = len(prepared) if "prepared" in locals() else 0
        print(f"summary: {len(reported)} studied, {len(refusals)} refused"
              + ("" if not refusals else "; refusals: "
                 + ", ".join(f"{r['case']}={r['token']}" for r in refusals)))
        if total and not reported:
            print("error: every case was refused; nothing was written for the case set",
                  file=sys.stderr)
            return 1
    return 0


SUPERSESSION_REASON = (
    "adversarial scientific correction 2026-12-01 (P0-1..P0-10): raw sampled ripple is primary "
    "and the null-masked value is a diagnostic; acoustic HP/LP are the FILTERED BRANCH slopes and "
    "the summed tilt is separate; directivity uses the normalized angular response "
    "D(theta,f)=20log10(|P(theta,f)|/|P(ref,f)|); seat variation is per-frequency; EQ demand is "
    "uncapped vs feasible; admissibility requires raw sample coverage on a fixed comparison band; "
    "the null-detector sign/worst selection is audited; missing objectives mark a POINT incomplete "
    "instead of dropping the axis; the grid scans both polarities and refines the delay locally. "
    "The v1 numbers are not retracted as arithmetic - they are reinterpreted, so the v1 file is "
    "kept byte-identical and this revision supersedes it.")


def _tag_revision(study: CrossoverStudyV1, out_dir: Path) -> CrossoverStudyV1:
    """Attach the supersession record naming the historic v1 file this revision replaces."""
    stem = f"crossover_study_{study.candidate_id or 'unknown'}"
    validity = dict(study.validity)
    validity["supersedes"] = {
        "superseded_file": f"{stem}.json",
        "superseded_markdown": f"{stem}.md",
        "historic_file_rewritten": False,
        "metrics_schema_from": "crossover_metrics_v1 (implicit in the v1 report)",
        "metrics_schema_to": METRICS_SCHEMA,
        "study_revision": STUDY_REVISION,
        "reason": SUPERSESSION_REASON,
    }
    return dataclasses.replace(study, validity=validity)


def _write_legacy_if_absent(study: CrossoverStudyV1, out_dir: Path) -> str | None:
    """Write the legacy file name ONLY when no historic report occupies it (never overwrite)."""
    stem = f"crossover_study_{study.candidate_id or 'unknown'}"
    if (out_dir / f"{stem}.json").exists() or (out_dir / f"{stem}.md").exists():
        return None
    paths = study.write(out_dir)
    return Path(paths["json"]).name


def _key_numbers(study: CrossoverStudyV1) -> str:
    """One CLI line with the raw/masked regression numbers of the scanned min-ripple point."""
    edge = study.ranking.get("gain_edge") or {}
    point_id = edge.get("min_ripple_point_id")
    point = next((p for p in study.points if p.point_id == point_id), None)
    if point is None:
        return "key numbers: no finite-ripple point"
    metrics = point.metrics
    return (f"key numbers: min-raw point {point_id} raw {metrics.get('xo_ripple_raw_db')} dB / "
            f"masked {metrics.get('xo_ripple_db')} dB; common-band raw "
            f"{metrics.get('common_band_ripple_raw_db')} dB; "
            f"branch HP/LP {metrics.get('branch_slopes', {}).get('horn_highpass_db_oct')} / "
            f"{metrics.get('branch_slopes', {}).get('woofer_lowpass_db_oct')} dB/oct; "
            f"sum tilt {metrics.get('acoustic_slopes', {}).get('highpass_db_oct')} / "
            f"{metrics.get('acoustic_slopes', {}).get('lowpass_db_oct')} dB/oct; "
            f"normalized directivity {metrics.get('directivity_transition_db')} dB; "
            f"seat worst {metrics.get('seat_variation_db')} dB; EQ uncapped/feasible "
            f"{metrics.get('eq_max_boost_uncapped_db')}/"
            f"{metrics.get('eq_max_boost_feasible_db')} dB; "
            f"admissibility {metrics.get('admissibility', {}).get('status')} "
            f"{metrics.get('admissibility', {}).get('tokens')}")


def _load_records(directory: Path | None) -> dict[str, dict]:
    """Load CalibrationRecord payloads from one directory, keyed by domain id or probe stem.

    ``index.json`` (Lane A's writer) maps ``domain_id -> {calibration_id, file}``; without it the
    ``<probe>.json`` stem convention is used. Nothing is derived here.
    """
    if directory is None or not directory.is_dir():
        return {}
    records: dict[str, dict] = {}
    index_path = directory / "index.json"
    if index_path.is_file():
        index = json.loads(index_path.read_text(encoding="utf-8"))
        for domain, entry in (index.get("records") or {}).items():
            path = directory / str(entry.get("file"))
            if path.is_file():
                records[str(domain)] = json.loads(path.read_text(encoding="utf-8"))
        return records
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "channels" in data:
            records[path.stem] = data
    return records


def records_for_probes(records: Mapping[str, dict],
                       probes: Sequence[tuple[str, str]]) -> dict[str, dict]:
    """Map a domain-keyed (or stem-keyed) record pool onto this lane's probe labels."""
    mapped: dict[str, dict] = {}
    for label, domain in probes:
        if domain in records:
            mapped[label] = records[domain]
        elif label in records:
            mapped[label] = records[label]
        elif label.replace("+", "_plus_").replace("-", "_minus_") in records:
            mapped[label] = records[label.replace("+", "_plus_").replace("-", "_minus_")]
    return mapped


def _records_from_lane_a_builder(case_dir: Path, probes: Sequence[tuple[str, str]],
                                 builder: Path) -> dict[str, dict]:
    """Build the per-domain records with Lane A's own builder (never a local re-derivation)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("_lane_a_replay_calibration", builder)
    if spec is None or spec.loader is None:
        raise C.DataQualityError(f"CROSSOVER_RECORD_BUILDER_INVALID: cannot load {builder}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    build_record = getattr(module, "build_record", None)
    if not callable(build_record):
        raise C.DataQualityError(
            f"CROSSOVER_RECORD_BUILDER_INVALID: {builder} exposes no build_record(case_dir, "
            "domain_id)")
    out: dict[str, dict] = {}
    for label, domain in probes:
        out[label] = build_record(case_dir, domain).to_dict()
    return out


def synthetic_fixture() -> dict[str, Any]:
    """A deterministic, fully synthetic two-channel fixture (no solver, no files).

    The horn channel is 0.5 ms late and the woofer is 6 dB quieter, so the flat-sum optimum is
    exactly ``gain_db_horn = -6`` / ``relative_delay_ms = -0.5``. A second observation
    (``v+20``) flips the horn polarity, which must be caught as an off-axis null while the
    on-axis curve still looks good.
    """
    freqs = np.geomspace(100.0, 10000.0, 61)
    horn = np.exp(-1j * 2.0 * np.pi * freqs * 0.5e-3)
    # Exactly -6 dB: the flat-sum optimum then lands on the grid's g-6.00 point.
    woofer = np.full(freqs.shape, 10.0 ** (-6.0 / 20.0) + 0.0j)
    response = _fixture_response(freqs, {"woofer": woofer, "horn": horn})
    elevation = math.radians(20.0)
    vertical_up = _fixture_response(
        freqs, {"woofer": woofer, "horn": -horn},
        direction=(0.0, math.sin(elevation), math.cos(elevation)))
    vertical_down = _fixture_response(
        freqs, {"woofer": woofer, "horn": -horn},
        direction=(0.0, -math.sin(elevation), math.cos(elevation)))

    class _Plan:
        candidate_id = "synthetic-fixture"

        def to_dict(self) -> dict[str, Any]:
            return {"candidate_id": self.candidate_id, "plan_id": "synthetic-plan-0001",
                    "case_dir": "synthetic", "horn_physical_solve_id": "synthetic-solve",
                    "horn_mesh_sha256": "0" * 64, "horn_design_hash": "synthetic"}

        def plan_id(self) -> str:
            return "synthetic-plan-0001"

    return {"response": response,
            "observations": {"on_axis": response, "v+20": vertical_up,
                             "v-20": vertical_down},
            "plan": _Plan()}


def _fixture_response(freqs: np.ndarray, fields: Mapping[str, np.ndarray],
                      *, direction: tuple[float, float, float] = (0.0, 0.0, 1.0),
                      ) -> C.SystemResponse:
    names = tuple(sorted(fields))
    basis = C.SourceBasis(per_input="V_rms", distance_m=2.0, origin_xyz_m=(0.0, 0.0, 0.0),
                          angular_frame="synthetic_probe", source_geometry_hash="synthetic")
    return C.SystemResponse(
        frequencies_hz=np.asarray(freqs, dtype=np.float64),
        excitation_names=names,
        p_by_excitation={name: np.asarray(fields[name], dtype=np.complex128)[:, None]
                         for name in names},
        excitation_bases={name: basis for name in names},
        p_total=None, magnitude_screen=None,
        observation_directions=np.asarray([direction], dtype=np.float64),
        observation_angles_deg=None,
        fidelity="COUPLED_VENTED_FEM_BEM_LEM",
        physics_provenance={"source": "synthetic_fixture"},
        data_quality={"quality": "SYNTHETIC"},
    )


if __name__ == "__main__":  # pragma: no cover - CLI entry
    raise SystemExit(main())
