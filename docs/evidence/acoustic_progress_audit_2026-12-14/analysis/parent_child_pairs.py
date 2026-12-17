"""Trace month-window campaign lineage: which run supplied each run's seed, and did it improve.

Scans run directories once to map design_hash -> earliest run (cache: data/design_run_index.json),
then joins run.json seed/best/terms from the frozen run ledger.

Output: data/parent_child_pairs.csv
"""
from __future__ import annotations

import ast
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"
CACHE = DATA / "design_run_index.json"
MONTH_START = "2026-11-14"


def fl(x):
    try:
        v = float(x)
        return v
    except (TypeError, ValueError):
        return None


def day(r):
    for k in ("created_utc", "started_utc", "first_row_utc"):
        ts = r.get(k) or ""
        if len(ts) >= 10:
            return ts[:10]
    return ""


def parse_seed(s):
    try:
        d = ast.literal_eval(s or "")
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def build_index(hashes: set[str]) -> dict:
    if CACHE.exists():
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        if set(cached) >= hashes:
            return cached
    origin: dict[str, dict] = {}
    for rj in sorted((ROOT / "runs").rglob("run.json")):
        base = rj.parent
        try:
            meta = json.loads(rj.read_text(encoding="utf-8"))
        except Exception:
            continue
        created = meta.get("created_utc") or meta.get("started_utc") or ""
        if not created:
            continue
        found_any = False
        for tier in ("designs", "verify/designs"):
            d = base / tier
            if not d.is_dir():
                continue
            for child in d.iterdir():
                if child.is_dir() and child.name in hashes:
                    rec = origin.get(child.name)
                    if rec is None or created < rec["created_utc"]:
                        origin[child.name] = {"created_utc": created, "run": base.name}
                    found_any = True
        # early exit is not safe because the same hash can exist in a later tier
        del found_any
    CACHE.write_text(json.dumps(origin, indent=1, sort_keys=True), encoding="utf-8")
    return origin


def main():
    rows = list(csv.DictReader((DATA / "run_ledger.csv").open(encoding="utf-8")))
    month = [r for r in rows if MONTH_START <= day(r) <= "2026-12-14"]
    seeds = {}
    for r in month:
        s = parse_seed(r.get("seed"))
        h = s.get("design_hash")
        if h:
            seeds[h] = s
    print("month runs", len(month), "unique seed hashes", len(seeds))
    origin = build_index(set(seeds))
    print("seed hashes traced to a run dir", len(origin), "of", len(seeds))

    out = []
    for r in month:
        seed = parse_seed(r.get("seed"))
        sh = seed.get("design_hash")
        if not sh:
            continue
        st = seed.get("terms") or {}
        seed_f = fl(st.get("fit_A1"))
        seed_j = fl(st.get("J_v11")) or fl(st.get("J_acoustic")) or fl(st.get("total"))
        # The run's own search value. seed.objective is the seed evaluated under THIS run's fitness;
        # best.json is the authoritative running best. run.json.best freezes at first finish and is
        # stale after a resume (f95f7c run.json 0.6274 vs best.json 0.5896; b0a825 3.2374 vs 1.9711),
        # so run.json is only the fallback when best.json is absent.
        parent_value = fl(seed.get("objective"))
        best = fl(r.get("best_objective"))
        best_source = "run.json_stale_risk"
        bp = ROOT / (r.get("path") or "") / "best.json"
        if bp.is_file():
            try:
                bj = json.loads(bp.read_text(encoding="utf-8"))
                bv = fl(bj.get("objective"))
                if bv is not None:
                    best = bv
                    best_source = "best.json"
            except Exception:
                pass
        if parent_value is None:
            parent_value = seed_f if r.get("fitness") == "home_w1_v1" else seed_j
        ver = (r.get("objective_version") or "").strip()
        basis = r.get("fitness") or (f"J_v{ver}" if ver else "J_unknown")
        delta = (best - parent_value) if (best is not None and parent_value is not None) else None
        parent = origin.get(sh) or {}
        parent_run = parent.get("run", "")
        out.append({
            "child_run": r["run_id"],
            "child_created": r.get("created_utc", ""),
            "parent_run": parent_run,
            "parent_created": parent.get("created_utc", ""),
            "seed_design_hash": sh,
            "link_type": ("resume" if (r.get("resumes") or "") else ("in_window_parent" if parent_run and parent.get("created_utc", "") >= MONTH_START + "T00" else "external_or_older_seed")),
            "brief": r.get("brief", ""),
            "family": r.get("family", ""),
            "mode": r.get("mode", ""),
            "seed_F": seed_f,
            "seed_J": seed_j,
            "parent_value": parent_value,
            "delta_basis": basis,
            "best_objective": best,
            "best_source": best_source,
            "best_design_hash": r.get("best_design_hash", ""),
            "delta_objective": delta,
            "n_ok": fl(r.get("n_ok")),
            "status": r.get("status", ""),
        })
    fields = list(out[0].keys())
    with (DATA / "parent_child_pairs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    def stats(rs):
        ds = [o["delta_objective"] for o in rs if o["delta_objective"] is not None]
        return (len(rs), len(ds), sum(1 for d in ds if d < -1e-9), sum(1 for d in ds if d > 1e-9))
    print(f"pairs {len(out)}; in-window parent "
          f"{sum(1 for o in out if o['link_type']=='in_window_parent')}; "
          f"resume {sum(1 for o in out if o['link_type']=='resume')}")
    from collections import Counter
    for basis, n in Counter(o["delta_basis"] for o in out).most_common():
        rs = [o for o in out if o["delta_basis"] == basis]
        tot, withd, imp, wor = stats(rs)
        print(f"  basis {basis:14s} pairs {tot:4d} with_delta {withd:4d} improved {imp:4d} worse {wor:4d}")
    print("  stale run.json best rows", sum(1 for o in out if o["best_source"] != "best.json"))
    print("wrote", DATA / "parent_child_pairs.csv")


if __name__ == "__main__":
    main()
