"""Rev 6.2 S1: installed speaker solve -- half model, grid, resolver, full-model hash parity.

CPU-only assertions (no GPU, no solve):
* the left-right half's quadrants/symmetry flag come from ``mesh/sizing.py``;
* the installed frequency grid (28 points) is exact and distinct from the stored 51-point grid;
* ``mirror_y`` mirrors one axis only and shares nodes on y = 0;
* ``halve`` on a synthetic closed cube: closure on x = 0, outward normals via signed volume and
  normal-vs-centroid, area half, node sharing, no non-manifold edge;
* the two real library cabinets reproduce the recorded prototype audit numbers;
* the resolver accepts a FAVORITES id, a (run_dir, hash) pair, a case.json, and an unambiguous
  bare hash, and refuses an ambiguous hash;
* the tool imports the algorithms (no duplicate implementation).

Native (mesher) acceptance, marked automatically by ``tests/conftest.py``:
* both stored cases rebuild the FULL model to the stored ``mesh.msh`` sha256 exactly;
* both boxes build a clean half mesh with the expected counts and dof reduction.

GPU work is not in this file: S1's one-solve accuracy comparison lives in
``tools/system/speaker_solve_parity.py`` so it runs in one fresh process per case.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import numpy as np
import pytest

from conftest import requires_local_path, requires_mesher
from hornlab_search.mesh.sizing import SYMMETRY_PLANE
from hornlab_search.search import speaker_fitness as sf
from hornlab_search.system import speaker_solve as ss

REPO = Path(__file__).resolve().parents[1]
LIB = REPO / "system_runs" / "two_way_library"
CAMPAIGN = REPO / "system_runs" / "campaign_home_2026-12-11_epw8"
FAV_CASE = LIB / "cases" / "FAV-001__12in"
LEAD_CASE = CAMPAIGN / "cases" / "LEAD-500__12in"
CABINETS = {"12in": LIB / "cabinets" / "12in" / "exterior.msh",
            "10in": LIB / "cabinets" / "10in" / "exterior.msh"}
NARROW_CABINETS = {"12in_narrow": LIB / "cabinets" / "12in_narrow" / "exterior.msh",
                   "10in_narrow": LIB / "cabinets" / "10in_narrow" / "exterior.msh"}

CASES = {
    "FAV-001__12in": {"case_json": FAV_CASE / "case.json", "box": "12in", "epw": 6.0,
                      "half": (8245, 16129), "full": (16214, 32420)},
    "LEAD-500__12in": {"case_json": LEAD_CASE / "case.json", "box": "12in", "epw": 8.0,
                       "half": (8017, 15685), "full": (15770, 31532)},
}


# --------------------------------------------------------------------------- synthetic helpers


def _cube(a: float = 0.2):
    """Closed outward-oriented cube (12 triangles), tags all 7."""
    v = np.array([[-a, -a, -a], [a, -a, -a], [a, a, -a], [-a, a, -a],
                  [-a, -a, a], [a, -a, a], [a, a, a], [-a, a, a]], float)
    t = np.array([[0, 2, 1], [0, 3, 2],        # z = -a
                  [4, 5, 6], [4, 6, 7],        # z = +a
                  [0, 1, 5], [0, 5, 4],        # y = -a
                  [3, 7, 6], [3, 6, 2],        # y = +a
                  [0, 4, 7], [0, 7, 3],        # x = -a
                  [1, 2, 6], [1, 6, 5]], int)  # x = +a
    tags = np.full(len(t), 7, int)
    return v, t, tags


def _triangle_normals(points, tris):
    a, b, c = (points[tris[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    return n / np.linalg.norm(n, axis=1, keepdims=True)


# --------------------------------------------------------------------------- half definition


@requires_local_path(str(FAV_CASE / "case.json"), str(CABINETS["12in"]))
def test_physical_identity_normalizes_pose_horn_mesh_path():
    """The runtime-root spelling of the pose provenance path must not move the identity."""
    r = ss.resolve_case(FAV_CASE / "case.json", "12in", allow_nested=True)
    absolute = str(Path(r.stored_mesh).resolve())
    root = Path(ss.ROOT / "system_runs").resolve().parent
    relative = Path(absolute).relative_to(root).as_posix()
    assert relative.startswith(("system_runs/", "runs/"))
    pose_abs = {"horn_mesh_path": absolute, "translation_mm": [0.0, 0.0, 0.0]}
    pose_rel = {"horn_mesh_path": relative, "translation_mm": [0.0, 0.0, 0.0]}
    kwargs = dict(box="12in", model="full", design_hash=r.design_hash,
                  grid="search")
    pi_abs = sf.resolved_physical_inputs(r.design, r.cfg, placement=pose_abs, **kwargs)
    pi_rel = sf.resolved_physical_inputs(r.design, r.cfg, placement=pose_rel, **kwargs)
    assert pi_abs["placement"]["verified_pose"]["horn_mesh_path"] == relative
    assert sf.physical_identity_digest(pi_abs) == sf.physical_identity_digest(pi_rel)


def test_compact_10in_28L_box_parameters_are_pinned():
    """R6 owner amendment 2026-12-15: 300x470x320 external, 29.74 L net (not 28 L)."""
    b = ss.BOXES["10in_28L"]
    assert (b["width_m"], b["height_m"], b["depth_m"]) == (0.300, 0.470, 0.320)
    assert b["wall_m"] == 0.018
    assert b["driver_y_m"] == 0.0940
    assert b["driver_diameter_m"] == pytest.approx(0.21019374919894776)
    assert b["port_area_m2"] == pytest.approx(0.0076)
    assert b["port_length_m"] == pytest.approx(0.180)
    assert b["port_y_m"] == pytest.approx(-0.145)
    # The historical box is untouched.
    assert (ss.BOXES["10in"]["width_m"], ss.BOXES["10in"]["height_m"],
            ss.BOXES["10in"]["depth_m"]) == (0.420, 0.620, 0.420)


def test_half_quadrants_and_symmetry_come_from_sizing():
    assert ss.HALF_QUADRANTS == "14"
    assert SYMMETRY_PLANE["14"] == "yz"
    assert ss.HALF_SYMMETRY_PLANE == SYMMETRY_PLANE[ss.HALF_QUADRANTS]
    assert ss.HALF_CABINET_SNAP_M == 0.004


def test_mesh_result_from_info_pairs_quadrants_with_flag():
    full_info = {"triangles": 3, "points": 4, "bbox_m": [0, 0, 0, 1, 1, 1]}
    full = ss.mesh_result_from_info("full.msh", full_info)
    assert (full.quadrants, full.symmetry_plane) == ("1234", None)
    half_info = dict(full_info, quadrants="14", symmetry_plane="yz")
    half = ss.mesh_result_from_info("half.msh", half_info)
    assert (half.quadrants, half.symmetry_plane) == ("14", "yz")
    with pytest.raises(ValueError, match="disagree"):
        ss.mesh_result_from_info("bad.msh", dict(full_info, quadrants="14", symmetry_plane=None))


# --------------------------------------------------------------------------- frequency grid


def test_installed_frequency_grid_is_exact():
    expected = [
        300.0, 400.0, 500.0,
        600.0, 635.678, 673.477, 713.524, 755.953, 800.904, 848.528, 898.984, 952.441,
        1009.076, 1069.078, 1132.649, 1200.0, 1271.356, 1346.954, 1427.049, 1511.905, 1600.0,
        2000.0, 2244.924, 2519.842, 2828.427, 3174.802, 3563.595, 4000.0,
    ]
    got = ss.installed_frequencies()
    assert len(got) == 28
    assert np.array_equal(got, np.asarray(expected))
    assert np.all(np.diff(got) > 0.0)
    # the stored full grid is a different list; the search grid must not silently replace it
    assert len(ss.frequencies()) == 51
    assert not np.array_equal(ss.installed_frequencies(), ss.frequencies())


# --------------------------------------------------------------------------- mirror y only


def test_mirror_y_mirrors_one_axis_and_shares_plane_nodes():
    points = np.array([[0.1, 0.0, 0.0], [0.2, 0.0, 0.1], [0.2, 0.1, 0.0], [0.3, 0.1, 0.2]])
    tris = np.array([[0, 1, 2], [1, 3, 2]], int)
    tags = np.array([2, 3], int)
    mp, mt, mg = ss.mirror_y(points, tris, tags)
    # nodes on y = 0 are shared; only the two off-plane nodes are copied
    assert len(mp) == len(points) + 2
    assert len(mt) == 2 * len(tris)
    assert np.array_equal(mg, np.concatenate([tags, tags]))
    assert np.all(mp[:, 0] >= 0.0)                    # x is NOT mirrored (that would be a full horn)
    assert np.allclose(mp[:, 0][:len(points)], points[:, 0])
    assert np.all(mp[:, 1][:len(points)] >= 0.0)
    assert np.isclose(mp[:, 1].min(), -points[:, 1].max())
    # the mirrored triangle block is the original block reversed; on-plane nodes 0/1 are
    # shared, off-plane nodes 2/3 become the appended nodes 4/5
    assert np.array_equal(mt[len(tris):], np.array([[4, 1, 0], [4, 5, 1]]))
    # contrast: the two-axis mirror would also produce x < 0 nodes
    qp, qt, _ = ss.mirror_quarter(points, tris, tags)
    assert len(qt) == 4 * len(tris)
    assert qp[:, 0].min() < 0.0


# --------------------------------------------------------------------------- halving, synthetic


def test_halve_closed_cube_is_clean_half():
    p, t, g = _cube()
    full_area = float(ss.triangle_area(p, t).sum())
    full_volume = ss.signed_volume(p, t)
    hp, ht, hg = ss.halve(p, t, g)
    audit = ss.half_surface_audit(hp, ht, full_area_m2=full_area)
    assert audit["x_min"] == 0.0
    assert audit["free_edge_max_abs_x"] == 0.0
    assert audit["non_manifold_edges"] == 0
    assert audit["boundary_node_degree_two"] is True
    assert audit["duplicate_symmetry_nodes"] == 0
    assert audit["area_error_pct"] < 0.001
    assert np.isclose(audit["area_m2"], full_area / 2.0, rtol=1e-12, atol=1e-15)
    assert ss.signed_volume(hp, ht) > 0.0
    assert np.isclose(ss.signed_volume(hp, ht), full_volume / 2.0, rtol=1e-12, atol=1e-15)
    # outward normals: on a convex body around the origin, n . centroid > 0
    centroid = hp[ht].mean(axis=1)
    assert np.all(np.einsum("ij,ij->i", _triangle_normals(hp, ht), centroid) > 0.0)
    # no mutation of the input arrays
    assert np.array_equal(p[:, 0], _cube()[0][:, 0])


# --------------------------------------------------------------------------- real cabinets


@requires_local_path(str(CABINETS["12in"]), str(CABINETS["10in"]))
@pytest.mark.parametrize("box, full_nodes, full_tris, half_nodes, half_tris", [
    ("12in", 9306, 18608, 4709, 9223),
    ("10in", 9345, 18686, 4733, 9268),
])
def test_halve_real_cabinet_audit(box, full_nodes, full_tris, half_nodes, half_tris):
    p, t, g = ss.read_mesh(CABINETS[box])
    assert (len(p), len(t)) == (full_nodes, full_tris)
    hp, ht, hg = ss.halve(p, t, g)
    assert (len(hp), len(ht)) == (half_nodes, half_tris)
    audit = ss.half_surface_audit(hp, ht, full_area_m2=float(ss.triangle_area(p, t).sum()))
    assert audit["min_quality"] >= 0.44          # prototype recorded 0.44; rechecked 0.4427
    assert audit["area_error_pct"] < 0.001       # prototype recorded < 0.001 %
    assert audit["free_edge_max_abs_x"] == 0.0
    assert audit["non_manifold_edges"] == 0
    assert audit["boundary_node_degree_two"] is True
    assert audit["duplicate_symmetry_nodes"] == 0
    assert audit["signed_volume_m3"] > 0.0
    # the merge-side structural check must accept the real cabinet half
    assert ss.check_half_surface(hp, ht, f"cabinet {box} half")["nodes"] == half_nodes


# --------------------------------------------------------------------------- S5 narrow boxes


def test_narrow_box_definitions_leave_base_boxes_unchanged():
    assert {"12in", "10in", "12in_narrow", "10in_narrow"} <= set(ss.BOXES)
    base_12, narrow_12 = ss.BOXES["12in"], ss.BOXES["12in_narrow"]
    base_10, narrow_10 = ss.BOXES["10in"], ss.BOXES["10in_narrow"]
    assert narrow_12["width_m"] == 0.372 and base_12["width_m"] == 0.42
    assert narrow_10["width_m"] == 0.345 and base_10["width_m"] == 0.42
    for base, narrow in ((base_12, narrow_12), (base_10, narrow_10)):
        assert {k: v for k, v in narrow.items() if k != "width_m"} == \
               {k: v for k, v in base.items() if k != "width_m"}
    # the untouched base geometry, pinned so a later edit cannot drift it
    assert (base_12["wall_m"], base_12["height_m"], base_12["depth_m"], base_12["driver_y_m"]) == \
           (0.018, 0.62, 0.42, 0.14)
    assert (base_10["wall_m"], base_10["height_m"], base_10["depth_m"], base_10["driver_y_m"]) == \
           (0.018, 0.62, 0.42, 0.179)


@requires_local_path(str(NARROW_CABINETS["12in_narrow"]), str(NARROW_CABINETS["10in_narrow"]))
@pytest.mark.parametrize("box, base_box, full_nodes, full_tris, half_nodes, half_tris, width_m", [
    ("12in_narrow", "12in", 8729, 17454, 4542, 8829, 0.372),
    ("10in_narrow", "10in", 8392, 16780, 4232, 8271, 0.345),
])
def test_narrow_cabinet_mesh_path_and_half_audit(box, base_box, full_nodes, full_tris,
                                                 half_nodes, half_tris, width_m):
    path = ss.cabinet_mesh(box)
    assert path == NARROW_CABINETS[box] and path.is_file()
    p, t, g = ss.read_mesh(path)
    assert (len(p), len(t)) == (full_nodes, full_tris)
    assert np.isclose(float(p[:, 0].max() - p[:, 0].min()), width_m, atol=1e-9)
    # the driver and port surfaces are the base box's, unchanged by the width variant
    bp, bt, bg = ss.read_mesh(CABINETS[base_box])
    area, base_area = ss.triangle_area(p, t), ss.triangle_area(bp, bt)
    for tag in (3, 4):
        assert np.isclose(float(area[g == tag].sum()), float(base_area[bg == tag].sum()), rtol=1e-12)
    hp, ht, hg = ss.halve(p, t, g)
    assert (len(hp), len(ht)) == (half_nodes, half_tris)
    audit = ss.half_surface_audit(hp, ht, full_area_m2=float(area.sum()))
    assert audit["min_quality"] >= 0.44
    assert audit["area_error_pct"] < 0.001
    assert audit["free_edge_max_abs_x"] == 0.0
    assert audit["non_manifold_edges"] == 0
    assert audit["boundary_node_degree_two"] is True
    assert audit["duplicate_symmetry_nodes"] == 0
    assert audit["signed_volume_m3"] > 0.0
    assert ss.check_half_surface(hp, ht, f"{box} half")["nodes"] == half_nodes


# --------------------------------------------------------------------------- resolver


@requires_local_path(str(FAV_CASE / "case.json"), str(LEAD_CASE / "case.json"),
                     "runs/20261120T084006Z-screen-fc4e18")
def test_resolver_favorite_pair_and_case_json():
    fav = ss.resolve_case("FAV-001", "12in")
    assert fav.design_hash == "4140768780f0"
    assert fav.box == "12in" and float(fav.cfg.mesh.epw) == 6.0
    assert fav.stored_mesh.is_file()

    pair = ss.resolve_case(("runs/20261120T084006Z-screen-fc4e18", "4140768780f0"), "12in")
    assert pair.design_hash == fav.design_hash and pair.run_name == fav.run_name

    by_case = ss.resolve_case(FAV_CASE / "case.json")          # box inferred from the record
    assert by_case.design_hash == fav.design_hash and by_case.box == "12in"
    assert by_case.case_json == FAV_CASE / "case.json"

    by_dir = ss.resolve_case(FAV_CASE, "12in")
    assert by_dir.design_hash == fav.design_hash

    lead = ss.resolve_case(LEAD_CASE / "case.json", "12in")
    assert lead.design_hash == "04d3561b8b20"
    assert float(lead.cfg.mesh.epw) == 8.0
    assert lead.label == "LEAD-500"
    assert lead.cabinet_mesh == CAMPAIGN / "cabinets" / "12in" / "exterior.msh"


@requires_local_path("runs/20261013T053757Z-screen-7e6e5b")
def test_resolver_accepts_unambiguous_bare_hash():
    # 018ddf39c256 is present in exactly one direct run tree in this checkout (checked by scan)
    resolved = ss.resolve_case("018ddf39c256", "12in")
    assert resolved.design_hash == "018ddf39c256"
    assert resolved.run_name == "20261013T053757Z-screen-7e6e5b"
    with pytest.raises(ss.DesignResolutionError):
        ss.resolve_case("not-a-hash", "12in")
    with pytest.raises(ValueError):
        ss.resolve_case("FAV-001", "11in")


@requires_local_path(str(CAMPAIGN / "cases" / "LEAD-500__12in__pose_x50_y0" / "case.json"))
def test_resolver_carries_a_posed_case_instead_of_forcing_the_flush_build():
    """2026-12-14: the stored pose is now reproducible, not a refusal.

    The historical barrier refused every non-zero ``pose_offset_mm`` because ``build_installed``
    only built the centred flush case.  That was a missing connection, not a physical limit, and a
    resolver refusal is exactly how a legal pose gets silently replaced by the legacy placement.
    The offset must now survive resolution so :func:`speaker_solve.build_installed` can consume it.
    """
    posed = CAMPAIGN / "cases" / "LEAD-500__12in__pose_x50_y0" / "case.json"
    resolved = ss.resolve_case(posed, "12in")
    assert resolved.pose_offset_mm == (50.0, 0.0, 0.0)
    assert resolved.pose_source == "manual_offset"   # provenance carried, never implied
    # The library record omits a model declaration; the resolver reports that rather than
    # inferring a half build from a file name.
    assert resolved.declared_half is None


def test_resolver_refuses_a_malformed_pose_offset(tmp_path):
    record = {"design_hash": "0123456789ab", "box": "12in", "pose_offset_mm": [1.0, "up"]}
    case = tmp_path / "case.json"
    case.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ss.DesignResolutionError, match="pose offset"):
        ss.resolve_case(case, "12in")


def test_resolver_refuses_a_lateral_offset_on_a_half_model(tmp_path):
    """The half model is mirror-symmetric about x = 0; an x offset cannot be reproduced."""
    record = {"design_hash": "0123456789ab", "box": "12in", "half": True,
              "pose_offset_mm": [25.0, 0.0, 0.0]}
    case = tmp_path / "case.json"
    case.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ss.DesignResolutionError, match="mirror"):
        ss.resolve_case(case, "12in")


def test_resolver_refuses_ambiguous_hash(tmp_path):
    from hornlab_search.types import Design
    design = Design(family="OSSE", params={"synthetic": 1.0})
    h = design.hash()
    for run in ("run_a", "run_b"):
        d = tmp_path / run / "designs" / h
        d.mkdir(parents=True)
        (d / "design.json").write_text(
            json.dumps({"design_hash": h, "family": design.family, "params": design.params}),
            encoding="utf-8")
    with pytest.raises(ss.AmbiguousDesignError) as exc:
        ss.resolve_case(h, "12in", runs_root=tmp_path)
    assert "run_a" in str(exc.value) and "run_b" in str(exc.value)


# --------------------------------------------------------------------------- solve interface


def test_solve_installed_defaults_are_the_measured_path():
    sig = inspect.signature(ss.solve_installed)
    assert sig.parameters["backend"].default is None
    assert sig.parameters["manage_worker"].default is True
    assert sig.parameters["gpu_lock_policy"].default == "refuse"
    assert sig.parameters["angle_count"].default == 73
    assert sig.parameters["balloon"].default == 2048
    assert sig.parameters["distance_m"].default == 10.0


def test_tool_imports_the_algorithms():
    from tools.system import two_way_library as lib
    assert lib.merge.__module__ == ss.__name__
    assert lib.read_mesh.__module__ == ss.__name__
    assert lib.mirror_quarter.__module__ == ss.__name__
    assert lib.installed_frequencies is ss.installed_frequencies
    assert lib.frequencies is ss.frequencies


def test_tool_wrapper_forwards_mutable_globals(monkeypatch):
    """Staging scripts mutate LIBRARY/EPW/favorites; the facade must forward them (no mesher)."""
    from tools.system import two_way_library as lib
    captured: dict = {}

    def fake_build(horn_id, box, *, library=None, epw=None, f_max_hz=None, favorites_fn=None):
        captured.update(horn_id=horn_id, box=box, library=library, epw=epw,
                        f_max_hz=f_max_hz, favorites_fn=favorites_fn)
        return Path("fake-case")

    fake_favs = {"H": {"id": "H"}}
    monkeypatch.setattr(lib._speaker_solve, "build", fake_build)
    monkeypatch.setattr(lib, "LIBRARY", Path("X"))
    monkeypatch.setattr(lib, "EPW", 9.5)
    monkeypatch.setattr(lib, "favorites", lambda: fake_favs)
    assert lib.build("H", "12in") == Path("fake-case")
    assert captured["library"] == Path("X")
    assert captured["epw"] == 9.5
    assert captured["favorites_fn"]() is fake_favs


@requires_local_path(str(FAV_CASE / "fields.npz"))
def test_parity_pipeline_identity_on_real_stored_fields():
    """Feed the stored field back through the comparison: an exact self-match passes, no interp."""
    from tools.system import speaker_solve_parity as parity

    stored = dict(np.load(FAV_CASE / "fields.npz"))
    half = {"freqs_hz": stored["freqs_hz"], "angles_deg": stored["angles_deg"],
            "channel_tags": stored["channel_tags"], "pressure": stored["pressure"]}
    result = parity.compare_half_to_stored(half, stored)
    assert result["all_pass"] is True
    assert result["sample_to_sample"] is True and result["interpolated_reference"] is False
    for tag in ("2", "3", "4"):
        for plane in ("h", "v"):
            entry = result["channels"][tag][plane]
            assert entry["on_axis_max_abs_db"] < 1e-9
            assert entry["rms60_max_db"] < 1e-9
            assert entry["beamwidth_max_deg"] < 1e-9


def test_parity_comparison_flags_a_one_db_shift():
    from tools.system import speaker_solve_parity as parity

    angles = np.linspace(-90.0, 90.0, 73)
    s_freqs = np.asarray(ss.frequencies(), float)
    tags = (2, 3, 4)

    def pressure(freqs):
        log_f = np.log(np.asarray(freqs, float) / 1000.0)
        base = (1.0 + 0.1 * log_f) + 1j * (0.5 + 0.02 * log_f)
        pattern = np.cos(np.deg2rad(angles)) ** 2
        p = base[:, None, None, None] * pattern[None, None, None, :]
        return np.broadcast_to(p, (len(freqs), 3, 2, 73)).copy()

    stored = {"freqs_hz": s_freqs, "angles_deg": angles, "channel_tags": np.array(tags),
              "pressure": pressure(s_freqs)}
    half = {"freqs_hz": s_freqs, "angles_deg": angles,
            "channel_tags": np.array(tags), "pressure": pressure(s_freqs)}
    good = parity.compare_half_to_stored(half, stored)
    assert good["all_pass"] is True

    half_shifted = dict(half, pressure=pressure(s_freqs) * 10.0 ** (0.5 / 20.0))
    bad = parity.compare_half_to_stored(half_shifted, stored)
    assert bad["all_pass"] is False
    assert bad["channels"]["2"]["h"]["on_axis_max_abs_db"] > parity.ON_AXIS_MAX_DB

    # A half model on a different grid is REFUSED, never interpolated (fast-phase rule).
    other_freqs = np.asarray(ss.installed_frequencies(), float)
    other = {"freqs_hz": other_freqs, "angles_deg": angles,
             "channel_tags": np.array(tags), "pressure": pressure(other_freqs)}
    with pytest.raises(ValueError, match="refusing to interpolate"):
        parity.compare_half_to_stored(other, stored)


# --------------------------------------------------------------------------- native acceptance


@requires_mesher
@requires_local_path(str(FAV_CASE / "case.json"), str(LEAD_CASE / "case.json"),
                     "runs/20261120T084006Z-screen-fc4e18", "runs/20261210T081511Z-screen-cb8e6f")
@pytest.mark.parametrize("name", sorted(CASES))
def test_full_model_rebuild_reproduces_stored_mesh_sha(name, tmp_path):
    spec = CASES[name]
    case_dir = Path(spec["case_json"]).parent
    resolved = ss.resolve_case(spec["case_json"], spec["box"])
    assert float(resolved.cfg.mesh.epw) == spec["epw"]
    built = ss.build_installed(resolved.design, resolved.cfg, spec["box"], tmp_path / name, half=False,
                               reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                               cabinet_path=resolved.cabinet_mesh, label=resolved.label)
    stored = hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest()
    assert built.info["sha256"] == stored
    assert (built.info["points"], built.info["triangles"]) == spec["full"]


@requires_mesher
@requires_local_path(str(FAV_CASE / "case.json"), "runs/20261120T084006Z-screen-fc4e18")
def test_tool_build_path_still_writes_stored_bytes(tmp_path, monkeypatch):
    """The facade's original ``build`` path (favourites + cached horn + merge) is byte-identical."""
    import shutil

    from tools.system import two_way_library as lib
    root = tmp_path / "library"
    (root / "cabinets" / "12in").mkdir(parents=True)
    shutil.copyfile(LIB / "cabinets" / "12in" / "exterior.msh",
                    root / "cabinets" / "12in" / "exterior.msh")
    monkeypatch.setattr(lib, "LIBRARY", root)
    case = lib.build("FAV-001", "12in")
    stored = hashlib.sha256((FAV_CASE / "mesh.msh").read_bytes()).hexdigest()
    assert hashlib.sha256((case / "mesh.msh").read_bytes()).hexdigest() == stored
    record = json.loads((case / "case.json").read_text(encoding="utf-8"))
    assert record["design_hash"] == "4140768780f0"
    assert (record["mesh"]["points"], record["mesh"]["triangles"]) == (16214, 32420)


