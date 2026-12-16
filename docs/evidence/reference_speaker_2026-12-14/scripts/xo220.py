"""X04 vs X08 (any solved case) at 220 mm / +80: one crossover engine, equal budgets, explicit limits. CPU only, stored fields, ideal sources.

Convention: stored fields are exp(-i w t). They are CONJUGATED here, so filters are ordinary causal ones and `woofer_delay_ms` > 0 physically delays the woofer.
Gates (unchanged): seated coherence loss <= 3 dB (fc/2..2fc), on-axis ripple <= 3 dB and +-20 deg vertical drop <= 6 dB (fc/sqrt2..fc*sqrt2), all at 25 points
(+-0.05 ms, +-0.5 dB). margin = min over points and gates of limit - value.
Budgets: A  same-corner LR2/4/8 + delay + horn gain (the historical search)
         B  A + shared EQ on the sum (2 PEQ bands, +-4 dB, Q 0.5-3). It acts on both drivers alike: it cannot change the interference, only the on-axis curve.
         C  B with independent high-pass / low-pass corners (600-1400 Hz) and slopes and woofer polarity; window centre = the ACTUAL acoustic crossing, held to target +-2 %.
"""
import sys; from pathlib import Path; from dataclasses import replace
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modes import A, ss, rebind, np
from hornlab_search.system import dsp
from hornlab_search.meh import dsp as md
from scipy.optimize import differential_evolution
ROOT = Path(__file__).resolve().parents[4]; B_ = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
CASES = {"X04 220/+80": B_/"40a696512195__10in_28L__spacing220_p80/case", "X08 220/+80": B_/"570524569ede__10in_28L__spacing220_p80/case",
         "X04 nominal": B_/"40a696512195__10in_28L__control_nominal/case", "X04 220/+120": B_/"40a696512195__10in_28L__spacing220_p120/case"}
DD, DG = (x.ravel() for x in np.meshgrid(np.linspace(-.05, .05, 5), np.linspace(-.5, .5, 5)))
ORD = {"LR2": 2, "LR4": 4, "LR8": 8}; POL = ss.WOOFER_POLARITY
class Case:
    def __init__(s, path):
        s.ctx = rebind(ss._prepare_case(Path(path))); i = s.ctx["inst"]; s.f = np.asarray(i["freqs"], float); s.o = int(i["i0"])
        s.H, s.W = np.asarray(i["p_horn"]).conj(), np.asarray(i["p_woofer"]).conj(); s.seat = A._indices(i, "seated"); s.cols = A._sys18_direction_columns(i, 20.); s.dirs = [k for _, k in s.cols]; s.ang = [0.]+[float(n[1:]) for n, _ in s.cols[1:]]
        s.on = s.dirs[0]; s.allv = np.asarray(i["obs"].vertical); s.allh = np.asarray(i["obs"].horizontal); s.deg = np.asarray(i["angles"], float)
    def branches(s, p):                                  # filtered branches, all directions, nominal
        f = s.f; n = int(np.argmin(abs(f-p["fref"]))); lh, lw = 1/abs(s.H[n, s.on]), 1/abs(s.W[n, s.on])
        eq = np.ones(len(f), complex)
        for b in p.get("eq", ()): eq = eq*md.peaking(f, *map(float, b))
        h = md.lr(f, p["fh"], ORD[p["sh"]], "hp")*lh*10**(p["gain"]/20)*eq; w = md.lr(f, p["fw"], ORD[p["sw"]], "lp")*lw*p["pol"]*np.exp(-2j*np.pi*f*p["delay"]*1e-3)*eq
        return s.H*h[:, None], s.W*w[:, None]
    def crossing(s, h, w, near):
        d = 20*np.log10(abs(h[:, s.on])/abs(w[:, s.on])); x = np.log2(s.f); z = [2**(x[k]-d[k]*(x[k+1]-x[k])/(d[k+1]-d[k])) for k in range(len(d)-1) if d[k]*d[k+1] <= 0 and 300 < s.f[k] < 3000]
        return min(z, key=lambda q: abs(np.log2(q/near))) if z else np.nan
    def values(s, p, fc, pts=True, band=None, detail=False):
        """(n_points, 3): seated loss, ripple, drop. fc sets the windows unless band=(lo, hi, seat_lo, seat_hi)."""
        h, w = s.branches(p); lo, hi, sl, sh = band or (fc/2**.5, fc*2**.5, fc/2, fc*2); k, q = (s.f >= lo) & (s.f <= hi), (s.f >= sl) & (s.f <= sh)
        dd, dg = (DD, DG) if pts else (np.zeros(1), np.zeros(1)); D = np.exp(-2j*np.pi*1e-3*dd[:, None]*s.f); G = 10**(dg/20)[:, None, None]
        hs, ws = h[q][:, s.seat]*G, w[q][:, s.seat]*D[:, q, None]; c = -20*np.log10(np.maximum(abs(hs+ws)/(abs(hs)+abs(ws)), 1e-10)); m = 20*np.log10(abs(h[k][:, s.dirs]*G+w[k][:, s.dirs]*D[:, k, None])+1e-30)
        dr = m[:, :, 0].mean(1)[:, None, None]-m[:, :, 1:]; V = np.c_[c.max((1, 2)), np.ptp(m[:, :, 0], axis=1), dr.max((1, 2))]
        if not detail: return V
        j = int(np.argmax(dr.max((1, 2)))); a, b = np.unravel_index(dr[j].argmax(), dr[j].shape); j2 = int(np.argmax(c.max((1, 2)))); e, g = np.unravel_index(c[j2].argmax(), c[j2].shape); lab = [f"H{x:+g}" for x in A.ZONES["seated"][0]]+[f"V{x:+g}" for x in A.ZONES["seated"][1]]
        on = m[int(np.argmax(np.ptp(m[:, :, 0], axis=1))), :, 0]
        return V, dict(drop_f=float(s.f[k][a]), drop_deg=s.ang[1+b], drop_pt=(float(dd[j]), float(dg[j])), loss_f=float(s.f[q][e]), loss_dir=lab[g], loss_pt=(float(dd[j2]), float(dg[j2])), ripple_fmax=float(s.f[k][on.argmax()]), ripple_fmin=float(s.f[k][on.argmin()]))
    @staticmethod
    def margin(V): return float((np.array([3., 3., 6.])-V.max(0)).min())
    def official(s, p, fc):                              # same 25 points through the repository detector and support gate; exp(-iwt) sum passed as magnitude-equivalent
        h, w = s.branches(p); ok = True; worst = np.zeros(3)
        for a, b in zip(DD, DG):
            hh, ww = h*10**(b/20), w*np.exp(-2j*np.pi*1e-3*a*s.f)[:, None]; g = A.sys18_with_gate(s.ctx, hh+ww, fc, 20.); r = A.on_axis_ripple_db(s.ctx, hh+ww, fc); c = -A._zone_floor(s.ctx, hh, ww, fc)["seated"]
            ok &= g["verdict"]["verdict"] == "PASS" and r <= 3 and c <= 3; worst = np.maximum(worst, [c, r, g["raw"]["worst_drop_db"] or 0.])
        return bool(ok), worst
