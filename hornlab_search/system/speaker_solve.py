"""Installed loudspeaker build and solve: horn + cabinet + woofer + port.

This module owns the installed build/merge/solve that used to live in
``tools/system/two_way_library.py`` (2026-12-11 move, Rev 6.2 work order S1).  The tool is now a
thin CLI/facade; the algorithms here are the stored full-model path, unchanged.

Full model (``half=False``)
---------------------------
A closed exterior surface: horn (fundamental-domain mesh rebuilt by the normal mesher at ``epw`` +
4 kHz, then mirrored to the whole horn -- both planes for a quarter design, ``x`` only for a
design whose generator declares ``row_span: half``) and cabinet (Boundary Lab's own generator).
Surface tags:
cabinet wall 2 -> 1, driver cone 3, port mouth 4, horn throat 2.  The horn sits on top of the
box, centred, front edge at ``z = 0``, ``GAP_M = 0.020`` above the top.  The full path is
byte-for-byte the stored one: :func:`merge` writes the same meshio gmsh22 file for the same
points/tris/tags, and the S1 acceptance test pins the stored ``mesh.msh`` sha256.

Half model (``half=True``)
--------------------------
Left-right half about ``x = 0``: quadrants ``"14"`` and solver symmetry plane from
:data:`hornlab_search.mesh.sizing.SYMMETRY_PLANE` (``"yz"`` -> BEAT's ``x`` mirror, positive-x
fundamental domain; read from the installed ``hornlab_beat_bem`` source, not guessed).

* Horn half: the saved quarter mesh (``quadrants="1"``, the same rebuild route as today)
  mirrored in **y only** (:func:`mirror_y`).  Reusing the two-axis :func:`mirror_quarter` here
  would make a full horn, not a half.
* Horn half of a design whose generator **declares** ``row_span: half``: the generator already
  emits the x >= 0 signed-y half (phi -90..+90 deg, mirror plane ``yz``, quadrants ``"14"``), so
  the built surface is taken **directly** -- no y mirror.  The declared span is read once by
  :func:`declared_row_span`; it is never inferred from the geometry.  Absent or ``quarter``
  keeps the historical quarter route above byte for byte.
* Cabinet half: :func:`halve` is the recorded CPU prototype algorithm
  (``docs/evidence/queue_audit_2026-12-11/review_scripts/halve_cabinet_prototype.py``): snap
  nodes within 4 mm of ``x = 0`` onto the plane, split crossing triangles, keep ``x >= 0``.
  Its audit numbers are rechecked by S1: 12in 4709/9306 nodes, 10in 4733/9345, min triangle
  quality 0.4427, area error 0.000381 % / 0.000297 %, every free edge on ``x = 0``, no
  non-manifold edge.
* Merge order/tags/shift are identical to the full model.  The merged half is an open surface
  whose only free edges lie on ``x = 0``; the solver closes it with the symmetry plane.

Physical scope and caveats
--------------------------
The half model is valid only while the cabinet is mirror-symmetric about ``x = 0``.  The
12in/10in library cabinets are (driver and port are offset in y only), and :func:`halve` checks
that the cut produces clean boundary loops.  Source-tag areas are halved in the half model
(``Response.tag_areas_m2``); an impedance is an area-weighted mean pressure per unit
acceleration, so the field per unit acceleration is the symmetric-drive result, but any caller
that converts a tag area to volume velocity must double the half-model area.  This model still
contains no air inside the box, no cone breakup, no surround and no compression driver.

Frequency grid
--------------
:func:`frequencies` is the stored full-range grid (40 Hz-4 kHz, 51 points; never change it).
:func:`installed_frequencies` is the search-grade installed grid: 300, 400, 500 Hz, 1/12-octave
from 600 to 1600 Hz inclusive, then 1/6-octave from 2000 to 4000 Hz inclusive (28 points).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import tempfile
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Mapping

import numpy as np

from ..mesh.sizing import SYMMETRY_PLANE
from ..types import MeshResult

if TYPE_CHECKING:  # pragma: no cover - typing only
    from ..config import Config
    from ..types import Design

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hornlab-two-way-library-v1"
LIBRARY = ROOT / "system_runs" / "two_way_library"
THROAT, CONE, PORT = 2, 3, 4
F_MAX_HZ, EPW, C_AIR = 4000.0, 6.0, 343.0
DISTANCE_M = 10.0           # far field; a nearer listener is a delay per source, applied afterwards
GAP_M = 0.020               # horn rim above the cabinet top; more than one element, so quadrature stays clean

#: Left-right half model: quadrants and the solver flag both come from mesh/sizing.py.
HALF_QUADRANTS = "14"
HALF_SYMMETRY_PLANE = SYMMETRY_PLANE[HALF_QUADRANTS]
if HALF_SYMMETRY_PLANE != "yz":  # pragma: no cover - contract guard, not a tunable
    raise RuntimeError(
        f"mesh/sizing.py maps quadrants {HALF_QUADRANTS!r} to {HALF_SYMMETRY_PLANE!r}; "
        "the installed half model is defined for the yz (x >= 0) plane")
#: The prototype's snap distance; it must stay one value in one place.
HALF_CABINET_SNAP_M = 0.004

_BOX = dict(cap_diameter_m=0.05, cone_depth_m=0.04, depth_m=0.42, height_m=0.62, width_m=0.42, wall_m=0.018,
            port_area_m2=0.002827433388, port_length_m=0.22, port_nfr=0.12, port_roundover_m=0.008,
            port_wall_m=0.003, port_y_m=-0.13, surround_width_m=0.012)
#: Cone diameters are the Sd-equivalent circles of the FaitalPRO 12PR300 and 10PR320.
BOXES = {"12in": dict(_BOX, driver_diameter_m=0.26050655986823856, driver_y_m=0.14),
         "10in": dict(_BOX, driver_diameter_m=0.21019374919894776, driver_y_m=0.179)}
#: S5 cabinet-width variants (plan §11 OD-4: the 14-inch limit is for the HORN, the cabinet is
#: as narrow as the woofer allows).  Dimensions other than width are copied from the base box.
#: 12in frame OD 315.2 mm: 372 - 2*18 - 315.2 = 20.8 mm total, 10.4 mm per side of baffle land
#: between the frame edge and the inner wall (the BL 3.0 mm moving-surface clearance is a
#: separate, smaller check).  10.4 mm is the land justified here for a normal gasket/rebate.
#: 10in frame OD 261.0 mm: 345 - 2*18 - 261.0 = 48.0 mm total, 24.0 mm per side.
BOXES["12in_narrow"] = dict(BOXES["12in"], width_m=0.372)
BOXES["10in_narrow"] = dict(BOXES["10in"], width_m=0.345)
#: R6 compact 10PR320 research box (owner 2026-12-15).  External 300 x 470 x 320 mm, 18 mm
#: walls, driver_y 94.0 mm (141 mm below the top, 10.5 mm frame land), 76 cm2 round-equivalent
#: port, 180 mm.  The net volume is **29.74 L**, not 28 L; the true 220 x 34.5 mm slot is not
#: modelled by the BL provider (label it).  The historical `10in` box is unchanged.
BOXES["10in_28L"] = dict(
    BOXES["10in"], width_m=0.300, height_m=0.470, depth_m=0.320,
    driver_y_m=0.0940, port_area_m2=0.0076, port_length_m=0.180,
    port_nfr=0.0, port_roundover_m=0.008, port_wall_m=0.003, port_y_m=-0.145)

_DESIGN_HASH_RE = re.compile(r"^[0-9a-f]{12}$")

#: Pose offset ``(dx, dy, dz)`` in mm, **additive to the nominal flush placement**.
#:
#: The nominal placement is the historical one: mouth plane at ``z = 0``, rim ``GAP_M`` above the
#: cabinet top, horn centred on ``x = 0``.  This is exactly the offset convention of the stored
#: library cases (``library_leaders.py:705-706``: ``shift = nominal + (dx, dy, 0)``); the third
#: value adds the forward/backward channel that convention never had.  Units are mm because the
#: producers are mm (``system/assembly_pose.py``, ``system/placement/preview.py``); the conversion
#: to metres happens exactly once, in :func:`build_installed`.
POSE_OFFSET_KEYS: tuple[str, str, str] = ("dx_mm", "dy_mm", "dz_mm")

#: A hard plausibility cap.  Beyond this an offset is a unit error, not a placement.
POSE_OFFSET_MAX_MM = 5000.0

#: Which observation frame a build used.  ``frozen_nominal`` keeps the acoustic origin where the
#: flush control put it, so two poses are compared at one fixed seat; ``follows_horn`` would move
#: the origin with the horn and is never selected implicitly.
FRAME_ORIGIN_FROZEN = "frozen_nominal"


def normalise_pose_offset(value) -> tuple[float, float, float]:
    """``(dx, dy, dz)`` in mm from a 2- or 3-value offset, refusing everything else.

    A 2-value offset is the historical stored ``pose_offset_mm`` and means ``(dx, dy, 0)``.  A
    mapping may use :data:`POSE_OFFSET_KEYS`.  ``None`` means the nominal flush placement.  Nothing
    is guessed: wrong lengths, non-finite values and metre-sized numbers are refused.
    """
    if value is None:
        return (0.0, 0.0, 0.0)
    if isinstance(value, Mapping):
        values = tuple(value.get(key) for key in POSE_OFFSET_KEYS)
        if any(v is None for v in values):
            raise DesignResolutionError(f"pose offset mapping lacks {list(POSE_OFFSET_KEYS)}")
        raw: tuple = values
    else:
        try:
            raw = tuple(value)
        except TypeError:
            raise DesignResolutionError(
                f"pose offset must be a 2/3-value sequence or a mapping, got {value!r}") from None
        if len(raw) == 2:
            raw = (raw[0], raw[1], 0.0)
        if len(raw) != 3:
            raise DesignResolutionError(
                f"pose offset needs 2 or 3 values (dx, dy[, dz]) in mm, got {value!r}")
    try:
        offset = tuple(float(v) for v in raw)
    except (TypeError, ValueError):
        raise DesignResolutionError(f"pose offset is not numeric: {value!r}") from None
    if not all(math.isfinite(v) for v in offset):
        raise DesignResolutionError(f"pose offset must be finite, got {offset!r}")
    if any(abs(v) > POSE_OFFSET_MAX_MM for v in offset):
        raise DesignResolutionError(
            f"pose offset {offset!r} mm exceeds {POSE_OFFSET_MAX_MM:g} mm; values look like metres")
    return offset  # type: ignore[return-value]


def pose_offset_from_assembly(pose, horn_points, box: str) -> tuple[float, float, float]:
    """Express an absolute :mod:`assembly_pose` placement as this module's additive offset.

    ``system/assembly_pose.py`` translates the **raw** horn mesh by ``(dx, dy, dz)`` mm and leaves
    the z origin at the mesh's own frame; :func:`build_installed` translates the same raw mesh so
    that the mouth plane lands at ``z = 0`` and the rim ``GAP_M`` above the cabinet top.  The two
    frames therefore differ by exactly the nominal shift, which is recovered here from the rebuilt
    horn points, never from a constant.  The result is a delta with the same physical meaning as a
    stored ``pose_offset_mm``.
    """
    if box not in BOXES:
        raise ValueError(f"box must be one of {sorted(BOXES)}, got {box!r}")
    record = pose.to_dict() if hasattr(pose, "to_dict") else dict(pose)
    if record.get("kind") not in (None, "horn_cabinet_pose_v1"):
        raise DesignResolutionError(
            f"pose record kind is {record.get('kind')!r}, not 'horn_cabinet_pose_v1'")
    if record.get("legal") is not True:
        raise DesignResolutionError(
            "pose is not legal; a refused placement is never built. "
            f"clearance status {record.get('clearance', {}).get('status') if isinstance(record.get('clearance'), Mapping) else None!r}")
    clearance = record.get("clearance")
    if not isinstance(clearance, Mapping) or clearance.get("status") != "PASS":
        raise DesignResolutionError(
            "pose carries no PASS clearance evidence; refusing to build an unproven placement")
    absolute = normalise_pose_offset(record.get("translation_mm"))
    points = np.asarray(horn_points, float)
    if points.ndim != 2 or points.shape[1] != 3 or points.shape[0] == 0:
        raise ValueError(f"horn points must be (n, 3) in metres, got {points.shape}")
    z_max_mm = float(points[:, 2].max()) * 1e3
    nominal_y_mm = (BOXES[box]["height_m"] / 2.0 + GAP_M) * 1e3 - float(points[:, 1].min()) * 1e3
    delta = (absolute[0], absolute[1] - nominal_y_mm, absolute[2] + z_max_mm)
    return normalise_pose_offset(delta)


def nominal_translation_m(horn_points, box: str) -> tuple[float, float, float]:
    """The historical flush translation in metres: mouth at ``z = 0``, rim ``GAP_M`` above the top."""
    points = np.asarray(horn_points, float)
    top = BOXES[box]["height_m"] / 2.0
    return (0.0, top + GAP_M - float(points[:, 1].min()), -float(points[:, 2].max()))



class DesignResolutionError(RuntimeError):
    """A design hash or case record could not be resolved to one saved design."""


class AmbiguousDesignError(DesignResolutionError):
    """A bare design hash matched more than one run and no run hint was supplied."""


# --------------------------------------------------------------------------- frequency grid


def frequencies() -> np.ndarray:
    """40 Hz-4 kHz: third octaves to 400 Hz, twelfth octaves above (the stored full grid)."""
    low = 400.0 * 2.0 ** (np.arange(-10, 0) / 3.0)
    high = 400.0 * 2.0 ** (np.arange(0, 41) / 12.0)
    return np.round(np.concatenate([low, high[high <= F_MAX_HZ * 1.01]]), 3)


def installed_frequencies() -> np.ndarray:
    """Search-grade installed grid: 300-4000 Hz, 28 points (S1 pinned decision 5).

    Construction, stated so it cannot drift:
    * 300, 400, 500 Hz exactly;
    * 1/12-octave anchored at 600 Hz through 1511.9 Hz, then the band endpoint 1600 Hz
      (18 points in 600-1600 inclusive);
    * 1/6-octave from 2000 to 4000 Hz inclusive (7 points; 4000 Hz is exact).
    """
    low = np.array([300.0, 400.0, 500.0])
    mid = 600.0 * 2.0 ** (np.arange(0, 17) / 12.0)     # 600 .. 1511.9 Hz
    mid = np.concatenate([mid, [1600.0]])               # inclusive band endpoint
    high = 2000.0 * 2.0 ** (np.arange(0, 7) / 6.0)      # 2000 .. 4000 Hz inclusive
    out = np.round(np.concatenate([low, mid, high]), 3)
    if not np.all(np.diff(out) > 0.0):  # pragma: no cover - construction guard
        raise RuntimeError("installed_frequencies() is not strictly increasing")
    return out


def grid_id(freqs_hz) -> str:
    """Stable id of a frequency grid: ``g<N>_<sha16 of the rounded values>``.

    Used in the score diagnostics and in the fitness cache identity so that a score computed on one
    grid can never be compared with, or reused as, a score on another (protocol §4: never compare
    across frequency grids).  Derived from the values, never hand-assigned.
    """
    values = [round(float(f), 3) for f in np.asarray(freqs_hz, dtype=float).ravel()]
    payload = json.dumps(values, separators=(",", ":")).encode()
    return f"g{len(values)}_{hashlib.sha256(payload).hexdigest()[:8]}"


def installed_grid_id() -> str:
    """The id of the current search-grade installed grid."""
    return grid_id(installed_frequencies())


#: Named installed simulation grids.  Nothing is inferred from a stored record:
#:
#: * ``"search"`` -- the frozen 28-point search grid (:func:`installed_frequencies`,
#:   ``g28_5dd2b042``); the default of every search and cache path, never changed here;
#: * ``"full"`` -- the 51-point grid of the stored campaign/reference cases
#:   (:func:`frequencies`, ``g51_a7aba877``); reference work requests it explicitly.
INSTALLED_GRID_NAMES: tuple[str, ...] = ("search", "full")


def installed_grid_frequencies(name: str = "search") -> np.ndarray:
    """The frequency vector of a **named** installed grid; an unknown name is refused."""
    grids = {"search": installed_frequencies, "full": frequencies}
    key = str(name)
    if key not in grids:
        raise ValueError(
            f"unknown installed frequency grid {name!r}; named grids: {list(INSTALLED_GRID_NAMES)}")
    return grids[key]()


def installed_grid_id_for(name: str = "search") -> str:
    """The derived grid id of a named installed grid."""
    return grid_id(installed_grid_frequencies(name))


# --------------------------------------------------------------------------- favourites / mesh io


def favorites() -> dict[str, dict]:
    import yaml
    raw = yaml.safe_load((ROOT / "docs/favorites/FAVORITES.yaml").read_text(encoding="utf-8"))
    return {e["id"]: e for e in raw["favorites"] if e.get("status") == "active"}


def read_mesh(path: Path):
    import meshio
    m = meshio.read(path)
    tris = np.concatenate([c.data for c in m.cells if c.type == "triangle"])
    tags = np.concatenate([t for c, t in zip(m.cells, m.cell_data["gmsh:physical"]) if c.type == "triangle"])
    return np.asarray(m.points, float), tris.astype(int), tags.astype(int)


def write_mesh(path: Path, points, tris, tags) -> None:
    import meshio
    path.parent.mkdir(parents=True, exist_ok=True)
    tags = np.asarray(tags, np.int32)
    meshio.write(path, meshio.Mesh(points, [("triangle", tris)], cell_data={"gmsh:physical": [tags], "gmsh:geometrical": [tags]}),
                 file_format="gmsh22", binary=False)


def signed_volume(points, tris) -> float:
    a, b, c = (points[tris[:, i]] for i in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def check_closed(points, tris, name: str) -> None:
    """Every edge is used once in each direction, and the normals point outward."""
    edges = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    directed = set(map(tuple, edges.tolist()))
    if len(directed) != len(edges) or any((b, a) not in directed for a, b in directed):
        raise ValueError(f"{name}: the surface is not closed and consistently oriented")
    if signed_volume(points, tris) <= 0:
        raise ValueError(f"{name}: normals point inward")


# --------------------------------------------------------------------------- symmetry mirrors


def mirror_quarter(points, tris, tags):
    """The whole horn from its x >= 0, y >= 0 quarter. Nodes on a symmetry plane are shared, not copied."""
    for axis in (0, 1):
        on_plane = np.abs(points[:, axis]) < 1e-9
        index = np.where(on_plane, np.arange(len(points)), len(points) + np.cumsum(~on_plane) - 1)
        flip = np.ones(3)
        flip[axis] = -1.0
        tris = np.concatenate([tris, index[tris][:, ::-1]])          # reversed: a mirror flips orientation
        points = np.concatenate([points, points[~on_plane] * flip])
        tags = np.concatenate([tags, tags])
    return points, tris, tags


def mirror_axis(points, tris, tags, axis: int):
    """Mirror a fundamental-domain patch across one plane; nodes on the plane are shared.

    This is the single-axis mirror used by the half model.  ``mirror_quarter`` is deliberately
    kept separate: it runs BOTH axes and is the stored full-model path.
    """
    if axis not in (0, 1, 2):
        raise ValueError(f"mirror axis must be 0, 1 or 2, got {axis!r}")
    on_plane = np.abs(points[:, axis]) < 1e-9
    index = np.where(on_plane, np.arange(len(points)), len(points) + np.cumsum(~on_plane) - 1)
    flip = np.ones(3)
    flip[axis] = -1.0
    mirrored_tris = np.concatenate([tris, index[tris][:, ::-1]])
    mirrored_points = np.concatenate([points, points[~on_plane] * flip])
    mirrored_tags = np.concatenate([tags, tags])
    return mirrored_points, mirrored_tris, mirrored_tags


def mirror_y(points, tris, tags):
    """The left-right half horn from its x >= 0, y >= 0 quarter: mirror in y ONLY."""
    return mirror_axis(points, tris, tags, 1)


#: What part of a symmetric horn a mesh holds -> the axes to mirror to get all of it.
_QUADRANT_AXES: dict[str, tuple[int, ...]] = {"1234": (), "14": (0,), "12": (1,), "1": (0, 1)}


def mesh_quadrants(points) -> str:
    """Which part of the horn these points hold, read off the points: ``"1234"``, ``"14"``, ``"12"`` or ``"1"``.

    A search meshes a quarter or half and stores that patch as ``mesh.msh``; an installed build stores the whole
    horn.  The horn axis is x = y = 0 and the throat ring lies around it, so a whole horn always reaches below zero
    in x and y.  Asking the points cannot go stale the way a config value or a file name can.
    """
    one_sided = np.asarray(points, float)[:, :2].min(axis=0) >= -1e-9
    return next(code for code, axes in _QUADRANT_AXES.items()
                if tuple(bool(v) for v in one_sided) == (0 in axes, 1 in axes))


def expand_quadrants(points, tris, tags, quadrants: str):
    """The whole horn from the part ``quadrants`` names, or :class:`ValueError` for an unknown code."""
    code = str(quadrants)
    if code not in _QUADRANT_AXES:
        raise ValueError(f"unknown quadrants {quadrants!r}; known {sorted(_QUADRANT_AXES)}")
    axes = _QUADRANT_AXES[code]
    if axes == (0, 1):
        return mirror_quarter(points, tris, tags)
    return mirror_axis(points, tris, tags, axes[0]) if axes else (points, tris, tags)


def read_whole_horn(path: Path):
    """:func:`read_mesh`, with a stored quarter or half mirrored out to the whole horn.

    Anything that places a horn needs this one: the flush height comes from the lowest rim point and a clearance
    from every wall, and a quarter has neither below the axis.
    """
    points, tris, tags = read_mesh(path)
    return expand_quadrants(points, tris, tags, mesh_quadrants(points))


# --------------------------------------------------------------------------- cabinet halving


def triangle_quality(points, tris) -> np.ndarray:
    """Dimensionless triangle quality 4*sqrt(3)*A / sum(edge^2): 1 equilateral, -> 0 degenerate."""
    a, b, c = (np.asarray(points)[np.asarray(tris)[:, i]] for i in range(3))
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    l2 = ((b - a) ** 2).sum(1) + ((c - b) ** 2).sum(1) + ((a - c) ** 2).sum(1)
    return 4.0 * np.sqrt(3.0) * area / l2


def triangle_area(points, tris) -> np.ndarray:
    a, b, c = (np.asarray(points)[np.asarray(tris)[:, i]] for i in range(3))
    return 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def halve(points, tris, tags, snap_m: float = HALF_CABINET_SNAP_M):
    """Snap near-plane nodes to x = 0, split triangles that still cross, keep x >= 0.

    Copied from the recorded CPU prototype
    ``docs/evidence/queue_audit_2026-12-11/review_scripts/halve_cabinet_prototype.py`` (the
    prototype file itself is provenance and is not modified).
    """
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


def half_surface_audit(points, tris, *, full_area_m2: float | None = None, tol: float = 1e-9) -> dict:
    """Measurable integrity of an open half surface (the cut is x = 0).

    Returns node/triangle counts, min triangle quality, area and area error, free-edge and
    non-manifold-edge counts, boundary-node degree, duplicate nodes on x = 0, x_min and signed
    volume.  No threshold is invented here; :func:`check_half_surface` applies the model's
    structural requirements.
    """
    p = np.asarray(points, float)
    t = np.asarray(tris, int)
    if t.size == 0:
        raise ValueError("half surface has no triangles")
    area = float(triangle_area(p, t).sum())
    quality = triangle_quality(p, t)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    und = np.sort(edges, axis=1)
    uniq, counts = np.unique(und, axis=0, return_counts=True)
    free = uniq[counts == 1]
    nonmanifold = uniq[counts > 2]
    free_x = np.abs(p[free, 0]) if len(free) else np.zeros(0)
    boundary_nodes = np.unique(free.ravel()) if len(free) else np.zeros(0, int)
    if boundary_nodes.size:
        _, boundary_degree = np.unique(free.ravel(), return_counts=True)
        all_degree_two = bool(np.all(boundary_degree == 2))
    else:
        all_degree_two = True
    on_plane = np.abs(p[:, 0]) <= tol
    if int(on_plane.sum()):
        rounded = np.round(p[on_plane][:, 1:], 12)
        duplicate_plane_nodes = int(len(rounded) - len(np.unique(rounded, axis=0)))
    else:
        duplicate_plane_nodes = 0
    return {
        "nodes": int(len(p)),
        "triangles": int(len(t)),
        "min_quality": float(quality.min()),
        "p01_quality": float(np.quantile(quality, 0.01)),
        "area_m2": area,
        "full_area_m2": None if full_area_m2 is None else float(full_area_m2),
        "area_error_pct": (None if full_area_m2 is None
                           else abs(area - float(full_area_m2) / 2.0) / (float(full_area_m2) / 2.0) * 100.0),
        "free_edges": int(len(free)),
        "free_edge_max_abs_x": float(free_x.max()) if free_x.size else 0.0,
        "non_manifold_edges": int(len(nonmanifold)),
        "boundary_nodes": int(boundary_nodes.size),
        "boundary_node_degree_two": all_degree_two,
        "symmetry_plane_nodes": int(on_plane.sum()),
        "duplicate_symmetry_nodes": duplicate_plane_nodes,
        "x_min": float(p[:, 0].min()),
        "signed_volume_m3": signed_volume(p, t),
    }


def check_half_surface(points, tris, name: str, *, tol: float = 1e-9) -> dict:
    """Require a clean x >= 0 half: closure onto x = 0, orientation, no non-manifold edge.

    Structural requirements only, all derived from the model (not an acoustic threshold):
    positive-x fundamental domain, every free edge on x = 0, each boundary node in exactly two
    free edges (clean loops), no edge used more than twice, consistently oriented interior
    edges, no duplicate nodes on the symmetry plane, and positive signed volume (outward
    normals).
    """
    audit = half_surface_audit(points, tris, tol=tol)
    if audit["x_min"] < -tol:
        raise ValueError(f"{name}: geometry crosses x = 0 (xmin {audit['x_min']:.3e} m)")
    if audit["free_edge_max_abs_x"] > tol:
        raise ValueError(f"{name}: a free edge leaves the x = 0 symmetry plane "
                         f"(max |x| {audit['free_edge_max_abs_x']:.3e} m)")
    if audit["non_manifold_edges"]:
        raise ValueError(f"{name}: {audit['non_manifold_edges']} non-manifold edge(s)")
    if not audit["boundary_node_degree_two"]:
        raise ValueError(f"{name}: symmetry-plane boundary nodes do not form closed loops "
                         "(a boundary node is not in exactly two free edges)")
    if audit["duplicate_symmetry_nodes"]:
        raise ValueError(f"{name}: {audit['duplicate_symmetry_nodes']} duplicate node(s) on x = 0; "
                         "the mirror would not share them")
    if audit["signed_volume_m3"] <= 0:
        raise ValueError(f"{name}: normals point inward (signed volume <= 0)")
    # consistent interior orientation: an edge used twice must appear in both directions
    t = np.asarray(tris, int)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    und = np.sort(edges, axis=1)
    uniq, counts = np.unique(und, axis=0, return_counts=True)
    counts_by = {tuple(map(int, e)): int(c) for e, c in zip(uniq, counts)}
    directed = set(map(tuple, edges.tolist()))
    for a, b in directed:
        key = (a, b) if a < b else (b, a)
        if counts_by[key] == 2 and (b, a) not in directed:
            raise ValueError(f"{name}: interior edge {key} is used twice in the same direction; "
                             "the surface is not consistently oriented")
    return audit


# --------------------------------------------------------------------------- merge / build


def _write_mesh_meta(path: Path, info: dict) -> None:
    summary = {"summary": {"tags": info["tags"]}}
    for key in ("half", "quadrants", "symmetry_plane"):
        if key in info:
            summary[key] = info[key]
    path.with_name("mesh_meta.json").write_text(json.dumps(summary), encoding="utf-8")


def merge(horn: Path, cabinet: Path, translation_m, out: Path) -> dict:
    """Two disjoint closed surfaces in one mesh file. Cabinet tags: 2 wall, 3 driver, 4 port mouth."""
    hp, ht, hg = read_mesh(horn)
    cp, ct, cg = read_mesh(cabinet)
    hp = hp + np.asarray(translation_m, float)
    check_closed(hp, ht, "horn")
    check_closed(cp, ct, "cabinet")
    tags = np.concatenate([hg, np.where(cg == 2, 1, cg)])
    points, tris = np.concatenate([hp, cp]), np.concatenate([ht, ct + len(hp)])
    if set(np.unique(tags)) != {1, THROAT, CONE, PORT}:
        raise ValueError(f"unexpected surface tags {sorted(set(tags.tolist()))}")
    write_mesh(out, points, tris, tags)
    counts = {str(t): int((tags == t).sum()) for t in np.unique(tags)}
    info = {"points": len(points), "triangles": len(tris), "tags": counts}
    _write_mesh_meta(out, info)
    lengths = np.linalg.norm(points[tris] - points[np.roll(tris, 1, axis=1)], axis=2)
    info.update({"edge_mm": {"median": round(float(np.median(lengths)) * 1e3, 2), "p99": round(float(np.quantile(lengths, .99)) * 1e3, 2),
                             "max": round(float(lengths.max()) * 1e3, 2)},
                 "bbox_m": [*points.min(0).round(5).tolist(), *points.max(0).round(5).tolist()],
                 "sha256": hashlib.sha256(out.read_bytes()).hexdigest()})
    return info


def merge_half(horn_points, horn_tris, horn_tags, cabinet_points, cabinet_tris, cabinet_tags,
               translation_m, out: Path) -> dict:
    """Merge two x >= 0 half surfaces into the open half model (symmetry plane x = 0).

    Tags and translation follow :func:`merge` exactly: cabinet wall 2 -> 1, driver 3, port 4,
    horn throat 2.  The returned info carries the half model's quadrants and solver symmetry
    flag so a solve cannot pair a half mesh with the full-domain flag.
    """
    hp = np.asarray(horn_points, float) + np.asarray(translation_m, float)
    ht = np.asarray(horn_tris, int)
    hg = np.asarray(horn_tags, int)
    cp = np.asarray(cabinet_points, float)
    ct = np.asarray(cabinet_tris, int)
    cg = np.asarray(cabinet_tags, int)
    horn_audit = check_half_surface(hp, ht, "horn half")
    cabinet_audit = check_half_surface(cp, ct, "cabinet half")
    tags = np.concatenate([hg, np.where(cg == 2, 1, cg)])
    points, tris = np.concatenate([hp, cp]), np.concatenate([ht, ct + len(hp)])
    if set(np.unique(tags)) != {1, THROAT, CONE, PORT}:
        raise ValueError(f"unexpected surface tags {sorted(set(tags.tolist()))}")
    merged_audit = check_half_surface(points, tris, "merged half")
    write_mesh(out, points, tris, tags)
    counts = {str(t): int((tags == t).sum()) for t in np.unique(tags)}
    info = {"points": len(points), "triangles": len(tris), "tags": counts,
            "half": True, "quadrants": HALF_QUADRANTS, "symmetry_plane": HALF_SYMMETRY_PLANE,
            "snap_m": float(HALF_CABINET_SNAP_M)}
    _write_mesh_meta(out, info)
    lengths = np.linalg.norm(points[tris] - points[np.roll(tris, 1, axis=1)], axis=2)
    info.update({"edge_mm": {"median": round(float(np.median(lengths)) * 1e3, 2), "p99": round(float(np.quantile(lengths, .99)) * 1e3, 2),
                             "max": round(float(lengths.max()) * 1e3, 2)},
                 "bbox_m": [*points.min(0).round(5).tolist(), *points.max(0).round(5).tolist()],
                 "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                 "horn_audit": horn_audit, "cabinet_audit": cabinet_audit,
                 "merged_audit": merged_audit})
    return info


def _library(library: str | Path | None) -> Path:
    return Path(library) if library is not None else LIBRARY


#: Row spans the installed builder serves: the historical quarter and the signed-y half.
ROW_SPANS = ("quarter", "half")
#: Declared spans that are a DIFFERENT model; named so a refusal says what was asked for.
_OTHER_ROW_SPANS = {
    "half_xz": "the upper half (quadrants '12', mirror plane xz)",
    "full": "the full ring (quadrants '1234', no symmetry plane)",
}


def declared_row_span(cfg: "Config | None") -> str:
    """The generator's **declared** row span: ``"quarter"`` or ``"half"``.

    One place reads the declaration, from the resolved config's generator block
    (``cfg.raw["generator"]``): ``rows.row_span`` (the record surface that
    ``record_body.canonical_record_v2`` writes) or the equivalent ``row_span`` / ``span`` key on
    the generator block itself (``grid.py``'s own declaration, and the one every half config in
    ``examples/`` uses; same precedence as ``design/recipe_meta.py``).  Absent means the
    historical quarter.

    Nothing here looks at the geometry: a reduced mesh is built from the span the config asked
    for, so a quarter and a half of the same horn can never be confused.  Conflicting keys, an
    unknown value, or ``half_xz`` / ``full`` raise :class:`DesignResolutionError` instead of
    building a different model than the config declares.
    """
    gen = None
    raw = getattr(cfg, "raw", None)
    if isinstance(raw, Mapping):
        gen = raw.get("generator")
    if gen is None:
        gen = getattr(cfg, "generator", None)
    if gen is None:
        return "quarter"
    if not isinstance(gen, Mapping):
        raise DesignResolutionError(
            f"the generator block must be a mapping to declare a row span, got {type(gen).__name__}")
    blocks: list[tuple[str, Mapping]] = []
    rows = gen.get("rows")
    if rows is not None:
        if not isinstance(rows, Mapping):
            raise DesignResolutionError(
                f"generator.rows must be a mapping, got {type(rows).__name__}")
        blocks.append(("generator.rows", rows))
    blocks.append(("generator", gen))
    declared: list[tuple[str, str]] = []
    for where, block in blocks:
        for key in ("row_span", "span"):
            if block.get(key) is None:
                continue
            declared.append((f"{where}.{key}", str(block[key]).strip().lower()))
    if not declared:
        return "quarter"
    values = {value for _, value in declared}
    if len(values) > 1:
        raise DesignResolutionError(
            "the generator declares conflicting row spans: "
            + ", ".join(f"{where}={value!r}" for where, value in declared))
    span = values.pop()
    if span in ROW_SPANS:
        return span
    if span in _OTHER_ROW_SPANS:
        raise DesignResolutionError(
            f"row_span {span!r} is {_OTHER_ROW_SPANS[span]}; the installed builder serves the "
            "quarter (quadrants '1') and the signed-y half (quadrants '14', mirror plane yz) only")
    raise DesignResolutionError(
        f"unknown row_span {span!r} in the generator block; known {list(ROW_SPANS)} "
        f"(and refused: {sorted(_OTHER_ROW_SPANS)})")


def _build_horn_quarter(design: "Design", cfg: "Config", out_dir: Path, epw: float, f_max_hz: float):
    """Rebuild the saved horn mesh through the normal mesher route.

    ``quadrants="1"`` (the historical quarter) for a design that declares no row span or
    ``quarter``.  A generator that declares ``row_span: half`` emits the x >= 0 signed-y half
    itself and needs ``quadrants="14"``: ``mesh/grid_build.py`` refuses a half grid meshed as a
    quarter (and the mesher's own quadrant check would pair it with the wrong solver flag).
    """
    from dataclasses import replace

    from ..config import mesh_spec
    from ..mesh.build import build_mesh
    quadrants = HALF_QUADRANTS if declared_row_span(cfg) == "half" else "1"
    spec = replace(mesh_spec("screen", cfg), epw=float(epw), f_max_hz=float(f_max_hz),
                   quadrants=quadrants)
    return build_mesh(design, spec, cfg, Path(out_dir) / "quarter", mode="screen")


# ------------------------------------------------------------------ explicit geometry
#
# Some research geometries are stored as point-grid ARRAYS (the E1_D80 half-span surface), not as
# a design recipe.  Rebuilding such a case through the recipe route would silently regenerate the
# recipe's NEUTRAL surface, so the installed builder takes the arrays themselves and binds their
# canonical content digest into the physical identity (``speaker_fitness``).  Units are
# MILLIMETRES -- the ``inner_points``/``outer_points`` convention ``mesh/grid_build._resolve_grid``
# uses (the mesher scales them with ``scale_to_metres=True``).

#: Keys an explicit-geometry mapping must carry.  ``sha256`` is the caller's claim, never trusted.
EXPLICIT_GEOMETRY_KEYS = ("inner_points", "meta", "wall_thickness_mm", "sha256")


def explicit_geometry_digest(inner_points) -> str:
    """Canonical content digest of an explicit inner grid.

    SHA-256 of the little-endian float64 bytes of the C-ordered array, so the same numeric grid
    hashes the same whether it arrived as nested lists, a float32 copy or a Fortran-ordered array.
    This is the ONE definition: the builder, the physical identity and any evidence record use it.
    """
    try:
        arr = np.ascontiguousarray(np.asarray(inner_points, dtype="<f8"))
    except (TypeError, ValueError) as exc:
        raise DesignResolutionError(
            f"explicit geometry inner_points is not a numeric array: {exc}") from None
    if arr.ndim != 3 or arr.shape[2] != 3 or min(arr.shape[0], arr.shape[1]) < 2:
        raise DesignResolutionError(
            "explicit geometry inner_points must be (n_phi, n_s + 1, 3) in millimetres, "
            f"got {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise DesignResolutionError("explicit geometry inner_points contains non-finite values")
    return hashlib.sha256(arr.tobytes()).hexdigest()


def normalise_explicit_geometry(explicit: Mapping, *, declared_span: str | None = None) -> dict:
    """Validate an explicit-geometry mapping; return its canonical form with the digest re-derived.

    The supplied ``sha256`` is a **claim**: it must equal :func:`explicit_geometry_digest` of the
    supplied ``inner_points`` or this refuses before any mesher call.  ``meta`` is the point-grid
    meta (``rows_grid_points`` shape: ``row_span``/``half_model``/``source_auto_angle_deg``...) and
    must agree with the arrays, which are the signed-y half (x >= 0, quadrants ``"14"``) or the
    quarter.  Idempotent: a normalised mapping normalises to itself.

    ``declared_span`` is the **recipe's** own declaration (:func:`declared_row_span`, ``None`` when
    the caller has no config).  It is carried in the canonical form (and therefore in the identity
    binding) as ``declared_span`` so a case built under one declaration cannot be served for the
    other; it never overrides the arrays' span, which alone decides the quadrants.
    """
    if not isinstance(explicit, Mapping):
        raise DesignResolutionError(
            f"explicit_geometry must be a mapping, got {type(explicit).__name__}")
    missing = [key for key in EXPLICIT_GEOMETRY_KEYS if key not in explicit]
    if missing:
        raise DesignResolutionError(
            f"explicit_geometry is missing {missing}; it needs inner_points (n_phi, n_s + 1, 3 "
            "millimetres), meta (the point-grid meta), wall_thickness_mm and sha256")
    digest = explicit_geometry_digest(explicit["inner_points"])
    inner = np.ascontiguousarray(np.asarray(explicit["inner_points"], dtype="<f8"))
    claimed = str(explicit["sha256"] or "").strip().lower()
    if claimed != digest:
        raise DesignResolutionError(
            f"explicit geometry sha256 {claimed or '<empty>'} is not the sha256 of the supplied "
            f"inner_points ({digest}); the arrays and the declared hash disagree, refusing before "
            "any mesher call")
    meta = explicit["meta"]
    if not isinstance(meta, Mapping):
        raise DesignResolutionError(
            f"explicit geometry meta must be a mapping, got {type(meta).__name__}")
    meta = dict(meta)
    span = str(meta.get("row_span") or meta.get("span") or "quarter").strip().lower()
    if span not in ROW_SPANS:
        raise DesignResolutionError(
            f"explicit geometry declares row span {span!r}; the installed builder serves "
            f"{list(ROW_SPANS)} only")
    half_model = bool(meta.get("half_model", span == "half"))
    if half_model != (span == "half"):
        raise DesignResolutionError(
            f"explicit geometry meta is inconsistent: row span {span!r} but half_model="
            f"{half_model}")
    meta["row_span"] = span
    meta.setdefault("half_model", half_model)
    if declared_span is None:
        declared_span = explicit.get("declared_span")
    if declared_span is not None:
        declared_span = str(declared_span).strip().lower()
        if declared_span not in ROW_SPANS:
            raise DesignResolutionError(
                f"the recipe's declared row span {declared_span!r} is not one of "
                f"{list(ROW_SPANS)}")
    try:
        wall = float(explicit["wall_thickness_mm"])
    except (TypeError, ValueError):
        raise DesignResolutionError(
            "explicit geometry wall_thickness_mm must be a number, got "
            f"{explicit['wall_thickness_mm']!r}") from None
    if not (math.isfinite(wall) and wall > 0.0):
        raise DesignResolutionError(
            f"explicit geometry wall_thickness_mm must be positive, got {wall!r}")
    outer = explicit.get("outer_points")
    if outer is not None:
        try:
            outer = np.ascontiguousarray(np.asarray(outer, dtype="<f8"))
        except (TypeError, ValueError) as exc:
            raise DesignResolutionError(
                f"explicit geometry outer_points is not a numeric array: {exc}") from None
        if outer.shape != inner.shape:
            raise DesignResolutionError(
                f"explicit geometry outer_points {outer.shape} must match inner_points "
                f"{inner.shape}")
        if not np.all(np.isfinite(outer)):
            raise DesignResolutionError(
                "explicit geometry outer_points contains non-finite values")
    kind = str(explicit.get("kind") or "point_grid").strip()
    if not kind:
        raise DesignResolutionError("explicit geometry kind must be a non-empty string")
    return {"inner_points": inner, "outer_points": outer, "meta": meta,
            "wall_thickness_mm": wall, "sha256": digest, "kind": kind,
            "shape": [int(v) for v in inner.shape], "span": span,
            "declared_span": declared_span,
            "outer_points_sha256": (None if outer is None
                                    else hashlib.sha256(outer.tobytes()).hexdigest())}


def explicit_geometry_binding(explicit: Mapping) -> dict:
    """The hash-only binding of a NORMALISED explicit geometry (case record + physical identity).

    No arrays: the content digest, the caller's kind label, the grid shape, the **surface** span
    the arrays are and -- when the recipe that named them declared one -- that declaration.  The
    surface span decides the quadrants; the declared span is what keeps a case built under a
    quarter recipe from being served for a half-declared request (and the reverse), because both
    are part of the byte-verified binding.  ``outer_points_sha256`` appears only when an outer
    shell was supplied.
    """
    binding = {"sha256": str(explicit["sha256"]), "kind": str(explicit["kind"]),
               "shape": [int(v) for v in explicit["shape"]], "row_span": str(explicit["span"])}
    if explicit.get("declared_span") is not None:
        binding["declared_span"] = str(explicit["declared_span"])
    if explicit.get("outer_points_sha256"):
        binding["outer_points_sha256"] = str(explicit["outer_points_sha256"])
    return binding


def _build_horn_explicit(explicit: Mapping, cfg: "Config", out_dir: Path, epw: float,
                         f_max_hz: float):
    """Mesh supplied point-grid arrays exactly as a declared recipe would be (no recipe rebuild).

    ``grid_build.build_grid_mesh`` owns the mesher call and its guards.  The quadrants come from
    the **arrays'** declared span (``"14"`` half, ``"1"`` quarter), never from the recipe: a stored
    surface may be a different span than the recipe that names it (the X04 E1_D80 half under its
    quarter-declared config).  The pairing is still never guessed -- ``grid_build`` itself refuses
    a grid meshed with the wrong quadrants, and the identity binding records the recipe's
    ``declared_span`` beside the arrays' ``row_span``.
    """
    from ..config import mesh_spec
    from ..mesh import build as mesh_build
    from ..mesh import grid_build

    span = str(explicit["span"])
    quadrants = HALF_QUADRANTS if span == "half" else "1"
    spec = replace(mesh_spec("screen", cfg), epw=float(epw), f_max_hz=float(f_max_hz),
                   quadrants=quadrants)
    geometry = {"inner_points": explicit["inner_points"], "meta": dict(explicit["meta"]),
                "wall_thickness_mm": float(explicit["wall_thickness_mm"])}
    if explicit.get("outer_points") is not None:
        geometry["outer_points"] = explicit["outer_points"]
    target = Path(out_dir) / "quarter"
    target.mkdir(parents=True, exist_ok=True)
    return grid_build.build_grid_mesh(geometry, spec, target / "mesh.msh", cfg,
                                      mode="screen", mounting=mesh_build.mounting_of(cfg))


def _reduced_horn(design: "Design", cfg: "Config", out_dir: Path, epw: float, f_max_hz: float,
                  *, explicit: Mapping | None = None):
    """The reduced horn mesh this build asks for and the row span it is: ``(span, result)``.

    ``explicit`` is a NORMALISED explicit geometry (arrays supplied by the caller); absent, the
    recipe mesher route is taken exactly as before.  Both return the mesh result (``.path``).
    """
    if explicit is not None:
        return str(explicit["span"]), _build_horn_explicit(explicit, cfg, Path(out_dir), epw,
                                                           f_max_hz)
    return declared_row_span(cfg), _build_horn_quarter(design, cfg, Path(out_dir), epw, f_max_hz)


def _expand_horn_full(points, tris, tags, span: str):
    """The closed full horn from one reduced surface.

    A declared signed-y half is already the full vertical extent: mirror in ``x`` only.  A quarter
    is mirrored on both axes, the historical route.
    """
    if span == "half":
        return mirror_axis(points, tris, tags, axis=0)
    return mirror_quarter(points, tris, tags)


def _check_reference_bounds(points, reference_mesh: str | Path) -> float:
    """The rebuilt horn must not be a macroscopically different horn (2 mm, as today)."""
    stored = read_mesh(Path(reference_mesh))[0]
    moved = float(max(np.abs(stored.min(0) - points.min(0)).max(),
                      np.abs(stored.max(0) - points.max(0)).max()))
    if moved > 0.002:
        raise ValueError(f"the rebuilt horn's size differs from the stored one by {moved * 1e3:.2f} mm")
    return moved


def horn_mesh(fav: dict, *, library: str | Path | None = None, epw: float | None = None,
              f_max_hz: float | None = None) -> Path:
    """The saved design's own quarter mesh rebuilt for F_MAX_HZ by the normal mesher, then mirrored."""
    from ..config import load_config
    from ..system.horn_full_domain import discover_asset
    lib = _library(library)
    epw_v = EPW if epw is None else float(epw)
    fmax = F_MAX_HZ if f_max_hz is None else float(f_max_hz)
    folder = lib / "horns" / f"{fav['id']}_{fav['design_hash']}"
    path = folder / "mesh.msh"
    if path.is_file():
        return path
    run = fav["runs"]["screen"]["run_dir"].replace(chr(92), "/").rstrip("/").rsplit("/", 1)[-1]
    asset = discover_asset(ROOT / "runs", run, fav["design_hash"])          # checks the recipe against its hash
    cfg = load_config(asset.config_path)
    if declared_row_span(cfg) == "half":
        # The library case is the stored FULL model of a QUARTER mesh (mirror_quarter).  A
        # declared half span would be mirrored on both axes here into a wrong, duplicated
        # surface -- and cached under the library path.  The half model is a solved case, not
        # this library mesh: build_installed serves it.
        raise DesignResolutionError(
            "this design declares row_span: half; the library full-model route rebuilds the "
            "quarter and mirrors both axes, so it cannot serve a signed-y half. "
            "Use build_installed (the half model) instead")
    built = _build_horn_quarter(asset.design, cfg, folder, epw_v, fmax)
    _check_reference_bounds(read_mesh(Path(built.path))[0], asset.mesh_path)
    write_mesh(path, *mirror_quarter(*read_mesh(Path(built.path))))
    return path


