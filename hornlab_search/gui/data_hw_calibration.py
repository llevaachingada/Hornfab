"""Store-scoped calibration-record catalog for the crossover workbench (read-only).

Owner decision 3 stays with the owner. This module never creates, fits or interpolates a transfer:
it finds ``CalibrationRecord`` JSON that a Lane A builder already wrote *inside the store*, asks the
case's own response to admit or refuse it through
:func:`hornlab_search.system.calibration.validate_calibration`, and reports the contract's reason
verbatim. Nothing here unlocks the system sum — ``data_hw_dsp.hw_dsp_preview`` still re-validates
whatever is finally posted, so this catalog can never be the authority.

Why it exists: the workbench controls in ``hw_dsp.js`` are enabled only by a validated record, and
before this module the GUI had no way to *find* one, so the controls were unreachable by normal
navigation (GUI handoff 2026-12-01, sections 1 and 5).

Selection travels as a ``calibration_id``. ``resolve_record`` turns that id back into the stored
record by scanning the same allow-listed folders, so a client never posts a record it made up and
never names a path.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping

from hornlab_search.system import contracts as C

from . import data_hw as HW

#: Directories inside ``<store>/system`` that may hold records.  Relative globs only: an absolute
#: path or a ``..`` component can never enter this list, so the catalog cannot read outside the
#: store.  ``calibrations/`` is the canonical place for a builder's output; the dated study folders
#: are the evidence already on disk.
RECORD_GLOBS: tuple[str, ...] = (
    "calibrations/*.json",
    "calibrations/*/*.json",
    "crossover_study_*/calibration_records*/*.json",
)

MAX_RECORD_BYTES = 1 << 20

NOTES: tuple[str, ...] = (
    "records are read only from <store>/system/calibrations/ and dated "
    "crossover_study_*/calibration_records*/ folders",
    "a record is admitted only by validate_calibration against this case's own response; "
    "the catalog is not an authority and the DSP preview re-validates the posted record",
    "selection is a calibration_id; the server resolves it, the client never sends a path",
)


class CalibrationCatalogError(ValueError):
    """A record request that cannot be answered honestly (unknown id, no catalogue entry)."""


# --------------------------------------------------------------------------- discovery


def _store_base(store: str | Path) -> Path:
    """``<store>/system`` resolved, the same base :mod:`data_hw` resolves cases under."""
    return HW.store_dir(Path(store)).resolve()


def _iter_record_files(store: str | Path) -> list[Path]:
    base = _store_base(store)
    seen: set[Path] = set()
    out: list[Path] = []
    for pattern in RECORD_GLOBS:
        rel = Path(pattern)
        if rel.is_absolute() or ".." in rel.parts:
            continue
        for path in sorted(base.glob(pattern)):
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved in seen or not resolved.is_file() or base not in resolved.parents:
                continue
            try:
                if resolved.stat().st_size > MAX_RECORD_BYTES:
                    continue
            except OSError:
                continue
            seen.add(resolved)
            out.append(resolved)
    return out


def _relative(store: str | Path, path: Path) -> str:
    base = _store_base(store)
    try:
        return path.relative_to(base).as_posix()
    except ValueError:  # pragma: no cover - _iter_record_files already guarantees containment
        return path.name


def _load(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, Mapping):
        return None
    if not isinstance(data.get("channels"), Mapping) or not data.get("channels"):
        return None
    if "frequencies_hz" not in data or "identities" not in data:
        return None
    return dict(data)


def _channel_summary(channels: Mapping[str, Any]) -> dict[str, Any]:
    """Magnitude range per channel — enough for a choice, never a substitute for the record."""
    out: dict[str, Any] = {}
    for name, channel in channels.items():
        if not isinstance(channel, Mapping):
            continue
        re_arr = channel.get("transfer_re")
        im_arr = channel.get("transfer_im")
        mags = []
        if isinstance(re_arr, (list, tuple)) and isinstance(im_arr, (list, tuple)):
            for re_v, im_v in zip(re_arr, im_arr):
                try:
                    mags.append(math.hypot(float(re_v), float(im_v)))
                except (TypeError, ValueError):
                    continue
        finite = [m for m in mags if math.isfinite(m)]
        out[str(name)] = {
            "input_unit": channel.get("input_unit"),
            "output_unit": channel.get("output_unit"),
            "target_per_input": channel.get("target_per_input"),
            "samples": len(mags),
            "abs_min": (min(finite) if finite else None),
            "abs_max": (max(finite) if finite else None),
            "delay_ms": channel.get("delay_ms"),
            "gain_db": channel.get("gain_db"),
        }
    return out


def _entry(store: str | Path, path: Path, data: Mapping[str, Any], *, calibration_id: str,
           admitted: bool, refusal: Mapping[str, Any] | None, domain: str) -> dict[str, Any]:
    identities = data.get("identities") if isinstance(data.get("identities"), Mapping) else {}
    band = data.get("validity_band_hz")
    return {
        "calibration_id": calibration_id,
        "file": _relative(store, path),
        "kind": data.get("kind"),
        # The backend owns the scenario vocabulary; this is the record's own declared token when it
        # has one (Lane A adds it only when explicitly set, so legacy records stay payload-identical).
        "scenario": data.get("scenario"),
        "quality": data.get("quality"),
        "admitted": bool(admitted),
        "refusal": dict(refusal) if refusal else None,
        "domain_id": identities.get("domain_id") or domain,
        "identities": {str(k): str(v) for k, v in identities.items()},
        "validity_band_hz": (
            [float(band[0]), float(band[1])]
            if isinstance(band, (list, tuple)) and len(band) == 2 else None),
        "reference_v_rms": data.get("reference_v_rms"),
        "polarity": data.get("polarity"),
        "time_convention": data.get("time_convention"),
        "interpolation": data.get("interpolation"),
        "assumptions": dict(data.get("assumptions") or {}),
        "provenance": dict(data.get("provenance") or {}),
        "channels": _channel_summary(data.get("channels") or {}),
        "samples": len(data.get("frequencies_hz") or ()),
    }


# --------------------------------------------------------------------------- case context


def _case_context(store: str | Path, key: str) -> dict[str, Any]:
    """The case's default probe domain and its response — the same one the DSP preview uses."""
    from hornlab_search.system.boundarylab import bl_results as R

    from . import data_hw_dsp as DSPMOD

    case = HW._resolve_case(Path(store), str(key))
    run = HW._run_manifest(case)
    if run is None or str(run.get("status")) != "complete":
        raise CalibrationCatalogError(f"{key} has no solved run, so no record can apply to it")
    result = HW._cached(("res",) + HW._stamp(case / "run" / "manifest.json"),
                        lambda: R.read_bl_headless_result(case / "run"))
    domain = DSPMOD.DEFAULT_PROBE if DSPMOD.DEFAULT_PROBE in result.observation_sets else None
    if domain is None:
        domain = next((d for d in result.domain_ids()
                       if result.observation_sets[d].kind == "point_probe"), None)
    if domain is None:
        raise CalibrationCatalogError(
            f"{key} records no point probe, so the crossover workbench has no domain to calibrate")
    response = R.to_system_response(result, domain, fidelity=DSPMOD._fidelity_for(result))
    observation = result.observation_sets[domain]
    return {
        "case": str(key),
        "case_dir": case,
        "result": result,
        "domain": domain,
        "response": response,
        "distance_m": observation.distance_m,
        "probe_id": (observation.metadata or {}).get("probe_id") or domain,
        "fidelity": DSPMOD._fidelity_for(result),
    }


