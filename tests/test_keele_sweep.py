"""Keele/JBL US4308932A sweep construction tests (CPU; geometry only).

These pin the *construction*, not an acoustic result:

* the published V-plane arithmetic (a=24.4, b=tan 18, n=4, L=815.1, rm=390);
* the elementary surface-of-revolution radius identity;
* the numerical pair A / pair B intersection and trim residual;
* the connector's own area progression;
* the mouth congruence at the declared plane;
* the refusal of a profile loft presented as a Bi-Radial;
* wall thickness / miter and a non-singular Jacobian away from declared joins;
* one real mesh build (native marker) for closed topology, tags and dofs.

No GPU, solver, run/search or config edits.  The mesh test calls the same
``grid_build.build_grid_mesh`` path ``tools/shape_check.py`` uses; the YAML
``shape_check`` entry needs the family registration line reported in the
handoff.
"""
from __future__ import annotations

import copy
import json
import math

import numpy as np
import pytest

from conftest import REPO, requires_mesher
from hornlab_search.design.generators import _keele_sweep_v1 as K
from hornlab_search.design.generators import keele_sweep_family as F
from hornlab_search.design.generators import profiles as P
from hornlab_search.design.generators.registry import GeneratorError

SHAPE = K.default_shape()
DRIVER = K.default_driver()
BRIEF = {"driver": DRIVER,
         "envelope": {"max_mouth_w_mm": 1000.0, "max_mouth_h_mm": 1000.0,
                      "max_depth_mm": 1000.0}}


def _knobs(shape=None):
    shape = dict(SHAPE if shape is None else shape)
    return {"g_" + k: shape[k] for k in K.SHAPE_KEYS}


def _spec(n_phi=49, n_s=65, wall_thickness_mm=3.0):
    return {"name": "keele_sweep_exemplar", "rows": {"type": K.ROWS_TYPE},
            "n_phi": n_phi, "n_s": n_s, "wall_thickness_mm": wall_thickness_mm}


# ------------------------------------------------------------------ 1. arithmetic
def test_patent_exemplar_v_plane_and_local_h_frame_arithmetic():
    """The published V march and the recovered local H frame.

    The V-plane numbers are the patent/dossier pinned references.  The H frame
    is the *local* frame (origin at the gap, a = gap_width/2, length =
    L - gap_station); its c is positive.  The axial-frame H variant is the
    documented c < 0 failure and must be refused, not silently repaired.
    """
    mv = K.v_meridian(SHAPE, DRIVER)
    assert mv.info["c_mm_per_mm_n"] == pytest.approx(2.2847e-10, rel=2e-3)
    assert float(np.interp(516.0, mv.z_mm, mv.r_mm)) == pytest.approx(208.2, abs=0.5)
    assert mv.theta_deg[-1] == pytest.approx(39.35, abs=0.2)
    assert mv.r_mm[0] == pytest.approx(24.4)
    assert mv.r_mm[-1] == pytest.approx(390.0)
    assert np.all(np.diff(mv.r_mm) > 0.0) and np.all(mv.theta_deg < 90.0)

    mh = K.h_meridian(SHAPE)
    assert mh.info["c_mm_per_mm_n"] == pytest.approx(3.14078e-12, rel=2e-3)
    assert mh.r_mm[0] == pytest.approx(9.0)
    assert mh.r_mm[-1] == pytest.approx(390.0)
    assert mh.z_mm[-1] == pytest.approx(815.1 - 516.0)
    assert mh.theta_deg[-1] == pytest.approx(72.798, abs=0.05)
    assert np.all(np.diff(mh.r_mm) > 0.0) and np.all(mh.theta_deg < 90.0)

    with pytest.raises(GeneratorError, match="cannot close"):
        K.h_axial_meridian(SHAPE, DRIVER)
    # The message must say where the H pair actually lives; it is not a bare
    # c<0 crash with no explanation.
    try:
        K.h_axial_meridian(SHAPE, DRIVER)
    except GeneratorError as exc:
        assert "H-pair" in str(exc) and "swept" in str(exc)