@requires_mesher
@requires_local_path(str(LEAD_CASE / "case.json"), "runs/20261210T081511Z-screen-cb8e6f")
def test_tool_epw8_staging_flow_matches_stored_leader(tmp_path, monkeypatch):
    """installed_campaign.py's exact flow: mutate LIBRARY, EPW=8 for the horn, monkeypatch favorites."""
    import shutil

    from tools.system import two_way_library as lib
    root = tmp_path / "library"
    (root / "cabinets" / "12in").mkdir(parents=True)
    shutil.copyfile(LIB / "cabinets" / "12in" / "exterior.msh",
                    root / "cabinets" / "12in" / "exterior.msh")
    monkeypatch.setattr(lib, "LIBRARY", root)
    entry = {"id": "LEAD-500", "title": "LEAD-500 staging probe", "design_hash": "04d3561b8b20",
             "runs": {"screen": {"run_dir": "runs/20261210T081511Z-screen-cb8e6f"}}}
    monkeypatch.setattr(lib, "favorites", lambda: {"LEAD-500": entry})
    cabinet_epw = lib.EPW
    lib.EPW = 8.0
    lib.horn_mesh(entry)             # horn refined at EPW 8, exactly as the staging script does
    lib.EPW = cabinet_epw            # restore the cabinet policy before build
    case = lib.build("LEAD-500", "12in")
    stored = hashlib.sha256((LEAD_CASE / "mesh.msh").read_bytes()).hexdigest()
    assert hashlib.sha256((case / "mesh.msh").read_bytes()).hexdigest() == stored
    record = json.loads((case / "case.json").read_text(encoding="utf-8"))
    assert record["design_hash"] == "04d3561b8b20"
    assert (record["mesh"]["points"], record["mesh"]["triangles"]) == (15770, 31532)


