"""P7 crossover preview — per-channel curves by default, a labelled sum only when admitted.

The two channel references differ (woofer Pa per 2.83 V, horn Pa per 1 m/s) and the owner has
not answered decision 3 (calibration policy, risk R1).  This module therefore:

* always applies the validated analog-prototype DSP filter bank to each channel **on its own
  axis** and reports the ``validate_dsp_point`` verdicts;
* keeps the ``System sum`` panel locked, with an exact machine-readable reason, unless the
  caller supplies a **validated** ``CalibrationRecord`` from Lane A
  (:mod:`hornlab_search.system.calibration`), in which case the record is validated against the
  stored response, ``apply_calibration`` puts both channels in one per-input basis, and the sum
  is recomposed on the CPU with :func:`hornlab_search.system.combine.combine`;
* never provides a nominal per-input fallback: mixing ``V_rms`` and ``normal_velocity_mps`` is
  refused with the contract wording, never summed;
* never calls a solver or a mesher: every number here comes from a run directory that already
  exists.

The default DSP point comes from the committed example spec's own ranges, not a JS constant.
A caller may pass a ``point`` overlay; the server validates it against the same spec ranges
before assembling any filter.
"""
from __future__ import annotations

import dataclasses
import math
from pathlib import Path
from collections.abc import Sequence
from typing import Any, Mapping

import numpy as np
import yaml

from hornlab_search.system import contracts as C
from hornlab_search.system import dsp as DSP

from . import data_hw as HW

DEFAULT_SPEC_REL = Path("examples/systems/two_way_80x50_700_research.yaml")
DEFAULT_PROBE = "observation:probe:on_axis_2m"
LOCKED_REASON = (
    "Summing needs a channel calibration policy (owner decision 3, risk R1). "
    "Woofer: Pa per 2.83 V. Horn: Pa per 1 m/s.")
LOCKED_CODE = "CALIBRATION_RECORD_REQUIRED"
CALIBRATION_REQUIRED_REASON = (
    "No validated CalibrationRecord for this case. The stored channels are Pa per 2.83 V "
    "(woofer) and Pa per 1 m/s (horn); a per-input sum is not a physical response, so the "
    "system sum stays locked and only the per-channel curves are drawn.")
CALIBRATION_MODULE_REASON = (
    "The Lane A calibration adapter (hornlab_search.system.calibration) is not available in "
    "this checkout, so a supplied record cannot be validated. The system sum stays locked.")
ADMISSION_REQUIRES = (
    "a validated CalibrationRecord (hornlab_search.system.calibration) for this case")
CAPTIONS = (
    "Analog prototype filters, not a digital (biquad) implementation.",
    "An electrical LR4 is not an acoustic LR4.",
    "Recombination is CPU-only: no solver, mesher or GPU is invoked by this preview.",
    "A calibrated sum is a model result under the record's declared assumptions, "
    "never a measurement.",
)
_POINT_KEYS = {"crossover_type", "xo_hz", "gain_db_woofer", "gain_db_horn",
               "relative_delay_ms", "polarity_woofer", "peq_bands_woofer"}

#: Run solve kind -> the fidelity label the response must carry (never guessed from a name).
_FIDELITY_BY_SOLVE_KIND = {
    "coupled_bem_fem": "COUPLED_VENTED_FEM_BEM_LEM",
    "exterior_bem": "INSTALLED_EXTERIOR_BEM",
}


def _spec(root: str | Path) -> C.SystemSpecV1:
    path = Path(root) / DEFAULT_SPEC_REL
    if not path.is_file():
        # A GUI rooted at a test/temp tree still uses the committed example spec (never a JS or
        # Python constant, never an invented default).
        path = Path(__file__).resolve().parents[2] / DEFAULT_SPEC_REL
    if not path.is_file():
        raise FileNotFoundError(f"committed example spec not found: {DEFAULT_SPEC_REL.as_posix()}")
    return C.parse_system_spec_dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {})


def _default_point(ranges: C.DspRanges) -> C.DspPoint:
    lo, hi = (float(ranges.xo_hz_range[0]), float(ranges.xo_hz_range[1]))
    return C.DspPoint(
        crossover_type=str(ranges.crossover_types[0]),
        xo_hz=round((lo + hi) / 2.0, 6),
        gain_db_woofer=0.0, gain_db_horn=0.0, relative_delay_ms=0.0,
        polarity_woofer=1.0, peq_bands_woofer=(),
    )


