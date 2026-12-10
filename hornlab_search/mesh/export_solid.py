"""Printable solid export for point-grid (GRID) horn designs (build lane A, 2026-12-08).

The solver mesh of a point-grid horn is an acoustic surface: its throat is closed by the
source cap and it has no driver mount.  This module turns the generator's *own* structured
point grid into a printable part, without touching ``design/generators/`` (those files are
fingerprinted into saved horns):

* the inner wall is an interpolating tensor-product B-spline through the generator's points,
  built with the mesher's own surface fit (``hornlab_mesher.builders._occ``) so the printed
  inner surface is the surface the solver actually meshed;
* the outer wall is the generator's ``grid_outer_points`` offset at a chosen wall thickness
  (the inner surface is never moved when the wall is thickened);
* the wall is a real solid: inner sheet, outer sheet, and the annular throat/mouth end faces
  (the bore stays open);
* a rear driver flange is added from the driver catalog when the brief names a driver whose
  mounting pattern is published; otherwise a plain flange plate is exported without bolt
  holes and the reason is recorded;
* the part is split into closed glued sections that fit a print bed, and each section is
  written as STEP + binary STL.

The construction uses only public geometry helpers plus the mesher's pinned surface fit; it
is not a mesher, solver or gmsh writer.

Units are millimetres throughout (the saved grid, the catalog and the STEP/STL outputs).
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

DEFAULT_WALL_MM = 3.0
DEFAULT_BED_MM = 250.0
#: Driver-flange plate: 8 mm thick and 8 mm of rim beyond the bolt circle.  These are the
#: only two flange numbers that are a design choice rather than a catalog value.
FLANGE_THICKNESS_MM = 8.0
FLANGE_RIM_MARGIN_MM = 8.0
#: The driver face sits 0.1 mm behind the throat plane.  At exactly z = 0 the flange face is
#: coplanar with the wall's throat end face, and OCC's boolean leaves a self-intersecting
#: sliver on some horns (FAV-003); a 0.1 mm gasket recess removes the tangency and is a
#: normal compression-driver interface detail.
FLANGE_FRONT_RECESS_MM = 0.1
#: A no-holes flange still has to be big enough to drill a normal 1.4-inch / 2-inch driver
#: pattern later.  102 mm PCD is the catalog's common pattern for both exit sizes; the plate
#: is sized to it but the holes are not cut.
DEFAULT_FLANGE_PCD_MM = 102.0
#: ISO 273 medium clearance for the catalog's metric threads.
CLEARANCE_MM = {5.0: 5.5, 6.0: 6.6, 8.0: 9.0}
FACE_TOL_MM = 1e-7
SEW_TOL_MM = 1e-5

#: Brief token -> catalog entry for the *named* driver.  A brief that names no specific
#: driver (the 2-inch study briefs say so in their own header) exports a flange plate with
#: no bolt holes.  The catalog is read-only input from the main checkout.
DRIVER_BY_BRIEF_TOKEN = {"hf1440": "faitalpro_hf1440_8.yaml"}

TARGET_P95_MM = 0.2
TARGET_MAX_MM = 0.5


class GridSolidError(RuntimeError):
    """A GRID design could not be turned into a printable solid, with the reason in the text."""


# ------------------------------------------------------------------ grid regeneration


def is_grid_design(design) -> bool:
    """True when ``design.params`` carries the GRID block this module exports."""
    return isinstance(getattr(design, "params", None), dict) and "grid" in design.params


def regenerate_grid(design, cfg) -> tuple[np.ndarray, dict]:
    """Re-derive the recorded reduced grid exactly as ``mesh/build.py`` does.

    Returns the generator's ``(n_phi, n_s + 1, 3)`` millimetre grid and its meta.  The brief
    comes from ``cfg`` (the run/config carries the embedded brief); a missing brief is refused
    with a plain message because the recipe alone cannot be re-evaluated.
    """
    from ..design.generators import grid as grid_mod
    from ..design.generators.registry import GeneratorError

    block = design.params["grid"]
    brief = getattr(cfg, "brief", None)
    if not brief:
        raise GridSolidError(
            "a GRID design needs the config's embedded brief (driver exit + envelope) to "
            "re-derive its geometry; this config was loaded without it")
    knobs = block.get("knobs") or {}
    try:
        if "rows" in block:
            spec = {k: v for k, v in block.items() if k != "knobs"}
            return grid_mod.rows_grid_points(spec, knobs, brief)
        spec = {k: block[k] for k in (*grid_mod.GRID_SPEC_KEYS, *grid_mod.GRID_OPTIONAL_BLOCK_KEYS)
                if k in block}
        return grid_mod.grid_points(
            spec, knobs, brief,
            legacy_depth_limits="uncapped_span_mm" not in spec)
    except GeneratorError as exc:
        raise GridSolidError(f"grid regeneration failed: {exc}") from exc


def grid_span(meta: dict) -> tuple[str, bool, bool, bool]:
    """``(row_span, half, half_xz, closed)`` from the grid meta (single source, no guessing)."""
    half = bool(meta.get("half_model", False))
    span = str(meta.get("row_span") or meta.get("span") or "quarter")
    half_xz = span == "half_xz"
    closed = (not bool(meta.get("quarter", True))) and not half and not half_xz
    return span, half, half_xz, closed


def outer_grid(inner: np.ndarray, wall_mm: float, *, span: str, half: bool,
               half_xz: bool, closed: bool, check: bool = True) -> np.ndarray:
    """The generator's explicit outer shell for the reduced grid at ``wall_mm``."""
    from ..design.generators import grid as grid_mod

    return grid_mod.grid_outer_points(
        inner, wall_mm, half=half, half_xz=half_xz, full=closed, check=check)