@requires_mesher
@requires_local_path(str(FAV_CASE / "case.json"), str(NARROW_CABINETS["12in_narrow"]))
def test_build_installed_on_narrow_box_mesh_only(tmp_path):
    resolved = ss.resolve_case(FAV_CASE / "case.json", "12in")
    out = tmp_path / "narrow"
    built = ss.build_installed(resolved.design, resolved.cfg, "12in_narrow", out, half=True,
                               reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                               label=resolved.label)
    assert (built.info["points"], built.info["triangles"]) == (8078, 15735)
    assert built.n_points == 8078
    assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)
    assert built.record["box_parameters"]["width_m"] == 0.372
    audit = built.info["cabinet_audit"]
    assert audit["free_edges"] == 253 and audit["free_edge_max_abs_x"] == 0.0
    assert audit["non_manifold_edges"] == 0 and audit["area_error_pct"] < 0.001
    assert not (out / "fields.npz").exists()          # mesh only: no solve was called


@requires_mesher
@requires_local_path(str(FAV_CASE / "case.json"), str(LEAD_CASE / "case.json"),
                     "runs/20261120T084006Z-screen-fc4e18", "runs/20261210T081511Z-screen-cb8e6f")
def test_half_model_counts_flags_and_both_boxes(tmp_path):
    fav = ss.resolve_case(FAV_CASE / "case.json", "12in")
    for box in ("12in", "10in"):
        built = ss.build_installed(fav.design, fav.cfg, box, tmp_path / f"fav_{box}", half=True,
                                   reference_mesh=fav.stored_mesh, expected_hash=fav.design_hash,
                                   label=fav.label)
        assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)
        if box == "12in":
            assert (built.info["points"], built.info["triangles"]) == CASES["FAV-001__12in"]["half"]
        else:
            # same horn, 24 more nodes in the 10in cabinet half
            assert (built.info["points"], built.info["triangles"]) == (8269, 16174)
        audit = built.info["cabinet_audit"]
        assert audit["free_edge_max_abs_x"] == 0.0
        assert audit["non_manifold_edges"] == 0
        assert audit["boundary_node_degree_two"] is True
        assert audit["area_error_pct"] < 0.001
    lead = ss.resolve_case(LEAD_CASE / "case.json", "12in")
    built = ss.build_installed(lead.design, lead.cfg, "12in", tmp_path / "lead", half=True,
                               reference_mesh=lead.stored_mesh, expected_hash=lead.design_hash,
                               cabinet_path=lead.cabinet_mesh, label=lead.label)
    assert (built.info["points"], built.info["triangles"]) == CASES["LEAD-500__12in"]["half"]
    assert (built.quadrants, built.symmetry_plane) == ("14", "yz")

