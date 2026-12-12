"""One-shot two-lane status of unattended nights: per-lane queue log tails, the running job per
lane, its run dir row count and newest-row age, the holder of ``runs/.gpu.lock`` /
``runs/.cpu.lane.lock`` (alive or stale), and ALERTs when a lane goes quiet while its job runs.
Read-only; safe while the nights run.

Usage (repo root)::

    .venv\\Scripts\\python.exe tools/night_status.py                      # nights touched in the last 24 h
    .venv\\Scripts\\python.exe tools/night_status.py --since-hours 6 --top 8
    .venv\\Scripts\\python.exe tools/night_status.py --queue-log runs/nights/queue_2026-10-28.log

Two lanes (2026-11-12): each lane's lock file is ``runs/.gpu.lock`` / ``runs/.cpu.lane.lock``
(same mechanism, separate files, one per lane). The runner writes per-night queue logs to
``runs/overnight/queue_<night>.log`` and the detached controllers write their start/stop notes to
``runs/nights/queue_*.log``; both are shown here. A lane is STALLED (ALERT) when its running job's
run dir has a ``search.ndjson`` whose newest row is older than 30 minutes.

Running-job truth (WO-R3, 2026-12-11): a queue log's open START is not proof a job runs. A job is
reported running only when all three hold — the log has a START with no matching END, the night's
``runs/nights/<night>/queue_state.json`` names it ``"running"``, and the lane lock is HELD by a
live pid whose ``start_time`` is that job's own acquisition (not an earlier or later job's lock).
Anything else prints ``STALE (<reason>)`` (``no_lock``, ``dead_pid``, ``no_start``,
``state_not_running``, ``start_with_end``, ``lock_for_other_job``), is never counted as running and
never raises the newest-row ALERT.


J is comparable only WITHIN a brief and one score identity (native ``J_v*`` or the opt-in
``home_w1_v1`` F). The "best" table groups by the canonical path-free brief-content hash and the
score identity and never compares across those cohorts; an F value is never printed as J.

Row truth (C1, 2026-11-17): a ``## Nights`` row reports what the job itself did. New rows carry
the runner's ``rows_window``/``best_J_window``/``bo_progress`` and are preferred; old rows are
re-derived read-only from the job log's argv, the run dir's ``search.ndjson`` rows inside the
row's recorded [start, end] window, and a BO study root's package journal. A resumed job whose
real rows exist but cannot be attributed to the window reports ``unknown``, never ``0 evals``.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: Alert when a lane's running job has not written a row for this long (D.1).
NEWEST_ROW_ALERT_S = 30 * 60.0

#: A queue log older than this holds no running job (the runner wrote its last queue line when
#: the night died or ended); without the filter, weeks-old abandoned logs show phantom jobs.
QUEUE_LOG_FRESH_S = 24 * 3600.0

#: lane -> its lock file under ``runs/`` (same mapping as search/gpulock.LANE_LOCK_FILES).
LOCK_FILES = {"gpu": ".gpu.lock", "cpu": ".cpu.lane.lock"}

# WO-R3 (2026-12-11): an open START line is not proof that a job runs. A job is reported running
# only when the queue log has a START with no matching END, the night's ``queue_state.json``
# names it ``"running"``, AND its lane lock is held by a live pid. Otherwise it is reported
# ``STALE (<reason>)`` with one of these tokens, is never counted as running and never raises the
# newest-row ALERT (a dead night's phantom job used to alert for hours).
STALE_NO_LOCK = "no_lock"
STALE_DEAD_PID = "dead_pid"
STALE_NO_START = "no_start"
STALE_STATE_NOT_RUNNING = "state_not_running"
STALE_START_WITH_END = "start_with_end"
STALE_LOCK_FOR_OTHER_JOB = "lock_for_other_job"

STALE_DETAILS = {
    STALE_NO_LOCK: "lane lock free",
    STALE_DEAD_PID: "lock pid not alive",
    STALE_NO_START: "queue log has no START",
    STALE_STATE_NOT_RUNNING: "queue_state.json does not name it running",
    STALE_START_WITH_END: "queue log START has a matching END",
    STALE_LOCK_FOR_OTHER_JOB: "lock start_time is not this job's START",
}

#: A lane lock acquired this much BEFORE a job's START cannot be that job's lock (an earlier job's
#: lock, still on disk). Lock ``start_time`` is its acquisition time; the queue log's START is
#: written when the runner launches the job, seconds earlier in the normal case.
LOCK_START_TOLERANCE_S = 120.0

#: A lane lock acquired this much AFTER a job's START cannot be that job's lock either (a later
#: job's lock, e.g. another night's). The runner's pre-hygiene waits at most ``LOCK_WAIT_S``
#: (300 s in tools/run_campaign_night.py) for the lane to clear plus one ``gpu-clean`` before the
#: child acquires the lock, so the legitimate lag is bounded well under this 15 min allowance.
LOCK_START_AFTER_S = 900.0


def _load_runner_helpers():
    """Parse helpers from tools/run_campaign_night.py by path (both files stay import-light)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_night_runner_helpers_for_status", REPO / "tools" / "run_campaign_night.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_runner = _load_runner_helpers()
