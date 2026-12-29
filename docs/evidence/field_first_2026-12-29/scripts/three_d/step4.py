"""Free-wall step with the shape rules in it.  step4.py FROM TO RADIUS_MM [--load 0.5] [--hf 1.0] [--st 12] [--m 5] [--bulge 8] [--diag 5]
   Score parts: H and V wobble (as home_w1_12k7), angle windows, throat resistance floor from 826 Hz, 45 degree wobble, bulge and front-edge rules, smoothness, trust distance."""
import sys, json, time, argparse; from flex import *; from scipy.optimize import least_squares; from step import weights
def rough(D, reg): a = np.diff(D, 2, axis=2)[:, ::4, ::2]; b_ = np.diff(D, 2, axis=1)[:, ::2, ::4]; return reg * np.concatenate([a.reshape(len(D), -1), b_.reshape(len(D), -1)], 1).T
DZ = (30, 38, 50, 58, 66, 80, 94, 108, 122, 150)
def dent(P):                                               # mm by which the centre of top and side is lower than the highest shoulder of the same slice
    h = as_half(P); o = []
    for z in DZ:
        c = section(h, z); c = c[~np.isnan(c).any(1)]; ang = np.degrees(np.arctan2(c[:, 1], c[:, 0])); r = np.hypot(*c.T); u = ang >= 0; o += [c[:, 1].max() - np.interp(90, ang[u], r[u]), c[:, 0].max() - np.interp(0, ang, r)]
    return np.array(o)
HZ, HA = (38, 50, 58, 66, 74, 82, 94, 108, 122, 150), np.arange(0, 90.1, 7.5)
def hulldent(P):                                           # mm between the slice and a string stretched around it, every 7.5 degrees: 0 = no dent anywhere
    from scipy.spatial import ConvexHull
    h = as_half(P); o = []
    for z in HZ:
        c = section(h, z); c = c[~np.isnan(c).any(1)]; full = np.r_[c, c[::-1] * [-1, 1]]; H = ConvexHull(full); d = -(H.equations[:, :2] @ c.T + H.equations[:, 2:]).max(0); ang = np.degrees(np.arctan2(c[:, 1], c[:, 0])); o.append(np.interp(HA, ang, d))
    return np.array(o).ravel()
def solve_step(m, tag, a, x0=None, verbose=True):
    D, n = m.D, len(m.D); wh, wv = weights(m.f, 900., 12699.21), weights(m.f, 1600., 12699.21); lb = (m.f >= 820) & (m.f <= 5600); isw = np.array([t[0] != 'lip' for t in tag]); Rg = rough(D[isw], a.reg); mv = np.linalg.norm(D, axis=-1)
    N = unit_normal(m.P); dn = np.einsum('nijc,ijc->nij', D[isw], N)[:, ::3, ::4].reshape(isw.sum(), -1).T
    lim_n = np.maximum(a.radius, getattr(a, 'rel', 0.) * np.linalg.norm(m.P[::3, ::4], axis=-1).ravel())      # move limit per wall point: mm, or a share of the distance from the driver centre
    b0 = bulges(m.P); bj = np.array([(bulges(m.P + .5 * d) - bulges(m.P - .5 * d)) for d in D]).T; lim = np.r_[np.full(len(b0) - 2, a.bulge), 1., 0.]; diag = m.p.shape[1] > 80; up = m.f >= 1600; w0 = width45(m.p)[up].std() if diag else 0.
    cap = getattr(a, 'dent', 1e9); d0 = dent(m.P); dj = np.array([dent(m.P + .5 * d) - dent(m.P - .5 * d) for d in D]).T if cap < 1e8 else np.zeros((len(d0), n))
    capa = getattr(a, 'hull', 1e9); h0 = hulldent(m.P); hj = np.array([hulldent(m.P + .5 * d) - hulldent(m.P - .5 * d) for d in D]).T if capa < 1e8 else np.zeros((len(h0), n))
    def res(x):
        p, z = m.at(x); H, V = widths(p[:, :74]); mh, mv_ = wh @ H, wv @ V; r = [np.sqrt(wh) * (H - mh) / 3, np.sqrt(wv) * (V - mv_) / 3, [.4 * max(0, 76.5 - mh), .4 * max(0, mh - 83.5), .4 * max(0, 46.5 - mv_), .4 * max(0, mv_ - 53.5)], a.wload * np.clip(a.load - z.real[lb], 0, None) / .15 / np.sqrt(lb.sum())]
        for c in ((74, 111) if m.p.shape[1] > 120 else (74,) if diag else ()):
            W = width45(p, c)[up]; r.append(getattr(a, "wdiag", .5) * max(0, W.std() / a.diag - 1) * np.ones(1))
        b_ = b0 + bj @ x; r += [getattr(a, 'wshape', .06) * np.clip(b_ - np.maximum(lim, b0 if a.keep else -1e9), 0, None), .1 * np.clip(-b_[:-2] - getattr(a, 'pinch', 1e9), 0, None), .25 * np.clip(d0 + dj @ x - cap, 0, None), .15 * np.clip(h0 + hj @ x - capa, 0, None), Rg @ x[isw], 3 * np.clip(np.abs(dn @ x[isw]) - lim_n, 0, None), 1. * np.clip(np.abs(x[~isw]) - a.lip, 0, None)]
        return np.concatenate([np.atleast_1d(q) for q in r])
    s = least_squares(res, np.zeros(n) if x0 is None else x0, max_nfev=a.nfev, diff_step=1e-4); return s.x, s