#: One stored design per horn TYPE (the config's ``generator.type``), not per ``design.family``.
OTHER_HORN_TYPES = {
    "fav008_roll_v2": ("20261203T023110Z-screen-a1df06", "fbb195faa5db"),
    "osse_rollback": ("20261028T150022Z-screen-c19113", "f1a8dc5f6762"),
}


@requires_mesher
@requires_local_path(
    "runs/20261203T023110Z-screen-a1df06/config.yaml",
    "runs/20261028T150022Z-screen-c19113/config.yaml",
)
def test_installed_engine_accepts_horn_types_other_than_v2p(tmp_path):
    """Owner item 5 (2026-12-12): the engine is not sculpted_rosse_dir_v2p-only."""
    from hornlab_search.config import load_config
    from hornlab_search.system.horn_full_domain import discover_asset

    rows = {}
    for horn_type, (run_name, design_hash) in OTHER_HORN_TYPES.items():
        asset = discover_asset(Path("runs"), run_name, design_hash)
        cfg = load_config(asset.config_path)
        built = ss.build_installed(asset.design, cfg, "12in", tmp_path / horn_type, half=True,
                                   label=f"{horn_type} {design_hash}")
        assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)
        assert built.info["points"] > 1000
        audit = built.info["cabinet_audit"]
        assert audit["free_edge_max_abs_x"] == 0.0
        assert audit["non_manifold_edges"] == 0
        assert not (tmp_path / horn_type / "fields.npz").exists()      # mesh only, no solve
        rows[horn_type] = int(built.info["points"])
    # Both types build; they are different geometry, so the unknown counts must differ.
    assert len(set(rows.values())) == len(rows)