_parse_run_dir = _runner.parse_run_dir
_count_evals = _runner.count_evals
_lock_holder_pid = _runner._lock_holder_pid
_pid_alive = _runner._pid_alive
_argv_from_log = _runner.parse_argv_from_log
_run_dir_from_argv = _runner.run_dir_from_argv
_bo_root_from_argv = _runner.bo_root_from_argv
_read_bo_progress = _runner.read_bo_progress
_bo_progress_from_log = _runner.bo_progress_from_log
_rows_in_window = _runner.rows_in_window
_summarize_ndjson = _runner.summarize_ndjson

_QUEUE_START_RE = re.compile(r"^=== (\S+) START (\S+) : (.*)$")
_QUEUE_END_RE = re.compile(r"^=== (\S+) END (\S+) exit (-?\d+)")
_QUEUE_BACKEND_RE = re.compile(r"--backend[ =](\S+)")


# ------------------------------------------------------------------ pure helpers


def _rows(nd: Path) -> list[dict]:
    out = []
    try:
        text = nd.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


# ------------------------------------------------------------------ score identity (C2, 2026-11-17)

#: The opt-in Home research fitness. Its value is F, never J; the v11 value stays in terms.J_v11.
FITNESS_ID_HOME = "home_w1_v1"


def _finite(value) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if value == value and abs(value) != float("inf") else None


def _read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def brief_identity(run_dir: Path) -> dict:
    """Canonical path-free brief-content identity for one run dir.

    Uses the D-15 canonical helper on the stored resolved brief. Older provenance entries were
    written before the 2026-12-10 content-hash correction and carry a historical fallback under
    ``brief_content_hash`` (D15 ledger); that fallback is used only when the canonical helper is
    unavailable and is labelled ``provenance-historical``. The run directory is never modified.
    """
    out = {"brief_content_hash": None, "brief_name": "?", "brief_hash_scheme": None,
           "brief_identity_reason": None}
    meta = _read_json(Path(run_dir) / "run.json", {}) or {}
    if not meta and Path(run_dir).name == "verify":
        meta = _read_json(Path(run_dir).parent / "run.json", {}) or {}
    brief = (meta.get("config") or {}).get("brief") if isinstance(meta, dict) else None
    if isinstance(brief, dict):
        out["brief_name"] = brief.get("name") or "?"
        try:
            from hornlab_search.objective.replay import brief_content_hash
            value = brief_content_hash(brief)
        except Exception as exc:  # noqa: BLE001 - additive display identity; never blocks status
            out["brief_identity_reason"] = f"canonical helper failed: {type(exc).__name__}: {exc}"
        else:
            if isinstance(value, str) and value:
                out["brief_content_hash"] = value
                out["brief_hash_scheme"] = "brief-content-v1"
    if not out["brief_content_hash"]:
        prov = _read_json(Path(run_dir) / "provenance.json", {}) or {}
        starts = prov.get("starts") if isinstance(prov, dict) else None
        for entry in (starts or []):
            if isinstance(entry, dict) and entry.get("brief_content_hash"):
                out["brief_content_hash"] = str(entry["brief_content_hash"])
                out["brief_hash_scheme"] = "provenance-historical"
                out["brief_identity_reason"] = (
                    "historical provenance fallback; canonical content hash unavailable")
                break
    return out


def score_identity(rows: list[dict]) -> dict:
    """Classify one run's ok rows as native J or opt-in F; mixed is never compared."""
    ok = [r for r in rows if isinstance(r, dict) and r.get("ok")]
    fitness = set()
    for row in ok:
        terms = row.get("terms") or {}
        value = terms.get("fitness_id") if isinstance(terms, dict) else None
        if value:
            fitness.add(str(value))
    versions = {row.get("objective_version") for row in ok
                if row.get("objective_version") is not None}
    if fitness == {FITNESS_ID_HOME}:
        return {"score_label": "F", "fitness_id": FITNESS_ID_HOME, "reason": ""}
    if not fitness:
        if len(versions) == 1:
            return {"score_label": f"J_v{next(iter(versions))}", "fitness_id": None,
                    "reason": ""}
        if not versions:
            return {"score_label": "J", "fitness_id": None,
                    "reason": "no fitness identity; treated as legacy native J"}
        return {"score_label": "J_mixed_versions", "fitness_id": None,
                "reason": "mixed native objective versions; not comparable"}
    return {"score_label": "mixed", "fitness_id": "+".join(sorted(fitness)),
            "reason": "mixed fitness identities in one run; not comparable"}


