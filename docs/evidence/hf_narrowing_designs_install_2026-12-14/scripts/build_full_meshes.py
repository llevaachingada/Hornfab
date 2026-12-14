"""Build full-4-quadrant CPU research surfaces for the four installation candidates.

- ddef6e303c05 and 4f9521493af3: stored quarter meshes from their original 36 mm runs, uniformly
  scaled by 12.7/18 (acoustic-similarity size, incl. wall thickness) and mirrored in x/y.
- X04_kv3: Claude's 1-inch Crowe-X quarter mesh (our saved shape_check copy), mirrored in x/y.
- 7432736f593c: stored full horn mesh used by the installed 12-inch case, copied as-is.

No solver, no generator/source edits. Outputs are derived research meshes in our own evidence dir.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import meshio
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "meshes"
OUT.mkdir(parents=True, exist_ok=True)

SRC = {
    "ddef_1in": (ROOT / "runs/20261209T230747Z-screen-cc188d/designs/ddef6e303c05/mesh.msh", 12.7 / 18.0, True),
    "4f95_1in": (ROOT / "runs/20261201T024417Z-screen-89002b/designs/4f9521493af3/mesh.msh", 12.7 / 18.0, True),
    "crowex_x04_1in": (ROOT / "docs/evidence/hf_narrowing_candidate_designs_2026-12-14/meshes/X04_kv3/mesh.msh", 1.0, True),
    "crowex_x04_1in_quarter": (ROOT / "docs/evidence/hf_narrowing_candidate_designs_2026-12-14/meshes/X04_kv3/mesh.msh", 1.0, False),
    "7432_36": (ROOT / "system_runs/campaign_home_2026-12-11_epw8/horns/7432736f593c_7432736f593c/mesh.msh", 1.0, False),
}


def read_mesh(path: Path):
    m = meshio.read(str(path))
    pts = np.asarray(m.points, float)
    blocks = []
    for c in m.cells:
        if c.type == "triangle":
            tri = np.asarray(c.data, np.int64)
            tag = None
            for a in m.cell_data.get("gmsh:physical", []):
                if len(a) >= len(tri):
                    tag = np.asarray(a, np.int64)
                    break
            blocks.append((tri, tag))
    return pts, blocks


def mirror_full(pts, tris, tags):
    # Four sign copies of the quarter surface; reflect triangle orientation on odd reflections.
    P = []; T = []; G = []
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            off = len(P) * 0  # placeholder, compute below
            q = pts.copy()
            q[:, 0] *= sx
            q[:, 1] *= sy
            P.append(q)
    P = np.vstack(P)
    n = len(pts)
    T_all = []; G_all = []
    for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        tri = tris + j * n
        if sx * sy < 0:
            tri = tri[:, [0, 2, 1]]
        T_all.append(tri)
        if tags is not None:
            G_all.append(tags)
    out = np.vstack(T_all)
    gout = np.concatenate(G_all) if G_all else None
    return P, out, gout


def write_mesh(path: Path, pts_m, tri, tags):
    cells = [("triangle", tri)]
    cd = {"gmsh:physical": [tags], "gmsh:geometrical": [tags]} if tags is not None else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    meshio.write(path, meshio.Mesh(pts_m, cells, cell_data=cd), file_format="gmsh22", binary=False)
    return path


def source_tag_info(pts_m: np.ndarray, tri: np.ndarray, tags):
    if tags is None:
        return {}
    t2 = tri[tags == 2]
    p2 = pts_m[np.unique(t2)] * 1000.0
    d = {"tag2_triangles": int(len(t2))}
    if len(t2):
        tri2 = pts_m[t2] * 1000.0
        area = 0.5 * np.linalg.norm(np.cross(tri2[:, 1] - tri2[:, 0], tri2[:, 2] - tri2[:, 0]), axis=1).sum()
        # For a full mirrored surface, unique-point max-radius/area reflect full cap; compute directly.
        d["tag2_radius_mm"] = float(np.hypot(p2[:, 0], p2[:, 1]).max())
        d["tag2_z_minmax_mm"] = [float(p2[:, 2].min()), float(p2[:, 2].max())]
        d["tag2_area_mm2"] = float(area)
        # centroid weighted by triangle area
        cen = tri2.mean(axis=1)
        w = 0.5 * np.linalg.norm(np.cross(tri2[:, 1] - tri2[:, 0], tri2[:, 2] - tri2[:, 0]), axis=1)
        c = (cen * w[:, None]).sum(0) / w.sum()
        d["tag2_centroid_mm"] = [float(x) for x in c]
    return d


def main() -> None:
    summary = {}
    for name, (src, scale, mirror) in SRC.items():
        pts, blocks = read_mesh(src)
        assert len(blocks) == 1, (name, len(blocks))
        tri, tags = blocks[0]
        if mirror:
            p, t, g = mirror_full(pts, tri, tags)
        else:
            p, t, g = pts.copy(), tri.copy(), None if tags is None else tags.copy()
        p = p * float(scale)
        dest = OUT / f"{name}.msh"
        write_mesh(dest, p, t, g)
        pm = p * 1000.0
        size = pm.max(0) - pm.min(0)
        info = {"source": str(src), "scale": float(scale), "mirrored": bool(mirror),
                "output": str(dest), "n_points": int(len(p)), "n_triangles": int(len(t)),
                "bbox_min_mm": pm.min(0).tolist(), "bbox_max_mm": pm.max(0).tolist(),
                "size_mm": size.tolist(),
                "sha256_16": hashlib.sha256(dest.read_bytes()).hexdigest()[:16]}
        info.update(source_tag_info(p, t, g))
        summary[name] = info
        print(name, "size", np.round(size, 2).tolist(), "npts", len(p), "ntri", len(t),
              "source", info.get("tag2_radius_mm"), info.get("tag2_area_mm2"))
    (HERE / "data/mesh_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
