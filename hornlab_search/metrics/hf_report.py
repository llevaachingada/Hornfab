"""HF report ``hf_report_v1`` (HF18K §4.3): pure, report-only, no solver.

For each plane p in {H, V} it measures the stacked HF cuts with the EXISTING
``metrics.home_measurement`` kernel (first connected -6 dB width, log-frequency
trapezoid weights).  No beamwidth definition is added here.

    m_p        = the legacy (<= 8 kHz) W1 mean under ``HOME_POLICY_V1``
    dev_i      = w_i - m_p                     for a valid bin
    dev_i      = max(0, L_i - m_p)             for a censored bin (lower bound L_i)
    hf_rms_p   = sqrt(sum(w_i * dev_i**2) / sum(w_i))   over the usable bins

A missing value is never zero: an unmeasured plane is a status, and every absent number
is ``None`` with a reason.  ``compute`` is pure and never raises on a valid response.

Seam deltas (A@8000 vs legacy@8000, B@12699.21 vs A@12699.21) are REPORTED here.  Their
pass/fail uses the caller's existing ``SEAM_MAX_*`` policy in ``search.evaluate``; this
module neither imports nor duplicates that threshold, and never invents one.

Status taxonomy (HF18K §4.3, exported for callers that add solve/mesh outcomes):

    hf_ok | hf_band_refused_dof | hf_band_refused_mesh | hf_mesh_failed |
    hf_solve_failed | hf_seam_fail | hf_plane_unmeasured | hf_not_evaluated

``compute`` itself can only observe ``hf_ok``, ``hf_band_refused_dof`` (a response above
the profile's DOF guard), ``hf_plane_unmeasured`` and ``hf_not_evaluated``; the other
four belong to the caller, which knows about a mesh/solve failure or a seam pass/fail.
:func:`worst_status` ranks a mixed list without changing any threshold.  Material HF
failure (Gate G-B) is reported as a flag: either plane collapses, either ``hf_rms``
exceeds 6 deg, or a plane is unmeasured.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from ..constants import C_AIR
from . import home_measurement as hm
from .di import di_from_balloon
from ..search.hf_profiles import (HF_BAND_HI_HZ, HF_BAND_LO_HZ, HFBand, HFProfile,
                                  hf_bands)

__all__ = [
    "REPORT_ID", "CUTON_COEFFICIENT_01", "HF_RMS_LIMIT_DEG", "COLLAPSE_MARGIN_DEG",
    "HF_STATUS_OK", "HF_STATUS_BAND_REFUSED_DOF", "HF_STATUS_BAND_REFUSED_MESH",
    "HF_STATUS_MESH_FAILED", "HF_STATUS_SOLVE_FAILED", "HF_STATUS_SEAM_FAIL",
    "HF_STATUS_PLANE_UNMEASURED", "HF_STATUS_NOT_EVALUATED", "HF_STATUSES",
    "hf_plane_policy", "compute", "worst_status",
]

#: Schema identity stored on every report and in run provenance (HF18K §4.5).
REPORT_ID = "hf_report_v1"

#: The (0,1) throat cut-on coefficient pinned literally by HF18K §4.3:
#: f_c = 3.8317 * c / (2 pi R).  3.8317 is the first positive root of J1; it is NOT
#: the repo's 1.8412 first non-axisymmetric (TE11) duct mode, which is a different mode.
CUTON_COEFFICIENT_01 = 3.8317

#: Material HF failure bars (HF18K §4.3).
HF_RMS_LIMIT_DEG = 6.0
COLLAPSE_MARGIN_DEG = 10.0

HF_STATUS_OK = "hf_ok"
HF_STATUS_BAND_REFUSED_DOF = "hf_band_refused_dof"
HF_STATUS_BAND_REFUSED_MESH = "hf_band_refused_mesh"
HF_STATUS_MESH_FAILED = "hf_mesh_failed"
HF_STATUS_SOLVE_FAILED = "hf_solve_failed"
HF_STATUS_SEAM_FAIL = "hf_seam_fail"
HF_STATUS_PLANE_UNMEASURED = "hf_plane_unmeasured"
HF_STATUS_NOT_EVALUATED = "hf_not_evaluated"
HF_STATUSES = (HF_STATUS_OK, HF_STATUS_BAND_REFUSED_DOF, HF_STATUS_BAND_REFUSED_MESH,
               HF_STATUS_MESH_FAILED, HF_STATUS_SOLVE_FAILED, HF_STATUS_SEAM_FAIL,
               HF_STATUS_PLANE_UNMEASURED, HF_STATUS_NOT_EVALUATED)

#: Reporting rank only (never a score): a later status is worse.
_STATUS_RANK = {
    HF_STATUS_OK: 0,
    HF_STATUS_SEAM_FAIL: 1,
    HF_STATUS_PLANE_UNMEASURED: 2,
    HF_STATUS_NOT_EVALUATED: 3,
    HF_STATUS_BAND_REFUSED_DOF: 4,
    HF_STATUS_BAND_REFUSED_MESH: 5,
    HF_STATUS_MESH_FAILED: 6,
    HF_STATUS_SOLVE_FAILED: 7,
}

_FREQ_RTOL = 1e-9
_DEDUP_RTOL = 1e-9


def worst_status(statuses) -> str:
    """The worst status in ``statuses`` under the reporting rank; unknown -> ValueError."""
    worst = HF_STATUS_OK
    for status in statuses:
        if status not in _STATUS_RANK:
            raise ValueError(f"worst_status: unknown HF status {status!r}")
        if _STATUS_RANK[status] > _STATUS_RANK[worst]:
            worst = status
    return worst


def hf_plane_policy(plane: str) -> hm.PlanePolicy:
    """The pinned HF plane policy: H 75-85 deg, V 45-55 deg, band 8000-17959.39 Hz."""
    if plane == "h":
        return hm.PlanePolicy(HF_BAND_LO_HZ, HF_BAND_HI_HZ, 75.0, 85.0)
    if plane == "v":
        return hm.PlanePolicy(HF_BAND_LO_HZ, HF_BAND_HI_HZ, 45.0, 55.0)
    raise ValueError(f"hf_plane_policy: plane must be 'h' or 'v', got {plane!r}")


# ------------------------------------------------------------------ input shaping

def _is_response(obj: Any) -> bool:
    if obj is None:
        return False
    return all(hasattr(obj, name) for name in
               ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db"))


def _finite_or_none(value) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _band_entries(hf_resp, bands: tuple[HFBand, ...]):
    """``[(band, response|None)]`` over ``bands`` plus a stack-form note.

    Accepted forms:
    * mapping ``{band_name: response}`` -- matched by profile band name;
    * a sequence of responses or ``(band_name, response)`` pairs, in profile band order;
    * one response-like object already stacked over the whole HF band.
    """
    names = [b.name for b in bands]
    if hf_resp is None:
        return [(b, None) for b in bands], "absent", {}
    if _is_response(hf_resp):
        # One response already stacked over the whole HF band: it covers every band, but
        # it carries no per-band provenance.  ``_stack_bands`` consumes it ONCE.
        return [(b, hf_resp) for b in bands], "single", {
            "single_stack": "per-band DOF and wall time are unavailable on a stacked response"}
    if isinstance(hf_resp, Mapping):
        entries = []
        notes = {"ignored_band_keys": sorted(str(k) for k in hf_resp if str(k) not in names)}
        for band in bands:
            value = hf_resp.get(band.name)
            if value is not None and not _is_response(value):
                raise ValueError(f"hf_report: mapping value for band {band.name!r} is not "
                                 f"a response-like object")
            entries.append((band, value))
        return entries, "mapping", notes
    if isinstance(hf_resp, Sequence) and not isinstance(hf_resp, (str, bytes, bytearray)):
        items = list(hf_resp)
        if not items:
            return [(b, None) for b in bands], "absent", {}
        if all(isinstance(item, (tuple, list)) and len(item) == 2 for item in items):
            by_name = {str(item[0]): item[1] for item in items}
            for key, value in by_name.items():
                if value is not None and not _is_response(value):
                    raise ValueError(f"hf_report: sequence value for band {key!r} is not a "
                                     f"response-like object")
            notes = {"ignored_band_keys": sorted(k for k in by_name if k not in names)}
            return [(b, by_name.get(b.name)) for b in bands], "sequence_named", notes
        if len(items) != len(bands):
            raise ValueError(
                f"hf_report: unnamed sequence has {len(items)} response(s) for "
                f"{len(bands)} profile band(s) {names}")
        for i, value in enumerate(items):
            if value is not None and not _is_response(value):
                raise ValueError(f"hf_report: sequence item {i} is not a response-like object")
        return list(zip(bands, items)), "sequence", {}
    raise TypeError(
        "hf_report: hf_resp must be a response, a mapping band_name -> response, or a "
        f"sequence of responses/pairs; got {type(hf_resp).__name__}")


def _same_freq(a: float, b: float, rtol: float = _FREQ_RTOL) -> bool:
    return abs(float(a) - float(b)) <= rtol * max(1.0, abs(float(a)), abs(float(b)))


def _stack_bands(entries) -> dict:
    """Concatenate band responses into one ascending cut stack, dropping seam duplicates.

    A duplicate frequency (the A/B seam 12699.21 Hz) is kept from the EARLIER band and
    recorded in ``dedup``; silently averaging or perturbing it would invent a sample.
    """
    freqs: list[float] = []
    rows_h: list[np.ndarray] = []
    rows_v: list[np.ndarray] = []
    rows_bal: list[np.ndarray] = []
    axis_h = axis_v = None
    dedup: list[dict] = []
    dirs = None
    balloons_ok = True
    have_any = False
    for band, resp in entries:
        if resp is None:
            continue
        have_any = True
        f = np.asarray(resp.freqs_hz, dtype=float)
        h = np.asarray(resp.spl_h_db, dtype=float)
        v = np.asarray(resp.spl_v_db, dtype=float)
        ah = np.asarray(resp.h_angles_deg, dtype=float)
        av = np.asarray(resp.v_angles_deg, dtype=float)
        if f.ndim != 1 or f.size == 0:
            raise ValueError(f"hf_report: band {band.name!r} has no frequencies")
        if h.shape != (f.size, ah.size) or v.shape != (f.size, av.size):
            raise ValueError(f"hf_report: band {band.name!r} cut shapes do not match its grid")
        if axis_h is None:
            axis_h, axis_v = ah, av
        elif not (np.array_equal(ah, axis_h) and np.array_equal(av, axis_v)):
            raise ValueError(
                f"hf_report: band {band.name!r} observation grid differs from band "
                f"{entries[0][0].name!r}")

        bal_rows = None
        bal = getattr(resp, "spl_balloon_db", None)
        bdirs = getattr(resp, "balloon_dirs", None)
        if bal is None or bdirs is None:
            balloons_ok = False
        else:
            bal_a = np.asarray(bal, dtype=float)
            bdirs_a = np.asarray(bdirs, dtype=float)
            if bal_a.ndim != 2 or bal_a.shape[0] != f.size:
                balloons_ok = False
            elif dirs is None:
                dirs = bdirs_a
                bal_rows = bal_a
            elif np.array_equal(bdirs_a, dirs):
                bal_rows = bal_a
            else:
                balloons_ok = False

        for i, hz in enumerate(f):
            hz = float(hz)
            if freqs and _same_freq(hz, freqs[-1], _DEDUP_RTOL):
                dedup.append({"hz": freqs[-1], "kept_band": _band_name_at(entries, freqs[-1]),
                              "dropped_band": band.name})
                continue
            if freqs and hz < freqs[-1]:
                raise ValueError(
                    f"hf_report: band {band.name!r} frequency {hz:g} Hz is below the "
                    f"previous stack sample {freqs[-1]:g} Hz")
            freqs.append(hz)
            rows_h.append(h[i])
            rows_v.append(v[i])
            if bal_rows is not None:
                rows_bal.append(bal_rows[i])
    if not have_any:
        return {"freqs_hz": np.empty(0), "h": np.empty((0, 0)), "v": np.empty((0, 0)),
                "angles_h_deg": None, "angles_v_deg": None, "balloon": None,
                "balloon_dirs": None, "dedup": []}
    balloon = None
    if balloons_ok and len(rows_bal) == len(freqs):
        balloon = np.asarray(rows_bal, dtype=float)
    return {
        "freqs_hz": np.asarray(freqs, dtype=float),
        "h": np.asarray(rows_h, dtype=float),
        "v": np.asarray(rows_v, dtype=float),
        "angles_h_deg": axis_h,
        "angles_v_deg": axis_v,
        "balloon": balloon,
        "balloon_dirs": dirs if balloon is not None else None,
        "dedup": dedup,
    }


def _band_name_at(entries, hz: float) -> str | None:
    for band, resp in entries:
        if resp is None:
            continue
        for f in np.asarray(resp.freqs_hz, dtype=float):
            if _same_freq(float(f), float(hz), _DEDUP_RTOL):
                return band.name
    return None


# ------------------------------------------------------------------ plane statistics

def _plane_stats(pm: hm.PlaneMeasurement, mean_low: float | None) -> dict:
    """Deviations/RMS/collapse from an existing ``measure_plane`` record."""
    bins: list[dict] = []
    usable: list[tuple[float, float]] = []          # (weight, dev)
    valid_widths: list[float] = []
    for i, hz in enumerate(pm.bin_freqs_hz):
        width = pm.bin_widths_deg[i] if i < len(pm.bin_widths_deg) else None
        status = pm.bin_statuses[i] if i < len(pm.bin_statuses) else hm.STATUS_FAILED
        lower = pm.bin_lower_bounds_deg[i] if i < len(pm.bin_lower_bounds_deg) else None
        weight = _finite_or_none(pm.bin_weights[i]) if i < len(pm.bin_weights) else None
        dev = None
        kind = "excluded"
        if mean_low is not None and status == hm.STATUS_VALID and _finite_or_none(width) is not None:
            dev = float(width) - float(mean_low)
            kind = "valid"
            valid_widths.append(float(width))
        elif mean_low is not None and status == hm.STATUS_CENSORED \
                and _finite_or_none(lower) is not None:
            dev = max(0.0, float(lower) - float(mean_low))
            kind = "censored_lower_bound"
        if dev is not None and weight is not None and weight > 0.0:
            usable.append((weight, dev))
        bins.append({
            "hz": float(hz),
            "width_deg": None if width is None else float(width),
            "status": str(status),
            "lower_bound_deg": None if lower is None else float(lower),
            "dev_deg": dev,
            "kind": kind,
        })

    weight_sum = sum(w for w, _ in usable)
    rms = None
    if usable and weight_sum > 0.0:
        rms = math.sqrt(sum(w * d * d for w, d in usable) / weight_sum)
    max_abs = None
    max_abs_hz = None
    for b in bins:
        if b["dev_deg"] is None:
            continue
        if max_abs is None or abs(b["dev_deg"]) > max_abs:
            max_abs = abs(b["dev_deg"])
            max_abs_hz = b["hz"]

    collapse = None
    if mean_low is not None and valid_widths:
        collapse = any(w < float(pm.angle_lo_deg) - COLLAPSE_MARGIN_DEG for w in valid_widths)

    n_valid = sum(1 for b in bins if b["kind"] == "valid")
    n_censored = sum(1 for b in bins if b["kind"] == "censored_lower_bound")
    n_excluded = sum(1 for b in bins if b["kind"] == "excluded")
    status = HF_STATUS_OK
    reason = ""
    if not usable:
        status = HF_STATUS_PLANE_UNMEASURED
        reasons = []
        if mean_low is None:
            reasons.append("legacy low-band W1 mean is unavailable; HF deviation is undefined")
        if pm.reason:
            reasons.append(pm.reason)
        reason = "; ".join(dict.fromkeys(reasons)) or \
            "no usable HF bin (valid width or censored lower bound)"
    return {
        "status": status,
        "reason": reason,
        "mean_low_deg": None if mean_low is None else float(mean_low),
        "rms_deg": rms,
        "min_width_deg": min(valid_widths) if valid_widths else None,
        "max_abs_dev_deg": max_abs,
        "max_abs_dev_hz": max_abs_hz,
        "collapse": collapse,
        "island_count": int(pm.island_count),
        "multilobe": bool(pm.multilobe),
        "n_valid_bins": int(n_valid),
        "n_censored_bins_used": int(n_censored),
        "n_excluded_bins": int(n_excluded),
        "bins": bins,
    }


def _measure(plane: str, freqs, angles, spl) -> hm.PlaneMeasurement:
    try:
        return hm.measure_plane(freqs, angles, spl, hf_plane_policy(plane), plane=plane)
    except (TypeError, ValueError) as exc:
        return hm._failed_plane(plane, hf_plane_policy(plane), hm.STATUS_FAILED,
                                f"measure_plane raised: {exc}")


def _bin_width_at(pm: hm.PlaneMeasurement, hz: float) -> tuple[float | None, str]:
    for i, f in enumerate(pm.bin_freqs_hz):
        if _same_freq(float(f), float(hz)):
            if pm.bin_statuses[i] == hm.STATUS_VALID:
                return _finite_or_none(pm.bin_widths_deg[i]), "ok"
            return None, f"bin is {pm.bin_statuses[i]}"
    return None, "frequency absent from the measured bin grid"


def _seam_low(legacy: hm.HomeMeasurement | None, stack_pm_h, stack_pm_v) -> dict:
    out = {"hz": HF_BAND_LO_HZ, "status": "not_assessable", "reason": "",
           "delta_h_deg": None, "delta_v_deg": None}
    if legacy is None:
        out["reason"] = "legacy response is absent"
        return out
    if legacy.h.status != hm.STATUS_VALID or legacy.v.status != hm.STATUS_VALID:
        out["reason"] = (f"legacy W1 is not valid (h={legacy.h.status}, v={legacy.v.status}); "
                         "low-band means are unavailable")
        return out
    reasons = []
    deltas = {}
    for plane, legacy_pm, stack_pm in (("h", legacy.h, stack_pm_h), ("v", legacy.v, stack_pm_v)):
        low, why_low = _bin_width_at(legacy_pm, HF_BAND_LO_HZ)
        high, why_high = _bin_width_at(stack_pm, HF_BAND_LO_HZ)
        if low is None:
            reasons.append(f"{plane}: legacy bin at 8000 Hz {why_low}")
        if high is None:
            reasons.append(f"{plane}: HF bin at 8000 Hz {why_high}")
        if low is not None and high is not None:
            deltas[f"delta_{plane}_deg"] = float(high - low)
    out.update(deltas)
    if len(deltas) == 2:
        out["status"] = "assessable"
    else:
        out["reason"] = "; ".join(reasons) or "a required 8000 Hz bin is missing"
    return out


def _seam_ab(entries, band_a: HFBand | None, band_b: HFBand | None,
             *, single: bool = False) -> dict:
    hz = band_b.freqs_hz[0] if band_b is not None and band_b.freqs_hz else None
    out = {"hz": hz, "status": "not_assessable", "reason": "",
           "delta_h_deg": None, "delta_v_deg": None}
    if single:
        out["reason"] = "stacked response holds one sample at the seam; A/B is not separable"
        return out
    if band_a is None or band_b is None:
        out["reason"] = "A/B band structure is not available (single stacked response)"
        return out
    if hz is None:
        out["reason"] = "band B has no literal seam frequency"
        return out
    by_name = {band.name: resp for band, resp in entries}
    resp_a, resp_b = by_name.get(band_a.name), by_name.get(band_b.name)
    if resp_a is None or resp_b is None:
        out["reason"] = "band A or band B response is absent"
        return out
    reasons = []
    deltas = {}
    for plane, spl_a, spl_b, angles_a, angles_b in (
            ("h", "spl_h_db", "spl_h_db", "h_angles_deg", "h_angles_deg"),
            ("v", "spl_v_db", "spl_v_db", "v_angles_deg", "v_angles_deg")):
        try:
            pol = hm.PlanePolicy(float(band_a.freqs_hz[0]), float(band_a.freqs_hz[-1]),
                                 hf_plane_policy(plane).angle_lo_deg,
                                 hf_plane_policy(plane).angle_hi_deg)
            pma = hm.measure_plane(getattr(resp_a, "freqs_hz"), getattr(resp_a, angles_a),
                                   getattr(resp_a, spl_a), pol, plane=plane)
            pol_b = hm.PlanePolicy(float(band_b.freqs_hz[0]), float(band_b.freqs_hz[-1]),
                                   hf_plane_policy(plane).angle_lo_deg,
                                   hf_plane_policy(plane).angle_hi_deg)
            pmb = hm.measure_plane(getattr(resp_b, "freqs_hz"), getattr(resp_b, angles_b),
                                   getattr(resp_b, spl_b), pol_b, plane=plane)
        except (TypeError, ValueError) as exc:
            reasons.append(f"{plane}: {exc}")
            continue
        wa, why_a = _bin_width_at(pma, float(hz))
        wb, why_b = _bin_width_at(pmb, float(hz))
        if wa is None:
            reasons.append(f"{plane}: band A bin {why_a}")
        if wb is None:
            reasons.append(f"{plane}: band B bin {why_b}")
        if wa is not None and wb is not None:
            deltas[f"delta_{plane}_deg"] = float(wb - wa)
    out.update(deltas)
    if len(deltas) == 2:
        out["status"] = "assessable"
    else:
        out["reason"] = "; ".join(reasons) or "a required seam bin is missing"
    return out


# ------------------------------------------------------------------ public entry

def compute(legacy_resp, hf_resp, profile: HFProfile, *,
            throat_radius_m: float | None = None) -> dict:
    """Build the ``hf_report_v1`` dict.  Pure; never raises on a valid response.

    ``throat_radius_m`` is the design's throat radius for ``above_cuton_frac``
    (HF18K §4.3); when omitted it is read from an additive
    ``meta["throat_radius_m"]`` on the legacy or an HF response.  Without it the
    fraction is ``None`` with a reason, never a fabricated number.
    """
    if not isinstance(profile, HFProfile):
        raise TypeError("hf_report.compute: HFProfile required")
    bands = hf_bands(profile)
    entries, form, notes = _band_entries(hf_resp, bands)
    notes = dict(notes or {})

    report: dict = {
        "report_id": REPORT_ID,
        "profile_id": profile.profile_id,
        "dof_max": int(profile.dof_max),
        "observation_overrides": dict(profile.observation_overrides),
        "hf_band_lo_hz": float(HF_BAND_LO_HZ),
        "hf_band_hi_hz": float(HF_BAND_HI_HZ),
        "rms_limit_deg": float(HF_RMS_LIMIT_DEG),
        "collapse_margin_deg": float(COLLAPSE_MARGIN_DEG),
        "form": form,
        "notes": notes,
        "status": HF_STATUS_OK,
        "status_reason": "",
        "reason": "",
        "material_failure": False,
        "material_failure_reasons": [],
        "planes": {},
        "bands": [],
        "di_source": "not_assessable",
        "di_db": [],
        "on_axis_rel_8k_db": [],
        "seam": {"low": None, "ab": None},
        "stack": {"freqs_hz": [], "n_samples": 0, "dedup": [], "ignored_above_hz": []},
        "above_cuton_hz": None,
        "above_cuton_frac": None,
        "above_cuton_status": "not_assessable",
        "above_cuton_source": "missing",
        "source_model": "",
    }

    # ---- per-band provenance and the DOF guard
    by_name = {band.name: resp for band, resp in entries}
    dof_refused = []
    for band in bands:
        resp = by_name.get(band.name)
        if resp is None:
            report["bands"].append({
                "name": band.name, "freqs_hz": list(band.freqs_hz or ()),
                "f_max_hz": float(band.f_max_hz), "epw": float(band.epw),
                "n_dof": None, "wall_s": None, "source_model": "",
                "status": HF_STATUS_NOT_EVALUATED, "reason": "no HF response for this band",
                "freqs_match_profile": None,
            })
            continue
        if form == "single":
            # A stacked response covers every band but has no per-band provenance; do not
            # copy its (max) DOF onto each band as if it were that band's mesh.
            report["bands"].append({
                "name": band.name, "freqs_hz": list(band.freqs_hz or ()),
                "f_max_hz": float(band.f_max_hz), "epw": float(band.epw),
                "n_dof": None, "wall_s": None,
                "source_model": str(getattr(resp, "backend", "") or ""),
                "status": HF_STATUS_OK,
                "reason": "stacked response; per-band provenance unavailable",
                "freqs_match_profile": None,
            })
            if not report["source_model"]:
                report["source_model"] = str(getattr(resp, "backend", "") or "")
            continue
        actual = np.asarray(resp.freqs_hz, dtype=float)
        expected = np.asarray(band.freqs_hz, dtype=float)
        match = bool(actual.size == expected.size
                     and np.allclose(actual, expected, rtol=_FREQ_RTOL, atol=1e-9))
        n_dof = getattr(resp, "n_dof", None)
        try:
            n_dof = None if n_dof is None else int(n_dof)
        except (TypeError, ValueError):
            n_dof = None
        meta = getattr(resp, "meta", None)
        wall = _finite_or_none(meta.get("solve_seconds")) if isinstance(meta, Mapping) else None
        status, reason = HF_STATUS_OK, ""
        if n_dof is not None and n_dof > int(profile.dof_max):
            status = HF_STATUS_BAND_REFUSED_DOF
            reason = (f"n_dof {n_dof} exceeds the profile dof_max {int(profile.dof_max)}; "
                      "this band must not have been solved")
            dof_refused.append(band.name)
        elif not match:
            status = HF_STATUS_NOT_EVALUATED
            reason = (f"response frequencies {actual.tolist()} do not match the profile "
                      f"band {expected.tolist()}; this is not the requested profile's solve")
        report["bands"].append({
            "name": band.name, "freqs_hz": [float(f) for f in actual],
            "f_max_hz": float(band.f_max_hz), "epw": float(band.epw),
            "n_dof": n_dof, "wall_s": wall,
            "source_model": str(getattr(resp, "backend", "") or ""),
            "status": status, "reason": reason, "freqs_match_profile": match,
        })
        if not report["source_model"]:
            report["source_model"] = str(getattr(resp, "backend", "") or "")

    # ---- stack
    try:
        stack = _stack_bands(entries[:1] if form == "single" and entries else entries)
    except (TypeError, ValueError) as exc:
        report["status"] = HF_STATUS_NOT_EVALUATED
        report["status_reason"] = f"stack failed: {exc}"
        report["reason"] = report["status_reason"]
        for plane in ("h", "v"):
            report["planes"][plane] = _plane_stats(
                hm._failed_plane(plane, hf_plane_policy(plane), hm.STATUS_FAILED,
                                 report["status_reason"]), None)
            report["planes"][plane]["reason"] = report["status_reason"]
        report["seam"]["low"] = _seam_low(None, None, None)
        report["seam"]["ab"] = _seam_ab(entries, bands[0] if bands else None,
                                        bands[1] if len(bands) > 1 else None,
                                        single=form == "single")
        return report

    freqs = stack["freqs_hz"]
    in_report = [i for i, f in enumerate(freqs)
                 if HF_BAND_LO_HZ * (1.0 - 1e-9) <= f <= HF_BAND_HI_HZ * (1.0 + 1e-9)]
    report["stack"] = {
        "freqs_hz": [float(freqs[i]) for i in in_report],
        "n_samples": int(len(in_report)),
        "dedup": stack["dedup"],
        "ignored_above_hz": [float(f) for i, f in enumerate(freqs) if i not in in_report],
    }

    # ---- legacy low-band means (HOME_POLICY_V1)
    legacy = None
    legacy_note = ""
    if legacy_resp is None:
        legacy_note = "legacy response is absent"
    elif not _is_response(legacy_resp):
        legacy_note = "legacy response is not a response-like object"
    else:
        try:
            legacy = hm.measure_home(
                h_freqs_hz=legacy_resp.freqs_hz, h_angles_deg=legacy_resp.h_angles_deg,
                h_spl_db=legacy_resp.spl_h_db,
                v_freqs_hz=legacy_resp.freqs_hz, v_angles_deg=legacy_resp.v_angles_deg,
                v_spl_db=legacy_resp.spl_v_db, policy=hm.HOME_POLICY_V1)
        except (TypeError, ValueError) as exc:
            legacy_note = f"legacy W1 measurement failed: {exc}"

    means: dict[str, float | None] = {"h": None, "v": None}
    if legacy is not None:
        if legacy.h.status == hm.STATUS_VALID:
            means["h"] = _finite_or_none(legacy.h.mean.value)
        if legacy.v.status == hm.STATUS_VALID:
            means["v"] = _finite_or_none(legacy.v.mean.value)
    if legacy_note:
        report["notes"]["legacy"] = legacy_note

    # ---- plane measurements over the stacked HF cuts
    stack_pm = {}
    for plane, key, angles_key in (("h", "h", "angles_h_deg"), ("v", "v", "angles_v_deg")):
        if freqs.size == 0:
            pm = hm._failed_plane(plane, hf_plane_policy(plane), hm.STATUS_MISSING,
                                  "no HF response")
        else:
            pm = _measure(plane, freqs, stack[angles_key], stack[key])
        stack_pm[plane] = pm
        stats = _plane_stats(pm, means[plane])
        if means[plane] is None and legacy_note:
            stats["reason"] = (stats["reason"] + "; " if stats["reason"] else "") + legacy_note
        report["planes"][plane] = stats

    # ---- per-frequency DI from the balloon and on-axis level relative to 8 kHz
    balloon = stack["balloon"]
    balloon_requested = profile.observation_overrides.get("balloon_points") is not None
    axis_h = stack["angles_h_deg"]
    axis_idx = None
    if axis_h is not None and len(axis_h):
        axis_idx = int(np.argmin(np.abs(np.asarray(axis_h, dtype=float))))
        if abs(float(axis_h[axis_idx])) > 1e-9:
            axis_idx = None
    if freqs.size == 0:
        di_status, di_reason = "not_assessable", "no HF response"
    elif axis_idx is None:
        di_status, di_reason = "not_assessable", "no exact 0-degree on-axis sample"
    elif balloon is None:
        di_status = "not_requested" if balloon_requested else "not_assessable"
        di_reason = ("profile observation_overrides sets balloon_points"
                     if balloon_requested else "a band response has no balloon")
    elif not np.all(np.isfinite(balloon)):
        di_status, di_reason = "not_assessable", "balloon contains non-finite levels"
    else:
        di_status, di_reason = "ok", ""
    if di_status == "ok":
        di_values = []
        for i in in_report:
            value = di_from_balloon(balloon[i], float(stack["h"][i, axis_idx]))
            di_values.append({"hz": float(freqs[i]), "di_db": float(value), "status": "ok"})
        report["di_db"] = di_values
        report["di_source"] = "balloon"
    else:
        report["di_db"] = [{"hz": float(freqs[i]), "di_db": None, "status": di_status,
                            "reason": di_reason} for i in in_report]
        report["di_source"] = "not_assessable"
    if di_reason:
        report["notes"]["di"] = di_reason

    rel = []
    ref = None
    if axis_idx is not None:
        for i in in_report:
            if _same_freq(float(freqs[i]), HF_BAND_LO_HZ):
                ref = _finite_or_none(stack["h"][i, axis_idx])
                break
    for i in in_report:
        level = None if axis_idx is None else _finite_or_none(stack["h"][i, axis_idx])
        rel.append({"hz": float(freqs[i]),
                    "rel_db": None if (ref is None or level is None) else float(level - ref),
                    "status": "ok" if ref is not None and level is not None else "not_assessable"})
    report["on_axis_rel_8k_db"] = rel

    # ---- seam deltas
    band_a = next((b for b in bands if b.name == "A"), bands[0] if bands else None)
    band_b = next((b for b in bands if b.name == "B"),
                  bands[1] if len(bands) > 1 else None)
    report["seam"]["low"] = _seam_low(legacy, stack_pm["h"], stack_pm["v"])
    report["seam"]["ab"] = _seam_ab(entries, band_a, band_b, single=form == "single")

    # ---- above_cuton_frac
    radius = _finite_or_none(throat_radius_m)
    source = "argument"
    if radius is None:
        candidates = [legacy_resp] + [resp for _, resp in entries if resp is not None]
        for resp in candidates:
            meta = getattr(resp, "meta", None)
            if isinstance(meta, Mapping):
                radius = _finite_or_none(meta.get("throat_radius_m"))
                if radius is not None:
                    source = "meta"
                    break
    if radius is not None and radius > 0.0 and in_report:
        cuton = CUTON_COEFFICIENT_01 * C_AIR / (2.0 * math.pi * radius)
        above = [freqs[i] for i in in_report if float(freqs[i]) > cuton]
        report["above_cuton_hz"] = float(cuton)
        report["above_cuton_frac"] = float(len(above) / len(in_report))
        report["above_cuton_status"] = "ok"
        report["above_cuton_source"] = source
    else:
        report["above_cuton_status"] = "not_assessable"
        report["above_cuton_source"] = "missing" if radius is None else "invalid_radius"

    # ---- status and material failure
    statuses = [report["planes"][p]["status"] for p in ("h", "v")]
    if not bands or freqs.size == 0:
        statuses.append(HF_STATUS_NOT_EVALUATED)
    if any(b["status"] == HF_STATUS_NOT_EVALUATED for b in report["bands"]):
        statuses.append(HF_STATUS_NOT_EVALUATED)
    if dof_refused:
        statuses.append(HF_STATUS_BAND_REFUSED_DOF)
    status = worst_status(statuses)
    if status != HF_STATUS_OK:
        reasons = []
        if dof_refused:
            reasons.append(f"DOF guard refused band(s) {dof_refused}")
        for plane in ("h", "v"):
            p = report["planes"][plane]
            if p["status"] != HF_STATUS_OK:
                reasons.append(f"{plane.upper()}: {p['reason'] or p['status']}")
        if not bands or freqs.size == 0 or any(
                b["status"] == HF_STATUS_NOT_EVALUATED for b in report["bands"]):
            reasons.append("one or more HF bands were not evaluated")
        report["status"] = status
        report["status_reason"] = "; ".join(r for r in reasons if r)
        report["reason"] = report["status_reason"]

    material = []
    for plane in ("h", "v"):
        p = report["planes"][plane]
        if p["status"] != HF_STATUS_OK:
            material.append(f"hf_plane_unmeasured:{plane}")
            continue
        if p["collapse"]:
            material.append(f"hf_collapse:{plane}")
        if p["rms_deg"] is not None and p["rms_deg"] > HF_RMS_LIMIT_DEG:
            material.append(f"hf_rms>{HF_RMS_LIMIT_DEG:g}deg:{plane}")
    report["material_failure"] = bool(material)
    report["material_failure_reasons"] = material
    return report
