"""Best overall speaker, not gate-first (owner 2026-12-15 21:25 ET). Minimises the repository's own speaker loss L_spk (on-axis + in-room response after one shared EQ,
including floor/ceiling reflections and sound power) AVERAGED over the 25 delay/gain tolerance points, with the EQ frozen at the nominal setting.
No new score: at the nominal point the value equals speaker_score._evaluate_point (parity test below). Delay, gain, corner frequency and slope are free.
Physical convention (fields conjugated; positive woofer_delay delays the woofer), engine in xo220.py. Gates are reported, not enforced."""
from xo220 import *
from hornlab_search.system import contracts
W3 = (2.49, 2.99, 2.32)
class Fast(Case):
    def __init__(s, path):
        super().__init__(path); i = s.ctx["inst"]; obs = i["obs"]; d = obs.dirs; f = s.f
        Hi = np.union1d(obs.horizontal, obs.balloon[abs(d[obs.balloon, 1]) <= 1e-9]); ha = np.degrees(np.arctan2(d[Hi, 0], d[Hi, 2])); Vi = np.asarray(obs.vertical); va = s.deg
        def node(ids, an, t): return [int(k) for k in ids[abs(an-t) < 1e-6]]
        def grp(ids, an, ts): return [(node(ids, an, t), 1/len(ts)/max(len(node(ids, an, t)), 1)) for t in ts]
        ax = [int(k) for k in np.flatnonzero((abs(d[:, 0]) <= 1e-9) & (abs(d[:, 1]) <= 1e-9) & (d[:, 2] >= 1-1e-9))]
        G = {"on": [(ax, 1/len(ax))], "lw": grp(Hi, ha, [-30, -20, -10, 10, 20, 30])+grp(Vi, va, [-10, 0, 10]), "floor": grp(Vi, va, [-40, -30, -20]), "ceil": grp(Vi, va, [40, 50, 60]),
             "front": grp(Hi, ha, [-30, -20, -10, 0, 10, 20, 30]), "side": grp(Hi, ha, [-80, -70, -60, -50, -40, 40, 50, 60, 70, 80])}
        n = {"on": 1, "lw": 9, "floor": 3, "ceil": 3, "front": 7, "side": 10}; s.Q = {}
        for k, g in G.items():
            w = np.zeros(len(d))
            for ids, q in g:
                assert ids, (k,); w[ids] += q if k == "on" else 1/n[k]/len(ids)
            s.Q[k] = w
        sp = np.zeros(len(d)); sp[obs.balloon] = obs.balloon_weights; s.Q["sp"] = sp
        s.q = {k: ((abs(s.H)**2)@w, (abs(s.W)**2)@w, (s.H*s.W.conj())@w) for k, w in s.Q.items()}
        s.rear_ids, s.rear_an = Hi, ha; s.rear_t = np.r_[np.arange(-170, -89, 10), np.arange(90, 181, 10)].astype(float)
        u = np.unique(ha.round(9)); s.ru = [np.flatnonzero(abs(ha-a) < 1e-8) for a in u]; s.RU = np.zeros((len(u), len(Hi)))
        for r, k in enumerate(s.ru): s.RU[r, k] = 1/len(k)
        s.RI = np.array([np.interp(t, u, e) for e in np.eye(len(u)) for t in s.rear_t]).reshape(len(u), -1)
        keep = np.flatnonzero(s.RI.sum(1) > 0); col = np.flatnonzero(s.RU[keep].sum(0) > 0); s.RI, s.RU, s.rear_ids = s.RI[keep], s.RU[np.ix_(keep, col)], Hi[col]; s.Hr, s.Wr = s.H[:, s.rear_ids], s.W[:, s.rear_ids]
        st = s.ctx["stand"]; s.sf = np.asarray(st["freqs"], float); hi = s.sf > f[-1]; c = ss.curves_from_total(st["p_obs"], s.ctx["obs_hi"], s.sf); s.hf = s.sf[hi]; s.hc = {k: getattr(c, a)[hi]-c.on_axis[hi][0] for k, a in (("on", "on_axis"), ("lw", "listening_window"), ("er", "early_reflections"), ("sp", "sound_power"))}
        s.F = np.r_[f, s.hf]; n_ = len(s.F); s.M = np.array([10**(md.smooth_oct(s.F, np.where(np.arange(n_) == j, 0., -300.), .5)/10) for j in range(n_)]).T   # linear in power
        s.band = (s.F >= 300) & (s.F <= 8000); be = ss._band_edges(300., 8000.); fq = np.concatenate([np.geomspace(a, b, 10) for a, b in be]); s.S = np.array([np.interp(np.log10(fq), np.log10(s.F), e) for e in np.eye(n_)]); x = np.log10(fq); D = np.c_[x, np.ones_like(x)]; s.P = np.eye(len(x))-D@np.linalg.pinv(D); s.nb = len(be)
    def filt(s, p, f):
        h = md.lr(f, p["fh"], ORD[p["sh"]], "hp")*10**(p["gain"]/20); w = md.lr(f, p["fw"], ORD[p["sw"]], "lp")*p["pol"]*np.exp(-2j*np.pi*f*p["delay"]*1e-3); n = int(np.argmin(abs(s.f-p["fref"])))
        return h/abs(s.H[n, s.on]), w/abs(s.W[n, s.on])
    def curves(s, p, dd, dg):
        h0, w0 = s.filt(p, s.f); h = h0[None]*10**(dg[:, None]/20); w = w0[None]*np.exp(-2j*np.pi*1e-3*dd[:, None]*s.f); x = h*w.conj(); P = {k: np.maximum(abs(h)**2*a+abs(w)**2*b+2*(x*c).real, 1e-60) for k, (a, b, c) in s.q.items()}
        r = 10*np.log10((abs(s.Hr[None]*h[..., None]+s.Wr[None]*w[..., None])**2)@s.RU.T+1e-60)@s.RI; P["rear"] = (10**(r/10)).mean(-1)
        C = {"on": P["on"], "lw": P["lw"], "er": (P["floor"]+P["ceil"]+P["front"]+P["side"]+P["rear"])/5, "sp": P["sp"]}; hp = abs(s.filt(p, s.hf)[0])[None]*10**(dg[:, None]/20); seam = 20*np.log10(abs(h[:, -1])*abs(s.H[-1, s.on])); ref = 20*np.log10(hp[:, :1])
        return {k: np.c_[10*np.log10(C[k]), seam[:, None]+20*np.log10(hp)-ref+s.hc[k]] for k in C}
    def eq(s, lw): m = 10*np.log10((10**(lw/10))@s.M.T); return np.clip(m[:, s.band].mean(1)[:, None]-m, -6, 6)
    def loss(s, C, e):
        on = C["on"]+e; pir = 10*np.log10(.12*10**(C["lw"]/10)+.44*10**(C["er"]/10)+.44*10**(C["sp"]/10))+e; a, b = on@s.S, pir@s.S
        nbd = lambda v: abs(v.reshape(len(v), s.nb, 10)-v.reshape(len(v), s.nb, 10).mean(2, keepdims=True)).mean((1, 2)); return W3[0]*nbd(a)+W3[1]*nbd(b)+W3[2]*np.sqrt(((b@s.P.T)**2).mean(1))
    def L(s, p, dd=DD, dg=DG):
        C0 = s.curves(p, np.zeros(1), np.zeros(1)); e = s.eq(C0["lw"]); return float(s.loss(C0, e)[0]), s.loss(s.curves(p, dd, dg), e)
    def vert(s, p, fx):
        """After the shared EQ: worst level relative to on-axis AT THE SAME FREQUENCY over fx/2..2fx, nominal, for +-10, +-20, +-30 deg (signed), and the +-20 worst over the 25 points."""
        h, w = s.filt(p, s.f); k = (s.f >= fx/2) & (s.f <= fx*2); T = s.H*h[:, None]+s.W*w[:, None]; o = {}
        for a in (-30, -20, -10, 10, 20, 30):
            r = 20*np.log10(abs(T[k][:, s.allv[np.argmin(abs(s.deg-a))]]/T[k][:, s.on])); o[f"V{a:+d}"] = round(float(r.min()), 2); o[f"f{a:+d}"] = round(float(s.f[k][r.argmin()]))
        z = []
        for dd, dg in zip(DD, DG):
            t = s.H*(h*10**(dg/20))[:, None]+s.W*(w*np.exp(-2j*np.pi*1e-3*dd*s.f))[:, None]; z.append(min(20*np.log10(abs(t[k][:, s.dirs[1:]])/abs(t[k][:, [s.on]])).min(), 0))
        o["V20_tol"] = round(float(min(z)), 2); return o
