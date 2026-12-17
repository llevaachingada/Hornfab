"""Section-sweep geometry diagnostics for HornFab section horns (CPU, numpy + matplotlib).

One command answers, with numbers and 1:1 figures, whether a saved section surface
matches its analytic law near the throat, where the H / V / diagonal walls go, what
the transverse area and perimeter do, and whether a curvature spike is an analytic
junction or mesher faceting.

What it measures
----------------
* H / V / diagonal centreline sections ``r(z)`` in mm on a 1:1 grid, mesh vs analytic.
* Transverse area ``A(z)`` and perimeter, with the throat marked, mesh vs analytic.
* Analytic meridian curvature (parametric formula, forward and returned branch) and
  mesh-section curvature (axial-graph formula on a smoothing spline), plus the same
  analytic law decimated to the mesh spacing: dense vs decimated vs mesh is the
  faceting/kink separation.
* Analytic-vs-mesh point distance (exact point-to-triangle), radial signed residual,
  normal-angle error, min-angle and aspect-ratio triangle quality, overall and near
  the curvature peak.
* Max / percentile vertex-to-analytic-surface distance.
* An optional parameter sweep at z = 15 mm (junction power, crown, throat blend,
  diagonal expansion) on the same analytic law.

It works for the frozen section v2 family, the section v3 family, and the rolled-rect
v1/rect meshes.  Use ``--config`` for the analytic surface and provenance; without it
the tool still reports the mesh-only sections, area, perimeter, curvature and quality.

Conventions
-----------
z = 0 at the source/flange plane, +z into the horn, mm; phi = 0 on +x (H), 90 deg on
+y (V), 45 deg on the diagonal.  A quarter mesh is folded by fourfold symmetry for the
full area/perimeter; rays are cast in the quarter only, so an outer shell loop never
masks the first (inner) wall hit.  Mesh files from this repo store metres; ``--units
mm`` reads a millimetre file.

Usage
-----
    .venv\\Scripts\\python.exe tools\\geometry\\section_v3_diagnostics.py MESH \\
        --config CONFIG.yaml --out docs/evidence/.../diag [--z 15] [--no-plots]

No solver, GPU, pyvista or new mesher is used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

LABELS = ("H", "D", "V")
DEFAULT_Z = (5.0, 10.0, 15.0, 20.0, 30.0, 50.0, 75.0, 100.0)


# --------------------------------------------------------------------------- mesh I/O


def read_mesh(path: Path, units: str = "m"):
    """Return (triangles_mm, phys, names, xyz_mm).  Uses the project's numpy msh reader."""
    from hornlab_search.compare.mshio import read_msh
    mesh = read_msh(path)
    scale = 1000.0 if units == "m" else 1.0
    xyz = np.asarray(mesh.xyz, dtype=float)*scale
    tri = np.asarray(mesh.tri, dtype=np.int64)
    return xyz, tri, np.asarray(mesh.phys, dtype=np.int64), dict(mesh.names)


def triangles_xyz(xyz, tri):
    return xyz[tri]


# --------------------------------------------------------------------------- plane sections


def section_segments(tris: np.ndarray, z: float) -> np.ndarray:
    """Plane z=const cut of (n,3,3) triangles -> (m,2,2) xy segments (vectorised)."""
    z = float(z) + 1e-7          # avoid a vertex exactly on the plane
    d = tris[:, :, 2] - z
    hit = (d.max(1) > 0) & (d.min(1) < 0)
    T, D = tris[hit], d[hit]
    if not len(T):
        return np.zeros((0, 2, 2), dtype=float)
    out = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        m = D[:, i]*D[:, j] < 0
        t = (D[m, i]/(D[m, i]-D[m, j]))[:, None]
        out.append((np.nonzero(m)[0], T[m, i, :2] + t*(T[m, j, :2]-T[m, i, :2])))
    pts: dict[int, list[np.ndarray]] = {}
    for idx, p in out:
        for k, q in zip(idx, p):
            pts.setdefault(int(k), []).append(q)
    segs = [v[:2] for v in pts.values() if len(v) >= 2]
    return np.asarray(segs, dtype=float).reshape(-1, 2, 2)


