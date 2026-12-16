"""Allow-listed CLI launcher for the GUI.

Every job is an ordinary ``hornlab-search`` command run as a subprocess, so the GPU lock, hygiene, failure
cache, dataset records and run folders are exactly the CLI's. Nothing here builds a shell string: argv is
assembled from validated fields only. Logs go to ``runs/gui_jobs/<id>.log``.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import platform
import re
import signal
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import data as D

GPU_KINDS = {"run", "search", "campaign", "verify", "field-backfill"}    # campaign dry-run tier is not a GPU job
TIERS = {"dry-run", "screen", "compare"}
SEARCH_MODES = ("screen", "verify", "final", "finalist")  # cli.py's `search --mode` choices
RESTART_MODES = ("ipop", "bipop", "off")               # cli.py's `search --restarts-mode`
BACKENDS = ("beat_cuda", "beat_metal", "beat_cpu", "bempp_cpu")  # cli.py `--backend`
RESTARTS_MAX_CAP = 64                                  # mirrors config._validate_restarts
MAX_EVALS_CAP = 1_000_000                              # GUI sanity cap for --max-evals
FAMILIES = re.compile(r"^[a-z0-9_]+(,[a-z0-9_]+)*$")
CLI_BOOT = "import sys; from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))"
#: Repo-relative entry script for every system (Horn + woofer) CPU job kind (``hw-*``).
HW_ENTRY = "tools/system/gui_system_job.py"
#: Repo-relative entry script for the API snapshot job (Overview phase 4). Not a GPU kind.
SNAPSHOT_ENTRY = "hornlab_search/gui/data_overview_snapshot.py"
#: Repo-relative entry script for the M1 research snapshot job (read-only, CPU only). Not a GPU kind.
RESEARCH_ENTRY = "hornlab_search/gui/data_research.py"


def auto_backend() -> str | None:
    """Platform-derived Metal default, with no hardware probing and no process spawns.

    Returns ``"beat_metal"`` only on Apple Silicon (``darwin`` + ``arm64``/``aarch64``); ``None``
    everywhere else (Windows/Linux/Intel Mac). ``None`` means "leave the config alone": the config's
    own ``solve.backend`` wins, so a silent backend swap can never change solve provenance.
    """
    if sys.platform != "darwin":
        return None
    if platform.machine().lower() not in {"arm64", "aarch64"}:
        return None
    return "beat_metal"


class JobError(ValueError):
    """A launch request that is refused (bad argument, GPU busy, ...); the message is shown to the user."""


def _now() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


@dataclass
class Job:
    id: str
    kind: str
    argv: list[str]
    log: Path
    gpu: bool
    started: str = field(default_factory=_now)
    ended: str | None = None
    status: str = "running"
    returncode: int | None = None
    proc: subprocess.Popen | None = None
    #: Repo-relative geometry CLI that installs a process-local rows adapter for this job's config
    #: (``tools/geometry/rolled_rect_cli.py`` and friends). ``None`` = the stock ``hornlab-search``
    #: entry point. See ``JobManager._bridge_entry``.
    entry: str | None = None

    def view(self, tail: int = 40) -> dict:
        return {"id": self.id, "kind": self.kind, "argv": self.argv, "gpu": self.gpu,
                "command": command_line(self.argv, self.entry),
                "entry": self.entry,
                "status": self.status, "returncode": self.returncode,
                "started": self.started, "ended": self.ended, "log_tail": D.tail_text(self.log, tail)}


def command_line(argv: list[str], entry: str | None = None) -> str:
    """The exact command a job/preview runs, using the one prefix rule.

    Stock ``hornlab-search`` jobs print ``hornlab-search ...``; a job with ``Job.entry`` prints
    ``python <repo-relative entry> ...``. The launcher, ``Job.view`` and ``/api/preview`` must all
    go through this function so a preview can never lie about what will really run.
    """
    prefix = f"python {entry}" if entry else "hornlab-search"
    return prefix + " " + " ".join(_quote(a) for a in argv)


def _quote(a: str) -> str:
    return f'"{a}"' if (" " in a or not a) else a


class JobManager:
    QUEUE_POLL_S = 5.0                     # lazy pump thread: how often a queued resume re-checks the GPU

    def __init__(self, root: Path, runs: Path, system_root: Path | None = None):
        self.root, self.runs = root.resolve(), runs.resolve()
        # Horn + woofer system store; GUI screen jobs write ``screens/<study>/`` under it. The
        # server may point it at an external store (handoff P0); the default keeps the old layout.
        # Deliberately not resolved: the canonical checkout's ``system_runs`` may be a junction,
        # and keeping the literal path lets the preview stay repo-relative.
        self.system_root = (Path(system_root) if system_root is not None
                            else self.root / "system_runs")
        self.dir = self.runs / "gui_jobs"
        self.jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._pump_thread: threading.Thread | None = None
        self._load_past()

    def _load_past(self, keep: int = 30) -> None:
        """Jobs from earlier GUI sessions (their logs survive a restart). Their final state is not
        known to this process: status 'ended (GUI restarted)' unless the log says otherwise."""
        if not self.dir.is_dir():
            return
        for meta in sorted(self.dir.glob("*.json"))[-keep:]:
            m = D._read_json(meta) or {}
            jid = meta.stem
            if not m or jid in self.jobs:
                continue
            log = self.dir / f"{jid}.log"
            status = m.get("status")
            if status in (None, "running"):              # the GUI stopped before the job did
                status = "ended (GUI restarted)"
            elif status == "queued":                     # never started; this session must not start it
                status = "cancelled (GUI restarted before start)"
            job = Job(jid, m.get("kind", "?"), list(m.get("argv") or []), log, bool(m.get("gpu")),
                      started=m.get("started") or "", ended=m.get("ended"), status=status,
                      returncode=m.get("returncode"), entry=m.get("entry"))
            self.jobs[jid] = job

    # ------------------------------------------------------------------ validation

    def _repo_file(self, rel: str, suffix: str = ".yaml") -> str:
        if not isinstance(rel, str) or not rel.strip():
            raise JobError("a config/brief path is required")
        p = (self.root / rel.strip()).resolve()
        if self.root not in p.parents or p.suffix.lower() != suffix or not p.is_file():
            raise JobError(f"not a {suffix} file inside the repository: {rel!r}")
        return p.relative_to(self.root).as_posix()

    def _run_id(self, rid: str) -> str:
        if not isinstance(rid, str) or not D.RUN_ID.match(rid) or not (self.runs / rid).is_dir():
            raise JobError(f"unknown run: {rid!r}")
        return str(self.runs / rid)

    def _job_config(self, argv: list[str]) -> Path | None:
        """The config file a job will load, without running the CLI.

        ``--config <p>`` is repo-relative (``_repo_file``), while ``--resume`` / ``--run`` name an
        absolute run directory whose own ``config.yaml`` the CLI reuses. Absent all three (campaign,
        gpu-clean, ...) there is no single config to inspect.
        """
        for flag in ("--config", "--resume", "--run"):
            if flag not in argv:
                continue
            i = argv.index(flag)
            if i + 1 >= len(argv):
                return None
            p = Path(argv[i + 1])
            return self.root / p if flag == "--config" else p / "config.yaml"
        return None

    def _bridge_entry(self, argv: list[str]) -> str | None:
        """The repo-relative geometry CLI this job must run through, or ``None`` for the stock CLI.

        A few rows kinds (``rolled_rect_pucker`` and friends) are installed by a process-local
        adapter in ``tools/geometry/<cli>.py``; the script patches ``design.generators.grid`` and
        then forwards argv to the ordinary CLI. The stock entry point has no such adapter, so a
        search/run/verify of such a config aborts at the seed gate with
        ``GeometryInvalidError: ... unknown rows type`` -- which is exactly what made the
        rolled_rect "Continue this run" button fail before evaluation 0. The kinds come from
        ``data._BRIDGE_ROWS`` so the sandbox preview and the launcher cannot drift apart.

        Any read/parse/lookup failure returns ``None``: the job then starts the stock CLI, which
        reports its own error into the job log instead of the launcher raising inside the GPU pump.
        """
        cfg = self._job_config(argv)
        if cfg is None:
            return None
        try:
            raw = D._yaml_load(cfg.read_text(encoding="utf-8-sig")) or {}
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            return None
        gen = raw.get("generator") if isinstance(raw, dict) else None
        rows = gen.get("rows") if isinstance(gen, dict) else None
        kind = rows.get("type") if isinstance(rows, dict) else None
        cli = D._BRIDGE_ROWS.get(str(kind)) if kind else None
        if not cli:
            return None
        rel = Path("tools") / "geometry" / f"{cli}.py"
        return rel.as_posix() if (self.root / rel).is_file() else None

    @staticmethod
    def _design_hashes(raw) -> list[str]:
        """Mirror cli.py ``_verify_wanted_hashes`` for a GUI-supplied ``designs`` argument: split a
        comma-separated string (or take a list), keep the caller's order, drop empty fields and
        duplicates, and reject anything that is not the loader's own 6-40 lowercase hex hash.
        Shape only -- the CLI checks that each hash has an ok row in the run."""
        if isinstance(raw, str):
            items = raw.split(",")
        elif isinstance(raw, (list, tuple)):
            items = list(raw)
        else:
            raise JobError("designs must be a comma-separated string or a list of design hashes")
        out: list[str] = []
        for item in items:
            if not isinstance(item, str):
                raise JobError("designs: every entry must be a design hash string")
            h = item.strip()
            if not h:                       # cli.py drops empty comma fields
                continue
            if not D.HASH.match(h):
                raise JobError(f"designs: not a design hash: {item!r} (6-40 lowercase hex)")
            if h not in out:
                out.append(h)               # order kept, duplicates dropped
        if not out:
            raise JobError("designs: at least one design hash is required")
        return out

    @staticmethod
    def _designs_file(raw) -> str:
        """A CSV path for ``--designs-file``; its 'design' column and existence are the CLI's job."""
        if not isinstance(raw, str) or not raw.strip():
            raise JobError("designs_file must be a path to a CSV file")
        return raw.strip()

    def _backend_argv(self, a: dict) -> list[str]:
        """Explicit ``backend`` arg, else the platform-derived Metal default (Apple Silicon only)."""
        b = a.get("backend")
        if b in (None, ""):
            b = auto_backend()
        if b in (None, ""):
            return []
        if b not in BACKENDS:
            raise JobError(f"backend must be one of {list(BACKENDS)}")
        return ["--backend", str(b)]

    @staticmethod
    def _int(v, lo: int, hi: int, name: str) -> str:
        try:
            i = int(v)
        except (TypeError, ValueError):
            raise JobError(f"{name} must be an integer") from None
        if not lo <= i <= hi:
            raise JobError(f"{name} must be in [{lo}, {hi}]")
        return str(i)

    def build_argv(self, kind: str, a: dict) -> tuple[list[str], bool]:
        """(argv after 'hornlab-search', needs_gpu) for an allow-listed kind, or JobError."""
        a = a or {}
        brief = ["--brief", self._repo_file(a["brief"])] if a.get("brief") else []
        seed = ["--cma-seed", self._int(a["cma_seed"], 0, 2**31 - 1, "cma_seed")] if a.get("cma_seed") not in (None, "") else []
        size_exception = ["--size-policy-exception", str(a["size_policy_exception"])] if a.get("size_policy_exception") else []
        if kind == "field-backfill":
            from .field_backfill import preflight
            rid, design = str(a.get("run") or ""), str(a.get("design") or "")
            try:
                preflight(self.root,self.runs,rid,design)
            except (ValueError,OSError,KeyError) as exc:
                raise JobError(str(exc)) from exc
            return ["--root",str(self.root),"--runs",str(self.runs),"--run",rid,"--design",design,"--execute"], True
        if kind == "dry-run":
            return ["run", "--config", self._repo_file(a.get("config")), "--dry-run", *brief], False
        if kind == "run":
            argv = ["run", "--config", self._repo_file(a.get("config")), *brief, *seed, *size_exception]
            argv += self._backend_argv(a)
            return argv, True
        if kind == "search":
            # Resume is an ADDITIVE option on the same kind, so GPU classification, the one-GPU
            # launch lock, cancel and past-job reload stay exactly the search kind's. The CLI's
            # ``--resume`` takes a DIRECTORY (cli.py:641-646,1322), not a bare flag: a GUI run id
            # is resolved to runs/<id> with the same validation every other run arg uses. On a
            # resume the config is optional in the CLI (run_dir/config.yaml is used when absent),
            # so only an explicit config is emitted. A resume omits --budget unless given, letting
            # the CLI use the run's own config budget; a fresh search keeps the 60 default.
            resume = a.get("resume")
            if resume is True:
                raise JobError("resume needs a run id: the CLI's --resume takes a run directory, "
                               "so a bare true cannot identify the run")
            resume_dir = (self._run_id(resume) if resume not in (None, "", False) else None)
            if a.get("config"):
                cfg = self._repo_file(a["config"])
            elif resume_dir is None:
                raise JobError("a config/brief path is required")   # same refusal as _repo_file
            else:
                cfg = None
            argv = ["search"]
            if cfg is not None:
                argv += ["--config", cfg]
            budget = a.get("budget")
            if resume_dir is None:
                argv += ["--budget", self._int(60 if budget in (None, "") else budget,
                                               1, 5000, "budget")]
            elif budget not in (None, ""):
                argv += ["--budget", self._int(budget, 1, 5000, "budget")]
            if a.get("max_evals") not in (None, ""):
                argv += ["--max-evals", self._int(a["max_evals"], 1, MAX_EVALS_CAP, "max_evals")]
            mode = a.get("mode")
            if mode not in (None, ""):
                if mode not in SEARCH_MODES:
                    raise JobError(f"mode must be one of {list(SEARCH_MODES)}")
                argv += ["--mode", mode]
            if resume_dir is not None:
                argv += ["--resume", resume_dir]
            if a.get("allow_config_change"):
                if resume_dir is None:
                    raise JobError("allow_config_change only applies to a resume")
                argv.append("--allow-config-change")
            # WP11a restarts override (Launch / Compose). Absent = leave the config YAML alone.
            rmode = a.get("restarts_mode")
            rmax = a.get("restarts_max")
            if rmode not in (None, ""):
                if rmode not in RESTART_MODES:
                    raise JobError(f"restarts_mode must be one of {list(RESTART_MODES)}")
                argv += ["--restarts-mode", str(rmode)]
                if rmode == "off" and rmax not in (None, ""):
                    raise JobError("restarts_max is meaningless when restarts_mode is off")
                if rmode in ("ipop", "bipop"):
                    # Default 2 when the UI leaves max blank — mirrors the CLI default.
                    argv += ["--restarts-max",
                             self._int(2 if rmax in (None, "") else rmax,
                                       0, RESTARTS_MAX_CAP, "restarts_max")]
            elif rmax not in (None, ""):
                raise JobError("restarts_max requires restarts_mode (ipop|bipop|off)")
            argv = [*argv, *brief, *seed, *size_exception]
            argv += self._backend_argv(a)
            return argv, True
        if kind == "campaign":
            f = a.get("families", "")
            fams = (",".join(str(x) for x in f) if isinstance(f, (list, tuple)) else str(f)).replace(" ", "") or "all"
            if not FAMILIES.match(fams):
                raise JobError("families: comma-separated names or groups (letters, digits, _)")
            tier = a.get("tier", "dry-run")
            if tier not in TIERS:
                raise JobError(f"tier must be one of {sorted(TIERS)}")
            if not brief:
                raise JobError("campaign needs a brief")
            return ["campaign", *brief, "--families", fams, "--tier", tier, *size_exception], tier != "dry-run"
        if kind == "export-step":
            return ["export-step", "--run", self._run_id(a.get("run")),
                    "--top", self._int(a.get("top", 3), 1, 10, "top")], False
        if kind == "verify":
            # G-1: re-solve this run's top designs at verify fidelity; GPU (one-GPU lock via launch()).
            # WP7: ``designs`` (hashes, string or list) / ``designs_file`` (CSV) select designs
            # explicitly, exactly like cli.py's mutually exclusive --top/--designs/--designs-file.
            # The CLI's argparse refuses any combination, so the GUI refuses it too rather than
            # inventing a precedence; omitting ``top`` keeps the CLI's own 5-design default.
            run_dir = self._run_id(a.get("run"))
            has_designs = "designs" in a and a.get("designs") not in (None, "")
            has_file = "designs_file" in a and a.get("designs_file") not in (None, "")
            has_top = a.get("top") not in (None, "")
            if has_designs and has_file:
                raise JobError("verify: give either designs or designs_file, not both")
            if (has_designs or has_file) and has_top:
                raise JobError("verify: top cannot be combined with designs/designs_file")
            if has_designs:
                return ["verify", "--run", run_dir,
                        "--designs", ",".join(self._design_hashes(a.get("designs"))), *brief], True
            if has_file:
                return ["verify", "--run", run_dir,
                        "--designs-file", self._designs_file(a.get("designs_file")), *brief], True
            return ["verify", "--run", run_dir,
                    "--top", self._int(a.get("top", 5), 1, 25, "top"), *brief], True
        if kind == "report":
            return ["report", self._run_id(a.get("run"))], False
        if kind == "overview-snapshot":
            # Overview phase 4: a CPU-only frozen snapshot (spec builder + report_day). Deliberately
            # NOT a GPU kind: it reads runs/ and writes runs/analysis, so it may launch while a solve
            # holds the GPU lock. The entry script owns the two child steps.
            from . import data_overview_snapshot as OSN
            raw_days = a.get("days")
            try:
                days = 14.0 if raw_days in (None, "") else float(raw_days)
            except (TypeError, ValueError):
                raise JobError("days must be a number") from None
            if not 1 <= days <= 365:
                raise JobError("days must be between 1 and 365")
            return OSN.snapshot_argv(days), False
        if kind == "research-snapshot":
            # M1 research snapshot: read-only over committed evidence + runs/, writes only
            # runs/analysis/research_<date>_<id8>/. Deliberately NOT a GPU kind (no solver, no lock).
            from . import data_research as RS
            try:
                return RS.research_argv(a), False
            except RS.ResearchArgError as exc:
                raise JobError(str(exc)) from None
        if kind == "hw-screen":
            # P5: a CPU-only deterministic woofer/cabinet/XO/placement screen. The system data
            # layer owns the whole validation (repo-contained spec, 16-hex saved asset, real driver
            # stems, bounded integer knobs, beat_cpu only); this branch only forwards its argv.
            from . import data_hw_new as HWN
            try:
                return HWN.screen_argv(self.root, a, system_root=self.system_root), False
            except HWN.ScreenArgError as exc:
                raise JobError(str(exc)) from None
        if kind == "hw-installed-build":
            # CPU geometry preparation for one reviewed installed draft (slice E). Routed
            # before the generic hw- entry below: its bridge is gui_installed_job.py, not
            # the legacy hw-solve reference bridge. The plan layer re-validates the review.
            from . import data_installed_plan as PLAN
            try:
                return PLAN.installed_build_argv(self.root, self.runs, a)
            except ValueError as exc:
                raise JobError(str(exc)) from None
        if kind == "installed-bem":
            # The one deliberate GPU solve. The name deliberately avoids the hw- prefix (the
            # legacy hw-solve CPU reference job is untouched); authorization, review-digest
            # and approval-once checks live in the plan layer so preview == launch. A busy
            # GPU refuses here — a BEM request is never silently queued.
            busy = self.gpu_busy()
            if busy:
                raise JobError(busy + " — the reviewed draft is kept; retry when the GPU is free")
            from . import data_installed_plan as PLAN
            try:
                return PLAN.installed_bem_argv(self.root, self.runs, a)
            except ValueError as exc:
                raise JobError(str(exc)) from None
        if kind in ("hw-stage", "hw-validate", "hw-solve"):
            # P6: Boundary Lab actions (CPU only). The system data layer owns the whole validation
            # (allow-listed mesh, mesh-own groups, bounded translation, safe experiment id, preset
            # enum, and the gate-D solve refusal); this branch only forwards its argv.
            from . import data_hw_stage as HWS
            try:
                if kind == "hw-stage":
                    return HWS.stage_argv(self.root, self.system_root, a), False
                if kind == "hw-validate":
                    return HWS.validate_argv(self.root, self.system_root, a), False
                return HWS.solve_argv(self.root, self.system_root, a), False
            except HWS.StageArgError as exc:
                raise JobError(str(exc)) from None
        raise JobError(f"unknown job kind: {kind!r}")

    # ------------------------------------------------------------------ lifecycle

    def gpu_busy(self) -> str | None:
        from hornlab_search.search.gpulock import _lock_path, _pid_alive, _read_lock
        lk = _read_lock(_lock_path(self.runs))
        if lk and lk.get("pid") and _pid_alive(int(lk["pid"])):
            return (f'GPU busy: {lk.get("user", "?")} running "{lk.get("command", "?")}" '
                    f'(pid {lk["pid"]}) since {lk.get("start_time", "?")}')
        return None

    @staticmethod
    def _is_resume_search(kind: str, args: dict) -> bool:
        """Only a search resume may wait in the GPU queue; every fresh launch keeps the hard refusal."""
        resume = (args or {}).get("resume")
        return kind == "search" and resume not in (None, "", False, True)

    @staticmethod
    def _is_hw(kind: str) -> bool:
        return str(kind).startswith("hw-")

    def _hw_busy(self, kind: str) -> str | None:
        """The refusal for a second system job / a live CPU lane holder, or ``None``.

        System jobs are CPU work: one at a time from this GUI, and never beside a live holder of
        ``runs/.cpu.lane.lock`` (read with ``data._lane_lock``; the holder is never touched).  The
        lane check is read-only, so a stale lock (dead pid) does not block a launch.
        """
        if not self._is_hw(kind):
            return None
        if any(self._is_hw(j.kind) and j.status == "running" for j in self.jobs.values()):
            return "a system job started from this GUI is still running"
        lock = D._lane_lock(self.runs, "cpu")
        if lock and lock.get("alive"):
            holder = str(lock.get("user") or lock.get("command") or "unknown holder")
            if lock.get("pid") is not None:
                holder = f"{holder}, pid {lock['pid']}"
            return f"CPU lane busy ({holder})"
        return None

    def launch(self, kind: str, args: dict) -> Job:
        argv, gpu = self.build_argv(kind, args)
        busy_hw = self._hw_busy(kind)
        if busy_hw:
            raise JobError(busy_hw)
        with self._lock:
            if gpu:
                # Strict FIFO: a continuation already waiting has first claim on the GPU even when
                # the lock looks free (the pump may simply not have ticked yet), so a fresh launch
                # must never jump it and a later resume joins the queue behind it.
                if any(j.status == "queued" for j in self.jobs.values()):
                    if not self._is_resume_search(kind, args):
                        raise JobError("a queued continuation is waiting — it starts when the GPU is free")
                    job = self._new_job(kind, argv, gpu, status="queued")
                    self.jobs[job.id] = job
                    self._save_meta(job)                   # started = enqueue time; no log yet
                    self._ensure_pump_locked()
                    return job
                busy = ("a GPU job started from this GUI is still running"
                        if any(j.gpu and j.status == "running" for j in self.jobs.values())
                        else self.gpu_busy())
                if busy:
                    if not self._is_resume_search(kind, args):
                        raise JobError(busy)
                    job = self._new_job(kind, argv, gpu, status="queued")
                    self.jobs[job.id] = job
                    self._save_meta(job)                   # started = enqueue time; no log yet
                    self._ensure_pump_locked()
                    return job
            job = self._new_job(kind, argv, gpu)
            self.jobs[job.id] = job
            self._start_locked(job)
            return job

    def _new_job(self, kind: str, argv: list[str], gpu: bool, status: str = "running") -> Job:
        self.dir.mkdir(parents=True, exist_ok=True)
        jid = _dt.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]
        return Job(jid, kind, argv, self.dir / f"{jid}.log", gpu, status=status,
                   entry=self._entry_for(kind, argv))

    def _entry_for(self, kind: str, argv: list[str]) -> str | None:
        """The repo-relative entry script for a kind: every ``hw-*`` system job uses the same
        bridge (``tools/system/gui_system_job.py``); every other kind keeps the config-derived
        geometry bridge behaviour unchanged."""
        if kind in ("hw-installed-build", "installed-bem"):
            # Before the hw- prefix: these run the installed worker, never the legacy bridge.
            return "tools/system/gui_installed_job.py"
        if str(kind).startswith("hw-"):
            return HW_ENTRY
        if kind == "overview-snapshot":
            return SNAPSHOT_ENTRY
        if kind == "research-snapshot":
            return RESEARCH_ENTRY
        if kind == "field-backfill":
            return "hornlab_search/gui/field_backfill.py"
        return self._bridge_entry(argv)

    def preview(self, kind: str, args: dict) -> dict:
        """The exact command and GPU class a launch would use, through the same validation.

        ``server.py``'s ``/api/preview`` must call this (or ``command_line`` with ``Job.entry``)
        for ``hw-*`` kinds; a preview that prints ``hornlab-search`` while the job runs
        ``python tools/system/gui_system_job.py`` would be a lie.
        """
        argv, gpu = self.build_argv(kind, args)
        entry = self._entry_for(kind, argv)
        return {"command": command_line(argv, entry), "entry": entry, "gpu": gpu,
                "argv": argv}

    def _boot(self, job: Job) -> list[str]:
        """Interpreter + entry point for one job: its bridge geometry CLI when the config needs a
        process-local rows adapter, else the stock CLI boot string."""
        if job.entry:
            return [sys.executable, str(self.root / job.entry)]
        return [sys.executable, "-c", CLI_BOOT]

    def _start_locked(self, job: Job) -> None:
        """Spawn one job (the caller holds ``_lock``). A Popen failure is recorded, never raised: the
        pump path must survive it and move on to the next queued job."""
        fh = None
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            fh = job.log.open("w", encoding="utf-8")
            env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
            if job.kind == "installed-bem":
                # The installed session owns the actual GPU lock inside the child: refuse on
                # contention and never inherit another lane's lock-owner identity.
                env.pop("HORNLAB_GPU_LOCK_OWNER", None)
                env["HORNLAB_GPU_LOCK"] = "refuse"
            kw = {"cwd": str(self.root), "stdout": fh, "stderr": subprocess.STDOUT, "stdin": subprocess.DEVNULL,
                  "env": env}
            if os.name == "nt":
                kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            else:
                kw["start_new_session"] = True
            proc = subprocess.Popen([*self._boot(job), *job.argv], **kw)
        except (OSError, subprocess.SubprocessError):
            if fh is not None:
                try:
                    fh.close()
                except OSError:
                    pass
            job.status, job.ended = "failed", _now()
            self._save_meta(job)
            return
        job.status, job.started, job.proc = "running", _now(), proc
        self._save_meta(job)
        threading.Thread(target=self._wait, args=(job, fh), daemon=True).start()

    def _wait(self, job: Job, fh) -> None:
        rc = job.proc.wait()
        try:
            fh.close()
        except OSError:
            pass
        with self._lock:
            job.returncode, job.ended = rc, _now()
            if job.status == "running":
                job.status = "done" if rc == 0 else "failed"
            self._save_meta(job)
            self._pump_locked()                            # the GPU is free: start the next queued job now

    # ------------------------------------------------------------------ queue

    def pump(self) -> Job | None:
        """Deterministic trigger for the same check the lazy thread runs (tests call this)."""
        with self._lock:
            return self._pump_locked()

    def _pump_locked(self) -> Job | None:
        if any(j.gpu and j.status == "running" for j in self.jobs.values()):
            return None
        if self.gpu_busy():
            return None
        job = next((j for j in self.jobs.values() if j.status == "queued"), None)   # dict = insertion order
        if job is None:
            return None
        self._start_locked(job)
        return job

    def _ensure_pump_locked(self) -> None:
        if self._pump_thread is None or not self._pump_thread.is_alive():
            self._pump_thread = threading.Thread(target=self._pump_loop, daemon=True)
            self._pump_thread.start()

    def _pump_loop(self) -> None:
        while True:
            time.sleep(self.QUEUE_POLL_S)
            with self._lock:
                if not any(j.status == "queued" for j in self.jobs.values()):
                    self._pump_thread = None
                    return
                try:
                    self._pump_locked()
                except Exception:  # noqa: BLE001 - never let the pump thread die while work is queued
                    pass

    def queue_position(self, job: Job) -> int:
        with self._lock:
            return self._position_locked(job)

    def _position_locked(self, job: Job) -> int:
        if job.status != "queued":
            return 0
        n = 0
        for j in self.jobs.values():
            if j.status == "queued":
                n += 1
                if j is job:
                    return n
        return 0

    def view(self, jid: str, tail: int = 40) -> dict:
        with self._lock:
            job = self.jobs.get(jid)
            if job is None:
                raise KeyError(jid)
            return {**job.view(tail), "queue_position": self._position_locked(job)}

    def _save_meta(self, job: Job) -> None:
        try:
            (self.dir / f"{job.id}.json").write_text(json.dumps(
                {k: v for k, v in job.view(0).items() if k != "log_tail"}), encoding="utf-8")
        except OSError:
            pass

    def cancel(self, jid: str, only_queued: bool = False) -> Job:
        with self._lock:
            job = self.jobs.get(jid)
            if job is None:
                raise JobError(f"unknown job {jid!r}")
            if only_queued and job.status != "queued":
                # The UI's queued card/list is poll-driven: the job may have auto-started between
                # the poll and the click. A queued-only cancel must never kill a running job.
                raise JobError("this request already started — use its Stop control")
            if job.kind == "installed-bem" and job.status == "running":
                # Excluded from generic cancellation by design (handoff §7.7): killing here would
                # kill shared workers and trigger gpu-clean against a live solve. The workspace
                # offers "Stop watching"; the solve continues to its receipt.
                raise JobError("installed BEM solves cannot be cancelled from Jobs — "
                               "use Stop watching in the installed workspace; the solve continues")
            if job.status == "queued":
                job.status, job.ended = "cancelled", _now()
                self._save_meta(job)
                return job                                  # it never started: no kill, no gpu-clean
            if job.status != "running" or job.proc is None:
                return job
            job.status = "cancelled"
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(job.proc.pid), "/T", "/F"], capture_output=True)
            else:
                try:
                    os.killpg(job.proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            if job.gpu:
                try:
                    job.proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    pass
                self.run_cli(["gpu-clean"], timeout=120)   # same cleanup the CLI uses; lock holder is now dead
            return job

    def stop_external(self) -> dict:
        """Owner 2026-10-25: kill the run that holds the GPU lock even when this GUI did not start
        it. The lock file is this repo's own (pid + command recorded by whoever is using our GPU),
        so the kill targets exactly that recorded pid (+ its child tree) and then a gpu-clean pass
        -- never an arbitrary pid. Refuses when a GUI-started GPU job is running: that is the Stop
        control's path (cancel), and the two paths must never race."""
        running = [j for j in self.jobs.values() if j.gpu and j.status == "running"]
        if running:
            raise JobError("a GPU job started from this GUI is running — use its Stop control instead")
        from hornlab_search.search.gpulock import _lock_path, _pid_alive, _read_lock
        lk = _read_lock(_lock_path(self.runs))
        if not (lk and lk.get("pid") and _pid_alive(int(lk["pid"]))):
            return {"ok": False, "error": "no live GPU lock to stop"}
        pid = int(lk["pid"])
        if pid == os.getpid():
            raise JobError("refusing to kill this GUI's own process")
        cmd = lk.get("command", "?")
        self._kill_tree(pid)
        rc, out = self.run_cli(["gpu-clean"], timeout=120)   # the holder is dead; same cleanup cancel() uses
        return {"ok": True, "killed": pid, "command": cmd, "gpu_clean_rc": rc, "gpu_clean_tail": out[-200:]}

    def _kill_tree(self, pid: int) -> None:
        """Kill one pid + its child tree (the GPU-lock holder and the Julia children it spawned). A
        method of its own so tests can monkeypatch the kill and assert on the pid, never really
        killing anything. POSIX: SIGTERM to the recorded pid (its own children are not in a known
        process group, so the tree kill is best-effort there; the Windows path is the exact one)."""
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    def list(self) -> list[dict]:
        with self._lock:
            return [{**j.view(12), "queue_position": self._position_locked(j)}
                    for j in sorted(self.jobs.values(), key=lambda j: j.id, reverse=True)]

    def run_cli(self, argv: list[str], timeout: int = 120) -> tuple[int, str]:
        """A short, synchronous CLI call (families, gpu-clean); returns (exit code, combined output)."""
        p = subprocess.run([sys.executable, "-c", CLI_BOOT, *argv], cwd=str(self.root), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        return p.returncode, (p.stdout or "") + (p.stderr or "")