# ------------------------------------------------------------------ B-rep surfaces


def _surface_fit():
    """The mesher's pinned interpolating surface fit (single source with the solver mesh)."""
    try:
        from hornlab_mesher.builders._occ import (  # noqa: PLC0415 - optional pinned package
            grid_v_parameters, interpolating_surface_poles)
    except Exception as exc:  # noqa: BLE001 - any import shape change is the same failure
        raise GridSolidError(
            "the pinned mesher's surface-fit helpers are unavailable; cannot build the "
            "solved inner surface (see tests/test_mesh_pin.py)") from exc
    return grid_v_parameters, interpolating_surface_poles


def bspline_surface_face(points: np.ndarray):
    """One OCC face interpolating the reduced ``(n_phi, n_len, 3)`` grid.

    Mirrors ``hornlab_mesher.builders._occ.add_bspline_patch`` for the single patch a
    reduced (quarter/half) grid gets: cubic in both directions, clamped, chord-length
    parameterisation shared along the length direction.
    """
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.Geom import Geom_BSplineSurface
    from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
    from OCP.gp import gp_Pnt

    grid_v_parameters, interpolating_surface_poles = _surface_fit()
    arr = np.ascontiguousarray(np.asarray(points, dtype=float))
    n_phi, n_len = arr.shape[:2]
    grid = np.ascontiguousarray(arr.transpose(1, 0, 2))          # (n_len, n_phi, 3)
    deg_u = min(3, max(1, n_phi - 1))
    deg_v = min(3, max(1, n_len - 1))
    v_params = grid_v_parameters(arr, closed=None)
    poles, (ku, mu), (kv, mv) = interpolating_surface_poles(
        grid, degree_u=deg_u, degree_v=deg_v, v_params=v_params)

    pnts = Array2_gp_Pnt(1, n_phi, 1, n_len)
    for jv in range(n_len):
        for iu in range(n_phi):
            x, y, z = poles[jv, iu]
            pnts.SetValue(iu + 1, jv + 1, gp_Pnt(float(x), float(y), float(z)))
    uk = Array1_double(1, len(ku))
    um = Array1_int(1, len(mu))
    vk = Array1_double(1, len(kv))
    vm = Array1_int(1, len(mv))
    for i, value in enumerate(ku, 1):
        uk.SetValue(i, value)
    for i, value in enumerate(mu, 1):
        um.SetValue(i, value)
    for i, value in enumerate(kv, 1):
        vk.SetValue(i, value)
    for i, value in enumerate(mv, 1):
        vm.SetValue(i, value)
    surface = Geom_BSplineSurface(pnts, uk, vk, um, vm, deg_u, deg_v, False, False)
    from build123d import Face

    return Face(BRepBuilderAPI_MakeFace(surface, FACE_TOL_MM).Face())


def _edge_endpoints(edge) -> tuple[np.ndarray, np.ndarray]:
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    curve = BRepAdaptor_Curve(edge)
    a, b = curve.FirstParameter(), curve.LastParameter()
    p0, p1 = curve.Value(a), curve.Value(b)
    return (np.array([p0.X(), p0.Y(), p0.Z()]), np.array([p1.X(), p1.Y(), p1.Z()]))


def _face_edges(face) -> list:
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    edges = []
    explorer = TopExp_Explorer(getattr(face, "wrapped", face), TopAbs_EDGE)
    while explorer.More():
        edges.append(TopoDS.Edge(explorer.Current()))
        explorer.Next()
    return edges


def _find_edge(edges, p0, p1, *, tol=1e-3):
    for edge in edges:
        a, b = _edge_endpoints(edge)
        if (np.linalg.norm(a - p0) < tol and np.linalg.norm(b - p1) < tol) or (
                np.linalg.norm(a - p1) < tol and np.linalg.norm(b - p0) < tol):
            return edge
    raise GridSolidError("a wall patch boundary edge could not be matched to the grid corners")


