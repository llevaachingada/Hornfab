"""Option B on the round horn: solve once, send the wave back (reciprocal pressures), move the whole wall, repeat. Gauss-Newton with damping."""
from wavefit import *
AN = np.arange(5, 51, 5.)
class Back:
    def __init__(s, half_deg, freqs=FREQS, q=2.5, bmax=.17, ws=.6, wz=0., zmin=.5, wang=None, dmax=None):
        s.half, s.f, s.q, s.bmax, s.ws, s.wz, s.zmin, s.dmax = half_deg, freqs, q, bmax, ws, wz, zmin, dmax; s.ia = np.searchsorted(np.degrees(TH), AN - 1e-6)
        s.T = -6.0206 * (AN / half_deg) ** q; s.w = np.where(AN <= half_deg + 5, 1., .4) if wang is None else wang; s.n = 0
    def pen(s, p, W):
        a = np.r_[p[1:], np.pi / 2]; K = len(p) - 1
        return np.r_[s.ws * np.diff(a, 2) * (K / 6.) ** 1.5 * 2, 4 * max(0, W[-1, 0] - s.bmax) / .01, 4 * max(0, .009 - W[:, 0].min()) / .001, 0 if s.dmax is None else 4 * max(0, -W[0, 1] - s.dmax) / .01]
    def res(s, p, jac=False):
        W, ang = wall_from(p, 161); h = Horn(W, h_lam=.7); hl = Horn(W, h_lam=.7, f_max=3300.) if min(s.f) < 3000 else h; s.n += 1; r, J, bw, Z = [], [], [], []
        if jac:                                            # geometry: how each wall point moves (normal part) per knob, driver end shift separately
            dN = np.empty((len(h.s), len(p))); dL = np.empty(len(p))
            for j in range(len(p)):
                e = 1e-5; q = p.copy(); q[j] += e; dW = (wall_from(q, 161)[0] - W) / e; cs = CubicSpline(np.linspace(0, 1, len(W)), dW)(h.s / h.s[-1]); dN[:, j] = (cs * h.nrm).sum(1); dL[j] = -dW[0, 1]
        for f in s.f:
            o = (hl if f <= 3300 else h).solve(f, jac=jac); D = o['D']; db = 20 * np.log10(np.abs(D[s.ia] / D[0])); r.append(s.w * (db - s.T) / np.sqrt(len(s.f))); bw.append(beamwidth(D)); Z.append(o['Z'])
            zr = o['Z'].real; r.append([s.wz * max(0, s.zmin - zr) / np.sqrt(len(s.f)) * 10])
            if jac:
                dD = (o['JD'] * h.ds) @ dN + o['JDd'][:, None] * dL; J.append(8.685889638 * ((dD[s.ia] / D[s.ia, None]) - dD[0] / D[0]).real * s.w[:, None] / np.sqrt(len(s.f)))
                dz = ((o['JZ'] * h.ds) @ dN + o['JZd'] * dL).real; J.append((-10 * s.wz * (zr < s.zmin) * dz / np.sqrt(len(s.f)))[None])
        pn = s.pen(p, W); r = np.concatenate(r + [pn])
        if jac:
            Jp = np.stack([(s.pen(p + 1e-6 * np.eye(len(p))[j], wall_from(p + 1e-6 * np.eye(len(p))[j], 161)[0]) - pn) / 1e-6 for j in range(len(p))], 1); return r, np.vstack(J + [Jp]), np.array(bw), np.array(Z)
        return r, None, np.array(bw), np.array(Z)
    def fit(s, p, n=40, budget=60., lam=3e-3, verbose=False):
        sc = np.r_[.02, np.full(len(p) - 1, .2)]; t = time.time(); p = np.array(p, float); r, J, bw, Z = s.res(p, True); c = r @ r; hist = [(c, bw)]
        for it in range(n):
            Js = J * sc; H = Js.T @ Js; ok = False
            for _ in range(6):
                d = -np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-3 * np.trace(H) / len(p)), Js.T @ r); d = np.clip(d, -1., 1.); q = p + d * sc; q[0] = np.clip(q[0], .06, .5); q[1:] = np.clip(q[1:], -.8, 1.95)
                try: rn, Jn, bn, Zn = s.res(q, True); cn = rn @ rn
                except Exception as e: cn = np.inf
                if cn < c: ok = True; break
                lam = max(lam, 1e-4) * 6
            if not ok: break
            done = c - cn < 1e-4 * c; p, r, J, c, bw, Z = q, rn, Jn, cn, bn, Zn; lam = max(lam / 4, 1e-6); hist.append((c, bw))
            if verbose: print(it, round(c, 3), bw.round(0))
            if done or time.time() - t > budget: break
        return p, hist
def report(p, half, freqs=1000 * 2 ** (np.arange(0, 23) / 6.)):
    W, ang = wall_from(p, 161); h, O, bw, Z = check(W, freqs, .6); return dict(mean=float(bw.mean()), wob=float(bw.std()), bw=bw.round(1).tolist(), f=freqs.round().tolist(), zmin=float(Z.real.min()), depth=float(-W[0, 1]), mouth=float(2 * W[-1, 0]), waist=float(2 * W[:, 0].min()), W=W.tolist(), Zr=Z.real.round(3).tolist())
