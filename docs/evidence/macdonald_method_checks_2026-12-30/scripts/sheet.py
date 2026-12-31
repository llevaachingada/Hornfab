"""The MacDonald method on a thin sheet, in one file. CPU, seconds per case. Lengths in metres.

A sheet is the middle surface of a thin sound passage: X(a, b), a = 0 at the inlet, a = 1 at the outlet, b from wall to wall.
1. Laplace on the sheet gives u (0 at the inlet, 1 at the outlet) and its partner v (0 at one wall, 1 at the other).
2. Both of his measures are ratios of one number, the steepness |grad u|:
     stretch  s_n = (lowest steepness on that front) / (steepness here)        1 = long enough, below 1 = path too short here
     area     a_f = (steepness at the inlet of that streamline) / (steepness here)
   This equals his streamline tracing (his 5.3.1 and Eqs 16 to 18) but needs no tracing and no second derivative.
3. Ripples: a sine along his coordinate xi_n, height from s_n, pushed out along the surface normal.
4. Gap: his Eqs 49 to 52.
5. Check: the wave equation on the rippled sheet, with the gap as weight. His solver could not do this on sheets.
The equations are stated here and assembled by the public scikit-fem library (hard rule 2: do not import this into hornlab_search/).
"""
import os
os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
import numpy as np, skfem as fem
from scipy.interpolate import RectBivariateSpline
from scipy.sparse.linalg import splu
from scipy.special import ellipe
C = 343.0


def sine_height(ratio):
    """Height A over period L of a sine whose length is ratio x L. Inverse of his Eq 39, by table (exact elliptic integral)."""
    q = np.linspace(0, 3, 6001); k = (2 * np.pi * q) ** 2
    return np.interp(ratio, 2 / np.pi * np.sqrt(1 + k) * ellipe(k / (1 + k)), q)


