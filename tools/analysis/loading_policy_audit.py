"""WP4 loading-policy audit over stored runs (CPU only; no solve, mesher or GPU).

The tool evaluates the frozen 16-row bb_h sweep manifest from
``docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`` section 2.4 plus a bounded set of other
stored verify runs, then reports:

* the four exact legacy/research policy profiles (no merged "canonical" gate);
* Re(z) floors 0.3 / 0.4 / 0.5 / 0.6 / 0.7;
* onset ratios 1 / 1.25 / 1.4 / 1.6 / 2;
* first-crossing versus sustained onset;
* worst-band versus ln-frequency-weighted integrated deficits;
* a plane-wave matching proxy only as a reference mismatch (never measured reflectance);
* survival counts, J term contributions, same-identity rank stability and Pareto sets
  (loading vs non-load/directivity vs size);
* common-band coverage per source/model identity.

Every J is replayed from the stored run directory.  Nothing is solved, calibrated or written
outside ``--out``.  Missing values are ``null`` plus a reason.  Independent validation does not
exist for this dataset and is labelled ``[unresolved]``.

Usage (repo root)::

    .venv\\Scripts\\python.exe tools/analysis/loading_policy_audit.py \\
        --out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hornlab_search.constants import BESSEL_J1P_11, C_AIR  # noqa: E402
from hornlab_search.metrics.evidence import write_sidecar  # noqa: E402
from hornlab_search.metrics.loading import (  # noqa: E402
    LoadingMeasurementSpec,
    SourcePortSpec,
    build_loading_result,
    deficit_quantiles,
    duration_below,
    integrated_deficit,
    plane_wave_mismatch,
)
from hornlab_search.objective.loading_policy import (  # noqa: E402
    GATE_HARD_BAND_HI_HZ,
    aggregate_outcomes,
    assert_gate_audit_parity,
    assert_v7_stored_parity,
    evaluate_loading_policy,
    legacy_bb_h_rule5_policy,
    legacy_gate_audit_policy,
    legacy_v7_policy,
    policy_fingerprint,
    policy_to_dict,
    research_bounded_policy,
)
from hornlab_search.objective.replay import (  # noqa: E402
    STATUS_EXACT_COMPLETE,
    _metrics_from_json,
    brief_from_config,
    replay_run_dir,
)
from hornlab_search.solve.cache import load_response  # noqa: E402

SCHEMA = "loading_policy_audit.v1"

#: Frozen manifest, plan section 2.4. ``expected_j`` is the historical ``[repo reported]`` J.
MANIFEST: tuple[tuple[str, str, str, float], ...] = (
    ("control", "runs/rolled_lame_anchor_verify_2026-11-24/rolled", "fa5b207bca6d",
     8.120908895342117),
    ("h050", "runs/20261125T005748Z-verify-576beb", "5d7e895fb799", 5.406979987985896),
    ("h100", "runs/20261125T005859Z-verify-a8c159", "7ccb8ca2d05f", 5.559357432168108),
    ("lame_h050", "runs/20261125T010025Z-verify-9884a8", "5356b7b8ff3b", 7.856915856839918),
    ("lame_h100", "runs/20261125T010117Z-verify-31638b", "b95a5bd14d89", 7.9943012212322575),
    ("h050_epw9", "runs/20261125T010331Z-verify-972a9e", "5d7e895fb799", 5.377030809139798),
    ("h035", "runs/20261125T130851Z-verify-38c04e", "987d88259433", 6.473473808745943),
    ("h045", "runs/20261125T131005Z-verify-1cac90", "a211fd8aec61", 5.7429473498970385),
    ("h065", "runs/20261125T131111Z-verify-1f727a", "aaccb6c1b730", 4.6755183089792665),
    ("h065_th025", "runs/20261125T153942Z-verify-eff909", "a155f19db56e",
     4.678685677764932),
    ("h065_th030", "runs/20261125T154048Z-verify-727459", "9e540821574a",
     5.005758989471142),
    ("h065_ri022", "runs/20261125T154149Z-verify-d92d5e", "b4e499b42a45", 4.348819331702018),
    ("h065_ri038", "runs/20261125T154255Z-verify-07c9c4", "47790d111bf1", 5.232931088347361),
    ("h050_th025", "runs/20261125T154402Z-verify-94038c", "cda0da0fe14f",
     5.2719479184923745),
    ("h080_th030", "runs/20261125T154554Z-verify-4a2a3b", "c9c809221014", 4.874625938572689),
    ("h065_th025_epw9", "runs/20261125T154757Z-verify-9417e2", "a155f19db56e",
     4.662802279420937),
)

CONTROL_JOB = "control"
CONTROL_BRIEF_RUN = "runs/20261125T131111Z-verify-1f727a"
CONTROL_BRIEF_SOURCE = "reconstructed_from_matched_run"
STUDY_FILTER_HZ = 880.0
STUDY_FLOOR_OFFSET = 0.1
FLOORS = (0.3, 0.4, 0.5, 0.6, 0.7)
ONSET_RATIOS = (1.0, 1.25, 1.4, 1.6, 2.0)
MAX_EXTRAS = 16

LABELS = {
    "repo_reported": "[repo reported]",
    "replayed": "[replayed]",
    "inferred": "[inferred]",
    "unresolved": "[unresolved]",
}


# --------------------------------------------------------------------------- I/O helpers


class MissingInputError(RuntimeError):
    """A frozen input (run directory / design / stored array) is absent."""


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _design_dir(run_dir: Path, design_hash: str) -> Path:
    for candidate in (run_dir / "designs" / design_hash,
                      run_dir / "verify" / "designs" / design_hash):
        if candidate.is_dir():
            return candidate
    raise MissingInputError(f"no design directory for {design_hash!r} under {run_dir}")


def _read_stored(run_dir: Path, design_hash: str) -> dict:
    ddir = _design_dir(run_dir, design_hash)
    metrics_path = ddir / "metrics.json"
    response_path = ddir / "response.npz"
    if not metrics_path.is_file():
        raise MissingInputError(f"missing stored metrics: {metrics_path}")
    if not response_path.is_file():
        raise MissingInputError(f"missing stored response: {response_path}")
    metrics = _metrics_from_json(json.loads(metrics_path.read_text(encoding="utf-8")))
    if metrics is None:
        raise MissingInputError(f"unparseable stored metrics: {metrics_path}")
    resp = load_response(response_path)
    if not np.array_equal(np.asarray(resp.freqs_hz), np.asarray(metrics.freqs_hz)):
        raise MissingInputError(
            f"stored response frequencies do not match metrics.json in {ddir}")
    status = _read_json(ddir / "status.json")
    design = _read_json(ddir / "design.json")
    key = status.get("key")
    mesh_id = solve_hash = None
    identity_reason = "status.key is absent"
    if isinstance(key, str):
        parts = key.split("-")
        if len(parts) == 3 and parts[0] == design_hash:
            mesh_id, solve_hash = parts[1], parts[2]
            identity_reason = None
        else:
            identity_reason = f"status.key not <design>-<mesh>-<solve>: {key!r}"
    return {
        "design_dir": ddir,
        "metrics": metrics,
        "response": resp,
        "status": status,
        "design": design,
        "mesh_id": mesh_id,
        "solve_hash": solve_hash,
        "identity_reason": identity_reason,
    }


# --------------------------------------------------------------------------- identities


def _gate_audit_module():
    path = REPO_ROOT / "tools" / "rescore" / "gate_audit.py"
    name = "hrns_wp4_gate_audit"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise MissingInputError(f"cannot load gate_audit from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _source_id(brief) -> str:
    from hornlab_search.metrics.evidence import artifact_id

    raw = brief.raw.get("brief")
    raw_brief = raw if isinstance(raw, dict) else {}
    payload = {
        "brief_name": brief.name,
        "source": raw_brief.get("source"),
        "driver": raw_brief.get("driver"),
        "target": {
            "f0_hz": getattr(brief.target, "f0_hz", None),
            "band_lo_hz": getattr(brief.target, "band_lo_hz", None),
            "band_hi_hz": getattr(brief.target, "band_hi_hz", None),
            "loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
            "driver_exit_radius_mm": getattr(brief.target, "driver_exit_radius_mm", None),
        },
    }
    return artifact_id("source", payload)


def _brief_identity(brief, objective_version) -> dict:
    return {
        "brief_name": brief.name,
        "objective_version": int(objective_version)
        if objective_version is not None else None,
        "f0_hz": getattr(brief.target, "f0_hz", None),
        "band_hi_hz": getattr(brief.target, "band_hi_hz", None),
        "loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
    }


def _brief_key(identity: dict) -> str:
    return "|".join(str(identity.get(key)) for key in
                    ("brief_name", "objective_version", "f0_hz", "band_hi_hz",
                     "loaded_hi_hz"))


def _driver_f11_hz(brief) -> float | None:
    raw = brief.raw.get("brief")
    raw_brief = raw if isinstance(raw, dict) else {}
    driver = raw_brief.get("driver")
    if not isinstance(driver, dict):
        return None
    radius = driver.get("exit_radius_mm")
    if not isinstance(radius, (int, float)) or isinstance(radius, bool):
        return None
    radius = float(radius)
    if not (math.isfinite(radius) and radius > 0.0):
        return None
    return float(BESSEL_J1P_11 * C_AIR / (2.0 * math.pi * (radius / 1000.0)))


def _gate_f11_hz(ga, brief, metrics) -> float | None:
    stored_f11 = None
    scalars = getattr(metrics, "scalars", None)
    if isinstance(scalars, dict):
        raw = scalars.get("f11_hz")
        if isinstance(raw, (int, float)) and not isinstance(raw, bool):
            candidate = float(raw)
            if math.isfinite(candidate) and candidate > 0.0:
                stored_f11 = candidate
    meta = {
        "loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
        "driver_f11_hz": _driver_f11_hz(brief),
    }
    return ga.resolve_f11_hz(meta, stored_f11)


def _size_fields(stored: dict) -> dict:
    size = stored["status"].get("size_feasibility")
    if not isinstance(size, dict):
        return {"size_volume_mm3": None, "size_max_utilization": None,
                "size_source": None, "size_reason": "size_feasibility missing"}
    volume = size.get("envelope_volume_mm3")
    utilization = size.get("max_utilization")
    return {
        "size_volume_mm3": float(volume) if isinstance(volume, (int, float)) else None,
        "size_max_utilization": float(utilization)
        if isinstance(utilization, (int, float)) else None,
        "size_source": size.get("source"),
        "size_reason": None,
    }


# --------------------------------------------------------------------------- policy families


def _gate_f11_source(brief, metrics) -> str | None:
    if getattr(brief.target, "loaded_hi_hz", None) is not None:
        return "explicit"
    if _driver_f11_hz(brief) is not None:
        return "driver_f11"
    scalars = getattr(metrics, "scalars", None)
    if isinstance(scalars, dict):
        raw = scalars.get("f11_hz")
        if isinstance(raw, (int, float)) and not isinstance(raw, bool):
            candidate = float(raw)
            if math.isfinite(candidate) and candidate > 0.0:
                return "stored_f11"
    return None


def _legacy_policies(brief, metrics, control_min_r: float | None, ga) -> list:
    f11 = _gate_f11_hz(ga, brief, metrics)
    return [
        legacy_v7_policy(brief.target, brief.objective_params.v10.v9, metrics),
        legacy_gate_audit_policy(
            brief.target.f0_effective_hz(), brief.target.band_hi_hz, f11,
            loaded_hi_hz=getattr(brief.target, "loaded_hi_hz", None),
            f11_source=_gate_f11_source(brief, metrics),
        ),
        legacy_bb_h_rule5_policy(control_min_r),
    ]


def _research_variants(row_fx: float, common_lo: float, common_hi: float,
                       common_band) -> list:
    variants = []
    for floor in FLOORS:
        variants.append(research_bounded_policy(
            common_lo, common_hi, r_floor=floor, onset_ratio=1.6, lfp_threshold=0.2,
            common_band_hz=common_band,
            policy_id=f"research_floor{floor:g}_onset1.6_first_worst",
            name=f"bounded R floor {floor:g}, onset 1.6, first, worst",
        ))
    for ratio in ONSET_RATIOS:
        variants.append(research_bounded_policy(
            common_lo, common_hi, r_floor=0.5, onset_ratio=ratio, lfp_threshold=0.2,
            common_band_hz=common_band,
            policy_id=f"research_onset{ratio:g}_floor0.5_first_worst",
            name=f"bounded R floor 0.5, onset {ratio:g}, first, worst",
        ))
    variants.append(research_bounded_policy(
        common_lo, common_hi, r_floor=0.5, onset_ratio=1.6, lfp_threshold=0.2,
        onset_rule="sustained",
        sustained={"min_dwell_octaves": 0.5, "max_gap_octaves": 0.5},
        common_band_hz=common_band,
        policy_id="research_floor0.5_onset1.6_sustained_worst",
        name="bounded R floor 0.5, onset 1.6, sustained, worst",
    ))
    integrated = research_bounded_policy(
        common_lo, common_hi, r_floor=0.5, onset_ratio=1.6, lfp_threshold=0.2,
        common_band_hz=common_band,
        uncertainty={"deficit_mode": "integrated"},
        policy_id="research_floor0.5_onset1.6_first_integrated",
        name="bounded R floor 0.5, onset 1.6, first, integrated",
    )
    variants.append(integrated)
    return [replace(spec, crossover_hz=float(row_fx)) for spec in variants]


# --------------------------------------------------------------------------- row computation


def _load_row(job: str, run_rel: str, design_hash: str, expected_j: float | None,
              brief, brief_source: str, ga) -> dict:
    run_dir = REPO_ROOT / run_rel
    if not run_dir.is_dir():
        raise MissingInputError(f"run directory is missing: {run_dir}")
    stored = _read_stored(run_dir, design_hash)
    replay = replay_run_dir(run_dir, design_hash, brief=brief)
    if replay.status != STATUS_EXACT_COMPLETE:
        raise RuntimeError(
            f"{job}: replay status {replay.status} != {STATUS_EXACT_COMPLETE} "
            f"(reasons={replay.reasons})"
        )
    if replay.j is None:
        raise RuntimeError(f"{job}: replay returned no J")
    if expected_j is not None and replay.j != expected_j:
        raise AssertionError(
            f"{job}: replay J {replay.j!r} != frozen historical J {expected_j!r} "
            f"(delta {replay.j - expected_j!r})"
        )
    metrics = stored["metrics"]
    resp = stored["response"]
    freqs = np.asarray(resp.freqs_hz, dtype=float)
    z_real = np.asarray(metrics.z_throat_real, dtype=float)
    z_complex = np.asarray(resp.z_throat, dtype=complex)
    source_spec = SourcePortSpec.from_response(resp)
    loading = build_loading_result(
        resp, source_spec,
        LoadingMeasurementSpec(
            evaluation_band_hz=(float(freqs[0]), float(freqs[-1])),
            r_min=0.5,
            lfp_thresholds=(0.2, 0.5, 0.7),
        ),
    )
    size = _size_fields(stored)
    identity = _brief_identity(brief, replay.objective_version)
    terms = dict(replay.terms or {})
    weights = dict(replay.weights or {})
    load_contribution = float(
        weights.get("load", 0.0)
        * float(terms.get("load", 0.0))
        * float(getattr(brief.objective_params.v10.v9, "tolerances", {}).get("load", 1.0))
    )
    return {
        "job": job,
        "run_rel": run_rel,
        "design_hash": design_hash,
        "brief": brief,
        "brief_source": brief_source,
        "metrics": metrics,
        "stored": stored,
        "loading": loading,
        "freqs": freqs,
        "z_real": z_real,
        "r_ref": z_real,
        "z_complex": z_complex,
        "source_id": _source_id(brief),
        "brief_identity": identity,
        "brief_key": _brief_key(identity),
        "objective_version": replay.objective_version,
        "status": replay.status,
        "j": float(replay.j),
        "expected_j": expected_j,
        "stored_j": replay.stored_j,
        "parity_delta": replay.parity_delta,
        "terms": terms,
        "weights": weights,
        "load_term": float(terms.get("load", 0.0)),
        "load_contribution": load_contribution,
        "j_minus_load": float(replay.j - load_contribution),
        "directivity_roughness": (
            float(terms["di_roughness"])
            if isinstance(terms.get("di_roughness"), (int, float))
            and not isinstance(terms.get("di_roughness"), bool) else None
        ),
        "f_min_hz": float(freqs[0]),
        "f_max_hz": float(freqs[-1]),
        "f_x_hz": float(brief.target.f0_effective_hz()),
        "band_hi_hz": float(brief.target.band_hi_hz),
        "loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
        "size": size,
        "source_validity_band_hz": source_spec.validity_band_hz,
        "source_missing": list(source_spec.missing),
        "mesh_id": stored["mesh_id"],
        "solve_hash": stored["solve_hash"],
        "identity_reason": stored["identity_reason"],
        "design": stored["design"],
        "replay": replay,
    }


def _common_band(rows: list[dict]) -> dict:
    """Common sampled band per source/model identity (never a shorter per-row window)."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["source_id"], []).append(row)
    out = {}
    for source_id, members in groups.items():
        lows = [max(float(m["f_x_hz"]), float(m["f_min_hz"])) for m in members]
        highs = [float(m["f_max_hz"]) for m in members]
        lo, hi = max(lows), min(highs)
        valid = hi > lo
        validity = {}
        validity_band = None
        for m in members:
            band = m["source_validity_band_hz"]
            if band is not None:
                validity_band = [float(band[0]), float(band[1])]
                break
        if validity_band is None:
            validity = {
                "validity_band_hz": None,
                "common_band_covered_by_validity": None,
                "reason": "validity_band_hz missing from stored Response.meta",
                "label": LABELS["unresolved"],
            }
        else:
            covered = validity_band[0] <= lo and validity_band[1] >= hi
            validity = {
                "validity_band_hz": validity_band,
                "common_band_covered_by_validity": bool(covered),
                "reason": None if covered else "common band extends outside source validity",
                "label": LABELS["inferred"],
            }
        out[source_id] = {
            "source_id": source_id,
            "brief_identity": members[0]["brief_identity"],
            "common_band_hz": [lo, hi] if valid else None,
            "rows": [m["job"] for m in members],
            "per_row_coverage": {
                m["job"]: {
                    "f_min_hz": m["f_min_hz"],
                    "f_max_hz": m["f_max_hz"],
                    "coverage_fraction": (
                        math.log(min(m["f_max_hz"], hi) / max(m["f_min_hz"], lo))
                        / math.log(m["f_max_hz"] / m["f_min_hz"])
                    ) if (m["f_max_hz"] > m["f_min_hz"]
                          and min(m["f_max_hz"], hi) > max(m["f_min_hz"], lo))
                    else None,
                    "coverage_basis": "log_frequency",
                }
                for m in members
            },
            **validity,
            "reason": None if valid else "no common band across the model's rows",
            "label": LABELS["inferred"] if valid else LABELS["unresolved"],
        }
    return out


