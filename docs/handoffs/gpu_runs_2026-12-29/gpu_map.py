"""Wall map on the GPU without any solver change: a tiny pulsating ball stands at each listening spot and plays back into the horn.

    .venv\\Scripts\\python.exe -B docs\\handoffs\\gpu_runs_2026-12-29\\gpu_map.py          (pilot: 11 solves, long-throat horn, compared with the CPU map)

Why it works: the wall map needs two wall pressures, p (driver plays) and q (a source at the listener plays). The solver already returns wall pressure
(surface_traces) and drives any tagged surface (velocity_sources). A 20 mm ball at 10 m is a tagged surface. Its strength cancels out, because every slope
is divided by the sound at the driver from the same ball. CPU test: wall pressure pattern within 0.3 % of a point source up to 6 kHz.
This is a scratch test, not project solver code. Output: results/map_pilot.npz and results/map_pilot.json."""
import dataclasses, json, sys, time; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))
import numpy as np, scipy.sparse as sp; from scipy.interpolate import BSpline; from scipy.spatial import cKDTree
FREQ = [826.37, 900.0, 1065.04, 1200.0, 1370.0, 1550.0, 1763.0, 2000.0, 2269.0, 2573.0, 2919.0, 3311.0, 3756.0, 4260.0, 4832.0, 5500.0, 6218.0, 7000.0, 8000.0, 8979.7, 10079.37, 11313.71, 12699.21]
BALLS = [("axis", 0, 0.)] + [("H", 0, a) for a in (35., 37.5, 40.)] + [("up", 90, a) for a in (25., 27.5, 30.)] + [("down", -90, a) for a in (22.5, 25., 27.5)]   # cut, direction around the axis, degrees off axis: around the -6 dB edge
FIRST_TAG, R_BALL, DIST, OFF = 10, .010, 10., .03                                       # balls sit 30 mm off the mirror plane, 0.17 degrees
# ---------------------------------------------------------------- wall movements (same 131 as the CPU map)
def around(n): ph = np.linspace(-np.pi / 2, np.pi / 2, n); return np.array([np.cos(k * ph) if c else np.sin(k * ph) for c, k in ((1, 0), (0, 1), (1, 2), (0, 3), (1, 4), (0, 5), (1, 6), (0, 7), (1, 8))])
def normals(P):
    m = np.array([-1., 1., 1.]); X = np.concatenate([P[1:2] * m, P, P[-2:-1] * m]); dp = (X[2:] - X[:-2]) / 2; ds = np.gradient(P, axis=1); n = np.cross(ds, dp); n /= np.linalg.norm(n, axis=-1, keepdims=True); j = P.shape[1] // 3; return n * np.sign((n[:, j, :2] * P[:, j, :2]).sum(-1).mean())
def fields(P, st=14, m=9, lo=.02, hi=.97, lip=5):
    from hornlab_search.design.generators import record_handles_lip_family as LIP
    s = np.c_[np.zeros(len(P)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)]; u, n, G, D = s / s[:, -1:], normals(P), around(len(P)), []; g = np.linspace(0, 1, st + 4) ** 1.35 * (hi - lo) + lo
    for i in range(st):
        b = np.nan_to_num(BSpline.basis_element(g[i:i + 5], extrapolate=False)(u)); b /= max(b.max(), 1e-9)
        for j in range(m): D.append((b * G[j][:, None])[..., None] * n)
    tip = P[:, :, 2].argmax(1); z0 = P[:, :1, 2]; dep = P[np.arange(len(P)), tip, 2][:, None] - z0; x = np.where(np.arange(P.shape[1]) >= tip[:, None], 1., np.clip((P[:, :, 2] - z0) / dep, 0, 1)); s, _ = LIP.shift_law(x)
    for j in range(lip): Z = np.zeros(P.shape); Z[..., 2] = s * G[j][:, None]; D.append(Z)
    D = np.array(D); D[:, 0, :, 0] = 0.; D[:, -1, :, 0] = 0.; return D
