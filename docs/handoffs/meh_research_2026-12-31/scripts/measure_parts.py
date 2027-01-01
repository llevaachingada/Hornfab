"""Measure entry holes and vents on JW Sound's own printable parts and CAD.

His files are not in this repo and must not be added. Download them yourself (03_SOURCES.md) into one folder:
  dh350_half.stl   DH350 pack, "DH350 MEH Half.stl"
  solana_quarter.stl  Solana 2.0 pack, "Waveguide Quarter.stl"
  jmod.step        JMOD 2.0 pack, "JMOD 2.0.step"
Run:  python -I measure_parts.py FOLDER      needs numpy, trimesh, gmsh. About one minute.
"""
import sys, collections
from pathlib import Path
import numpy as np, trimesh

F = Path(sys.argv[1]); C = 343.0
quarter = lambda f: C / 4 / f * 1000


def edge_loops(m, angle=35.0, keep=None):
    """Chains of sharp edges: (points, centre, area on the best-fit plane in cm2)."""
    m.merge_vertices(); v = m.vertices; e = m.face_adjacency_edges[m.face_adjacency_angles > np.radians(angle)]
    if keep is not None: e = e[keep(v[e].mean(1))]
    adj = collections.defaultdict(set)
    for i, j in e: adj[i].add(j); adj[j].add(i)
    seen, out = set(), []
    for s in adj:
        if s in seen: continue
        st, c = [s], []
        while st:
            x = st.pop()
            if x in seen: continue
            seen.add(x); c.append(x); st += list(adj[x] - seen)
        P = v[c]; o = P.mean(0); vt = np.linalg.svd(P - o)[2]; q = (P - o) @ vt[:2].T
        q = q[np.argsort(np.arctan2(q[:, 1], q[:, 0]))]
        out.append((P, o, 0.5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) / 100))
    return sorted(out, key=lambda t: -len(t[0]))


def wall_radius(T, z, deg):
    """Distance from the axis to the first wall at height z, per angle."""
    h = T[:, :, 2] - z; k = (h.min(1) < 0) & (h.max(1) > 0); S = []
    for t, g in zip(T[k], h[k]):
        P = [t[a] + g[a] / (g[a] - g[b]) * (t[b] - t[a]) for a, b in ((0, 1), (1, 2), (2, 0)) if g[a] * g[b] < 0]
        if len(P) == 2: S.append((P[0][:2], P[1][:2]))
    S = np.array(S); p, e = S[:, 0], S[:, 1] - S[:, 0]; r = []
    for a in np.radians(deg):
        d = np.array([np.cos(a), np.sin(a)]); n = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(all="ignore"):
            t = (p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0]) / n; u = (p[:, 0] * d[1] - p[:, 1] * d[0]) / n
        q = (t > 1e-6) & (u >= 0) & (u <= 1); r.append(t[q].min() if q.any() else np.nan)
    return np.round(r, 1)


def dh350():
    m = trimesh.load(F / "dh350_half.stl"); b = m.bounds; m.apply_translation([-b[:, 0].mean(), -b[0, 1], 0])
    def near(c): r = np.hypot(c[:, 0], c[:, 1]); return (c[:, 2] > 44) & (c[:, 2] < 100) & (c[:, 0] > 20) & (r > 35) & (r < 95)
    P, o, A = edge_loops(m, keep=near)[0]
    print(f"DH350  one funnel at the horn skin {A:.1f} cm2, z {P[:,2].min():.0f} to {P[:,2].max():.0f} mm, centre {o[2]:.0f}")
    print(f"       two per 6.5-inch: {2*A:.1f} cm2 = {2*A/132*100:.0f} % of 132 cm2. Quarter wave at 1000 / 1200 Hz: {quarter(1000):.0f} / {quarter(1200):.0f} mm")


def solana():
    m = trimesh.load(F / "solana_quarter.stl"); L = edge_loops(m)
    P, o, A = next(t for t in L if 8 < t[2] < 20 and abs(t[1][0] - t[1][1]) < 1)
    print(f"Solana one hole on the cone side {A:.1f} cm2 = {A/132*100:.0f} % of 132 cm2, on the diagonal. Quarter wave at 1200 Hz: {quarter(1200):.0f} mm")
    T = m.vertices[m.faces] * [-1, -1, 1]; deg = (1, 15, 45, 75, 89)
    for z in (30, 45, 60, 65, 70, 90, 95, 100): print(f"       z {z:3d} mm, wall radius at {deg} degrees: {wall_radius(T, z, deg).tolist()}")
    print("       (at 45 degrees the radius jumps where the ray enters the hole: between 66 and about 101 mm)")


