"""Bounded, read-only monitor projection for study registries.

The Studies page needs an accurate list and a trustworthy worker/package state without
constructing :class:`~hornlab_search.studies.service.StudyService` (whose store constructor
creates directories, runs migrations and opens WAL) and without the mutation-capable GUI job
bridges.  This module therefore reads each ``studies.sqlite3`` directly through a SQLite
``mode=ro`` connection with ``PRAGMA query_only=on``.

Side effects: SQLite may create or refresh the ``-shm``/``-wal`` sidecars of a WAL database
when a read-only reader attaches.  That is reader mechanics; the database file and the
content-addressed ``artifacts/`` bytes are never changed here.  Callers that need a stronger
guarantee (a fixture with no sidecars) should keep the registry in rollback-journal mode.

State is derived only from recorded evidence:

* ``packages.active``/``status`` for the durable package lifecycle,
* the attempt journal for call/refusal/failure/unknown counts,
* ``workers/<package>/process.json`` for a PID probe (PID only; no creation identity is
  recorded by the current writer, so a live PID is reported as *unconfirmed identity*),
* ``launches`` when the schema has it.

Nothing is inferred as complete, and no timestamp is invented: registry and worker-record
mtimes are reported as such, and ``last_activity_utc`` stays ``None`` with
``last_activity_source='unknown'`` because the current schema records no event timestamps.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MAX_PAGE = 200
DEFAULT_PAGE = 50

TERMINAL_STATUSES = frozenset({
    "pool_exhausted", "region_collapsed", "attempt_budget", "budget_exhausted_or_stale",
    "deadline", "cancelled", "interrupted", "infrastructure_failures", "model_unavailable",
    "stale", "stale_or_proposal_conflict", "complete", "failed", "unknown",
})

_STATE_ORDER = {
    "executing": 0, "stopping": 0,
    "preparing": 1, "queued": 2, "stale_running": 2, "running_unconfirmed": 2,
    "ready": 3, "draft": 3,
    "terminal": 4, "unknown": 5,
}


def _utc(ts: float | None) -> str | None:
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect_ro(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=3)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=on")
    conn.execute("PRAGMA busy_timeout=3000")
    return conn


def _tables(conn: sqlite3.Connection) -> set[str]:
    return {row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def _pid_state(pid) -> str:
    """Return alive/not_found/denied/unconfirmed without ever claiming completion.

    Reuses the Windows-safe probe used by the GPU lock (it never sends a signal).
    ``_pid_alive`` treats access-denied as "exists, not ours", so a denied probe is
    reported as unconfirmed rather than alive.
    """
    if type(pid) is not int or pid <= 0:
        return "unconfirmed"
    from hornlab_search.search.gpulock import _pid_alive
    try:
        return "alive" if _pid_alive(pid) else "not_found"
    except Exception:  # noqa: BLE001 - a probe failure is evidence of nothing
        return "unconfirmed"


def _worker(package_id: str | None, root: Path, probe) -> dict:
    out = {
        "state": "not_recorded", "pid": None, "identity": "pid_only",
        "creation_identity": None, "record_mtime_utc": None, "checked_utc": _now(),
    }
    if not package_id:
        return out
    path = root / "workers" / package_id / "process.json"
    try:
        stat = path.stat()
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return out
    pid = data.get("pid") if isinstance(data, dict) else None
    if type(pid) is int and callable(probe):
        state = probe(pid)
    else:
        state = _pid_state(pid)
    out.update({"pid": pid if type(pid) is int else None, "state": state,
                "record_mtime_utc": _utc(stat.st_mtime)})
    return out


def _spec_fields(spec: dict) -> dict:
    spec = spec if isinstance(spec, dict) else {}
    task = spec.get("task")
    if isinstance(task, dict):
        task_name = task.get("name")
        family = task.get("family")
    else:
        task_name, family = (task if isinstance(task, str) else None), None
    policy = spec.get("policy") if isinstance(spec.get("policy"), dict) else {}
    brief = spec.get("brief")
    if isinstance(brief, dict):
        brief = brief.get("name")
    return {
        "name": spec.get("name") if isinstance(spec.get("name"), str) else None,
        "question": spec.get("question") if isinstance(spec.get("question"), str) else None,
        "task": task_name if isinstance(task_name, str) else None,
        "family": family if isinstance(family, str) else spec.get("family") if isinstance(spec.get("family"), str) else None,
        "optimizer": policy.get("proposal_policy") or policy.get("mode"),
        "brief": brief if isinstance(brief, str) else None,
        "policy": policy,
    }


def _package_counters(rows: list[sqlite3.Row], observations: dict, best: dict) -> dict:
    attempts = {"total": 0, "by_kind": {}, "by_status": {}, "calls": 0,
                "calls_by_kind": {}, "refused": 0, "failed": 0, "unknown": 0, "reserved": 0}
    by_kind: dict[str, int] = {}
    by_status: dict[str, int] = {}
    calls_by_kind: dict[str, int] = {}
    for row in rows:
        count = int(row["c"] or 0)
        attempts["total"] += count
        by_kind[row["kind"]] = by_kind.get(row["kind"], 0) + count
        by_status[row["status"]] = by_status.get(row["status"], 0) + count
        calls = int(row["calls"] or 0)
        attempts["calls"] += calls
        if calls:
            calls_by_kind[row["kind"]] = calls_by_kind.get(row["kind"], 0) + calls
        attempts["refused"] += int(row["refusals"] or 0)
        attempts["failed"] += int(row["failures"] or 0)
        if row["status"] == "unknown":
            attempts["unknown"] += count
            if row["reserved"]:
                attempts["reserved"] += count
    attempts["by_kind"] = by_kind
    attempts["by_status"] = by_status
    attempts["calls_by_kind"] = calls_by_kind
    return {
        "attempts": attempts,
        "observations": {"total": observations.get("n", 0),
                         "unique_physical": observations.get("unique_physical", 0)},
        "best": {"screen": best.get("screen"), "verify": best.get("verify")},
    }


def _derive_state(package, worker, launch, has_package_artifact: bool) -> tuple[str, str | None]:
    if package is None:
        return ("ready" if has_package_artifact else "draft"), None
    raw = package.get("status") or "unknown"
    if package.get("cancelled"):
        if package.get("active") and worker.get("state") == "alive":
            return "stopping", "cancellation requested"
        return "terminal", "cancelled"
    if package.get("active"):
        if launch and launch.get("status") == "launching":
            return "preparing", "launch recorded, worker not yet confirmed"
        if worker.get("state") == "alive":
            return "executing", None
        if worker.get("state") == "not_found":
            pid = worker.get("pid")
            return "stale_running", f"recorded running; worker PID {pid} not found"
        if worker.get("state") == "denied":
            return "running_unconfirmed", "recorded running; worker PID not readable"
        return "running_unconfirmed", "recorded running; worker identity not confirmed"
    if raw in TERMINAL_STATUSES:
        return "terminal", None if raw == "complete" else raw
    if raw in ("queued", "prepared"):
        return "queued", raw
    if raw == "running":
        return "stale_running", "status running but the package is not active"
    return "unknown", raw


def _read_root(item: dict, *, probe=None, include_spec: bool = False) -> tuple[dict, list[dict]]:
    """Read one root read-only.  A failure is reported, never hidden."""
    root = Path(item["path"])
    db = root / "studies.sqlite3"
    info = {
        "id": item["id"],
        "label": item["label"],
        "read_ok": False,
        "error": None,
        "schema_version": None,
        "study_count": 0,
        "db_mtime_utc": None,
        "source": "sqlite_read_only",
    }
    try:
        info["db_mtime_utc"] = _utc(db.stat().st_mtime)
        conn = _connect_ro(db)
    except (OSError, sqlite3.Error) as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"
        return info, []

    try:
        info["schema_version"] = conn.execute("PRAGMA user_version").fetchone()[0]
        tables = _tables(conn)
        if "studies" not in tables or "revisions" not in tables:
            raise sqlite3.DatabaseError("not a study registry (missing studies/revisions)")

        studies = conn.execute(
            "SELECT s.id, s.parent_id, s.spec_revision, s.event_seq, "
            "r.spec_json, r.spec_hash FROM studies s "
            "LEFT JOIN revisions r ON r.study_id=s.id AND r.revision=s.spec_revision "
            "ORDER BY s.rowid").fetchall()

        packages: dict[str, list[dict]] = {}
        if "packages" in tables:
            for row in conn.execute(
                    "SELECT rowid AS _rowid, id, study_id, revision, package_json, active, "
                    "cancelled, status, observation_seq FROM packages ORDER BY rowid"):
                try:
                    package_json = json.loads(row["package_json"]) if row["package_json"] else {}
                except (TypeError, ValueError):
                    package_json = {}
                packages.setdefault(row["study_id"], []).append({
                    "id": row["id"], "revision": row["revision"],
                    "active": bool(row["active"]), "cancelled": bool(row["cancelled"]),
                    "status": row["status"], "observation_seq": row["observation_seq"],
                    "budget": package_json.get("budget") if isinstance(package_json, dict) else None,
                    "planned_policy": package_json.get("proposal_policy") if isinstance(package_json, dict) else None,
                })

        attempt_rows: dict[str, list[sqlite3.Row]] = {}
        if "attempts" in tables:
            for row in conn.execute(
                    "SELECT package_id, kind, status, reserved, COUNT(*) AS c, "
                    "SUM(CASE WHEN result_json IS NOT NULL AND json_valid(result_json) "
                    "AND json_extract(result_json,'$.call_status')='called' THEN 1 ELSE 0 END) AS calls, "
                    "SUM(CASE WHEN result_json IS NOT NULL AND json_valid(result_json) "
                    "AND json_extract(result_json,'$.outcome')='cheap_refusal' THEN 1 ELSE 0 END) AS refusals, "
                    "SUM(CASE WHEN result_json IS NOT NULL AND json_valid(result_json) "
                    "AND json_extract(result_json,'$.outcome') IN ('solver_failure','infrastructure_failure') "
                    "THEN 1 ELSE 0 END) AS failures "
                    "FROM attempts GROUP BY package_id, kind, status, reserved"):
                attempt_rows.setdefault(row["package_id"], []).append(row)

        best: dict[str, dict] = {}
        if "attempts" in tables:
            try:
                for row in conn.execute(
                        "SELECT package_id, kind, j, replay_status, objective_version, metric_id FROM ("
                        " SELECT package_id, kind, "
                        " json_extract(result_json,'$.canonical_replay.j') AS j, "
                        " json_extract(result_json,'$.canonical_replay.status') AS replay_status, "
                        " json_extract(result_json,'$.canonical_replay.objective_version') AS objective_version, "
                        " json_extract(result_json,'$.canonical_replay.metric_id') AS metric_id, "
                        " ROW_NUMBER() OVER (PARTITION BY package_id, kind "
                        "   ORDER BY json_extract(result_json,'$.canonical_replay.j')) AS rn "
                        " FROM attempts WHERE kind IN ('screen','verify') AND status='resolved' "
                        " AND result_json IS NOT NULL AND json_valid(result_json) "
                        " AND json_extract(result_json,'$.canonical_replay.j') IS NOT NULL"
                        ") WHERE rn=1"):
                    best.setdefault(row["package_id"], {})[row["kind"]] = {
                        "j": row["j"], "status": row["replay_status"],
                        "objective_version": row["objective_version"],
                        "metric_id": row["metric_id"], "source": "canonical_replay",
                    }
            except sqlite3.Error:
                # Older SQLite without JSON1/window functions: report "not recorded", never parse
                # a potentially huge result_json map on a poll.
                pass

        observations: dict[str, dict] = {}
        if "observations" in tables:
            for row in conn.execute(
                    "SELECT package_id, COUNT(*) AS n, COUNT(DISTINCT physical_id) AS unique_physical "
                    "FROM observations GROUP BY package_id"):
                observations[row["package_id"]] = {"n": int(row["n"]),
                                                   "unique_physical": int(row["unique_physical"])}

        decisions: dict[str, str] = {}
        if "decisions" in tables:
            for row in conn.execute("SELECT study_id, outcome FROM decisions ORDER BY study_id, seq"):
                decisions[row["study_id"]] = row["outcome"]

        launches: dict[str, dict] = {}
        if "launches" in tables:
            for row in conn.execute(
                    "SELECT study_id, package_id, status, error FROM launches ORDER BY rowid"):
                launches[row["package_id"]] = {"status": row["status"], "error": row["error"]}

        artifact_kinds: dict[str, set[str]] = {}
        if "artifacts" in tables:
            for row in conn.execute("SELECT study_id, kind, revision FROM artifacts"):
                artifact_kinds.setdefault(row["study_id"], set()).add(row["kind"])

        out: list[dict] = []
        for study in studies:
            try:
                spec = json.loads(study["spec_json"]) if study["spec_json"] else {}
            except (TypeError, ValueError):
                spec = {}
            fields = _spec_fields(spec)
            study_packages = packages.get(study["id"], [])
            current = next((p for p in study_packages if p["active"]), None)
            if current is None and study_packages:
                current = study_packages[-1]
            package_id = current["id"] if current else None
            worker = _worker(package_id, root, probe)
            launch = launches.get(package_id) if package_id else None
            has_package_artifact = "package" in artifact_kinds.get(study["id"], set())
            state, detail = _derive_state(current, worker, launch, has_package_artifact)
            counters = _package_counters(
                attempt_rows.get(package_id, []) if package_id else [],
                observations.get(package_id, {}) if package_id else {},
                best.get(package_id, {}) if package_id else {},
            )
            row = {
                "id": study["id"],
                "parent_id": study["parent_id"],
                "root": info["id"],
                "root_label": info["label"],
                "name": fields["name"],
                "question": fields["question"],
                "revision": study["spec_revision"],
                "event_seq": study["event_seq"],
                "task": fields["task"],
                "family": fields["family"],
                "optimizer": fields["optimizer"],
                "brief": fields["brief"],
                "status": state,
                "state": state,
                "status_detail": detail,
                "raw_status": current["status"] if current else None,
                "decision": decisions.get(study["id"]),
                "package_present": current is not None or has_package_artifact,
                "package": ({
                    "id": current["id"], "status": current["status"],
                    "active": current["active"], "cancelled": current["cancelled"],
                    "observation_seq": current["observation_seq"],
                    "planned_budget": current["budget"],
                } if current else None),
                "historical_packages": max(0, len(study_packages) - 1),
                "worker": worker,
                "launch": launch,
                "counters": counters,
                "timestamps": {
                    "registry_mtime_utc": info["db_mtime_utc"],
                    "worker_record_mtime_utc": worker.get("record_mtime_utc"),
                    "last_activity_utc": None,
                    "last_activity_source": "unknown",
                    "completed_utc": None,
                },
                "source": "sqlite_read_only",
            }
            if include_spec:
                row["spec"] = spec
                row["spec_hash"] = study["spec_hash"]
            out.append(row)
        info["read_ok"] = True
        info["study_count"] = len(out)
        return info, out
    except (sqlite3.Error, OSError, ValueError) as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"
        return info, []
    finally:
        conn.close()


def _snapshot(rows: list[dict]) -> str:
    digest = hashlib.sha256()
    for row in rows:
        package = row.get("package") or {}
        digest.update(json.dumps([
            row["root"], row["id"], row["revision"], row["event_seq"],
            package.get("id"), package.get("status"), package.get("active"),
            row["status"], (row.get("worker") or {}).get("state"),
        ], separators=(",", ":")).encode("utf-8"))
    return digest.hexdigest()[:16]


def collect(index, *, limit: int = DEFAULT_PAGE, cursor: int = 0, force: bool = False,
            probe=None) -> dict:
    """Return one bounded page of the full discovered census, actively evidenced first."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_PAGE:
        raise ValueError(f"monitor limit must be in 1..{MAX_PAGE}")
    if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
        raise ValueError("monitor cursor must be >= 0")

    roots = index.roots(force=force)
    root_infos: list[dict] = []
    rows: list[dict] = []
    for item in roots:
        info, part = _read_root(item, probe=probe)
        root_infos.append(info)
        rows.extend(part)

    rows.sort(key=lambda r: (
        _STATE_ORDER.get(r["status"], 5),
        0 if (r.get("package") or {}).get("active") else 1,
        r["root_label"], r["id"],
    ))
    total = len(rows)
    page = rows[cursor:cursor + limit]
    errors = [{"root": item["id"], "label": item["label"], "error": item["error"]}
              for item in root_infos if not item["read_ok"]]
    return {
        "generated_utc": _now(),
        "snapshot": _snapshot(rows),
        "studies": page,
        "total": total,
        "limit": limit,
        "cursor": cursor,
        "next_cursor": cursor + limit if cursor + limit < total else None,
        "roots": root_infos,
        "errors": errors,
        "partial": bool(errors),
        "coverage": {
            "roots_discovered": len(roots),
            "roots_read": sum(1 for item in root_infos if item["read_ok"]),
            "roots_failed": len(errors),
            "rows_total": total,
            "rows_returned": len(page),
            "complete_census": not errors,
        },
    }


