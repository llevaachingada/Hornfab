"""Tune the WHOLE front as one surface: horn wall, the zone between, woofer guide, front and edges move together, horn and woofer are judged as one speaker.
Loop: write the mesh, one Boundary Lab solve with horn, woofer and every listening point as sources, read the wall map, choose the best small move of every zone at once with the filter re-fitted inside, repeat.
tune_surface.py REF_DIR OUT_DIR GOAL.npz STEPS BLAB JULIA [--mm=10] [--total=40] [--zones=horn+between+guide+front+edge] [--backend=beat_cpu] [--threads=4] [--f=...] [--w=V,H,D] [--fx=800] [--slope=48] [--start=X.npy] [--fine=DIR --ff=4000,5000,6300,8000] [--extra=JSON]
REF_DIR = a body of one_body.py (mesh.msh, faces.npz, body.json). Restartable: finished steps are kept. OUT_DIR/stepNN: x.npy (the move, 1 unit = 1 mm bump), mesh, map, score.json. apply.py-style reuse: move_mesh(other mesh of the same body).
Goal = the beam wanted at every frequency from 800 Hz up (levels against angle, H and V), the same for every layout so layouts can be compared. Below 800 Hz nothing is asked.
Filter: a TRUE crossover at --fx (default 800 Hz): woofer and horn equal there (+-1.5 dB), then never steeper than --slope dB per octave anywhere (default 48 = a pair of LR8 filters, the steepest normal DSP offers; an LR4 pair is 24) and at least 12 on the whole; the phase between them is free but smooth (DSP). blend.py checks what plain filters reach.
Without that limit the search cheats: it runs the horn alone far below the crossover and keeps the woofer 14 dB down as a helper (seen 2026-12-29). Research measure, not a score in force.
--extra: edge, lead = no part of the horn's edge more than `lead` mm ahead of its top or bottom middle (owner's rule), fair = how strongly ripples are punished (.1: clean surface, costs about 0.1 dB; 0: every ripple allowed), calm = how strongly front and box edges below the woofer's axis are held where they are (they hardly matter for the sound; .015 = as free as the rest), hf = weight of the horn's top octaves above 3.5 kHz (1 = as every other frequency), worst = 1 weights the worst frequencies more, for a last step.
--fine = a finer mesh of the same body (7 mm for 8 kHz): the horn alone is heard there at the frequencies --ff. WITHOUT IT THE HORN'S TOP OCTAVES DRIFT (H 79 to 89 degrees, 2026-12-29).
Limits: box outline, nose at most 30 mm ahead of the front, about 10 mm of material left between horn and woofer guide, driver, cone and port untouched, throat loading not below the start."""
import sys, json, os, time, shutil, subprocess; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, wall_map as M, to_boundary_lab as TB; from scipy.optimize import least_squares; from scipy.spatial import cKDTree
RHO, C0 = 1.21, 343.; FLOOR = -15.; FREQ = [700., 750., 800., 850., 900., 1000., 1130., 1270., 1430., 1600., 1800., 2000., 2500., 3150.]; HORN_ONLY = 2200.                    # above this the woofer is off and only the horn's own beam is judged
#: (cut, direction round the axis, degrees off the axis)
POINTS = [("axis", 0, 0.)]+[("V", s*90, float(a)) for s in (1, -1) for a in range(10, 61, 10)]+[("H", 0, float(a)) for a in (15, 30, 45, 60)]+[("D", s*45, float(a)) for s in (1, -1) for a in (20, 40, 60)]
G_ = 10**(np.r_[-80, np.arange(-26, 24.1, 1.)]/20); RATIO = (G_[:, None]*np.exp(1j*np.radians(np.arange(-180, 180, 10.)))[None]).ravel()
class Body:
    """reference mesh, zones and smooth bumps. A bump is a Gaussian (42 mm) round a point of the wall, in x, y or z, fading to nothing at driver, cone, port and box sides"""
    def __init__(s, ref, centres=None, gap=36., sig=42.):
        z = np.load(Path(ref)/"faces.npz"); s.X, s.T, s.g = z["X"], z["T"], z["g"].astype(str); s.p = json.loads((Path(ref)/"body.json").read_text())["p"]; s.sig = sig; on = lambda *n: np.unique(s.T[np.isin(s.g, n)]); fix = on("throat", "cone", "ring", "port", "shell", "back"); s.fixed = s.X[fix]
        if centres is None:
            ok = on("horn", "guide", "front", "edge"); P = s.X[ok]*1e3; k = (s.free(s.X[ok]) > .3) & (P[:, 2] > -130); P = P[k]; pick = [int(np.argmin(np.hypot(P[:, 0], P[:, 1]+145)))]; d = np.linalg.norm(P-P[pick[0]], axis=1)
            while d.max() > gap: j = int(d.argmax()); pick.append(j); d = np.minimum(d, np.linalg.norm(P-P[j], axis=1))
            centres = P[pick]
        s.c = np.asarray(centres, float); tree = {n: cKDTree(s.X[on(n)]*1e3) for n in ("horn", "guide", "front", "edge")}; near = np.array([[tree[n].query(q)[0] for n in ("horn", "guide", "front", "edge")] for q in s.c]); lip, rim = tree["horn"], tree["guide"]
        s.zone = np.array(["between" if (max(lip.query(q)[0], rim.query(q)[0]) < 50 and q[1] < -60 and q[0] < 190) else ("horn", "guide", "front", "edge")[int(n.argmin())] for q, n in zip(s.c, near)]); s.D = s.bumps(s.X)
    def free(s, X): t = np.clip(cKDTree(s.fixed).query(X)[0]*1e3/30, 0, 1); return t*t*(3-2*t)
    def bumps(s, X):
        """(3 x centres, nodes, 3) metres per unit"""
        q = X[None]*1e3; K = np.exp(-(np.linalg.norm(q-s.c[:, None], axis=2)/s.sig)**2)+np.exp(-(np.linalg.norm(q*[-1, 1, 1]-s.c[:, None], axis=2)/s.sig)**2); K = np.minimum(K, 1.)*s.free(X)/1e3; D = np.zeros((3*len(s.c), len(X), 3)); x = np.clip(X[:, 0]*1e3/40, 0, 1)
        for a in range(3): D[a::3, :, a] = K*(x if a == 0 else 1.)
        return D
