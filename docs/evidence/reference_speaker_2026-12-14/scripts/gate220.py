"""Requested table: X04 vs X08 at 220/+80, unchanged gates, equal budgets. A = matched LR + delay + gain (|gain| <= 4.5 as the senior replay); B = A + 2-band shared EQ.
850/875/900/1000 plus intermediate. Two seeds; the better is kept and the spread reported. Band-edge check: the same setting space refit on one common window (850/sqrt2 .. 1000*sqrt2)."""
from xo220 import *; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
OUT = Path(__file__).resolve().parents[1]/"data/xo220"; CB = (850/2**.5, 1000*2**.5, 425., 2000.)
def job(a):
    n, fc, b, band = a; c = Case(CASES[n]); tau = tau_phys(c, fc); R = [optimise(c, float(fc), b, s, tau, seed=q, band=band, gmax=4.5) + (s,) for s in ORD for q in (1, 2)]; p, m, s = max(R, key=lambda r: r[1]); oth = [r[1] for r in R if r[2] == s]
    h, w = c.branches(p); fx = c.crossing(h, w, fc); ph = (np.degrees(np.angle(w[:, c.on]/h[:, c.on]))+180) % 360-180; V, d = c.values(p, fc, band=band, detail=True); N = c.values(p, fc, pts=False, band=band)[0]; W = V.max(0); G = np.array([3, 3, 6])-W
    ok = c.official(p, fc)[0] if band is None else None
    return dict(case=n, fc=fc, budget=b, window="own" if band is None else "common", slope=s, margin=m, seed_spread=max(oth)-min(oth), official_pass=ok, limiting=["seated", "ripple", "vertical"][int(G.argmin())], fx=fx, phase_fx=float(np.interp(fx, c.f, ph)), delay=p["delay"], gain=p["gain"], nom_seated=N[0], nom_ripple=N[1], nom_drop=N[2], w_seated=W[0], w_ripple=W[1], w_drop=W[2], **d, eq=str([tuple(round(float(q), 2) for q in e) for e in p.get("eq", ())]))
if __name__ == "__main__":
    J = [(n, fc, b, None) for b in "BA" for n in ("X04 220/+80", "X08 220/+80") for fc in (850, 875, 900, 925, 950, 1000)]+[(n, fc, "A", CB) for n in ("X04 220/+80", "X08 220/+80") for fc in (850, 875, 900, 950, 1000)]
    rows = []
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(job, J): rows.append(r); pd.DataFrame(rows).to_csv(OUT/"gate_table.csv", index=False)
    D = pd.DataFrame(rows); pd.set_option("display.width", 320); print(D.drop(columns=["eq", "drop_pt", "loss_pt"]).round(3).to_string(index=False)); print("DONE")