def _point(payload: Mapping[str, Any] | None, ranges: C.DspRanges) -> C.DspPoint:
    """The default point with an optional validated overlay (unknown keys refused)."""
    base = _default_point(ranges)
    raw = (payload or {}).get("point") if isinstance(payload, Mapping) else None
    if raw is None:
        return base
    if not isinstance(raw, Mapping):
        raise ValueError("point must be an object")
    unknown = sorted(set(raw) - _POINT_KEYS)
    if unknown:
        raise ValueError(f"unknown point key(s): {unknown}")
    try:
        peq = tuple((float(fc), float(gain), float(q))
                    for fc, gain, q in (raw.get("peq_bands_woofer")
                                        or base.peq_bands_woofer))
        return dataclasses.replace(
            base,
            crossover_type=str(raw.get("crossover_type") or base.crossover_type),
            xo_hz=float(raw.get("xo_hz", base.xo_hz)),
            gain_db_woofer=float(raw.get("gain_db_woofer", base.gain_db_woofer)),
            gain_db_horn=float(raw.get("gain_db_horn", base.gain_db_horn)),
            relative_delay_ms=float(raw.get("relative_delay_ms", base.relative_delay_ms)),
            polarity_woofer=float(raw.get("polarity_woofer", base.polarity_woofer)),
            peq_bands_woofer=peq,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"point is not numeric: {exc}") from None


def _db(v: float) -> float | None:
    v = float(v)
    return round(20.0 * math.log10(v / 20e-6), 3) if v > 0.0 and math.isfinite(v) else None


def _locked(*, reason: str | None = None, code: str = LOCKED_CODE,
            missing: list[str] | None = None) -> dict[str, Any]:
    return {"panel": "system sum", "locked": True, "decision": 3, "risk": "R1",
            "reason": reason or LOCKED_REASON, "reason_code": code,
            "missing": list(missing or [])}


def _admission(*, admitted: bool, code: str, reason: str,
               detail: str | None = None) -> dict[str, Any]:
    return {"admitted": bool(admitted), "requires": ADMISSION_REQUIRES,
            "reason_code": code, "reason": reason, "detail": detail}


def _fidelity_for(result: Any) -> str:
    kind = str(getattr(getattr(result, "provenance", None), "solve_kind", "") or "")
    return _FIDELITY_BY_SOLVE_KIND.get(kind, "SCREEN_COMPLEX_APPROX")


def band_view(response: C.SystemResponse,
              band_hz: "Sequence[float]") -> tuple[C.SystemResponse, list[float]]:
    """Narrow a solved response to a calibration record's declared validity band.

    Lane A (:func:`hornlab_search.system.calibration.validate_calibration`) refuses *any* sample
    outside a record's ``validity_band_hz``, and a real solved case almost always has samples outside
    a narrower band — the 2026-11-22 installed cases are solved over 400-2500 Hz while their records
    declare 500-2300 Hz.  Without this step every real record is refused and the workbench can never
    unlock, which is the reachability gap the GUI handoff recorded.

    The narrowing is a pure column selection on the stored frequency axis: no interpolation, no
    extrapolation, no new samples, and the input response is left untouched.  Dropped frequencies are
    returned so the page lists them instead of implying a wider band.

    Unlike ``crossover_study.band_slice`` there is deliberately **no** four-sample floor: that rule
    is about a crossover study being able to fit a band, not about drawing one DSP point's curves.
    An empty selection is still refused.
    """
    low, high = float(band_hz[0]), float(band_hz[1])
    freqs = np.asarray(response.frequencies_hz, dtype=np.float64)
    keep = (freqs >= low) & (freqs <= high)
    if not bool(np.any(keep)):
        raise C.DataQualityError(
            f"CALIBRATION_OUT_OF_BAND: no solved sample lies inside the record's declared band "
            f"[{low:g}, {high:g}] Hz; extrapolation is not allowed")
    if response.p_by_excitation is None:
        raise C.PhaseUnavailable(
            "CROSSOVER_PHASE_UNAVAILABLE: a magnitude-only response cannot be narrowed to a band")
    dropped = [float(f) for f in freqs[~keep]]
    sliced = C.SystemResponse(
        frequencies_hz=freqs[keep].copy(),
        excitation_names=tuple(response.excitation_names),
        p_by_excitation={name: np.ascontiguousarray(
                             np.asarray(values, dtype=np.complex128)[keep])
                         for name, values in response.p_by_excitation.items()},
        excitation_bases=dict(response.excitation_bases),
        p_total=None,
        magnitude_screen=response.magnitude_screen,
        observation_directions=response.observation_directions,
        observation_angles_deg=response.observation_angles_deg,
        fidelity=response.fidelity,
        physics_provenance=dict(response.physics_provenance or {}),
        data_quality={**dict(response.data_quality or {}),
                      "calibration_band_view": {"band_hz": [low, high],
                                                "dropped_frequencies_hz": dropped}},
    )
    return sliced, dropped