# --------------------------------------------------------------------------- analysis


def _rank(values: list[tuple[str, float]], higher_is_better: bool) -> dict:
    ordered = sorted(
        ((job, value) for job, value in values if value is not None),
        key=lambda item: item[1],
        reverse=higher_is_better,
    )
    return {job: rank + 1 for rank, (job, _) in enumerate(ordered)}


def _rank_stability(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["brief_key"], []).append(row)
    out = {}
    for key, members in groups.items():
        if len(members) < 2:
            out[key] = {
                "brief_identity": members[0]["brief_identity"],
                "n_rows": len(members),
                "status": LABELS["unresolved"],
                "reason": "single row in this brief/objective identity; no rank",
            }
            continue
        rank_j = _rank([(m["job"], m["j"]) for m in members], higher_is_better=False)
        rank_load = _rank([(m["job"], m["load_term"]) for m in members],
                          higher_is_better=False)
        rank_minr = _rank([(m["job"], m["min_r_common"]) for m in members],
                          higher_is_better=True)
        rank_nonload = _rank([(m["job"], m["j_minus_load"]) for m in members],
                             higher_is_better=False)
        jobs = sorted(rank_j)
        deltas = {
            job: {
                "rank_j": rank_j[job],
                "rank_load": rank_load.get(job),
                "rank_min_r_common": rank_minr.get(job),
                "rank_nonload": rank_nonload.get(job),
                "j_minus_minr": rank_j[job] - rank_minr[job]
                if job in rank_minr else None,
            }
            for job in jobs
        }
        top_j = min(rank_j.items(), key=lambda item: item[1])[0]
        top_minr = (
            min(rank_minr.items(), key=lambda item: item[1])[0]
            if rank_minr else None
        )
        out[key] = {
            "brief_identity": members[0]["brief_identity"],
            "n_rows": len(members),
            "ranks": deltas,
            "top_by_j": top_j,
            "top_by_common_band_min_r": top_minr,
            "top_changes": bool(top_minr is not None and top_j != top_minr),
            "status": "ranked_within_identity",
            "reason": "J is never ranked across objective/brief identities",
        }
    return out


