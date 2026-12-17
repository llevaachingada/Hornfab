"""Can the wall law reproduce our proven wide horns, and how many knobs does that take? Fits the law to P1-P3 and P6 (side, 45 deg and top rows, real mm), first with every knob, then with a short set where the rest is tied."""
import sys, json, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, wall_law_family as WL; from shape_study import R; from scipy.spatial import cKDTree; from concurrent.futures import ProcessPoolExecutor
FULL = dict(pinch_in=(4, 30), turn_h=(.8, 3.), turn_v=(.3, 2.), a_h=(28, 60), a_v=(12, 40), v_in=(0, 22), w=(0, 0), h=(0, 0), depth=(80, 240), lead=(-20, 45), sweep=(-70, 20), n=(2.5, 8), rho_h=(6, 30), rho_v=(6, 26), blend=(0, 1), blend_v=(0, 1), wide=(2., 5.5))
def tied(k):
    """9 knobs -> the full set. k: w h a_h a_v late (share of the opening that happens late, both planes) waist throat lead corner"""
    return dict(WL.BASE, w=k["w"], h=k["h"], a_h=k["a_h"], a_v=k["a_v"], waist=k.get("waist", 12.7), pinch_in=k["throat"], turn_h=k["turn"], turn_v=k["turn"]*k["a_v"]/k["a_h"]*.75, v_in=.35*k["a_v"], depth=400., lead=k["lead"], sweep=k["corner"], n=4., rho_h=.055*k["w"], rho_v=.055*k["h"], blend=k["blend"], blend_v=k["blend"], wide=3.2, wrap=190., ridge=0., pow=4.)
SHORT = dict(w=(0, 0), h=(0, 0), a_h=(28, 60), a_v=(12, 40), turn=(.8, 3.), throat=(4, 30), blend=(0, 1), lead=(-20, 45), corner=(-70, 20))
def rows(I): return [np.c_[I[i, :, 2]-I[i, 0, 2], np.hypot(I[i, :, 0], I[i, :, 1])] for i in (0, len(I)//2, len(I)-1)]
def dense(q, st=1.): s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.arange(0, s[-1], st); return np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]
def job(a):
    import cma; nm, mode, seed = a; WL.NPHI = 3; WL._rows.cache_clear(); I = np.load(R/"geometry_pinch/land"/f"{nm}.npz")["inner"]; T = [dense(q) for q in rows(I)]; K = dict(FULL if mode == "full" else SHORT); W, H = 2*I[..., 0].max()+6, 2*I[..., 1].max()+6; K["w"], K["h"] = (W-6, W+6), (H-6, H+6); names = list(K); lo, hi = np.array([K[n][0] for n in names], float), np.array([K[n][1] for n in names], float); tr = [cKDTree(t) for t in T]; wt = (1., .6, 1.)
    def par(u): k = {n: float(l+(h-l)*c) for n, l, h, c in zip(names, lo, hi, np.clip(u, 0, 1))}; return (dict(WL.BASE, waist=12.7, wrap=190., a_d=45., **k) if mode == "full" else tied(k)), k
    def f(u):
        try: J = WL.inner(par(u)[0])[0]
        except Exception: return 99.
        return float(np.sqrt(sum(w*(tr[i].query(d := dense(q))[0]**2).mean()/2+w*(cKDTree(d).query(T[i])[0]**2).mean()/2 for i, (q, w) in enumerate(zip(rows(J), wt)))/sum(wt)))
    es = cma.CMAEvolutionStrategy([.5]*len(names), .3, dict(popsize=14, maxfevals=1500, bounds=[0, 1], seed=seed, verbose=-9)); es.optimize(f); p, k = par(es.result.xbest); J = WL.inner(p)[0]; e = [float(np.sqrt((tr[i].query(dense(q))[0]**2).mean())) for i, q in enumerate(rows(J))]; return nm, mode, round(es.result.fbest, 2), [round(x, 1) for x in e], {a: round(b, 3) for a, b in p.items()}, {a: round(b, 2) for a, b in k.items()}
if __name__ == "__main__":
    os.environ["OMP_NUM_THREADS"] = "1"
    with ProcessPoolExecutor(6) as ex: O = list(ex.map(job, [(n, m, 1) for n in ("P1", "P2", "P3", "P6") for m in ("full", "short")]))
    (R/"data/shape_study/fit_proven.json").write_text(json.dumps(O, indent=1))
    for o in O: print(o[0], o[1], "rms mm", o[2], "side/45/top", o[3], o[5])
