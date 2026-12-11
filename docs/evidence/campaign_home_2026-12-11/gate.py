"""Gate jobs for the Home campaign 2026-12-11 (CPU only; never touches a lock, config or run).

Every check prints one JSON receipt and appends it to ``gate_receipts.jsonl`` beside this file (or
``--receipts PATH``). On a held condition it appends a line to ``runs/nights/<night>/STOP`` so the
runner stops that night before its next job; later nights in the same queue still run and start with
their own gate. Receipts are append-only: this script never reads, rewrites or truncates them.
``--dry-run`` prints the resolved decision and writes neither a receipt nor a STOP.

    gate.py disk         <night> <min_free_gib>
    gate.py fitness_e2e  <night> <job_id>
    gate.py requires     <night> <src_night> <job_id> [...] [--min-valid N|JOB=N]
    gate.py improved     <night> <src_night> <job_id> <ref_worst_deg> <min_gain_deg>
                         [--ref-run DIR | --ref-job JOB]
    gate.py any_improved <night> <src_night> <min_gain_deg> <job>:<ref>[:<ref_job>] [...]
                         [--ref-run JOB=DIR]

Typed stop classes: exit 0 = complete; 75 = watchdog (usable only with a coherent strict checkpoint
AND the caller-declared minimum valid rows); 124 = timeout (usable only when valid unique rows prove
usable output). Any other exit is held. ``run.json.status`` is recorded, never used as authority: a
watchdog/pause kill leaves it "running" and the authoritative resume artifact is
``cma/strict_state.json``.

Identity evidence recorded per job: config_sha, canonical brief_content_hash (recomputed with
``objective.replay.brief_content_hash``), fitness_id, objective_version and a source/fidelity pin.
A provenance ``brief_content_hash`` is compared only when its entry has
``brief_content_hash_schema == "brief-content-v1"``; pre-D15 entries are recorded, not compared.

The 0.10 deg ``improved``/``any_improved`` rule is the frozen SCREEN continuation rule. It is labelled
as such and never presented as D-19 verify significance. No score, threshold, config or historical
record is changed here.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_RUNS = ROOT / "runs"
DEFAULT_RECEIPTS = HERE / "gate_receipts.jsonl"
GIB = 1024 ** 3
sys.path.insert(0, str(HERE))
import selection  # noqa: E402  (same-directory helper)


class CliError(Exception):
    """A malformed call: printed and returned as a typed hold (exit 2)."""


class Parser(argparse.ArgumentParser):
    def error(self, message):  # noqa: D401 - argparse contract
        raise CliError(message)


@dataclass
class Ctx:
    receipts: Path = DEFAULT_RECEIPTS
    runs_root: Path = DEFAULT_RUNS
    dry_run: bool = False
    pins: dict = field(default_factory=dict)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit(ctx: Ctx, night: str, check: str, reason: str | None, **extra) -> int:
    rec = {
        "schema": selection.GATE_SCHEMA,
        "receipt_id": uuid.uuid4().hex,
        "created_utc": utc_now(),
        "night": night,
        "check": check,
        "status": "held" if reason else "admitted",
        "reason": reason,
        "dry_run": bool(ctx.dry_run),
        **extra,
    }
    line = json.dumps(rec, default=str, sort_keys=True)
    print(line, flush=True)
    if not ctx.dry_run:
        ctx.receipts.parent.mkdir(parents=True, exist_ok=True)
        with ctx.receipts.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")
        if reason:
            stop = Path(ctx.runs_root) / "nights" / night / "STOP"
            stop.parent.mkdir(parents=True, exist_ok=True)
            # append, never truncate: earlier hold evidence survives a second gate.
            with stop.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(f"campaign_home_2026-12-11 gate {check} held: {reason}\n")
            return 2
    return 0 if reason is None else 2


def _summary(ctx: Ctx, night: str) -> tuple[dict, list[str]]:
    return selection.summary_rows(ctx.runs_root, night)


def _row_run_dir(row: dict) -> Path | None:
    value = row.get("run_dir") if isinstance(row, dict) else None
    if not value:
        return None
    return selection.resolve_run_dir(value, ROOT)


def _stop_class(exit_code) -> str:
    return {0: "complete", 75: "watchdog", 124: "timeout"}.get(exit_code, "other")


def _clean_summary(row: dict) -> dict:
    keys = ("id", "start", "end", "seconds", "exit_code", "run_dir", "evals_ndjson",
            "best_J", "stop_reason", "status", "valid_rows_window", "rows_window",
            "rows_before", "rows_after", "outcome_counts", "note")
    out = {k: row.get(k) for k in keys if k in row}
    if isinstance(out.get("note"), str):
        out["note"] = out["note"][:400]
    return out


def _min_valid_map(values: list[str] | None) -> tuple[int | None, dict[str, int], list[str]]:
    default: int | None = None
    per_job: dict[str, int] = {}
    problems: list[str] = []
    for raw in values or []:
        if "=" in raw:
            job, number = raw.split("=", 1)
            job = job.strip()
            try:
                value = int(number)
            except ValueError:
                problems.append(f"--min-valid {raw!r}: {number!r} is not an integer")
                continue
            if value < 0:
                problems.append(f"--min-valid {raw!r}: must be >= 0")
                continue
            if job in per_job:
                problems.append(f"--min-valid pins {job!r} twice")
                continue
            per_job[job] = value
        else:
            try:
                value = int(raw)
            except ValueError:
                problems.append(f"--min-valid {raw!r}: not an integer")
                continue
            if value < 0:
                problems.append(f"--min-valid {raw!r}: must be >= 0")
                continue
            if default is not None:
                problems.append("--min-valid default declared twice")
                continue
            default = value
    return default, per_job, problems


def _pin_mismatches(identity: dict, run_id: str | None, pins: dict, job: str) -> list[str]:
    out: list[str] = []
    wanted = {key: value for key, value in pins.get(job, {}).items()}
    if "run_id" in wanted and wanted["run_id"] != run_id:
        out.append(f"pinned run_id {wanted['run_id']!r} != resolved {run_id!r}")
    field_map = {
        "config_sha": "config_sha",
        "brief_hash": "brief_content_hash",
        "fitness": "fitness",
        "objective_version": "objective_version",
        "source_fidelity": "source_fidelity_id",
    }
    for pin_key, field_name in field_map.items():
        if pin_key not in wanted:
            continue
        expected = wanted[pin_key]
        actual = identity.get(field_name)
        if pin_key == "objective_version":
            try:
                expected = int(expected)
            except (TypeError, ValueError):
                out.append(f"pinned objective_version {expected!r} is not an integer")
                continue
        if str(actual) != str(expected):
            out.append(f"pinned {pin_key} {expected!r} != resolved {actual!r}")
    return out


def _arm_evidence(job: str, row: dict | None, pins: dict) -> dict:
    """Resolve one summary job to typed usable/held evidence (no minimum-row policy here)."""
    result: dict = {"job": job, "summary": None if row is None else _clean_summary(row),
                    "reasons": [], "usable": False, "run_dir": None, "identity": None,
                    "checkpoint": None, "rows": None}
    if row is None:
        result["reasons"].append("no summary row for this job")
        return result
    exit_code = row.get("exit_code")
    stop_class = _stop_class(exit_code)
    result["stop_class"] = stop_class
    if stop_class == "other":
        result["reasons"].append(f"exit code {exit_code!r} is not a usable stop class")
        return result
    run_dir = _row_run_dir(row)
    if run_dir is None:
        result["reasons"].append("summary row has no run_dir")
        return result
    result["run_dir"] = str(run_dir)
    run_meta = selection.read_json(run_dir / "run.json")
    if not isinstance(run_meta, dict):
        result["reasons"].append(f"missing/unreadable {run_dir / 'run.json'}")
        return result
    provenance = selection.read_json(run_dir / "provenance.json")
    identity = selection.identity_from_meta(run_meta, provenance)
    result["identity"] = identity
    run_id = run_meta.get("run_id")
    result["run_id"] = run_id
    result["run_json_status"] = run_meta.get("status")
    if run_id != run_dir.name:
        result["reasons"].append(f"run_id {run_id!r} != run dir name {run_dir.name!r}")
    if identity["problems"]:
        result["reasons"].extend(identity["problems"])
    result["reasons"].extend(_pin_mismatches(identity, run_id, pins, job))
    census = selection.row_census(run_dir, require_response=True)
    result["rows"] = {k: v for k, v in census.items() if k != "valid_rows"}
    if census["parse_errors"]:
        result["reasons"].extend(f"search.ndjson: {e}" for e in census["parse_errors"])
    if census["duplicate_conflict"]:
        for dup in census["duplicate_conflict"]:
            result["reasons"].append(
                f"conflicting duplicate design_hash {dup['design_hash']} rows {dup['n']}")
    if census["artifact_missing"]:
        result["reasons"].append(
            f"missing response artifact for valid design(s): {census['artifact_missing'][:8]}")
    ok_invalid = [r for r in census["invalid_rows"] if r.get("reason") != "ok_not_true"]
    if ok_invalid:
        result["reasons"].append(
            f"{len(ok_invalid)} ok row(s) lack a usable design/objective: {ok_invalid[:5]}")
    if census["valid_unique"] < 1:
        result["reasons"].append("no valid unique rows (ok=true, unique design_hash, finite objective)")
    result["reasons"].extend(selection.row_identity_problems(census["valid_rows"], identity))
    run_fitness = identity.get("fitness")
    for valid_row in census["valid_rows"]:
        terms = valid_row.get("terms") if isinstance(valid_row.get("terms"), dict) else {}
        row_fitness = terms.get("fitness_id")
        if row_fitness is not None and str(row_fitness) != str(run_fitness):
            result["reasons"].append(
                f"{valid_row.get('design_hash')}: row fitness_id {row_fitness!r} != run fitness "
                f"{run_fitness!r}")
    summary_evals = row.get("evals_ndjson")
    if isinstance(summary_evals, int) and summary_evals > census["rows_total"]:
        result["reasons"].append(
            f"summary claims {summary_evals} ndjson rows but the file has {census['rows_total']}")
    expected_identity = selection.strict_expected_identity(
        run_meta.get("config") if isinstance(run_meta.get("config"), dict) else {})
    checkpoint = selection.checkpoint_report(run_dir, expected_identity,
                                             row_count=census["rows_total"])
    result["checkpoint"] = checkpoint
    if checkpoint["present"] and not checkpoint["coherent"]:
        result["reasons"].extend(f"strict checkpoint: {p}" for p in checkpoint["problems"])
        result["reasons"].extend(f"strict checkpoint: {p}" for p in checkpoint["identity_mismatches"])
    result["usable"] = not result["reasons"]
    return result


def _watchdog_usable(arm: dict) -> list[str]:
    """Exit-75 usability for downstream comparisons (no caller minimum-row policy)."""
    checkpoint = arm.get("checkpoint") or {}
    reasons: list[str] = []
    if not checkpoint.get("present"):
        reasons.append("exit 75 requires cma/strict_state.json")
    elif not checkpoint.get("coherent"):
        reasons.append("exit 75 checkpoint is not coherent")
    return reasons


def _apply_minimum(arm: dict, min_valid: int | None) -> list[str]:
    reasons: list[str] = []
    if arm["rows"] is None:
        return reasons
    valid = int(arm["rows"].get("valid_unique") or 0)
    stop_class = arm.get("stop_class")
    checkpoint = arm.get("checkpoint") or {}
    if stop_class == "watchdog":
        if min_valid is None:
            reasons.append("exit 75 requires the caller-declared --min-valid N (no default)")
        elif valid < min_valid:
            reasons.append(f"exit 75 valid unique rows {valid} < declared minimum {min_valid}")
        if not checkpoint.get("present"):
            reasons.append("exit 75 has no strict checkpoint")
        elif not checkpoint.get("coherent"):
            reasons.append("exit 75 strict checkpoint is not coherent")
    else:
        minimum = 1 if min_valid is None else max(1, min_valid)
        if valid < minimum:
            reasons.append(f"valid unique rows {valid} < minimum {minimum}")
        if stop_class == "timeout" and valid < 1:
            reasons.append("exit 124 has no valid unique rows to prove usable output")
        if checkpoint.get("present") and not checkpoint.get("coherent"):
            reasons.append("strict checkpoint is present but not coherent")
    return reasons


def check_disk(ctx: Ctx, args) -> int:
    free = shutil.disk_usage(ROOT).free
    need = float(args.min_free_gib) * GIB
    reason = None if free >= need else f"free {free / GIB:.1f} GiB < {args.min_free_gib}"
    return emit(ctx, args.night, "disk", reason, free_gib=round(free / GIB, 2))


def check_fitness_e2e(ctx: Ctx, args) -> int:
    summary, summary_problems = _summary(ctx, args.night)
    if summary_problems:
        return emit(ctx, args.night, "fitness_e2e", "; ".join(summary_problems))
    row = summary.get(args.job)
    run_dir = _row_run_dir(row) if row else None
    if run_dir is None:
        return emit(ctx, args.night, "fitness_e2e", f"no run_dir for {args.job}")
    run_meta = selection.read_json(run_dir / "run.json")
    if not isinstance(run_meta, dict):
        return emit(ctx, args.night, "fitness_e2e", f"missing run.json in {run_dir}")
    identity = selection.identity_from_meta(run_meta, selection.read_json(run_dir / "provenance.json"))
    reasons: list[str] = []
    if identity["problems"]:
        reasons.extend(identity["problems"])
    if identity.get("fitness") != "home_w1_v1":
        reasons.append(f"run fitness is {identity.get('fitness')!r}, not home_w1_v1")
    census = selection.row_census(run_dir, require_response=True)
    if census["parse_errors"]:
        reasons.extend(f"search.ndjson: {e}" for e in census["parse_errors"])
    if census["duplicate_conflict"]:
        reasons.append(f"{len(census['duplicate_conflict'])} conflicting duplicate design_hash row(s)")
    if census["artifact_missing"]:
        reasons.append(f"missing response artifact(s): {census['artifact_missing'][:8]}")
    ok_invalid = [r for r in census["invalid_rows"] if r.get("reason") != "ok_not_true"]
    if ok_invalid:
        reasons.append(f"{len(ok_invalid)} ok row(s) lack a usable design/objective: {ok_invalid[:5]}")
    if census["valid_unique"] < 1:
        reasons.append("no valid unique rows")
    reasons.extend(selection.row_identity_problems(census["valid_rows"], identity))
    audit = selection.fitness_audit(census["valid_rows"], identity)
    if audit["violations"]:
        for violation in audit["violations"][:8]:
            reasons.append(
                f"row {violation.get('design_hash')}: {violation.get('reason')}")
        if len(audit["violations"]) > 8:
            reasons.append(f"{len(audit['violations']) - 8} more fitness row violation(s)")
    if audit["measured"] == 0 and not reasons:
        reasons.append("no measured W1 row: fitness_e2e cannot prove the W1 measurement path")
    extra = {
        "run_dir": str(run_dir),
        "run_id": run_meta.get("run_id"),
        "identity": identity,
        "rows": {k: v for k, v in census.items() if k != "valid_rows"},
        "fitness": audit,
        "witness_design_hashes": census["witness_design_hashes"],
    }
    return emit(ctx, args.night, "fitness_e2e",
                None if not reasons else "; ".join(reasons), **extra)


def check_requires(ctx: Ctx, args) -> int:
    summary, summary_problems = _summary(ctx, args.src_night)
    if summary_problems:
        return emit(ctx, args.night, "requires", "; ".join(summary_problems),
                    src_night=args.src_night)
    default_min, per_job, min_problems = _min_valid_map(args.min_valid)
    if min_problems:
        return emit(ctx, args.night, "requires", "; ".join(min_problems),
                    src_night=args.src_night)
    if len(args.jobs) != len(set(args.jobs)):
        return emit(ctx, args.night, "requires", "duplicate prerequisite job id",
                    src_night=args.src_night, jobs=args.jobs)
    jobs: list[dict] = []
    reasons: list[str] = []
    for job in args.jobs:
        arm = _arm_evidence(job, summary.get(job), ctx.pins)
        minimum = per_job.get(job, default_min)
        arm_reasons = list(arm["reasons"])
        arm_reasons.extend(_apply_minimum(arm, minimum))
        arm["min_valid"] = minimum
        arm["decision"] = "usable" if not arm_reasons else "hold"
        arm["decision_reasons"] = arm_reasons
        jobs.append(arm)
        if arm_reasons:
            reasons.append(f"{job}: " + "; ".join(arm_reasons))
    return emit(ctx, args.night, "requires", None if not reasons else " | ".join(reasons),
                src_night=args.src_night, min_valid={"default": default_min, "per_job": per_job},
                jobs=jobs)


def _resolve_reference(ctx: Ctx, args, arm: dict, summary: dict) -> dict:
    """Resolve an explicit reference run/job, else the arm's own n=0 seed row."""
    reference: dict = {"source": "seed", "reasons": []}
    ref_run: Path | None = None
    if getattr(args, "ref_run", None):
        ref_run = selection.resolve_run_dir(args.ref_run, ROOT)
        reference["source"] = "ref-run"
    elif getattr(args, "ref_job", None):
        ref_row = summary.get(args.ref_job)
        if ref_row is None:
            reference["reasons"].append(f"no summary row for reference job {args.ref_job}")
            return reference
        ref_run = _row_run_dir(ref_row)
        reference["source"] = "ref-job"
        reference["ref_job"] = args.ref_job
        if ref_run is None:
            reference["reasons"].append(f"reference job {args.ref_job} has no run_dir")
            return reference
    if ref_run is None:
        if arm.get("run_dir") is None:
            reference["reasons"].append("arm has no run dir to supply a seed reference")
            return reference
        ref_run = Path(arm["run_dir"])
        reference["source"] = "seed"
    reference["run_dir"] = str(ref_run)
    reference["run_id"] = Path(ref_run).name
    run_meta = selection.read_json(Path(ref_run) / "run.json")
    if not isinstance(run_meta, dict):
        reference["reasons"].append(f"missing run.json in reference {ref_run}")
        return reference
    identity = selection.identity_from_meta(
        run_meta, selection.read_json(Path(ref_run) / "provenance.json"))
    reference["identity"] = identity
    reference["run_id"] = run_meta.get("run_id")
    reference["run_json_status"] = run_meta.get("status")
    census = selection.row_census(ref_run, require_response=True)
    reference["rows"] = {k: v for k, v in census.items() if k != "valid_rows"}
    seed = next((r for r in census["valid_rows"] if r.get("n") == 0), None)
    if seed is None:
        seed = next((r for r in census["valid_rows"]
                     if str(r.get("design_hash")) == str(census.get("seed_design_hash"))), None)
    if seed is None:
        reference["reasons"].append("reference run has no valid n=0 seed row")
        return reference
    terms = seed.get("terms") if isinstance(seed.get("terms"), dict) else {}
    worst = selection.finite(terms.get("w1_worst_rms_deg"))
    reference["seed_design_hash"] = seed.get("design_hash")
    reference["seed_worst_deg"] = worst
    reference["seed_fitness_id"] = terms.get("fitness_id")
    if worst is None:
        reference["reasons"].append("reference seed row has no measured W1 worst RMS")
    return reference


