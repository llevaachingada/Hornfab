"""Eligibility boundary for coverage claims made from stored installed fields.

Why this module exists
----------------------
The 2026-12-14 CPU review demonstrated that a *missing* angular sample can be read as a *pass*:

* ``system/crossover_study.py:_null_detector`` returned ``PASS`` with ``proves_absence`` true when
  a band had 21 in-band frequency nodes and zero or one finite off-axis sample;
* ``system/score.py:flag_off_axis_cancellation`` returned ``PASS`` with ``proves_absence`` false,
  so a consumer that reads only ``status`` cannot tell "no dip found" from "no data to look at".

The two detectors are correct about what they measure.  The defect is at the **consumer boundary**:
a caller may not upgrade "I did not see a dip" into "there is no dip" without knowing how much of
the required angular span actually carried finite, distinct data.

This module adds that boundary and nothing else.  It does not re-implement either detector, does
not change a threshold, and never turns a detected failure into a pass:

* a real FAIL stays FAIL, whatever the support;
* a PASS is only reported as PASS when every required direction has enough finite, distinct
  samples across the declared band; the PASS is then *coverage-qualified* (v2), and the detector's
  own ``proves_absence`` is recorded rather than required;
* otherwise the verdict is ``INSUFFICIENT_SUPPORT`` and the missing directions are named.

Verdicts are versioned (:data:`GATE_ID`, :data:`GATE_ID_V1`) so an old report can never be silently
re-read under a stricter or looser rule.  Nothing here is a new acoustic threshold: the counts are
coverage adequacy for the claim, not a limit on the loudspeaker.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

import numpy as np

__all__ = [
    "GATE_ID",
    "GATE_ID_V1",
    "POLICIES",
    "VERDICTS",
    "SUPPORTED",
    "SPARSE",
    "UNSUPPORTED",
    "PASS",
    "FAIL",
    "INSUFFICIENT_SUPPORT",
    "NOT_APPLICABLE",
    "angular_support",
    "gate_null_verdict",
]

#: Reader identity.  A consumer that stores a verdict must store this string with it.
#: v2 (2026-12-14, acoustics finding): a detector that reports ``proves_absence = False`` (every
#: installed detector does) used to make a supported PASS unreachable.  v2 reports a **coverage-
#: qualified** PASS when every required direction carries enough finite, distinct in-band samples
#: and the detector saw no dip; the detector's own ``proves_absence`` is recorded, never upgraded.
#: v1 semantics (PASS only with ``proves_absence is True``) stay addressable via ``policy="v1"`` so
#: an old report cannot be re-read under a different rule.
GATE_ID = "installed_support_gate_v2"
GATE_ID_V1 = "installed_support_gate_v1"
POLICIES = ("v1", "v2")

SUPPORTED, SPARSE, UNSUPPORTED = "SUPPORTED", "SPARSE", "UNSUPPORTED"
PASS, FAIL, INSUFFICIENT_SUPPORT, NOT_APPLICABLE = (
    "PASS", "FAIL", "INSUFFICIENT_SUPPORT", "NOT_APPLICABLE")
VERDICTS = (PASS, FAIL, INSUFFICIENT_SUPPORT, NOT_APPLICABLE)

#: Minimum count of finite, distinct in-band samples a required direction must carry before a
#: "no dip found" reading in that direction means anything.  This is a *coverage* requirement for
#: the claim, deliberately small: one sample cannot show a null's shape, two cannot show it is not
#: a single outlier, three in a half-octave band is the smallest span that can resolve a dip edge.
MIN_SAMPLES_PER_DIRECTION = 3

#: Minimum number of distinct sample values in a direction.  A repeated identical value is one
#: measurement presented several times, not repeated evidence.
MIN_DISTINCT_PER_DIRECTION = 2


def _band_mask(freqs: np.ndarray, fc: float, overlap_oct: float) -> np.ndarray:
    return (freqs >= fc * 2.0 ** -overlap_oct) & (freqs <= fc * 2.0 ** overlap_oct)


def angular_support(case_dir=None, *, fc: float, directions: Sequence[str] | None = None,
                    freqs_hz: Iterable[float] | None = None, values: np.ndarray | None = None,
                    overlap_oct: float = 1.0,
                    direction_names: Sequence[str] | None = None,
                    band_hz: Sequence[float] | None = None) -> dict:
    """Count finite, distinct in-band samples per required direction for one crossover band.

    The caller supplies the **actual filtered complex combined response** for one crossover
    setting: ``freqs_hz`` (1-D) and ``values`` ``(nf, n_directions)``.  Complex pressure is
    converted to the SYS-18 dB scale ``20 log10(max(|p|/2e-5, 1e-30))``; a real array is already
    on that dB scale.  There is no "stored total field" to fall back on: a branch-only installed
    case has no combined response until a crossover is applied, so omitting ``values`` is refused.

    ``direction_names`` labels the columns (for example ``on_axis``, ``v-20``); ``directions``
    (default: every column) names the directions that must carry support.  A requested direction
    absent from the columns is reported ``UNSUPPORTED``, never satisfied.  ``band_hz`` is the
    detector's own inclusive frequency window; omitted, the band is ``fc * 2**+-overlap_oct``.
    """
    if values is None or freqs_hz is None:
        raise ValueError(
            "angular_support needs the filtered complex combined response (freqs_hz + values) "
            "for this crossover setting; a stored installed case carries branch fields only")
    freqs = np.asarray(freqs_hz, float)
    vals = np.asarray(values)
    if freqs.ndim != 1 or freqs.size == 0:
        raise ValueError("freqs_hz must be a non-empty 1-D frequency vector")
    if vals.ndim != 2 or vals.shape[0] != freqs.size:
        raise ValueError(f"values must be (nf, n_directions), got {vals.shape} for {freqs.size} freqs")
    if np.iscomplexobj(vals):
        vals = 20.0 * np.log10(np.maximum(np.abs(vals) / 2.0e-5, 1.0e-30))
    if direction_names is not None:
        if len(direction_names) != vals.shape[1]:
            raise ValueError("direction_names length does not match the values columns")
        names = {str(name): i for i, name in enumerate(direction_names)}
    else:
        names = {f"dir{i}": i for i in range(vals.shape[1])}
    wanted = [str(d) for d in directions] if directions is not None else list(names)
    if band_hz is not None:
        lo, hi = float(band_hz[0]), float(band_hz[1])
        mask = (freqs >= lo) & (freqs <= hi)
    else:
        lo, hi = float(fc * 2.0 ** -float(overlap_oct)), float(fc * 2.0 ** float(overlap_oct))
        mask = _band_mask(freqs, float(fc), float(overlap_oct))
    counted = _count(mask, vals, {k: names[k] for k in wanted if k in names},
                     missing=[k for k in wanted if k not in names])
    return {"gate_id": GATE_ID, "fc_hz": float(fc), "band_hz": [lo, hi], **counted}


def _count(mask: np.ndarray, values: np.ndarray, index: Mapping[str, int],
           *, missing: Sequence[str]) -> dict:
    per: dict[str, Any] = {}
    for name, j in index.items():
        column = np.asarray(values[mask, j])
        finite = column[np.isfinite(column)]
        distinct = int(np.unique(np.round(finite, 12)).size) if finite.size else 0
        if finite.size == 0:
            status = UNSUPPORTED
        elif finite.size < MIN_SAMPLES_PER_DIRECTION or distinct < MIN_DISTINCT_PER_DIRECTION:
            status = SPARSE
        else:
            status = SUPPORTED
        per[name] = {"status": status, "n_finite": int(finite.size), "n_distinct": distinct}
    for name in missing:
        per[name] = {"status": UNSUPPORTED, "n_finite": 0, "n_distinct": 0,
                     "reason": "direction absent from the stored curves"}
    worst = UNSUPPORTED if any(v["status"] == UNSUPPORTED for v in per.values()) \
        else SPARSE if any(v["status"] == SPARSE for v in per.values()) else SUPPORTED
    return {"overall": worst, "directions": per,
            "thresholds": {"min_samples": MIN_SAMPLES_PER_DIRECTION,
                           "min_distinct": MIN_DISTINCT_PER_DIRECTION}}


def gate_null_verdict(detector: Mapping[str, Any], support: Mapping[str, Any] | None,
                      *, policy: str = "v2") -> dict:
    """Upgrade a detector reading into an *eligibility* verdict; never upgrades evidence.

    ``detector`` is the existing detector's own dict (``score.flag_off_axis_cancellation`` or the
    crossover-study null detector): only its ``status`` is read to preserve a failure, and its
    ``proves_absence`` is recorded verbatim.

    ``policy='v2'`` (default): a detector PASS is reported as PASS only when every required
    direction carries enough finite, distinct in-band samples.  The PASS is labelled a
    *coverage-qualified* reading: no dip was detected inside the sampled band and directions, which
    is what the detector measured; it is not a proof about unsampled directions.  This is the
    installed evaluator's rule (readiness plan §2: "disallow unsupported PASS").

    ``policy='v1'``: additionally requires the detector itself to declare ``proves_absence=True``.
    No installed detector does, so v1 can never report a PASS; it is kept only to re-read an old
    report under the rule it was written with.
    """
    if policy not in POLICIES:
        raise ValueError(f"unknown support-gate policy {policy!r}; choose from {POLICIES}")
    gate_id = GATE_ID if policy == "v2" else GATE_ID_V1
    status_text = str(detector.get("status", ""))
    raw = status_text.strip().upper()
    proves_absence = detector.get("proves_absence")
    # The real SYS-18 detector reports "FAIL: vertical/oblique null": a detected failure must be
    # preserved whatever its exact wording, never downgraded to NOT_APPLICABLE.
    if raw.startswith("FAIL"):
        state = FAIL
    elif raw == PASS:
        state = PASS
    else:
        state = None
    if state is None:
        return {"gate_id": gate_id, "policy": policy, "verdict": NOT_APPLICABLE,
                "detector_status": status_text or None,
                "reason": "the detector did not return a PASS/FAIL reading"}
    if state == FAIL:
        return {"gate_id": gate_id, "policy": policy, "verdict": FAIL,
                "detector_status": status_text,
                "detector_proves_absence": proves_absence,
                "reason": "a detected null is preserved regardless of support"}
    if support is None:
        return {"gate_id": gate_id, "policy": policy, "verdict": INSUFFICIENT_SUPPORT,
                "detector_status": status_text,
                "detector_proves_absence": proves_absence,
                "reason": "no angular support evidence was supplied; a PASS cannot be read as "
                          "proves-absence"}
    overall = support.get("overall")
    if overall != SUPPORTED:
        missing = sorted(k for k, v in (support.get("directions") or {}).items()
                         if v.get("status") != SUPPORTED)
        return {"gate_id": gate_id, "policy": policy, "verdict": INSUFFICIENT_SUPPORT,
                "detector_status": status_text,
                "detector_proves_absence": proves_absence, "support": overall,
                "unsupported_directions": missing,
                "reason": "the detector saw no dip, but the required directions do not all carry "
                          "enough finite, distinct in-band samples to show its absence"}
    if policy == "v1" and proves_absence is not True:
        return {"gate_id": gate_id, "policy": policy, "verdict": INSUFFICIENT_SUPPORT,
                "detector_status": status_text,
                "detector_proves_absence": proves_absence, "support": overall,
                "reason": "the detector did not report proves_absence; support alone does not "
                          "manufacture it"}
    claim = ("no dip was detected in the covered band and required directions; a coverage-qualified "
             "reading, not a proof about unsampled directions")
    return {"gate_id": gate_id, "policy": policy, "verdict": PASS,
            "detector_status": status_text,
            "detector_proves_absence": proves_absence, "support": overall,
            "claim": claim,
            "reason": "a dip was measured for within covered support and none was detected"}