def _pareto_rank(points: list[dict]) -> list[str]:
    """Non-dominated set: min_r (max), directivity roughness (min), size (min)."""
    frontier = []
    for point in points:
        dominated = False
        for other in points:
            if other is point:
                continue
            at_least = (
                other["loading_min_r"] >= point["loading_min_r"]
                and other["directivity_roughness"] <= point["directivity_roughness"]
                and other["size_volume_mm3"] <= point["size_volume_mm3"]
            )
            strictly = (
                other["loading_min_r"] > point["loading_min_r"]
                or other["directivity_roughness"] < point["directivity_roughness"]
                or other["size_volume_mm3"] < point["size_volume_mm3"]
            )
            if at_least and strictly:
                dominated = True
                break
        if not dominated:
            frontier.append(point["job"])
    return sorted(frontier)


def _pareto(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["brief_key"], []).append(row)
    out = {}
    for key, members in groups.items():
        points = []
        unresolved = []
        for m in members:
            if (m["min_r_common"] is None or m["size"]["size_volume_mm3"] is None
                    or m["directivity_roughness"] is None):
                unresolved.append(m["job"])
                continue
            points.append({
                "job": m["job"],
                "loading_min_r": float(m["min_r_common"]),
                "directivity_roughness": float(m["directivity_roughness"]),
                "j_minus_load": float(m["j_minus_load"]),
                "size_volume_mm3": float(m["size"]["size_volume_mm3"]),
            })
        if not points:
            out[key] = {
                "brief_identity": members[0]["brief_identity"],
                "frontier": [],
                "points": [],
                "unresolved": unresolved,
                "label": LABELS["unresolved"],
                "reason": "no row has loading, directivity and size values",
            }
            continue
        frontier = _pareto_rank(points)
        out[key] = {
            "brief_identity": members[0]["brief_identity"],
            "objectives": {
                "loading_min_r": "maximise (common-band min Re z)",
                "directivity_roughness": "minimise (raw di_roughness term, non-load)",
                "size_volume_mm3": "minimise (mesh envelope volume)",
            },
            "frontier": frontier,
            "points": points,
            "unresolved": unresolved,
            "label": LABELS["inferred"],
            "reason": "same-identity Pareto only; J is not comparable across identities",
        }
    return out


