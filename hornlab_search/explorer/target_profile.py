"""Woofer-derived target-profile compiler (research overlay; no production objective).

This module is the **CPU-only, additive** WP2 compiler for
``docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`` section 5 WP2.  It turns a
declared per-plane woofer reference (analytic piston or a caller-supplied measured/cabinet level
array), a declared HF plateau, an onset/transition window and a declared supported band into:

* a versioned **profile dict** (``hornlab-woofer-target-v1``) that carries provenance,
  case fidelity, plane, frequency support, weights, uncertainties, unknowns and an exact source
  pin; and
* a **brief mapping** that uses ONLY the keys the repository's existing brief loader already
  accepts (``hornlab_search.config.load_brief`` -> ``Target.from_dict``), validated through that
  exact loader path.

Design rules taken from the handoff and the adjudication:

* Monotone log-frequency blending **only where supported**.  A width that the reference cannot
  resolve (no -6 dB crossing, ``nan``, or the stored ``180.0`` sentinel) is *not* a width: it is
  recorded as ``censored_low`` / ``unknown`` and never emitted as a fabricated 180 deg or an
  invented value.
* No ranking across physical cohorts is created here: the profile records the reference distance
  / source / fidelity only as provenance and never merges arrays from different cohorts.
* No new brief key, no new objective term.  If a caller asks for a quantity the existing contract
  cannot express, the compiler raises a named refusal instead of adding a key.
* No solver / mesher / Boundary Lab import.  The only acoustic code used is the analytic
  ``system/piston.py`` benchmark (ideal rigid piston in an infinite baffle; explicitly not a
  driver measurement).

The production objective and query are deliberately untouched. Since 2026-12-08 the Launchpad accepts
a profile as ``brief_override`` for one draft's own brief; the original scope is documented in ``docs/evidence/woofer_matched_directivity_2026-12-02/WP2_TARGET_PROFILE.md``.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math

import numpy as np

TARGET_PROFILE_SCHEMA = "hornlab-woofer-target-v1"
BRIEF_SCHEMA_NAME = "hornlab brief (config.load_brief)"

#: Exact top-level keys accepted by ``config.load_brief`` (frozen, read from that function).
BRIEF_ALLOWED_KEYS = frozenset({
    "name", "description", "driver", "envelope", "symmetry", "source", "target", "weights",
    "verify_only", "objective", "grid", "mounting", "meh", "gates",
})

#: v9 weighted terms (the same key set v10/v11 price through ``cov_profile`` etc.).
V9_WEIGHTED_KEYS = ("cov_profile", "rip", "flat", "load", "dislope", "di_roughness", "flat_cv")

#: Default v9 tolerances.  These are *policy defaults for an experiment*, not owner-approved
#: production values; the caller may override every one.
DEFAULT_TOLERANCES = {
    "cov_profile": 3.0, "rip": 1.0, "flat": 1.5, "load": 0.3, "dislope": 9.0,
    "di_roughness": 1.0, "flat_cv": 1.5,
}
DEFAULT_WEIGHTS = {
    "cov_profile": 1.0, "rip": 0.5, "flat": 0.5, "load": 1.0, "dislope": 0.5,
    "di_roughness": 0.5, "flat_cv": 0.5,
}

#: Owner size policy for NEW v11+ searches (AGENTS.md; SIZE_POLICY.md).  Applied only to v11+.
SIZE5_ENVELOPE = {
    "enforce": False, "max_utilization": 1.30, "sanity_max_mm": 1200.0,
    "soft_penalty": {"weight": 1.0, "tolerance": 0.05},
}

#: Descriptive fidelity labels from the handoff section 3.  These are NOT production enum keys.
CASE_FIDELITIES = (
    "ANALYTIC_PISTON", "MEASURED_FIXTURE", "CABINET_ONLY_SIMULATED",
    "INSTALLED_PER_EXCITATION", "MEASURED_COMPLEX_ASSEMBLY",
)

PLANES = ("h", "v")
#: Stored ``bw_*_deg`` uses this sentinel when no -6 dB crossing exists.  It is an inequality, not
#: a measurement, and this module refuses to treat it as a width.
BW_NO_CROSSING_SENTINEL_DEG = 180.0
_CENSOR_EPS = 1e-9


class TargetProfileError(ValueError):
    """A target profile cannot be compiled from the declared inputs."""


class MissingBriefKeyError(TargetProfileError):
    """The existing brief contract has no key for a required quantity (documented gap)."""


# ------------------------------------------------------------------ small helpers

def _finite(value, where: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TargetProfileError(f"{where} must be a finite number, got {value!r}")
    v = float(value)
    if not math.isfinite(v):
        raise TargetProfileError(f"{where} must be finite, got {value!r}")
    if minimum is not None and v < minimum:
        raise TargetProfileError(f"{where} must be >= {minimum:g}, got {value!r}")
    return v


def _sha256_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     default=str).encode("utf-8")).hexdigest()


def _vec(values, where: str) -> list[float]:
    out = []
    for i, x in enumerate(values):
        out.append(_finite(x, f"{where}[{i}]"))
    return out


def _plane(value, where: str) -> str:
    if value not in PLANES:
        raise TargetProfileError(f"{where} must be one of {list(PLANES)}, got {value!r}")
    return str(value)


# ------------------------------------------------------------------ references

def analytic_piston_reference(plane: str, sd_cm2: float, freqs_hz, *,
                              c_mps: float | None = None,
                              uncertainty_deg: float | None = None) -> dict:
    """Per-plane analytic piston width reference from ``system/piston.py``.

    ``width_deg`` is the **total** included angle between the two first -6 dB crossings
    (``2 * first_minus6db_angle``), matching the stored ``bw_*_deg`` convention.  A frequency
    where the ideal piston never reaches -6 dB inside +/-90 deg is ``censored_low`` (``None``),
    never 180 deg.
    """
    from ..system.piston import SPEED_OF_SOUND_MPS, first_minus6db_angle

    plane = _plane(plane, "reference.plane")
    sd = _finite(sd_cm2, "reference.sd_cm2")
    if sd <= 0.0:
        raise TargetProfileError("reference.sd_cm2 must be > 0")
    freqs = _vec(freqs_hz, "reference.freqs_hz")
    if not freqs or any(f <= 0.0 for f in freqs):
        raise TargetProfileError("reference.freqs_hz must be a non-empty list of > 0 Hz")
    c = SPEED_OF_SOUND_MPS if c_mps is None else _finite(c_mps, "reference.c_mps")
    a_m = math.sqrt(sd * 1e-4 / math.pi)
    widths: list[float | None] = []
    status: list[str] = []
    for f in freqs:
        half = float(first_minus6db_angle(f, a_m, c=c))
        if math.isfinite(half) and 0.0 < half <= 90.0:
            widths.append(2.0 * half)
            status.append("valid")
        else:
            widths.append(None)
            status.append("censored_low")
    ref = {
        "kind": "analytic_piston", "plane": plane, "fidelity": "ANALYTIC_PISTON",
        "sd_cm2": sd, "a_m": a_m, "c_mps": c,
        "freqs_hz": freqs, "width_deg": widths, "width_status": status,
        "uncertainty_deg": (None if uncertainty_deg is None
                            else _finite(uncertainty_deg, "reference.uncertainty_deg", minimum=0.0)),
        "source": "system/piston.py::first_minus6db_angle (ideal rigid piston, infinite baffle)",
        "model_form_uncertainty": ("ideal piston is a screening benchmark only; finite baffle, "
                                   "cone breakup and the horn are not modelled"),
    }
    ref["identity_sha256"] = _sha256_json({k: ref[k] for k in (
        "kind", "plane", "fidelity", "sd_cm2", "a_m", "c_mps", "freqs_hz", "width_deg",
        "width_status")})
    return ref


def level_array_reference(plane: str, freqs_hz, angles_deg, level_db, *,
                          fidelity: str = "MEASURED_FIXTURE",
                          source: str | None = None,
                          uncertainty_deg: float | None = None,
                          distance_m: float | None = None,
                          source_motion: str | None = None) -> dict:
    """Per-plane width reference derived from a caller-supplied angular level array.

    ``level_db`` is indexed ``[frequency][angle]`` and is a **relative** level in dB (0 dB on
    axis).  Width is found by walking from 0 deg toward the positive (or absolute) angles and
    linearly interpolating the first crossing of -6 dB; the reported width is the total
    (mirrored) included angle.  A frequency with no crossing inside the supplied angles is
    ``censored_low`` (``None``), never 180 deg.

    The caller must declare the fidelity of the array (see :data:`CASE_FIDELITIES`); an
    ``ANALYTIC_PISTON`` label is refused because a measured/cabinet array is not the analytic
    benchmark.  This function does not merge arrays from different distances or sources.
    """
    plane = _plane(plane, "reference.plane")
    if fidelity not in CASE_FIDELITIES or fidelity == "ANALYTIC_PISTON":
        raise TargetProfileError(
            f"reference.fidelity must be one of {[f for f in CASE_FIDELITIES if f != 'ANALYTIC_PISTON']}"
            f" (an analytic piston uses analytic_piston_reference), got {fidelity!r}")
    freqs = _vec(freqs_hz, "reference.freqs_hz")
    angles = _vec(angles_deg, "reference.angles_deg")
    if not freqs or not angles:
        raise TargetProfileError("reference arrays must be non-empty")
    if len(set(freqs)) != len(freqs):
        raise TargetProfileError("reference.freqs_hz has duplicate frequencies")
    arr = np.asarray(level_db, dtype=float)
    if arr.shape != (len(freqs), len(angles)):
        raise TargetProfileError(
            f"reference.level_db shape {arr.shape} does not match ({len(freqs)} freqs x "
            f"{len(angles)} angles)")
    if not np.all(np.isfinite(arr)):
        raise TargetProfileError("reference.level_db must be finite (mask or drop unusable rows)")

    ax = np.asarray(angles, dtype=float)
    # On-axis reference: nearest supplied angle to 0 deg.
    i0 = int(np.argmin(np.abs(ax)))
    if abs(float(ax[i0])) > 1e-9:
        raise TargetProfileError("reference.angles_deg must include 0 deg (on-axis reference)")
    # Walk only outward on one side.  Positive angles if present, else |angle| (mirrored).
    side = ax > _CENSOR_EPS
    if not bool(np.any(side)):
        side = np.abs(ax) > _CENSOR_EPS
        walk = np.abs(ax)
    else:
        walk = ax
    order = np.argsort(walk[side])
    idx = np.flatnonzero(side)[order]
    w_ang = walk[idx]
    if w_ang.size == 0:
        raise TargetProfileError("reference.angles_deg needs at least one angle off axis")

    widths: list[float | None] = []
    status: list[str] = []
    for r in range(len(freqs)):
        lv = arr[r, idx] - arr[r, i0]
        cross = None
        prev_a, prev_l = 0.0, 0.0
        for a, l in zip(w_ang.tolist(), lv.tolist()):
            if l <= -6.0:
                if l == prev_l:
                    cross = float(a)
                else:
                    t = (-6.0 - prev_l) / (l - prev_l)
                    cross = float(prev_a + t * (a - prev_a))
                break
            prev_a, prev_l = float(a), float(l)
        if cross is None or not math.isfinite(cross) or cross <= 0.0:
            widths.append(None)
            status.append("censored_low")
        else:
            widths.append(2.0 * cross)
            status.append("valid")

    ref = {
        "kind": "level_array", "plane": plane, "fidelity": fidelity,
        "freqs_hz": freqs, "angles_deg": angles, "width_deg": widths, "width_status": status,
        "uncertainty_deg": (None if uncertainty_deg is None
                            else _finite(uncertainty_deg, "reference.uncertainty_deg", minimum=0.0)),
        "distance_m": None if distance_m is None else _finite(distance_m, "reference.distance_m",
                                                               minimum=0.0),
        "source_motion": source_motion,
        "source": source or "caller-supplied angular level array (fidelity declared by caller)",
        "raw_digest_sha256": hashlib.sha256(arr.tobytes()).hexdigest(),
        "raw_shape": list(arr.shape),
    }
    ref["identity_sha256"] = _sha256_json({k: ref[k] for k in (
        "kind", "plane", "fidelity", "freqs_hz", "angles_deg", "width_deg", "width_status",
        "raw_digest_sha256")})
    return ref


def _reference_width_at(ref: dict, hz: float) -> tuple[float | None, str]:
    """Log-frequency interpolation of a validated reference width, or (None, censored/unknown)."""
    freqs = ref["freqs_hz"]
    widths = ref["width_deg"]
    status = ref["width_status"]
    if hz in freqs:
        i = freqs.index(hz)
        return widths[i], status[i]
    if hz < freqs[0] or hz > freqs[-1]:
        return None, "outside_reference_support"
    for i in range(len(freqs) - 1):
        lo, hi = freqs[i], freqs[i + 1]
        if lo < hz < hi:
            if widths[i] is None or widths[i + 1] is None:
                return None, "censored_neighbour"
            t = (math.log10(hz) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
            return float(widths[i] + (widths[i + 1] - widths[i]) * t), "valid"
    return None, "unknown"


def _first_valid_hz(ref: dict) -> float | None:
    for f, s in zip(ref["freqs_hz"], ref["width_status"]):
        if s == "valid":
            return float(f)
    return None


# ------------------------------------------------------------------ compile

def compile_target_profile(*, references: dict, plateaus_deg: dict, transitions_hz: dict,
                           supported_hz: dict, weights: dict | None = None,
                           source_pin: dict | None = None,
                           uncertainties: dict | None = None,
                           case_fidelity: dict | None = None,
                           unknowns: list | None = None,
                           width_basis: str = "legacy") -> dict:
    """Compile the versioned woofer target profile (``hornlab-woofer-target-v1``).

    Parameters
    ----------
    references : {"h": ref, "v": ref}
        Each ref comes from :func:`analytic_piston_reference` or :func:`level_array_reference`.
    plateaus_deg : {"h": float, "v": float}
        Declared HF plateau *total* width per plane.
    transitions_hz : {"h": (onset_hz, plateau_hz), "v": (...)}
        Declared onset/transition window; the plateau starts at the second value.
    supported_hz : {"h": (lo_hz, hi_hz), "v": (...)}
        Frequencies the reference is declared to support.  The scored band starts at the plane
        onset and ends at the plane support high edge.
    weights : mapping of v9 weighted keys; defaults to :data:`DEFAULT_WEIGHTS`.
    source_pin : provenance mapping (repo HEAD, snapshot generation, ...).
    uncertainties, case_fidelity, unknowns : optional declared metadata.

    Returns
    -------
    dict
        Versioned profile with ``schema``, per-plane provenance/anchors, weights, unknowns and
        the source pin.  Pure function; input mappings are deep-copied and never mutated.
    """
    if width_basis not in ("legacy", "main_lobe"):
        raise TargetProfileError(f"width_basis must be 'legacy' or 'main_lobe', got {width_basis!r}")
    weights = copy.deepcopy(DEFAULT_WEIGHTS if weights is None else dict(weights))
    unknown_keys = sorted(set(weights) - set(V9_WEIGHTED_KEYS))
    if unknown_keys:
        raise MissingBriefKeyError(
            f"weights unknown key(s) {unknown_keys}; the existing v9/v11 objective has no such "
            f"term (allowed: {list(V9_WEIGHTED_KEYS)})")
    for k, v in weights.items():
        _finite(v, f"weights.{k}", minimum=0.0)

    source_pin = dict(source_pin or {})
    source_pin.setdefault("module", "hornlab_search.explorer.target_profile")
    source_pin.setdefault("schema", TARGET_PROFILE_SCHEMA)

    planes_out: dict = {}
    global_unknowns: list = list(unknowns or [])
    for plane in PLANES:
        if plane not in references:
            raise TargetProfileError(f"references is missing plane {plane!r}")
        ref = references[plane]
        if ref.get("plane") != plane:
            raise TargetProfileError(
                f"references[{plane!r}].plane is {ref.get('plane')!r}; plane labels must match")
        plateau = _finite(plateaus_deg.get(plane), f"plateaus_deg.{plane}", minimum=0.0)
        if plateau <= 0.0:
            raise TargetProfileError(f"plateaus_deg.{plane} must be > 0")
        window = transitions_hz.get(plane)
        if not isinstance(window, (list, tuple)) or len(window) != 2:
            raise TargetProfileError(
                f"transitions_hz.{plane} must be (onset_hz, plateau_hz), got {window!r}")
        onset = _finite(window[0], f"transitions_hz.{plane}[0]", minimum=0.0)
        plateau_hz = _finite(window[1], f"transitions_hz.{plane}[1]", minimum=0.0)
        if not (onset < plateau_hz):
            raise TargetProfileError(
                f"transitions_hz.{plane} needs onset < plateau start, got {window!r}")
        support = supported_hz.get(plane)
        if not isinstance(support, (list, tuple)) or len(support) != 2:
            raise TargetProfileError(
                f"supported_hz.{plane} must be (lo_hz, hi_hz), got {support!r}")
        sup_lo = _finite(support[0], f"supported_hz.{plane}[0]", minimum=0.0)
        sup_hi = _finite(support[1], f"supported_hz.{plane}[1]", minimum=0.0)
        if not (sup_lo < sup_hi):
            raise TargetProfileError(f"supported_hz.{plane} needs lo < hi, got {support!r}")
        if onset < sup_lo:
            raise TargetProfileError(
                f"transitions_hz.{plane} onset {onset:g} Hz is below the declared reference "
                f"support {sup_lo:g} Hz; only supported frequencies may be blended")
        if plateau_hz > sup_hi:
            raise TargetProfileError(
                f"transitions_hz.{plane} plateau start {plateau_hz:g} Hz is above the declared "
                f"reference support {sup_hi:g} Hz")
        if not (sup_lo <= onset < sup_hi):
            raise TargetProfileError(
                f"transitions_hz.{plane} onset {onset:g} Hz is outside the declared support "
                f"[{sup_lo:g}, {sup_hi:g}] Hz")

        start_width, start_status = _reference_width_at(ref, onset)
        if start_width is None or start_status != "valid":
            first_valid = _first_valid_hz(ref)
            raise TargetProfileError(
                f"plane {plane}: the reference width at the declared onset {onset:g} Hz is "
                f"{start_status}, not a supported width"
                + (f" (first valid reference frequency is {first_valid:g} Hz)" if first_valid else "")
                + ". A censored/low-frequency width is an inequality, not a number; move the "
                  "onset into supported data or supply a supported reference.")

        # Monotone log-frequency blend from the supported reference width to the plateau.
        if start_width < plateau:
            direction = "increasing"
        elif start_width > plateau:
            direction = "decreasing"
        else:
            direction = "flat"
        anchors = [
            {"hz": onset, "preferred_deg": float(start_width)},
            {"hz": plateau_hz, "preferred_deg": float(plateau)},
        ]
        # Declared supported sample grid, for diagnostics only (never a fabricated anchor).
        sample_freqs = [f for f in ref["freqs_hz"] if onset <= f <= plateau_hz]
        sample = []
        for f in sample_freqs:
            w, s = _reference_width_at(ref, f)
            sample.append({"hz": float(f), "reference_width_deg": w, "status": s})

        plane_unknowns: list = []
        if ref["freqs_hz"][0] < onset:
            plane_unknowns.append({
                "kind": "below_scored_band",
                "hz_range": [float(ref["freqs_hz"][0]), float(onset)],
                "status": "outside_scored_band",
                "note": ("reference frequencies below the declared onset are not blended into "
                         "the target; censored widths there are never replaced by 180 deg"),
            })
        for f, w, s in zip(ref["freqs_hz"], ref["width_deg"], ref["width_status"]):
            if s != "valid":
                plane_unknowns.append({"kind": "censored_low", "hz": float(f),
                                       "value": w, "status": s})
        if plateau_hz < sup_hi:
            # The plateau is held constant above its start; that is a declared target choice,
            # not a measured reference value.
            plane_unknowns.append({
                "kind": "held_plateau", "hz_range": [float(plateau_hz), float(sup_hi)],
                "status": "declared_plateau", "value": float(plateau)})
        unc = dict((uncertainties or {}).get(plane) or {})
        if ref.get("uncertainty_deg") is not None:
            unc.setdefault("reference_width_deg", ref["uncertainty_deg"])
        if ref.get("model_form_uncertainty"):
            unc.setdefault("model_form", ref["model_form_uncertainty"])
        if not unc:
            unc = {"reference_width_deg": None, "model_form": "not declared"}

        planes_out[plane] = {
            "plane": plane,
            "reference": copy.deepcopy(ref),
            "reference_identity_sha256": ref.get("identity_sha256"),
            "case_fidelity": (case_fidelity or {}).get(plane) or ref.get("fidelity"),
            "plateau_deg": float(plateau),
            "transition_hz": [float(onset), float(plateau_hz)],
            "start_width_deg": float(start_width),
            "blend": {"interpolation": "log_frequency", "direction": direction,
                      "monotone": True, "supported_start_hz": float(onset)},
            "anchors": anchors,
            "support_hz": [float(onset), float(sup_hi)],
            "declared_reference_support_hz": [float(sup_lo), float(sup_hi)],
            "reference_sample": sample,
            "uncertainties": unc,
            "unknowns": plane_unknowns,
        }

    return {
        "schema": TARGET_PROFILE_SCHEMA,
        "notes": ("research overlay: a target that pulls; no production objective, no frozen "
                  "schema edit, no ranking across physical cohorts"),
        "band_hz": [min(p["support_hz"][0] for p in planes_out.values()),
                    max(p["support_hz"][1] for p in planes_out.values())],
        "width_basis": width_basis,
        "planes": planes_out,
        "weights": weights,
        "uncertainties": dict(uncertainties or {}),
        "unknowns": global_unknowns,
        "source_pin": copy.deepcopy(source_pin),
        "brief_contract": {
            "loader": "hornlab_search.config.load_brief",
            "accepted_top_level_keys": sorted(BRIEF_ALLOWED_KEYS),
            "target_profile_key": "target.coverage_profile",
            "target_profile_modes": ["target", "corridor"],
            "interpolation": ["log_frequency"],
        },
    }


def constant_profile(*, plateaus_deg: dict, band_hz: tuple[float, float],
                     source_pin: dict | None = None, weights: dict | None = None) -> dict:
    """The 80x50-style control: a constant-directivity target with no woofer transition.

    Both anchors of each plane carry the declared plateau, so the compiled target is neutral
    when a response exactly equal to it is scored (the target pulls to itself).
    """
    lo = _finite(band_hz[0], "band_hz[0]", minimum=0.0)
    hi = _finite(band_hz[1], "band_hz[1]", minimum=0.0)
    if not (lo < hi):
        raise TargetProfileError(f"band_hz needs lo < hi, got {band_hz!r}")
    planes: dict = {}
    for plane in PLANES:
        p = _finite(plateaus_deg.get(plane), f"plateaus_deg.{plane}", minimum=0.0)
        if p <= 0.0:
            raise TargetProfileError(f"plateaus_deg.{plane} must be > 0")
        planes[plane] = {
            "plane": plane, "reference": None, "reference_identity_sha256": None,
            "case_fidelity": "DECLARED_CONSTANT_CONTROL",
            "plateau_deg": p, "transition_hz": [lo, hi], "start_width_deg": p,
            "blend": {"interpolation": "log_frequency", "direction": "flat", "monotone": True,
                      "supported_start_hz": lo},
            "anchors": [{"hz": lo, "preferred_deg": p}, {"hz": hi, "preferred_deg": p}],
            "support_hz": [lo, hi], "declared_reference_support_hz": [lo, hi],
            "reference_sample": [], "uncertainties": {"model_form": "declared control"},
            "unknowns": [],
        }
    return {
        "schema": TARGET_PROFILE_SCHEMA,
        "notes": "declared constant-directivity control; not a woofer-derived target",
        "band_hz": [lo, hi], "planes": planes,
        "width_basis": "legacy",
        "weights": copy.deepcopy(DEFAULT_WEIGHTS if weights is None else dict(weights)),
        "uncertainties": {}, "unknowns": [],
        "source_pin": dict(source_pin or {"module": "hornlab_search.explorer.target_profile",
                                          "schema": TARGET_PROFILE_SCHEMA}),
        "brief_contract": {
            "loader": "hornlab_search.config.load_brief",
            "accepted_top_level_keys": sorted(BRIEF_ALLOWED_KEYS),
            "target_profile_key": "target.coverage_profile",
            "target_profile_modes": ["target", "corridor"],
            "interpolation": ["log_frequency"],
        },
    }


# ------------------------------------------------------------------ brief emission

def _objective_block(objective_version: int, *, cd: dict | None, ripple_region,
                     tolerances: dict | None) -> dict:
    if objective_version not in (9, 10, 11):
        raise MissingBriefKeyError(
            f"objective.version {objective_version!r} has no registered v9-profile contract; "
            "the woofer target is scored through target.coverage_profile (v9/v10/v11 only)")
    tol = dict(DEFAULT_TOLERANCES if tolerances is None else tolerances)
    missing = [k for k in V9_WEIGHTED_KEYS if k not in tol]
    extra = sorted(set(tol) - set(V9_WEIGHTED_KEYS))
    if missing or extra:
        raise MissingBriefKeyError(
            f"objective.tolerances: missing {missing}, unknown {extra} "
            f"(required: {list(V9_WEIGHTED_KEYS)})")
    block: dict = {"version": objective_version, "tolerances": tol}
    if objective_version >= 10:
        if ripple_region is None:
            # v10/v11 require an explicit region; preferred_edge is the documented v11 default
            # policy used by the canonical brief, but the caller must still be able to name it.
            ripple_region = "preferred_edge"
        block["ripple_region"] = ripple_region
    if objective_version >= 11:
        if cd is None:
            raise MissingBriefKeyError(
                "objective v11 requires objective.cd (no default; see "
                "docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md). The existing contract "
                "has no CD term that a target profile can supply implicitly; pass the validated "
                "cd block or use objective.version 9/10 for a profile-only experiment.")
        block["cd"] = copy.deepcopy(cd)
    return block


def profile_to_brief(profile: dict, *, name: str, driver: dict, envelope: dict,
                     objective_version: int = 9, objective_cd: dict | None = None,
                     ripple_region=None, tolerances: dict | None = None,
                     weights: dict | None = None, symmetry: str = "hv",
                     description: str | None = None,
                     source: dict | None = None) -> dict:
    """Emit a brief mapping using ONLY existing loader keys.

    Raises :class:`MissingBriefKeyError` (naming the missing contract key) rather than inventing
    a key or objective term.
    """
    if profile.get("schema") != TARGET_PROFILE_SCHEMA:
        raise TargetProfileError(f"profile.schema must be {TARGET_PROFILE_SCHEMA!r}")
    if profile.get("width_basis", "legacy") != "legacy":
        # N7: stored bw_*_deg (legacy) is what v11 prices; a main-lobe profile has no registered
        # objective term and must not be silently translated.
        raise MissingBriefKeyError(
            "width_basis 'main_lobe' has no registered objective term; v9/v10/v11 price the "
            "stored metrics.bw_*_deg (legacy) widths only (see query.py:350 and "
            "metrics/polar.py:69-121). Compile the target from legacy-basis widths, or request "
            "a versioned contract review.")
    planes = profile.get("planes") or {}
    for plane in PLANES:
        if plane not in planes:
            raise TargetProfileError(f"profile is missing plane {plane!r}")
    w = dict(profile.get("weights") or {}) if weights is None else dict(weights)

    p_h, p_v = planes["h"], planes["v"]
    onset_h, onset_v = p_h["support_hz"][0], p_v["support_hz"][0]
    if onset_v + 1e-9 < onset_h:
        # Target.from_dict enforces f0_v_hz >= f0_hz.  This is a real contract limit, not a
        # compiler choice: an independent EARLIER vertical onset cannot be expressed.
        raise MissingBriefKeyError(
            f"independent vertical onset {onset_v:g} Hz < horizontal onset {onset_h:g} Hz is not "
            "expressible: target.f0_v_hz must be >= target.f0_hz "
            "(hornlab_search/targets/spec.py:107-110). Use a common or later V onset, or request "
            "a versioned contract review.")

    target: dict = {
        "band_lo_hz": min(p_h["support_hz"][0], p_v["support_hz"][0]),
        "band_hi_hz": max(p_h["support_hz"][1], p_v["support_hz"][1]),
        "coverage_h_deg": float(p_h["plateau_deg"]),
        "coverage_v_deg": float(p_v["plateau_deg"]),
        "di_target_db": None,
        "di_slope_target": 0.0,
        "z_min": 0.5,
        "f0_hz": float(onset_h),
        "f0_v_hz": float(onset_v),
        "coverage_profile": {
            "mode": "target", "interpolation": "log_frequency",
            "h": copy.deepcopy(p_h["anchors"]), "v": copy.deepcopy(p_v["anchors"]),
        },
    }
    brief: dict = {
        "name": name,
        "driver": dict(driver),
        "envelope": dict(envelope),
        "symmetry": symmetry,
        "source": dict(source or {"cap": "auto"}),
        "target": target,
        "weights": w,
        "objective": _objective_block(objective_version, cd=objective_cd,
                                      ripple_region=ripple_region, tolerances=tolerances),
    }
    if description:
        brief["description"] = description
    if objective_version >= 11:
        # Owner size policy for NEW v11+ searches; never a hard geometry clamp.
        brief["envelope"] = {**brief["envelope"], **copy.deepcopy(SIZE5_ENVELOPE)}
    return brief


def validate_brief_keys(brief: dict) -> None:
    """Refuse any top-level key the frozen brief loader does not accept (no invented keys)."""
    if not isinstance(brief, dict):
        raise MissingBriefKeyError("brief must be a mapping")
    unknown = sorted(set(brief) - BRIEF_ALLOWED_KEYS)
    if unknown:
        raise MissingBriefKeyError(
            f"unknown brief key(s) {unknown}; the existing loader accepts "
            f"{sorted(BRIEF_ALLOWED_KEYS)}. Do not add a key: request a versioned contract "
            f"review for the quantity {unknown}.")


def write_brief(path, brief: dict) -> dict:
    """Write a brief YAML and validate it through the repository's real loader.

    Returns the loader's resolved mapping.  Raises :class:`TargetProfileError` with the loader's
    own ``ConfigError`` text if the loader refuses it.
    """
    import yaml

    from ..config import ConfigError, load_brief

    validate_brief_keys(brief)
    path = str(path)
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(brief, fh, sort_keys=False, allow_unicode=True)
    try:
        return load_brief(path)
    except ConfigError as exc:
        raise TargetProfileError(f"the existing brief loader refused the compiled brief: {exc}") from None


def brief_diff(parent_brief: dict, patched_brief: dict) -> dict:
    """Field-level diff that proves a patched brief keeps the parent's score identity.

    ``objective`` (and every other score-bearing block except the coverage intent) must be
    unchanged; ``envelope`` may differ only by the owner size5 keys for new v11+ searches.  Raises
    :class:`TargetProfileError` when score identity would change.
    """
    if not isinstance(parent_brief, dict) or not isinstance(patched_brief, dict):
        raise TargetProfileError("both briefs must be mappings")
    out: dict = {"changed_top_level": [], "changed_target": [], "size5_added": False}
    # ``path`` is injected by config.load_brief, ``name``/``description`` are provenance only.
    provenance_only = {"name", "description", "path"}
    for key in sorted(set(parent_brief) | set(patched_brief)):
        if key in ("target", "envelope"):
            continue
        if parent_brief.get(key) != patched_brief.get(key):
            out["changed_top_level"].append(key)
    score_bearing = [k for k in out["changed_top_level"] if k not in provenance_only]
    if score_bearing:
        raise TargetProfileError(
            f"patched brief changes score-bearing top-level key(s) "
            f"{score_bearing}; only the coverage intent may change")
    pt = parent_brief.get("target")
    qt = patched_brief.get("target")
    if not isinstance(pt, dict) or not isinstance(qt, dict):
        raise TargetProfileError("both briefs need a target mapping")
    for key in sorted(set(pt) | set(qt)):
        if pt.get(key) != qt.get(key):
            out["changed_target"].append(key)
    allowed = {"coverage_profile", "f0_hz", "f0_v_hz", "coverage_h_deg", "coverage_v_deg"}
    extra = sorted(set(out["changed_target"]) - allowed)
    if extra:
        raise TargetProfileError(
            f"patched brief changes target key(s) {extra} outside the coverage intent; "
            f"allowed: {sorted(allowed)}")
    pe = parent_brief.get("envelope") or {}
    qe = patched_brief.get("envelope") or {}
    added = {k: qe.get(k) for k in SIZE5_ENVELOPE if qe.get(k) != pe.get(k)}
    if added:
        out["size5_added"] = True
    extra_env = [k for k in sorted(set(pe) | set(qe))
                 if k not in SIZE5_ENVELOPE and pe.get(k) != qe.get(k)]
    if extra_env:
        raise TargetProfileError(
            f"patched brief changes envelope key(s) {extra_env} outside the owner size policy")
    return out


def patch_brief(
    parent_brief: dict,
    profile: dict,
    *,
    name: str | None = None,
    f0_hz: float | None = None,
    f0_v_hz: float | None = None,
    apply_size_policy: bool = True,
) -> dict:
    """Clone a parent brief and replace **only** its coverage intent from ``profile``.

    The parent's objective block, weights, grid, driver, source, symmetry, mounting and gates are
    copied byte-for-byte; ``brief_diff`` proves it.  The profile may change
    ``target.coverage_profile``, ``target.f0_hz``/``f0_v_hz`` and the legacy scalar
    ``coverage_h_deg``/``coverage_v_deg`` (kept in agreement with the profile plateau).  The scored
    band ``band_lo_hz``/``band_hi_hz`` is **never** narrowed: outside the profile support the scorer
    holds the declared plateau, which is the target's own stated behaviour.

    For objective version >= 11 the owner size5 envelope is overlaid (new searches only); for
    v9/v10 the parent envelope is untouched.  Nothing is written; use :func:`write_brief` to
    validate through the real loader.
    """
    if not isinstance(parent_brief, dict) or not isinstance(parent_brief.get("target"), dict):
        raise TargetProfileError(
            "patch_brief needs a parent brief with a target block; a brief without one cannot "
            "prove score identity")
    if profile.get("schema") != TARGET_PROFILE_SCHEMA:
        raise TargetProfileError(f"profile.schema must be {TARGET_PROFILE_SCHEMA!r}")
    if profile.get("width_basis", "legacy") != "legacy":
        raise MissingBriefKeyError(
            "width_basis 'main_lobe' has no registered objective term; v9/v10/v11 price the "
            "stored metrics.bw_*_deg widths only")
    planes = profile.get("planes") or {}
    objective_version = int((parent_brief.get("objective") or {}).get("version") or 1)

    out = copy.deepcopy(parent_brief)
    # ``config.load_brief`` injects the resolved file path; it is not a brief key and must not be
    # written back (the loader would refuse its own artifact).
    out.pop("path", None)
    out["target"] = copy.deepcopy(parent_brief["target"])
    anchors: dict = {}
    onsets: dict = {}
    plateaus: dict = {}
    for plane in PLANES:
        node = planes.get(plane)
        if not isinstance(node, dict) or not node.get("anchors"):
            raise TargetProfileError(f"profile is missing plane {plane!r} anchors")
        rows = copy.deepcopy(node["anchors"])
        for row in rows:
            if not isinstance(row, dict) or "preferred_deg" not in row:
                raise TargetProfileError(f"profile.{plane} anchors must carry preferred_deg")
            if "min_deg" in row or "max_deg" in row:
                raise TargetProfileError(
                    f"profile.{plane} anchor carries min/max; a woofer-derived target is "
                    f"'target' mode (preferred only), not a corridor")
        first = min(float(r["hz"]) for r in rows)
        default_f0 = float(f0_hz if plane == "h" and f0_hz is not None
                           else f0_v_hz if plane == "v" and f0_v_hz is not None else first)
        from ..targets.profile import parse_profile

        try:
            parse_profile(rows, plane, default_f0)      # the scorer's own validator
        except ValueError as exc:
            raise TargetProfileError(f"profile.{plane} anchors refused: {exc}") from None
        anchors[plane] = rows
        onsets[plane] = default_f0
        plateaus[plane] = float(node.get("plateau_deg", rows[-1]["preferred_deg"]))
    if onsets["v"] + 1e-9 < onsets["h"]:
        raise MissingBriefKeyError(
            f"independent vertical onset {onsets['v']:g} Hz < horizontal onset "
            f"{onsets['h']:g} Hz is not expressible: target.f0_v_hz must be >= target.f0_hz")

    out["target"]["coverage_profile"] = {
        "mode": "target", "interpolation": "log_frequency",
        "h": anchors["h"], "v": anchors["v"],
    }
    out["target"]["f0_hz"] = onsets["h"]
    out["target"]["f0_v_hz"] = onsets["v"]
    out["target"]["coverage_h_deg"] = plateaus["h"]
    out["target"]["coverage_v_deg"] = plateaus["v"]
    if name:
        out["name"] = name
    if objective_version >= 11 and apply_size_policy:
        out["envelope"] = {**copy.deepcopy(out.get("envelope") or {}),
                          **copy.deepcopy(SIZE5_ENVELOPE)}
    validate_brief_keys(out)
    brief_diff(parent_brief, out)      # raises if score identity would change
    return out


def neutral_self_cost(profile: dict) -> dict:
    """Score the compiled target against a response exactly equal to itself via the real scorer.

    Uses ``objective.scalar_v9._plane_cov_cost`` with a minimal metrics stand-in and the brief's
    own ``Target``/``V9Params``.  A target that pulls to itself must produce exactly 0.0.
    """
    from types import SimpleNamespace

    from ..objective.scalar_v9 import V9Params, _plane_cov_cost
    from ..targets.spec import Target

    brief = profile_to_brief(profile, name="neutral", driver={"exit_radius_mm": 18.0,
                                                             "exit_angle_deg": 2.0},
                             envelope={"max_mouth_w_mm": 600.0, "max_mouth_h_mm": 480.0,
                                       "max_depth_mm": 480.0},
                             objective_version=9)
    target = Target.from_dict(brief["target"])
    params = V9Params.from_block(brief["objective"])
    out = {}
    for plane in PLANES:
        anchors = getattr(target, f"coverage_profile_{plane}")
        freqs = [a[0] for a in anchors]
        widths = [a[1] for a in anchors]
        f = np.asarray(freqs, dtype=float)
        metrics = SimpleNamespace(bw_h_deg=np.asarray(widths, dtype=float),
                                  bw_v_deg=np.asarray(widths, dtype=float))
        band = np.ones(f.size, dtype=bool)
        out[plane] = float(_plane_cov_cost(metrics, target, f, band, params, plane))
    return out


__all__ = [
    "TARGET_PROFILE_SCHEMA", "BRIEF_ALLOWED_KEYS", "CASE_FIDELITIES", "V9_WEIGHTED_KEYS",
    "DEFAULT_TOLERANCES", "DEFAULT_WEIGHTS", "SIZE5_ENVELOPE",
    "TargetProfileError", "MissingBriefKeyError",
    "analytic_piston_reference", "level_array_reference",
    "compile_target_profile", "constant_profile",
    "profile_to_brief", "validate_brief_keys", "write_brief", "neutral_self_cost",
    "patch_brief", "brief_diff",
]
