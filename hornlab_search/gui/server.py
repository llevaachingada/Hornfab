"""Local web GUI server: ``hornlab-search gui`` (or ``python -m hornlab_search.gui``).

Python stdlib only. Binds 127.0.0.1. Serves ``static/`` and a JSON API over the run folders
(``data.py``) and an allow-listed CLI launcher (``jobs.py``). It never solves in-process.

Safety: the Host header must name this server (blocks DNS rebinding), and every POST must be
``application/json`` (a cross-site form cannot send that without a CORS preflight, which we never grant).
"""
from __future__ import annotations

import argparse
import json
import logging
import mimetypes
import os
import sqlite3
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import parse_qs, quote, unquote, urlparse

from . import data as D
from . import data_verify as DV
from .jobs import JobError, JobManager

STATIC = Path(__file__).with_name("static")
MAX_BODY = 64 * 1024
DEFAULT_PORT = 8765

_LOG = logging.getLogger(__name__)


def _q_int(q: dict, key: str, default: int) -> int:
    raw = (q.get(key) or [None])[0]
    if raw in (None, ""):
        return default
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be an integer") from exc


def _q_str(q: dict, key: str, default: str) -> str:
    raw = (q.get(key) or [None])[0]
    return default if raw in (None, "") else str(raw)


def _q_list(q: dict, key: str) -> list[str]:
    out: list[str] = []
    for item in q.get(key) or []:
        for part in str(item).split(","):
            part = part.strip()
            if part:
                out.append(part)
    return out


def _q_bool(q: dict, key: str, default: bool | None = None):
    raw = (q.get(key) or [None])[0]
    if raw in (None, ""):
        return default
    value = str(raw).strip().lower()
    if value in ("1", "true", "yes", "on"):
        return True
    if value in ("0", "false", "no", "off"):
        return False
    raise ValueError(f"{key} must be a boolean")


#: How long the search box reuses the lists it filters. Long enough that typing never walks runs/ per key.
JUMP_HOLD_S = 20.0


