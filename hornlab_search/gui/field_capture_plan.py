"""Read-only trace coverage planner; explicit bounded execution uses field_backfill.

Never schedules or starts a background job, changes a score, or rewrites a run.
Policy: requested design, active favorites, successful verification designs,
then top three distinct successful designs of each explicitly completed run.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from . import data as D
from .favorites import load_favorites
from .field_bridge import catalog
from .field_backfill import preflight


def ranked(rows, limit=None):
    """Within one run only; deduplicate design hashes and reject invalid scores."""
    valid = [r for r in rows if isinstance(r, dict) and r.get("ok") is True
             and isinstance(r.get("objective"), (int, float))
             and not isinstance(r["objective"], bool) and math.isfinite(r["objective"])
             and re.fullmatch(r"[0-9a-f]{12}", str(r.get("design_hash", "")))]
    out, seen = [], set()
    for r in sorted(valid, key=lambda r: (r["objective"], r["design_hash"])):
        h = r["design_hash"]
        if h not in seen:
            seen.add(h)
            out.append(r)
    return out if limit is None else out[:limit]


def candidates(root, runs, *, requested=(), selected_runs=(), favorites=True, all_completed=False):
    root, runs = Path(root).resolve(), Path(runs).resolve()
    out = {}
    def add(rid, h, reason):
        if not re.fullmatch(r"[0-9a-f]{12}", str(h)):
            return
        k = (rid, h)
        out.setdefault(k, {"run": rid, "design": h, "reasons": []})
        if reason not in out[k]["reasons"]:
            out[k]["reasons"].append(reason)

    for rid, h in requested:
        add(rid, h, "owner requested")

    if favorites:
        f = load_favorites(root)
        if f.get("error"):
            raise ValueError(f["error"])
        for entry in f["favorites"]:
            if entry.get("status", "active") != "active":
                continue
            for ref in (entry.get("runs") or {}).values():
                if not isinstance(ref, dict) or not ref.get("run_dir"):
                    continue
                rid = str(ref["run_dir"]).replace("\\", "/").removeprefix("runs/").replace("/", "~")
                add(rid, entry.get("design_hash"), "favorite "+str(entry.get("id", "")))

    ids = set(selected_runs)
    if all_completed:
        ids.update(D._run_id(runs, d) for d in D._run_dirs(runs))
    for rid in sorted(ids, reverse=True):
        try:
            d = D._resolve_run(runs, rid)
            meta = json.loads((d/"run.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, FileNotFoundError):
            continue
        # A resumed run can retain an old finished_utc. Require finished status.
        if meta.get("status") != "finished" or not meta.get("finished_utc"):
            continue
        rows = D.read_ndjson(d/"search.ndjson")
        verify = meta.get("mode") == "verify"
        for r in ranked(rows, None if verify else 3):
            add(rid, r["design_hash"], "verification" if verify else "completed run top 3")
        inline = d/"verify"
        if (inline/"search.ndjson").is_file():
            for r in ranked(D.read_ndjson(inline/"search.ndjson")):
                add(D._run_id(runs, inline), r["design_hash"], "inline verification")
    return list(out.values())


def plan(root, runs, targets, *, check=True):
    """Exact archive origin, not just matching geometry hashes."""
    by_design = {}
    result = []
    for target in targets:
        item = dict(target)
        h, rid = item["design"], item["run"]
        if h not in by_design:
            by_design[h] = catalog(root, runs, h)["traces"]
        same = [r for r in by_design[h] if r.get("run_id") == rid]
        available = [r for r in same if r.get("availability") == "mesh and response present"]
        if available:
            item.update(status="archive present (file check)", archives=[r["id"] for r in available])
        elif not check:
            item.update(status="missing; not preflighted")
        else:
            try:
                _, _, spec, mesh, _, identity = preflight(root, runs, rid, h)
                item.update(status="eligible", frequencies=len(spec.freqs_hz),
                            key=identity["key"], dofs=mesh.n_dof)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
                item.update(status="blocked", reason=str(exc))
        result.append(item)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    p.add_argument("--runs", type=Path)
    p.add_argument("--request", nargs=2, action="append", default=[], metavar=("RUN","DESIGN"))
    p.add_argument("--run", action="append", default=[])
    p.add_argument("--no-favorites", action="store_true")
    p.add_argument("--all-completed", action="store_true")
    p.add_argument("--no-preflight", action="store_true")
    p.add_argument("--execute-limit", type=int, default=0,
                   help="Explicit maximum number of eligible replays, sequential; stop on first failure")
    a = p.parse_args()
    if a.execute_limit < 0 or (a.execute_limit and a.no_preflight):
        p.error("Execution requires preflight and nonnegative limit")
    root=a.root.resolve()
    runs=(a.runs or root/"runs").resolve()
    targets=candidates(root,runs,requested=a.request,selected_runs=a.run,
                       favorites=not a.no_favorites,all_completed=a.all_completed)
    rows=plan(root,runs,targets,check=not a.no_preflight)
    print(json.dumps(rows,indent=2),flush=True)
    for row in [r for r in rows if r["status"]=="eligible"][:a.execute_limit]:
        rc=subprocess.call([sys.executable,"-m","hornlab_search.gui.field_backfill",
            "--root",str(root),"--runs",str(runs),"--run",row["run"],
            "--design",row["design"],"--execute"],cwd=root)
        if rc:
            return rc
    return 0


if __name__=="__main__":
    sys.exit(main())
