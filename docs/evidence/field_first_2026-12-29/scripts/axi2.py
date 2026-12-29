"""Throwaway research helper (not for the repo's solver path): round horn in an infinite baffle.
FEM matrices come from NGSolve (existing library). Open air is closed exactly with outgoing spherical waves (even n).
Metres, e^{-iwt}. z=0 baffle, horn cavity z<0, flat driver disc at z=-L moving with unit velocity."""
import numpy as np, scipy.special as sp, scipy.sparse as ss, scipy.sparse.linalg as sla
from scipy.interpolate import CubicSpline, PchipInterpolator
import ngsolve as ng
from ngsolve import H1, BilinearForm, grad, dx, x, y, Mesh
from netgen.occ import Pnt, Segment, SplineApproximation, SplineInterpolation, ArcOfCircle, Wire, Face, OCCGeometry
C0, RHO = 343.2, 1.2
FREQS = 1000 * 2 ** (np.arange(-1, 12) / 3.0)            # 794 Hz .. 12.7 kHz, third octave
TH = np.radians(np.arange(0, 91, 2.5))

def hank(n, z): return sp.spherical_jn(n, z) + 1j * sp.spherical_yn(n, z)
def dhank(n, z): return sp.spherical_jn(n, z, True) + 1j * sp.spherical_yn(n, z, True)
def legP(nmax, c):
    c = np.asarray(c, float); P = np.zeros((nmax + 1,) + c.shape); P[0] = 1
    if nmax > 0: P[1] = c
    for n in range(1, nmax): P[n + 1] = ((2 * n + 1) * c * P[n] - n * P[n - 1]) / (n + 1)
    return P