def _validate(context: Mapping[str, Any], record_data: Mapping[str, Any]) -> tuple[str, dict | None, dict]:
    """``(calibration_id, refusal, record)`` for one candidate record against the case response.

    The response is first narrowed to the record's own declared validity band with
    :func:`hornlab_search.system.crossover_study.band_slice`, which is exactly what
    ``data_hw_dsp.hw_dsp_preview`` does before it validates.  Without that slice a solved case whose
    grid is wider than the band (400–2500 Hz solved against a 500–2300 Hz record) would refuse every
    record, so this keeps the catalogue's verdict identical to the preview's.
    """
    from hornlab_search.system import calibration as CAL

    from . import data_hw_dsp as DSPMOD

    record = CAL.CalibrationRecord.from_dict(dict(record_data))
    record_id = CAL.calibration_id(record)
    try:
        sliced, _dropped = DSPMOD.band_view(context["response"], record.validity_band_hz)
        CAL.validate_calibration(sliced, record)
    except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable) as exc:
        return record_id, {"type": type(exc).__name__, "reason": str(exc)}, record_data
    return record_id, None, record_data


# --------------------------------------------------------------------------- public API


def hw_calibrations(root: str | Path, store: str | Path, key: str) -> dict[str, Any]:
    """Every stored calibration record, judged against one case's own response.

    ``admitted`` is decided by :func:`hornlab_search.system.calibration.validate_calibration` — the
    same call the DSP preview makes — so a green row here really does unlock the workbench.  A
    record that belongs to another case, solve, source geometry, domain or grid is listed with the
    contract's refusal text instead of being hidden: that is the honest reason the panel is locked.
    """
    context = _case_context(store, key)
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    notes: list[str] = list(NOTES)
    files = _iter_record_files(store)
    if not files:
        notes.append("no calibration record file was found in the store; run the Lane A builder "
                     "for this case (docs/evidence/horn_woofer_system_2026-11-30/"
                     "replay_calibration.py --write-records DIR) into the store, not into a case")
    for path in files:
        data = _load(path)
        if data is None:
            notes.append(f"skipped {_relative(store, path)}: not a calibration-record JSON")
            continue
        try:
            record_id, refusal, record_data = _validate(context, data)
        except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable, ValueError) as exc:
            notes.append(f"skipped {_relative(store, path)}: {type(exc).__name__}: {exc}")
            continue
        if record_id in seen:
            continue
        seen.add(record_id)
        records.append(_entry(store, path, record_data,
                              calibration_id=record_id,
                              admitted=refusal is None,
                              refusal=refusal,
                              domain=context["domain"]))

    records.sort(key=lambda row: (not row["admitted"], row["calibration_id"]))
    admitted = [row for row in records if row["admitted"]]
    return {
        "case": context["case"],
        "domain": context["domain"],
        "probe_id": context["probe_id"],
        "distance_m": context["distance_m"],
        "model_fidelity": context["fidelity"],
        "frequency_grid_hz": [float(f) for f in context["response"].frequencies_hz],
        "excitation_names": list(context["response"].excitation_names),
        "records": records,
        "admitted_count": len(admitted),
        "refused_count": len(records) - len(admitted),
        "default_calibration_id": admitted[0]["calibration_id"] if admitted else None,
        "searched_globs": list(RECORD_GLOBS),
        "notes": notes,
    }


