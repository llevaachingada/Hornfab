"""Horn set back into the woofer box (owner 2026-12-16 11:42): the trimmed horn sits flush with the front of the box (recess = 0, owner 11:59) instead of hanging in front, and the box gets a pocket that follows the horn.
Only the box surface changes; the installed builder and solver are used as they are, with this box handed to them in this process only. A real build would mould the horn to the box; here a gap of `GAP` mm stands for the joint (the two surfaces must stay separate for the solver).
recess.py --one <spec.json>  same contract as speaker_loop.py --one, spec gets recess=<mm the horn front stands proud of the baffle>."""
import sys, json, math; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, speaker_loop as SL; from hornlab_search.system import speaker_solve as ss, assembly_pose as AP
GAP = 10.; CAB = SL.ROOT/"system_runs/recessed_cabinets"
def flatten(H, O=None):
    """stretch every row smoothly along the axis so the whole front edge (shell included) lies in one plane: flush with the box all the way round, not only at the centre. Nothing moves near the throat."""
    from hornlab_search.design.generators import grid; H = H.copy(); S5 = lambda t: (lambda q: q**3*(10-15*q+6*q*q))(np.clip(t, 0, 1))
    for _ in range(4):
        O = grid.grid_outer_points(H, 3., half=True, check=False); f = np.maximum(H[..., 2].max(1), O[..., 2].max(1)); t = f.max(); z0 = H[:, :1, 2]; L = H[..., 2].max(1)[:, None]-z0; u = (H[..., 2]-z0)/L; H[..., 2] += (t-f)[:, None]*S5(u)
    return H
def cone(box):
    """r, z profile (m) of the driver surface, read from the library cabinet"""
    P, T, G = ss.read_mesh(ss_cabinet(box)); b = ss.BOXES[box]; q = P[np.unique(T[G == 3])]; r = np.hypot(q[:, 0], q[:, 1]-b["driver_y_m"]); R = r.max(); g = np.r_[0., np.linspace(.008, R-.004, 14)]; z = [float(np.median(q[np.argsort(abs(r-x))[:6], 2])) for x in g]; return np.r_[g, b["driver_diameter_m"]/2], np.r_[z, 0.]
ss_cabinet = ss.cabinet_mesh
def port_radius(box):
    """mm, from the library cabinet's own port surface"""
    P, T, G = ss.read_mesh(ss_cabinet(box)); return math.sqrt(float(ss.triangle_area(P, T[G == 4]).sum())/math.pi)*1e3
