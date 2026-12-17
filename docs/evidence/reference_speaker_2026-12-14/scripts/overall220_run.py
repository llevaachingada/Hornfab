"""Stage 1: matched corners, LR2/4/8, every 51-point solved installed case. Stage 2 (arg 'C'): independent corners/slopes on named cases. Rows are written as they finish."""
import sys; from overall220 import *; import pandas as pd; from concurrent.futures import ProcessPoolExecutor, as_completed
OUT = Path(__file__).resolve().parents[1]/"data/xo220"
MAIN = {"X08 220/+80": CASES["X08 220/+80"], "X04 220/+80": CASES["X04 220/+80"], "X04 220/+120": CASES["X04 220/+120"], "X04 nominal": CASES["X04 nominal"], "dd78 10in compact (R6)": B_/"dd78be3866b6__10in_28L_land10p5c/case", "dd78 10in large": B_/"dd78be3866b6__10in", "7432 12in R1": B_/"7432736f593c__12in__pose_dz80_dym103_r1b/case", "7432 12in": B_/"7432736f593c__12in"}
def cohort(): return {p.parent.name: p.parent for p in sorted(B_.glob("*/case.json")) if (p.parent/"fields.npz").exists() and p.parent.name not in ("dd78be3866b6__10in", "7432736f593c__12in")}
CACHE = {}
def get(path):
    if path not in CACHE: CACHE.clear(); CACHE[path] = Fast(path)
    return CACHE[path]
def job(a):
    n, path, kind, fc, sl, cap = a
    try: c = get(str(path)); assert len(c.f) == 51, len(c.f); p = best(c, kind, float(fc), sl, cap=cap); return dict(case=n, kind=kind, fc=fc, cap=cap, slope="/".join(map(str, sl)) if kind == "C" else sl, **report(c, p))
    except Exception as e: return dict(case=n, kind=kind, fc=fc, cap=cap, slope=str(sl), error=repr(e)[:150])
def run(J, name):
    rows = []
    with ProcessPoolExecutor(10) as ex:
        for k in as_completed([ex.submit(job, j) for j in J]):
            rows.append(k.result())
            if len(rows) % 20 == 0 or len(rows) == len(J): pd.DataFrame(rows).to_csv(OUT/name, index=False)
    D = pd.DataFrame(rows); D.to_csv(OUT/name, index=False); return D
if __name__ == "__main__":
    m = sys.argv[1]
    if m == "main": D = run([(n, p, "A", fc, s, None) for n, p in MAIN.items() for fc in (700, 750, 800, 850, 875, 900, 950, 1000, 1050, 1100, 1200) for s in ORD], "matched_main.csv")
    if m == "cohort": D = run([(n, p, "A", fc, s, None) for n, p in cohort().items() for fc in (800, 900, 1000, 1100) for s in ORD], "matched_cohort.csv")
    if m == "C": D = run([(n, MAIN[n], "C", fc, (a, b, pol), None) for n in ("X08 220/+80", "X04 220/+80", "X04 nominal", "dd78 10in compact (R6)") for fc in (800, 900, 1000, 1100) for a in ORD for b in ORD for pol in (1., -1.)], "independent.csv")
    print("DONE", m, len(D), "errors", D.get("error", pd.Series(dtype=object)).notna().sum())
    g = D[D.L_mean.notna()]; print(g.loc[g.groupby(["case", "fc"]).L_mean.idxmin()].pivot(index="case", columns="fc", values="L_mean").round(2).to_string())