def _j_terms(rows: list[dict]) -> dict:
    out = {}
    for row in rows:
        weighted = {
            key: float(row["weights"].get(key, 0.0)) * float(value)
            for key, value in row["terms"].items()
        }
        out[row["job"]] = {
            "j": row["j"],
            "terms": {key: float(value) for key, value in row["terms"].items()},
            "weights": {key: float(value) for key, value in row["weights"].items()},
            "weighted_terms": weighted,
            "load_term": row["load_term"],
            "load_contribution": row["load_contribution"],
            "j_minus_load": row["j_minus_load"],
            "label": LABELS["replayed"],
        }
    return out


def _matching_proxy(rows: list[dict]) -> dict:
    out = {}
    for row in rows:
        mismatch = plane_wave_mismatch(row["z_complex"])
        finite = mismatch[np.isfinite(mismatch)]
        if finite.size == 0:
            out[row["job"]] = {
                "plane_wave_mismatch": None,
                "reason": "no finite |Gamma|",
                "label": LABELS["unresolved"],
            }
            continue
        out[row["job"]] = {
            "plane_wave_mismatch_min": float(np.min(finite)),
            "plane_wave_mismatch_median": float(np.median(finite)),
            "plane_wave_mismatch_max": float(np.max(finite)),
            "valid_for_reflectance_claim": False,
            "valid_where": "none: the throat cap is not a validated plane-wave port",
            "label": LABELS["unresolved"],
            "reason": (
                "plane-wave reference mismatch only; not measured reflectance and not "
                "accepted power"
            ),
        }
    return out


def _driver_scenario() -> dict:
    return {
        "available_tiers": [],
        "available_tier_source": "no driver-coupled tier exists in the stored runs",
        "required_tier": None,
        "status": LABELS["unresolved"],
        "reason": (
            "driver-coupled claims require a catalog tier and coupling model; neither is "
            "present for these horn-only stored runs"
        ),
    }


def _independent_validation() -> dict:
    return {
        "available": False,
        "false_rejects": None,
        "false_passes": None,
        "label": LABELS["unresolved"],
        "reason": "no independent acoustic validation or dense-LF measurement exists",
    }


# --------------------------------------------------------------------------- report