# ------------------------------------------------------------------ 2. sweep identity
def test_sweep_patch_radius_identity_and_flat_mouth_edge():
    p = SHAPE["sweep_vertex_mm"]
    z = np.linspace(0.0, SHAPE["L_mm"], 33)
    phi = np.linspace(0.0, math.radians(35.0), 9)
    pts = K.sweep_point(SHAPE, DRIVER, z[:, None], phi[None, :])
    radius = z + p
    assert np.allclose(pts[..., 0] ** 2 + (pts[..., 2] + p) ** 2,
                       radius[:, None] ** 2, atol=1e-9, rtol=0.0)
    mv = K.v_meridian(SHAPE, DRIVER)
    y = np.interp(z, mv.z_mm, mv.r_mm)
    assert np.allclose(pts[..., 1], y[:, None], atol=1e-12)
    assert np.allclose(pts[:, 0, 0], 0.0, atol=1e-12)       # phi=0 column: X=0
    assert np.allclose(pts[:, 0, 2], z, atol=1e-12)        # phi=0 column: Z=z
    assert np.allclose(pts[0, :, 0], radius[0] * np.sin(phi), atol=1e-12)
    # The mouth-plane edge at Z=L is the straight line Y=H/2, X=(L+P) tan(phi).
    phi_l = math.atan((SHAPE["mouth_w_mm"] / 2.0) / (SHAPE["L_mm"] + p))
    phi = np.linspace(0.0, phi_l, 17)
    z_mer = (SHAPE["L_mm"] + p) / np.cos(phi) - p
    edge = K.sweep_point(SHAPE, DRIVER, z_mer, phi)
    assert np.allclose(edge[..., 2], SHAPE["L_mm"], atol=1e-9)
    assert np.allclose(edge[..., 1], SHAPE["mouth_h_mm"] / 2.0, atol=1e-9)
    assert edge[..., 0].max() == pytest.approx(SHAPE["mouth_w_mm"] / 2.0, abs=1e-9)
    assert edge[..., 0].min() == pytest.approx(0.0, abs=1e-9)


# ------------------------------------------------------------------ 3. trim
def test_trim_intersection_residual_and_shared_boundary():
    stations = np.linspace(SHAPE["gap_station_mm"], SHAPE["L_mm"], 65)
    res = K.trim_residual(SHAPE, DRIVER, stations)
    assert res["trim_x_residual_mm"] < 1e-9
    assert res["trim_y_residual_mm"] < 1e-9
    assert res["trim_z_residual_mm"] < 1e-9
    p = SHAPE["sweep_vertex_mm"]
    for z in stations[::8]:
        phi = K.intersect_phi(SHAPE, DRIVER, z)
        # sweep_point takes the MERIDIAN coordinate, not the axial station.
        z_mer = (z + p) / math.cos(phi) - p
        swept = K.sweep_point(SHAPE, DRIVER, z_mer, phi)
        x_side = float(K.side_half_width(SHAPE, DRIVER, np.asarray([z]))[0])
        y_side = float(K.top_height(SHAPE, DRIVER, z, x_side))
        assert abs(swept[0] - x_side) < 1e-9
        assert abs(swept[1] - y_side) < 1e-9
        assert abs(swept[2] - z) < 1e-9
        # (z_mer + P) cos(phi) - P = Z is the defining intersection equation.
        assert abs((z_mer + p) * math.cos(phi) - p - z) < 1e-9


