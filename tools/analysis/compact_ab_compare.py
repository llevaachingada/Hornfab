r"""Compare compact_replay outputs of two briefs (A/B): per-family bests, size vs acoustic trade-off, FAV-010 reference.

    .venv\Scripts\python.exe -B -m tools.analysis.compact_ab_compare --a DIR_A --b DIR_B --out FILE.md
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np

KEYS = ("cov_profile", "load", "flat", "flat_cv", "rip", "dislope", "di_roughness", "cd_lw", "cd_di_std", "cd_nacc", "offaxis_smooth")


def load(d):
    rows = [json.loads(l) for l in (Path(d) / "replay.jsonl").read_text().splitlines() if l.strip()]
    return {r["design_hash"]: r for r in rows if r["status"] == "ok"}, json.loads((Path(d) / "meta.json").read_text())


def fam(r):
    return f"{r['family']}|{(r['config'] or '').split('__')[0].rsplit('_s', 1)[0]}"


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--out", type=Path, required=True); a = ap.parse_args(argv)
    A, ma = load(a.a); B, mb = load(a.b)
    hashes = sorted(set(A) & set(B))
    f = lambda v, n=2: "-" if v is None else (f"{v:.{n}f}" if isinstance(v, (float, int)) and not isinstance(v, bool) else str(v))
    L = [f"# A/B compact replay: {ma['brief_name']} vs {mb['brief_name']}", "",
         f"Same {len(hashes)} stored responses, CPU replay, no solve. Box {ma['box_mm']} (hard {ma['hard_ceiling']}x). "
         "J_ac = replayed acoustic J; size cost = ((u-1)/0.05)^2 over the box, separate.", ""]
    dA = np.array([A[h]["J_acoustic"] for h in hashes]); dB = np.array([B[h]["J_acoustic"] for h in hashes])
    L += [f"J_ac(B) - J_ac(A): median {np.median(dB - dA):+.3f}, p10 {np.percentile(dB - dA, 10):+.3f}, p90 {np.percentile(dB - dA, 90):+.3f}; "
          f"Spearman rank agreement {float(np.corrcoef(np.argsort(np.argsort(dA)), np.argsort(np.argsort(dB)))[0, 1]):.3f}", ""]
    groups = {}
    for h in hashes:
        groups.setdefault(fam(A[h]), []).append(h)
    L += ["## Best per family/campaign (by J_ac under each brief; size u vs the 400x340x250 box)", "",
          "| family / campaign | n | best A J_ac | its u | best B J_ac | its u | best in-ceiling A J_total | best in-ceiling B J_total | smallest u in group |",
          "|---|---|---|---|---|---|---|---|---|"]
    order = sorted(groups, key=lambda g: min(B[h]["J_acoustic"] for h in groups[g]))
    for g in order:
        hs = groups[g]
        ba = min(hs, key=lambda h: A[h]["J_acoustic"]); bb = min(hs, key=lambda h: B[h]["J_acoustic"])
        inA = [A[h]["J_total"] for h in hs if A[h]["size_utilization"] is not None and A[h]["size_utilization"] <= 1.1]
        inB = [B[h]["J_total"] for h in hs if B[h]["size_utilization"] is not None and B[h]["size_utilization"] <= 1.1]
        us = [A[h]["size_utilization"] for h in hs if A[h]["size_utilization"] is not None]
        L.append(f"| {g} | {len(hs)} | {A[ba]['J_acoustic']:.3f} | {f(A[ba]['size_utilization'])} | {B[bb]['J_acoustic']:.3f} | "
                 f"{f(B[bb]['size_utilization'])} | {f(min(inA) if inA else None)} | {f(min(inB) if inB else None)} | {f(min(us) if us else None)} |")
    L += ["", "## Term contributions of selected designs (A | B); terms are the brief's normalized term values", ""]
    pick = []
    for g in order[:8]:
        pick.append(min(groups[g], key=lambda h: B[h]["J_acoustic"]))
    small = sorted([h for h in hashes if (A[h]["size_utilization"] or 9) <= 1.1], key=lambda h: B[h]["J_total"])[:3]
    for h in pick + [x for x in small if x not in pick]:
        ra, rb = A[h], B[h]
        L.append(f"### {h} {ra['config']} ({ra['family']}) {f(ra['size_W_mm'],0)}x{f(ra['size_H_mm'],0)}x{f(ra['size_D_mm'],0)} mm u {f(ra['size_utilization'])}")
        L.append(f"J_ac A {ra['J_acoustic']:.3f} | B {rb['J_acoustic']:.3f}; size cost {f(ra['size_cost'])}; J_total A {f(ra['J_total'])} | B {f(rb['J_total'])}; "
                 f"V onset (in corridor to 8k) A {f(ra.get('v_onset_hz', ra.get('v_onset_50_70_hz')),0)}; V bw @1.2k {f(ra['v_bw_1200'],0)}; H waist {f(ra['h_waist_min_deg_0p7_1p2k'],0)}; "
                 f"V pinch/rebound {f(ra.get('v_pinch_rebound_deg'),0)} deg; lfp50 {f(ra['terms']['lfp50_hz'],0)} Hz")
        L.append("| term | " + " | ".join(KEYS) + " |"); L.append("|---|" + "---|" * len(KEYS))
        L.append("| A | " + " | ".join(f(ra["terms"].get(k), 3) for k in KEYS) + " |")
        L.append("| B | " + " | ".join(f(rb["terms"].get(k), 3) for k in KEYS) + " |"); L.append("")
    a.out.write_text("\n".join(L) + "\n"); print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
