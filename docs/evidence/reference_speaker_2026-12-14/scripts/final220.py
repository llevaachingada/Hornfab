"""Equal-budget final: every main speaker, independent corners, five slope pairs x polarity, gain +-10 dB, dip <= 6 dB over +-20 deg (EQ-invariant, 25 points), fixed actual crossing.
Extra case 'X04 220/+80, unshadowed woofer' = posed X04 horn field + the nominal pose's woofer field: an UPPER BOUND on what any lip reshaping could recover at this pose (not a design)."""
import best220 as b; from best220 import *
MIX = "X04 220/+80, unshadowed woofer"
class Mix(Best):
    def __init__(s, path):
        import modes; n = ss._prepare_case(CASES["X04 nominal"]); real = ss._prepare_case
        def sw(p): c = real(p); i = dict(c["inst"]); assert np.allclose(i["freqs"], n["inst"]["freqs"]) and c["case"]["frame_origin_m"] == n["case"]["frame_origin_m"]; i["p_woofer"] = n["inst"]["p_woofer"]; c = dict(c); c["inst"] = i; return c
        ss._prepare_case = sw
        try: super().__init__(path)
        finally: ss._prepare_case = real
C_ = {}
def jobf(a):
    n, fx, sl, gmax, seed = a; base = dict(case=n, fx_target=fx, slopes=f"{sl[0]}/{sl[1]}{'' if sl[2] > 0 else ' inv'}", seed=seed)
    try:
        if n not in C_: C_.clear(); C_[n] = Mix(str(CASES["X04 220/+80"])) if n == MIX else Best(str(MAIN[n]))
        c = C_[n]; p = solve_g(c, float(fx), sl, gmax, seed); return base | row(c, p)
    except Exception as e: return base | dict(error=repr(e)[:200])
def solve_g(c, fx, sl, gmax, seed):
    tau = tau_phys(c, fx); T = 1000/fx; bnd = [(tau-.6*T, tau+.6*T), (-gmax, gmax), (.65*fx, 1.9*fx), (.65*fx, 1.9*fx)]; mk = lambda x: dict(fh=x[2], fw=x[3], sh=sl[0], sw=sl[1], pol=sl[2], fref=fx, delay=x[0], gain=x[1]); dd, dg = DD[N9], DG[N9]; y = np.log2(c.f)
    def cost(x):
        p = mk(x); h, w = c.filt(p, c.f); r = 20*np.log10(abs(c.H[:, c.on]*h)/abs(c.W[:, c.on]*w)); k = np.flatnonzero((r[:-1]*r[1:] <= 0) & (c.f[:-1] > 300) & (c.f[:-1] < 3000))
        if not len(k): return 60.
        z = y[k]-r[k]*(y[k+1]-y[k])/(r[k+1]-r[k]); e = max(abs(z-np.log2(fx)).min(), abs(z-np.log2(fx)).max()*.3)
        return float(c.L(p, dd, dg)[1].mean())+60*max(0, e-.0286)+2*max(0, -float(c.dips(p, fx, dd, dg)[0][..., c.sym].min())-6)
    r = differential_evolution(cost, bnd, seed=seed, popsize=10, maxiter=90, tol=1e-6, init="sobol", polish=False); q = minimize(cost, r.x, method="Nelder-Mead", bounds=bnd, options=dict(maxiter=900, xatol=1e-5, fatol=1e-6)); return mk(q.x if q.fun < r.fun else r.x)
SL = [(a, d, q) for a, d in (("LR2", "LR8"), ("LR2", "LR4"), ("LR4", "LR8"), ("LR4", "LR4"), ("LR8", "LR8")) for q in (1., -1.)]
if __name__ == "__main__":
    N = list(MAIN)+[MIX]; J = [(n, fx, sl, 10., 3) for n in N for fx in (800, 850, 900, 1000) for sl in SL]; rows = []
    with ProcessPoolExecutor(20) as ex:
        for k in as_completed([ex.submit(jobf, j) for j in J]):
            rows.append(k.result())
            if len(rows) % 20 == 0: pd.DataFrame(rows).to_csv(OUT/"final.csv", index=False)
    D = pd.DataFrame(rows); D.to_csv(OUT/"final.csv", index=False); print("DONE", len(D), D.get("error", pd.Series(dtype=object)).notna().sum())
