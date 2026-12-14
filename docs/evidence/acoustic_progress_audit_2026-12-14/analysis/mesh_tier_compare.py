"""Compare screen vs verify tier scores for the same design hash (mesh/grid discrepancy audit).

Walks run design directories once, keeps only hashes seen in the verify replay set, and reads the
small status.json (never meshes/responses). Read-only.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    verify_rows = list(csv.DictReader((DATA / "w1_replay_all.csv").open(encoding="utf-8")))
    hashes = {r["design_hash"] for r in verify_rows}
    print("hashes of interest", len(hashes))

    found = defaultdict(list)
    for base in (ROOT / "runs").glob("*"):
        if not base.is_dir():
            continue
        for tier_dir, tier in ((base / "designs", "screen"), (base / "verify" / "designs", "verify")):
            if not tier_dir.is_dir():
                continue
            for d in tier_dir.iterdir():
                if not d.is_dir() or d.name not in hashes:
                    continue
                st = d / "status.json"
                if not st.exists():
                    continue
                try:
                    s = json.loads(st.read_text(encoding="utf-8"))
                except Exception:
                    continue
                t = s.get("terms") or {}
                found[d.name].append({
                    "design_hash": d.name, "run": base.name, "tier": tier,
                    "w1_worst": fl(t.get("w1_worst_rms_deg")),
                    "F": fl(t.get("fit_A1")), "J": fl(t.get("J_v11")),
                    "objective": fl(s.get("objective")),
                    "n_dof": None,
                })

    rows = []
    for h, lst in found.items():
        lst.sort(key=lambda r: (r["tier"] != "screen", r["run"]))
        base = lst[0]
        for r in lst[1:]:
            if r["w1_worst"] is not None and base["w1_worst"] is not None:
                rows.append({**r, "base_run": base["run"], "base_tier": base["tier"],
                             "base_worst": base["w1_worst"], "delta_worst": r["w1_worst"] - base["w1_worst"]})
    fields = ["design_hash", "run", "tier", "base_run", "base_tier", "w1_worst", "base_worst", "delta_worst", "F", "J", "objective"]
    with (DATA / "tier_duplicates.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    dup = [r for r in rows if abs(r["delta_worst"]) > 1e-9]
    print(f"hashes found {len(found)}, duplicate rows {len(rows)}, different-w1 pairs {len(dup)}")
    if dup:
        ds = sorted(dup, key=lambda r: -abs(r["delta_worst"]))
        for r in ds[:15]:
            print(f"{r['design_hash']} {r['run']} {r['tier']} {r['w1_worst']:.4f} vs {r['base_run']} {r['base_tier']} {r['base_worst']:.4f} delta {r['delta_worst']:+.4f}")
        print("max |delta|", max(abs(r["delta_worst"]) for r in dup))
        print("median |delta|", sorted(abs(r["delta_worst"]) for r in dup)[len(dup)//2])


if __name__ == "__main__":
    main()
