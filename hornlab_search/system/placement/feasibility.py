"""Placement feasibility predicates F1-F4 with witnesses (WP7a section 2.2, D-06).

Geometry only: no BEM, no solver, no mesh generation.  The solids are the declared
cabinet box, the woofer frame / motor (circumscribed cylinders), the declared support
solid and the two keep-out volumes.  Missing driver/compression-driver/support data is
``UNPROVEN``, never ``PASS`` (R-12).

Convention: :func:`evaluate_f1` and :func:`evaluate_f2` take the **already placed**
surface (world coordinates; the caller owns the single horn translation), because their
solids are world volumes.  :func:`evaluate_f3` and :func:`evaluate_f4` take the local
surface plus ``dy_mm``/``dz_mm`` and apply the translation themselves.

The exact triangle-vs-box distance is the additive v2 in
:mod:`hornlab_search.system.boundarylab.collision`; the cylinder (polygonal prism) and
the generic triangle-vs-solid decomposition live here because they are placement-local.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from hornlab_search.system import contracts as C
from hornlab_search.system.boundarylab import collision
from hornlab_search.system.placement.contract import (
    DEFAULT_POLICY,
    PASS,
    UNPROVEN,
    VIOLATION,
    PlacementPolicy,
    PredicateResult,
)

__all__ = [
    "Cabinet",
    "DriverGeometry",
    "CompressionDriverGeometry",
    "SupportGeometry",
    "Prism",
    "mesh_volume_and_centroid",
    "triangle_prism_distance",
    "prism_surface",
    "cone_sweep_prism",
    "projected_cone_shadow",
    "evaluate_f1",
    "evaluate_f2",
    "evaluate_f3",
    "evaluate_f4",
    "worst_status",
]

_TOL_M = 1e-9


def worst_status(statuses: Iterable[str]) -> str:
    """VIOLATION > UNPROVEN > PASS (R-12: missing data never becomes PASS)."""
    found = set(statuses)
    if VIOLATION in found:
        return VIOLATION
    if UNPROVEN in found:
        return UNPROVEN
    return PASS


@dataclass(frozen=True)
class Cabinet:
    """The declared rectangular enclosure (BL vented provider) in millimetres."""

    width_mm: float
    height_mm: float
    depth_mm: float
    wall_mm: float | None = None

    def __post_init__(self) -> None:
        for name in ("width_mm", "height_mm", "depth_mm"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value > 0.0):
                raise C.DataQualityError(f"cabinet {name} must be > 0, got {value!r}")

    def box(self) -> collision.Box:
        return collision.box_from_cabinet_mm(width_mm=self.width_mm,
                                             height_mm=self.height_mm,
                                             depth_mm=self.depth_mm)

    def digest(self) -> str:
        return C.domain_sha16(
            "system.placement_cabinet_v1",
            {"w_mm": round(self.width_mm, 9), "h_mm": round(self.height_mm, 9),
             "d_mm": round(self.depth_mm, 9),
             "wall_mm": None if self.wall_mm is None else round(self.wall_mm, 9),
             "frame": "baffle_z0_body_zneg"})

    def to_dict(self) -> dict[str, Any]:
        return {"width_mm": self.width_mm, "height_mm": self.height_mm,
                "depth_mm": self.depth_mm, "wall_mm": self.wall_mm,
                "sha256": self.digest()}


@dataclass(frozen=True)
class DriverGeometry:
    """Woofer geometry actually needed by the placement predicates (declared record)."""

    driver_id: str
    frame_od_mm: float | None = None
    cutout_mm: float | None = None
    depth_mm: float | None = None
    moving_diameter_mm: float | None = None
    xmax_mm: float | None = None
    xmech_mm: float | None = None
    surround_height_mm: float | None = None
    mass_kg: float | None = None
    port_position: str = "none"
    source: str = ""

    def __post_init__(self) -> None:
        if self.port_position not in ("none", "rear", "front", "unknown"):
            raise C.DataQualityError(
                f"port_position must be none/rear/front/unknown, got {self.port_position!r}")
        for name in ("frame_od_mm", "cutout_mm", "depth_mm", "moving_diameter_mm",
                     "xmax_mm", "xmech_mm", "surround_height_mm", "mass_kg"):
            value = getattr(self, name)
            if value is not None and not (math.isfinite(value) and value > 0.0):
                raise C.DataQualityError(f"{name} must be finite and > 0, got {value!r}")

    @property
    def frame_radius_mm(self) -> float | None:
        return None if self.frame_od_mm is None else self.frame_od_mm / 2.0

    def digest(self) -> str:
        return C.domain_sha16("system.placement_driver_geometry_v1", self.payload())

    def payload(self) -> dict[str, Any]:
        return {
            "driver_id": self.driver_id,
            "frame_od_mm": self.frame_od_mm, "cutout_mm": self.cutout_mm,
            "depth_mm": self.depth_mm, "moving_diameter_mm": self.moving_diameter_mm,
            "xmax_mm": self.xmax_mm, "xmech_mm": self.xmech_mm,
            "surround_height_mm": self.surround_height_mm, "mass_kg": self.mass_kg,
            "port_position": self.port_position, "source": self.source,
        }


@dataclass(frozen=True)
class CompressionDriverGeometry:
    """Compression driver / adaptor behind the throat; missing data stays UNPROVEN."""

    driver_id: str
    body_diameter_mm: float | None = None
    body_length_mm: float | None = None
    mass_kg: float | None = None
    source: str = ""

    def __post_init__(self) -> None:
        for name in ("body_diameter_mm", "body_length_mm", "mass_kg"):
            value = getattr(self, name)
            if value is not None and not (math.isfinite(value) and value > 0.0):
                raise C.DataQualityError(f"{name} must be finite and > 0, got {value!r}")

    def digest(self) -> str:
        return C.domain_sha16("system.placement_compression_driver_v1", {
            "driver_id": self.driver_id, "body_diameter_mm": self.body_diameter_mm,
            "body_length_mm": self.body_length_mm, "mass_kg": self.mass_kg,
            "source": self.source})


@dataclass(frozen=True)
class SupportGeometry:
    """Declared support model (WP7a section 2.2 / D-06)."""

    model: str
    spacer_rect_mm: tuple[float, float, float, float] | None = None  # x0,x1,z0,z1
    spacer_height_mm: float | None = None
    bracket_box_mm: tuple[float, float, float, float, float, float] | None = None
    material_density_kg_m3: float | None = None
    mass_source: str = ""
    note: str = ""

    def __post_init__(self) -> None:
        if self.model not in ("seated_contact", "bracket_modeled", "support_unverified",
                              "unmodeled_cantilever"):
            raise C.DataQualityError(f"unknown support model {self.model!r}")
        if self.spacer_rect_mm is not None:
            x0, x1, z0, z1 = self.spacer_rect_mm
            if not (x1 > x0 and z1 > z0):
                raise C.DataQualityError(f"spacer_rect_mm must be x1>x0 and z1>z0, "
                                          f"got {self.spacer_rect_mm!r}")
        if self.bracket_box_mm is not None:
            lo = np.asarray(self.bracket_box_mm[:3], dtype=float)
            hi = np.asarray(self.bracket_box_mm[3:], dtype=float)
            if not np.all(lo < hi):
                raise C.DataQualityError(f"bracket_box_mm lo must be < hi, "
                                          f"got {self.bracket_box_mm!r}")
        if self.material_density_kg_m3 is not None and not (
                math.isfinite(self.material_density_kg_m3)
                and self.material_density_kg_m3 > 0.0):
            raise C.DataQualityError("material_density_kg_m3 must be > 0")

    def digest(self) -> str:
        return C.domain_sha16("system.placement_support_geometry_v1", {
            "model": self.model,
            "spacer_rect_mm": None if self.spacer_rect_mm is None
            else [float(v) for v in self.spacer_rect_mm],
            "spacer_height_mm": self.spacer_height_mm,
            "bracket_box_mm": None if self.bracket_box_mm is None
            else [float(v) for v in self.bracket_box_mm],
            "material_density_kg_m3": self.material_density_kg_m3,
            "mass_source": self.mass_source})


# --------------------------------------------------------------------------- prisms

@dataclass(frozen=True)
class Prism:
    """A circumscribed regular-polygon prism around a circle, axis along +z.

    ``radius_mm`` is the true cylinder radius.  The polygon's apothem equals it, so the
    solid contains the cylinder; the extra circumscribed tolerance is
    ``radius * (1/cos(pi/n) - 1)`` and is reported in :meth:`to_dict`.
    """

    centre_xy_mm: tuple[float, float]
    radius_mm: float
    z0_mm: float
    z1_mm: float
    sides: int = 32
    label: str = "prism"

    def __post_init__(self) -> None:
        if self.sides < 3:
            raise C.DataQualityError(f"sides must be >= 3, got {self.sides!r}")
        if not (self.radius_mm > 0.0 and self.z1_mm > self.z0_mm):
            raise C.DataQualityError(
                f"prism radius must be > 0 and z1 > z0, got {self.radius_mm!r}, "
                f"{self.z0_mm!r}, {self.z1_mm!r}")

    @property
    def centre(self) -> np.ndarray:
        return np.asarray(self.centre_xy_mm, dtype=float)

    @property
    def circumradius_mm(self) -> float:
        return self.radius_mm / math.cos(math.pi / self.sides)

    @property
    def tolerance_mm(self) -> float:
        return self.circumradius_mm - self.radius_mm

    def _angles(self) -> np.ndarray:
        return np.pi / self.sides + 2.0 * np.pi * np.arange(self.sides) / self.sides

    def vertices(self) -> np.ndarray:
        """2 * sides vertices, metres, lower ring then upper ring."""
        angles = self._angles()
        r = self.circumradius_mm / 1e3
        ring = np.column_stack([self.centre[0] / 1e3 + r * np.cos(angles),
                                self.centre[1] / 1e3 + r * np.sin(angles)])
        lower = np.column_stack([ring, np.full(self.sides, self.z0_mm / 1e3)])
        upper = np.column_stack([ring, np.full(self.sides, self.z1_mm / 1e3)])
        return np.vstack([lower, upper])

    def edges(self) -> np.ndarray:
        n = self.sides
        pairs = [(i, (i + 1) % n) for i in range(n)]
        pairs += [(n + i, n + (i + 1) % n) for i in range(n)]
        pairs += [(i, n + i) for i in range(n)]
        return np.asarray(pairs, dtype=np.int64)

    def point_distance_m(self, points: np.ndarray) -> np.ndarray:
        pts = np.asarray(points, dtype=float)
        return np.linalg.norm(pts - self.closest_points_m(pts), axis=1)

    def closest_points_m(self, points: np.ndarray) -> np.ndarray:
        """Project onto the solid. Both polygon vertices and queries use local XY."""
        pts = np.asarray(points, dtype=float)
        c = self.centre / 1e3
        r = self.radius_mm / 1e3
        xy = pts[:, :2] - c
        angles = np.pi / self.sides + 2.0 * np.pi * np.arange(self.sides) / self.sides
        normals = np.column_stack([np.cos(angles - np.pi / self.sides),
                                   np.sin(angles - np.pi / self.sides)])
        half = xy @ normals.T - r            # (n, sides); <= 0 inside
        inside2d = np.all(half <= 1e-15, axis=1)
        # 2D distance to the polygon boundary (only needed for outside points).
        verts = self.circumradius_mm / 1e3 * np.column_stack([np.cos(angles), np.sin(angles)])
        nearest = xy.copy()
        best2 = np.full(pts.shape[0], np.inf)
        for i in range(self.sides):
            a = verts[i]
            b = verts[(i + 1) % self.sides]
            d = b - a
            dd = float(np.dot(d, d))
            t = np.clip(((xy - a) @ d) / dd, 0.0, 1.0)
            closest = a + t[:, None] * d
            distances = np.linalg.norm(xy - closest, axis=1)
            take = (distances < best2) & ~inside2d
            nearest[take] = closest[take]
            best2 = np.minimum(best2, distances)
        return np.column_stack([nearest + c, np.clip(pts[:, 2], self.z0_mm / 1e3,
                                                      self.z1_mm / 1e3)])

    def segment_intersects_m(self, p: np.ndarray, q: np.ndarray) -> np.ndarray:
        return self._clip_segments(p, q)[0]

    def _clip_segments(self, p: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Clip t in [0, 1] against a*t <= b. Parallel inside edges add no bound."""
        p = np.asarray(p, dtype=float)
        q = np.asarray(q, dtype=float)
        d = q - p
        n = p.shape[0]
        t0 = np.zeros(n)
        t1 = np.ones(n)
        c = self.centre / 1e3
        r = self.radius_mm / 1e3
        angles = np.pi / self.sides + 2.0 * np.pi * np.arange(self.sides) / self.sides
        normals = np.column_stack([np.cos(angles - np.pi / self.sides),
                                   np.sin(angles - np.pi / self.sides)])
        for normal in normals:
            a = d[:, :2] @ normal
            b = r - (p[:, :2] - c) @ normal
            parallel = np.abs(a) <= 1e-15
            ok = ~(parallel & (b < 0.0))
            with np.errstate(divide="ignore", invalid="ignore"):
                bound = b / np.where(parallel, 1.0, a)
            t0 = np.where(~parallel & (a < 0.0), np.maximum(t0, bound), t0)
            t1 = np.where(~parallel & (a > 0.0), np.minimum(t1, bound), t1)
            t0 = np.where(~ok, np.inf, t0)
        for axis, lo, hi in ((2, self.z0_mm / 1e3, self.z1_mm / 1e3),):
            da = d[:, axis]
            pa = p[:, axis]
            parallel = np.abs(da) <= 1e-15
            outside = parallel & ((pa < lo) | (pa > hi))
            with np.errstate(divide="ignore", invalid="ignore"):
                ta = (lo - pa) / np.where(parallel, 1.0, da)
                tb = (hi - pa) / np.where(parallel, 1.0, da)
            t0 = np.where(outside, np.inf, np.where(parallel, t0, np.maximum(t0, np.minimum(ta, tb))))
            t1 = np.where(parallel, t1, np.minimum(t1, np.maximum(ta, tb)))
        return t1 >= t0, t0

    def to_dict(self) -> dict[str, Any]:
        return {"kind": "placement_prism_v1", "label": self.label,
                "centre_xy_mm": [float(v) for v in self.centre_xy_mm],
                "radius_mm": float(self.radius_mm), "sides": int(self.sides),
                "z0_mm": float(self.z0_mm), "z1_mm": float(self.z1_mm),
                "circumscribed_tolerance_mm": float(self.tolerance_mm)}