def compute_report(repo_root: Path = REPO_ROOT, jobs: list[str] | None = None,
                   extras: bool = True, max_extras: int = MAX_EXTRAS) -> dict:
    global REPO_ROOT
    previous = REPO_ROOT
    REPO_ROOT = Path(repo_root).resolve()
    try:
        ga = _gate_audit_module()
        matched_brief = brief_from_config(REPO_ROOT / CONTROL_BRIEF_RUN / "config.yaml")
        selected = list(MANIFEST)
        if jobs is not None:
            allowed = set(jobs)
            selected = [row for row in MANIFEST if row[0] in allowed]
            if CONTROL_JOB not in allowed:
                # the control-relative bb_h floor needs the control row even when the
                # caller filters the reporting set
                selected.append(next(row for row in MANIFEST if row[0] == CONTROL_JOB))

        extra_specs: list[tuple[str, str, str, None]] = []
        if extras:
            known = {row[1] for row in MANIFEST}
            candidates = []
            for path in sorted((REPO_ROOT / "runs").glob("20261125T*-verify-*")):
                rel = path.relative_to(REPO_ROOT).as_posix()
                if rel in known or not (path / "config.yaml").is_file():
                    continue
                design_hash = _single_design_hash(path)
                if design_hash is None:
                    continue
                candidates.append((path.name, rel, design_hash, None))
            extra_specs = candidates[:max_extras]

        raw_rows: list[dict] = []
        for job, run_rel, design_hash, expected_j in selected:
            brief = matched_brief if job == CONTROL_JOB else brief_from_config(
                REPO_ROOT / run_rel / "config.yaml")
            source = (CONTROL_BRIEF_SOURCE if job == CONTROL_JOB else "run_config")
            raw_rows.append(_load_row(job, run_rel, design_hash, expected_j, brief,
                                      source, ga))
        extra_errors = []
        for job, run_rel, design_hash, expected_j in extra_specs:
            try:
                brief = brief_from_config(REPO_ROOT / run_rel / "config.yaml")
                raw_rows.append(_load_row(job, run_rel, design_hash, expected_j, brief,
                                          "run_config", ga))
            except (MissingInputError, RuntimeError, AssertionError) as exc:
                extra_errors.append({"job": job, "run_dir": run_rel,
                                     "reason": f"{type(exc).__name__}: {exc}"})

        if not raw_rows:
            raise MissingInputError("no rows loaded")

        # Control-relative floor comes from the control row's stored Re(z) at f >= 880.
        control = next(row for row in raw_rows if row["job"] == CONTROL_JOB)
        control_sel = control["freqs"] >= STUDY_FILTER_HZ
        if not control_sel.any() or not np.isfinite(control["r_ref"][control_sel]).any():
            raise MissingInputError("control row has no finite Re(z) at or above 880 Hz")
        control_min_r = float(control["r_ref"][control_sel].min())

        common = _common_band(raw_rows)
        for row in raw_rows:
            group = common[row["source_id"]]
            lo, hi = group["common_band_hz"] if group["common_band_hz"] else (
                row["f_min_hz"], row["f_max_hz"])
            sel = (row["freqs"] >= lo) & (row["freqs"] <= hi)
            finite = sel & np.isfinite(row["r_ref"])
            row["common_band_hz"] = [lo, hi]
            row["min_r_common"] = (
                float(np.min(row["r_ref"][finite])) if finite.any() else None
            )
            row["min_r_common_hz"] = (
                float(row["freqs"][np.flatnonzero(finite)[
                    int(np.argmin(row["r_ref"][finite]))]])
                if finite.any() else None
            )

        policy_results: list[dict] = []
        all_outcomes = []
        parity: dict[str, dict] = {}
        policy_registry: dict[str, dict] = {}
        for row in raw_rows:
            brief = row["brief"]
            metrics = row["metrics"]
            loading = row["loading"]
            legacy = _legacy_policies(brief, metrics, control_min_r, ga)
            common_lo, common_hi = row["common_band_hz"]
            policies = list(legacy) + _research_variants(
                row["f_x_hz"], common_lo, common_hi, (common_lo, common_hi)
            )
            for policy in policies:
                outcome = evaluate_loading_policy(loading, policy)
                all_outcomes.append(outcome)
                policy_registry[policy.policy_id] = policy_to_dict(policy)
                policy_results.append({
                    "job": row["job"],
                    "source_id": row["source_id"],
                    "brief_key": row["brief_key"],
                    "policy_id": policy.policy_id,
                    "policy_kind": policy.legacy_profile,
                    "policy_fingerprint": policy_fingerprint(policy),
                    "status": outcome.status,
                    "margin_lo": outcome.margin_lo,
                    "margin_hi": outcome.margin_hi,
                    "observed": outcome.observed,
                    "threshold": outcome.threshold,
                    "unit": outcome.unit,
                    "binding_hz": outcome.binding_hz,
                    "support": outcome.support,
                    "coverage": outcome.coverage,
                    "data_quality": outcome.data_quality,
                    "reasons": list(outcome.reasons),
                    "j": row["j"],
                    "load_term": row["load_term"],
                    "load_contribution": row["load_contribution"],
                    "j_minus_load": row["j_minus_load"],
                    "min_r_common": row["min_r_common"],
                    "size_volume_mm3": row["size"]["size_volume_mm3"],
                })
            # exact legacy parity checks on this stored row
            policy = legacy[0]
            parity[row["job"]] = {
                "v7": assert_v7_stored_parity(
                    metrics, brief.target, brief.objective_params.v10.v9,
                    loading, policy,
                ),
            }
            gate_policy = legacy[1]
            band_hi = min(GATE_HARD_BAND_HI_HZ, float(brief.target.band_hi_hz))
            f11 = gate_policy.upper_bound_hz
            parity[row["job"]]["gate_audit"] = assert_gate_audit_parity(
                ga, loading.freqs_hz, loading.r, float(brief.target.f0_effective_hz()),
                f11_hz=f11, band_hi=band_hi,
            )
            parity[row["job"]]["study_rule"] = {
                "filter_hz": STUDY_FILTER_HZ,
                "upper_cap_hz": None,
                "control_min_r": control_min_r,
                "floor": control_min_r - STUDY_FLOOR_OFFSET,
                "min_r": next(
                    outcome for outcome in policy_results
                    if outcome["job"] == row["job"]
                    and outcome["policy_id"] == "legacy_bb_h_rule5"
                )["data_quality"].get("min_r"),
            }

        # Aggregate survival counts and J-term table.
        survival: dict[str, dict] = {}
        for result in policy_results:
            bucket = survival.setdefault(result["policy_id"], {
                "policy_id": result["policy_id"],
                "policy_kind": result["policy_kind"],
                "PASS": 0, "FAIL": 0, "UNRESOLVED": 0, "NOT_APPLICABLE": 0,
                "n": 0,
            })
            bucket[result["status"]] += 1
            bucket["n"] += 1
        manifest_ids = {row[0] for row in MANIFEST}
        survival_manifest: dict[str, dict] = {}
        for result in policy_results:
            if result["job"] not in manifest_ids:
                continue
            bucket = survival_manifest.setdefault(result["policy_id"], {
                "policy_id": result["policy_id"],
                "policy_kind": result["policy_kind"],
                "PASS": 0, "FAIL": 0, "UNRESOLVED": 0, "NOT_APPLICABLE": 0,
                "n": 0,
            })
            bucket[result["status"]] += 1
            bucket["n"] += 1
        aggregate = aggregate_outcomes(all_outcomes) if all_outcomes else None

        h065_bb = next(
            (r for r in policy_results
             if r["job"] == "h065" and r["policy_id"] == "legacy_bb_h_rule5"), None)
        study_replayed = {
            "h065_margin": None if h065_bb is None else h065_bb["observed"],
            "h065_binding_hz": None if h065_bb is None else h065_bb["binding_hz"],
            "h065_status": None if h065_bb is None else h065_bb["status"],
        }
        plan_margin = 0.0270356888417324
        if study_replayed["h065_margin"] is not None:
            study_replayed["plan_reported_margin"] = plan_margin
            study_replayed["representation_delta"] = (
                float(study_replayed["h065_margin"]) - plan_margin
            )
            study_replayed["note"] = (
                "The plan prints the study margin as 0.0270356888417324 (decimal "
                "rendering); the float64 replay of the same rule is "
                "0.027035688841732464. They agree to 15 significant digits; the 6.2e-17 "
                "difference is binary-float representation, not a rule difference."
            )

        report = {
            "schema": SCHEMA,
            "command": (
                ".venv\\Scripts\\python.exe tools/analysis/loading_policy_audit.py "
                "--out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit"
            ),
            "plan": "docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md",
            "plan_sections": ["2.2", "2.3", "2.4", "4.4", "WP4", "9.WP4", "12"],
            "inputs": {
                "manifest": [
                    {"job": job, "run_dir": run_rel, "design_hash": design_hash,
                     "expected_j": expected_j, "label": LABELS["repo_reported"]}
                    for job, run_rel, design_hash, expected_j in MANIFEST
                ],
                "loaded_jobs": [row["job"] for row in raw_rows],
                "extra_jobs": [row["job"] for row in raw_rows
                               if row["job"] not in {m[0] for m in MANIFEST}],
                "extra_errors": extra_errors,
                "control": {
                    "job": CONTROL_JOB,
                    "brief_run": CONTROL_BRIEF_RUN,
                    "brief_source": CONTROL_BRIEF_SOURCE,
                    "brief_name": matched_brief.name,
                    "control_min_r": control_min_r,
                    "study_floor": control_min_r - STUDY_FLOOR_OFFSET,
                    "label": LABELS["replayed"],
                },
            },
            "study_rule": {
                "filter_hz": STUDY_FILTER_HZ,
                "upper_cap_hz": None,
                "floor_offset_r": STUDY_FLOOR_OFFSET,
                "floor": control_min_r - STUDY_FLOOR_OFFSET,
                "description": (
                    "min Re(z) over stored f >= 880 Hz with no upper cap, compared with "
                    "control_min_r - 0.1; positive margin = violation"
                ),
                "label": LABELS["replayed"],
                "replayed": study_replayed,
            },
            "legacy_parity": parity,
            "policies": policy_registry,
            "policy_results": policy_results,
            "survival": survival,
            "survival_manifest": survival_manifest,
            "aggregate": aggregate.to_dict() if aggregate is not None else None,
            "common_band": common,
            "rank_stability": _rank_stability([
                row for row in raw_rows
            ]),
            "pareto": _pareto(raw_rows),
            "j_terms": _j_terms(raw_rows),
            "matching_proxy": _matching_proxy(raw_rows),
            "driver_scenario": _driver_scenario(),
            "independent_validation": _independent_validation(),
            "no_solve_or_calibration": True,
            "labels": LABELS,
        }
        report["counts"] = {
            "rows": len(raw_rows),
            "manifest_rows": len(selected),
            "extras": len(raw_rows) - len(selected),
            "policy_results": len(policy_results),
            "exact_complete": sum(1 for row in raw_rows
                                  if row["status"] == STATUS_EXACT_COMPLETE),
            "legacy_v7_pass": _count(policy_results, "legacy_v7_load", "PASS"),
            "legacy_gate_audit_pass": _count(policy_results, "legacy_gate_audit", "PASS"),
            "legacy_bb_h_rule5_pass": _count(policy_results, "legacy_bb_h_rule5", "PASS"),
            "legacy_bb_h_rule5_fail": _count(policy_results, "legacy_bb_h_rule5", "FAIL"),
            "legacy_bb_h_rule5_manifest_pass": _count_manifest(
                policy_results, "legacy_bb_h_rule5", "PASS", manifest_ids),
            "legacy_bb_h_rule5_manifest_fail": _count_manifest(
                policy_results, "legacy_bb_h_rule5", "FAIL", manifest_ids),
            "research_variants": len({p for p in survival
                                      if p.startswith("research_")}),
        }
        report["_rows"] = raw_rows
        return report
    finally:
        REPO_ROOT = previous


