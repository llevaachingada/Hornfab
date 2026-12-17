"""Design-first rows for the Horn + Woofer workspace (read-only).

The case list answers "what artifacts exist". This module answers the question a designer actually
asks: *what am I building, how far did it get, and what is the next action* — with plain names
derived from recorded strings, never invented.

Nothing here computes acoustics. It composes what is already on disk:

* ``data_hw.hw_cases`` for the artifact state, box, horn mesh and solved band;
* ``data_hw_assembly.hw_stage_plans`` for the candidate packet a case came from (so the woofer model,
  its area-equivalent/real distinction and the plan id are the packet's, not a guess);
* ``<store>/system/calibrations/index.json`` for "a calibration record exists" (admitted-ness was
  decided when the record was written and is re-validated on use);
* the stored crossover-study reports for "an analysis exists".

A name that cannot be derived is ``Unknown``. A variant name is the recorded pose layout, else the
experiment suffix — never a fabricated design name.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Mapping

from . import data_hw as HW
from . import data_hw_assembly as ASM
from . import data_hw_study as STD

#: Documented families, matched on the recorded mesh/design string. Anything else keeps its own
#: token; this table never *adds* a maker or a family that the store does not record.
_FAMILY_WORDS = (
    ("lecleach", "Le Cleac'h"),
    ("le_cleach", "Le Cleac'h"),
    ("jmlc", "JMLC"),
    ("osse", "OS-SE"),
    ("rosse", "R-OSSE"),
    ("iwata", "Iwata"),
    ("tractrix", "Tractrix"),
    ("exponential", "Exponential"),
    ("conical", "Conical"),
)

#: Manufacturer tokens as they appear in the driver YAML stem.
_MAKER_WORDS = (
    ("faitalpro", "FaitalPRO"),
    ("beyma", "Beyma"),
    ("bms", "BMS"),
    ("b_c", "B&C"),
    ("bc_", "B&C"),
    ("jbl", "JBL"),
    ("celestion", "Celestion"),
    ("eighteensound", "Eighteen Sound"),
    ("lavoce", "LaVoce"),
    ("sbacoustics", "SB Acoustics"),
    ("purifi", "Purifi"),
    ("scan_speak", "Scan-Speak"),
)

_DRIVER_STEM = re.compile(r"^(?P<maker>[a-z0-9_]+?)_(?P<model>[a-z0-9]+(?:[a-z0-9]*))$", re.I)
_TRAILING_HASH = re.compile(r"[_-]([0-9a-f]{8,})$")

#: Calibration scenario vocabulary the GUI shows. These are *display* labels derived from a record's
#: declared kind/quality/provenance; the backend owns the real enumeration.
SCENARIOS = {
    "raw": ("RAW", "mixed per-input basis; no sum is formed"),
    "sandbox": ("NORMALIZED SANDBOX", "declared complex coefficient; relative dB only, no absolute SPL"),
    "synthetic": ("SYNTHETIC DRIVER SCENARIO", "conditional relative prediction from an assumed transfer"),
    "driver_informed": ("REAL DRIVER-INFORMED", "transfer from a documented physical driver model"),
    "measured": ("MEASURED", "validated against an actual measurement"),
}


def _prettify_family(text: str) -> str:
    low = str(text or "").lower()
    for token, pretty in _FAMILY_WORDS:
        if token in low:
            rest = low.replace(token, "", 1)
            rest = _TRAILING_HASH.sub("", rest).strip("_- ")
            rest = rest.replace("_", " ").strip()
            return f"{pretty} {rest}".strip() if rest else pretty
    return ""


def horn_name(mesh_name: Any) -> dict[str, Any]:
    """A plain horn name from a recorded mesh/design string, plus the honest raw token."""
    raw = str(mesh_name or "").strip()
    if not raw:
        return {"name": "Unknown horn", "detail": None, "short": None}
    family = _prettify_family(raw)
    short = (raw.rsplit("_", 1)[-1] or raw)[:12]
    if family:
        return {"name": family, "detail": raw, "short": short}
    cleaned = _TRAILING_HASH.sub("", raw).replace("_", " ").strip()
    return {"name": cleaned.title() or raw, "detail": raw, "short": short}


def driver_name(yaml_path: Any, *, fidelity: Any = None, sd_cm2: Any = None,
                frame_od_mm: Any = None) -> dict[str, Any]:
    """A plain woofer name from a recorded driver YAML stem, plus its fidelity caveat."""
    raw = str(yaml_path or "").strip()
    if not raw:
        return {"name": "Unknown driver", "detail": None,
                "fidelity": fidelity, "proxy": None}
    stem = Path(raw.replace("\\", "/")).stem
    maker = ""
    body = stem
    for token, pretty in _MAKER_WORDS:
        if stem.lower().startswith(token):
            maker = pretty
            body = stem[len(token):].lstrip("_-")
            break
    model = body.replace("_", " ").upper().strip()
    name = f"{maker} {model}".strip() if maker else stem.replace("_", " ").upper()
    fidelity_text = str(fidelity or "")
    proxy = None
    if "AREA_EQUIVALENT" in fidelity_text.upper():
        proxy = (f"area-equivalent cone, not cone CAD"
                 + (f" (Sd {sd_cm2:g} cm2)" if isinstance(sd_cm2, (int, float)) else ""))
    elif sd_cm2 is not None and frame_od_mm is not None:
        proxy = f"Sd {sd_cm2:g} cm2, frame OD {frame_od_mm:g} mm"
    return {"name": name, "detail": stem, "fidelity": fidelity_text or None, "proxy": proxy}


def _variant_from_layout(layout: Any, experiment: str) -> str:
    """Variant label from the recorded pose layout, else the experiment's own name.

    Never the case timestamp suffix: ``...assembly-64500-dedea434`` yields "22", which is not a
    variant name. An experiment like ``hf_overhang_2026-11-22`` yields "overhang".
    """
    text = str(layout or "").replace("_", " ").strip()
    if text:
        return text
    name = re.sub(r"_\d{4}-\d{2}-\d{2}$", "", str(experiment or "")).strip()
    name = re.sub(r"^(hf|bl|ev)_", "", name).replace("_", " ").strip()
    return name or "unnamed variant"


def _area_equivalent_mm(sd_cm2: Any) -> float | None:
    try:
        sd = float(sd_cm2)
    except (TypeError, ValueError):
        return None
    if sd <= 0:
        return None
    return 2.0 * (sd * 100.0 / 3.141592653589793) ** 0.5


def possible_models(diameter_mm: Any, catalog: list[Mapping[str, Any]],
                    *, tol_mm: float = 0.5) -> list[dict[str, Any]]:
    """Woofer models whose AREA-EQUIVALENT diameter matches the recorded cone diameter.

    This is a *suggestion*, not an identity: the recorded ``driver_diameter_mm`` in these cases is
    the area-equivalent Sd diameter, so a match is strong evidence but the case manifest never
    declared a model. Callers must label it as a match, never as the driver.
    """
    try:
        target = float(diameter_mm)
    except (TypeError, ValueError):
        return []
    out: list[dict[str, Any]] = []
    for driver in catalog:
        d = _area_equivalent_mm(driver.get("sd_cm2"))
        if d is None or abs(d - target) > tol_mm:
            continue
        out.append({"driver_id": driver.get("driver_id"), "name": driver.get("name"),
                    "area_equivalent_mm": round(d, 3),
                    "delta_mm": round(d - target, 3)})
    out.sort(key=lambda row: abs(row["delta_mm"]))
    return out[:4]


def _calibration_index(store: str | Path) -> dict[str, dict[str, Any]]:
    """case key -> {domain: {calibration_id, quality}} from the record index the builder wrote."""
    base = HW.store_dir(Path(store))
    path = base / "calibrations" / "index.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    cases = data.get("cases") if isinstance(data, Mapping) else None
    return dict(cases) if isinstance(cases, Mapping) else {}


def _scenario_for(records: Mapping[str, Any], domain: str) -> dict[str, Any]:
    if not records:
        return {"key": "raw", "label": SCENARIOS["raw"][0], "note": SCENARIOS["raw"][1],
                "calibration_id": None}
    entry = records.get(domain)
    if isinstance(entry, Mapping):
        # A record that declares its own scenario token wins: the backend owns the vocabulary.
        token = str(entry.get("scenario") or "").strip().upper()
        if token:
            spec = backend_scenarios().get(token)
            return {
                "key": token.lower(),
                "label": (spec or {}).get("label") or token,
                "note": (spec or {}).get("display") or "",
                "spl_policy": (spec or {}).get("spl_policy"),
                "allows_absolute_spl": (spec or {}).get("allows_absolute_spl"),
                "must_not_display": (spec or {}).get("must_not_display") or [],
                "calibration_id": entry.get("calibration_id"),
                "quality": entry.get("quality"),
            }
        quality = str(entry.get("quality") or "").upper()
        key = ("measured" if quality == "MEASURED"
               else "driver_informed" if quality == "DRIVER_INFORMED"
               else "synthetic")
        label, note = SCENARIOS[key]
        return {"key": key, "label": label, "note": note,
                "calibration_id": entry.get("calibration_id"),
                "quality": quality or None}
    return {"key": "raw", "label": SCENARIOS["raw"][0],
            "note": "records exist for other domains only", "calibration_id": None}


def backend_scenarios() -> dict[str, dict[str, Any]]:
    """The scenario descriptors from ``hornlab_search.system.calibration``, keyed by token.

    Read from the backend module rather than duplicated here, so the GUI cannot drift from the
    vocabulary (labels, ``spl_policy``, ``allows_absolute_spl``, ``must_not_display``).
    """
    try:
        from hornlab_search.system import calibration as CAL
    except Exception:  # noqa: BLE001 - the GUI must still render if the science layer is missing
        return {}
    tokens = list(getattr(CAL, "CALIBRATION_SCENARIOS", ()) or ())
    out: dict[str, dict[str, Any]] = {}
    for token in tokens:
        try:
            spec = CAL.scenario_spec(token)
            payload = spec.to_dict() if hasattr(spec, "to_dict") else dict(spec)
        except Exception:  # noqa: BLE001
            payload = {"scenario": token}
        payload.setdefault("scenario", token)
        out[str(token).upper()] = payload
    return out


def _readiness(row: Mapping[str, Any], *, has_plan: bool, has_record: bool,
               has_study: bool) -> dict[str, Any]:
    """draft -> staged -> validated -> solved -> analysed, with the blocker and the next action."""
    state = str(row.get("state") or "unknown")
    solve = row.get("solve") if isinstance(row.get("solve"), Mapping) else {}
    if state == "solved":
        if has_study:
            return {"stage": "analysed", "blocker": None,
                    "next": "Open the crossover workbench to adjust the alignment."}
        if has_record:
            return {"stage": "solved + record", "blocker": None,
                    "next": "Run a crossover study, or use the workbench directly."}
        return {"stage": "solved", "blocker": "no calibration record for this case",
                "next": "Build a record, then open the crossover workbench."}
    if state == "staged":
        ok = bool(row.get("validate_valid"))
        return {"stage": "validated" if ok else "staged",
                "blocker": None if ok else "Boundary Lab validate has not passed",
                "next": "Prepare a solve request." if ok else "Run Validate."}
    if state in ("refused", "failed"):
        return {"stage": state, "blocker": "the stage recorded a failure",
                "next": "Read the verbatim refusal, then restage with a corrected placement."}
    return {"stage": state, "blocker": "no solved run",
            "next": "Inspect the placement and prepare the assembly."}


_HW_DESIGNS_CACHE: dict = {}
_HW_DESIGNS_TTL_S = 20.0


def hw_designs(root: str | Path, store: str | Path) -> dict[str, Any]:
    """One row per installed design (case), plus the study-backed analysis count.

    Memoized for 20 s: the composition below runs five full store scans (cases, stage plans,
    drivers, calibration index, studies) and the Horn + Woofer landing paid that on every
    visit — seconds each time, with nothing changing between visits minutes apart."""
    key = (str(root), str(store))
    hit = _HW_DESIGNS_CACHE.get(key)
    if hit is not None and (time.monotonic() - hit[0]) < _HW_DESIGNS_TTL_S:
        return hit[1]
    out = _hw_designs_compute(root, store)
    _HW_DESIGNS_CACHE[key] = (time.monotonic(), out)
    return out


def _hw_designs_compute(root: str | Path, store: str | Path) -> dict[str, Any]:
    """One row per installed design (case), plus the study-backed analysis count."""
    cases = HW.hw_cases(Path(root), Path(store))
    rows = cases.get("cases") or []
    plans = ASM.hw_stage_plans(Path(root), Path(store)).get("plans") or []
    plan_by_case = {p["staged_case_key"]: p for p in plans if p.get("staged_case_key")}
    try:
        from . import data_hw_new as NEW
        catalogue = NEW.hw_drivers(Path(root), Path(store)).get("drivers") or []
    except Exception:  # noqa: BLE001 - a missing catalogue must not break the design table
        catalogue = []
    records_by_case = _calibration_index(store)
    studies = STD.hw_studies(Path(root), Path(store)).get("studies") or []
    study_cases: dict[str, list[dict[str, Any]]] = {}
    for study in studies:
        study_cases.setdefault(str(study.get("case_key") or ""), []).append(study)

    designs: list[dict[str, Any]] = []
    for row in rows:
        key = str(row.get("key") or "")
        if not key:
            continue
        packet = plan_by_case.get(key) or {}
        driver = packet.get("driver") if isinstance(packet.get("driver"), Mapping) else {}
        horn = row.get("horn") if isinstance(row.get("horn"), Mapping) else {}
        box = row.get("box") if isinstance(row.get("box"), Mapping) else {}
        pose = packet.get("pose") if isinstance(packet.get("pose"), Mapping) else {}
        horn_info = horn_name(horn.get("mesh"))
        woofer = driver_name(driver.get("driver_yaml"),
                             fidelity=driver.get("model_fidelity"),
                             sd_cm2=driver.get("sd_cm2"),
                             frame_od_mm=driver.get("frame_od_mm"))
        if woofer["name"] == "Unknown driver":
            # No packet and no registry declaration: name the RECORDED GEOMETRY, and offer the
            # area-equivalent matches as a labelled suggestion only.
            dia = box.get("driver_diameter_mm")
            woofer["display"] = (f"Ø {float(dia):g} mm driver (model not recorded)"
                                 if isinstance(dia, (int, float)) else "Unknown driver")
            woofer["possible_models"] = possible_models(dia, catalogue)
        else:
            woofer["display"] = woofer["name"]
            woofer["possible_models"] = []
        solve = row.get("solve") if isinstance(row.get("solve"), Mapping) else {}
        done = solve.get("done")
        total = solve.get("total")
        fmin, fmax = solve.get("fmin_hz"), solve.get("fmax_hz")
        band = (f"{fmin:g}-{fmax:g} Hz" if isinstance(fmin, (int, float))
                and isinstance(fmax, (int, float)) else None)
        records = (records_by_case.get(key) or {}).get("records") or {}
        domain = "observation:probe:on_axis_2m"
        scenario = _scenario_for(records, domain)
        has_study = bool(study_cases.get(key))
        readiness = _readiness(row, has_plan=bool(packet), has_record=bool(records),
                               has_study=has_study)
        layout = pose.get("layout")
        designs.append({
            "key": key,
            "title": f"{horn_info['name']} + {woofer['display']}",
            "variant": _variant_from_layout(layout, str(row.get("experiment") or "")),
            "horn": horn_info,
            "woofer": woofer,
            "cabinet": {
                "width_mm": box.get("width_mm"), "height_mm": box.get("height_mm"),
                "depth_mm": box.get("depth_mm"), "net_volume_l": box.get("net_volume_l"),
                "tuning_hz": box.get("tuning_hz"), "port_length_mm": box.get("port_length_mm"),
                "port_area_cm2": box.get("port_area_cm2"),
                "driver_diameter_mm": box.get("driver_diameter_mm"),
                "driver_y_mm": box.get("driver_y_mm"),
                "mesh_size_mm": box.get("mesh_size_mm"),
                "detail_size_mm": box.get("detail_size_mm"),
            },
            "placement": {
                "layout": pose.get("layout"),
                "translation_mm": pose.get("translation_mm") or horn.get("translation_mm"),
                "clearance_mm": pose.get("clearance_mm"),
                "support": pose.get("support"),
            },
            "samples": {"done": done, "total": total, "band_hz": [fmin, fmax] if band else None},
            "band_text": band,
            "state": row.get("state"),
            "declared": bool(row.get("declared")),
            "validate_valid": bool(row.get("validate_valid")),
            "scenario": scenario,
            "analysis": {
                "has_record": bool(records),
                "has_study": has_study,
                "studies": [{"file": s.get("file"), "best_point": s.get("best_point"),
                             "band_hz": s.get("band_hz")} for s in study_cases.get(key, [])],
            },
            "packet": ({k: packet.get(k) for k in ("plan_id", "candidate_id", "asset_id",
                                                   "spec_id", "file")}
                       if packet else None),
            "readiness": readiness,
            "integrity": row.get("integrity"),
        })

    # Solved-and-analysed first, then solved, then staged; never a score ranking.
    order = {"analysed": 0, "solved + record": 1, "solved": 2, "validated": 3, "staged": 4}
    designs.sort(key=lambda d: (order.get(d["readiness"]["stage"], 9),
                                str(d["title"]), str(d["variant"])))
    counts = {
        "designs": len(designs),
        "solved": sum(1 for d in designs if d["state"] == "solved"),
        "analysed": sum(1 for d in designs if d["analysis"]["has_study"]),
        "with_record": sum(1 for d in designs if d["analysis"]["has_record"]),
        "staged": sum(1 for d in designs if d["state"] == "staged"),
        "blocked": sum(1 for d in designs if d["readiness"]["blocker"]),
        "declared": sum(1 for d in designs if d["declared"]),
    }
    return {
        "designs": designs,
        "counts": counts,
        "scenarios": [{"key": k, "label": v[0], "note": v[1]} for k, v in SCENARIOS.items()],
        "backend_scenarios": list(backend_scenarios().values()),
        "notes": [
            "a title is derived from the recorded horn mesh and driver YAML; an unrecorded driver "
            "shows 'Unknown driver' and is never guessed from the experiment name",
            "readiness is artifact state plus a record/study check, not a scientific admission",
            "identified-only artifacts remain identifiable: every row links to its case and packet",
        ],
    }