def _ruled_face(edge_a, edge_b):
    """The end/annulus face ruled between two boundary curves of the inner/outer sheets."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    sections = BRepOffsetAPI_ThruSections(False, True, 1e-6)
    sections.CheckCompatibility(False)
    sections.AddWire(BRepBuilderAPI_MakeWire(edge_a).Wire())
    sections.AddWire(BRepBuilderAPI_MakeWire(edge_b).Wire())
    sections.Build()
    if not sections.IsDone():
        raise GridSolidError("OCC could not rule the wall end face between its two rings")
    explorer = TopExp_Explorer(sections.Shape(), TopAbs_FACE)
    faces = []
    while explorer.More():
        faces.append(TopoDS.Face(explorer.Current()))
        explorer.Next()
    if len(faces) != 1:
        raise GridSolidError(f"the wall end face rule produced {len(faces)} faces, expected 1")
    return faces[0]


def wall_solid_from_grid(inner: np.ndarray, outer: np.ndarray, span: str):
    """The reduced wall solid: inner sheet, outer sheet, throat/mouth annuli, symmetry cuts.

    Returns ``(solid, inner_face)``.  The solid is closed and its only throat/mouth faces
    are the annular bands between the inner and outer rings, so the bore is open.
    """
    from build123d import Solid
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.TopoDS import TopoDS

    if span not in ("quarter", "half", "half_xz"):
        raise GridSolidError(
            f"span {span!r} is not supported for printable export (quarter/half/half_xz "
            "are; a full-span grid has no reduced cut planes to close the solid on)")

    inner_face = bspline_surface_face(inner)
    outer_face = bspline_surface_face(outer)
    inner_edges = _face_edges(inner_face)
    outer_edges = _face_edges(outer_face)

    i00, i10, i01, i11 = inner[0, 0], inner[-1, 0], inner[0, -1], inner[-1, -1]
    o00, o10, o01, o11 = outer[0, 0], outer[-1, 0], outer[0, -1], outer[-1, -1]
    faces = [
        inner_face,
        outer_face,
        _ruled_face(_find_edge(inner_edges, i00, i10), _find_edge(outer_edges, o00, o10)),
        _ruled_face(_find_edge(inner_edges, i01, i11), _find_edge(outer_edges, o01, o11)),
        _ruled_face(_find_edge(inner_edges, i00, i01), _find_edge(outer_edges, o00, o01)),
        _ruled_face(_find_edge(inner_edges, i10, i11), _find_edge(outer_edges, o10, o11)),
    ]
    sewing = BRepBuilderAPI_Sewing(SEW_TOL_MM)
    for face in faces:
        sewing.Add(getattr(face, "wrapped", face))
    sewing.Perform()
    if sewing.NbFreeEdges():
        raise GridSolidError(
            f"the wall shell has {sewing.NbFreeEdges()} free edges after sewing; refusing "
            "to call it watertight")
    if sewing.NbMultipleEdges():
        raise GridSolidError(
            f"the wall shell has {sewing.NbMultipleEdges()} multiple edges after sewing")
    shell = TopoDS.Shell(sewing.SewedShape())
    solid = Solid(BRepBuilderAPI_MakeSolid(shell).Solid())
    if solid.volume < 0:                     # sewn face orientation is inward on this route
        solid = Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(shell.Reversed())).Solid())
    return solid, inner_face


def mirror_to_full(solid, span: str):
    """Expand a reduced wall solid about the grid meta's own symmetry planes."""
    from build123d import Plane

    if span == "quarter":
        parts = [solid, solid.mirror(Plane.YZ), solid.mirror(Plane.XZ),
                 solid.mirror(Plane.YZ).mirror(Plane.XZ)]
    elif span == "half":                     # x >= 0, mirror plane yz (x = 0)
        parts = [solid, solid.mirror(Plane.YZ)]
    elif span == "half_xz":                   # y >= 0, mirror plane xz (y = 0)
        parts = [solid, solid.mirror(Plane.XZ)]
    else:
        raise GridSolidError(f"cannot mirror span {span!r}")
    if len(parts) == 1:
        return solid
    return parts[0].fuse(*parts[1:], glue=False, tol=1e-6).clean()


# ------------------------------------------------------------------ driver flange


def catalog_root() -> Path:
    """The read-only driver catalog beside this checkout."""
    return Path(__file__).resolve().parents[2] / "drivers" / "catalog"


_MOUNTING_RE = re.compile(
    r"(?P<count>\d+)\s*x\s*M(?P<thread>\d+(?:\.\d+)?)\s*on\s*(?P<pcd>\d+(?:\.\d+)?)\s*mm\s*PCD",
    re.IGNORECASE)


def driver_interface(brief_name: str, throat_radius_mm: float, *,
                     root: Path | None = None) -> dict[str, Any]:
    """Driver exit/bolt-circle facts for the brief's named driver, or a reasoned no-holes row.

    The brief name carries the driver token (``hf1440``); the catalog is the source for the
    exit diameter, bolt circle, hole count and thread.  A brief that names no specific driver
    returns ``holes: 0`` with the reason, per the plan's "export without holes and say so".
    """
    root = catalog_root() if root is None else Path(root)
    token = next((t for t in DRIVER_BY_BRIEF_TOKEN if t in (brief_name or "").lower()), None)
    info: dict[str, Any] = {
        "brief": brief_name,
        "driver": None,
        "source": None,
        "exit_diameter_mm": None,
        "bore_radius_mm": float(throat_radius_mm),
        "bolt_circle_mm": None,
        "hole_count": 0,
        "hole_diameter_mm": None,
        "thread": None,
        "reason": None,
    }
    if token is None:
        info["reason"] = (
            "the brief names no specific driver, so no published bolt pattern applies; "
            "exported with a flange plate and no bolt holes")
        return info
    path = root / DRIVER_BY_BRIEF_TOKEN[token]
    if not path.is_file():
        info["reason"] = f"driver catalog entry {path.name} is missing; no bolt holes exported"
        return info
    import yaml  # local import: the pure splitter/plane helpers do not need it

    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    interface = spec.get("interface") or {}
    identity = spec.get("identity") or {}
    info["driver"] = f"{identity.get('manufacturer')} {identity.get('model')}"
    info["source"] = identity.get("source_url")
    exit_d = interface.get("actual_exit_diameter_mm")
    if isinstance(exit_d, (int, float)):
        info["exit_diameter_mm"] = float(exit_d)
        info["bore_radius_mm"] = max(float(throat_radius_mm), float(exit_d) / 2.0)
    mounting = str(interface.get("mounting") or "")
    match = _MOUNTING_RE.search(mounting)
    if not match:
        info["reason"] = (
            f"mounting pattern {mounting!r} is not a published 'N x M<size> on <PCD> mm PCD' "
            "spec; no bolt holes exported")
        return info
    thread = float(match.group("thread"))
    hole_d = CLEARANCE_MM.get(thread)
    if hole_d is None:
        info["reason"] = (
            f"no clearance-hole table entry for an M{thread:g} thread; no bolt holes exported")
        return info
    info.update({
        "bolt_circle_mm": float(match.group("pcd")),
        "hole_count": int(match.group("count")),
        "hole_diameter_mm": float(hole_d),
        "thread": f"M{thread:g}",
    })
    return info