if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument('src'); q.add_argument('dst'); q.add_argument('radius', type=float)
    for k, v in dict(load=.5, wload=1., wdiag=4., wshape=.06, pinch=1e9, dent=1e9, hull=1e9, rel=0., st=12, m=5, bulge=8., diag=5., reg=.5, lip=8., nfev=40, lo=.02, hi=.97, nlip=3).items(): q.add_argument('--' + k, type=type(v), default=v)
    q.add_argument('--keep', action='store_true'); a = q.parse_args(); t = time.time(); m = Free(a.src); D, tag = wall_fields(m.P, a.st, a.m, a.lo, a.hi, a.nlip); m.fields(D); x, s = solve_step(m, tag, a); F0, t0 = m.score(); F1, t1 = m.score(x); P1 = m.wall(x); p1, z1 = m.at(x); H, V = widths(p1[:, :74]); hi = m.f >= 7900; K = ('w1_h_mean_deg', 'w1_h_rms_deg', 'w1_v_mean_deg', 'w1_v_rms_deg')
    np.save(SW / f'{a.dst}_wall.npy', P1); open(SW / f'{a.dst}_mode.txt', 'w').write(m.mode); json.dump(dict(pred=F1, terms={k: t1[k] for k in K}, src=a.src, args=vars(a), x=x.tolist()), open(SW / f'{a.dst}_pred.json', 'w'))
    c = check(P1); print(f"{a.src} F {F0:.3f} -> {a.dst} PREDICTED F {F1:.3f} | H {t1[K[0]]:.1f} +-{t1[K[1]]:.2f} V {t1[K[2]]:.1f} +-{t1[K[3]]:.2f} | H top {np.round(H[hi]).astype(int)} V {np.round(V[hi]).astype(int)} | lowest Re z {z1.real[(m.f >= 800) & (m.f <= 5600)].min():.2f}" + (f" | 45 deg wobble {width45(m.p)[m.f >= 1600].std():.1f} -> {width45(p1)[m.f >= 1600].std():.1f}" if m.p.shape[1] > 80 else '') + (f" | 35 deg wobble {width45(m.p, 111)[m.f >= 1600].std():.1f} -> {width45(p1, 111)[m.f >= 1600].std():.1f}" if m.p.shape[1] > 120 else '') + f" | {len(D)} fields, largest move {np.linalg.norm(P1 - m.P, axis=-1).max():.1f} mm, {time.time() - t:.0f} s"); q0, q1 = dent(m.P), dent(P1); w0, w1 = hulldent(m.P), hulldent(P1); print(f'   deepest dent anywhere {w0.max():.1f} -> {w1.max():.1f} mm'); print(f'   dent before {q0.max():.1f} mm, after {q1.max():.1f} mm (top {q1[::2].max():.1f}, side {q1[1::2].max():.1f})'); print('   shape', c['edge_mm'], 'strongest waist %.0f %%' % -min(min(c['bulge_pct']['top']), min(c['bulge_pct']['side'])), 'worst bulge top %.0f side %.0f' % (max(c['bulge_pct']['top']), max(c['bulge_pct']['side'])), '; '.join(c['warnings']))