N9 = [k for k in range(25) if round(DD[k], 3) in (-.05, 0, .05) and round(DG[k], 2) in (-.5, 0, .5)]
def best(c, kind, fc=None, slope=None, seed=3, cap=None):
    """kind 'A': matched corner and slope; 'C': independent corners (fref follows the target crossing). fc fixes the corner (A) or the acoustic crossing +-2 % (C). cap: max +-20 deg vertical dip (dB) over tolerance."""
    tau = tau_phys(c, fc); T = 1000/fc; bnd = [(tau-.5*T, tau+.5*T), (-8, 8)]+([(550, 1600)]*2 if kind == "C" else [])
    def mk(x): return dict(fh=fc, fw=fc, sh=slope, sw=slope, pol=POL[slope], fref=fc, delay=x[0], gain=x[1]) if kind == "A" else dict(fh=x[2], fw=x[3], sh=slope[0], sw=slope[1], pol=slope[2], fref=fc, delay=x[0], gain=x[1])
    def cost(x):
        p = mk(x); l, t = c.L(p, DD[N9], DG[N9]); pen = 0.
        h, w = c.filt(p, c.f); fx = c.crossing(c.H*h[:, None], c.W*w[:, None], fc) if kind == "C" or cap else fc
        if kind == "C": pen += 10. if not np.isfinite(fx) else 60*max(0, abs(np.log2(fx/fc))-.0286)
        if cap: pen += 3*max(0, -c.vert(p, fx if np.isfinite(fx) else fc)["V20_tol"]-cap)
        return float(t.mean())+pen
    r = differential_evolution(cost, bnd, seed=seed, popsize=14 if kind == "A" else 12, maxiter=50 if kind == "A" else 110, tol=1e-7, init="sobol", polish=False)
    from scipy.optimize import minimize
    q = minimize(cost, r.x, method="Nelder-Mead", bounds=bnd, options=dict(maxiter=800, xatol=1e-5, fatol=1e-6)); return mk(q.x if q.fun < r.fun else r.x)