def flange_outer_radius(interface: dict[str, Any]) -> float:
    """Plate radius: bolt circle + rim + hole radius, or the default drillable pattern."""
    pcd = interface.get("bolt_circle_mm")
    if pcd:
        return (float(pcd) / 2.0 + FLANGE_RIM_MARGIN_MM
                + float(interface.get("hole_diameter_mm") or 0.0) / 2.0)
    # No named driver: size the plate to the common 102 mm pattern so it can be drilled.
    return DEFAULT_FLANGE_PCD_MM / 2.0 + FLANGE_RIM_MARGIN_MM


def flange_solid(interface: dict[str, Any]):
    """The rear flange plate: flat driver face at the throat plane, centre bore open."""
    from build123d import Align, Cylinder, Pos

    bore_r = float(interface["bore_radius_mm"])
    outer_r = flange_outer_radius(interface)
    pcd = interface.get("bolt_circle_mm")
    centre_z = -FLANGE_THICKNESS_MM / 2 - FLANGE_FRONT_RECESS_MM
    plate = (Pos(0, 0, centre_z)
             * Cylinder(outer_r, FLANGE_THICKNESS_MM,
                        align=(Align.CENTER, Align.CENTER, Align.CENTER)))
    # Slightly taller cutters so the boolean never leaves a skin on a face.
    flange = plate - (Pos(0, 0, centre_z)
                      * Cylinder(bore_r, FLANGE_THICKNESS_MM + 2.0))
    holes = interface.get("hole_count") or 0
    if holes:
        radius = float(interface["bolt_circle_mm"]) / 2.0
        hole_r = float(interface["hole_diameter_mm"]) / 2.0
        for index in range(int(holes)):
            angle = 2.0 * math.pi * index / int(holes)
            centre = Pos(radius * math.cos(angle), radius * math.sin(angle), centre_z)
            flange = flange - (centre * Cylinder(hole_r, FLANGE_THICKNESS_MM + 2.0))
    return flange


# ------------------------------------------------------------------ measurements


def _tessellate(shape, tolerance: float = 0.02):
    """``(vertices_mm, triangle_indices)`` for a build123d face/solid."""
    vertices, triangles = shape.tessellate(tolerance, 0.02)
    points = np.array([[v.X, v.Y, v.Z] for v in vertices], dtype=float)
    return points, np.asarray(triangles, dtype=int)


def _point_triangle_distance(point, tri_points):
    """Exact distance from one point to each triangle in ``tri_points`` (n, 3, 3)."""
    a = tri_points[:, 0]
    b = tri_points[:, 1]
    c = tri_points[:, 2]
    ab = b - a
    ac = c - a
    ap = point - a
    d1 = np.einsum("ij,ij->i", ab, ap)
    d2 = np.einsum("ij,ij->i", ac, ap)
    bp = point - b
    d3 = np.einsum("ij,ij->i", ab, bp)
    d4 = np.einsum("ij,ij->i", ac, bp)
    cp = point - c
    d5 = np.einsum("ij,ij->i", ab, cp)
    d6 = np.einsum("ij,ij->i", ac, cp)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = va + vb + vc
    safe = np.where(np.abs(denom) < 1e-30, 1.0, denom)

    # Barycentric closest point for the interior case; edge/vertex cases below.
    v = np.clip(np.where(np.abs(denom) < 1e-30, 0.0, vb / safe), 0.0, 1.0)
    w = np.clip(np.where(np.abs(denom) < 1e-30, 0.0, vc / safe), 0.0, 1.0)
    q = a + ab * v[:, None] + ac * w[:, None]
    best = np.linalg.norm(point - q, axis=1)

    # Vertex A / B / C regions
    best = np.where((d1 <= 0) & (d2 <= 0), np.linalg.norm(ap, axis=1), best)
    best = np.where((d3 >= 0) & (d4 <= d3), np.linalg.norm(bp, axis=1), best)
    best = np.where((d6 >= 0) & (d5 <= d6), np.linalg.norm(cp, axis=1), best)
    # Edge AB
    t = np.where(np.abs(d1 - d3) < 1e-30, 0.0, d1 / (d1 - d3))
    q = a + ab * np.clip(t, 0.0, 1.0)[:, None]
    best = np.where((vc <= 0) & (d1 >= 0) & (d3 <= 0),
                    np.linalg.norm(point - q, axis=1), best)
    # Edge AC
    t = np.where(np.abs(d2 - d6) < 1e-30, 0.0, d2 / (d2 - d6))
    q = a + ac * np.clip(t, 0.0, 1.0)[:, None]
    best = np.where((vb <= 0) & (d2 >= 0) & (d6 <= 0),
                    np.linalg.norm(point - q, axis=1), best)
    # Edge BC
    denom_bc = (d4 - d3) + (d5 - d6)
    t = np.where(np.abs(denom_bc) < 1e-30, 0.0, (d4 - d3) / denom_bc)
    q = b + (c - b) * np.clip(t, 0.0, 1.0)[:, None]
    best = np.where((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0),
                    np.linalg.norm(point - q, axis=1), best)
    return best