class App:
    def __init__(self, root: Path, runs: Path | None = None, analysis_dir: Path | None = None,
                 study_service=None, study_jobs=None, study_runs=None, study_launcher=None,
                 study_roots=(), system_store: Path | None = None):
        self._inflight: dict = {}                       # single-flight GETs (see get())
        self._inflight_lock = threading.Lock()
        self._jump_held: dict = {}                      # search box: kind -> (when, list), see _jump()
        self._jump_lock = threading.Lock()
        self.root = root.resolve()
        # Horn + woofer system store (read-only #/hw views); the system package's isolated
        # store lives beside the repo's runs/, never inside it.
        self.system_store = (Path(system_store) if system_store is not None
                             else self.root / "system_runs").resolve()
        self.runs = (runs or self.root / "runs").resolve()
        self.analysis_dir = (Path(analysis_dir) if analysis_dir is not None
                             else self.runs / "analysis").resolve()
        self.jobs = JobManager(self.root, self.runs, system_root=self.system_store)
        self._live_view = None
        # Horn Explorer: load the published snapshot in the background so the first Explorer visit
        # does not pay the load while competing with other startup requests. Read-only; a missing
        # snapshot is simply skipped (the page shows its own "build it" state).
        def _warm_explorer(root=self.root):
            # The live index does not depend on a published generation: start it first so a
            # checkout with live rows but no sealed snapshot still has a live view.
            try:
                from ..explorer import live as _EXLIVE
                # Live index: one detached indexer process (below normal priority) keeps the
                # derived database fresh; this process only reads it and materialises one view
                # per revision.
                if "PYTEST_CURRENT_TEST" not in os.environ:
                    _EXLIVE.spawn_indexer(root)
                self._live_view = _EXLIVE.LiveView(root).start()
                self._live_view.refresh()
            except Exception:  # noqa: BLE001 - warming is an optimisation, never a startup failure
                pass
            try:
                from ..explorer import query as _EXQ
                _EXQ.load_snapshot(root)
                # the launchpad's first draft otherwise imports the generator stack (scipy) under load
                from ..explorer import launchpad as _EXL  # noqa: F401
                from .. import config as _cfg  # noqa: F401
                from ..design import generators as _gen, space as _space  # noqa: F401
                from ..search import campaign_size_policy as _sp  # noqa: F401
            except Exception:  # noqa: BLE001 - warming is an optimisation, never a startup failure
                pass
        threading.Thread(target=_warm_explorer, name="explorer-warm", daemon=True).start()
        self._study_service = study_service
        self._study_jobs = study_jobs
        self._study_runs = study_runs
        self._study_launcher = study_launcher
        self._extra_study_roots = tuple(Path(p) for p in study_roots)
        self._study_index_obj = None
        self._study_processes = {}
        self._study_bridge_lock = threading.Lock()
        self._study_jobs_by_root = {}
        self._study_runs_by_root = {}
        self._study_runs_lock = threading.Lock()
        self._study_solve_jobs_by_root = {}
        self._study_solve_jobs_lock = threading.Lock()
        from .field_bridge import FieldBridge
        self.fields = FieldBridge(self.root, self.runs)

    def _studies(self):
        if self._study_service is None:
            from hornlab_search.studies.service import StudyService
            self._study_service = StudyService(self.runs / "studies")
        return self._study_service

    def _study_index(self):
        if self._study_index_obj is None:
            from .study_index import StudyIndex
            # Tests and embedders may inject a service whose root is not runs/studies.
            primary = (self._studies().store.root if self._study_service is not None
                       else self.runs / "studies")
            self._study_index_obj = StudyIndex(
                self.root, primary_root=primary,
                extra_roots=self._extra_study_roots)
        return self._study_index_obj

    def _explorer_view(self, pinned: str | None):
        """The Explorer snapshot a request reads: the pinned generation exactly (404 when it is gone), else the live
        index when it is ready, else the published one. A setup is prepared from the same view its page came from."""
        from ..explorer import query as EX
        if pinned is None and self._live_view is not None:
            snap = self._live_view.current()[0]
            if snap is not None:
                return snap
        return EX.load_snapshot(self.root, generation=pinned)

    def _study_href(self, study_id: str) -> str | None:
        """The page of the study that proposed a run's designs; None when no registry here holds it."""
        try:
            root, _service, _study = self._study_index().resolve(study_id)
        except Exception:  # noqa: BLE001 - a link is extra; a missing or damaged registry must not hide the run
            return None
        return f"#/bayes/study/{study_id}/overview?root={root['id']}"

    def _annotate_night_studies(self, payload):
        """Name the study a running queue step prepares or runs, so Status can link to it.

        A night step carries its study root in ``--root``; the study index already knows that
        root's label. Only open steps are resolved, and only when one exists, so an idle poll
        pays nothing. Any failure leaves the payload untouched: status must never fail here.
        """
        import re

        if not isinstance(payload, dict):
            return payload
        queues = payload.get("queues")
        if not isinstance(queues, list):
            return payload
        steps = [q["open_step"] for q in queues
                 if isinstance(q, dict) and isinstance(q.get("open_step"), dict)]
        if not steps:
            return payload
        for step in steps:
            match = re.search(r"--root[=\s]+\"?([^\s\"]+)", str(step.get("command") or ""))
            if not match:
                continue
            # Trailing separators only: a leading "/" makes a POSIX root absolute.
            label = match.group(1).replace("\\", "/").rstrip("/")
            # Read the named registry directly (read-only SQLite).  The previous path built a
            # StudyService, whose store constructor runs directory creation + migrations on a
            # GET; the monitor never mutates.
            try:
                from . import study_monitor as SM
                rows = SM.studies_at_path(self._study_index(), self.root / label)
            except Exception:  # noqa: BLE001 - unknown/broken root: leave the step unlinked
                continue
            root_id = self._study_index().root_id_for(self.root / label)
            step["study_root"] = root_id
            if len(rows) == 1:
                study = rows[0]
                step["study_id"] = study.get("id")
                step["study_label"] = study.get("name") or study.get("question") or study.get("id")
            else:
                # More than one study in this registry: do not pick the newest as a proxy for
                # the exact job.  Link the registry with an explicit warning instead.
                step["study_label"] = f"{len(rows)} studies in registry"
                step["study_link_note"] = "exact study not recorded in the queue step"
        return payload

    def _study_run_bridge(self, service=None):
        service = service or self._studies()
        root = service.store.root.resolve()
        if root == self._studies().store.root.resolve() and self._study_runs is not None:
            return self._study_runs
        with self._study_runs_lock:
            bridge = self._study_runs_by_root.get(root)
            if bridge is None:
                from .study_jobs import StudyRunBridge
                def launch(package, _service=service):
                    from hornlab_search.studies.production import launch_study
                    return launch_study(package, root=self.root, study_root=_service.store.root)
                bridge = StudyRunBridge(service, launcher=self._study_launcher or launch)
                self._study_runs_by_root[root] = bridge
            return bridge

    def _is_primary(self, service) -> bool:
        try:
            return service.store.root.resolve() == self._studies().store.root.resolve()
        except Exception:  # noqa: BLE001
            return False

    def _study_cpu_bridge(self, service=None, *, reconcile=False):
        # The GUI polls panels concurrently; initialize/reconcile exactly once before
        # any request may submit a fresh job into the same registry.
        service = service or self._studies()
        root = service.store.root.resolve()
        if self._is_primary(service) and self._study_jobs is not None:
            return self._study_jobs
        with self._study_bridge_lock:
            return self._create_study_cpu_bridge(service, reconcile=reconcile)

    def _create_study_cpu_bridge(self, service, *, reconcile=False):
        root = service.store.root.resolve()
        existing = self._study_jobs_by_root.get(root)
        if existing is not None:
            if reconcile and not getattr(existing, "_gui_reconciled", False):
                for study in service.list_studies(limit=1000):
                    existing.reconcile_after_restart(study["id"], limit=50)
                setattr(existing, "_gui_reconciled", True)
            return existing
        from .study_jobs import StudyCpuJobs
        def prerequisite(sid, kind, rev, package):
            return service.get_study(sid)["revision"] == rev
        def valid(sid, jid, identity):
            meta = service.get_artifact_metadata(sid, identity.get("kind", ""))
            job = service.get_cpu_job(sid, jid)
            return (meta.get("status") == "available" and meta.get("sha256") == identity.get("sha256")
                    and job["revision"] == meta.get("revision"))
        def dispatch(kind, sid, jid):
            import subprocess
            from hornlab_search.studies.production import study_interpreter
            folder = service.store.root / "workers" / jid
            folder.mkdir(parents=True, exist_ok=True)
            log_path = folder / "worker.log"
            argv = [str(study_interpreter(self.root)), "-m", "hornlab_search.studies.cli", kind,
                    "--root", str(service.store.root), "--study", sid, "--key", jid,
                    "--expected-revision", str(service.get_cpu_job(sid, jid)["revision"])]
            with log_path.open("ab") as output:
                process = subprocess.Popen(argv, cwd=self.root, stdout=output, stderr=subprocess.STDOUT,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self._study_processes[jid] = process
            def finish():
                code = process.wait()
                self._study_processes.pop(jid, None)
                if service.get_cpu_job(sid, jid)["status"] != "running":
                    return
                artifact_kind = {"analyze": "analysis", "diagnose": "diagnostics"}.get(kind, "proposal")
                meta = service.get_artifact_metadata(sid, artifact_kind)
                if code == 0 and (meta.get("status") != "available"
                                  or meta.get("revision") != service.get_cpu_job(sid, jid)["revision"]):
                    code = 6
                self._study_jobs_by_root[root].finish(
                    sid, jid, exit_code=code,
                    artifact_identity={"kind": artifact_kind, "sha256": meta.get("sha256")})
            threading.Thread(target=finish, daemon=True).start()
            return {"pid": process.pid, "log": str(log_path)}
        bridge = StudyCpuJobs(service, dispatcher=dispatch,
                              prerequisite=prerequisite, artifact_validator=valid)
        self._study_jobs_by_root[root] = bridge
        # A prior server's PID cannot establish ownership in this process. Preserve
        # ambiguous jobs durably and require reconciliation; never launch them again.
        # A read-only view of a night-arm registry must not mutate its jobs, so discovery
        # reconciles only when this process is about to own/submit work (or is the primary).
        if reconcile or self._is_primary(service):
            for study in service.list_studies(limit=1000):
                bridge.reconcile_after_restart(study["id"], limit=50)
            setattr(bridge, "_gui_reconciled", True)
        return bridge

    def _study_solve_jobs(self, service=None):
        """One durable ``solve_design`` job bridge per study registry root."""
        service = service or self._studies()
        root = service.store.root.resolve()
        with self._study_solve_jobs_lock:
            bridge = self._study_solve_jobs_by_root.get(root)
            if bridge is None:
                from .study_jobs import StudySolveDesignJobs
                bridge = StudySolveDesignJobs(service, runs_root=self.runs, root=self.root)
                self._study_solve_jobs_by_root[root] = bridge
            return bridge

    def _cancel_study_job(self, service, study_id: str, body: dict):
        """Route a cancel to the ledger that owns ``job_id`` -- never guess.

        A ``kind`` hint (``solve_design`` or an analyze/propose/diagnose kind), when the
        client sends one, is authoritative.  The pre-existing client body carries only
        ``{job_id, idempotency_key}``, so without a hint the durable solve ledger is
        consulted first: a ``solve_design`` job lives only there, which makes it
        unambiguous.  Everything else stays a CPU job and keeps its registry ownership
        validation and its confirmed queued/running child terminate.  An id present in
        both ledgers is refused as a conflict rather than resolved by guesswork.
        """
        from .study_jobs import KINDS, SOLVE_DESIGN_KIND, StudyJobError
        if not isinstance(body, dict):
            raise StudyJobError("invalid_input", "invalid cancel request fields", 400)
        job_id = body.get("job_id")
        hint = body.get("kind")
        if hint is not None and (not isinstance(hint, str)
                                 or (hint != SOLVE_DESIGN_KIND and hint not in KINDS)):
            raise StudyJobError("invalid_input", "unknown job kind in cancel request", 400)
        solve = self._study_solve_jobs(service)
        cancel_body = {"job_id": job_id, "idempotency_key": body.get("idempotency_key")}
        if hint == SOLVE_DESIGN_KIND:
            # Ledger-only: the verify child owns the GPU lane and is never signalled.
            return solve.cancel(study_id, cancel_body)
        if hint in KINDS:
            return self._cancel_cpu_job(service, study_id, job_id, body)
        if solve.owns_job(study_id, job_id):
            if self._cpu_job_exists(service, study_id, job_id):
                raise StudyJobError(
                    "conflict", "job id is both a solve and a CPU job; refuse to guess", 409)
            return solve.cancel(study_id, cancel_body)
        return self._cancel_cpu_job(service, study_id, job_id, body)

    def _cancel_cpu_job(self, service, study_id: str, job_id, body: dict):
        # The registry validates ownership before our tracked child is touched.
        result = self._study_cpu_bridge(service, reconcile=True).cancel(study_id, {
            "job_id": job_id, "idempotency_key": body.get("idempotency_key")})
        process = self._study_processes.get(job_id)
        if process is not None and process.poll() is None:
            process.terminate()
        return result

    @staticmethod
    def _cpu_job_exists(service, study_id: str, job_id) -> bool:
        from hornlab_search.studies.schema import NotFound
        try:
            service.get_cpu_job(study_id, job_id)
            return True
        except NotFound:
            return False

    # GET routes return (status, json-able) ; raise FileNotFoundError / ValueError for 404 / 400
    def get(self, path: str, q: dict) -> object:
        """Single-flight wrapper: identical concurrent GETs share ONE computation.

        Measured 2026-11-18: a cold start with the browser reloading (or several tabs) ran the
        same multi-second run/campaign/leader scans once PER request, all fighting over the GIL
        -- ~53 s per call instead of ~9 s, and the page sat on "Loading…". Followers now wait for
        the leader's result (or its exception) instead of recomputing."""
        key = (path, tuple(sorted((k, tuple(v)) for k, v in (q or {}).items())))
        with self._inflight_lock:
            slot = self._inflight.get(key)
            leader = slot is None
            if leader:
                slot = self._inflight[key] = {"ev": threading.Event(), "res": None, "err": None}
        if not leader:
            slot["ev"].wait(300)
            if slot["err"] is not None:
                raise slot["err"]
            if slot["ev"].is_set():
                return slot["res"]
        try:
            slot["res"] = self._get_uncoalesced(path, q)
            return slot["res"]
        except BaseException as exc:  # noqa: BLE001 - re-raised to the leader, shared with followers
            slot["err"] = exc
            raise
        finally:
            slot["ev"].set()
            with self._inflight_lock:
                if self._inflight.get(key) is slot:
                    del self._inflight[key]

    def _held(self, kind, load):
        """``load()``'s answer, kept ``JUMP_HOLD_S``: the search boxes ask for these lists on every keystroke."""
        def read():
            with self._jump_lock:                        # one loader at a time: keystrokes wait, not pile up
                was = self._jump_held.get(kind)
                if was is None or time.monotonic() - was[0] > JUMP_HOLD_S:
                    was = self._jump_held[kind] = (time.monotonic(), load())
                return was[1]
        return read

    def _favorites(self) -> list:
        from . import favorites as FAV
        reg = FAV.load_favorites(self.root)
        if reg.get("error"):
            raise ValueError(reg["error"])
        return reg["favorites"]

    def _speaker_horns(self, q: dict) -> dict:
        """The horns a speaker can be built on, from the same index the Explorer page reads (read-only)."""
        from . import data_hw_horns as HORNS
        snap = self._explorer_view(_q_str(q, "gen", "") or None)
        names = lambda ids: D.run_labels(self.runs, ids)  # noqa: E731
        if (horn := _q_str(q, "horn", "")):
            return HORNS.one_horn(snap, horn, run_names=names)
        return HORNS.horns(snap, _q_str(q, "q", ""), favorites=self._held("favorite", self._favorites),
                           runs=self._held("run", lambda: D.list_runs(self.runs)), run_names=names)

    def _jump(self, text: str) -> dict:
        """One search over runs, horn codes, favorites, speakers, campaigns and typologies (read-only)."""
        from ..explorer import query as EX
        from . import data_jump as J
        from . import data_speakers as SPK

        def index():
            live = self._live_view.current()[0] if self._live_view is not None else None
            return (live, "") if live is not None else (
                (snap := EX.load_snapshot(self.root)), f"&gen={quote(str(snap.generation))}")

        def horn_page(key, pin):
            return f"#/explorer?horn={quote(key, safe='')}{pin}"

        def find_horns(prefix, limit):
            snap, pin = index()
            rows, total = EX.find_designs(snap, prefix, limit)
            return [{**r, "href": horn_page(r["key"], pin)} for r in rows], total

        def favorite_link(fav):
            """The starred horn itself: its run's best design is often a different one."""
            runs = [str(r.get("run_dir") or "") for r in (fav.get("runs") or {}).values() if isinstance(r, dict)]
            try:
                snap, pin = index()
                for run in runs:
                    if (key := f"{run}/designs/{fav.get('design_hash')}") in snap.by_key:
                        return horn_page(key, pin), None
            except (OSError, ValueError):
                pass                                    # no Explorer index: the run page still opens
            for run in runs:
                rid = "~".join(run.split("/")[1:])
                if rid and D._direct_run_path(self.runs, rid) is not None:
                    return f"#/run/{rid}", None
            return None, "run not on this computer"

        return J.jump(text, {
            "favorite": self._held("favorite", self._favorites),
            "run": self._held("run", lambda: D.list_runs(self.runs)),
            "speaker": self._held("speaker", lambda: SPK.speakers(self.root, runs_root=self.runs).get("speakers") or []),
            "campaign": self._held("campaign", lambda: D.list_campaigns(self.runs)),
            "typology": self._held("typology", lambda: D.typology_names(self.root)),
        }, find_horns=find_horns, favorite_link=favorite_link, run_names=lambda ids: D.run_labels(self.runs, ids))

    def _get_uncoalesced(self, path: str, q: dict) -> object:
        parts = [unquote(p) for p in path.strip("/").split("/")[1:]]      # drop "api"
        head = parts[0] if parts else ""
        if head == "acoustic-fields":
            if parts == ["acoustic-fields", "catalog"]:
                return self.fields.list(_q_str(q,"design","") or None)
            if len(parts) == 3:
                return self.fields.request(parts[1], parts[2], q)
            raise FileNotFoundError(path)
        if head == "explorer":
            # Horn Explorer (read-only snapshot under runs/explorer; no solver import, no job).
            # A `gen` query parameter pins EVERY route to one published generation; there is no
            # silent fallback to CURRENT when that generation is gone (404 instead). Without a pin
            # the page reads the live index when it has a ready view, else the published generation.
            from ..explorer import query as EX
            from ..explorer import live as EXLIVE
            pinned = _q_str(q, "gen", "") or None
            if parts == ["explorer", "live"]:
                if not EXLIVE.available(self.root):
                    return {"available": False, "reason": "no live index yet",
                            "indexer_running": False}
                try:
                    idx = EXLIVE.LiveIndex(self.root).open(writable=False)
                except (sqlite3.Error, EXLIVE.LiveIndexError) as exc:
                    # A crashed or half-written database must degrade to the published
                    # generation, not blank the page: report it and let the indexer rebuild.
                    return {"available": False, "reason": f"live index unreadable: {exc}",
                            "indexer_running": False}
                try:
                    st = idx.status(since_revision=_q_int(q, "since", -1) if _q_str(q, "since", "") else None)
                finally:
                    idx.close()
                st["available"] = True
                st["view_revision"] = self._live_view.current()[1] if self._live_view else None
                st["view_error"] = self._live_view.error() if self._live_view else None
                return st
            if parts[:2] == ["explorer", "di"]:
                # Design Intelligence: read-only diagnosis/evidence/lineage under the same pin.
                # It always needs a published generation (a live row has no sealed cohort).
                from ..design_intelligence import http as DIH
                return DIH.get(self.root, EX.load_snapshot(self.root, generation=pinned), parts[2:], q)
            snap = self._explorer_view(pinned)
            if parts == ["explorer", "meta"]:
                return EX.meta(snap)
            if parts == ["explorer", "query"]:
                return EX.run_query(snap, q)
            if parts == ["explorer", "curves"]:
                out = EX.curves(snap, q)
                names = D.run_labels(self.runs, set(out["run_ids"].values()))
                return {**out, "runs": {f: names[r] for f, r in out["run_ids"].items() if r in names}}
            if parts == ["explorer", "obs"]:
                det = EX.observation_detail(snap, _q_str(q, "key", ""),
                                            resolve=lambda rid: D._direct_run_path(self.runs, rid) is not None)
                from ..explorer import launchpad as LP
                det["lineage"] = LP.lineage(self.root, snap, det["observation"]["key"])
                rid = det["links"].get("run_id")
                det["run"] = D.run_labels(self.runs, [rid]).get(rid) if rid else None
                return det
            if parts == ["explorer", "manifest"]:
                return EX.manifest(snap, q)
            if parts == ["explorer", "proposals"]:
                return EX.proposals(snap, q)
            if parts == ["explorer", "mesh"]:      # stored surface only, decimated for a quick preview
                dd, tier_dir, h = EX.mesh_locator(snap, self.root, _q_str(q, "key", ""))
                cap = _q_int(q, "tris", EX.MESH_PREVIEW_TRIS)      # cards ask for fewer
                return D.mesh_surface_at(dd, tier_dir, h, max_tris=min(max(cap, 500), EX.MESH_PREVIEW_TRIS))
            raise FileNotFoundError(path)
        if head == "status":
            return self._annotate_night_studies(D.status(self.root, self.runs))
        if head == "lanes":
            return D.lane_status(self.runs)
        if head == "overview" and len(parts) == 1:
            from . import data_overview as OV
            days = _q_int(q, "days", 14)
            if not 1 <= days <= 365:
                raise ValueError("days must be between 1 and 365")
            return OV.overview(self.root, self.runs, days=days,
                               show_legacy=bool(_q_bool(q, "legacy", False)))
        if head == "research" and len(parts) == 2 and parts[1] == "snapshots":
            from . import data_research as RS
            return {"snapshots": RS.snapshots(self.runs)}
        if head == "overview" and len(parts) == 2 and parts[1] == "snapshots":
            from . import data_overview_snapshot as OSN
            return {"snapshots": OSN.snapshots(self.root, self.runs)}
        if head == "overview" and len(parts) == 2 and parts[1] == "findings":
            # Phase 2 findings: computed from the SAME phase-1 overview payload; the engine reads
            # run ndjson only for the budget curve and an existing walls.json (read-only). Phase 3.3
            # software health joins the same list so one tab ranks every recommendation.
            from . import data_overview as OV, data_overview_findings as F, data_overview_state as ST
            from . import data_overview_health as H
            days = _q_int(q, "days", 14)
            if not 1 <= days <= 365:
                raise ValueError("days must be between 1 and 365")
            ov = OV.overview(self.root, self.runs, days=days,
                             show_legacy=bool(_q_bool(q, "legacy", False)))
            fs = F.findings(ov, self.runs) + H.health_findings(ov, self.root, self.runs)
            fs.sort(key=F.sort_key)
            fs = ST.merge_state(fs, ST.load_state(self.runs))
            return {"findings": fs, "counts": {s: sum(1 for f in fs if f["severity"] == s)
                                               for s in F.SEVERITIES},
                    "generated_utc": ov["generated_utc"]}
        if head == "overview" and len(parts) == 2 and parts[1] == "health":
            from . import data_overview as OV, data_overview_health as H
            days = _q_int(q, "days", 14)
            if not 1 <= days <= 365:
                raise ValueError("days must be between 1 and 365")
            ov = OV.overview(self.root, self.runs, days=days,
                             show_legacy=bool(_q_bool(q, "legacy", False)))
            return {"findings": H.health_findings(ov, self.root, self.runs),
                    "generated_utc": ov["generated_utc"]}
        if head == "overview" and len(parts) == 2 and parts[1] == "registry":
            from . import data_overview_registry as RG
            return RG.load_project_registry(self.root)
        if head == "overview" and len(parts) == 2 and parts[1] == "params":
            from . import data_overview_params as PR
            days = _q_int(q, "days", 14)
            if not 1 <= days <= 365:
                raise ValueError("days must be between 1 and 365")
            return PR.params(self.root, self.runs, days=days,
                             show_legacy=bool(_q_bool(q, "legacy", False)))
        if head == "studies":
            from .data_studies import build_study_view, study_summaries
            from . import study_monitor as SM
            index = self._study_index()
            if parts == ["studies", "monitor"]:
                # Read-only census/monitor: direct mode=ro SQLite reads, no StudyService and no
                # job bridge.  The legacy list below keeps its 1..50 contract for old consumers.
                return SM.collect(
                    index,
                    limit=_q_int(q, "limit", SM.DEFAULT_PAGE),
                    cursor=_q_int(q, "cursor", 0),
                    force=bool(_q_bool(q, "refresh", False)),
                )
            if len(parts) == 3 and parts[2] == "monitor":
                return SM.detail(index, parts[1], root_id=(q.get("root") or [None])[0])
            if len(parts) == 1:
                return {"studies": study_summaries(index.list_studies(limit=50)),
                        "roots": [{"id": item["id"], "label": item["label"]}
                                  for item in index.roots()]}
            root_id = (q.get("root") or [None])[0]
            item, service, study = index.resolve(parts[1], root_id)
            study = {**study, "root": item["id"], "root_label": item["label"]}
            if len(parts) >= 3 and parts[2] == "observations":
                # Read-only observation -> persisted physical-artifact bridge. GET only: these
                # handlers never touch the CPU/solve/verify job bridges (see study_designs.py).
                from . import study_designs as SD
                if len(parts) == 3:
                    return SD.observations(
                        index, parts[1], root_id=root_id, runs_root=self.runs,
                        page=_q_int(q, "page", 1),
                        page_size=_q_int(q, "page_size", 25),
                        sort=_q_str(q, "sort", "best_j"),
                        q=_q_str(q, "q", "") or None,
                        state=_q_list(q, "state") or None,
                        verified=_q_bool(q, "verified"),
                        new_incumbent=_q_bool(q, "new_incumbent"),
                        pareto=_q_bool(q, "pareto"),
                        nondominated=_q_bool(q, "nondominated"),
                        include_predicted=bool(_q_bool(q, "include_predicted", False)))
                if len(parts) == 4:
                    return SD.observation_detail(index, parts[1], parts[3],
                                                 root_id=root_id, runs_root=self.runs)
                if len(parts) == 5 and parts[4] in ("geometry", "acoustics", "balloon"):
                    tier = _q_str(q, "tier", "screen")
                    handler = {"geometry": SD.geometry, "acoustics": SD.acoustics,
                               "balloon": SD.balloon}[parts[4]]
                    return handler(index, parts[1], parts[3], root_id=root_id,
                                   runs_root=self.runs, tier=tier)
                raise FileNotFoundError(path)
            if len(parts) == 2:
                return study
            if len(parts) == 3 and parts[2] == "jobs":
                self._study_cpu_bridge(service, reconcile=self._is_primary(service))
                return {"jobs": service.list_cpu_jobs(parts[1], limit=50)}
            if len(parts) == 4 and parts[2] == "artifacts":
                return service.artifact_view(parts[1], parts[3])
            if len(parts) == 3 and parts[2] == "export":
                # B8: the same read-only export record the CLI `study export` writes.
                return service.export_study(parts[1])
            if len(parts) == 3:
                self._study_cpu_bridge(service, reconcile=self._is_primary(service))
                artifact = None
                if parts[2] == "overview":
                    artifact = {"status": "partial", "revision": study["revision"],
                                "data": {"spec": study["spec"], "readiness": service.readiness(parts[1])},
                                "provenance": {"spec_hash": study["spec_hash"]}}
                elif parts[2] in {"data", "explain", "propose", "execute", "decide"}:
                    kind = {"data": "snapshot", "explain": "analysis", "propose": "proposal",
                            "execute": "results", "decide": "decision"}[parts[2]]
                    meta = service.get_artifact_metadata(parts[1], kind)
                    fallback_reason = None
                    if parts[2] == "execute" and meta.get("status") == "missing":
                        # No run results yet: show the prepared run package (S10 QA finding).
                        package_meta = service.get_artifact_metadata(parts[1], "package")
                        if package_meta.get("status") == "available":
                            meta = package_meta
                            fallback_reason = ("No run results are recorded; showing the prepared run "
                                               "package (not launched).")
                    if parts[2] == "decide" and meta.get("status") == "missing":
                        from .data_studies import decision_panel_artifact
                        recorded = decision_panel_artifact(study, service.export_study(parts[1]))
                        if recorded is not None:
                            from .data_studies import workflow_panel
                            return workflow_panel(service, study, parts[2], recorded, root=self.root,
                                                  runs_root=self.runs, launcher_available=True)
                    if meta.get("status") == "available":
                        raw = service.store.read_artifact(meta["sha256"])
                        if len(raw) > 128_000:
                            artifact = {"status": "partial", "revision": study["revision"],
                                        "data": {}, "provenance": {"sha256": meta["sha256"]},
                                        "reasons": ["Artifact exceeds the bounded panel size."]}
                        else:
                            try:
                                content = json.loads(raw)
                            except (UnicodeDecodeError, json.JSONDecodeError):
                                content = None
                            # Real artifacts hold >50 ids/configs; show a bounded, explicitly
                            # truncated preview instead of failing the whole panel (S10 QA).
                            from .data_studies import bounded_preview
                            preview, truncated = bounded_preview(content if isinstance(content, dict) else {})
                            reasons = ["Artifact semantics and dependencies are not yet validated."]
                            if fallback_reason:
                                reasons.insert(0, fallback_reason)
                            if truncated:
                                reasons.append(f"Display preview: {truncated} long list(s)/mapping(s) were "
                                               "shortened to the bounded panel size; the stored artifact is unchanged.")
                            artifact = {"status": "unknown", "revision": study["revision"],
                                        "data": preview if isinstance(preview, dict) else {},
                                        "provenance": {"sha256": meta["sha256"]},
                                        "reasons": reasons}
                    elif meta.get("status") in {"stale", "unavailable"}:
                        artifact = {"status": "stale" if meta["status"] == "stale" else "failed",
                                    "revision": study["revision"], "data": {},
                                    "provenance": {"sha256": meta.get("sha256")},
                                    "reasons": [meta.get("reason", "Artifact is not available.")]}
                from .data_studies import workflow_panel
                return workflow_panel(service, study, parts[2], artifact, root=self.root,
                                      runs_root=self.runs, launcher_available=True)
        if head == "comparisons":
            from .data_bo import load_comparison_specs
            if len(parts) == 1:
                return {"comparisons": [{"name": item["name"], "label": item["label"]}
                                        for item in load_comparison_specs(self.root)]}
            if len(parts) == 2 and D.ANALYSIS_SET_ID.match(parts[1]):
                from .data_bo import method_board_view
                match = next((item for item in load_comparison_specs(self.root)
                              if item["name"] == parts[1]), None)
                if match is None:
                    raise FileNotFoundError(parts[1])
                def service_for(path):
                    return self._study_index().service_for_path(path)
                return method_board_view(match["spec"], root=self.root, runs_root=self.runs,
                                         service_for=service_for)
        if head == "runs":
            if len(parts) == 2 and parts[1] == "unified":
                # Stage 2 read-only union: ordinary runs + unmirrored studies, exact package join.
                from . import run_union as RU
                return RU.annotate(D.list_runs(self.runs), self.runs, self._study_index(),
                                   study_limit=_q_int(q, "study_limit", 200))
            return D.list_runs(self.runs)
        if head == "boundary-lab":
            from . import boundary_lab as BL
            return BL.state(self.runs)
        if head == "favorites":
            from . import favorites as FAV
            return FAV.load_favorites(self.root)
        if head == "jump":
            return self._jump(_q_str(q, "q", ""))
        if head == "analysis" and len(parts) == 1:
            return D.analysis_sets(self.analysis_dir)
        if head == "analysis" and len(parts) == 2:
            return D.analysis_report(self.analysis_dir, parts[1])
        if head == "elites":
            return D.elites_catalog(self.runs, self.root)
        if head == "run" and len(parts) == 2:
            detail = D.run_detail(self.runs, parts[1], root=self.root)
            if study := detail["summary"].get("study_id"):
                detail["summary"]["study_href"] = self._study_href(study)
            return detail
        if head == "run" and len(parts) == 3 and parts[2] == "designs":
            from . import favorites as FAV
            from .data_run_designs import run_designs
            return run_designs(D._resolve_run(self.runs, parts[1]), limit=_q_int(q, "limit", 8),
                               keep=FAV.load_favorites(self.root)["by_hash"])
        if head == "run" and len(parts) == 4 and parts[2] == "horn":
            # One design as its own run sees it (place, score terms, limits); works before any index holds it.
            from . import data_horn as DH
            return DH.horn_in_run(D._resolve_run(self.runs, parts[1]), parts[1], parts[3],
                                  tier=_q_str(q, "tier", "") or "screen")
        if head == "horn" and len(parts) == 3 and parts[2] == "follow-ups":
            from . import data_horn as DH
            return {"follow_ups": DH.follow_ups(self.root, self.runs, parts[1])}
        if head == "campaigns":
            return D.list_campaigns(self.runs)
        if head == "campaign" and len(parts) == 2:
            return D.campaign_detail(self.runs, parts[1])
        if head == "mesh" and len(parts) == 3:
            tier = (q.get("tier") or ["screen"])[0]
            density = (q.get("density") or ["0"])[0].lower() not in ("", "0", "false", "no")
            raw_f = (q.get("f") or [""])[0]
            try:
                freq_hz = float(raw_f) if raw_f else None
            except ValueError:
                freq_hz = None
            if freq_hz is not None and not (1.0 <= freq_hz <= 100000.0):
                freq_hz = None
            return D.mesh_surface(self.runs, parts[1], parts[2], tier=tier,
                                  density=density, freq_hz=freq_hz)
        if head == "preview-shape" and len(parts) == 2:
            return D.preview_shape(self.root, parts[1], q)
        if head == "balloon" and len(parts) == 2:
            return D.balloon_designs(self.runs, parts[1])
        if head == "balloon" and len(parts) == 3:
            tier = (q.get("tier") or ["screen"])[0]
            return D.balloon(self.runs, parts[1], parts[2], tier=tier)
        if head == "briefs":
            return D.list_briefs(self.root)
        if head == "evolution" and len(parts) == 2:
            return D.evolution(self.runs, parts[1])
        if head == "evolution" and len(parts) == 3 and parts[2] == "frames3d":
            return D.evolution_frames3d(self.runs, parts[1])
        if head == "umap" and len(parts) == 2:
            method = (q.get("method") or ["auto"])[0]
            return D.run_umap_cloud(self.runs, parts[1], method=method, root=self.root)
        if head == "archive" and len(parts) == 2:
            return D.run_archive(self.runs, parts[1])
        if head == "typologies":
            return D.typologies(self.root, self.runs, defer=True)
        if head == "leaders":
            return D.leaders(self.runs)
        if head == "configs":
            # Request path: never materialize a seed here. Names answer at once with
            # seed_check "checking" while ONE child process fills the cache; ?retry=1 starts a
            # new check after a crashed one. Top-level state: GET /api/seed-check.
            return D.list_configs(self.root, defer=True,
                                  retry=_q_bool(q, "retry", False) is True)
        if head == "seed-check":
            return D.seed_check_status()
        if head == "budget-hint":
            return self._budget_hint(q)
        if head == "catalog":
            return D.catalog(self.root)
        if head == "families":
            argv = ["families"]
            b = (q.get("brief") or [""])[0]
            if b:
                match = [x for x in D.list_briefs(self.root) if x["name"] == b]
                if not match:
                    raise ValueError(f"unknown brief {b!r}")
                argv += ["--brief", match[0]["path"]]
            rc, text = self.jobs.run_cli(argv)
            return {"returncode": rc, "text": text}
        if head == "jobs":
            return self.jobs.list()
        if head == "job" and len(parts) == 2:
            try:
                return self.jobs.view(parts[1], 200)
            except KeyError:
                raise FileNotFoundError(parts[1]) from None
        if head == "compare":
            return self._compare((q.get("a") or [""])[0], (q.get("b") or [""])[0])
        if head == "verify" and len(parts) == 2:
            return DV.verify_report(self.runs, parts[1], root=self.root)
        if head == "design" and len(parts) == 3:
            tier = (q.get("tier") or ["screen"])[0]
            return DV.design_payload(self.runs, parts[1], parts[2], tier)
        if head == "hw":
            return self._hw(parts[1:], q)
        raise FileNotFoundError(path)

    def _hw(self, parts: list[str], q: dict) -> object:
        """Horn + woofer system views (G0): read-only, no solver, no Boundary Lab import."""
        from . import data_hw as HW
        sub = parts[0] if parts else ""
        if sub == "cases" and len(parts) == 1:
            return HW.hw_cases(self.root, self.system_store)
        if sub == "readiness" and len(parts) == 1:
            return HW.hw_readiness(self.root, self.system_store)
        if sub == "case" and len(parts) == 3:
            return HW.hw_case(self.root, self.system_store, f"{parts[1]}/{parts[2]}")
        if sub == "basis" and len(parts) == 3:
            domain = (q.get("domain") or [""])[0]
            return HW.hw_basis(self.root, self.system_store, f"{parts[1]}/{parts[2]}", domain)
        if sub == "screens" and len(parts) == 1:
            from . import data_hw_screen as SW
            return SW.hw_screens(self.root, self.system_store)
        if sub == "screen" and len(parts) == 2:
            from . import data_hw_screen as SW
            return SW.hw_screen(self.root, self.system_store, parts[1])
        if sub == "mesh" and len(parts) == 3:
            part = (q.get("part") or ["box"])[0]
            return HW.hw_mesh(self.root, self.system_store, f"{parts[1]}/{parts[2]}", part)
        if sub == "compare" and len(parts) == 1:
            from . import data_hw_compare as CMP
            return CMP.hw_compare(self.root, self.system_store,
                                  (q.get("a") or [""])[0], (q.get("b") or [""])[0])
        if sub == "compare-matrix" and len(parts) == 1:
            from . import data_hw_compare as CMP
            # Accept both ?keys=a,b and repeated ?keys=a&keys=b.
            keys = [k for v in (q.get("keys") or []) for k in str(v).split(",") if k]
            return CMP.hw_compare_matrix(self.root, self.system_store, keys)
        if sub == "assets" and len(parts) == 1:
            from . import data_hw_new as NEW
            raw = (q.get("limit") or ["40"])[0]
            try:
                limit = max(10, min(200, int(raw)))
            except (TypeError, ValueError):
                raise ValueError(f"limit must be an int, got {raw!r}") from None
            return NEW.hw_assets(self.root, self.system_store, limit=limit)
        if sub == "horns" and len(parts) == 1:
            return self._speaker_horns(q)
        if sub in ("quick", "quick-options") and len(parts) == 1:
            from . import data_hw_quick as QUICK
            view = lambda: self._explorer_view(_q_str(q, "gen", "") or None)  # noqa: E731
            return QUICK.hw_quick(self.root, q, view) if sub == "quick" else QUICK.hw_quick_options(self.root, view)
        if sub == "drivers" and len(parts) == 1:
            from . import data_hw_new as NEW
            return NEW.hw_drivers(self.root, self.system_store)
        if sub == "spec-defaults" and len(parts) == 1:
            from . import data_hw_new as NEW
            return NEW.hw_spec_defaults(self.root)
        if sub == "specs" and len(parts) == 1:
            from . import data_hw_new as NEW
            return NEW.hw_specs(self.root)
        if sub == "spec" and len(parts) == 1:
            from . import data_hw_new as NEW
            return NEW.load_spec(self.root, (q.get("path") or [""])[0])
        if sub == "overview" and len(parts) == 1:
            return HW.hw_overview(self.root, self.system_store)
        if sub == "installed-selection" and len(parts) == 1:
            from . import data_installed as INS
            return INS.installed_selection(self.root, q)
        if sub == "installed-case" and len(parts) == 1:
            from . import data_installed as INS
            return INS.installed_case(self.root, q)
        if sub == "installed-compare" and len(parts) == 1:
            from . import data_installed as INS
            return INS.installed_compare(self.root, q)
        if sub == "speakers" and len(parts) == 1:
            from . import data_speakers as SPK
            return SPK.speakers(self.root, runs_root=self.runs)
        if sub == "installed-library" and len(parts) == 1:
            from . import data_installed_library as LIB
            return LIB.installed_library(self.root, q, runs_root=self.runs)
        if sub == "installed-detail" and len(parts) == 1:
            from . import data_installed_library as LIB
            return LIB.installed_detail(self.root, q, runs_root=self.runs)
        if sub == "installed-geometry" and len(parts) == 1:
            from . import data_installed_geometry as GEO
            return GEO.installed_geometry(self.root, q, runs_root=self.runs)
        if sub == "installed-pairs" and len(parts) == 1:
            from . import data_installed_library as LIB
            return LIB.installed_pairs(self.root, q, runs_root=self.runs)
        if sub == "installed-pair" and len(parts) == 1:
            from . import data_installed_library as LIB
            return LIB.installed_pair_get(self.root, q, runs_root=self.runs)
        if sub == "installed-receipt" and len(parts) == 1:
            from . import data_installed_plan as PLAN
            return PLAN.installed_receipt(self.root, self.runs,
                                          str((q.get("review_id") or [""])[0]))
        if sub == "component-inventory" and len(parts) == 1:
            from . import data_installed_preview as PREV
            return PREV.component_inventory(self.root, q, runs_root=self.runs)
        if sub == "installed-previews" and len(parts) == 1:
            from . import data_installed_preview as PREV
            return PREV.installed_previews(self.root, q, runs_root=self.runs)
        if sub == "installed-preview" and len(parts) == 1:
            from . import data_installed_preview as PREV
            return PREV.installed_preview_get(self.root, q, runs_root=self.runs)
        if sub == "stage-options" and len(parts) == 1:
            from . import data_hw_stage as HWS
            return HWS.stage_options(self.root, self.system_store)
        if sub == "solve-presets" and len(parts) == 1:
            from . import data_hw_stage as HWS
            return HWS.solve_presets(self.root, self.system_store)
        if sub == "authorization" and len(parts) == 1:
            from . import data_hw_stage as HWS
            return HWS.authorization_state(self.root)
        if sub == "calibrations" and len(parts) == 1:
            # Store-scoped CalibrationRecord catalogue for the crossover workbench.  Admission is
            # decided by the contract's own validate_calibration against this case's response.
            from . import data_hw_calibration as CALG
            key = (q.get("case") or [""])[0]
            return CALG.hw_calibrations(self.root, self.system_store, key)
        if sub == "poses" and len(parts) == 1:
            # Resolved AssemblyPose files inside the store + the allow-listed meshes they fit.
            from . import data_hw_assembly as ASM
            return ASM.hw_poses(self.root, self.system_store)
        if sub == "plans" and len(parts) == 1:
            # StagePlanV1 packets: exact candidate identity and real staging capability.
            from . import data_hw_assembly as ASM
            return ASM.hw_stage_plans(self.root, self.system_store)
        if sub == "steps" and len(parts) == 1:
            # The workflow ladder for one case, every rung evidenced or explicitly missing.
            from . import data_hw_assembly as ASM
            return ASM.hw_case_steps(self.root, self.system_store, (q.get("case") or [""])[0])
        if sub == "studies" and len(parts) == 1:
            from . import data_hw_study as STD
            return STD.hw_studies(self.root, self.system_store)
        if sub == "study" and len(parts) == 1:
            from . import data_hw_study as STD
            pts = [p for v in (q.get("point") or []) for p in str(v).split(",") if p]
            return STD.hw_study_detail(self.root, self.system_store,
                                       (q.get("file") or [""])[0], points=pts)
        if sub == "study-compare" and len(parts) == 1:
            from . import data_hw_study as STD
            files = [f for v in (q.get("files") or []) for f in str(v).split(",") if f]
            return STD.hw_study_compare(self.root, self.system_store, files)
        if sub == "designs" and len(parts) == 1:
            # Design-first rows for the workspace home: plain names, actual band, blocker, next
            # action. Composes recorded artifacts only; no acoustics.
            from . import data_hw_design as DESIGN
            return DESIGN.hw_designs(self.root, self.system_store)
        if sub == "solve-request" and len(parts) == 1:
            # The exact request a locked solve would run: no solve, no authorization change.
            # Read-only: the same overlay `solve_argv`/the job writes, plus the identity and the
            # lane occupancy a reader needs to decide, so the locked state is actionable.
            from . import data_hw_stage as HWS
            from . import data as D
            preset = (q.get("preset") or [""])[0]
            case_key = (q.get("case") or [""])[0]
            overlay = HWS.solve_request(self.root, self.system_store, preset)
            case_dir = None
            manifest_sha = None
            if case_key:
                case_dir, _case_rel = HWS._resolve_case(Path(self.root), self.system_store, case_key)
                manifest = case_dir / "manifest.json"
                if manifest.is_file():
                    manifest_sha = HWS._file_sha256(manifest)
            frequencies = [float(f) for f in (overlay.get("frequencies_hz") or [])]
            ports = [str(p) for p in (overlay.get("excitation_port_ids") or [])]
            probes = overlay.get("probes") or []
            rows = {p["id"]: p for p in HWS.solve_presets(self.root, self.system_store)["presets"]}
            row = rows.get(preset) or {}
            return {
                "preset": preset,
                "case": case_key or None,
                "case_dir": None if case_dir is None else case_dir.name,
                "case_manifest_sha256": manifest_sha,
                "request": overlay,
                "frequencies_hz": frequencies,
                "frequency_count": len(frequencies),
                "excitation_port_ids": ports,
                "excitation_count": len(ports),
                "observations": [{"probe_id": p.get("id") or p.get("name"),
                                  "distance_m": p.get("distance_m")}
                                 for p in probes if isinstance(p, Mapping)],
                "estimate_text": row.get("estimate_text"),
                "recorded_runs": row.get("recorded_runs") or [],
                "frequencies_source": row.get("frequencies_source"),
                "authorization": HWS.authorization_state(self.root),
                "lanes": {
                    "gpu": self.jobs.gpu_busy(),
                    "cpu": D._lane_lock(self.runs, "cpu"),
                },
                "notes": [
                    "the request is the exact overlay a solve would post; nothing here starts one",
                    "the request file is written into the case directory by the job, never by the "
                    "server, and only when a solve is actually authorized and launched",
                ],
            }
        if sub == "request-builder" and len(parts) == 1:
            # Pure, read-only request construction with EXPLICIT frequencies / observations / mesh
            # level / sources. The backend reports coverage and missing support; it never authorizes
            # a solve or writes a request file. The GUI submit stays locked.
            from . import data_hw_stage as HWS

            def _floats(name: str) -> list[float] | None:
                raw = (q.get(name) or [""])[0]
                if raw in ("", None):
                    return None
                try:
                    return [float(v) for v in str(raw).split(",") if v.strip()]
                except ValueError:
                    raise ValueError(f"{name} must be a comma-separated list of numbers") from None

            def _num(name: str) -> float | None:
                raw = (q.get(name) or [""])[0]
                if raw in ("", None):
                    return None
                try:
                    return float(raw)
                except ValueError:
                    raise ValueError(f"{name} must be a number") from None

            def _strs(name: str) -> list[str] | None:
                raw = (q.get(name) or [""])[0]
                return [v.strip() for v in str(raw).split(",") if v.strip()] or None

            return HWS.build_request(
                self.root, self.system_store,
                mode=(q.get("mode") or [""])[0],
                frequencies_hz=_floats("frequencies"),
                band_hz=_floats("band"),
                sample_step_oct=_num("step"),
                exact_xo_hz=_num("xo"),
                observation_ids=_strs("observations"),
                reference=(q.get("reference") or [None])[0],
                mesh_level=(q.get("mesh_level") or [None])[0],
                source_ids=_strs("sources"),
                backend=(q.get("backend") or [None])[0],
                time_budget_s=_num("budget"),
            )
        raise FileNotFoundError("/".join(["hw", *parts]))

    def _budget_hint(self, q: dict) -> dict:
        """Hansen-grounded budget suggestion for Launch / Compose (``search/budget_heuristic``).

        Query: ``n_knobs`` (required unless ``config`` is a known configs path), optional
        ``restarts_mode`` / ``restarts_max``. ``config`` looks up ``n_knobs`` from ``list_configs``.
        """
        from hornlab_search.search.budget_heuristic import suggest_budget

        n_raw = (q.get("n_knobs") or [""])[0]
        cfg_path = (q.get("config") or [""])[0].strip()
        mode = (q.get("restarts_mode") or [""])[0]
        rmax_raw = (q.get("restarts_max") or ["2"])[0]
        n: int | None = None
        if n_raw not in ("", None):
            try:
                n = int(n_raw)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"n_knobs must be an int, got {n_raw!r}") from exc
        if n is None and cfg_path:
            # The n_knobs lookup needs no gate answer: defer keeps this request off the march.
            match = [c for c in D.list_configs(self.root, defer=True) if c.get("path") == cfg_path]
            if not match:
                raise ValueError(f"unknown config {cfg_path!r}")
            n = int(match[0].get("n_knobs") or 1)
        if n is None:
            raise ValueError("budget-hint needs n_knobs= or config=")
        try:
            rmax = int(rmax_raw) if rmax_raw not in ("", None) else 2
        except (TypeError, ValueError) as exc:
            raise ValueError(f"restarts_max must be an int, got {rmax_raw!r}") from exc
        out = suggest_budget(n, restarts_mode=mode or None, restarts_max=rmax)
        if cfg_path:
            out["config"] = cfg_path
        return out

    def _compare(self, a: str, b: str) -> dict:
        from hornlab_search.cli import _first_ok_metrics, compare_metrics
        out = {}
        dirs = {}
        ms = []
        for key, rid in (("a", a), ("b", b)):
            d = D._resolve_run(self.runs, rid)
            dirs[key] = d
            row, m = _first_ok_metrics(d)
            if m is None:
                return {"error": f"no solved row with metrics in {rid}"}
            ms.append(m)
            out[key] = D.design_curves(d, row["design_hash"])
        # C-2: the solve group each side belongs to + the keys that differ (never a silent mix).
        out["group_a"], out["group_b"], out["mixed_keys"] = D.solve_group_fingerprints(dirs["a"], dirs["b"])
        # J is only comparable inside one objective definition: state both versions and whether the
        # pair crosses them (the compare view renders the banner when this flag is true).
        out["objective_version_a"] = D.run_objective_version(dirs["a"])
        out["objective_version_b"] = D.run_objective_version(dirs["b"])
        out["versions_mixed"] = out["objective_version_a"] != out["objective_version_b"]
        try:
            out["rows"] = D.clean(compare_metrics(*ms))
        except ValueError as exc:
            return {"error": str(exc), **out}
        # P0 scoring truth: each side's own scored-target view (never overlaid; the compare
        # view shows both when the scored briefs differ). Additive; absent stays absent.
        out.update(D.compare_scoring_views(self.runs, a, b))
        return out

    def post(self, path: str, body: dict) -> object:
        parts = [unquote(p) for p in path.strip("/").split("/")][1:]
        head = parts[0] if parts else ""
        if head == "explorer" and parts[:2] == ["explorer", "di"]:
            # Design Intelligence is pure: plan/preview return JSON and write nothing.
            from ..design_intelligence import http as DIH
            return DIH.post(self.root, parts[2:], body or {})
        if head == "explorer" and parts == ["explorer", "bayes-study"]:
            # Create a Bayesian study DRAFT for a setup saved by the launchpad (registry write only;
            # data / proposals / solves stay behind the study pages' own gates).
            from ..explorer import launchpad as LP
            b = body or {}
            spec = LP.study_spec(self.root, str(b.get("saved") or ""), policy=str(b.get("policy") or "turbo"))
            spec["source"] = LP.study_data(self.root, str(b.get("saved") or ""))
            import hashlib as _hl
            # deterministic: the same saved setup + policy can never create two studies (double click)
            idem = str(b.get("idempotency_key") or "") or "explorer-" + _hl.sha256(
                json.dumps([spec["task"], spec["policy"]], sort_keys=True).encode()).hexdigest()[:32]
            created = self._studies().create_study(spec, idem, None)
            self._study_index().roots(force=True)
            return {**created, "href": f"#/bayes/study/{created['id']}/overview"}
        if head == "explorer" and len(parts) == 2 and parts[1] in ("draft", "save-draft"):
            # Horn Explorer launchpad: draft + CPU checks, or save the checked draft to
            # examples/explorer/ (never overwrites, never launches; launching is POST /api/jobs).
            from ..explorer import launchpad as LP
            b = body or {}
            snap = self._explorer_view(str(b.get("gen") or "") or None)      # the view the page was read from
            kw = {k: b[k] for k in ("range_frac", "sigma0", "budget", "bounds", "apply_size_policy", "goal", "policy",
                                    "brief_override")
                  if k in b}
            if parts[1] == "save-draft" and "draft_sha256" in b:
                kw["draft_sha256"] = b["draft_sha256"]
            fn = LP.save_draft if parts[1] == "save-draft" else LP.build_draft
            return fn(self.root, snap, str(b.get("key") or ""), **kw)
        if parts == ["boundary-lab", "send"]:
            from . import boundary_lab as BL
            return BL.send(self.runs, body or {})
        if parts == ["boundary-lab", "speaker"]:
            from . import boundary_lab as BL
            return BL.speaker(self.root, self.runs, body or {})
        if head == "favorites":
            # Owner star toggle (docs/favorites/FAVORITES.yaml, append-only; un-star = retire).
            # ValueError (already starred, empty note, unknown id) maps to 400.
            from . import favorites as FAV
            action = str((body or {}).get("action") or "")
            if action == "star":
                return FAV.star_run(self.root, self.runs, str(body.get("run_id") or ""),
                                    str(body.get("owner_note") or ""), body.get("title"),
                                    design_hash=str(body.get("design_hash") or "") or None)
            if action == "retire":
                return FAV.retire_favorite(self.root, str(body.get("id") or ""),
                                           str(body.get("note") or ""))
            raise ValueError("favorites action must be 'star' or 'retire'")
        if head == "overview" and len(parts) == 3 and parts[1] == "findings":
            # GUI-written finding state (owner decision O4: the one GUI-written state file).
            # set_status validates status/id and writes atomically; ValueError maps to 400.
            from . import data_overview_state as ST
            payload = body or {}
            state = ST.set_status(self.runs, parts[2], payload.get("status"),
                                  note=payload.get("note"), by="gui")
            return {"ok": True, "id": parts[2], "state": state}
        if head == "hw":
            # Horn + woofer endpoints: pure recompute plus the one GUI-written spec file
            # (examples/systems/user/). panel-fit/validate are pure; spec/save writes that file;
            # no solver and no Boundary Lab import happens here.
            from . import data_hw_screen as SW
            from . import data_hw_new as NEW
            if parts == ["hw", "fixed-asset"]:
                from ..system.fixed_preview import exact_row
                return exact_row(self.root, body)
            if parts == ["hw", "fixed-preview"]:
                from ..system.fixed_preview import web_preview
                return web_preview(self.root, body)
            if parts == ["hw", "archive-discovery"]:
                # Read-only archive discovery: deterministic cohort + bounded preview. No job,
                # no write, no solver; single-flight inside portfolio.archive_discovery.
                from ..system import portfolio as PF
                return PF.archive_discovery(self.root, body or {})
            if len(parts) == 2 and parts[1] == "panel-fit":
                return SW.panel_fit(body or {})
            if len(parts) == 3 and parts[1] == "spec" and parts[2] == "validate":
                payload = body or {}
                spec = payload.get("spec") if isinstance(payload, dict) and "spec" in payload else payload
                return NEW.validate_spec(spec or {})
            if len(parts) == 3 and parts[1] == "spec" and parts[2] == "save":
                payload = body or {}
                return NEW.save_spec(self.root, str(payload.get("name") or ""),
                                     payload.get("spec") or {}, replace=bool(payload.get("replace")))
            if len(parts) == 2 and parts[1] == "dsp-preview":
                from . import data_hw_dsp as DSP
                payload = dict(body or {})
                if not payload.get("calibration") and payload.get("calibration_id"):
                    # A selection travels as a record id; the server resolves it from the store and
                    # the preview still re-validates it.  No client-built record reaches the sum.
                    from . import data_hw_calibration as CALG
                    payload["calibration"] = CALG.resolve_record(
                        self.root, self.system_store, str(payload.get("case") or ""),
                        str(payload["calibration_id"]))
                return DSP.hw_dsp_preview(self.root, self.system_store,
                                          str(payload.get("case") or ""), payload)
            if len(parts) == 2 and parts[1] == "stage-preview":
                # The same single validated resolution a launch uses (preview == launch), plus how
                # the translation was decided.  May materialise a content-addressed pose file.
                from . import data_hw_stage as HWS
                return HWS.stage_preview(self.root, self.system_store, body or {})
            if parts == ["hw", "installed-pairs", "save"]:
                # Named comparison save: identity-bound slots, atomic replace, revision check.
                # Pure record write under <runs>/gui_installed/pairs — no solver, no job.
                from . import data_installed_library as LIB
                return LIB.installed_pair_save(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "installed-replay"]:
                # CPU-only DSP replay on a verified stored field; identity-bound, no solver/job.
                from . import data_installed_replay as REP
                return REP.installed_replay(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "installed-directivity"]:
                # Stored field + crossover -> H/V maps and the full sphere. CPU only, read-only.
                from . import data_installed_directivity as DIRV
                return DIRV.installed_directivity(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "installed-fit"]:
                # Bounded CPU fit search; returns a candidate for explicit Apply, never applies.
                from . import data_installed_replay as REP
                return REP.installed_fit(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "installed-plan"]:
                # Pure assembly review: resolve, identity, reuse candidates. No build/solve/dispatch.
                from . import data_installed_plan as PLAN
                return PLAN.installed_plan(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "assembly-preview"]:
                # CPU-only isolated-component preview; refused when no independent cabinet field
                # exists. Never dispatches a job, solver or GPU.
                from . import data_installed_preview as PREV
                return PREV.assembly_preview(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "assembly-fit"]:
                # Bounded CPU preview candidate search; returns a candidate, never applies it.
                from . import data_installed_preview as PREV
                return PREV.assembly_fit(self.root, body or {}, runs_root=self.runs)
            if parts == ["hw", "installed-previews", "save"]:
                from . import data_installed_preview as PREV
                return PREV.installed_preview_save(self.root, body or {}, runs_root=self.runs)
            raise FileNotFoundError(path)
        if head == "studies":
            from hornlab_search.studies.schema import StudyError
            root_id = body.pop("root", None) if isinstance(body, dict) else None
            if len(parts) == 1:
                service = self._studies()
                created = service.create_study(body.get("spec"), body.get("idempotency_key"),
                                                body.get("parent_id"))
                self._study_index().roots(force=True)
                return created
            _item, service, _study = self._study_index().resolve(parts[1], root_id)
            if len(parts) == 3 and parts[2] == "revise":
                return service.revise(parts[1], body.get("spec"), body.get("expected_revision"), body.get("idempotency_key"))
            if len(parts) == 3 and parts[2] in ("decide", "decision"):
                return service.decide(parts[1], body.get("expected_revision"), body.get("outcome"),
                                      body.get("rationale"), body.get("idempotency_key"))
            if len(parts) == 3 and parts[2] == "package":
                return self._study_run_bridge(service).prepare_package(parts[1], body)
            if len(parts) == 3 and parts[2] == "launch":
                return self._study_run_bridge(service).launch(parts[1], body)
            if len(parts) == 3 and parts[2] == "cancel":
                if isinstance(body, dict) and body.get("job_id"):
                    # Route by ledger ownership; solve_design is ledger-only (no kill).
                    return self._cancel_study_job(service, parts[1], body)
                return self._study_run_bridge(service).cancel(parts[1], body)
            if len(parts) == 3 and parts[2] == "jobs":
                if isinstance(body, dict) and body.get("kind") == "solve_design":
                    # GPU verify job: its own durable ledger, same GPU lane as the search.
                    return self._study_solve_jobs(service).submit(parts[1], body)
                return self._study_cpu_bridge(service, reconcile=True).submit(parts[1], body)
            if len(parts) == 3 and parts[2] == "queue":
                from .study_queue import queue_study
                return queue_study(service, parts[1], root=self.root, runs_root=self.runs, payload=body)
            if len(parts) == 3 and parts[2] == "child":
                from .study_child import create_child
                return create_child(service, parts[1], question=str(body.get("question") or ""),
                                    policy=body.get("policy"),
                                    idempotency_key=str(body.get("idempotency_key") or ""))
            raise StudyError("unsupported study operation")
        if head == "save-bounds":
            # Deliberately OUTSIDE the generic handler try: a malformed body raises ValueError
            # and reaches do_POST's 400 mapping, while an unknown config (FileNotFoundError)
            # reaches its 404 mapping. Rejections are a normal 200 {ok:false}.
            return D.save_bounds(self.root, body)
        try:
            if head == "brief":
                p = D.save_user_brief(self.root, str(body.get("name", "")), body.get("brief") or {})
                return {"ok": True, "path": p.relative_to(self.root).as_posix()}
            if head == "preview":                       # the exact command a launch would run (same validation)
                kind = str(body.get("kind", ""))
                args = body.get("args") or {}
                if kind.startswith("hw-") or kind == "installed-bem" or kind in ("overview-snapshot", "research-snapshot", "field-backfill"):
                    # These jobs run through a repo entry script, not the stock CLI; the preview
                    # must print the command that will really run (never a lie).
                    prev = self.jobs.preview(kind, args)
                    return {"command": prev["command"], "gpu": prev["gpu"], "entry": prev.get("entry"),
                            "gpu_busy": self.jobs.gpu_busy() if prev["gpu"] else None}
                argv, gpu = self.jobs.build_argv(kind, args)
                from .jobs import _quote
                return {"command": "hornlab-search " + " ".join(_quote(x) for x in argv), "gpu": gpu,
                        "gpu_busy": self.jobs.gpu_busy() if gpu else None}
            if head == "jobs":
                kind = str(body.get("kind", ""))
                args = body.get("args") or {}
                if kind in ("installed-bem", "hw-installed-build"):
                    # Re-check at the jobs route itself: a direct POST cannot bypass the
                    # reviewed digest, the standing authorization, or approval-once.
                    from . import data_installed_plan as PLAN
                    PLAN.validate_review(self.root, self.runs,
                                         str(args.get("review_id") or ""),
                                         solve=(kind == "installed-bem"))
                job = self.jobs.launch(kind, args)
                if kind in ("installed-bem", "hw-installed-build"):
                    from . import data_installed_plan as PLAN
                    PLAN.stamp_job(self.runs, str(args.get("review_id") or ""), job.id)
                    if kind == "installed-bem":
                        PLAN.stamp_approval(self.runs, str(args.get("review_id") or ""), job.id)
                return {"id": job.id, "status": job.status,
                        "position": self.jobs.queue_position(job)}
            if head == "job" and len(parts) == 3 and parts[2] == "cancel":
                return self.jobs.cancel(parts[1], only_queued=bool((body or {}).get("only_queued"))).view(40)
            if head == "gpu-clean":
                busy = self.jobs.gpu_busy()
                if busy:
                    return {"error": busy + " - gpu-clean refused (it would kill a running solve)"}
                rc, text = self.jobs.run_cli(["gpu-clean"])
                return {"ok": rc == 0, "text": text}
            if head == "stop-current":
                # Owner 2026-10-25: kill the externally-started run that holds OUR GPU lock (the
                # lock file records its pid + command); gui-started jobs route through cancel.
                return self.jobs.stop_external()
        except (JobError, ValueError) as exc:
            return {"error": str(exc)}
        except Exception as exc:  # noqa: BLE001 - e.g. a ConfigError from load_brief
            return {"error": f"{type(exc).__name__}: {exc}"}
        raise FileNotFoundError(path)