class Sheet:
    def __init__(s, X, h=None, na=90, nb=24):
        """X: array 3 x n_a x n_b on an even (a, b) grid. h: gap on the same grid (any unit), or None for an even gap."""
        s.memo = {}; s.X = np.asarray(X, float); n, m = s.X.shape[1:]; s.a, s.b = np.linspace(0, 1, n), np.linspace(0, 1, m)
        s.S = [RectBivariateSpline(s.a, s.b, q) for q in s.X]; s.h = None if h is None else RectBivariateSpline(s.a, s.b, h)
        s.m = fem.MeshQuad.init_tensor(np.linspace(0, 1, na + 1), np.linspace(0, 1, nb + 1)); e = fem.ElementQuad2()
        s.B = fem.Basis(s.m, e, intorder=4); f = lambda i, v: s.m.facets_satisfying(lambda q: np.abs(q[i] - v) < 1e-9)
        s.fac = dict(inlet=f(0, 0), outlet=f(0, 1), wall0=f(1, 0), wall1=f(1, 1)); s.e = e
        s.K, s.M = s._form(False), s._form(True)

    def _metric(s, x):
        x = np.asarray(x); key = (x.shape, x.flat[0], x.flat[x.size // 2 - 1], x.flat[x.size // 2], x.flat[-1])                     # skfem asks for the same points again and again
        if key not in s.memo:
            a, b = x[0].ravel(), x[1].ravel(); A = np.array([q.ev(a, b, dx=1) for q in s.S]); B = np.array([q.ev(a, b, dy=1) for q in s.S])
            r = lambda q: q.reshape(x[0].shape); s.memo[key] = r((A * A).sum(0)), r((A * B).sum(0)), r((B * B).sum(0)), (1. if s.h is None else r(s.h.ev(a, b)))
        return s.memo[key]

    def _form(s, mass):
        def f(u, v, w):
            E, F, G, h = s._metric(w.x); d = E * G - F * F; q = h * np.sqrt(d)
            if mass: return q * u * v
            return q / d * (G * u.grad[0] * v.grad[0] - F * (u.grad[0] * v.grad[1] + u.grad[1] * v.grad[0]) + E * u.grad[1] * v.grad[1])
        return fem.BilinearForm(f).assemble(s.B).tocsc()

    def _laplace(s, zero, one):
        D0, D1 = (s.B.get_dofs(s.fac[q]).all() for q in (zero, one)); u = np.zeros(s.B.N); u[D1] = 1.; D = np.union1d(D0, D1)
        return fem.solve(*fem.condense(s.K, np.zeros(s.B.N), x=u, D=D))

    def fronts(s, nu=241, nv=61, grid=(181, 61)):
        """Redraw the sheet on fronts (u) and streamlines (v), evenly spaced in xi. Returns a dict with s_n, a_f, lengths."""
        u, v = s._laplace('inlet', 'outlet'), s._laplace('wall0', 'wall1')
        ga, gb = np.linspace(0, 1, grid[0]), np.linspace(0, 1, grid[1]); Ga, Gb = np.meshgrid(ga, gb, indexing='ij'); pr = s.B.probes(np.array([Ga.ravel(), Gb.ravel()]))
        steep = lambda q: (lambda M: np.sqrt(np.maximum((M[2] * q.grad[0]**2 - 2 * M[1] * q.grad[0] * q.grad[1] + M[0] * q.grad[1]**2) / (M[0] * M[2] - M[1]**2), 0)))
        ui = s.B.interpolate(u); rhs = fem.LinearForm(lambda w_, w: steep(w['u'])(s._metric(w.x)) * w_).assemble(s.B, u=ui); gn = splu(fem.BilinearForm(lambda p, q, w: p * q).assemble(s.B).tocsc()).solve(rhs)
        U, V, Gn = (q.reshape(Ga.shape) for q in (np.clip(pr @ u, 0, 1), np.clip(pr @ v, 0, 1), pr @ gn)); sg = RectBivariateSpline(ga, gb, Gn); su, sv = RectBivariateSpline(ga, gb, U), RectBivariateSpline(ga, gb, V); near = np.linspace(0, 1, nv)
        def place(uu):                                                                                                            # find (a, b) for wanted (u, v): Newton
            tu, tv = np.repeat(uu, nv), np.tile(near, len(uu)); a = np.interp(tu, U[:, grid[1] // 2], ga); b = np.interp(tv, V[grid[0] // 2], gb)
            for _ in range(25):
                ru, rv = su.ev(a, b) - tu, sv.ev(a, b) - tv; j = [su.ev(a, b, dx=1), su.ev(a, b, dy=1), sv.ev(a, b, dx=1), sv.ev(a, b, dy=1)]; d = j[0] * j[3] - j[1] * j[2]
                d = np.where(np.abs(d) < 1e-9, 1e-9, d); da, db = np.clip(-(j[3] * ru - j[1] * rv) / d, -.1, .1), np.clip(-(j[0] * rv - j[2] * ru) / d, -.1, .1)
                a = np.where(tu <= 0, 0, np.where(tu >= 1, 1, np.clip(a + da, 0, 1))); b = np.where(tv <= 0, 0, np.where(tv >= 1, 1, np.clip(b + db, 0, 1)))
                if max(np.abs(da).max(), np.abs(db).max()) < 1e-10: break
            s.miss = float(max(np.abs(su.ev(a, b) - tu).max(), np.abs(sv.ev(a, b) - tv).max())); q = (a.reshape(len(uu), nv), b.reshape(len(uu), nv))
            return np.array([f.ev(*q) for f in s.S]), sg.ev(*q)
        uu = np.linspace(0, 1, 2 * nu - 81 if nu > 120 else nu); w = 1 / place(uu)[1].min(1); r = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2 * np.diff(uu))]     # longest way so far
        un = np.interp(np.linspace(0, r[-1], nu), r, uu); un[0], un[-1] = 0, 1; Y, g = place(un); step = lambda ax: np.sqrt((np.diff(Y, axis=ax) ** 2).sum(0))
        return dict(X=Y, u=un, sn=g.min(1, keepdims=True) / g, af=g[0][None] / g, need=r[-1], path=step(1).sum(0), width=step(2).sum(1))

    def ripple(s, n, offset=.01, fr=None, gap=None, area=None, over=1., warp=0.):
        """n sine ripples along xi_n, heights from s_n (his Fig 39 and the 'stretch offset' of 6.2.1). Returns Sheet, info.
        gap=None: even gap. gap='smooth': his area step with a_f from the sheet BEFORE rippling (his Fig 86). area: wanted area law of xi_n, default even base gap.
        over: ask for more path than the drawing needs, because a thick gap cuts corners (ours, see thick_ripple.py; not in the dissertation).
        warp: uneven spacing, ripple length grows from (1 - warp) to (1 + warp) of the mean along the way (ours, he used even spacing)."""
        f = fr or s.fronts(); X = f['X']; sn = f['sn'] - offset; z = np.linspace(0, 1, X.shape[1]); d = 1 / (1 + warp * (2 * z - 1)); turn = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(z))]
        ph = 2 * np.pi * n * (turn / turn[-1])[:, None]; Lp = f['need'] / (n * np.gradient(turn / turn[-1], z))[:, None]; loc = f['sn'] * Lp
        A = loc * sine_height(1 + (1 / sn - 1) * over)
        Ta, Tb = np.gradient(X, axis=1), np.gradient(X, axis=2); N = np.cross(Ta, Tb, axis=0); N /= np.linalg.norm(N, axis=0)
        Y = X + A[None] * np.sin(ph)[None] * N
        k = A * (2 * np.pi / loc) ** 2; info = dict(height_mm=float(A.max() * 1e3), period_mm=(float(loc.min() * 1e3), float(loc.max() * 1e3)), slope_deg=float(np.degrees(np.arctan((2 * np.pi * A / loc).max()))), tightest_radius_mm=float(1e3 / k.max()) if k.max() > 0 else np.inf)
        h = None
        if gap: wn = f['width'] / f['width'][0]; h = (wn if area is None else area(np.linspace(0, 1, len(wn))) / area(0.))[:, None] / f['af']; info['gap_correction'] = (float((f['af'] ** -1 * wn[:, None]).min()), float((f['af'] ** -1 * wn[:, None]).max()))
        return Sheet(Y, h=h, na=max(90, 14 * n)), info

    def wave(s, F, curv=0.):
        """Even push at the inlet, plain rho-c outlet as in the dissertation (curv: extra term for a curved outlet front).
        Returns level range dB, phase range as path mm, mean level dB, inlet resistance and reactance (rho c)."""
        w = lambda u, v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * u * v; l = lambda v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * v
        bo = fem.FacetBasis(s.m, s.e, facets=s.fac['outlet'], intorder=4); bi = fem.FacetBasis(s.m, s.e, facets=s.fac['inlet'], intorder=4)
        Bo, Li = fem.BilinearForm(w).assemble(bo).tocsc(), fem.LinearForm(l).assemble(bi); D = s.B.get_dofs(s.fac['outlet']).all(); out = []
        y = s.B.doflocs[1, D]; D = D[np.argsort(y)]
        for f in F:
            k = 2 * np.pi * f / C; p = splu((s.K - k * k * s.M + (1j * k + curv) * Bo).tocsc()).solve(1j * k * Li.astype(complex)); q = p[D]
            z = (Li @ p) / Li.sum(); L = 20 * np.log10(np.abs(q)); out.append((np.ptp(L), np.ptp(np.unwrap(np.angle(q))) / k * 1e3, L.mean(), z.real, z.imag))
        s.last = (np.sort(y), q); return np.array(out)