def jmod():
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.occ.importShapes(str(F / "jmod.step")); gmsh.model.occ.synchronize()
    want = ("Throat Adapter", "Right Inner Flare", "Lower Inner Flare", "Lower Outer Flare", "Right Outer Flare"); keep = {}
    for d, t in gmsh.model.getEntities(3):
        n = gmsh.model.getEntityName(d, t).split("/")[-1]
        if n in want and n not in keep: keep[n] = t          # first copy is the assembled one, the rest is the cutting layout
    gmsh.model.occ.remove([(3, t) for d, t in gmsh.model.getEntities(3) if t not in keep.values()], recursive=True); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", 12); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 20); gmsh.model.mesh.generate(2); parts = []
    for t in keep.values():
        V, N, n0 = [], [], 0
        for d, s in gmsh.model.getBoundary([(3, t)], oriented=False):
            nt, nc, _ = gmsh.model.mesh.getNodes(2, s, includeBoundary=True); ix = {a: i + n0 for i, a in enumerate(nt)}
            for e, nn in zip(*gmsh.model.mesh.getElements(2, s)[::2]):
                if e == 2: N += [[ix[a] for a in tri] for tri in np.array(nn).reshape(-1, 3)]
            V.append(np.array(nc).reshape(-1, 3)); n0 += len(nt)
        m = trimesh.Trimesh(np.vstack(V), np.array(N), process=False); m.merge_vertices(digits_vertex=4); parts.append(m)
    gmsh.finalize()
    def solid(p):                                              # parity of crossings along +z
        r = np.zeros(len(p), bool)
        for m in parts:
            k = np.all((p >= m.bounds[0]) & (p <= m.bounds[1]), axis=1); q = p[k]; t = m.triangles; a, b, c = t[:, 0], t[:, 1], t[:, 2]
            n = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(n) > 1e-9; a, b, c, n = a[ok], b[ok], c[ok], n[ok]; x = np.zeros(len(q), int)
            for i in range(0, len(q), 400):
                X = q[i:i+400, 0][:, None] + 1.3e-5; Y = q[i:i+400, 1][:, None] + 2.1e-5
                u = ((b[:, 1] - c[:, 1]) * (X - c[:, 0]) + (c[:, 0] - b[:, 0]) * (Y - c[:, 1])) / n; w = ((c[:, 1] - a[:, 1]) * (X - c[:, 0]) + (a[:, 0] - c[:, 0]) * (Y - c[:, 1])) / n
                x[i:i+400] = ((u >= 0) & (w >= 0) & (1 - u - w >= 0) & (u * a[:, 2] + w * b[:, 2] + (1 - u - w) * c[:, 2] > q[i:i+400, 2][:, None])).sum(1)
            r[np.where(k)[0]] |= x % 2 == 1
        return r
    side = lambda z: 159.8 + .706 / .708 * (z - 169.6); low = lambda z: 112 + .508 / .861 * (z - 189.1); h = 1.5   # the two flat wall planes of his CAD
    G = np.array([(side(z) + .708 * h, -y, z - .706 * h, z, y) for z in np.arange(60, 256, h) for y in np.arange(20, low(z), h)]); g = G[~solid(G[:, :3])]; g = g[(g[:, 3] > 60) & (g[:, 3] < 165)]
    A = len(g) * h * h * np.hypot(1, .706 / .708) / 100
    print(f"JMOD   one entry slot {A:.1f} cm2, z {g[:,3].min():.0f} to {g[:,3].max():.0f} mm, centre {g[:,3].mean():.0f}. Two per 12-inch: {2*A:.0f} cm2 = {2*A/522*100:.0f} % of 522 cm2. Quarter wave at 500 Hz: {quarter(500):.0f} mm")
    G = np.array([(x, -low(z) - .861 * h, z - .508 * h, z) for z in np.arange(150, 256, h) for x in np.arange(100, side(z), h)]); g = G[~solid(G[:, :3])]; V = len(g) * h * h * np.hypot(1, .508 / .861) / 100
    print(f"       one corner vent {V:.1f} cm2, z {g[:,3].min():.0f} to {g[:,3].max():.0f} mm, centre {g[:,3].mean():.0f}. Four: {4*V:.0f} cm2")
    f = lambda box, plug: C / 2 / np.pi * np.sqrt(4 * V * 1e-4 / (box * 1e-3 * plug * 1e-3))
    print(f"       tuning, box 86 l estimated from the CAD, air plug 84 to 56 mm: {f(86, 84):.0f} to {f(86, 56):.0f} Hz. Published: 70")


for job in (dh350, solana, jmod): job()
