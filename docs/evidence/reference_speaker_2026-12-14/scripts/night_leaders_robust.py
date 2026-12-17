"""Refined robust search on the top 3 speaker-solved rows (by speaker_v1 objective) of the 12C / 10C f9e06 searches. 28-pt installed SCREEN cases, read-only cache; not pooled with 51-pt cases."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import x04_r1_bracket as X; from modes import *; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
ROOT = Path("C:/Users/hunte/Hrns/hornlab-search"); S = {"12C": ("20261215T052534Z-screen-a1f13c", "6cde1198373b3769"), "10C": ("20261215T075608Z-screen-6247e2", "cb44021218a16671")}
def top(s):
    run = S[s][0]; out = {}
    for l in open(ROOT/"runs"/run/"search.ndjson"):
        x = json.loads(l); h, J = x.get("design_hash"), x.get("objective"); d = list((ROOT/"cache/speaker_cases").glob(f"*/{h}")) if x.get("ok") and J is not None else []
        if d: out[h] = (J, str(d[0]))
    return [(s, h, J, p) for h, (J, p) in sorted(out.items(), key=lambda t: t[1][0])[:3]]
def job(a): (s, h, L, p), fc = a; return dict(set=s, hash=h, objective=round(L, 3), **X.fine(rebind(ss._prepare_case(Path(p))), fc))
if __name__ == "__main__":
    T = [t for s in S for t in top(s)]; print(T)
    with ProcessPoolExecutor(8) as ex: D = pd.DataFrame(ex.map(job, [(t, fc) for t in T for fc in (800, 850, 900)]))
    D.to_csv(Path(__file__).resolve().parents[1]/"data/queue2/robust_12C_10C.csv", index=False); print(D.round(3).to_string(index=False))
