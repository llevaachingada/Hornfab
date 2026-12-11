"""Read-only evidence and identity helpers for the Home campaign C1 gate/resume scripts.

Owned by the C1 lane (docs/evidence/campaign_home_2026-12-11). No writes, no subprocess, no
solver/backend import: every function answers "what does this run artifact actually prove?" from
``run.json``, ``provenance.json``, ``config.yaml``, ``search.ndjson`` and ``cma/strict_state.json``.

Identity rules (frozen contracts and the 2026-12-11 parent amendment):

* ``config_sha`` is the canonical ``hornlab_search.search.rundir.config_sha`` of the resolved config
  dict. ``run.json.config`` is that resolved dict; ``run_dir/config.yaml`` is its snapshot.
* Brief identity is the canonical, path-free ``objective.replay.brief_content_hash`` recomputed from
  the resolved brief. A provenance ``brief_content_hash`` is compared ONLY when the entry carries
  ``brief_content_hash_schema`` (``brief-content-v1``). Pre-D15 entries carry the older mixed-key
  fallback value and no schema; they are recorded but never compared.
* fitness, objective version and source/fidelity are separate fields. They are never collapsed into
  one number and never ranked across cohorts.
* A row is a *valid* observation only when ``ok is True``, ``design_hash`` is non-empty, and
  ``objective`` is finite. Rows are deduplicated by design hash; identical duplicates are counted,
  conflicting duplicates are excluded and reported.
* A strict checkpoint is *coherent* only when its identity matches the resolved config, its counters
  are internally consistent, its last told generation is complete, and it records no pending
  generation. Extra untold rows below one population are uncommitted work; the strict protocol
  replays them from the cache on resume. ``run.json.status`` is recorded, never used as authority.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path

BRIEF_CONTENT_SCHEMA = "brief-content-v1"
GATE_SCHEMA = "campaign-gate-v2"
STRICT_PROTOCOL = "strict-cma-v1"
STRICT_CODE = "hornlab_search.search.cma/strict/1"
#: Mirrors hornlab_search.search.home_fitness; asserted against the module in the C1 tests.
FITNESS_CAP = 500.0
UNMEASURED_FITNESS = 700.0
#: The frozen P4 screen-continuation margin (not a verify-significance threshold).
SCREEN_MARGIN_DEG = 0.10

SOLVE_SOURCE_FIELDS = ("backend", "angle_count", "balloon", "balloon_points_screen",
                       "balloon_points_verify", "distance_m", "cuda_fused", "freq_grid",
                       "source_profile_alpha", "screen_grid")


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def read_ndjson(path: Path) -> tuple[list[dict], list[str]]:
    """Parse one JSON object per line. Returns ``(rows, errors)``; a bad line is reported, not
    silently dropped."""
    p = Path(path)
    if not p.is_file():
        return [], [f"missing {p}"]
    rows: list[dict] = []
    errors: list[str] = []
    try:
        text = p.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return [], [f"unreadable {p}: {type(exc).__name__}: {exc}"]
    for i, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            errors.append(f"line {i}: {type(exc).__name__}: {exc}")
            continue
        if not isinstance(row, dict):
            errors.append(f"line {i}: not a JSON object")
            continue
        rows.append(row)
    return rows, errors


def finite(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def config_sha(raw: dict) -> str:
    """The production config identity (one rule everywhere)."""
    from hornlab_search.search.rundir import config_sha as canonical

    return canonical(raw)


def resolved_brief(raw: dict) -> dict | None:
    if not isinstance(raw, dict):
        return None
    brief = raw.get("brief")
    if not isinstance(brief, dict):
        return None
    # ``brief_from_config`` may wrap the resolved brief as {"config": path, "brief": {...}}.
    if set(brief) <= {"config", "brief"} and isinstance(brief.get("brief"), dict):
        return brief["brief"]
    return brief


def brief_content_hash(brief: dict) -> tuple[str | None, str, str | None]:
    """``(hash, field, error)`` using the canonical D-15 helper; never a local re-implementation."""
    try:
        from hornlab_search.objective.replay import brief_content_hash as canonical
    except Exception as exc:  # noqa: BLE001 - the caller types the refusal
        return None, "unavailable", f"canonical brief helper unavailable: {type(exc).__name__}: {exc}"
    try:
        value = canonical(brief)
    except Exception as exc:  # noqa: BLE001
        return None, "unavailable", f"canonical brief hash failed: {type(exc).__name__}: {exc}"
    if not isinstance(value, str) or not value:
        return None, "unavailable", "canonical brief hash returned an empty value"
    return value, "recomputed:objective.replay.brief_content_hash(resolved brief)", None


def identity_from_meta(run_meta: dict, provenance: dict | None = None,
                       expected_raw: dict | None = None) -> dict:
    """Resolve and cross-check one run's identity. Returns typed problems, never raises."""
    problems: list[str] = []
    raw = run_meta.get("config") if isinstance(run_meta, dict) else None
    if not isinstance(raw, dict) or not raw:
        problems.append("run.json has no resolved config block")
        raw = {}
    stored_sha = run_meta.get("config_sha")
    recomputed_sha = config_sha(raw) if raw else None
    if stored_sha and recomputed_sha and stored_sha != recomputed_sha:
        problems.append(f"config_sha mismatch: run.json {stored_sha} != recomputed {recomputed_sha}")
    expected_sha = None
    if isinstance(expected_raw, dict) and expected_raw:
        expected_sha = config_sha(expected_raw)
        if expected_sha != (stored_sha or recomputed_sha):
            problems.append(
                f"expected config_sha {expected_sha} != run identity {stored_sha or recomputed_sha}")

    brief = resolved_brief(raw)
    brief_hash = brief_field = brief_error = None
    if brief is None:
        problems.append("resolved brief block is missing")
    else:
        brief_hash, brief_field, brief_error = brief_content_hash(brief)
        if brief_error:
            problems.append(brief_error)
    expected_brief_hash = None
    if isinstance(expected_raw, dict) and expected_raw:
        expected_brief = resolved_brief(expected_raw)
        if expected_brief is None:
            problems.append("expected config has no resolved brief block")
        else:
            expected_brief_hash, _, expected_error = brief_content_hash(expected_brief)
            if expected_error:
                problems.append(f"expected config: {expected_error}")
            elif brief_hash and expected_brief_hash != brief_hash:
                problems.append(
                    f"brief content mismatch: run {brief_hash} != expected {expected_brief_hash}")

    provenance_report = provenance_audit(provenance, brief_hash)
    if provenance_report.get("problem"):
        problems.append(provenance_report["problem"])

    search = raw.get("search") if isinstance(raw.get("search"), dict) else {}
    fitness = "" if search.get("fitness") is None else str(search.get("fitness") or "").strip()
    objective_version = run_meta.get("objective_version")
    if objective_version is None and isinstance(raw.get("objective"), dict):
        objective_version = raw["objective"].get("version")
    fidelity = source_fidelity_identity(run_meta)
    seed = search.get("seed")
    cma_seed = run_meta.get("cma_seed")
    if cma_seed is not None and seed is not None and int(cma_seed) != int(seed):
        problems.append(f"cma_seed mismatch: run.json {cma_seed} != config.search.seed {seed}")
    return {
        "run_id": run_meta.get("run_id"),
        "config_name": run_meta.get("config_name"),
        "mode": run_meta.get("mode"),
        "backend": run_meta.get("backend"),
        "run_json_status": run_meta.get("status"),
        "config_sha": stored_sha or recomputed_sha,
        "config_sha_recomputed": recomputed_sha,
        "expected_config_sha": expected_sha,
        "brief_content_hash": brief_hash,
        "brief_content_hash_field": brief_field,
        "brief_content_hash_schema": BRIEF_CONTENT_SCHEMA if brief_hash else None,
        "expected_brief_content_hash": expected_brief_hash,
        "provenance_brief": provenance_report,
        "seed": seed,
        "cma_seed": cma_seed,
        "algorithm": search.get("algorithm"),
        "fitness": fitness,
        "fitness_id": fitness,
        "fitness_source": "run.json.config.search.fitness",
        "budget_counts": str(search.get("budget_counts") or "new"),
        "infeasible_penalty": str(search.get("infeasible_penalty") or "flat"),
        "error_policy": str(search.get("error_policy") or "legacy"),
        "objective_version": objective_version,
        **fidelity,
        "problems": problems,
    }


