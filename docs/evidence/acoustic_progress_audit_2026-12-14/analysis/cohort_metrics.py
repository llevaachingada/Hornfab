"""Cohort metrics for the 14-day acoustic progress audit (read-only, CPU only).

Inputs
------
data/w1_replay_all.csv   one row per stored verify response replayed under HOME_POLICY_V1
data/design_origin.json  cache: design_hash -> earliest run dir + created_utc (built on first run)

Outputs
-------
data/cohort_designs.csv  deduped per-design table with cohort assignment
data/cohort_metrics.csv  per-cohort distribution summary
data/plots/cohort_worst_ecdf.png
data/plots/cohort_worst_vs_date.png

Cohort rule: a design belongs to the cohort of the EARLIEST run directory (screen or verify)
that contains it, so a Dec replay of a Nov design stays in the Nov cohort.

Window (owner request 2026-12-14): the audit is expanded from 14 days to the last month of
solves, 2026-11-14T00:00Z -> cutoff, while keeping the original 11/30-12/06 and 12/07-12/14 bins
as sub-cohorts so the 14-day question is still answered separately.
"""
from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
PLOTS = DATA / "plots"
CACHE = DATA / "design_origin.json"

CUTOFF = "2026-12-14T13:26:02Z"


def fl(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def mdims(s):
    if not s:
        return None
    try:
        return tuple(float(v) for v in s.split("x"))
    except ValueError:
        return None


def load_replay():
    rows = list(csv.DictReader((DATA / "w1_replay_all.csv").open(encoding="utf-8")))
    keep = {}
    for r in rows:
        h = r["design_hash"]
        if not h:
            continue
        prev = keep.get(h)
        if prev is None:
            keep[h] = r
            continue
        rank = (r["fidelity"] == "verify", -(fl(r["worst_rms_deg"]) or 1e9))
        prank = (prev["fidelity"] == "verify", -(fl(prev["worst_rms_deg"]) or 1e9))
        if rank > prank:
            keep[h] = r
    return list(keep.values())


def build_origin_cache(hashes: set[str]) -> dict:
    if CACHE.exists():
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        if set(cached) >= hashes:
            return cached
    origin: dict[str, dict] = {}
    run_jsons = sorted(ROOT.joinpath("runs").rglob("run.json"))
    for rj in run_jsons:
        base = rj.parent
        try:
            meta = json.loads(rj.read_text(encoding="utf-8"))
        except Exception:
            continue
        created = meta.get("created_utc") or meta.get("started_utc") or ""
        if not created:
            continue
        for tier in ("designs", "verify/designs"):
            d = base / tier
            if not d.is_dir():
                continue
            for child in d.iterdir():
                if child.is_dir() and child.name in hashes:
                    rec = origin.get(child.name)
                    if rec is None or created < rec["created_utc"]:
                        origin[child.name] = {
                            "created_utc": created,
                            "run": base.name,
                            "path": str(base.relative_to(ROOT)),
                        }
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(origin, indent=1, sort_keys=True), encoding="utf-8")
    return origin


def cohort_of(created: str) -> str:
    if not created:
        return "unknown"
    if created < "2026-11-14":
        return "baseline_pre_1114"
    if created < "2026-11-25":
        return "m1_1114_1124"
    if created < "2026-11-30":
        return "m2_1125_1129"
    if created < "2026-12-07":
        return "w1_1130_1206"
    return "w2_1207_cutoff"


COHORTS = ("baseline_pre_1114", "m1_1114_1124", "m2_1125_1129", "w1_1130_1206", "w2_1207_cutoff")
MONTH_COHORTS = ("m1_1114_1124", "m2_1125_1129", "w1_1130_1206", "w2_1207_cutoff")


def percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * q
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] * (hi - k) + sorted_vals[hi] * (k - lo)