def strip(line, width, n=241, m=41):
    """Flat channel of even width around a centre line given as (x(t), y(t)), t in 0..1."""
    t = np.linspace(0, 1, n); x, y = line(t); dx, dy = np.gradient(x, t, edge_order=2), np.gradient(y, t, edge_order=2); q = np.hypot(dx, dy); o = np.linspace(-.5, .5, m) * width
    return np.array([x[:, None] - dy[:, None] / q[:, None] * o, y[:, None] + dx[:, None] / q[:, None] * o, np.zeros((n, m))])


def channel_wedge(half=.04, lead=.12, rad=.05, ang=45., out=.169, n=301, m=61):
    """Half of a straight channel that opens into a wedge (his 5.1 and 7.4.4). half: half width; rad: corner radius; out: outlet arc radius."""
    th = np.radians(ang); xw, yw = lead + rad * np.sin(th), half + rad * (1 - np.cos(th)); apex = xw - yw / np.tan(th); e = (apex + out * np.cos(th), out * np.sin(th))
    L1, L2, L3 = lead, rad * th, np.hypot(e[0] - xw, e[1] - yw); q = np.linspace(0, L1 + L2 + L3, n); t = np.clip((q - L1) / rad, 0, th); r = np.maximum(q - L1 - L2, 0)
    wx = np.minimum(q, L1) + rad * np.sin(t) + r * np.cos(th); wy = half + rad * (1 - np.cos(t)) + r * np.sin(th)
    b = np.linspace(0, 1, m); a = np.linspace(0, 1, n)[:, None]; W = np.array([wx, wy])[:, :, None]                                # smooth map: wall, axis, outlet arc exact
    A = np.array([a * (apex + out), 0 * a]); g = b * th; arc = np.array([apex + out * np.cos(g), out * np.sin(g)]); chord = np.array([(1 - b) * (apex + out) + b * wx[-1], b * wy[-1]])
    Y = A * (1 - b) + W * b + (arc - chord)[:, None, :] * a ** 3 * (4 - 3 * a); return np.array([Y[0], Y[1], 0 * Y[0]])


