"""Read a wall map (wall_map.py): which zone of the one surface can improve the blend of horn and woofer, by how much, and is the prediction true?
Goal = perfect_filter.py: at every frequency the best level and phase between horn and woofer, one pair for both planes; error = dB off the horn's own steady beam (2 to 4 kHz), within 60 degrees, floor -15 dB. Research measure, not a score in force.
wall_step.py check MAP_DIR BODY_DIR SHAPE_DIR                         does the returned wave give the same beam as the ordinary solve?
wall_step.py gains MAP_DIR BODY_DIR SHAPE_DIR OUT.json LIM ZONE[+ZONE] ...     best step per zone, wall moves at most LIM mm
wall_step.py move  MAP_DIR BODY_DIR SHAPE_DIR OUT_DIR  LIM ZONE[+ZONE]         same, and writes the moved mesh. Solve it with solve_cpu.py
wall_step.py truth BODY_DIR SHAPE_DIR FIELDS.npz [FIELDS.npz ...]     the same error from real solves, whole arcs"""
import sys, json, os; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, wall_map as M, perfect_filter as PF, blend as B; from scipy.optimize import least_squares; from scipy.spatial import cKDTree; from hornlab_search.system import speaker_solve as ss
RHO, C0 = 1.21, 343.2; ZONES = ("horn", "between", "guide", "front", "edge"); FLOOR = PF.FLOOR
class Surface:
    def __init__(s, body):
        s.dir = Path(body); s.X, s.T, s.tag = ss.read_mesh(s.dir/"mesh.msh"); z = np.load(s.dir/"faces.npz"); assert np.allclose(z["X"], s.X, atol=2e-6) and (z["T"] == s.T).all(), "faces.npz and mesh.msh differ"; s.face = z["g"]; s.w = M.G.WallMap(s.X, s.T)
        s.on = {n: np.unique(s.T[s.face == n]) for n in np.unique(s.face)}; fixed = np.unique(np.concatenate([s.on[n] for n in ("throat", "cone", "ring", "port", "shell", "back") if n in s.on])); d = cKDTree(s.X[fixed]).query(s.X)[0]*1e3; s.free = np.clip(d/30, 0, 1)**2*(3-2*np.clip(d/30, 0, 1))
    def zone(s, i):
        x, y, z = s.X[i]*1e3
        if i in s.sets["horn"] or i in s.sets["guide"] or i in s.sets["front"]:
            if -205 < y < -95 and z > -50 and x < 175: return "between"
        return next(n for n in ("horn", "guide", "front", "edge") if i in s.sets[n])
    def moves(s, gap=36., sig=42.):
        """smooth bumps, 1 unit = 1 mm at the centre, each in three directions. s.D (moves, nodes, 3) in metres"""
        s.sets = {n: set(s.on[n]) for n in ("horn", "guide", "front", "edge")}; ok = np.array(sorted(set().union(*s.sets.values()))); ok = ok[(s.free[ok] > .3) & ~((s.X[ok, 2] < -.12))]; P = s.X[ok]*1e3; pick = [int(np.argmin(np.hypot(P[:, 0], P[:, 1]+145)))]; d = np.linalg.norm(P-P[pick[0]], axis=1)
        while d.max() > gap: j = int(d.argmax()); pick.append(j); d = np.minimum(d, np.linalg.norm(P-P[j], axis=1))
        s.c = ok[pick]; s.cz = [s.zone(i) for i in s.c]; K = np.exp(-(np.linalg.norm(s.X[None]-s.X[s.c][:, None], axis=2)*1e3/sig)**2)+np.exp(-(np.linalg.norm(s.X[None]*[-1, 1, 1]-s.X[s.c][:, None], axis=2)*1e3/sig)**2); K = np.minimum(K, 1.)*s.free; D, z = [], []
        for i, k in enumerate(K):
            for a in range(3): v = np.zeros((len(s.X), 3)); v[:, a] = k/1e3; v[:, 0] *= np.clip(s.X[:, 0]*1e3/40, 0, 1) if a == 0 else 1.; D.append(v); z.append(s.cz[i])
        s.D = np.array(D); s.z = np.array(z); s.DN = np.einsum("mtic,tc->mti", s.D[:, s.T], s.w.n); return s
