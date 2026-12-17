"""WO-R3 (2026-12-11): stale-runner truth in ``tools/night_status.py``.

Live symptom: a finished night (lock free, no julia host, queue log closed) was still read as
"running job n420_2964_fit_c1" and raised ``ALERT lane gpu: newest row is 692 min old``. The rule
pinned here: a job is running only when (1) its queue log has a START with no matching END,
(2) the night's ``queue_state.json`` names it ``"running"``, and (3) its lane lock is HELD by a
live pid. Everything else is ``STALE (<reason>)``: never running, never alerting.

Hermetic: the runs tree, queue logs, ledger, run dirs and locks live in ``tmp_path``; the clock
and the liveness probe are injected. No real ``runs/``, no processes, no GPU, no solver.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from conftest import REPO

TOOL = REPO / "tools" / "night_status.py"
NIGHT = "campaign_home_2026-12-11_p1"
JOB = "n420_2964_fit_c1"


def _load_tool():
    spec = importlib.util.spec_from_file_location("night_status_wo_r3_tool", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


status = _load_tool()


# ------------------------------------------------------------------ fixture night


def _add_night(runs_root: Path, tmp_path: Path, night: str, job: str, start_stamp: str, *,
               ended: bool = False, state_running: str | None = None,
               row_age_s: float = 60.0) -> Path:
    """One night on the gpu lane: queue log, ledger, job log and a run dir with ``row_age_s``."""
    now = time.time()
    overnight = runs_root / "overnight"
    overnight.mkdir(parents=True, exist_ok=True)
    lines = [f"=== {start_stamp} START {job} : hornlab-search.exe search --config x.yaml"]
    if ended:
        lines.append(f"=== 2026-12-11T02:30:00 END {job} exit 0")
    (overnight / f"queue_{night}.log").write_text("\n".join(lines) + "\n", encoding="utf-8")

    night_dir = runs_root / "nights" / night
    night_dir.mkdir(parents=True)
    if state_running is not None:
        (night_dir / "queue_state.json").write_text(json.dumps({
            "night": night, "state": "running", "updated": "2026-12-10T21:24:57Z",
            "done": [], "running": state_running, "pending": [],
        }), encoding="utf-8")

    run_dir = tmp_path / "rundirs" / f"{night}-{job}"
    run_dir.mkdir(parents=True)
    ndjson = run_dir / "search.ndjson"
    ndjson.write_text("".join(json.dumps({"n": i, "ok": True}) + "\n" for i in range(7)),
                      encoding="utf-8")
    os.utime(ndjson, (now - row_age_s, now - row_age_s))
    (night_dir / f"{job}.log").write_text(
        f"search: {job} mode screen, output {run_dir}\n", encoding="utf-8")
    return run_dir


def _fixture(tmp_path: Path, *, state_running: str | None = None, lock_pid: int | None = None,
             row_age_s: float = 60.0, start_stamp: str = "2026-12-10T21:24:57",
             ended: bool = False, lock_start: str | None = "2026-12-10T21:24:57",
             drop_lock_start: bool = False) -> tuple[Path, Path, float]:
    """One gpu-lane night (``JOB``); the ledger, lock record and row age are chosen per test."""
    now = time.time()
    runs_root = tmp_path / "runs"
    runs_root.mkdir(parents=True)
    _add_night(runs_root, tmp_path, NIGHT, JOB, start_stamp, ended=ended,
               state_running=state_running, row_age_s=row_age_s)
    if lock_pid is not None:
        record = {"pid": lock_pid, "user": "hunte", "command": f"night {NIGHT}"}
        if not drop_lock_start:
            record["start_time"] = lock_start
        (runs_root / ".gpu.lock").write_text(json.dumps(record), encoding="utf-8")
    return runs_root, tmp_path, now


def _report(runs_root: Path, repo_root: Path, now: float) -> str:
    return "\n".join(status.build_lane_report(
        runs_root, repo_root, now=now, alive_fn=lambda pid: pid == os.getpid()))


# ------------------------------------------------------------------ (a) stale: no lock / dead pid


def test_start_only_with_free_lane_lock_is_stale_not_running(tmp_path):
    """(a) START-only log + ledger says running, but no lock file at all -> STALE (no_lock)."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running=JOB, lock_pid=None)
    text = _report(runs_root, repo_root, now)

    assert f"STALE (no_lock) job {JOB}" in text
    assert f"running job {JOB}" not in text
    assert "running job: none" in text
    # the phantom is still shown with its last known progress, for diagnosis
    assert f"night {NIGHT}" in text and "7 rows" in text
    assert status.scan_running_jobs(runs_root, repo_root, now=now,
                                    alive_fn=lambda pid: pid == os.getpid()) == []


def test_lock_naming_a_dead_pid_is_stale_not_running(tmp_path):
    """(a) dead-PID variant: the lock file names a pid that is not alive -> STALE (dead_pid)."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running=JOB, lock_pid=90_000_001)
    text = _report(runs_root, repo_root, now)

    assert f"STALE (dead_pid) job {JOB}" in text
    assert f"running job {JOB}" not in text


# ------------------------------------------------------------------ (b) live lock


def test_live_lock_with_open_start_and_running_state_is_reported_running(tmp_path):
    """(b) all three conditions hold -> still a running job, no STALE line."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running=JOB, lock_pid=os.getpid())
    text = _report(runs_root, repo_root, now)

    assert f"running job {JOB}" in text
    assert "STALE (" not in text
    jobs = status.scan_running_jobs(runs_root, repo_root, now=now,
                                    alive_fn=lambda pid: pid == os.getpid())
    assert [job["id"] for job in jobs] == [JOB]


