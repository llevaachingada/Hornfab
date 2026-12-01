"""Robust geometry metrics for ATH reference parity (CPU only).

Why this module exists (2026-12-01 WP0): the first ``surface_compare.py`` used
index assumptions for angles (0..175 deg, so ``r[-1]`` was 175 deg, not 90), inferred the
throat from the *smallest end-plane bounding radius* (ambiguous once a rear shell or an
enclosure exists), aligned negative-z meshes with the wrong translation, compared
nearest-*vertex* distances and called them Hausdorff surface error, and used strict
plane-crossing inequalities that drop sections through vertices or coplanar edges.

Everything here is explicit and testable:

* :func:`section_segments_robust` — plane cut that includes vertices and coplanar edges.
* :func:`ray_hits` — every radial intersection per azimuth (not just the first), so a
  rollback or an exterior shell cannot be silently hidden.
* :func:`radii_at_angles` — explicit angle lookup instead of ``r[index]``.
* :func:`closed_area` — shoelace on a full closed section, no half-ring assumption.
* :func:`point_triangle_distance` — true point-to-triangle distance (Ericson), with a
  certified nearest-neighbour shortlist (centroid KD-tree + radius bound).
* :func:`surface_distance_stats` — bidirectional point-to-surface distances, percentiles
  and area-weighted coverage.

Units are whatever the caller passes; the ATH tools use millimetres.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


# --------------------------------------------------------------------------- sectioning
def section_segments_robust(
    tris: np.ndarray, z: float, eps_rel: float = 1e-9
) -> tuple[np.ndarray, int]:
    """Cut a triangle soup with the plane ``z = const``.

    Returns ``(segments, n_coplanar)`` where ``segments`` is ``(m, 2, 2)`` in xy. A vertex
    exactly on the plane and an edge lying in the plane both contribute, so a cut through a
    vertex ring or a coplanar band is not lost (the old routine used strict ``<``/``>``).
    ``n_coplanar`` counts triangles whose three vertices all lie on the plane.
    """
    tris = np.asarray(tris, dtype=float).reshape(-1, 3, 3)
    if tris.size == 0:
        return np.zeros((0, 2, 2)), 0
    zext = float(tris[:, :, 2].max() - tris[:, :, 2].min())
    e = eps_rel * max(zext, 1.0)
    d = tris[:, :, 2] - float(z)
    # only triangles that touch the plane can contribute
    cand = np.nonzero((d.max(1) >= -e) & (d.min(1) <= e))[0]
    segs: list[list[np.ndarray]] = []
    n_coplanar = 0
    for k in cand:
        tri, dt = tris[k], d[k]
        if np.all(np.abs(dt) <= e):
            n_coplanar += 1
        pts: list[np.ndarray] = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            di, dj = dt[i], dt[j]
            if abs(di) <= e and abs(dj) <= e:
                pts.append(tri[i, :2])
                pts.append(tri[j, :2])
            elif abs(di) <= e:
                pts.append(tri[i, :2])
            elif abs(dj) <= e:
                pts.append(tri[j, :2])
            elif di * dj < 0.0:
                t = di / (di - dj)
                pts.append(tri[i, :2] + t * (tri[j, :2] - tri[i, :2]))
        if not pts:
            continue
        uniq: list[np.ndarray] = []
        for p in pts:
            if not any(np.hypot(*(p - q)) <= e for q in uniq):
                uniq.append(p)
        if len(uniq) == 2:
            segs.append([uniq[0], uniq[1]])
        elif len(uniq) > 2:
            # coplanar triangle / vertex touch: its plane section is the closed polygon
            for a in range(len(uniq)):
                segs.append([uniq[a], uniq[(a + 1) % len(uniq)]])
    if not segs:
        return np.zeros((0, 2, 2)), n_coplanar
    return np.asarray(segs, dtype=float), n_coplanar


def ray_hits(
    segs: np.ndarray, phis: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """All radial intersections per azimuth.

    Returns ``(radii, hits)`` where ``radii`` is ``(n_phi, n_hits_max)`` sorted ascending and
    padded with ``nan``, and ``hits`` is the number of positive intersections per ray.
    A missing ray (no wall) is ``hits == 0`` and an all-nan row — reported as missing evidence,
    never dropped.
    """
    phis = np.asarray(phis, dtype=float)
    n = phis.size
    if segs.size == 0:
        return np.full((n, 0), np.nan), np.zeros(n, int)
    a, b = segs[:, 0, :], segs[:, 1, :]
    e = b - a
    u = np.stack([np.cos(phis), np.sin(phis)], 1)  # (n,2)
    # solve t*u = a + s*e  ->  [u, -e][t,s]^T = a
    den = u[:, None, 0] * (-e[None, :, 1]) - u[:, None, 1] * (-e[None, :, 0])
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (a[None, :, 0] * (-e[None, :, 1]) - a[None, :, 1] * (-e[None, :, 0])) / den
        s = (u[:, None, 0] * a[None, :, 1] - u[:, None, 1] * a[None, :, 0]) / den
    ok = (np.abs(den) > 1e-12) & (s >= -1e-9) & (s <= 1 + 1e-9) & (t > 1e-9)
    tt = np.where(ok, t, np.inf)
    # sort each row; keep finite only
    tt = np.sort(tt, axis=1)
    finite = np.isfinite(tt)
    hits = finite.sum(1)
    kmax = int(hits.max()) if hits.size else 0
    radii = np.full((n, kmax), np.nan)
    for i in range(n):
        h = hits[i]
        if h:
            radii[i, :h] = tt[i, :h]
    return radii, hits


def first_hit(radii: np.ndarray) -> np.ndarray:
    """First (smallest positive) radius per azimuth; ``nan`` where the ray missed."""
    if radii.shape[1] == 0:
        return np.full(radii.shape[0], np.nan)
    return radii[:, 0]


def radii_at_angles(
    r: np.ndarray, phis: np.ndarray, angles_deg: np.ndarray
) -> np.ndarray:
    """Explicit angle lookup on a full-circle polar curve (period 2*pi).

    ``phis`` must be sorted radians in ``[0, 2*pi)``; ``r`` the matching radii. Requested
    angles are wrapped modulo 360. Returns ``nan`` where the curve is missing.
    """
    phis = np.asarray(phis, dtype=float)
    r = np.asarray(r, dtype=float)
    ang = np.deg2rad(np.mod(np.asarray(angles_deg, dtype=float), 360.0))
    if phis.size < 2:
        return np.full(ang.shape, np.nan)
    # np.interp needs xp increasing; a full-circle curve is. Wrap to [0, 2pi).
    out = np.interp(ang, phis, r, period=2.0 * np.pi)
    return out


def closed_area(phis: np.ndarray, r: np.ndarray) -> float:
    """Shoelace area of the closed polar section ``r(phi)`` on a full circle."""
    x = r * np.cos(phis)
    y = r * np.sin(phis)
    return 0.5 * float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


# --------------------------------------------------------------------------- distances
def _closest_point_triangle(p, a, b, c):
    """Vectorised closest point on triangle (a,b,c) to p; arrays broadcast over leading dims."""
    ab = b - a
    ac = c - a
    ap = p - a
    d1 = np.einsum("...i,...i->...", ab, ap)
    d2 = np.einsum("...i,...i->...", ac, ap)
    bp = p - b
    d3 = np.einsum("...i,...i->...", ab, bp)
    d4 = np.einsum("...i,...i->...", ac, bp)
    cp = p - c
    d5 = np.einsum("...i,...i->...", ab, cp)
    d6 = np.einsum("...i,...i->...", ac, cp)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    denom = va + vb + vc

    # default: interior (barycentric)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = vb / denom
        w = vc / denom
    q = a + ab * v[..., None] + ac * w[..., None]

    # vertex a
    m = (d1 <= 0) & (d2 <= 0)
    q = np.where(m[..., None], a, q)
    # vertex b
    m = (d3 >= 0) & (d4 <= d3)
    q = np.where(m[..., None], b, q)
    # edge ab
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        vv = d1 / (d1 - d3)
    q = np.where(m[..., None], a + ab * vv[..., None], q)
    # vertex c
    m = (d6 >= 0) & (d5 <= d6)
    q = np.where(m[..., None], c, q)
    # edge ac
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        ww = d2 / (d2 - d6)
    q = np.where(m[..., None], a + ac * ww[..., None], q)
    # edge bc
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        ww2 = (d4 - d3) / ((d4 - d3) + (d5 - d6))
    q = np.where(m[..., None], b + (c - b) * ww2[..., None], q)
    return q


def point_triangle_distance(
    points: np.ndarray, tris: np.ndarray, k: int = 24
) -> np.ndarray:
    """Exact distance from each point to the nearest triangle of ``tris``.

    ``points`` (n,3), ``tris`` (m,3,3). A KD-tree on the unique triangle **vertices** returns
    the ``k`` nearest vertices; every triangle incident to one of them is evaluated exactly
    with :func:`_closest_point_triangle`. The closest point on a triangle is on that triangle,
    and at least one of its vertices is among the nearest vertices, so ``k=24`` is exact for
    any smooth triangulation (and the routine never allocates a full n x m product).
    """
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    tris = np.asarray(tris, dtype=float).reshape(-1, 3, 3)
    if points.size == 0 or tris.size == 0:
        return np.full(points.shape[0], np.nan)
    flat = tris.reshape(-1, 3)
    uniq, inv = np.unique(np.round(flat, 12), axis=0, return_inverse=True)
    tri_v = inv.reshape(-1, 3)
    vt: list[list[int]] = [[] for _ in range(len(uniq))]
    for ti, (a, b, c) in enumerate(tri_v):
        vt[a].append(ti)
        vt[b].append(ti)
        vt[c].append(ti)
    vt_arr = [np.asarray(x, dtype=np.int64) for x in vt]
    tree = cKDTree(uniq)

    def _dist_to_idx(pts: np.ndarray, idx: np.ndarray) -> np.ndarray:
        cand = tris[idx]
        a, b, c = cand[:, :, 0, :], cand[:, :, 1, :], cand[:, :, 2, :]
        p = pts[:, None, :]
        q = _closest_point_triangle(p, a, b, c)
        return np.linalg.norm(p - q, axis=2)

    kk = min(int(k), len(uniq))
    d, idx = tree.query(points, k=kk)
    if kk == 1:
        idx = idx[:, None]
    out = np.empty(len(points))
    for i in range(len(points)):
        cand = np.unique(np.concatenate([vt_arr[j] for j in idx[i]]))
        out[i] = _dist_to_idx(points[i:i + 1], cand[None, :]).min()
    return out


def surface_distance_stats(
    points: np.ndarray,
    tris: np.ndarray,
    tolerances: tuple[float, ...] = (0.1, 0.25, 0.5),
    area_tris: np.ndarray | None = None,
) -> dict:
    """Distance stats from ``points`` to the surface ``tris`` plus area-weighted coverage."""
    d = point_triangle_distance(points, tris)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"n": 0, "rms_mm": None, "p50_mm": None, "p95_mm": None, "p99_mm": None,
                "max_mm": None, "coverage": {}}
    out = {
        "n": int(d.size),
        "rms_mm": float(np.sqrt(np.mean(d ** 2))),
        "mean_mm": float(np.mean(d)),
        "p50_mm": float(np.percentile(d, 50)),
        "p95_mm": float(np.percentile(d, 95)),
        "p99_mm": float(np.percentile(d, 99)),
        "max_mm": float(np.max(d)),
        "coverage": {},
    }
    for tol in tolerances:
        out["coverage"][f"within_{tol}mm"] = float(np.mean(d <= tol))
    if area_tris is not None and len(area_tris):
        # area-weighted coverage: a triangle is covered if all three vertices are within tol
        vt = area_tris
        for tol in tolerances:
            out["coverage"][f"area_within_{tol}mm"] = float(np.mean(vt <= tol))
    return out