# ------------------------------------------------------- declared row span (R4 signed-y half)
#
# One declaration, read once by ``speaker_solve.declared_row_span``, decides which reduced model
# the installed builder asks the mesher for.  A quarter keeps the historical route byte for byte;
# a declared ``row_span: half`` is the generator's own x >= 0 signed-y half and must be taken
# directly (no y mirror) and expanded in x only.  Every test below is CPU-only: the mesher call is
# replaced, so nothing here touches gmsh, the GPU or a stored run.

from types import SimpleNamespace as _NS          # noqa: E402  (local to this section)

#: A minimal resolved-config stand-in: the installed build reads only ``raw`` (the generator
#: declaration) and ``mesh.epw``; ``mesh_spec`` is replaced, so no brief/target is needed.
def _cfg_with_generator(generator, *, mesh_epw: float = 6.0):
    raw = {} if generator is None else {"generator": generator}
    return _NS(raw=raw, mesh=_NS(epw=mesh_epw))


def _box_shell(lo, hi, omit=("x0", "y0")):
    """Box surface with the named symmetry faces REMOVED: a reduced horn shell, all tags 2.

    A closed box whose face lies on the symmetry plane is not a reduced model (the mirror would
    stack that face onto itself).  A real quarter/half horn shell is open at its symmetry planes,
    so the synthetic one is too: ``omit=("x0",)`` is a half shell (x >= 0), ``("x0", "y0")`` a
    quarter shell.  Every free edge then lies on a symmetry plane, as ``check_half_surface``
    requires.
    """
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    faces = {"z0": [[0, 2, 1], [0, 3, 2]],
             "z1": [[4, 5, 6], [4, 6, 7]],
             "y0": [[0, 1, 5], [0, 5, 4]],
             "y1": [[3, 7, 6], [3, 6, 2]],
             "x0": [[0, 4, 7], [0, 7, 3]],
             "x1": [[1, 2, 6], [1, 6, 5]]}
    tris = [tri for name, block in faces.items() if name not in omit for tri in block]
    t = np.array(tris, int)
    return v, t, np.full(len(t), 2, int)


def _capture_build(monkeypatch, surface):
    """Replace ``mesh_spec`` + ``build_mesh``: record the MeshSpec and write ``surface``.

    Returns the capture dict: ``spec`` is the MeshSpec the builder asked for (so ``quadrants`` is
    observable without a mesher), ``out_dir`` is where the synthetic mesh landed.
    """
    from hornlab_search import config as config_mod
    from hornlab_search.types import MeshSpec

    captured: dict = {}

    def fake_spec(mode, cfg):
        captured["mode"] = mode
        return MeshSpec(epw=6.0, f_max_hz=4000.0, quadrants="1", max_triangles=10 ** 6)

    def fake_build(design, spec, cfg, out_dir, mode="screen"):
        captured["spec"] = spec
        captured["out_dir"] = Path(out_dir)
        path = Path(out_dir) / "mesh.msh"
        ss.write_mesh(path, *surface)
        return _NS(path=path, n_triangles=len(surface[1]), quadrants=spec.quadrants)

    monkeypatch.setattr(config_mod, "mesh_spec", fake_spec)
    monkeypatch.setattr("hornlab_search.mesh.build.build_mesh", fake_build)
    return captured


def _synthetic_design():
    from hornlab_search.types import Design
    return Design(family="FREEFORM", params={"synthetic_half_span": 1.0})


def _synthetic_cabinet(tmp_path):
    """A closed cube as the cabinet surface: wall 2, driver 3, port 4 (``halve`` reads it)."""
    path = tmp_path / "cabinet.msh"
    p, t, _ = _box_shell((-0.2, -0.2, -0.2), (0.2, 0.2, 0.2), omit=())
    # driver/port on the z faces: those survive ``halve``'s x = 0 cut (the x faces do not)
    tags = np.array([3, 3, 4, 4] + [2] * 8, int)
    ss.write_mesh(path, p, t, tags)
    return path


#: The signed-y half a declared ``row_span: half`` generator emits: x >= 0, y from -0.05 to +0.15
#: (NOT symmetric about 0, so any y mirror is visible in the numbers), z from 0 to 0.12.
SIGNED_HALF = ((0.0, -0.05, 0.0), (0.2, 0.15, 0.12))


def _signed_half_shell():
    return _box_shell(*SIGNED_HALF, omit=("x0",))


def _quarter_shell():
    """The x >= 0, y >= 0 quarter of the same shell family."""
    return _box_shell((0.0, 0.0, 0.0), (0.2, 0.15, 0.12), omit=("x0", "y0"))


def test_declared_row_span_reads_the_declaration_and_defaults_to_quarter():
    """Absent means the historical quarter; both declaration spellings are accepted."""
    assert ss.declared_row_span(_cfg_with_generator(None)) == "quarter"
    assert ss.declared_row_span(_NS(raw={}, mesh=_NS(epw=6.0))) == "quarter"
    assert ss.declared_row_span(
        _cfg_with_generator({"name": "grid", "rows": {"type": "salmon_elliptical"}})) == "quarter"
    assert ss.declared_row_span(_cfg_with_generator({"span": "quarter"})) == "quarter"
    assert ss.declared_row_span(_cfg_with_generator({"span": "half"})) == "half"
    assert ss.declared_row_span(_cfg_with_generator({"rows": {"row_span": "half"}})) == "half"
    assert ss.declared_row_span(_cfg_with_generator({"row_span": "half"})) == "half"
    assert ss.declared_row_span(_cfg_with_generator({"rows": {"row_span": " half "}})) == "half"
    # no ``raw`` generator block: the resolved ``cfg.generator`` block is the same declaration
    assert ss.declared_row_span(_NS(raw={}, generator={"span": "half"},
                                    mesh=_NS(epw=6.0))) == "half"


@pytest.mark.parametrize("generator, match", [
    ({"rows": {"row_span": "quarterr"}}, "unknown row_span"),
    ({"span": "sideways"}, "unknown row_span"),
    ({"span": "full"}, "full ring"),
    ({"rows": {"row_span": "half_xz"}}, "upper half"),
    ({"span": "half", "rows": {"row_span": "quarter"}}, "conflicting row spans"),
    ({"rows": "half"}, "generator.rows must be a mapping"),
])
def test_malformed_row_span_declaration_is_refused(generator, match):
    with pytest.raises(ss.DesignResolutionError, match=match):
        ss.declared_row_span(_cfg_with_generator(generator))