# --------------------------------------------------------------------------- geometry

def mesh_volume_and_centroid(surface: collision.Surface) -> tuple[float, np.ndarray] | None:
    """Signed-volume CAD measure of a closed triangle surface (metres, m^3).

    Divergence theorem; a non-positive or near-zero volume means the surface is open,
    inverted or degenerate and the mass/COM claim must stay UNPROVEN.
    """
    pts = np.asarray(surface.points, dtype=float)
    tris = np.asarray(surface.triangles, dtype=np.int64)
    a, b, c = (pts[tris[:, i]] for i in range(3))
    six_vol = np.einsum("ij,ij->i", a, np.cross(b, c))
    volume = float(np.sum(six_vol) / 6.0)
    if volume < 0.0:
        six_vol = -six_vol
        volume = -volume
    if not (math.isfinite(volume) and volume > 1e-12):
        return None
    centroid = np.sum((six_vol / 6.0)[:, None] * (a + b + c) / 4.0, axis=0) / volume
    return volume, centroid


def _triangle_prism_distance(surface: collision.Surface, prism: Prism, *,
                             cutoff_m: float = 0.05) -> dict[str, Any]:
    """Exact triangle-surface vs circumscribed-prism distance, feature complete."""
    lo = np.array([prism.centre[0] / 1e3 - prism.circumradius_mm / 1e3,
                   prism.centre[1] / 1e3 - prism.circumradius_mm / 1e3,
                   prism.z0_mm / 1e3])
    hi = np.array([prism.centre[0] / 1e3 + prism.circumradius_mm / 1e3,
                   prism.centre[1] / 1e3 + prism.circumradius_mm / 1e3,
                   prism.z1_mm / 1e3])
    pts = surface.points
    tris = surface.triangles
    tri_lo = pts[tris].min(axis=1) - cutoff_m
    tri_hi = pts[tris].max(axis=1) + cutoff_m
    keep = np.all((tri_hi >= lo) & (tri_lo <= hi), axis=1)
    idx = np.nonzero(keep)[0]
    if idx.size == 0:
        return {"min_distance_m": float(cutoff_m), "exact": False, "intersecting": False,
                "witness_horn_m": None, "witness_solid_m": None,
                "triangles_tested": 0, "method": "exact_triangle_prism_v1"}
    triangles = pts[tris[idx]]
    best = math.inf
    witness: tuple[np.ndarray | None, np.ndarray | None] = (None, None)
    intersecting = False

    # Triangle vertices -> prism.
    flat = triangles.reshape(-1, 3)
    nearest = prism.closest_points_m(flat)
    dist = np.linalg.norm(flat - nearest, axis=1).reshape(triangles.shape[0], 3)
    per_tri = dist.min(axis=1)
    k = int(np.argmin(per_tri))
    d = float(per_tri[k])
    if d < best:
        best = d
        corner_index = int(np.argmin(dist[k]))
        witness = (triangles[k, corner_index], nearest[3 * k + corner_index])

    # Triangle edges -> prism (endpoints, prism edges, crossing).
    verts = prism.vertices()
    prism_edges = prism.edges()
    n = triangles.shape[0]
    for i, j in ((0, 1), (1, 2), (2, 0)):
        p = triangles[:, i, :]
        q = triangles[:, j, :]
        # All endpoint distances were evaluated in the vertex pass.
        # segment vs prism edges
        for a_i, b_i in prism_edges:
            c1, c2 = collision._closest_segment_segment_v2(
                p, q, np.repeat(verts[a_i][None, :], n, axis=0),
                np.repeat(verts[b_i][None, :], n, axis=0))
            seg_dist = np.linalg.norm(c1 - c2, axis=1)
            k = int(np.argmin(seg_dist))
            if float(seg_dist[k]) < best:
                best = float(seg_dist[k])
                witness = (c1[k], c2[k])
        # crossing
        hit, entry = prism._clip_segments(p, q)
        if bool(np.any(hit)):
            index = int(np.flatnonzero(hit)[0])
            point = p[index] + entry[index] * (q[index] - p[index])
            witness = (point, point)
            intersecting = True
            best = 0.0
            break

    # Prism vertices -> triangle.
    for vertex in verts:
        dvec = collision._point_triangle_distance_vectorised(vertex, triangles)
        k = int(np.argmin(dvec))
        d = float(dvec[k])
        if d < best:
            best = d
            witness = (collision._closest_point_on_triangles(vertex, triangles)[k], vertex)
        if d <= 1e-12:
            intersecting = True

    # Prism edges -> triangle (crossing or parallel-distance).
    for a_i, b_i in prism_edges:
        p, q = verts[a_i], verts[b_i]
        hit, distance = collision._segment_triangle_hit_or_distance(p, q, triangles)
        if bool(np.any(hit)):
            k = int(np.nonzero(hit)[0][0])
            best = 0.0
            intersecting = True
            point = collision._segment_triangle_intersection_point(p, q, triangles[k])
            witness = (point, point)
            break
        k = int(np.argmin(distance))
        d = float(distance[k])
        if d < best:
            best = d
            pair = collision._closest_segment_triangle_pair(p, q, triangles[k])
            witness = pair if pair is not None else (None, None)

    exact = bool(best < cutoff_m)
    return {"min_distance_m": float(best) if math.isfinite(best) else float(cutoff_m),
            "exact": bool(exact and math.isfinite(best)),
            "intersecting": bool(intersecting or (math.isfinite(best) and best <= 1e-12)),
            "witness_horn_m": None if witness[0] is None
            else tuple(float(v) for v in witness[0]),
            "witness_solid_m": None if witness[1] is None
            else tuple(float(v) for v in witness[1]),
            "triangles_tested": int(idx.size),
            "method": "exact_triangle_prism_v1"}