def _triangle_adjacency(tri_points: np.ndarray) -> list[set[int]]:
    """Triangle adjacency across shared tessellation vertices (positions merged)."""
    edge_tris: dict[tuple, list[int]] = {}
    adjacency = [set() for _ in range(len(tri_points))]
    for index, tri in enumerate(tri_points):
        keys = [tuple(np.round(vertex, 6)) for vertex in tri]
        for a, b in ((keys[0], keys[1]), (keys[1], keys[2]), (keys[2], keys[0])):
            edge = (a, b) if a <= b else (b, a)
            for other in edge_tris.get(edge, ()):
                adjacency[index].add(other)
                adjacency[other].add(index)
            edge_tris.setdefault(edge, []).append(index)
    return adjacency


def _nearest_distance(points: np.ndarray, tri_points: np.ndarray, *,
                      k_vertices: int = 12, k_centroids: int = 24,
                      fallback_mm: float | None = None,
                      refine_top: int = 0) -> np.ndarray:
    """Distance from each point to the nearest triangle of a tessellation.

    Candidate triangles come from the nearest tessellation vertices and centroids; the
    1-ring neighbourhood of those candidates is added so a point in the middle of a large
    triangle still finds its containing triangle.  The distance itself is exact
    point-to-triangle.  ``fallback_mm`` brute-forces every point whose candidate distance
    exceeds it (correctness over speed); ``refine_top`` brute-forces the N smallest results
    (used for the minimum of a properly separated pair of sheets).
    """
    from scipy.spatial import cKDTree

    flat = tri_points.reshape(-1, 3)
    vertex_tree = cKDTree(flat)
    incident: dict[int, list[int]] = {}
    for index in range(len(tri_points)):
        for vertex in range(3):
            incident.setdefault(index * 3 + vertex, []).append(index)
    centroid_tree = cKDTree(tri_points.mean(axis=1))
    adjacency = _triangle_adjacency(tri_points)

    out = np.empty(len(points))
    for row, point in enumerate(points):
        candidates = set()
        for key in vertex_tree.query(point, k=min(k_vertices, len(flat)))[1]:
            candidates.update(incident.get(int(key), ()))
        for index in centroid_tree.query(point, k=min(k_centroids, len(tri_points)))[1]:
            candidates.add(int(index))
        expanded = set(candidates)
        for index in candidates:
            expanded.update(adjacency[index])
        if not expanded:
            expanded = {0}
        chosen = sorted(expanded)
        best = float(_point_triangle_distance(point, tri_points[chosen]).min())
        if fallback_mm is not None and best > fallback_mm:
            best = float(_point_triangle_distance(point, tri_points).min())
        out[row] = best
    if refine_top:
        for index in np.argsort(out)[:refine_top]:
            out[index] = float(_point_triangle_distance(points[index], tri_points).min())
    return out


def min_wall_mm(inner_face, outer_face, *, inner_points=None, outer_points=None) -> float:
    """Minimum distance between the exported inner and outer sheets (mm).

    ``BRepExtrema`` on two hi-res B-spline sheets is unusably slow, so the sheets are
    tessellated at 0.02 mm and the generator's own grid points (exact on the sheets) are
    measured to the opposite tessellation.  The reported value is therefore an upper bound
    on the true minimum, with the tessellation tolerance as its only method error.
    """
    if inner_points is None or outer_points is None:
        raise ValueError("min_wall_mm needs the inner and outer grid points")
    inner_pts, inner_idx = _tessellate(inner_face, 0.05)
    outer_pts, outer_idx = _tessellate(outer_face, 0.05)
    d1 = _nearest_distance(np.asarray(inner_points, float).reshape(-1, 3),
                           outer_pts[outer_idx], refine_top=50)
    d2 = _nearest_distance(np.asarray(outer_points, float).reshape(-1, 3),
                           inner_pts[inner_idx], refine_top=50)
    return float(min(d1.min(), d2.min()))


def self_intersects(shape) -> bool:
    """OCC's own self-intersection analysis on the exported solid."""
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer

    analysis = BOPAlgo_ArgumentAnalyzer()
    analysis.SetShape1(shape.wrapped)
    analysis.SelfInterMode = True
    analysis.Perform()
    return bool(analysis.HasFaulty())


