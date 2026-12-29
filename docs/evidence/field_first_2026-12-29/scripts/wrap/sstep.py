"""Free-wall step for the complete speaker: beam and shape rules of fs.py plus the project's own speaker loss at 833, 882 and 980 Hz, crossover refitted as the wall moves.
   sstep.py FROM TO [key=value ...] | sstep.py FROM price "k=v,k=v" ..."""
import sys, time; from sopt import *; from spk_eq import flat_eq; from fs import *; from scipy.optimize import minimize
class SpkTerm:
    def __init__(s, sp, w=1., eq=False): s.sp, s.w, s.eq = sp, w, eq; s.st = settings(sp.name, 'speaker_score_horn_eq.json' if eq else 'speaker_score.json'); s.J2 = (sp.J / sp.p[..., None]); s.Jo2 = sp.Jo / sp.po[sp.io][..., None]
    def load(s, x): P, po = s.sp.fields(x); c = s.sp.c; c.H, c.W = P[:, 0].conj(), P[:, 1].conj(); s.raw = (c.H.copy(), c.W.copy(), po); s.hang(po)
    def costs(s): return np.array([s.sp.cost(p, float(k)) for k, p in s.st.items()])
    def refit(s, x, n=120):                                                            # crossover, delay and gain for the changed fields, from the last ones
        s.load(x); o = []
        for k, p in s.st.items():
            v0 = np.array([p['delay'], p['gain'], p['fh'], p['fw']]); sc = np.array([.03, .7, 60., 60.]); f = lambda u: s.sp.cost(dict(p, delay=v0[0] + sc[0] * u[0], gain=float(np.clip(v0[1] + sc[1] * u[1], -10, 10)), fh=float(np.clip(v0[2] + sc[2] * u[2], .65 * k, 1.9 * k)), fw=float(np.clip(v0[3] + sc[3] * u[3], .65 * k, 1.9 * k))), float(k))
            r = minimize(f, np.zeros(4), method='Nelder-Mead', options=dict(maxfev=n, initial_simplex=np.r_[np.zeros((1, 4)), np.eye(4)])); u = r.x; p.update(delay=float(v0[0] + sc[0] * u[0]), gain=float(np.clip(v0[1] + sc[1] * u[1], -10, 10)), fh=float(np.clip(v0[2] + sc[2] * u[2], .65 * k, 1.9 * k)), fw=float(np.clip(v0[3] + sc[3] * u[3], .65 * k, 1.9 * k))); o.append(r.fun)
        return np.array(o)
    def vec(s):                                                                        # the ripple readings behind the loss (on axis, in the room, room trend), nominal delay and gain, all crossovers
        c, o = s.sp.c, []; z = np.zeros(1)
        for k, p in s.st.items():
            C = c.curves(p, z, z); e = c.eq(C['lw']); on = C['on'] + e; pir = 10 * np.log10(.12 * 10 ** (C['lw'] / 10) + .44 * 10 ** (C['er'] / 10) + .44 * 10 ** (C['sp'] / 10)) + e; A, B = (on @ c.S)[0], (pir @ c.S)[0]; d = lambda v: (v.reshape(c.nb, 10) - v.reshape(c.nb, 10).mean(1, keepdims=True)).ravel(); n = len(A) ** .5
            dip = c.dips(p, float(k), z, z)[0][..., c.sym].ravel(); q = np.sqrt(WT[k]) * np.r_[2.49 * d(A) / n, 2.99 * d(B) / n, 2.32 * (B @ c.P.T) / n, .5 * np.clip(-dip - 5.3, 0, None)]; o.append(q)
        return np.concatenate(o)
    def slopes(s, x, e=.02):
        s.load(x); c = s.sp.c; H0, W0, po = s.raw; v0 = s.vec(); G = np.zeros((len(v0), s.J2.shape[-1]))
        for i in range(G.shape[1]):
            c.H, c.W = H0 * (1 + e * s.J2[:, 0, :, i].conj()), W0 * (1 + e * s.J2[:, 1, :, i].conj()); q = po.copy(); q[s.sp.io] = po[s.sp.io] * (1 + e * s.Jo2[:, :, i]); s.hang(q); G[:, i] = (s.vec() - v0) / e
        s.load(x); return v0, G
    def hang(s, po):
        c = s.sp.c; k = SS_.curves_from_total(po, c.ctx['obs_hi'], c.sf)
        if s.eq: on = np.abs(c.H[:, c.on]); a = 10 ** ((k.on_axis[s.sp.hi] - np.interp(np.log(c.f[-1]), np.log(c.sf), k.on_axis)) / 20) * on[-1]; c.H = c.H * flat_eq(np.r_[c.f, c.sf[s.sp.hi]], np.r_[on, a])[:len(c.f)][:, None]
        c.q = {q_: ((abs(c.H) ** 2) @ w, (abs(c.W) ** 2) @ w, (c.H * c.W.conj()) @ w) for q_, w in c.Q.items()}; c.Hr, c.Wr, c.Hv, c.Wv = c.H[:, c.rear_ids], c.W[:, c.rear_ids], c.H[:, c.vi], c.W[:, c.vi]; ref = k.on_axis[s.sp.hi] if s.eq else k.on_axis[s.sp.hi][0]; c.hc = {a: getattr(k, b_)[s.sp.hi] - ref for a, b_ in (('on', 'on_axis'), ('lw', 'listening_window'), ('er', 'early_reflections'), ('sp', 'sound_power'))}
