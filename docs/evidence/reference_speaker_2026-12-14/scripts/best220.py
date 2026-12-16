"""Best overall crossover at a FIXED ACTUAL acoustic crossing (+-2 %). Score-only optimisation is rejected: it hides -10 to -40 dB nulls and moves the real crossing to 600-700 Hz.
Objective: tolerance-mean L_spk (9 points in the search, 25 in the report; EQ frozen at nominal). Corner(s), slope(s), delay, horn gain (+-6 dB) and polarity are free.
Views (vertical dip re the on-axis level at the same frequency, fx/2..2fx, worst over tolerance; a shared EQ cannot change it):
  none   no vertical limit (bound)       room   dip <= 3 dB over the listener zone -10..+20 deg (seated and standing at 2.5-3 m); below -10 deg counts through the floor reflection in L_spk
  sym6   dip <= 6 dB over +-20 deg (closest to the existing gate, without its ripple term)
Driver burden: peak diaphragm travel for a sine at 100 dB SPL at 1 m on axis, after the shared EQ. Incompressible throat, ASSUMED Sd 16 cm2 (25.4 mm exit) / 45 cm2 (36 mm exit). Relative comparison."""
import sys; from overall220 import *; import pandas as pd; from scipy.optimize import minimize; from concurrent.futures import ProcessPoolExecutor, as_completed
OUT = Path(__file__).resolve().parents[1]/"data/xo220"
class Best(Fast):
    def __init__(s, path):
        super().__init__(path); v = [k for k, a in enumerate(s.deg) if .1 < abs(a) <= 30.01]; s.va = s.deg[v]; s.vi = s.allv[v]; s.Hv, s.Wv = s.H[:, s.vi], s.W[:, s.vi]; s.zone = (s.va >= -10.01) & (s.va <= 20.01); s.sym = abs(s.va) <= 20.01
        cs = s.ctx["case"]; s.At = cs["tag_areas_m2"]["2"]; s.Sd = 16e-4 if s.At < 7e-4 else 45e-4; s.R = float(cs.get("distance_m") or 10.)
    def dips(s, p, fx, dd=DD, dg=DG):                    # (points, freq, angle) level re on-axis, dB
        k = (s.f >= fx/2) & (s.f <= fx*2); h, w = s.filt(p, s.f); h = h[k][None]*10**(dg[:, None]/20); w = w[k][None]*np.exp(-2j*np.pi*1e-3*dd[:, None]*s.f[k])
        t = s.Hv[k][None]*h[..., None]+s.Wv[k][None]*w[..., None]; o = s.H[k, s.on]*h+s.W[k, s.on]*w; return 20*np.log10(abs(t)/abs(o)[..., None]+1e-9), s.f[k]
    def travel(s, p):                                    # 100 dB at 1 m = 2 Pa rms
        h, w = s.filt(p, s.f); e = 10**(s.eq(s.curves(p, np.zeros(1), np.zeros(1))["lw"])[0][:len(s.f)]/20); on = abs(s.H[:, s.on]*h+s.W[:, s.on]*w)*e; k = (s.f >= 500) & (s.f <= 2000)
        a = abs(h)*e*(2/s.R)/np.sqrt(np.mean(on[k]**2)); x = np.where(s.f >= 200, a*s.At/(2*np.pi*s.f)**2/s.Sd*2**.5*1e3, 0); j = int(np.argmax(x)); return float(x[j]), float(s.f[j])
def solve(c, fx, sl, view, indep, seed=3):
    tau = tau_phys(c, fx); T = 1000/fx; bnd = [(tau-.5*T, tau+.5*T), (-6, 6)]+[(.65*fx, 1.6*fx)]*(2 if indep else 1); mask, lim = {"none": (c.sym, 1e9), "room": (c.zone, 3.), "sym6": (c.sym, 6.)}[view]
    mk = lambda x: dict(fh=x[2], fw=x[3] if indep else x[2], sh=sl[0], sw=sl[1], pol=sl[2], fref=fx, delay=x[0], gain=x[1]); dd, dg = DD[N9], DG[N9]; y = np.log2(c.f)
    def cost(x):
        p = mk(x); h, w = c.filt(p, c.f); r = 20*np.log10(abs(c.H[:, c.on]*h)/abs(c.W[:, c.on]*w)); k = np.flatnonzero((r[:-1]*r[1:] <= 0) & (c.f[:-1] > 300) & (c.f[:-1] < 3000))
        if not len(k): return 60.
        z = y[k]-r[k]*(y[k+1]-y[k])/(r[k+1]-r[k]); e = max(abs(z-np.log2(fx)).min(), abs(z-np.log2(fx)).max()*.3); v = float(c.L(p, dd, dg)[1].mean())+60*max(0, e-.0286)
        if lim < 1e8: v += 2*max(0, -float(c.dips(p, fx, dd, dg)[0][..., mask].min())-lim)
        return v
    r = differential_evolution(cost, bnd, seed=seed, popsize=10, maxiter=70, tol=1e-6, init="sobol", polish=False); q = minimize(cost, r.x, method="Nelder-Mead", bounds=bnd, options=dict(maxiter=700, xatol=1e-5, fatol=1e-6)); return mk(q.x if q.fun < r.fun else r.x)