def open_throat_mm(part, inner: np.ndarray) -> tuple[float, float]:
    """Distance from the throat axis point to the part, and the throat radius.

    A capped throat would put that point on the solid (distance 0); the wall's inner rim is
    at the throat radius.  The point is (0, 0, mean throat z), i.e. the axis at the driver
    plane, which is inside the bore.
    """
    from build123d import Vector

    throat_r = float(np.mean(np.hypot(inner[:, 0, 0], inner[:, 0, 1])))
    z0 = float(np.mean(inner[:, 0, 2]))
    return float(part.distance_to(Vector(0.0, 0.0, z0))), throat_r


def _mesh_triangles_by_physical_tag(mesh_path: Path):
    """``(xyz_mm, triangles, physical_tag_per_triangle)`` from a gmsh 2.2 ASCII mesh."""
    from .build import read_msh_summary

    summary, xyz, tri = read_msh_summary(Path(mesh_path), return_arrays=True)
    lines = Path(mesh_path).read_text(encoding="utf-8").splitlines()
    index = {ln.strip(): i for i, ln in enumerate(lines) if ln.startswith("$")}
    start = index["$Elements"]
    count = int(lines[start + 1])
    tags = []
    for line in lines[start + 2:start + 2 + count]:
        fields = line.split()
        if int(fields[1]) != 2:              # 3-node triangles only
            continue
        tags.append(int(fields[3]))
    return xyz * 1000.0, tri, np.asarray(tags, dtype=int), summary


def _smooth_patches(triangles: np.ndarray, xyz: np.ndarray, max_angle_deg: float = 40.0):
    """Segment the mesh into smooth patches at sharp OCC face seams (dihedral flood fill)."""
    from collections import defaultdict

    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    p0, p1, p2 = xyz[triangles[:, 0]], xyz[triangles[:, 1]], xyz[triangles[:, 2]]
    normals = np.cross(p1 - p0, p2 - p0)
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-30)
    edge_tris: dict[tuple[int, int], list[int]] = defaultdict(list)
    for index, tri in enumerate(triangles):
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge_tris[(min(a, b), max(a, b))].append(index)
    rows, cols = [], []
    threshold = math.cos(math.radians(max_angle_deg))
    for shared in edge_tris.values():
        if len(shared) != 2:
            continue
        a, b = shared
        if abs(float(np.dot(normals[a], normals[b]))) >= threshold:
            rows += [a, b]
            cols += [b, a]
    graph = coo_matrix((np.ones(len(rows)), (rows, cols)),
                       shape=(len(triangles), len(triangles)))
    return connected_components(graph, directed=False)


def deviation_to_solved_mesh(inner_face, outer_face, mesh_path: Path) -> dict[str, Any]:
    """One-sided distance from the solved mesh's inner wall to the exported inner sheet.

    The solved ``mesh.msh`` bounds the whole freestanding horn solid (inner wall, outer wall,
    mouth annulus, rear, and the source cap on physical tag 2).  The mesh is segmented into
    smooth patches at its sharp OCC seams, and the inner wall is the patch closest to the
    exported inner sheet.  Every vertex of that patch is then measured to a 0.02 mm
    tessellation of the exported B-rep sheet (exact point-triangle distance; the deflection
    is the only method error, far below the 0.2 mm target).  The patch choice does not depend
    on the distance being small: a wrong exported sheet is still nearest to the inner wall.
    """
    points, triangles, tags, summary = _mesh_triangles_by_physical_tag(Path(mesh_path))
    wall = tags == 1                          # tag 2 is the source cap, not horn wall
    wall_triangles = triangles[wall]
    if wall_triangles.size == 0:
        raise GridSolidError(f"{mesh_path}: no wall triangles on physical tag 1")

    inner_pts, inner_idx = _tessellate(inner_face, 0.02)
    outer_pts, outer_idx = _tessellate(outer_face, 0.02)
    inner_tris = inner_pts[inner_idx]
    outer_tris = outer_pts[outer_idx]

    n_components, labels = _smooth_patches(wall_triangles, points)
    best = None
    for component in range(n_components):
        mask = labels == component
        vertices = np.unique(wall_triangles[mask])
        if vertices.size < 10:
            continue
        sample = np.linspace(0, vertices.size - 1, min(60, vertices.size)).astype(int)
        d_in = float(np.median(_nearest_distance(points[vertices[sample]], inner_tris, fallback_mm=0.05)))
        d_out = float(np.median(_nearest_distance(points[vertices[sample]], outer_tris, fallback_mm=0.05)))
        area = 0.5 * float(np.linalg.norm(
            np.cross(points[wall_triangles[mask][:, 1]] - points[wall_triangles[mask][:, 0]],
                     points[wall_triangles[mask][:, 2]] - points[wall_triangles[mask][:, 0]]),
            axis=1).sum())
        if best is None or d_in < best["median_in_mm"]:
            best = {"component": component, "vertices": vertices, "median_in_mm": d_in,
                    "median_out_mm": d_out, "area_mm2": area, "triangles": int(mask.sum())}
    if best is None:
        raise GridSolidError(f"{mesh_path}: no wall patch could be segmented")

    values = _nearest_distance(points[best["vertices"]], inner_tris, fallback_mm=0.05)
    p95 = float(np.percentile(values, 95))
    vmax = float(values.max())
    return {
        "mesh": str(mesh_path),
        "n": int(values.size),
        "n_mesh_vertices": int(points.shape[0]),
        "n_mesh_triangles": int(summary["n_triangles"]),
        "patch_triangles": int(best["triangles"]),
        "patch_area_mm2": float(best["area_mm2"]),
        "patch_median_distance_to_inner_mm": float(best["median_in_mm"]),
        "patch_median_distance_to_outer_mm": float(best["median_out_mm"]),
        "p50_mm": float(np.percentile(values, 50)),
        "p95_mm": p95,
        "max_mm": vmax,
        "within_target": bool(p95 <= TARGET_P95_MM and vmax <= TARGET_MAX_MM),
        "direction": "solved-mesh inner-wall patch vertices -> exported inner sheet",
        "method": "0.02 mm tessellation of the exported inner face; exact point-triangle distance",
    }