def _check_arm_against_reference(arm: dict, reference: dict, declared_ref: float) -> list[str]:
    reasons = list(reference.get("reasons") or [])
    if reference.get("identity") is not None:
        reasons.extend(selection.identity_mismatches(arm.get("identity") or {},
                                                     reference["identity"]))
    seed_worst = reference.get("seed_worst_deg")
    if seed_worst is None:
        reasons.append("reference has no measured seed worst RMS")
    elif round(float(seed_worst), 2) != round(float(declared_ref), 2):
        reasons.append(
            f"declared reference {declared_ref} does not match the reference seed's measured "
            f"W1 worst {seed_worst:.6f} (rounded to 2 decimals for the manifest)")
    return reasons


def _arm_eligible(arm: dict) -> dict:
    run_dir = Path(arm["run_dir"])
    census = selection.row_census(run_dir, require_response=True)
    return selection.eligible_audit(census["valid_rows"], arm["identity"],
                                    require_response=True, run_dir=run_dir)


def _rule_label(gain: float) -> str:
    if abs(float(gain) - selection.SCREEN_MARGIN_DEG) <= 1e-12:
        return (f"SCREEN continuation: frozen {selection.SCREEN_MARGIN_DEG:.2f} deg screen rule "
                f"(not D-19 verify significance)")
    return (f"SCREEN continuation: caller-declared gain {gain} deg "
            f"(not D-19 verify significance)")