def carry(V, P, D, t=3., up=6, eps=.05):                                               # movement of every mesh node (metres per unit), inner wall and outer skin
    from hornlab_search.design.generators import grid as GR
    skin = lambda X: GR.grid_outer_points(X, t, half=True, check=False); a, b = (np.linspace(0, k - 1, (k - 1) * up + 1) for k in P.shape[:2]); i, j = np.minimum(a.astype(int), P.shape[0] - 2), np.minimum(b.astype(int), P.shape[1] - 2); u, v = (a - i)[:, None, None], (b - j)[None, :, None]
    def f(X): g = lambda p, q: X[np.ix_(p, q)]; return ((1 - u) * (1 - v) * g(i, j) + u * (1 - v) * g(i + 1, j) + (1 - u) * v * g(i, j + 1) + u * v * g(i + 1, j + 1)).reshape(-1, 3)
    O = skin(P); dist, idx = cKDTree(np.r_[f(P), f(O)] / 1e3).query(V); on = dist < .0015; R = []
    for d in D: r = np.r_[f(d), f((skin(P + eps * d) - O) / eps)][idx] / 1e3; r[~on] = 0.; R.append(r)
    return np.array(R)
# ---------------------------------------------------------------- the map: multiply the two wall pressures
def rule12():
    from itertools import permutations; P, W = [], []
    for x, w in ((.249286745170910, .116786275726379), (.063089014491502, .050844906370207)): P += [[1 - 2 * x, x, x], [x, 1 - 2 * x, x], [x, x, 1 - 2 * x]]; W += [w] * 3
    for q in permutations((.053145049844817, .310352451033784, .636502499121399)): P.append(list(q)); W.append(.082851075618374)
    return np.array(P), np.array(W)
class WallMap:
    """Curved reading of the wall pressure on each triangle (6 elements per wavelength is too coarse for the plain one)."""
    def __init__(s, V, T, cosmax=.82):
        s.T, nt, nd = T, len(T), len(V); X = V[T]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); s.A = np.linalg.norm(n, axis=1) / 2; s.n = n / (2 * s.A[:, None]); G = np.stack([np.cross(s.n, X[:, (i + 2) % 3] - X[:, (i + 1) % 3]) / (2 * s.A[:, None]) for i in range(3)], 1)
        I = np.repeat(T, 3, 1).ravel(); J = np.tile(T, (1, 3)).ravel(); M = sp.csr_matrix(((s.A[:, None, None] / 12 * (np.ones((3, 3)) + np.eye(3))).ravel(), (I, J)), (nd, nd)); avg = sp.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1e-30)) @ M
        v2 = sp.csr_matrix((np.ones(3 * nt), (T.ravel(), np.arange(3 * nt))), (nd, 3 * nt)); r, c, w = [], [], []
        for d in range(nd):
            k = v2.indices[v2.indptr[d]:v2.indptr[d + 1]]; t = k // 3
            if len(k): W = (s.n[t] @ s.n[t].T > cosmax) * s.A[t][None]; W = W / W.sum(1, keepdims=True); i, j = np.nonzero(W); r.append(k[i]); c.append(t[j]); w.append(W[i, j])
        rec = sp.csr_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), (3 * nt, nt)); on = np.abs(X[..., 0]).ravel() < 1e-7; L, W12 = rule12(); L2 = 2 * L - 1; s.N2 = np.stack([L[:, 0] * L2[:, 0], L[:, 1] * L2[:, 1], L[:, 2] * L2[:, 2], 4 * L[:, 0] * L[:, 1], 4 * L[:, 1] * L[:, 2], 4 * L[:, 2] * L[:, 0]], 1); dN = np.zeros((12, 6, 3)); ed = ((0, 1), (1, 2), (2, 0))
        for i in range(3): dN[:, i, i] = 4 * L[:, i] - 1
        for m, (i, j) in enumerate(ed): dN[:, 3 + m, i] = 4 * L[:, j]; dN[:, 3 + m, j] = 4 * L[:, i]
        C = sp.csr_matrix((np.ones(3 * nt), (np.arange(3 * nt), T.ravel())), (3 * nt, nd)); ci = [C[np.arange(nt) * 3 + i] for i in range(3)]; g = []
        for a in range(3): q = rec @ sp.csr_matrix((G[:, :, a].ravel(), (np.repeat(np.arange(nt), 3), T.ravel())), (nt, nd)); g.append((sp.diags((~on).astype(float)) @ q if a == 0 else q).tocsr())
        R = list(ci)
        for i, j in ed:
            e = X[:, j] - X[:, i]; Q = .5 * (ci[i] + ci[j])
            for a in range(3): Q = Q + sp.diags(e[:, a] / 8) @ (g[a][np.arange(nt) * 3 + i] - g[a][np.arange(nt) * 3 + j])
            R.append(Q)
        S = .5 * (sp.identity(nd) + avg); s.R = [(q @ S).tocsr() for q in R]; s.gN = np.einsum('qai,tic->tqac', dN, G); s.WL = W12[:, None] * L
    def slopes(s, k, p, qs, DN):                                                       # (balls, movements): change of the sound at each ball
        p6 = np.stack([r @ p for r in s.R], 1); P = p6 @ s.N2.T; gP = np.einsum('ta,tqac->tqc', p6, s.gN); K = -s.A[:, None, None] * (k * k * np.einsum('tq,qm,qa->tma', P, s.WL, s.N2, optimize=True) - np.einsum('tqc,qm,tqac->tma', gP, s.WL, s.gN, optimize=True)); B = 0.
        for a in range(6): B = B + (s.R[a].T @ np.einsum('ftm,tm->ft', DN, K[:, :, a], optimize=True).T).T
        return (B @ qs).T