def triangle_prism_distance(surface: collision.Surface, prism: Prism, *,
                            cutoff_m: float = 0.05) -> dict[str, Any]:
    """Public alias for the exact triangle-vs-prism distance."""
    return _triangle_prism_distance(surface, prism, cutoff_m=cutoff_m)


def _solid_distance(surface: collision.Surface, solid: Any, method: str,
                    cutoff_m: float) -> dict[str, Any]:
    if isinstance(solid, collision.Box):
        if method == "v1":
            result = collision.triangle_surface_box_distance(surface, solid, cutoff_m=cutoff_m)
        elif method == "v2":
            result = collision.triangle_surface_box_distance_v2(
                surface, solid, cutoff_m=cutoff_m)
        else:
            raise C.DataQualityError(f"clearance method must be 'v1' or 'v2', got {method!r}")
        result.setdefault("witness_solid_m", result.get("witness_box_m"))
        return result
    if isinstance(solid, Prism):
        return _triangle_prism_distance(surface, solid, cutoff_m=cutoff_m)
    raise C.DataQualityError(f"unsupported solid {type(solid)!r}")


def prism_surface(prism: Prism) -> collision.Surface:
    """Closed triangle surface of a :class:`Prism` solid (metres).

    Used to check a solid that *moves with the horn* (the compression-driver
    body) against cabinet / woofer-frame / support solids with the same exact
    routines that check the horn itself.
    """
    verts = prism.vertices()  # lower ring then upper ring, metres
    n = prism.sides
    centre_lo = np.array([prism.centre[0] / 1e3, prism.centre[1] / 1e3,
                          prism.z0_mm / 1e3])
    centre_hi = centre_lo.copy()
    centre_hi[2] = prism.z1_mm / 1e3
    points = np.vstack([verts, centre_lo, centre_hi])
    lo_c, hi_c = 2 * n, 2 * n + 1
    tris: list[tuple[int, int, int]] = []
    for i in range(n):
        j = (i + 1) % n
        tris.append((lo_c, j, i))            # bottom cap fan
        tris.append((hi_c, n + i, n + j))    # top cap fan
        tris.append((i, j, n + j))           # side quad
        tris.append((i, n + j, n + i))
    return collision.Surface(points=points,
                             triangles=np.asarray(tris, dtype=np.int64),
                             label=prism.label)


