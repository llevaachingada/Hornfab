"""Webster proxy versus stored BEM Re z, and wall readouts versus stored HF widths, over the archive."""
import pickle, json, math, sys, warnings
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *
warnings.filterwarnings("ignore")
W = ROOT/"runs/analysis/crowex_1in_2026-12-14"; rec = pickle.load(open(W/"archive.pkl","rb")); fail = 0
Q = (640,800,900,1000,1200,1600)
for r in rec:
    try:
        ph, ms = marches(json.loads(r["knobs"]), r["r0"], r["a0"]); z, A = area(ph, ms); p = zt(z, A, Q).real
        r.update({f"p{q}": float(v) for q, v in zip(Q, p)}); r["W"], r["Hh"], r["D"], r["front"] = extents(ph, ms)
        r["wh20"], r["wh30"] = wall(ms[0]); r["wv15"], r["wv20"] = wall(ms[-1], (15, 20)); r["Am"] = A[-1]*1e4
    except Exception as e: fail += 1; r["p900"] = None
pickle.dump(rec, open(W/"archive2.pkl","wb")); print("proxy failed", fail)
ok = [r for r in rec if r.get("p900") is not None]
for q in Q:
    for lo, hi, n in ((0,50,"r18"),(20,50,"r25")):
        s = [r for r in ok if r[f"z{q}"] is not None and ((r["r0"]>20)==(n=="r25"))]
        a = np.array([r[f"z{q}"] for r in s]); b = np.array([r[f"p{q}"] for r in s]); m = np.isfinite(a)&np.isfinite(b)
        a, b = a[m], b[m]; c = np.polyfit(b, a, 1); print(q, n, len(a), "rho %.2f"%spearmanr(a,b)[0], "bem-proxy mean %+.3f sd %.3f"%(np.mean(a-b), np.std(a-b)), "fit %.2fx%+.2f resid %.3f"%(c[0],c[1],np.std(a-np.polyval(c,b))))
for r in ok:
    if r["run"].startswith("20261214T17"): print(r["r0"], r["a0"], "BEM", [round(r[f"z{q}"],2) for q in Q], "proxy", [round(r[f"p{q}"],2) for q in Q], [round(r[k],1) for k in ("W","Hh","D","front","wh20","wh30","wv15","wv20")])
