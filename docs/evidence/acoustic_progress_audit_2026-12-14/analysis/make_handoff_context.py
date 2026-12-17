"""Build the senior-handoff context tables for 07_SENIOR_HANDOFF_CONTEXT.md.

Inputs (audit ledgers + stored run artifacts, read-only):
  data/queue_ledger.csv        outcome/exit/stop accounting
  data/installed_cases.csv     64 solved installed cases
  runs/*-bo-*/best.json, runs/*-turbo-*/best.json, runs/bo_follow/...  BO outcomes
  runs/smoke_speaker_v1*/.../run.json                                    speaker_v1 smokes

Outputs (data/): queue_outcome_summary.csv, bo_run_summary.csv, installed_cohort_summary.csv
CPU-only; writes only inside this audit folder.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
ROOT = HERE.parents[2]


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def queue_summary():
    q = list(csv.DictReader((DATA / "queue_ledger.csv").open(encoding="utf-8-sig")))
    rows = []
    for oc, rs in sorted(collections.defaultdict(list, {k: [r for r in q if r["outcome_class"] == k]
                                                         for k in {r["outcome_class"] for r in q}}).items()):
        rows.append({
            "outcome_class": oc, "n_jobs": len(rs),
            "gpu_hours": round(sum(fl(r["gpu_seconds"]) for r in rs) / 3600, 2),
            "valid_rows": sum(int(fl(r["valid_rows"])) for r in rs),
            "exit_codes_top3": ";".join(f"{k}:{v}" for k, v in
                                         collections.Counter(r["exit_code"] for r in rs).most_common(3)),
        })
    waste = [r for r in q if fl(r["gpu_seconds"]) > 0 and int(fl(r["valid_rows"])) == 0]
    rows.append({"outcome_class": "SUBSET gpu>0_and_valid_rows=0", "n_jobs": len(waste),
                 "gpu_hours": round(sum(fl(r["gpu_seconds"]) for r in waste) / 3600, 2),
                 "valid_rows": 0, "exit_codes_top3": ";".join(
                     f"{k}:{v}" for k, v in collections.Counter(r["exit_code"] for r in waste).most_common(3))})
    with (DATA / "queue_outcome_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("queue outcomes", [(r["outcome_class"], r["n_jobs"], r["gpu_hours"]) for r in rows])


def bo_summary():
    rows = []
    for pat in ("runs/*-bo-*/best.json", "runs/*-turbo-*/best.json"):
        for p in sorted(glob.glob(str(ROOT / pat))):
            d = Path(p).parent
            try:
                b = json.loads(Path(p).read_text(encoding="utf-8"))
                rj = d / "run.json"
                r = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}
            except Exception:
                continue
            rows.append({
                "run": d.name, "status": r.get("status", ""),
                "best_objective": b.get("objective", ""), "best_design": str(b.get("design_hash", ""))[:12],
                "kind": "bo" if "-bo-" in d.name else "turbo",
            })
    # bo_follow arm (Rev6.2 section 4b smoke, budget 3)
    loop = ROOT / "runs/bo_follow/20261211T160728Z-screen-b0a825/loop_report.json"
    if loop.exists():
        j = json.loads(loop.read_text(encoding="utf-8"))
        rows.append({"run": "bo_follow/b0a825 (budget 3 smoke)", "status": "exit 0",
                     "best_objective": 1.97108, "best_design": "1dcb93cb0e6a", "kind": "bo_follow"})
    with (DATA / "bo_run_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["run", "status", "best_objective", "best_design", "kind"])
        w.writeheader(); w.writerows(rows)
    print("bo rows", len(rows))


def installed_summary():
    ic = list(csv.DictReader((DATA / "installed_cases.csv").open(encoding="utf-8")))
    rows = []
    for r in ic:
        m = re.search(r"L_spk=([0-9.]+)", r.get("score_fields_present") or "")
        rows.append({
            "case_id": r["case_id"], "box": r["box"], "woofer": r["woofer_model"],
            "horn_design_hash": r["horn_design_hash"],
            "l_spk": float(m.group(1)) if m else "", "scored_stored": r["scored"],
            "score_source": ("audit_recompute" if "audit recompute" in (r["score_fields_present"] or "")
                             else ("checkin_table" if "CHECKIN" in (r["score_fields_present"] or "")
                                   else ("cases_v2_json" if "cases_v2" in (r["score_fields_present"] or "") else "none"))),
            "replayable_offline": r["replayable_offline"], "blocker": (r["blocker"] or "")[:110],
        })
    rows.sort(key=lambda r: (r["l_spk"] == "", r["l_spk"]))
    with (DATA / "installed_cohort_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("installed rows", len(rows), "scored", sum(1 for r in rows if r["l_spk"] != ""))


if __name__ == "__main__":
    queue_summary(); bo_summary(); installed_summary()