def make_handler(app: App, port: int):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "hornlab-gui"

        def log_message(self, fmt, *args):          # quiet; errors still go to stderr below
            pass

        def _send(self, code: int, body: bytes, ctype: str, cache: bool = False) -> None:
            try:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "max-age=60" if cache else "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
            except (ConnectionError, TimeoutError):
                # The browser closed the connection mid-response (tab reload / navigation / a
                # cancelled fetch): nothing left to answer, and not worth a traceback.
                self.close_connection = True

        def _json(self, code: int, obj) -> None:
            self._send(code, json.dumps(D.clean(obj), allow_nan=False).encode(), "application/json")

        def _host_ok(self) -> bool:
            if self.headers.get("Host", "") not in allowed_hosts:
                self._json(403, {"error": "bad Host header"})
                return False
            return True

        def do_GET(self):  # noqa: N802
            if not self._host_ok():
                return
            u = urlparse(self.path)
            try:
                if u.path == "/acoustic-field-view":
                    from .field_bridge import viewer_html
                    trace = _q_str(parse_qs(u.query), "trace", "")
                    return self._send(200, viewer_html(app.root, trace), "text/html; charset=utf-8")
                if u.path.startswith("/api/"):
                    if u.path.startswith("/api/acoustic-fields/") and self.headers.get("Sec-Fetch-Site") == "cross-site":
                        return self._json(403, {"error": "cross-site field request refused"})
                    return self._json(200, app.get(u.path, parse_qs(u.query)))
                if u.path.startswith("/runs/"):
                    return self._report(u.path)
                if u.path.startswith("/analysis/"):
                    return self._analysis_file(u.path)
                return self._static(u.path)
            except FileNotFoundError as exc:
                return self._json(404, {"error": f"not found: {exc}"})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except Exception as exc:  # noqa: BLE001
                from hornlab_search.studies.schema import StudyError
                from .study_jobs import StudyJobError
                if isinstance(exc, (StudyError, StudyJobError)):
                    return self._json(getattr(exc, "status_code", getattr(exc, "http_status", 400)), {"error": str(exc)})
                traceback.print_exc()
                return self._json(500, {"error": f"{type(exc).__name__}: {exc}"})

        def do_POST(self):  # noqa: N802
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                self.close_connection = True
                return self._json(413, {"error": "request too large"})
            raw = self.rfile.read(n) if n else b""       # always drain: replying early aborts the socket on Windows
            if not self._host_ok():
                return
            origin = self.headers.get("Origin")
            if origin:
                parsed = urlparse(origin)
                if (parsed.scheme != "http" or parsed.netloc not in allowed_hosts
                        or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
                    return self._json(403, {"error": "bad Origin header"})
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                return self._json(415, {"error": "POST must be application/json"})
            try:
                body = json.loads(raw or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("JSON object expected")
                return self._json(200, app.post(urlparse(self.path).path, body))
            except FileNotFoundError as exc:
                return self._json(404, {"error": f"not found: {exc}"})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except Exception as exc:  # noqa: BLE001
                from hornlab_search.studies.schema import StudyError
                from .study_jobs import StudyJobError
                if isinstance(exc, (StudyError, StudyJobError)):
                    return self._json(getattr(exc, "status_code", getattr(exc, "http_status", 400)), {"error": str(exc)})
                traceback.print_exc()
                return self._json(500, {"error": f"{type(exc).__name__}: {exc}"})

        def _static(self, path: str) -> None:
            rel = "index.html" if path in ("", "/") else path.lstrip("/")
            p = (STATIC / rel).resolve()
            if STATIC.resolve() not in p.parents or not p.is_file():
                raise FileNotFoundError(path)
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            if p.suffix == ".js":
                ctype = "text/javascript"
            self._send(200, p.read_bytes(), ctype + ("; charset=utf-8" if ctype.startswith("text") else ""))

        def _analysis_file(self, path: str) -> None:
            """Only these kinds of analysis files are served: <set>/<name> and
            <set>/<section>/<name>, where <name> ends in .png/.md/.json/.html. The set and
            section ids use D.ANALYSIS_SET_ID semantics and the file name uses
            D.ANALYSIS_FILE_NAME; the resolved base must stay inside app.analysis_dir (same
            guard pattern as analysis_report). No directory listing, no generic static handler."""
            parts = [unquote(x) for x in path.strip("/").split("/")]
            if len(parts) == 3:
                set_id, section_id, name = parts[1], None, parts[2]
            elif len(parts) == 4:
                set_id, section_id, name = parts[1], parts[2], parts[3]
            else:
                raise FileNotFoundError(path)
            if not D.ANALYSIS_SET_ID.match(set_id):
                raise FileNotFoundError(path)
            if section_id is not None and not D.ANALYSIS_SET_ID.match(section_id):
                raise FileNotFoundError(path)
            if not D.ANALYSIS_FILE_NAME.match(name):
                raise FileNotFoundError(path)
            if Path(name).suffix.lower() not in D.ANALYSIS_FILE_SUFFIXES:
                raise FileNotFoundError(path)
            base = app.analysis_dir / (set_id if set_id != "." else "")
            if section_id is not None:
                base = base / section_id
            try:
                root_res = app.analysis_dir.resolve()
                base_res = base.resolve()
            except OSError:
                raise FileNotFoundError(path) from None
            if base_res != root_res and root_res not in base_res.parents:
                raise FileNotFoundError(path)
            p = base / name
            if not p.is_file():
                raise FileNotFoundError(path)
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            self._send(200, p.read_bytes(), ctype)

        def _report(self, path: str) -> None:
            """Only three kinds of run files are served: runs/<id>/report.html,
            runs/<id>/step/<name>.step, and runs/<id>/cma[/restart_k]/<pycma-log>."""
            parts = [unquote(x) for x in path.strip("/").split("/")]
            if len(parts) < 3:
                raise FileNotFoundError(path)
            try:
                run_dir = D._resolve_run(app.runs, parts[1])   # nested runs included; id -> real dir only
            except (ValueError, FileNotFoundError):
                raise FileNotFoundError(path) from None
            if len(parts) == 3 and parts[2] == "report.html":
                p = run_dir / "report.html"
                if p.is_file():
                    return self._send(200, p.read_bytes(), "text/html; charset=utf-8")
            if len(parts) == 4 and parts[2] == "step" and D.STEP_NAME.match(parts[3]):
                p = run_dir / "step" / parts[3]
                if p.is_file():
                    body = p.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/step")
                    self.send_header("Content-Disposition", f'attachment; filename="{parts[3]}"')
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
            p = self._cma_log(parts, run_dir)
            if p is not None:
                body = p.read_bytes()                       # raw bytes, never parsed, never cached
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="{p.name}"')
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
                return
            raise FileNotFoundError(path)

        def _cma_log(self, parts: list[str], run_dir: Path) -> Path | None:
            """C-5: ``runs/<id>/cma/<name>`` and ``runs/<id>/cma/restart_k/<name>`` by strict
            pycma-log name. The name regexes forbid ``/`` and ``..``; the resolved-path check keeps
            every served file inside the run's own ``cma/`` tree (same guard style as ``_report_step``)."""
            if not (len(parts) in (4, 5) and parts[2] == "cma"):
                return None
            if len(parts) == 4:
                name, base = parts[3], run_dir / "cma"
            elif D.CMA_RESTART_DIR.match(parts[3]):
                name, base = parts[4], run_dir / "cma" / parts[3]
            else:
                return None
            if not D.CMA_LOG_NAME.match(name):
                return None
            p = (base / name).resolve()
            cma_root = (run_dir / "cma").resolve()
            return p if cma_root in p.parents and p.is_file() else None

    return Handler


def warm_in_background(app: App, delay_s: float = 1.0) -> threading.Timer:
    """Warm the run index off-thread so the owner's first Home load is not a 4 s wait.

    ``D.list_runs`` parses every run's ``search.ndjson`` and memoizes each summary in
    ``_RUN_SUMMARY_CACHE``; doing it once in the background turns that cost into a no-op for
    the first ``/api/runs`` request. ``list_configs`` is deliberately NOT warmed: it
    materializes every geometry and costs tens of seconds of CPU.
    """
    def _warm() -> None:
        # Only /api/runs: it is the multi-second computation Home's first paint waits on (now
        # disk-cache backed after its first run). Campaigns/leaders warm themselves on first
        # use (TTL-cached since) — warming them here serialized minutes of GIL-hogging parses
        # ahead of every other request, which read as a frozen GUI after every restart.
        for path in ("/api/runs",):
            try:
                app.get(path, {})
            except Exception:  # noqa: BLE001 - a warm-up must never crash the process
                _LOG.debug("warm-up of %s failed", path, exc_info=True)
        done.set()

    done = threading.Event()
    t = threading.Timer(delay_s, _warm)
    t.daemon = True
    t.warm_done = done          # serve() waits on this (bounded) before opening the browser
    t.start()
    return t


def serve(root: Path, port: int = DEFAULT_PORT, open_browser: bool = True, runs: Path | None = None,
          analysis_dir: Path | None = None, study_roots=(), system_store: Path | None = None) -> int:
    app = App(root, runs, analysis_dir, study_roots=study_roots, system_store=system_store)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app, port))
    url = f"http://127.0.0.1:{port}/"
    print(f"hornlab-search gui: {url}  (Ctrl-C to stop; local only)")
    from . import boundary_lab as BL
    BL.announce(app.runs, port)
    warm = warm_in_background(app)
    if open_browser:
        def _open() -> None:
            # Open the tab promptly (bounded grace for the common warm-cache case): holding the
            # browser for the full warm-up read as a dead GUI on a cold index.
            print("warming the run index (first start takes a few seconds)...", flush=True)
            warm.warm_done.wait(5)
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("gui stopped")
    finally:
        httpd.server_close()
        app.fields.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="hornlab-search gui")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="repository root")
    ap.add_argument("--runs", default=None,
                    help="run folder (default: <root>/runs); point this at the canonical runs when a worktree is used")
    ap.add_argument("--study-root", action="append", default=[], dest="study_roots",
                    help="extra study registry root (repeatable; e.g. a scratch pilot)")
    ap.add_argument("--analysis-dir", default=None,
                    help="folder the analysis reports render from (default: runs/analysis)")
    ap.add_argument("--system-store", default=None,
                    help="horn+woofer system store (default: $HORNLAB_SYSTEM_STORE, else <root>/system_runs)")
    a = ap.parse_args(argv)
    system_store = (Path(a.system_store) if a.system_store
                    else (os.environ.get("HORNLAB_SYSTEM_STORE") or None))
    return serve(Path(a.root), a.port, not a.no_browser,
                 runs=Path(a.runs) if a.runs else None,
                 analysis_dir=Path(a.analysis_dir) if a.analysis_dir else None,
                 study_roots=a.study_roots,
                 system_store=Path(system_store) if system_store else None)