def envelope(H, O, zs, shift):
    """outermost horn radius per azimuth row at each depth (mm, box frame z), widened by the gap"""
    E = np.zeros((len(H), len(zs)))
    for i in range(len(H)):
        P = np.vstack([H[i], O[i][::-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.arange(0, s[-1], 1.); x, y, z = (np.interp(u, s, P[:, c]) for c in range(3)); r = np.hypot(x, y); z = z+shift
        for j, a in enumerate(zs): k = abs(z-a) <= GAP+13.; E[i, j] = r[k].max() if k.any() else 0.
    return np.maximum.accumulate(E[:, ::-1], 1)[:, ::-1]+GAP               # never leave box material in front of any part of the horn
def cabinet(box, H, O, S, proud, out, size=14., pocket=True):
    """half box with a horn-shaped pocket, mirrored to a closed surface; lengths mm in, metres out"""
    import gmsh; b = {k: v*1e3 if k.endswith("_m") else v for k, v in ss.BOXES[box].items()}; w, h, d, yd, yp = b["width_m"], b["height_m"], b["depth_m"], b["driver_y_m"], b["port_y_m"]; rp = port_radius(box); ay = yd+S; shift = proud-max(H[..., 2].max(), O[..., 2].max()); r, z = cone(box)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); G = gmsh.model.occ
    try:
        B = [(3, G.addBox(0, -h/2, -d, w/2, h, d))]
        n = [G.addPoint(a*1e3, yd, c*1e3) for a, c in zip(r, z)]+[G.addPoint(r[-1]*1e3, yd, 5.), G.addPoint(0, yd, 5.)]; f = G.addPlaneSurface([G.addCurveLoop([G.addLine(p, q) for p, q in zip(n, n[1:]+n[:1])])]); f2 = G.copy([(2, f)])[0][1]; V = []
        for x, a in ((f, math.pi/2), (f2, -math.pi/2)): V += [e for e in G.revolve([(2, x)], 0, yd, 0, 0, 0, 1, a) if e[0] == 3]
        B, _ = G.cut(B, V)
        if pocket:
            low = O[..., 1].min(1) if False else None; zs = np.arange(0., -d*.9, -9.); E = envelope(H, O, zs, shift); ph = np.linspace(-np.pi/2, np.pi/2, len(H)); ymin = ay+(E*np.sin(ph)[:, None]).min(0); n = max(2, int((ymin < h/2+1).sum())+1); n = min(n, len(zs)); W = []
            for j in [-1]+list(range(n)):
                e = E[:, max(j, 0)]; zz = 6. if j < 0 else zs[j]; k = np.linspace(0, len(H)-1, 33).round().astype(int); p = [G.addPoint(float(max(e[i]*np.cos(ph[i]), 0.)) if 0 < i < len(H)-1 else 0., float(ay+e[i]*np.sin(ph[i])), zz) for i in k]; W.append(G.addWire([G.addBSpline(p), G.addLine(p[-1], p[0])]))
            P = [x for x in G.addThruSections(W, makeSolid=True, makeRuled=True) if x[0] == 3]; B, _ = G.cut(B, P)
        disc = G.addDisk(0, yp, 0, rp, rp); half = G.addRectangle(0, yp-2*rp, 0, 2*rp, 4*rp); dd, _ = G.intersect([(2, disc)], [(2, half)]); G.fragment(B, dd); G.synchronize(); vol = gmsh.model.getEntities(3); faces = [abs(t) for _, t in gmsh.model.getBoundary(vol, combined=True, oriented=False)]
        gmsh.option.setNumber("Mesh.MeshSizeMax", size); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 14); gmsh.option.setNumber("Mesh.MeshSizeMin", 4.); gmsh.option.setNumber("Mesh.Algorithm", 6); gmsh.model.mesh.generate(2); nt, X, _ = gmsh.model.mesh.getNodes(); ix = np.zeros(int(nt.max())+1, int); ix[nt.astype(int)] = np.arange(len(nt)); X = X.reshape(-1, 3); T, tg = [], []
        for t in faces:
            e = gmsh.model.mesh.getElementsByType(2, t)[1].astype(int)
            if not len(e): continue
            q = ix[e].reshape(-1, 3); c = X[q].reshape(-1, 3)
            if abs(c[:, 0]).max() < 1e-6: continue                                                  # symmetry plane: not part of the box
            rr = np.hypot(c[:, 0], c[:, 1]-yd); port = abs(c[:, 2]).max() < 1e-6 and np.hypot(c[:, 0], c[:, 1]-yp).max() < rp+1e-3; drv = rr.max() < r[-1]*1e3+1e-3 and c[:, 2].max() < 1e-6; T.append(q); tg += [4 if port else 3 if drv else 2]*len(q)
        T = np.vstack(T); tg = np.array(tg); u, inv = np.unique(T, return_inverse=True); X = X[u]/1e3; T = inv.reshape(-1, 3); X[abs(X[:, 0]) < 1e-7, 0] = 0.
    finally: gmsh.finalize()
    # orient outwards, then mirror
    from collections import defaultdict
    adj = defaultdict(list)
    for i, t in enumerate(T):
        for a in range(3): adj[tuple(sorted((t[a], t[(a+1) % 3])))].append(i)
    seen = np.zeros(len(T), bool)
    for s in range(len(T)):
        if seen[s]: continue
        st = [s]; seen[s] = True
        while st:
            i = st.pop(); t = T[i]
            for a in range(3):
                e = (t[a], t[(a+1) % 3])
                for j in adj[tuple(sorted(e))]:
                    if not seen[j]: q = T[j]; same = any((q[b], q[(b+1) % 3]) == e for b in range(3)); T[j] = q[::-1] if same else q; seen[j] = True; st.append(j)
    P2, T2, G2 = ss.mirror_axis(X, T, tg, 0)
    if ss.signed_volume(P2, T2) < 0: T2 = T2[:, ::-1]
    ss.check_closed(P2, T2, "recessed cabinet"); out.parent.mkdir(parents=True, exist_ok=True); ss.write_mesh(out, P2, T2, G2); return P2, T2, G2
def gap_check(P, T, H, O, S, proud, box):
    from scipy.spatial import cKDTree; from pull_fit import dense; sh = np.array([0, ss.BOXES[box]["driver_y_m"]*1e3+S, proud-max(H[..., 2].max(), O[..., 2].max())]); Q = np.vstack([dense(H), dense(O)])+sh; V = P[T]*1e3; w = np.array([(a, b, 1-a-b) for a in np.linspace(0, 1, 6) for b in np.linspace(0, 1-a, 6)]); C = np.einsum("kj,ijl->ikl", w, V).reshape(-1, 3); return float(cKDTree(C).query(Q[Q[:, 1] < ss.BOXES[box]["height_m"]*500+25])[0].min())
if __name__ == "__main__" and sys.argv[1] == "--one":
    s = json.loads(Path(sys.argv[2]).read_text()); s.setdefault("recess", 0.); b = SL.BX[s["woofer"]]; keep = {}
    def position(H, s):
        s.setdefault("recess", 0.)
        from hornlab_search.design.generators import grid; O = grid.grid_outer_points(H, 3., half=True); f = CAB/s["id"]/"cabinets"/b["box"]/"exterior.msh"; P, T, G = cabinet(b["box"], H, O, s["x"]["S"], s["recess"], f); g = gap_check(P, T, H, O, s["x"]["S"], s["recess"], b["box"])
        if g < GAP-4: raise RuntimeError(f"horn and recessed box only {g:.1f} mm apart")
        print("recessed box", len(T), "triangles, smallest gap", round(g, 1), "mm"); ss.LIBRARY = CAB/s["id"]; assert ss.cabinet_mesh(b["box"]) == f; return s["recess"], 2*O[..., 0].max(), O[..., 1].max()-O[..., 1].min(), np.ptp(O[..., 2])
    if s["id"].endswith("_1") or s.get("flat"): _shape = SL.shape; SL.shape = lambda q: (lambda a: (flatten(a[0]), a[1]))(_shape(q))          # version with the whole front edge flush
    SL.position = position; _res = AP.resolve_pose; C = AP.collision; _t = C.test_horn_box_clearance
    def clearance(horn, box, **k):                        # the pocketed surface is the box; gap_check above is the real test
        far = C.Box(lo=(box.lo[0], box.lo[1], box.lo[2]), hi=(box.hi[0], box.lo[1]+.01, box.hi[2])); k["compiled_exterior"] = None; return _t(horn, far, **k)
    C.test_horn_box_clearance = clearance
    if "--build" in sys.argv:                             # CPU test: build and verify the solver input, no solve
        from hornlab_search.system import installed_session as SS; _r = SS.run_installed_session; SS.run_installed_session = lambda sel, **k: print({a: b for a, b in _r(sel, **dict(k, mode="build")).items() if a in ("status", "mesh_triangles", "pose_offset_mm", "pose_clearance_status")}) or sys.exit(0)
    SL.one(sys.argv[2])
