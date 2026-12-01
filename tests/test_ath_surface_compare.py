"""WP0 regressions for the ATH parity tooling (2026-12-01).

Each test pins a defect the senior review found in the first ``surface_compare.py``:
angle-index assumptions, end-plane throat inference, strict section inequalities, nearest
vertex distance instead of surface distance, and half-ring area. Fixtures cover circular,
elliptical, translated, reversed-axis, rolled-lip/rear-shell and dual-shell meshes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
for p in (str(_ROOT), str(_ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from hornlab_search.compare.mshio import Mesh, write_msh  # noqa: E402
from tools.ath_benchmark import surface_compare as sc  # noqa: E402
from tools.ath_benchmark.geom_metrics import (  # noqa: E402
    closed_area,
    point_triangle_distance,
    radii_at_angles,
    ray_hits,
    section_segments_robust,
)

PHIS = np.linspace(0.0, 2.0 * np.pi, 720, endpoint=False)


# --------------------------------------------------------------------------- fixtures
def _grid_surface(rfun, zs, nphi, tag, name):
    """Surface of revolution r(z,phi) -> (xyz, tri, phys, names)."""
    zs = list(zs)
    phis = np.linspace(0.0, 2.0 * np.pi, nphi, endpoint=False)
    xyz, tri = [], []
    for z in zs:
        rr = rfun(z)
        rx, ry = (rr, rr) if np.isscalar(rr) else rr
        for p in phis:
            xyz.append([rx * np.cos(p), ry * np.sin(p), z])
    for iz in range(len(zs) - 1):
        for ip in range(nphi):
            a = iz * nphi + ip
            b = iz * nphi + (ip + 1) % nphi
            c = (iz + 1) * nphi + ip
            d = (iz + 1) * nphi + (ip + 1) % nphi
            tri += [[a, b, d], [a, d, c]]
    return np.asarray(xyz, float), np.asarray(tri, int), np.full(len(tri), tag, int), {tag: name}


def _disk(r, z, nphi, tag, name, ry=None):
    ry = r if ry is None else ry
    phis = np.linspace(0.0, 2.0 * np.pi, nphi, endpoint=False)
    xyz = [[0.0, 0.0, z]] + [[r * np.cos(p), ry * np.sin(p), z] for p in phis]
    tri = [[0, 1 + i, 1 + (i + 1) % nphi] for i in range(nphi)]
    return np.asarray(xyz, float), np.asarray(tri, int), np.full(len(tri), tag, int), {tag: name}


def _merge(*parts):
    xyz, tri, phys, names = [], [], [], {}
    off = 0
    for x, t, p, n in parts:
        xyz.append(x)
        tri.append(t + off)
        phys.append(p)
        names.update(n)
        off += len(x)
    return np.vstack(xyz), np.vstack(tri), np.concatenate(phys), names


def cone_mesh(r0=10.0, r1=20.0, L=20.0, nz=8, nphi=64, source=True, reverse=False,
              enclosure=None):
    """Cone with an optional source cap and an optional rear enclosure (tag 3)."""
    zs = np.linspace(0.0, L, nz + 1)
    rfun = lambda z: r0 + (r1 - r0) * (z / L)  # noqa: E731
    parts = [_grid_surface(rfun, zs, nphi, 1, "SD1G0")]
    if source:
        parts.append(_disk(r0, 0.0, nphi, 2, "SD1D1001"))
    if enclosure is not None:
        back, rad = enclosure
        parts.append(_grid_surface(lambda z: rad, [0.0, back], nphi, 3, "SD2G0"))
        parts.append(_disk(rad, back, nphi, 3, "SD2G0"))
    xyz, tri, phys, names = _merge(*parts)
    if reverse:
        xyz[:, 2] = -xyz[:, 2]
        tri = tri[:, ::-1]  # keep outward normals outward (winding into the horn = -z)
    return xyz, tri, phys, names


# --------------------------------------------------------------------------- angles
def test_v_angle_is_90_not_last_index():
    a, b = 2.0, 1.0
    r = a * b / np.sqrt((b * np.cos(PHIS)) ** 2 + (a * np.sin(PHIS)) ** 2)
    vals = radii_at_angles(r, PHIS, [0.0, 45.0, 90.0])
    assert vals[0] == pytest.approx(a, rel=1e-6)
    assert vals[2] == pytest.approx(b, rel=1e-6)
    # the old r[-1] is 359.5 deg (== a), NOT the 90-deg V radius
    assert abs(r[-1] - b) > 0.5 * b
    assert vals[2] == pytest.approx(r[int(round(90 / 360 * len(r)))], rel=1e-6)


def test_radii_at_angles_wraps_and_missing():
    r = np.full(PHIS.size, 5.0)
    assert radii_at_angles(r, PHIS, [0.0, 360.0, 720.0]).tolist() == pytest.approx([5, 5, 5])


# --------------------------------------------------------------------------- sections
def test_section_through_vertex_ring():
    xyz, tri, phys, _ = cone_mesh(r0=10, r1=10, L=20, nz=4, nphi=128)
    segs, n_cop = section_segments_robust(xyz[tri], 5.0)
    assert len(segs) > 0
    radii, hits = ray_hits(segs, PHIS)
    assert np.all(hits >= 1)
    area = closed_area(PHIS, radii[:, 0])
    assert area == pytest.approx(np.pi * 10 ** 2, rel=2e-3)


def test_section_coplanar_edge_is_not_lost():
    # a "tent": ridge A-B lies exactly in z=0, the two flaps fall to z=-1
    xyz = np.array([[-1, 0, 0], [1, 0, 0], [0, 1, -1], [0, -1, -1]], float)
    tri = np.array([[0, 1, 2], [0, 3, 1]], int)
    segs, _ = section_segments_robust(xyz[tri], 0.0)
    assert len(segs) >= 1
    # the ridge is present as a segment (both endpoints near y=0, z=0)
    assert any(np.allclose(sorted(map(tuple, s)), [(-1.0, 0.0), (1.0, 0.0)]) for s in segs)


def test_section_coplanar_face_counts():
    xyz, tri, _, _ = _disk(3.0, 0.0, 16, 1, "SD1G0")
    segs, n_cop = section_segments_robust(xyz[tri], 0.0)
    assert n_cop == len(tri)
    assert len(segs) > 0


# --------------------------------------------------------------------------- distances
def test_point_triangle_distance_plane_and_edges():
    tri = np.array([[[-1, -1, 0], [1, -1, 0], [0, 1, 0]]], float)
    d = point_triangle_distance(np.array([[0, 0, 2.0]]), tri)[0]
    assert d == pytest.approx(2.0)
    d = point_triangle_distance(np.array([[5.0, -1.0, 0.0]]), tri)[0]
    assert d == pytest.approx(4.0)  # nearest is the right vertex (1,-1,0)
    d = point_triangle_distance(np.array([[-1.0, -1.0, 0.0]]), tri)[0]
    assert d == pytest.approx(0.0, abs=1e-12)


def test_point_triangle_distance_is_not_nearest_vertex():
    # a point above the middle of a large triangle: vertex distance is far, surface distance is not
    tri = np.array([[[-10, -10, 0], [10, -10, 0], [0, 10, 0]]], float)
    p = np.array([[0.0, 0.0, 0.5]])
    d = point_triangle_distance(p, tri)[0]
    assert d == pytest.approx(0.5)
    assert np.linalg.norm(p - tri[0, 0]) > 10


def test_identical_cone_zero_surface_distance():
    xyz, tri, _, _ = cone_mesh(r0=5, r1=15, L=20, nz=6, nphi=48)
    pts = np.unique(xyz[tri], axis=0)
    d = point_triangle_distance(pts, xyz[tri])
    assert np.max(d) < 1e-9


# --------------------------------------------------------------------------- frame
def _frame(xyz, tri, phys):
    c, n, area = sc.source_frame(xyz, tri, phys, [2])
    return c, n, area


def test_frame_translation_and_axis():
    xyz, tri, phys, _ = cone_mesh(r0=10, r1=20, L=20)
    shift = np.array([5.0, 7.0, 3.0])
    c, n, area = _frame(xyz + shift, tri, phys)
    assert np.allclose(c, shift, atol=1e-9)
    assert np.allclose(n, [0, 0, 1], atol=1e-6)
    assert area == pytest.approx(np.pi * 100, rel=2e-3)


def test_frame_reversed_axis():
    xyz, tri, phys, _ = cone_mesh(r0=10, r1=20, L=20, reverse=True)
    c, n, _ = _frame(xyz, tri, phys)
    # the horn opens toward -z, so "into the horn" is -z
    assert np.allclose(n, [0, 0, -1], atol=1e-6)
    out, meta = sc.to_frame({"xyz": xyz, "tri": tri, "phys": phys,
                             "names": {1: "SD1G0", 2: "SD1D1001"}}, [2])
    z = out["xyz"][:, 2]
    assert z.min() > -1e-6 and z.max() == pytest.approx(20, rel=1e-6)


def test_frame_deep_enclosure_does_not_flip():
    # Tritonia-M regression: the enclosure back plate is FARTHER from the source than the
    # mouth. The old end-plane-radius heuristic flipped this; the source frame must not.
    xyz, tri, phys, _ = cone_mesh(r0=8, r1=20, L=10, enclosure=(-30.0, 30.0))
    c, n, _ = _frame(xyz, tri, phys)
    assert np.allclose(n, [0, 0, 1], atol=1e-6)
    out, _ = sc.to_frame({"xyz": xyz, "tri": tri, "phys": phys,
                          "names": {1: "SD1G0", 2: "SD1D1001", 3: "SD2G0"}}, [2])
    horn = out["xyz"][out["tri"][out["phys"] == 1]]
    assert horn[:, :, 2].min() > -1e-6
    assert horn[:, :, 2].max() == pytest.approx(10, rel=1e-6)


def test_frame_rolled_lip_dual_shell():
    # a rolled lip at the mouth (torus ring) plus a rear shell: frame still from the throat
    xyz, tri, phys, names = cone_mesh(r0=8, r1=20, L=10, enclosure=(-15.0, 25.0))
    # add a torus-like rolled lip at z=L, radius 20, tube 3 (tag 1)
    lip = []
    for i in range(24):
        a = 2 * np.pi * i / 24
        for j in range(16):
            b = 2 * np.pi * j / 16
            lip.append([(20 + 3 * np.cos(b)) * np.cos(a), (20 + 3 * np.cos(b)) * np.sin(a), 10 + 3 * np.sin(b)])
    lip = np.asarray(lip)
    lt = []
    for i in range(24):
        for j in range(16):
            a = i * 16 + j
            b = i * 16 + (j + 1) % 16
            c = ((i + 1) % 24) * 16 + j
            d = ((i + 1) % 24) * 16 + (j + 1) % 16
            lt += [[a, b, d], [a, d, c]]
    xyz2 = np.vstack([xyz, lip])
    tri2 = np.vstack([tri, np.asarray(lt, int) + len(xyz)])
    phys2 = np.concatenate([phys, np.ones(len(lt), int)])
    c, n, _ = _frame(xyz2, tri2, phys2)
    assert np.allclose(n, [0, 0, 1], atol=1e-6)


# --------------------------------------------------------------------------- end to end
def test_cli_identical_geometry_parity(tmp_path):
    xyz, tri, phys, names = cone_mesh(r0=10, r1=20, L=20, nz=6, nphi=64)
    # Ath side: mm, tagged npz
    np.savez_compressed(tmp_path / "ath.npz", xyz_mm=xyz, tri=tri, phys=phys,
                        tag_ids=np.array(sorted(names), int),
                        tag_names=np.array([names[k] for k in sorted(names)], object))
    # native side: metres, gmsh 2.2
    write_msh(Mesh(xyz / 1000.0, tri, phys, names), tmp_path / "native.msh")
    out = tmp_path / "parity.json"
    argv = ["surface_compare", "--ath", str(tmp_path / "ath.npz"), "--native", str(tmp_path / "native.msh"),
            "--stations", "2,5,10,15", "--out", str(out)]
    old = sys.argv
    sys.argv = argv
    try:
        sc.main()
    finally:
        sys.argv = old
    rep = json.loads(out.read_text())
    assert rep["wall_tags"]["ath"] == [1]
    union = rep["surface_distance"]["union"]
    assert union["ath_to_native"]["max_mm"] < 1e-6
    assert union["native_to_ath"]["max_mm"] < 1e-6
    assert union["ath_to_native"]["coverage"]["within_0.1mm"] == 1.0
    for row in rep["stations"]:
        assert row["status"] == "ok"
        assert row["ath"]["n_missing_rays"] == 0
        assert row["dr_max_mm"] < 1e-6
        assert row["ath"]["r_mm"]["90"] is not None


def test_cli_reports_missing_rays_not_dropped(tmp_path):
    # a surface that does not close at 90 deg: half disk (y >= 0) -> missing rays below
    xyz, tri, phys, names = cone_mesh(r0=10, r1=20, L=20, nz=6, nphi=64)
    keep = np.ones(len(tri), bool)
    keep &= (xyz[tri][:, :, 1].mean(1) >= -1e-9)  # keep only triangles on +y
    xyz2 = xyz
    np.savez_compressed(tmp_path / "ath.npz", xyz_mm=xyz2, tri=tri[keep], phys=phys[keep],
                        tag_ids=np.array(sorted(names), int),
                        tag_names=np.array([names[k] for k in sorted(names)], object))
    write_msh(Mesh(xyz / 1000.0, tri, phys, names), tmp_path / "native.msh")
    out = tmp_path / "parity.json"
    old = sys.argv
    sys.argv = ["surface_compare", "--ath", str(tmp_path / "ath.npz"), "--native", str(tmp_path / "native.msh"),
                "--stations", "10", "--out", str(out)]
    try:
        sc.main()
    finally:
        sys.argv = old
    rep = json.loads(out.read_text())
    row = rep["stations"][0]
    # the half surface has no wall below the axis: it must be reported, not silently dropped
    assert row["ath"]["n_missing_rays"] > 0