def main():
    PLOTS.mkdir(parents=True, exist_ok=True)
    rows = load_replay()
    hashes = {r["design_hash"] for r in rows if r["design_hash"]}
    origin = build_origin_cache(hashes)

    designs = []
    for r in rows:
        h = r["design_hash"]
        o = origin.get(h) or {}
        created = o.get("created_utc") or ""
        worst = fl(r["worst_rms_deg"])
        hm = fl(r["h_mean_deg"])
        vm = fl(r["v_mean_deg"])
        dims = mdims(r["dims_mm"])
        designs.append({
            "design_hash": h,
            "origin_run": o.get("run", ""),
            "created_utc": created,
            "cohort": cohort_of(created),
            "family": r["family"],
            "typology": r["typology"],
            "lineage": r["lineage"],
            "brief_name": r["brief_name"],
            "status": r["status"],
            "reason": r["reason"],
            "h_mean_deg": hm,
            "h_rms_deg": fl(r["h_rms_deg"]),
            "v_mean_deg": vm,
            "v_rms_deg": fl(r["v_rms_deg"]),
            "worst_rms_deg": worst,
            "h_ok": (hm is not None and 75.0 <= hm <= 85.0),
            "v_ok": (vm is not None and 45.0 <= vm <= 55.0),
            "both_ok": (hm is not None and vm is not None and 75.0 <= hm <= 85.0 and 45.0 <= vm <= 55.0),
            "within_4deg": (worst is not None and worst <= 4.0),
            "width_mm": dims[0] if dims else None,
            "height_mm": dims[1] if dims else None,
            "depth_mm": dims[2] if dims else None,
            "recorded_f": fl(r["recorded_f"]),
            "recorded_w1_worst": fl(r["recorded_w1_worst"]),
        })

    fields = list(designs[0].keys())
    with (DATA / "cohort_designs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(designs, key=lambda d: d["created_utc"]))

    # ---- per-cohort summary -------------------------------------------------
    groups = defaultdict(list)
    for d in designs:
        groups[d["cohort"]].append(d)
    groups["month_1114_cutoff"] = [d for c in MONTH_COHORTS for d in groups.get(c, [])]
    summary = []
    for cohort in COHORTS + ("month_1114_cutoff", "unknown"):
        g = groups.get(cohort) or []
        if not g:
            continue
        valid = [d for d in g if d["status"] == "valid" and d["worst_rms_deg"] is not None]
        worst = sorted(d["worst_rms_deg"] for d in valid)
        widths = sorted(d["width_mm"] for d in g if d["width_mm"] is not None)
        rec = {
            "cohort": cohort,
            "n_designs": len(g),
            "n_valid": len(valid),
            "n_unsupported": sum(1 for d in g if d["status"] != "valid"),
            "runs": len({d["origin_run"] for d in g}),
            "date_min": min((d["created_utc"] for d in g if d["created_utc"]), default=""),
            "date_max": max((d["created_utc"] for d in g if d["created_utc"]), default=""),
            "worst_min": worst[0] if worst else None,
            "worst_p10": percentile(worst, 0.10),
            "worst_median": percentile(worst, 0.50),
            "worst_p90": percentile(worst, 0.90),
            "worst_max": worst[-1] if worst else None,
            "frac_both_corridor": sum(1 for d in valid if d["both_ok"]) / len(valid) if valid else None,
            "frac_within_4deg": sum(1 for d in valid if d["within_4deg"]) / len(valid) if valid else None,
            "n_within_4deg": sum(1 for d in valid if d["within_4deg"]),
            "n_both_corridor": sum(1 for d in valid if d["both_ok"]),
            "width_median_mm": percentile(widths, 0.5) if widths else None,
            "width_min_mm": widths[0] if widths else None,
            "frac_width_le_500": sum(1 for w in widths if w <= 500.0) / len(widths) if widths else None,
            "frac_width_le_360": sum(1 for w in widths if w <= 360.0) / len(widths) if widths else None,
            "typologies": ";".join(f"{k}:{v}" for k, v in Counter(d["typology"] or "?" for d in g).most_common(5)),
        }
        summary.append(rec)
        print(json.dumps(rec, default=str))

    with (DATA / "cohort_metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    # ---- plots --------------------------------------------------------------
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from datetime import datetime, timezone

        fig, ax = plt.subplots(figsize=(7.2, 4.2))
        colours = {
            "baseline_pre_1114": "#7f7f7f",
            "m1_1114_1124": "#1f77b4",
            "m2_1125_1129": "#17becf",
            "w1_1130_1206": "#ff7f0e",
            "w2_1207_cutoff": "#2ca02c",
        }
        for cohort in COHORTS:
            vals = sorted(d["worst_rms_deg"] for d in groups.get(cohort, []) if d["worst_rms_deg"] is not None)
            if not vals:
                continue
            n = len(vals)
            ys = [(i + 1) / n for i in range(n)]
            ax.step(vals, ys, where="post", label=f"{cohort} (n={n})", color=colours[cohort])
        ax.set_xlabel("W1 worst-plane RMS (deg)")
        ax.set_ylabel("ECDF")
        ax.set_title("HOME_POLICY_V1 worst-plane RMS by design cohort")
        ax.grid(alpha=0.3)
        ax.legend()
        ax.set_xlim(0, 8)
        fig.tight_layout()
        fig.savefig(PLOTS / "cohort_worst_ecdf.png", dpi=140)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8.0, 4.2))
        for cohort in COHORTS:
            xs, ys = [], []
            for d in groups.get(cohort, []):
                if not d["created_utc"] or d["worst_rms_deg"] is None:
                    continue
                dt = datetime.strptime(d["created_utc"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
                xs.append(dt)
                ys.append(d["worst_rms_deg"])
            ax.scatter(xs, ys, s=12, alpha=0.65, label=cohort, color=colours[cohort])
        ax.set_ylabel("W1 worst-plane RMS (deg)")
        ax.set_title("Worst-plane RMS vs design creation date")
        ax.grid(alpha=0.3)
        ax.legend()
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(PLOTS / "cohort_worst_vs_date.png", dpi=140)
        plt.close(fig)
        print("plots written")
    except Exception as exc:  # pragma: no cover - plotting is optional
        print("plot skipped:", exc)


if __name__ == "__main__":
    main()
