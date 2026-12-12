"""Quarter/full solid voxelization for the Lane B k-Wave spike (plan §4, B2).

This module is FDTD-side only (``.venv-fdtd``).  It never solves anything: it reads the
archived surface mesh, mirrors the quarter model to the full closed wall, voxelizes the
solid at ``dx`` with :mod:`trimesh`, crops the result to the computational grid, and
reports the comparisons the plan asks for (solid volume vs mesh volume, flood-fill leak
test).  k-Wave solves the wave equation; this module only prepares its density mask.

Conventions settled by plan §4 and the Lane B handoff:

* the HornFab quarter mesh is the **solid wall** surface (physical group ``SD1G0``) plus a
  separate **source disc** at the throat (``SD1D1001``); the source disc is *not* wall
  material.  It is used only as the diaphragm cap of the leak test;
* the full solid is the quarter surface mirrored across ``x = 0`` and ``y = 0``; a
  reflection reverses the triangle winding, so the mirrored copies are re-wound;
* the computational grid is node based (k-Wave fields live on nodes).  The quarter
  physical domain is ``x >= 0, y >= 0``; three high-density nodes behind each symmetry
  plane (``x < 0``, ``y < 0``) implement the rigid mirror slab.  The slab is *outside*
  the quarter, so it cannot narrow the horn;
* the seeded sub-cell translation is **axial only** (``z``).  A sub-cell translation in
  ``x``/``y`` would move the horn's symmetry cut off the mirrored grid plane, which the
  native quarter model cannot represent; the reason is recorded in the output.

The voxelized solid is the surface-node set of the closed wall+disc surface (every wall
crossing therefore has at least one solid node), optionally thickened by whole 6-connected
dilation layers.  ``binary_fill_holes`` fills enclosed wall material when the wall is
several cells thick.  The solid volume is reported honestly, including the sub-cell
thickening; the plan's 2 % volume bar is a *unit-test* bar on a thick-walled synthetic
cone, not a result this module can claim for a 3 mm wall at 4.8 mm cells.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from scipy import ndimage

__all__ = [
    "MODEL_SCHEMA", "DEFAULT_C_AIR", "DEFAULT_RHO_AIR", "DEFAULT_WALL_RHO_RATIO",
    "DEFAULT_PPW_SET", "DEFAULT_FMAX_HZ", "SLAB_NODES", "MARGIN_HZ", "BAND_LOW_HZ",
    "MshSurface", "read_msh_surface", "mirror_full_surface", "compact_surface",
    "grid_from_bounds", "surface_band", "fill_and_seal", "inside_mask", "build_slab",
    "build_source_mask", "fit_mouth_plane", "hull_mouth_cap", "flood_leak", "leak_test",
    "build_model", "build_sphere_model", "build_sphere_cluster_model",
    "source_result_line", "leak_result_line",
    "sphere_result_line", "main",
]

MODEL_SCHEMA = "fdtd_voxel_model_v1"
DEFAULT_C_AIR = 343.0
DEFAULT_RHO_AIR = 1.2
DEFAULT_WALL_RHO_RATIO = 1000.0
DEFAULT_PPW_SET = (4, 6, 8)
DEFAULT_FMAX_HZ = 18000.0
#: The lowest frequency whose far field the box must still resolve (the legacy seam).
BAND_LOW_HZ = 8000.0
MARGIN_HZ = BAND_LOW_HZ
#: Three rigid nodes behind each mirror plane (plan §4).
SLAB_NODES = 3

WALL_TAG_NAME = "SD1G0"
SOURCE_TAG_NAME = "SD1D1001"


# --------------------------------------------------------------------------- mesh input

@dataclass(frozen=True)
class MshSurface:
    """Triangles read from an ASCII gmsh 2.2 surface mesh (metres, no re-scaling)."""

    vertices_m: np.ndarray          # (n, 3) float64
    triangles: np.ndarray           # (m, 3) int32, zero based into vertices_m
    physical_tags: np.ndarray       # (m,) int32
    tag_names: dict[int, str]

    def mask_for_names(self, names) -> np.ndarray:
        wanted = set(str(n) for n in names)
        tags = {tag for tag, name in self.tag_names.items() if name in wanted}
        if not tags:
            return np.zeros(len(self.triangles), dtype=bool)
        return np.isin(self.physical_tags, sorted(tags))


def read_msh_surface(path: str | Path) -> MshSurface:
    """Read the triangle surface from an ASCII gmsh 2.2 ``.msh`` file.

    This is a read-only parser, not a mesher: the repo already reads the same format
    (``hornlab_search.mesh.build.read_msh_summary``), but the FDTD venv does not install
    that package and this module needs the physical tags as well.  Only ``$Nodes`` and
    ``$Elements`` triangles are used; lines and points are ignored.  A binary or
    non-2.x file raises.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"voxelize: mesh not found: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    idx = {ln.strip(): i for i, ln in enumerate(lines) if ln.strip().startswith("$")}
    for need in ("$MeshFormat", "$Nodes", "$EndNodes", "$Elements", "$EndElements"):
        if need not in idx:
            raise ValueError(f"voxelize: {path} is not an ASCII gmsh .msh (missing {need})")
    fmt = lines[idx["$MeshFormat"] + 1].split()
    if not fmt or not fmt[0].startswith("2") or fmt[1] != "0":
        raise ValueError(f"voxelize: {path}: only ASCII MSH 2.x is supported, got {' '.join(fmt)}")

    tag_names: dict[int, str] = {}
    if "$PhysicalNames" in idx:
        i0 = idx["$PhysicalNames"]
        for ln in lines[i0 + 2: i0 + 2 + int(lines[i0 + 1])]:
            dim, tag, name = ln.split(None, 2)
            if int(dim) == 2:
                tag_names[int(tag)] = name.strip().strip('"')

    i0 = idx["$Nodes"]
    n_nodes = int(lines[i0 + 1])
    raw = np.array([ln.split() for ln in lines[i0 + 2: i0 + 2 + n_nodes]], dtype=float)
    node_ids = raw[:, 0].astype(np.int64)
    xyz = np.asarray(raw[:, 1:4], dtype=np.float64)
    row_of = np.full(int(node_ids.max()) + 1, -1, dtype=np.int64)
    row_of[node_ids] = np.arange(n_nodes)

    i0 = idx["$Elements"]
    n_el = int(lines[i0 + 1])
    tris: list[list[int]] = []
    phys: list[int] = []
    for ln in lines[i0 + 2: i0 + 2 + n_el]:
        f = ln.split()
        if int(f[1]) != 2:                       # 3-node triangle only
            continue
        nt = int(f[2])
        phys.append(int(f[3]) if nt >= 1 else 0)
        tris.append([int(v) for v in f[3 + nt: 6 + nt]])
    if not tris:
        raise ValueError(f"voxelize: {path}: no triangles")
    tri = row_of[np.asarray(tris, dtype=np.int64).reshape(-1, 3)]
    if np.any(tri < 0):
        raise ValueError(f"voxelize: {path}: a triangle references an unknown node")
    return MshSurface(vertices_m=xyz, triangles=np.asarray(tri, dtype=np.int32),
                      physical_tags=np.asarray(phys, dtype=np.int32), tag_names=tag_names)