# ------------------------------------------------------------------ 4. connector
def test_connector_area_progression_is_exponential_and_increasing():
    zg = SHAPE["gap_station_mm"]
    z = np.linspace(0.0, zg, 257)
    sec = K.connector_section(SHAPE, DRIVER, z)
    area, w, h, q = (sec["area_mm2"], sec["half_width_mm"],
                     sec["half_height_mm"], sec["corner_radius_mm"])
    assert np.all(np.diff(area) > 0.0)            # increasing, never constant
    assert area[0] == pytest.approx(math.pi * 24.4 ** 2)
    h_gap = float(np.interp(zg, K.v_meridian(SHAPE, DRIVER).z_mm,
                            K.v_meridian(SHAPE, DRIVER).r_mm))
    assert area[-1] == pytest.approx(4.0 * 9.0 * h_gap)
    assert area[-1] / area[0] == pytest.approx(4.0081, abs=1e-3)
    assert np.all(w > 0.0) and np.all(q <= w * (1.0 + 1e-12))
    # The rounded-rectangle geometry must reproduce the declared area law.
    assert np.allclose(4.0 * w * h - (4.0 - math.pi) * q * q, area, atol=1e-8)
    assert w.min() == pytest.approx(8.4579, abs=0.01)
    assert z[int(np.argmin(w))] == pytest.approx(324.5, abs=2.0)
    # It is a round-to-slot patch: a circle at the throat, a rectangle at the gap.
    assert w[0] == pytest.approx(24.4) and h[0] == pytest.approx(24.4)
    assert q[0] == pytest.approx(24.4)
    assert w[-1] == pytest.approx(9.0, abs=1e-9)
    assert q[-1] == pytest.approx(0.0, abs=1e-12)


# ------------------------------------------------------------------ 5. mouth
def test_mouth_congruence_at_the_declared_plane():
    inner, outer, meta = K.build_grid(SHAPE, DRIVER, 49, 65, 3.0)
    row = inner[:, -1, :]
    k = 24                                  # (49-1)//2 after the row reversal
    assert np.allclose(row[:, 2], SHAPE["L_mm"], atol=1e-12)
    assert np.allclose(row[k:, 1], SHAPE["mouth_h_mm"] / 2.0, atol=1e-12)
    assert np.allclose(row[:k + 1, 0], SHAPE["mouth_w_mm"] / 2.0, atol=1e-12)
    assert np.allclose(row[k], [SHAPE["mouth_w_mm"] / 2.0,
                                SHAPE["mouth_h_mm"] / 2.0, SHAPE["L_mm"]], atol=1e-12)
    # Pair A edge (top, Y=H/2) and pair B edge (side, X=W/2) share the corner.
    assert meta["mouth_w_mm"] == pytest.approx(780.0)
    assert meta["mouth_h_mm"] == pytest.approx(780.0)
    assert meta["mouth_congruence_residual_mm"] < 1e-9
    assert meta["trim_residual_mm"]["trim_x_residual_mm"] < 1e-9
    assert meta["gap_station_mm"] == pytest.approx(516.0)
    assert meta["gap_width_mm"] == pytest.approx(18.0)
    assert meta["gap_height_mm"] == pytest.approx(416.482041, abs=1e-6)
    assert meta["gap_to_mouth_mm"] == pytest.approx(299.1)
    assert meta["connector"]["connector_horn_step_mm"] < 0.05


# ------------------------------------------------------------------ 6. negative
def test_a_profile_loft_is_refused_as_a_biradial():
    """Independent H/V meridians are not this construction and must be refused."""
    assert F.is_family_spec({"rows": {"type": K.ROWS_TYPE}})
    assert not F.is_family_spec({"rows": {"type": "biradial"}})
    assert not F.is_family_spec({"profile_h": {"type": "biradial"},
                                 "profile_v": {"type": "biradial"}})
    with pytest.raises(GeneratorError, match="profile loft"):
        F.resolve_grid({"profile_h": {"type": "biradial"},
                        "profile_v": {"type": "biradial"},
                        "n_phi": 49, "n_s": 65, "wall_thickness_mm": 3.0}, BRIEF)
    with pytest.raises(GeneratorError, match="profile loft"):
        F.design_params({"name": "biradial_keele", "profile_h": {"type": "biradial"},
                         "profile_v": {"type": "biradial"},
                         "n_phi": 49, "n_s": 65, "wall_thickness_mm": 3.0},
                        {}, BRIEF)
    # The shipped typology config itself is not accepted by this family.
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    cfg = load_config(REPO / "examples" / "typologies" / "biradial_keele.yaml")
    space = DesignSpace.from_config(cfg)
    assert not F.is_family_spec(space.gen)
    with pytest.raises(GeneratorError):
        F.resolve_grid(space.gen, cfg.brief)


