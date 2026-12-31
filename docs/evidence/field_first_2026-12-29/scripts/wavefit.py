"""E2/E3: fit simple waves AND one wall together (Kirsch-Kress / 'objective-first' style). No mesh, no solver.
Inside: regular spherical waves about a point on the axis. Outside the mouth: outgoing even waves (baffle built in).
Rows: driver velocity, wall leak, join on a hemisphere, wanted beam (phase left free). Wall: angle along its length."""
import numpy as np, scipy.special as sp, time, json, sys
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from axi2 import hank, dhank, legP, C0, RHO, TH, Horn, beamwidth, FREQS
from e1 import dlegP
A0 = .018
def wall_from(p, n=121):
    """p = [length S, wall angles in rad at K stations]; the last station is 90 deg (flush with the baffle)"""
    S, th = p[0], np.r_[p[1:], np.pi / 2]; u = np.linspace(0, 1, len(th)); cs = CubicSpline(u, th, bc_type=((2, 0.), (1, 0.)))
    m = 1200; t = np.linspace(0, 1, m + 1); tm = .5 * (t[1:] + t[:-1]); a = cs(tm)
    r = A0 + S * np.r_[0, np.cumsum(np.sin(a))] / m; z = S * np.r_[0, np.cumsum(np.cos(a))] / m; z -= z[-1]
    i = np.linspace(0, m, n).astype(int); W = np.c_[r[i], z[i]]; ang = cs(t[i]); return W, ang