def hw_dsp_preview(root: str | Path, store: str | Path, key: str,
                   payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Per-channel filtered response for one solved case, plus the sum verdict.

    ``ok`` is false (and ``channels`` empty) when the DSP point is outside the committed spec's
    ranges; the verdict carries the parser's own message.  There is no summed field unless a
    validated ``CalibrationRecord`` was supplied in ``payload["calibration"]``.
    """
    raw_calibration = (payload or {}).get("calibration") if isinstance(payload, Mapping) else None
    out: dict[str, Any] = {"case": key, "channels": [], "frequencies_hz": [],
                           "locked": _locked(), "captions": list(CAPTIONS), "ok": False,
                           "editable": False,
                           "admission": _admission(
                               admitted=False, code=LOCKED_CODE,
                               reason=CALIBRATION_REQUIRED_REASON,
                               detail="payload.calibration is absent")}
    try:
        spec = _spec(root)
        point = _point(payload, spec.dsp)
    except (FileNotFoundError, C.SchemaError, ValueError) as exc:
        out["verdicts"] = [{"check": "point", "ok": False, "detail": str(exc)}]
        return out
    out["dsp"] = {
        "point": _jsonable(dataclasses.asdict(point)),
        "ranges": _jsonable(dataclasses.asdict(spec.dsp)),
        "source": DEFAULT_SPEC_REL.as_posix(),
    }
    try:
        case = HW._resolve_case(Path(store), key)
        run = HW._run_manifest(case)
        if run is None or str(run.get("status")) != "complete":
            raise FileNotFoundError(f"{key} has no solved run")
        DSP.validate_dsp_point(point, spec.dsp)
        verdicts = [{"check": "validate_dsp_point", "ok": True,
                     "detail": "DspPoint accepted against the committed spec ranges."}]
    except (FileNotFoundError, C.SchemaError, ValueError) as exc:
        out["verdicts"] = [{"check": "validate_dsp_point", "ok": False, "detail": str(exc)}]
        return out
    out["verdicts"] = verdicts

    from hornlab_search.system.boundarylab import bl_results as R

    res = HW._cached(("res",) + HW._stamp(case / "run" / "manifest.json"),
                     lambda: R.read_bl_headless_result(case / "run"))
    domain = DEFAULT_PROBE if DEFAULT_PROBE in res.observation_sets else None
    if domain is None:
        domain = next((d for d in res.domain_ids()
                       if res.observation_sets[d].kind == "point_probe"), None)
    if domain is None:
        out["verdicts"] = [{"check": "probe", "ok": False,
                            "detail": "the run records no point probe"}]
        return out
    obs = res.observation_sets[domain]
    bases = res.per_excitation_bases(domain)
    conv = {c.excitation_id: c for c in res.conversion}
    freqs = np.asarray(res.frequencies_hz, dtype=np.float64)

    # ------------------------------------------------ the record's declared validity band
    #
    # Lane A refuses *any* sample outside a record's band, and a real solved case almost always has
    # samples outside a narrower band (the 2026-11-22 cases are solved over 400-2500 Hz while their
    # records declare 500-2300 Hz).  Without this slice the supplied record is refused for every
    # real case and the workbench controls stay unreachable even with a valid record — which is what
    # the GUI handoff recorded.  The slice DROPS samples (never interpolates): per-channel curves,
    # the total and the reported grid therefore stay on one honest grid, and the dropped
    # frequencies are listed rather than hidden.
    record: Any | None = None
    dropped: list[float] = []
    response = None
    band_error: BaseException | None = None
    if raw_calibration is not None:
        try:
            from hornlab_search.system import calibration as CAL_EARLY

            record = CAL_EARLY.CalibrationRecord.from_dict(dict(raw_calibration))
        except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable, ValueError,
                KeyError, TypeError) as exc:
            record = None
            band_error = exc
        if record is not None:
            try:
                response = R.to_system_response(res, domain, fidelity=_fidelity_for(res))
                response, dropped = band_view(response, record.validity_band_hz)
                freqs = np.asarray(response.frequencies_hz, dtype=np.float64)
                bases = {name: values for name, values in response.p_by_excitation.items()}
            except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable, ValueError,
                    KeyError, TypeError) as exc:
                # A band the record cannot even cover must not cost the reader the per-channel
                # curves: the charts stay on the full grid and only the sum is refused.
                response = None
                band_error = exc

    try:
        filters = DSP.filter_bank(point, freqs, ranges=spec.dsp)
    except C.SchemaError as exc:
        out["verdicts"] = [{"check": "filter_bank", "ok": False, "detail": str(exc)}]
        return out

    channels = []
    for ex, p in bases.items():
        c = conv.get(ex)
        per_input = None if c is None else c.to_per_input
        if per_input == "V_rms":
            channel, h = "woofer", filters["woofer"]
        elif per_input == "normal_velocity_mps":
            channel, h = "horn", filters["horn"]
        else:
            continue
        filtered = np.asarray(p[:, 0], dtype=np.complex128) * np.asarray(h, dtype=np.complex128)
        channels.append({
            "id": ex, "channel": channel, "per_input": per_input,
            "reference": None if c is None else c.from_per_input,
            "spl_db": [_db(v) for v in np.abs(filtered)],
            "phase_deg": [float(np.degrees(np.angle(v))) for v in filtered],
            "phase_unwrapped_deg": [float(v) for v in
                                    np.degrees(np.unwrap(np.angle(filtered)))],
        })
    out.update({
        "ok": bool(channels),
        "channels": channels,
        "frequencies_hz": [float(f) for f in freqs],
        "probe_domain": domain,
        "probe_id": (obs.metadata or {}).get("probe_id") or domain,
        "distance_m": obs.distance_m,
        "point_index": 0,
    })
    if not channels:
        out["verdicts"] = [{"check": "channels", "ok": False,
                            "detail": "no woofer/horn excitation found in the run"}]
        return out

    # ------------------------------------------------------------------ calibration gate
    labels = {
        "calibration_state": "UNCALIBRATED",
        "calibration_quality": None,
        "observed_band_hz": None,
        "distance_m": obs.distance_m,
        "observation_domain": domain,
        "model_fidelity": _fidelity_for(res),
        "numerical_uncertainty": {
            "status": "UNKNOWN",
            "reason": "a single solved mesh/grid; mesh and frequency convergence at nulls is "
                      "not established (R6), so small dB differences are not defensible",
        },
        "level_reference": ("each channel keeps its own declared per-input reference; the two "
                            "channels are not comparable without a calibration record"),
    }
    out["labels"] = labels
    if record is not None and response is not None:
        labels["band_restriction"] = {
            "band_hz": [float(record.validity_band_hz[0]), float(record.validity_band_hz[1])],
            "dropped_frequencies_hz": list(dropped),
            "rule": ("samples outside the record's declared validity band are dropped; nothing is "
                     "interpolated or extrapolated to widen the band"),
        }
    if raw_calibration is None:
        return out

    try:
        from hornlab_search.system import calibration as CAL
    except ImportError as exc:  # Lane A not landed yet
        out["admission"] = _admission(admitted=False, code="CALIBRATION_ADAPTER_UNAVAILABLE",
                                      reason=CALIBRATION_MODULE_REASON, detail=str(exc))
        out["locked"] = _locked(reason=CALIBRATION_MODULE_REASON,
                                code="CALIBRATION_ADAPTER_UNAVAILABLE",
                                missing=["hornlab_search.system.calibration"])
        return out

    assert raw_calibration is None or record is not None or band_error is not None
    if record is None or response is None:
        exc = band_error or C.DataQualityError("the calibration record could not be read")
        reason = f"CalibrationRecord refused: {exc}"
        out["admission"] = _admission(admitted=False, code="CALIBRATION_RECORD_REFUSED",
                                      reason=reason, detail=type(exc).__name__)
        out["locked"] = _locked(reason=reason, code="CALIBRATION_RECORD_REFUSED",
                                missing=["a valid CalibrationRecord for this case"])
        out["verdicts"] = verdicts + [
            {"check": "calibration_record", "ok": False,
             "detail": f"{type(exc).__name__}: {exc}"}]
        return out

    try:
        CAL.validate_calibration(response, record)
        calibrated = CAL.apply_calibration(response, record)
    except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable, C.SchemaError,
            ValueError, KeyError, TypeError) as exc:
        reason = f"CalibrationRecord refused: {exc}"
        out["admission"] = _admission(admitted=False, code="CALIBRATION_RECORD_REFUSED",
                                      reason=reason, detail=type(exc).__name__)
        out["locked"] = _locked(reason=reason, code="CALIBRATION_RECORD_REFUSED",
                                missing=["a valid CalibrationRecord for this case"])
        return out

    # ------------------------------------------------------------------ CPU-only recombination
    from hornlab_search.system import combine as CB
    from hornlab_search.system.crossover_study import channel_for_excitation

    names = tuple(calibrated.excitation_names)
    try:
        bank = {name: filters[channel_for_excitation(name)] for name in names}
    except C.DataQualityError as exc:
        reason = str(exc)
        out["admission"] = _admission(admitted=False, code="CHANNEL_ROUTING_FAILED",
                                      reason=reason)
        out["locked"] = _locked(reason=reason, code="CHANNEL_ROUTING_FAILED",
                                missing=["a horn and a woofer/voltage excitation"])
        return out
    try:
        total = CB.combine(calibrated, bank, {name: 1.0 for name in names}).p_total
    except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable) as exc:
        reason = f"Coherent sum refused: {exc}"
        out["admission"] = _admission(admitted=False, code="COMBINE_REFUSED",
                                      reason=reason, detail=type(exc).__name__)
        out["locked"] = _locked(reason=reason, code="COMBINE_REFUSED",
                                missing=["one shared per-input basis after calibration"])
        return out
    if total is None:  # pragma: no cover - combine always sets p_total on success
        out["admission"] = _admission(admitted=False, code="COMBINE_REFUSED",
                                      reason="combine returned no total")
        return out

    pressure = np.asarray(total[:, 0], dtype=np.complex128)
    provenance = dict((calibrated.physics_provenance or {}).get("calibration") or {})
    out["admission"] = _admission(
        admitted=True, code="CALIBRATION_RECORD_VALIDATED",
        reason="a validated CalibrationRecord put both channels in one per-input basis")
    out["editable"] = True
    out["calibration"] = {
        "calibration_id": provenance.get("calibration_id"),
        "quality": provenance.get("quality"),
        "validity_band_hz": provenance.get("validity_band_hz"),
        "reference_v_rms": provenance.get("reference_v_rms"),
        "polarity": provenance.get("polarity"),
        "assumptions": provenance.get("assumptions"),
        "identities": provenance.get("identities"),
    }
    out["calibration_record"] = _jsonable(dict(raw_calibration))
    out["calibrated_total"] = {
        "level_db": [_db(v) for v in np.abs(pressure)],
        "phase_deg": [float(np.degrees(np.angle(v))) for v in pressure],
        "phase_unwrapped_deg": [float(v) for v in np.degrees(np.unwrap(np.angle(pressure)))],
        "basis": "common per-input basis produced by apply_calibration",
        "cpu_only": True,
        "solver_invoked": False,
    }
    labels.update({
        "calibration_state": "CALIBRATED",
        "calibration_quality": str(provenance.get("quality") or "UNKNOWN"),
        "observed_band_hz": (None if provenance.get("validity_band_hz") is None
                             else [float(provenance["validity_band_hz"][0]),
                                   float(provenance["validity_band_hz"][1])]),
    })
    out["locked"] = {"panel": "system sum", "locked": False, "decision": 3, "risk": "R1",
                     "reason": ("Unlocked for this admitted research case by a validated "
                                "CalibrationRecord; the result is a model under that record's "
                                "declared assumptions."),
                     "reason_code": "CALIBRATION_RECORD_VALIDATED", "missing": []}
    out["verdicts"] = verdicts + [
        {"check": "calibration_record", "ok": True,
         "detail": f"CalibrationRecord {provenance.get('calibration_id')!r} validated "
                   f"(quality {provenance.get('quality')!r})."},
        {"check": "coherent_sum", "ok": True,
         "detail": "CPU recombination of the calibrated channels; no solver was invoked."},
    ]
    return out


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    return value