def ray_radii(segs: np.ndarray, phis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """First positive wall hit along each ray from the axis; also the hit count."""
    if segs.size == 0:
        return np.full(phis.shape, np.nan), np.zeros(phis.shape, int)
    a, b = segs[:, 0, :], segs[:, 1, :]
    e = b - a
    u = np.stack([np.cos(phis), np.sin(phis)], 1)
    den = u[:, None, 0]*(-e[None, :, 1]) - u[:, None, 1]*(-e[None, :, 0])
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (a[None, :, 0]*(-e[None, :, 1]) - a[None, :, 1]*(-e[None, :, 0]))/den
        s = (u[:, None, 0]*a[None, :, 1] - u[:, None, 1]*a[None, :, 0])/den
    ok = (np.abs(den) > 1e-12) & (s >= -1e-9) & (s <= 1+1e-9) & (t > 1e-9)
    tt = np.where(ok, t, np.inf)
    r = tt.min(1)
    hits = ok.sum(1)
    r[~np.isfinite(r)] = np.nan
    return r, hits


def section_metrics(rq: np.ndarray, phis_q: np.ndarray) -> dict:
    """Quarter section -> full-circle H/V/diagonal radii, area and perimeter (mm)."""
    r = np.asarray(rq, float)
    if r.size < 3 or not np.isfinite(r).all() or np.any(r <= 0):
        return {"measurable": False}
    x, y = r*np.cos(phis_q), r*np.sin(phis_q)
    dphi = np.diff(phis_q)
    area_q = 0.5*0.5*float(np.sum((r[:-1]**2+r[1:]**2)*dphi))
    per_q = float(np.sum(np.hypot(np.diff(x), np.diff(y))))
    def at(deg):
        return float(np.interp(deg, np.degrees(phis_q), r))
    return {"measurable": True, "r_h_mm": at(0.0), "r_d_mm": at(45.0),
            "r_v_mm": at(90.0), "r_225_mm": at(22.5), "r_675_mm": at(67.5),
            "area_mm2": 4.0*area_q, "perimeter_mm": 4.0*per_q,
            "r_min_mm": float(np.min(r)), "phi_r_min_deg": float(np.degrees(phis_q[int(np.argmin(r))]))}


def mesh_sections(tris, z_values, nq=361):
    """Section stack from the quarter mesh.  Returns phis, r (nz,nq), hits, rows."""
    phis = np.linspace(0.0, 0.5*math.pi, int(nq))
    rows, stack, hits = [], [], []
    for z in z_values:
        segs = section_segments(tris, z)
        r, h = ray_radii(segs, phis)
        rows.append(section_metrics(r, phis))
        stack.append(r)
        hits.append(int(h.max()) if h.size else 0)
    return phis, np.asarray(stack, float), np.asarray(hits, int), rows


# --------------------------------------------------------------------------- analytic


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_analytic(config_path: Path | None, meta_path: Path | None, wall_override: float | None):
    """Load a saved config or a JSON meta and materialize the dense analytic inner grid."""
    info = {"path": None, "kind": None, "shape": None, "driver": None,
            "brief_content_hash": None, "label": None, "relief": None}
    if config_path is not None:
        from hornlab_search.config import load_config
        cfg = load_config(config_path)
        gen, seed, brief = cfg.generator, cfg.seed_params, cfg.brief
        kind = gen["rows"]["type"]
        info.update(path=str(config_path), kind=kind, brief_content_hash=None)
        try:
            from hornlab_search.objective.replay import brief_content_hash
            info["brief_content_hash"] = brief_content_hash(brief)
        except Exception:
            pass
        if kind in ("rolled_family_section_v1", "rolled_family_section_v3"):
            from hornlab_search.design.generators import rolled_family
            from hornlab_search.design.generators import rolled_family_section_v3
            family = (rolled_family if kind.endswith("v1") else rolled_family_section_v3)
            shape, kernel, _parent = family._shape(gen, seed, brief=brief)
            shape = {k: _parent[k] for k in kernel.SHAPE_KEYS}
            info["label"] = ("ES600-drawing section reconstruction with a genuine swept-panel "
                             "mechanism" if kind.endswith("v1") else
                             "section v3: frozen v2 swept panels + diagnosis-backed junction/diagonal")
            info["relief"] = {k: float(v) for k, v in seed.items()
                              if k.startswith("g_") and k[2:] in
                              ("inward_h_mm", "inward_v_mm", "axial_h_mm", "axial_v_mm")
                              and float(v) != 0.0} or None
        elif kind == "rolled_family_rect_v1":
            from hornlab_search.design.generators import rolled_family
            from hornlab_search.design.generators import _rolled_rect_v1 as kernel
            shape, kernel, _parent = rolled_family._shape(gen, seed, brief=brief)
            shape = {k: _parent[k] for k in kernel.SHAPE_KEYS}
            shape.update(pucker_h_mm=0.0, pucker_v_mm=0.0,
                         pucker_start_deg=shape["rect_turn_deg"])
            info["label"] = "rolled-rect v1 base (pucker slots neutralised)"
        else:
            return info, None, None, None
        info.update(shape={k: float(v) for k, v in shape.items()},
                    driver={k: float(v) for k, v in brief["driver"].items()})
    elif meta_path is not None:
        payload = json.loads(Path(meta_path).read_text(encoding="utf-8"))
        info.update(path=str(meta_path), kind=payload.get("kind") or payload.get("construction_label"),
                    shape=payload.get("shape"), driver=payload.get("driver"),
                    label=payload.get("construction_label"))
        if not isinstance(info["shape"], dict) or not isinstance(info["driver"], dict):
            return info, None, None, None
        from hornlab_search.design.generators import _crowe_section_v3 as kernel
        shape = {k: float(v) for k, v in info["shape"].items() if k in kernel.SHAPE_KEYS}
        if "diagonal_expansion_mm" not in shape:
            from hornlab_search.design.generators import _crowe_section_v2 as kernel
            shape = {k: float(v) for k, v in info["shape"].items() if k in kernel.SHAPE_KEYS}
        info["shape"], info["driver"] = shape, {k: float(v) for k, v in info["driver"].items()}
    else:
        return info, None, None, None

    if wall_override is not None and "wall_thickness_mm" in shape:
        shape["wall_thickness_mm"] = float(wall_override)
    dense = dict(shape)
    dense["n_phi"], dense["n_s"] = 129, 2049
    try:
        inner, meta = kernel.make_grid(dense, {"driver": info["driver"]})
    except Exception as exc:                                # a refused law is an answer
        info["error"] = f"{type(exc).__name__}: {exc}"
        return info, None, None, None
    return info, np.asarray(inner, float), kernel, meta


def analytic_curves(inner, z_values):
    """First-crossing r(z) on the H/D/V rows of the analytic (n_phi,n_s,3) grid."""
    n_phi = inner.shape[0]
    rows = (0, n_phi//2, n_phi-1)
    out = {}
    for lab, j in zip(LABELS, rows):
        z = inner[j, :, 2]
        r = np.hypot(inner[j, :, 0], inner[j, :, 1])
        out[lab] = _interp_first(z, r, z_values)
    return out


def _interp_first(z, r, zq):
    z = np.asarray(z, float)
    r = np.asarray(r, float)
    zq = np.asarray(zq, float)
    out = np.full(zq.shape, np.nan)
    for i, zz in enumerate(zq):
        idx = np.nonzero(z >= zz)[0]
        if not idx.size:
            continue
        j = int(idx[0])
        if j == 0:
            out[i] = r[0]
        else:
            t = (zz-z[j-1])/(z[j]-z[j-1])
            out[i] = r[j-1]+t*(r[j]-r[j-1])
    return out


def analytic_area(inner, z_values):
    z_values = np.asarray(z_values, float)
    r = np.hypot(inner[..., 0], inner[..., 1])
    n_phi = inner.shape[0]
    phis = np.linspace(0.0, 0.5*math.pi, n_phi)
    rows = []
    dphi = np.diff(phis)
    for zz in z_values:
        rq = np.asarray([_interp_first(inner[i, :, 2], r[i], [zz])[0] for i in range(n_phi)])
        if not np.isfinite(rq).all():
            rows.append({"measurable": False})
            continue
        area_q = 0.5*0.5*float(np.sum((rq[:-1]**2+rq[1:]**2)*dphi))
        x, y = rq*np.cos(phis), rq*np.sin(phis)
        rows.append({"measurable": True, "area_mm2": 4.0*area_q,
                     "perimeter_mm": 4.0*float(np.sum(np.hypot(np.diff(x), np.diff(y)))),
                     "r_h_mm": float(rq[0]), "r_d_mm": float(rq[n_phi//2]),
                     "r_v_mm": float(rq[-1])})
    return rows


# --------------------------------------------------------------------------- curvature


def parametric_curvature(z, r):
    """|r' z'' - z' r''| / (r'^2 + z'^2)^(3/2) on a sampled planar curve (1/mm)."""
    z = np.asarray(z, float)
    r = np.asarray(r, float)
    if len(z) < 5:
        return np.full(len(z), np.nan)
    z1, r1 = np.gradient(z), np.gradient(r)
    z2, r2 = np.gradient(z1), np.gradient(r1)
    den = np.power(r1*r1+z1*z1, 1.5)
    out = np.abs(r1*z2-z1*r2)/np.where(den > 1e-15, den, np.nan)
    return out


def axial_curvature(z, r):
    """|r''| / (1 + r'^2)^(3/2) for r(z), from a smoothing spline."""
    from scipy.interpolate import UnivariateSpline
    z = np.asarray(z, float)
    r = np.asarray(r, float)
    if len(z) < 8 or np.any(~np.isfinite(r)):
        return None
    spline = UnivariateSpline(z, r, k=3, s=len(z)*(0.05**2))
    r1, r2 = spline.derivative(1)(z), spline.derivative(2)(z)
    k = np.abs(r2)/np.power(1.0+r1*r1, 1.5)
    return {"z": z, "kappa": k, "smoothing_s_mm2": len(z)*(0.05**2)}


def _curve_stats(z, k, mask=None):
    z = np.asarray(z, float)
    k = np.asarray(k, float)
    if mask is not None:
        z, k = z[mask], k[mask]
    if not len(z) or not np.isfinite(k).any():
        return {"measurable": False}
    kk = np.where(np.isfinite(k), k, -np.inf)
    j = int(np.argmax(kk))
    return {"measurable": True, "max_per_mm": float(kk[j]), "z_at_max_mm": float(z[j]),
            "median_per_mm": float(np.nanmedian(k)), "p95_per_mm": float(np.nanpercentile(k, 95))}


def curvature_report(inner, mesh_z, mesh_curves, epw):
    out, plot = {}, {}
    for lab, j in zip(LABELS, (0, inner.shape[0]//2, inner.shape[0]-1)):
        z = inner[j, :, 2]
        r = np.hypot(inner[j, :, 0], inner[j, :, 1])
        fwd = int(np.argmax(z))+1
        dense = parametric_curvature(z[:fwd], r[:fwd])
        ret = parametric_curvature(z[fwd:], r[fwd:])
        dec_z = np.arange(float(z[0]), float(z[fwd-1]), max(epw, 1e-3))
        dec_r = _interp_first(z, r, dec_z)
        dec = axial_curvature(dec_z, dec_r)
        mesh_r = mesh_curves[lab]
        mesh_fit = axial_curvature(mesh_z, mesh_r)
        dense_z = z[:fwd]
        dense_mask = (dense_z >= 0.5) & (dense_z <= dense_z[-1]-0.5)
        dec_mask = (dec_z >= epw) & (dec_z <= dec_z[-1]-epw) if dec else None
        mesh_mask = (mesh_z >= epw) & (mesh_z <= mesh_z[-1]-epw)
        out[lab] = {
            "analytic_dense_forward": _curve_stats(dense_z, dense, dense_mask),
            "analytic_dense_return": _curve_stats(z[fwd:], ret),
            "analytic_at_epw": _curve_stats(dec["z"], dec["kappa"], dec_mask) if dec else
                              {"measurable": False},
            "mesh_smoothed": _curve_stats(mesh_fit["z"], mesh_fit["kappa"], mesh_mask)
                             if mesh_fit else {"measurable": False},
        }
        plot[lab] = {"dense": (z[:fwd], dense),
                     "epw": (dec["z"], dec["kappa"]) if dec else None,
                     "mesh": (mesh_fit["z"], mesh_fit["kappa"]) if mesh_fit else None}
    return out, plot


def _peak_label(curv):
    """Label the mesh peak against the dense and epw-decimated analytic peaks."""
    dense = curv["analytic_dense_forward"]
    dec = curv["analytic_at_epw"]
    mesh = curv["mesh_smoothed"]
    if not (dense.get("measurable") and dec.get("measurable") and mesh.get("measurable")):
        return {"label": "unmeasurable", "basis": None}
    dz = abs(mesh["z_at_max_mm"]-dense["z_at_max_mm"])
    ratio_mesh = mesh["max_per_mm"]/max(dense["max_per_mm"], 1e-12)
    ratio_dec = dec["max_per_mm"]/max(dense["max_per_mm"], 1e-12)
    basis = {"dz_to_analytic_mm": dz, "mesh_over_dense": ratio_mesh,
             "epw_decimated_over_dense": ratio_dec}
    if dz <= 3.0 and 0.5 <= ratio_mesh <= 2.0:
        label = "analytic feature resolved at mesh spacing"
    elif ratio_mesh < 0.3:
        label = "analytic feature not resolved at epw spacing (mesh underestimates)"
    elif ratio_mesh > 2.0 and ratio_dec < 0.7:
        label = "mesh/sampling peak not present in the dense law"
    elif ratio_dec > 0.7:
        label = "same law, sampled/faceted at epw spacing"
    else:
        label = "mixed: peak locations differ; inspect dense vs epw curve"
    return {"label": label, "basis": basis}


# --------------------------------------------------------------------------- exact distance

def _closest_on_triangles(points, tri_pts):
    p = np.broadcast_to(points[:, None, :], tri_pts.shape[:-2]+(3,))
    a, b, c = tri_pts[..., 0, :], tri_pts[..., 1, :], tri_pts[..., 2, :]
    ab, ac, ap = b-a, c-a, p-a
    def dot(u, v):
        return np.einsum("...i,...i->...", u, v)
    d1, d2 = dot(ab, ap), dot(ac, ap)
    bp = p-b
    d3, d4 = dot(ab, bp), dot(ac, bp)
    cp = p-c
    d5, d6 = dot(ab, cp), dot(ac, cp)
    result = np.empty_like(p)
    done = np.zeros(p.shape[:-1], bool)
    def assign(mask, value):
        nonlocal done
        mask = mask & ~done
        if np.any(mask):
            result[mask] = value[mask] if hasattr(value, "shape") else value
            done |= mask
    assign((d1 <= 0.0) & (d2 <= 0.0), a)
    assign((d3 >= 0.0) & (d4 <= d3), b)
    vc = d1*d4-d3*d2
    assign((vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0),
           a+(d1/np.where(d1-d3 == 0.0, 1.0, d1-d3))[..., None]*ab)
    assign((d6 >= 0.0) & (d5 <= d6), c)
    vb = d5*d2-d1*d6
    assign((vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0),
           a+(d2/np.where(d2-d6 == 0.0, 1.0, d2-d6))[..., None]*ac)
    va = d3*d6-d5*d4
    den = (d4-d3)+(d5-d6)
    assign((va <= 0.0) & ((d4-d3) >= 0.0) & ((d5-d6) >= 0.0),
           b+(np.where(den == 0.0, 0.0, (d4-d3)/np.where(den == 0.0, 1.0, den)))[..., None]*(c-b))
    rem = ~done
    if np.any(rem):
        total = va+vb+vc
        total = np.where(total == 0.0, 1.0, total)
        result[rem] = (a+(vb/total)[..., None]*ab+(vc/total)[..., None]*ac)[rem]
    return np.linalg.norm(result-p, axis=-1), result


def triangulate_grid(grid):
    grid = np.asarray(grid, float)
    n_phi, n_s, _ = grid.shape
    pts = grid.reshape(-1, 3)
    idx = np.arange(n_phi*n_s).reshape(n_phi, n_s)
    t1 = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 3)
    t2 = np.stack([idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 3)
    return pts[np.vstack([t1, t2])]


def point_to_surface(points, triangles, k=16):
    from scipy.spatial import cKDTree
    points = np.asarray(points, float)
    tri = np.asarray(triangles, float)
    if not len(points) or not len(tri):
        return {"distance_mm": np.zeros(0), "closest_mm": np.zeros((0, 3)),
                "triangle_index": np.zeros(0, int)}
    centroids = tri.mean(axis=1)
    k = int(min(max(1, k), len(tri)))
    _d, cand = cKDTree(centroids).query(points, k=k)
    cand = np.atleast_2d(cand)
    ctri = tri[cand]
    dist, closest = _closest_on_triangles(points, ctri)
    best = np.argmin(dist, axis=1)
    rows = np.arange(len(points))
    return {"distance_mm": dist[rows, best], "closest_mm": closest[rows, best],
            "triangle_index": cand[rows, best]}


def quality(tri_pts):
    """min angle (deg) and aspect = longest/shortest edge, per triangle."""
    a, b, c = tri_pts[:, 0], tri_pts[:, 1], tri_pts[:, 2]
    la = np.linalg.norm(b-c, axis=1)
    lb = np.linalg.norm(c-a, axis=1)
    lc = np.linalg.norm(a-b, axis=1)
    edges = np.stack([la, lb, lc], 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cosA = (lb*lb+lc*lc-la*la)/(2*lb*lc)
        cosB = (lc*lc+la*la-lb*lb)/(2*lc*la)
        cosC = (la*la+lb*lb-lc*lc)/(2*la*lb)
    ang = np.degrees(np.arccos(np.clip(np.stack([cosA, cosB, cosC], 1), -1.0, 1.0)))
    aspect = edges.max(1)/np.where(edges.min(1) > 0, edges.min(1), np.nan)
    return {"min_angle_deg": ang.min(1), "aspect": aspect}


def _stats(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return {"measurable": False}
    return {"n": int(len(x)), "min": float(x.min()), "p05": float(np.percentile(x, 5)),
            "median": float(np.median(x)), "p95": float(np.percentile(x, 95)),
            "max": float(x.max())}


def deviation_report(xyz, tri, phys, inner_dense, shape, brief):
    """Point/normal error and triangle quality against the analytic inner surface."""
    if inner_dense is None:
        return {"status": "unmeasurable (no analytic shape/config)"}, {"status": "unmeasurable"}
    dense_tri = triangulate_grid(inner_dense)
    surf = point_to_surface(xyz, dense_tri, k=16)
    wall = phys != 2
    wall_vertex = np.zeros(len(xyz), bool)
    for j in range(3):
        np.add.at(wall_vertex, tri[wall, j], 1)
    wall_thickness = float(shape.get("wall_thickness_mm", 3.0))
    strict = 0.15*wall_thickness
    near = 0.5*wall_thickness
    inner_mask = (surf["distance_mm"] < strict) & wall_vertex
    near_mask = (surf["distance_mm"] < near) & wall_vertex
    n_inner = int(inner_mask.sum())
    if n_inner < 10:
        return {"status": "unmeasurable (inner-sheet classification found too few vertices)",
                "wall_thickness_mm": wall_thickness}, {"status": "unmeasurable"}
    d = surf["distance_mm"][inner_mask]
    closest = surf["closest_mm"][inner_mask]
    pts = xyz[inner_mask]
    rho = np.hypot(pts[:, 0], pts[:, 1])
    radial = np.stack([pts[:, 0]/np.where(rho > 0, rho, 1.0),
                       pts[:, 1]/np.where(rho > 0, rho, 1.0), np.zeros(len(pts))], 1)
    signed = np.einsum("ij,ij->i", pts-closest, radial)
    # Per-triangle normal error at the triangle centroid: robust to vertex averaging.
    inner_tri_mask = inner_mask[tri].all(1)
    tri_xyz = triangles_xyz(xyz, tri)
    tri_cent = tri_xyz[inner_tri_mask].mean(axis=1)
    tri_surf = point_to_surface(tri_cent, dense_tri, k=16)
    fn_mesh = np.cross(tri_xyz[inner_tri_mask, 1]-tri_xyz[inner_tri_mask, 0],
                       tri_xyz[inner_tri_mask, 2]-tri_xyz[inner_tri_mask, 0])
    fn_mesh = fn_mesh/np.where(np.linalg.norm(fn_mesh, axis=1)[:, None] > 0,
                               np.linalg.norm(fn_mesh, axis=1)[:, None], 1.0)
    ti = tri_surf["triangle_index"]
    fn_an = np.cross(dense_tri[ti, 1]-dense_tri[ti, 0], dense_tri[ti, 2]-dense_tri[ti, 0])
    fn_an = fn_an/np.where(np.linalg.norm(fn_an, axis=1)[:, None] > 0,
                           np.linalg.norm(fn_an, axis=1)[:, None], 1.0)
    cosang = np.abs(np.einsum("ij,ij->i", fn_mesh, fn_an))
    ang = np.degrees(np.arccos(np.clip(cosang, 0.0, 1.0)))
    dev = {"status": "measured",
           "classification": f"wall vertices with distance < 0.15*wall_thickness = {strict:.3f} mm; "
                             f"the near set (< 0.5*wall) is reported separately",
           "wall_thickness_mm": wall_thickness, "n_inner_vertices": n_inner,
           "n_near_vertices": int(near_mask.sum()),
           "point_mm": _stats(d),
           "near_point_mm": _stats(surf["distance_mm"][near_mask]),
           "signed_radial_bias_mm": float(np.median(signed)),
           "signed_radial_abs_p95_mm": float(np.percentile(np.abs(signed), 95)),
           "normal_deg": _stats(ang), "n_inner_triangles": int(inner_tri_mask.sum())}
    dev["point_mm"]["z_at_max_mm"] = float(pts[int(np.argmax(d)), 2])
    dev["normal_deg"]["z_at_max_mm"] = float(tri_cent[int(np.argmax(ang)), 2])
    # triangle quality
    q_inner = quality(tri_xyz[inner_tri_mask])
    q_all = quality(tri_xyz[wall])
    q = {"inner": {"n_triangles": int(inner_tri_mask.sum()),
                   "min_angle_deg": _stats(q_inner["min_angle_deg"]),
                   "aspect": _stats(q_inner["aspect"])},
         "all_wall": {"n_triangles": int(wall.sum()),
                      "min_angle_deg": _stats(q_all["min_angle_deg"]),
                      "aspect": _stats(q_all["aspect"])},
         "definitions": {"min_angle_deg": "smallest interior angle",
                         "aspect": "longest edge / shortest edge"}}
    return dev, q


# --------------------------------------------------------------------------- plots


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def plot_meridians(out, mesh_z, mesh_curves, ana_z, ana_curves, z15):
    plt = _plt()
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.2))
    for ax, lab in zip(axs, LABELS):
        if ana_curves is not None and lab in ana_curves:
            ax.plot(ana_z, ana_curves[lab], "k-", lw=1.4, label="analytic")
        ax.plot(mesh_z, mesh_curves[lab], "C3.", ms=1.6, label="mesh")
        ax.axvline(0.0, color="0.4", lw=0.8, ls="--", label="throat")
        if z15 is not None:
            ax.axvline(z15, color="C0", lw=0.8, ls=":", label="z=15 mm")
        ax.set_title(f"{lab} centreline")
        ax.set_xlabel("z (mm)")
        ax.set_ylabel("r (mm)")
        ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7)
    fig.suptitle("section centreline sections, mesh vs analytic (1:1)")
    fig.tight_layout()
    fig.savefig(out/"meridians.png", dpi=130)
    plt.close(fig)


def plot_sections(out, tris, z_list, inner_dense, title):
    plt = _plt()
    n = len(z_list)
    ncol = min(4, max(1, n))
    nrow = int(math.ceil(n/ncol))
    fig, axs = plt.subplots(nrow, ncol, figsize=(3.2*ncol, 3.2*nrow), squeeze=False)
    phis = np.linspace(0.0, 0.5*math.pi, 361)
    for ax, z in zip(axs.ravel(), z_list):
        segs = section_segments(tris, z)
        r, _h = ray_radii(segs, phis)
        if np.isfinite(r).all():
            ax.plot(r*np.cos(phis), r*np.sin(phis), "C3-", lw=1.2, label="mesh")
        if inner_dense is not None:
            rq = []
            for i in range(inner_dense.shape[0]):
                rq.append(_interp_first(inner_dense[i, :, 2],
                                        np.hypot(inner_dense[i, :, 0], inner_dense[i, :, 1]),
                                        [z])[0])
            rq = np.asarray(rq, float)
            if np.isfinite(rq).all():
                phis_dense = np.linspace(0.0, 0.5*math.pi, len(rq))
                rqi = np.interp(phis, phis_dense, rq)
                ax.plot(rqi*np.cos(phis), rqi*np.sin(phis), "k--", lw=1.0, label="analytic")
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"z={z:g} mm", fontsize=8)
        ax.grid(alpha=0.25)
        ax.set_xlabel("x (mm)", fontsize=7)
        ax.set_ylabel("y (mm)", fontsize=7)
    for ax in axs.ravel()[n:]:
        ax.axis("off")
    axs.ravel()[0].legend(fontsize=7)
    fig.suptitle(f"quarter cross-sections, mesh vs analytic (1:1); {title}")
    fig.tight_layout()
    fig.savefig(out/"sections.png", dpi=130)
    plt.close(fig)


def plot_area(out, mesh_z, mesh_rows, ana_z, ana_rows, throat, zmax):
    plt = _plt()
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.2))
    ma = [r.get("area_mm2", np.nan) if r.get("measurable") else np.nan for r in mesh_rows]
    mp = [r.get("perimeter_mm", np.nan) if r.get("measurable") else np.nan for r in mesh_rows]
    aa = [r.get("area_mm2", np.nan) if r.get("measurable") else np.nan for r in ana_rows] if ana_rows else None
    ap = [r.get("perimeter_mm", np.nan) if r.get("measurable") else np.nan for r in ana_rows] if ana_rows else None
    axs[0].plot(mesh_z, ma, "C3.", ms=2, label="mesh")
    if aa is not None:
        axs[0].plot(ana_z, aa, "k-", lw=1.2, label="analytic")
    axs[0].axvline(throat, color="0.4", ls="--", lw=0.8, label="throat z=0")
    axs[0].axvline(zmax, color="C0", ls=":", lw=0.8, label="forward extremum")
    axs[0].set_xlabel("z (mm)"); axs[0].set_ylabel("A (mm$^2$)")
    axs[0].set_title("transverse area"); axs[0].legend(fontsize=7); axs[0].grid(alpha=0.25)
    axs[1].plot(mesh_z, mp, "C3.", ms=2, label="mesh")
    if ap is not None:
        axs[1].plot(ana_z, ap, "k-", lw=1.2, label="analytic")
    axs[1].axvline(throat, color="0.4", ls="--", lw=0.8)
    axs[1].axvline(zmax, color="C0", ls=":", lw=0.8)
    axs[1].set_xlabel("z (mm)"); axs[1].set_ylabel("perimeter (mm)")
    axs[1].set_title("transverse perimeter"); axs[1].legend(fontsize=7); axs[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out/"area_perimeter.png", dpi=130)
    plt.close(fig)


def plot_curvature(out, curv, curves):
    plt = _plt()
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.4))
    for ax, lab in zip(axs, LABELS):
        c = curves[lab]
        if c["dense"] is not None:
            ax.plot(c["dense"][0], c["dense"][1], "k-", lw=1.1, label="analytic dense")
        if c["epw"] is not None:
            ax.plot(c["epw"][0], c["epw"][1], "C0-", lw=1.2, label="analytic @ epw")
        if c["mesh"] is not None:
            ax.plot(c["mesh"][0], c["mesh"][1], "C3-", lw=1.3, label="mesh smoothed")
        d = curv[lab]["analytic_dense_forward"]
        if d.get("measurable"):
            ax.axvline(d["z_at_max_mm"], color="k", lw=0.7, ls="--", alpha=0.6)
            ax.plot(d["z_at_max_mm"], d["max_per_mm"], "k*", ms=8, label="analytic peak")
        ax.set_title(lab)
        ax.set_xlabel("z (mm)")
        ax.set_ylabel("|kappa| (1/mm)")
        ax.grid(alpha=0.25)
        ax.set_yscale("symlog", linthresh=1e-4)
        ax.legend(fontsize=6)
    fig.suptitle("meridian curvature: dense analytic vs epw-decimated vs mesh")
    fig.tight_layout()
    fig.savefig(out/"curvature.png", dpi=130)
    plt.close(fig)