def _pair_results(ctx: Ctx, args, pairs: list[dict]) -> tuple[list[dict], str | None, bool, str]:
    """Evaluate every listed arm; any unusable arm/identity holds the whole check."""
    summary, summary_problems = _summary(ctx, args.src_night)
    if summary_problems:
        return [], "; ".join(summary_problems), False, _rule_label(float(args.min_gain_deg))
    if len({p["job"] for p in pairs}) != len(pairs):
        return [], "duplicate arm job id", False, _rule_label(float(args.min_gain_deg))
    rule = _rule_label(float(args.min_gain_deg))
    results: list[dict] = []
    reasons: list[str] = []
    any_improved = False
    for pair in pairs:
        job = pair["job"]
        arm = _arm_evidence(job, summary.get(job), {})
        result = {"job": job, "arm": arm, "reference": None, "eligible": None,
                  "declared_ref_deg": pair["ref"], "improved": False,
                  "rule": rule, "screen_continuation": True,
                  "significance": "not assessed: screen threshold, never D-19 verify significance"}
        arm_reasons = list(arm["reasons"])
        if pair.get("ref_run") and pair.get("ref_job"):
            arm_reasons.append("both --ref-run and a ref_job were supplied; reference identity is ambiguous")
        if not arm_reasons:
            eligible = _arm_eligible(arm)
            result["eligible"] = eligible
            if eligible["best_worst_deg"] is None:
                arm_reasons.append("no eligible W1 row (ok, H/V windows, measured width/artifact)")
            if arm.get("stop_class") == "watchdog":
                arm_reasons.extend(_watchdog_usable(arm))
        ref_args = SimpleNamespace(ref_run=pair.get("ref_run"), ref_job=pair.get("ref_job"))
        reference = _resolve_reference(ctx, ref_args, arm, summary)
        result["reference"] = reference
        if not arm_reasons:
            arm_reasons.extend(_check_arm_against_reference(arm, reference, pair["ref"]))
        if not arm_reasons:
            best = result["eligible"]["best_worst_deg"]
            result["improved"] = best <= float(pair["ref"]) - float(args.min_gain_deg)
            any_improved = any_improved or result["improved"]
        result["reasons"] = arm_reasons
        results.append(result)
        if arm_reasons:
            reasons.append(f"{job}: " + "; ".join(arm_reasons))
    return results, (None if not reasons else " | ".join(reasons)), any_improved, rule


