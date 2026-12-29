"""Fast guarded step for wrapped speaker horns: same wishes and rules as hstep.py, with exact slopes, so a what-if takes seconds. Optional: the complete-speaker loss (needs sopt.Speaker).
   fs.py FROM TO MM [--load .3 --wload 1 --all 4 --dent 4 --spk 0 ...]"""
import argparse, json, time; from hstep import *
class Fit:
    def __init__(s, m, S=220.):
        s.m, D, n = m, m.D, len(m.D); P = m.P; s.n = n; s.iswall = np.array([t[0] != 'lip' for t in m.tag]); s.up = m.f >= 1600; s.lb = (m.f >= 820) & (m.f <= 5600); s.wh, s.wv = weights(m.f, 900., 12699.21), weights(m.f, 1600., 12699.21)
        s.L0, s.dL = {}, {}                                                            # level re axis is exactly linear in x in the log model
        for g in PHI: k = MAIN[ix[g]]; a = m.p[:, k]; r = (m.J[:, k] / a[:, :, None]).real; s.L0[g] = 20 * np.log10(np.abs(a / a[:, :1])); s.dL[g] = 8.685889638 * (r - r[:, :1])
        s.dorig = dents(P).ravel(); s.shape_at(np.zeros(n)); s.tot = None; s.pose = Pose(P, D, S); N = normals(P); tip = P[:, :, 2].argmax(1); r_ = np.arange(len(P)); s.tz, s.dtz = P[r_, tip, 2], D[:, r_, tip, 2]; s.rows = np.arange(len(P))[1:-1]; s.dn = np.einsum('nijc,ijc->nij', D[s.iswall], N)[:, ::3, ::4].reshape(s.iswall.sum(), -1).T; s.far = np.linalg.norm(P[::3, ::4], axis=-1).ravel()
        s.R1 = np.linalg.qr(rough(D[s.iswall], 1.), mode='r')
    def shape_at(s, x, e=.5):                                                          # trench and dent rules measured on the moved wall, with slopes there
        P, D = s.m.wall(x), s.m.D; s.xr = x.copy(); s.e0 = edges(P); s.ej = np.array([edges(P + e * d) - edges(P - e * d) for d in D]).T; s.d0 = dents(P).ravel(); s.dj = np.array([(dents(P + e * d) - dents(P - e * d)).ravel() for d in D]).T
    def against(s, ref):                                                               # waves that built up over all steps, measured against the smooth start horn
        P, N = s.m.P, normals(s.m.P); d = ((P - np.load(W / f'{ref}_wall.npy')) * N).sum(-1); dn = np.einsum('nijc,ijc->nij', s.m.D, N); h = lambda a: np.diff(a, 2, axis=-1)[..., ::3, 3:80]; R = lambda a: h(a).reshape(a.shape[:-2] + (-1,)); s.tot = (R(d), R(dn).T); return s
    def half(s, g, x):                                                                 # half width and its slope, every frequency
        L = s.L0[g] + s.dL[g] @ x; w, J = np.zeros(len(L)), np.zeros((len(L), s.n))
        for k, row in enumerate(L):
            i = np.flatnonzero(row < -6)
            if not len(i): w[k] = DEG[len(row) - 1]; continue
            i = i[0]; a, b_ = row[i - 1], row[i]; w[k] = DEG[i - 1] + 2.5 * (a + 6) / (a - b_); da, db = s.dL[g][k, i - 1], s.dL[g][k, i]; J[k] = 2.5 * (da * (a - b_) - (a + 6) * (da - db)) / (a - b_) ** 2
        return w, J
    def rj(s, x, a, spk=None):
        r, J, tag = [], [], []; m = s.m
        def add(t, v, j): v = np.atleast_1d(v); r.append(v); J.append(np.asarray(j).reshape(len(v), s.n)); tag.extend([t] * len(v))
        def hinge(t, v, j, w=1.): v = np.atleast_1d(v); j = np.asarray(j).reshape(len(v), s.n); on = v > 0; add(t, w * v * on, w * j * on[:, None])
        h = {g: s.half(g, x) for g in PHI}; H, dH = 2 * h[0][0], 2 * h[0][1]; V, dV = h[90][0] + h[-90][0], h[90][1] + h[-90][1]; mh, dmh, mv, dmv = s.wh @ H, s.wh @ dH, s.wv @ V, s.wv @ dV
        add('H', np.sqrt(s.wh) * (H - mh) / a.th, np.sqrt(s.wh)[:, None] * (dH - dmh) / a.th); add('V', np.sqrt(s.wv) * (V - mv) / a.tv, np.sqrt(s.wv)[:, None] * (dV - dmv) / a.tv)
        for v, j in ((a.hmin - mh, -dmh), (mh - a.hmax, dmh), (a.vmin - mv, -dmv), (mv - a.vmax, dmv)): hinge('win', v, j, a.wwin)
        z = m.z.real + m.K.real @ x; c = a.wload / .15 / np.sqrt(s.lb.sum()); hinge('load', a.load - z[s.lb], -m.K.real[s.lb], c)
        if a.zmax < 90: hinge('hump', z[s.lb] - a.zmax, m.K.real[s.lb], c)
        for g in PHI[3:]: w, dw = h[g][0][s.up], h[g][1][s.up]; sd = w.std() + 1e-9; hinge('all', 2 * sd / a.all - 1, 2 / a.all * (w - w.mean()) @ dw / len(w) / sd, a.wall)
        t, dt = (h[90][0] - h[-90][0])[s.up] / 2, (h[90][1] - h[-90][1])[s.up] / 2; hinge('tilt', abs(t.mean()) - a.tilt, np.sign(t.mean()) * dt.mean(0), a.wtilt); sd = t.std() + 1e-9; hinge('tilt', sd - a.tilt, (t - t.mean()) @ dt / len(t) / sd, a.wtilt)
        k = len(s.e0) - 2; y_ = x - s.xr; hinge('trench', s.e0[:k] + s.ej[:k] @ y_ - a.bulge, s.ej[:k], .2)
        tz = s.tz + x @ s.dtz                                                          # front edge, row by row: no row ahead of the top or bottom centre by more than lead (0 at the side)
        for e_ in (0, -1): v = tz[s.rows] - tz[e_] - np.where(np.abs(s.rows - len(tz) // 2) < 3, 0., a.lead); hinge('edge', v, (s.dtz[:, s.rows] - s.dtz[:, [e_]]).T, .5)
        if a.dent < 100: hinge('dent', s.d0 + s.dj @ y_ - np.maximum(a.dent, s.dorig * a.keep), s.dj, a.wdent)
        q = s.pose; b = q.b; Q = q.Q + np.tensordot(x, q.dQ, 1); Q[:, 2] -= q.dz @ x; k = q.gap(Q) < 13; X = Q[k]; near = np.c_[np.clip(X[:, 0], -b['w'] / 2, b['w'] / 2), np.clip(X[:, 1], -b['h'] / 2, b['h'] / 2), np.clip(X[:, 2], -b['d'], 0)]; u = X - near; gp = np.linalg.norm(u, axis=1); u /= gp[:, None] + 1e-9; dG = np.einsum('ipc,pc->pi', q.dQ[:, k], u) - np.outer(u[:, 2], q.dz); hinge('box', 12. - gp, -dG, 1.)
        rr = np.hypot(Q[:, 0], Q[:, 1] - b['y']); k = (rr <= b['r'] + 1) & (Q[:, 2] < 33); hinge('cone', 32. - Q[k, 2], -(q.dQ[:, k, 2].T - q.dz), 1.)
        for (v, d, lim), g_ in zip(q.o, (a.side, a.top, 0.)): vv = v + x @ d - lim - g_; k = vv > 0; hinge('outline', vv[k], d[:, k].T, .7)
        xw = x[s.iswall]; Z = np.zeros((s.R1.shape[0], s.n)); Z[:, s.iswall] = a.reg * s.R1; add('smooth', a.reg * s.R1 @ xw, Z); lim = np.maximum(a.mm, a.rel * s.far); y = s.dn @ xw; Z = np.zeros((len(y), s.n)); Z[:, s.iswall] = np.sign(y)[:, None] * s.dn; hinge('trust', np.abs(y) - lim, Z, 3.)
        if s.tot is not None and a.tot > 0: add('waves', a.tot * (s.tot[0] + s.tot[1] @ x), a.tot * s.tot[1])
        k = np.flatnonzero(~s.iswall); Z = np.zeros((len(k), s.n)); Z[np.arange(len(k)), k] = np.sign(x[k]); hinge('lip', np.abs(x[k]) - a.lip, Z, 1.)
        if spk is not None: v, j = spk(x); add('speaker', v, j)
        return np.concatenate(r), np.concatenate(J), np.array(tag)
    def solve(s, a, x0=None, spk=None, iters=None, verbose=False):                     # damped Gauss-Newton
        x = np.zeros(s.n) if x0 is None else x0.copy(); lam = 1e-2; r, J, tag = s.rj(x, a, spk); F = r @ r
        for it in range(iters or a.nfev):
            A = J.T @ J; g = J.T @ r; ok = False
            for _ in range(8):
                dx = -np.linalg.solve(A + lam * (np.diag(np.diag(A)) + 1e-6 * np.eye(s.n)), g); r1, J1, tag1 = s.rj(x + dx, a, spk); F1 = r1 @ r1
                if F1 < F: ok = True; break
                lam *= 4
            if not ok: break
            gain = F - F1; x, r, J, tag, F = x + dx, r1, J1, tag1, F1; lam = max(lam / 5, 1e-6)
            if verbose: print(f'   it {it} cost {F:.4f} lam {lam:.1e}', flush=True)
            if gain < 1e-5 * F: break
        return x, {t: round(float((r[tag == t] ** 2).sum()), 3) for t in dict.fromkeys(tag)}
ARGS = dict(inner=3., load=.3, wload=1., zmax=99., all=4., wall=.6, tilt=1.5, wtilt=.25, bulge=8., dent=4., keep=1., reg=.5, lip=8., rel=0., nfev=60, hmin=76.5, hmax=83.5, vmin=46.5, vmax=52.5, wwin=.4, th=3., tv=3., lead=1., wdent=.3, tot=0., side=0., top=0., mm=3.)
def args(**k): return argparse.Namespace(**{**ARGS, **k})
def tell(m, a, x, cost, name='', full=True):
    P1 = m.wall(x); p1, z1 = m.at(x); F0 = home(m.f, m.p, m.z)[0]; e = check(P1)
    if full: F, q_ = say(name, m.f, p1, z1); print('   edge', e['edge_mm'], 'bulge top', max(e['bulge_pct']['top']), 'bottom', max(e['bulge_pct']['bottom']), 'side', max(e['bulge_pct']['side']), e['warnings'] or 'no warning', f'| deepest dent {dents(m.P).max():.1f} -> {dents(P1).max():.1f} mm (above the lip zone, to 120 mm: {dents(m.P)[:9].max():.1f} -> {dents(P1)[:9].max():.1f}) | largest move {np.linalg.norm(P1 - m.P, axis=-1).max():.1f} mm\n   pose', {k: round(float(v), 1) for k, v in position(P1).items()}, '\n   cost', {k: v for k, v in cost.items() if v > 5e-4}); return P1, F, q_
    H, V, h = beam(p1); F = home(m.f, p1, z1)[0]; q_ = pattern(m.f, H, V); print(f"{name:34s} home {F:.3f} H {q_['H_mean']:.1f} +-{q_['H_rms']:.2f} V {q_['V_mean']:.1f} +-{q_['V_rms']:.2f} pen {q_['pen']:.2f} Re z 826 {z1.real[0]:.2f} peak {z1.real[(m.f < 5600)].max():.2f} worst direction {max(2 * h[g][m.f >= 1600].std() for g in PHI):.1f} dent {dents(P1)[:9].max():.1f}", flush=True); return P1, F, q_
if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument('src'); q.add_argument('dst'); q.add_argument('mm', type=float); [q.add_argument('--' + k, type=type(v), default=v) for k, v in ARGS.items() if k != 'mm']; a = q.parse_args(); t = time.time(); m = Horn(a.src); s = Fit(m); t1 = time.time(); x, c = s.solve(a)
    for _ in range(3): s.shape_at(x); x, c = s.solve(a, x0=x)
    print(f'load {t1 - t:.0f} s, fit {time.time() - t1:.1f} s'); P1, F, q_ = tell(m, a, x, c, f'{a.src} -> {a.dst} PREDICTED'); np.save(W / f'{a.dst}_wall.npy', P1); json.dump(dict(pred=F, pattern=q_, args=vars(a), x=x.tolist()), open(SW / f'{a.dst}_pred.json', 'w'), default=float)