def cone_sweep_prism(driver: DriverGeometry, *, y_w_mm: float,
                     policy: PlacementPolicy) -> dict[str, Any]:
    """The single finite cone-sweep solid shared by F2 and freestanding F4.

    Finite by construction: ``z = 0`` to surround height + one-way excursion +
    ``c_req``.  Projection (x/y) overlap with horn material *beyond* that finite
    height is not a collision; there is no infinite radiation prism.

    Radius: the freestanding ``moving_diameter`` mode uses the known moving
    assembly diameter (the frame outer radius is only a conservative proxy);
    unknown moving diameter stays UNPROVEN under that mode.  Excursion: the
    legacy ``1.5 * Xmax`` fallback is a proxy, not a proven mechanical limit,
    so the freestanding profile requires declared one-way ``xmech`` and
    reports the proxy case as UNPROVEN instead of PASS.
    """
    freestanding = policy.profile == "freestanding"
    if freestanding and policy.cone_keepout_radius == "moving_diameter":
        if driver.moving_diameter_mm is None:
            return {"prism": None, "status": UNPROVEN,
                    "reason": "moving (radiating) diameter missing; frame outer "
                              "radius is only a conservative proxy",
                    "radius_mode": "moving_diameter"}
        radius_mm = driver.moving_diameter_mm / 2.0
        radius_mode = "moving_diameter"
    else:
        if driver.frame_radius_mm is None:
            return {"prism": None, "status": UNPROVEN,
                    "reason": "woofer frame outer diameter missing",
                    "radius_mode": "woofer_frame_outer_radius"}
        radius_mm = driver.frame_radius_mm
        radius_mode = "woofer_frame_outer_radius"
    excursion = driver.xmech_mm
    excursion_source = "xmech"
    if excursion is None and driver.xmax_mm is not None \
            and not freestanding:
        excursion = policy.cone_keepout_excursion_multiplier * driver.xmax_mm
        excursion_source = "xmax_x1.5_proxy"
    if excursion is None:
        return {"prism": None, "status": UNPROVEN,
                "reason": ("one-way excursion missing (declared xmech required; "
                           "the 1.5*Xmax fallback is an unproven proxy)"
                           if freestanding else "one-way Xmech/Xmax missing"),
                "radius_mode": radius_mode,
                "radius_mm": float(radius_mm)}
    if driver.surround_height_mm is None:
        return {"prism": None, "status": UNPROVEN,
                "reason": "surround height missing",
                "radius_mode": radius_mode, "radius_mm": float(radius_mm),
                "excursion_mm": float(excursion),
                "excursion_source": excursion_source,
                "known_height_mm": float(excursion + policy.c_req_mm)}
    height = excursion + driver.surround_height_mm + policy.c_req_mm
    prism = Prism(centre_xy_mm=(0.0, float(y_w_mm)), radius_mm=float(radius_mm),
                  z0_mm=0.0, z1_mm=float(height), label="cone_sweep")
    return {"prism": prism, "status": PASS, "radius_mode": radius_mode,
            "radius_mm": float(radius_mm), "excursion_mm": float(excursion),
            "excursion_source": excursion_source,
            "surround_height_mm": float(driver.surround_height_mm),
            "height_mm": float(height)}