def best_scores(rows: list[dict]) -> dict:
    """Best F and native J, separately, from one run's rows (never one in the other's field)."""
    ok = [r for r in rows if isinstance(r, dict) and r.get("ok")]
    identity = score_identity(ok)
    label = identity["score_label"]
    if label == "mixed" or label.startswith("J_mixed"):
        return {"score_label": label, "fitness_id": identity["fitness_id"],
                "best_F": None, "best_J": None, "best_display": None,
                "score_identity_reason": identity["reason"]}
    if label == "F":
        best_f_row = min((r for r in ok if (r.get("terms") or {}).get("fitness_id") == FITNESS_ID_HOME
                          and _finite(r.get("objective")) is not None),
                         key=lambda r: (_finite(r.get("objective")), r.get("n", 0)),
                         default=None)
        best_j_row = min((r for r in ok if _finite((r.get("terms") or {}).get("J_v11")) is not None),
                         key=lambda r: (_finite((r.get("terms") or {}).get("J_v11")), r.get("n", 0)),
                         default=None)
        best_f = _finite(best_f_row.get("objective")) if best_f_row else None
        best_j = _finite((best_j_row.get("terms") or {}).get("J_v11")) if best_j_row else None
        return {"score_label": "F", "fitness_id": FITNESS_ID_HOME,
                "best_F": best_f, "best_J": best_j, "best_display": best_f,
                "best_design_hash": (best_f_row or {}).get("design_hash"),
                "best_n": (best_f_row or {}).get("n"),
                "score_identity_reason": identity["reason"]}
    best_row = min((r for r in ok if _finite(r.get("objective")) is not None),
                   key=lambda r: (_finite(r.get("objective")), r.get("n", 0)), default=None)
    best_j = _finite(best_row.get("objective")) if best_row else None
    return {"score_label": label, "fitness_id": identity["fitness_id"],
            "best_F": None, "best_J": best_j, "best_display": best_j,
            "best_design_hash": (best_row or {}).get("design_hash"),
            "best_n": (best_row or {}).get("n"),
            "score_identity_reason": identity["reason"]}


def lane_of_argv(argv: str) -> str:
    """The lane a job's argv implies: ``--backend beat_cpu`` -> cpu lane, otherwise gpu."""
    match = _QUEUE_BACKEND_RE.search(argv or "")
    return "cpu" if (match and match.group(1).startswith("beat_cpu")) else "gpu"


def parse_queue_log(text: str) -> list[dict]:
    """Open (running) jobs from a runner queue log's START/END lines, in first-start order.

    Returns ``[{"id", "argv", "started", "ended", "exit"}]``; a job is open while the last event
    mentioning it is a START (an END line closes it; RETRY lines keep it open).
    """
    open_jobs: dict[str, dict] = {}
    order: list[str] = []
    for line in (text or "").splitlines():
        line = line.lstrip("\ufeff")
        start = _QUEUE_START_RE.match(line)
        end = _QUEUE_END_RE.match(line)
        if start:
            stamp, job_id, argv = start.group(1), start.group(2), start.group(3)
            if job_id not in open_jobs:
                order.append(job_id)
            open_jobs[job_id] = {"id": job_id, "argv": argv.strip(),
                                 "started": stamp, "ended": None, "exit": None}
        elif end:
            job_id = end.group(2)
            open_jobs.setdefault(job_id, {"id": job_id, "argv": "", "started": end.group(1),
                                          "ended": None, "exit": None})
            open_jobs[job_id].update(ended=end.group(1), exit=int(end.group(3)))
    return [open_jobs[job_id] for job_id in order if open_jobs[job_id]["ended"] is None]


def night_queue_logs(runs_root: Path) -> list[tuple[str, Path]]:
    """``[(night, queue_log)]`` for every queue log under ``runs/overnight`` and ``runs/nights``,
    deduped per night: the runner's log (``overnight/queue_<night>.log``) wins because it holds
    the START/END lines; the controller's ``nights/queue*.log`` fills nights without a runner
    log (it carries no job entries, only start/stop notes)."""
    out: dict[str, Path] = {}
    for folder, pattern in (("nights", "*queue*.log"), ("overnight", "queue_*.log")):
        for path in sorted((runs_root / folder).glob(pattern)):
            if folder == "overnight" and "queue_" in path.name:
                night = path.name[len("queue_"):-len(".log")]
            else:
                night = path.stem.lstrip("_")
                if night.startswith("queue"):
                    night = night[len("queue"):].lstrip("_-")
            if not night:
                continue
            out[night] = path                              # overnight scanned second: it wins
    return sorted(out.items(), key=lambda kv: kv[1].stat().st_mtime)


def lock_status(lane: str, runs_root: Path, *, alive_fn=None) -> dict:
    """The state of one lane's lock file: ``{"held", "pid", "record", "alive"}`` (d.1)."""
    alive_fn = alive_fn or _pid_alive
    path = Path(runs_root) / LOCK_FILES.get(lane, f".{lane}.unknown.lock")
    record: dict | None = None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        record = data if isinstance(data, dict) else None
    except (OSError, ValueError):
        record = None
    pid = _lock_holder_pid(path)
    alive: bool | None = None
    if record is not None and isinstance(record.get("pid"), int) and record["pid"] > 0:
        pid = record["pid"]
    if pid is not None:
        alive = bool(alive_fn(int(pid)))
    return {"lane": lane, "path": str(path), "held": path.exists(), "record": record,
            "pid": pid, "alive": alive}