def _single_design_hash(run_dir: Path) -> str | None:
    for sub in ("designs", "verify/designs"):
        base = run_dir / sub
        if not base.is_dir():
            continue
        found = [p for p in sorted(base.iterdir())
                 if p.is_dir() and (p / "metrics.json").is_file()
                 and (p / "response.npz").is_file()]
        if len(found) == 1:
            return found[0].name
        if len(found) > 1:
            return None
    return None


def _count(results: list[dict], policy_id: str, status: str) -> int:
    return sum(1 for r in results if r["policy_id"] == policy_id and r["status"] == status)


def _count_manifest(results: list[dict], policy_id: str, status: str,
                    manifest_ids: set[str]) -> int:
    return sum(
        1 for r in results
        if r["policy_id"] == policy_id and r["status"] == status
        and r["job"] in manifest_ids
    )


# --------------------------------------------------------------------------- writers

CSV_FIELDS = (
    "job", "run_dir", "design_hash", "source_id", "brief_name", "objective_version",
    "policy_id", "policy_kind", "policy_fingerprint", "status", "margin_lo", "margin_hi",
    "observed", "threshold", "unit", "binding_hz", "support", "coverage_fraction",
    "n_samples", "n_finite", "reasons", "j", "load_term", "load_contribution",
    "j_minus_load", "min_r_common", "min_r_common_hz", "size_volume_mm3",
    "evidence_origin",
)


def _num(value) -> str:
    if value is None:
        return ""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not math.isfinite(value):
        return ""
    return repr(value)


def _csv_cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return _num(value)
    return str(value)


def write_policy_table(path: Path, report: dict) -> None:
    rows = {(row["job"]): row for row in report["_rows"]}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_FIELDS),
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for result in report["policy_results"]:
            row = rows[result["job"]]
            coverage = result.get("coverage") or {}
            writer.writerow({
                "job": result["job"],
                "run_dir": row["run_rel"],
                "design_hash": row["design_hash"],
                "source_id": result["source_id"],
                "brief_name": row["brief_identity"]["brief_name"],
                "objective_version": _csv_cell(row["objective_version"]),
                "policy_id": result["policy_id"],
                "policy_kind": result["policy_kind"],
                "policy_fingerprint": result["policy_fingerprint"],
                "status": result["status"],
                "margin_lo": _num(result["margin_lo"]),
                "margin_hi": _num(result["margin_hi"]),
                "observed": _num(result["observed"]),
                "threshold": _num(result["threshold"]),
                "unit": result["unit"],
                "binding_hz": _num(result["binding_hz"]),
                "support": result["support"],
                "coverage_fraction": _num(coverage.get("span_fraction")),
                "n_samples": _csv_cell(coverage.get("n_samples")),
                "n_finite": _csv_cell(coverage.get("n_finite")),
                "reasons": "|".join(result.get("reasons") or []),
                "j": _num(result["j"]),
                "load_term": _num(result["load_term"]),
                "load_contribution": _num(result["load_contribution"]),
                "j_minus_load": _num(result["j_minus_load"]),
                "min_r_common": _num(result["min_r_common"]),
                "min_r_common_hz": _num(row.get("min_r_common_hz")),
                "size_volume_mm3": _num(result["size_volume_mm3"]),
                "evidence_origin": LABELS["replayed"],
            })


