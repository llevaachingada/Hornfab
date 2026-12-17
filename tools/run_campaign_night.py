"""Run an overnight hornlab-search campaign night, one GPU job at a time.

The input is a runtime YAML file (``runs/nights/<night>.yaml`` is the convention; the file
itself is not committed)::

    night: smoke_2026-10-27
    jobs:
      - {id: phaseB_ladder, kind: command,
         argv: [".venv\\\\Scripts\\\\python.exe", "tools\\\\measure_fused_ceiling.py", "..."]}
      - {id: t0__b1t__rosse_morph, kind: search,
         config: examples/typologies/campaign_2026-10-26/b1t__rosse_morph.yaml,
         budget: 1, mode: screen}

Every job runs STRICTLY SEQUENTIALLY within its lane:

1. pre-hygiene: run ``hornlab-search gpu-clean --lane <lane>`` as a subprocess (lane-aware: it
   kills only that lane's BEAT hosts and leaves the other lane's hosts, and any host whose lane
   cannot be determined, alone), then take/observe the lane's lock and record the ``nvidia-smi``
   VRAM baseline on the GPU lane only;
2. run the job as a subprocess with a per-job timeout (search 3 h, command 2 h) and tee
   stdout/stderr to ``runs/nights/<night>/<id>.log``;
3. post-hygiene: ``gpu-clean`` again, then record peak/after VRAM, the run directory parsed from
   the log, the evaluation count read from that run's ``search.ndjson`` (never from ``--budget``),
   and the best J parsed from the search tool's final summary line (``None`` when absent);
4. append one JSON line per job to ``runs/nights/<night>/summary.jsonl``. Besides the historical
   keys, the row records what the job ITSELF did (C1, 2026-11-17): for a search job whose run dir
   has a ``search.ndjson`` the row-count delta (``rows_before``/``rows_after``) and the rows,
   valid rows and best J inside the job's own window; for a BO study arm
   (``tools/night_queue/run_bo_arm.py``) its package progress (``bo_progress``: screen/verify
   calls, observations, best J per kind). Every row also carries the child's last
   ``LOG_TAIL_LINES`` output lines (``log_tail``) and a ``stop_reason`` class, with a one-line
   stop reason + last output appended to ``note``;
5. a failed or timed-out job is recorded and the runner moves on. A job whose log contains
   ``GPU busy`` (the GPU-lock holder error) is recorded as ``status: blocked`` — never ``ok`` — and
   retried exactly once after ``GPU_BUSY_RETRY_WAIT_S`` (2026-11-12: the 09:35 GPU-busy cascade
   retried nothing and the next job failed the same way). The retry appends a second summary row
   (``attempts: 2``), and the queue log keeps ONE START/END pair per job with a ``RETRY`` line
   between the attempts.
6. ``--dry-run`` additionally validates every path-valued argv flag (``--config``/``--brief`` as
   files, ``--resume``/``--run`` as run directories) and fails listing ALL missing paths.

Two lanes (2026-11-12): a night file may set top-level ``lane: gpu|cpu`` (default ``gpu``). A
``cpu`` night skips the GPU lock and nvidia-smi VRAM accounting, holds ``runs/.cpu.lane.lock`` for
its duration, and exports its own ``HORNLAB_BEAT_WORKER_DIR`` so host cleanup can tell the lanes
apart. Per-job search keys ``backend:``, ``cache_dir:``, ``dataset_dir:`` and ``env:`` (mapping)
become ``--backend``, ``--cache-dir``, ``--dataset-dir`` and the child environment.

Also writes a short ``SUMMARY.md`` table. The module is deliberately import-light: stdlib plus
PyYAML, with the parsing/accounting helpers pure so the whole protocol can be exercised offline.

Optional admission gate (``--admission PATH``): the packet is a JSON object naming the night and
the exact job ids that may run (``{"night": ..., "allowed_job_ids": [...]}``). It is loaded and
checked before any job runs, dry-run included; an unlisted job, a stale id, or any malformed
packet refuses the WHOLE night. This is a policy gate, not a sandbox: it exists so a held BO
packet cannot be launched by accident.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]

SEARCH_TIMEOUT_S = 3 * 60 * 60
COMMAND_TIMEOUT_S = 2 * 60 * 60
LOCK_WAIT_S = 300.0
VRAM_POLL_S = 2.0
#: The text in a job log that marks this lane's lock as held by a live holder elsewhere
#: (``GPU busy: <user> running "<cmd>" (pid <pid>) since <ts>`` from search/gpulock.py).
GPU_BUSY_MARKER = "GPU busy"
#: One retry, this long after a blocked job (2026-11-12: no retry at all left the lane empty).
GPU_BUSY_RETRY_WAIT_S = 120.0
#: Job statuses recorded in summary.jsonl (``status`` field).
STATUS_OK = "ok"
STATUS_BLOCKED = "blocked"
STATUS_FAILED = "failed"
STATUS_TIMEOUT = "timeout"
STATUS_WATCHDOG = "watchdog"
#: exit 0 with nothing recorded (search/BO jobs only); a problem row, not a success (R16).
STATUS_OK_NO_RESULT = "ok_no_result"

# ------------------------------------------------------------------ search watchdog (2026-11-16)
#
# Owner rule: a search that is not going anywhere must not hold the GPU. While a search job runs,
# the runner reads its live ``search.ndjson`` and stops the job (moving on to the next one) when
#   * refusals: once ``min_attempts`` attempts exist, more than ``refusal_max`` of the last
#     ``refusal_window`` attempts are refusals/failures (``objective >= 900`` or not ok);
#   * no gain at all: after ``no_gain_valid`` valid evals the best is still eval 0 (the seed);
#   * stalled: the best J has not improved by more than ``min_rel_improve`` (relative) over the
#     last ``stall_valid`` valid evals.
# Night YAML: top-level ``watchdog:`` mapping overrides these defaults for every search job;
# a job's own ``watchdog:`` mapping overrides the night's; ``watchdog: false`` turns it off.
# Applies to jobs whose argv runs a ``search`` (stock CLI or a geometry bridge); verify, cohort
# and BoTorch study jobs are never watched. A stopped job is recorded ``status: watchdog``.
WATCHDOG_DEFAULTS: dict[str, float] = {
    "min_attempts": 25,
    "refusal_window": 30,
    "refusal_max": 0.30,
    "no_gain_valid": 30,
    "stall_valid": 40,
    "min_rel_improve": 0.005,
}
WATCHDOG_POLL_S = 30.0
WATCHDOG_EXIT = 75


def _resolve_watchdog(night_value, job_value, where: str):
    """Merge defaults <- night <- job. Returns a sorted tuple of items, or None when off."""
    merged = dict(WATCHDOG_DEFAULTS)
    for value, label in ((night_value, "night"), (job_value, "job")):
        if value is None or value is True:
            continue
        if value is False:
            return None
        if not isinstance(value, dict):
            raise ValueError(f"{where}: {label} watchdog must be a mapping, true or false")
        for key, item in value.items():
            if key == "pin_ignore":
                # knobs pinned at a HARD limit (generator maximum, envelope, deliberate hygiene floor):
                # the box cannot be widened, so a pin there is not a reason to stop (2026-11-16).
                if not isinstance(item, (list, tuple)) or not all(isinstance(k, str) for k in item):
                    raise ValueError(f"{where}: watchdog pin_ignore must be a list of knob names")
                merged["pin_ignore"] = tuple(sorted(set(merged.get("pin_ignore", ())) | set(item)))
                continue
            if key not in WATCHDOG_DEFAULTS:
                raise ValueError(f"{where}: unknown watchdog key {key!r} "
                                 f"(known: {', '.join(WATCHDOG_DEFAULTS)})")
            if isinstance(item, bool) or not isinstance(item, (int, float)) or item < 0:
                raise ValueError(f"{where}: watchdog {key} must be a number >= 0")
            merged[key] = float(item)
    return tuple(sorted(merged.items()))


def _is_search_argv(argv) -> bool:
    parts = [Path(str(a)).name.lower() for a in argv]
    return "search" in parts and "verify-night" not in parts


def _find_knob(d, key):
    if isinstance(d, dict):
        if key in d and isinstance(d[key], (int, float)) and not isinstance(d[key], bool):
            return d[key]
        for v in d.values():
            got = _find_knob(v, key)
            if got is not None:
                return got
    return None


def _run_bounds(run_dir: Path) -> dict:
    """Searched bounds {key: (lo, hi)} from a run dir's config.yaml (empty on any problem)."""
    try:
        raw = yaml.safe_load((Path(run_dir) / "config.yaml").read_text(encoding="utf-8")) or {}
        return {k: (float(b["lo"]), float(b["hi"])) for k, b in (raw.get("bounds") or {}).items()
                if isinstance(b, dict) and b.get("search", True) and float(b["lo"]) != float(b["hi"])}
    except Exception:  # noqa: BLE001 - the watchdog must never crash the night
        return {}


def watchdog_verdict(records: list[dict], cfg: dict, bounds: dict | None = None) -> str | None:
    """Pure decision on a search's rows so far; returns a reason string to stop, else None."""
    def bad(r):
        obj = r.get("objective")
        try:
            value = float(obj)
        except (TypeError, ValueError):
            return True
        return (not r.get("ok")) or not math.isfinite(value) or value >= 900
    attempts = len(records)
    if attempts >= cfg["min_attempts"]:
        window = records[-int(cfg["refusal_window"]):] if cfg["refusal_window"] else records
        if window:
            frac = sum(1 for r in window if bad(r)) / len(window)
            if frac > cfg["refusal_max"]:
                return (f"refusal rate {frac:.0%} over the last {len(window)} attempts "
                        f"> {cfg['refusal_max']:.0%}")
    valid = [r for r in records if not bad(r)]
    if not valid:
        return None
    if cfg["no_gain_valid"] and len(valid) >= cfg["no_gain_valid"]:
        best = min(valid, key=lambda r: r["objective"])
        first = valid[0]
        if first.get("n", 0) == 0 and best["objective"] >= first["objective"]:
            return f"no gain: after {len(valid)} valid evals the best is still the seed (J {first['objective']:.4g})"
    # bound pinning (owner 2026-11-16): the box, not the physics, is limiting the search
    if bounds and len(valid) >= cfg.get("pin_min_valid", 30):
        top = sorted(valid, key=lambda r: r["objective"])[:6]
        ignore = set(cfg.get("pin_ignore", ()) or ())
        for key, (lo, hi) in bounds.items():
            if key in ignore:
                continue
            vals = [_find_knob(r.get("params") or {}, key) for r in top]
            vals = [v for v in vals if isinstance(v, (int, float))]
            if len(vals) < 4 or hi <= lo:
                continue
            frac = cfg.get("pin_frac", 0.03)
            n_lo = sum(1 for v in vals if (v - lo) / (hi - lo) <= frac)
            n_hi = sum(1 for v in vals if (hi - v) / (hi - lo) <= frac)
            need = cfg.get("pin_count", 3)
            if n_lo >= need or n_hi >= need:
                side = "low" if n_lo >= need else "high"
                return (f"bound-pinned: {max(n_lo, n_hi)}/{len(vals)} of the top 6 sit at the {side} limit of "
                        f"{key} [{lo:g}, {hi:g}] - widen the box and requeue")
    stall = int(cfg["stall_valid"])
    if stall and len(valid) > stall:
        before = min(r["objective"] for r in valid[:-stall])
        now = min(r["objective"] for r in valid)
        if now > before * (1.0 - cfg["min_rel_improve"]):
            return (f"stalled: best J {now:.4g} improved < {cfg['min_rel_improve']:.1%} "
                    f"over the last {stall} valid evals")
    return None