def report(c, p):
    h, w = c.branches(dict(p, fref=p["fref"])); fx = c.crossing(h, w, p["fref"]); n, t = c.L(p); ph = np.degrees(np.angle(w[:, c.on]/h[:, c.on])); V, d = c.values(p, fx, detail=True); Vn = c.values(p, fx, pts=False)
    k = abs(np.log2(c.f/fx)) <= .5; return dict(L_nom=n, L_mean=float(t.mean()), L_worst=float(t.max()), fx=fx, phase_at_fx=float(np.interp(fx, c.f, np.unwrap(ph, period=360))), phase_rms=float(np.sqrt(np.mean(((ph[k]+180) % 360-180)**2))), **p, loss_nom=Vn[0, 0], ripple_nom=Vn[0, 1], drop_nom=Vn[0, 2], loss_w=V[:, 0].max(), ripple_w=V[:, 1].max(), drop_w=V[:, 2].max(), gate_margin=c.margin(V), **d, **c.vert(p, fx))
def parity(c, fc=900., slope="LR4", delay=.1, gain=1.):
    i = c.ctx["inst"]; pt = ss._point(A._choice(fc, slope, delay)); lh = ss._level_at_fc(i["p_horn"], c.f, fc, int(i["i0"]))[0]*10**(gain/20); lw = ss._level_at_fc(i["p_woofer"], c.f, fc, int(i["i0"]))[0]
    a = ss._evaluate_point(point=pt, response=c.ctx["response"], inst=i, obs_hi=c.ctx["obs_hi"], stand=c.ctx["stand"], level_horn=lh, level_woofer=lw, seam_idx=c.f.size-1)[0]; b = c.L(dict(fh=fc, fw=fc, sh=slope, sw=slope, pol=POL[slope], fref=fc, delay=delay, gain=gain))[0]; return a, b
if __name__ == "__main__":
    import time
    for n in CASES:
        c = Fast(CASES[n]); print(n, [np.round(parity(c, fc, s, d, g), 6).tolist() for fc, s, d, g in ((900., "LR4", .1, 1.), (800., "LR8", .3, -2.), (1000., "LR2", -.1, 3.))])
    t = time.time(); [c.L(dict(fh=900., fw=900., sh="LR4", sw="LR4", pol=1., fref=900., delay=.1, gain=0.), DD[N9], DG[N9]) for _ in range(100)]; print("ms per 9-point cost", (time.time()-t)*10)
