"""Query run_row_terms.csv (read-only)."""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "run_row_terms.csv"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    by = defaultdict(list)
    for r in rows:
        by[r["label"]].append(r)

    for label, rs in by.items():
        ok = [r for r in rs if r["ok"] == "True"]
        w1 = [r for r in ok if fl(r["w1_worst_rms_deg"]) is not None]
        print(f"\n=== {label}: rows={len(rs)} ok={len(ok)} w1_present={len(w1)}")
        if not w1:
            # fall back to stored objective
            best = sorted(ok, key=lambda r: fl(r["objective"]) or 1e9)[:3]
            for r in best:
                print(f"  bestJ {r['objective'][:9]} n={r['n']} {r['design_hash']} typ={r['typology']} dims={r.get('dims_mm','')}")
            continue
        w1.sort(key=lambda r: fl(r["w1_worst_rms_deg"]))
        print("  top by worst-plane:")
        for r in w1[:6]:
            print(f"   {fl(r['w1_worst_rms_deg']):.4f} H {fl(r['w1_h_mean_deg']):.2f}/{fl(r['w1_h_rms_deg']):.3f} "
                  f"V {fl(r['w1_v_mean_deg']):.2f}/{fl(r['w1_v_rms_deg']):.3f} F {r['fit_A1'][:7]} J {r['J_v11'][:7]} "
                  f"n={r['n']} {r['design_hash']} {r.get('dims_mm','')}")
        # Pareto on F vs worst
        pts = sorted(w1, key=lambda r: (fl(r["fit_A1"]), fl(r["w1_worst_rms_deg"])))
        front = []
        bestw = 1e9
        for r in pts:
            w = fl(r["w1_worst_rms_deg"])
            if w < bestw:
                front.append(r)
                bestw = w
        print("  Pareto F/worst front:", len(front))
        for r in front[:10]:
            print(f"   F {fl(r['fit_A1']):.4f} worst {fl(r['w1_worst_rms_deg']):.3f} {r['design_hash']} {r.get('dims_mm','')}")


if __name__ == "__main__":
    main()

