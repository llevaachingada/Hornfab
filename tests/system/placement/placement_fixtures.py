"""Shared placement-test fixtures (synthetic + vendored real meshes).

The vendored files under ``tests/system/fixtures/placement/`` replace the gitignored
``system_runs/`` store for these tests (D-06).  ``MANIFEST.json`` pins every source file
by SHA-256; the raw ``.msh`` copies are byte-for-byte and the Home meshes are npz
points/triangles as WP7a section 6.1 specifies.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from hornlab_search.system.boundarylab import collision

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "placement"
DEDEA434 = FIXTURES / "dedea434" / "mesh.msh"
HOME_A = FIXTURES / "home" / "HOME-A_d22f9a6d46cd.npz"
HOME_B = FIXTURES / "home" / "HOME-B_292200a5570a.npz"
CABINET_12IN = FIXTURES / "cabinets" / "12in" / "exterior.npz"


def manifest() -> dict:
    return json.loads((FIXTURES / "MANIFEST.json").read_text(encoding="utf-8"))


def load_npz(path: Path, *, label: str = "") -> collision.Surface:
    data = np.load(path)
    return collision.Surface(points=np.asarray(data["points"], dtype=float),
                             triangles=np.asarray(data["triangles"], dtype=np.int64),
                             label=label or path.stem)


def home_surface(which: str) -> collision.Surface:
    path = {"A": HOME_A, "B": HOME_B}[which]
    return load_npz(path, label=f"HOME-{which}")


def dedea434_surface(*, dy_mm: float = 0.0, dz_mm: float = 0.0) -> collision.Surface:
    surface = collision.read_surface(DEDEA434, label="dedea434")
    return collision.transform_surface(surface, translation_mm=(0.0, dy_mm, dz_mm))


def frustum_surface(*, rear_half_mm: float = 20.0, mouth_half_mm: float = 150.0,
                    depth_mm: float = 200.0) -> collision.Surface:
    """Closed square frustum: throat ring at z=0, mouth ring at z=depth (millimetres in)."""
    r, m, d = float(rear_half_mm), float(mouth_half_mm), float(depth_mm)
    points = np.array([
        [-r, -r, 0.0], [r, -r, 0.0], [r, r, 0.0], [-r, r, 0.0],
        [-m, -m, d], [m, -m, d], [m, m, d], [-m, m, d]], dtype=float) / 1e3
    triangles = np.array([
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]], dtype=np.int64)
    return collision.Surface(points=points, triangles=triangles, label="frustum")


def box_surface(*, lo=(-0.1, 0.0, 0.0), hi=(0.1, 0.2, 0.2)) -> collision.Surface:
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    signs = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], dtype=float)
    points = lo + signs * (hi - lo)
    triangles = np.array([
        [0, 2, 1], [0, 3, 2], [4, 5, 7], [4, 7, 6], [0, 1, 4], [1, 5, 4],
        [1, 3, 7], [1, 7, 5], [3, 2, 6], [3, 6, 7], [2, 0, 4], [2, 4, 6]],
        dtype=np.int64)
    return collision.Surface(points=points, triangles=triangles, label="box")
