"""One guarded free-wall step on a wrapped speaker horn.   hstep.py FROM TO MM [--load .3 --wload 1 --all 2 --dent 0 --vmax 53 ...]
Inside the fit: H and V steady and in the owner's windows, throat resistance floor, steady beam in all 13 directions, front-edge and trench rules, dents, outline, woofer and box clearance at the same pose, smooth wall, trust distance."""
import argparse, json; from hmodel import *; from hfields import *; from scipy.optimize import least_squares; from scipy.spatial import ConvexHull; from tools.horn_sections import check, section
def weights(f, lo, hi):
    x = np.log2(f); w = np.zeros(len(f)); i = np.flatnonzero((f >= lo * .999) & (f <= hi * 1.001))
    for a, b_ in zip(i[:-1], i[1:]): w[a] += (x[b_] - x[a]) / 2; w[b_] += (x[b_] - x[a]) / 2
    return w / w.sum()
HZ, HA = (30, 40, 50, 60, 70, 80, 92, 105, 120, 135, 150, 165), np.arange(-90, 90.1, 7.5)
def dents(P):                                                                          # mm inside a string stretched around the slice, every 7.5 degrees
    o = []
    for z in HZ: c = section(P, z); c = c[~np.isnan(c).any(1)]; H = ConvexHull(np.r_[c, c[::-1] * [-1, 1]]); d = -(H.equations[:, :2] @ c.T + H.equations[:, 2:]).max(0); o.append(np.interp(HA, np.degrees(np.arctan2(c[:, 1], c[:, 0])), d))
    return np.array(o)
def edges(P): c = check(P); e, q = c['edge_mm'], c['bulge_pct']; m = min(e['top'], e['bottom']); return np.nan_to_num(np.r_[q['top'], q['bottom'], q['side'], e['corner'] - m, e['side'] - m])
class Horn:
    def __init__(s, name, parts='abcd'):
        s.name = name; s.f, s.p, s.z, Z = load(name, parts); s.P = Z[0]['wall']; s.D, s.tag = fields(s.P); i = np.argsort(np.concatenate([z['f'] for z in Z])); J, K = [], []
        for z in Z:
            if 'J' in z.files: J.append(z['J']); K.append(z['K'])
            else: c = Carry(z['V'], s.P); W_ = np.array([c(d) for d in s.D]).reshape(len(s.D), -1); J += [np.stack([(W_ @ S.reshape(-1, S.shape[-1])).T for S in z['S']])]; K += [np.stack([W_ @ q.ravel() for q in z['Sz']])]
        s.J, s.K = np.concatenate(J)[i], np.concatenate(K)[i]
    def at(s, x): dp, dz = s.J @ x, s.K @ x; r = dp / s.p; return s.p * np.exp(np.clip(r.real, -3, 3) + 1j * r.imag), s.z + dz
    def wall(s, x): return s.P + np.tensordot(x, s.D, 1)
class Pose:                                                                            # woofer and box clearance with spacing S and forward projection p held, plus the outline
    def __init__(s, P, D, S=220., woofer='10', p=None, grow=.3):
        b = BX[woofer]; s.p = position(P, S)['p'] if p is None else p; sh = lambda X: np.r_[dense(X, 2), dense(skin(X), 2)]; Q0 = sh(P); s.z0 = P[..., 2].max(); s.zi = np.unravel_index(P[..., 2].argmax(), P[..., 2].shape); s.b, s.S = b, S
        dQ = np.array([(sh(P + .05 * d) - Q0) / .05 for d in D]); Q = Q0 + [0, b['y'] + S, s.p - s.z0]; rr = np.hypot(Q[:, 0], Q[:, 1] - b['y']); k = (s.gap(Q) < 30) | ((rr < b['r'] + 15) & (Q[:, 2] < 60)); s.Q, s.dQ = Q[k], dQ[:, k]; s.dz = np.zeros(len(D))      # the driver stays where it is; a longer front edge reaches further forward
        lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); F, dF = P.reshape(-1, 3), D.reshape(len(D), -1, 3); s.o = [(F[m, a] * g, dF[:, m, a] * g, lim * g + grow) for a, g, lim in ((0, 1, hi[0]), (1, 1, hi[1]), (1, -1, lo[1])) for m in [F[:, a] * g > lim * g - 12]]
    def gap(s, Q): b = s.b; return np.sqrt((np.maximum(np.c_[abs(Q[:, 0]) - b['w'] / 2, abs(Q[:, 1]) - b['h'] / 2, np.maximum(Q[:, 2], -b['d'] - Q[:, 2])], 0) ** 2).sum(1))
    def res(s, x, need=(12., 32.)):
        Q = s.Q + np.tensordot(x, s.dQ, 1); Q[:, 2] -= s.dz @ x; b = s.b; g = np.clip(need[0] - s.gap(Q), 0, None); rr = np.hypot(Q[:, 0], Q[:, 1] - b['y']); c = np.clip(need[1] - Q[:, 2], 0, None) * np.clip((b['r'] + 1 - rr) / 2, 0, 1)
        return np.r_[np.sqrt((g ** 2).sum()), np.sqrt((c ** 2).sum()), [np.sqrt((np.clip(v + x @ d - lim, 0, None) ** 2).sum()) for v, d, lim in s.o]]
