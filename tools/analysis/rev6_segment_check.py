"""Lane B rev 6.2 segment check (CPU, read-only): seed vs best, eligibility, top rows, bound pinning.

Usage:
    .venv\\Scripts\\python.exe tools\\analysis\\rev6_segment_check.py RUN_DIR [--fitness home_w1_v1]
        [--corridor HLO,HHI,VLO,VHI] [--gate 5] [--top 10]

Reads only `search.ndjson`, `config.yaml` and `run.json` from RUN_DIR. No solve, no GPU lock.
Prints the numbers Lane B's science/SEGMENT_*.md notes quote, so a report can be re-derived byte for
byte.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


def load_rows(run: Path) -> list[dict]:
    path = run / "search.ndjson"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def w1(row: dict) -> dict | None:
    terms = row.get("terms") or {}
    if "w1_worst_rms_deg" not in terms and "w1_h_mean_deg" not in terms:
        return None
    return terms


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--fitness", default="home_w1_v1")
    ap.add_argument("--corridor", default="75,85,45,55")
    ap.add_argument("--gate", type=float, default=5.0, help="speaker gate |mean - target| <= gate")
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args()

    run = args.run
    cfg = yaml.safe_load((run / "config.yaml").read_text(encoding="utf-8"))
    bounds = cfg.get("bounds") or {}
    rows = load_rows(run)
    ok = [r for r in rows if r.get("ok") and r.get("objective") is not None]
    scored = [r for r in ok if (r.get("terms") or {}).get("fitness_id") == args.fitness]
    hlo, hhi, vlo, vhi = (float(x) for x in args.corridor.split(","))

    print(f"run {run.name}  config {cfg.get('name')}  fitness {args.fitness}")
    print(f"rows {len(rows)}  ok {len(ok)}  with {args.fitness} terms {len(scored)}")

    def best(rs):
        rs = [r for r in rs if r.get("objective") is not None]
        return min(rs, key=lambda r: r["objective"]) if rs else None

    def jv11(row: dict):
        value = (row.get("terms") or {}).get("J_v11")
        return "n/a" if value is None else f"{float(value):.4f}"

    seed = rows[0] if rows else None
    if seed is not None and seed.get("objective") is not None:
        print(f"seed n={seed.get('n')} F={seed['objective']:.5f} (J_v11 {jv11(seed)}) "
              f"design {seed.get('design_hash')}")
    top = best(scored)
    if top is not None:
        print(f"best F={top['objective']:.5f} (J_v11 {jv11(top)}) design {top.get('design_hash')} "
              f"at n={top.get('n')}")

    def eligible(r):
        t = r.get("terms") or {}
        return (t.get("w1_h_status") == "valid" and t.get("w1_v_status") == "valid"
                and t.get("w1_h_mean_deg") is not None and t.get("w1_v_mean_deg") is not None
                and hlo <= t["w1_h_mean_deg"] <= hhi and vlo <= t["w1_v_mean_deg"] <= vhi)

    elig = [r for r in scored if eligible(r)]
    ht, vt = (hlo + hhi) / 2, (vlo + vhi) / 2
    gated = [r for r in scored
             if (r.get("terms") or {}).get("w1_h_mean_deg") is not None
             and abs(r["terms"]["w1_h_mean_deg"] - ht) <= args.gate
             and abs(r["terms"]["w1_v_mean_deg"] - vt) <= args.gate]
    print(f"W1-eligible (both planes valid, means in corridor): {len(elig)}")
    if elig:
        e = best(elig)
        t = e["terms"]
        print(f"best eligible F={e['objective']:.5f} design {e.get('design_hash')} "
              f"H {t['w1_h_mean_deg']:.2f}/{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.2f}/"
              f"{t['w1_v_rms_deg']:.2f} worst {t['w1_worst_rms_deg']:.3f}")
    print(f"rows inside the speaker angle gate: {len(gated)}")

    print(f"top {args.top} by F (J_v11 alongside, never ranked):")
    for r in sorted(scored, key=lambda r: r["objective"])[: args.top]:
        t = r.get("terms") or {}
        sf = r.get("size_feasibility") or {}
        print("  {h} F {j:.5f} J_v11 {jv:.4f} H {hm:.2f}/{hr:.2f} V {vm:.2f}/{vr:.2f} worst {w:.3f} "
              "WxHxD {ww:.1f}x{hh:.1f}x{dd:.1f} {fit} {hs}/{vs}".format(
                  h=r.get("design_hash"), j=r["objective"], jv=(r.get("terms") or {}).get("J_v11"),
                  hm=t.get("w1_h_mean_deg", float("nan")), hr=t.get("w1_h_rms_deg", float("nan")),
                  vm=t.get("w1_v_mean_deg", float("nan")), vr=t.get("w1_v_rms_deg", float("nan")),
                  w=t.get("w1_worst_rms_deg", float("nan")),
                  ww=sf.get("width_mm", float("nan")), hh=sf.get("height_mm", float("nan")),
                  dd=sf.get("depth_mm", float("nan")), fit=sf.get("product_fit"),
                  hs=t.get("w1_h_status"), vs=t.get("w1_v_status")))

    ordered = [r for r in scored if isinstance(r.get("n"), int)]
    ordered.sort(key=lambda r: r["n"])
    if len(ordered) >= 20:
        half = len(ordered) // 2
        b1, b2 = best(ordered[:half]), best(ordered[half:])
        if b1 and b2:
            print(f"rule 2 (first {half} vs last {len(ordered) - half}): best F "
                  f"{b1['objective']:.5f} -> {b2['objective']:.5f}; worst-plane "
                  f"{(b1.get('terms') or {}).get('w1_worst_rms_deg'):.4f} -> "
                  f"{(b2.get('terms') or {}).get('w1_worst_rms_deg'):.4f}")

    pin_lo: dict[str, int] = {}
    pin_hi: dict[str, int] = {}
    topn = sorted(scored, key=lambda r: r["objective"])[: args.top]
    for r in topn:
        knobs = (r.get("generator") or {}).get("knobs") or {}
        for key, value in knobs.items():
            b = bounds.get(key)
            if not isinstance(b, dict):
                continue
            lo, hi = float(b.get("lo")), float(b.get("hi"))
            span = hi - lo
            if span <= 0:
                continue
            tol = max(1e-9, 0.01 * span)
            if abs(float(value) - lo) <= tol:
                pin_lo[key] = pin_lo.get(key, 0) + 1
            if abs(float(value) - hi) <= tol:
                pin_hi[key] = pin_hi.get(key, 0) + 1
    print(f"bound pinning in the top {len(topn)} (free knobs only):")
    pinned = False
    for key in sorted(set(pin_lo) | set(pin_hi)):
        lo, hi = pin_lo.get(key, 0), pin_hi.get(key, 0)
        if lo >= max(3, len(topn) // 2) or hi >= max(3, len(topn) // 2):
            pinned = True
            print(f"  {key}: {lo} at lo, {hi} at hi of {len(topn)}")
    if not pinned:
        print("  none")
    free = [k for k, b in bounds.items()
            if isinstance(b, dict) and float(b["lo"]) < float(b["hi"])]
    print(f"free controls ({len(free)}): {free}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
