"""Rev 6.2 section 4b: propose -> solve cycle driver for the BO arms.

Why this exists
---------------
``tools/analysis/rev6_bo_follow.py`` issues at most one proposal per invocation by design:
``--smoke``/``--time-fit`` force ``cap = 1`` and ``issue_proposals`` refuses to issue while a
proposal is still pending
(``to_issue = min(max(0, batch - len(pending)), remaining)``).  ``tools/analysis/rev6_bo_arm.py``
solves whatever the journal holds, but it never runs the proposer.  Neither tool can drive an arm
alone: the campaign's 3-solve smoke and the 60-solve arms need a cycle.

One round is: run the proposal tool (the first round cold, later rounds ``--resume <state>``;
always ``--budget N --batch 1``), then run ``rev6_bo_arm.py solve --journal ... --run ...
--max <batch>``.  Proposals resolve by ``design_hash`` in the run's own ``search.ndjson`` -- the
proposal tool never writes a ``resolved`` journal record -- so "unresolved" here always means
"journal proposal with no row in the run", exactly the state the proposal tool's next
``--resume`` reads.

The no-solve resume proof
-------------------------
Before the first solve the driver calls the proposal tool once more with ``--resume`` and asserts
the journal did not change (byte sha256, non-empty line count and proposal indices).  That is the
section 4b R7 property: a restart with no new solve issues nothing.  A mismatch stops the driver
with exit 2 and the captured bytes in the report.

Stop conditions
---------------
* ``proposal_index >= budget`` in the proposal state **and** no proposal without a run row:
  budget complete (exit 0).
* ``--max-rounds`` reached (exit 0; that is what ``--dry-run`` uses by default).
* proposal tool exit 2 (typed refusal) or an unexpected exit: stop, report bytes (exit 2 / 1).
* ``rev6_bo_arm.py solve`` exit 3 (GPU busy / solver crash) or 2 (typed refusal): stop with the
  captured bytes (exit 3 / 2).
* two consecutive rounds with no new journal line, run row or state index: stall (exit 2).

Commands
--------
    .venv\\Scripts\\python.exe tools/analysis/rev6_bo_arm_loop.py \\
        --bayes-python <bayes python> \\
        --run runs/<run_id> --journal runs/bo_follow/<run_id>/proposal_journal.jsonl \\
        --state runs/bo_follow/<run_id>/state.json --budget 60 [--batch 1] \\
        [--max-rounds N] [--dry-run] [--report PATH]

``--smoke N`` is shorthand for ``--budget N --max-rounds N`` (the 3-solve smoke is
``--smoke 3``).  ``--dry-run`` passes ``--dry-run`` to the solver, so proposals are still decoded
and identity-checked but nothing is meshed or solved and no row is written; it defaults to
``--max-rounds 1`` so a dry run cannot spin.

Interpreter identity
--------------------
The driver runs in the production ``.venv``; the proposal tool runs in the Bayesian interpreter
(``--bayes-python``) with the caller's ``PYTHONPATH`` inherited (the proven runtime copy).  Both
interpreters and both resolved ``hornlab_search`` paths are printed and recorded in the report.
Thread caps and ``HORNLAB_GPU_LOCK`` are the caller's: this tool sets no global environment.

Writes: the report (default ``<journal dir>/loop_report.json``) plus whatever the two tools write
in their own directories (``runs/bo_follow/<run_id>/`` and the source run).  Nothing else.

Exit codes: 0 budget complete / clean stop; 2 typed refusal (proposal, journal, no-solve-resume
mismatch, stall); 3 solve infrastructure abort; 1 interpreter/tooling error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

#: Repo root of THIS file.  Appended, never prepended: a runtime copy of ``hornlab_search`` on
#: PYTHONPATH (or installed editable) wins, exactly as in the two tools this driver runs.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

import hornlab_search  # noqa: E402  (path established above)
from hornlab_search.search.evaluate import read_ndjson  # noqa: E402
from tools.analysis.optimizer_benchmark import (  # noqa: E402
    JOURNAL_NAME,
    BenchmarkJournal,
    BenchmarkJournalError,
)

TOOL = "tools/analysis/rev6_bo_arm_loop.py"
REPORT_SCHEMA = "rev6-bo-arm-loop-v1"
PROPOSAL_TOOL = ROOT / "tools" / "analysis" / "rev6_bo_follow.py"
RUNNER_TOOL = ROOT / "tools" / "analysis" / "rev6_bo_arm.py"
PROBE_CODE = "import sys, hornlab_search; print(sys.executable); print(hornlab_search.__file__)"
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_REFUSED = 2
EXIT_ABORT = 3
#: Two consecutive no-progress rounds are a stall, not a slow machine.
STALL_ROUNDS = 2


class LoopRefusal(RuntimeError):
    """A typed refusal (proposal/journal/no-solve-resume mismatch/stall): exit 2."""

    def __init__(self, message: str, *, reason: str = "refusal"):
        super().__init__(str(message))
        self.reason = str(reason)


class LoopAbort(RuntimeError):
    """The solver reported an infrastructure abort: exit 3."""

    def __init__(self, message: str, *, reason: str = "solve_abort"):
        super().__init__(str(message))
        self.reason = str(reason)


class LoopError(RuntimeError):
    """An interpreter/tooling error the driver cannot classify: exit 1."""

    def __init__(self, message: str, *, reason: str = "error"):
        super().__init__(str(message))
        self.reason = str(reason)


# --------------------------------------------------------------------------- helpers


def _write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    tmp.replace(path)


def _read_state(path: Path) -> dict:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LoopRefusal(f"{path}: proposal state unreadable ({type(exc).__name__}: {exc})",
                          reason="state") from None
    if not isinstance(payload, dict):
        raise LoopRefusal(f"{path}: proposal state is not a JSON object", reason="state")
    return payload


def _driver_identity() -> dict:
    return {"python": sys.executable,
            "hornlab_search_file": str(Path(hornlab_search.__file__).resolve()),
            "version": sys.version.split()[0]}


def probe_interpreter(python: Path) -> dict:
    """Which python/``hornlab_search`` the Bayesian interpreter resolves (best evidence line)."""
    result = run_command([python, "-c", PROBE_CODE], label="bayes-probe")
    lines = [line.strip() for line in result["stdout"].splitlines() if line.strip()]
    result["python"] = lines[0] if lines else None
    result["hornlab_search_file"] = lines[1] if len(lines) > 1 else None
    result["ok"] = bool(result["exit"] == 0 and result["hornlab_search_file"])
    if not result["ok"]:
        raise LoopError(
            f"the Bayesian interpreter {python} cannot import hornlab_search "
            f"(exit {result['exit']}): {result['stderr'].strip()[:400]}", reason="interpreter")
    return result


def run_command(cmd, *, label: str = "", cwd: Path = ROOT) -> dict:
    """Run one command, capturing stdout/stderr bytes decoded losslessly enough for evidence."""
    argv = [str(part) for part in cmd]
    started = time.perf_counter()
    try:
        proc = subprocess.run(argv, cwd=str(cwd), capture_output=True)
    except OSError as exc:
        raise LoopError(f"cannot run {argv[0]}: {exc}", reason="tooling") from None
    result = {"label": label, "cmd": argv, "exit": int(proc.returncode),
              "stdout": proc.stdout.decode("utf-8", errors="replace"),
              "stderr": proc.stderr.decode("utf-8", errors="replace"),
              "seconds": round(time.perf_counter() - started, 3)}
    return result


def journal_snapshot(path: Path) -> dict:
    """The journal's exact bytes plus its proposal indices (never writes the file)."""
    path = Path(path)
    if not path.is_file():
        return {"exists": False, "bytes": 0, "lines": 0, "sha256": None, "indices": [],
                "proposed": [], "unresolved": [], "incomplete_tail": False}
    data = path.read_bytes()
    try:
        recovery = BenchmarkJournal(path).recover()
    except BenchmarkJournalError as exc:
        raise LoopRefusal(f"{path}: proposal journal refused: {exc}", reason="journal") from None
    indices = [record.get("proposal_index") for record in recovery.proposed]
    if len(set(indices)) != len(indices):
        raise LoopRefusal(f"{path}: duplicate proposal_index in the journal: {indices}",
                          reason="journal")
    return {"exists": True, "bytes": len(data),
            "lines": sum(1 for line in data.splitlines() if line.strip()),
            "sha256": hashlib.sha256(data).hexdigest(), "indices": indices,
            "proposed": list(recovery.proposed), "unresolved": list(recovery.unresolved),
            "incomplete_tail": bool(recovery.incomplete_tail)}