def level_slopes(V, T, tags, P, freqs, trace, rho, c):
    """dB re axis per mm for every ball and movement, and the loading slope. trace(tag) -> wall pressure (nf, nodes)."""
    body = tags < FIRST_TAG; used = np.unique(T[body]); lut = np.full(len(V), -1); lut[used] = np.arange(len(used)); Tb, Vb = lut[T[body]], V[used]; m = WallMap(Vb, Tb); D = fields(P); W = carry(Vb, P, D); DN = np.array([np.einsum('tic,tc->ti', w[Tb], m.n) for w in W]); drv = np.flatnonzero(tags[body] == 2); p = trace(2)[:, used]; Q = np.stack([trace(FIRST_TAG + i)[:, used] for i in range(len(BALLS))], -1); L, Z = [], []
    for i, f in enumerate(freqs):
        k = 2 * np.pi * f / c; at = rho * np.einsum('t,tib->b', m.A[drv] / 3, Q[i][Tb[drv]]); J = m.slopes(k, p[i], np.c_[Q[i], p[i]], DN); g = J[:-1] / at[:, None]; L.append(8.685889638 * (g - g[:1]).real); A = m.A[drv].sum(); Z.append((J[-1] / rho * (-2j * np.pi * f) / (rho * c) / A))
    return np.array(L), np.array(Z)
# ---------------------------------------------------------------- balls in the mesh, solves
def ball(c, r=R_BALL):
    t = (1 + 5 ** .5) / 2; P = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float); F = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]); return P / np.linalg.norm(P[0]) * r + c, F
def with_balls(V, T, tags):
    Vs, Ts, Gs, n = [V], [T], [tags], len(V)
    for i, (_, g, a) in enumerate(BALLS): a, g = np.radians(a), np.radians(g); c = DIST * np.array([np.sin(a) * np.cos(g), np.sin(a) * np.sin(g), np.cos(a)]); c[0] = max(c[0], OFF); P, F = ball(c); Vs.append(P); Ts.append(F + n); Gs.append(np.full(len(F), FIRST_TAG + i)); n += len(P)
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Gs)
def compare(L, Z, ref, freqs):
    out = {}; sel = [int(np.abs(ref["f"] - f).argmin()) for f in freqs]
    for name, lo, hi in (("below 2.5 kHz", 0, 2500), ("2.5 to 7 kHz", 2500, 7100), ("8 to 12.7 kHz", 7900, 13000)):
        k = [i for i, f in enumerate(freqs) if lo <= f < hi]
        if k: a, b = L[k][:, 1:], ref["L"][[sel[i] for i in k]][:, 1:]; out[name] = dict(difference_pct=round(float(np.linalg.norm(a - b) / np.linalg.norm(b) * 100), 1), correlation=round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 4))
    k = [i for i, f in enumerate(freqs) if f < 4100]; a, b = Z[k].real, ref["Z"][[sel[i] for i in k]].real; out["loading slope below 4 kHz"] = dict(difference_pct=round(float(np.linalg.norm(a - b) / np.linalg.norm(b) * 100), 1)); return out
