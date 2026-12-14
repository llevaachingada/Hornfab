import pickle, json, sys; from pathlib import Path
import numpy as np; from scipy.stats import spearmanr
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *
rec = pickle.load(open(ROOT/"runs/analysis/crowex_1in_2026-12-14/archive2.pkl","rb")); rng = np.random.default_rng(1)
test = [r for r in rec if r["run"].startswith("20261214T17")]; pool = [r for r in rec if r not in test]; S = [pool[i] for i in rng.choice(len(pool), 500, False)]
Q = (800, 900, 1000, 1200); B = np.array([[r[f"z{q}"] if r[f"z{q}"] is not None else np.nan for q in Q] for r in S]); r0 = np.array([r["r0"] for r in S])
geo = {}
for nm, fn in (("plane", area), ("cap", area_cap)): geo[nm] = [fn(*marches(json.loads(r["knobs"]), r["r0"], r["a0"])) for r in S]
for nm in geo:
    for g in (1, .6, .4, .25, .1, 0):
        P = np.array([zt2(z, A, Q, g).real for z, A in geo[nm]])
        print(nm, g, " ".join(f"{q}: rho {spearmanr(P[:,i],B[:,i],nan_policy='omit')[0]:.2f} bias {np.nanmean(B[:,i]-P[:,i]):+.3f} sd {np.nanstd(B[:,i]-P[:,i]):.3f} |" for i, q in enumerate(Q)))
for r in test:
    g = marches(json.loads(r["knobs"]), r["r0"], r["a0"]); print(r["r0"], r["a0"], "BEM", [round(r[f"z{q}"],2) for q in Q], "cap g.25", zt2(*area_cap(*g), Q, .25).real.round(2), "cap g0", zt2(*area_cap(*g), Q, 0).real.round(2), "cap g.4", zt2(*area_cap(*g), Q, .4).real.round(2))
