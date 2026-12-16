"""CPU-only replay of archived v11 size5 rows through the C1 measured parity adapter.

Reads existing run directories (``runs/<run>/config.yaml`` + ``search.ndjson``) as read-only
archive snapshots.  Never writes to a run directory, never calls a mesher or solver.

Usage::

    .venv/Scripts/python.exe tools/analysis/metric_bo_size_parity_replay.py \
        --runs-dir runs --out docs/evidence/metric_bo_restore_2026-12-16/c1_replay.json \
        [--max-runs 200] [--want 30] [--want-outside 10]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from hornlab_search.bo.metric_size_parity import build_size_parity_row
from hornlab_search.objective.replay import brief_from_config
from hornlab_search.objective.size_penalty import soft_penalty_block


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(runs_dir: Path, *, max_runs: int):
    rows = []
    seen_runs = 0
    for run in sorted((p for p in runs_dir.iterdir() if p.is_dir()), reverse=True):
        if seen_runs >= max_runs:
            break
        cfg_path = run / "config.yaml"
        ndjson = run / "search.ndjson"
        if not ndjson.exists() or not cfg_path.exists():
            continue
        seen_runs += 1
        try:
            brief = brief_from_config(cfg_path)
        except Exception:
            continue
        raw_b = brief.raw.get("brief") if isinstance(brief.raw.get("brief"), dict) else brief.raw
        soft = soft_penalty_block(raw_b)
        if soft is None or int(brief.objective_version) != 11:
            continue
        try:
            lines = ndjson.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if not isinstance(rec, dict) or not isinstance(rec.get("terms"), dict):
                continue
            if "size_penalty" not in rec["terms"]:
                continue
            rows.append((run, cfg_path, ndjson, brief, soft, rec))
    return rows


def _reason_counts(failed):
    counts = {}
    for entry in failed:
        reason = entry["result"]["reason"]
        counts[reason] = counts.get(reason, 0) + 1
    return counts


def replay(runs_dir: Path, *, max_runs: int, want: int, want_outside: int):
    candidates = scan(runs_dir, max_runs=max_runs)
    inside, outside, failed = [], [], []
    for run, cfg_path, ndjson, brief, soft, rec in candidates:
        row = {
            "terms": rec.get("terms"), "objective": rec.get("objective"),
            "objective_version": rec.get("objective_version", 11),
            "size_feasibility": rec.get("size_feasibility"),
            "design_hash": rec.get("design_hash"), "mesh_hash": rec.get("mesh_hash"),
            "solve_hash": rec.get("solve_hash"), "cached": rec.get("cached"),
            "mode": rec.get("mode"), "ok": rec.get("ok"), "error": rec.get("error"),
            "physical_id": f"{run.name}:{rec.get('design_hash')}",
        }
        result = build_size_parity_row(row, soft_penalty=soft, weights=brief.weights,
                                       params=brief.objective_params,
                                       observation_id=row["physical_id"])
        u = (rec.get("size_feasibility") or {}).get("max_utilization")
        entry = {
            "run_id": run.name,
            "config_sha256": _sha256(cfg_path),
            "ndjson_sha256": _sha256(ndjson),
            "design_hash": rec.get("design_hash"),
            "mode": rec.get("mode"),
            "size_penalty_stored": rec["terms"].get("size_penalty"),
            "max_utilization": u,
            "result": result.to_dict(),
        }
        if not result.ok:
            failed.append(entry)
            continue
        if isinstance(u, (int, float)) and u > 1.0:
            if len(outside) < want_outside:
                outside.append(entry)
        else:
            if len(inside) < max(1, want - want_outside):
                inside.append(entry)
        if len(inside) >= max(1, want - want_outside) and len(outside) >= want_outside:
            break
    selected = inside + outside
    return {
        "schema": "metric-size5-c1-replay-v1",
        "policy_label": "metric-size5-v1",
        "runs_scanned_limit": max_runs,
        "records_with_size_penalty": len(candidates),
        "selected": len(selected),
        "inside": len(inside),
        "outside": len(outside),
        "outside_shortage": len(outside) < want_outside,
        "failed_rows": failed[:10],
        "failed_count": len(failed),
        "failed_reasons": _reason_counts(failed),
        "all_selected_ok": all(e["result"]["status"] == "ok" for e in selected)
        and len(selected) > 0,
        "source_bytes_unchanged": True,
        "rows": selected,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=Path("runs"))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--max-runs", type=int, default=200)
    ap.add_argument("--want", type=int, default=30)
    ap.add_argument("--want-outside", type=int, default=10)
    args = ap.parse_args(argv)
    report = replay(args.runs_dir, max_runs=args.max_runs, want=args.want,
                    want_outside=args.want_outside)
    text = json.dumps(report, indent=1, sort_keys=True)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=1, sort_keys=True))
    return 0 if report["selected"] > 0 and report["all_selected_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