def move_mesh(ref, other, x):
    """the same move on another mesh of the same body: nodes, triangles, face names"""
    b = Body(ref); z = np.load(Path(other)/"faces.npz"); return z["X"]+np.tensordot(x, b.bumps(z["X"]), 1), z["T"], z["g"].astype(str)
def goals(path):
    """wanted level (dB, floor -15) at every listening point. Diagonal: the same beam squeezed to the angle an ellipse gives there"""
    z = np.load(path); a, v, h = z["a"], z["v"], z["h"]; w = lambda g: float(np.interp(6., -g[a >= 0], a[a >= 0])); e = 1/np.sqrt(.5/w(h)**2+.5/w(v)**2); f = dict(axis=lambda t: 0., V=lambda t: np.interp(t, a, v), H=lambda t: np.interp(t, a, h), D=lambda t: (np.interp(t*w(h)/e, a, h)+np.interp(t*w(v)/e, a, v))/2); return np.array([max(float(f[c](t)), FLOOR) for c, _, t in POINTS])
def lock(backend, what):
    """the project's own graphics card lock, refuse if somebody else holds it. Nothing to lock on the processor"""
    from contextlib import nullcontext
    if "cuda" not in backend: return nullcontext()
    from hornlab_search.search.gpulock import gpu_lock; return gpu_lock(f"one-surface {what}", runs_root=HERE.parents[3]/"runs", policy="refuse")