def projected_cone_shadow(surface: collision.Surface, *, centre_xy_mm: tuple[float, float],
                          radius_mm: float, radius_mode: str = "proxy_circle",
                          step_mm: float = 2.0) -> dict[str, Any]:
    """Front-view (orthographic x/y) overlap of horn *material* with a cone circle.

    Diagnostic only: this never refuses a pose (owner 2026-12-14 -- shadowing is
    decided by phase-correct installed acoustics, not a hard percentage).  The
    projection uses the actual placed triangle material (not the filled mouth
    aperture and not the horn AABB), integrated by deterministic scanlines and
    unioned per scanline so overlapping triangles are not double-counted.
    """
    if not (radius_mm > 0.0):
        raise C.DataQualityError(f"shadow radius must be > 0, got {radius_mm!r}")
    if not (step_mm > 0.0):
        raise C.DataQualityError(f"shadow step_mm must be > 0, got {step_mm!r}")
    cx, cy = (float(centre_xy_mm[0]), float(centre_xy_mm[1]))
    pts_mm = np.asarray(surface.points, dtype=float)[:, :2] * 1e3
    tris = np.asarray(surface.triangles, dtype=np.int64)
    if tris.size == 0:
        return {"overlap_area_mm2": 0.0, "overlap_fraction": 0.0,
                "cone_area_mm2": float(math.pi * radius_mm ** 2),
                "radius_mode": radius_mode, "step_mm": float(step_mm),
                "method": "scanline_union_projected_material_v1"}
    tri_pts = pts_mm[tris]                                   # (T,3,2)
    lo = tri_pts.min(axis=1)
    hi = tri_pts.max(axis=1)
    keep = ((hi[:, 0] >= cx - radius_mm) & (lo[:, 0] <= cx + radius_mm)
            & (hi[:, 1] >= cy - radius_mm) & (lo[:, 1] <= cy + radius_mm))
    tri_pts = tri_pts[keep]
    circle_area = math.pi * radius_mm ** 2
    if tri_pts.shape[0] == 0:
        return {"overlap_area_mm2": 0.0, "overlap_fraction": 0.0,
                "cone_area_mm2": float(circle_area), "radius_mode": radius_mode,
                "step_mm": float(step_mm),
                "method": "scanline_union_projected_material_v1"}
    # All triangle edges (T*3, 2, 2), reused for every scanline.
    edges = np.concatenate([tri_pts[:, [0, 1]], tri_pts[:, [1, 2]],
                            tri_pts[:, [2, 0]]], axis=0)
    tri_index = np.tile(np.arange(tri_pts.shape[0]), 3)
    area = 0.0
    ys = np.arange(cy - radius_mm + step_mm / 2.0, cy + radius_mm, step_mm)
    for y in ys:
        half = math.sqrt(max(0.0, radius_mm ** 2 - (y - cy) ** 2))
        x_lo, x_hi = cx - half, cx + half
        ya, yb = edges[:, 0, 1], edges[:, 1, 1]
        crosses = ((ya - y) * (yb - y) < 0.0)
        if not bool(np.any(crosses)):
            continue
        xa, xb = edges[crosses, 0, 0], edges[crosses, 1, 0]
        t = (y - ya[crosses]) / (yb[crosses] - ya[crosses])
        xs = xa + t * (xb - xa)
        owners = tri_index[crosses]
        intervals: list[tuple[float, float]] = []
        for owner in np.unique(owners):
            vals = xs[owners == owner]
            a = max(float(vals.min()), x_lo)
            b = min(float(vals.max()), x_hi)
            if b > a:
                intervals.append((a, b))
        if not intervals:
            continue
        intervals.sort()
        merged = 0.0
        cur_a, cur_b = intervals[0]
        for a, b in intervals[1:]:
            if a <= cur_b:
                cur_b = max(cur_b, b)
            else:
                merged += cur_b - cur_a
                cur_a, cur_b = a, b
        merged += cur_b - cur_a
        area += merged * step_mm
    return {"overlap_area_mm2": float(area),
            "overlap_fraction": float(area / circle_area) if circle_area else 0.0,
            "cone_area_mm2": float(circle_area), "radius_mode": radius_mode,
            "step_mm": float(step_mm),
            "method": "scanline_union_projected_material_v1",
            "is_collision": False,
            "note": "front-projection overlap is an acoustic diagnostic, "
                    "not a mechanical collision"}


# --------------------------------------------------------------------------- predicates