def deviation_to_solid(mesh_path: Path, solid) -> dict[str, Any]:
    """Distance from the solved mesh's inner-wall patch to an existing exported solid.

    Used for the formula (OSSE) favourite, whose STEP is produced by the existing mesher
    path.  The mesh is segmented into smooth patches; of the two largest (inner and outer
    wall) the inner one is the one with the smaller mouth radius, because the wall offset
    moves the outer mouth rim outward.  Distances are measured to the B-rep solid.
    """
    points, triangles, tags, summary = _mesh_triangles_by_physical_tag(Path(mesh_path))
    wall_triangles = triangles[tags == 1]
    if wall_triangles.size == 0:
        raise GridSolidError(f"{mesh_path}: no wall triangles on physical tag 1")

    solid_pts, solid_idx = _tessellate(solid, 0.05)
    solid_tris = solid_pts[solid_idx]

    n_components, labels = _smooth_patches(wall_triangles, points)
    patches = []
    for component in range(n_components):
        mask = labels == component
        vertices = np.unique(wall_triangles[mask])
        if vertices.size < 10:
            continue
        coords = points[vertices]
        radius = float(np.hypot(coords[:, 0], coords[:, 1]).max())
        tris = wall_triangles[mask]
        area = 0.5 * float(np.linalg.norm(
            np.cross(points[tris[:, 1]] - points[tris[:, 0]],
                     points[tris[:, 2]] - points[tris[:, 0]]), axis=1).sum())
        patches.append({"vertices": vertices, "radius": radius, "area": area,
                        "triangles": int(mask.sum())})
    if not patches:
        raise GridSolidError(f"{mesh_path}: no wall patch could be segmented")
    patches.sort(key=lambda row: row["area"], reverse=True)
    inner = min(patches[:2], key=lambda row: row["radius"])

    values = _nearest_distance(points[inner["vertices"]], solid_tris, fallback_mm=0.05)
    p95 = float(np.percentile(values, 95))
    vmax = float(values.max())
    return {
        "mesh": str(mesh_path),
        "n": int(values.size),
        "n_mesh_vertices": int(points.shape[0]),
        "n_mesh_triangles": int(summary["n_triangles"]),
        "patch_triangles": int(inner["triangles"]),
        "patch_area_mm2": float(inner["area"]),
        "patch_max_radius_mm": float(inner["radius"]),
        "p50_mm": float(np.percentile(values, 50)),
        "p95_mm": p95,
        "max_mm": vmax,
        "within_target": bool(p95 <= TARGET_P95_MM and vmax <= TARGET_MAX_MM),
        "direction": "solved-mesh inner-wall patch vertices -> exported solid",
        "method": "0.05 mm tessellation of the exported solid; exact point-triangle distance",
    }


# ------------------------------------------------------------------ sections


def plan_section_planes(bbox, bed_mm: float) -> dict[str, Any]:
    """Axis-aligned cut planes that make every cell fit ``bed_mm`` on all three axes.

    ``bbox`` is anything with ``.min``/``.size`` vectors (build123d BoundBox).  Equal-size bins
    are used so no cell exceeds the bed; the returned ``cell_mm`` are the bin sizes.
    """
    axes = {}
    for name, lo, size in (("x", bbox.min.X, bbox.size.X),
                           ("y", bbox.min.Y, bbox.size.Y),
                           ("z", bbox.min.Z, bbox.size.Z)):
        size = float(size)
        if size <= bed_mm:
            axes[name] = {"cuts": [], "cell_mm": size}
            continue
        count = int(math.ceil(size / float(bed_mm)))
        cuts = [float(lo) + size * k / count for k in range(1, count)]
        axes[name] = {"cuts": cuts, "cell_mm": size / count}
    return axes


def split_into_sections(part, bed_mm: float = DEFAULT_BED_MM) -> list:
    """Split ``part`` with the ``plan_section_planes`` cuts; return closed solids only."""
    from build123d import Plane, split
    from build123d.build_enums import Keep

    bbox = part.bounding_box()
    plan = plan_section_planes(bbox, bed_mm)
    pieces = [part]
    for name, axis in plan.items():
        for cut in axis["cuts"]:
            origin = (cut if name == "x" else 0.0,
                      cut if name == "y" else 0.0,
                      cut if name == "z" else 0.0)
            z_dir = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[name]
            new_pieces = []
            for piece in pieces:
                result = split(piece, bisect_by=Plane(origin=origin, z_dir=z_dir),
                               keep=Keep.BOTH)
                for sub in result.solids():
                    if sub.volume > 1e-6 and sub.is_valid:
                        new_pieces.append(sub)
            pieces = new_pieces
    return pieces