class Loop:
    def __init__(s, ref, out, goal, blab, julia, freqs=FREQ, zones=None, mm=10., total=40., backend="beat_cpu", threads=4, w=(1., 1., .6), extra=None, fx=800., cwd=None, slope=48., fine=None, centres=None):
        s.cwd = cwd; s.b = Body(ref, centres); s.parts = [(s.b, np.array(freqs, float), "map")]
        if fine: s.parts.append((Body(fine[0], centres=s.b.c), np.array(fine[1], float), "map_fine")); freqs = [*freqs, *fine[1]]                    # the horn's high frequencies, on a finer mesh of the same body
        s.out = Path(out); s.out.mkdir(parents=True, exist_ok=True); s.g = goals(goal); s.f = np.array(freqs); s.blab, s.julia, s.be, s.th = blab, julia, backend, threads; s.mm, s.total = mm, total; s.use = np.repeat(np.isin(s.b.zone, zones or ("horn", "between", "guide", "front", "edge")), 3); cut = np.array([c for c, _, _ in POINTS]); s.i = {c: np.flatnonzero(cut == c) for c in "VHD"}; s.w = dict(zip("VHD", w)); s.o = dict(dict(smooth=.35, ridge=.015, calm=.12, hf=1., fair=.1, load=8., ahead=30., worst=0., edge=.8, lead=3., wall=10.5), **(extra or {}));s.fx = fx; o = np.log2(s.f/fx); a, b = 12*abs(o)-1.5, slope*abs(o)+1.5; s.lo, s.hi = np.where(o > 0, -b, a), np.where(o > 0, -a, b); k = np.flatnonzero(s.f < HORN_ONLY); s.jump = slope*np.diff(np.log2(s.f[k]))+1.                    # allowed woofer level against the horn, and how far it may change from one frequency to the next, dB
        s.pull = np.where(np.repeat(np.isin(s.b.zone, ("front", "edge")) & (s.b.c[:, 1] < -s.b.p["S"]), 3), s.o["calm"], s.o["ridge"])[s.use]                    # the front below the woofer hardly matters for the sound: keep it quiet
        d = np.linalg.norm(s.b.c[:, None]-s.b.c[None], axis=2); n = ((d < 62) & (d > 0)).astype(float); f = np.kron(np.eye(len(d))-n/np.maximum(n.sum(1, keepdims=True), 1), np.eye(3)); s.fair = f[:, s.use]                    # every bump against the mean of its neighbours: no ripples
        e = np.intersect1d(np.unique(s.b.T[s.b.g == "horn"]), np.unique(s.b.T[s.b.g == "front"])); m = e[abs(s.b.X[e, 0]) < 1e-7]; s.rim, s.tips = e, [m[s.b.X[m, 1].argmax()], m[s.b.X[m, 1].argmin()]]                    # owner's rule: no part of the horn's edge ahead of its top or bottom middle
        a, b = (np.unique(s.b.T[np.isin(s.b.g, n)]) for n in (("horn",), ("guide", "ring"))); b = b[s.b.X[b, 2] < s.b.X[a, 2].max()-.018]; d, j = cKDTree(s.b.X[a]).query(s.b.X[b]); k = d < .032; s.nose = np.array([a[j[k]], b[k]])                    # pairs of wall points, horn side and woofer side, with printed material between them
    # ---- one Boundary Lab solve, all sources
    def solve(s, d, x):
        for b, f, name in s.parts:
            if not (d/f"{name}.npz").exists(): s.solve_part(d, b, b.X+np.tensordot(x, b.D, 1), f, name)
    def solve_part(s, d, body, X, freqs, name):
        d.mkdir(parents=True, exist_ok=True); M.G.BALLS = POINTS; V, F, n = M.G.with_balls(X, body.T, np.zeros(len(body.T), int)); names = np.r_[body.g, [f"point{i-M.G.FIRST_TAG:02d}" for i in n[len(body.T):]]]; TB.write_msh(d/"speaker.msh", V, F, list(map(str, names))); P = TB.project(sorted(set(map(str, names)))); q = P["physical_system"]
        for i in range(len(POINTS)): b = f"point{i:02d}"; next(k for k in q["boundaries"] if k["name"] == b)["kind"] = "moving"; q["components"].append(dict(id=f"component:{b}", name=b, kind="ideal_velocity_source", boundary_ids=[f"boundary:{b}"], parameters=dict(motion_profile="uniform_normal"))); q["excitation_ports"].append(dict(id=f"excitation:{b}", name=b, component_id=f"component:{b}", kind="normal_velocity")); P["component_channel_by_id"][f"component:{b}"] = "horn"
        (d/"speaker.blab.json").write_text(json.dumps(P)); (d/"request.json").write_text(json.dumps(dict(schema_version=1, frequencies_hz=list(map(float, freqs)), include_project_observations=False, retain=["bem_boundary_traces"]))); run = d/"run"; run.exists() and shutil.rmtree(run)
        c = [*(s.blab if isinstance(s.blab, list) else [s.blab]), "project", "solve", d/"speaker.blab.json", "--request", d/"request.json", "--backend", s.be, *(["--julia-executable", s.julia] if s.julia else []), "--julia-threads", s.th, "--output", run]
        with lock(s.be, s.out.name): r = subprocess.run([str(k) for k in c], capture_output=True, text=True, cwd=s.cwd); assert r.returncode == 0, r.stdout[-1500:]+r.stderr[-1500:]
        man = json.loads((run/"manifest.json").read_text()); assert man["status"] == "complete" and man["phasor_convention"] == "exp(+i omega t)"; k = {e.split(":")[-1]: j for j, e in enumerate(man["excitation_port_ids"])}; P, Q = [], []
        for f, p in zip(man["frequencies_hz"], sorted((run/"frequencies").glob("*.npz"))): z = np.load(p); a = min((z[n] for n in z.files if z[n].ndim == 2 and len(z[n]) == len(k) and z[n].shape[1] >= len(X)), key=lambda c: c.shape[1])[:, :len(X)]; a = np.conj(a)/(-2j*np.pi*f); P.append(a[[k["throat"], k["cone"]]]); Q.append(a[[k[f"point{i:02d}"] for i in range(len(POINTS))]])
        np.savez_compressed(d/f"{name}.npz", f=freqs, P=np.array(P, np.complex64), Q=np.array(Q, np.complex64)); shutil.rmtree(run)
    # ---- wall map -> change of both beams and of the loading per mm of every bump
    def read(s, d, x):
        s.H, s.W, s.JH, s.JW, s.Z, s.JZ = [], [], [], [], [], []
        for b, _, name in s.parts:
            z = np.load(d/f"{name}.npz"); w = M.G.WallMap(b.X+np.tensordot(x, b.D, 1), b.T); DN = np.einsum("mtic,tc->mti", b.D[s.use][:, b.T], w.n); t = {n: b.g == n for n in ("throat", "cone")}; up = w.n[:, 2]*np.sign(w.n[t["throat"], 2].mean())
            for f, P, Q in zip(z["f"], z["P"].astype(complex), z["Q"].astype(complex)):
                k = 2*np.pi*f/C0; Q = Q.T; at = [RHO*np.einsum("t,tib->b", (w.A*up)[t[n]]/3, Q[b.T[t[n]]]) for n in ("throat", "cone")]; J = [w.slopes(k, p, np.c_[Q, p], DN) for p in P]; g = [j[:-1]/a[:, None] for j, a in zip(J, at)]; A = w.A[t["throat"]].sum(); load = -2j*np.pi*f/(RHO*C0)/A
                s.H.append(at[0]/at[0][0]); s.W.append(at[1]/at[1][0]); s.JH.append(g[0]-g[0][:1]); s.JW.append(g[1]-g[1][:1]); s.Z.append(load*np.einsum("t,ti->", w.A[t["throat"]]/3, P[0][b.T[t["throat"]]])); s.JZ.append(load*J[0][-1]/RHO)
        s.H, s.W, s.JH, s.JW, s.Z, s.JZ = map(np.array, (s.H, s.W, s.JH, s.JW, s.Z, s.JZ)); s.both = s.f < HORN_ONLY
    def errors(s, H, W, r):
        """level minus goal at every point, and the loss of the sum on the axis beyond 2 dB"""
        P = H+r[:, None]*W; return np.maximum(20*np.log10(abs(P)/abs(P[:, :1])+1e-9), FLOOR)-s.g, np.maximum(20*np.log10((1+abs(r))/abs(1+r))-2, 0)
    def best(s, H, W):
        """woofer against horn at every frequency: best pair, then the smoothest path through good pairs"""
        n = len(RATIO); C = []
        L, A = 20*np.log10(abs(RATIO)), np.degrees(np.angle(RATIO))
        for i in np.flatnonzero(s.both): e, c = s.errors(np.repeat(H[i:i+1], n, 0), np.repeat(W[i:i+1], n, 0), RATIO); C.append(sum(s.w[k]*(e[:, s.i[k]]**2).mean(1) for k in "VHD")+4*c**2+np.where((L > s.hi[i]+.01) | (L < max(s.lo[i], -26)-.01), 1e6, 0)); cost, back = C[0], []; dl = np.minimum(abs(L[:, None]-L[None]), 40)/6; da = abs((A[:, None]-A[None]+180) % 360-180)/45; S = s.o["smooth"]*(dl**2+da**2); full = abs(L[:, None]-L[None])
        for c, m in zip(C[1:], s.jump): t = cost[:, None]+S+1e6*(full > m+.01); j = t.argmin(0); back.append(j); cost = t[j, np.arange(n)]+c
        k = [int(cost.argmin())]
        for j in back[::-1]: k.append(int(j[k[-1]]))
        r = np.zeros(len(s.f), complex); r[s.both] = RATIO[k[::-1]]; return r
    def score(s, H=None, W=None):
        H, W = (s.H, s.W) if H is None else (H, W); r = s.best(H, W); e, c = s.errors(H, W, r); q = {k: np.sqrt((e[:, s.i[k]]**2).mean(1)) for k in "VHD"}; b = s.both & (s.f >= 799); return dict(f=s.f.tolist(), **{k: q[k].round(3).tolist() for k in q}, **{f"{k}_800_2000": round(float(q[k][b].mean()), 3) for k in q}, **{f"{k}_horn": round(float(q[k][~s.both].mean()), 3) for k in q if (~s.both).any()}, woofer_db=(20*np.log10(abs(r)+1e-9)).round(1).tolist(), woofer_deg=np.degrees(np.angle(r)).round(0).tolist(), loss_db=(c+2*(c > 0)).round(2).tolist(), R=s.Z.real.round(3).tolist())
    def step(s, x0, X, R0, rounds=2):
        D = s.b.D[s.use]*1e3; node = np.unique(s.b.T[np.isin(s.b.g, ("horn", "guide", "front", "edge"))])[::3]; Dn = D[:, node]; X0 = s.b.X[node]*1e3; now = X[node]*1e3; ze = (X[s.rim, 2][None]-X[s.tips, 2][:, None]).ravel()*1e3-s.o["lead"]; n1, n2 = s.nose; e = (X[n2]-X[n1])*1e3; tw = np.linalg.norm(e, axis=1); e = e/np.maximum(tw, 1e-9)[:, None]; Dw = np.einsum("mnc,nc->mn", D[:, n2]-D[:, n1], e); De = (D[:, s.rim, 2][:, None]-D[:, s.tips, 2][:, :, None]).reshape(len(D), -1); p = s.b.p; nx = len(D); u = np.zeros(nx); q0 = x0[s.use]; nb = int(s.both.sum()); ib = np.flatnonzero(s.both); w = {k: np.sqrt(s.w[k]/len(s.i[k])) for k in "VHD"}; wt = np.zeros(len(POINTS))
        for k in "VHD": wt[s.i[k]] = w[k]
        q = s.score(); e = np.sqrt(np.array(q['V'])**2+.5*np.array(q['H'])**2); fw = np.where(s.f < 799, .5, 1.)*np.clip(e/e[s.f >= 799].mean(), .5, 2.5)**s.o["worst"]*np.where(s.f > 3500, s.o["hf"], 1.); lim = np.array([p["W"]/2, p["top"], s.o["ahead"], -(p["top"]-p["H"])])
        for _ in range(rounds):
            H, W = s.H*(1+s.JH@u), s.W*(1+s.JW@u); r = s.best(H, W)[ib]; y0 = np.r_[u, 20*np.log10(abs(r)), np.degrees(np.unwrap(np.angle(r)))/10]
            def parts(y):
                v = y[:nx]; H, W = s.H*(1+s.JH@v), s.W*(1+s.JW@v); q = np.zeros(len(s.f), complex); q[ib] = 10**(y[nx:nx+nb]/20)*np.exp(1j*np.radians(10*y[nx+nb:])); return v, H, W, q, H+q[:, None]*W
            def res(y):
                v, H, W, q, _ = parts(y); e, c = s.errors(H, W, q); m = np.tensordot(v, Dn, 1); t = now+m; tot = np.linalg.norm(t-X0, axis=1); Z = (s.Z+s.JZ@v).real; o = np.c_[t[:, 0]-lim[0], t[:, 1]-lim[1], t[:, 2]-lim[2], -t[:, 1]-lim[3]]
                l = y[nx:nx+nb]; return np.r_[(e*wt*fw[:, None]).ravel(), 2*c, 2*np.maximum(l-s.hi[ib], 0), 2*np.maximum(np.maximum(s.lo[ib], -30)-l, 0), 2*np.maximum(abs(np.diff(l))-s.jump, 0), s.o["smooth"]*np.diff(y[nx:nx+nb])/6, s.o["smooth"]*np.diff(y[nx+nb:])*10/45, s.pull*(q0+v), s.o["fair"]*(s.fair@(q0+v)), .5*np.maximum(np.linalg.norm(m, axis=1)-s.mm, 0), .5*np.maximum(tot-s.total, 0), .4*np.maximum(o, 0).ravel(), s.o["edge"]*np.maximum(ze+v@De, 0), .8*np.maximum(s.o["wall"]-tw-v@Dw, 0), s.o["load"]*np.maximum(R0-Z, 0)[s.f >= 799]]
            def jac(y):
                v, H, W, q, P = parts(y); N = len(y); dP = np.zeros((*P.shape, N), complex); dP[..., :nx] = s.H[..., None]*s.JH+(q[:, None]*s.W)[..., None]*s.JW
                for a, i in enumerate(ib): dP[i, :, nx+a] = q[i]*W[i]*np.log(10)/20; dP[i, :, nx+nb+a] = 1j*np.radians(10)*q[i]*W[i]
                L = 20*np.log10(abs(P)/abs(P[:, :1])+1e-9); g = 8.685889638*(dP/P[..., None]).real; g = (g-g[:, :1])*(L > FLOOR)[..., None]*(wt*fw[:, None])[..., None]; c = np.zeros((len(s.f), N)); loss = lambda z: 2*max(20*np.log10((1+abs(z))/abs(1+z))-2, 0)
                for a, i in enumerate(ib):
                    for j in (nx+a, nx+nb+a): t = y.copy(); t[j] += 1e-4; c[i, j] = (loss(10**(t[nx+a]/20)*np.exp(1j*np.radians(10*t[nx+nb+a])))-loss(q[i]))/1e-4
                d1 = np.zeros((nb-1, N)); d2 = d1.copy(); k = np.arange(nb-1); d1[k, nx+k], d1[k, nx+k+1] = -s.o["smooth"]/6, s.o["smooth"]/6; d2[k, nx+nb+k], d2[k, nx+nb+k+1] = -s.o["smooth"]*10/45, s.o["smooth"]*10/45; m = np.tensordot(v, Dn, 1); t = now+m; pad = lambda A: np.c_[A, np.zeros((len(A), 2*nb))]
                def norm(a, l): n = np.linalg.norm(a, axis=1); e = np.zeros((len(a), nx)); h = n > l; e[h] = .5*np.einsum("mnc,nc->nm", Dn[:, h], a[h]/n[h][:, None]); return pad(e)
                o = np.stack([(t[:, 0] > lim[0])[:, None]*Dn[:, :, 0].T, (t[:, 1] > lim[1])[:, None]*Dn[:, :, 1].T, (t[:, 2] > lim[2])[:, None]*Dn[:, :, 2].T, (-t[:, 1] > lim[3])[:, None]*-Dn[:, :, 1].T], 1).reshape(-1, nx)*.4; Z = (s.Z+s.JZ@v).real; ld = -s.o["load"]*(R0 > Z)[:, None]*s.JZ.real
                l = y[nx:nx+nb]; b1, b2 = np.zeros((nb, N)), np.zeros((nb, N)); k = np.arange(nb); b1[k, nx+k] = 2.*(l > s.hi[ib]); b2[k, nx+k] = -2.*(l < np.maximum(s.lo[ib], -30)); b3 = np.zeros((nb-1, N)); k = np.arange(nb-1); q = np.diff(l); h = 2.*(abs(q) > s.jump)*np.sign(q); b3[k, nx+k], b3[k, nx+k+1] = -h, h; return np.vstack([g.reshape(-1, N), c, b1, b2, b3, d1, d2, pad(np.diag(s.pull)), pad(s.o["fair"]*s.fair), norm(m, s.mm), norm(t-X0, s.total), pad(o), pad(s.o["edge"]*(ze+v@De > 0)[:, None]*De.T), pad(-.8*(tw+v@Dw < s.o["wall"])[:, None]*Dw.T), pad(ld[s.f >= 799])])
            u = least_squares(res, y0, jac, max_nfev=25, method="trf").x[:nx]
        x = x0.copy(); x[s.use] += u; return x, s.score(s.H*(1+s.JH@u), s.W*(1+s.JW@u))
    def run(s, steps, start=None):
        x = np.zeros(3*len(s.b.c)) if start is None else np.array(start, float); log = []; R0 = None; say = lambda n, q: print(f"{n:16s} V {q['V_800_2000']:.2f}  H {q['H_800_2000']:.2f}  D {q['D_800_2000']:.2f} | horn alone above {HORN_ONLY:.0f} Hz V {q.get('V_horn', 0):.2f} H {q.get('H_horn', 0):.2f} | V "+" ".join(f"{v:.1f}" for v in q["V"])+" | R "+" ".join(f"{v:.2f}" for v in q["R"][1:5]), flush=True)
        for i in range(steps+1):
            d = s.out/f"step{i:02d}"; d.mkdir(exist_ok=True); X = s.b.X+np.tensordot(x, s.b.D, 1); np.save(d/"x.npy", x); np.savez_compressed(d/"faces.npz", X=X, T=s.b.T, g=s.b.g); t = time.time()
            s.solve(d, x); t1 = time.time(); s.read(d, x); q = s.score(); R0 = s.Z.real.copy() if R0 is None else R0; q["seconds_solve"] = round(t1-t, 1); q["largest_move_mm"] = round(float(np.linalg.norm(X-s.b.X, axis=1).max()*1e3), 1); say(f"step {i} solved", q); (d/"score.json").write_text(json.dumps(q, indent=1)); log.append(q)
            if i < steps: x, p = s.step(x, X, R0); say("  next, predicted", p); (d/"next.json").write_text(json.dumps(p, indent=1))
        return log
if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if not a.startswith("--")]; o = dict(a[2:].split("=", 1) for a in sys.argv if a.startswith("--") and "=" in a); L = Loop(A[0], A[1], A[2], A[4], A[5], freqs=[float(v) for v in o["f"].split(",")] if "f" in o else FREQ, zones=o["zones"].split("+") if "zones" in o else None, mm=float(o.get("mm", 10)), total=float(o.get("total", 40)), backend=o.get("backend", "beat_cpu"), threads=int(o.get("threads", 4)), w=[float(v) for v in o.get("w", "1,1,.6").split(",")], extra=json.loads(o.get("extra", "{}")), fx=float(o.get("fx", 800)), slope=float(o.get("slope", 48)), fine=(o["fine"], [float(v) for v in o.get("ff", "4000,5000,6300,8000").split(",")]) if "fine" in o else None)
    print("bumps per zone", {z: int((L.b.zone == z).sum()) for z in ("horn", "between", "guide", "front", "edge")}, flush=True); L.run(int(A[3]), np.load(o["start"]) if "start" in o else None)