def write_ranks(path: Path, report: dict) -> None:
    fields = ("brief_key", "brief_name", "objective_version", "n_rows", "job",
              "rank_j", "rank_load", "rank_min_r_common", "rank_nonload",
              "j_minus_minr")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields), lineterminator="\n")
        writer.writeheader()
        for key, group in report["rank_stability"].items():
            identity = group.get("brief_identity") or {}
            for job, ranks in (group.get("ranks") or {}).items():
                writer.writerow({
                    "brief_key": key,
                    "brief_name": identity.get("brief_name"),
                    "objective_version": _csv_cell(identity.get("objective_version")),
                    "n_rows": group.get("n_rows"),
                    "job": job,
                    **{name: _csv_cell(ranks.get(name)) for name in fields[5:]},
                })


def write_pareto(path: Path, report: dict) -> None:
    fields = ("brief_key", "brief_name", "objective_version", "job", "loading_min_r",
              "directivity_roughness", "j_minus_load", "size_volume_mm3",
              "pareto_frontier")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields), lineterminator="\n")
        writer.writeheader()
        for key, group in report["pareto"].items():
            identity = group.get("brief_identity") or {}
            frontier = set(group.get("frontier") or [])
            for point in group.get("points") or []:
                writer.writerow({
                    "brief_key": key,
                    "brief_name": identity.get("brief_name"),
                    "objective_version": _csv_cell(identity.get("objective_version")),
                    "job": point["job"],
                    "loading_min_r": _num(point["loading_min_r"]),
                    "directivity_roughness": _num(point["directivity_roughness"]),
                    "j_minus_load": _num(point["j_minus_load"]),
                    "size_volume_mm3": _num(point["size_volume_mm3"]),
                    "pareto_frontier": point["job"] in frontier,
                })


def _fmt(value, digits=17) -> str:
    """Shortest round-trip float text (``repr``); missing is ``null``, never zero."""
    if value is None:
        return "null"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not math.isfinite(number):
        return "null"
    return repr(number)


def _terminal_lines(report: dict) -> list[str]:
    rows = {row["job"]: row for row in report["_rows"]}
    lines = []
    lines.append(f"schema={SCHEMA} rows={report['counts']['rows']} "
                 f"manifest={report['counts']['manifest_rows']} "
                 f"extras={report['counts']['extras']} "
                 f"policy_results={report['counts']['policy_results']}")
    lines.append(f"control_min_r={_fmt(report['inputs']['control']['control_min_r'])} "
                 f"study_floor={_fmt(report['study_rule']['floor'])}")
    for job in ("control", "h065", "h065_th025", "h065_ri022"):
        if job not in rows:
            continue
        row = rows[job]
        v7 = next(r for r in report["policy_results"]
                  if r["job"] == job and r["policy_id"] == "legacy_v7_load")
        gate = next(r for r in report["policy_results"]
                    if r["job"] == job and r["policy_id"] == "legacy_gate_audit")
        bbh = next(r for r in report["policy_results"]
                   if r["job"] == job and r["policy_id"] == "legacy_bb_h_rule5")
        lines.append(
            f"{job}: J={_fmt(row['j'])} load={_fmt(row['load_term'])} "
            f"v7={v7['status']} raw={_fmt(v7['observed'])} "
            f"gate={gate['status']} lfp20={_fmt(gate['data_quality'].get('lfp20_hz'))} "
            f"minR={_fmt(gate['data_quality'].get('rez_min_from_fx'))} "
            f"bb_h={bbh['status']} margin={_fmt(bbh['observed'])} "
            f"@{_fmt(bbh['binding_hz'])}"
        )
    for policy_id in sorted(report.get("survival_manifest", report["survival"])):
        bucket = report.get("survival_manifest", report["survival"])[policy_id]
        lines.append(
            f"{policy_id}: PASS={bucket['PASS']} FAIL={bucket['FAIL']} "
            f"UNRESOLVED={bucket['UNRESOLVED']} NOT_APPLICABLE={bucket['NOT_APPLICABLE']}"
        )
    lines.append(
        "labels: repo reported / replayed / inferred / unresolved; "
        "no solve, no calibration, no production wiring"
    )
    return lines