def test_declared_half_span_selects_quadrants_14_and_quarter_stays_1(monkeypatch, tmp_path):
    """``grid_build`` refuses a half grid meshed as a quarter, so the quadrants must follow it."""
    captured = _capture_build(monkeypatch, _signed_half_shell())
    design = _synthetic_design()
    cases = [
        (None, "1"),
        ({"rows": {"type": "x"}, "span": "quarter"}, "1"),
        ({"rows": {"type": "x", "row_span": "half"}}, "14"),
        ({"rows": {"type": "x"}, "span": "half"}, "14"),
    ]
    for generator, expected in cases:
        captured.clear()
        ss._build_horn_quarter(design, _cfg_with_generator(generator), tmp_path / "q", 7.5, 3000.0)
        assert captured["spec"].quadrants == expected
        assert (captured["spec"].epw, captured["spec"].f_max_hz) == (7.5, 3000.0)
        assert captured["mode"] == "screen"
        assert captured["out_dir"] == tmp_path / "q" / "quarter"


def test_build_installed_takes_the_declared_half_directly_without_a_y_mirror(monkeypatch, tmp_path):
    """A signed-y half is taken as built: no ``mirror_y``, tags/shell unchanged, x >= 0 only."""
    horn = _signed_half_shell()
    captured = _capture_build(monkeypatch, horn)
    cabinet = _synthetic_cabinet(tmp_path)
    built = ss.build_installed(_synthetic_design(), _cfg_with_generator({"span": "half"}),
                               "12in", tmp_path / "case", half=True,
                               cabinet_path=cabinet, label="synthetic signed-y half")
    assert captured["spec"].quadrants == "14"
    assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)

    points, tris, tags = ss.read_mesh(built.mesh_path)
    top = ss.BOXES["12in"]["height_m"] / 2.0
    shift = np.array([0.0, top + ss.GAP_M - (-0.05), -0.12])
    horn_pts = points[np.unique(tris[tags == ss.THROAT])]
    # the horn is the built half, moved by the nominal flush shift and NOTHING else
    assert np.allclose(np.sort(horn_pts, axis=0), np.sort(horn[0] + shift, axis=0), atol=1e-6)
    assert np.all(horn_pts[:, 0] >= 0.0)
    assert horn_pts[:, 1].min() == pytest.approx(top + ss.GAP_M)
    # a y mirror would have swapped the signed extrema (0.05/0.15 -> 0.15/0.05)
    assert np.isclose(horn_pts[:, 1].max() - horn_pts[:, 1].min(), 0.20)
    assert (tags == ss.THROAT).sum() == len(horn[1])       # 10, not 20: no mirrored copy
    assert set(np.unique(tags).tolist()) == {1, ss.THROAT, ss.CONE, ss.PORT}
    audit = built.info["merged_audit"]
    assert audit["free_edge_max_abs_x"] == 0.0
    assert audit["non_manifold_edges"] == 0
    assert audit["boundary_node_degree_two"] is True
    # signed-y metadata; the centred envelope label keeps its own meaning
    assert built.record["row_span"] == "half"
    assert built.record["bbox_signed_m"]["y"] == pytest.approx([-0.05, 0.15])
    assert built.record["span_y_mm"] == pytest.approx(200.0)
    assert built.record["mesh"]["bbox_m"] == pytest.approx(
        [*points.min(0).round(5).tolist(), *points.max(0).round(5).tolist()])


def test_declared_half_full_expansion_mirrors_x_only(monkeypatch, tmp_path):
    horn = _signed_half_shell()
    captured = _capture_build(monkeypatch, horn)
    design = _synthetic_design()

    half = ss._horn_full_from_design(design, _cfg_with_generator({"span": "half"}),
                                     tmp_path / "half", 6.0, 4000.0)
    assert captured["spec"].quadrants == "14"
    hp, ht, hg = ss.read_mesh(half)
    assert (hp[:, 0].min(), hp[:, 0].max()) == pytest.approx((-0.2, 0.2))   # x reflected
    assert (hp[:, 1].min(), hp[:, 1].max()) == pytest.approx((-0.05, 0.15))  # y untouched
    assert (len(ht), len(hg)) == (20, 20)

    # the quarter design keeps the historical two-axis expansion
    quarter_surface = _quarter_shell()
    captured = _capture_build(monkeypatch, quarter_surface)
    quarter = ss._horn_full_from_design(design, _cfg_with_generator(None),
                                        tmp_path / "quarter", 6.0, 4000.0)
    assert captured["spec"].quadrants == "1"
    qp, qt, qg = ss.read_mesh(quarter)
    assert (qp[:, 0].min(), qp[:, 0].max()) == pytest.approx((-0.2, 0.2))
    assert (qp[:, 1].min(), qp[:, 1].max()) == pytest.approx((-0.15, 0.15))
    assert (len(qt), len(qg)) == (32, 32)


def test_quarter_route_is_unchanged(monkeypatch, tmp_path):
    """No declaration: quadrants "1", ``mirror_y`` in the half build, no new record keys."""
    quarter_surface = _quarter_shell()
    captured = _capture_build(monkeypatch, quarter_surface)
    cabinet = _synthetic_cabinet(tmp_path)
    built = ss.build_installed(_synthetic_design(), _cfg_with_generator(None), "12in",
                               tmp_path / "case", half=True, cabinet_path=cabinet)
    assert captured["spec"].quadrants == "1"
    points, tris, tags = ss.read_mesh(built.mesh_path)
    top = ss.BOXES["12in"]["height_m"] / 2.0
    expected_pts = ss.mirror_y(*quarter_surface)[0]
    shift = np.array([0.0, top + ss.GAP_M - expected_pts[:, 1].min(), -0.12])
    expected = expected_pts + shift
    horn_pts = points[np.unique(tris[tags == ss.THROAT])]
    assert np.allclose(np.sort(horn_pts, axis=0), np.sort(expected, axis=0), atol=1e-6)
    assert (tags == ss.THROAT).sum() == 16                   # the historical 2x copy (mirror_y)
    for key in ("row_span", "bbox_signed_m", "span_y_mm"):
        assert key not in built.record
    assert set(built.record) == {
        "schema", "horn", "design_hash", "title", "box", "box_parameters",
        "horn_translation_m", "horn_translation_nominal_m", "pose_offset_mm", "pose_source",
        "frame_origin_m", "frame_origin_policy", "cone_center_m", "port_center_m", "mesh",
        "f_max_hz", "elements_per_wavelength", "cabinet_mesh_path", "cabinet_mesh_sha256",
        "cabinet_epw", "cabinet_snap_m", "half", "quadrants", "symmetry_plane", "status",
        "cabinet_audit"}


def test_quarter_domain_refusal_still_rejects_a_signed_y_quarter_build(monkeypatch, tmp_path):
    """The quarter model's x >= 0, y >= 0 domain check is untouched by the half route."""
    _capture_build(monkeypatch, _signed_half_shell())
    cabinet = _synthetic_cabinet(tmp_path)
    with pytest.raises(ValueError, match="x >= 0, y >= 0 fundamental domain"):
        ss.build_installed(_synthetic_design(), _cfg_with_generator(None), "12in",
                           tmp_path / "case", half=True, cabinet_path=cabinet)


def test_unknown_row_span_is_refused_before_a_build(monkeypatch, tmp_path):
    _capture_build(monkeypatch, _signed_half_shell())
    cabinet = _synthetic_cabinet(tmp_path)
    cfg = _cfg_with_generator({"rows": {"row_span": "halfish"}})
    with pytest.raises(ss.DesignResolutionError, match="unknown row_span 'halfish'"):
        ss._build_horn_quarter(_synthetic_design(), cfg, tmp_path / "q", 6.0, 4000.0)
    with pytest.raises(ss.DesignResolutionError, match="unknown row_span 'halfish'"):
        ss.build_installed(_synthetic_design(), cfg, "12in", tmp_path / "case", half=True,
                           cabinet_path=cabinet)