class Fit:
    def __init__(s, freqs, half_deg, zc=-.045, extra=26, R0=None, w_wall=1., w_beam=1., w_smooth=.02, q=2.5, bmax=.17, shape_deg=50):
        s.f = np.atleast_1d(freqs); s.extra = extra; s.half = np.radians(half_deg); s.zc = zc; s.wb, s.ww, s.ws, s.q, s.bmax = w_beam, w_wall, w_smooth, q, bmax
        s.th = np.radians(np.arange(0, shape_deg + .1, 5.)); s.T = 10 ** (-6.0206 / 20 * (s.th / s.half) ** q); s.phase = [np.zeros(len(s.th)) for _ in s.f]
    def system(s, W, ang, k, R0):
        """columns: interior c_n (scaled), exterior d_n ; returns blocks"""
        Rm = max(np.hypot(W[:, 0], W[:, 1] - s.zc).max(), np.hypot(R0, abs(s.zc)), R0 - s.zc); Ni = int(k * Rm + s.extra); Ne = 2 * (int(k * R0 + 5 + 1.8 * (k * R0) ** (1 / 3)) // 2)
        n = np.arange(Ni + 1); sc = 1 / np.maximum(np.abs(sp.spherical_jn(n, np.minimum(k * Rm, n + .5))), 1e-300)
        def inside(r, z):
            rho = np.hypot(r, z - s.zc) + 1e-12; c = (z - s.zc) / rho; P = legP(Ni, c); dP = dlegP(P, c); x = k * rho
            j = np.array([sp.spherical_jn(m, x) for m in n]) * sc[:, None]; dj = np.array([sp.spherical_jn(m, x, True) for m in n]) * sc[:, None]
            pr, pt = k * dj * P, j * dP / rho; si = r / rho
            return (j * P).T, (pr * si + pt * c).T, (pr * c - pt * si).T            # p, dp/dr, dp/dz
        ne = np.arange(0, Ne + 1, 2)
        gx, gw = np.polynomial.legendre.leggauss(max(24, int(k * s.bmax * 1.3) + 16)); ct = .5 * (gx + 1); wt = np.sqrt(.5 * gw) * R0
        p, pr, pz = inside(R0 * np.sqrt(1 - ct ** 2), R0 * ct); st = np.sqrt(1 - ct ** 2); dn = pr * st[:, None] + pz * ct[:, None]
        Pe = legP(Ne, ct)[::2]; h, dh = hank(ne, k * R0), dhank(ne, k * R0); Eh = (Pe * 1.0).T; Ed = (Pe * (dh / h)[:, None]).T
        g = 1 / k; b = [np.c_[p, -Eh] * wt[:, None] * 1., np.c_[dn * g, -Ed] * wt[:, None]]; y = [np.zeros(len(ct)), np.zeros(len(ct))]
        # driver disc: dp/dz = i k rho c v  -> normalised to 1 in units of rho c
        rt, wr = np.polynomial.legendre.leggauss(12); rt = .5 * A0 * (rt + 1); wr = np.sqrt(.5 * A0 * wr * rt)
        _, _, pz = inside(rt, np.full_like(rt, W[0, 1])); b.append(np.c_[pz * g, np.zeros((12, len(ne)))] * wr[:, None]); y.append(1j * wr)
        # baffle ring between mouth edge and hemisphere is rigid too
        br, bw = np.polynomial.legendre.leggauss(10); l = R0 - W[-1, 0]; br = W[-1, 0] + l * (br + 1) / 2; bw = np.sqrt(bw * l / 2 * br)
        _, _, pz = inside(br, np.zeros_like(br)); b.append(np.c_[pz * g, np.zeros((10, len(ne)))] * bw[:, None]); y.append(np.zeros(10))
        hard = (np.vstack(b), np.concatenate(y))
        ds = np.hypot(*np.gradient(W, axis=0).T); ww = np.sqrt(ds * W[:, 0]); _, pr, pz = inside(*W.T)
        wall = np.c_[(pr * np.cos(ang)[:, None] - pz * np.sin(ang)[:, None]) * g, np.zeros((len(W), len(ne)))] * ww[:, None]
        far = np.c_[np.zeros((len(s.th), Ni + 1)), (((-1j) ** (ne + 1) / (k * h))[:, None] * legP(Ne, np.cos(s.th))[::2]).T]
        return hard, wall, far
    def inner(s, W, ang, i, its=3):
        k = 2 * np.pi * s.f[i] / C0; R0 = W[-1, 0] + .012; (H, y), L, F = s.system(W, ang, k, R0); sc = np.sqrt(np.pi) and 1 / A0 * np.sqrt(2)
        amp = None; m = H.shape[1]; c = None
        for it in range(its):                      # beam phase is free: refresh it and the level
            Dt = s.T * np.exp(1j * s.phase[i]); rows = [H * sc * 8, L * sc * s.ww]; rhs = [y * sc * 8, np.zeros(len(L))]
            # wanted beam: D(th) - g*Dt = 0 with free complex level g (extra column); scaled by the power level of a unit source
            lev = A0 / 2 / np.tan(s.half / 1.2) ; col = np.zeros((H.shape[0] + L.shape[0], 1))
            M = np.r_[np.c_[np.vstack(rows), col], np.c_[F / lev, -Dt[:, None]] * s.wb / np.sqrt(len(s.th))]; b = np.r_[np.concatenate(rhs), np.zeros(len(s.th))]
            x, *_ = np.linalg.lstsq(M, b, rcond=1e-11); D = F @ x[:m]; new = np.angle(D / D[0])
            if its == 1: break
            if np.abs(np.exp(1j * new) - np.exp(1j * s.phase[i])).max() < 1e-2: s.phase[i] = new; break
            s.phase[i] = new
        res = M @ x - b; lk = L @ x[:m]; drive = np.abs(y) .max() * 0 + np.sqrt(A0 ** 2 / 2)
        out = dict(leak=float(np.linalg.norm(lk) / drive), hard=float(np.linalg.norm(H @ x[:m] - y) / drive), beam=D)
        return (res, out)
    def resid(s, p, its=1):
        W, ang = wall_from(p); r = []
        for i in range(len(s.f)):
            e, _ = s.inner(W, ang, i, its); r += [e.real, e.imag]
        a = np.r_[p[1:], np.pi / 2]; r.append(s.ws * np.diff(a, 2) * 10)
        r.append([3 * max(0, W[-1, 0] - s.bmax) / .01, 3 * max(0, .010 - W[:, 0].min()) / .001]); return np.concatenate(r)
    def fit(s, p, n=25, lam=1e-2, budget=60., log=None):
        """Levenberg-Marquardt; the wall is the only nonlinear unknown, the waves are solved inside (variable projection)"""
        sc = np.r_[.02, np.full(len(p) - 1, .2)]; t = time.time(); p = np.array(p, float); r = s.resid(p, 4); c = r @ r; hist = [c]
        for it in range(n):
            r = s.resid(p, 1); J = np.stack([(s.resid(p + 1e-4 * sc[j] * np.eye(len(p))[j], 1) - r) / 1e-4 for j in range(len(p))], 1); ph = [q.copy() for q in s.phase]; ok = False
            for _ in range(6):
                H = J.T @ J; d = -np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-3 * np.trace(H) / len(p)), J.T @ r); d = np.clip(d, -1.5, 1.5); q = p + d * sc
                q[0] = np.clip(q[0], .06, .45); q[1:] = np.clip(q[1:], -.6, 1.9); s.phase = [x.copy() for x in ph]; rn = s.resid(q, 3); cn = rn @ rn
                if cn < c: ok = True; break
                lam *= 5
            if not ok: s.phase = ph; break
            done = c - cn < 1e-4 * c; p, c, lam = q, cn, max(lam / 4, 1e-6); hist.append(c)
            if log: log(it, c, p)
            if done or time.time() - t > budget: break
        return p, hist
def check(W, freqs=FREQS, h_lam=.6):
    h = Horn(W, h_lam=h_lam); O = [h.solve(f) for f in freqs]; return h, O, np.array([beamwidth(o['D']) for o in O]), np.array([o['Z'] for o in O])
