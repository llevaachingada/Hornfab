"""Prototype (CPU, read-only): cut a library cabinet mesh to its x >= 0 half for a yz half model.

Result 2026-12-11 with a 4 mm snap: 12in 4709 of 9306 nodes, 10in 4733 of 9345; minimum triangle
quality 0.44; area error < 0.001 %; every free edge on x = 0; no non-manifold edge.
Not yet used in any solve.
"""
import numpy as np


def halve(points, tris, tags, snap_m=0.004):
    """Snap near-plane nodes to x = 0, split triangles that still cross, keep x >= 0."""
    p = np.array(points, float)
    p[np.abs(p[:, 0]) < snap_m, 0] = 0.0
    out, cache, new_tris, new_tags = list(map(tuple, p)), {}, [], []

    def cut(i, j):
        key = (min(i, j), max(i, j))
        if key not in cache:
            a, b = p[i], p[j]
            q = a + a[0] / (a[0] - b[0]) * (b - a)
            q[0] = 0.0
            cache[key] = len(out)
            out.append(tuple(q))
        return cache[key]

    for tri, tag in zip(tris, tags):
        x = p[tri, 0]
        if (x <= 0).all():
            continue
        if (x >= 0).all():
            new_tris.append(tuple(tri))
            new_tags.append(tag)
            continue
        poly = []
        for k in range(3):
            i, j = tri[k], tri[(k + 1) % 3]
            if p[i, 0] >= 0:
                poly.append(i)
            if p[i, 0] * p[j, 0] < 0:
                poly.append(cut(i, j))
        for k in range(1, len(poly) - 1):
            new_tris.append((poly[0], poly[k], poly[k + 1]))
            new_tags.append(tag)

    nodes, faces = np.array(out), np.array(new_tris)
    used = np.unique(faces)
    index = -np.ones(len(nodes), int)
    index[used] = np.arange(len(used))
    return nodes[used], index[faces], np.array(new_tags)