def setting(x, budget, fc, slope):
    if budget in "AB": p = dict(fh=fc, fw=fc, sh=slope, sw=slope, pol=POL[slope], fref=fc, delay=x[0], gain=x[1]); r = x[2:]
    else: sh, sw, pol = slope; p = dict(fh=x[2], fw=x[3], sh=sh, sw=sw, pol=pol, fref=fc, delay=x[0], gain=x[1]); r = x[4:]
    if budget != "A": p["eq"] = ((r[0], r[1], r[2]), (r[3], r[4], r[5]))
    return p
EQB = [(350, 2200), (-4, 4), (.5, 3)]*2
def slim(c):                                          # same object with only the gate directions (about 80x less arithmetic)
    import copy; q = copy.copy(c); ids = sorted(set(c.seat) | set(c.dirs) | {c.on}); m = {k: j for j, k in enumerate(ids)}; q.H, q.W = c.H[:, ids], c.W[:, ids]; q.seat = [m[k] for k in c.seat]; q.dirs = [m[k] for k in c.dirs]; q.on = m[c.on]; return q
def optimise(c, fc, budget, slope, tau, seed=1, band=None, gmax=8., maxiter=None):
    c = slim(c)
    n = int(np.argmin(abs(c.f-fc))); T = 1000/fc
    bounds = [(tau-.5*T, tau+.5*T), (-gmax, gmax)]+([(600, 1400)]*2 if budget == "C" else [])+(EQB if budget != "A" else [])
    def cost(x):
        p = setting(x, budget, fc, slope); pen = 0.; w0 = fc
        if budget == "C":
            h, w = c.branches(p); fx = c.crossing(h, w, fc); pen = 10. if not np.isfinite(fx) else 60*max(0, abs(np.log2(fx/fc))-.0286)
        return -Case.margin(c.values(p, w0, band=band))+pen
    r = differential_evolution(cost, bounds, seed=seed, popsize={"A": 14, "B": 10, "C": 9}[budget], maxiter=maxiter or {"A": 60, "B": 120, "C": 170}[budget], tol=1e-7, init="sobol", polish=False)
    from scipy.optimize import minimize
    q = minimize(cost, r.x, method="Nelder-Mead", bounds=bounds, options=dict(maxiter=1500, xatol=1e-5, fatol=1e-6)); x = q.x if q.fun < r.fun else r.x
    return setting(x, budget, fc, slope), -min(q.fun, r.fun)
def tau_phys(c, fc):
    i = c.ctx["inst"]; return ss.phase_delay_tau(c.f, np.asarray(i["p_horn"])[:, c.o], np.asarray(i["p_woofer"])[:, c.o], float(fc))["tau_ms"]
