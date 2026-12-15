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