def evaluate_f1(surface: collision.Surface, solids: Sequence[tuple[str, Any, float]],
                *, method: str = "v2", cutoff_m: float = 0.05,
                missing: Sequence[tuple[str, str]] = ()) -> PredicateResult:
    """F1 exact solid clearance.  ``solids`` = (id, Box|Prism, required_gap_mm)."""
    rows: dict[str, Any] = {}
    statuses: list[str] = []
    worst_gap = math.inf
    worst_solid = None
    worst_witness: Mapping[str, Any] = {}
    for name, solid, required in solids:
        info = _solid_distance(surface, solid, method, max(cutoff_m, 4.0 * required))
        gap = float(info["min_distance_m"])
        if bool(info["intersecting"]):
            status = VIOLATION
        elif gap + _TOL_M >= required:
            status = PASS
        elif not bool(info["exact"]):
            status = UNPROVEN
        else:
            status = VIOLATION
        rows[name] = {
            "status": status, "required_gap_mm": float(required * 1e3),
            "min_distance_mm": float(gap * 1e3), "exact": bool(info["exact"]),
            "intersecting": bool(info["intersecting"]),
            "witness_horn_mm": None if info.get("witness_horn_m") is None
            else [float(v) * 1e3 for v in info["witness_horn_m"]],
            "witness_solid_mm": None if info.get("witness_solid_m") is None
            else [float(v) * 1e3 for v in info["witness_solid_m"]],
            "method": info.get("method"),
        }
        statuses.append(status)
        if gap < worst_gap:
            worst_gap = gap
            worst_solid = name
            worst_witness = rows[name]
    for name, reason in missing:
        rows[name] = {"status": UNPROVEN, "reason": reason}
        statuses.append(UNPROVEN)
    if not rows:
        raise C.DataQualityError("F1 needs at least one declared solid")
    status = worst_status(statuses)
    witness: dict[str, Any] = {"worst_solid": worst_solid,
                               "min_distance_mm": float(worst_gap * 1e3)}
    if worst_solid is not None:
        witness["solid"] = worst_solid
        witness["witness_horn_mm"] = worst_witness.get("witness_horn_mm")
        witness["witness_solid_mm"] = worst_witness.get("witness_solid_mm")
    if missing:
        witness["missing"] = {name: reason for name, reason in missing}
    return PredicateResult(predicate="F1_solid_clearance", status=status,
                           measured={"solids": rows},
                           witness=witness,
                           detail={"clearance_method": method,
                                   "requirement": ">= c_req",
                                   "rows": rows})


def evaluate_f2(surface: collision.Surface, *, cabinet: Cabinet, driver: DriverGeometry,
                y_w_mm: float, policy: PlacementPolicy,
                obstacles: Sequence[tuple[str, collision.Box]] = (),
                method: str = "v2") -> PredicateResult:
    """F2 keep-outs: cone radiation cylinder, port position, mouth aperture prism.

    ``surface`` must already be placed at its world pose (dx, dy, dz); the keep-out
    solids are world coordinates, so the caller owns the single translation.
    """
    rows: dict[str, Any] = {}
    statuses: list[str] = []

    # Finite sweep shared with freestanding F4 (see cone_sweep_prism).  Legacy
    # rows keep their v1 keys; freestanding rows add the radius/excursion modes
    # and the separate cone-shadow diagnostic (never a refusal).
    sweep = cone_sweep_prism(driver, y_w_mm=y_w_mm, policy=policy)
    prism = sweep["prism"]
    if prism is None:
        row: dict[str, Any] = {"status": sweep["status"], "reason": sweep["reason"]}
        for key in ("radius_mode", "radius_mm", "excursion_mm",
                    "excursion_source", "known_height_mm"):
            if key in sweep:
                row[key] = sweep[key]
        rows["cone_keepout"] = row
    else:
        height = float(sweep["height_mm"])
        info = _triangle_prism_distance(surface, prism, cutoff_m=0.05)
        if bool(info["intersecting"]) or float(info["min_distance_m"]) <= _TOL_M:
            status = VIOLATION
        else:
            status = PASS
        rows["cone_keepout"] = {
            "status": status, "height_mm": height,
            "radius_mm": float(sweep["radius_mm"]),
            "radius_mode": sweep["radius_mode"],
            "excursion_mm": float(sweep["excursion_mm"]),
            "excursion_source": sweep["excursion_source"],
            "min_distance_mm": float(info["min_distance_m"] * 1e3),
            "intersecting": bool(info["intersecting"]),
            "witness_horn_mm": None if info.get("witness_horn_m") is None
            else [float(v) * 1e3 for v in info["witness_horn_m"]],
            "witness_solid_mm": None if info.get("witness_solid_m") is None
            else [float(v) * 1e3 for v in info["witness_solid_m"]],
            "solid": prism.to_dict(),
        }
    statuses.append(rows["cone_keepout"]["status"])

    if policy.profile == "freestanding":
        # Shadow is reported against the moving-cone silhouette when known,
        # else the frame circle as an explicitly-labelled proxy.  It is a
        # diagnostic row only and is never appended to ``statuses``.
        if driver.moving_diameter_mm is not None:
            shadow_radius = driver.moving_diameter_mm / 2.0
            shadow_mode = "moving_diameter"
        elif driver.frame_radius_mm is not None:
            shadow_radius = driver.frame_radius_mm
            shadow_mode = "woofer_frame_outer_radius_proxy"
        else:
            shadow_radius = None
            shadow_mode = "unknown"
        if shadow_radius is not None:
            rows["cone_shadow"] = projected_cone_shadow(
                surface, centre_xy_mm=(0.0, float(y_w_mm)),
                radius_mm=float(shadow_radius), radius_mode=shadow_mode,
                step_mm=2.0)
        else:
            rows["cone_shadow"] = {"status": UNPROVEN,
                                   "reason": "no cone/frame radius known for shadow",
                                   "is_collision": False}

    if driver.port_position in policy.port_positions_supported:
        rows["port_keepout"] = {"status": PASS,
                                "port_position": driver.port_position,
                                "reason": "no grounded front-port keep-out size in v1"}
    else:
        rows["port_keepout"] = {
            "status": UNPROVEN, "port_position": driver.port_position,
            "reason": "v1 supports port none/rear only; a front port is UNPROVEN"}
    statuses.append(rows["port_keepout"]["status"])

    z_max = float(surface.points[:, 2].max() * 1e3)
    mouth_z = z_max
    mouth = surface.points[surface.points[:, 2] >= surface.points[:, 2].max() - 1e-9]
    if mouth.size == 0:
        rows["aperture_keepout"] = {"status": UNPROVEN, "reason": "no horn mouth samples"}
    else:
        x0, x1 = float(mouth[:, 0].min() * 1e3), float(mouth[:, 0].max() * 1e3)
        y0 = float(mouth[:, 1].min() * 1e3)
        y1 = float(mouth[:, 1].max() * 1e3)
        # The aperture prism is unbounded forward; an obstacle in front of the mouth plane
        # with overlapping x/y is inside it.
        hits = []
        for name, box in obstacles:
            bx0, by0, bz0 = (float(v) * 1e3 for v in box.lo)
            bx1, by1, bz1 = (float(v) * 1e3 for v in box.hi)
            if bz1 <= mouth_z + _TOL_M:
                continue
            if bx1 <= x0 or bx0 >= x1 or by1 <= y0 or by0 >= y1:
                continue
            hits.append(name)
        if hits:
            status = VIOLATION
        else:
            status = PASS
        rows["aperture_keepout"] = {
            "status": status, "mouth_z_mm": float(mouth_z),
            "aperture_bbox_mm": [x0, y0, x1, y1],
            "obstacles_in_front": hits}
    statuses.append(rows["aperture_keepout"]["status"])

    status = worst_status(statuses)
    witness = {"cone_keepout": rows["cone_keepout"].get("status"),
               "port_keepout": rows["port_keepout"].get("status"),
               "aperture_keepout": rows["aperture_keepout"].get("status"),
               "requirement": "no solid inside the cone radiation cylinder, the port "
                              "keep-out or the mouth aperture prism"}
    return PredicateResult(predicate="F2_keepouts", status=status, measured=rows,
                           witness=witness, detail={"rows": rows})