def check_improved(ctx: Ctx, args) -> int:
    pair = {"job": args.job, "ref": float(args.ref_worst_deg),
            "ref_run": args.ref_run, "ref_job": args.ref_job}
    results, reason, any_improved, rule = _pair_results(ctx, args, [pair])
    passed = bool(results) and reason is None and any_improved
    if reason is None and not any_improved:
        reason = "arm did not improve by the frozen screen margin"
    return emit(ctx, args.night, "improved", None if passed else reason,
                src_night=args.src_night, gain_deg=float(args.min_gain_deg), rule=rule,
                screen_continuation=True,
                significance="not assessed: screen threshold, never D-19 verify significance",
                arms=results)


def _parse_pairs(values: list[str], ref_runs: dict[str, str]) -> tuple[list[dict], list[str]]:
    pairs: list[dict] = []
    problems: list[str] = []
    for raw in values:
        parts = raw.split(":")
        if len(parts) not in (2, 3):
            problems.append(f"pair {raw!r} must be job:ref or job:ref:ref_job")
            continue
        job, ref = parts[0], parts[1]
        try:
            ref_value = float(ref)
        except ValueError:
            problems.append(f"pair {raw!r}: reference {ref!r} is not a number")
            continue
        pairs.append({"job": job, "ref": ref_value,
                      "ref_job": parts[2] if len(parts) == 3 else None,
                      "ref_run": ref_runs.get(job)})
    return pairs, problems