def rough(D, reg): a = np.diff(D, 2, axis=2)[:, ::4, ::2]; b_ = np.diff(D, 2, axis=1)[:, ::2, ::4]; return reg * np.concatenate([a.reshape(len(D), -1), b_.reshape(len(D), -1)], 1).T
def step(m, a, x0=None):
    D, n = m.D, len(m.D); wall = np.array([t[0] != 'lip' for t in m.tag]); wh, wv = weights(m.f, 900., 12699.21), weights(m.f, 1600., 12699.21); lb = (m.f >= 820) & (m.f <= 5600); up = m.f >= 1600; Rg = rough(D[wall], a.reg); N = normals(m.P)
    dn = np.einsum('nijc,ijc->nij', D[wall], N)[:, ::3, ::4].reshape(wall.sum(), -1).T; lim = np.maximum(a.mm, a.rel * np.linalg.norm(m.P[::3, ::4], axis=-1).ravel()); e0 = edges(m.P); ej = np.array([edges(m.P + .5 * d) - edges(m.P - .5 * d) for d in D]).T; cap = np.r_[np.full(len(e0) - 2, a.bulge), 1., 0.]
    d0 = dents(m.P).ravel(); dj = np.array([(dents(m.P + .5 * d) - dents(m.P - .5 * d)).ravel() for d in D]).T; dcap = np.maximum(a.dent, d0) if a.dent < 100 else np.full(len(d0), 1e9); pose = Pose(m.P, D)
    def parts(x):
        p, z = m.at(x); H, V, h = beam(p); mh, mv = wh @ H, wv @ V; r = dict(H=np.sqrt(wh) * (H - mh) / 3, V=np.sqrt(wv) * (V - mv) / 3, win=.4 * np.r_[max(0, a.hmin - mh), max(0, mh - a.hmax), max(0, a.vmin - mv), max(0, mv - a.vmax)], load=a.wload * np.clip(a.load - z.real[lb], 0, None) / .15 / np.sqrt(lb.sum()))
        r['all'] = np.array([a.wall * max(0, 2 * h[g][up].std() / a.all - 1) for g in PHI[3:]]); t = (h[90] - h[-90])[up] / 2; r['tilt'] = a.wtilt * np.r_[max(0, abs(t.mean()) - a.tilt), max(0, t.std() - a.tilt)] / 2
        r['edge'] = .2 * np.clip(e0 + ej @ x - cap, 0, None); r['dent'] = .15 * np.clip(d0 + dj @ x - dcap, 0, None); r['pose'] = 1.5 * pose.res(x); r['smooth'] = Rg @ x[wall]; r['trust'] = 3 * np.clip(np.abs(dn @ x[wall]) - lim, 0, None); r['lip'] = np.clip(np.abs(x[~wall]) - a.lip, 0, None); return r
    s = least_squares(lambda x: np.concatenate([np.atleast_1d(v).ravel() for v in parts(x).values()]), np.zeros(n) if x0 is None else x0, max_nfev=a.nfev, diff_step=1e-4); return s.x, {k: float((np.asarray(v) ** 2).sum()) for k, v in parts(s.x).items()}, pose
ARGS = dict(load=.3, wload=1., all=4., wall=.6, tilt=1.5, wtilt=.5, bulge=8., dent=4., reg=.5, lip=8., rel=0., nfev=25, hmin=76.5, hmax=83.5, vmin=46.5, vmax=52.5)
if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument('src'); q.add_argument('dst'); q.add_argument('mm', type=float); [q.add_argument('--' + k, type=type(v), default=v) for k, v in ARGS.items()]; a = q.parse_args(); t = time.time(); m = Horn(a.src); x, c, pose = step(m, a); P1 = m.wall(x); p1, z1 = m.at(x); np.save(W / f'{a.dst}_wall.npy', P1); F0 = home(m.f, m.p, m.z)[0]
    print(f'{a.src} home score {F0:.3f}, {time.time() - t:.0f} s; cost parts', {k: round(v, 3) for k, v in c.items() if v > 5e-4}); F, q_ = say(f'{a.dst} PREDICTED', m.f, p1, z1); e = check(P1); po = position(P1); print('   edge', e['edge_mm'], 'bulge top', max(e['bulge_pct']['top']), 'bottom', max(e['bulge_pct']['bottom']), 'side', max(e['bulge_pct']['side']), e['warnings'] or 'no warning', f'| deepest dent {dents(m.P).max():.1f} -> {dents(P1).max():.1f} mm | largest move {np.linalg.norm(P1 - m.P, axis=-1).max():.1f} mm\n   pose', {k: round(float(v), 1) for k, v in po.items()})
    json.dump(dict(pred=F, pattern=q_, args=vars(a), x=x.tolist()), open(SW / f'{a.dst}_pred.json', 'w'), default=float)