def run_rows(run_dir: Path) -> dict:
    """``{design_hash: [row, ...]}`` from the run's own ``search.ndjson`` (torn tail skipped)."""
    grouped: dict[str, list[dict]] = {}
    for row in read_ndjson(Path(run_dir) / "search.ndjson"):
        if isinstance(row, dict) and row.get("design_hash"):
            grouped.setdefault(str(row["design_hash"]), []).append(row)
    return grouped


def _measured(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        value = row.get("objective")
        if row.get("ok") is True and isinstance(value, (int, float)) \
                and math.isfinite(float(value)):
            out.append(row)
    return out


def pending_records(snapshot: dict, rows: dict) -> list[dict]:
    """Journal proposals with no row in the run: the proposal tool's next ``pending`` set."""
    return [record for record in snapshot["unresolved"]
            if str(record.get("design_hash")) not in rows]


def proposal_table(snapshot: dict, rows: dict, preexisting: set) -> list[dict]:
    """One honest status line per journal proposal (row in the run is the outcome)."""
    table = []
    for record in snapshot["proposed"]:
        digest = record.get("design_hash")
        key = str(digest)
        records = rows.get(key, [])
        entry = {"proposal_index": record.get("proposal_index"), "design_hash": digest,
                 "status": "pending", "objective": None, "cached": None, "row_seconds": None}
        if records:
            measured = _measured(records)
            entry["status"] = ("skipped" if key in preexisting
                               else ("solved" if measured else "refused"))
            entry["cached"] = bool(records[0].get("cached"))
            entry["row_seconds"] = records[0].get("seconds")
            if measured:
                entry["objective"] = float(measured[0]["objective"])
        table.append(entry)
    return table


def _summary_counts(table: list[dict]) -> dict:
    counts = {"solved": 0, "refused": 0, "skipped": 0, "pending": 0}
    for entry in table:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    return counts


def proposal_command(args, *, resume: bool, out_dir: Path) -> list:
    cmd = [Path(args.bayes_python), Path(args.proposal_tool),
           "--run", Path(args.run), "--budget", str(int(args.budget)),
           "--batch", str(int(args.batch)), "--out", Path(out_dir)]
    if resume:
        cmd += ["--resume", Path(args.state)]
    return cmd


def solve_command(args) -> list:
    cmd = [Path(sys.executable), Path(args.runner_tool), "solve",
           "--journal", Path(args.journal), "--run", Path(args.run),
           "--max", str(int(args.batch))]
    if args.dry_run:
        cmd.append("--dry-run")
    return cmd


def _journal_fingerprint(snapshot: dict) -> dict:
    return {key: snapshot.get(key)
            for key in ("exists", "bytes", "lines", "sha256", "indices", "incomplete_tail")}


# --------------------------------------------------------------------------- the cycle


def run_loop(args) -> dict:
    """Run propose -> solve rounds; always return (and write) a report, even on a stop."""
    started = time.time()
    report = {
        "schema": REPORT_SCHEMA, "tool": TOOL,
        "run": str(Path(args.run).resolve()),
        "journal": str(Path(args.journal).resolve()),
        "state": str(Path(args.state).resolve()),
        "out": None,
        "report": None,
        "budget": int(args.budget), "batch": int(args.batch),
        "max_rounds": None if args.max_rounds is None else int(args.max_rounds),
        "dry_run": bool(args.dry_run), "smoke": None if args.smoke is None else int(args.smoke),
        "interpreters": {"driver": _driver_identity()},
        "first_round_mode": None, "no_solve_resume": None, "rounds": [],
        "proposals": [], "counts": {"rounds": 0, "proposals_issued": 0, "solved": 0,
                                    "refused": 0, "skipped": 0, "pending": 0},
        "gpu_seconds": None,
        "gpu_seconds_note": ("the runner does not report GPU seconds; per-row seconds.solve from "
                             "search.ndjson is recorded per proposal when present"),
        "stop_reason": None, "error": None, "last_command": None,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
        "finished_utc": None, "exit_code": EXIT_OK,
    }
    report_path = (Path(args.report) if args.report is not None
                   else Path(args.journal).parent / "loop_report.json")
    report["report"] = str(report_path)
    round_no = 0
    stall = 0
    last_signature = None
    preexisting: set = set()

    def say(message: str) -> None:
        print(f"rev6_bo_arm_loop: {message}", flush=True)

    def fail(exc) -> None:
        report["stop_reason"] = exc.reason
        report["error"] = str(exc)
        report["exit_code"] = (EXIT_REFUSED if isinstance(exc, LoopRefusal)
                               else EXIT_ABORT if isinstance(exc, LoopAbort) else EXIT_ERROR)
        last = report.get("last_command")
        print(f"rev6_bo_arm_loop {'REFUSED' if report['exit_code'] == 2 else 'ABORT' if report['exit_code'] == 3 else 'ERROR'}: {exc}", file=sys.stderr)
        if isinstance(last, dict):
            print(f"rev6_bo_arm_loop: last command ({last['label']}, exit {last['exit']}): "
                  f"{' '.join(last['cmd'])}", file=sys.stderr)
            if last["stdout"].strip():
                print("---- stdout ----\n" + last["stdout"].rstrip(), file=sys.stderr)
            if last["stderr"].strip():
                print("---- stderr ----\n" + last["stderr"].rstrip(), file=sys.stderr)

    try:
        run_dir = Path(args.run).resolve()
        journal = Path(args.journal).resolve()
        state = Path(args.state).resolve()
        if not run_dir.is_dir():
            raise LoopRefusal(f"--run {run_dir} is not a directory", reason="paths")
        if journal.name != JOURNAL_NAME:
            raise LoopRefusal(
                f"--journal must be {JOURNAL_NAME} (the proposal tool writes that name in --out); "
                f"got {journal.name}", reason="paths")
        if state != journal.parent / "state.json":
            raise LoopRefusal(
                f"--state must be {journal.parent / 'state.json'} (the proposal tool writes that "
                f"name in --out); got {state}", reason="paths")
        for label, path in (("--proposal-tool", Path(args.proposal_tool)),
                            ("--runner-tool", Path(args.runner_tool))):
            if not path.is_file():
                raise LoopError(f"{label} {path} is not a file", reason="tooling")

        # The proposal tool refuses an --out whose journal (compared as a STRING) differs from
        # the one its state recorded, so an existing arm must reuse the state's own directory.
        out_dir = journal.parent
        if state.is_file():
            recorded = _read_state(state).get("journal")
            if isinstance(recorded, str) and recorded:
                if Path(recorded).resolve() != journal:
                    raise LoopRefusal(
                        f"the proposal state records journal {recorded}, but --journal is "
                        f"{journal}; refusing to split the proposal stream", reason="paths")
                out_dir = Path(recorded).parent
        report["out"] = str(out_dir)

        driver = report["interpreters"]["driver"]
        say(f"driver python = {driver['python']} ; hornlab_search = "
            f"{driver['hornlab_search_file']}")
        bayes = probe_interpreter(Path(args.bayes_python))
        report["interpreters"]["bayes"] = bayes
        say(f"bayes python  = {bayes['python']} ; hornlab_search = "
            f"{bayes['hornlab_search_file']}")
        say(f"run={run_dir} journal={journal} state={state} budget={args.budget} "
            f"batch={args.batch} dry_run={bool(args.dry_run)}")

        initial = journal_snapshot(journal)
        report["first_round_mode"] = "resume" if state.is_file() else "cold"
        start_rows = run_rows(run_dir)
        preexisting = {str(record.get("design_hash")) for record in initial["proposed"]
                       if str(record.get("design_hash")) in start_rows}
        if args.dry_run:
            say("dry run: proposals are decoded and identity-checked, no row is written")
        if report["first_round_mode"] == "resume":
            say(f"existing proposal state: starting from --resume {state}")

        while True:
            before = journal_snapshot(journal)
            state_payload = _read_state(state) if state.is_file() else {}
            resume = state.is_file()
            propose_cmd = proposal_command(args, resume=resume, out_dir=out_dir)
            propose = run_command(propose_cmd, label=f"round {round_no + 1} propose")
            report["last_command"] = propose
            if propose["exit"] == EXIT_REFUSED:
                raise LoopRefusal(
                    f"proposal tool refused (exit 2): {propose['stderr'].strip()[:400]}",
                    reason="proposal_refusal")
            if propose["exit"] != EXIT_OK:
                raise LoopError(
                    f"proposal tool exited {propose['exit']}: "
                    f"{(propose['stderr'] or propose['stdout']).strip()[:400]}",
                    reason="proposal_error")
            after = journal_snapshot(journal)
            new_indices = [index for index in after["indices"]
                           if index not in before["indices"]]
            if after["lines"] < before["lines"]:
                raise LoopRefusal(
                    f"journal shrank ({before['lines']} -> {after['lines']} lines)",
                    reason="journal")
            expected = []
            if new_indices:
                base = max(before["indices"]) + 1 if before["indices"] else 0
                expected = [base + offset for offset in range(len(new_indices))]
            if new_indices and sorted(new_indices) != expected:
                raise LoopRefusal(
                    f"proposal indices are not strictly increasing: {before['indices']} -> "
                    f"{after['indices']}", reason="journal")
            state_payload = _read_state(state) if state.is_file() else state_payload
            state_index = int(state_payload.get("proposal_index", 0) or 0)
            if new_indices:
                say(f"round {round_no + 1}: proposal {new_indices} issued "
                    f"(state index {state_index}, {after['lines']} journal line(s))")
            else:
                say(f"round {round_no + 1}: no new proposal "
                    f"(state index {state_index}, {after['lines']} journal line(s))")

            # section 4b R7, exactly once, before the first solve.
            if report["no_solve_resume"] is None:
                proof = run_command(proposal_command(args, resume=True, out_dir=out_dir),
                                    label="no-solve resume")
                report["last_command"] = proof
                proof_after = journal_snapshot(journal)
                same = (proof["exit"] == EXIT_OK
                        and _journal_fingerprint(after) == _journal_fingerprint(proof_after))
                report["no_solve_resume"] = {
                    "ok": bool(same), "command": proof,
                    "journal_before": _journal_fingerprint(after),
                    "journal_after": _journal_fingerprint(proof_after)}
                if not same:
                    raise LoopRefusal(
                        "the no-solve resume changed the proposal journal "
                        f"(lines {after['lines']} -> {proof_after['lines']}, indices "
                        f"{after['indices']} -> {proof_after['indices']}, exit {proof['exit']})",
                        reason="no_solve_resume")
                state_payload = _read_state(state) if state.is_file() else state_payload
                state_index = int(state_payload.get("proposal_index", 0) or 0)
                say(f"no-solve resume OK: {proof_after['lines']} line(s), indices "
                    f"{proof_after['indices']}, journal unchanged")

            rows = run_rows(run_dir)
            pending = pending_records(after, rows)
            if state_index >= int(args.budget) and not pending:
                report["stop_reason"] = "budget"
                report["stop_check"] = {"round": round_no + 1, "state_index": state_index,
                                        "pending": 0, "rows": len(rows),
                                        "journal_lines": after["lines"]}
                say(f"budget complete: {state_index} proposal(s) issued, {len(rows)} row(s)")
                break
            if args.max_rounds is not None and round_no >= int(args.max_rounds):
                report["stop_reason"] = "max_rounds"
                report["stop_check"] = {"round": round_no + 1, "state_index": state_index,
                                        "pending": len(pending), "rows": len(rows),
                                        "journal_lines": after["lines"]}
                say(f"stopped at --max-rounds {args.max_rounds} before the solve")
                break

            entry = {"round": round_no + 1, "propose": propose,
                     "journal_after_propose": _journal_fingerprint(after),
                     "issued": new_indices, "state_index": state_index,
                     "rows": len(rows), "pending": len(pending), "solve": None}
            solve = run_command(solve_command(args), label=f"round {round_no + 1} solve")
            report["last_command"] = solve
            entry["solve"] = solve
            if solve["exit"] == EXIT_ABORT:
                report["rounds"].append(entry)
                raise LoopAbort(
                    f"solver aborted (exit 3): {solve['stderr'].strip()[:400]}",
                    reason="solve_abort")
            if solve["exit"] == EXIT_REFUSED:
                report["rounds"].append(entry)
                raise LoopRefusal(
                    f"solver typed refusal (exit 2): {solve['stderr'].strip()[:400]}",
                    reason="solve_refusal")
            if solve["exit"] != EXIT_OK:
                report["rounds"].append(entry)
                raise LoopError(
                    f"solver exited {solve['exit']}: "
                    f"{(solve['stderr'] or solve['stdout']).strip()[:400]}",
                    reason="solve_error")
            round_no += 1
            rows = run_rows(run_dir)
            pending = pending_records(journal_snapshot(journal), rows)
            entry["rows_after"] = len(rows)
            entry["pending_after"] = len(pending)
            report["rounds"].append(entry)
            say(f"round {round_no}: solve exit 0 -> {len(rows)} row(s), {len(pending)} "
                f"proposal(s) without a row")

            signature = (journal_snapshot(journal)["lines"], len(rows), state_index)
            stall = stall + 1 if signature == last_signature else 0
            last_signature = signature
            if stall >= STALL_ROUNDS:
                raise LoopRefusal(
                    f"stalled: {STALL_ROUNDS + 1} consecutive rounds with no new journal line, "
                    "run row or state index", reason="stall")
            if state_index >= int(args.budget) and not pending:
                report["stop_reason"] = "budget"
                report["stop_check"] = {"round": round_no, "state_index": state_index,
                                        "pending": 0, "rows": len(rows),
                                        "journal_lines": signature[0]}
                say(f"budget complete: {state_index} proposal(s) issued, {len(rows)} row(s)")
                break
            if args.max_rounds is not None and round_no >= int(args.max_rounds):
                report["stop_reason"] = "max_rounds"
                report["stop_check"] = {"round": round_no, "state_index": state_index,
                                        "pending": len(pending), "rows": len(rows),
                                        "journal_lines": signature[0]}
                say(f"stopped at --max-rounds {args.max_rounds}")
                break
    except (LoopRefusal, LoopAbort, LoopError) as exc:
        fail(exc)
    finally:
        if report["stop_reason"] is None:
            report["stop_reason"] = "error"
            report["exit_code"] = EXIT_ERROR
        try:
            final = journal_snapshot(Path(args.journal))
        except LoopRefusal:
            final = {"exists": False, "bytes": 0, "lines": 0, "sha256": None, "indices": [],
                     "proposed": [], "unresolved": [], "incomplete_tail": False}
        rows = run_rows(Path(args.run))
        table = proposal_table(final, rows, preexisting)
        report["proposals"] = table
        counts = _summary_counts(table)
        counts["rounds"] = len([entry for entry in report["rounds"]
                                if entry.get("solve") is not None])
        counts["proposals_issued"] = len(final["indices"])
        report["counts"] = counts
        report["journal_final"] = _journal_fingerprint(final)
        report["rows"] = len(rows)
        report["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            _write_json(report_path, report)
            say(f"report: {report_path}")
        except OSError as exc:
            print(f"rev6_bo_arm_loop: could not write the report {report_path}: {exc}",
                  file=sys.stderr)
            report["exit_code"] = EXIT_ERROR if report["exit_code"] == EXIT_OK else \
                report["exit_code"]
        if report["exit_code"] == EXIT_OK:
            say(f"{report['stop_reason']}: {counts['solved']} solved, {counts['refused']} "
                f"refused, {counts['skipped']} skipped, {counts['pending']} pending; "
                f"{counts['rounds']} round(s), exit 0")
    return report


# --------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Rev 6.2 section 4b propose -> solve cycle driver for the BO arms")
    parser.add_argument("--bayes-python", type=Path, required=True,
                        help="the Bayesian interpreter that runs rev6_bo_follow.py")
    parser.add_argument("--run", type=Path, required=True,
                        help="the source screen run the cohort/proposals belong to")
    parser.add_argument("--journal", type=Path, required=True,
                        help="runs/bo_follow/<run_id>/proposal_journal.jsonl")
    parser.add_argument("--state", type=Path, required=True,
                        help="runs/bo_follow/<run_id>/state.json")
    parser.add_argument("--budget", type=int, default=None,
                        help="total proposals for the arm (the proposal tool's --budget)")
    parser.add_argument("--smoke", type=int, default=None,
                        help="shorthand for --budget N --max-rounds N (3-solve smoke: --smoke 3)")
    parser.add_argument("--batch", type=int, default=1,
                        help="proposals per round and the solver's --max (default 1)")
    parser.add_argument("--max-rounds", type=int, default=None,
                        help="stop after N propose+solve rounds (dry runs default to 1)")
    parser.add_argument("--dry-run", action="store_true",
                        help="propose for real, decode/identity-check but never solve or write a row")
    parser.add_argument("--report", type=Path, default=None,
                        help="report JSON (default <journal dir>/loop_report.json)")
    parser.add_argument("--proposal-tool", type=Path, default=PROPOSAL_TOOL,
                        help="override tools/analysis/rev6_bo_follow.py (tests/layout)")
    parser.add_argument("--runner-tool", type=Path, default=RUNNER_TOOL,
                        help="override tools/analysis/rev6_bo_arm.py (tests/layout)")
    args = parser.parse_args(argv)
    if args.smoke is not None:
        if args.smoke < 1:
            parser.error("--smoke must be >= 1")
        if args.budget is not None and args.budget != args.smoke:
            parser.error("--smoke N means --budget N; do not pass a different --budget")
        args.budget = args.smoke
        if args.max_rounds is None:
            args.max_rounds = args.smoke
    if args.budget is None:
        parser.error("--budget N (or --smoke N) is required")
    if args.budget < 1:
        parser.error("--budget must be >= 1")
    if args.batch < 1:
        parser.error("--batch must be >= 1")
    if args.max_rounds is not None and args.max_rounds < 1:
        parser.error("--max-rounds must be >= 1")
    if args.dry_run and args.max_rounds is None:
        args.max_rounds = 1
    report = run_loop(args)
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