def compact_surface(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Drop unreferenced vertices and remap faces.

    ``trimesh.remesh.subdivide_to_size`` returns the *whole* input vertex array, so an
    unreferenced vertex elsewhere in the array is marked by ``trimesh.voxel.creation``.
    Compacting before voxelization is required for a partial surface (the source disc).
    """
    faces = np.asarray(faces, dtype=np.int64)
    used, inverse = np.unique(faces, return_inverse=True)
    return np.asarray(vertices, dtype=np.float64)[used], inverse.reshape(faces.shape)


def mirror_full_surface(vertices: np.ndarray, faces: np.ndarray, *,
                        require_closed: bool = True) -> trimesh.Trimesh:
    """Mirror a quarter surface across ``x = 0`` and ``y = 0``.

    A reflection reverses the triangle winding; copies whose determinant is negative are
    re-wound so every normal stays outward from the solid.  Faces are offset per copy
    (forgetting that offset silently produces a disconnected, non-watertight soup).

    ``require_closed=True`` is used for the wall+source-disc surface that must be a closed
    solid (the leak-test geometry).  The wall alone is legitimately open at the throat
    hole; it is mirrored with ``require_closed=False`` and the caller validates the closed
    wall+disc surface and takes the volume from it.
    """
    vertices = np.asarray(vertices, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    n_v = len(vertices)
    vs, fs = [], []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        vv = vertices.copy()
        vv[:, 0] *= sx
        vv[:, 1] *= sy
        tt = faces.copy()
        if sx * sy < 0:                          # one reflection: determinant -1
            tt = tt[:, [0, 2, 1]]
        vs.append(vv)
        fs.append(tt + k * n_v)
    mesh = trimesh.Trimesh(vertices=np.concatenate(vs), faces=np.concatenate(fs), process=False)
    mesh.merge_vertices()
    edges = np.sort(np.concatenate([mesh.faces[:, [0, 1]], mesh.faces[:, [1, 2]],
                                    mesh.faces[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    boundary = int((counts == 1).sum())
    if require_closed and boundary:
        raise ValueError(
            f"voxelize: the mirrored closed surface is not watertight ({boundary} boundary "
            "edges); the quarter mesh must be open only on its two symmetry planes")
    if boundary == 0 and not mesh.is_winding_consistent:
        raise ValueError("voxelize: mirrored surface winding is inconsistent")
    if require_closed and mesh.volume <= 0.0:
        raise ValueError(f"voxelize: mirrored surface volume is not positive ({mesh.volume:g})")
    return mesh


# --------------------------------------------------------------------------- grid / domain

def grid_from_bounds(bounds_min, bounds_max, dx, *, margin_m, span="quarter", z_offset_m=0.0):
    """Node grid covering the solid plus ``margin_m`` on the open faces.

    ``x``/``y`` start three nodes behind the symmetry plane (the mirror slab) for
    ``span='quarter'``; ``z`` starts ``margin_m + offset`` below the solid.  The returned
    ``origin_m`` is the physical position of node ``(0, 0, 0)``.
    """
    bounds_min = np.asarray(bounds_min, dtype=float)
    bounds_max = np.asarray(bounds_max, dtype=float)
    if not (np.isfinite(margin_m) and margin_m >= 0.0):
        raise ValueError("voxelize: margin_m must be finite and >= 0")
    slab = SLAB_NODES if span == "quarter" else 0
    x0 = -slab * dx if span == "quarter" else bounds_min[0] - margin_m
    y0 = -slab * dx if span == "quarter" else bounds_min[1] - margin_m
    z0 = bounds_min[2] - margin_m - float(z_offset_m)
    x1 = bounds_max[0] + margin_m
    y1 = bounds_max[1] + margin_m
    z1 = bounds_max[2] + margin_m
    shape = (int(np.ceil((x1 - x0) / dx)) + 1,
             int(np.ceil((y1 - y0) / dx)) + 1,
             int(np.ceil((z1 - z0) / dx)) + 1)
    return (x0, y0, z0), shape


def surface_band(vertices, faces, origin, shape, dx) -> np.ndarray:
    """The node band within half a cell of the surface (a trimesh surface voxelization).

    The band guarantees at least one solid node across every wall crossing; it is not a
    filled solid (a sub-cell wall has no interior node).
    """
    verts, tris = compact_surface(vertices, faces)
    shifted = trimesh.Trimesh(vertices=verts - np.asarray(origin, dtype=float),
                              faces=tris, process=False)
    vox = trimesh.voxel.creation.voxelize(shifted, pitch=dx, method="subdivide",
                                          edge_factor=2.0)
    band = np.zeros(shape, dtype=bool)
    if vox is None or len(vox.sparse_indices) == 0:
        return band
    origin_index = np.rint(np.asarray(vox.translation, dtype=float) / dx).astype(np.int64)
    idx = np.asarray(vox.sparse_indices, dtype=np.int64) + origin_index
    ok = ((idx[:, 0] >= 0) & (idx[:, 0] < shape[0])
          & (idx[:, 1] >= 0) & (idx[:, 1] < shape[1])
          & (idx[:, 2] >= 0) & (idx[:, 2] < shape[2]))
    band[idx[ok, 0], idx[ok, 1], idx[ok, 2]] = True
    return band


def fill_and_seal(band: np.ndarray, *, seal_layers: int = 0) -> tuple[np.ndarray, dict]:
    """Fill enclosed wall material and optionally apply 6-connected sealing layers.

    ``binary_fill_holes`` fills wall material only when the digital band encloses it; a
    sub-cell wall has no interior node, so its band stays one node thick.  Sealing layers
    thicken the band symmetrically (a recorded deviation from the plan's outward
    thickening, which needs an inner/outer surface classification).
    """
    solid = ndimage.binary_fill_holes(band)
    structure = ndimage.generate_binary_structure(3, 1)
    layers = int(seal_layers)
    if layers < 0:
        raise ValueError("voxelize: seal_layers must be >= 0")
    for _ in range(layers):
        solid = ndimage.binary_dilation(solid, structure=structure)
    return solid, {"seal_layers": layers, "band_nodes": int(band.sum()),
                   "solid_nodes": int(solid.sum()),
                   "filled_nodes": int(solid.sum() - band.sum())}


def inside_mask(mesh, band: np.ndarray, origin, dx: float, *, thickness_m: float,
                max_extra_layers: int = 12, sample_offset_dx: float = 0.0
                ) -> tuple[np.ndarray, dict]:
    """Center-sampled solid for a wall thicker than ~1.5 cells.

    The surface band over-marks a resolved wall (one node on each side of each surface);
    for a thick wall the true solid is the set of samples *inside* the closed mesh.  The
    containment test is expensive, so it runs only on samples within
    ``ceil(t/(2 dx))+1`` layers of the band -- the wall interior is inside that region.

    ``sample_offset_dx=0.0`` samples the k-Wave nodes (the simulation mask).  The volume
    diagnostic uses ``0.5`` (voxel centres): a node-centred count with a surface exactly
    on a node plane loses that boundary layer, while a cell-centred count includes it;
    the cell count is the conventional voxel volume.
    """
    if not (np.isfinite(thickness_m) and thickness_m > 0.0):
        raise ValueError("voxelize: thickness_m must be finite and positive")
    if not (np.isfinite(sample_offset_dx) and -1.0 < sample_offset_dx < 1.0):
        raise ValueError("voxelize: sample_offset_dx must be in (-1, 1)")
    layers = min(int(max_extra_layers), int(np.ceil(float(thickness_m) / (2.0 * dx))) + 1)
    near = ndimage.binary_dilation(band, iterations=max(1, layers))
    idx = np.argwhere(near)
    pts = (np.asarray(origin, dtype=float)[None, :] + idx * float(dx)
           + float(sample_offset_dx) * float(dx))
    # trimesh's ray containment allocates ray x triangle candidates; chunk the points so a
    # large near-set on a detailed mesh cannot exhaust memory (M4 at PPW 8 did).
    inside = np.empty(len(pts), dtype=bool)
    faces = max(1, int(len(mesh.faces)))
    chunk = max(1000, int(2.5e8 // faces))
    for lo in range(0, len(pts), chunk):
        hi = min(len(pts), lo + chunk)
        inside[lo:hi] = np.asarray(mesh.contains(pts[lo:hi]), dtype=bool)
    out = np.zeros(band.shape, dtype=bool)
    out[idx[:, 0], idx[:, 1], idx[:, 2]] = inside
    return out, {"mode": "inside_contains", "near_nodes": int(len(idx)),
                 "inside_nodes": int(inside.sum()), "dilation_layers": int(max(1, layers)),
                 "contains_chunk": int(chunk), "sample_offset_dx": float(sample_offset_dx)}


def build_slab(shape, i_sym: int, j_sym: int) -> np.ndarray:
    """The two rigid mirror slabs: three nodes behind each symmetry plane."""
    slab = np.zeros(shape, dtype=bool)
    slab[:i_sym, :, :] = True
    slab[:, :j_sym, :] = True
    return slab


def build_source_mask(shape, origin, dx, *, i_sym, j_sym, throat_z_m, throat_radius_m,
                      span, solid: np.ndarray, rho_air: float = DEFAULT_RHO_AIR,
                      wall_rho_ratio: float = DEFAULT_WALL_RHO_RATIO,
                      max_shift_up: int = 6,
                      density_tolerance: float = 0.01) -> tuple[np.ndarray, int, dict]:
    """Throat-plane velocity-source nodes: air nodes inside the throat radius.

    The source plane is chosen so the staggered ``uz`` face *below* it is air.  A piston
    placed at the throat wall rim sees ``smooth_rho0`` spread the 1000:1 transition into
    the adjacent nodes; the staggered source face then injects into a locally high-density
    cell and produces a source-rim spike (measured: wall 100 -> 15.0 Pa, wall 1000 ->
    149.3 Pa at the pulse, versus 0.186 Pa for a free-field sphere).  Candidate planes
    are tried upward from the requested throat plane (0..``max_shift_up`` nodes); the
    first whose plane, staggered face and two-node stack below are within
    ``1 + density_tolerance`` of ``rho_air`` is accepted.  If none passes, the lowest-stack
    candidate is returned with ``criterion_met=False`` and the measured ratios; the source
    is never silently dropped.

    The chosen shift, z and the local density ratios are recorded in ``source_info`` so
    B4/F-4 compare the same source plane.
    """
    k0 = int(round((float(throat_z_m) - origin[2]) / dx))
    xs = origin[0] + np.arange(shape[0]) * dx
    ys = origin[1] + np.arange(shape[1]) * dx
    r2 = xs[:, None] ** 2 + ys[None, :] ** 2
    disc_full = r2 <= float(throat_radius_m) ** 2
    if span == "quarter":
        # count the SAME quarter region as the source nodes; the full disc is the raw
        # plane count and is kept under disc_nodes_full
        disc_region = disc_full & (xs[:, None] >= 0.0) & (ys[None, :] >= 0.0)
    else:
        disc_region = disc_full
    disc_nodes = int(disc_region.sum())
    disc_nodes_full = int(disc_full.sum())
    disc_area = float(np.pi * float(throat_radius_m) ** 2 / (4.0 if span == "quarter" else 1.0))
    rho_air = float(rho_air)
    density = rho_air * (1.0 + (float(wall_rho_ratio) - 1.0) * np.asarray(solid, bool))
    density_ratio = density / rho_air

    def plane_mask(k):
        plane = np.zeros(shape, dtype=bool)
        plane[:, :, k] = disc_region
        if span == "quarter":
            plane[:i_sym, :, :] = False
            plane[:, :j_sym, :] = False
        return plane & ~solid

    best = None
    shifts = list(range(0, int(max_shift_up) + 1))
    for shift in shifts:
        k = int(k0 + shift)
        if k < 0 or k >= shape[2]:
            continue
        mask = plane_mask(k)
        if not mask.any():
            continue
        idx = np.argwhere(mask)
        ii, jj, kk = idx[:, 0], idx[:, 1], idx[:, 2]
        plane_ratio = float(density_ratio[ii, jj, kk].max())
        k_face = max(0, k - 1)
        face_ratio = float(max(density_ratio[ii, jj, k_face].max(),
                               density_ratio[ii, jj, k].max()))
        k_stack = [max(0, k - 2), max(0, k - 1), k]
        stack_ratio = float(max(density_ratio[ii, jj, kk2].max() for kk2 in k_stack))
        # minimum number of consecutive air nodes below the plane, over the source nodes
        clearance = shape[2]
        for i, j, _k in idx:
            c = 0
            kk2 = k - 1
            while kk2 >= 0 and not bool(solid[i, j, kk2]):
                c += 1
                kk2 -= 1
            clearance = min(clearance, c)
        info = {
            "disc_nodes": disc_nodes,
            "disc_nodes_full": disc_nodes_full,
            "source_nodes": int(mask.sum()),
            "solid_nodes_on_plane": int(disc_nodes - mask.sum()),
            "disc_area_m2": disc_area,
            "source_area_m2": float(mask.sum() * dx ** 2),
            "source_area_fraction": (float(mask.sum() * dx ** 2 / disc_area)
                                     if disc_area > 0 else None),
            "z_m": float(origin[2] + k * dx),
            "plane_shift": int(shift),
            "source_plane_shift": int(shift),
            "requested_plane_index": int(k0),
            "requested_z_m": float(origin[2] + k0 * dx),
            "source_mask_density_max_ratio": plane_ratio,
            "source_mask_density_mean_ratio": float(density_ratio[ii, jj, kk].mean()),
            "uz_face_density_max_ratio": float(
                (0.5 * (density_ratio[ii, jj, k_face] + density_ratio[ii, jj, k])).max()),
            "uz_face_density_mean_ratio": float(
                (0.5 * (density_ratio[ii, jj, k_face] + density_ratio[ii, jj, k])).mean()),
            "max_density_plane_ratio": plane_ratio,
            "max_density_staggered_face_ratio": face_ratio,
            "max_density_stack_ratio": stack_ratio,
            "clearance_air_nodes": int(clearance),
            "density_tolerance": float(density_tolerance),
            "density_criterion": ("plane, staggered face below it, and the two-node stack "
                                  "below are within 1 + density_tolerance of rho_air"),
        }
        if stack_ratio <= 1.0 + float(density_tolerance) and plane_ratio <= 1.0 + float(density_tolerance):
            info["criterion_met"] = True
            info["criterion_reason"] = ""
            return mask, k, info
        if best is None or stack_ratio < best[0]:
            best = (stack_ratio, shift, k, mask, info)
    if best is not None:
        _, shift, k, mask, info = best
        info["criterion_met"] = False
        info["criterion_reason"] = (
            "no upward plane within the density criterion; returned the lowest-stack "
            f"candidate (shift {shift}, stack ratio {info['max_density_stack_ratio']:.4f})")
        return mask, k, info
    raise ValueError(
        "voxelize: the throat source mask is empty on every nearby plane; the throat "
        f"radius may be smaller than dx ({dx:g} m) or the throat is solid")


# --------------------------------------------------------------------------- mouth / leak

def fit_mouth_plane(vertices: np.ndarray) -> dict:
    """Fit the mouth plane from the mesh's convex hull +z cap and measure non-planarity.

    This is a *diagnostic*: it records the best +z hull facet and how far the top of the
    mesh is from its plane.  A saddle rim (the archived FREEFORM design has one) is not a
    plane, which is why :func:`hull_mouth_cap` seals the aperture with the hull's upward
    facets instead of a constant-plane block.
    """
    verts = np.asarray(vertices, dtype=np.float64)
    hull = trimesh.convex.convex_hull(trimesh.Trimesh(vertices=verts, process=False))
    normals = np.asarray(hull.facets_normal, dtype=float)
    areas = np.array([float(hull.area_faces[idx].sum()) for idx in hull.facets])
    centroids = np.array([hull.triangles_center[idx].mean(axis=0) for idx in hull.facets])
    score = areas * np.clip(normals[:, 2], 0.0, None)
    best = int(np.argmax(score))
    normal = normals[best]
    point = centroids[best]
    # planarity of the mouth rim: the solid vertices in the top 10 % of the z range
    z_lo = float(np.percentile(verts[:, 2], 90.0))
    top = verts[verts[:, 2] >= z_lo]
    dev = np.abs((top - point) @ normal)
    span_z = float(top[:, 2].max() - top[:, 2].min())
    return {"normal": normal.tolist(), "point_m": point.tolist(),
            "hull_cap_area_m2": float(areas[best]),
            "top_vertex_count": int(len(top)),
            "top_z_span_m": span_z, "max_out_of_plane_m": float(dev.max()),
            "planar": bool(dev.max() <= 1.0e-3 and span_z <= 2.0e-3)}


def hull_mouth_cap(wall_vertices, origin, shape, dx: float, *,
                   normal_z_min: float = 0.0) -> tuple[np.ndarray, dict]:
    """A one-node-thick cap from the convex hull's upward (+z) facets.

    The plan's leak test needs the mouth sealed.  A constant plane does not work for the
    archived saddle mouth (its low rim is far below the high rim), so the cap is the set of
    convex-hull facets whose outward normal has a positive ``z`` component; their
    voxelized node band is added to the leak-test solid.  ``normal_z_min=0`` selects every
    upward-facing facet (the top cap plus the upper flanks), which is the construction
    that measured *contained* on M1; a stricter ``z`` threshold leaves the low mouth side
    open and leaks.

    Limitation (recorded with the result): a wall hole inside the cap's footprint *above
    the lowest rim point* cannot be distinguished from the legitimate mouth opening; a
    hole below/outside the footprint is detected.
    """
    verts = np.asarray(wall_vertices, dtype=np.float64)
    hull = trimesh.convex.convex_hull(trimesh.Trimesh(vertices=verts, process=False))
    normals = np.asarray(hull.facets_normal, dtype=float)
    areas = np.array([float(hull.area_faces[idx].sum()) for idx in hull.facets])
    selected = [f for f in range(len(hull.facets))
                if float(normals[f, 2]) > float(normal_z_min)]
    if not selected:
        raise ValueError(
            "voxelize: the convex hull has no upward (+z) facet; a mouth cap is impossible "
            f"at normal_z_min={normal_z_min:g}")
    faces = np.vstack([hull.faces[hull.facets[f]] for f in selected])
    band = surface_band(hull.vertices, faces, origin, shape, dx)
    used = np.unique(faces)
    pts = hull.vertices[used]
    return band, {
        "method": "convex_hull_upward_facets",
        "normal_z_min": float(normal_z_min),
        "facets": int(len(selected)),
        "triangles": int(len(faces)),
        "cap_nodes": int(band.sum()),
        "area_m2": float(sum(areas[f] for f in selected)),
        "z_min_m": float(pts[:, 2].min()),
        "z_max_m": float(pts[:, 2].max()),
        "footprint_xy_m": [[float(pts[:, 0].min()), float(pts[:, 1].min())],
                           [float(pts[:, 0].max()), float(pts[:, 1].max())]],
        "limitation": ("a wall hole inside the cap footprint above the lowest rim point "
                       "cannot be distinguished from the mouth opening; a hole below or "
                       "outside the footprint is detected"),
    }


def flood_leak(solid: np.ndarray, *, origin, dx, throat_seed
               ) -> tuple[dict, np.ndarray | None]:
    """Flood-fill the cavity through ``~solid`` and report any open-face reach.

    ``solid`` must already contain the wall, the source-disc diaphragm and the mouth cap.
    Returns ``(record, cavity_mask)``; the mask is the connected air component containing
    the throat seed (used by the outward-only seal growth).  A seed inside the solid is a
    typed ``error``, not a leak claim.
    """
    _ = origin, dx                                   # kept for a stable call signature
    shape = solid.shape
    out = {"status": "error", "reason": "", "cavity_nodes": None, "reached_faces": []}
    passable = ~solid
    if not (0 <= throat_seed[0] < shape[0] and 0 <= throat_seed[1] < shape[1]
            and 0 <= throat_seed[2] < shape[2]) or not passable[throat_seed]:
        out["reason"] = f"throat seed {tuple(throat_seed)} is outside the grid or solid"
        return out, None
    labels, _ = ndimage.label(passable)
    component = labels == labels[throat_seed]
    reached = []
    if component[0].any():
        reached.append("x_min")
    if component[-1].any():
        reached.append("x_max")
    if component[:, 0].any():
        reached.append("y_min")
    if component[:, -1].any():
        reached.append("y_max")
    if component[:, :, 0].any():
        reached.append("z_min")
    if component[:, :, -1].any():
        reached.append("z_max")
    out["cavity_nodes"] = int(component.sum())
    out["reached_faces"] = reached
    out["status"] = "leak" if reached else "pass"
    out["reason"] = ("cavity reaches " + ", ".join(reached)) if reached else ""
    return out, component


def leak_test(solid: np.ndarray, *, origin, dx, i_sym, j_sym, throat_seed,
              mouth_plane: dict | None, mouth_tolerance_m: float,
              block_throat: bool = False, throat_plane_k: int | None = None) -> dict:
    """Planar-mouth alternative: block a slab around the fitted mouth plane, then flood.

    Retained for a caller with a genuinely planar mouth.  ``build_model`` uses
    :func:`hull_mouth_cap` + :func:`flood_leak` instead; a non-planar mouth is reported as
    ``not_assessable`` here rather than silently inventing a plane.
    """
    out = {"status": "not_assessable", "reason": "", "cavity_nodes": None,
           "reached_faces": [], "mouth_plane": mouth_plane,
           "mouth_tolerance_m": float(mouth_tolerance_m)}
    if mouth_plane is None or not mouth_plane.get("planar", False):
        out["reason"] = (
            "the mesh mouth rim is not planar; use hull_mouth_cap/flood_leak, or supply a "
            "measured planar aperture")
        return out
    shape = solid.shape
    xs = origin[0] + np.arange(shape[0]) * dx
    ys = origin[1] + np.arange(shape[1]) * dx
    zs = origin[2] + np.arange(shape[2]) * dx
    n = np.asarray(mouth_plane["normal"], dtype=float)
    p0 = np.asarray(mouth_plane["point_m"], dtype=float)
    dist = (n[0] * (xs[:, None, None] - p0[0])
            + n[1] * (ys[None, :, None] - p0[1])
            + n[2] * (zs[None, None, :] - p0[2]))
    mouth_block = np.abs(dist) <= 1.5 * float(mouth_tolerance_m)
    blocked = solid | mouth_block
    if block_throat and throat_plane_k is not None:
        blocked[:, :, :int(throat_plane_k) + 1] = True
    record, _ = flood_leak(blocked, origin=origin, dx=dx, throat_seed=throat_seed)
    out.update({"status": record["status"], "reason": record["reason"],
                "cavity_nodes": record["cavity_nodes"],
                "reached_faces": record["reached_faces"]})
    return out


# --------------------------------------------------------------------------- model

def _source_disc(mesh: MshSurface, wall_names) -> dict | None:
    source = mesh.mask_for_names((SOURCE_TAG_NAME,)) & ~mesh.mask_for_names(wall_names)
    if not source.any():
        return None
    pts = mesh.vertices_m[np.unique(mesh.triangles[source])]
    r = np.hypot(pts[:, 0], pts[:, 1])
    return {"radius_m": float(r.max()), "z_m": float(np.median(pts[:, 2])),
            "n_triangles": int(source.sum())}


def _wall_thickness_mm(mesh_path: Path) -> float | None:
    meta_path = Path(mesh_path).with_name("mesh_meta.json")
    if not meta_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        value = meta.get("grid", {}).get("wall_thickness_mm")
        return None if value is None else float(value)
    except (OSError, ValueError, TypeError):
        return None


def build_model(mesh_path, *, dx: float, seed: int = 0, span: str = "quarter",
                margin_m: float | None = None, c_air: float = DEFAULT_C_AIR,
                rho_air: float = DEFAULT_RHO_AIR,
                wall_rho_ratio: float = DEFAULT_WALL_RHO_RATIO,
                wall_seal_layers: int = 0,
                throat_radius_m: float | None = None,
                throat_z_m: float | None = None,
                source_plane_max_shift: int = 6) -> dict:
    """Build the complete voxel model (solid mask, source mask, Kirchhoff box, diagnostics)."""
    if span not in ("quarter", "full"):
        raise ValueError("voxelize: span must be 'quarter' or 'full'")
    if not (np.isfinite(dx) and dx > 0.0):
        raise ValueError("voxelize: dx must be finite and positive")
    mesh_path = Path(mesh_path)
    mesh = read_msh_surface(mesh_path)
    wall_names = (WALL_TAG_NAME,)
    wall = mesh.mask_for_names(wall_names)
    if not wall.any():
        raise ValueError(f"voxelize: no wall triangles ('{WALL_TAG_NAME}') in {mesh_path}")
    disc = _source_disc(mesh, wall_names)
    # The closed leak surface = wall + source disc (the diaphragm).  The simulation
    # solid is the wall only: the velocity source replaces the diaphragm.  The wall alone
    # is open at the throat hole; the merged surface is the closed one.
    wall_mesh = mirror_full_surface(mesh.vertices_m, mesh.triangles[wall],
                                    require_closed=False)
    if disc is None:
        raise ValueError(
            f"voxelize: no source-disc group ('{SOURCE_TAG_NAME}'); the throat cannot be "
            "capped for the leak test and the source plane is undefined")
    source_tri = mesh.triangles[mesh.mask_for_names((SOURCE_TAG_NAME,))]
    disc_mesh = mirror_full_surface(mesh.vertices_m, source_tri, require_closed=False)
    # The two surfaces share the throat rim; a merged surface is the closed leak surface.
    leak_mesh = trimesh.Trimesh(
        vertices=np.vstack([wall_mesh.vertices, disc_mesh.vertices]),
        faces=np.vstack([wall_mesh.faces, disc_mesh.faces + len(wall_mesh.vertices)]),
        process=False)
    leak_mesh.merge_vertices()
    if not leak_mesh.is_watertight:
        raise ValueError("voxelize: wall + source disc is not a closed watertight surface")
    wall_volume = float(leak_mesh.volume)

    # axial sub-cell translation only (see module docstring)
    rng = np.random.default_rng(int(seed))
    offset_z = float(rng.uniform(0.0, 1.0) * dx)
    if margin_m is None:
        margin_m = max(0.5 * c_air / BAND_LOW_HZ, 4.0 * dx)
    lo, shape = grid_from_bounds(wall_mesh.bounds[0], wall_mesh.bounds[1], dx,
                                 margin_m=margin_m, span=span, z_offset_m=offset_z)
    origin = np.asarray(lo, dtype=float)
    i_sym = int(round((0.0 - origin[0]) / dx)) if span == "quarter" else 0
    j_sym = int(round((0.0 - origin[1]) / dx)) if span == "quarter" else 0

    band = surface_band(wall_mesh.vertices, wall_mesh.faces, origin, shape, dx)
    wall_area = float(leak_mesh.area)
    mean_thickness = (2.0 * wall_volume / wall_area) if wall_area > 0.0 else None
    # The seal growth is outward-only and is applied later, after the cavity fill is
    # known; do not apply the old symmetric dilation here.
    solid_raw, seal = fill_and_seal(band, seal_layers=0)
    inside_info: dict = {}
    solid_mode = "surface_band"
    if mean_thickness is not None and mean_thickness > 1.5 * dx:
        # use the closed wall+disc surface for the containment test (the wall alone is
        # open at the throat)
        inside, inside_info = inside_mask(
            leak_mesh, band, origin, dx, thickness_m=mean_thickness)
        if int(inside.sum()) >= max(1, int(0.5 * band.sum())):
            solid_raw = inside
            solid_mode = "inside_contains"
    if span == "quarter":
        solid_quarter = np.zeros(shape, dtype=bool)
        solid_quarter[i_sym:, j_sym:, :] = solid_raw[i_sym:, j_sym:, :]
        slab = build_slab(shape, i_sym, j_sym)
        solid = solid_quarter | slab
    else:
        solid = solid_raw.copy()
        slab = np.zeros(shape, dtype=bool)

    disc_band = surface_band(disc_mesh.vertices, disc_mesh.faces, origin, shape, dx)
    leak_band = surface_band(leak_mesh.vertices, leak_mesh.faces, origin, shape, dx)
    if solid_mode == "inside_contains":
        # the diaphragm (zero-thickness cap) is the source-disc band; the wall is the
        # center-sampled solid
        leak_solid_raw = solid_raw | disc_band
        leak_seal = {"mode": "inside_contains+disc_band"}
    else:
        leak_solid_raw, leak_seal = fill_and_seal(leak_band, seal_layers=0)
    if span == "quarter":
        leak_solid_base = np.zeros(shape, dtype=bool)
        leak_solid_base[i_sym:, j_sym:, :] = leak_solid_raw[i_sym:, j_sym:, :]
        leak_solid_base |= slab
    else:
        leak_solid_base = leak_solid_raw

    if throat_radius_m is None:
        throat_radius_m = float(disc["radius_m"])
    if throat_z_m is None:
        throat_z_m = float(disc["z_m"])
    source_mask, source_plane, source_info = build_source_mask(
        shape, origin, dx, i_sym=i_sym, j_sym=j_sym, throat_z_m=throat_z_m,
        throat_radius_m=throat_radius_m, span=span, solid=solid,
        rho_air=rho_air, wall_rho_ratio=wall_rho_ratio,
        max_shift_up=int(source_plane_max_shift))

    # The mouth cap: the convex hull's upward facets, one node thick.  It replaces the
    # plan's constant-plane block, which cannot seal a saddle rim.
    cap_band_full, mouth_cap = hull_mouth_cap(wall_mesh.vertices, origin, shape, dx)
    if span == "quarter":
        cap_band = np.zeros(shape, dtype=bool)
        cap_band[i_sym:, j_sym:, :] = cap_band_full[i_sym:, j_sym:, :]
    else:
        cap_band = cap_band_full
    mouth_cap["quarter_nodes"] = int(cap_band.sum())
    leak_solid = leak_solid_base | cap_band

    i_axis = i_sym if span == "quarter" else int(round((0.0 - origin[0]) / dx))
    j_axis = j_sym if span == "quarter" else int(round((0.0 - origin[1]) / dx))
    throat_seed = (int(np.clip(i_axis, 0, shape[0] - 1)),
                   int(np.clip(j_axis, 0, shape[1] - 1)),
                   int(min(source_plane + 2, shape[2] - 1)))
    leak_record, cavity_mask = flood_leak(leak_solid, origin=origin, dx=dx,
                                          throat_seed=throat_seed)

    seal_growth = {
        "requested_layers": int(wall_seal_layers), "applied_layers": 0,
        "added_nodes": 0, "outward_only": True,
        "method": ("dilate the solid only into nodes that are not adjacent to the cavity "
                   "air; the default 0 leaves the solid unchanged"),
        "final_cavity_nodes": None,
    }
    if int(wall_seal_layers) > 0:
        if cavity_mask is None:
            raise ValueError(
                "voxelize: wall_seal_layers > 0 needs a cavity fill, but the throat seed "
                f"is invalid ({leak_record['reason']})")
        structure = ndimage.generate_binary_structure(3, 1)
        for _ in range(int(wall_seal_layers)):
            dilated = ndimage.binary_dilation(solid, structure=structure)
            near_cavity = ndimage.binary_dilation(cavity_mask, structure=structure)
            grow = dilated & ~solid & ~near_cavity
            n_add = int(grow.sum())
            if n_add == 0:
                break
            solid |= grow
            leak_solid |= grow
            seal_growth["applied_layers"] += 1
            seal_growth["added_nodes"] += n_add
        leak_record, cavity_mask = flood_leak(leak_solid, origin=origin, dx=dx,
                                              throat_seed=throat_seed)
    seal_growth["final_cavity_nodes"] = leak_record["cavity_nodes"]
    leak_record["mouth_cap"] = mouth_cap
    leak_record["method"] = "convex_hull_upward_facets + flood_fill"
    leak_record["limitation"] = mouth_cap["limitation"]

    # Kirchhoff box: two nodes inside the open faces; the mirror planes are the remaining
    # two faces (quarter) or two more open faces inset by two nodes (full).
    if span == "quarter":
        box = {"i0": i_sym, "i1": shape[0] - 3, "j0": j_sym, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    else:
        box = {"i0": 2, "i1": shape[0] - 3, "j0": 2, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    if not (box["i0"] < box["i1"] and box["j0"] < box["j1"] and box["k0"] < box["k1"]):
        raise ValueError(f"voxelize: Kirchhoff box is degenerate for shape {shape}")

    mouth = fit_mouth_plane(wall_mesh.vertices)
    solid_horn_nodes = (int(solid[i_sym:, j_sym:, :].sum()) if span == "quarter"
                        else int(solid.sum()))
    # The quarter mask is one quadrant of the full solid; the mesh volume is the full
    # wall.  Report the full-equivalent voxel volume so the ratio is not silently 1/4.
    solid_full_nodes = (4 * solid_horn_nodes if span == "quarter" else solid_horn_nodes)
    voxel_volume = solid_full_nodes * dx ** 3
    ratio = voxel_volume / wall_volume if wall_volume > 0 else None
    wall_thickness = _wall_thickness_mm(mesh_path)
    thickening = {
        "solid_mode": solid_mode,
        "seal_layers": int(wall_seal_layers),
        "band_nodes": int(band.sum()),
        "filled_nodes": int(seal["filled_nodes"]),
        "mean_wall_thickness_m": None if mean_thickness is None else float(mean_thickness),
        "inside_info": inside_info,
        "seal_growth": seal_growth,
        "surface_band_min_nodes_across_wall": 1,
        "wall_thickness_mm_from_meta": wall_thickness,
        "dx_mm": float(dx * 1e3),
        "note": ("thin wall: surface voxelization marks the node nearest every surface "
                 "sample, so every wall crossing has at least one solid node; thick wall "
                 "(> 1.5 cells): the center-sampled mesh interior is used.  seal layers "
                 "grow the solid only outward (nodes not adjacent to the cavity air); the "
                 "default 0 leaves it unchanged"),
    }
    return {
        "schema": MODEL_SCHEMA,
        "mesh_path": str(mesh_path),
        "span": span,
        "dx_m": float(dx),
        "origin_m": tuple(float(v) for v in origin),
        "shape": tuple(int(v) for v in shape),
        "i_sym": int(i_sym),
        "j_sym": int(j_sym),
        "solid_mask": solid,
        "leak_solid_mask": leak_solid,
        "cap_mask": cap_band,
        "slab_mask": slab,
        "source_mask": source_mask,
        "source_plane_index": int(source_plane),
        "source_info": source_info,
        "source_radius_m": float(throat_radius_m),
        "source_z_m": float(throat_z_m),
        "box": box,
        "seed": int(seed),
        "offset_m": (0.0, 0.0, float(offset_z)),
        "c_air": float(c_air),
        "rho_air": float(rho_air),
        "wall_rho_ratio": float(wall_rho_ratio),
        "margin_m": float(margin_m),
        "wall_tags": [WALL_TAG_NAME],
        "source_tag": SOURCE_TAG_NAME,
        "mesh_volume_m3": wall_volume,
        "leak_surface_volume_m3": float(leak_mesh.volume),
        "voxel_solid_volume_m3": float(voxel_volume),
        "volume_ratio_voxel_over_mesh": None if ratio is None else float(ratio),
        "volume_within_2pct": bool(ratio is not None and abs(ratio - 1.0) <= 0.02),
        "thickening": thickening,
        "mouth_plane": mouth,
        "mouth_cap": mouth_cap,
        "leak": leak_record,
        "n_solid_nodes_total": int(solid.sum()),
        "n_solid_nodes_horn": int(solid_horn_nodes),
        "n_solid_nodes_full_equiv": int(solid_full_nodes),
    }


# --------------------------------------------------------------------------- sphere model

def build_sphere_model(radius_m: float, dx: float, span: str = "full",
                       margin_m: float | None = None, c_air: float = DEFAULT_C_AIR,
                       rho_air: float = DEFAULT_RHO_AIR,
                       wall_rho_ratio: float = DEFAULT_WALL_RHO_RATIO,
                       center: tuple[float, float, float] | None = None) -> dict:
    """A pulsating-sphere source on the same grid/box/run plumbing as ``build_model``.

    The domain is a cube centred on ``(0, 0, 0)`` with half-size ``radius + margin``;
    ``margin = max(0.5 c/8000, 4 dx)`` by default (the F-0 ka<=3 band tops out at 8 kHz).
    ``span='quarter'`` keeps the three rigid slab nodes behind ``x=0``/``y=0`` and the
    physical region ``x>=0, y>=0``; ``span='full'`` has no slab.

    The source is the node shell ``abs(r - radius) <= 0.5 dx`` (no node at ``r=0``), with
    a per-node radial unit direction (``source_ux/uy/uz`` of shape ``(n, 1)``, in
    ``np.argwhere`` C order; ``kwave_run.run_case`` reorders them to k-Wave's Fortran
    source-row order).  A node on a symmetry plane has unfold multiplicity 1 (it is shared
    with its image), a node off the plane has 2; the product over x and y reconstructs the
    full-sphere node count.
    The F-0 reference compares the discrete-shell monopole flux
    ``Q = U0 * dx**2 * sum(multiplicities)``; the continuous ``4 pi R**2`` formula is
    context only.

    ``center=None`` keeps the original centred model byte for byte.  An explicit
    ``center=(x0, y0, z0)`` places the whole shell there.  For ``span='quarter'`` every
    shell must stay clear of the symmetry planes (``min(cx) - radius > 1.5 dx`` and the
    same in ``y``), so the slab density transition cannot touch a source node; the
    centred default is the only source allowed to lie on ``x=0``/``y=0``.  The quarter
    model's source is then a whole sphere away from the slab, and the mirror planes
    unfold the field (four image copies), not the source mask.
    """
    if center is not None:
        return build_sphere_cluster_model(
            radius_m, dx, [center], span=span, margin_m=margin_m, c_air=c_air,
            rho_air=rho_air, wall_rho_ratio=wall_rho_ratio)
    if span not in ("full", "quarter"):
        raise ValueError("voxelize: span must be 'full' or 'quarter'")
    radius = float(radius_m)
    dx = float(dx)
    if not (np.isfinite(radius) and radius > 0.0):
        raise ValueError("voxelize: radius_m must be finite and positive")
    if not (np.isfinite(dx) and dx > 0.0):
        raise ValueError("voxelize: dx must be finite and positive")
    if margin_m is None:
        margin = max(0.5 * float(c_air) / BAND_LOW_HZ, 4.0 * dx)
    else:
        margin = float(margin_m)
    if not (np.isfinite(margin) and margin >= 0.0):
        raise ValueError("voxelize: margin_m must be finite and >= 0")
    half = radius + margin
    n_half = int(np.ceil(half / dx))
    # z_c = 0.25 dx: a sub-cell axial phase keeps the discrete shell area within 10 % of
    # the sphere area at this radius (R = 4.2 dx); x=0 and y=0 remain grid nodes so the
    # quarter mirror slab is exact.  z_c is the cube and sphere centre.
    z_center = 0.25 * dx
    if span == "full":
        origin = (-n_half * dx, -n_half * dx, z_center - n_half * dx + 0.25 * dx)
        shape = (2 * n_half + 1, 2 * n_half + 1, 2 * n_half + 1)
        i_sym = j_sym = 0
    else:
        origin = (-SLAB_NODES * dx, -SLAB_NODES * dx, z_center - n_half * dx + 0.25 * dx)
        shape = (SLAB_NODES + n_half + 1, SLAB_NODES + n_half + 1, 2 * n_half + 1)
        i_sym = j_sym = SLAB_NODES
    if min(shape) < 8:
        raise ValueError(f"voxelize: sphere grid {shape} is too small; reduce dx")
    xs = origin[0] + np.arange(shape[0]) * dx
    ys = origin[1] + np.arange(shape[1]) * dx
    zs = origin[2] + np.arange(shape[2]) * dx
    # Shell membership is tested at the node positions: the source must be mirror
    # symmetric about x=0/y=0 for the quarter model's unfold multiplicities to
    # reconstruct the full sphere exactly.  (A cell-centre shell overcounts/undercounts
    # asymmetrically at the mirror and its multiplicity sum does not reconstruct the
    # full count.)
    r2 = xs[:, None, None] ** 2 + ys[None, :, None] ** 2 + (zs[None, None, :] - z_center) ** 2
    shell = np.abs(np.sqrt(r2) - radius) <= 0.5 * dx
    if span == "quarter":
        shell[:i_sym, :, :] = False
        shell[:, :j_sym, :] = False
    idx = np.argwhere(shell)
    n = int(len(idx))
    if n == 0:
        raise ValueError(
            "voxelize: the sphere shell has no nodes; dx is too coarse for this radius")
    xyz = np.asarray(origin, dtype=float)[None, :] + idx.astype(float) * dx
    rel = xyz.copy()
    rel[:, 2] -= z_center
    r_source = np.sqrt((rel ** 2).sum(axis=1))
    if np.any(r_source <= 0.0):
        raise ValueError("voxelize: the sphere source shell contains r=0; increase radius")
    dirs = rel / r_source[:, None]
    source_mask = np.zeros(shape, dtype=bool)
    source_mask[idx[:, 0], idx[:, 1], idx[:, 2]] = True

    if span == "quarter":
        # 1 on a symmetry plane (shared with its image), 2 off it; product over x,y
        mx = np.where(np.abs(xyz[:, 0]) <= 1.0e-12, 1, 2)
        my = np.where(np.abs(xyz[:, 1]) <= 1.0e-12, 1, 2)
        multiplicities = (mx * my).astype(np.int32)
    else:
        multiplicities = np.ones(n, dtype=np.int32)
    source_area = n * dx ** 2
    exact_area = 4.0 * np.pi * radius ** 2 if span == "full" else np.pi * radius ** 2
    full_exact_area = 4.0 * np.pi * radius ** 2
    unfolded_area = float(multiplicities.sum()) * dx ** 2
    discrete_mean = float(r_source.mean())
    solid = build_slab(shape, i_sym, j_sym) if span == "quarter" else np.zeros(shape, bool)
    density_ratio = 1.0 + (float(wall_rho_ratio) - 1.0) * np.asarray(solid, bool)
    ii, jj, kk = idx[:, 0], idx[:, 1], idx[:, 2]
    k_face = np.maximum(0, kk - 1)
    src_density = density_ratio[ii, jj, kk]
    face_density = 0.5 * (density_ratio[ii, jj, k_face] + density_ratio[ii, jj, kk])
    if span == "quarter":
        box = {"i0": i_sym, "i1": shape[0] - 3, "j0": j_sym, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    else:
        box = {"i0": 2, "i1": shape[0] - 3, "j0": 2, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    if not (box["i0"] < box["i1"] and box["j0"] < box["j1"] and box["k0"] < box["k1"]):
        raise ValueError(f"voxelize: sphere Kirchhoff box is degenerate for shape {shape}")
    z_center_index = int(np.argmin(np.abs(zs - z_center)))
    source_info = {
        "kind": "pulsating_sphere", "radius_m": float(radius),
        "shell_sampling": "cell_centre", "cell_offset_dx": 0.5,
        "source_nodes": int(n), "source_area_m2": float(source_area),
        "exact_area_m2": float(exact_area),
        "source_area_fraction": float(source_area / exact_area) if exact_area else None,
        "unfolded_multiplicity_area_m2": float(unfolded_area),
        "unfolded_area_fraction": (float(unfolded_area / full_exact_area)
                                   if full_exact_area else None),
        "multiplicity_sum": int(multiplicities.sum()),
        "multiplicities": multiplicities,
        "nominal_radius_m": float(radius),
        "discrete_radius_mean_m": discrete_mean,
        "discrete_radius_min_m": float(r_source.min()),
        "discrete_radius_max_m": float(r_source.max()),
        "radius_error_mean_m": float(discrete_mean - radius),
        "shell_half_width_m": float(0.5 * dx),
        "z_center_m": float(z_center),
        "source_mask_density_max_ratio": float(src_density.max()),
        "source_mask_density_mean_ratio": float(src_density.mean()),
        "uz_face_density_max_ratio": float(face_density.max()),
        "uz_face_density_mean_ratio": float(face_density.mean()),
        "wall_rho_ratio": float(wall_rho_ratio),
        "direction": "radial outward per node; source_ux/uy/uz shape (n, 1)",
    }
    return {
        "schema": "fdtd_sphere_model_v1",
        "mesh_path": None,
        "span": span,
        "source_kind": "pulsating_sphere",
        "source_mode": "per_node_radial",
        "dx_m": dx,
        "origin_m": tuple(float(v) for v in origin),
        "shape": tuple(int(v) for v in shape),
        "i_sym": int(i_sym),
        "j_sym": int(j_sym),
        "solid_mask": solid,
        "slab_mask": solid.copy(),
        "source_mask": source_mask,
        "source_ux": dirs[:, [0]].copy(),
        "source_uy": dirs[:, [1]].copy(),
        "source_uz": dirs[:, [2]].copy(),
        "source_nodes": int(n),
        "source_multiplicities": multiplicities,
        "source_info": source_info,
        "source_plane_index": int(z_center_index),
        "source_radius_m": float(radius),
        "source_z_m": float(z_center),
        "z_center_m": float(z_center),
        "source_area_m2": float(source_area),
        "exact_area_m2": float(exact_area),
        "source_area_fraction": source_info["source_area_fraction"],
        "unfolded_multiplicity_area_m2": float(unfolded_area),
        "unfolded_area_fraction": source_info["unfolded_area_fraction"],
        "multiplicity_sum": int(multiplicities.sum()),
        "nominal_radius_m": float(radius),
        "discrete_radius_mean_m": discrete_mean,
        "discrete_radius_min_m": source_info["discrete_radius_min_m"],
        "discrete_radius_max_m": source_info["discrete_radius_max_m"],
        "radius_error_mean_m": source_info["radius_error_mean_m"],
        "shell_half_width_m": float(0.5 * dx),
        "domain_half_size_m": float(n_half * dx),
        "margin_m": float(margin),
        "box": box,
        "c_air": float(c_air),
        "rho_air": float(rho_air),
        "wall_rho_ratio": float(wall_rho_ratio),
        "seed": 0,
        "offset_m": (0.0, 0.0, 0.0),
        "ppw": None,
        "fmax_hz": None,
    }


def _sphere_centres_array(centers) -> np.ndarray:
    """Normalise a centre or a sequence of centres to a finite ``(n, 3)`` array."""
    arr = np.asarray(centers, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.ndim != 2 or arr.shape[1] != 3 or arr.shape[0] == 0:
        raise ValueError("voxelize: centers must be a non-empty sequence of (x, y, z)")
    if not np.all(np.isfinite(arr)):
        raise ValueError("voxelize: centers must be finite")
    return arr


def _validate_sphere_centres(centres: np.ndarray, radius: float, dx: float,
                             span: str) -> None:
    """Reject overlapping shell envelopes and quarter centres touching a plane."""
    for a in range(len(centres)):
        for b in range(a + 1, len(centres)):
            distance = float(np.linalg.norm(centres[a] - centres[b]))
            if distance <= 2.0 * radius + dx:
                raise ValueError(
                    f"voxelize: sphere shell envelopes overlap at centres {a} and {b}: "
                    f"distance {distance:.6g} m <= 2*radius + dx "
                    f"= {2.0 * radius + dx:.6g} m")
    if span == "quarter":
        min_x = float(centres[:, 0].min())
        min_y = float(centres[:, 1].min())
        if min_x - radius <= 1.5 * dx or min_y - radius <= 1.5 * dx:
            raise ValueError(
                "voxelize: a quarter off-axis sphere must stay clear of the symmetry "
                f"planes: min(cx) - radius = {min_x - radius:.6g} m and min(cy) - radius "
                f"= {min_y - radius:.6g} m must both exceed 1.5*dx = {1.5 * dx:.6g} m")


def build_sphere_cluster_model(radius_m: float, dx: float, centers, *,
                               span: str = "full", margin_m: float | None = None,
                               c_air: float = DEFAULT_C_AIR,
                               rho_air: float = DEFAULT_RHO_AIR,
                               wall_rho_ratio: float = DEFAULT_WALL_RHO_RATIO) -> dict:
    """A union of identical pulsating-sphere shells at explicit centres.

    Each shell is the same node set ``abs(|x - c| - radius) <= 0.5 dx`` with a per-node
    radial direction from its own centre.  The shells must be disjoint envelopes
    (``|c_a - c_b| > 2 radius + dx``), so one source mask holds every node exactly once.
    For ``span='quarter'`` every centre must satisfy ``cx - radius > 1.5 dx`` and
    ``cy - radius > 1.5 dx``: the whole shells sit in the physical ``x>=0, y>=0`` region
    and the mirror planes unfold the field (four image copies), not the source mask.

    The domain is the smallest symmetric box enclosing every centre plus
    ``radius + margin``; the Kirchhoff box is two nodes inside the open faces, as in
    ``build_sphere_model``.  The model dict carries the same keys as
    ``build_sphere_model`` plus ``source_centers_m``, ``source_center_count`` and
    ``source_nodes_per_center``.
    """
    if span not in ("full", "quarter"):
        raise ValueError("voxelize: span must be 'full' or 'quarter'")
    radius = float(radius_m)
    dx = float(dx)
    if not (np.isfinite(radius) and radius > 0.0):
        raise ValueError("voxelize: radius_m must be finite and positive")
    if not (np.isfinite(dx) and dx > 0.0):
        raise ValueError("voxelize: dx must be finite and positive")
    centres = _sphere_centres_array(centers)
    _validate_sphere_centres(centres, radius, dx, span)
    if margin_m is None:
        margin = max(0.5 * float(c_air) / BAND_LOW_HZ, 4.0 * dx)
    else:
        margin = float(margin_m)
    if not (np.isfinite(margin) and margin >= 0.0):
        raise ValueError("voxelize: margin_m must be finite and >= 0")

    half = np.abs(centres).max(axis=0) + radius + margin
    n_x, n_y, n_z = (int(np.ceil(float(v) / dx)) for v in half)
    if span == "full":
        origin = (-n_x * dx, -n_y * dx, 0.25 * dx - n_z * dx)
        shape = (2 * n_x + 1, 2 * n_y + 1, 2 * n_z + 1)
        i_sym = j_sym = 0
    else:
        origin = (-SLAB_NODES * dx, -SLAB_NODES * dx, 0.25 * dx - n_z * dx)
        shape = (SLAB_NODES + n_x + 1, SLAB_NODES + n_y + 1, 2 * n_z + 1)
        i_sym = j_sym = SLAB_NODES
    if min(shape) < 8:
        raise ValueError(f"voxelize: sphere grid {shape} is too small; reduce dx")

    xs = origin[0] + np.arange(shape[0]) * dx
    ys = origin[1] + np.arange(shape[1]) * dx
    zs = origin[2] + np.arange(shape[2]) * dx
    source_mask = np.zeros(shape, dtype=bool)
    owner = np.full(shape, -1, dtype=np.int32)
    counts: list[int] = []
    for ic, centre in enumerate(centres):
        r2 = ((xs[:, None, None] - centre[0]) ** 2
              + (ys[None, :, None] - centre[1]) ** 2
              + (zs[None, None, :] - centre[2]) ** 2)
        shell = np.abs(np.sqrt(r2) - radius) <= 0.5 * dx
        if span == "quarter":
            shell[:i_sym, :, :] = False
            shell[:, :j_sym, :] = False
        if np.any(shell & source_mask):
            raise ValueError(
                "voxelize: sphere shell envelopes overlap on the grid; the centres "
                "are too close for this dx")
        source_mask |= shell
        owner[shell] = ic
        counts.append(int(shell.sum()))
    idx = np.argwhere(source_mask)
    n = int(len(idx))
    if n == 0:
        raise ValueError(
            "voxelize: the sphere shell has no nodes; dx is too coarse for this radius")
    xyz = np.asarray(origin, dtype=float)[None, :] + idx.astype(float) * dx
    own = owner[idx[:, 0], idx[:, 1], idx[:, 2]]
    rel = xyz - centres[own]
    r_source = np.sqrt((rel ** 2).sum(axis=1))
    if np.any(r_source <= 0.0):
        raise ValueError("voxelize: the sphere source shell contains r=0; increase radius")
    dirs = rel / r_source[:, None]

    # Whole shells, all away from the symmetry planes: every node is one physical source.
    # The quarter field unfolding is a property of the recorded box, not of this mask.
    multiplicities = np.ones(n, dtype=np.int32)
    source_area = n * dx ** 2
    exact_area = float(len(centres)) * 4.0 * np.pi * radius ** 2
    unfolded_area = float(multiplicities.sum()) * dx ** 2
    discrete_mean = float(r_source.mean())
    solid = build_slab(shape, i_sym, j_sym) if span == "quarter" else np.zeros(shape, bool)
    density_ratio = 1.0 + (float(wall_rho_ratio) - 1.0) * np.asarray(solid, bool)
    ii, jj, kk = idx[:, 0], idx[:, 1], idx[:, 2]
    k_face = np.maximum(0, kk - 1)
    src_density = density_ratio[ii, jj, kk]
    face_density = 0.5 * (density_ratio[ii, jj, k_face] + density_ratio[ii, jj, kk])
    if span == "quarter":
        box = {"i0": i_sym, "i1": shape[0] - 3, "j0": j_sym, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    else:
        box = {"i0": 2, "i1": shape[0] - 3, "j0": 2, "j1": shape[1] - 3,
               "k0": 2, "k1": shape[2] - 3}
    if not (box["i0"] < box["i1"] and box["j0"] < box["j1"] and box["k0"] < box["k1"]):
        raise ValueError(f"voxelize: sphere Kirchhoff box is degenerate for shape {shape}")

    z_center = float(centres[:, 2].mean())
    z_center_index = int(np.argmin(np.abs(zs - z_center)))
    source_kind = ("pulsating_sphere" if len(centres) == 1
                   else "pulsating_sphere_cluster")
    source_info = {
        "kind": source_kind, "radius_m": float(radius),
        "shell_sampling": "node_shell", "cell_offset_dx": 0.0,
        "source_nodes": int(n), "source_area_m2": float(source_area),
        "exact_area_m2": float(exact_area),
        "source_area_fraction": float(source_area / exact_area) if exact_area else None,
        "unfolded_multiplicity_area_m2": float(unfolded_area),
        "unfolded_area_fraction": (float(unfolded_area / exact_area)
                                   if exact_area else None),
        "multiplicity_sum": int(multiplicities.sum()),
        "multiplicities": multiplicities,
        "nominal_radius_m": float(radius),
        "discrete_radius_mean_m": discrete_mean,
        "discrete_radius_min_m": float(r_source.min()),
        "discrete_radius_max_m": float(r_source.max()),
        "radius_error_mean_m": float(discrete_mean - radius),
        "shell_half_width_m": float(0.5 * dx),
        "z_center_m": float(z_center),
        "source_mask_density_max_ratio": float(src_density.max()),
        "source_mask_density_mean_ratio": float(src_density.mean()),
        "uz_face_density_max_ratio": float(face_density.max()),
        "uz_face_density_mean_ratio": float(face_density.mean()),
        "wall_rho_ratio": float(wall_rho_ratio),
        "source_centers_m": centres.tolist(),
        "source_center_count": int(len(centres)),
        "source_nodes_per_center": counts,
        "source_shell_disjoint": True,
        "field_unfolding": ("quarter box mirrors the field to four image copies"
                            if span == "quarter" else "full box, no unfolding"),
        "direction": ("radial outward per node from its own centre; "
                      "source_ux/uy/uz shape (n, 1)"),
    }
    return {
        "schema": "fdtd_sphere_model_v1",
        "mesh_path": None,
        "span": span,
        "source_kind": source_kind,
        "source_mode": "per_node_radial",
        "dx_m": dx,
        "origin_m": tuple(float(v) for v in origin),
        "shape": tuple(int(v) for v in shape),
        "i_sym": int(i_sym),
        "j_sym": int(j_sym),
        "solid_mask": solid,
        "slab_mask": solid.copy(),
        "source_mask": source_mask,
        "source_ux": dirs[:, [0]].copy(),
        "source_uy": dirs[:, [1]].copy(),
        "source_uz": dirs[:, [2]].copy(),
        "source_nodes": int(n),
        "source_multiplicities": multiplicities,
        "source_info": source_info,
        "source_plane_index": int(z_center_index),
        "source_radius_m": float(radius),
        "source_z_m": float(z_center),
        "z_center_m": float(z_center),
        "source_area_m2": float(source_area),
        "exact_area_m2": float(exact_area),
        "source_area_fraction": source_info["source_area_fraction"],
        "unfolded_multiplicity_area_m2": float(unfolded_area),
        "unfolded_area_fraction": source_info["unfolded_area_fraction"],
        "multiplicity_sum": int(multiplicities.sum()),
        "nominal_radius_m": float(radius),
        "discrete_radius_mean_m": discrete_mean,
        "discrete_radius_min_m": source_info["discrete_radius_min_m"],
        "discrete_radius_max_m": source_info["discrete_radius_max_m"],
        "radius_error_mean_m": source_info["radius_error_mean_m"],
        "shell_half_width_m": float(0.5 * dx),
        "domain_half_size_m": float(max(n_x, n_y, n_z) * dx),
        "margin_m": float(margin),
        "box": box,
        "c_air": float(c_air),
        "rho_air": float(rho_air),
        "wall_rho_ratio": float(wall_rho_ratio),
        "seed": 0,
        "offset_m": (0.0, 0.0, 0.0),
        "ppw": None,
        "fmax_hz": None,
        "source_centers_m": centres.copy(),
        "source_nodes_per_center": counts,
        "source_center_count": int(len(centres)),
    }


def sphere_result_line(model: dict) -> str:
    """One-line discrete-shell sphere accounting for F-0/F-1."""
    info = model["source_info"]
    box = model["box"]

    def frac(value):
        return "None" if value is None else f"{value:.6f}"

    return (f"RESULT_SPHERE status=ok span={model['span']} dx_mm={model['dx_m']*1e3:.4f} "
            f"shape={model['shape'][0]}x{model['shape'][1]}x{model['shape'][2]} "
            f"source_nodes={info['source_nodes']} "
            f"source_area_mm2={info['source_area_m2']*1e6:.3f} "
            f"exact_area_mm2={info['exact_area_m2']*1e6:.3f} "
            f"area_fraction={frac(info['source_area_fraction'])} "
            f"unfolded_area_mm2={info['unfolded_multiplicity_area_m2']*1e6:.3f} "
            f"unfolded_fraction={frac(info['unfolded_area_fraction'])} "
            f"mult_sum={info['multiplicity_sum']} "
            f"box={box['i0']}:{box['i1']},{box['j0']}:{box['j1']},"
            f"{box['k0']}:{box['k1']} "
            f"nominal_radius_mm={info['nominal_radius_m']*1e3:.4f} "
            f"discrete_radius_mean_mm={info['discrete_radius_mean_m']*1e3:.4f} "
            f"radius_error_mm={info['radius_error_mean_m']*1e3:.4f} "
            f"mask_rho_max={info.get('source_mask_density_max_ratio', float('nan')):.6f} "
            f"mask_rho_mean={info.get('source_mask_density_mean_ratio', float('nan')):.6f} "
            f"uz_face_rho_max={info.get('uz_face_density_max_ratio', float('nan')):.6f} "
            f"uz_face_rho_mean={info.get('uz_face_density_mean_ratio', float('nan')):.6f}")


# --------------------------------------------------------------------------- CLI

def source_result_line(model: dict) -> str:
    """One-line source accounting (quarter region, matching ``source_nodes``)."""
    info = model["source_info"]
    mesh = Path(str(model["mesh_path"])).stem
    fraction = info.get("source_area_fraction")
    return (f"RESULT_SOURCE status=ok mesh={mesh} span={model['span']} "
            f"dx_mm={model['dx_m']*1e3:.4f} disc={info['disc_nodes']} "
            f"disc_full={info['disc_nodes_full']} source={info['source_nodes']} "
            f"solid={info['solid_nodes_on_plane']} area_fraction="
            f"{'None' if fraction is None else f'{fraction:.6f}'} "
            f"source_area_mm2={info['source_area_m2']*1e6:.3f} "
            f"disc_area_mm2={info['disc_area_m2']*1e6:.3f} "
            f"plane_shift={info['plane_shift']} z_mm={info['z_m']*1e3:.4f} "
            f"plane_ratio={info.get('max_density_plane_ratio', float('nan')):.6f} "
            f"face_ratio={info.get('max_density_staggered_face_ratio', float('nan')):.6f} "
            f"stack_ratio={info.get('max_density_stack_ratio', float('nan')):.6f} "
            f"mask_rho_max={info.get('source_mask_density_max_ratio', float('nan')):.6f} "
            f"mask_rho_mean={info.get('source_mask_density_mean_ratio', float('nan')):.6f} "
            f"uz_face_rho_max={info.get('uz_face_density_max_ratio', float('nan')):.6f} "
            f"uz_face_rho_mean={info.get('uz_face_density_mean_ratio', float('nan')):.6f} "
            f"clearance={info.get('clearance_air_nodes', -1)} "
            f"criterion={'met' if info.get('criterion_met') else 'not_met'}")


def leak_result_line(model: dict) -> str:
    """One-line leak result with the cap geometry and the volume ratio."""
    leak = model["leak"]
    cap = model.get("mouth_cap", {})
    mesh = Path(str(model["mesh_path"])).stem
    return (f"RESULT_LEAK status={leak['status']} mesh={mesh} span={model['span']} "
            f"dx_mm={model['dx_m']*1e3:.4f} method={cap.get('method', '-')} "
            f"cap_area_m2={cap.get('area_m2', float('nan')):.6f} "
            f"cap_triangles={cap.get('triangles', -1)} "
            f"cap_nodes={cap.get('quarter_nodes', -1)} "
            f"cavity_nodes={leak['cavity_nodes']} "
            f"reached={','.join(leak['reached_faces']) or '-'} "
            f"volume_ratio={model['volume_ratio_voxel_over_mesh']:.6f} "
            f"seal_layers={model['thickening']['seal_growth']['applied_layers']}")


def _print_result(model: dict) -> None:
    leak = model["leak"]
    print(f"RESULT_VOXEL status=ok span={model['span']} grid={model['shape'][0]}x"
          f"{model['shape'][1]}x{model['shape'][2]} dx_mm={model['dx_m']*1e3:.4f}")
    print(f"RESULT_VOXEL volume mesh={model['mesh_volume_m3']:.6e} voxel="
          f"{model['voxel_solid_volume_m3']:.6e} ratio="
          f"{model['volume_ratio_voxel_over_mesh']:.4f} within_2pct="
          f"{model['volume_within_2pct']}")
    print(f"RESULT_VOXEL solid_nodes={model['n_solid_nodes_horn']} slab_nodes="
          f"{int(model['slab_mask'].sum())} source_nodes={int(model['source_mask'].sum())}")
    print(f"RESULT_VOXEL solid_mode={model['thickening']['solid_mode']} "
          f"mean_wall_mm={None if model['thickening']['mean_wall_thickness_m'] is None else model['thickening']['mean_wall_thickness_m']*1e3}")
    print(f"RESULT_VOXEL leak={leak['status']} reached={','.join(leak['reached_faces']) or '-'} "
          f"reason={leak['reason'] or '-'}")
    print(f"RESULT_VOXEL mouth_planar={model['mouth_plane']['planar']} "
          f"mouth_z_span_m={model['mouth_plane']['top_z_span_m']:.5f} "
          f"max_out_of_plane_m={model['mouth_plane']['max_out_of_plane_m']:.5f}")
    print(leak_result_line(model))
    print(source_result_line(model))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Voxelize the HornFab solid for the k-Wave spike")
    parser.add_argument("--mesh", required=True, help="archived surface .msh (metres)")
    parser.add_argument("--ppw", type=float, default=None, help="points per wavelength at --fmax")
    parser.add_argument("--fmax", type=float, default=DEFAULT_FMAX_HZ, dest="fmax_hz")
    parser.add_argument("--dx", type=float, default=None, help="cell size in metres (overrides --ppw)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--span", choices=("quarter", "full"), default="quarter")
    parser.add_argument("--margin-m", type=float, default=None)
    parser.add_argument("--wall-seal-layers", type=int, default=0)
    parser.add_argument("--wall-rho-ratio", type=float, default=DEFAULT_WALL_RHO_RATIO)
    parser.add_argument("--throat-radius-mm", type=float, default=None)
    parser.add_argument("--throat-z-mm", type=float, default=None)
    parser.add_argument("--out", required=True, help="output .npz")
    args = parser.parse_args(argv)
    if args.dx is not None:
        dx = float(args.dx)
    elif args.ppw is not None:
        dx = DEFAULT_C_AIR / (float(args.ppw) * float(args.fmax_hz))
    else:
        parser.error("one of --dx or --ppw is required")
    model = build_model(
        args.mesh, dx=dx, seed=args.seed, span=args.span, margin_m=args.margin_m,
        wall_seal_layers=args.wall_seal_layers, wall_rho_ratio=args.wall_rho_ratio,
        throat_radius_m=None if args.throat_radius_mm is None else args.throat_radius_mm * 1e-3,
        throat_z_m=None if args.throat_z_mm is None else args.throat_z_mm * 1e-3,
    )
    payload = {k: v for k, v in model.items()
               if k not in ("solid_mask", "leak_solid_mask", "slab_mask", "source_mask")}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out,
        solid_mask=model["solid_mask"], leak_solid_mask=model["leak_solid_mask"],
        slab_mask=model["slab_mask"], source_mask=model["source_mask"],
        metadata=np.array(json.dumps(payload, sort_keys=True, default=str)),
    )
    _print_result(model)
    print(f"RESULT_VOXEL out={out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

