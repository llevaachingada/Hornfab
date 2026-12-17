"""G2: official W1 replay on stored responses of other horn types (CPU, report-only).

Pool: Explorer DB occurrences whose brief is in the 80x50 / compact355 family, with a stored
response, not a duplicate, and whose declared outer dims fit the Home/compact envelope
(w <= 520, h <= 420, d <= 350 mm). Each stored response is measured once with the official
HOME_POLICY_V1 (the same measurement as `measure_home` in the W1 fitness); rows are grouped by
the run's generator type read from `runs/<run>/config.yaml`, not by the coarse `family` label.

Outputs, under --out:
  G2_REPLAY.json  per-type stats and every in-window / near-miss row
  G2_REPLAY.md    human summary

No GPU, no score change, no new target. Out-of-window designs are reported as measured failures,
never re-targeted. Duplicate physical designs are collapsed for ranking but counted.

    .venv\\Scripts\\python.exe tools/analysis/rev6_g2_census.py \
        --out docs/evidence/campaign_rev6_2026-12-12/science
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np

from hornlab_search.metrics.home_measurement import HOME_POLICY_V1, measure_home

REPO = Path(__file__).resolve().parents[2]
DB = REPO / "runs" / "explorer" / "live.db"
BRIEF_LIKE = ("%80x50%", "%compact355%")
DIMS_MAX_MM = (520.0, 420.0, 350.0)


def gen_label(path: Path) -> str:
    """Generator identity for one run config, from its own YAML text (bounded read)."""
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")[:6000]
    except Exception:
        return "<unreadable>"
    fam = None
    m = re.search(r"^family:\s*(\S+)", txt, re.M)
    if m:
        fam = m.group(1)
    g = re.search(r"^generator:\s*$", txt, re.M)
    if not g:
        if re.search(r"^  grid:\s*$", txt, re.M) and "rows:" in txt:
            return f"{fam or '?'}/native-record"
        return f"{fam or '?'}/-"
    block = txt[g.start():]
    m = re.search(r"\n(?=\S)", block[1:])
    if m:
        block = block[: m.start() + 1]
    # generator.name: typology has profile_h/profile_v directly, no rows block
    nm = re.search(r"^  name:\s*(\S+)", block, re.M)
    name = nm.group(1) if nm else None
    if name == "typology":
        ph = re.search(r"^  profile_h:\s*\n\s+type:\s*(\S+)", block, re.M)
        pv = re.search(r"^  profile_v:\s*\n\s+type:\s*(\S+)", block, re.M)
        return f"{fam or '?'}/typology:{(ph.group(1) if ph else '?')}/{(pv.group(1) if pv else '?')}"
    rows = re.search(r"^  rows:\s*$", block, re.M)
    if rows:
        sub = block[rows.end():]
        t = re.search(r"^    type:\s*(\S+)", sub, re.M)
        if t:
            return f"{fam or '?'}/{t.group(1)}"
    return f"{fam or '?'}/{name or '-'}"


def pool() -> list[dict]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    like = " or ".join("brief_name like ?" for _ in BRIEF_LIKE)
    q = f"""select run, design_hash, tier, dims_json, brief_name, physical_id
            from occurrences
            where has_response=1 and dup_of is null and ({like})"""
    rows = {}
    excluded_dim = 0
    for run, dh, tier, dims, brief, phys in con.execute(q, BRIEF_LIKE):
        try:
            d = json.loads(dims)
            w, h, dep = float(d[0]), float(d[1]), float(d[2])
        except Exception:
            excluded_dim += 1
            continue
        if not (0 < w <= DIMS_MAX_MM[0] and 0 < h <= DIMS_MAX_MM[1] and 0 < dep <= DIMS_MAX_MM[2]):
            excluded_dim += 1
            continue
        rows[(run, dh)] = {"run": str(run), "design_hash": str(dh), "tier": str(tier),
                           "width_mm": w, "height_mm": h, "depth_mm": dep,
                           "brief": str(brief), "physical_id": str(phys)}
    out = []
    for r in rows.values():
        base = REPO / r["run"]
        for rel in (("designs",), ("verify", "designs")):
            p = base.joinpath(*rel, r["design_hash"], "response.npz")
            if p.is_file():
                r["path"] = str(p.relative_to(REPO))
                out.append(r)
                break
    return out, excluded_dim


def replay(path: Path) -> dict:
    try:
        z = np.load(path, allow_pickle=False)
        need = ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db")
        if any(k not in z.files for k in need):
            return {"status": "no_response"}
        m = measure_home(h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"],
                         h_spl_db=z["spl_h_db"], v_freqs_hz=z["freqs_hz"],
                         v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                         policy=HOME_POLICY_V1)
    except Exception as exc:  # typed, never a synthetic number
        return {"status": "error", "reason": repr(exc)[:200]}
    hh, vv = m.h, m.v
    hm = hh.mean.value if hh.mean.status == "valid" else None
    vm = vv.mean.value if vv.mean.status == "valid" else None
    hr = hh.rms.value if hh.rms.status == "valid" else None
    vr = vv.rms.value if vv.rms.status == "valid" else None
    worst = max(hr, vr) if (hr is not None and vr is not None) else None
    return {"status": m.status, "h_status": hh.status, "v_status": vv.status,
            "h_mean": hm, "v_mean": vm, "h_rms": hr, "v_rms": vr, "worst_rms": worst}


def in_window(res: dict) -> bool:
    return (res.get("status") == "valid" and res.get("h_mean") is not None
            and res.get("v_mean") is not None
            and HOME_POLICY_V1.h.angle_lo_deg <= res["h_mean"] <= HOME_POLICY_V1.h.angle_hi_deg
            and HOME_POLICY_V1.v.angle_lo_deg <= res["v_mean"] <= HOME_POLICY_V1.v.angle_hi_deg)


def stats(values) -> dict:
    v = np.asarray([x for x in values if x is not None and np.isfinite(x)], float)
    if v.size == 0:
        return {"n": 0}
    return {"n": int(v.size), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)),
            "min": float(v.min()), "max": float(v.max())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0, help="smoke limit on pooled rows (0 = all)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    rows, excluded_dim = pool()
    if a.limit:
        rows = rows[: a.limit]
    print(f"pool {len(rows)} occurrences with a stored response "
          f"(excluded by dims: {excluded_dim})")

    # one generator label per run
    labels = {}
    for r in rows:
        run = r["run"]
        if run not in labels:
            labels[run] = gen_label(REPO / run / "config.yaml")
        r["type"] = labels[run]

    for i, r in enumerate(rows):
        r.update(replay(REPO / r["path"]))
        if (i + 1) % 500 == 0:
            print(f"  {i + 1}/{len(rows)}")

    # collapse duplicate physical designs for ranking (keep first measured row)
    seen = {}
    for r in rows:
        key = (r["type"], r["physical_id"]) if r["physical_id"] not in ("", "None") else (r["type"], r["run"], r["design_hash"])
        if key in seen:
            seen[key]["duplicates"] = seen[key].get("duplicates", 1) + 1
        else:
            r["duplicates"] = 1
            seen[key] = r
    unique = list(seen.values())

    types = {}
    for t in sorted({r["type"] for r in unique}):
        rs = [r for r in unique if r["type"] == t]
        valid = [r for r in rs if r.get("status") == "valid"]
        win = [r for r in rs if in_window(r)]
        near = []
        for r in valid:
            if in_window(r):
                continue
            fail = []
            if not (HOME_POLICY_V1.h.angle_lo_deg <= r["h_mean"] <= HOME_POLICY_V1.h.angle_hi_deg):
                fail.append(f"H {r['h_mean']:.1f}")
            if not (HOME_POLICY_V1.v.angle_lo_deg <= r["v_mean"] <= HOME_POLICY_V1.v.angle_hi_deg):
                fail.append(f"V {r['v_mean']:.1f}")
            near.append({**r, "fails": ", ".join(fail)})
        near.sort(key=lambda x: x["worst_rms"] if x.get("worst_rms") is not None else 1e9)
        win.sort(key=lambda x: x["worst_rms"] if x.get("worst_rms") is not None else 1e9)
        types[t] = {
            "n": len(rs), "rows_occurrences": sum(r["duplicates"] for r in rs),
            "w1_valid": len(valid), "in_window": len(win),
            "h_censored": sum(1 for r in rs if r.get("h_status") == "censored"),
            "v_censored": sum(1 for r in rs if r.get("v_status") == "censored"),
            "missing": sum(1 for r in rs if r.get("status") in ("no_response", "error")),
            "in_window_worst": stats([r["worst_rms"] for r in win]),
            "top_in_window": [{k: r.get(k) for k in
                               ("run", "design_hash", "tier", "brief", "width_mm", "height_mm",
                                "depth_mm", "h_mean", "h_rms", "v_mean", "v_rms", "worst_rms")}
                              for r in win[:8]],
            "near_misses": [{k: r.get(k) for k in
                             ("run", "design_hash", "brief", "h_mean", "h_rms", "v_mean",
                              "v_rms", "worst_rms", "fails")} for r in near[:8]],
            "near_miss_n": len(near),
        }

    payload = {
        "pool": {"n_occurrences": len(rows), "n_physical": len(unique),
                 "excluded_by_dims": excluded_dim, "brief_like": list(BRIEF_LIKE),
                 "dims_max_mm": list(DIMS_MAX_MM),
                 "policy": "HOME_POLICY_V1",
                 "tiers": dict(Counter(r["tier"] for r in rows))},
        "types": types,
    }
    (a.out / "G2_REPLAY.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")

    L = ["# G2 - official W1 replay on stored responses of other horn types", "",
         f"Pool: {len(rows)} occurrences ({len(unique)} distinct physical designs) from the Explorer DB, "
         f"briefs containing 80x50 or compact355, outer W x H x D <= "
         f"{DIMS_MAX_MM[0]:.0f} x {DIMS_MAX_MM[1]:.0f} x {DIMS_MAX_MM[2]:.0f} mm, one stored response each. "
         f"Excluded by dims: {excluded_dim}. Measurement: HOME_POLICY_V1 (official W1), raw stored cuts.",
         "No GPU, no score change, no new target. Out-of-window rows are measured failures, not retargeted.", "",
         "| generator type | rows (phys) | W1 valid | in window | worst RMS median / p90 / min | near misses |",
         "|---|---:|---:|---:|---|---:|"]
    for t, v in sorted(types.items(), key=lambda kv: (-kv[1]["in_window"], kv[0])):
        w = v["in_window_worst"]
        ws = (f"{w.get('median', float('nan')):.2f} / {w.get('p90', float('nan')):.2f} / "
              f"{w.get('min', float('nan')):.2f}") if w.get("n") else "-"
        L.append(f"| `{t}` | {v['n']} ({v['rows_occurrences']}) | {v['w1_valid']} | "
                 f"{v['in_window']} | {ws} | {v['near_miss_n']} |")
    L += ["", "## Best in-window rows per type", ""]
    for t, v in sorted(types.items(), key=lambda kv: (-kv[1]["in_window"], kv[0])):
        if not v["top_in_window"]:
            continue
        L.append(f"### `{t}`")
        L.append("")
        L.append("| run | design | H mean/rms | V mean/rms | worst | W x H x D | brief |")
        L.append("|---|---|---|---|---:|---|---|")
        for r in v["top_in_window"]:
            L.append(f"| {r['run'].split('/')[-1]} | `{r['design_hash']}` | "
                     f"{r['h_mean']:.1f}/{r['h_rms']:.2f} | {r['v_mean']:.1f}/{r['v_rms']:.2f} | "
                     f"{r['worst_rms']:.2f} | {r['width_mm']:.0f} x {r['height_mm']:.0f} x "
                     f"{r['depth_mm']:.0f} | {r['brief']} |")
        L.append("")
    L += ["## Near misses (both planes valid, at least one mean outside the window)", ""]
    for t, v in sorted(types.items(), key=lambda kv: (-kv[1]["near_miss_n"], kv[0])):
        if not v["near_misses"]:
            continue
        L.append(f"### `{t}` ({v['near_miss_n']} valid out-of-window)")
        L.append("")
        L.append("| design | H mean/rms | V mean/rms | worst | fails | brief |")
        L.append("|---|---|---|---:|---|---|")
        for r in v["near_misses"]:
            L.append(f"| `{r['design_hash']}` | {r['h_mean']:.1f}/{r['h_rms']:.2f} | "
                     f"{r['v_mean']:.1f}/{r['v_rms']:.2f} | {r['worst_rms']:.2f} | "
                     f"{r['fails']} | {r['brief']} |")
        L.append("")
    L += ["## Limits", "",
          "- The window test is the official 80x50 W1 measurement; a design solved under another "
          "target is reported as measured, not as a failure of that design.",
          "- Meshes come from several EPW policies and briefs; this is a census, not one cohort. "
          "Never rank across these rows as if they shared an identity.",
          "- Censored planes stay censored; no mean is filled.",
          "- Duplicate physical designs are collapsed for ranking and counted in the rows column."]
    (a.out / "G2_REPLAY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:20]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