def run(sp, fit, a, wspk, outer=5, verbose=False, eq=False):
    t = SpkTerm(sp, wspk, eq); x = np.zeros(fit.n); keep = None; wt = np.array([WT[k] for k in t.st]); L = t.refit(x)
    for it in range(outer):
        if it: fit.shape_at(x)
        v0, G = t.slopes(x); x0 = x.copy(); f = np.sqrt(wspk); inner = a.inner
        for _ in range(4):
            def full(y): d = y - x0; return np.r_[f * (v0 + G @ d), d / inner], np.r_[f * G, np.eye(len(d)) / inner]
            x1, c = fit.solve(a, x0=x0, spk=full, iters=25); r, _, tag = fit.rj(x1, a); beam_ = float(r @ r); st0 = {k: dict(p) for k, p in t.st.items()}; L1 = t.refit(x1, 80); V = beam_ + 2 * wspk * float(wt @ L1)
            if keep is None: r0 = fit.rj(x0, a)[0]; keep = (float(r0 @ r0) + 2 * wspk * float(wt @ L), x0, L, {k: dict(p) for k, p in st0.items()}, c)
            if V < keep[0] - 1e-4: break
            t.st = st0; inner /= 3
        if verbose: print(f'   round {it}: loss {L.round(3)} -> {L1.round(3)}, total {keep[0]:.3f} -> {V:.3f}, reach {inner:.1f}', flush=True)
        if V >= keep[0] - 1e-4: break
        gain = keep[0] - V; x, L = x1, L1; keep = (V, x1, L1, {k: dict(p) for k, p in t.st.items()}, c)
        if gain < .005: break
    t.st = keep[3]; return keep[1], keep[4], t.refit(keep[1], 200), t
def report(m, a, x, c, L, label, full=False): P1, F, q = tell(m, a, x, {k: v for k, v in c.items()}, label, full=full); J = float(np.dot([.4, .4, .2], L) + q['pen']); print(f'      speaker: J {J:.3f}  loss 833/882/980 {L.round(3)}  beam penalty {q["pen"]:.2f}', flush=True); return P1, F, q, J
SARGS = dict(mm=1.5, rel=.03, load=.13, inner=3.)
if __name__ == "__main__":
    t0 = time.time(); name = sys.argv[1]; m = Horn(name); fit = Fit(m); sp = Speaker(name, m); kv = lambda s_: {k: float(v) for k, v in (p.split('=') for p in s_.split(',') if p)}; print(f'loaded in {time.time() - t0:.0f} s', flush=True)
    if sys.argv[2] == 'price':
        for l in sys.argv[3:]: k = kv(l); w = k.pop('w', 1.); eq = bool(k.pop('eq', 0)); a = args(**{**SARGS, **k}); t1 = time.time(); x, c, L, t = run(sp, fit, a, w, outer=3, eq=eq); report(m, a, x, c, L, l); u = SpkTerm(sp, 1., not eq); print('      the other way of scoring:', u.refit(x, 250).round(3), '(official)' if eq else '(horn channel flat)'); print(f'      {time.time() - t1:.0f} s', flush=True)
    else:
        k = kv(','.join(sys.argv[3:])); w = k.pop('w', 1.); fit = fit.against('long40' if len(m.P) and m.P[..., 2].max() > 215 else 'parent') if k.get('tot', 0) > 0 else fit; eq = bool(k.pop('eq', 0)); a = args(**{**SARGS, **k}); x, c, L, t = run(sp, fit, a, w, outer=6, verbose=True, eq=eq); u = SpkTerm(sp, 1., not eq); print('   the other way of scoring:', u.refit(x, 250).round(3), '(official)' if eq else '(horn channel flat)'); P1, F, q, J = report(m, a, x, c, L, f'{name} -> {sys.argv[2]} PREDICTED', full=True); np.save(W / f'{sys.argv[2]}_wall.npy', P1); json.dump(dict(pred=F, J=J, L=L.tolist(), pattern=q, args=vars(a), w=w, x=x.tolist(), settings={str(k_): v for k_, v in t.st.items()}), open(SW / f'{sys.argv[2]}_pred.json', 'w'), default=float)