def plot_quality(out, dev, quality_stats):
    plt = _plt()
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
    keys = ("min", "p05", "median", "p95", "max")
    for ax, (name, stats) in zip(axs, (("min angle (deg)", quality_stats["inner"]["min_angle_deg"]),
                                       ("aspect (longest/shortest)", quality_stats["inner"]["aspect"]))):
        vals = [stats.get(k, np.nan) for k in keys]
        ax.bar(range(len(keys)), vals, color="C0")
        ax.set_xticks(range(len(keys)), keys)
        ax.set_title(name)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("inner triangle quality percentiles")
    fig.text(0.5, 0.01,
             f"point p95 {dev.get('point_mm', {}).get('p95', float('nan')):.3f} mm, "
             f"max {dev.get('point_mm', {}).get('max', float('nan')):.3f} mm; "
             f"normal p95 {dev.get('normal_deg', {}).get('p95', float('nan')):.2f} deg",
             ha="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(out/"quality.png", dpi=130)
    plt.close(fig)


# --------------------------------------------------------------------------- sweep at z=15


def sweep15(inner, kernel, shape, driver, z=15.0):
    """Analytic z=15 sensitivity to junction, crown, blend and diagonal (same base law)."""
    if shape is None or driver is None or not hasattr(kernel, "_evaluate"):
        return {"status": "unavailable"}
    base = dict(shape)
    def diag(shape_try):
        try:
            sw = kernel._sweep(shape_try, driver)
            s = np.linspace(0.0, 1.0, 40001)
            pts = kernel._evaluate(shape_try, driver, s, np.array([math.pi/4]), sw)[0]
            zz, rr = pts[:, 2], np.hypot(pts[:, 0], pts[:, 1])
            j = int(np.argmax(zz >= z))
            if j == 0:
                return float("nan")
            t = (z-zz[j-1])/(zz[j]-zz[j-1])
            return float(rr[j-1]+t*(rr[j]-rr[j-1]))
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}"
    out = {"z_mm": z, "junction_power": {}, "crown_mm": {}, "throat_blend_mm": {}}
    for p in (16.0, 24.0, 32.0, 48.0):
        out["junction_power"][str(p)] = diag({**base, "junction_power": p})
    crown_max = 0.2*float(shape["height_mm"])
    for c in (0.0, 10.0, 20.0, 40.0):
        out["crown_mm"][str(c)] = diag({**base, "crown_mm": c}) if c < crown_max else "outside kernel cap"
    for b in (10.0, 15.0, 20.0, 30.0):
        out["throat_blend_mm"][str(b)] = diag({**base, "throat_blend_mm": b})
    if "diagonal_expansion_mm" in base:
        out["diagonal_expansion_mm"] = {str(a): diag({**base, "diagonal_expansion_mm": a})
                                        for a in (0.0, 2.0, 4.0, 6.0, 8.0)}
    return out