def test_library_full_model_route_refuses_a_declared_half_span(monkeypatch, tmp_path):
    """The library case is the stored FULL model of a QUARTER mesh; a half must not be squeezed
    through it (``mirror_quarter`` would duplicate the signed-y surface and cache it)."""
    import hornlab_search.system.horn_full_domain as hfd
    from hornlab_search import config as config_mod

    monkeypatch.setattr(config_mod, "load_config",
                        lambda path: _cfg_with_generator({"span": "half"}))
    monkeypatch.setattr(hfd, "discover_asset", lambda root, run, h: _NS(
        design=_synthetic_design(), config_path=tmp_path / "config.yaml",
        mesh_path=tmp_path / "stored.msh"))
    fav = {"id": "SYN", "design_hash": "0123456789ab",
           "runs": {"screen": {"run_dir": "runs/20260101T000000Z-screen-000000"}}}
    with pytest.raises(ss.DesignResolutionError, match="build_installed"):
        ss.horn_mesh(fav, library=tmp_path / "lib")


def test_pose_points_follow_the_declared_span(monkeypatch, tmp_path):
    """A verified pose is resolved against the full surface the build's span implies."""
    _capture_build(monkeypatch, _signed_half_shell())
    pts = ss._pose_points(_synthetic_design(), _cfg_with_generator({"span": "half"}),
                          tmp_path / "case", 6.0, 4000.0, reference_mesh=None)
    assert (pts[:, 0].min(), pts[:, 0].max()) == pytest.approx((-0.2, 0.2))
    assert (pts[:, 1].min(), pts[:, 1].max()) == pytest.approx((-0.05, 0.15))

    _capture_build(monkeypatch, _quarter_shell())
    pts = ss._pose_points(_synthetic_design(), _cfg_with_generator(None),
                          tmp_path / "case_q", 6.0, 4000.0, reference_mesh=None)
    assert (pts[:, 1].min(), pts[:, 1].max()) == pytest.approx((-0.15, 0.15))


def test_neutral_quarter_and_half_place_the_horn_identically(monkeypatch, tmp_path):
    """Neutral D = 0 oracle: the y-symmetric horn is placed at the same seat either way."""
    quarter_surface = _box_shell((0.0, 0.0, 0.0), (0.2, 0.12, 0.12), omit=("x0", "y0"))
    half_surface = ss.mirror_y(*quarter_surface)
    cabinet = _synthetic_cabinet(tmp_path)
    design = _synthetic_design()

    _capture_build(monkeypatch, quarter_surface)
    quarter = ss.build_installed(design, _cfg_with_generator(None), "12in",
                                 tmp_path / "q_case", half=True, cabinet_path=cabinet)
    _capture_build(monkeypatch, half_surface)
    half = ss.build_installed(design, _cfg_with_generator({"span": "half"}), "12in",
                              tmp_path / "h_case", half=True, cabinet_path=cabinet)

    assert quarter.record["horn_translation_nominal_m"] == pytest.approx(
        half.record["horn_translation_nominal_m"])
    assert quarter.record["horn_translation_m"] == pytest.approx(half.record["horn_translation_m"])
    assert quarter.record["frame_origin_m"] == pytest.approx(half.record["frame_origin_m"])
    assert quarter.info["bbox_m"] == pytest.approx(half.info["bbox_m"])
    assert (quarter.info["points"], quarter.info["triangles"]) == (
        half.info["points"], half.info["triangles"])
    qp, _, qt_tags = ss.read_mesh(quarter.mesh_path)
    hp, _, ht_tags = ss.read_mesh(half.mesh_path)
    assert np.allclose(np.sort(qp, axis=0), np.sort(hp, axis=0))
    assert np.array_equal(qt_tags, ht_tags)
    # the neutral half's signed metadata agrees with the centred envelope (no hidden reduction)
    assert half.record["span_y_mm"] == pytest.approx(240.0)
    assert half.record["bbox_signed_m"]["y"] == pytest.approx([-0.12, 0.12])


# ------------------------------------------------- explicit geometry (stored point-grid arrays)
#
# A research geometry stored as point-grid ARRAYS (the E1_D80 half surface) must build the
# installed case from those arrays: rebuilding from the design recipe would silently regenerate
# the recipe's neutral surface.  The arrays' canonical content digest is the identity binding.
# CPU-only: ``grid_build.build_grid_mesh`` is replaced, so nothing here meshes.

from hornlab_search.mesh import grid_build as _grid_build          # noqa: E402


def _explicit_half_grid():
    """A (n_phi, n_s + 1, 3) MILLIMETRE point grid shaped like a rows-generator half model."""
    phi = np.linspace(-90.0, 90.0, 5)          # x >= 0, signed y (phi -90..+90 deg)
    s = np.linspace(0.0, 1.0, 3)               # 3 axial rows = 2 cells
    inner = np.zeros((phi.size, s.size, 3))
    for i, p in enumerate(phi):
        for j, t in enumerate(s):
            inner[i, j] = (70.0 + 30.0 * t,
                           (20.0 + 40.0 * t) * np.sin(np.radians(p)),
                           120.0 * t)
    return inner


def _explicit_meta():
    """The point-grid meta a rows generator emits for a signed-y half."""
    return {"row_span": "half", "span": "half", "half_model": True, "quarter": False,
            "symmetry_plane": "yz", "source_auto_angle_deg": 22.5}


def _explicit_geometry(inner=None, *, kind="e1_d80_half", wall=3.0, meta=None, outer=None):
    grid = _explicit_half_grid() if inner is None else np.asarray(inner, float)
    geometry = {"inner_points": grid, "meta": dict(_explicit_meta() if meta is None else meta),
                "wall_thickness_mm": float(wall), "kind": kind,
                "sha256": ss.explicit_geometry_digest(grid)}
    if outer is not None:
        geometry["outer_points"] = np.asarray(outer, float)
    return geometry


def _recipe_mesher_bomb(*_a, **_k):
    raise AssertionError("the recipe mesher route must not run for an explicit geometry")


def _capture_grid_build(monkeypatch, surface):
    """Replace ``mesh_spec`` + ``grid_build.build_grid_mesh``: record the request, write ``surface``.

    ``build_mesh`` (the recipe route) is replaced by a bomb, so a build that fell back to the
    recipe mesher fails loudly instead of quietly regenerating a neutral surface.
    """
    from hornlab_search import config as config_mod
    from hornlab_search.types import MeshSpec

    captured: dict = {}

    def fake_spec(mode, cfg):
        captured["spec_mode_arg"] = mode
        return MeshSpec(epw=6.0, f_max_hz=4000.0, quadrants="1", max_triangles=10 ** 6)

    def fake_grid(grid, mesh, out_path, cfg, *, mode=None, mounting=None):
        captured["grid"] = grid
        captured["spec"] = mesh
        captured["out_path"] = Path(out_path)
        captured["mode"] = mode
        captured["mounting"] = mounting
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        ss.write_mesh(Path(out_path), *surface)
        return _NS(path=Path(out_path), n_triangles=len(surface[1]), quadrants=mesh.quadrants)

    monkeypatch.setattr(config_mod, "mesh_spec", fake_spec)
    monkeypatch.setattr(_grid_build, "build_grid_mesh", fake_grid)
    monkeypatch.setattr("hornlab_search.mesh.build.build_mesh", _recipe_mesher_bomb)
    return captured