def ring_to_slot(D, H, L, fan=0., n=201, m=61, push=1., belly=0., wing=0., lead=0., law='blend'):
    """Quarter of a sheet from a ring (diameter D) to a slot (height H along its line) over a depth L. fan: half angle of the slot arc, degrees.
    belly pushes the middle outward (longer middle path), wing pushes the ends outward (longer end path), both in metres.
    law 'arc': his appendix 3.3.4, an arc of fixed length that opens from 90 to 0 degrees. 'blend': cosine blend as in his 7.6."""
    b = np.linspace(0, 1, m)[None]; r = D / 2
    if law == 'arc':
        a = np.linspace(0, 1, n)[:, None]; al = np.maximum(np.pi / 2 * (1 - a), 1e-5); R = (H / 2) / al; g = b * al; return np.array([np.broadcast_to(a * L, (n, m)), R * np.sin(g), R * (np.cos(g) - np.cos(al))])
    e = lead / push; T = L + 2 * e; q = np.linspace(0, T, n)[:, None]; a = np.clip((q - e) / L, 0, 1);                             # straight ends run at the speed of the blend, so the grid has no kink
    f = np.radians(fan); th = b * np.pi / 2
    if f > 0: Rs = H / 2 / f; P1 = (L - Rs * (1 - np.cos(b * f)), Rs * np.sin(b * f)); d1 = (np.cos(b * f), np.sin(b * f))
    else: P1 = (L + 0 * b, b * H / 2); d1 = (1 + 0 * b, 0 * b)
    h00, h10, h01, h11 = 2 * a**3 - 3 * a**2 + 1, a**3 - 2 * a**2 + a, -2 * a**3 + 3 * a**2, a**3 - a**2; k = push * L; o1, o2 = np.minimum(q, e) * push, np.maximum(q - e - L, 0) * push
    x = h10 * k + h01 * P1[0] + h11 * k * d1[0] + o1 + (o2 * d1[0]) + 0 * b; y = h00 * r * np.sin(th) + h01 * P1[1] + h11 * k * d1[1] + o2 * d1[1] + wing * np.sin(np.pi * a) ** 2 * np.sin(th)
    z = (.5 + .5 * np.cos(np.pi * a)) * r * np.cos(th) + belly * np.sin(np.pi * a) ** 2 * np.cos(th); return np.array([x, y, z])