def _find_new_run_dir(runs_root: Path, since_epoch: float) -> Path | None:
    """The run dir a search job created: newest ``runs/<ts>-<mode>-<id>`` holding a
    ``search.ndjson``, created after the job started (one job per lane at a time)."""
    best: tuple[float, Path] | None = None
    try:
        for child in Path(runs_root).iterdir():
            if not child.is_dir() or not child.name[:1].isdigit() or "-" not in child.name:
                continue
            nd = child / "search.ndjson"
            try:
                ctime = child.stat().st_ctime
            except OSError:
                continue
            if ctime >= since_epoch and nd.is_file() and (best is None or ctime > best[0]):
                best = (ctime, child)
    except OSError:
        return None
    return None if best is None else best[1]


def _read_ndjson(path: Path) -> list[dict]:
    out: list[dict] = []
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass                      # a half-written last line
    except OSError:
        pass
    return out

#: Lanes this runner understands. ``gpu`` is the historical single-lane behaviour.
LANES = ("gpu", "cpu")
#: Julia/BLAS threads the CPU lane leaves for its host (16 physical cores: leave 4 for gmsh, the
#: GPU lane's feeder and the OS). Overridable per job through ``env:``.
CPU_LANE_THREADS = 12

_MODES = ("screen", "verify", "final")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

#: ``search: ... output <dir>`` / ``search FAILED: ... (output: <dir>)`` /
#: ``search ABORTED: ... (partial results in <dir>)`` /
#: ``search OK: N rows in <dir>/search.ndjson`` (the CLI's final summary line, 2026-11-12:
#:   also appears in COMMAND-kind jobs that wrap hornlab-search search).
_RUN_DIR_RES = (
    re.compile(r"(?:^|[\s(])output:\s*(.+?)\s*\)?\s*$"),
    re.compile(r"(?:^|\s)output\s+(.+?)\s*$"),
    re.compile(r"partial results in\s+(.+?)\s*\)?\s*$"),
)
#: ``search OK: N rows in <run_dir>/search.ndjson``  (run-level line from cli.py _cmd_search)
_SEARCH_OK_RE = re.compile(r"\bsearch OK:\s*\d+\s+rows\s+in\s+(.+?)/search\.ndjson\b")
_BEST_J_RE = re.compile(
    r"\bbest\s+J\s*=\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)")


# ------------------------------------------------------------------ plan model


@dataclass(frozen=True)
class Job:
    """One resolved night job. ``argv`` is what will actually be launched."""

    id: str
    kind: str
    argv: tuple[str, ...]
    timeout_s: float
    config: str | None = None
    budget: int | None = None
    mode: str | None = None
    brief: str | None = None
    backend: str | None = None
    cache_dir: str | None = None
    dataset_dir: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    #: Resolved search watchdog (``None`` = off). See ``watchdog_verdict``.
    watchdog: tuple[tuple[str, float], ...] | None = None
    #: WP 7.1 (senior plan 2026-11-17): the job's config is on the protected-lanes list, so the
    #: watchdog may only ADVISE (log) and never stops it (ADR D10, senior review SD-6).
    protected: bool = False


@dataclass(frozen=True)
class NightPlan:
    night: str
    jobs: tuple[Job, ...]
    path: Path
    lane: str = "gpu"
    #: Live-queue control keys (top level of the night YAML, re-read before every job):
    #: ``pause: true`` holds before the next job; ``stop: true`` ends the night after the
    #: current job. Equivalent to the ``PAUSE`` / ``STOP`` files in the night directory.
    pause: bool = False
    stop: bool = False


@dataclass
class JobResult:
    id: str
    kind: str
    start: str
    end: str
    seconds: float
    exit_code: int
    run_dir: str | None
    evals_ndjson: int
    best_J: float | None
    vram_baseline_mb: float | None
    vram_after_mb: float | None
    note: str
    # Additive fields (2026-11-12 group D): lane/backend on every row; a blocked job is never ok.
    lane: str = "gpu"
    backend: str | None = None
    status: str = STATUS_FAILED
    attempts: int = 1
    #: WP 0.7: per-kind row counts of the stopped run's search.ndjson (watchdog stops only).
    outcome_counts: dict | None = None
    #: C1 (2026-11-17): what THIS job did, not what the whole run dir holds.
    #: Search rows in the job's own window (``rows_before`` captured before launch), their valid
    #: count and best J; a BO arm's package progress; the child's last output lines; and the
    #: stop-reason class. Only present keys are written, so old consumers see the old schema.
    rows_before: int | None = None
    rows_after: int | None = None
    rows_window: int | None = None
    valid_rows_window: int | None = None
    best_J_window: float | None = None
    log_tail: list[str] | None = None
    stop_reason: str | None = None
    bo_progress: dict | None = None

    def to_dict(self) -> dict:
        """The exact one-line ``summary.jsonl`` schema (existing key order is intentional; new
        keys are additive and appended)."""
        out = {
            "id": self.id,
            "start": self.start,
            "end": self.end,
            "seconds": self.seconds,
            "exit_code": self.exit_code,
            "run_dir": self.run_dir,
            "evals_ndjson": self.evals_ndjson,
            "best_J": self.best_J,
            "vram_baseline_mb": self.vram_baseline_mb,
            "vram_after_mb": self.vram_after_mb,
            "note": self.note,
            "lane": self.lane,
            "backend": self.backend,
            "status": self.status,
            "attempts": self.attempts,
        }
        if self.outcome_counts is not None:
            out["outcome_counts"] = dict(self.outcome_counts)
        for key in ("rows_before", "rows_after", "rows_window", "valid_rows_window",
                    "best_J_window", "stop_reason"):
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        if self.log_tail is not None:
            out["log_tail"] = list(self.log_tail)
        if self.bo_progress is not None:
            out["bo_progress"] = dict(self.bo_progress)
        return out


# ------------------------------------------------------------------ pure helpers


def _repo_path(repo_root: Path | str | None) -> Path:
    return Path(repo_root) if repo_root is not None else REPO_ROOT


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_name(value: object, what: str) -> str:
    text = str(value or "").strip()
    if not _SAFE_NAME.match(text):
        raise ValueError(f"{what} must match {_SAFE_NAME.pattern!r}, got {text!r}")
    return text


def _positive_timeout(value: object, default: float, job_id: str) -> float:
    if value is None:
        return float(default)
    try:
        out = float(str(value))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"job {job_id!r}: timeout_s must be a number") from exc
    if out <= 0:
        raise ValueError(f"job {job_id!r}: timeout_s must be positive")
    return out


def _lane_dir(lane: str, runs_root: Path | str) -> Path:
    """The lane's BEAT worker registry dir: ``<runs>/lanes/<lane>/workers``."""
    return Path(runs_root) / "lanes" / lane / "workers"