# ------------------------------------------------------------------ 7. grid quality
def test_wall_thickness_miter_and_finite_jacobian_away_from_declared_joins():
    t = 3.0
    inner, outer, meta = K.build_grid(SHAPE, DRIVER, 65, 97, t)
    n_phi, n_s1, _ = inner.shape
    k = (n_phi - 1) // 2
    assert meta["min_self_approach_mm"] > 2.0 * t + 2.0

    tr = np.gradient(inner, axis=0)
    ts = np.gradient(inner, axis=1)
    normal = np.cross(tr, ts)
    raw = np.linalg.norm(normal, axis=-1)
    # Finite, consistently oriented Jacobian away from the declared joins
    # (corner row, gap station, mouth plane).  A fold would flip the sign.
    radial = inner.copy()
    radial[..., 2] = 0.0
    sign = np.einsum("ijk,ijk->ij", normal, radial)
    gap_j = int(np.argmin(np.abs(np.asarray(meta["stations_mm"]) - SHAPE["gap_station_mm"])))
    keep = np.ones((n_phi, n_s1), dtype=bool)
    keep[k, :] = False
    keep[:, max(0, gap_j - 1):gap_j + 2] = False
    keep[:, -2:] = False
    assert np.all(np.isfinite(raw))
    assert raw[keep].min() > 1e-6
    outward = np.sign(sign[keep])
    assert np.all(outward == outward[0])          # no orientation flip / fold

    # Wall thickness: t on every smooth sample; exact miter at the sharp corner.
    vec = outer - inner
    dist = np.linalg.norm(vec, axis=-1)
    assert dist.min() > t - 1e-3
    assert dist.max() < t * math.sqrt(2.0) + 1e-3
    unit = normal / raw[..., None]
    unit[sign < 0.0] *= -1.0
    smooth = np.ones((n_phi, n_s1), dtype=bool)
    smooth[k - 1:k + 2, :] = False          # the declared sharp trim corner band
    smooth[:, max(0, gap_j - 1):gap_j + 2] = False   # connector/horn junction
    smooth[:, -2:] = False                 # mouth lip / trim plane
    smooth[0, :] = False                   # one-sided station normal at the throat
    smooth[-1, :] = False
    proj = np.einsum("ijk,ijk->ij", vec, unit)
    assert np.all(np.abs(proj[smooth] - t) < 1e-6)
    # Miter: the corner offset is the intersection of the two wall offsets, so
    # its projection on EACH wall normal is exactly t.  Only the horn stations
    # are sharp; at z=0 the connector's corner is the smooth arc midpoint.
    gap_j = int(np.argmin(np.abs(np.asarray(meta["stations_mm"]) - SHAPE["gap_station_mm"])))
    for j in (gap_j, (gap_j + n_s1 - 1) // 2, n_s1 - 1):
        tsj = ts[k, j]
        n1 = np.cross(inner[k, j] - inner[k - 1, j], tsj)
        n2 = np.cross(inner[k + 1, j] - inner[k, j], tsj)
        n1 = n1 / np.linalg.norm(n1)
        n2 = n2 / np.linalg.norm(n2)
        if np.dot(n1, radial[k, j]) < 0.0:
            n1 = -n1
        if np.dot(n2, radial[k, j]) < 0.0:
            n2 = -n2
        assert np.dot(vec[k, j], n1) == pytest.approx(t, abs=1e-9)
        assert np.dot(vec[k, j], n2) == pytest.approx(t, abs=1e-9)

    # Sampled simple cross-sections: theta decreases strictly from the side
    # centre (row 0, theta=pi/2) to the top centre (last row, theta=0).
    theta = np.arctan2(inner[..., 0], inner[..., 1])
    assert np.all(np.diff(theta, axis=0) < 0.0)
    assert np.all(np.hypot(inner[..., 0], inner[..., 1]) > 0.0)
    # Symmetry planes are exact.
    assert np.allclose(inner[0, :, 1], 0.0, atol=1e-12)
    assert np.allclose(inner[-1, :, 0], 0.0, atol=1e-12)
    assert np.allclose(outer[0, :, 1], 0.0, atol=1e-12)
    assert np.allclose(outer[-1, :, 0], 0.0, atol=1e-12)


# ------------------------------------------------------------------ 8. recipe
def test_saved_recipe_replays_and_digest_and_driver_are_guarded():
    block = F.design_params(_spec(), _knobs(), BRIEF)["grid"]
    json.dumps(block)
    F.validate_grid_params(block)          # no brief: the saved recipe driver is used
    first = F.resolve_grid(block, BRIEF)
    second = F.resolve_grid(copy.deepcopy(block), BRIEF)
    for key in ("inner_points", "outer_points"):
        np.testing.assert_array_equal(first[key], second[key])
    assert first["meta"]["implementation_sha256"] == F.implementation_digest()
    for key in ("schema", "implementation_sha256"):
        bad = copy.deepcopy(block)
        bad["rows"][key] = "invalid"
        with pytest.raises(GeneratorError):
            F.resolve_grid(bad, BRIEF)
    bad = copy.deepcopy(block)
    bad["rows"]["driver"]["exit_radius_mm"] += 1.0
    with pytest.raises(GeneratorError, match="driver"):
        F.resolve_grid(bad, BRIEF)
    # An H-frame that cannot close is refused; a missing knob is refused.
    short = dict(SHAPE)
    short["gap_station_mm"] = 300.0     # local H length 515.1: the 40 deg cone overshoots
    with pytest.raises(GeneratorError, match="LOCAL-frame meridian refused"):
        K.h_meridian(short)
    missing = _knobs()
    del missing["g_L_mm"]
    with pytest.raises(GeneratorError, match="knob mismatch"):
        F.design_params(_spec(), missing, BRIEF)


# ------------------------------------------------------------------ 9. real mesh
@requires_mesher
def test_exemplar_mesh_is_closed_tagged_and_within_the_screen_dof_cap(tmp_path):
    """The importable mesh path ``tools/shape_check.py`` uses (YAML entry needs
    the family registration line; see the handoff)."""
    from hornlab_search.config import load_config
    from hornlab_search.mesh import build, grid_build, sizing, topology
    from hornlab_search.types import MeshSpec

    cfg = load_config(REPO / "examples" / "typologies" / "rolled_family_2026-11-15"
                      / "rf__rect_radial_v7.yaml")
    block = F.design_params(_spec(n_phi=65, n_s=96, wall_thickness_mm=4.5),
                            _knobs(), BRIEF)["grid"]
    geom = F.resolve_grid(block, BRIEF)
    grid = {"inner_points": geom["inner_points"], "outer_points": geom["outer_points"],
            "meta": geom["meta"], "wall_thickness_mm": 4.5}
    cap = int(cfg.mesh.dof_cap("screen"))
    max_tri = sizing.max_triangles_for(cap, "1", cfg.mesh.dof_per_triangle)
    spec = MeshSpec(epw=6.0, f_max_hz=2000.0, quadrants="1", max_triangles=max_tri)
    out = tmp_path / "mesh"
    result = grid_build.build_grid_mesh(grid, spec, out / "mesh.msh", cfg, mode=None)
    summary, xyz, tri = build.read_msh_summary(out / "mesh.msh", return_arrays=True)
    assert summary["tags"].get(build.SOURCE_TAG, 0) > 0
    dofs = sizing.estimate_dofs(summary["n_triangles"], "1", cfg.mesh.dof_per_triangle)
    assert max(dofs, int(summary["n_nodes_used"])) <= cap
    report = topology.check_surface(xyz, tri, "yz+xz")
    assert report.bad_open_edges == 0 and report.nonmanifold_edges == 0
    p0, p1, p2 = xyz[tri[:, 0]], xyz[tri[:, 1]], xyz[tri[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    edge2 = (np.linalg.norm(p1 - p0, axis=1) ** 2 + np.linalg.norm(p2 - p1, axis=1) ** 2
             + np.linalg.norm(p0 - p2, axis=1) ** 2)
    quality = 4.0 * math.sqrt(3.0) * area / edge2
    assert np.all(np.isfinite(quality)) and quality.min() > 1e-4
    print(f"\nkeele mesh: tris={summary['n_triangles']} nodes_used={summary['n_nodes_used']} "
          f"dofs={dofs} cap={cap} min_quality={quality.min():.6f} "
          f"tags={summary['tags']} bbox_m={summary['bbox_m']} path={result.path}")