def night_queue_state(runs_root: Path, night: str) -> dict | None:
    """The night's ``queue_state.json`` ledger, or ``None`` when it is absent/unreadable.

    ``None`` means "no ledger was written" (nights before the ledger existed); it is not itself
    evidence that a job is or is not running.
    """
    data = _read_json(Path(runs_root) / "nights" / night / "queue_state.json")
    return data if isinstance(data, dict) else None


def queue_events(text: str) -> dict[str, dict]:
    """Per job id, the LAST START and END lines a queue log holds: ``{"started","ended","argv"}``.

    A later START clears ``ended`` (a re-run re-opens the job), matching ``parse_queue_log``.
    """
    out: dict[str, dict] = {}
    for line in (text or "").splitlines():
        line = line.lstrip("\ufeff")
        start = _QUEUE_START_RE.match(line)
        end = _QUEUE_END_RE.match(line)
        if start:
            record = out.setdefault(start.group(2), {"started": None, "ended": None, "argv": ""})
            record.update(started=start.group(1), ended=None, argv=start.group(3).strip())
        elif end:
            record = out.setdefault(end.group(2), {"started": None, "ended": None, "argv": ""})
            record["ended"] = end.group(1)
    return out


def _stamp_epoch(value) -> float | None:
    """Epoch seconds for an ISO stamp (queue log START, lock ``start_time``), or ``None``."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).timestamp()
    except (TypeError, ValueError):
        return None


def lock_belongs_to_job(lock: dict | None, job_started: str | None) -> bool | None:
    """Does the held lane lock record prove it was taken by THIS job? ``None`` = cannot tell.

    ``runs/.gpu.lock`` is written when the solve acquires it (``start_time`` is that acquisition
    moment), while the queue log's START is written when the runner launches the job: seconds
    apart for the job's own lock. A lock acquired more than ``LOCK_START_TOLERANCE_S`` before the
    job's START (an older job's lock) or more than ``LOCK_START_AFTER_S`` after it (a later job's
    lock, e.g. another night's) therefore belongs to a different job. ``None`` when the record
    carries no parseable ``start_time`` (older lock format) or when the stamps are unusable — the
    lock then proves nothing either way, and the three-condition rule stands unchanged.
    """
    record = (lock or {}).get("record") or {}
    lock_epoch = _stamp_epoch(record.get("start_time"))
    job_epoch = _stamp_epoch(job_started)
    if lock_epoch is None or job_epoch is None:
        return None
    return job_epoch - LOCK_START_TOLERANCE_S <= lock_epoch <= job_epoch + LOCK_START_AFTER_S


def running_verdict(job_id: str, *, events: dict | None, state: dict | None,
                    lock: dict | None, job_started: str | None = None) -> dict:
    """WO-R3: is one in-flight queue-log job really running? ``{"running", "reason"}``.

    Running requires all three: a START with no matching END (``events``), the night's
    ``queue_state.json`` naming this id ``"running"`` (``state``), and the lane lock held by a
    live pid (``lock``) that the record shows was taken by this job (``job_started`` — see
    :func:`lock_belongs_to_job`; an unparseable/absent lock ``start_time`` proves nothing and does
    not change the three-condition result). A ``None`` ``events`` means the queue log never
    mentions the id, and a ``None`` ``state`` means the night wrote no ledger (not evidence either
    way, so it does not by itself make a job stale); a ``None`` ``lock`` means the lane is unknown,
    so lock truth cannot be checked and the job is not counted as running.
    """
    if events is None or not events.get("started"):
        return {"running": False, "reason": STALE_NO_START}
    if events.get("ended"):
        return {"running": False, "reason": STALE_START_WITH_END}
    if state is not None and state.get("running") != job_id:
        return {"running": False, "reason": STALE_STATE_NOT_RUNNING}
    if lock is None:
        return {"running": False, "reason": STALE_NO_LOCK}
    if not lock.get("held"):
        return {"running": False, "reason": STALE_NO_LOCK}
    if lock.get("pid") is None or lock.get("alive") is not True:
        return {"running": False, "reason": STALE_DEAD_PID}
    if lock_belongs_to_job(lock, job_started or events.get("started")) is False:
        return {"running": False, "reason": STALE_LOCK_FOR_OTHER_JOB}
    return {"running": True, "reason": ""}


def scan_jobs(runs_root: Path, repo_root: Path, *, now: float | None = None,
              queue_log_fresh_s: float | None = QUEUE_LOG_FRESH_S,
              alive_fn=None) -> list[dict]:
    """Every job a night's queue log or ledger claims is in flight, with a WO-R3 verdict.

    Each entry carries ``running`` (bool) and ``stale_reason`` (``""`` when running, otherwise a
    ``STALE_*`` token). Rows come from the run dir's ``search.ndjson``; the newest-row age is the
    file's mtime relative to ``now`` (``None`` when there is no run dir or no ndjson yet). Queue
    logs older than ``queue_log_fresh_s`` hold no running job (abandoned night) and are skipped.
    """
    now = time.time() if now is None else float(now)
    locks = {lane: lock_status(lane, runs_root, alive_fn=alive_fn) for lane in LOCK_FILES}
    jobs: list[dict] = []
    for night, queue_log in night_queue_logs(runs_root):
        if queue_log_fresh_s is not None and now - queue_log.stat().st_mtime > queue_log_fresh_s:
            continue
        try:
            text = queue_log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        state = night_queue_state(runs_root, night)
        events = queue_events(text)
        candidates: dict[str, dict] = {entry["id"]: entry for entry in parse_queue_log(text)}
        claimed = (state or {}).get("running")
        if isinstance(claimed, str) and claimed and claimed not in candidates:
            # A ledger claim whose queue log line is closed (or missing): still report its
            # verdict instead of silently dropping it from the readout.
            known = events.get(claimed) or {}
            candidates[claimed] = {"id": claimed, "argv": known.get("argv", ""),
                                   "started": known.get("started"), "ended": None, "exit": None}
        for job_id, entry in candidates.items():
            argv = entry.get("argv") or ""
            lane = lane_of_argv(argv) if argv else None
            verdict = running_verdict(job_id, events=events.get(job_id), state=state,
                                      lock=locks.get(lane) if lane in locks else None,
                                      job_started=entry.get("started"))
            job_log = Path(runs_root) / "nights" / night / f"{job_id}.log"
            job_text = (job_log.read_text(encoding="utf-8", errors="replace")
                        if job_log.exists() else "")
            run_dir = _parse_run_dir(job_text, repo_root=repo_root)
            if run_dir is None:
                # A running --resume job prints no final summary line; its argv names the run dir.
                run_dir = _run_dir_from_argv(_argv_from_log(job_text), repo_root=repo_root)
            ndjson = (run_dir / "search.ndjson") if run_dir is not None else None
            newest_age: float | None = None
            if ndjson is not None and ndjson.exists():
                newest_age = max(0.0, now - ndjson.stat().st_mtime)
            jobs.append({
                "lane": lane,
                "night": night,
                "id": job_id,
                "argv": argv,
                "started": entry.get("started"),
                "run_dir": None if run_dir is None else str(run_dir),
                "rows": _count_evals(ndjson) if ndjson is not None else 0,
                "newest_age_s": newest_age,
                "running": verdict["running"],
                "stale_reason": verdict["reason"],
            })
    return jobs


def scan_running_jobs(runs_root: Path, repo_root: Path, *, now: float | None = None,
                      queue_log_fresh_s: float | None = QUEUE_LOG_FRESH_S,
                      alive_fn=None) -> list[dict]:
    """Only the jobs that pass the WO-R3 three-condition test (see :func:`running_verdict`)."""
    return [job for job in scan_jobs(runs_root, repo_root, now=now,
                                     queue_log_fresh_s=queue_log_fresh_s, alive_fn=alive_fn)
            if job["running"]]


def _age_text(job: dict) -> str:
    age = job["newest_age_s"]
    return "n/a" if age is None else f"{age / 60:.0f} min old"


def _running_line(job: dict) -> str:
    run_text = job["run_dir"] or "(run dir not parsed yet)"
    return (f"  - running job {job['id']} (night {job['night']}, since {job['started']}): "
            f"{run_text} - {job['rows']} rows, newest {_age_text(job)}")


def stale_line(job: dict) -> str:
    """One phantom job's readout line: ``STALE (<token>)`` plus what the job last did."""
    reason = job.get("stale_reason") or "unknown"
    detail = STALE_DETAILS.get(reason, "")
    tail = f"; {detail}" if detail else ""
    run_text = job["run_dir"] or "(run dir not parsed yet)"
    return (f"  - STALE ({reason}) job {job['id']} (night {job['night']}, since "
            f"{job['started'] or '?'}): {run_text} - {job['rows']} rows, newest "
            f"{_age_text(job)}{tail}")


def build_lane_report(runs_root: Path, repo_root: Path, *, now: float | None = None,
                      alive_fn=None) -> list[str]:
    """The rendered two-lane section (D.1), including ALERT lines.

    A job that fails the WO-R3 three-condition test is printed as ``STALE (<reason>)`` and never
    as running, so it cannot raise the newest-row ALERT (2026-12-11: a finished night's phantom
    job alerted for 11 h while the lane lock was free).
    """
    now = time.time() if now is None else float(now)
    lines = ["## Lanes"]
    jobs = scan_jobs(runs_root, repo_root, now=now, alive_fn=alive_fn)
    for lane in ("gpu", "cpu"):
        lock = lock_status(lane, runs_root, alive_fn=alive_fn)
        lane_jobs = [job for job in jobs if job["lane"] == lane]
        running = [job for job in lane_jobs if job["running"]]
        if lock["held"]:
            record = lock["record"] or {}
            state = "live holder" if lock["alive"] else "STALE holder (pid gone; take over)"
            user = record.get("user", "?")
            command = str(record.get("command", "?"))[:90]
            since = record.get("start_time", "?")
            lines.append(f"- lane {lane}: lock {lock['path']} HELD by pid {lock['pid']} "
                         f"({state}): {user} running \"{command}\" since {since}")
        else:
            lines.append(f"- lane {lane}: lock {lock['path']} free")
        if not running:
            lines.append("  - running job: none")
        for job in running:
            age = job["newest_age_s"]
            run_text = job["run_dir"] or "(run dir not parsed yet)"
            lines.append(_running_line(job))
            if age is not None and age > NEWEST_ROW_ALERT_S:
                lines.append(f"  - ALERT lane {lane}: newest row is {age / 60:.0f} min old "
                             f"(> {NEWEST_ROW_ALERT_S / 60:.0f}) while job {job['id']} runs; "
                             f"check the lane's hosts and {run_text}/search.ndjson")
        for job in lane_jobs:
            if not job["running"]:
                lines.append(stale_line(job))
    for job in jobs:
        if job["lane"] not in LOCK_FILES:
            lines.append(stale_line(job))
    return lines


# ------------------------------------------------------------------ per-row truth (C1, 2026-11-17)
#
# A summary row must say what the job ITSELF did. New rows carry the runner's ``rows_window`` /
# ``best_J_window`` / ``bo_progress``; old rows are re-derived read-only from the job log's argv,
# the run dir's search.ndjson (rows inside the row's [start, end] window) and a BO study root's
# package journal. A resumed job whose real row count is visible but not attributable to the
# window reports ``unknown``, never ``0 evals``.


def _job_log_text(night_dir: Path, job_id) -> str:
    path = Path(night_dir) / f"{job_id}.log"
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _bo_truth(progress: dict, source: str) -> dict:
    best = progress.get("best_verify_J")
    if best is None:
        best = progress.get("best_screen_J")
    return {"evals": progress.get("total_calls", 0), "best_J": best, "source": source,
            "detail": (f"BO screen {progress.get('screen_calls')} "
                       f"verify {progress.get('verify_calls')} "
                       f"observations {progress.get('observations')}"),
            "run_dir": progress.get("root"), "score_label": "J", "fitness_id": None,
            "best_F": None, "best_display": best,
            "score_identity_reason": "BO package progress records native J"}


def _score_fields(scores: dict) -> dict:
    return {
        "score_label": scores.get("score_label", "J"),
        "fitness_id": scores.get("fitness_id"),
        "best_F": scores.get("best_F"),
        "best_J": scores.get("best_J"),
        "best_display": scores.get("best_display"),
        "score_identity_reason": scores.get("score_identity_reason", ""),
    }


def _row_identity(row: dict) -> dict:
    """Fallback when a summary row has no readable run dir: only an explicit fitness id is safe."""
    terms = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    value = row.get("fitness_id") or terms.get("fitness_id")
    if value == FITNESS_ID_HOME:
        return {"score_label": "F", "fitness_id": FITNESS_ID_HOME, "reason": ""}
    return {"score_label": "J", "fitness_id": None,
            "reason": "no run rows; legacy native J assumed"}


def _summary_scores(row: dict, run_dir: Path | None, window: list[dict],
                    all_rows: list[dict] | None = None) -> dict:
    """Score identity for a summary row; the job's recorded best stays the display value."""
    value = _finite(row.get("best_J_window", row.get("best_J")))
    identity = score_identity(window or all_rows or []) if (window or all_rows) else _row_identity(row)
    label = identity["score_label"]
    if label == "F":
        native = [v for v in (_finite((r.get("terms") or {}).get("J_v11"))
                              for r in window if isinstance(r, dict)) if v is not None]
        return {"score_label": "F", "fitness_id": FITNESS_ID_HOME,
                "best_F": value, "best_J": min(native) if native else None,
                "best_display": value, "score_identity_reason": identity["reason"]}
    if label == "mixed" or label.startswith("J_mixed"):
        return {"score_label": label, "fitness_id": identity["fitness_id"],
                "best_F": None, "best_J": None, "best_display": None,
                "score_identity_reason": identity["reason"]}
    return {"score_label": label, "fitness_id": identity["fitness_id"],
            "best_F": None, "best_J": value, "best_display": value,
            "score_identity_reason": identity["reason"]}


def job_truth(row: dict, night_dir: Path, repo_root: Path) -> dict:
    """What one summary row really did: ``{"evals", "best_J", "source", "detail", "run_dir"}``.

    ``evals`` is an int, or ``"unknown"`` for a resumed job whose real rows exist in the run dir
    but cannot be attributed to the recorded window. ``best_J`` is always a native J value;
    the opt-in ``home_w1_v1`` fitness value is reported separately as ``best_F`` and
    ``best_display``, never in the J field.
    """
    bo = row.get("bo_progress")
    if isinstance(bo, dict):
        return _bo_truth(bo, "summary")
    if row.get("rows_window") is not None:
        detail = f"window {row.get('rows_window')} rows, valid {row.get('valid_rows_window')}"
        run_dir = Path(row["run_dir"]) if row.get("run_dir") else None
        window: list[dict] = []
        rows: list[dict] = []
        if run_dir is not None and (run_dir / "search.ndjson").is_file():
            rows = _rows(run_dir / "search.ndjson")
            window = _rows_in_window(rows, row.get("start"), row.get("end"))
        scores = _summary_scores(row, run_dir, window, rows)
        return {"evals": row.get("rows_window"), "source": "summary", "detail": detail,
                "run_dir": row.get("run_dir"), **_score_fields(scores)}

    log_text = _job_log_text(night_dir, row.get("id"))
    argv = _argv_from_log(log_text)
    bo_root = _bo_root_from_argv(argv, repo_root=repo_root)
    if bo_root is not None:
        progress = _read_bo_progress(bo_root) or _bo_progress_from_log(log_text)
        if progress is not None:
            return _bo_truth(progress, "package progress")
        return {"evals": "unknown", "best_J": "unknown", "source": "none",
                "detail": "BO study root unreadable", "run_dir": None,
                "score_label": "J", "fitness_id": None, "best_F": None,
                "best_display": "unknown",
                "score_identity_reason": "BO study root unreadable"}

    run_dir = Path(row["run_dir"]) if row.get("run_dir") else None
    resumed_dir = _run_dir_from_argv(argv, repo_root=repo_root)
    resumed = resumed_dir is not None
    if run_dir is None:
        parsed = _parse_run_dir(log_text, repo_root=repo_root)
        if parsed is not None:
            run_dir = parsed
    if run_dir is None:
        run_dir = resumed_dir
    ndjson = (run_dir / "search.ndjson") if run_dir is not None else None
    total = _count_evals(ndjson) if ndjson is not None and ndjson.is_file() else 0
    if ndjson is not None and ndjson.is_file():
        rows = _rows(ndjson)
        window = _rows_in_window(rows, row.get("start"), row.get("end"))
        if window:
            scores = best_scores(window)
            return {"evals": len(window), "source": "run dir window",
                    "detail": f"window {len(window)}/{total} rows, valid "
                              f"{_summarize_ndjson(window)[1]['ok']}",
                    "run_dir": str(run_dir), **_score_fields(scores)}
        if total:
            if resumed:
                return {"evals": "unknown", "best_J": "unknown", "source": "run dir",
                        "detail": f"{total} rows in run dir, none attributable to the recorded window",
                        "run_dir": str(run_dir), "score_label": "J", "fitness_id": None,
                        "best_F": None, "best_display": "unknown",
                        "score_identity_reason": "rows exist but are not attributable"}
            scores = best_scores(rows)
            return {"evals": total, "source": "run dir",
                    "detail": f"{total} rows (no attributable window)", "run_dir": str(run_dir),
                    **_score_fields(scores)}
    if resumed:
        return {"evals": "unknown", "best_J": "unknown", "source": "none",
                "detail": "resumed job but no readable run dir", "run_dir": None,
                "score_label": "J", "fitness_id": None, "best_F": None,
                "best_display": "unknown",
                "score_identity_reason": "no readable run dir"}
    return {"evals": 0, "best_J": None, "source": "none", "detail": "", "run_dir": None,
            "score_label": "J", "fitness_id": None, "best_F": None, "best_display": None,
            "score_identity_reason": "no run dir"}


def _format_score(value) -> str:
    return "unknown" if value is None else f"{float(value):.6g}"


def format_summary_row(row: dict, truth: dict) -> str:
    """One ``## Nights`` line in the historical shape, with the measured detail appended.

    Native and legacy rows keep ``best J``. A ``home_w1_v1`` row prints ``best F`` and, when the
    native value is available, a separate ``native best J``; F is never labelled J.
    """
    note = "" if row.get("exit_code") == 0 else (
        f"  <- exit {row.get('exit_code')}: {str(row.get('note'))[:60]}")
    detail = f" ({truth['detail']})" if truth.get("detail") else ""
    minutes = round((row.get("seconds") or 0) / 60)
    label = truth.get("score_label", "J")
    if label == "F":
        score_text = f"best F {_format_score(truth.get('best_F'))} (home_w1_v1)"
        if truth.get("best_J") is not None:
            score_text += f", native best J {_format_score(truth.get('best_J'))}"
    elif label == "mixed" or label.startswith("J_mixed"):
        score_text = "best score mixed (fitness/version identities not comparable)"
    else:
        score_text = f"best J {truth.get('best_J')}"
    return (f"    {row['id']}: {score_text}, {truth['evals']} evals, "
            f"{minutes} min{detail}{note}")


# ------------------------------------------------------------------ process probe (kept from 2026-10-28)


def _live_jobs() -> list[str]:
    try:
        ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'hornlab-search(.exe)?\"? search' "
              "-and $_.Name -eq 'hornlab-search.exe' } | ForEach-Object { $_.CommandLine }")
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30)
        return [l.strip() for l in out.stdout.splitlines() if l.strip()]
    except Exception:  # noqa: BLE001 - status is best effort
        return []