def row(c, p):
    d = report(c, p); z, f = c.dips(p, d["fx"]); n, _ = c.dips(p, d["fx"], np.zeros(1), np.zeros(1))
    for lab, m in (("zone", c.zone), ("sym", c.sym)):
        q = z[..., m]; i = np.unravel_index(q.argmin(), q.shape); d |= {lab+"_tol": -float(q.min()), lab+"_nom": -float(n[..., m].min()), lab+"_f": float(f[i[1]]), lab+"_deg": float(c.va[m][i[2]])}
    d["travel_mm"], d["travel_f"] = c.travel(p); return d
CACHE = {}
def get(path):
    if path not in CACHE: CACHE.clear(); CACHE[path] = Best(path)
    return CACHE[path]
def job(a):
    n, path, fx, sl, view, indep = a; base = dict(case=n, fx_target=fx, view=view, indep=indep, slopes=f"{sl[0]}/{sl[1]}{'' if sl[2] > 0 else ' inv'}")
    try: c = get(str(path)); return base | row(c, solve(c, float(fx), sl, view, indep))
    except Exception as e: return base | dict(error=repr(e)[:200])
def run(J, name, nproc=10):
    rows = []
    with ProcessPoolExecutor(nproc) as ex:
        for k in as_completed([ex.submit(job, j) for j in J]):
            rows.append(k.result())
            if len(rows) % 25 == 0: pd.DataFrame(rows).to_csv(OUT/name, index=False)
    D = pd.DataFrame(rows); D.to_csv(OUT/name, index=False); return D
MAIN = {"X09 a40 220/+70": B_/"f3c7e01a9392__10in_28L__spacing220_p70/case", "X09 a40 nominal": B_/"f3c7e01a9392__10in_28L__control_nominal/case", "X09 a30 220/+70": B_/"8247ac71f97c__10in_28L__spacing220_p70/case", "X08 220/+80": CASES["X08 220/+80"], "X08 nominal": B_/"570524569ede__10in_28L__nominal/case", "X08 220/+70": B_/"570524569ede__10in_28L__spacing220_p70/case", "X08 220/+90": B_/"570524569ede__10in_28L__spacing220_p90/case", "X04 220/+80": CASES["X04 220/+80"], "X04 nominal": CASES["X04 nominal"], "X04 220/+120": CASES["X04 220/+120"], "dd78 10in compact": B_/"dd78be3866b6__10in_28L_land10p5c/case", "dd78 10in large": B_/"dd78be3866b6__10in", "7432 12in R1": B_/"7432736f593c__12in__pose_dz80_dym103_r1b/case", "7432 12in": B_/"7432736f593c__12in"}
MATCH = [(a, a, p) for a in ORD for p in (1., -1.)]
if __name__ == "__main__":
    if sys.argv[1] == "main": D = run([(n, p, fx, sl, v, False) for n, p in MAIN.items() for fx in (800, 900, 1000) for sl in MATCH for v in ("none", "room", "sym6")], "best_main.csv")
    if sys.argv[1] == "fx850": D = run([(n, p, fx, sl, v, False) for n, p in MAIN.items() for fx in (850,) for sl in MATCH for v in ("none", "room", "sym6")], "best_fx850.csv", 8)
    if sys.argv[1] == "indep": D = run([(n, MAIN[n], fx, (a, b, q), v, True) for n in ("X08 220/+80", "X04 220/+80") for fx in (850, 900) for a in ORD for b in ORD for q in (1., -1.) for v in ("room", "sym6")], "best_indep.csv")
    print("DONE", len(D), "errors", D.get("error", pd.Series(dtype=object)).notna().sum())