def _find_study(index, study_id: str, root_id: str | None, probe=None):
    if not isinstance(study_id, str) or not study_id:
        raise ValueError("study id is required")
    roots = index.roots()
    if root_id:
        roots = [item for item in roots if item["id"] == root_id]
        if not roots:
            from hornlab_search.studies.schema import NotFound
            raise NotFound(f"unknown study root {root_id!r}")
    matches = []
    for item in roots:
        info, rows = _read_root(item, probe=probe, include_spec=True)
        if not info["read_ok"]:
            continue
        for row in rows:
            if row["id"] == study_id:
                matches.append((info, row))
    if not matches:
        from hornlab_search.studies.schema import NotFound
        raise NotFound(f"study {study_id!r} was not found in any registered root")
    if len(matches) > 1:
        from hornlab_search.studies.schema import Conflict
        raise Conflict("ambiguous study id; pass root")
    return matches[0]


def detail(index, study_id: str, *, root_id: str | None = None, probe=None) -> dict:
    """Return the existing study-record shape plus a monitor projection (read-only)."""
    info, row = _find_study(index, study_id, root_id, probe=probe)
    return {
        "id": row["id"],
        "parent_id": row.get("parent_id"),
        "revision": row["revision"],
        "event_seq": row["event_seq"],
        "spec": row.get("spec") or {},
        "spec_hash": row.get("spec_hash"),
        "name": row["name"],
        "question": row["question"],
        "root": info["id"],
        "root_label": info["label"],
        "status": row["status"],
        "state": row["state"],
        "status_detail": row["status_detail"],
        "package_present": row["package_present"],
        "generated_utc": _now(),
        "monitor": row,
    }


def studies_at_path(index, path) -> list[dict]:
    """Read a named queue-step root without constructing a StudyService.

    Returns summary rows (id, name, question, revision, status, root, root_label).  An
    unreadable or out-of-tree path raises, so the caller can leave the step unlinked.
    """
    root = index.root
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError("study root is outside the checkout") from exc
    if not (resolved / "studies.sqlite3").is_file():
        raise ValueError("study root has no studies.sqlite3")
    item = {
        "id": index.root_id_for(resolved),
        "label": rel.as_posix(),
        "path": str(resolved),
    }
    info, rows = _read_root(item)
    if not info["read_ok"]:
        raise ValueError(info["error"] or "study root is unreadable")
    return rows