class Map:
    def __init__(m, folder, body, shape):
        m.s = Surface(body).moves(); s = m.s; F = sorted(Path(folder).glob("[0-9]*.npz")); m.f, m.H, m.W, m.JH, m.JW = [], [], [], [], []; ref = s.w.n[s.tag == 2, 2].mean(); up = s.w.n[:, 2]*np.sign(ref); m.shape = B.Shape(shape); a = m.shape.a; g = [PF.goal(m.shape, q) for q in (0, 1)]
        m.pts = [(n, np.sign(q)*x if n == "V" else x) for n, q, x in M.POINTS]; m.iv = [0]+[i for i, p in enumerate(m.pts) if p[0] == "V"]; m.ih = [0]+[i for i, p in enumerate(m.pts) if p[0] == "H"]; m.gv = np.interp([m.pts[i][1] for i in m.iv], a, g[1]); m.gh = np.interp([m.pts[i][1] for i in m.ih], a, g[0])
        for p in F:
            z = np.load(p); f = float(z["f"]); k = 2*np.pi*f/C0; Q = z["Q"].T; m.f.append(f)
            for tag, P, A, J in ((2, z["P"][0], m.H, m.JH), (3, z["P"][1], m.W, m.JW)):
                t = s.tag == tag; at = RHO*np.einsum("t,tib->b", (s.w.A*up)[t]/3, Q[s.T[t]]); A.append(at/at[0]); q = s.w.slopes(k, P, Q, s.DN)/at[:, None]; J.append(q-q[:1])
        m.f = np.array(m.f); m.H, m.W, m.JH, m.JW = map(np.array, (m.H, m.W, m.JH, m.JW))
    def beams(m, x): return m.H*(1+m.JH@x), m.W*(1+m.JW@x)
    def err(m, H, W, r):
        P = H+r[:, None]*W; L = np.maximum(20*np.log10(abs(P)/abs(P[:, :1])+1e-9), FLOOR); return L[:, m.iv]-m.gv, L[:, m.ih]-m.gh, np.maximum(20*np.log10((1+abs(r))/abs(1+r))-2, 0)
    def best(m, H, W):
        o = []
        for i in range(len(m.f)): R = PF.RATIO; a, b, c = m.err(np.repeat(H[i:i+1], len(R), 0), np.repeat(W[i:i+1], len(R), 0), R); o.append(R[int(np.argmin(np.sqrt((a**2).mean(1)/2+(b**2).mean(1)/2)+2*c))])
        return np.array(o)
    def score(m, x): H, W = m.beams(x); a, b, _ = m.err(H, W, m.best(H, W)); return np.sqrt((a**2).mean(1)), np.sqrt((b**2).mean(1))
    def step(m, zones, lim, rounds=3, reg=.02):
        """the wall movement with the smallest error, every spot moves at most lim mm"""
        k = np.flatnonzero(np.isin(m.s.z, zones)); D = m.s.D[k]*1e3; node = np.unique(np.concatenate([m.s.on[n] for n in ("horn", "guide", "front", "edge")]))[::3]; Dn = D[:, node]; n = len(m.f); x = np.zeros(len(k)); JH, JW = m.JH[..., k], m.JW[..., k]
        for _ in range(rounds):
            r = m.best(m.H*(1+JH@x), m.W*(1+JW@x)); y0 = np.r_[x, 20*np.log10(abs(r)), np.degrees(np.angle(r))/10]
            def res(y):
                q = 10**(y[-2*n:-n]/20)*np.exp(1j*np.radians(y[-n:]*10)); a, b, c = m.err(m.H*(1+JH@y[:-2*n]), m.W*(1+JW@y[:-2*n]), q); s = np.linalg.norm(np.tensordot(y[:-2*n], Dn, 1), axis=1); return np.r_[(a/np.sqrt(a.shape[1])).ravel(), (b/np.sqrt(b.shape[1])).ravel(), 2*c, reg*y[:-2*n], .5*np.maximum(s-lim, 0)]
            def jac(y):
                nx = len(k); u = y[:nx]; H, W = m.H*(1+JH@u), m.W*(1+JW@u); q = 10**(y[nx:nx+n]/20)*np.exp(1j*np.radians(y[nx+n:]*10)); P = H+q[:, None]*W; dP = np.concatenate([m.H[..., None]*JH+(q[:, None]*m.W)[..., None]*JW, np.zeros((*P.shape, 2*n), complex)], -1)
                for i in range(n): dP[i, :, nx+i] = q[i]*W[i]*np.log(10)/20; dP[i, :, nx+n+i] = 1j*np.radians(10)*q[i]*W[i]
                L = 20*np.log10(abs(P)/abs(P[:, :1])+1e-9); g = 8.685889638*((dP/P[..., None]).real); g = (g-g[:, :1])*(L > FLOOR)[..., None]; o = [(g[:, m.iv]/np.sqrt(len(m.iv))).reshape(-1, len(y)), (g[:, m.ih]/np.sqrt(len(m.ih))).reshape(-1, len(y))]; c = np.zeros((n, len(y))); loss = lambda q: 2*np.maximum(20*np.log10((1+abs(q))/abs(1+q))-2, 0)
                for i in range(n):
                    for j, h in ((nx+i, 1e-4), (nx+n+i, 1e-4)): v = y.copy(); v[j] += h; c[i, j] = (loss(10**(v[nx+i]/20)*np.exp(1j*np.radians(v[nx+n+i]*10)))-loss(q[i]))/h
                M_ = np.tensordot(u, Dn, 1); s = np.linalg.norm(M_, axis=1); e = np.zeros((len(s), len(y))); w = s > lim; e[w, :nx] = .5*np.einsum("mnc,nc->nm", Dn[:, w], M_[w]/s[w][:, None]); return np.vstack([*o, c, np.c_[reg*np.eye(nx), np.zeros((nx, 2*n))], e])
            x = least_squares(res, y0, jac, max_nfev=40, method="trf", x_scale=1.).x[:len(k)]
        full = np.zeros(len(m.s.z)); full[k] = x; return full