def lane_env(lane: str, runs_root: Path | str) -> dict[str, str]:
    """Environment overrides for one lane's search subprocess (pure; unit-tested offline).

    Every lane gets its OWN ``HORNLAB_BEAT_WORKER_DIR`` (decision 3: lane identity is the worker
    registry directory). The CPU lane additionally caps Julia/BLAS threads so it leaves cores for
    gmsh, the GPU lane's feeder and the OS. Returns overrides only; callers merge on top of the
    current environment and under the job's own ``env:``.
    """
    if lane not in LANES:
        raise ValueError(f"unknown lane {lane!r} (known: {LANES})")
    env = {"HORNLAB_BEAT_WORKER_DIR": str(_lane_dir(lane, runs_root))}
    if lane == "cpu":
        for key in ("JULIA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                    "MKL_NUM_THREADS"):
            env[key] = str(int(CPU_LANE_THREADS))
    return env


def build_job_env(job: Job, night_lane: str, runs_root: Path | str,
                  base: dict[str, str] | None = None) -> dict[str, str]:
    """The exact child environment: process env, then lane overrides, then the job's own env.

    WP 0.7 (2026-11-18, after the cd_rrect night review): child stdout is block-buffered on a
    pipe unless PYTHONUNBUFFERED is forced, so a dying search can leave the job log with NOTHING
    after its banners (observed as silent exit=1 jobs that never printed the abort line:
    cont_p80_athcore_corelaw_200 / cont_biradial_smooth_200). Setting PYTHONUNBUFFERED=1 makes
    the abort line land in the log the runner can classify on. Job-level env may still override.
    """
    env = dict(os.environ if base is None else base)
    env.update(lane_env(night_lane, runs_root))
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.update({str(k): str(v) for k, v in (job.env or {}).items()})
    return env


def backend_of(job: Job) -> str | None:
    """The job's backend: its ``backend:`` key, else ``--backend <v>`` parsed from argv.

    COMMAND-kind jobs that wrap ``hornlab-search search/verify`` (the 2026-11-12 day queue) carry
    the backend only in their argv; the summary row for such a job records it like a search job.
    """
    if job.backend:
        return job.backend
    argv = [str(token) for token in job.argv]
    for index, token in enumerate(argv):
        if token == "--backend" and index + 1 < len(argv):
            return argv[index + 1] or None
        if token.startswith("--backend="):
            return token.split("=", 1)[1] or None
    return None


def classify_status(exit_code: int, timed_out: bool, log_text: str | None) -> str:
    """The job's recorded ``status`` (D.2a). A GPU busy job is never ``ok``.

    ``blocked`` requires the ``GPU busy`` marker in the job's OWN output AND a non-zero exit:
    the runner's own hygiene chatter (``gpu-clean reported GPU busy`` on rc 3) also contains the
    marker, but hygiene output never fails the job that followed it, and a job that succeeded
    through the marker must not be retried.
    """
    text = log_text or ""
    if timed_out:
        return STATUS_TIMEOUT
    if exit_code == WATCHDOG_EXIT and "=== WATCHDOG" in text:
        return STATUS_WATCHDOG
    if GPU_BUSY_MARKER in text and exit_code != 0:
        return STATUS_BLOCKED
    if exit_code == 0:
        return STATUS_OK
    return STATUS_FAILED


#: Argv flags whose value is a path ``--dry-run`` must validate (D.2d). ``--config``/``--brief``
#: name files, ``--resume``/``--run`` name run dirs; both forms ``--flag value`` and
#: ``--flag=value`` are understood.
_PATH_FLAGS: dict[str, str] = {
    "--config": "config file",
    "--brief": "brief file",
    "--resume": "resume run dir",
    "--run": "run dir",
}


def _missing_paths_for_argv(argv: tuple[str, ...] | list[str], repo_root: Path) -> list[tuple[str, str]]:
    """``(flag, printed value)`` for every path-valued argv flag whose target does not exist."""
    out: list[tuple[str, str]] = []
    tokens = [str(token) for token in argv]
    index = 0
    while index < len(tokens):
        token = tokens[index]
        flag: str | None = None
        value: str | None = None
        if token in _PATH_FLAGS:
            if index + 1 < len(tokens):
                flag, value = token, tokens[index + 1]
                index += 2
            else:
                index += 1
        else:
            for name in _PATH_FLAGS:
                prefix = f"{name}="
                if token.startswith(prefix):
                    flag, value = name, token[len(prefix):]
                    break
            index += 1
        if flag is None or value is None or not value.strip():
            continue
        try:
            path = Path(value)
            if not path.is_absolute():
                path = Path(repo_root) / path
            exists = path.exists()
        except OSError:  # pragma: no cover - unusable path text counts as missing
            exists = False
        if not exists:
            out.append((flag, value))
    return out


def missing_arg_paths(plan: NightPlan, jobs: list[Job] | tuple[Job, ...],
                      repo_root: Path | str | None = None) -> dict[str, list[tuple[str, str]]]:
    """Per job id, every path-valued argv flag whose target does not exist (D.2d)."""
    root = _repo_path(repo_root)
    out: dict[str, list[tuple[str, str]]] = {}
    for job in jobs:
        missing = _missing_paths_for_argv(job.argv, root)
        if missing:
            out[job.id] = missing
    return out


def _search_config_of(argv) -> str | None:
    """The ``--config`` of a fresh ``search`` argv (None for resumes and non-search argv)."""
    tokens = [str(t) for t in argv]
    if not _is_search_argv(tokens) or any(t == "--resume" or t.startswith("--resume=") for t in tokens):
        return None
    for i, t in enumerate(tokens):
        if t == "--config" and i + 1 < len(tokens):
            return tokens[i + 1]
        if t.startswith("--config="):
            return t[len("--config="):]
    return None


def zero_dimension_searches(jobs, repo_root: Path | str | None = None,
                            free_keys_fn=None) -> tuple[dict[str, str], dict[str, str]]:
    """Fable WP 2.2 / D7 truth fix: search jobs whose config leaves CMA-ES nothing to search.

    Returns ``(refused, unchecked)``: job id -> refusal text, and job id -> why the check could
    not run (config failed to load; reported, never fatal here; the job itself will say why).
    A fully pinned ``kind: search`` job crashed pycma with ``x0=[]`` on 2026-11-18 (part3)."""
    root = _repo_path(repo_root)
    refused: dict[str, str] = {}
    unchecked: dict[str, str] = {}
    for job in jobs:
        cfg_txt = _search_config_of(job.argv)
        if cfg_txt is None:
            continue
        path = Path(cfg_txt)
        if not path.is_absolute():
            path = root / path
        if not path.is_file():
            continue                                   # missing_arg_paths already names it
        try:
            if free_keys_fn is None:
                from hornlab_search.config import load_config
                from hornlab_search.search.cma import free_search_keys
                keys = free_search_keys(load_config(path))
            else:
                keys = free_keys_fn(path)
        except Exception as exc:  # noqa: BLE001 - dry-run reports, it does not guess
            unchecked[job.id] = f"{type(exc).__name__}: {str(exc)[:160]}"
            continue
        if not keys:
            from hornlab_search.search.cma import zero_free_dimensions_message
            refused[job.id] = zero_free_dimensions_message(path.stem, cfg_txt)
    return refused, unchecked


def check_size_admission(job, root):
    """Check stock CLI scored jobs before hygiene or dispatch; custom commands own their preflight."""
    argv = list(job.argv)
    if not argv:
        return
    if Path(argv[0]).stem.lower() == "hornlab-search":
        args = argv[1:]
    elif len(argv) >= 4 and argv[1:3] == ["-m", "hornlab_search.cli"]:
        args = argv[3:]
    else:
        return
    if not args or args[0] not in ("search", "run"):
        return

    def resolved_flag(flag):
        # Match argparse's last-value-wins semantics, including --flag=value.
        values = [token.split("=", 1)[1] if token.startswith(flag + "=") else args[i + 1]
                  for i, token in enumerate(args)
                  if token.startswith(flag + "=") or (token == flag and i + 1 < len(args))]
        return values[-1] if values else None

    if resolved_flag("--resume") or "--dry-run" in args:
        return
    if args[0] == "run" and (resolved_flag("--mode") or "screen") != "screen":
        return
    value = resolved_flag("--config")
    if not value:
        return
    path = root / value
    # Existing dry-run missing-path and config checks report missing/invalid inputs.
    if not path.is_file():
        return
    from hornlab_search.config import load_config
    from hornlab_search.search.campaign_size_policy import require_new_campaign, report
    brief = resolved_flag("--brief")
    try:
        cfg = load_config(path, **({"brief": root / brief} if brief else {}))
    except Exception as exc:  # noqa: BLE001 - dry-run reports an unloadable config, never guesses
        # Same refusal path as ``zero_dimension_searches``: a config that cannot be loaded is
        # reported and skipped here, and the job names its own error when it actually runs.
        # Only a LOADED config is admitted by the size policy, which stays strict below.
        print(f"  NOTE job {job.id}: size-policy admission skipped (unloadable config: {exc})")
        return
    reason = resolved_flag("--size-policy-exception")
    print(f"  job {job.id}: " + report(require_new_campaign(cfg, exception=reason), reason))
    from hornlab_search.mesh.policy import warning as mesh_policy_warning
    note = mesh_policy_warning(cfg.raw)
    if note:
        print(f"  job {job.id}: {note}")


def _search_argv(job_id: str, spec: dict, cli_exe: Path) -> tuple[str, ...]:
    config = spec.get("config")
    if not config:
        raise ValueError(f"job {job_id!r}: kind search requires 'config'")
    budget = spec.get("budget")
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError(f"job {job_id!r}: kind search requires a non-negative integer 'budget'")
    mode = str(spec.get("mode") or "screen")
    if mode not in _MODES:
        raise ValueError(f"job {job_id!r}: mode must be one of {_MODES}, got {mode!r}")
    resume = spec.get("resume")
    if resume:
        # Continue an earlier run: the CLI reads the run's own config.yaml (no sha mismatch), replays
        # the finished candidates from search.ndjson/the solve cache, and spends ``budget`` on NEW solves.
        argv = [str(cli_exe), "search", "--resume", str(resume), "--budget", str(budget),
                "--mode", mode]
    else:
        argv = [str(cli_exe), "search", "--config", str(config), "--budget", str(budget),
                "--mode", mode]
    brief = spec.get("brief")
    if brief:
        argv.extend(["--brief", str(brief)])
    # Two-lane night (2026-11-12): per-job backend / cache / dataset roots. The CPU lane keeps its
    # OWN cache and dataset roots beside the shared runs/ tree (decision 1).
    backend = spec.get("backend")
    if backend:
        argv.extend(["--backend", str(backend)])
    cache_dir = spec.get("cache_dir")
    if cache_dir:
        argv.extend(["--cache-dir", str(cache_dir)])
    dataset_dir = spec.get("dataset_dir")
    if dataset_dir:
        argv.extend(["--dataset-dir", str(dataset_dir)])
    if spec.get("size_policy_exception"):
        argv.extend(["--size-policy-exception", str(spec["size_policy_exception"])])
    return tuple(argv)


def _job_env(spec: dict, job_id: str) -> dict[str, str]:
    """A job's optional ``env:`` mapping, validated to string keys/values."""
    raw = spec.get("env")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"job {job_id!r}: env must be a mapping of names to values")
    out: dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"job {job_id!r}: env keys must be non-empty strings")
        if isinstance(value, (dict, list)) or value is None:
            raise ValueError(f"job {job_id!r}: env[{key!r}] must be a scalar")
        out[key] = str(value)
    return out


