"""Tune a finished horn with the wall map, aimed at the woofer it sits over (owner, 2026-12-29). Scratch code of this handoff, no project module.

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/tune12.py'
    .venv\\Scripts\\python.exe -B $S start w1_0 W1_12w     # CPU: take a solved speaker of two_way_set.py as the start
    .venv\\Scripts\\python.exe -B $S map w1_0              # GPU: driver plus 36 listening points, one solve each
    .venv\\Scripts\\python.exe -B $S price w1_0 "mm=3" "mm=3,load=.35"     # CPU: what would a step bring, nothing written
    .venv\\Scripts\\python.exe -B $S step w1_0 w1_1 mm=3   # CPU: choose the wall movement, writes wall and prediction
    .venv\\Scripts\\python.exe -B $S solve w1_1            # GPU: complete speaker, then the horn alone to 12.7 kHz
    .venv\\Scripts\\python.exe -B $S compare w1_1          # CPU: predicted against solved
    .venv\\Scripts\\python.exe -B $S longer w1_1 w1L25 25 110 1.3   # CPU: 25 mm longer, the first 110 mm pulled apart evenly, every slice keeps its shape
    .venv\\Scripts\\python.exe -B $S sweep w1_2          # GPU: horn alone with 10 more frequencies from 9.5 to 12.6 kHz
    .venv\\Scripts\\python.exe -B $S mesh w2_1 9         # GPU: horn alone on a finer mesh
    .venv\\Scripts\\python.exe -B $S part w1_2 w1_2h .5   # CPU: the step that made w1_2, only half of it
    .venv\\Scripts\\python.exe -B $S edge w2_0 w2e191 191 .4   # CPU: front edge no further than 191 mm, top and bottom lead, only the outer 60 % of the wall moves
    .venv\\Scripts\\python.exe -B $S alone w1L25           # GPU: only the horn alone, about a minute

Target = two_way_match_r1 (match.py): 800-1500 Hz like the 12-inch in H and V; one steady angle above, H from 1.5 kHz in 75-85, V from 2 kHz in 45-55, to 12.7 kHz; loading.
The prediction is scored by the same code as a solve. Old routes (sstep.py, hstep.py) aim at one H angle from 900 Hz and would close these horns.
Map math, listening balls and wall movements: gpu_map.py (pilot passed 2026-12-29). Shape rules as in hstep.py: front edge, trench, dents, outline, woofer and box clearance; plus no pinch in the throat."""
import dataclasses, json, subprocess, sys, time, types, warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore"); ROOT = Path(__file__).resolve().parents[4]; HERE = Path(__file__).resolve(); sys.path[:0] = [str(HERE.parent), str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"), str(ROOT / "docs/handoffs/gpu_runs_2026-12-29")]
import gpu_map as G, match as M
TUNE = ROOT / "runs/two_way_six_2026-12-29/tune"; ANG = np.arange(0, 90.1, 2.5)
CUTS = {0: (20., 30., 35., 40., 45., 50., 60.), 90: (20., 25., 30., 40., 50., 60.), -90: (20., 25., 30., 40., 50., 60.), 32: (25., 32.5, 40., 47.5), -32: (25., 32.5, 40., 47.5), 60: (22.5, 30., 37.5, 45.), -60: (22.5, 30., 37.5, 45.)}     # direction around the axis: angles off axis
G.BALLS = [("axis", 0, 0.)] + [(str(g), g, a) for g, q in CUTS.items() for a in q]; COL = {g: [i for i, b in enumerate(G.BALLS) if b[0] == str(g)] for g in CUTS}
meta = lambda n: json.loads((TUNE / n / "meta.json").read_text())
wall = lambda n: np.load(TUNE / n / "wall.npy")


def start(n, case):
    """a solved speaker of two_way_set.py becomes the start point"""
    import two_way_set as T
    e = [json.loads(l) for l in open(T.WORK / "results.ndjson") if json.loads(l)["name"] == case][-1]; P = np.asarray(T.shape(T.CASES[case])[0], float); P[0, :, 0] = P[-1, :, 0] = 0.; d = TUNE / n; d.mkdir(parents=True, exist_ok=True); np.save(d / "wall.npy", P)
    (d / "meta.json").write_text(json.dumps(dict(name=n, start=case, woofer=T.CASES[case]["woofer"], S=T.CASES[case]["x"]["S"], pose=e["projection"], case=e["case"], standalone=e["standalone"]), indent=1)); print(n, P.shape, "pose", e["projection"])