# --------------------------------------------------------------------------- main


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mesh", type=Path)
    ap.add_argument("--config", type=Path, default=None, help="saved HornFab YAML config")
    ap.add_argument("--meta", type=Path, default=None, help="JSON with shape and driver")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--units", choices=("m", "mm"), default="m")
    ap.add_argument("--z", type=float, nargs="*", default=None,
                    help="extra section stations (mm); default 5..100 plus fractions of zmax")
    ap.add_argument("--z15", type=float, default=15.0)
    ap.add_argument("--epw", type=float, default=6.0)
    ap.add_argument("--wall-mm", type=float, default=None)
    ap.add_argument("--nq", type=int, default=361)
    ap.add_argument("--n-z", type=int, default=241)
    ap.add_argument("--title", default=None)
    ap.add_argument("--no-plots", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    xyz, tri, phys, names = read_mesh(a.mesh, a.units)
    tris = triangles_xyz(xyz, tri)
    info, inner_dense, kernel, kernel_meta = load_analytic(a.config, a.meta, a.wall_mm)
    shape, driver = info.get("shape"), info.get("driver")

    # z extent: analytic forward maximum if known, else the mesh V-radius peak
    z_all = float(np.max(tris[..., 2]))
    if inner_dense is not None:
        zmax = float(np.max(inner_dense[..., 2]))
    else:
        zmax = z_all
    z_grid = np.linspace(1e-3, max(zmax-1e-3, 2e-3), int(a.n_z))
    phis, rstack, hits, rows = mesh_sections(tris, z_grid, nq=a.nq)
    good = np.asarray([r.get("measurable", False) for r in rows])
    if inner_dense is None and good.any():
        vv = np.asarray([r.get("r_v_mm", np.nan) if r.get("measurable") else np.nan for r in rows])
        if np.isfinite(vv).any():
            zmax = float(z_grid[int(np.nanargmax(vv))])
            z_grid = np.linspace(1e-3, max(zmax-1e-3, 2e-3), int(a.n_z))
            phis, rstack, hits, rows = mesh_sections(tris, z_grid, nq=a.nq)
            good = np.asarray([r.get("measurable", False) for r in rows])
    mesh_z = z_grid[good]
    mesh_rows = [r for r in rows if r.get("measurable")]
    mesh_curves = {lab: np.asarray([r.get(f"r_{k}_mm", np.nan) for r in mesh_rows])
                   for lab, k in zip(LABELS, ("h", "d", "v"))}

    ana_rows = analytic_area(inner_dense, mesh_z) if inner_dense is not None else None
    ana_curves = None
    if inner_dense is not None:
        ana_curves = analytic_curves(inner_dense, mesh_z)
        # the analytic z grid is the same as the mesh grid for direct overlay
    curv = curv_plot = None
    if inner_dense is not None:
        curv, curv_plot = curvature_report(inner_dense, mesh_z, mesh_curves, a.epw)
    dev, quality_stats = deviation_report(xyz, tri, phys, inner_dense,
                                          shape or {}, {}) if inner_dense is not None else (
        {"status": "unmeasurable (no analytic shape/config)"}, {"status": "unmeasurable"})

    # z=15 comparison
    z15 = float(a.z15)
    def at(rows_, z):
        if rows_ is None:
            return None
        zz = np.asarray(mesh_z, float)
        vals = {}
        for key in ("area_mm2", "perimeter_mm", "r_h_mm", "r_d_mm", "r_v_mm"):
            arr = np.asarray([r.get(key, np.nan) if r.get("measurable") else np.nan
                              for r in rows_], float)
            vals[key] = float(np.interp(z, zz, arr)) if np.isfinite(arr).any() else None
        return vals
    z15_mesh = at(mesh_rows, z15)
    z15_ana = at(ana_rows, z15) if ana_rows is not None else None
    curvature_z15 = {}
    if curv_plot is not None:
        for lab in LABELS:
            d = curv_plot[lab]["dense"]
            m = curv_plot[lab]["mesh"]
            curvature_z15[lab] = {
                "analytic_dense_per_mm": (float(np.interp(z15, d[0], d[1]))
                                          if d is not None and d[0][0] <= z15 <= d[0][-1] else None),
                "mesh_smoothed_per_mm": (float(np.interp(z15, m[0], m[1]))
                                         if m is not None and m[0][0] <= z15 <= m[0][-1] else None)}

    # area summary
    def area_summary(rows_, zz):
        if not rows_:
            return {"measurable": False}
        aa = np.asarray([r.get("area_mm2", np.nan) if r.get("measurable") else np.nan
                         for r in rows_], float)
        pa = np.asarray([r.get("perimeter_mm", np.nan) if r.get("measurable") else np.nan
                         for r in rows_], float)
        a0 = aa[0] if np.isfinite(aa[0]) else None
        d = np.diff(aa)
        return {"measurable": bool(np.isfinite(aa).any()),
                "area_start_mm2": float(aa[0]) if np.isfinite(aa[0]) else None,
                "area_max_mm2": float(np.nanmax(aa)),
                "area_ratio_max": float(np.nanmax(aa)/a0) if a0 else None,
                "area_ratio_at_forward_extremum": float(aa[-1]/a0) if a0 else None,
                "perimeter_max_mm": float(np.nanmax(pa)),
                "monotone_forward": bool(np.all(d >= -1e-9*np.nanmax(aa)))}
    area_mesh = area_summary(mesh_rows, mesh_z)
    area_ana = area_summary(ana_rows, mesh_z) if ana_rows else {"measurable": False}

    # sweep
    sw = sweep15(inner_dense, kernel, shape, driver, z=z15) if shape and driver else {"status": "unavailable"}

    # section stations for the figure
    z_list = a.z if a.z else list(DEFAULT_Z)
    z_list = [z for z in z_list if 0.5 < z < zmax-0.5]
    for frac in (0.65, 0.85):
        z_list.append(float(frac*zmax))
    z_list = sorted({round(float(z), 6) for z in z_list})

    payload = {
        "tool": "section_v3_diagnostics",
        "mesh": {"path": str(a.mesh), "sha256": _sha256(a.mesh), "units_in": a.units,
                 "n_vertices": int(len(xyz)), "n_triangles": int(len(tri)),
                 "physical_names": names,
                 "tag_counts": {str(int(k)): int((phys == k).sum()) for k in np.unique(phys)}},
        "analytic": info,
        "section": {"n_phi_quarter": int(a.nq), "z_min_mm": float(mesh_z[0]) if len(mesh_z) else None,
                    "forward_extremum_mm": float(zmax),
                    "n_measurable_stations": int(good.sum()),
                    "max_ray_hits": int(hits.max()) if hits.size else 0,
                    "non_star_stations": int(np.sum(~good))},
        "z15": {"z_mm": z15, "analytic": z15_ana, "mesh": z15_mesh},
        "curvature_at_z15": curvature_z15,
        "area": {"analytic": area_ana, "mesh": area_mesh},
        "curvature": curv if curv is not None else {"status": "unmeasurable"},
        "deviation": dev,
        "quality": quality_stats,
        "sweep_z15": sw,
        "figures": [],
        "notes": [
            "Analytic overlay is the section/rect kernel law on the saved shape, without the "
            "rolled-family relief overlay; nonzero relief is reported in analytic.relief.",
            "The diagonal at z=15 is the swept-panel corner exposed through the throat blend; "
            "junction_power is a small corner-rounding effect and crown is ~0 at that station. "
            "This is geometry diagnosis, not an acoustic causal label.",
            "Mesh curvature is a smoothing-spline estimate (0.05 mm regularization); the raw "
            "triangle-sampled curvature is not claimed as truth.",
            "Area_max / ratios are taken over the measurable section stations only; the mouth "
            "is a slanted/returned surface, not one constant-z plane.",
        ],
    }
    if curv is not None:
        payload["curvature_label"] = {lab: _peak_label(curv[lab]) for lab in LABELS}

    if not a.no_plots:
        plot_meridians(out, mesh_z, mesh_curves,
                       mesh_z, ana_curves, z15 if mesh_z[0] < z15 < zmax else None)
        plot_sections(out, tris, z_list, inner_dense, a.title or a.mesh.stem)
        plot_area(out, mesh_z, mesh_rows, mesh_z if ana_rows else None, ana_rows, 0.0, zmax)
        if curv is not None:
            plot_curvature(out, curv, curv_plot)
        if quality_stats.get("inner", {}).get("min_angle_deg"):
            plot_quality(out, dev, quality_stats)
        payload["figures"] = [str(out/name) for name in
                              ("meridians.png", "sections.png", "area_perimeter.png",
                               "curvature.png", "quality.png")
                              if (out/name).is_file()]

    (out/"summary.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")

    # console table
    print(f"mesh: {a.mesh}  ({len(xyz)} vertices, {len(tri)} triangles, units_in={a.units})")
    print(f"analytic: {info.get('kind')}  shape={shape}")
    print(f"forward extremum: {zmax:.3f} mm; stations measured {int(good.sum())}/{len(z_grid)}; "
          f"max ray hits {payload['section']['max_ray_hits']}")
    if z15_ana:
        print(f"z={z15:g} analytic: H={z15_ana['r_h_mm']:.3f} V={z15_ana['r_v_mm']:.3f} "
              f"D={z15_ana['r_d_mm']:.3f} A={z15_ana['area_mm2']:.1f} P={z15_ana['perimeter_mm']:.2f}")
    if z15_mesh:
        print(f"z={z15:g} mesh    : H={z15_mesh['r_h_mm']:.3f} V={z15_mesh['r_v_mm']:.3f} "
              f"D={z15_mesh['r_d_mm']:.3f} A={z15_mesh['area_mm2']:.1f} P={z15_mesh['perimeter_mm']:.2f}")
    if curvature_z15:
        print("z=15 curvature (1/mm, dense analytic / mesh smoothed): " +
              "  ".join(f"{lab} {v['analytic_dense_per_mm']:.4g}/{v['mesh_smoothed_per_mm']:.4g}"
                        for lab, v in curvature_z15.items()
                        if v['analytic_dense_per_mm'] is not None
                        and v['mesh_smoothed_per_mm'] is not None))
    if sw.get("junction_power"):
        print("z=15 diagonal sweeps (mm):")
        for key, block in (("junction_power", sw["junction_power"]),
                           ("crown_mm", sw["crown_mm"]),
                           ("throat_blend_mm", sw["throat_blend_mm"]),
                           ("diagonal_expansion_mm", sw.get("diagonal_expansion_mm", {}))):
            print(f"  {key:22s} " + "  ".join(f"{k}: {v:.3f}" if isinstance(v, float) else f"{k}: {v}"
                                                for k, v in block.items()))
    if dev.get("status") == "measured":
        p = dev["point_mm"]
        n = dev["normal_deg"]
        print(f"inner vertices {dev['n_inner_vertices']}: point p50/p95/max "
              f"{p['median']:.3f}/{p['p95']:.3f}/{p['max']:.3f} mm; normal p95/max "
              f"{n['p95']:.2f}/{n['max']:.2f} deg; signed radial bias {dev['signed_radial_bias_mm']:+.3f} mm")
        q = quality_stats["inner"]
        print(f"inner triangles {q['n_triangles']}: min angle min/p05 {q['min_angle_deg']['min']:.2f}/"
              f"{q['min_angle_deg']['p05']:.2f} deg; aspect p95/max {q['aspect']['p95']:.2f}/{q['aspect']['max']:.2f}")
    for lab in LABELS:
        if curv is not None:
            s = curv[lab]
            print(f"curvature {lab}: dense max {s['analytic_dense_forward'].get('max_per_mm', float('nan')):.3g} "
                  f"@ {s['analytic_dense_forward'].get('z_at_max_mm', float('nan')):.1f}; mesh max "
                  f"{s['mesh_smoothed'].get('max_per_mm', float('nan')):.3g} @ "
                  f"{s['mesh_smoothed'].get('z_at_max_mm', float('nan')):.1f}; "
                  f"{payload.get('curvature_label', {}).get(lab, {}).get('label', '')}")
    print(f"wrote {out/'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