def check_any_improved(ctx: Ctx, args) -> int:
    ref_runs, ref_problems = selection.parse_assignments(args.ref_run, "--ref-run")
    if ref_problems:
        return emit(ctx, args.night, "any_improved", "; ".join(ref_problems),
                    src_night=args.src_night)
    pairs, pair_problems = _parse_pairs(args.pairs, ref_runs)
    if pair_problems:
        return emit(ctx, args.night, "any_improved", "; ".join(pair_problems),
                    src_night=args.src_night)
    results, reason, any_improved, rule = _pair_results(ctx, args, pairs)
    passed = bool(results) and reason is None and any_improved
    if reason is None and not any_improved:
        reason = "no arm improved by the frozen screen margin"
    return emit(ctx, args.night, "any_improved", None if passed else reason,
                src_night=args.src_night, gain_deg=float(args.min_gain_deg), rule=rule,
                screen_continuation=True,
                significance="not assessed: screen threshold, never D-19 verify significance",
                arms=results)


def _add_global_flags(parser: Parser) -> None:
    """Allow the orchestration flags before OR after the check (same dest, child SUPPRESS)."""
    parser.add_argument("--receipts", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
    parser.add_argument("--runs-root", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
    parser.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)


def build_parser() -> Parser:
    p = Parser(prog="gate.py", description=__doc__.splitlines()[0])
    p.add_argument("--receipts", default=str(DEFAULT_RECEIPTS),
                   help="append-only receipt file (tests must pass a tmp path)")
    p.add_argument("--runs-root", default=str(DEFAULT_RUNS),
                   help="runs root for nights/summary and STOP")
    p.add_argument("--dry-run", action="store_true",
                   help="print the decision; append no receipt and write no STOP")
    sub = p.add_subparsers(dest="check", required=True)

    d = sub.add_parser("disk")
    _add_global_flags(d)
    d.add_argument("night")
    d.add_argument("min_free_gib")

    f = sub.add_parser("fitness_e2e")
    _add_global_flags(f)
    f.add_argument("night")
    f.add_argument("job")

    r = sub.add_parser("requires")
    _add_global_flags(r)
    r.add_argument("night")
    r.add_argument("src_night")
    r.add_argument("jobs", nargs="+")
    r.add_argument("--min-valid", action="append", default=[],
                   metavar="N|JOB=N", help="caller-declared minimum valid unique rows")
    r.add_argument("--expect-run-id", action="append", default=[], metavar="JOB=ID")
    r.add_argument("--expect-config-sha", action="append", default=[], metavar="JOB=SHA")
    r.add_argument("--expect-brief-hash", action="append", default=[], metavar="JOB=HASH")
    r.add_argument("--expect-fitness", action="append", default=[], metavar="JOB=ID")
    r.add_argument("--expect-objective-version", action="append", default=[], metavar="JOB=N")
    r.add_argument("--expect-source-fidelity", action="append", default=[], metavar="JOB=ID")

    i = sub.add_parser("improved")
    _add_global_flags(i)
    i.add_argument("night")
    i.add_argument("src_night")
    i.add_argument("job")
    i.add_argument("ref_worst_deg")
    i.add_argument("min_gain_deg")
    ref = i.add_mutually_exclusive_group()
    ref.add_argument("--ref-run")
    ref.add_argument("--ref-job")

    a = sub.add_parser("any_improved")
    _add_global_flags(a)
    a.add_argument("night")
    a.add_argument("src_night")
    a.add_argument("min_gain_deg")
    a.add_argument("pairs", nargs="+")
    a.add_argument("--ref-run", action="append", default=[], metavar="JOB=DIR")
    return p


def _collect_pins(args) -> dict:
    pins: dict = {}
    for flag, key in (("expect_run_id", "run_id"), ("expect_config_sha", "config_sha"),
                      ("expect_brief_hash", "brief_hash"), ("expect_fitness", "fitness"),
                      ("expect_objective_version", "objective_version"),
                      ("expect_source_fidelity", "source_fidelity")):
        values, problems = selection.parse_assignments(getattr(args, flag, None), f"--{flag.replace('_', '-')}")
        if problems:
            raise CliError("; ".join(problems))
        for job, value in values.items():
            pins.setdefault(job, {})[key] = value
    return pins


def main(argv=None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except CliError as exc:
        print(f"gate REFUSED: {exc}", flush=True)
        return 2
    ctx = Ctx(receipts=Path(args.receipts), runs_root=Path(args.runs_root),
              dry_run=bool(args.dry_run))
    try:
        if args.check == "requires":
            ctx.pins = _collect_pins(args)
    except CliError as exc:
        return emit(ctx, args.night, args.check, str(exc))
    if args.check == "disk":
        return check_disk(ctx, args)
    if args.check == "fitness_e2e":
        return check_fitness_e2e(ctx, args)
    if args.check == "requires":
        return check_requires(ctx, args)
    if args.check == "improved":
        return check_improved(ctx, args)
    if args.check == "any_improved":
        return check_any_improved(ctx, args)
    raise SystemExit(f"unknown check {args.check}")


if __name__ == "__main__":
    raise SystemExit(main())