# ------------------------------------------------------------------ (c) START + END


def test_job_with_start_and_end_is_never_running_even_if_state_says_running(tmp_path):
    """(c) a closed job stays closed; a stale ledger entry cannot resurrect it."""
    runs_root, repo_root, now = _fixture(tmp_path, ended=True,
                                         state_running=JOB, lock_pid=os.getpid())
    text = _report(runs_root, repo_root, now)

    assert f"STALE (start_with_end) job {JOB}" in text
    assert f"running job {JOB}" not in text
    assert "running job: none" in text


def test_state_not_running_makes_an_open_start_stale(tmp_path):
    """Condition 2 alone: an open START whose ledger no longer names it -> STALE."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running="some_other_job",
                                         lock_pid=os.getpid())
    text = _report(runs_root, repo_root, now)

    assert f"STALE (state_not_running) job {JOB}" in text
    assert f"running job {JOB}" not in text


# ------------------------------------------------------------------ (d) the ALERT


def test_stale_job_does_not_raise_the_newest_row_alert(tmp_path):
    """(d) 45-min-old rows on a phantom job: no ALERT (the live symptom's 692 min line)."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running=JOB, lock_pid=None,
                                         row_age_s=45 * 60.0)
    text = _report(runs_root, repo_root, now)

    assert "ALERT" not in text
    assert f"while job {JOB} runs" not in text
    assert f"STALE (no_lock) job {JOB}" in text and "45 min old" in text


def test_the_same_old_rows_do_alert_while_the_job_is_genuinely_running(tmp_path):
    """Control for (d): with all three conditions true the 30-min ALERT must still fire."""
    runs_root, repo_root, now = _fixture(tmp_path,
                                         state_running=JOB, lock_pid=os.getpid(),
                                         row_age_s=45 * 60.0)
    text = _report(runs_root, repo_root, now)

    assert "ALERT lane gpu: newest row is 45 min old" in text
    assert f"while job {JOB} runs" in text


# ------------------------------------------------------------------ (e) the lock belongs to another job

NIGHT_B = "rev6_queue1_2026-12-12"
JOB_B = "i1_12in_7b8c0a55d1f3"


def test_a_lane_lock_taken_by_another_nights_job_makes_the_old_night_stale(tmp_path):
    """(e) the exact live residual (2026-12-11): night A's 20-h-old phantom job vs night B's lock.

    The lane lock is held by a live pid and night A's ledger still names the job running, so the
    first three conditions pass; only the lock's ``start_time`` (taken just now, by night B's job)
    shows the lock is not that job's. The phantom must be STALE and must not raise an ALERT,
    while night B's own job (START just now) stays running.
    """
    now = time.time()
    runs_root = tmp_path / "runs"
    runs_root.mkdir(parents=True)
    start_a = datetime.fromtimestamp(now - 20 * 3600).isoformat(timespec="seconds")
    start_b = datetime.fromtimestamp(now).isoformat(timespec="seconds")
    _add_night(runs_root, tmp_path, NIGHT, JOB, start_a, state_running=JOB,
               row_age_s=692 * 60.0)                     # 692 min: the live symptom's row age
    _add_night(runs_root, tmp_path, NIGHT_B, JOB_B, start_b, state_running=JOB_B, row_age_s=30.0)
    (runs_root / ".gpu.lock").write_text(json.dumps({
        "pid": os.getpid(), "user": "hunte", "command": "two_way_library 7b8c0a55d1f3__12in",
        "start_time": start_b,
    }), encoding="utf-8")

    text = _report(runs_root, tmp_path, now)

    assert f"STALE (lock_for_other_job) job {JOB}" in text
    assert f"running job {JOB}" not in text
    assert "ALERT" not in text and f"while job {JOB} runs" not in text
    # night B's job started when the lock was taken: still a running job, rows fresh
    assert f"running job {JOB_B}" in text and f"night {NIGHT_B}" in text
    jobs = status.scan_running_jobs(runs_root, tmp_path, now=now,
                                    alive_fn=lambda pid: pid == os.getpid())
    assert [job["id"] for job in jobs] == [JOB_B]


# ------------------------------------------------------------------ (f) old lock format


def test_lock_without_start_time_keeps_the_three_condition_result(tmp_path):
    """(f) an older lock record (no ``start_time``) proves nothing, so it never regresses a job."""
    runs_root, repo_root, now = _fixture(tmp_path, state_running=JOB, lock_pid=os.getpid(),
                                         drop_lock_start=True)
    text = _report(runs_root, repo_root, now)

    assert f"running job {JOB}" in text
    assert "STALE (" not in text
    lock = status.lock_status("gpu", runs_root, alive_fn=lambda pid: pid == os.getpid())
    assert status.lock_belongs_to_job(lock, "2026-12-10T21:24:57") is None
