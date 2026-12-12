"""Stage 1 read-only study monitor: discovery, pagination, state truth, no writes.

Fixtures are synthetic temp registries.  No GPU, mesh, solve or real archive is touched.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from hornlab_search.gui import study_monitor as SM
from hornlab_search.gui.study_index import StudyIndex
from hornlab_search.gui.server import App
from hornlab_search.studies.schema import Conflict
from hornlab_search.studies.service import StudyService


def _create(root: Path, question: str):
    service = StudyService(root)
    sid = service.create_study({
        "protocol": "bo-study-v1.1",
        "question": question,
        "policy": {"proposal_policy": "turbo"},
        "task": {"name": "synthetic_task"},
    }, f"create-{question}")["id"]
    return service, sid


def _package(root: Path, sid: str, *, status="running", active=1, cancelled=0,
             kind="screen", j=1.5, physical="phys-1", pid=None):
    package_id = hashlib.sha256(f"{sid}:{status}:{active}".encode()).hexdigest()
    db = root / "studies.sqlite3"
    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO packages(id,study_id,revision,package_json,active,cancelled,status,observation_seq) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (package_id, sid, 1, json.dumps({"budget": {"total_calls": 10, "screen_calls": 8, "verify_calls": 2}}),
             active, cancelled, status, 1))
        attempt_id = hashlib.sha256(f"{package_id}:attempt".encode()).hexdigest()
        result = {"call_status": "called", "outcome": "success",
                  "canonical_replay": {"j": j, "status": "exact_complete",
                                       "objective_version": 11, "metric_id": "metric-synthetic"}}
        conn.execute(
            "INSERT INTO attempts(id,study_id,package_id,solve_id,kind,candidate_json,reserved,status,result_json) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (attempt_id, sid, package_id, f"solve-{attempt_id}", kind, "{}", 0, "resolved", json.dumps(result)))
        conn.execute(
            "INSERT INTO observations(study_id,package_id,observation_seq,attempt_id,physical_id,score_id) "
            "VALUES (?,?,?,?,?,?)",
            (sid, package_id, 1, attempt_id, physical, f"score-{physical}"))
        conn.commit()
    finally:
        conn.close()
    if pid is not None:
        worker = root / "workers" / package_id
        worker.mkdir(parents=True, exist_ok=True)
        (worker / "process.json").write_text(json.dumps({"pid": pid}), encoding="utf-8")
    return package_id


def _rollback_journal(root: Path):
    conn = sqlite3.connect(root / "studies.sqlite3")
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()


def _files(root: Path):
    out = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_file() and not rel.endswith(("-wal", "-shm")):
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif path.is_dir():
            out[rel + "/"] = None
    return out


@pytest.fixture()
def census(tmp_path):
    runs = tmp_path / "runs"
    roots = [runs / "night" / f"arm_{i}" for i in range(3)]
    ids = {}
    for index, root in enumerate(roots):
        for n in range(20):
            _service, sid = _create(root, f"study {index}-{n}")
            ids[sid] = str(root)
    # One executing study with a live PID (probe injected) and one stale recorded runner.
    live_id = next(iter(ids))
    live_root = Path(ids[live_id])
    _package(live_root, live_id, status="running", active=1, pid=12345)
    stale_id = list(ids)[1]
    stale_root = Path(ids[stale_id])
    _package(stale_root, stale_id, status="running", active=1, pid=999999)
    # One terminal package, one draft (no package), one prepared package.
    terminal_id = list(ids)[2]
    _package(Path(ids[terminal_id]), terminal_id, status="pool_exhausted", active=0)
    draft_id = list(ids)[3]
    index = StudyIndex(tmp_path, primary_root=runs / "studies")
    return {"tmp": tmp_path, "runs": runs, "roots": roots, "ids": ids, "index": index,
            "live_id": live_id, "stale_id": stale_id, "terminal_id": terminal_id,
            "draft_id": draft_id}


def test_census_paginates_across_more_than_50_rows(census):
    payload = SM.collect(census["index"], limit=25, cursor=0, force=True)
    assert payload["coverage"]["roots_discovered"] == 3
    assert payload["total"] == 60
    assert len(payload["studies"]) == 25
    assert payload["next_cursor"] == 25
    seen = {(row["root"], row["id"]) for row in payload["studies"]}
    cursor = payload["next_cursor"]
    while cursor is not None:
        part = SM.collect(census["index"], limit=25, cursor=cursor)
        seen |= {(row["root"], row["id"]) for row in part["studies"]}
        cursor = part["next_cursor"]
    assert len(seen) == 60
    assert payload["snapshot"]


def test_worker_truth_is_never_inferred_from_the_active_bit(census):
    stale = SM.collect(census["index"], limit=200,
                       probe=lambda pid: "not_found")["studies"]
    stale_row = next(row for row in stale if row["id"] == census["stale_id"])
    assert stale_row["status"] == "stale_running"
    assert stale_row["package"]["active"] is True
    assert stale_row["worker"]["state"] == "not_found"
    assert "not found" in stale_row["status_detail"]

    alive = SM.collect(census["index"], limit=200,
                       probe=lambda pid: "alive")["studies"]
    live_row = next(row for row in alive if row["id"] == census["live_id"])
    assert live_row["status"] == "executing"
    assert live_row["worker"]["state"] == "alive"
    assert live_row["worker"]["identity"] == "pid_only"

    terminal = next(row for row in alive if row["id"] == census["terminal_id"])
    assert terminal["status"] == "terminal"
    assert terminal["raw_status"] == "pool_exhausted"
    assert terminal["worker"]["state"] == "not_recorded"


def test_duplicate_study_id_keeps_both_roots_and_requires_root_for_detail(census):
    source = Path(census["ids"][census["draft_id"]])
    duplicate_root = census["runs"] / "night" / "arm_duplicate"
    duplicate_root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / "studies.sqlite3", duplicate_root / "studies.sqlite3")
    payload = SM.collect(census["index"], limit=200, force=True)
    matches = [row for row in payload["studies"] if row["id"] == census["draft_id"]]
    assert len(matches) == 2
    assert {row["root"] for row in matches}.issuperset({matches[0]["root"], matches[1]["root"]})
    with pytest.raises(Conflict):
        SM.detail(census["index"], census["draft_id"])
    detail = SM.detail(census["index"], census["draft_id"], root_id=matches[0]["root"])
    assert detail["root"] == matches[0]["root"]
    assert detail["spec"]["question"]


def test_root_error_does_not_hide_other_rows(census):
    broken = census["runs"] / "broken" / "arm"
    broken.mkdir(parents=True)
    (broken / "studies.sqlite3").write_bytes(b"not a sqlite database")
    payload = SM.collect(census["index"], limit=200, force=True)
    assert payload["total"] == 60
    assert payload["partial"] is True
    assert payload["coverage"]["roots_failed"] == 1
    assert any("broken" in error["label"] for error in payload["errors"])
    assert len(payload["studies"]) == 60


def test_monitor_reads_do_not_change_registry_bytes_or_create_files(census):
    # Rollback journal: a read-only reader has no legitimate sidecar to create.
    for root in census["roots"]:
        _rollback_journal(root)
    before = _files(census["runs"])
    SM.collect(census["index"], limit=50, force=True, probe=lambda pid: "not_found")
    SM.detail(census["index"], census["live_id"], probe=lambda pid: "not_found")
    after = _files(census["runs"])
    assert before == after


def test_api_routes_and_queue_annotation_are_read_only(census):
    app = App(census["tmp"], runs=census["runs"])
    listing = app.get("/api/studies/monitor", {"limit": ["50"], "cursor": ["0"]})
    assert listing["total"] == 60
    assert len(listing["studies"]) == 50
    row = listing["studies"][0]
    detail = app.get(f"/api/studies/{row['id']}/monitor", {"root": [row["root"]]})
    assert detail["id"] == row["id"]
    assert detail["status"] == row["status"]
    assert detail["monitor"]["root"] == row["root"]

    # Legacy list keeps its 1..50 contract.
    legacy = app.get("/api/studies", {})
    assert len(legacy["studies"]) <= 50

    payload = {"queues": [{"open_step": {
        "command": f"--root {census['ids'][census['live_id']]}",
    }}]}
    annotated = app._annotate_night_studies(payload)
    step = annotated["queues"][0]["open_step"]
    # Twenty studies share this registry: never choose the newest as a proxy for the job.
    assert "study_id" not in step
    assert step["study_root"]
    assert step["study_link_note"] == "exact study not recorded in the queue step"

    single = census["tmp"] / "single" / "arm"
    _service, single_id = _create(single, "only study")
    payload2 = {"queues": [{"open_step": {"command": f"--root {single}"}}]}
    step2 = app._annotate_night_studies(payload2)["queues"][0]["open_step"]
    assert step2["study_id"] == single_id
    assert step2["study_root"]
