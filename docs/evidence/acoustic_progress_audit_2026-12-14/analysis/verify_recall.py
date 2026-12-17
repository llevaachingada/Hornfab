"""Screen->verify recall and rank agreement for every run that has both tiers (CPU, read-only).

For each run with verify/designs/*, join the same design's screen status.json (same run, designs/)
and compare the recorded F / worst-plane values. Computes:
- n paired, mean/median absolute delta, sign split
- Spearman rank correlation over paired designs (F and worst)
- top-k overlap for k=1,3,5 by F
- rank of the eventual verify best in the screen ordering (and vice versa)
- any design whose pass/fail status against the 4 deg gate flips between tiers

Output: data/verify_recall.csv, data/verify_recall_summary.json
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"


def fl(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def rank(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    out = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[order[k]] = avg
        i = j + 1
    return out


def spearman(a, b):
    if len(a) < 3:
        return None
    ra, rb = rank(a), rank(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else None


def read_status(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    t = d.get("terms") or {}
    return {
        "F": fl(t.get("fit_A1")),
        "worst": fl(t.get("w1_worst_rms_deg")),
        "J": fl(t.get("J_v11")),
        "objective": fl(d.get("objective")),
    }


def main():
    rows = []
    summary = []
    for run_dir in sorted((ROOT / "runs").rglob("*")):
        vd = run_dir / "verify" / "designs"
        if not vd.is_dir():
            continue
        pairs = []
        for d in vd.iterdir():
            if not d.is_dir():
                continue
            sdir = run_dir / "designs" / d.name
            if not sdir.is_dir():
                continue
            sv = read_status(d / "status.json")
            ss = read_status(sdir / "status.json")
            if sv and ss:
                pairs.append((d.name, ss, sv))
        if len(pairs) < 2:
            continue
        # prefer F when both tiers carry it, else worst
        use_f = all(p[1].get("F") is not None and p[2].get("F") is not None for p in pairs)
        key = "F" if use_f else "worst"
        valid = [p for p in pairs if p[1].get(key) is not None and p[2].get(key) is not None]
        if len(valid) < 2:
            continue
        d_screen = [p[1][key] for p in valid]
        d_verify = [p[2][key] for p in valid]
        deltas = [v - s for s, v in zip(d_screen, d_verify)]
        rho = spearman(d_screen, d_verify)
        # top-k overlap
        def topk(vals, k):
            return {i for i in sorted(range(len(vals)), key=lambda i: vals[i])[:k]}
        overlaps = {}
        for k in (1, 3, 5):
            if len(valid) >= k:
                overlaps[f"top{k}"] = len(topk(d_screen, k) & topk(d_verify, k)) / k
        # rank of verify-best in screen ordering
        ib = min(range(len(d_verify)), key=lambda i: d_verify[i])
        rank_screen_of_verify_best = sorted(range(len(d_screen)), key=lambda i: d_screen[i]).index(ib) + 1
        # gate flips at 4 deg worst-plane
        flips = 0
        if all(p[1]["worst"] is not None and p[2]["worst"] is not None for p in pairs):
            for _, s, v in pairs:
                if (s["worst"] <= 4.0) != (v["worst"] <= 4.0):
                    flips += 1
        rec = {
            "run": run_dir.name,
            "n_pairs": len(valid),
            "key": key,
            "mean_delta": sum(deltas) / len(deltas),
            "median_delta": sorted(deltas)[len(deltas) // 2],
            "n_better_verify": sum(1 for x in deltas if x < -1e-9),
            "n_worse_verify": sum(1 for x in deltas if x > 1e-9),
            "spearman": rho,
            "top1_overlap": overlaps.get("top1"),
            "top3_overlap": overlaps.get("top3"),
            "top5_overlap": overlaps.get("top5"),
            "rank_of_verify_best_in_screen": rank_screen_of_verify_best,
            "gate4_flips": flips,
        }
        summary.append(rec)
        for (h, s, v) in pairs:
            rows.append({"run": run_dir.name, "design_hash": h,
                         "screen_F": s.get("F"), "verify_F": v.get("F"),
                         "screen_worst": s.get("worst"), "verify_worst": v.get("worst"),
                         "screen_J": s.get("J"), "verify_J": v.get("J")})

    with (DATA / "verify_recall.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (DATA / "verify_recall_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    print("runs with tier pairs", len(summary), "paired designs", len(rows))
    for r in sorted(summary, key=lambda x: -(x["n_pairs"])):
        print(f"{r['run'][:38]:38s} n={r['n_pairs']:3d} key={r['key']:5s} "
              f"rho={r['spearman'] if r['spearman'] is None else round(r['spearman'],3)} "
              f"top3={r['top3_overlap']} best_rank_screen={r['rank_of_verify_best_in_screen']:2d} "
              f"flips4={r['gate4_flips']} d_med={r['median_delta']:+.3f}")
    agg = [r for r in summary if r["spearman"] is not None]
    if agg:
        print("mean spearman", round(sum(r["spearman"] for r in agg) / len(agg), 3),
              "| mean top3 overlap", round(sum(r["top3_overlap"] for r in agg) / len(agg), 3))


if __name__ == "__main__":
    main()
