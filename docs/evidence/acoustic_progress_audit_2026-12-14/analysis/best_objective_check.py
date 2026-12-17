"""Reconcile the two recorded bests: run.json.best (frozen at first finish) vs best.json (live).

run.json.best is written when the run first reaches a terminal state and is not refreshed by a
later --resume, so using it as the run's best understates resumed/live runs. best.json is the
authoritative running best. This audit reports both and quantifies the gap.

Outputs: data/best_objective_check.csv, data/best_objective_check.json
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"
MONTH_START = "2026-11-14"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def day(r):
    for k in ("created_utc", "started_utc"):
        ts = r.get(k) or ""
        if len(ts) >= 10:
            return ts[:10]
    return ""


def main():
    rows = list(csv.DictReader((DATA / "run_ledger.csv").open(encoding="utf-8")))
    month = [r for r in rows if MONTH_START <= day(r) <= "2026-12-14"]
    out = []
    for r in month:
        base = ROOT / (r.get("path") or "")
        rj = {}
        try:
            rj = json.loads((base / "run.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        bj = {}
        try:
            bj = json.loads((base / "best.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        rbest = rj.get("best") or {}
        r_obj = fl(rbest.get("objective"))
        b_obj = fl(bj.get("objective"))
        r_hash = rbest.get("design_hash") or ""
        b_hash = bj.get("design_hash") or ""
        # minimum objective actually present in search.ndjson (authoritative rows)
        s_min = None
        s_n = 0
        try:
            with (base / "search.ndjson").open(encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue
                    s_n += 1
                    v = fl(rec.get("objective"))
                    if v is None:
                        v = fl((rec.get("terms") or {}).get("total"))
                    if v is not None and (s_min is None or v < s_min):
                        s_min = v
        except Exception:
            pass
        gap = (r_obj - b_obj) if (r_obj is not None and b_obj is not None) else None
        out.append({
            "run_id": r["run_id"],
            "path": r.get("path", ""),
            "status": r.get("status", ""),
            "fitness": r.get("fitness", ""),
            "objective_version": r.get("objective_version", ""),
            "run_json_best_obj": r_obj,
            "run_json_best_hash": r_hash,
            "best_json_obj": b_obj,
            "best_json_hash": b_hash,
            "best_json_exists": bool(bj),
            "gap_run_minus_best": gap,
            "run_json_stale_worse": bool(gap is not None and gap > 1e-9),
            "search_rows": s_n,
            "search_min_obj": s_min,
            "search_agrees_with_best": bool(s_min is not None and b_obj is not None and abs(s_min - b_obj) <= 1e-6),
        })
    fields = list(out[0].keys())
    with (DATA / "best_objective_check.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    have_both = [o for o in out if o["gap_run_minus_best"] is not None]
    stale = [o for o in have_both if o["run_json_stale_worse"]]
    disagree = [o for o in out if o["best_json_exists"] and not o["search_agrees_with_best"]]
    summary = {
        "month_runs": len(out),
        "with_best_json": sum(1 for o in out if o["best_json_exists"]),
        "with_both_bests": len(have_both),
        "run_json_stale_worse": len(stale),
        "run_json_stale_worse_gt_0p01": sum(1 for o in stale if o["gap_run_minus_best"] > 0.01),
        "max_gap": max((o["gap_run_minus_best"] for o in stale), default=None),
        "best_json_without_matching_search_min": len(disagree),
        "examples": [
            {k: o[k] for k in ("run_id", "fitness", "run_json_best_obj", "best_json_obj",
                               "gap_run_minus_best", "run_json_stale_worse", "status")}
            for o in sorted(stale, key=lambda x: -x["gap_run_minus_best"])[:8]
        ],
    }
    (DATA / "best_objective_check.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
