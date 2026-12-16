"""Size-restriction audit over recent searches (runs since 2026-12-08): do size knobs pin at their bounds, and how big is the size term in J?
Read-only: config.yaml, best.json, search.ndjson."""
import glob, json, re, sys; from pathlib import Path; import numpy as np, pandas as pd, yaml
ROOT = Path(__file__).resolve().parents[4]; rows = []; pen = []
Y = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
for cfgp in sorted(glob.glob(str(ROOT/"runs/202612[01][0-9]T*/config.yaml")) + glob.glob(str(ROOT/"runs/20261208*/config.yaml"))):
    run = Path(cfgp).parent
    if run.name < "20261208": continue
    try: c = yaml.load(open(cfgp, encoding="utf8"), Y)
    except Exception: continue
    B = c.get("bounds") or {}; nd = run/"search.ndjson"
    if not nd.is_file(): continue
    R = []
    for l in open(nd, encoding="utf8"):
        try: R.append(json.loads(l))
        except Exception: pass
    R = [r for r in R if isinstance(r.get("objective"), (int, float)) and r["objective"] < 500]
    if len(R) < 10: continue
    env = ((c.get("brief") or {}).get("envelope") or {}); fit = (c.get("search") or {}).get("fitness")
    best = min(R, key=lambda r: r["objective"]); top = sorted(R, key=lambda r: r["objective"])[:max(3, len(R)//10)]
    for k, b in B.items():
        if not re.search(r"width|height|_L_mm|depth|scale|aperture", k) or not b.get("search", True) or b["hi"] <= b["lo"]: continue
        vals = []
        for r in top:
            p = r.get("params") or r.get("knobs") or {}
            v = p.get(k) if k in p else ((p.get("grid") or {}).get("knobs") or {}).get(k)
            if v is not None: vals.append((v-b["lo"])/(b["hi"]-b["lo"]))
        if vals: rows.append(dict(run=run.name, name=c.get("name"), fitness=fit, knob=k, lo=b["lo"], hi=b["hi"], n_top=len(vals), at_hi=np.mean(np.array(vals) >= .97), at_lo=np.mean(np.array(vals) <= .03), env_w=env.get("max_mouth_w_mm"), util=env.get("max_utilization")))
    for r in top:
        t = r.get("terms") or {}
        sp = t.get("size_penalty", t.get("fit_size_penalty")); u = t.get("size_utilization", t.get("fit_size_utilization"))
        if sp is not None: pen.append(dict(run=run.name, fitness=fit, objective=r["objective"], size_penalty=sp, util=u))
d = pd.DataFrame(rows); p = pd.DataFrame(pen); out = Path(__file__).resolve().parents[1]/"data"
d.to_csv(out/"size_audit_bounds.csv", index=False); p.to_csv(out/"size_audit_penalty.csv", index=False)
print("runs scanned with size knobs:", d.run.nunique(), "| knob-run pairs:", len(d))
s = d[(d.at_hi >= .5) | (d.at_lo >= .5)]
print("pairs where >= half of the top-10% sit at a size bound:", len(s), f"({len(s)/max(1,len(d)):.0%})"); print(s.groupby(["knob"]).agg(n=("run", "count"), at_hi=("at_hi", "mean"), at_lo=("at_lo", "mean")).round(2).to_string())
print(s[["name", "knob", "lo", "hi", "at_hi", "at_lo", "fitness"]].drop_duplicates("name").head(25).to_string())
if len(p):
    p["share"] = p.size_penalty/p.objective.where(p.objective > 0)
    print("\nsize penalty in top-10% rows:", len(p), "| nonzero:", int((p.size_penalty > 0).sum()), "| median share of objective when nonzero:", round(float(p[p.size_penalty > 0].share.median()), 3) if (p.size_penalty > 0).any() else None, "| max util", p.util.max())