def resolve_record(root: str | Path, store: str | Path, key: str,
                   calibration_id: str) -> dict[str, Any]:
    """The stored record named by ``calibration_id``, or a refusal that explains why not.

    The id is matched against the same allow-listed folders, so no client-supplied path or payload
    can become a record.  Admission is re-checked here; a record that does not apply to this case is
    refused rather than forwarded for a later, vaguer failure.
    """
    wanted = str(calibration_id or "").strip()
    if not wanted:
        raise CalibrationCatalogError("calibration_id is empty")
    context = _case_context(store, key)
    unknown = True
    for path in _iter_record_files(store):
        data = _load(path)
        if data is None:
            continue
        try:
            record_id, refusal, record_data = _validate(context, data)
        except (C.DataQualityError, C.IncompatibleBasis, C.PhaseUnavailable, ValueError):
            continue
        if record_id != wanted:
            continue
        unknown = False
        if refusal is not None:
            raise CalibrationCatalogError(
                f"calibration {wanted} does not apply to {key}: {refusal['reason']}")
        return record_data
    if unknown:
        raise CalibrationCatalogError(
            f"unknown calibration_id {wanted!r} for {key}: no such record under "
            + ", ".join(RECORD_GLOBS))
    raise CalibrationCatalogError(f"calibration {wanted!r} could not be read back")  # pragma: no cover
