"""CPU-only tests for tools/analysis/rev6_bo_arm_loop.py (the propose -> solve cycle driver).

No mesh, no solver, no GPU, no network: the Bayesian proposal tool and the arm runner are both
replaced by temporary Python scripts that speak the real interfaces (one proposal per invocation
while nothing is pending, resolution by ``design_hash`` in the run's ``search.ndjson``).  Every
test runs the driver through its CLI in-process.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from tools.analysis import rev6_bo_arm_loop as loop

ROOT = Path(__file__).resolve().parents[1]

FAKE_BAYES = r'''
import argparse, json, os, sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--run", required=True)
parser.add_argument("--budget", type=int, required=True)
parser.add_argument("--batch", type=int, default=None)
parser.add_argument("--resume", default=None)
parser.add_argument("--out", required=True)
args = parser.parse_args()

out = Path(args.out)
journal = out / "proposal_journal.jsonl"
state_path = out / "state.json"
behavior = os.environ.get("FAKE_BAYES_BEHAVIOR", "ok")
if behavior == "refuse":
    print("rev6_bo_follow REFUSED: fake trigger shortfall: 17 unique valid solves < 24",
          file=sys.stderr)
    sys.exit(2)

records = []
if journal.is_file():
    records = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
               if line.strip()]
proposed = [r for r in records if r.get("event") == "proposed"]
resolved = {r["record_id"] for r in records if r.get("event") == "resolved"}
pending = [r for r in proposed if r.get("record_id") not in resolved]

if args.resume:
    if not Path(args.resume).is_file():
        print("REFUSED: no state " + args.resume, file=sys.stderr)
        sys.exit(2)
    state = json.loads(Path(args.resume).read_text(encoding="utf-8"))
else:
    if state_path.is_file():
        print("REFUSED: state exists; pass --resume", file=sys.stderr)
        sys.exit(2)
    state = {"proposal_index": 0, "budget": args.budget, "journal": str(journal)}
index = int(state.get("proposal_index", 0))

row_hashes = set()
run_rows = Path(args.run) / "search.ndjson"
if run_rows.is_file():
    for line in run_rows.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                row_hashes.add(json.loads(line).get("design_hash"))
            except ValueError:
                pass
pending = [r for r in pending if r.get("design_hash") not in row_hashes]
if behavior == "issue_always":
    issue = index < args.budget
else:
    issue = (not pending) and index < args.budget
if issue:
    record = {"schema": "optimizer-benchmark-journal-v1", "event": "proposed",
              "record_id": "rec-%d" % index, "proposal_index": index,
              "design_hash": "design-%d" % index, "params": {"L_mm": 100.0 + index},
              "x": [0.5], "ordered_keys": ["L_mm"]}
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    index += 1
    print("issued proposal %d" % (index - 1))
else:
    print("no proposal (index %d, pending %d)" % (index, len(pending)))
state["proposal_index"] = index
state["budget"] = args.budget
state["journal"] = str(journal)
state_path.parent.mkdir(parents=True, exist_ok=True)
state_path.write_text(json.dumps(state), encoding="utf-8")
sys.exit(0)
'''

FAKE_RUNNER = r'''
import argparse, json, os, sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("command")
parser.add_argument("--journal", required=True)
parser.add_argument("--run", required=True)
parser.add_argument("--max", type=int, default=None)
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()
behavior = os.environ.get("FAKE_RUNNER_BEHAVIOR", "ok")
if behavior == "refuse":
    print("rev6_bo_arm REFUSED: proposal 0 params rebuild design x != recorded y", file=sys.stderr)
    sys.exit(2)
if behavior == "abort":
    print("rev6_bo_arm ABORT: GPU busy: held by nightly campaign (pid 1234)", file=sys.stderr)
    sys.exit(3)

journal = Path(args.journal)
rows_path = Path(args.run) / "search.ndjson"
seen = set()
if rows_path.is_file():
    for line in rows_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                seen.add(json.loads(line).get("design_hash"))
            except ValueError:
                pass
records = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
           if line.strip()]
proposed = [r for r in records if r.get("event") == "proposed"]
pending = [r for r in proposed if r.get("design_hash") not in seen]
limit = len(pending) if args.max is None else max(0, args.max)
solved = 0
for record in pending[:limit]:
    if args.dry_run:
        print("rev6_bo_arm dry-run: proposal %s %s would solve"
              % (record.get("proposal_index"), record.get("design_hash")))
        continue
    count = (len(rows_path.read_text(encoding="utf-8").splitlines())
             if rows_path.is_file() else 0)
    row = {"n": count, "design_hash": record.get("design_hash"), "ok": True,
           "objective": 2.5, "cached": False,
           "seconds": {"mesh": 1.0, "solve": 10.0, "total": 11.0}}
    with rows_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
    seen.add(record.get("design_hash"))
    solved += 1
    print("rev6_bo_arm solve: proposal %s %s solved J=2.5"
          % (record.get("proposal_index"), record.get("design_hash")))
print("rev6_bo_arm: %d solved" % solved)
sys.exit(0)
'''


# --------------------------------------------------------------------------- helpers


def _make_run(tmp_path: Path) -> Path:
    run = tmp_path / "run"
    run.mkdir()
    (run / "search.ndjson").write_text("", encoding="utf-8")
    return run


def _paths(tmp_path: Path) -> dict:
    out = tmp_path / "bo_follow" / "20261211T160728Z-screen-b0a825"
    return {"out": out, "journal": out / "proposal_journal.jsonl", "state": out / "state.json"}


def _write_tools(tmp_path: Path) -> tuple[Path, Path]:
    bayes = tmp_path / "fake_bayes.py"
    bayes.write_text(FAKE_BAYES, encoding="utf-8")
    runner = tmp_path / "fake_runner.py"
    runner.write_text(FAKE_RUNNER, encoding="utf-8")
    return bayes, runner


def _argv(tmp_path: Path, *, run: Path, paths: dict, budget: int | None,
          extra: tuple = ()) -> list:
    bayes, runner = _write_tools(tmp_path)
    argv = ["--bayes-python", sys.executable, "--run", str(run),
            "--journal", str(paths["journal"]), "--state", str(paths["state"])]
    if budget is not None:
        argv += ["--budget", str(budget)]
    argv += ["--proposal-tool", str(bayes), "--runner-tool", str(runner)]
    return argv + list(extra)


def _rows(run: Path) -> list[dict]:
    text = (run / "search.ndjson").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _journal(paths: dict) -> list[dict]:
    if not paths["journal"].is_file():
        return []
    return [json.loads(line) for line in paths["journal"].read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _report(paths: dict) -> dict:
    return json.loads((paths["out"] / "loop_report.json").read_text(encoding="utf-8"))


def _seed_arm1_state(paths: dict, *, run: Path, index: int = 1, budget: int = 3) -> None:
    """An arm-1-like state: one unresolved proposal already issued, no row yet."""
    paths["out"].mkdir(parents=True, exist_ok=True)
    record = {"schema": "optimizer-benchmark-journal-v1", "event": "proposed",
              "record_id": "rec-0", "proposal_index": 0, "design_hash": "design-0",
              "params": {"L_mm": 100.0}, "x": [0.5], "ordered_keys": ["L_mm"]}
    paths["journal"].write_text(json.dumps(record) + "\n", encoding="utf-8")
    paths["state"].write_text(json.dumps({"proposal_index": index, "budget": budget,
                                          "journal": str(paths["journal"])}), encoding="utf-8")


# --------------------------------------------------------------------------- 3-solve smoke


def test_three_round_smoke_reaches_budget(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 0

    report = _report(paths)
    assert report["schema"] == loop.REPORT_SCHEMA
    assert report["stop_reason"] == "budget" and report["exit_code"] == 0
    assert report["no_solve_resume"]["ok"] is True
    assert report["no_solve_resume"]["journal_before"] == report["no_solve_resume"]["journal_after"]
    assert report["counts"]["rounds"] == 3
    assert report["counts"]["solved"] == 3
    assert report["counts"]["pending"] == 0
    assert [entry["proposal_index"] for entry in report["proposals"]] == [0, 1, 2]
    assert [entry["design_hash"] for entry in report["proposals"]] == [
        "design-0", "design-1", "design-2"]
    assert all(entry["status"] == "solved" for entry in report["proposals"])
    assert all(entry["objective"] == 2.5 for entry in report["proposals"])
    assert all(entry["row_seconds"]["solve"] == 10.0 for entry in report["proposals"])
    assert report["gpu_seconds"] is None
    assert [entry["round"] for entry in report["rounds"]] == [1, 2, 3]
    assert report["stop_check"]["state_index"] == 3 and report["stop_check"]["pending"] == 0
    assert [record["proposal_index"] for record in _journal(paths)
            if record["event"] == "proposed"] == [0, 1, 2]
    assert len(_rows(run)) == 3
    assert json.loads(paths["state"].read_text(encoding="utf-8"))["proposal_index"] == 3
    assert report["interpreters"]["driver"]["hornlab_search_file"]
    assert report["interpreters"]["bayes"]["ok"] is True


def test_existing_pending_proposal_is_solved_first(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    _seed_arm1_state(paths, run=run)
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 0

    report = _report(paths)
    assert report["first_round_mode"] == "resume"
    assert report["stop_reason"] == "budget"
    assert report["counts"]["rounds"] == 3 and report["counts"]["solved"] == 3
    assert [entry["proposal_index"] for entry in report["proposals"]] == [0, 1, 2]
    assert len(_rows(run)) == 3
    # the proposal tool compares --out's journal as a STRING with the state's recorded path
    propose = report["rounds"][0]["propose"]["cmd"]
    assert propose[propose.index("--out") + 1] == str(paths["journal"].parent)
    assert Path(report["out"]) == paths["journal"].parent


def test_state_recording_a_different_journal_is_refused(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    _seed_arm1_state(paths, run=run)
    state = json.loads(paths["state"].read_text(encoding="utf-8"))
    state["journal"] = str(tmp_path / "other" / "proposal_journal.jsonl")
    paths["state"].write_text(json.dumps(state), encoding="utf-8")
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 2

    report = _report(paths)
    assert report["stop_reason"] == "paths"
    assert "split the proposal stream" in report["error"]
    assert _rows(run) == []


def test_rows_already_present_are_skipped_not_resolved(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    _seed_arm1_state(paths, run=run)
    (run / "search.ndjson").write_text(
        json.dumps({"n": 0, "design_hash": "design-0", "ok": True, "objective": 1.5}) + "\n",
        encoding="utf-8")
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=2)) == 0

    report = _report(paths)
    assert report["stop_reason"] == "budget"
    assert report["proposals"][0]["status"] == "skipped"
    assert report["proposals"][0]["objective"] == 1.5
    assert report["counts"]["skipped"] == 1
    assert len(_rows(run)) == 2                 # one pre-existing row plus design-1


# --------------------------------------------------------------------------- no-solve resume


def test_no_solve_resume_mismatch_is_refused(tmp_path, monkeypatch):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    monkeypatch.setenv("FAKE_BAYES_BEHAVIOR", "issue_always")
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 2

    report = _report(paths)
    assert report["stop_reason"] == "no_solve_resume"
    proof = report["no_solve_resume"]
    assert proof["ok"] is False
    assert proof["journal_before"]["lines"] == 1
    assert proof["journal_after"]["lines"] == 2
    assert proof["journal_before"]["indices"] == [0]
    assert proof["journal_after"]["indices"] == [0, 1]
    assert all(entry["solve"] is None for entry in report["rounds"])
    assert _rows(run) == []


# --------------------------------------------------------------------------- stops


def test_proposal_refusal_stops_with_captured_bytes(tmp_path, monkeypatch):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    monkeypatch.setenv("FAKE_BAYES_BEHAVIOR", "refuse")
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 2

    report = _report(paths)
    assert report["stop_reason"] == "proposal_refusal"
    assert "fake trigger shortfall" in report["error"]
    assert "fake trigger shortfall" in report["last_command"]["stderr"]
    assert report["counts"]["rounds"] == 0
    assert _rows(run) == []


def test_solve_infrastructure_abort_exits_three_with_captured_bytes(tmp_path, monkeypatch):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    monkeypatch.setenv("FAKE_RUNNER_BEHAVIOR", "abort")
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3)) == 3

    report = _report(paths)
    assert report["stop_reason"] == "solve_abort" and report["exit_code"] == 3
    assert report["rounds"][0]["solve"]["exit"] == 3
    assert "GPU busy" in report["rounds"][0]["solve"]["stderr"]
    assert _rows(run) == []


# --------------------------------------------------------------------------- dry run + smoke


def test_dry_run_decodes_but_writes_no_row(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=3,
                            extra=("--dry-run",))) == 0

    report = _report(paths)
    assert report["dry_run"] is True
    assert report["max_rounds"] == 1 and report["stop_reason"] == "max_rounds"
    assert report["counts"]["rounds"] == 1
    assert report["proposals"][0]["status"] == "pending"
    assert len([record for record in _journal(paths) if record["event"] == "proposed"]) == 1
    assert _rows(run) == []


def test_smoke_flag_maps_to_budget_and_rounds(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    assert loop.main(_argv(tmp_path, run=run, paths=paths, budget=None,
                            extra=("--smoke", "3"))) == 0

    report = _report(paths)
    assert report["budget"] == 3 and report["max_rounds"] == 3 and report["smoke"] == 3
    assert report["counts"]["rounds"] == 3 and report["counts"]["solved"] == 3


def test_state_outside_the_journal_directory_is_refused(tmp_path):
    run = _make_run(tmp_path)
    paths = _paths(tmp_path)
    bayes, runner = _write_tools(tmp_path)
    argv = ["--bayes-python", sys.executable, "--run", str(run),
            "--journal", str(paths["journal"]),
            "--state", str(tmp_path / "elsewhere" / "state.json"),
            "--budget", "3", "--proposal-tool", str(bayes), "--runner-tool", str(runner)]
    assert loop.main(argv) == 2
    report = _report(paths)
    assert report["stop_reason"] == "paths"
    assert "--state must be" in report["error"]