def load_night(path: Path | str, *, repo_root: Path | str | None = None,
               cli_exe: Path | str | None = None) -> NightPlan:
    """Parse a night YAML into ordered, fully resolved jobs.

    ``kind: search`` is expanded to
    ``hornlab-search search --config <cfg> --budget <n> --mode <mode> [--brief <brief>]``;
    ``kind: command`` uses its ``argv`` verbatim. The config's own ``brief_file`` is left to the
    search tool; ``--brief`` is added only when the job itself sets one.
    """
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read night file {path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: top level must be a mapping with 'night' and 'jobs'")

    root = _repo_path(repo_root)
    night = _safe_name(raw.get("night"), "night")
    lane = str(raw.get("lane") or "gpu").strip().lower()
    if lane not in LANES:
        raise ValueError(f"{path}: top-level lane must be one of {LANES}, got {lane!r}")
    cli = Path(cli_exe) if cli_exe is not None else root / ".venv" / "Scripts" / (
        "hornlab-search.exe")
    specs = raw.get("jobs")
    if not isinstance(specs, list) or not specs:
        raise ValueError(f"{path}: 'jobs' must be a non-empty list")
    flags = {}
    for key in ("pause", "stop"):
        value = raw.get(key, False)
        if value is None:
            value = False
        if not isinstance(value, bool):
            raise ValueError(f"{path}: top-level {key!r} must be true or false, got {value!r}")
        flags[key] = value

    jobs: list[Job] = []
    seen: set[str] = set()
    for index, spec in enumerate(specs):
        if not isinstance(spec, dict):
            raise ValueError(f"{path}: jobs[{index}] must be a mapping")
        job_id = _safe_name(spec.get("id"), f"jobs[{index}].id")
        if job_id in seen:
            raise ValueError(f"{path}: duplicate job id {job_id!r}")
        seen.add(job_id)
        kind = str(spec.get("kind") or "").strip()
        job_env = _job_env(spec, job_id)
        if kind == "search":
            argv = _search_argv(job_id, spec, cli)
            timeout = _positive_timeout(spec.get("timeout_s"), SEARCH_TIMEOUT_S, job_id)
            jobs.append(Job(
                id=job_id, kind=kind, argv=argv, timeout_s=timeout,
                config=str(spec.get("config")),
                budget=int(str(spec.get("budget"))),  # validated in _search_argv
                mode=str(spec.get("mode") or "screen"),
                brief=None if not spec.get("brief") else str(spec.get("brief")),
                backend=None if not spec.get("backend") else str(spec.get("backend")),
                cache_dir=None if not spec.get("cache_dir") else str(spec.get("cache_dir")),
                dataset_dir=None if not spec.get("dataset_dir") else str(spec.get("dataset_dir")),
                env=job_env,
            ))
        elif kind == "command":
            argv_raw = spec.get("argv")
            if (not isinstance(argv_raw, list) or not argv_raw
                    or not all(isinstance(a, (str, int, float)) for a in argv_raw)):
                raise ValueError(
                    f"job {job_id!r}: kind command requires a non-empty 'argv' list of strings")
            timeout = _positive_timeout(spec.get("timeout_s"), COMMAND_TIMEOUT_S, job_id)
            jobs.append(Job(
                id=job_id, kind=kind, argv=tuple(str(a) for a in argv_raw),
                timeout_s=timeout, env=job_env))
        else:
            raise ValueError(f"job {job_id!r}: kind must be 'search' or 'command', got {kind!r}")
    import dataclasses
    night_wd = raw.get("watchdog")
    watched: list[Job] = []
    for job, spec in zip(jobs, specs):
        job_wd = spec.get("watchdog")
        if job.kind == "search" or _is_search_argv(job.argv) or isinstance(job_wd, dict) or job_wd is True:
            wd = _resolve_watchdog(night_wd, job_wd, f"{path}: job {job.id!r}")
        else:
            wd = None
        watched.append(dataclasses.replace(job, watchdog=wd))
    protected = load_protected_lanes(raw.get("protected_lanes"), path=path, repo_root=repo_root)
    if protected:
        watched = [dataclasses.replace(j, protected=True) if _job_lane(j) in protected else j
                   for j in watched]
    return NightPlan(night=night, jobs=tuple(watched), path=path, lane=lane, **flags)


#: Default protected-lanes file (WP 7.1). A night YAML may name another with
#: ``protected_lanes: <path>`` or turn protection off with ``protected_lanes: false``.
PROTECTED_LANES_DEFAULT = "examples/protected_lanes.yaml"

#: Watchdog reasons that still stop a protected lane (owner C5, resolved 2026-11-18, R11).
PROTECTED_STOP_PREFIXES = ("refusal rate",)


def _job_lane(job: "Job") -> str | None:
    """The lane name of a job: its config file stem (``hl__biradial_es_style_v7.yaml`` ->
    ``hl__biradial_es_style_v7``)."""
    return None if not job.config else Path(str(job.config)).stem


def load_protected_lanes(value, *, path=None, repo_root=None) -> frozenset:
    """The protected lane names. ``value``: None -> the default file if it exists; False ->
    none; a string -> that file (missing = ValueError, a typo must not silently unprotect)."""
    if value is False:
        return frozenset()
    root = _repo_path(repo_root)
    if value is None:
        f = root / PROTECTED_LANES_DEFAULT
        if not f.is_file():
            return frozenset()
    elif isinstance(value, str):
        f = Path(value)
        if not f.is_absolute():
            f = root / f
        if not f.is_file():
            raise ValueError(f"{path}: protected_lanes file {value!r} not found")
    else:
        raise ValueError(f"{path}: protected_lanes must be a path or false")
    import yaml
    data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    lanes = data.get("lanes") if isinstance(data, dict) else None
    if not isinstance(lanes, list):
        raise ValueError(f"{f}: protected lanes file needs a 'lanes' list")
    names = []
    for item in lanes:
        name = item.get("lane") if isinstance(item, dict) else item
        if not isinstance(name, str) or not name:
            raise ValueError(f"{f}: every lanes entry needs a lane name")
        names.append(name)
    return frozenset(names)


# ------------------------------------------------------------------ admission gate


def load_admission(path: Path | str) -> dict:
    """Load and structurally validate an admission packet (policy gate, not a sandbox).

    The packet must be a JSON object with a non-empty ``night`` string and a non-empty
    ``allowed_job_ids`` list of unique, non-empty strings. Returns the normalised packet; every
    violation is a :class:`ValueError` naming the file and the offending field/value, so the CLI
    refuses before a single job runs.
    """
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read admission file {path}: {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in admission file {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: admission must be a JSON object")

    night = raw.get("night")
    if not isinstance(night, str) or not night:
        raise ValueError(f"{path}: admission 'night' must be a non-empty string")

    allowed = raw.get("allowed_job_ids")
    if not isinstance(allowed, list):
        raise ValueError(f"{path}: admission 'allowed_job_ids' must be a list")
    if not allowed:
        raise ValueError(f"{path}: admission 'allowed_job_ids' must not be empty")

    seen: set[str] = set()
    for index, item in enumerate(allowed):
        if not isinstance(item, str) or not item:
            raise ValueError(
                f"{path}: admission allowed_job_ids[{index}] must be a non-empty string, "
                f"got {item!r}")
        if item in seen:
            raise ValueError(
                f"{path}: admission allowed_job_ids contains duplicate id {item!r}")
        seen.add(item)
    return {"night": night, "allowed_job_ids": tuple(allowed)}


def check_admission(plan: NightPlan, admission: dict) -> None:
    """Refuse the whole night unless the packet names exactly its jobs.

    A job in the night but not in ``allowed_job_ids`` is refused (never a partial run), and an
    allowed id that is not in the night is refused as a stale packet. ``admission`` must already
    have passed :func:`load_admission`.
    """
    night = admission.get("night")
    if night != plan.night:
        raise ValueError(
            f"admission night {night!r} does not match night {plan.night!r} from {plan.path}")
    allowed = set(admission.get("allowed_job_ids") or ())
    plan_ids = [job.id for job in plan.jobs]
    unlisted = [job_id for job_id in plan_ids if job_id not in allowed]
    if unlisted:
        raise ValueError(
            f"night {plan.night!r} contains job id(s) not in admission allowed_job_ids: "
            f"{', '.join(unlisted)}; refusing the whole night")
    stale = sorted(allowed - set(plan_ids))
    if stale:
        raise ValueError(
            f"admission allowed_job_ids names job id(s) not in night {plan.night!r} "
            f"(stale packet): {', '.join(stale)}")


def write_queue_line(log: Path, text: str) -> None:
    """Append one ``=== <local ISO time> <text>`` line (the overnight queue-log format)."""
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(f"=== {datetime.now().strftime('%Y-%m-%dT%H:%M:%S')} {text}\n")


def night_dir_for(plan: NightPlan, *, runs_root: Path | str | None = None,
                  repo_root: Path | str | None = None) -> Path:
    root = Path(runs_root) if runs_root is not None else _repo_path(repo_root) / "runs"
    return root / "nights" / plan.night


def parse_run_dir(log_text: str, *, repo_root: Path | str | None = None) -> Path | None:
    """Return the run directory named in a search log, or ``None``.

    Recognises:
    * the normal ``search: ... output <dir>`` line,
    * the failure form ``(output: <dir>)``,
    * the aborted form ``(partial results in <dir>)``,
    * the CLI's final summary line ``search OK: N rows in <dir>/search.ndjson``
      (also present in COMMAND-kind jobs that wrap ``hornlab-search search``).
    """
    # First pass: "search OK: N rows in <run_dir>/search.ndjson" (the most reliable pattern)
    for line in log_text.splitlines():
        m = _SEARCH_OK_RE.search(line)
        if m:
            candidate = m.group(1).strip().strip("\"'")
            if candidate:
                path = Path(candidate)
                if not path.is_absolute():
                    path = _repo_path(repo_root) / path
                return path
    # Second pass: the older output/partial patterns
    for line in log_text.splitlines():
        for pattern in _RUN_DIR_RES:
            match = pattern.search(line)
            if not match:
                continue
            candidate = match.group(1).strip().strip("\"'")
            if not candidate:
                continue
            path = Path(candidate)
            if not path.is_absolute():
                path = _repo_path(repo_root) / path
            return path
    return None


def parse_best_j(log_text: str) -> float | None:
    """Parse the final ``seed J=...  best J=...`` summary; the LAST match wins."""
    matches = _BEST_J_RE.findall(log_text or "")
    if not matches:
        return None
    try:
        return float(matches[-1])
    except ValueError:
        return None


#: Row ``kind`` -> reported outcome class (WP 0.7); anything else non-ok is ``other``.
OUTCOME_KINDS = ("ok", "invalid_geometry", "invalid_envelope", "mesh_too_large", "solve_failed", "other")


def summarize_ndjson(rows: list[dict]) -> tuple[float | None, dict]:
    """``(best_J, outcome_counts)`` from search rows: best_J is the lowest finite objective among
    ``ok`` rows (``None`` if there is none); counts are reported separately per outcome kind."""
    import math
    counts = {k: 0 for k in OUTCOME_KINDS}
    best: float | None = None
    for r in rows:
        if not isinstance(r, dict):
            continue
        if r.get("ok"):
            counts["ok"] += 1
            obj = r.get("objective")
            if isinstance(obj, (int, float)) and not isinstance(obj, bool) and math.isfinite(obj):
                if best is None or obj < best:
                    best = float(obj)
            continue
        kind = str(r.get("kind") or str(r.get("error") or "").split(":", 1)[0]).strip()
        counts[kind if kind in OUTCOME_KINDS and kind != "ok" else "other"] += 1
    return best, counts


def count_evals(ndjson_path: Path | str) -> int:
    """Count evaluation rows in ``search.ndjson`` (non-empty lines). 0 when absent."""
    try:
        text = Path(ndjson_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if line.strip())


#: How many of the child's own last output lines are kept in the summary row (C1, 2026-11-17).
LOG_TAIL_LINES = 15
#: Longest kept tail line: a BO prep can print a ~140 KB package JSON on one line, and the tail
#: must stay a short, readable summary row, not a copy of the child's whole stdout.
TAIL_LINE_MAX_CHARS = 400
#: Runner/tee lines that are NOT the child's own output: dropped from a derived log tail.
_RUNNER_LOG_PREFIXES = (
    "=== ", "gpu-clean", "gpu lock clear", "VRAM ", "cpu lane:", "STALE LOCK TAKEN OVER",
)

#: Stop-reason classes recorded in the summary row (C1). ``exit_nonzero_no_cause`` is the honest
#: label for the 2026-11-17 class of exit-1 jobs whose log ends without a traceback or error line.
STOP_OK = "ok"
STOP_TIMEOUT = "timeout"
STOP_WATCHDOG = "watchdog"
STOP_BLOCKED = "blocked_gpu_busy"
STOP_LAUNCH_FAILED = "launch_failed"
STOP_HYGIENE_FAILED = "pre_hygiene_failed"
STOP_TRACEBACK = "crash_traceback"
STOP_ERROR_LINE = "error_message"
STOP_UNEXPLAINED = "exit_nonzero_no_cause"
#: WO-R4.5: a verify that refuses because nothing eligible is left is a typed refusal, not a crash.
#: The plan's phrase "no eligible design" has no literal message in this codebase; the two real
#: refusals that mean it are matched below (and the rest keep their own typed class).
STOP_REFUSED_NO_ELIGIBLE = "refused_no_eligible"
STOP_REFUSED = "refused"

_ERROR_LINE_MARKERS = ("Error:", "error:", "FAILED", "refused:", "Exception", "RuntimeError")


def _tail_line(line: str) -> str:
    """One tail line, stripped of the newline and capped at ``TAIL_LINE_MAX_CHARS``."""
    text = line.rstrip("\r\n")
    return text if len(text) <= TAIL_LINE_MAX_CHARS else text[:TAIL_LINE_MAX_CHARS] + "..."


def tail_from_log(text: str, n: int = LOG_TAIL_LINES) -> list[str]:
    """The child's last ``n`` non-empty output lines, with the runner's own tee lines removed."""
    lines = [_tail_line(line) for line in (text or "").splitlines() if line.strip()]
    child = [line for line in lines if not line.startswith(_RUNNER_LOG_PREFIXES)]
    return child[-int(n):] if n and n > 0 else []


def classify_stop_reason(exit_code: int, timed_out: bool, status: str,
                         tail: list[str] | None = None) -> str:
    """Why a job stopped (C1): a small, stable class recorded next to the log tail."""
    text = "\n".join(tail or ())
    if status == STATUS_WATCHDOG:
        return STOP_WATCHDOG
    if timed_out:
        return STOP_TIMEOUT
    if status == STATUS_BLOCKED:
        return STOP_BLOCKED
    if int(exit_code) == 0:
        return STOP_OK
    if "LAUNCH FAILED" in text:
        return STOP_LAUNCH_FAILED
    if "Traceback (most recent call last)" in text:
        return STOP_TRACEBACK
    if "have no ok row" in text or "no successful evaluation" in text:
        return STOP_REFUSED_NO_ELIGIBLE
    if int(exit_code) == 2 and "REFUSED" in text:
        return STOP_REFUSED
    if any(marker in text for marker in _ERROR_LINE_MARKERS):
        return STOP_ERROR_LINE
    return STOP_UNEXPLAINED


def argv_path_value(argv, name: str) -> str | None:
    """Value of ``--name value`` / ``--name=value`` in an argv, else ``None``."""
    tokens = [str(token) for token in argv]
    for index, token in enumerate(tokens):
        if token == name and index + 1 < len(tokens):
            return tokens[index + 1]
        if token.startswith(name + "="):
            return token.split("=", 1)[1]
    return None


def _repo_join(value, repo_root: Path | str | None = None) -> Path:
    path = Path(value)
    return path if path.is_absolute() else _repo_path(repo_root) / path


def run_dir_from_argv(argv, repo_root: Path | str | None = None) -> Path | None:
    """The run dir named by ``--resume``/``--run`` in a job's argv (the resumed job's own dir)."""
    for flag in ("--resume", "--run"):
        value = argv_path_value(argv, flag)
        if value:
            return _repo_join(value, repo_root)
    return None


#: The BO arm wrapper script; a job whose argv runs it reports package progress, not evals.
BO_ARM_SCRIPT = "run_bo_arm.py"


def bo_root_from_argv(argv, repo_root: Path | str | None = None) -> Path | None:
    """The study root a BO arm (``tools/night_queue/run_bo_arm.py --root <dir>``) writes to."""
    if not any(Path(str(token)).name == BO_ARM_SCRIPT for token in argv):
        return None
    value = argv_path_value(argv, "--root")
    return None if not value else _repo_join(value, repo_root)


def parse_argv_from_log(text: str) -> tuple[str, ...]:
    """The ``=== argv: ...`` line the runner writes before launching a job (empty if absent)."""
    marker = "=== argv: "
    for line in (text or "").splitlines():
        index = line.find(marker)
        if index >= 0:
            return tuple(line[index + len(marker):].split())
    return ()


def parse_created_epoch(value) -> float | None:
    """Epoch seconds from a row's ``created_utc`` (ISO-8601 ``Z`` form), else ``None``."""
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def rows_in_window(rows: list[dict], start, end) -> list[dict]:
    """Rows whose ``created_utc`` lies inside ``[start, end]`` (both ISO strings)."""
    start_epoch = parse_created_epoch(start)
    end_epoch = parse_created_epoch(end)
    if start_epoch is None or end_epoch is None:
        return []
    out: list[dict] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        stamp = parse_created_epoch(row.get("created_utc"))
        if stamp is not None and start_epoch <= stamp <= end_epoch:
            out.append(row)
    return out


def window_summary(rows: list[dict]) -> dict:
    """``{"rows", "valid", "best_J"}`` for one job's own slice of a run's ``search.ndjson``."""
    valid = [r for r in rows if isinstance(r, dict) and r.get("ok")]
    best: float | None = None
    for row in valid:
        obj = row.get("objective")
        if isinstance(obj, (int, float)) and not isinstance(obj, bool) and math.isfinite(float(obj)):
            value = float(obj)
            if best is None or value < best:
                best = value
    return {"rows": len(rows), "valid": len(valid), "best_J": best}


def job_window_rows(rows: list[dict], rows_before: int, start: str, end: str) -> list[dict]:
    """The rows one job wrote: the slice after ``rows_before`` when the run dir grew, else the
    rows whose ``created_utc`` lies inside the job's recorded ``[start, end]`` window."""
    before = max(0, int(rows_before or 0))
    if before and len(rows) >= before:
        return rows[before:]
    if not before:
        return list(rows)
    return rows_in_window(rows, start, end)


def read_bo_progress(root: Path | str) -> dict | None:
    """A BO study root's package progress, read-only from its journal (C1).

    Counts the calls the journal actually resolved (``call_status == "called"``), the observation
    rows, and the best observed J per kind. Any problem returns ``None`` so callers can fall back
    to the study CLI's printed progress JSON; reporting must never fail a night.
    """
    root = Path(root)
    package: dict = {}
    try:
        loaded = json.loads((root / "package.json").read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            package = loaded
    except (OSError, ValueError):
        pass
    db = root / "studies.sqlite3"
    if not db.is_file():
        return None
    try:
        import sqlite3
        conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=5.0)
        try:
            attempts = conn.execute("SELECT kind, result_json FROM attempts").fetchall()
            observations = int(conn.execute("SELECT COUNT(*) FROM observations").fetchone()[0])
            statuses = [str(row[0]) for row in conn.execute("SELECT status FROM packages").fetchall()]
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - reporting only; never fail a night over progress
        return None
    calls = {"screen_calls": 0, "verify_calls": 0}
    best: dict[str, float | None] = {"screen": None, "verify": None}
    for kind, result_json in attempts:
        if not result_json:
            continue
        try:
            result = json.loads(result_json)
        except (TypeError, ValueError):
            continue
        if not isinstance(result, dict):
            continue
        called = result.get("call_status") == "called"
        if called:
            calls["screen_calls" if kind == "screen" else "verify_calls"] += 1
        score = result.get("observed_j")
        bucket = "screen" if kind == "screen" else "verify"
        # Only a call the backend actually made may contribute a J (a not-called/refused
        # attempt can still carry a predicted or cached number; it is not a measurement).
        if (called and isinstance(score, (int, float)) and not isinstance(score, bool)
                and math.isfinite(float(score))):
            value = float(score)
            current = best[bucket]
            if current is None or value < current:
                best[bucket] = value
    raw_budget = package.get("budget")
    budget: dict = raw_budget if isinstance(raw_budget, dict) else {}
    return {
        "root": str(root),
        "source": "studies.sqlite3",
        "screen_calls": calls["screen_calls"],
        "verify_calls": calls["verify_calls"],
        "total_calls": calls["screen_calls"] + calls["verify_calls"],
        "attempts": len(attempts),
        "observations": observations,
        "best_screen_J": best["screen"],
        "best_verify_J": best["verify"],
        "package_status": statuses[-1] if statuses else None,
        "budget": {key: budget[key] for key in
                   ("screen_calls", "verify_calls", "total_calls", "attempts") if key in budget},
    }


def bo_progress_from_log(text: str) -> dict | None:
    """The study CLI's last printed progress JSON line (fallback when the journal is unreadable)."""
    for line in reversed((text or "").splitlines()):
        line = line.strip()
        if not line.startswith("{") or '"progress"' not in line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        progress = payload.get("progress") if isinstance(payload, dict) else None
        if isinstance(progress, dict):
            out: dict = {"root": None, "source": "log", **progress}
            out["package_status"] = payload.get("status")
            return out
    return None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _append(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", errors="replace") as handle:
        handle.write(text)
        handle.flush()


def _fmt(value: float | None, spec: str = ".6g") -> str:
    return "n/a" if value is None else format(value, spec)


def write_summary_md(path: Path, plan: NightPlan, results: list[JobResult]) -> None:
    """Write the short end-of-night table (one row per recorded job)."""
    lines = [
        f"# Night `{plan.night}`",
        "",
        f"{len(results)} job(s) recorded; machine-readable rows are in `summary.jsonl`.",
        "",
        "| id | kind | exit | seconds | evals | best J | VRAM base/after MiB | run dir | note |",
        "|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for result in results:
        run_dir = "" if result.run_dir is None else f"`{result.run_dir}`"
        note = (result.note or "").replace("|", "\\|")
        lines.append(
            f"| `{result.id}` | {result.kind} | {result.exit_code} | "
            f"{result.seconds:.1f} | {result.evals_ndjson} | "
            f"{_fmt(result.best_J)} | "
            f"{_fmt(result.vram_baseline_mb, '.0f')}/"
            f"{_fmt(result.vram_after_mb, '.0f')} | {run_dir} | {note} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ subprocess utilities


def _run_capture(argv: list[str], timeout: float, cwd: Path | None = None) -> tuple[int, str]:
    """Run a short helper command; never raises (missing tools become rc 127)."""
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              cwd=str(cwd) if cwd is not None else None)
        return int(proc.returncode), (proc.stdout or "") + (proc.stderr or "")
    except FileNotFoundError as exc:
        return 127, f"{argv[0]}: {exc}"
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or b""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        return 124, f"{' '.join(argv)} timed out after {timeout:g}s\n{out}"
    except OSError as exc:
        return 1, f"{argv[0]}: {exc}"


def _vram_mb() -> float | None:
    """``nvidia-smi`` used VRAM in MiB; ``None`` when nvidia-smi is unavailable."""
    rc, out = _run_capture(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], 15)
    if rc != 0:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", out)
    return float(match.group(1)) if match else None


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, timeout=60)
        else:
            proc.kill()
    except (OSError, subprocess.SubprocessError):
        try:
            proc.kill()
        except OSError:
            pass


class NightRunner:
    """The real subprocess/hygiene layer, isolated so the core can be tested with a fake."""

    def __init__(self, *, repo_root: Path | str | None = None,
                 runs_root: Path | str | None = None,
                 cli_exe: Path | str | None = None,
                 lock_wait_s: float = LOCK_WAIT_S,
                 vram_poll_s: float = VRAM_POLL_S,
                 lane: str = "gpu") -> None:
        if lane not in LANES:
            raise ValueError(f"unknown lane {lane!r} (known: {LANES})")
        self.lane = lane
        self.repo_root = _repo_path(repo_root)
        self.runs_root = (Path(runs_root) if runs_root is not None
                          else self.repo_root / "runs")
        self.cli_exe = (Path(cli_exe) if cli_exe is not None
                        else self.repo_root / ".venv" / "Scripts" / "hornlab-search.exe")
        self.lock_wait_s = float(lock_wait_s)
        self.vram_poll_s = float(vram_poll_s)
        self.last_peak_mb: float | None = None
        self._last_baseline_mb: float | None = None
        self.watchdog_poll_s = WATCHDOG_POLL_S
        #: The last job's own stdout/stderr tail (the child's lines, not the runner's tee lines).
        self.last_child_tail: list[str] = []

    # -- hygiene -------------------------------------------------------

    def _gpu_clean(self, log_path: Path) -> int:
        """Lane-aware ``hornlab-search gpu-clean``: only this lane's hosts are touched.

        The CPU lane rides beside a live GPU solve.  ``gpu-clean`` without ``--force`` refuses
        with rc=3 while the GPU lane is busy; that note then makes the runner's blocked-status
        heuristic retry (and mislabel) a perfectly ordinary CPU job failure.  ``--force`` only
        bypasses that global GPU-busy refusal; cleanup is still lane-scoped, so GPU hosts are
        never touched.
        """
        argv = [str(self.cli_exe), "gpu-clean", "--runs-dir", str(self.runs_root),
                "--lane", self.lane]
        if self.lane == "cpu":
            argv.append("--force")
        rc, out = _run_capture(argv, 180)
        _append(log_path, f"gpu-clean --lane {self.lane} rc={rc}\n{out}\n")
        return rc

    def pre_hygiene(self, job: Job, log_path: Path) -> dict:
        _append(log_path, f"=== pre-hygiene {job.id} lane={self.lane} {_utc_now()}\n")
        clean_rc = self._gpu_clean(log_path)
        note = ""
        if clean_rc == 3:
            note = "gpu-clean reported GPU busy"
        elif clean_rc != 0:
            note = f"gpu-clean rc={clean_rc}"

        if self.lane == "cpu":
            # The CPU lane does not take the GPU lock and does not read nvidia-smi: it rides
            # beside the GPU solve (decision 2). The nightly controller holds .cpu.lane.lock for
            # the whole run (see run_night), which is what protects this lane's hosts.
            _append(log_path, "cpu lane: GPU lock and VRAM accounting skipped\n")
            self._last_baseline_mb = None
            return {"baseline_mb": None, "note": note}

        lock = self.runs_root / ".gpu.lock"
        deadline = time.monotonic() + self.lock_wait_s
        while lock.exists() and time.monotonic() < deadline:
            # A job killed on timeout leaves its lock behind (2026-10-28: the next job then
            # waited out lock_wait_s and failed). Take over a lock whose holder is gone.
            holder = _lock_holder_pid(lock)
            if holder is not None and not _pid_alive(holder):
                try:
                    lock.unlink()
                    # D.2b: the takeover is an explicit event in the job log, never silent.
                    _append(log_path,
                            f"STALE LOCK TAKEN OVER: removed {lock.name} (the {self.lane} lane's "
                            f"lock) whose recorded holder pid {holder} is gone\n")
                except OSError:
                    pass
                continue
            time.sleep(0.5)
        if lock.exists():
            raise RuntimeError(
                f"GPU lock still present at {lock} after {self.lock_wait_s:g}s")

        baseline = _vram_mb()
        self._last_baseline_mb = baseline
        _append(log_path,
                f"gpu lock clear; VRAM baseline={_fmt(baseline, '.0f')} MiB\n")

        return {"baseline_mb": baseline, "note": note}

    def post_hygiene(self, job: Job, log_path: Path) -> dict:
        _append(log_path, f"=== post-hygiene {job.id} lane={self.lane} {_utc_now()}\n")
        clean_rc = self._gpu_clean(log_path)
        note = "" if clean_rc == 0 else f"post gpu-clean rc={clean_rc}"
        if self.lane == "cpu":
            _append(log_path, "cpu lane: no VRAM accounting\n")
            return {"after_mb": None, "peak_mb": None, "note": note}
        after = _vram_mb()
        _append(log_path,
                f"VRAM peak={_fmt(self.last_peak_mb, '.0f')} MiB "
                f"after={_fmt(after, '.0f')} MiB\n")
        return {"after_mb": after, "peak_mb": self.last_peak_mb, "note": note}

    # -- job execution -------------------------------------------------

    def run(self, job: Job, log_path: Path) -> tuple[int, bool]:
        """Launch one job, tee its output, enforce the timeout. Returns (exit_code, timed_out)."""
        log_path = Path(log_path)
        self.last_peak_mb = self._last_baseline_mb
        self.last_child_tail = []
        peak = {"value": self._last_baseline_mb}
        stop = threading.Event()

        def poll_vram() -> None:
            while not stop.wait(self.vram_poll_s):
                value = _vram_mb()
                if value is not None and (peak["value"] is None or value > peak["value"]):
                    peak["value"] = value

        poll_thread: threading.Thread | None = None
        if self.lane != "cpu":
            poll_thread = threading.Thread(target=poll_vram, name="night-vram", daemon=True)
            poll_thread.start()

        env = build_job_env(job, self.lane, self.runs_root)
        _append(log_path,
                f"\n=== job {job.id} start {_utc_now()} timeout={job.timeout_s:g}s\n"
                f"=== argv: {' '.join(job.argv)}\n"
                f"=== HORNLAB_BEAT_WORKER_DIR: {env.get('HORNLAB_BEAT_WORKER_DIR')}\n")
        try:
            proc = subprocess.Popen(
                [str(a) for a in job.argv], cwd=str(self.repo_root), env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1)
        except OSError as exc:
            stop.set()
            if poll_thread is not None:
                poll_thread.join(timeout=5)
            self.last_peak_mb = peak["value"]
            self.last_child_tail = [f"LAUNCH FAILED: {exc}"]
            _append(log_path, f"LAUNCH FAILED: {exc}\n")
            return 127, False

        lines: queue.Queue[str | None] = queue.Queue()

        def pump() -> None:
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    lines.put(line)
            finally:
                try:
                    if proc.stdout is not None:
                        proc.stdout.close()
                except OSError:
                    pass
                lines.put(None)

        pump_thread = threading.Thread(target=pump, name="night-tee", daemon=True)
        pump_thread.start()
        deadline = time.monotonic() + float(job.timeout_s)
        timed_out = False
        wd_cfg = dict(job.watchdog) if job.watchdog else None
        wd_start = time.time() - 5.0
        wd_next = time.monotonic() + self.watchdog_poll_s
        wd_run: Path | None = None
        wd_reason: str | None = None
        wd_advised: set[str] = set()
        wd_base = 0
        argv_s = [str(a) for a in job.argv]
        if wd_cfg is not None and "--resume" in argv_s:
            i = argv_s.index("--resume")
            if i + 1 < len(argv_s):
                cand = Path(argv_s[i + 1])
                if not cand.is_absolute():
                    cand = self.repo_root / cand
                wd_run = cand
                wd_base = len(_read_ndjson(cand / "search.ndjson"))   # judge only this job's new rows

        with open(log_path, "a", encoding="utf-8", errors="replace") as log:
            child_tail: list[str] = []

            def emit(line: str) -> None:
                log.write(line)
                log.flush()
                if line.strip():
                    child_tail.append(_tail_line(line))
                    del child_tail[:-LOG_TAIL_LINES]
                try:
                    sys.stdout.write(line)
                    sys.stdout.flush()
                except UnicodeEncodeError:
                    sys.stdout.write(line.encode("ascii", "replace").decode("ascii"))
                    sys.stdout.flush()

            output_closed = False
            while True:
                if output_closed:
                    # Pipe EOF can precede process exit. Wait in short, deadline-bounded
                    # intervals so a child that closes stdout cannot look successful while
                    # it is still running or escape the watchdog/timeout.
                    remaining = max(0.0, deadline - time.monotonic())
                    try:
                        proc.wait(timeout=min(0.2, remaining))
                    except subprocess.TimeoutExpired:
                        pass
                    line = ""
                else:
                    try:
                        line = lines.get(timeout=0.2)
                    except queue.Empty:
                        line = ""
                if line:
                    emit(line)
                if line is None:
                    output_closed = True
                if proc.poll() is not None:
                    break
                if wd_cfg is not None and time.monotonic() >= wd_next:
                    wd_next = time.monotonic() + self.watchdog_poll_s
                    if wd_run is None:
                        wd_run = _find_new_run_dir(self.runs_root, wd_start)
                    if wd_run is not None:
                        wd_reason = watchdog_verdict(_read_ndjson(wd_run / "search.ndjson")[wd_base:], wd_cfg, _run_bounds(wd_run))
                    if (wd_reason and getattr(job, "protected", False)
                            and not wd_reason.startswith(PROTECTED_STOP_PREFIXES)):
                        # Owner C5 (resolved 2026-11-18, R11): protection blocks J-based stops
                        # (no gain / bound-pinned / stalled) only; a refusal storm still stops
                        # a protected lane, because it means the config is broken, not slow.
                        # Advisory only: keep polling so the refusal/timeout guards stay armed,
                        # and deduplicate the message so a standing pin cannot spam the log.
                        if wd_reason not in wd_advised:
                            wd_advised.add(wd_reason)
                            log.write(f"\n=== WATCHDOG ADVISORY (protected lane) {wd_reason}; "
                                      f"NOT stopping job {job.id}; the owner decides\n")
                            log.flush()
                        wd_reason = None
                    if wd_reason:
                        log.write(f"\n=== WATCHDOG {wd_reason}; stopping job {job.id} (pid {proc.pid})\n"
                                  f"search ABORTED: watchdog (partial results in {wd_run})\n")
                        log.flush()
                        _kill_tree(proc)
                        try:
                            proc.wait(timeout=60)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                        break
                if time.monotonic() >= deadline:
                    timed_out = True
                    log.write(
                        f"\n=== TIMEOUT after {job.timeout_s:g}s; killing pid {proc.pid}\n")
                    log.flush()
                    _kill_tree(proc)
                    try:
                        proc.wait(timeout=60)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                    break

            pump_thread.join(timeout=30)
            while True:
                try:
                    trailing = lines.get_nowait()
                except queue.Empty:
                    break
                if trailing:
                    emit(trailing)

        stop.set()
        if poll_thread is not None:
            poll_thread.join(timeout=5)
        self.last_peak_mb = peak["value"]
        self.last_child_tail = list(child_tail)
        if timed_out:
            _append(log_path, f"=== job {job.id} timed out\n")
            return 124, True
        if wd_reason:
            _append(log_path, f"=== job {job.id} stopped by watchdog {_utc_now()} exit={WATCHDOG_EXIT}\n")
            return WATCHDOG_EXIT, False
        rc = proc.poll()
        # Never turn an unresolved process into a reported success.
        code = 1 if rc is None else int(rc)
        _append(log_path, f"=== job {job.id} end {_utc_now()} exit={code}\n")
        return code, False


# ------------------------------------------------------------------ night core


def _run_one(plan: NightPlan, job: Job, *, night_dir: Path, runner, repo_root: Path,
             attempts: int = 1) -> JobResult:
    log_path = night_dir / f"{job.id}.log"
    started = time.monotonic()
    start = _utc_now()
    baseline: float | None = None
    after: float | None = None
    peak: float | None = None
    exit_code = 1
    timed_out = False
    note_parts: list[str] = []
    ran = False
    # C1 (2026-11-17): count the rows a resumed job starts with BEFORE it launches, so the summary
    # can report the work THIS job did instead of the whole run dir (a --resume job was reported
    # as "0 evals" on 2026-11-17 while it really added 182 rows).
    resume_dir = run_dir_from_argv(job.argv, repo_root=repo_root) if job.kind == "search" else None
    rows_before = count_evals(resume_dir / "search.ndjson") if resume_dir is not None else 0

    try:
        pre = runner.pre_hygiene(job, log_path) or {}
        baseline = pre.get("baseline_mb")
        if pre.get("note"):
            note_parts.append(str(pre["note"]))
        exit_code, timed_out = runner.run(job, log_path)
        ran = True
    except Exception as exc:  # noqa: BLE001 - a failed hygiene block must not stop the night
        note_parts.append(f"pre-hygiene failed: {type(exc).__name__}: {exc}")

    ended = time.monotonic()
    end = _utc_now()

    if ran:
        try:
            post = runner.post_hygiene(job, log_path) or {}
            after = post.get("after_mb")
            peak = post.get("peak_mb")
            if post.get("note"):
                note_parts.append(str(post["note"]))
        except Exception as exc:  # noqa: BLE001 - cleanup failure is recorded, not raised
            note_parts.append(f"post-hygiene failed: {type(exc).__name__}: {exc}")

    log_text = _read_text(log_path)
    run_dir: Path | None = None
    evals = 0
    best_j: float | None = None
    outcome_counts: dict | None = None
    rows_after: int | None = None
    window: dict | None = None
    bo_progress: dict | None = None
    status = classify_status(exit_code, timed_out, log_text)

    if timed_out:
        exit_code = 124
        note_parts.insert(0, f"TIMEOUT after {job.timeout_s:g}s")
    elif exit_code != 0:
        note_parts.insert(0, f"exit code {exit_code}")
    else:
        note_parts.insert(0, "ok")

    # Parse run-dir, evals, and best-J from the log for both search and command jobs.
    # COMMAND-kind jobs commonly wrap ``hornlab-search search`` and produce the same summary lines;
    # parsing them prevents the summary from showing evals=0/run_dir=null for command jobs.
    if job.kind in ("search", "command"):
        run_dir = parse_run_dir(log_text, repo_root=repo_root)
        if run_dir is None and resume_dir is not None:
            # A resumed job whose log carries no final summary line still names its run dir in
            # its own argv; without this the row says run_dir=null and evals=0 (2026-11-17).
            run_dir = resume_dir
        if run_dir is None:
            if job.kind == "search":
                note_parts.append("run dir not parsed from log")
        else:
            ndjson = run_dir / "search.ndjson"
            if ndjson.is_file():
                evals = count_evals(ndjson)
                rows_after = int(evals)
                window = window_summary(
                    job_window_rows(_read_ndjson(ndjson), rows_before, start, end))
            elif job.kind == "search":
                note_parts.append("search.ndjson missing")
        best_j = parse_best_j(log_text)
        if status == STATUS_WATCHDOG and run_dir is not None:
            # WP 0.7: a watchdog stop prints no final summary; recompute from the run's own rows.
            wd_best, outcome_counts = summarize_ndjson(_read_ndjson(run_dir / "search.ndjson"))
            if best_j is None:
                best_j = wd_best
            note_parts.append("outcomes " + " ".join(f"{k}={v}" for k, v in outcome_counts.items()))
        if best_j is None and job.kind == "search":
            note_parts.append("best J not in log")
        if best_j is None and window is not None:
            # No final summary line (crash/exit 1): the run's own rows are the measured answer.
            best_j = window["best_J"]

    # BO study arm (tools/night_queue/run_bo_arm.py --root <study root>): its work lives in the
    # study root's package journal, not in a search.ndjson. Record calls, observations and J.
    bo_root = bo_root_from_argv(job.argv, repo_root=repo_root)
    if bo_root is not None:
        bo_progress = read_bo_progress(bo_root) or bo_progress_from_log(log_text)
        if bo_progress is None:
            note_parts.append("BO package progress not recorded")
        else:
            evals = int(bo_progress.get("total_calls") or 0)
            best_j = bo_progress.get("best_verify_J")
            if best_j is None:
                best_j = bo_progress.get("best_screen_J")
            run_dir = None                       # the study root is not a search run dir
            note_parts.append(
                f"BO screen {bo_progress.get('screen_calls')} "
                f"verify {bo_progress.get('verify_calls')} "
                f"observations {bo_progress.get('observations')}")

    # WP 0.7 (resolved 2026-11-18, R16): a search or BO job that exits 0 but leaves no rows, no
    # best J, no run dir and no BO progress produced nothing; it must not read as "ok" (the
    # 2026-11-17 t_trit80_rc2 row ran 2 h, exit 0, evals 0, best_J null). New rows only.
    if (status == STATUS_OK and int(evals) == 0 and best_j is None and run_dir is None
            and bo_progress is None and (job.kind == "search" or _is_search_argv(job.argv)
                                         or bo_root is not None)):
        status = STATUS_OK_NO_RESULT
        note_parts.append("exit 0 but no rows, no best J and no run dir: nothing was recorded")

    if peak is not None:
        note_parts.append(f"peak {peak:g} MiB")

    # C1: the child's own last lines and a honest stop-reason class, in the note field (the full
    # ~15-line tail is kept in the additive ``log_tail`` key so the note stays one line).
    runner_tail = getattr(runner, "last_child_tail", None)
    tail = [str(line) for line in (runner_tail or tail_from_log(log_text))]
    tail = tail[-LOG_TAIL_LINES:]
    if not ran:
        stop_reason = STOP_HYGIENE_FAILED
    else:
        stop_reason = classify_stop_reason(exit_code, timed_out, status, tail)
    note_parts.append(f"stop reason: {stop_reason}")
    if tail:
        note_parts.append(f"last output: {tail[-1][:180]}")

    return JobResult(
        id=job.id,
        kind=job.kind,
        start=start,
        end=end,
        seconds=round(ended - started, 3),
        exit_code=int(exit_code),
        run_dir=None if run_dir is None else str(run_dir),
        evals_ndjson=int(evals),
        best_J=best_j,
        vram_baseline_mb=baseline,
        vram_after_mb=after,
        note="; ".join(part for part in note_parts if part),
        lane=plan.lane,
        backend=backend_of(job),
        status=status,
        attempts=int(attempts),
        outcome_counts=outcome_counts,
        rows_before=int(rows_before) if window is not None else None,
        rows_after=rows_after,
        rows_window=None if window is None else int(window["rows"]),
        valid_rows_window=None if window is None else int(window["valid"]),
        best_J_window=None if window is None else window["best_J"],
        log_tail=tail,
        stop_reason=stop_reason,
        bo_progress=bo_progress,
    )


@contextlib.contextmanager
def night_lane_lock(plan: NightPlan, runs_root: Path | str | None = None):
    """Hold the CPU lane's marker for the whole night (a GPU night takes no lane lock here; its
    search subprocesses take the GPU lock themselves). Lazy import so dry-run/test paths stay
    import-light."""
    if plan.lane != "cpu":
        yield None
        return
    from hornlab_search.search.gpulock import cpu_lane_lock
    root = Path(runs_root) if runs_root is not None else None
    with cpu_lane_lock(f"night {plan.night}", runs_root=root) as holder:
        yield holder


# ------------------------------------------------------------------ live queue (2026-11-16)
#
# The night file is RE-READ before every job, so an agent (or the owner) can edit the running
# queue: reorder, insert, remove or change jobs that have not started. Rules:
#   * a job id that already ran in this night (this process) is never run again - give a re-run a
#     NEW id;
#   * the job that is running is never interrupted by an edit; the edit applies from the next job;
#   * an unreadable / invalid edit (half-saved file, YAML typo, duplicate id) is logged as
#     ``RELOAD FAILED`` and the LAST GOOD plan's remaining jobs continue - a typo never kills a night;
#   * the ``night`` name and ``lane`` cannot change mid-night (refused like an invalid edit);
#   * with an admission packet, a reloaded job id outside ``allowed_job_ids`` is skipped and logged.
# Control: create ``runs/nights/<night>/PAUSE`` (or set top-level ``pause: true``) to hold before
# the next job - the runner polls, re-reads the file while paused, and resumes when it is removed;
# create ``STOP`` (or ``stop: true``) to end the night cleanly after the current job.
# ``queue_state.json`` in the night directory shows done / running / next after every change.

CONTROL_POLL_S = 20.0
PAUSE_FILE = "PAUSE"
STOP_FILE = "STOP"


def _reload_guard_refusal(current: NightPlan, fresh: NightPlan, *, done: list[str],
                          running: str | None) -> str | None:
    """WO-R4: append-only reload. Returns why the edit must be refused, or ``None``.

    A job id that is already ``done`` or ``running`` may not change its definition, may not be
    removed, and may not be reordered past a pending job it preceded. Pending jobs stay free:
    they may be appended, removed, reordered or edited (the operator's live-queue lever).
    """
    old = {job.id: job for job in current.jobs}
    new = {job.id: job for job in fresh.jobs}
    protected = [jid for jid in list(done) + ([running] if running else []) if jid in old]
    for jid in protected:
        if jid not in new:
            return f"job {jid} already finished or running was removed"
        if new[jid] != old[jid]:
            return (f"job {jid} already finished or running changed its definition "
                    "(an append-only queue never edits a started or finished job)")
    pos_old = {job.id: i for i, job in enumerate(current.jobs)}
    pos_new = {job.id: i for i, job in enumerate(fresh.jobs)}
    for jid in protected:
        if jid not in pos_new:
            continue
        for pending in (job.id for job in current.jobs if job.id not in protected):
            if pending not in pos_new:
                continue
            if pos_old[jid] < pos_old[pending] and pos_new[jid] > pos_new[pending]:
                return f"job {jid} already finished or running was reordered after pending job {pending}"
    return None


def _reload_plan(current: NightPlan, *, repo_root: Path, queue_log: Path,
                 last_error: list, done: list[str] | None = None,
                 running: str | None = None) -> NightPlan:
    """Re-read ``current.path``; on any problem keep ``current`` and log once per distinct error."""
    try:
        fresh = load_night(current.path, repo_root=repo_root)
        if fresh.night != current.night:
            raise ValueError(f"night name changed {current.night!r} -> {fresh.night!r}")
        if fresh.lane != current.lane:
            raise ValueError(f"lane changed {current.lane!r} -> {fresh.lane!r}")
    except ValueError as exc:
        message = str(exc)
        if not last_error or last_error[0] != message:
            write_queue_line(queue_log, f"RELOAD FAILED (keeping previous plan): {message}")
            last_error[:] = [message]
        return current
    refusal = _reload_guard_refusal(current, fresh, done=list(done or []), running=running)
    if refusal is not None:
        message = f"append-only: {refusal}"
        if not last_error or last_error[0] != message:
            write_queue_line(queue_log, f"RELOAD REFUSED (keeping previous plan): {message}")
            last_error[:] = [message]
        return current
    if last_error:
        write_queue_line(queue_log, "RELOAD OK (night file valid again)")
        last_error.clear()
    old_ids = [job.id for job in current.jobs]
    new_ids = [job.id for job in fresh.jobs]
    if old_ids != new_ids or fresh.jobs != current.jobs:
        write_queue_line(queue_log, f"RELOAD night file changed; order now: {', '.join(new_ids)}")
    return fresh


def _write_queue_state(night_dir: Path, plan: NightPlan, done: list[str], running: str | None,
                       state: str) -> None:
    pending = [job.id for job in plan.jobs if job.id not in done and job.id != running]
    payload = {"night": plan.night, "night_file": str(plan.path), "state": state,
               "updated": _utc_now(), "done": list(done), "running": running,
               "pending": pending}
    tmp = night_dir / "queue_state.json.tmp"
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    os.replace(tmp, night_dir / "queue_state.json")


def _load_done(night_dir: Path, plan: NightPlan, queue_log: Path | None = None) -> list[str]:
    """WP 0.6: job ids a previous runner of this night already finished (``queue_state.json``).

    Absent file -> ``[]`` silently. Unreadable/malformed or another night's file -> ``[]`` with a
    warning, i.e. the historical behaviour.
    """
    path = night_dir / "queue_state.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        ids = data.get("done")
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise ValueError("'done' is not a list of job ids")
        if data.get("night") not in (None, plan.night):
            raise ValueError(f"state is for night {data.get('night')!r}, not {plan.night!r}")
    except Exception as exc:  # noqa: BLE001 - a bad state file must not stop the night
        msg = f"queue_state.json unreadable ({type(exc).__name__}: {exc}); starting with no jobs done"
        print(f"WARNING: {msg}", file=sys.stderr)
        if queue_log is not None:
            with contextlib.suppress(Exception):
                write_queue_line(queue_log, f"WARN {msg}")
        return []
    return list(dict.fromkeys(ids))


def run_night(plan: NightPlan, *, dry_run: bool = False, only: str | None = None,
              repo_root: Path | str | None = None,
              runs_root: Path | str | None = None,
              runner=None,
              retry_wait_s: float | None = None,
              live: bool = True,
              admission: dict | None = None,
              control_poll_s: float | None = None) -> list[JobResult]:
    """Run (or, with ``dry_run``, print) the night's jobs in order.

    ``runner`` is the injection seam for tests: an object with
    ``pre_hygiene(job, log_path)``, ``run(job, log_path) -> (exit_code, timed_out)`` and
    ``post_hygiene(job, log_path)``. Dry-run creates no files and launches nothing, and (D.2d)
    fails naming EVERY path-valued argv flag whose target does not exist.

    A job recorded ``status: blocked`` (its log contains ``GPU busy`` and it exited non-zero,
    D.2a) is retried exactly ONCE after ``GPU_BUSY_RETRY_WAIT_S`` (``retry_wait_s`` overrides it
    for tests); the retry appends a second ``summary.jsonl`` row with ``attempts: 2`` while the
    queue log keeps ONE START/END pair per job with a ``RETRY`` line between the attempts.
    """
    root = _repo_path(repo_root)
    jobs = list(plan.jobs)
    if only is not None:
        jobs = [job for job in jobs if job.id == only]
        if not jobs:
            ids = ", ".join(job.id for job in plan.jobs)
            raise ValueError(f"--only {only!r} matched no job (ids: {ids})")

    if dry_run:
        print(f"night: {plan.night} lane={plan.lane} ({len(jobs)} job(s))")
        for index, job in enumerate(jobs, 1):
            print(f"  {index}. {job.id} [{job.kind}] timeout={job.timeout_s:g}s")
            print(f"     argv: {' '.join(job.argv)}")
        missing = missing_arg_paths(plan, jobs, repo_root=root)
        if missing:
            lines: list[str] = []
            for job_id, entries in missing.items():
                for flag, value in entries:
                    lines.append(f"job {job_id}: {flag} {value!r} does not exist")
            for line in lines:
                print(f"  MISSING {line}")
            raise ValueError(f"--dry-run: {len(lines)} path(s) missing; " + "; ".join(lines))
        refused, unchecked = zero_dimension_searches(jobs, repo_root=root)
        for job_id, why in unchecked.items():
            print(f"  NOTE job {job_id}: free-dimension check skipped ({why})")
        if refused:
            for job_id, why in refused.items():
                print(f"  ZERO-DIM job {job_id}: {why}")
            raise ValueError(f"--dry-run: {len(refused)} search job(s) have zero free dimensions: "
                             + ", ".join(refused) + " (use kind: command + hornlab-search run "
                             "--mode screen|finalist for a single design)")
        for job in jobs:
            check_size_admission(job, root)
        return []

    wait = float(GPU_BUSY_RETRY_WAIT_S if retry_wait_s is None else retry_wait_s)
    if wait < 0:
        raise ValueError("retry_wait_s must be >= 0")

    night_dir = night_dir_for(plan, runs_root=runs_root, repo_root=root)
    night_dir.mkdir(parents=True, exist_ok=True)
    if runner is None:
        runner = NightRunner(repo_root=root, runs_root=runs_root, lane=plan.lane)

    summary_path = night_dir / "summary.jsonl"
    # The GUI Status page reads runs/overnight/queue_*.log (gui/data.py _STEP / queue_steps), the
    # same lines tools/overnight/queue_*.ps1 write, so the night shows up there without extra wiring.
    queue_log = night_dir.parent.parent / "overnight" / f"queue_{plan.night}.log"
    results: list[JobResult] = []
    # --only runs one fixed job; everything else is a live queue (see the block comment above).
    live = bool(live) and only is None
    poll = float(CONTROL_POLL_S if control_poll_s is None else control_poll_s)
    allowed = set(admission.get("allowed_job_ids") or ()) if admission else None
    current = plan
    done: list[str] = [] if only is not None else _load_done(night_dir, plan, queue_log)
    if done:
        write_queue_line(queue_log, f"RESUME: {len(done)} job(s) already done, not re-run: {', '.join(done)}")
    skipped: set[str] = set()
    reload_error: list = []

    def next_job() -> Job | None:
        for candidate in (current.jobs if live else jobs):
            if candidate.id in done or candidate.id in skipped:
                continue
            if allowed is not None and candidate.id not in allowed:
                skipped.add(candidate.id)
                write_queue_line(queue_log, f"SKIP {candidate.id} (not in admission allowed_job_ids)")
                continue
            return candidate
        return None

    with night_lane_lock(plan, runs_root=runs_root):
        while True:
            if live:
                current = _reload_plan(current, repo_root=root, queue_log=queue_log,
                                       last_error=reload_error, done=done)
                paused_logged = False
                while ((night_dir / PAUSE_FILE).exists() or current.pause) and not (
                        (night_dir / STOP_FILE).exists() or current.stop):
                    if not paused_logged:
                        write_queue_line(queue_log, "PAUSED (remove PAUSE file / set pause: false to resume)")
                        _write_queue_state(night_dir, current, done, None, "paused")
                        paused_logged = True
                    time.sleep(poll)
                    current = _reload_plan(current, repo_root=root, queue_log=queue_log,
                                           last_error=reload_error, done=done)
                if paused_logged:
                    write_queue_line(queue_log, "RESUMED")
                if (night_dir / STOP_FILE).exists() or current.stop:
                    write_queue_line(queue_log, "STOP requested; ending night before the next job")
                    _write_queue_state(night_dir, current, done, None, "stopped")
                    break
            job = next_job()
            if job is None:
                break
            check_size_admission(job, root)
            if live:
                _write_queue_state(night_dir, current, done, job.id, "running")
            write_queue_line(queue_log, f"START {job.id} : {' '.join(job.argv)}")
            attempts = 0
            while True:
                attempts += 1
                if attempts > 2:
                    break                       # retried exactly once, never twice
                result = _run_one(current, job, night_dir=night_dir, runner=runner,
                                  repo_root=root, attempts=attempts)
                with open(summary_path, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")
                    handle.flush()
                if result.status == STATUS_BLOCKED and attempts < 2:
                    write_queue_line(
                        queue_log,
                        f"RETRY {job.id} blocked (GPU busy); retrying once in {wait:g}s")
                    if wait > 0:
                        time.sleep(wait)
                    write_queue_line(queue_log, f"RETRY {job.id} now (attempt 2)")
                    continue
                write_queue_line(queue_log, f"END {job.id} exit {result.exit_code}")
                results.append(result)
                print(f"[{result.id}] exit={result.exit_code} evals={result.evals_ndjson} "
                      f"best_J={_fmt(result.best_J)} status={result.status} "
                      f"note={result.note}")
                break
            done.append(job.id)
            if live:
                _write_queue_state(night_dir, current, done, None, "between_jobs")
    if live and not ((night_dir / STOP_FILE).exists() or current.stop):
        _write_queue_state(night_dir, current, done, None, "done")
    write_summary_md(night_dir / "SUMMARY.md", current, results)
    write_queue_line(queue_log, "QUEUE DONE")
    return results


# ------------------------------------------------------------------ CLI


def _lock_holder_pid(lock: Path) -> int | None:
    """PID recorded in a ``runs/.gpu.lock`` file, or None when unreadable."""
    try:
        pid = json.loads(lock.read_text(encoding="utf-8")).get("pid")
        return int(pid) if pid is not None else None
    except (OSError, ValueError, TypeError):
        return None


def _pid_alive(pid: int) -> bool:
    """Same probe as ``hornlab_search.search.gpulock._pid_alive`` (kept local: this module is
    import-light). Windows: OpenProcess + GetExitCodeProcess, never ``os.kill(pid, 0)``."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        h = k32.OpenProcess(0x1000, False, pid)
        if not h:
            return ctypes.get_last_error() == 5
        try:
            code = wintypes.DWORD()
            if not k32.GetExitCodeProcess(h, ctypes.byref(code)):
                return True
            return code.value == 259
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run an overnight hornlab-search campaign night, one GPU job at a time.")
    parser.add_argument("--night", required=True, metavar="YAML",
                        help="night file (conventionally runs/nights/<night>.yaml)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the resolved job list; launch nothing, run no hygiene")
    parser.add_argument("--only", metavar="ID", help="run only the job with this id")
    parser.add_argument("--admission", metavar="JSON", default=None,
                        help="admission packet JSON (policy gate: night + allowed_job_ids); "
                             "loaded before any job runs, dry-run included")
    parser.add_argument("--no-live", action="store_true",
                        help="read the night file once (old behaviour); default re-reads it "
                             "before every job and honours PAUSE/STOP files")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        plan = load_night(args.night)
    except ValueError as exc:
        print(f"night runner: {exc}", file=sys.stderr)
        return 2
    if args.admission is not None:
        try:
            admission = load_admission(args.admission)
            check_admission(plan, admission)
        except ValueError as exc:
            print(f"night runner: {exc}", file=sys.stderr)
            return 2
        print(f"admission accepted for night {plan.night}: "
              f"{len(admission['allowed_job_ids'])} job(s) allowed")
    try:
        results = run_night(plan, dry_run=args.dry_run, only=args.only,
                            live=not args.no_live,
                            admission=admission if args.admission is not None else None)
    except ValueError as exc:
        print(f"night runner: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        return 0
    night_dir = night_dir_for(plan)
    failed = sum(1 for result in results if result.exit_code != 0)
    print(f"night {plan.night}: {len(results)} job(s), {failed} failed; "
          f"summary {night_dir / 'summary.jsonl'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
