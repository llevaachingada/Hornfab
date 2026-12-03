"""WP0 cohort/support census for the woofer-matched-directivity handoff (2026-12-02).

Read-only. Loads one pinned Explorer generation and counts how many archived occurrences have
enough stored frequency samples to evaluate a level and a slope metric on a declared band.
No response.npz is opened, no solve, no mesher, no BL.

Run from the repo root:
  .venv/Scripts/python.exe -B docs/evidence/woofer_matched_directivity_2026-12-02/census_support.py
"""
from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

GEN = "20261202T041828Z-9eea76d0b9"
ROOT = Path("runs/explorer")
OUT = Path("docs/evidence/woofer_matched_directivity_2026-12-02/wp0_cohort_census.json")


def main() -> int:
    snap = json.load(gzip.open(ROOT / f"snapshot-{GEN}.json.gz", "rt", encoding="utf-8"))
    obs = snap["observations"]
    z = np.load(ROOT / f"snapshot-{GEN}.curves.npz")
    grids, row_grid = {}, {}
    for gid in {k.split("__")[0] for k in z.files}:
        g = {k.split("__", 1)[1]: z[k] for k in z.files if k.startswith(gid + "__")}
        grids[gid] = g
        for pos, i in enumerate(g["rows"].tolist()):
            row_grid[int(i)] = gid

    # distance None is a distinct "no distance" cohort, never 0 m
    def cohort(o: dict) -> str:
        d = (o.get("features") or {}).get("distance_m")
        return "no-distance" if d is None else f"{float(d):g} m"

    def fam(o: dict) -> str:
        return o.get("family") or "?"

    record = {
        "generation": GEN,
        "generated_from": "runs/explorer snapshot + curves (read-only)",
        "observations": len(obs),
        "rows_with_curves": len(row_grid),
        "grids": {},
        "support": {},
        "cohorts": {},
    }
    for gid, g in sorted(grids.items()):
        f = np.asarray(g["freqs"], dtype=float)
        gaps = np.diff(np.log2(f)) if f.size > 1 else np.array([])
        record["grids"][gid] = {
            "n_freqs": int(f.size),
            "f_lo_hz": float(f[0]) if f.size else None,
            "f_hi_hz": float(f[-1]) if f.size else None,
            "max_gap_octaves": float(gaps.max()) if gaps.size else None,
            "median_gap_octaves": float(np.median(gaps)) if gaps.size else None,
            "rows": int(g["rows"].size),
        }

    for half in (1.0 / 3.0, 1.0 / 2.0):
        key = f"half_octaves_{half:.4f}"
        record["support"][key] = {}
        for fc in (800, 900, 1000, 1100):
            lo, hi = fc / 2.0**half, fc * 2.0**half
            n3 = n5 = 0
            by_cohort: Counter = Counter()
            for i, gid in row_grid.items():
                f = np.asarray(grids[gid]["freqs"], dtype=float)
                n = int(((f >= lo) & (f <= hi)).sum())
                o = obs[i]
                if n >= 3:
                    n3 += 1
                    by_cohort[f"{cohort(o)} | {fam(o)}"] += 1
                if n >= 5:
                    n5 += 1
            record["support"][key][str(fc)] = {
                "band_hz": [round(lo, 3), round(hi, 3)],
                "rows_ge_3_samples": n3,
                "rows_ge_5_samples": n5,
                "rows_ge_3_by_cohort": dict(by_cohort),
            }

    for o in obs:
        record["cohorts"][f"{cohort(o)} | {fam(o)}"] = record["cohorts"].get(
            f"{cohort(o)} | {fam(o)}", 0) + 1

    OUT.write_text(json.dumps(record, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
    for half in ("half_octaves_0.3333", "half_octaves_0.5000"):
        print(half)
        for fc, row in record["support"][half].items():
            print(f"  fc={fc:>5} band={row['band_hz']} >=3:{row['rows_ge_3_samples']:6d} "
                  f">=5:{row['rows_ge_5_samples']:5d}")
    print("grids (max stored log-gap, oct):")
    for gid, g in sorted(record["grids"].items(), key=lambda kv: -kv[1]["rows"])[:6]:
        print(f"  {gid} n={g['n_freqs']:3d} rows={g['rows']:6d} "
              f"f={g['f_lo_hz']:.0f}-{g['f_hi_hz']:.0f} maxgap={g['max_gap_octaves']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