# ------------------------------------------------------------------ export


def _bbox_row(box) -> list[float]:
    return [float(box.min.X), float(box.min.Y), float(box.min.Z),
            float(box.max.X), float(box.max.Y), float(box.max.Z)]


def export_grid_design(design, cfg, out_dir: Path, *, stem: str,
                       wall_mm: float | None = None, bed_mm: float = DEFAULT_BED_MM,
                       flange: bool = True, mesh_path: Path | None = None,
                       write_sections: bool = True) -> dict[str, Any]:
    """Build, measure and write one printable GRID horn.  Returns a JSON-able report."""
    from build123d import export_step, export_stl

    if not is_grid_design(design):
        raise GridSolidError("export_grid_design needs a GRID design")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    inner, meta = regenerate_grid(design, cfg)
    span, half, half_xz, closed = grid_span(meta)
    if closed:
        raise GridSolidError("a full-span grid has no reduced symmetry planes to close on")
    wall = float(meta.get("wall_thickness_mm", DEFAULT_WALL_MM) if wall_mm is None else wall_mm)
    outer = outer_grid(inner, wall, span=span, half=half, half_xz=half_xz, closed=closed)

    reduced, inner_face = wall_solid_from_grid(inner, outer, span)
    outer_face = bspline_surface_face(outer)
    full = mirror_to_full(reduced, span)

    interface = None
    if flange:
        brief_name = str(((getattr(cfg, "brief", None) or {}).get("name") or ""))
        if not brief_name:
            brief_name = str((meta.get("brief") or ""))
        throat_r = float(np.mean(np.hypot(inner[:, 0, 0], inner[:, 0, 1])))
        interface = driver_interface(brief_name, throat_r)
        interface["front_recess_mm"] = FLANGE_FRONT_RECESS_MM
        interface["plate_outer_diameter_mm"] = 2.0 * flange_outer_radius(interface)
        full = full.fuse(flange_solid(interface), glue=False, tol=1e-6).clean()

    report: dict[str, Any] = {
        "design_hash": design.hash(),
        "family": design.family,
        "span": span,
        "wall_mm": wall,
        "bbox_mm": _bbox_row(full.bounding_box()),
        "volume_mm3": float(full.volume),
        "valid": bool(full.is_valid),
        "watertight": bool(full.is_valid and len(full.solids()) == 1
                          and full.is_manifold and full.volume > 0.0),
        "solids": len(full.solids()),
        "self_intersection": self_intersects(full),
        "min_wall_mm": min_wall_mm(inner_face, outer_face, inner_points=inner,
                                   outer_points=outer),
        "flange": interface,
        "n_triangles_mesh": None,
        "deviation": None,
        "sections": [],
        "paths": {},
    }
    throat_clearance, throat_r = open_throat_mm(full, inner)
    report["open_throat_mm"] = throat_clearance
    report["throat_radius_mm"] = throat_r
    report["open_throat"] = bool(throat_clearance >= 0.9 * throat_r)

    if mesh_path is not None and Path(mesh_path).is_file():
        report["deviation"] = deviation_to_solved_mesh(inner_face, outer_face, Path(mesh_path))
        report["n_triangles_mesh"] = read_n_triangles(Path(mesh_path))

    step_path = out_dir / f"{stem}.step"
    stl_path = out_dir / f"{stem}.stl"
    export_step(full, step_path)
    export_stl(full, stl_path, tolerance=0.12, angular_tolerance=0.3, ascii_format=False)
    report["paths"]["step"] = str(step_path)
    report["paths"]["stl"] = str(stl_path)

    if write_sections and bed_mm and bed_mm > 0:
        pieces = split_into_sections(full, bed_mm)
        total = sum(float(p.volume) for p in pieces)
        for index, piece in enumerate(pieces):
            name = f"{stem}_sec{index:02d}"
            sec_step = out_dir / f"{name}.step"
            sec_stl = out_dir / f"{name}.stl"
            export_step(piece, sec_step)
            export_stl(piece, sec_stl, tolerance=0.12, angular_tolerance=0.3,
                       ascii_format=False)
            report["sections"].append({
                "index": index,
                "bbox_mm": _bbox_row(piece.bounding_box()),
                "volume_mm3": float(piece.volume),
                "valid": bool(piece.is_valid),
                "watertight": bool(piece.is_valid and piece.is_manifold
                                   and len(piece.solids()) == 1),
                "step": str(sec_step),
                "stl": str(sec_stl),
            })
        report["section_volume_mm3"] = float(total)
        report["section_volume_fraction"] = float(total / full.volume) if full.volume else None
        report["bed_mm"] = float(bed_mm)
    return report


def read_n_triangles(mesh_path: Path) -> int:
    from .build import read_msh_summary

    return int(read_msh_summary(Path(mesh_path))["n_triangles"])


def write_report(report: dict[str, Any], path: Path) -> None:
    Path(path).write_text(json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
