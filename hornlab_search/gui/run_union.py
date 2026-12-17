"""Stage 2 read-only union of ordinary runs and study registries.

The Runs page already lists mirrored BO/TuRBO study solves as ordinary run folders.  This module
adds the one missing piece: an exact identity join between those mirrors and the study registry
rows.  A study with exactly one proven mirror is shown once (the run row, annotated with its study
link).  An unmirrored study becomes a study row.  An ambiguous mirror is never collapsed: the
study row stays and every mirror is marked unresolved.

No new store, no score recomputation, no fitting and no writes.  Mirrors are read from their own
``run.json``/``bo_mirror.json``; the study census comes from the read-only ``study_monitor``.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import data as D
from . import study_monitor as SM

BO_ALGOS = frozenset({"bo", "turbo", "scalar", "pareto", "cma_seed", "exploration",
                      "metric_composite_v1"})


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _resolved(value) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return Path(value).resolve()
    except OSError:
        return None


def _mirror(run: dict, runs: Path, root_paths: dict[str, Path]) -> dict:
    """Describe the mirror provenance for one run row without guessing keys."""
    run_dir = D._direct_run_path(runs, str(run.get("id") or ""))
    if run_dir is None:
        return {}
    marker = _read_json(run_dir / "bo_mirror.json")
    rj = _read_json(run_dir / "run.json")
    if not marker and not rj.get("source_study") and not rj.get("package_id"):
        return {}
    package_id = (rj.get("package_id") or run.get("package_id")
                  or (str(marker.get("package_prefix") or "") + "..." if marker.get("package_prefix") else None))
    study_id = rj.get("study_id") or run.get("study_id")
    prefix = marker.get("package_prefix") or (str(package_id)[:16] if isinstance(package_id, str) else None)
    arm_dir = _resolved(marker.get("arm_dir"))
    return {
        "run_id": run.get("id"),
        "run_dir": str(run_dir),
        "marker": bool(marker),
        "schema": marker.get("schema"),
        "package_id": package_id if isinstance(package_id, str) and len(package_id) == 64 else None,
        "package_prefix": prefix if isinstance(prefix, str) and len(prefix) >= 16 else None,
        "study_id": study_id if isinstance(study_id, str) and study_id else None,
        "source_study": rj.get("source_study") or run.get("source_study"),
        "arm_dir": str(arm_dir) if arm_dir else None,
        "policy": marker.get("policy") or run.get("algorithm"),
        "seed": marker.get("seed"),
        "rows": marker.get("rows"),
    }


def _worth_run_row(study: dict) -> bool:
    """A draft/ready study without any package is a registry row, not a run.

    Runs shows recorded work: a package, an active lifecycle state, or a terminal decision.  Empty
    drafts stay on Bayes -> Studies (the Runs page links there with the remaining count).
    """
    if study.get("package"):
        return True
    return study.get("status") in {"preparing", "queued", "executing", "stopping",
                                   "stale_running", "running_unconfirmed", "terminal"}


def _study_row(row: dict) -> dict:
    package = row.get("package") or {}
    counters = row.get("counters") or {}
    best = counters.get("best") or {}
    screen = best.get("screen") or {}
    verify = best.get("verify") or {}
    calls = (counters.get("attempts") or {}).get("calls")
    attempts = (counters.get("attempts") or {}).get("total")
    observations = (counters.get("observations") or {}).get("unique_physical")
    version = screen.get("objective_version") or verify.get("objective_version")
    root_label = row.get("root_label") or ""
    href = f"#/bayes/study/{row['id']}/overview" + (f"?root={row['root']}" if row.get("root") else "")
    return {
        "record_kind": "study",
        "id": row["id"],
        "name": row.get("name") or row.get("question") or row["id"],
        "family": row.get("family") or row.get("task"),
        "brief": row.get("brief"),
        "algorithm": row.get("optimizer") or "bo",
        "mode": "study",
        "status": row.get("status"),
        "state": row.get("state"),
        "status_detail": row.get("status_detail"),
        "n": calls if calls is not None else (attempts or 0),
        "n_ok": observations or 0,
        "seed_j": None,
        "best_j": screen.get("j") if screen else None,
        "best_verify_j": verify.get("j") if verify else None,
        "best_hash": None,
        "objective_version": version,
        "started": None,
        "last": None,
        "dims": None,
        "resumed": False,
        "session_n": None,
        "study_id": row["id"],
        "study_root": row.get("root"),
        "study_root_label": root_label,
        "study_href": href,
        "package_id": package.get("id"),
        "package_status": package.get("status"),
        "worker_state": (row.get("worker") or {}).get("state"),
        "score_source": "study_registry_attempt_journal",
        "score_kind": "J" if version is not None else None,
        "score_profile": row.get("optimizer"),
        "score_fidelity": "screen/verify recorded",
        "score_key": f"J:v{version}" if version is not None else "J:unknown",
        "score_label": f"J v{version}" if version is not None else "J not recorded",
    }


def annotate(run_rows: list[dict], runs: Path, index, *, study_limit: int = 200) -> dict:
    """Add study rows/links to an existing ``D.list_runs`` result.

    ``run_rows`` is passed in so the caller (the live server) computes the expensive run index
    once; this function only reads mirror metadata and the read-only study census.
    """
    run_rows = [dict(row, record_kind="run") for row in run_rows]
    root_paths: dict[str, Path] = {}
    for item in index.roots():
        try:
            root_paths[item["id"]] = Path(item["path"]).resolve()
        except OSError:
            continue

    # Read every page of the monitor census, bounded by study_limit.
    studies: list[dict] = []
    cursor = 0
    while len(studies) < study_limit:
        page = SM.collect(index, limit=min(200, study_limit - len(studies)), cursor=cursor)
        studies.extend(page["studies"])
        cursor = page.get("next_cursor")
        if cursor is None:
            break
    total_studies = len(studies)

    by_package: dict[str, list[dict]] = {}
    by_study: dict[tuple[str, str], list[dict]] = {}
    by_arm: dict[Path, list[dict]] = {}
    mirrors: dict[str, dict] = {}
    for run in run_rows:
        if not (run.get("algorithm") in BO_ALGOS or run.get("source_study")
                or run.get("package_id") or run.get("study_id")):
            continue
        info = _mirror(run, runs, root_paths)
        if not info:
            continue
        mirrors[str(run["id"])] = info
        if info.get("package_id"):
            by_package.setdefault(info["package_id"], []).append(run)
        if info.get("study_id") and info.get("package_prefix"):
            by_study.setdefault((info["study_id"], info["package_prefix"]), []).append(run)
        if info.get("arm_dir"):
            try:
                by_arm.setdefault(Path(info["arm_dir"]).resolve(), []).append(run)
            except OSError:
                pass

    joined: dict[str, dict] = {}
    study_rows: list[dict] = []
    ambiguous = 0
    unmirrored = 0
    not_runs = 0
    for study in studies:
        package_id = ((study.get("package") or {}).get("id"))
        prefix = package_id[:16] if isinstance(package_id, str) else None
        root_path = root_paths.get(study.get("root"))
        candidates: list[dict] = []
        basis = None
        if package_id:
            candidates = by_package.get(package_id, [])
            basis = "package_id"
        if not candidates and root_path is not None:
            candidates = by_arm.get(root_path, [])
            basis = "arm_dir"
        if not candidates and prefix:
            candidates = by_study.get((study["id"], prefix), [])
            basis = "study_id+package_prefix"
        # A mirror can be the canonical row for only one study/package.  Duplicate registries with
        # the same package id must stay distinct; the later row becomes an explicit study row.
        candidates = [r for r in candidates if str(r["id"]) not in joined]
        # De-duplicate by run id; a mirror may be reached through more than one key.
        unique = {str(r["id"]): r for r in candidates}
        if len(unique) == 1:
            run = next(iter(unique.values()))
            joined[str(run["id"])] = {
                "study": study, "basis": basis,
                "package_id": package_id,
            }
        elif len(unique) > 1:
            ambiguous += 1
            ids = sorted(unique)
            for rid in ids:
                candidate = unique[rid]
                candidate["mirror_state"] = "ambiguous"
                candidate["mirror_ambiguous_with"] = [other for other in ids if other != rid]
            row = _study_row(study)
            row["mirror_state"] = "ambiguous"
            row["mirror_run_ids"] = ids
            study_rows.append(row)
        else:
            if not _worth_run_row(study):
                not_runs += 1
                continue
            unmirrored += 1
            row = _study_row(study)
            row["mirror_state"] = "unmirrored"
            study_rows.append(row)

    for run in run_rows:
        meta = mirrors.get(str(run["id"]))
        if meta:
            run["mirror"] = {
                "schema": meta.get("schema"),
                "package_prefix": meta.get("package_prefix"),
                "source_study": meta.get("source_study"),
                "arm_dir": meta.get("arm_dir"),
            }
        run["score_kind"] = "F" if run.get("fitness") else "J"
        run["score_profile"] = run.get("algorithm")
        run["score_fidelity"] = run.get("mode")
        run["score_source"] = "mirror" if meta else "run_folder"
        version = run.get("objective_version")
        if run.get("fitness"):
            run["score_key"] = f"F:{run['fitness']}"
            run["score_label"] = f"F {run['fitness']}"
        elif version is not None:
            run["score_key"] = f"J:v{version}"
            run["score_label"] = f"J v{version}"
        else:
            run["score_key"] = "J:unknown"
            run["score_label"] = "J not recorded"
        run.pop("identity", None)
        match = joined.get(str(run["id"]))
        if match:
            study = match["study"]
            run["study"] = study
            run["study_id"] = study["id"]
            run["study_root"] = study.get("root")
            run["study_root_label"] = study.get("root_label")
            run["study_href"] = (f"#/bayes/study/{study['id']}/overview"
                                 + (f"?root={study['root']}" if study.get("root") else ""))
            run["package_id"] = match["package_id"] or run.get("package_id")
            run["match_basis"] = match["basis"]
            run["study_status"] = study.get("status")
            run["study_state"] = study.get("state")
            run["study_detail"] = study.get("status_detail")
            run["worker_state"] = (study.get("worker") or {}).get("state")
        elif meta and run.get("mirror_state") != "ambiguous":
            run["mirror_state"] = "unresolved"
            run["mirror_reason"] = "no study package in the monitor census matches this mirror"
        elif not meta:
            run["mirror_state"] = None

    rows = run_rows + study_rows
    # Stable, deterministic snapshot over the visible identities and joined keys.
    digest = hashlib.sha256()
    for row in rows:
        digest.update(json.dumps([
            row.get("record_kind"), row.get("id"), row.get("study_id"),
            row.get("package_id"), row.get("objective_version"), row.get("status"),
        ], separators=(",", ":")).encode("utf-8"))
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "snapshot": digest.hexdigest()[:16],
        "rows": rows,
        "counts": {
            "runs": len(run_rows),
            "studies_seen": total_studies,
            "joined": len(joined),
            "unmirrored": unmirrored,
            "studies_not_runs": not_runs,
            "ambiguous": ambiguous,
            "unresolved_mirrors": sum(1 for r in run_rows
                                      if r.get("mirror_state") == "unresolved"),
        },
    }


def build(runs: Path, index, *, study_limit: int = 200) -> dict:
    """Convenience wrapper for tests/tools; the live server passes its existing run index."""
    return annotate(D.list_runs(runs), runs, index, study_limit=study_limit)