def provenance_audit(provenance: dict | None, canonical_brief_hash: str | None) -> dict:
    """Audit the D-15 mixed-key rule: compare only schema-tagged entries."""
    starts = provenance.get("starts") if isinstance(provenance, dict) else None
    entries: list[dict] = []
    for index, start in enumerate(starts or []):
        if not isinstance(start, dict):
            continue
        entries.append({
            "index": index,
            "event": start.get("event"),
            "utc": start.get("utc"),
            "config_sha": start.get("config_sha"),
            "brief_content_hash": start.get("brief_content_hash"),
            "brief_content_hash_schema": start.get("brief_content_hash_schema"),
            "brief_content_hash_reason": start.get("brief_content_hash_reason"),
            "brief_source_sha256": start.get("brief_source_sha256"),
            "brief_source_path": start.get("brief_source_path"),
        })
    pinned = [e for e in entries
              if e.get("brief_content_hash_schema") == BRIEF_CONTENT_SCHEMA
              and e.get("brief_content_hash")]
    legacy = [e for e in entries
              if not e.get("brief_content_hash_schema") and e.get("brief_content_hash")]
    problem = None
    compared_values = sorted({e["brief_content_hash"] for e in pinned})
    if pinned:
        if canonical_brief_hash is None:
            problem = ("provenance has a brief-content-v1 entry but the canonical resolved brief "
                       "hash is unavailable")
        elif len(compared_values) != 1:
            problem = f"provenance brief-content-v1 entries disagree: {compared_values}"
        elif compared_values[0] != canonical_brief_hash:
            problem = (f"provenance brief-content-v1 {compared_values[0]} != canonical resolved "
                       f"{canonical_brief_hash}")
    source_hashes = sorted({e["brief_source_sha256"] for e in entries
                            if e.get("brief_source_sha256")})
    return {
        "entries": entries,
        "pinned_count": len(pinned),
        "legacy_ignored_count": len(legacy),
        "compared": bool(pinned),
        "compared_values": compared_values,
        "legacy_values": sorted({e["brief_content_hash"] for e in legacy}),
        "source_sha256_values": source_hashes,
        "field_used": ("provenance.brief_content_hash (schema brief-content-v1)" if pinned
                       else "recomputed canonical resolved brief; pre-D15 provenance value ignored"),
        "problem": problem,
    }


