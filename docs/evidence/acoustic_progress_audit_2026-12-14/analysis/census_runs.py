"""Read-only run/response census for the 2026-12-14 acoustic progress audit.

Walks canonical `runs/` (run.json + search.ndjson), `system_runs/`, `dataset_cpu/index.jsonl`
and `dataset/index.jsonl` headers, and writes machine-readable ledgers under
docs/evidence/acoustic_progress_audit_2026-12-14/data/.

No writes outside the audit folder. Streaming reads only; no archive mutation.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # .../hornlab-search
OUT = Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(parents=True, exist_ok=True)

CUTOFF = "2026-12-14T13:26:02Z"  # frozen execution start (08:26:02 ET)
WINDOW_START = "2026-11-30T05:00:00Z"  # 2026-11-30 00:00 ET
CONTEXT_START = "2026-11-25T05:00:00Z"


def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def week_bin(dt):
    if dt is None:
        return "unknown"
    if dt < parse_dt(CONTEXT_START):
        return "pre-2026-11-25"
    if dt < parse_dt(WINDOW_START):
        return "ctx-1125..1129"
    if dt < parse_dt("2026-12-07T05:00:00Z"):
        return "w1-1130..1206"
    if dt < parse_dt(CUTOFF):
        return "w2-1207..1214"
    return "post-cutoff"


RUN_FIELDS = [
    "run_id", "path", "created_utc", "started_utc", "finished_utc", "status",
    "family", "objective_version", "mode", "budget", "backend", "config_name",
    "config_sha", "seed", "cma_seed", "stop_reason", "command", "resumes",
    "best_objective", "best_design_hash", "n_rows", "n_ok", "n_not_ok",
    "n_cached", "n_solved", "n_unique_designs", "n_unique_solve_hashes",
    "n_unique_mesh_hashes", "refusal_kinds", "solve_seconds_sum", "wall_seconds",
    "peak_vram_mb_max", "first_row_utc", "last_row_utc", "week", "size_policy",
    "brief", "brief_hash", "fitness", "weights_id", "rows_after_cutoff",
]


def scan_run(run_dir: Path):
    rj = run_dir / "run.json"
    try:
        run = json.loads(rj.read_text(encoding="utf-8"))
    except Exception as exc:  # unreadable/being written
        return {"path": str(run_dir.relative_to(ROOT)), "error": f"run.json: {exc}"}

    rec = {k: run.get(k) for k in RUN_FIELDS if k in run}
    rec["path"] = str(run_dir.relative_to(ROOT))
    rec["run_id"] = run.get("run_id") or run_dir.name
    best = run.get("best") or {}
    rec["best_objective"] = best.get("objective")
    rec["best_design_hash"] = best.get("design_hash")
    cfg = run.get("config") or {}
    rec["brief"] = (cfg.get("brief") or {}).get("name") if isinstance(cfg.get("brief"), dict) else cfg.get("brief")
    rec["brief_hash"] = (cfg.get("brief") or {}).get("hash") if isinstance(cfg.get("brief"), dict) else None
    rec["fitness"] = ((cfg.get("search") or {}).get("fitness"))
    rec["weights_id"] = ((run.get("objective") or {}).get("weights_id") if isinstance(run.get("objective"), dict) else None)
    env = (cfg.get("size") or {}) if isinstance(cfg.get("size"), dict) else {}
    rec["size_policy"] = env.get("policy") or env.get("mode") or (cfg.get("size_policy"))

    nd = run_dir / "search.ndjson"
    n_rows = n_ok = n_not_ok = n_cached = n_solved = 0
    designs, solves, meshes = set(), set(), set()
    kinds = Counter()
    secs = 0.0
    vram = None
    first = last = None
    rows_after_cutoff = 0
    cutoff_dt = parse_dt(CUTOFF)
    if nd.exists():
        with nd.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                n_rows += 1
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    n_not_ok += 1
                    kinds["unparseable_row"] += 1
                    continue
                ok = bool(row.get("ok"))
                if ok:
                    n_ok += 1
                else:
                    n_not_ok += 1
                    kinds[(row.get("kind") or row.get("error") or "unknown")[:60]] += 1
                cached = bool(row.get("cached"))
                if cached:
                    n_cached += 1
                else:
                    n_solved += 1
                if row.get("design_hash"):
                    designs.add(row["design_hash"])
                if row.get("solve_hash"):
                    solves.add(row["solve_hash"])
                if row.get("mesh_hash"):
                    meshes.add(row["mesh_hash"])
                s = row.get("seconds")
                if isinstance(s, dict):
                    secs += float(s.get("total") or 0.0)
                elif isinstance(s, (int, float)):
                    secs += float(s)
                pv = row.get("peak_vram_mb")
                if pv is not None:
                    vram = pv if vram is None else max(vram, pv)
                c = parse_dt(row.get("created_utc"))
                if c:
                    first = c if first is None or c < first else first
                    last = c if last is None or c > last else last
                    if cutoff_dt and c > cutoff_dt:
                        rows_after_cutoff += 1
    rec.update({
        "n_rows": n_rows, "n_ok": n_ok, "n_not_ok": n_not_ok, "n_cached": n_cached,
        "n_solved": n_solved, "n_unique_designs": len(designs),
        "n_unique_solve_hashes": len(solves), "n_unique_mesh_hashes": len(meshes),
        "refusal_kinds": ";".join(f"{k}={v}" for k, v in kinds.most_common(6)),
        "solve_seconds_sum": round(secs, 3), "peak_vram_mb_max": vram,
        "first_row_utc": first.strftime("%Y-%m-%dT%H:%M:%SZ") if first else None,
        "last_row_utc": last.strftime("%Y-%m-%dT%H:%M:%SZ") if last else None,
        "rows_after_cutoff": rows_after_cutoff,
    })
    created = parse_dt(run.get("created_utc")) or first
    rec["week"] = week_bin(created)
    return rec


def main():
    run_dirs = []
    for base in ("runs",):
        for p in (ROOT / base).rglob("run.json"):
            run_dirs.append(p.parent)
    # dedupe, skip night staging duplicates under runs/nights? keep all, path records it
    run_dirs = sorted(set(run_dirs))
    print(f"run.json dirs: {len(run_dirs)}", flush=True)
    rows = []
    for i, d in enumerate(run_dirs):
        rows.append(scan_run(d))
        if (i + 1) % 250 == 0:
            print(f"  scanned {i+1}", flush=True)
    fields = RUN_FIELDS + ["error", "path"]
    with (OUT / "run_ledger.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # weekly summary
    by_week = defaultdict(lambda: defaultdict(float))
    fam = defaultdict(float)
    for r in rows:
        wk = r.get("week", "unknown")
        by_week[wk]["runs"] += 1
        by_week[wk]["rows"] += r.get("n_rows") or 0
        by_week[wk]["ok"] += r.get("n_ok") or 0
        by_week[wk]["not_ok"] += r.get("n_not_ok") or 0
        by_week[wk]["cached"] += r.get("n_cached") or 0
        by_week[wk]["solve_seconds"] += r.get("solve_seconds_sum") or 0
        by_week[wk]["unique_designs"] += r.get("n_unique_designs") or 0
        fam[(wk, r.get("family"))] += r.get("n_ok") or 0

    summary = {
        "generated_utc": iso_now(),
        "cutoff_utc": CUTOFF,
        "window_start_utc": WINDOW_START,
        "root": str(ROOT),
        "n_run_dirs": len(rows),
        "by_week": {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in by_week.items()},
        "family_ok_by_week": {f"{k[0]}|{k[1]}": int(v) for k, v in sorted(fam.items(), key=lambda x: str(x[0]))},
    }
    (OUT / "run_census_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary["by_week"], indent=2))


if __name__ == "__main__":
    sys.exit(main())
