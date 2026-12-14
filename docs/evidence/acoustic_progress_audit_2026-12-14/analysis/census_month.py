"""Month-window census re-bin from the frozen run ledger (CPU only, read-only).

Reads data/run_ledger.csv (built by census_runs.py) and re-bins runs into the owner-requested
month window 2026-11-14 -> cutoff, keeping the original 14-day bins as sub-bins. It does not
re-scan runs and does not touch dataset/ or runs/.

Outputs: data/census_month.csv, data/census_month.json
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
CUTOFF = "2026-12-14T13:26:02Z"

BINS = [
    ("baseline_pre_1114", "", "2026-11-14", None),
    ("m1_1114_1124", "2026-11-14", "2026-11-25", 264.0),
    ("m2_1125_1129", "2026-11-25", "2026-11-30", 120.0),
    ("w1_1130_1206", "2026-11-30", "2026-12-07", 168.0),
    ("w2_1207_cutoff", "2026-12-07", "9999", 176.4),  # to 2026-12-14T13:26Z
    ("month_1114_cutoff", "2026-11-14", "9999", 728.4),
]


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def run_day(r: dict) -> str:
    """Creation day; falls back to first row timestamp, then the run-directory timestamp prefix."""
    for key in ("created_utc", "started_utc", "first_row_utc"):
        ts = r.get(key) or ""
        if len(ts) >= 10 and ts[:4].isdigit():
            return ts[:10]
    name = Path(r.get("path") or r.get("run_id") or "").name
    if len(name) >= 8 and name[:8].isdigit():
        return f"{name[0:4]}-{name[4:6]}-{name[6:8]}"
    return ""


def binof(day: str) -> str:
    if not day:
        return "unknown"
    for name, lo, hi, _cal in BINS:
        if (not lo or day >= lo) and day < hi:
            return name
    return "unknown"


def main():
    rows = list(csv.DictReader((DATA / "run_ledger.csv").open(encoding="utf-8")))
    # A run belongs to the bin of its creation time; rows after cutoff were already excluded
    # from the ledger by census_runs.py (rows_after_cutoff column records the count).
    groups = {}
    for r in rows:
        g = groups.setdefault(binof(run_day(r)), [])
        g.append(r)
    month_names = ("m1_1114_1124", "m2_1125_1129", "w1_1130_1206", "w2_1207_cutoff")
    groups["month_1114_cutoff"] = [r for n in month_names for r in groups.get(n, [])]
    print("runs without created_utc:", sum(1 for r in rows if not (r.get("created_utc") or "")),
          "| with no date at all:", sum(1 for r in rows if not run_day(r)))

    cal = {b[0]: b[3] for b in BINS}
    out = []
    for name in [b[0] for b in BINS] + ["unknown"]:
        g = groups.get(name) or []
        if not g:
            continue
        def total(key):
            return sum(fl(r[key]) or 0.0 for r in g)
        ok = sum(int(fl(r["n_ok"]) or 0) for r in g)
        bad = sum(int(fl(r["n_not_ok"]) or 0) for r in g)
        cached = sum(int(fl(r["n_cached"]) or 0) for r in g)
        rows_n = sum(int(fl(r["n_rows"]) or 0) for r in g)
        refused = sum(int(fl(r["refusal_kinds"] not in ("", None)) or 0) for r in g)
        status = Counter(r["status"] or "?" for r in g)
        families = Counter(r["family"] or "?" for r in g)
        modes = Counter(r["mode"] or "?" for r in g)
        rec = {
            "bin": name,
            "runs": len(g),
            "runs_with_zero_ok": sum(1 for r in g if int(fl(r["n_ok"]) or 0) == 0),
            "rows": rows_n,
            "ok": ok,
            "not_ok": bad,
            "cached": cached,
            "solve_seconds": round(total("solve_seconds_sum"), 1),
            "solve_hours": round(total("solve_seconds_sum") / 3600.0, 2),
            "gpu_hours_per_100_ok": round(total("solve_seconds_sum") / 3600.0 * 100.0 / ok, 3) if ok else None,
            "wall_hours": None,
            "calendar_hours": cal.get(name),
            "gpu_busy_fraction": (round(total("solve_seconds_sum") / 3600.0 / cal[name], 3)
                                  if cal.get(name) else None),
            "status": dict(status),
            "families": dict(families.most_common(6)),
            "modes": dict(modes),
            "refusal_runs": refused,
            "peak_vram_mb_max": max((fl(r["peak_vram_mb_max"]) or 0.0) for r in g) or None,
        }
        # wall clock: span of row timestamps per run, summed (serial machine assumption)
        wall = 0.0
        have = 0
        for r in g:
            a, b = r.get("first_row_utc") or "", r.get("last_row_utc") or ""
            if not a or not b:
                continue
            from datetime import datetime
            try:
                ta = datetime.strptime(a[:19], "%Y-%m-%dT%H:%M:%S")
                tb = datetime.strptime(b[:19], "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                continue
            wall += max(0.0, (tb - ta).total_seconds())
            have += 1
        rec["wall_hours"] = round(wall / 3600.0, 2) if have else None
        rec["gpu_utilization_est"] = (round(total("solve_seconds_sum") / wall, 3)
                                      if wall > 0 else None)
        out.append(rec)
        print(json.dumps(rec, default=str))

    with (DATA / "census_month.json").open("w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    fields = list(out[0].keys())
    with (DATA / "census_month.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for rec in out:
            w.writerow({k: (json.dumps(v) if isinstance(v, dict) else v) for k, v in rec.items()})
    print("wrote", DATA / "census_month.csv")


if __name__ == "__main__":
    main()