# ------------------------------------------------------------------ CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since-hours", type=float, default=24.0)
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--queue-log", help="a queue controller log to tail (default: newest runs/nights/*queue*.log)")
    args = ap.parse_args(argv)
    runs_root = REPO / "runs"
    nights_dir = runs_root / "nights"
    cutoff = time.time() - args.since_hours * 3600
    if not nights_dir.is_dir():
        print(f"no runs/nights under {REPO} (run this from the repo whose nights you want)")
        return 0

    print("\n".join(build_lane_report(runs_root, REPO)))
    print()

    queue_glob = list(runs_root.glob("overnight/queue_*.log")) + list(nights_dir.glob("*queue*.log"))
    logs = [Path(args.queue_log)] if args.queue_log else (
        sorted(queue_glob, key=lambda p: p.stat().st_mtime)[-1:] if queue_glob else [])
    for lg in logs:
        if lg.exists():
            print(f"## Queue log {lg.name} (last 6 lines)")
            for line in lg.read_text(encoding="utf-8", errors="replace").splitlines()[-6:]:
                print("  " + line.lstrip("﻿"))
            print()

    best: dict[tuple[str, str], list] = {}
    print("## Nights")
    for d in sorted((p for p in nights_dir.iterdir() if p.is_dir() and p.stat().st_mtime >= cutoff),
                    key=lambda p: p.stat().st_mtime):
        summ = d / "summary.jsonl"
        done = _rows(summ) if summ.exists() else []
        yml = nights_dir / f"{d.name}.yaml"
        n_jobs = len(re.findall(r"^\s*-\s*\{id:", yml.read_text(encoding="utf-8"), re.M)) if yml.exists() else "?"
        print(f"- **{d.name}**: {len(done)}/{n_jobs} jobs done")
        for j in done:
            truth = job_truth(j, d, REPO)
            print(format_summary_row(j, truth))
            resolved = truth.get("run_dir") or j.get("run_dir")
            rd = Path(resolved) if resolved else None
            if rd and (rd / "search.ndjson").exists():
                rows = _rows(rd / "search.ndjson")
                info = brief_identity(rd)
                scores = best_scores(rows)
                label = scores.get("score_label", "J")
                if scores.get("best_display") is not None and label not in ("mixed",) \
                        and not str(label).startswith("J_mixed"):
                    key = (info["brief_content_hash"] or f"unknown-brief:{rd.name}",
                           str(label))
                    best.setdefault(key, []).append(
                        (float(scores["best_display"]), j["id"],
                         scores.get("best_design_hash") or "?", rd.name,
                         label, info.get("brief_name") or "?"))
    print()

    print("## Running now (search processes)")
    live = _live_jobs()
    if not live:
        print("  no hornlab-search search process")
    for cmd in live:
        m = re.search(r"--(?:config|resume)\s+(\S+)", cmd)
        target = m.group(1) if m else cmd[-80:]
        newest = max((p for p in (runs_root).glob("*-screen-*") if p.is_dir()), key=lambda p: p.stat().st_mtime,
                     default=None)
        prog = ""
        if newest and (newest / "search.ndjson").exists():
            rs = _rows(newest / "search.ndjson")
            scores = best_scores(rs)
            label = scores.get("score_label", "J")
            shown = scores.get("best_display")
            if shown is None:
                prog = f" - {newest.name}: {len(rs)} evals, best {label} unknown"
            elif label == "F":
                prog = f" - {newest.name}: {len(rs)} evals, best F {float(shown):.3f}"
            else:
                prog = f" - {newest.name}: {len(rs)} evals, best J {float(shown):.3f}"
            if shown is not None and label not in ("mixed",) and not str(label).startswith("J_mixed"):
                info = brief_identity(newest)
                key = (info["brief_content_hash"] or f"unknown-brief:{newest.name}", str(label))
                best.setdefault(key, []).append(
                    (float(shown), "running", scores.get("best_design_hash") or "?",
                     newest.name, label, info.get("brief_name") or "?"))
        print(f"  {target}{prog}")
    print()

    print(f"## Best designs per brief/fitness cohort (top {args.top}; "
          f"not comparable across cohorts)")
    for (brief_hash, label), items in sorted(best.items()):
        seen, rows = set(), []
        brief_name = "?"
        hash_text = brief_hash if ":" in brief_hash else brief_hash[:12]
        for score, job, design_hash, rd_name, item_label, name in sorted(items):
            brief_name = name
            if design_hash in seen:
                continue
            seen.add(design_hash)
            rows.append(f"    {score:7.3f}  {job:38s} {design_hash}  runs/{rd_name}")
            if len(rows) >= args.top:
                break
        print(f"- brief {hash_text} ({brief_name}) | {label} "
              f"(comparable only within this cohort)")
        print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