def test_explicit_geometry_builds_from_the_arrays_and_binds_the_recomputed_digest(monkeypatch,
                                                                                 tmp_path):
    """The supplied arrays reach ``grid_build`` untouched; the recipe mesher is never called."""
    explicit = _explicit_geometry()
    captured = _capture_grid_build(monkeypatch, _signed_half_shell())
    cabinet = _synthetic_cabinet(tmp_path)
    built = ss.build_installed(_synthetic_design(), _cfg_with_generator({"span": "half"}),
                               "12in", tmp_path / "case", half=True, cabinet_path=cabinet,
                               explicit_geometry=explicit, label="synthetic explicit half")

    assert np.array_equal(captured["grid"]["inner_points"], explicit["inner_points"])
    assert captured["grid"]["meta"]["row_span"] == "half"
    assert captured["grid"]["wall_thickness_mm"] == pytest.approx(3.0)
    assert "outer_points" not in captured["grid"]          # derived by grid_build, not invented
    assert (captured["spec"].quadrants, captured["spec"].epw, captured["spec"].f_max_hz) == (
        "14", 6.0, 4000.0)
    assert captured["mode"] == "screen"
    assert captured["out_path"] == tmp_path / "case" / "quarter" / "mesh.msh"

    # record binding: the recomputed digest, the caller's kind and the array shape
    assert built.record["explicit_geometry"] == {
        "sha256": ss.explicit_geometry_digest(explicit["inner_points"]),
        "kind": "e1_d80_half", "shape": [5, 3, 3], "row_span": "half",
        "declared_span": "half"}

    # the half surface is taken DIRECTLY: one copy of the signed-y shell, no mirror_y
    points, tris, tags = ss.read_mesh(built.mesh_path)
    assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)
    assert (tags == ss.THROAT).sum() == len(_signed_half_shell()[1])
    horn_pts = points[np.unique(tris[tags == ss.THROAT])]
    assert np.all(horn_pts[:, 0] >= 0.0)
    top = ss.BOXES["12in"]["height_m"] / 2.0
    shift_y = top + ss.GAP_M - (-0.05)                    # the nominal flush seat
    assert (horn_pts[:, 1].min(), horn_pts[:, 1].max()) == pytest.approx(
        (-0.05 + shift_y, 0.15 + shift_y))
    assert built.record["span_y_mm"] == pytest.approx(200.0)


def test_explicit_geometry_sha_mismatch_refuses_before_any_mesher_call(monkeypatch, tmp_path):
    explicit = _explicit_geometry()
    explicit["sha256"] = "0" * 64
    captured = _capture_grid_build(monkeypatch, _signed_half_shell())
    with pytest.raises(ss.DesignResolutionError, match="not the sha256 of the supplied"):
        ss.build_installed(_synthetic_design(), _cfg_with_generator({"span": "half"}), "12in",
                           tmp_path / "case", half=True,
                           cabinet_path=_synthetic_cabinet(tmp_path),
                           explicit_geometry=explicit)
    assert captured == {}                                  # no grid build, no cabinet read
    assert not (tmp_path / "case").exists()


def test_explicit_geometry_requires_its_claimed_digest_and_shape():
    explicit = _explicit_geometry()
    del explicit["sha256"]
    with pytest.raises(ss.DesignResolutionError, match="missing"):
        ss.normalise_explicit_geometry(explicit)
    assert ss.normalise_explicit_geometry(_explicit_geometry())["shape"] == [5, 3, 3]
    with pytest.raises(ss.DesignResolutionError, match=r"n_phi, n_s \+ 1, 3"):
        ss.explicit_geometry_digest(np.zeros((5, 3, 2)))


@pytest.mark.parametrize("generator, declared, arrays_span, quadrants", [
    # The X04 E1_D80 case: the stored arrays are the signed-y HALF under a quarter-declared
    # recipe.  The arrays govern the mesh; the recipe declaration is recorded beside them.
    ({"span": "quarter"}, "quarter", "half", "14"),
    (None, "quarter", "half", "14"),
    ({"span": "half"}, "half", "quarter", "1"),
])
def test_the_explicit_span_governs_quadrants_and_the_recipe_declaration_is_recorded(
        monkeypatch, tmp_path, generator, declared, arrays_span, quadrants):
    meta = dict(_explicit_meta())
    surface = _signed_half_shell()
    if arrays_span == "quarter":
        meta.update({"row_span": "quarter", "span": "quarter", "half_model": False})
        surface = _quarter_shell()
    explicit = _explicit_geometry(meta=meta)
    captured = _capture_grid_build(monkeypatch, surface)
    built = ss.build_installed(_synthetic_design(), _cfg_with_generator(generator), "12in",
                               tmp_path / "case", half=True,
                               cabinet_path=_synthetic_cabinet(tmp_path),
                               explicit_geometry=explicit)
    # quadrants come from the ARRAYS (never from the recipe declaration)
    assert captured["spec"].quadrants == quadrants
    assert captured["grid"]["meta"]["row_span"] == arrays_span
    binding = built.record["explicit_geometry"]
    assert binding["row_span"] == arrays_span
    assert binding["declared_span"] == declared
    # the installed model is still the left-right half, and its solver flag follows it
    assert (built.quadrants, built.symmetry_plane, built.half) == ("14", "yz", True)
    if arrays_span == "half":
        assert built.record["row_span"] == "half"
        assert built.record["span_y_mm"] == pytest.approx(200.0)


def test_explicit_geometry_meta_must_be_internally_consistent():
    meta = dict(_explicit_meta(), row_span="quarter")      # half_model still True
    with pytest.raises(ss.DesignResolutionError, match="half_model=True"):
        ss.normalise_explicit_geometry(_explicit_geometry(meta=meta))
    with pytest.raises(ss.DesignResolutionError, match="wall_thickness_mm must be positive"):
        ss.normalise_explicit_geometry(_explicit_geometry(wall=0.0))
    with pytest.raises(ss.DesignResolutionError, match="row span 'full'"):
        ss.normalise_explicit_geometry(
            _explicit_geometry(meta=dict(_explicit_meta(), row_span="full", span="full")))
    # the recipe declaration is a recorded token, never a free string
    with pytest.raises(ss.DesignResolutionError, match="declared row span 'sideways'"):
        ss.normalise_explicit_geometry(_explicit_geometry(), declared_span="sideways")


def test_explicit_geometry_digest_is_canonical_over_the_inner_bytes():
    inner = _explicit_half_grid()
    digest = ss.explicit_geometry_digest(inner)
    assert digest == hashlib.sha256(
        np.ascontiguousarray(inner, dtype="<f8").tobytes()).hexdigest()
    # the same numbers hash the same however they are packed or typed
    assert ss.explicit_geometry_digest(inner.tolist()) == digest
    assert ss.explicit_geometry_digest(np.asfortranarray(inner)) == digest
    f32 = inner.astype(np.float32)
    assert ss.explicit_geometry_digest(np.asfortranarray(f32)) == ss.explicit_geometry_digest(f32)
    moved = inner.copy()
    moved[0, 0, 0] += 1e-6
    assert ss.explicit_geometry_digest(moved) != digest


def test_explicit_pose_points_expand_the_supplied_half_in_x_only(monkeypatch, tmp_path):
    """A verified pose is resolved against the EXPLICIT full surface, same branch as the recipe."""
    explicit = _explicit_geometry()
    captured = _capture_grid_build(monkeypatch, _signed_half_shell())
    pts = ss._pose_points(_synthetic_design(), _cfg_with_generator({"span": "half"}),
                          tmp_path / "case", 6.0, 4000.0, reference_mesh=None,
                          explicit_geometry=explicit)
    assert np.array_equal(captured["grid"]["inner_points"], explicit["inner_points"])
    assert (pts[:, 0].min(), pts[:, 0].max()) == pytest.approx((-0.2, 0.2))    # x reflected
    assert (pts[:, 1].min(), pts[:, 1].max()) == pytest.approx((-0.05, 0.15))  # y untouched


def test_explicit_full_expansion_reuses_the_declared_span_branch(monkeypatch, tmp_path):
    _capture_grid_build(monkeypatch, _signed_half_shell())
    full = ss._horn_full_from_design(_synthetic_design(), _cfg_with_generator({"span": "half"}),
                                    tmp_path / "explicit", 6.0, 4000.0,
                                    explicit_geometry=_explicit_geometry())
    expected = ss._expand_horn_full(*_signed_half_shell(), "half")
    ep, et, _ = ss.read_mesh(full)
    assert np.allclose(np.sort(ep, axis=0), np.sort(expected[0], axis=0))
    assert np.array_equal(et, expected[1])
    assert (ep[:, 1].min(), ep[:, 1].max()) == pytest.approx((-0.05, 0.15))