def evaluate_f3(surface: collision.Surface, *, cabinet: Cabinet, driver: DriverGeometry,
                compression: CompressionDriverGeometry | None, support: SupportGeometry,
                dy_mm: float, dz_mm: float, y_w_mm: float,
                policy: PlacementPolicy) -> PredicateResult:
    """F3 support: seated contact + COM, or a modeled bracket; otherwise UNPROVEN."""
    if support.model not in policy.support_models_product_eligible:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "support model is research-only; missing data is UNPROVEN"},
            detail={"product_eligible": list(policy.support_models_product_eligible)})

    if support.model == "bracket_modeled":
        if support.bracket_box_mm is None:
            return PredicateResult(
                predicate="F3_support", status=UNPROVEN,
                measured={"model": support.model},
                witness={"model": support.model, "reason": "bracket solid not declared"})
        box = collision.Box(lo=tuple(float(v) / 1e3 for v in support.bracket_box_mm[:3]),
                            hi=tuple(float(v) / 1e3 for v in support.bracket_box_mm[3:]))
        placed = collision.transform_surface(surface,
                                             translation_mm=(0.0, dy_mm, dz_mm))
        info = _solid_distance(placed, box, "v2", 0.05)
        gap = float(info["min_distance_m"])
        touching = gap <= 1e-6
        on_top = float(box.lo[1] * 1e3) <= cabinet.height_mm / 2.0 <= float(box.hi[1] * 1e3)
        status = PASS if (touching and on_top) else VIOLATION
        return PredicateResult(
            predicate="F3_support", status=status,
            measured={"model": support.model, "gap_mm": gap * 1e3,
                      "bracket_on_cabinet_top": bool(on_top)},
            witness={"model": support.model, "gap_mm": float(gap * 1e3),
                     "touching": bool(touching), "on_top": bool(on_top)},
            detail={"bracket": box.to_dict()})

    # seated_contact
    if support.spacer_rect_mm is None or support.spacer_height_mm is None:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "seated_contact needs a declared spacer rect and height"})
    if support.material_density_kg_m3 is None:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model, "reason": "horn material density missing"})
    if compression is None or compression.mass_kg is None:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "compression-driver mass missing"})
    if compression.body_length_mm is None:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "compression-driver length missing (COM position)"})
    volume = mesh_volume_and_centroid(surface)
    if volume is None:
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "horn surface is not a closed positive solid"})
    horn_volume_m3, horn_centroid_local_m = volume
    x0, x1, z0, z1 = support.spacer_rect_mm
    pts = surface.points * 1e3
    in_patch = ((pts[:, 0] >= x0) & (pts[:, 0] <= x1)
                & (pts[:, 2] + dz_mm >= z0) & (pts[:, 2] + dz_mm <= z1))
    if not bool(np.any(in_patch)):
        return PredicateResult(
            predicate="F3_support", status=UNPROVEN,
            measured={"model": support.model},
            witness={"model": support.model,
                     "reason": "no horn surface over the declared contact patch"})
    horn_lower_mm = float(pts[in_patch, 1].min()) + dy_mm
    cabinet_top = cabinet.height_mm / 2.0
    needed_spacer = horn_lower_mm - cabinet_top
    if needed_spacer <= 0.0:
        return PredicateResult(
            predicate="F3_support", status=VIOLATION,
            measured={"model": support.model, "needed_spacer_mm": float(needed_spacer)},
            witness={"model": support.model,
                     "reason": "contact patch is not above the cabinet top",
                     "horn_lower_mm": float(horn_lower_mm),
                     "cabinet_top_mm": float(cabinet_top)})
    if abs(needed_spacer - support.spacer_height_mm) > 1e-6:
        return PredicateResult(
            predicate="F3_support", status=VIOLATION,
            measured={"model": support.model, "needed_spacer_mm": float(needed_spacer),
                      "declared_spacer_mm": float(support.spacer_height_mm)},
            witness={"model": support.model,
                     "reason": "declared spacer does not fill the clearance gap",
                     "needed_spacer_mm": float(needed_spacer),
                     "declared_spacer_mm": float(support.spacer_height_mm)})

    horn_mass = horn_volume_m3 * support.material_density_kg_m3
    cd_length_mm = float(compression.body_length_mm)
    cd_centre = np.array([0.0, dy_mm, dz_mm - cd_length_mm / 2.0])
    horn_centre = horn_centroid_local_m * 1e3 + np.array([0.0, dy_mm, dz_mm])
    com = (horn_mass * horn_centre + compression.mass_kg * cd_centre) / (
        horn_mass + compression.mass_kg)
    cx, cz = (x0 + x1) / 2.0, (z0 + z1) / 2.0
    half_x, half_z = (x1 - x0) / 2.0, (z1 - z0) / 2.0
    margin = policy.com_margin_fraction
    inside_x = abs(com[0] - cx) <= half_x * (1.0 - margin)
    inside_z = abs(com[2] - cz) <= half_z * (1.0 - margin)
    status = PASS if (inside_x and inside_z) else VIOLATION
    return PredicateResult(
        predicate="F3_support", status=status,
        measured={"model": support.model, "com_mm": [float(v) for v in com],
                  "horn_mass_kg": float(horn_mass),
                  "compression_driver_mass_kg": float(compression.mass_kg),
                  "needed_spacer_mm": float(needed_spacer),
                  "margin_fraction": float(margin),
                  "contact_polygon_mm": [x0, x1, z0, z1]},
        witness={"model": support.model,
                 "com_mm": [float(v) for v in com],
                 "inside_x": bool(inside_x), "inside_z": bool(inside_z),
                 "contact_polygon_mm": [x0, x1, z0, z1],
                 "margin_fraction": float(margin)},
        detail={"support": support.digest(),
                "reason": "projected COM inside the contact polygon with the policy margin"
                          if status == PASS else "projected COM outside the contact polygon margin"})


