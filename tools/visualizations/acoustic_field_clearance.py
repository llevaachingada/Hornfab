"""Conservative 3D near-surface exclusion for the research field viewer."""
import numpy as np
from scipy.spatial import cKDTree


def triangle_distance2(point, tri):
    """Squared distance to each nondegenerate triangle, including edges."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, ac = b-a, c-a
    ap = point-a
    d00 = np.einsum("ij,ij->i", ab, ab)
    d01 = np.einsum("ij,ij->i", ab, ac)
    d11 = np.einsum("ij,ij->i", ac, ac)
    d20 = np.einsum("ij,ij->i", ap, ab)
    d21 = np.einsum("ij,ij->i", ap, ac)
    normal = np.cross(ab, ac)
    denom = np.einsum("ij,ij->i", normal, normal)
    if np.any(denom <= 0):
        raise ValueError("Degenerate triangle in clearance mesh")
    u = (d11*d20-d01*d21)/denom
    v = (d00*d21-d01*d20)/denom
    inside = (u >= 0) & (v >= 0) & (u+v <= 1)
    distance = np.full(len(tri), np.inf)
    distance[inside] = np.einsum("ij,ij->i", ap, normal)[inside]**2/denom[inside]
    for x, y in ((a,b),(b,c),(c,a)):
        edge = y-x
        dx = point-x
        t = np.clip(np.einsum("ij,ij->i",dx,edge)/np.einsum("ij,ij->i",edge,edge),0,1)
        r = dx-t[:,None]*edge
        distance = np.minimum(distance,np.einsum("ij,ij->i",r,r))
    return distance


def clearance_mask(points, vertices, faces, clearance):
    """True when a point is at least clearance from every mesh triangle.
    
    A centroid KD-tree finds all possible close triangles: any point on
    a triangle is no farther from its centroid than its furthest vertex.
    This is a geometry exclusion, not a quadrature-accuracy guarantee.
    """
    if clearance <= 0:
        raise ValueError("Clearance must be positive")
    tri = np.asarray(vertices)[faces]
    cent = tri.mean(axis=1)
    radius = np.linalg.norm(tri-cent[:,None,:],axis=2).max(axis=1)
    tree = cKDTree(cent)
    out = np.ones(len(points),dtype=bool)
    for i, (point, candidates) in enumerate(zip(points, tree.query_ball_point(points, float(radius.max()+clearance)))):
        if not candidates:
            continue
        ids = np.asarray(candidates)
        ids = ids[np.linalg.norm(cent[ids]-point,axis=1) <= radius[ids]+clearance]
        if len(ids) and np.any(triangle_distance2(point,tri[ids]) < clearance**2):
            out[i] = False
    return out