def main():
    from make_configs import build, plan; from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; import hornlab_search.mesh.build as mb; from hornlab_search.system import speaker_solve as ss
    from hornlab_search.constants import C_AIR; from hornlab_search.solve import worker; from hornlab_search.solve.base import get_backend; from hornlab_search.solve.beat import RHO_AIR; from hornlab_search.search.gpulock import gpu_lock; from hornlab_search.types import ObservationSpec, SolveSpec
    P = np.load(HERE / "horns.npz")["wr_long_throat"]; cfg = load_config(build("wr_long_throat", plan()["horns"]["wr_long_throat"])); d = DesignSpace.from_config(cfg).seed; out = ROOT / "runs/gpu_batch_2026-12-29/map_pilot"; out.mkdir(parents=True, exist_ok=True); r = mb.build_mesh(d, mb.MeshSpec(epw=6., f_max_hz=12699.21, quadrants="14", max_triangles=300000), cfg, out, mode="screen")
    V, T, g = ss.read_mesh(Path(r.path)); V2, T2, g2 = with_balls(np.asarray(V), np.asarray(T), np.asarray(g)); path = out / "horn_and_balls.msh"; ss.write_mesh(path, V2, T2, g2); mesh = dataclasses.replace(r, path=str(path)) if isinstance(r.path, str) else dataclasses.replace(r, path=path); spec = SolveSpec(mode="screen", freqs_hz=tuple(FREQ), backend="beat_cuda", observation=ObservationSpec(distance_m=12., angle_count=5, balloon=False, balloon_points=0), gmres_tol=1e-5, extra={"cuda_fused": True}); t0 = time.time()
    print(f"horn {len(V)} nodes, with {len(BALLS)} balls {len(V2)}", flush=True)
    with gpu_lock("gpu wall map pilot", runs_root=ROOT / "runs", policy="refuse"):
        worker.install_handlers(); be = get_backend("beat_cuda", timeout_s=3600., cuda_fused=True); worker.warm(be); base = be.make_config(mesh, spec, surface_traces=True); done = {}
        def trace(tag):
            if tag not in done: t = time.time(); raw = be.solve_raw(mesh, spec, cfg=dataclasses.replace(base, velocity_sources={int(tag): 1.0})); done[tag] = np.asarray(raw.surface_pressure_complex); assert done[tag].shape == (len(FREQ), len(V2)), done[tag].shape; print(f"surface {tag}: {time.time() - t:.0f} s", flush=True)
            return done[tag]
        try: L, Z = level_slopes(V2, T2, g2, P, FREQ, trace, RHO_AIR, C_AIR)
        finally: worker.detach()
    res = compare(L, Z, np.load(HERE / "map_reference.npz"), FREQ); ok = res["below 2.5 kHz"]["difference_pct"] <= 5 and res["2.5 to 7 kHz"]["difference_pct"] <= 8 and res["8 to 12.7 kHz"]["difference_pct"] <= 15 and res["loading slope below 4 kHz"]["difference_pct"] <= 5
    (HERE / "results").mkdir(exist_ok=True); np.savez_compressed(HERE / "results/map_pilot.npz", f=FREQ, L=L.astype(np.float32), Z=Z.astype(np.complex64), balls=np.array([f"{n} {a:g}" for n, _, a in BALLS])); (HERE / "results/map_pilot.json").write_text(json.dumps(dict(seconds=round(time.time() - t0), solves=len(done), passed=bool(ok), against_cpu_map=res), indent=1), encoding="utf8"); print(json.dumps(res, indent=1)); print("GATE", "PASS" if ok else "FAIL")
if __name__ == "__main__": main()