def evaluate_f4(surface: collision.Surface, *, driver: DriverGeometry,
                dy_mm: float, dz_mm: float, y_w_mm: float,
                policy: PlacementPolicy) -> PredicateResult:
    """F4 driver safety: cone excursion + surround against the horn's lower surface.

    Freestanding: the *same* finite sweep prism as F2 (surround + excursion +
    ``c_req``, exact triangle-vs-prism distance on the placed surface), so
    F2/F4 cannot disagree and triangle interiors crossing the footprint are
    caught even when every vertex lies outside it.  Legacy: the historical
    vertex-only test, preserved for replay.
    """
    if policy.profile == "freestanding":
        sweep = cone_sweep_prism(driver, y_w_mm=y_w_mm, policy=policy)
        prism = sweep["prism"]
        if prism is None:
            measured = {k: sweep[k] for k in
                        ("radius_mode", "radius_mm", "excursion_mm",
                         "excursion_source", "known_height_mm") if k in sweep}
            return PredicateResult(
                predicate="F4_excursion", status=UNPROVEN, measured=measured,
                witness={"reason": sweep["reason"],
                         "cone_radius_mm": sweep.get("radius_mm")})
        placed = collision.transform_surface(surface,
                                             translation_mm=(0.0, float(dy_mm),
                                                             float(dz_mm)))
        info = _triangle_prism_distance(placed, prism, cutoff_m=0.05)
        violating = bool(info["intersecting"]) \
            or float(info["min_distance_m"]) <= _TOL_M
        status = VIOLATION if violating else PASS
        measured = {
            "z_envelope_mm": float(sweep["height_mm"]),
            "sweep_height_mm": float(sweep["height_mm"]),
            "min_distance_mm": float(info["min_distance_m"] * 1e3),
            "intersecting": bool(info["intersecting"]),
            "exact": bool(info["exact"]),
            "radius_mm": float(sweep["radius_mm"]),
            "radius_mode": sweep["radius_mode"],
            "excursion_mm": float(sweep["excursion_mm"]),
            "excursion_source": sweep["excursion_source"],
            "solid": prism.to_dict(),
            "method": info.get("method"),
            "shared_with_F2": True,
        }
        witness = {
            "min_distance_mm": float(info["min_distance_m"] * 1e3),
            "z_envelope_mm": float(sweep["height_mm"]),
            "cone_radius_mm": float(sweep["radius_mm"]),
            "witness_horn_mm": None if info.get("witness_horn_m") is None
            else [float(v) * 1e3 for v in info["witness_horn_m"]],
            "witness_solid_mm": None if info.get("witness_solid_m") is None
            else [float(v) * 1e3 for v in info["witness_solid_m"]],
            "reason": ("horn material inside the finite cone sweep "
                       "(surround + excursion + c_req)"
                       if violating else
                       "horn material clear of the finite cone sweep; "
                       "front-projection overlap alone is not a collision"),
        }
        return PredicateResult(predicate="F4_excursion", status=status,
                               measured=measured, witness=witness,
                               detail={"shared_sweep_prism": prism.to_dict()})
    if driver.frame_radius_mm is None:
        return PredicateResult(
            predicate="F4_excursion", status=UNPROVEN,
            measured={}, witness={"reason": "woofer frame outer diameter missing"})
    excursion = driver.xmech_mm
    if excursion is None and driver.xmax_mm is not None:
        excursion = policy.cone_keepout_excursion_multiplier * driver.xmax_mm
    if excursion is None or driver.surround_height_mm is None:
        return PredicateResult(
            predicate="F4_excursion", status=UNPROVEN,
            measured={"frame_radius_mm": float(driver.frame_radius_mm),
                      "excursion_mm": None if excursion is None else float(excursion)},
            witness={"reason": "one-way excursion or surround height missing"})
    z_envelope = excursion + driver.surround_height_mm
    pts = surface.points * 1e3
    radius = driver.frame_radius_mm
    inside = (pts[:, 0] ** 2 + (pts[:, 1] + dy_mm - y_w_mm) ** 2) <= radius ** 2
    if not bool(np.any(inside)):
        return PredicateResult(
            predicate="F4_excursion", status=PASS,
            measured={"z_envelope_mm": float(z_envelope)},
            witness={"reason": "no horn surface over the woofer cone footprint",
                     "cone_radius_mm": float(radius)})
    lowest = float((pts[inside, 2] + dz_mm).min())
    status = VIOLATION if lowest < z_envelope - _TOL_M else PASS
    return PredicateResult(
        predicate="F4_excursion", status=status,
        measured={"z_envelope_mm": float(z_envelope), "horn_lowest_z_mm": float(lowest)},
        witness={"horn_lowest_z_mm": float(lowest), "z_envelope_mm": float(z_envelope),
                 "cone_radius_mm": float(radius)},
        detail={"reason": "horn surface inside the cone excursion envelope"
                          if status == VIOLATION else
                          "horn lower surface is in front of the excursion envelope"})