def truth(shape, path):
    """error from a real solve, whole arcs, in the same way: frequencies, V, H"""
    s = B.Shape(shape); g = [PF.goal(s, q) for q in (0, 1)]; z = np.load(path); a, k0 = z["angles_deg"], int(np.argmin(abs(z["angles_deg"]))); near = abs(a) <= 60.01; o = []
    for P in z["pressure"]:
        e = []
        for j in (0, 1): N = P[0, j]/P[0, j, k0]+PF.RATIO[:, None]*(P[1, j]/P[1, j, k0]); L = 20*np.log10(abs(N)/abs(N[:, [k0]])+1e-9); e.append(np.sqrt(((np.maximum(L, FLOOR)-np.interp(a, s.a, g[j]))[:, near]**2).mean(1)))
        loss = 20*np.log10((1+abs(PF.RATIO))/abs(1+PF.RATIO)); i = int(np.argmin(np.hypot(*e)/2**.5+2*np.maximum(loss-2, 0))); o.append((e[1][i], e[0][i]))
    return z["freqs_hz"], np.array(o)
if __name__ == "__main__":
    A = sys.argv[1:]; say = lambda n, v, h: print(f"{n:34s} V {v.mean():.2f}  H {h.mean():.2f}   V by frequency "+" ".join(f"{q:.2f}" for q in v), flush=True)
    if A[0] == "truth":
        for p in A[3:]: f, o = truth(A[2], p); print([int(q) for q in f]); say(Path(p).parent.name, o[:, 0], o[:, 1])
        sys.exit()
    m = Map(*A[1:4]); print("frequencies", [int(q) for q in m.f], "| moves", len(m.s.z), {z: int((m.s.z == z).sum())//3 for z in ZONES})
    if A[0] == "check":
        s = m.shape; F = np.array(s.fs)
        for i, f in enumerate(m.f):
            P = s.raw["p"][int(np.argmin(abs(s.raw["f"]-f)))]; d = []
            for c, q in ((0, m.H[i]), (1, m.W[i])):
                for pl, ix in ((1, m.iv), (0, m.ih)): R = P[c, pl]/P[c, pl, s.i0]; v = np.array([np.interp(m.pts[j][1], s.a, R.real)+1j*np.interp(m.pts[j][1], s.a, R.imag) for j in ix]); d.append((np.abs(20*np.log10(abs(q[ix]/v))).max(), np.degrees(abs(np.angle(q[ix]/v))).max()))
            print(f"{f:.0f} Hz, largest difference: horn V {d[0][0]:.2f} dB {d[0][1]:.1f} deg, horn H {d[1][0]:.2f} dB, woofer V {d[2][0]:.2f} dB {d[2][1]:.1f} deg, woofer H {d[3][0]:.2f} dB")
        say("today, at the listening points", *m.score(np.zeros(len(m.s.z))))
    if A[0] == "gains":
        lim = float(A[5]); out = {"limit_mm": lim, "f": m.f.tolist(), "today": [q.tolist() for q in m.score(np.zeros(len(m.s.z)))]}; say("today", *map(np.array, out["today"]))
        for z in A[6:]: x = m.step(z.split("+"), lim); v = m.score(x); out[z] = dict(V=v[0].tolist(), H=v[1].tolist(), largest_mm=float(np.linalg.norm(np.tensordot(x, m.s.D, 1), axis=1).max()*1e3)); say(f"{z}, up to {lim:g} mm", *v)
        Path(A[4]).write_text(json.dumps(out, indent=1))
    if A[0] == "move":
        x = m.step(A[6].split("+"), float(A[5])); d = np.tensordot(x, m.s.D, 1); X = m.s.X+d; n0, n1 = (np.cross(q[m.s.T[:, 1]]-q[m.s.T[:, 0]], q[m.s.T[:, 2]]-q[m.s.T[:, 0]]) for q in (m.s.X, X)); flip = np.einsum("ij,ij->i", n0, n1)/np.linalg.norm(n0, axis=1)/np.linalg.norm(n1, axis=1); o = Path(A[4]); o.mkdir(parents=True, exist_ok=True); ss.write_mesh(o/"mesh.msh", X, m.s.T, m.s.tag)
        np.savez_compressed(o/"step.npz", x=x, d=d, X=X, T=m.s.T, g=m.s.face); say(f"predicted, {A[6]} up to {A[5]} mm", *m.score(x)); print("largest move", round(float(np.linalg.norm(d, axis=1).max()*1e3), 1), "mm, worst turn of a triangle", round(float(np.degrees(np.arccos(np.clip(flip.min(), -1, 1)))), 1), "deg")