def cabinet_mesh(box: str, *, library: str | Path | None = None, epw: float | None = None,
                 f_max_hz: float | None = None) -> Path:
    """The cabinet surface from Boundary Lab's own generator."""
    lib = _library(library)
    done = lib / "cabinets" / box / "exterior.msh"
    if done.is_file():
        return done
    import shutil
    from ..system.boundarylab.probe import probe_boundarylab
    from ..system.boundarylab.stage import stage_reference_project
    size = C_AIR / ((EPW if epw is None else float(epw)) * (F_MAX_HZ if f_max_hz is None else float(f_max_hz)))
    staged = stage_reference_project(probe_boundarylab().roots[0], {**BOXES[box], "mesh_size_m": size, "detail_size_m": 0.006},
                                     store_root=ROOT / "system_runs", experiment_id="two_way_library_cabinets", case_name=f"box_{box}")
    found = sorted(Path(staged.case_dir).glob("bl_output/*/exterior.msh"))
    if not found:
        raise RuntimeError(f"Boundary Lab made no cabinet surface: {staged}")
    done.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(found[0], done)
    return done


def _horn_full_from_design(design: "Design", cfg: "Config", out_dir: Path, epw: float,
                           f_max_hz: float, reference_mesh: str | Path | None = None,
                           explicit_geometry: Mapping | None = None) -> Path:
    """The closed full horn from the rebuilt (or supplied) fundamental domain.

    A quarter domain (the historical route) is mirrored in x AND y (:func:`mirror_quarter`); a
    declared signed-y half is already the full vertical extent and is mirrored in x only
    (:func:`_expand_horn_full`).  ``explicit_geometry`` supplies the reduced surface's arrays
    instead of rebuilding them from the recipe; the expansion is the same branch.
    """
    explicit = (None if explicit_geometry is None
                else normalise_explicit_geometry(explicit_geometry))
    span, built = _reduced_horn(design, cfg, out_dir, epw, f_max_hz, explicit=explicit)
    points, tris, tags = read_mesh(Path(built.path))
    if reference_mesh is not None:
        _check_reference_bounds(points, reference_mesh)
    path = Path(out_dir) / "horn_full.msh"
    write_mesh(path, *_expand_horn_full(points, tris, tags, span))
    return path