def source_fidelity_identity(run_meta: dict) -> dict:
    """A typed cohort pin for source + fidelity: mode, grid, mesh caps and solve-source settings.

    This is an orchestration identity, not an acoustic claim: it names the fields so two arms are
    only compared when they were produced by the same fidelity tier and source settings.
    """
    raw = run_meta.get("config") if isinstance(run_meta, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    solve = raw.get("solve") if isinstance(raw.get("solve"), dict) else {}
    brief = resolved_brief(raw) or {}
    payload = {
        "mode": run_meta.get("mode"),
        "backend": run_meta.get("backend"),
        "grid": raw.get("grid"),
        "mesh": raw.get("mesh"),
        "solve": {k: solve.get(k) for k in SOLVE_SOURCE_FIELDS},
        "brief_source": brief.get("source"),
    }
    digest = sha256_text(canonical_json(payload))[:16]
    return {
        "source_fidelity_id": digest,
        "source_fidelity_fields": ["mode", "backend", "grid", "mesh", "solve.*", "brief.source"],
        "source_fidelity_payload": payload,
    }


def strict_expected_identity(raw: dict) -> dict:
    """The production strict identity rule (mirrors cma._strict_identity with absent lib SHAs).

    ``max_attempts`` and ``budget`` are excluded because they are explicit extension caps, not
    spec identity. The C1 tests assert the protocol/code constants against cma.py.
    """
    clone = copy.deepcopy(raw)
    search = clone.get("search") if isinstance(clone.get("search"), dict) else {}
    search.pop("max_attempts", None)
    search.pop("budget", None)
    return {
        "protocol": STRICT_PROTOCOL,
        "code": STRICT_CODE,
        "spec_sha": config_sha(clone),
        "algorithm": search.get("algorithm"),
        "infeasible_penalty": str(search.get("infeasible_penalty") or "flat"),
        "error_policy": str(search.get("error_policy") or "legacy"),
        "budget_counts": str(search.get("budget_counts") or "new"),
        "cma_seed": search.get("seed"),
        "lib_shas": {},
    }


def _popsize_of(data: dict) -> int | None:
    last = data.get("last_generation")
    if isinstance(last, dict):
        originals = last.get("originals")
        if isinstance(originals, list) and originals:
            return len(originals)
    return None


def checkpoint_report(run_dir: Path, expected_identity: dict | None = None,
                      row_count: int | None = None) -> dict:
    """Read and coherence-check ``cma/strict_state.json``. Never writes."""
    path = Path(run_dir) / "cma" / "strict_state.json"
    report: dict = {
        "path": str(path), "present": path.is_file(), "sha256": sha256_file(path),
        "coherent": False, "problems": [], "identity_mismatches": [],
    }
    if not path.is_file():
        return report
    data = read_json(path)
    if not isinstance(data, dict):
        report["problems"].append("strict_state.json is not a JSON object")
        return report
    report["protocol"] = data.get("protocol")
    report["code"] = data.get("code")
    report["stop_reason"] = data.get("stop_reason")
    report["generation"] = data.get("generation")
    report["slot"] = data.get("slot")
    report["told"] = data.get("told")
    report["valid"] = data.get("valid")
    report["draws"] = data.get("draws")
    report["attempts"] = data.get("attempts")
    report["scored"] = data.get("scored")
    report["caps"] = data.get("caps")
    report["extensions"] = data.get("extensions")
    report["pending"] = data.get("pending")
    report["pending_present"] = data.get("pending") is not None
    report["seed"] = data.get("seed")
    boundary = data.get("boundary") if isinstance(data.get("boundary"), dict) else {}
    report["boundary"] = boundary
    if not isinstance(data.get("boundary"), dict):
        report["problems"].append("boundary block is missing")
    if expected_identity is not None:
        stored = data.get("identity") if isinstance(data.get("identity"), dict) else {}
        for key, expected in expected_identity.items():
            if stored.get(key) != expected:
                report["identity_mismatches"].append(
                    f"{key}: checkpoint {stored.get(key)!r} != expected {expected!r}")
        if not stored:
            report["identity_mismatches"].append("identity block is missing")
    for key in ("told", "generation", "slot", "draws", "attempts", "scored", "valid"):
        if not isinstance(data.get(key, boundary.get(key)), int):
            report["problems"].append(f"{key} is not an integer")
    told = data.get("told")
    generation = data.get("generation")
    slot = data.get("slot")
    draws = data.get("draws")
    attempts = data.get("attempts")
    scored = data.get("scored")
    valid = data.get("valid")
    if boundary.get("told") is not None and told is not None:
        try:
            if int(boundary["told"]) != int(told):
                report["problems"].append(f"boundary.told {boundary['told']} != told {told}")
        except (TypeError, ValueError):
            report["problems"].append(f"boundary.told {boundary['told']!r} is not an integer")
    if boundary.get("generation") is not None and generation is not None:
        try:
            if int(boundary["generation"]) != int(generation):
                report["problems"].append(
                    f"boundary.generation {boundary['generation']} != generation {generation}")
        except (TypeError, ValueError):
            report["problems"].append(
                f"boundary.generation {boundary['generation']!r} is not an integer")
    popsize = _popsize_of(data)
    report["popsize"] = popsize
    if report["pending_present"]:
        report["problems"].append(
            "incomplete generation: strict_state records a pending generation")
    if slot not in (None, 0):
        report["problems"].append(f"slot {slot} is not 0 at a checkpoint boundary")
    if isinstance(generation, int) and generation > 0:
        if popsize is None:
            report["problems"].append("generation > 0 but last_generation has no population")
        elif isinstance(told, int) and told != generation * popsize:
            report["problems"].append(
                f"told {told} != generation {generation} x popsize {popsize}")
    if isinstance(told, int) and isinstance(draws, int) and draws < 1 + told:
        report["problems"].append(f"draws {draws} < 1 + told {told}")
    if isinstance(attempts, int) and isinstance(draws, int) and attempts > draws:
        report["problems"].append(f"attempts {attempts} > draws {draws}")
    if isinstance(scored, int) and isinstance(valid, int) and scored != valid:
        report["problems"].append(f"scored {scored} != valid {valid}")
    if isinstance(valid, int) and isinstance(told, int) and valid > told:
        report["problems"].append(f"valid {valid} > told {told}")
    caps = data.get("caps") if isinstance(data.get("caps"), dict) else {}
    if caps:
        for key in ("budget", "draws"):
            if not isinstance(caps.get(key), int):
                report["problems"].append(f"caps.{key} is not an integer")
    if row_count is not None and isinstance(told, int):
        expected_rows = 1 + told
        report["expected_rows_at_boundary"] = expected_rows
        report["uncommitted_rows"] = int(row_count) - expected_rows
        if row_count < expected_rows:
            report["problems"].append(
                f"ndjson rows {row_count} < seed + told {expected_rows}")
        if popsize is not None and report["uncommitted_rows"] >= popsize:
            report["problems"].append(
                f"uncommitted rows {report['uncommitted_rows']} >= one population {popsize}")
    report["coherent"] = not report["problems"] and not report["identity_mismatches"]
    return report


def row_census(run_dir: Path, *, require_response: bool = True) -> dict:
    """Classify every ndjson row, deduplicate by design hash and witness the valid set."""
    run_dir = Path(run_dir)
    rows, parse_errors = read_ndjson(run_dir / "search.ndjson")
    invalid: list[dict] = []
    groups: dict[str, list[dict]] = {}
    ok_rows = 0
    cached_rows = 0
    for row in rows:
        dh = row.get("design_hash")
        ok = row.get("ok") is True
        objective = finite(row.get("objective"))
        if ok:
            ok_rows += 1
        if row.get("cached") is True:
            cached_rows += 1
        if not ok:
            invalid.append({"n": row.get("n"), "design_hash": dh,
                            "reason": "ok_not_true", "error": str(row.get("error") or "")[:200]})
            continue
        if not isinstance(dh, str) or not dh:
            invalid.append({"n": row.get("n"), "design_hash": dh, "reason": "missing_design_hash"})
            continue
        if objective is None:
            invalid.append({"n": row.get("n"), "design_hash": dh, "reason": "missing_objective"})
            continue
        groups.setdefault(dh, []).append(row)
    duplicate_identical: list[str] = []
    duplicate_conflict: list[dict] = []
    valid_rows: list[dict] = []
    for dh, members in groups.items():
        if len(members) == 1:
            valid_rows.append(members[0])
            continue
        signatures = {canonical_json({"objective": m.get("objective"), "terms": m.get("terms")})
                      for m in members}
        if len(signatures) == 1:
            duplicate_identical.append(dh)
            valid_rows.append(members[0])
        else:
            duplicate_conflict.append({"design_hash": dh, "n": [m.get("n") for m in members],
                                       "objectives": [m.get("objective") for m in members]})
    artifact_missing: list[str] = []
    if require_response:
        for row in valid_rows:
            response = run_dir / "designs" / str(row["design_hash"]) / "response.npz"
            if not response.is_file() or response.stat().st_size <= 0:
                artifact_missing.append(str(row["design_hash"]))
    valid_rows.sort(key=lambda r: (r.get("n") if isinstance(r.get("n"), int) else 10**9))
    witness: list[str] = []
    seed = next((r for r in valid_rows if r.get("n") == 0), None)
    if seed is not None:
        witness.append(str(seed["design_hash"]))
    best = min(valid_rows, key=lambda r: float(r["objective"])) if valid_rows else None
    if best is not None and str(best["design_hash"]) not in witness:
        witness.append(str(best["design_hash"]))
    for row in valid_rows:
        dh = str(row["design_hash"])
        if dh not in witness:
            witness.append(dh)
        if len(witness) >= 6:
            break
    if valid_rows:
        last = str(valid_rows[-1]["design_hash"])
        if last not in witness:
            witness.append(last)
    valid_ids = sorted(str(r["design_hash"]) for r in valid_rows)
    return {
        "rows_total": len(rows),
        "parse_errors": parse_errors,
        "valid_unique": len(valid_rows),
        "valid_design_hashes": valid_ids,
        "valid_ids_sha256": sha256_text("\n".join(valid_ids)),
        "witness_design_hashes": witness,
        "seed_design_hash": None if seed is None else str(seed["design_hash"]),
        "best_design_hash": None if best is None else str(best["design_hash"]),
        "best_objective": None if best is None else float(best["objective"]),
        "ok_rows": ok_rows,
        "cached_rows": cached_rows,
        "noncached_rows": len(rows) - cached_rows,
        "invalid_rows": invalid,
        "duplicate_identical": duplicate_identical,
        "duplicate_conflict": duplicate_conflict,
        "artifact_missing": artifact_missing,
        "valid_rows": valid_rows,
    }


def row_identity_problems(rows: list[dict], identity: dict) -> list[str]:
    """A row must come from the same run identity it is filed under."""
    problems: list[str] = []
    for row in rows:
        dh = row.get("design_hash")
        if row.get("mode") is not None and identity.get("mode") is not None \
                and row.get("mode") != identity.get("mode"):
            problems.append(f"{dh}: row mode {row.get('mode')!r} != run mode "
                            f"{identity.get('mode')!r}")
        if row.get("backend") is not None and identity.get("backend") is not None \
                and row.get("backend") != identity.get("backend"):
            problems.append(f"{dh}: row backend {row.get('backend')!r} != run backend "
                            f"{identity.get('backend')!r}")
        if row.get("objective_version") is not None and identity.get("objective_version") is not None \
                and int(row["objective_version"]) != int(identity["objective_version"]):
            problems.append(f"{dh}: row objective_version {row.get('objective_version')} != run "
                            f"{identity.get('objective_version')}")
    return problems


def fitness_audit(rows: list[dict], identity: dict) -> dict:
    """Per-row consistency for the opt-in ``home_w1_v1`` fitness. Checks every valid row."""
    measured = 0
    unmeasured = 0
    saturated = 0
    violations: list[dict] = []
    measured_rows: list[dict] = []
    unmeasured_rows: list[dict] = []
    if identity.get("fitness") != "home_w1_v1":
        return {"measured": 0, "unmeasured": 0, "saturated": 0,
                "violations": [{"reason": "run fitness is not home_w1_v1",
                                "fitness": identity.get("fitness")}],
                "measured_rows": [], "unmeasured_rows": [], "all_consistent": False}
    for row in rows:
        dh = row.get("design_hash")
        terms = row.get("terms") if isinstance(row.get("terms"), dict) else None
        if terms is None:
            violations.append({"design_hash": dh, "reason": "missing terms block"})
            continue
        if terms.get("fitness_id") != "home_w1_v1":
            violations.append({"design_hash": dh,
                               "reason": f"fitness_id {terms.get('fitness_id')!r} != home_w1_v1"})
            continue
        if "J_v11" not in terms:
            violations.append({"design_hash": dh, "reason": "J_v11 term missing"})
        objective = finite(row.get("objective"))
        fit_raw = finite(terms.get("fit_raw"))
        fit_a1 = finite(terms.get("fit_A1"))
        worst = finite(terms.get("w1_worst_rms_deg"))
        h_rms = finite(terms.get("w1_h_rms_deg"))
        v_rms = finite(terms.get("w1_v_rms_deg"))
        h_mean = finite(terms.get("w1_h_mean_deg"))
        v_mean = finite(terms.get("w1_v_mean_deg"))
        h_status = terms.get("w1_h_status")
        v_status = terms.get("w1_v_status")
        status = terms.get("w1_status")
        if fit_raw is None:
            violations.append({"design_hash": dh, "reason": "fit_raw missing/non-finite"})
            continue
        is_measured = worst is not None and status == "valid" and h_status == "valid" \
            and v_status == "valid"
        if is_measured:
            if fit_a1 is None:
                violations.append({"design_hash": dh, "reason": "fit_A1 missing for measured row"})
                continue
            if h_rms is None or v_rms is None:
                violations.append({"design_hash": dh, "reason": "plane RMS missing for measured row"})
                continue
            if abs(worst - max(h_rms, v_rms)) > 1e-9:
                violations.append({"design_hash": dh,
                                   "reason": f"w1_worst_rms_deg {worst} != max(h,v) "
                                             f"{max(h_rms, v_rms)}"})
            sym = finite(terms.get("w1_sym_rms_deg"))
            expect_sym = math.sqrt((h_rms * h_rms + v_rms * v_rms) / 2.0)
            if sym is not None and abs(sym - expect_sym) > 1e-9:
                violations.append({"design_hash": dh,
                                   "reason": f"w1_sym_rms_deg {sym} != sqrt(mean squares) "
                                             f"{expect_sym}"})
            expected = min(fit_raw, FITNESS_CAP)
            if objective is None or abs(objective - expected) > 1e-9:
                violations.append({"design_hash": dh,
                                   "reason": f"objective {objective} != min(fit_raw, "
                                             f"{FITNESS_CAP}) {expected}"})
                continue
            measured += 1
            if terms.get("fit_saturated") is True or fit_raw > FITNESS_CAP:
                saturated += 1
            measured_rows.append({"design_hash": dh, "objective": objective,
                                  "fit_raw": fit_raw, "worst": worst,
                                  "h_mean": h_mean, "v_mean": v_mean,
                                  "saturated": bool(fit_raw > FITNESS_CAP)})
            continue
        # Unmeasured: the evaluator returns UNMEASURED_FITNESS directly (700), not min(700, 500).
        if worst is None and fit_raw == UNMEASURED_FITNESS and status != "valid":
            expected = UNMEASURED_FITNESS
            if objective is None or abs(objective - expected) > 1e-9:
                violations.append({"design_hash": dh,
                                   "reason": f"unmeasured objective {objective} != "
                                             f"{UNMEASURED_FITNESS} (fit_raw {fit_raw})"})
                continue
            unmeasured += 1
            unmeasured_rows.append({"design_hash": dh, "objective": objective,
                                    "fit_raw": fit_raw,
                                    "reason": terms.get("fit_reason") or status})
            continue
        violations.append({"design_hash": dh,
                           "reason": f"fitness row is neither measured nor the typed unmeasured "
                                     f"marker (status={status!r}, fit_raw={fit_raw}, "
                                     f"worst={worst})"})
    return {"measured": measured, "unmeasured": unmeasured, "saturated": saturated,
            "violations": violations, "measured_rows": measured_rows,
            "unmeasured_rows": unmeasured_rows,
            "all_consistent": not violations and (measured + unmeasured) == len(rows)}


def eligible_audit(rows: list[dict], identity: dict, *, require_response: bool = True,
                   run_dir: Path | None = None) -> dict:
    """W1 eligibility: W1-valid windows, finite means/worst, measured width when recorded."""
    ineligible: list[dict] = []
    eligible: list[dict] = []
    width_measured = 0
    width_missing = 0
    for row in rows:
        dh = row.get("design_hash")
        terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
        reasons: list[str] = []
        if terms.get("w1_status") != "valid" or terms.get("w1_h_status") != "valid" \
                or terms.get("w1_v_status") != "valid":
            reasons.append("w1_status_not_valid")
        h_mean = finite(terms.get("w1_h_mean_deg"))
        v_mean = finite(terms.get("w1_v_mean_deg"))
        worst = finite(terms.get("w1_worst_rms_deg"))
        h_rms = finite(terms.get("w1_h_rms_deg"))
        v_rms = finite(terms.get("w1_v_rms_deg"))
        if h_mean is None or v_mean is None:
            reasons.append("w1_mean_missing")
        else:
            if not (75.0 <= h_mean <= 85.0):
                reasons.append(f"h_mean_out_of_window:{h_mean:.4f}")
            if not (45.0 <= v_mean <= 55.0):
                reasons.append(f"v_mean_out_of_window:{v_mean:.4f}")
        if worst is None:
            reasons.append("w1_worst_missing")
        elif h_rms is not None and v_rms is not None \
                and abs(worst - max(h_rms, v_rms)) > 1e-9:
            reasons.append(f"w1_worst_inconsistent:{worst}!={max(h_rms, v_rms)}")
        size = row.get("size_feasibility")
        width = None
        candidate_fit = None
        if isinstance(size, dict):
            width = finite(size.get("width_mm"))
            if width is None or width <= 0:
                reasons.append("width_unmeasured")
            else:
                width_measured += 1
            candidate_fit = size.get("candidate_fit")
            # Product/candidate size is a soft objective (SIZE_POLICY): record the fit, never
            # reject the row merely because it is outside the product or candidate box.
            surface = size.get("surface_identity")
            if isinstance(surface, dict) and surface.get("design_hash") not in (None, dh):
                reasons.append("size_identity_mismatch")
            if require_response and run_dir is not None:
                response = Path(run_dir) / "designs" / str(dh) / "response.npz"
                if not response.is_file() or response.stat().st_size <= 0:
                    reasons.append("missing_response_artifact")
        else:
            width_missing += 1
        if reasons:
            ineligible.append({"design_hash": dh, "reasons": reasons,
                               "h_mean": h_mean, "v_mean": v_mean, "worst": worst,
                               "width_mm": width, "candidate_fit": candidate_fit})
        else:
            eligible.append({"design_hash": dh, "n": row.get("n"), "worst": worst,
                             "h_mean": h_mean, "v_mean": v_mean, "width_mm": width,
                             "candidate_fit": candidate_fit,
                             "width_available": isinstance(size, dict)})
    best = min(eligible, key=lambda e: e["worst"]) if eligible else None
    return {
        "eligible_count": len(eligible),
        "ineligible_count": len(ineligible),
        "best_worst_deg": None if best is None else float(best["worst"]),
        "best_design_hash": None if best is None else str(best["design_hash"]),
        "width_measured_count": width_measured,
        "width_missing_count": width_missing,
        "eligible": eligible,
        "ineligible": ineligible,
        "identity": identity_signature(identity),
    }


def identity_signature(identity: dict) -> dict:
    return {
        "brief_content_hash": identity.get("brief_content_hash"),
        "fitness": identity.get("fitness"),
        "objective_version": identity.get("objective_version"),
        "source_fidelity_id": identity.get("source_fidelity_id"),
    }


def identity_mismatches(arm: dict, reference: dict) -> list[str]:
    a = identity_signature(arm)
    b = identity_signature(reference)
    out: list[str] = []
    for key in ("brief_content_hash", "fitness", "objective_version", "source_fidelity_id"):
        if a.get(key) != b.get(key):
            out.append(f"{key}: arm {a.get(key)!r} != reference {b.get(key)!r}")
    return out


def summary_rows(nights_root: Path, night: str) -> tuple[dict, list[str]]:
    """``{job_id: row}`` plus duplicate-id problems. Rows are not silently overwritten."""
    path = Path(nights_root) / "nights" / night / "summary.jsonl"
    rows, errors = read_ndjson(path)
    out: dict[str, dict] = {}
    problems = list(errors)
    for row in rows:
        job = row.get("id")
        if not isinstance(job, str) or not job:
            problems.append(f"summary row without an id: {row}")
            continue
        if job in out:
            problems.append(f"duplicate summary id {job!r}")
            continue
        out[job] = row
    return out, problems


def resolve_run_dir(value: str | Path, repo_root: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = Path(repo_root) / path
    return path


def parse_assignments(values: list[str] | None, flag: str) -> tuple[dict[str, str], list[str]]:
    """Parse repeated ``JOB=VALUE`` pins. Duplicate job pins are a typed problem."""
    out: dict[str, str] = {}
    problems: list[str] = []
    for raw in values or []:
        if "=" not in raw:
            problems.append(f"{flag} needs JOB=VALUE, got {raw!r}")
            continue
        job, value = raw.split("=", 1)
        job = job.strip()
        if not job:
            problems.append(f"{flag} has an empty job name in {raw!r}")
            continue
        if job in out:
            problems.append(f"{flag} pins {job!r} twice")
            continue
        out[job] = value
    return out, problems
