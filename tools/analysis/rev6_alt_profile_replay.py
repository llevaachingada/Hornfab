"""B5 / App. A.6: alternate-angle replay of compact responses (report-only, CPU).

Applies the six HomePolicy profiles of App. A.6 to the raw stored cuts of compact responses
(outer width <= 355.6 mm) and reports, per profile and outer-width class:

* how many responses have W1 support (status valid) and how many have both plane means inside
  the profile window;
* the worst-plane RMS distribution (median / p90) of the in-window designs;
* support/censor counts per plane.

Contrasts: P1 vs P0 is the pure angle effect (same onsets, V window 55-65 instead of 45-55);
P2 vs P1 is the onset effect at the fixed 55-65 V target.  No causal claim is made across
bands and no target is changed by this script.

Pool: every occurrence in the Explorer DB with a stored response, outer width <= 355.6 mm,
in the compact / 80x50 campaign briefs (the OD-2 question), plus every compact verify row.
The pool and its exclusions are reported, not silently widened to the whole archive.

    .venv\\Scripts\\python.exe tools/analysis/rev6_alt_profile_replay.py \
        --out docs/evidence/campaign_rev6_2026-12-12/science
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np

from hornlab_search.metrics.home_measurement import HomePolicy, PlanePolicy, measure_home

REPO = Path(__file__).resolve().parents[2]
DB = REPO / "runs" / "explorer" / "live.db"
BRIEF_FILTERS = ("room_landscape", "compact", "reseed_rosse", "rd2c", "hyb_ba")
WIDTH_CLASSES = (("le285", 0.0, 285.0), ("285_325", 285.0, 325.0), ("325_355.6", 325.0, 355.7))

PROFILES = {
    "P0_home":     ((900, 8000, 75, 85), (1600, 8000, 45, 55)),
    "P1_80x60":    ((900, 8000, 75, 85), (1600, 8000, 55, 65)),
    "P2_80x60_on": ((1200, 8000, 75, 85), (1800, 8000, 55, 65)),
    "P3_90x60":    ((1200, 8000, 85, 95), (1800, 8000, 55, 65)),
    "P4_90x70":    ((1400, 8000, 85, 95), (2000, 8000, 65, 75)),
    "P5_100x70":   ((1400, 8000, 95, 105), (2000, 8000, 65, 75)),
}


def policy(spec) -> HomePolicy:
    return HomePolicy(h=PlanePolicy(*spec[0]), v=PlanePolicy(*spec[1]))


def pool() -> list[dict]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    q = """select run, design_hash, tier, dims_json, brief_name
           from occurrences where has_response=1 and dims_json is not null"""
    rows = {}
    for run, dh, tier, dims, brief in con.execute(q):
        try:
            w = float(json.loads(dims)[0])
        except Exception:
            continue
        if not (0.0 < w <= 355.6):
            continue
        b = brief or ""
        if tier == "verify" or any(s in b for s in BRIEF_FILTERS):
            rows[(run, dh)] = {"run": run, "design_hash": dh, "tier": tier, "width_mm": w, "brief": b}
    out = []
    for r in rows.values():
        base = REPO / r["run"]
        for rel in (("designs",), ("verify", "designs")):
            p = base.joinpath(*rel, r["design_hash"], "response.npz")
            if p.is_file():
                r["path"] = str(p.relative_to(REPO))
                out.append(r)
                break
    return out


def replay(path: Path, pol: HomePolicy) -> dict:
    try:
        z = np.load(path, allow_pickle=False)
        need = ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db")
        if any(k not in z.files for k in need):
            return {"status": "no_response"}
        m = measure_home(h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
                         v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                         policy=pol)
    except Exception as exc:  # typed
        return {"status": "error", "reason": repr(exc)[:200]}
    h, v = m.h, m.v
    hm = h.mean.value if h.mean.status == "valid" else None
    vm = v.mean.value if v.mean.status == "valid" else None
    hr = h.rms.value if h.rms.status == "valid" else None
    vr = v.rms.value if v.rms.status == "valid" else None
    worst = max(x for x in (hr, vr) if x is not None) if (hr is not None and vr is not None) else None
    return {
        "status": m.status, "h_status": h.status, "v_status": v.status,
        "h_mean": hm, "v_mean": vm, "h_rms": hr, "v_rms": vr, "worst_rms": worst,
    }


def in_window(res: dict, pol: HomePolicy) -> bool:
    return (res.get("status") == "valid" and res.get("h_mean") is not None and res.get("v_mean") is not None
            and pol.h.angle_lo_deg <= res["h_mean"] <= pol.h.angle_hi_deg
            and pol.v.angle_lo_deg <= res["v_mean"] <= pol.v.angle_hi_deg)


def stats(values) -> dict:
    v = np.asarray([x for x in values if x is not None and np.isfinite(x)], float)
    if v.size == 0:
        return {"n": 0}
    return {"n": int(v.size), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)),
            "min": float(v.min()), "max": float(v.max())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = pool()
    print(f"pool {len(rows)} compact occurrences")

    results = {name: [] for name in PROFILES}
    for i, r in enumerate(rows):
        p = REPO / r["path"]
        for name, spec in PROFILES.items():
            res = replay(p, policy(spec))
            results[name].append({**{k: r[k] for k in ("run", "design_hash", "tier", "width_mm")}, **res})
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(rows)}")

    table = {}
    for name, spec in PROFILES.items():
        pol = policy(spec)
        rs = results[name]
        valid = [x for x in rs if x.get("status") == "valid"]
        win = [x for x in rs if in_window(x, pol)]
        table[name] = {
            "policy": {"h": list(spec[0]), "v": list(spec[1])},
            "n": len(rs), "w1_valid": len(valid), "in_window": len(win),
            "h_censored": sum(1 for x in rs if x.get("h_status") == "censored"),
            "v_censored": sum(1 for x in rs if x.get("v_status") == "censored"),
            "h_missing": sum(1 for x in rs if x.get("h_status") in ("missing", "no_response", "error")),
            "v_missing": sum(1 for x in rs if x.get("v_status") in ("missing", "no_response", "error")),
            "worst_rms_in_window": stats([x["worst_rms"] for x in win]),
            "by_class": {
                cname: {
                    "n": sum(1 for x in rs if lo < x["width_mm"] <= hi),
                    "valid": sum(1 for x in rs if lo < x["width_mm"] <= hi and x.get("status") == "valid"),
                    "in_window": sum(1 for x in rs if lo < x["width_mm"] <= hi and in_window(x, pol)),
                } for cname, lo, hi in WIDTH_CLASSES
            },
        }

    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    del con
    payload = {"pool": {"n": len(rows), "brief_filters": list(BRIEF_FILTERS),
                        "tiers": dict(Counter(r["tier"] for r in rows)),
                        "width_classes_mm": [[c[0], c[1], c[2]] for c in WIDTH_CLASSES]},
               "profiles": table}
    (a.out / "ALT_PROFILE_REPLAY.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")

    L = ["# B5 / A.6 - alternate-angle replay of compact responses (report-only)", "",
         f"Pool: {len(rows)} compact occurrences (outer width <= 355.6 mm) from the Explorer DB, "
         f"tiers {dict(Counter(r['tier'] for r in rows))}, briefs matching {list(BRIEF_FILTERS)} plus every "
         "compact verify row. P0 is the official profile; P1-P5 are report-only and change no stored result.",
         "", "| profile | H band/window | V band/window | W1 valid | in-window | worst RMS median / p90 | <=285 | 285-325 | 325-355.6 |",
         "|---|---|---|---:|---:|---|---:|---:|---:|"]
    for name, spec in PROFILES.items():
        t = table[name]
        w = t["worst_rms_in_window"]
        ws = f"{w.get('median', float('nan')):.2f} / {w.get('p90', float('nan')):.2f}" if w.get("n") else "-"
        L.append(f"| {name} | H {spec[0][0]}-{spec[0][1]} Hz, {spec[0][2]}-{spec[0][3]} | "
                 f"V {spec[1][0]}-{spec[1][1]} Hz, {spec[1][2]}-{spec[1][3]} | "
                 f"{t['w1_valid']} | {t['in_window']} | {ws} | "
                 f"{t['by_class']['le285']['in_window']}/{t['by_class']['le285']['n']} | "
                 f"{t['by_class']['285_325']['in_window']}/{t['by_class']['285_325']['n']} | "
                 f"{t['by_class']['325_355.6']['in_window']}/{t['by_class']['325_355.6']['n']} |")
    L += ["", "## Support / censor", "",
          "| profile | H censored | V censored | H missing | V missing |", "|---|---:|---:|---:|---:|"]
    for name in PROFILES:
        t = table[name]
        L.append(f"| {name} | {t['h_censored']} | {t['v_censored']} | {t['h_missing']} | {t['v_missing']} |")
    L += ["", "## Contrasts", "",
          "- P1 vs P0 is the pure angle effect (same 900/1600 Hz onsets; V window 45-55 -> 55-65).",
          "- P2 vs P1 is the onset effect at the fixed 55-65 V target (V onset 1600 -> 1800 Hz).",
          "- No causal claim is made across bands: a wider target at a later onset is a different "
          "measurement, not evidence that the horn changed.", "",
          "Limits: the pool is the compact / 80x50 campaign census available with raw cuts, not the whole "
          "archive. Width is the stored outer dimension. A censored plane is reported as censored, never "
          "filled with a number."]
    (a.out / "ALT_PROFILE_REPLAY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