def build(horn_id: str, box: str, *, library: str | Path | None = None, epw: float | None = None,
          f_max_hz: float | None = None, favorites_fn: Callable[[], dict[str, dict]] | None = None) -> Path:
    """The stored full-model case for one favourite id and box (the original library path)."""
    lib = _library(library)
    fav = (favorites_fn or favorites)()[horn_id]
    horn = horn_mesh(fav, library=lib, epw=epw, f_max_hz=f_max_hz)
    cabinet = cabinet_mesh(box, library=lib, epw=epw, f_max_hz=f_max_hz)
    points = read_mesh(horn)[0]
    top = BOXES[box]["height_m"] / 2.0
    # horn on top of the box, centred, with its front edge level with the baffle (z = 0)
    shift = [0.0, top + GAP_M - float(points[:, 1].min()), -float(points[:, 2].max())]
    case = lib / "cases" / f"{horn_id}__{box}"
    info = merge(horn, cabinet, shift, case / "mesh.msh")
    record = {"schema": SCHEMA, "horn": horn_id, "design_hash": fav["design_hash"], "title": fav["title"], "box": box,
              "box_parameters": BOXES[box], "horn_translation_m": shift, "frame_origin_m": [0.0, shift[1], 0.0],
              "cone_center_m": [0.0, BOXES[box]["driver_y_m"], 0.0], "port_center_m": [0.0, BOXES[box]["port_y_m"], 0.0],
              "mesh": info, "f_max_hz": F_MAX_HZ if f_max_hz is None else float(f_max_hz),
              "elements_per_wavelength": EPW if epw is None else float(epw), "status": "built"}
    (case / "case.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    return case


@dataclass(frozen=True)
class BuiltCase:
    """One installed build written to ``case_dir`` (mesh + case.json)."""

    case_dir: Path
    mesh_path: Path
    info: dict
    record: dict
    half: bool
    quadrants: str
    symmetry_plane: str | None
    frame_origin_m: tuple[float, float, float]

    @property
    def n_points(self) -> int:
        return int(self.info["points"])

    @property
    def n_triangles(self) -> int:
        return int(self.info["triangles"])

    @property
    def design_hash(self) -> str:
        return str(self.record["design_hash"])

    def as_record(self) -> dict:
        return dict(self.record)


def _signed_span_metadata(points) -> dict:
    """Signed-y span metadata for a declared half-span design.

    ``span_y_mm`` is the ACTUAL vertical extent ``max(y) - min(y)`` of the rebuilt horn, with the
    signed extrema kept separately.  A centred label (``2 * max|y|``, the historical envelope in
    the record/grid meta) cannot see an asymmetric reduction; the 7432 ``F_dav-5`` array lost
    17.6 mm that way (N 349.870 and F_dav-5 332.302 both reported 349.870).  Existing keys are
    unchanged: this adds ``row_span``, ``bbox_signed_m`` and ``span_y_mm`` only.
    """
    p = np.asarray(points, float)
    if p.ndim != 2 or p.shape[1] != 3 or p.shape[0] == 0:
        raise ValueError(f"horn points must be (n, 3) in metres, got {p.shape}")
    y = p[:, 1]
    return {"row_span": "half",
            "bbox_signed_m": {"x": [float(p[:, 0].min()), float(p[:, 0].max())],
                              "y": [float(y.min()), float(y.max())],
                              "z": [float(p[:, 2].min()), float(p[:, 2].max())]},
            "span_y_mm": float((y.max() - y.min()) * 1e3)}


def build_installed(design: "Design", cfg: "Config", box: str, out_dir: str | Path, *,
                    half: bool = True, horn_epw: float | None = None, f_max_hz: float = F_MAX_HZ,
                    cabinet_path: str | Path | None = None, library: str | Path | None = None,
                    reference_mesh: str | Path | None = None, expected_hash: str | None = None,
                    label: str | None = None, pose=None,
                    pose_offset_mm=None, explicit_geometry: Mapping | None = None) -> BuiltCase:
    """Build any design's installed model (half by default) into ``out_dir``.

    The caller supplies a ``Design`` and its resolved ``Config`` (S3 has both in memory).  The
    horn is rebuilt at ``horn_epw`` (default: ``cfg.mesh.epw``, i.e. the run's mesh policy) and
    4 kHz; the cabinet is the EPW 6 library cabinet.  ``half=True`` produces the left-right half
    model; ``half=False`` is the stored full-model path, kept for hash parity checks.

    The rebuilt horn domain is the one the design's generator **declares**
    (:func:`declared_row_span`): a quarter (``quadrants="1"``, mirrored in x and y, the historical
    route) or a signed-y half (``quadrants="14"``, taken directly -- no y mirror).  A declared
    span is never inferred from the geometry.

    Explicit geometry
    -----------------
    ``explicit_geometry`` builds the horn from stored point-grid arrays instead of from the
    design recipe (a recipe rebuild would silently regenerate the recipe's neutral surface).  The
    mapping is ``{"inner_points": (n_phi, n_s + 1, 3) float MILLIMETRES, "meta": the point-grid
    meta (``rows_grid_points`` shape), "wall_thickness_mm": float, "sha256": 64-hex,
    "kind": label}`` with optional ``"outer_points"`` (same shape/units, replaces the derived
    shell).  The caller's ``sha256`` is only a claim: it is compared with
    :func:`explicit_geometry_digest` (SHA-256 of the C-ordered little-endian float64
    ``inner_points`` bytes) and a mismatch refuses before any mesher call.

    The **arrays'** declared span governs the quadrants and the symmetry expansion; the recipe's
    own declaration is recorded beside it as ``declared_span`` (a stored surface may legitimately
    be the half of a quarter-declared recipe).  A half array is taken directly (x >= 0, no y
    mirror) and expanded in x only on the full path; a quarter array is mirrored in both axes.
    The digest/kind/shape/``row_span``/``declared_span`` are recorded as ``case.json``'s
    ``explicit_geometry``.  Absent => the historical build and its case record are byte-identical
    (no new keys).

    Placement
    ---------
    Two ways to move the horn off the nominal flush position, and no third:

    * ``pose`` -- a verified :class:`hornlab_search.system.assembly_pose.AssemblyPose` (or its
      ``to_dict()``).  It must be legal and carry ``clearance.status == "PASS"``; the absolute
      translation is converted with :func:`pose_offset_from_assembly`, so a placement the preview
      refused can never be built by passing it here.
    * ``pose_offset_mm`` -- a raw ``(dx, dy[, dz])`` mm delta from the nominal placement, for
      research fixtures and the historical library cases.  It carries **no** clearance evidence
      and the case record says so; a scoring consumer must refuse such a case for a placement
      claim.

    ``half=True`` refuses a lateral (``dx != 0``) offset: the half model is mirror-symmetric about
    ``x = 0`` and a lateral move breaks that mirror.  Vertical and depth offsets keep it exactly.
    ``frame_origin_m`` stays at the **nominal** position for both control and variant
    (:data:`FRAME_ORIGIN_FROZEN`), so two poses are compared at one fixed seat instead of being
    re-aimed silently.
    """
    if box not in BOXES:
        raise ValueError(f"box must be one of {sorted(BOXES)}, got {box!r}")
    explicit = (None if explicit_geometry is None
                else normalise_explicit_geometry(
                    explicit_geometry, declared_span=declared_row_span(cfg)))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    computed_hash = design.hash()
    if expected_hash is not None and computed_hash != str(expected_hash):
        raise DesignResolutionError(
            f"design recipe hashes to {computed_hash}, not the requested {expected_hash}; refusing")
    epw = float(horn_epw) if horn_epw is not None else float(getattr(cfg.mesh, "epw", EPW))
    lib = _library(library)
    cabinet = Path(cabinet_path) if cabinet_path is not None else cabinet_mesh(box, library=lib)
    cp, ct, cg = read_mesh(cabinet)
    cabinet_sha = hashlib.sha256(cabinet.read_bytes()).hexdigest()

    # ---- placement -----------------------------------------------------------
    # The horn mesh is rebuilt before the translation is chosen, in both models, because the
    # nominal translation and the assembly->offset conversion are functions of the rebuilt points.
    verified_pose: dict | None = None
    if pose is not None and pose_offset_mm is not None:
        raise DesignResolutionError(
            "pass either a verified pose or a raw pose_offset_mm, not both; "
            "the two carry different evidence")
    if pose is not None:
        verified_pose = pose.to_dict() if hasattr(pose, "to_dict") else dict(pose)
        offset = pose_offset_from_assembly(
            verified_pose,
            _pose_points(design, cfg, out, epw, f_max_hz, reference_mesh=reference_mesh,
                         explicit_geometry=explicit), box)
        pose_source = "verified_pose"
    elif pose_offset_mm is not None:
        offset = normalise_pose_offset(pose_offset_mm)
        pose_source = "manual_offset"
    else:
        offset = (0.0, 0.0, 0.0)
        pose_source = "nominal"
    if half and offset[0] != 0.0:
        raise DesignResolutionError(
            f"pose offset dx = {offset[0]:g} mm breaks the x = 0 mirror the half model relies on; "
            "build the full model (half=False) or keep the horn on the centre plane")
    offset_m = tuple(value / 1e3 for value in offset)

    if half:
        span, built = _reduced_horn(design, cfg, out, epw, f_max_hz, explicit=explicit)
        qp, qt, qg = read_mesh(Path(built.path))
        if reference_mesh is not None:
            _check_reference_bounds(qp, reference_mesh)
        if span == "half":
            # The generator built the signed-y half itself (x >= 0, phi -90..+90 deg): take it
            # directly.  Mirroring it in y would fold a signed, asymmetric surface onto itself.
            if qp[:, 0].min() < -1e-9:
                raise ValueError("the rebuilt horn half is not in the x >= 0 fundamental domain")
            hp, ht, hg = qp, qt, qg
            span_meta = _signed_span_metadata(qp)
        else:
            if qp[:, 0].min() < -1e-9 or qp[:, 1].min() < -1e-9:
                raise ValueError("the rebuilt horn quarter is not in the x >= 0, y >= 0 fundamental domain")
            hp, ht, hg = mirror_y(qp, qt, qg)
            span_meta = {}
        chp, cht, chg = halve(cp, ct, cg)
        cabinet_audit = half_surface_audit(chp, cht, full_area_m2=float(triangle_area(cp, ct).sum()))
        nominal = nominal_translation_m(hp, box)
        shift = [nominal[i] + offset_m[i] for i in range(3)]
        info = merge_half(hp, ht, hg, chp, cht, chg, shift, out / "mesh.msh")
        info["cabinet_audit"] = cabinet_audit
        quadrants, symmetry, is_half = HALF_QUADRANTS, HALF_SYMMETRY_PLANE, True
    else:
        horn = _horn_full_from_design(design, cfg, out, epw, f_max_hz,
                                      reference_mesh=reference_mesh,
                                      explicit_geometry=explicit)
        horn_points = read_mesh(horn)[0]
        span = explicit["span"] if explicit is not None else declared_row_span(cfg)
        span_meta = (_signed_span_metadata(horn_points) if span == "half" else {})
        nominal = nominal_translation_m(horn_points, box)
        shift = [nominal[i] + offset_m[i] for i in range(3)]
        info = merge(horn, cabinet, shift, out / "mesh.msh")
        quadrants, symmetry, is_half = "1234", None, False

    record = {"schema": SCHEMA, "horn": label, "design_hash": computed_hash,
              "title": label or computed_hash, "box": box, "box_parameters": BOXES[box],
              "horn_translation_m": [float(v) for v in shift],
              "horn_translation_nominal_m": [float(v) for v in nominal],
              "pose_offset_mm": [float(v) for v in offset], "pose_source": pose_source,
              "frame_origin_m": [0.0, float(nominal[1]), 0.0],
              "frame_origin_policy": FRAME_ORIGIN_FROZEN,
              "cone_center_m": [0.0, BOXES[box]["driver_y_m"], 0.0],
              "port_center_m": [0.0, BOXES[box]["port_y_m"], 0.0], "mesh": info,
              "f_max_hz": float(f_max_hz), "elements_per_wavelength": epw,
              "cabinet_mesh_path": str(cabinet), "cabinet_mesh_sha256": cabinet_sha,
              "cabinet_epw": EPW, "cabinet_snap_m": HALF_CABINET_SNAP_M,
              "half": is_half, "quadrants": quadrants, "symmetry_plane": symmetry,
              "status": "built"}
    if span_meta:
        # A declared half span reports its signed-y extrema and ACTUAL span; the centred
        # envelope label (`mesh.bbox_m`, 2 * max|y|) keeps its existing meaning.
        record.update(span_meta)
    if explicit is not None:
        # The arrays, not the recipe, defined this surface: record the recomputed content digest
        # (the caller's claim was verified above) and the declared kind/shape.  Absent => no key.
        record["explicit_geometry"] = explicit_geometry_binding(explicit)
    if verified_pose is not None:
        record["pose"] = verified_pose
        record["pose_geometry_id"] = verified_pose.get("geometry_id")
        policy = (verified_pose.get("detail") or {}).get("placement_policy")
        if isinstance(policy, Mapping):
            record["placement_policy_id"] = policy.get("id")
            record["placement_policy_digest"] = policy.get("digest")
        clearance = verified_pose.get("clearance")
        record["pose_clearance_status"] = clearance.get("status") if isinstance(clearance, Mapping) else None
    if info.get("cabinet_audit") is not None:
        record["cabinet_audit"] = info["cabinet_audit"]

    (out / "case.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    return BuiltCase(case_dir=out, mesh_path=out / "mesh.msh", info=info, record=record,
                     half=is_half, quadrants=quadrants, symmetry_plane=symmetry,
                     frame_origin_m=(0.0, float(nominal[1]), 0.0))


def _pose_points(design: "Design", cfg: "Config", out: Path, epw: float, f_max_hz: float,
                 *, reference_mesh: str | Path | None, explicit_geometry: Mapping | None = None):
    """The rebuilt **full** horn points in metres, for the assembly-frame conversion.

    A verified pose was resolved against a full horn, so the conversion must use that same surface
    even when the build itself is the half model.  The full surface comes from
    :func:`_horn_full_from_design`, so it follows the same declared-span branch as the build: a
    quarter design is mirrored on both axes, a declared signed-y half on ``x`` only -- and an
    explicit geometry is expanded from the supplied arrays, never from the recipe.  The probe
    directory is discarded; only its points are used.
    """
    probe = Path(tempfile.mkdtemp(prefix="pose_probe_", dir=str(out.parent)))
    try:
        horn = _horn_full_from_design(design, cfg, probe, epw, f_max_hz,
                                      reference_mesh=reference_mesh,
                                      explicit_geometry=explicit_geometry)
        return read_mesh(horn)[0]
    finally:
        shutil.rmtree(probe, ignore_errors=True)


# --------------------------------------------------------------------------- solve


def mesh_result_from_info(mesh_path: str | Path, info: dict) -> MeshResult:
    """Build the solver's MeshResult from a build/case info dict, with the silent-killer guard.

    ``quadrants`` and ``symmetry_plane`` come from ONE source (``mesh/sizing.py``); a case that
    declares a half mesh but a full-domain flag is refused before any GPU work.
    """
    quadrants = str(info.get("quadrants", "1234"))
    if quadrants not in SYMMETRY_PLANE:
        raise ValueError(f"unknown quadrants {quadrants!r}; known {sorted(SYMMETRY_PLANE)}")
    expected = SYMMETRY_PLANE[quadrants]
    symmetry = info.get("symmetry_plane", expected)
    if symmetry != expected:
        raise ValueError(
            f"quadrants {quadrants!r} require symmetry_plane {expected!r}, got {symmetry!r}; "
            "the quadrants and the solver flag disagree")
    return MeshResult(path=str(Path(mesh_path).resolve()), n_triangles=int(info["triangles"]),
                      n_dof=int(info["points"]), quadrants=quadrants, symmetry_plane=symmetry,
                      res_mm={}, bbox_m=tuple(float(v) for v in info["bbox_m"]), seconds=0.0)


def solve_installed(mesh_path: str | Path, info: dict, freqs, origin_m, distance_m: float = DISTANCE_M,
                    angle_count: int = 73, balloon: int = 2048, *, backend=None,
                    manage_worker: bool = True, timeout_s: float = 7200.0,
                    gpu_lock_policy: str = "refuse", runs_root: str | Path | None = None):
    """One installed solve (all source tags driven one at a time) -> ``(Response, seconds)``.

    Default path is today's fresh-process behaviour exactly: GPU lock with policy ``refuse``,
    ``worker.install_handlers()``, a fused CUDA backend, ``worker.warm()``, the solve, then
    ``worker.detach()``.  A search process can pass an already-warm ``backend`` and
    ``manage_worker=False`` to reuse one host across candidates; a caller-owned backend is never
    detached here.
    """
    from ..search.gpulock import gpu_lock
    from ..solve import worker
    from ..solve.base import get_backend
    from ..solve.beat import _to_response
    from ..types import ObservationSpec, SolveSpec

    mesh = mesh_result_from_info(mesh_path, info)
    spec = SolveSpec(mode="final", freqs_hz=tuple(float(f) for f in freqs), backend="beat_cuda",
                     observation=ObservationSpec(distance_m=distance_m, angle_count=angle_count, balloon=balloon > 0,
                                                 balloon_points=balloon),
                     gmres_tol=1e-5, extra={"source_tags": [THROAT, CONE, PORT], "source_motion": "axial", "cuda_fused": True})
    root = Path(runs_root) if runs_root is not None else ROOT / "runs"
    with gpu_lock(f"speaker_solve {Path(mesh_path).parent.name}", runs_root=root, policy=gpu_lock_policy):
        own_backend = backend is None
        if manage_worker:
            worker.install_handlers()
        if own_backend:
            backend = get_backend("beat_cuda", timeout_s=timeout_s, cuda_fused=True)
        if manage_worker and own_backend:
            worker.warm(backend)
        start = time.perf_counter()
        response = _to_response(backend.solve_raw(mesh, spec, frame_origin_m=origin_m), spec, mesh)
        seconds = time.perf_counter() - start
        if manage_worker and own_backend:
            worker.detach()
    return response, seconds


def solve_mesh(mesh_path: Path, info: dict, freqs, origin_m, distance_m: float, angle_count: int = 73,
               balloon: int = 2048):
    """Backwards-compatible name: one installed solve with today's fresh-process lifecycle."""
    return solve_installed(mesh_path, info, freqs, origin_m, distance_m,
                           angle_count=angle_count, balloon=balloon)


def solve(horn_id: str, box: str, *, library: str | Path | None = None, epw: float | None = None,
          favorites_fn: Callable[[], dict[str, dict]] | None = None) -> None:
    """Solve one stored full-model case (the original library CLI path)."""
    lib = _library(library)
    case = lib / "cases" / f"{horn_id}__{box}"
    if not (case / "case.json").is_file():
        build(horn_id, box, library=lib, epw=epw, favorites_fn=favorites_fn)
    record = json.loads((case / "case.json").read_text(encoding="utf-8"))
    if record["status"] == "solved" and (case / "fields.npz").is_file():
        print(f"{case.name}: already solved")
        return
    r, seconds = solve_mesh(case / "mesh.msh", record["mesh"], frequencies(), record["frame_origin_m"], DISTANCE_M)
    tmp = case / "fields.partial.npz"
    np.savez_compressed(tmp, freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, channel_tags=np.array(r.channel_tags),
                        pressure=r.channel_pressure.astype(np.complex64), balloon_dirs=r.balloon_dirs,
                        balloon_pressure=r.channel_sphere_pressure.astype(np.complex64), impedance=r.impedance_matrix)
    tmp.replace(case / "fields.npz")
    record.update(status="solved", seconds=round(seconds, 1), distance_m=DISTANCE_M, dofs=r.n_dof,
                  tag_areas_m2={str(k): v for k, v in r.tag_areas_m2.items()}, frequencies=len(r.freqs_hz),
                  drive="one surface at a time, unit axial ACCELERATION (solver basis); multiply by -i*omega for unit velocity",
                  solver_meta={k: r.meta.get(k) for k in ("cuda_fused", "source_motion", "spl_reference", "angle_convention", "balloon_layout")})
    (case / "case.json").write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")
    print(f"{case.name}: {r.n_dof} unknowns, {len(r.freqs_hz)} frequencies, {seconds:.0f} s")


def compare_bl(bl_case: Path, *, library: str | Path | None = None) -> dict:
    """Solve a stored Boundary Lab assembly's own two meshes here and compare the horn channel's pattern.

    The horn channel is the fair check: both tools drive the throat alone. Boundary Lab leaves the cone
    and port free to move, so a difference near the box tuning or a box resonance is expected.
    """
    from ..system.boundarylab.bl_results import read_bl_headless_result
    lib = _library(library)
    spec = json.loads((bl_case / "adapter_spec.json").read_text(encoding="utf-8"))
    cabinet = next(bl_case.glob("bl_output/*/exterior.msh"))
    out = lib / "checks" / bl_case.name
    shift = np.asarray(spec["horn"]["translation_mm"], float) / 1e3
    info = merge(Path(spec["horn"]["mesh_path"]), cabinet, shift, out / "mesh.msh")
    stored = read_bl_headless_result(bl_case / "run")
    request = json.loads((bl_case / "run" / "request.json").read_text(encoding="utf-8"))
    # distance and origin of the stored horizontal polar, read by the report step
    r, seconds = solve_mesh(out / "mesh.msh", info, request["frequencies_hz"], [0.0, 0.0, 0.0], 2.0, angle_count=37, balloon=0)
    np.savez_compressed(out / "fields.npz", freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, pressure=r.channel_pressure,
                        impedance=r.impedance_matrix)
    return {"case": bl_case.name, "dofs": r.n_dof, "seconds": round(seconds, 1), "fields": str(out / "fields.npz"),
            "stored_type": type(stored).__name__}


# --------------------------------------------------------------------------- case resolution


@dataclass(frozen=True)
class ResolvedCase:
    """One saved design resolved to what :func:`build_installed` needs."""

    design: "Design"
    cfg: "Config"
    box: str
    design_hash: str
    run_name: str
    run_dir: Path
    design_dir: Path
    stored_mesh: Path
    case_json: Path | None = None
    label: str | None = None
    cabinet_mesh: Path | None = None
    pose_offset_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    pose_source: str = "nominal"
    declared_half: bool | None = None


def _run_basename(run_dir: str | Path) -> str:
    return Path(str(run_dir).replace("\\", "/").rstrip("/")).name


def _scan_runs(runs_root: str | Path, design_hash: str) -> tuple[str, ...]:
    """Direct ``runs/<run>/designs/<hash>/design.json`` candidates, sorted; nested trees ignored."""
    root = Path(runs_root)
    if not root.is_dir():
        return ()
    found: list[str] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if child.is_dir() and (child / "designs" / design_hash / "design.json").is_file():
            found.append(child.name)
    return tuple(found)


def _resolve_run_design(runs_root: Path, run_name: str, design_hash: str, *, case_json: Path | None = None,
                        label: str | None = None, cabinet_mesh: Path | None = None,
                        pose_offset_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
                        pose_source: str = "nominal",
                        declared_half: bool | None = None,
                        allow_nested: bool = False) -> ResolvedCase:
    from ..config import load_config
    from ..system.horn_full_domain import discover_asset
    if not _DESIGN_HASH_RE.match(str(design_hash)):
        raise DesignResolutionError(f"design_hash must be 12 lowercase hex characters, got {design_hash!r}")
    run = str(run_name)
    if allow_nested:
        # Opt-in, and the same rule the installed library already uses for the 7432/dd78 cases
        # (``library_leaders.resolve_design(allow_nested=True)``): only a plain relative POSIX path
        # whose every part is a literal name.  Traversal, absolute paths, drive letters and globs
        # are refused before any file is touched.
        parts = run.split("/")
        if any(not p or p in (".", "..") or any(c in p for c in "\\:*?[]") for p in parts):
            raise DesignResolutionError(
                f"run_name must be a literal path relative to the runs root, got {run_name!r}")
    elif not run or run in (".", "..") or "/" in run or "\\" in run:
        raise DesignResolutionError(f"run_name must be one exact run-directory basename, got {run_name!r}")
    asset = discover_asset(runs_root, run, str(design_hash))   # verifies the recipe against its hash
    cfg = load_config(asset.config_path)
    return ResolvedCase(design=asset.design, cfg=cfg, box="", design_hash=str(design_hash),
                        run_name=run, run_dir=asset.run_dir, design_dir=asset.design_dir,
                        stored_mesh=asset.mesh_path, case_json=case_json, label=label,
                        cabinet_mesh=cabinet_mesh, pose_offset_mm=pose_offset_mm,
                        pose_source=pose_source, declared_half=declared_half)


def resolve_case(source, box: str | None = None, *, runs_root: str | Path | None = None,
                 allow_nested: bool = False) -> ResolvedCase:
    """Resolve any saved design to a :class:`ResolvedCase` for :func:`build_installed`.

    Accepted forms, all explicit (no plausible guessing):
    * a FAVORITES id (``"FAV-001"``);
    * a ``(run_dir, design_hash)`` pair -- a tuple/list, or ``source`` a run directory path is
      not enough without a hash;
    * a stored ``case.json`` path (or its case directory);
    * a bare 12-hex design hash, accepted only when exactly one direct run matches.  An
      ambiguous hash raises :class:`AmbiguousDesignError` listing the candidates.
    """
    root = Path(runs_root) if runs_root is not None else ROOT / "runs"
    resolved: ResolvedCase
    if isinstance(source, (tuple, list)):
        if len(source) != 2:
            raise DesignResolutionError(f"expected (run_dir, design_hash), got {source!r}")
        run_dir, design_hash = source
        resolved = _resolve_run_design(root, _run_basename(run_dir), str(design_hash),
                                       allow_nested=allow_nested)
    elif isinstance(source, (str, Path)) and Path(source).exists():
        path = Path(source)
        if path.is_dir():
            path = path / "case.json"
        if not path.is_file() or path.name != "case.json":
            raise DesignResolutionError(
                f"{source!r} is a path but not a case.json or a case directory; "
                "for a run directory pass (run_dir, design_hash)")
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise DesignResolutionError(f"{path} is not a JSON object")
        pose = record.get("pose_offset_mm")
        pose_offset: tuple[float, float, float] = (0.0, 0.0, 0.0)
        pose_source = "nominal"
        if pose is not None:
            try:
                pose_offset = normalise_pose_offset(pose)
            except DesignResolutionError as exc:
                raise DesignResolutionError(f"{path}: {exc}") from None
            pose_source = str(record.get("pose_source") or "manual_offset")
            # A stored posed case is only reproducible if its own record says which model it used;
            # the half model cannot hold a lateral offset.
            if record.get("half") and pose_offset[0] != 0.0:
                raise DesignResolutionError(
                    f"{path} records a half model with pose_offset_mm {pose_offset}; the half model "
                    "is mirror-symmetric about x = 0, so a lateral offset cannot be reproduced")
        design_hash = str(record.get("design_hash") or "")
        case_box = str(record.get("box") or "")
        if box is None:
            box = case_box or None
        elif case_box and case_box != box:
            raise DesignResolutionError(f"{path} is a {case_box} case, not {box}")
        run_name = record.get("leader_run") or record.get("run_name")
        if not run_name:
            horn = record.get("horn")
            favs = favorites()
            if horn in favs and favs[horn].get("runs", {}).get("screen", {}).get("run_dir"):
                run_name = _run_basename(favs[horn]["runs"]["screen"]["run_dir"])
        if not run_name:
            candidates = _scan_runs(root, design_hash)
            if len(candidates) == 1:
                run_name = candidates[0]
            elif not candidates:
                raise DesignResolutionError(f"design hash {design_hash} matches no direct run under {root}")
            else:
                raise AmbiguousDesignError(
                    f"design hash {design_hash} is ambiguous: {list(candidates)}; "
                    "pass (run_dir, design_hash) instead of a case record without a run")
        cabinet = record.get("cabinet_mesh_path")
        cabinet_path = Path(cabinet) if isinstance(cabinet, str) and Path(cabinet).is_file() else None
        resolved = _resolve_run_design(root, str(run_name), design_hash, case_json=path,
                                       allow_nested=allow_nested,
                                       label=str(record.get("horn") or "") or None,
                                       cabinet_mesh=cabinet_path, pose_offset_mm=pose_offset,
                                       pose_source=pose_source,
                                       declared_half=record.get("half"))
    elif isinstance(source, str) and source in favorites():
        fav = favorites()[source]
        design_hash = str(fav["design_hash"])
        run_dir = fav.get("runs", {}).get("screen", {}).get("run_dir")
        if not run_dir:
            raise DesignResolutionError(f"favourite {source} has no screen run_dir")
        resolved = _resolve_run_design(root, _run_basename(run_dir), design_hash, label=source,
                                       allow_nested=allow_nested)
    elif isinstance(source, str) and _DESIGN_HASH_RE.match(source):
        candidates = _scan_runs(root, source)
        if not candidates:
            raise DesignResolutionError(f"design hash {source} matches no direct run under {root}")
        if len(candidates) > 1:
            raise AmbiguousDesignError(
                f"design hash {source} is ambiguous: {list(candidates)}; pass (run_dir, design_hash)")
        resolved = _resolve_run_design(root, candidates[0], source, allow_nested=allow_nested)
    else:
        raise DesignResolutionError(
            f"cannot resolve {source!r}: expected a FAVORITES id, (run_dir, design_hash), a case.json, "
            "or an unambiguous 12-hex design hash")

    if box is not None:
        if box not in BOXES:
            raise ValueError(f"box must be one of {sorted(BOXES)}, got {box!r}")
        resolved = replace(resolved, box=box)
    elif not resolved.box:
        raise DesignResolutionError("box is required unless the source is a case.json that records it")
    return resolved


__all__ = [
    "SCHEMA", "LIBRARY", "THROAT", "CONE", "PORT", "F_MAX_HZ", "EPW", "C_AIR", "DISTANCE_M", "GAP_M",
    "HALF_QUADRANTS", "HALF_SYMMETRY_PLANE", "HALF_CABINET_SNAP_M", "BOXES", "ROW_SPANS",
    "declared_row_span", "frequencies", "installed_frequencies", "favorites", "read_mesh",
    "write_mesh", "signed_volume",
    "check_closed", "mirror_quarter", "mirror_axis", "mirror_y", "mesh_quadrants", "expand_quadrants",
    "read_whole_horn", "triangle_quality", "triangle_area",
    "halve", "half_surface_audit", "check_half_surface", "merge", "merge_half", "horn_mesh",
    "cabinet_mesh", "build", "build_installed", "BuiltCase", "mesh_result_from_info", "solve_installed",
    "solve_mesh", "solve", "compare_bl", "ResolvedCase", "resolve_case",
    "DesignResolutionError", "AmbiguousDesignError",
]