def response(d):
    z = np.load(Path(d) / "response.npz"); return types.SimpleNamespace(**{k: z[k] for k in ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")})


def refs(): z = np.load(HERE.parents[1] / "data/woofer_hv_ref.npz"); return {k: z[k] for k in z.files}


# ---------------------------------------------------------------- the map
def build_map(n):
    from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; import hornlab_search.mesh.build as mb; from hornlab_search.system import speaker_solve as ss; from hornlab_search.constants import C_AIR; from hornlab_search.solve import worker; from hornlab_search.solve.base import get_backend; from hornlab_search.solve.beat import RHO_AIR; from hornlab_search.search.gpulock import gpu_lock; from hornlab_search.types import ObservationSpec, SolveSpec
    P, m, out = wall(n), meta(n), TUNE / n; r0 = response(m["standalone"]); F = [float(f) for f in r0.freqs_hz if f > 800]; cfg = load_config(Path(m["standalone"]).parents[1] / "config.yaml"); des = DesignSpace.from_config(cfg).seed; assert des.hash() == Path(m["standalone"]).name, "config and solved horn differ"
    r = mb.build_mesh(des, mb.MeshSpec(epw=6., f_max_hz=12699.21, quadrants="14", max_triangles=300000), cfg, out, mode="screen"); V, T, g = map(np.asarray, ss.read_mesh(Path(r.path))); V2, T2, g2 = G.with_balls(V, T, g); path = out / "horn_and_balls.msh"; ss.write_mesh(path, V2, T2, g2); mesh = dataclasses.replace(r, path=str(path) if isinstance(r.path, str) else path); spec = SolveSpec(mode="screen", freqs_hz=tuple(F), backend="beat_cuda", observation=ObservationSpec(distance_m=12., angle_count=5, balloon=False, balloon_points=0), gmres_tol=1e-5, extra={"cuda_fused": True}); t0 = time.time(); print(f"{len(V)} nodes, {len(V2)} with {len(G.BALLS)} balls, {len(F)} frequencies", flush=True)
    with gpu_lock(f"wall map {n}", runs_root=ROOT / "runs", policy="refuse"):
        worker.install_handlers(); be = get_backend("beat_cuda", timeout_s=3600., cuda_fused=True); worker.warm(be); base = be.make_config(mesh, spec, surface_traces=True)
        def trace(tag): t = time.time(); q = np.asarray(be.solve_raw(mesh, spec, cfg=dataclasses.replace(base, velocity_sources={int(tag): 1.0})).surface_pressure_complex); assert q.shape == (len(F), len(V2)); print(f"surface {tag}: {time.time() - t:.0f} s", flush=True); return q
        try: p, Q = trace(2), np.stack([trace(G.FIRST_TAG + i) for i in range(len(G.BALLS))], -1)
        finally: worker.detach()
    body = g2 < G.FIRST_TAG; used = np.unique(T2[body]); lut = np.full(len(V2), -1); lut[used] = np.arange(len(used)); Tb, Vb = lut[T2[body]], V2[used]; w = G.WallMap(Vb, Tb); D = G.fields(P); C = G.carry(Vb, P, D, up=4); DN = np.array([np.einsum("tic,tc->ti", c[Tb], w.n) for c in C]); drv = np.flatnonzero(g2[body] == 2); p, Q = p[:, used], Q[:, used]; L, Z, AT = [], [], []
    for i, f in enumerate(F):
        k = 2 * np.pi * f / C_AIR; at = RHO_AIR * np.einsum("t,tib->b", w.A[drv] / 3, Q[i][Tb[drv]]); J = w.slopes(k, p[i], np.c_[Q[i], p[i]], DN); q = J[:-1] / at[:, None]; L.append(8.685889638 * (q - q[:1]).real); Z.append(J[-1] / RHO_AIR * (-2j * np.pi * f) / (RHO_AIR * C_AIR) / w.A[drv].sum()); AT.append(at)
    np.savez_compressed(out / "map.npz", f=F, L=np.array(L, np.float32), Z=np.array(Z, np.complex64), at=np.array(AT), balls=np.array([f"{b[0]} {b[2]:g}" for b in G.BALLS])); print(f"map done, {time.time() - t0:.0f} s"); selfcheck(n)


def selfcheck(n):
    """the sound at each ball read from the returned wave, against the ordinary solve of the same horn"""
    z, r = np.load(TUNE / n / "map.npz"), response(meta(n)["standalone"]); k = np.flatnonzero(r.freqs_hz > 800); e = {}
    for g, S, a in ((0, r.spl_h_db, r.h_angles_deg), (90, r.spl_v_db, r.v_angles_deg), (-90, r.spl_v_db, -r.v_angles_deg)):
        o = np.argsort(a); X = np.array([np.interp(CUTS[g], a[o], (s - s[int(np.argmin(abs(a)))])[o]) for s in S[k]]); Y = 20 * np.log10(abs(z["at"][:, COL[g]] / z["at"][:, :1])); e[g] = float(np.sqrt(np.mean((X - Y) ** 2)))
    print("levels from the returned wave against the solve, rms dB: side", round(e[0], 2), "up", round(e[90], 2), "down", round(e[-90], 2)); return e


# ---------------------------------------------------------------- the horn with its wall moved, first order
class Horn:
    def __init__(s, n):
        s.n, s.m, s.P = n, meta(n), wall(n); z = np.load(TUNE / n / "map.npz"); s.f, s.Z = z["f"], z["Z"]; s.r = response(s.m["standalone"]); s.D = G.fields(s.P); s.ref = refs(); s.w = s.m["woofer"]; s.k0 = int(np.flatnonzero(s.r.freqs_hz > 800)[0]); a = s.r.h_angles_deg; s.J = {}
        for g in CUTS: q = z["L"][:, COL[g]]; x = np.r_[0., CUTS[g]]; q = np.concatenate([np.zeros_like(q[:, :1]), q], 1); i = np.clip(np.searchsorted(x, ANG, side="right") - 1, 0, len(x) - 2); t = np.clip((ANG - x[i]) / (x[i + 1] - x[i]), 0, 1)[None, :, None]; s.J[g] = q[:, i] * (1 - t) + q[:, i + 1] * t          # dB per unit at every 2.5 degrees
        on = lambda S, b: S - S[:, [int(np.argmin(abs(b)))]]; H, V = on(s.r.spl_h_db, a), on(s.r.spl_v_db, s.r.v_angles_deg); c = int(np.argmin(abs(a))); s.L0 = {0: (H[:, c:] + H[:, c::-1])[s.k0:] / 2, 90: V[s.k0:, c:], -90: V[s.k0:, c::-1]}; AT = 20 * np.log10(abs(z["at"] / z["at"][:, :1]))
        for g in CUTS:
            if g not in s.L0: x = np.r_[0., CUTS[g]]; s.L0[g] = np.array([np.interp(ANG, x, np.r_[0., v]) for v in AT[:, COL[g]]])
    def level(s, g, x): return s.L0[g] + s.J[g] @ x
    def at(s, x):
        """the response of the moved horn, in the form the scoring code reads"""
        c = len(ANG) - 1; r = types.SimpleNamespace(**vars(s.r)); on = lambda S, b: S - S[:, [int(np.argmin(abs(b)))]]; pad = lambda q: np.concatenate([np.repeat(q[:1], s.k0, 0), q]); h, u, d = (pad(s.J[g] @ x) for g in (0, 90, -90)); r.spl_h_db = on(s.r.spl_h_db, s.r.h_angles_deg) + np.c_[h[:, :0:-1], h]; r.spl_v_db = on(s.r.spl_v_db, s.r.v_angles_deg) + np.c_[d[:, :0:-1], u]; r.z_throat = s.r.z_throat + pad((s.Z @ x)[:, None])[:, 0]; return r
    def score(s, x): return M.judge(s.at(x), s.ref, s.w)
    def moved(s, x): return s.P + np.tensordot(x, s.D, 1)


def half_width(L):
    b = L < -6; j = np.maximum(b.argmax(1), 1); i = np.arange(len(L)); u, v = L[i, j - 1], L[i, j]; return np.where(b.any(1), ANG[j - 1] + 2.5 * (u + 6) / np.where(u == v, 1e-9, u - v), 90.)


# ---------------------------------------------------------------- shape rules
def slices(P): return np.linspace(.09, .95, 10) * P[len(P) // 2, :, 2].max()


def dents(P, hz):
    """mm inside a string stretched around the slice"""
    from scipy.spatial import ConvexHull; from tools.horn_sections import section
    o = []
    for z in hz: c = section(P, z); c = c[~np.isnan(c).any(1)]; q = ConvexHull(np.r_[c, c[::-1] * [-1, 1]]); d = -(q.equations[:, :2] @ c.T + q.equations[:, 2:]).max(0); o.append(np.interp(np.arange(-90, 90.1, 7.5), np.degrees(np.arctan2(c[:, 1], c[:, 0])), d))
    return np.array(o).ravel()


def edges(P): from tools.horn_sections import check; c = check(P); e, q = c["edge_mm"], c["bulge_pct"]; m = min(e["top"], e["bottom"]); return np.nan_to_num(np.r_[q["top"], q["bottom"], q["side"], e["corner"] - m, e["side"] - m])


def pinch(P):
    """mm the throat gets narrower again on its way out, within 60 mm of the driver, at any angle (owner: one gradual curve)"""
    k = int((P[len(P) // 2, :, 2] < 60).sum()); r = np.hypot(P[:, :k, 0], P[:, :k, 1]); return float((np.maximum.accumulate(r, 1) - r).max())


class Shape:
    """clearances with the driver held where it is, outline, edges, dents, smoothness, step length; everything first order in the movements"""
    def __init__(s, h, a):
        import speaker_loop as SL; from pull_fit import dense; from hornlab_search.design.generators import grid; P, D, b = h.P, h.D, SL.BX[h.w]; s.a, s.b, s.h = a, b, h; s.wl = np.arange(len(D)) < 126; sh = lambda X: np.vstack([dense(X, 2), dense(grid.grid_outer_points(X, 3., half=True, check=False), 2)]); Q0 = sh(P); s.z0 = P[..., 2].max(); off = [0, b["y"] + h.m["S"], h.m["pose"] - s.z0]; Q = Q0 + off; dQ = np.array([(sh(P + .05 * d) - Q0) / .05 for d in D]); rr = np.hypot(Q[:, 0], Q[:, 1] - b["y"]); k = (s.gap(Q) < 25) | ((rr < b["r"] + 12) & (Q[:, 2] < 55)); s.Q, s.dQ = Q[k], dQ[:, k]
        lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); F, dF = P.reshape(-1, 3), D.reshape(len(D), -1, 3); s.o = [(F[m, ax] * g - lim * g, dF[:, m, ax] * g) for ax, g, lim in ((0, 1, hi[0]), (1, 1, hi[1]), (1, -1, lo[1])) for m in [F[:, ax] * g > lim * g - 12]]; N = G.normals(P); s.far = np.linalg.norm(P[::6, ::4], axis=-1).ravel(); s.dn = np.einsum("nijc,ijc->nij", D[s.wl], N)[:, ::6, ::4].reshape(s.wl.sum(), -1).T; A = np.diff(D[s.wl], 2, axis=2)[:, ::8, ::2]; B = np.diff(D[s.wl][:, ::2], 2, axis=1)[:, ::2, ::4]; s.R = np.linalg.qr(np.concatenate([A.reshape(s.wl.sum(), -1), B.reshape(s.wl.sum(), -1)], 1).T, mode="r"); k6 = int((P[len(P) // 2, :, 2] < 60).sum()); rad = np.hypot(P[::4, :k6:2, 0], P[::4, :k6:2, 1]); e6 = np.where(rad[..., None] > 0, P[::4, :k6:2, :2] / rad[..., None], 0); s.g0 = np.diff(rad, axis=1).ravel(); s.dg = np.diff(np.einsum('nijc,ijc->nij', D[:, ::4, :k6:2, :2], e6), axis=2).reshape(len(D), -1).T; s.hz = slices(P); s.dents0 = dents(P[::2], s.hz); s.e00 = edges(P[::2]); s.at(np.zeros(len(D)))
    def gap(s, Q): b = s.b; return np.sqrt((np.maximum(np.c_[abs(Q[:, 0]) - b["w"] / 2, abs(Q[:, 1]) - b["h"] / 2, np.maximum(Q[:, 2], -b["d"] - Q[:, 2])], 0) ** 2).sum(1))
    def at(s, x, e=.5): P = s.h.moved(x)[::2]; D = s.h.D[:, ::2]; s.x0 = x.copy(); s.e0, s.d0 = edges(P), dents(P, s.hz); s.ej = np.array([edges(P + e * d) - edges(P - e * d) for d in D]).T; s.dj = np.array([dents(P + e * d, s.hz) - dents(P - e * d, s.hz) for d in D]).T
    def res(s, x):
        a, y, hinge = s.a, x - s.x0, lambda v: np.clip(v, 0, None); Q = s.Q + np.tensordot(x, s.dQ, 1); rr = np.hypot(Q[:, 0], Q[:, 1] - s.b["y"]); g, c = hinge(11.8 - s.gap(Q)), hinge(31.8 - Q[:, 2]) * np.clip((s.b["r"] + 1 - rr) / 2, 0, 1); cap = np.r_[np.maximum(np.full(len(s.e0) - 2, a.bulge), s.e00[:-2]), a.lead, 0.]
        return np.concatenate([1.5 * np.r_[np.sqrt((g ** 2).sum() + 1e-12), np.sqrt((c ** 2).sum() + 1e-12)], [.7 * np.sqrt((hinge(v + x @ d - a.grow) ** 2).sum() + 1e-12) for v, d in s.o], .2 * hinge(s.e0 + s.ej @ y - cap)[:-2], a.wlead * hinge(s.e0 + s.ej @ y - cap)[-2:], a.wdent * hinge(s.d0 + s.dj @ y - np.maximum(a.dent, s.dents0)), a.reg * s.R @ x[s.wl], a.wpinch * hinge(-(s.g0 + s.dg @ x)), 3 * hinge(np.abs(s.dn @ x[s.wl]) - np.maximum(a.mm, a.rel * s.far)), hinge(np.abs(x[~s.wl]) - a.lip)])


ARGS = dict(mm=1., rel=.01, load=.5, wload=1.2, wmatch=1., wv=1., wall=.6, dent=2.5, wdent=1., reg=.5, bulge=8., lead=0., wlead=3., lip=3., grow=.3, zmax=1.5, wpinch=10.)     # mm near the driver, rel x distance further out. mm=3 with reg=.15 failed above 9 kHz (w1_1)


def choose(h, a, rounds=3):
    from scipy.optimize import least_squares
    x2 = np.log2(h.f); lt = lambda lo: np.where(h.f >= lo * .999, np.gradient(x2), 0.); wh, wv = lt(1500.), lt(2000.); wh, wv = wh / wh.sum(), wv / wv.sum(); lb = (h.f >= 820) & (h.f <= 5600); up = h.f >= 1600; sh = Shape(h, a); FA = lambda g, x: np.array([np.interp(np.log(M.F), np.log(h.f), c) for c in h.level(g, x)[:, [int(t / 2.5) for t in M.A]].T]).T; nm = M.F.size * M.A.size
    def beam(x):
        H = 2 * half_width(h.level(0, x)); u, d = half_width(h.level(90, x)), half_width(h.level(-90, x)); V = u + d; mh, mv = wh @ H, wv @ V; z = (h.r.z_throat[h.k0:] + h.Z @ x).real; q = lambda v: max(0., v)
        r = [np.sqrt(wh) * (H - mh) / 3, a.wv * np.sqrt(wv) * (V - mv) / 3, .4 * np.array([q(76 - mh), q(mh - 84), q(46 - mv), q(mv - 54)]), a.wmatch * (FA(0, x) - h.ref["H" + h.w]).ravel() / 2 / nm ** .5, a.wmatch * ((FA(90, x) + FA(-90, x)) / 2 - h.ref["V" + h.w]).ravel() / 2 / nm ** .5, a.wload * np.clip(a.load - z[lb], 0, None) / .15 / lb.sum() ** .5, np.clip(z[lb] - a.zmax, 0, None) / .15 / lb.sum() ** .5, .25 * np.array([q(abs((u - d)[up].mean() / 2) - 1.5), q((u - d)[up].std() / 2 - 1.5)])]
        return np.concatenate(r + [np.array([a.wall * q(2 * half_width(h.level(g, x))[up].std() / 4. - 1) for g in CUTS if g not in (0, 90, -90)])])
    x = np.zeros(len(h.D))
    for i in range(rounds):
        if i: sh.at(x)
        x = least_squares(lambda y: np.r_[beam(y), sh.res(y)], x, diff_step=1e-4, max_nfev=12).x
    return x, sh


def say(t, q): return f"{t:26s} match {q['match']:.3f} | H {q['H']:.1f} +-{q['H_rms']:.2f} V {q['V']:.1f} +-{q['V_rms']:.2f} | miss H {q['refH']:.2f} V {q['refV']:.2f} dB | R830 {q['R830']:.2f} | top {q['H_top']:.0f} x {q['V_top']:.0f}"


def look(h, x):
    from tools.horn_sections import check; import speaker_loop as SL; P = h.moved(x); c = check(P); hz = slices(h.P); return dict(edge={k: round(float(v), 1) for k, v in c["edge_mm"].items()}, warnings=c["warnings"], dent=[round(float(dents(q, hz).max()), 1) for q in (h.P, P)], pinch=[round(pinch(q), 1) for q in (h.P, P)], largest_move=round(float(np.linalg.norm(P - h.P, axis=-1).max()), 1), clear=[round(v, 1) for v in clearance(P, h.m["S"], h.m["pose"] + P[..., 2].max() - h.P[..., 2].max(), h.w)])


def clearance(P, S, pose, w):
    """mm to the box, mm in front of the cone (limits 11.5 and 31.5)"""
    import speaker_loop as SL; from pull_fit import dense; from hornlab_search.design.generators import grid; b = SL.BX[w]; Q = np.vstack([dense(P), dense(grid.grid_outer_points(P, 3., half=True))]); Q = Q + [0, b["y"] + S, pose - Q[:, 2].max()]; d = np.maximum(np.c_[abs(Q[:, 0]) - b["w"] / 2, abs(Q[:, 1]) - b["h"] / 2, np.maximum(Q[:, 2], -b["d"] - Q[:, 2])], 0); rr = np.hypot(Q[:, 0], Q[:, 1] - b["y"]); k = rr <= b["r"]; return float(np.sqrt((d ** 2).sum(1)).min()), float(Q[k, 2].min()) if k.any() else 999.


def args(l): return types.SimpleNamespace(**{**ARGS, **{k: float(v) for q in l for k, v in (p.split("=") for p in q.split(",") if p)}})


def price_one(j): n, t = j; h = Horn(n); x, _ = choose(h, args([t])); return say(t or "defaults", h.score(x)) + f" | {look(h, x)}"


def price(n, l):
    from concurrent.futures import ProcessPoolExecutor
    print(say("now", Horn(n).score(np.zeros(131))), flush=True)
    with ProcessPoolExecutor(min(8, len(l))) as ex: [print(t, flush=True) for t in ex.map(price_one, [(n, t) for t in l])]


def step(a, b, l):
    h = Horn(a); k = args(l); x, _ = choose(h, k, 4); P = h.moved(x); P[0, :, 0] = P[-1, :, 0] = 0.; d = TUNE / b; d.mkdir(parents=True, exist_ok=True); q, w = h.score(x), look(h, x); np.save(d / "wall.npy", P); m = dict(name=b, parent=a, start=h.m["start"], woofer=h.w, S=h.m["S"], pose=h.m["pose"] + float(P[..., 2].max() - h.P[..., 2].max()), args=vars(k), x=x.tolist(), predicted=q, shape=w); (d / "meta.json").write_text(json.dumps(m, default=float, indent=1)); print(say(a, h.score(0 * x))); print(say(b + " PREDICTED", q)); print(w)


# ---------------------------------------------------------------- real solves
def one(n):
    """child process: the complete speaker, December's own solver call"""
    import speaker_loop as SL; m, P = meta(n), wall(n); SL.shape = lambda s: (P.copy(), None); s = dict(id="tune_" + n, arm="tune", woofer=m["woofer"], standalone="pending", x=dict(S=m["S"], dp=0., t=0., cut=0., u0=.3)); s["x"]["dp"] = m["pose"] - SL.position(P, s)[0]; g, c = clearance(P, m["S"], m["pose"], m["woofer"]); assert g >= 11.5 and c >= 31.5, f"not legal: {g:.1f} mm to the box, {c:.1f} in front of the cone"; f = TUNE / n / "spec.json"; f.write_text(json.dumps(s)); SL.one(str(f))


def solve(n):
    import speaker_loop as SL, two_way_set as T
    if SL.busy(): raise SystemExit("GPU busy: stop and wait")
    t = time.time()
    with open(TUNE / n / "speaker.log", "w", encoding="utf8") as lg: rc = subprocess.run([sys.executable, "-B", str(HERE), "--one", n], stdout=lg, stderr=subprocess.STDOUT, cwd=str(ROOT), timeout=2400).returncode
    assert rc == 0, (TUNE / n / "speaker.log").read_text(encoding="utf8", errors="replace").strip()[-600:]; e = json.loads((TUNE / n / "spec.done.json").read_text()); d = ROOT / "runs" / f"sloop_tune_{n}"; hh = next((d / "designs").iterdir()).name; r = subprocess.run([SL.HS, "run", "--config", str(d / "config.yaml"), "--mode", "screen"], capture_output=True, text=True, timeout=900, cwd=str(ROOT)); D = sorted((ROOT / "runs").glob(f"20*/designs/{hh}/response.npz"), key=lambda q: q.stat().st_mtime); assert D, (r.stdout + r.stderr)[-500:]
    e["standalone"] = str(D[-1].parent); m = meta(n); m.update(case=e["case"], standalone=e["standalone"]); (TUNE / n / "meta.json").write_text(json.dumps(m, default=float, indent=1)); print(n, f"solved in {time.time() - t:.0f} s", flush=True); T.store(e, "tune_" + n); compare(n)


def longer(a, b, mm, zc, p=3.):
    """the driver moves back, the mouth stays where it is on the box (stretch.py of the wrapped horn, ledger L31). p=3 pulls mostly at the driver and makes a tube there, which spoils 12.7 kHz on one-inch horns; p=1.3 spreads it evenly"""
    P, m, mm, zc, p = wall(a), meta(a), float(mm), float(zc), float(p); u = np.clip(P[..., 2] / zc, 0, 1); P[..., 2] += mm * (1 - (1 - u) ** p); from tools.horn_sections import check; c = check(P); d = TUNE / b; d.mkdir(parents=True, exist_ok=True); np.save(d / "wall.npy", P); g = clearance(P, m["S"], m["pose"], m["woofer"])
    (d / "meta.json").write_text(json.dumps(dict(name=b, parent=a, start=m["start"], woofer=m["woofer"], S=m["S"], pose=m["pose"], longer=dict(mm=mm, over_mm=zc, p=p)), indent=1)); print(b, c["edge_mm"], c["warnings"] or "no shape warning", "clearance", [round(v, 1) for v in g])


def edge(a, b, top, u0):
    """front edge rises steadily from the side to the top and stops at `top` mm: corners come back, top and bottom come forward. Depth only, seen from the front nothing moves"""
    P, m, top, u0 = wall(a), meta(a), float(top), float(u0); z = P[..., 2]; i = np.arange(len(P)); j = z.argmax(1); e = z[i, j]; mid = len(P) // 2; E = np.r_[np.maximum.accumulate(e[:mid + 1][::-1])[::-1], np.maximum.accumulate(e[mid:])[1:]]; t = np.minimum(E, top) - 4 * np.log1p(np.exp(-abs(E - top) / 4)); from scipy.ndimage import gaussian_filter1d; d = gaussian_filter1d(t - e, 1.5, mode="nearest")
    u = np.clip((z / e[:, None] - u0) / (1 - u0), 0, 1); u[np.arange(P.shape[1])[None] >= j[:, None]] = 1; Q = P.copy(); Q[..., 2] = z + d[:, None] * u * u * (3 - 2 * u); from tools.horn_sections import check; c = check(Q); pose = m["pose"] + float(Q[..., 2].max() - z.max()); g = clearance(Q, m["S"], pose, m["woofer"]); f = TUNE / b; f.mkdir(parents=True, exist_ok=True); np.save(f / "wall.npy", Q)
    (f / "meta.json").write_text(json.dumps(dict(name=b, parent=a, start=m["start"], woofer=m["woofer"], S=m["S"], pose=pose, edge=dict(top=top, start=u0)), indent=1)); print(b, {k: round(float(v), 1) for k, v in c["edge_mm"].items()}, c["warnings"] or "no shape warning", "moved", round(float(d.min()), 1), round(float(d.max()), 1), "dent", round(float(dents(Q, slices(Q)).max()), 1), "clearance", [round(v, 1) for v in g])


FINE = (9500., 10600., 11000., 11600., 11900., 12100., 12250., 12400., 12500., 12600.)     # the config refuses points above the 12.7 kHz band edge


def run_horn(n, extra=(), epw=None):
    """the horn alone, same config as the speaker solve writes (speaker_loop.one). Returns the folder with the answer"""
    import speaker_loop as SL, yaml; from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord
    if SL.busy(): raise SystemExit("GPU busy: stop and wait")
    P, d, C = wall(n), TUNE / n / ("mesh" if epw else "fine" if extra else "."), ROOT / "docs/evidence/crowex_1in_loading_2026-12-14/configs"; d.mkdir(exist_ok=True); br = yaml.safe_load((C / "brief_r12p7_a2.yaml").read_text(encoding="utf8")); br["driver"] = dict(br["driver"], exit_radius_mm=round(float(np.hypot(*P[len(P) // 2, 0, :2])), 3), exit_angle_deg=2.0); (d / "brief.yaml").write_text(yaml.safe_dump(br, sort_keys=False)); sp = rb.spec_from_record(SurfaceRecord(inner=P, arc_length_mm=np.zeros(P.shape[:2]), route="loop", meta={"edit": "tune_" + n}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="half"); y = yaml.safe_load((C / "X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(name="tune_" + n, brief_file="brief.yaml", description="tune12.py " + n, generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}); y["mesh"]["quadrants"] = "14"; epw and y["mesh"].update(epw=float(epw)); y["solve"]["screen_grid"]["freqs_hz"] = sorted({*y["solve"]["screen_grid"]["freqs_hz"], *extra}); (d / "config.yaml").write_text(yaml.safe_dump(y, sort_keys=False)); t0 = time.time(); hh = DesignSpace.from_config(load_config(d / "config.yaml")).seed.hash()
    r = subprocess.run([SL.HS, "run", "--config", str(d / "config.yaml"), "--mode", "screen"], capture_output=True, text=True, timeout=900, cwd=str(ROOT)); D = [q for q in sorted((ROOT / "runs").glob(f"20*/designs/{hh}/response.npz"), key=lambda q: q.stat().st_mtime) if q.stat().st_mtime > t0]; assert D, (r.stdout + r.stderr)[-500:]; return str(D[-1].parent)


def alone(n): q = run_horn(n); m = meta(n); m["standalone"] = q; (TUNE / n / "meta.json").write_text(json.dumps(m, default=float, indent=1)); compare(n)


def widths_of(r): on = lambda S, b: S - S[:, [int(np.argmin(abs(b)))]]; H, V = on(r.spl_h_db, r.h_angles_deg), on(r.spl_v_db, r.v_angles_deg); c = H.shape[1] // 2; return half_width(H[:, c:]) + half_width(H[:, c::-1]), half_width(V[:, c:]) + half_width(V[:, c::-1])


def sweep(n):
    """the horn alone with 10 more frequencies from 9.5 to 12.6 kHz: is the top octave steady or is there a hole between the usual points?"""
    q = run_horn(n, FINE); m = meta(n); m["fine"] = q; (TUNE / n / "meta.json").write_text(json.dumps(m, default=float, indent=1)); r = response(q); k = r.freqs_hz > 7500; H, V = widths_of(r); print(n + " fine\n   Hz", *[f"{v:5.0f}" for v in r.freqs_hz[k]], "\n    H", *[f"{v:5.0f}" for v in H[k]], "\n    V", *[f"{v:5.0f}" for v in V[k]], flush=True)


def mesh(n, epw=9):
    """the horn alone on a finer mesh (usual: 6 elements per wave length), scored like every other solve"""
    q = run_horn(n, (), epw); f = refs(); m = meta(n); m["finer_mesh"] = q; (TUNE / n / "meta.json").write_text(json.dumps(m, default=float, indent=1)); print(say(n + " solved", M.alone(m["standalone"], f, m["woofer"]))); print(say(f"{n} mesh {epw}", M.alone(q, f, m["woofer"]))); a, b = response(m["standalone"]), response(q); k = a.freqs_hz > 800; [print(t, *[f"{v:5.0f}" for v in w[k]]) for t, w in (("   Hz", a.freqs_hz), ("    H", widths_of(a)[0]), ("finer", widths_of(b)[0]), ("    V", widths_of(a)[1]), ("finer", widths_of(b)[1]))]


def part(a, b, t):
    """the step that led to `a`, only the fraction t of it: tells a wrong map from a horn that reacts non-linearly"""
    m = meta(a); h = Horn(m["parent"]); x = float(t) * np.array(m["x"]); P = h.moved(x); P[0, :, 0] = P[-1, :, 0] = 0.; d = TUNE / b; d.mkdir(parents=True, exist_ok=True); np.save(d / "wall.npy", P); q = h.score(x); (d / "meta.json").write_text(json.dumps(dict(name=b, parent=m["parent"], start=h.m["start"], woofer=h.w, S=h.m["S"], pose=h.m["pose"] + float(P[..., 2].max() - h.P[..., 2].max()), part=float(t), x=x.tolist(), predicted=q), default=float, indent=1)); print(say(b + " PREDICTED", q))


def compare(n):
    m = meta(n); f = refs(); s = M.judge(response(m["standalone"]), f, m["woofer"]); print(say(meta(m["parent"])["name"] + " solved", M.judge(response(meta(m["parent"])["standalone"]), f, m["woofer"]))); "predicted" in m and print(say(n + " PREDICTED", m["predicted"])); print(say(n + " solved", s), flush=True); return s


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--one": one(a[1])
    elif a[0] == "start": start(*a[1:3])
    elif a[0] == "map": build_map(a[1])
    elif a[0] == "price": price(a[1], a[2:])
    elif a[0] == "step": step(a[1], a[2], a[3:])
    elif a[0] == "solve": solve(a[1])
    elif a[0] == "compare": compare(a[1])
    elif a[0] == "longer": longer(*a[1:6])
    elif a[0] == "edge": edge(*a[1:5])
    elif a[0] == "alone": [alone(n) for n in a[1:]]
    elif a[0] == "sweep": [sweep(n) for n in a[1:]]
    elif a[0] == "part": part(*a[1:4])
    elif a[0] == "mesh": mesh(*a[1:3])
