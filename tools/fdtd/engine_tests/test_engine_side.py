"""FDTD-engine tests (``.venv-fdtd`` only; deliberately outside the canonical ``tests/``).

The canonical suite's only ``testpaths`` is ``tests``, so this module is never collected by
the production offline run and nothing is skipped for a missing import.  It imports
trimesh/k-wave and the Lane B engine modules.

Covered: mirroring a quarter solid, voxel volume within the 2 % bar on a thick-walled
synthetic cup, the flood-fill leak test on a sound and on a holed wall, the centred and
off-axis sphere / 4-source cluster source geometry, and a 32^3 k-Wave CPU run of the full
``kwave_run`` path.

Run:
    python -m pytest tools/fdtd/engine_tests -p no:cacheprovider -q
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kwave_run  # noqa: E402
import voxelize  # noqa: E402

#: Synthetic thick-walled cup: wall = r_out - r_in, bottom = 4 mm, mouth open at +z.
R_IN = 0.012
R_OUT = 0.016
Z0 = 0.0
Z1 = 0.060
BOTTOM = 0.004


def _cup(angle=None):
    profile = np.array([
        [0.0, Z0], [R_OUT, Z0], [R_OUT, Z1], [R_IN, Z1],
        [R_IN, Z0 + BOTTOM], [0.0, Z0 + BOTTOM], [0.0, Z0],
    ])
    kwargs = {"cap": False, "sections": 12 if angle is not None and angle < 2 * np.pi else 48}
    if angle is None:
        kwargs["angle"] = 2.0 * np.pi
    else:
        kwargs["angle"] = angle
    return trimesh.creation.revolve(profile, **kwargs)


def _cup_expected_volume() -> float:
    return (np.pi * (R_OUT ** 2 - R_IN ** 2) * (Z1 - Z0)
            + np.pi * R_IN ** 2 * BOTTOM)


def test_quarter_cup_mirrors_to_the_full_closed_solid():
    full = _cup()
    quarter = _cup(angle=np.pi / 2.0)
    assert not quarter.is_watertight, "the quarter sector must be open on its cut planes"
    mirrored = voxelize.mirror_full_surface(quarter.vertices, quarter.faces)
    assert mirrored.is_watertight
    # the quarter and full revolves use the same angular step; the small residual is the
    # polygonisation of the two cut ends, not a geometry error
    assert mirrored.volume == pytest.approx(full.volume, rel=2e-3)
    assert mirrored.volume == pytest.approx(_cup_expected_volume(), rel=2e-2)


@lru_cache(maxsize=1)
def _cup_grid():
    full = _cup()
    dx = (R_OUT - R_IN) / 8.0
    origin, shape = voxelize.grid_from_bounds(full.bounds[0], full.bounds[1], dx,
                                              margin_m=0.010, span="full")
    band = voxelize.surface_band(full.vertices, full.faces, origin, shape, dx)
    wall_volume = float(full.volume)
    t_mean = 2.0 * wall_volume / float(full.area)
    assert t_mean > 1.5 * dx, "the synthetic cup must resolve its wall"
    inside, info = voxelize.inside_mask(full, band, origin, dx, thickness_m=t_mean,
                                        sample_offset_dx=0.5)
    return full, dx, np.asarray(origin, float), shape, band, inside, info, t_mean


def _throat_seed(origin, dx, shape):
    i = int(round((0.0 - origin[0]) / dx))
    j = int(round((0.0 - origin[1]) / dx))
    k = int(round((Z0 + BOTTOM + 2.0 * dx - origin[2]) / dx))
    return (min(i, shape[0] - 1), min(j, shape[1] - 1), min(k, shape[2] - 1))


def test_voxel_volume_within_two_percent_and_leak_test_passes():
    full, dx, origin, shape, band, inside, info, t_mean = _cup_grid()
    assert info["mode"] == "inside_contains"
    solid_volume = int(inside.sum()) * dx ** 3
    ratio = solid_volume / _cup_expected_volume()
    assert abs(ratio - 1.0) <= 0.02, f"voxel volume ratio {ratio:.6f} outside the 2 % bar"
    mouth = voxelize.fit_mouth_plane(full.vertices)
    assert mouth["planar"] is True
    cap_band, cap_info = voxelize.hull_mouth_cap(full.vertices, origin, shape, dx)
    assert cap_info["method"] == "convex_hull_upward_facets"
    assert cap_info["area_m2"] > 0.0 and cap_info["cap_nodes"] > 0
    seed = _throat_seed(origin, dx, shape)
    assert not inside[seed], "the throat seed must be cavity air"
    # both leak paths: the cap-based (production) path and the planar-mouth path
    leak, cavity = voxelize.flood_leak(inside | cap_band, origin=origin, dx=dx,
                                       throat_seed=seed)
    assert leak["status"] == "pass", leak["reason"]
    assert leak["cavity_nodes"] and leak["cavity_nodes"] > 0
    assert cavity is not None and bool(cavity[seed])
    leak_plane = voxelize.leak_test(inside, origin=origin, dx=dx, i_sym=0, j_sym=0,
                                    throat_seed=seed, mouth_plane=mouth,
                                    mouth_tolerance_m=dx)
    assert leak_plane["status"] == "pass", leak_plane["reason"]


def test_flood_fill_detects_a_holed_wall():
    full, dx, origin, shape, band, inside, _info, _t = _cup_grid()
    centers = full.triangles_center
    rad = np.hypot(centers[:, 0], centers[:, 1])
    ang = np.degrees(np.arctan2(centers[:, 1], centers[:, 0]))
    hole = (np.abs(rad - R_OUT) < 1.0e-4) & (np.abs(ang) < 20.0)
    assert int(hole.sum()) >= 4, "the synthetic hole must remove several outer-wall triangles"
    holed = trimesh.Trimesh(vertices=full.vertices, faces=full.faces[~hole], process=False)
    hband = voxelize.surface_band(holed.vertices, holed.faces, origin, shape, dx)
    t_mean = 2.0 * float(holed.volume) / float(holed.area)
    hinside, _ = voxelize.inside_mask(holed, hband, origin, dx, thickness_m=t_mean,
                                      sample_offset_dx=0.5)
    hcap, _ = voxelize.hull_mouth_cap(holed.vertices, origin, shape, dx)
    seed = _throat_seed(origin, dx, shape)
    leak, _cavity = voxelize.flood_leak(hinside | hcap, origin=origin, dx=dx,
                                        throat_seed=seed)
    assert leak["status"] == "leak"
    assert leak["reached_faces"]
    hmouth = voxelize.fit_mouth_plane(holed.vertices)
    leak_plane = voxelize.leak_test(hinside, origin=origin, dx=dx, i_sym=0, j_sym=0,
                                    throat_seed=seed, mouth_plane=hmouth,
                                    mouth_tolerance_m=dx)
    assert leak_plane["status"] == "leak"
    assert leak_plane["reached_faces"]


def test_sphere_model_full_and_quarter_source_geometry():
    radius = 0.020
    dx = 4.7639e-3
    full = voxelize.build_sphere_model(radius, dx, span="full")
    quarter = voxelize.build_sphere_model(radius, dx, span="quarter")
    for model in (full, quarter):
        assert model["source_nodes"] > 0
        assert model["source_mask"].sum() == model["source_nodes"]
        assert model["source_area_m2"] == pytest.approx(
            model["source_nodes"] * dx ** 2, rel=1e-12)
        # every source direction is a unit vector, and no source sits at r=0
        dirs = np.column_stack([model["source_ux"][:, 0], model["source_uy"][:, 0],
                                model["source_uz"][:, 0]])
        assert np.allclose(np.linalg.norm(dirs, axis=1), 1.0, rtol=0, atol=1e-12)
        assert model["discrete_radius_min_m"] > 0.0
        box = model["box"]
        assert 0 <= box["i0"] < box["i1"] < model["shape"][0]
        assert 0 <= box["j0"] < box["j1"] < model["shape"][1]
        assert 0 <= box["k0"] < box["k1"] < model["shape"][2]
        assert box["k0"] >= 2 and box["k1"] <= model["shape"][2] - 3
        for key in ("source_mask_density_max_ratio", "source_mask_density_mean_ratio",
                    "uz_face_density_max_ratio", "uz_face_density_mean_ratio"):
            assert key in model["source_info"], key
    # full: source area vs exact 4 pi R^2 within 10 %
    assert abs(full["source_area_fraction"] - 1.0) <= 0.10
    # quarter: the multiplicity-weighted (unfolded) area reconstructs the full sphere
    # area within 10 %; the raw n dx^2 overcounts the symmetry-plane boundary cells
    assert abs(quarter["unfolded_area_fraction"] - 1.0) <= 0.10
    assert quarter["multiplicity_sum"] == full["source_nodes"]
    assert quarter["multiplicity_sum"] == quarter["source_multiplicities"].sum()
    # the quarter source lies in the physical x>=0, y>=0 region; the slab is behind it
    idx = np.argwhere(quarter["source_mask"])
    xs = quarter["origin_m"][0] + idx[:, 0] * dx
    ys = quarter["origin_m"][1] + idx[:, 1] * dx
    assert np.all(xs >= 0.0) and np.all(ys >= 0.0)
    assert quarter["solid_mask"][:quarter["i_sym"], :, :].all()
    assert quarter["solid_mask"][:, :quarter["j_sym"], :].all()
    assert full["solid_mask"].sum() == 0


def test_sphere_offaxis_quarter_and_cluster_geometry():
    radius = 0.020
    dx = 343.0 / (4.0 * 18000.0)
    centre = (0.0343, 0.0343, 0.0)
    full = voxelize.build_sphere_model(radius, dx, span="full", center=centre)
    quarter = voxelize.build_sphere_model(radius, dx, span="quarter", center=centre)
    # a whole shell at +x, +y is untouched by the quarter crop
    assert quarter["source_nodes"] == full["source_nodes"]
    assert quarter["source_info"]["source_nodes_per_center"] == [full["source_nodes"]]
    idx = np.argwhere(quarter["source_mask"])
    xs = quarter["origin_m"][0] + idx[:, 0] * dx
    ys = quarter["origin_m"][1] + idx[:, 1] * dx
    assert xs.min() > 1.5 * dx
    assert ys.min() > 1.5 * dx
    # the explicit off-axis source is air; the mirror slab is behind the plane
    assert quarter["source_info"]["source_mask_density_max_ratio"] == 1.0
    assert quarter["source_info"]["uz_face_density_max_ratio"] == 1.0
    with pytest.raises(ValueError, match=r"1\.5\*dx"):
        voxelize.build_sphere_model(radius, dx, span="quarter",
                                    center=(0.5 * radius, 0.0343, 0.0))
    with pytest.raises(ValueError, match="overlap"):
        voxelize.build_sphere_cluster_model(
            radius, dx, [centre, (centre[0] + 0.030, centre[1], 0.0)], span="full")

    centres = [centre, (-centre[0], centre[1], 0.0),
               (centre[0], -centre[1], 0.0), (-centre[0], -centre[1], 0.0)]
    cluster = voxelize.build_sphere_cluster_model(radius, dx, centres, span="full")
    assert cluster["source_center_count"] == 4
    assert cluster["source_nodes"] == 4 * full["source_nodes"]
    assert cluster["source_nodes"] == sum(cluster["source_info"]["source_nodes_per_center"])
    assert cluster["source_info"]["source_nodes_per_center"] == [full["source_nodes"]] * 4
    assert cluster["source_info"]["source_shell_disjoint"] is True
    assert np.allclose(cluster["source_centers_m"], np.asarray(centres))
    assert np.allclose(np.linalg.norm(
        np.column_stack([cluster["source_ux"][:, 0], cluster["source_uy"][:, 0],
                         cluster["source_uz"][:, 0]]), axis=1), 1.0, rtol=0, atol=1e-12)


def test_sphere_kwave_cpu_run_per_node_components(tmp_path):
    radius = 0.020
    dx = 2.0e-3
    model = voxelize.build_sphere_model(radius, dx, span="full")
    dt = 0.3 * dx / 343.0
    payload = kwave_run.run_case(model, device="cpu", record_seconds=59.5 * dt,
                                 cfl=0.3, pml_size=6, num_threads=1,
                                 data_path=tmp_path, tag="sphere_test")
    assert payload["source_mode"] == "per_node"
    assert payload["source_row_order"] == "model=C; kwave=fortran(F)"
    assert payload["nt"] == 60, f"expected 60 steps, got {payload['nt']}"
    assert payload["source_nodes"] == model["source_nodes"]
    assert payload["source_component_shapes"]["uz"] == [model["source_nodes"], 60]
    n_sensor = payload["sensor_points_ijk"].shape[0]
    assert n_sensor > 0
    for key in ("p", "ux", "uy", "uz"):
        arr = payload[key]
        assert arr.shape == (60, n_sensor), f"{key}: {arr.shape}"
        assert np.isfinite(arr).all(), f"{key}: non-finite samples"


def test_run_case_rejects_wrong_per_node_component_shape(tmp_path):
    model = voxelize.build_sphere_model(0.020, 4.7639e-3, span="full")
    bad = dict(model)
    bad["source_ux"] = np.zeros((model["source_nodes"] + 1, 1))
    with pytest.raises(ValueError, match="expected"):
        kwave_run.run_case(bad, device="cpu",
                           record_seconds=60.0 * 0.3 * model["dx_m"] / 343.0,
                           cfl=0.3, pml_size=6, data_path=tmp_path, tag="bad_shape")


def test_source_rows_match_kwave_fortran_mask_order():
    shape = (4, 5, 6)
    mask = np.zeros(shape, dtype=bool)
    for p in ((0, 0, 0), (0, 0, 1), (1, 0, 0), (2, 3, 4), (3, 4, 5),
              (0, 2, 0), (2, 0, 3), (1, 4, 1)):
        mask[p] = True
    c_points = np.argwhere(mask)                    # model C order
    values = np.arange(len(c_points), dtype=float).reshape(-1, 1)  # row id as the value
    out = kwave_run.reorder_source_rows(values, mask)
    f_flat = np.flatnonzero(mask.flatten(order="F"))
    f_points = np.unravel_index(f_flat, mask.shape, order="F")
    expected = []
    for m in range(len(f_flat)):
        point = (int(f_points[0][m]), int(f_points[1][m]), int(f_points[2][m]))
        row = int(np.flatnonzero(np.all(c_points == np.asarray(point), axis=1))[0])
        expected.append(row)
        assert out[m, 0] == row, f"Fortran row {m} got C row {out[m, 0]}, expected {row}"
    assert out[:, 0].tolist() == expected
    # a uniform direction is untouched (the existing throat-piston path)
    uniform = np.ones((1, 1))
    assert np.array_equal(kwave_run.reorder_source_rows(uniform, mask), uniform)


def test_source_plane_shifts_above_a_high_density_stack():
    shape = (16, 16, 30)
    dx = 2.0e-3
    origin = (0.0, 0.0, 0.0)
    solid = np.zeros(shape, dtype=bool)
    solid[:, :, 8] = True                       # a high-density slab at the throat plane
    mask, k, info = voxelize.build_source_mask(
        shape, origin, dx, i_sym=0, j_sym=0,
        throat_z_m=origin[2] + 8 * dx, throat_radius_m=4 * dx, span="full",
        solid=solid, rho_air=1.2, wall_rho_ratio=1000.0)
    assert info["source_plane_shift"] >= 1
    assert info["criterion_met"] is True
    assert info["max_density_plane_ratio"] <= 1.01
    assert info["max_density_staggered_face_ratio"] <= 1.01
    assert info["max_density_stack_ratio"] <= 1.01
    assert info["clearance_air_nodes"] >= 2
    assert info["z_m"] == pytest.approx(origin[2] + k * dx)
    assert not solid[:, :, k].any(), "the chosen source plane must be air"
    assert mask[:, :, k].any()
    for key in ("source_mask_density_max_ratio", "source_mask_density_mean_ratio",
                "uz_face_density_max_ratio", "uz_face_density_mean_ratio"):
        assert key in info, key


def test_sharp_slab_quarter_sphere_refused(tmp_path):
    # The sharp path is measured unstable (1000:1 and 100:1, with and without a one-node
    # slab gap; 1e32-1e34).  Building the model is fine; run_case must refuse with the
    # typed error before it can hand back NaNs.
    model = voxelize.build_sphere_model(0.020, 4.7639e-3, span="quarter")
    assert model["source_info"]["wall_rho_ratio"] == 1000.0
    assert model["source_info"]["source_mask_density_max_ratio"] == 1.0
    dt = 0.3 * model["dx_m"] / 343.0
    with pytest.raises(RuntimeError, match="F-0 sharp-density reopen is closed"):
        kwave_run.run_case(model, device="cpu", record_seconds=59.5 * dt,
                           cfl=0.3, pml_size=6, data_path=tmp_path,
                           tag="sharp_refused", smooth_rho0=False)


def _tiny_case(tmp_path):
    n = 32
    dx = 2.0e-3
    origin = np.array([-n * dx / 2, -n * dx / 2, -n * dx / 2])
    shape = (n, n, n)
    solid = np.zeros(shape, dtype=bool)
    solid[24:28, 8:24, 8:24] = True          # a small high-density block, away from the source
    source = np.zeros(shape, dtype=bool)
    source[14:17, 14:17, 4] = True
    box = {"i0": 2, "i1": n - 3, "j0": 2, "j1": n - 3, "k0": 2, "k1": n - 3}
    model = {
        "schema": voxelize.MODEL_SCHEMA, "span": "full", "dx_m": dx,
        "origin_m": tuple(origin), "shape": shape, "i_sym": 0, "j_sym": 0,
        "solid_mask": solid, "leak_solid_mask": solid, "slab_mask": np.zeros(shape, bool),
        "source_mask": source, "source_plane_index": 4,
        "source_radius_m": 0.006, "source_z_m": float(origin[2] + 4 * dx),
        "box": box, "seed": 7, "offset_m": (0.0, 0.0, 0.0),
        "c_air": 343.0, "rho_air": 1.2, "wall_rho_ratio": 1000.0,
        "ppw": 4.0, "fmax_hz": 18000.0, "mesh_path": None,
    }
    return model, tmp_path


def test_kwave_32_cubed_cpu_run(tmp_path):
    model, data_path = _tiny_case(tmp_path)
    payload = kwave_run.run_case(model, device="cpu", record_seconds=0.0005, cfl=0.3,
                                 pml_size=6, num_threads=1, data_path=data_path,
                                 tag="engine_test")
    nt = payload["nt"]
    n_sensor = payload["sensor_points_ijk"].shape[0]
    assert nt >= 8 and n_sensor > 0
    for key in ("p", "ux", "uy", "uz"):
        arr = payload[key]
        assert arr.shape == (nt, n_sensor), f"{key}: {arr.shape}"
        assert np.isfinite(arr).all(), f"{key}: non-finite samples"
    assert payload["velocity_grid"] == "non_staggered"
    assert payload["wall_seconds"] > 0.0
    assert payload["smooth_rho0"] is True          # default path unchanged
    # the throat-piston path is unchanged: a uniform (1, Nt) source row
    assert payload["source_mode"] == "uniform"
    assert payload["source_component_shapes"]["uz"] == [1, nt]
    assert payload["source_row_order"] == "uniform"
    pulse = payload["pulse"]
    assert pulse["f0_hz"] == kwave_run.PULSE_F0_HZ
    # the -20 dB point is the stated convention: exp(-2 pi^2 sigma^2 (f20-f0)^2) = 0.1
    sigma = pulse["sigma_s"]
    df = pulse["minus20db_hz"] - pulse["f0_hz"]
    ratio = np.exp(-2.0 * np.pi ** 2 * sigma ** 2 * df ** 2)
    assert ratio == pytest.approx(0.1, rel=1e-12)
    t = np.arange(nt) * payload["dt_s"]
    wave = kwave_run.gaussian_modulated_pulse(t)
    assert wave.shape == (nt,)
    assert np.isfinite(wave).all()
    assert np.abs(wave).max() > 0.0

