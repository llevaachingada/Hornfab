"""Printable GRID-horn export (build lane A, 2026-12-08): planning and solid construction."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from conftest import requires_build123d

from hornlab_search.mesh.export_solid import (
    DEFAULT_BED_MM,
    GridSolidError,
    bspline_surface_face,
    driver_interface,
    mirror_to_full,
    open_throat_mm,
    outer_grid,
    plan_section_planes,
    wall_solid_from_grid,
)


def _bbox(xmin, ymin, zmin, xmax, ymax, zmax):
    return SimpleNamespace(
        min=SimpleNamespace(X=xmin, Y=ymin, Z=zmin),
        max=SimpleNamespace(X=xmax, Y=ymax, Z=zmax),
        size=SimpleNamespace(X=xmax - xmin, Y=ymax - ymin, Z=zmax - zmin),
    )


def test_export_solid_section_planes_fit_the_bed():
    """Every planned bin fits 250 mm on every axis and covers the whole part."""
    box = _bbox(-293.68, -225.13, -8.0, 293.68, 225.13, 260.48)
    plan = plan_section_planes(box, DEFAULT_BED_MM)
    for axis, lower, upper in (("x", -293.68, 293.68), ("y", -225.13, 225.13),
                               ("z", -8.0, 260.48)):
        entry = plan[axis]
        cuts = [-1e18, *entry["cuts"], 1e18]
        assert entry["cell_mm"] <= DEFAULT_BED_MM + 1e-9
        assert cuts[0] < lower and cuts[-1] > upper
        assert all(b > a for a, b in zip(cuts[:-1], cuts[1:]))


def test_export_solid_section_planes_cover_the_span():
    """The cut list partitions the bbox span with no gap and no lost piece."""
    box = _bbox(0.0, 0.0, 0.0, 500.0, 250.0, 100.0)
    plan = plan_section_planes(box, 250.0)
    assert plan["x"]["cell_mm"] == 250.0 and len(plan["x"]["cuts"]) == 1
    assert plan["y"]["cuts"] == []
    assert plan["z"]["cuts"] == []


def test_export_solid_driver_interface_named_driver_has_published_holes():
    """HF1440 brief -> catalog exit diameter, 4 x M6 on 102 mm PCD, M6 clearance."""
    info = driver_interface("room_landscape_80x50_700_hf1440_v11cd", 18.0)
    assert info["driver"] == "FaitalPRO HF1440"
    assert info["exit_diameter_mm"] == 35.8
    assert info["bore_radius_mm"] == 18.0          # the horn throat, not the smaller exit
    assert info["bolt_circle_mm"] == 102.0
    assert info["hole_count"] == 4
    assert info["hole_diameter_mm"] == 6.6
    assert info["thread"] == "M6"
    assert info["reason"] is None


def test_export_solid_driver_interface_unnamed_driver_has_no_holes():
    """A 2-inch study brief names no driver -> plate with no bolt holes and the reason."""
    info = driver_interface("room_landscape_80x50_700_hf2in_v11cd", 25.4)
    assert info["driver"] is None
    assert info["hole_count"] == 0
    assert "no specific driver" in info["reason"]
    assert info["bore_radius_mm"] == 25.4


def _cone_grid(n_phi=13, n_len=6, throat_r=18.0, mouth_r=40.0, length=60.0):
    phi = np.linspace(0.0, 0.5 * math.pi, n_phi)
    s = np.linspace(0.0, 1.0, n_len)
    r = throat_r + (mouth_r - throat_r) * s
    z = length * s
    grid = np.stack((r[None, :] * np.cos(phi)[:, None],
                     r[None, :] * np.sin(phi)[:, None],
                     np.broadcast_to(z[None, :], (n_phi, n_len))), axis=-1)
    grid[0, :, 1] = 0.0
    grid[-1, :, 0] = 0.0
    return grid


@requires_build123d
def test_export_solid_quarter_wall_is_closed_and_open_throat():
    """A quarter wall solid: valid, one closed solid, bore open, mirror fills the part."""
    inner = _cone_grid()
    outer = outer_grid(inner, 3.0, span="quarter", half=False, half_xz=False, closed=False)
    reduced, inner_face = wall_solid_from_grid(inner, outer, "quarter")
    assert reduced.is_valid
    assert reduced.volume > 0.0
    assert len(reduced.solids()) == 1

    full = mirror_to_full(reduced, "quarter")
    assert full.is_valid
    assert len(full.solids()) == 1
    assert abs(full.volume - 4.0 * reduced.volume) < 1e-5 * full.volume
    clearance, throat_r = open_throat_mm(full, inner)
    assert throat_r == 18.0
    assert clearance > 0.9 * throat_r          # the bore is not capped

    box = full.bounding_box()
    assert box.min.X < -10.0 and box.max.X > 10.0
    assert box.min.Y < -10.0 and box.max.Y > 10.0


@requires_build123d
def test_export_solid_inner_face_interpolates_the_grid():
    """The exported inner sheet passes through the generator's grid corners."""
    inner = _cone_grid()
    face = bspline_surface_face(inner)
    from build123d import Vector

    assert face.is_valid
    # grid corners are interpolated exactly by the exported sheet
    assert face.distance_to(Vector(*inner[0, 0])) < 1e-6
    assert face.distance_to(Vector(*inner[-1, -1])) < 1e-6


@requires_build123d
def test_export_solid_full_span_is_refused_with_a_reason():
    """A full-span grid has no reduced cut planes; the refusal is explicit, not silent."""
    inner = _cone_grid()
    try:
        wall_solid_from_grid(inner, inner, "full")
    except GridSolidError as exc:
        assert "not supported" in str(exc)
    else:  # pragma: no cover - the guard must fire
        raise AssertionError("a full-span grid must be refused")
