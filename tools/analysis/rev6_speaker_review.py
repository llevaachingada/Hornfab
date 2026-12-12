"""Independent S2 review: speaker score on every stored installed case + required checks.

Lane B review of Rev 6.2 S2 (`hornlab_search/system/speaker_score.py`) against plan §3.2.
CPU only; reads stored fields, never solves. Writes one Markdown evidence file.

    .venv\\Scripts\\python.exe tools/analysis/rev6_speaker_review.py \
        --out docs/evidence/campaign_rev6_2026-12-12/science

Checks:
* every stored case scores and the chosen crossover is the grid minimum (runner-up delta > 0);
* 800-only vs 900-only optimum per case (patched XO grid, same slopes/delays);
* 10 in vs 12 in for the same horn;
* outer height vs L_spk;
* rank correlation of F (home_w1_v1) and of J with L_spk - does the horn score predict the speaker?
* weight sensitivity: drop R_PIR, and +50 % on one term at a time, with the crossover re-chosen
  under each weighting (module NBD_WEIGHTS patched per pass);
* kappa on the EPW 8 calibration set: 0.5 * IQR(L_spk) / IQR(F).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from hornlab_search.system import speaker_score as ss

ROOT = Path(__file__).resolve().parents[2]
WEIGHTS = {"nbd_on": 2.49, "nbd_pir": 2.99, "r_pir": 2.32}
VARIANTS = {
    "base": dict(WEIGHTS),
    "no_r_pir": {"nbd_on": 2.49, "nbd_pir": 2.99, "r_pir": 0.0},
    "nbd_on_x1.5": {**WEIGHTS, "nbd_on": 2.49 * 1.5},
    "nbd_pir_x1.5": {**WEIGHTS, "nbd_pir": 2.99 * 1.5},
    "r_pir_x1.5": {**WEIGHTS, "r_pir": 2.32 * 1.5},
}


def _status(design_dir: Path) -> dict:
    p = design_dir / "status.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _dims(st: dict) -> tuple | None:
    s = st.get("size_feasibility") or {}
    try:
        return (float(s["width_mm"]), float(s["height_mm"]), float(s["depth_mm"]))
    except (KeyError, TypeError, ValueError):
        return None


def spearman(a, b) -> float | None:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 4:
        return None
    ra = np.argsort(np.argsort(a[ok]))
    rb = np.argsort(np.argsort(b[ok]))
    ra = ra - ra.mean()
    rb = rb - rb.mean()
    den = math.sqrt(float(np.sum(ra * ra) * np.sum(rb * rb)))
    return float(np.sum(ra * rb) / den) if den else None


def fmt_rho(v) -> str:
    return "-" if v is None else f"{v:+.3f}"


def iqr(v) -> float | None:
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if v.size < 4:
        return None
    q1, q3 = np.percentile(v, [25, 75])
    return float(q3 - q1)


def score_all(cases, xo_patch=None, weights=None) -> list[dict]:
    old_xo, old_w = ss.XO_FREQS_HZ, dict(ss.NBD_WEIGHTS)
    rows = []
    try:
        if xo_patch is not None:
            ss.XO_FREQS_HZ = tuple(xo_patch)
        if weights is not None:
            ss.NBD_WEIGHTS.clear()
            ss.NBD_WEIGHTS.update(weights)
        for c in cases:
            s = ss.score_case(c)
            d = s.diagnostics
            sdir = Path(d["standalone_response"])
            st = _status(sdir)
            terms = st.get("terms") or {}
            brief = brief_hash = None
            dj = sdir / "design.json"
            if dj.exists():
                g = (json.loads(dj.read_text(encoding="utf-8")).get("generator") or {})
                brief, brief_hash = g.get("brief"), g.get("brief_hash")
            rows.append({
                "case": c.name,
                "brief": brief,
                "brief_hash": brief_hash,
                "fidelity": st.get("mode"),
                "run_root": c.parents[2].name,
                "horn": d.get("design_hash"),
                "box": d.get("box"),
                "epw": d.get("installed_epw"),
                "xo": s.choice.xo_hz,
                "type": s.choice.crossover_type,
                "delay_ms": s.choice.relative_delay_ms,
                "polarity": s.choice.polarity_woofer,
                "l_spk": s.l_spk,
                "l_installed": s.terms.get("l_spk_installed_only"),
                "nbd_on": s.terms.get("nbd_on"),
                "nbd_pir": s.terms.get("nbd_pir"),
                "r_pir": s.terms.get("r_pir"),
                "eq_max_abs": s.terms.get("eq_max_abs_db"),
                "eq_clip_frac": s.terms.get("eq_clipped_fraction"),
                "runner_up": (s.runner_up or {}).get("l_spk"),
                "runner_delta": (s.runner_up or {}).get("delta_l_spk"),
                "f": d.get("f_fitness"),
                "j": terms.get("J_acoustic"),
                "w1_h_mean": terms.get("w1_h_mean_deg"),
                "w1_h_rms": terms.get("w1_h_rms_deg"),
                "w1_v_mean": terms.get("w1_v_mean_deg"),
                "w1_v_rms": terms.get("w1_v_rms_deg"),
                "dims": _dims(st),
            })
    finally:
        ss.XO_FREQS_HZ = old_xo
        ss.NBD_WEIGHTS.clear()
        ss.NBD_WEIGHTS.update(old_w)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="system_runs")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    cases = ss.find_cases(a.root)
    base = score_all(cases)
    by_xo = {str(int(x)): score_all(cases, xo_patch=(x,)) for x in (800.0, 900.0)}
    variants = {name: score_all(cases, weights=w) for name, w in VARIANTS.items() if name != "base"}

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "s2_review_v2.json").write_text(
        json.dumps({"base": base, "only_800": by_xo["800"], "only_900": by_xo["900"],
                    "variants": variants}, indent=1, default=str) + "\n", encoding="utf-8")

    def keyed(rows):
        return {r["case"]: r for r in rows}

    b8, b9 = keyed(by_xo["800"]), keyed(by_xo["900"])
    base_k = keyed(base)
    L = ["# S2 review - speaker score on the stored installed cases", ""]
    L += [f"Cases scored: {len(base)}. CPU only, no solver. Score id `{ss.SPEAKER_SCORE_ID}`.",
          "L_spk = 2.49*NBD_ON + 2.99*NBD_PIR + 2.32*R_PIR over 300-8000 Hz after one common EQ.",
          ""]
    L += ["| case | horn | box | epw | xo/type/delay/pol | L_spk | runner d | EQ clip | F | J | H mean/rms | V mean/rms | W x H x D |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def num(v, fmt="{:.2f}", dash="-"):
        return dash if v is None else fmt.format(v)

    for r in sorted(base, key=lambda r: (r["l_spk"], r["case"])):
        d = r["dims"]
        dims = f"{d[0]:.0f} x {d[1]:.0f} x {d[2]:.0f}" if d else "-"
        L.append(
            f"| `{r['case']}` | `{r['horn']}` | {r['box']} | {num(r['epw'], '{:g}')} | "
            f"{r['xo']:g}/{r['type']}/{r['delay_ms']:+.2f}/{r['polarity']:+.0f} | "
            f"{r['l_spk']:.3f} | {num(r['runner_delta'], '{:.3f}', '0')} | "
            f"{num(r['eq_clip_frac'], '{:.2f}')} | {num(r['f'], '{:.3f}')} | "
            f"{num(r['j'], '{:.3f}')} | "
            f"{num(r['w1_h_mean'], '{:.1f}')}/{num(r['w1_h_rms'])} | "
            f"{num(r['w1_v_mean'], '{:.1f}')}/{num(r['w1_v_rms'])} | {dims} |")

    # --- checks
    deltas = [r["runner_delta"] for r in base if r["runner_delta"] is not None]
    chosen_on_boundary = sum(
        1 for r in base if abs(abs(r["delay_ms"]) - max(ss.DELAYS_MS)) < 1e-9)
    L += ["", "## Grid checks", "",
          f"- runner-up delta min {min(deltas):.4f} (must be > 0): "
          f"{'PASS' if min(deltas) > 0 else 'FAIL'}",
          f"- chosen delay on the +/-0.25 ms boundary: {chosen_on_boundary}/{len(base)} cases "
          "(a boundary optimum means the delay range, not the grid, binds)",
          f"- delay grid {list(ss.DELAYS_MS)} ms; the plan fixes the range, not the resolution.",
          ""]

    # 800 vs 900
    common = sorted(set(b8) & set(b9))
    d800 = [b8[c]["l_spk"] for c in common]
    d900 = [b9[c]["l_spk"] for c in common]
    better800 = sum(1 for x, y in zip(d800, d900) if x < y)
    L += ["## 800 Hz vs 900 Hz (crossover restricted to that one fc, same slopes/delays)", "",
          f"- {len(common)} cases; 800 lower in {better800}, 900 lower in {len(common) - better800}.",
          f"- mean L_spk 800 {np.mean(d800):.3f} vs 900 {np.mean(d900):.3f}; "
          f"median delta (800-900) {np.median(np.array(d800) - np.array(d900)):+.3f} dB.",
          ""]

    # 10 vs 12
    pairs = []
    for r in base:
        if r["box"] == "12in":
            twin = base_k.get(r["case"].replace("__12in", "__10in"))
            if twin:
                pairs.append((r, twin))
    if pairs:
        diffs = [t["l_spk"] - r["l_spk"] for r, t in pairs]
        L += ["## 10 in vs 12 in (same horn)", "",
              f"- {len(pairs)} pairs; mean L_spk(10in) - L_spk(12in) = {np.mean(diffs):+.3f} dB; "
              f"10in better in {sum(1 for d in diffs if d < 0)}/{len(pairs)}.", ""]

    # height
    home = [r for r in base if r.get("brief") == "home_two_way_80x50_xo900_w500_steady"]
    # Deduplicate repeat installed cases to one row per horn+box+fidelity (best L_spk).
    uniq = {}
    for r in home:
        k = (r["horn"], r["box"], r.get("fidelity"))
        if k not in uniq or r["l_spk"] < uniq[k]["l_spk"]:
            uniq[k] = r
    home_u = list(uniq.values())
    L += ["", f"Home-brief subset (d5f27 name) for the F/height/kappa checks: {len(home_u)} unique "
              f"cases ({len(home)} rows).", "",
          "| horn | box | fidelity | L_spk | F | J |", "|---|---|---|---|---|---|"]
    for r in sorted(home_u, key=lambda r: r["l_spk"]):
        L.append(f"| `{r['horn']}` | {r['box']} | {r.get('fidelity')} | {r['l_spk']:.3f} | "
                 f"{num(r['f'], '{:.3f}')} | {num(r['j'], '{:.3f}')} |")
    # F and J are only comparable inside one fidelity tier and one brief.
    # F and J are only comparable inside one fidelity tier and one brief; collapse repeat
    # installed cases of the same horn+box to the best L_spk so one horn cannot dominate.
    hv_map = {}
    for r in home_u:
        if r.get("fidelity") != "verify":
            continue
        k = (r["horn"], r["box"])
        if k not in hv_map or r["l_spk"] < hv_map[k]["l_spk"]:
            hv_map[k] = r
    hv = list(hv_map.values())
    L += ["", f"Verify-tier Home-brief cases used for the F/J rank checks: {len(hv)}.", ""]

    tall = [r for r in home_u if r["box"] == "12in" and r["dims"]]
    if len(tall) >= 6:
        hs = [r["dims"][1] for r in tall]
        ls = [r["l_spk"] for r in tall]
        L += ["## Outer height vs L_spk (12 in cases)", "",
              f"- Spearman(height, L_spk) = {fmt_rho(spearman(hs, ls))} on {len(tall)} cases "
              "(positive means taller scores worse; this is a correlation, not a height effect - "
              "the horns differ in every other knob too).", ""]

    # F and J vs L_spk
    fs = [r["f"] for r in hv]
    js = [r["j"] for r in hv]
    ls = [r["l_spk"] for r in hv]
    L += ["## Does the horn score predict the speaker?", "",
          f"- Spearman(F, L_spk) = {fmt_rho(spearman(fs, ls))} (F is home_w1_v1, the horn-only fitness)",
          f"- Spearman(J, L_spk) = {fmt_rho(spearman(js, ls))} (J is the stored acoustic objective)",
          "- Both are rank associations over a mixed box/driver population; the plan's day-0 loop "
          "must rank on L_spk, not on F or J.", ""]

    # weight sensitivity
    L += ["## Weight sensitivity (crossover re-chosen under each weighting)", "",
          "| variant | Spearman vs base | top-5 membership | mean |dL| |", "|---|---|---|---|"]
    order_base = sorted((r["case"] for r in base), key=lambda c: base_k[c]["l_spk"])[:5]
    for name, rows in variants.items():
        k = keyed(rows)
        common_c = sorted(set(k) & set(base_k))
        rho = spearman([k[c]["l_spk"] for c in common_c], [base_k[c]["l_spk"] for c in common_c])
        top = sorted(common_c, key=lambda c: k[c]["l_spk"])[:5]
        overlap = len(set(top) & set(order_base))
        mad = np.mean([abs(k[c]["l_spk"] - base_k[c]["l_spk"]) for c in common_c])
        L.append(f"| {name} | {'-' if rho is None else f'{rho:+.3f}'} | {overlap}/5 | {mad:.3f} |")

    # kappa
    epw8 = [r for r in hv if r["epw"] == 8.0]
    iqr_l = iqr([r["l_spk"] for r in epw8])
    iqr_f = iqr([r["f"] for r in epw8])
    kappa = (0.5 * iqr_l / iqr_f) if (iqr_l and iqr_f) else None
    L += ["", "## kappa (plan 3.3, EPW 8 calibration set)", "",
          f"- EPW 8 cases: {len(epw8)}; IQR(L_spk) {iqr_l if iqr_l is None else round(iqr_l, 4)}; "
          f"IQR(F) {iqr_f if iqr_f is None else round(iqr_f, 4)}; "
          f"kappa = 0.5*IQR(L)/IQR(F) = {kappa if kappa is None else round(kappa, 4)}." if kappa else
          "- NOT TESTED: too few EPW 8 cases or no F spread.", ""]

    L += ["", "## Limits", "",
          "- The installed fields stop at ~4 kHz; above that the curves are the standalone horn spliced "
          "with one level offset (documented in speaker_score). NBD there is under-sampled.",
          "- The delayed-sum normalisation uses each driver's on-axis magnitude at fc, not a complex "
          "normaliser; the plan's formula does not settle this. The delay grid is 3 points.",
          "- L_spk is not a published preference rating and says nothing about loudness, distortion "
          "or headroom.", ""]
    (a.out / "S2_REVIEW_v2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {a.out / 'S2_REVIEW_v2.md'}")
    print(f"cases {len(base)} kappa {kappa}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
