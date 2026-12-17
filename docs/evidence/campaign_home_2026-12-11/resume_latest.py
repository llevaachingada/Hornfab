"""Resume a PINNED campaign run to a new cumulative budget (pausable chunks).

    resume_latest.py --run runs/<dir> --budget 160 [--check]
    resume_latest.py --run-id 20261211T022459Z-screen-c0ec91 --budget 160 [--check]
    resume_latest.py --summary campaign_home_2026-12-11_p1 --job n420_2964_fit_c1 --budget 160 [--check]

There is no newest-by-name or glob selection. The caller (or the prerequisite summary row) must pin
a run directory, a run id, or a summary row. The script resolves exactly one run and verifies, before
any dispatch:

* ``run.json`` exists and ``run_id`` equals the run directory name; the run id is unique under
  ``--runs-root`` (a duplicate identity is an ambiguity, not a winner);
* the resolved config (``--expect-config`` or ``run_dir/config.yaml``) hashes to the same
  ``config_sha`` as ``run.json``, with the same seed, algorithm and fitness;
* the canonical, path-free ``brief_content_hash`` recomputed from the resolved brief agrees with the
  expected config; a provenance ``brief_content_hash`` is compared only when it carries
  ``brief_content_hash_schema`` (pre-D15 mixed-key values are recorded, never compared);
* a strict run's ``cma/strict_state.json`` identity matches the expected strict identity, its last
  told generation is complete, it records no pending generation, and its counters are coherent.

Budget semantics are printed with the decision. A strict run receives the caller's CUMULATIVE valid
budget (the protocol's own extension rule); a plain run receives the remaining budget this invocation
may spend, never the full cumulative cap as if it were new work. A cap shrink, an already-reached cap,
or an incomplete/ambiguous checkpoint is a typed refusal (exit 2). ``--check`` resolves and prints the
decision without writing anything or dispatching; it is the parent dry-run.

``run.json.status`` is recorded but is NOT the resume authority: a watchdog/pause kill leaves it
"running", and the strict checkpoint + ndjson rows are the evidence.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_RUNS = ROOT / "runs"
DECISION_SCHEMA = "campaign-resume-decision-v1"
sys.path.insert(0, str(HERE))
import selection  # noqa: E402  (same-directory helper)


class CliError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):  # noqa: D401 - argparse contract
        raise CliError(message)


def load_resolved_raw(path: Path) -> dict:
    """Resolve a config snapshot through the production loader.

    ``run_dir/config.yaml`` is the resolved raw config written by ``rundir.write_config_snapshot``;
    reloading it and hashing ``cfg.raw`` reproduces ``run.json.config_sha``. Tests monkeypatch this
    seam with an in-memory raw dict and never import the solver stack.
    """
    from hornlab_search.config import load_config
    from hornlab_search.dataset.record import to_jsonable

    cfg = load_config(Path(path))
    return json.loads(json.dumps(to_jsonable(cfg.raw)))


def print_decision(decision: dict) -> None:
    print(json.dumps(decision, default=str, sort_keys=True), flush=True)


def refuse(reason: str | list[str], **extra) -> int:
    reasons = [reason] if isinstance(reason, str) else list(reason)
    print_decision({"schema": DECISION_SCHEMA, "decision": "refuse", "dispatch": False,
                    "reasons": reasons, **extra})
    return 2


def _load_run_meta(run_dir: Path) -> dict | None:
    meta = selection.read_json(Path(run_dir) / "run.json")
    return meta if isinstance(meta, dict) else None


def _duplicate_run_ids(runs_root: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    root = Path(runs_root)
    if not root.is_dir():
        return found
    for run_json in sorted(root.glob("*/run.json")):
        meta = selection.read_json(run_json)
        if not isinstance(meta, dict):
            continue
        run_id = meta.get("run_id")
        if isinstance(run_id, str) and run_id:
            found.setdefault(run_id, []).append(str(run_json.parent))
    return found


def _run_dirs_by_id(runs_root: Path, run_id: str) -> list[str]:
    hits: list[str] = []
    root = Path(runs_root)
    if not root.is_dir():
        return hits
    for run_json in sorted(root.glob("*/run.json")):
        meta = selection.read_json(run_json)
        if not isinstance(meta, dict):
            continue
        if meta.get("run_id") == run_id or run_json.parent.name == run_id:
            hits.append(str(run_json.parent))
    return hits


def resolve_selector(args) -> tuple[Path | None, list[str]]:
    problems: list[str] = []
    selectors = [bool(args.run), bool(args.run_id), bool(args.summary)]
    if sum(selectors) != 1:
        problems.append("exactly one of --run, --run-id or --summary/--job is required")
        return None, problems
    if args.summary:
        if not args.job:
            problems.append("--summary requires --job")
            return None, problems
        summary, summary_problems = selection.summary_rows(Path(args.runs_root), args.summary)
        if summary_problems:
            problems.extend(summary_problems)
            return None, problems
        row = summary.get(args.job)
        if row is None:
            problems.append(f"no summary row for job {args.job!r} in {args.summary!r}")
            return None, problems
        value = row.get("run_dir")
        if not value:
            problems.append(f"summary row {args.job!r} has no run_dir")
            return None, problems
        return selection.resolve_run_dir(value, ROOT), problems
    if args.run:
        run_dir = selection.resolve_run_dir(args.run, ROOT)
        if not run_dir.is_dir():
            problems.append(f"--run {run_dir} is not a directory")
            return None, problems
        return run_dir, problems
    hits = _run_dirs_by_id(Path(args.runs_root), args.run_id)
    if not hits:
        problems.append(f"no run with id {args.run_id!r} under {args.runs_root}")
        return None, problems
    if len(hits) > 1:
        problems.append(f"ambiguous run id {args.run_id!r}: {hits}")
        return None, problems
    return Path(hits[0]), problems


def _config_identity_checks(run_meta: dict, raw: dict) -> list[str]:
    """Explicit field checks on top of the config_sha equality (typed reasons, not a silent hash)."""
    reasons: list[str] = []
    run_cfg = run_meta.get("config") if isinstance(run_meta.get("config"), dict) else {}
    run_search = run_cfg.get("search") if isinstance(run_cfg.get("search"), dict) else {}
    expected_search = raw.get("search") if isinstance(raw.get("search"), dict) else {}
    for key in ("seed", "algorithm", "fitness", "budget_counts", "infeasible_penalty",
                "error_policy"):
        want = expected_search.get(key)
        have = run_search.get(key)
        if key == "budget_counts" and want is None:
            want = "new"
        if key == "infeasible_penalty" and want is None:
            want = "flat"
        if key == "error_policy" and want is None:
            want = "legacy"
        if key == "fitness":
            want = "" if want is None else str(want).strip()
            have = "" if have is None else str(have).strip()
        if key in run_search or key in expected_search:
            if want != have:
                reasons.append(f"config.search.{key}: run {have!r} != expected {want!r}")
    run_objective = run_cfg.get("objective") if isinstance(run_cfg.get("objective"), dict) else {}
    expected_objective = raw.get("objective") if isinstance(raw.get("objective"), dict) else {}
    if run_objective.get("version") != expected_objective.get("version"):
        reasons.append(
            f"config.objective.version: run {run_objective.get('version')!r} != expected "
            f"{expected_objective.get('version')!r}")
    return reasons


def _provenance_start_checks(provenance: dict | None, run_meta: dict) -> list[str]:
    reasons: list[str] = []
    starts = provenance.get("starts") if isinstance(provenance, dict) else None
    if not isinstance(starts, list) or not starts:
        return reasons  # absence is recorded by identity_from_meta; not a contradiction by itself
    stored = run_meta.get("config_sha")
    for index, start in enumerate(starts):
        if not isinstance(start, dict):
            reasons.append(f"provenance start {index} is not an object")
            continue
        sha = start.get("config_sha")
        if sha and stored and sha != stored:
            reasons.append(f"provenance start {index} config_sha {sha} != run.json {stored}")
    return reasons


def _budget_decision(identity: dict, checkpoint: dict,
                     census: dict, requested: int) -> tuple[dict, list[str]]:
    reasons: list[str] = []
    strict_cfg = (identity.get("infeasible_penalty") == "resample_strict"
                  or identity.get("error_policy") == "retry_same_then_stop")
    strict = bool(checkpoint.get("present")) or strict_cfg
    budget_counts = identity.get("budget_counts") or "new"
    decision: dict = {
        "requested_cumulative": int(requested),
        "budget_counts": budget_counts,
        "strict": strict,
    }
    if checkpoint.get("present") and not strict_cfg:
        reasons.append("strict checkpoint is present but the config is not a strict CMA run")
    if strict:
        if census["rows_total"] == 0 and not checkpoint.get("present"):
            decision.update({"semantics": "strict-fresh", "dispatch_budget": int(requested),
                             "used": 0, "remaining": int(requested)})
            return decision, reasons
        if not checkpoint.get("present"):
            reasons.append("strict run has history but no cma/strict_state.json")
            decision.update({"semantics": "strict-missing-checkpoint",
                             "dispatch_budget": None, "used": None, "remaining": None})
            return decision, reasons
        caps = checkpoint.get("caps") if isinstance(checkpoint.get("caps"), dict) else {}
        old_budget = caps.get("budget")
        boundary = checkpoint.get("boundary") if isinstance(checkpoint.get("boundary"), dict) else {}
        used = boundary.get("n_valid") if budget_counts == "valid" else boundary.get("n_new")
        if not isinstance(old_budget, int):
            reasons.append("strict checkpoint caps.budget is not an integer")
        if not isinstance(used, int):
            used = checkpoint.get("valid") if isinstance(checkpoint.get("valid"), int) else 0
        remaining = int(requested) - int(used or 0)
        decision.update({"semantics": "strict-cumulative", "old_caps_budget": old_budget,
                         "used": int(used or 0), "remaining": remaining,
                         "dispatch_budget": int(requested),
                         "extensions": checkpoint.get("extensions")})
        if isinstance(old_budget, int) and int(requested) < old_budget:
            reasons.append(
                f"strict cumulative budget would shrink ({old_budget} -> {requested}); caps persist")
        if remaining <= 0:
            reasons.append(
                f"strict cumulative budget already reached (used {used} >= requested {requested})")
        return decision, reasons
    # Plain CMA: the CLI's --budget is new work for THIS invocation.
    if census["parse_errors"]:
        reasons.extend(f"search.ndjson: {e}" for e in census["parse_errors"])
    if census["duplicate_conflict"]:
        reasons.append("conflicting duplicate design_hash rows; refusing a plain resume")
    valid_uncached = sum(1 for row in census["valid_rows"] if row.get("cached") is not True)
    used = valid_uncached if budget_counts == "valid" else int(census["noncached_rows"])
    remaining = int(requested) - int(used)
    decision.update({"semantics": "plain-remaining", "used": int(used),
                     "remaining": remaining, "dispatch_budget": max(0, remaining),
                     "noncached_rows": int(census["noncached_rows"]),
                     "valid_uncached_rows": int(valid_uncached)})
    if remaining <= 0:
        reasons.append(
            f"plain cumulative budget already reached (used {used} >= requested {requested}); "
            f"refusing to pass the full cap as new work")
    return decision, reasons


def build_parser() -> Parser:
    p = Parser(prog="resume_latest.py", description=__doc__.splitlines()[0])
    p.add_argument("legacy", nargs="*", help="rejected legacy name/budget arguments")
    p.add_argument("--run", help="explicit run directory")
    p.add_argument("--run-id", help="explicit pinned run id")
    p.add_argument("--summary", help="night whose summary.jsonl pins the prerequisite")
    p.add_argument("--job", help="job id inside --summary")
    p.add_argument("--budget", type=int,
                   help="new CUMULATIVE valid budget (strict) / cumulative target (plain)")
    p.add_argument("--check", action="store_true",
                   help="resolve and print the decision; write nothing and dispatch nothing")
    p.add_argument("--runs-root", default=str(DEFAULT_RUNS))
    p.add_argument("--expect-config",
                   help="resolved config snapshot (default: run_dir/config.yaml)")
    p.add_argument("--expect-config-name", help="pin run.json.config_name")
    return p


def main(argv=None) -> int:
    try:
        args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    except CliError as exc:
        return refuse(f"resume REFUSED: {exc}")
    if args.legacy:
        return refuse(
            "name-only selection was removed: pass --run <dir>, --run-id <id> or "
            f"--summary <night> --job <id>; legacy arguments {args.legacy!r} are not a pin")
    if args.budget is None:
        return refuse("--budget is required (the new cumulative target)")
    if args.budget <= 0:
        return refuse(f"--budget must be positive, got {args.budget}")
    run_dir, problems = resolve_selector(args)
    if problems or run_dir is None:
        return refuse(problems or "run selector did not resolve")
    run_meta = _load_run_meta(run_dir)
    if run_meta is None:
        return refuse(f"missing/unreadable {run_dir / 'run.json'}")
    run_id = run_meta.get("run_id")
    if run_id != run_dir.name:
        return refuse(f"run.json run_id {run_id!r} != run dir name {run_dir.name!r}")
    duplicates = _duplicate_run_ids(Path(args.runs_root)).get(str(run_id), [])
    if len(duplicates) > 1:
        return refuse(f"duplicate run identity {run_id!r}: {duplicates}")
    config_name = run_meta.get("config_name")
    if args.expect_config_name is not None and args.expect_config_name != config_name:
        return refuse(
            f"config_name: run {config_name!r} != pinned {args.expect_config_name!r}")
    config_path = (selection.resolve_run_dir(args.expect_config, ROOT) if args.expect_config
                   else (run_dir / "config.yaml"))
    if not config_path.is_file():
        return refuse(f"expected config snapshot {config_path} is missing")
    try:
        expected_raw = load_resolved_raw(config_path)
    except Exception as exc:  # noqa: BLE001 - a preflight refusal, never a crash
        return refuse(f"cannot resolve expected config {config_path}: "
                      f"{type(exc).__name__}: {exc}")
    if not isinstance(expected_raw, dict) or not expected_raw:
        return refuse(f"expected config {config_path} resolved to nothing")

    provenance = selection.read_json(run_dir / "provenance.json")
    identity = selection.identity_from_meta(run_meta, provenance, expected_raw=expected_raw)
    reasons = list(identity["problems"])
    reasons.extend(_provenance_start_checks(provenance, run_meta))
    reasons.extend(_config_identity_checks(run_meta, expected_raw))
    census = selection.row_census(run_dir, require_response=True)
    if census["parse_errors"]:
        reasons.extend(f"search.ndjson: {e}" for e in census["parse_errors"])
    if census["duplicate_conflict"]:
        for dup in census["duplicate_conflict"]:
            reasons.append(f"conflicting duplicate design_hash {dup['design_hash']} rows {dup['n']}")
    if census["artifact_missing"]:
        reasons.append(f"valid row(s) missing response artifact: {census['artifact_missing'][:8]}")
    ok_invalid = [r for r in census["invalid_rows"] if r.get("reason") != "ok_not_true"]
    if ok_invalid:
        reasons.append(f"{len(ok_invalid)} ok row(s) lack a usable design/objective: {ok_invalid[:5]}")
    expected_identity = selection.strict_expected_identity(expected_raw)
    checkpoint = selection.checkpoint_report(run_dir, expected_identity,
                                             row_count=census["rows_total"])
    if checkpoint["present"]:
        reasons.extend(f"strict checkpoint: {p}" for p in checkpoint["problems"])
        reasons.extend(f"strict checkpoint: {p}" for p in checkpoint["identity_mismatches"])
    budget, budget_reasons = _budget_decision(identity, checkpoint, census, int(args.budget))
    reasons.extend(budget_reasons)
    mode = run_meta.get("mode")
    if not isinstance(mode, str) or not mode:
        reasons.append("run.json has no mode; refusing to guess the fidelity")
    command = None
    if not reasons:
        dispatch_budget = budget["dispatch_budget"]
        command = [str(ROOT / ".venv/Scripts/hornlab-search.exe"), "search",
                   "--resume", str(run_dir), "--budget", str(dispatch_budget),
                   "--mode", str(mode)]
    decision = {
        "schema": DECISION_SCHEMA,
        "decision": "refuse" if reasons else "resume",
        "dispatch": False if args.check else bool(not reasons),
        "check": bool(args.check),
        "selector": ("summary" if args.summary else ("run-id" if args.run_id else "run")),
        "run_id": run_id,
        "run_dir": str(run_dir),
        "config_name": config_name,
        "mode": mode,
        "run_json_status": run_meta.get("status"),
        "identity": identity,
        "rows": {k: v for k, v in census.items() if k != "valid_rows"},
        "checkpoint": checkpoint,
        "budget": budget,
        "command": command,
        "reasons": reasons,
    }
    if reasons:
        print_decision(decision)
        return 2
    print_decision(decision)
    if args.check:
        return 0
    try:
        return dispatch(command)
    except OSError as exc:
        return refuse(f"could not start the resume command: {type(exc).__name__}: {exc}",
                      run_id=run_id, run_dir=str(run_dir), command=command)


def dispatch(cmd: list[str]) -> int:
    """The only place this script can start a process. Tests monkeypatch it (and subprocess)."""
    import subprocess

    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
