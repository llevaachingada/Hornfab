"""Collect every stored osse_rollback response (one per design dir): knobs, exit, BEM Re z and H/V widths. Read-only."""
import glob, json, sys, csv
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import ROOT
sys.path.insert(0, str(ROOT/"docs/evidence/acoustic_audit_senior_review_2026-12-14/scripts")); from score_12k7 import load, widths
VOID = {"20261214T173611Z-screen-b2e150","20261214T173647Z-screen-bccf9f","20261214T173717Z-screen-6d66af","20261026T020452Z-screen-03ede0","20261025T191415Z-screen-335571","20261121T031239Z-screen-5f5b94"}
out, seen, n, bad = [], set(), 0, 0
Y = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
for c in sorted(glob.glob(str(ROOT/"runs/2026*/config.yaml"))):
    t = open(c, encoding="utf8").read()
    if "osse_rollback" not in t or Path(c).parent.name in VOID: continue
    cfg = yaml.load(t, Y)
    if ((cfg.get("generator") or {}).get("rows") or {}).get("type") != "osse_rollback": continue
    b = cfg.get("brief")
    if not isinstance(b, dict):
        bf = cfg.get("brief_file"); 
        p = Path(bf) if bf and Path(bf).is_absolute() else None
        b = yaml.load(open(p, encoding="utf8"), Y) if p and p.is_file() else {}
    drv = b.get("driver") or {}
    for r in glob.glob(str(Path(c).parent/"designs/*/response.npz")):
        n += 1
        try:
            d = json.load(open(Path(r).parent/"design.json", encoding="utf8")); g = d["params"]["grid"]; kn = g["knobs"]
            gd = g.get("driver") or drv
            r0, a0 = float(gd.get("exit_radius_mm") or g["r0_mm"]), float(gd.get("exit_angle_deg"))
            key = (Path(r).parent.name, r0, a0)
            if key in seen: continue
            seen.add(key); rr = load(r); h, v = widths(rr)
            f = rr.freqs_hz
            rec = dict(run=Path(c).parent.name, design=key[0], r0=r0, a0=a0, knobs=json.dumps(kn), fmin=float(f[0]), fmax=float(f[-1]))
            for q in (640, 800, 900, 1000, 1200, 1600): rec[f"z{q}"] = float(np.interp(np.log(q), np.log(f), rr.z_throat.real)) if f[0] <= q else None
            rec["H"] = json.dumps(h); rec["V"] = json.dumps(v); out.append(rec)
        except Exception as e:
            bad += 1
            if bad < 6: print("skip", r[-70:], repr(e)[:160])
print("responses", n, "unique", len(out), "skipped", bad)
import pickle; pickle.dump(out, open(ROOT/"runs/analysis/crowex_1in_2026-12-14/archive.pkl", "wb"))
from collections import Counter; print(Counter((r["r0"], r["a0"]) for r in out)); print(Counter(len(k) and tuple(sorted(x for x in json.loads(k) if x in("g_k_v","g_s_v","g_throat_hv_ratio","g_v_exp_mm"))) for k in (r["knobs"] for r in out)))