class Horn:
    def __init__(self, wall, f_max=12699., order=5, h_lam=0.8, gap=0.25, nwall=161, smooth=True, extra=14, hc=0.0006, grading=0.35):
        w = self.wall = np.asarray(wall, float); lam = C0 / f_max; self.a, self.L, self.b = w[0, 0], -w[0, 1], w[-1, 0]
        R0 = self.R0 = self.b + max(gap * lam, 0.004); self.order = order
        pts = [Pnt(float(r), float(z), 0) for r, z in w]; s2 = np.sqrt(.5)
        spl = SplineApproximation(pts, deg_min=3, deg_max=5, tol=1e-7) if smooth else None
        walls = [spl] if smooth else [Segment(p, q) for p, q in zip(pts[:-1], pts[1:])]
        edges = [Segment(Pnt(0, R0, 0), Pnt(0, -self.L, 0)), Segment(Pnt(0, -self.L, 0), pts[0])] + walls + \
                [Segment(pts[-1], Pnt(R0, 0, 0)), ArcOfCircle(Pnt(R0, 0, 0), Pnt(R0 * s2, R0 * s2, 0), Pnt(0, R0, 0))]
        F = Face(Wire(edges)); h = h_lam * lam
        for v in F.vertices:                                # refine at the driver corner and the mouth edge (field is singular there)
            p = v.p
            if np.hypot(p.x - self.a, p.y + self.L) < 1e-7 or np.hypot(p.x - self.b, p.y) < 1e-7: v.maxh = hc
        self.mesh = Mesh(OCCGeometry(F, dim=2).GenerateMesh(maxh=h, grading=grading)); self.mesh.Curve(order)
        fes = self.fes = H1(self.mesh, order=order); u, v = fes.TnT()
        K = BilinearForm(grad(u) * grad(v) * x * dx(bonus_intorder=1)).Assemble().mat
        M = BilinearForm(u * v * x * dx(bonus_intorder=1)).Assemble().mat
        def sc(m): r, c, d = m.COO(); return ss.csc_matrix((np.array(d), (np.array(r), np.array(c))), shape=(fes.ndof,) * 2)
        self.K, self.M, self.nd = sc(K), sc(M), fes.ndof
        # composite Gauss rules that follow the element edges, so the boundary integrals of the shape functions are exact
        V = np.array([v.point for v in self.mesh.vertices]); g, gw = np.polynomial.legendre.leggauss(order + 5)
        def comp(brk): brk = np.unique(np.round(brk, 12)); d = np.diff(brk); return (brk[:-1, None] + d[:, None] * (g + 1) / 2).ravel(), (d[:, None] * gw / 2).ravel()
        on = (np.abs(np.hypot(*V.T) - R0) < 1e-8) & (V[:, 1] > -1e-9); ang, wa = comp(np.arctan2(V[on, 0], V[on, 1]))
        self.extra = extra; self.N = int(2 * np.pi / lam * R0 + extra) // 2 * 2; self.ct = ct = np.cos(ang); self.cw = wa * np.sin(ang); R = R0 * (1 - 1e-9)
        self.Sarc, _ = self.sample(np.c_[R * np.sin(ang), R * ct])
        self.P = legP(self.N, ct)[::2]; self.ns = np.arange(0, self.N + 1, 2)
        self.B = np.asarray((self.Sarc.T @ (self.P * self.cw).T))            # ndof x modes, b_n(v)=int P_n v dcos
        self.Rob = (self.Sarc.T @ ss.diags(self.cw) @ self.Sarc) * R0 ** 2
        on = np.abs(V[:, 1] + self.L) < 1e-8; rt, wt = comp(V[on, 0])
        St, Gt = self.sample(np.c_[rt, np.full_like(rt, -self.L * (1 - 1e-10))]); self.dv, self.dr, self.dw = St, Gt[0], wt * rt; self.t = np.asarray(St.T @ (wt * rt)).ravel()   # int v r dr
        # wall trace operators
        tt = np.r_[0, np.cumsum(np.hypot(*np.diff(w, axis=0).T))]; self.cs = CubicSpline(tt, w); s = self.s = np.linspace(0, tt[-1], nwall)
        self.wp = self.cs(s); tg = self.cs(s, 1); self.tg = tg / np.linalg.norm(tg, axis=1)[:, None]; self.nrm = np.c_[self.tg[:, 1], -self.tg[:, 0]]
        q = self.wp - 2e-7 * self.nrm; q[0, 1] += 2e-7; q[-1, 1] = min(q[-1, 1], -1e-9) if False else q[-1, 1]
        self.Sv, G = self.sample(q); self.Sd = ss.diags(self.tg[:, 0]) @ G[0] + ss.diags(self.tg[:, 1]) @ G[1]
        self.ds = np.gradient(s); self.ds[[0, -1]] *= 1.0; self.ds[0] = self.ds[-1] = (s[1] - s[0]) / 2

    def sample(self, P):
        rows, cols, val, gx, gy = [], [], [], [], []; miss = 0
        for i, (r, z) in enumerate(P):
            mp = None
            for e in (0, 1e-7, 1e-6, 1e-5, 5e-5, 2e-4):       # nudge towards the axis if the curved boundary misses the point
                try:
                    if z > 0: q = (1 - e / np.hypot(r, z)); mp = self.mesh(max(float(r) * q, 1e-12), float(z) * q)
                    else: mp = self.mesh(max(float(r) - e, 1e-12), float(z) + (e if z < -.5 * self.L else 0))
                    if mp.nr >= 0: break
                except Exception: pass
                mp = None
            if mp is None: miss += 1; continue
            ei = ng.ElementId(ng.VOL, mp.nr); fe = self.fes.GetFE(ei); tr = self.mesh.GetTrafo(ei)
            sh, dsh = self._shape(fe, tr, mp); dn = self.fes.GetDofNrs(ei)
            rows += [i] * len(dn); cols += list(dn); val += list(sh); gx += list(dsh[:, 0]); gy += list(dsh[:, 1])
        if miss: raise RuntimeError(f"{miss} sample points outside the mesh")
        mk = lambda d: ss.csr_matrix((d, (rows, cols)), shape=(len(P), self.nd))
        return mk(val), (mk(gx), mk(gy))

    def _shape(self, fe, tr, mp):
        m = tr(ng.IntegrationRule(points=[(mp.pnt[0], mp.pnt[1])], weights=[1.0])[0])
        d = fe.CalcDShape(m); d = np.array(d.NumPy() if hasattr(d, "NumPy") else d)
        return np.array(fe.CalcShape(m)), d.reshape(-1, 2)

    def solve(self, f, th=TH, jac=False, keep=False):
        k = 2 * np.pi * f / C0; R0 = self.R0; N = min(self.N, 2 * (int(k * R0 + self.extra) // 2)); m = N // 2 + 1; ns = self.ns[:m]; B = self.B[:, :m]
        A = (self.K - k * k * self.M).astype(complex); robin = self.Rob
        lu = sla.splu((A - 1j * k * robin).tocsc()); z = k * R0; h, dh = hank(ns, z), dhank(ns, z)
        # exact outgoing condition for modes n<=N, Robin for the rest; (A - ik R + B diag(e) B^T) u = f
        e = (2 * ns + 1) * R0 ** 2 * (1j * k - k * dh / h); AiB = lu.solve(B.astype(complex)); G = np.diag(1 / e) + B.T @ AiB
        def inv(F):
            X = lu.solve(F.astype(complex)); return X - AiB @ np.linalg.solve(G, B.T @ X)
        u = inv(-1j * k * RHO * C0 * self.t); c = B.T @ u
        Pt = legP(N, np.cos(th))[::2]; far = ((2 * ns + 1) * (-1j) ** (ns + 1) / (k * h))[:, None] * Pt; D = far.T @ c
        Z = 2 * (self.t @ u) / self.a ** 2 / (RHO * C0); o = dict(D=D, Z=Z, k=k)
        if keep: o["u"] = u
        if jac:
            Q = inv(B); uw, ud = self.Sv @ u, self.Sd @ u; r = self.wp[:, 0]
            J = (k * k * uw[:, None] * (self.Sv @ Q) - ud[:, None] * (self.Sd @ Q)) * r[:, None]     # wall x modes
            o["JD"] = (J @ far).T; o["uw"], o["ud"] = uw, ud
            du, dd = self.dv @ u, self.dr @ u; g = -1j * k * RHO * C0                       # moving the driver disc back by 1 m
            o["JDd"] = ((k * k * du[:, None] * (self.dv @ Q) - dd[:, None] * (self.dr @ Q)) * self.dw[:, None]).sum(0) @ far
            o["JZd"] = (g * g * self.a ** 2 / 2 + ((k * k * du * du - dd * dd) * self.dw).sum()) * 2 / self.a ** 2 / (RHO * C0) / g
            o["JZ"] = (k * k * uw * uw - ud * ud) * r * 2 / self.a ** 2 / (RHO * C0) / (-1j * k * RHO * C0)
        return o

def beamwidth(D, th=TH, lev=-6.0):
    s = 20 * np.log10(np.abs(D) + 1e-30); s = s - s[0]; i = np.flatnonzero(s < lev)
    if not len(i): return 180.0
    i = i[0]; return 2 * np.degrees(th[i - 1] + (s[i - 1] - lev) / (s[i - 1] - s[i]) * (th[i] - th[i - 1]))

def cone(a, L, half_deg, n=30):
    z = np.linspace(-L, 0, n); return np.c_[a + (z + L) * np.tan(np.radians(half_deg)), z]