README_HEADER = """# Loading-policy audit (WP4, research only)

CPU-only audit of the loading policies that already exist in this repository. It evaluates the
frozen 16-row bb_h sweep manifest from `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` section 2.4
plus a bounded set of other stored verify runs. **No solve, no mesher, no GPU, no calibration and
no production wiring occurred.** Every J is replayed from the stored run directories.

## Exact command

```powershell
.venv\\Scripts\\python.exe tools/analysis/loading_policy_audit.py --out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit
```

## Inputs

- Plan: `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` sections 2.2, 2.3, 2.4, 4.4, WP4.
- Manifest: 16 frozen `runs/20261125T*` / control rows, with the historical `[repo reported]` J.
- Loaded rows ({n_rows}): `{loaded_jobs}`.
- Extra rows: the first `{n_extras}` other single-design `runs/20261125T*-verify-*` rows that
  carry a `config.yaml` (deterministic sorted order). {n_extras} loaded; {n_extra_errors} skipped.
  Extra run dirs: `{extra_runs}`.
- Control brief: reconstructed from `{control_brief_run}/config.yaml`
  (`brief_source = reconstructed_from_matched_run`).
- No driver catalog tier is available, so driver-coupled claims are `[unresolved]`.

## Evidence labels

- `[repo reported]` - the historical J values frozen in the plan / bb_h evidence.
- `[replayed]` - J and diagnostics recomputed here from stored `response.npz` + `metrics.json`.
- `[inferred]` - common bands, ranks, Pareto frontiers and comparisons.
- `[unresolved]` - physical significance, plane-wave matching proxy as reflectance, driver
  tiers, and independent validation. None of these were measured here.

## Terminal output

```text
{terminal}
```

## Exact legacy parity (must hold)

| Job | Replayed J | v7 load term | v7 status | gate_audit | study rule margin | study rule status |
|---|---:|---:|---|---|---:|---|
{parity_table}

- v7 raw penalties are asserted equal to `scalar_v7._load_v7` on every loaded row.
- `gate_audit` results are asserted equal to `tools/rescore/gate_audit.gate_loading`
  (status, unresolved flag, reason, LFP20/50/70, loaded window, Re(z) at F_X and its minimum)
  by loading the tool with `importlib.util.spec_from_file_location`.
- The study rule's h065 failure is the frozen `+0.0270356888417324` at `896.28 Hz`.
  The float64 replay of `control_min - 0.1 - min_r` is `{h065_margin}`. The plan prints the
  decimal rendering `0.0270356888417324`; the 6.2e-17 difference is binary-float
  representation, not a rule difference. The target was not adjusted.

## Policy semantics kept separate

1. `legacy_v7_load`: `max(0, log2(1.6*LFP20/F_X)) + max(0, 0.5 - min Re z)` over
   `[F_X, min(band_hi, f11)]`; `_first_crossing_hz`; no clipping.
2. `legacy_gate_audit`: Boolean gate with `LFP20*1.6 <= F_X` and `Re z >= 0.50` over
   `[F_X, min(8000, band_hi, f11)]`; `gate_audit.crossing_freq` requires an all-finite grid.
3. `legacy_bb_h_rule5`: `min Re z(f >= 880, no upper cap) >= control_min - 0.1`.
4. `research_bounded`: explicit common band, floor, onset rule, coverage and uncertainty;
   missing data is `UNRESOLVED`, never `PASS`; explicit exclusion is the only
   `NOT_APPLICABLE`.

## Sensitivity grid

- Re(z) floors: 0.3 / 0.4 / 0.5 / 0.6 / 0.7 (absolute).
- Onset ratios: 1 / 1.25 / 1.4 / 1.6 / 2.
- First crossing vs sustained onset (0.5 octave dwell, 0.5 octave max gap).
- Worst-band shortfall vs ln-frequency-weighted integrated deficit.
- Common band per source/model identity; a shorter window is never rewarded.

## Survival counts

Frozen 16-row manifest only. Counts over all loaded rows (manifest + extras) are in
`summary.json` under `survival`.

{table_survival}

## Ranks and Pareto

- `ranks.csv`: J / load / common-band min Re(z) / non-load ranks **within one brief+objective
  identity only**. Raw J is never ranked across identities.
- `pareto.csv`: loading (common-band min Re z, maximise), non-load directivity
  (`di_roughness`, minimise) and size (envelope volume, minimise), per identity.
- {rank_note}

## Unresolved items

- Dense-LF physical significance of the 896.28 Hz near-cutoff dip: `[unresolved]`.
- Plane-wave matching proxy (`|Gamma|`) is a reference mismatch on a non-planar throat cap, not
  measured reflectance; `valid_for_reflectance_claim = false`; `[unresolved]`.
- Driver-coupled robustness (`driver_scenario`): `[unresolved]`, no catalog tier.
- False rejects/passes versus independent validation: `[unresolved]`, none available.
- Source/model validity bands are absent from stored `Response.meta`; common-band validity
  coverage is `[unresolved]`.
"""


def write_readme(path: Path, report: dict, terminal: list[str], rank_note: str) -> None:
    rows = {row["job"]: row for row in report["_rows"]}
    parity_lines = []
    for job in ("control", "h065", "h065_th025", "h065_ri022"):
        if job not in rows:
            continue
        row = rows[job]
        v7 = next(r for r in report["policy_results"]
                  if r["job"] == job and r["policy_id"] == "legacy_v7_load")
        gate = next(r for r in report["policy_results"]
                    if r["job"] == job and r["policy_id"] == "legacy_gate_audit")
        bbh = next(r for r in report["policy_results"]
                   if r["job"] == job and r["policy_id"] == "legacy_bb_h_rule5")
        parity_lines.append(
            f"| `{job}` | {_fmt(row['j'])} | {_fmt(row['load_term'])} | {v7['status']} "
            f"| {gate['status']} | {_fmt(bbh['observed'])} | {bbh['status']} |"
        )
    survival_lines = ["| Policy | PASS | FAIL | UNRESOLVED | NOT_APPLICABLE | n |",
                      "|---|---:|---:|---:|---:|---:|"]
    manifest_survival = report.get("survival_manifest", report["survival"])
    for policy_id in sorted(manifest_survival):
        bucket = manifest_survival[policy_id]
        survival_lines.append(
            f"| `{policy_id}` | {bucket['PASS']} | {bucket['FAIL']} | "
            f"{bucket['UNRESOLVED']} | {bucket['NOT_APPLICABLE']} | {bucket['n']} |"
        )
    text = README_HEADER.format(
        n_extras=report["counts"]["extras"],
        n_extra_errors=len(report["inputs"]["extra_errors"]),
        n_rows=report["counts"]["rows"],
        loaded_jobs=", ".join(row["job"] for row in report["_rows"]),
        extra_runs=(
            ", ".join(row["run_rel"] for row in report["_rows"]
                      if row["job"] not in {item[0] for item in MANIFEST})
            or "none"
        ),
        control_brief_run=CONTROL_BRIEF_RUN,
        terminal="\n".join(terminal),
        parity_table="\n".join(parity_lines),
        table_survival="\n".join(survival_lines),
        rank_note=rank_note,
        h065_margin=_fmt(report["study_rule"]["replayed"]["h065_margin"]),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="output directory (all writes go here)")
    parser.add_argument("--job", action="append", default=None,
                        help="restrict to a manifest job (repeatable); extras still load")
    parser.add_argument("--no-extras", action="store_true",
                        help="evaluate only the frozen 16-row manifest")
    parser.add_argument("--max-extras", type=int, default=MAX_EXTRAS)
    args = parser.parse_args(argv)

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    report = compute_report(REPO_ROOT, jobs=args.job,
                            extras=not args.no_extras,
                            max_extras=max(0, int(args.max_extras)))
    # internal row payloads are needed by the writers but not serialised into summary.json
    internal_rows = report.pop("_rows", None) or []
    if not internal_rows:
        raise RuntimeError("internal row list missing")
    report["_rows"] = internal_rows

    terminal = _terminal_lines(report)
    terminal.append(
        "wrote policy_table.csv, ranks.csv, pareto.csv, summary.json, README.md to "
        f"{out}"
    )
    for line in terminal:
        print(line)

    write_policy_table(out / "policy_table.csv", report)
    write_ranks(out / "ranks.csv", report)
    write_pareto(out / "pareto.csv", report)

    rank_groups = report["rank_stability"]
    top_changes = [key for key, group in rank_groups.items()
                   if group.get("top_changes")]
    rank_note = (
        f"{len(rank_groups)} brief/objective identity groups were ranked; "
        f"{len(top_changes)} change their top row when switching from J to common-band "
        "min Re(z). J was never ranked across groups."
    )

    write_readme(out / "README.md", report, terminal, rank_note)

    summary = dict(report)
    summary.pop("_rows", None)
    summary["outputs"] = {
        "policy_table.csv": "one row per job x policy",
        "ranks.csv": "within-identity ranks only",
        "pareto.csv": "within-identity Pareto sets",
        "README.md": "this report",
    }
    write_sidecar(out / "summary.json", summary)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
