"""G2 mesh component identities + the complex angular payload (data_hw).

Two additive capabilities of the read-only GUI data layer:

* ``hw_mesh`` now publishes the mesh file's own dimension-2 physical groups by NAME with a
  per-triangle ``role_tris`` map, correct triangle offsets for the concatenated box
  ``exterior.msh`` files, and an explicit ``groups_accurate: false`` when a part was decimated.
* ``_basis_payload`` (via ``hw_basis``) publishes the complex ratio to the reference-angle
  sample on polar domains (``rel_phase_deg`` / ``complex_rel_re`` / ``complex_rel_im``).

Real ``meshio`` files are written into a throwaway store (test wiring only, not a mesher); the
polar case is the committed BL headless fixture the other GUI tests already use.  No solver, no
GPU, no Boundary Lab import.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw as HW  # noqa: E402
from hornlab_search.gui.data import clean  # noqa: E402
from hornlab_search.system import provenance  # noqa: E402

FIXTURE_RUN = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"

#: The same 8-point cube / 12-triangle topology ``test_clearance.write_cube`` writes.
CUBE_POINTS = np.array([[-0.16, -0.25, -0.36], [0.16, -0.25, -0.36], [0.16, 0.25, -0.36],
                        [-0.16, 0.25, -0.36], [-0.16, -0.25, 0.0], [0.16, -0.25, 0.0],
                        [0.16, 0.25, 0.0], [-0.16, 0.25, 0.0]], dtype=float)
CUBE_TRIS = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 4, 7), (0, 7, 3),
                      (1, 2, 6), (1, 6, 5), (0, 1, 5), (0, 5, 4), (3, 6, 2), (3, 7, 6)],
                     dtype=np.int64)
#: One physical tag per cube triangle: 5 outer_wall, 4 driver, 3 port_mouth (interleaved).
CUBE_TAGS = [1, 2, 1, 2, 1, 2, 1, 2, 1, 3, 3, 3]
CUBE_GROUPS = {"outer_wall": 1, "driver": 2, "port_mouth": 3}
SOURCE = {"width_m": 0.32, "height_m": 0.5, "depth_m": 0.36, "wall_m": 0.018,
          "driver_diameter_m": 0.2, "driver_y_m": 0.1, "port_area_m2": 0.0028,
          "port_length_m": 0.22, "port_y_m": -0.13, "port_nfr": 0.12,
          "mesh_size_m": 0.04, "detail_size_m": 0.012}
KEY = "bl_horn/20261118T000000Z-ok-2-bbbb"


def _write_grouped_mesh(path: Path, tags: list[int] | None = None,
                        groups: dict[str, int] | None = None) -> Path:
    """A closed cube with named 2-D physical groups (real meshio gmsh22 bytes)."""
    import meshio

    physical = CUBE_TAGS if tags is None else tags
    field = {name: [tag, 2] for name, tag in (CUBE_GROUPS if groups is None else groups).items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    meshio.write(path, meshio.Mesh(
        points=CUBE_POINTS, cells=[("triangle", CUBE_TRIS)],
        cell_data={"gmsh:physical": [np.asarray(physical, dtype=np.int32)]},
        field_data=field), file_format="gmsh22", binary=False)
    return path


def _write_grid_mesh(path: Path, n: int) -> Path:
    """A wavy n x n surface (2*(n-1)^2 triangles: n=200 -> 79202, over the 60k cap)."""
    import meshio

    x = np.linspace(0.0, 1.0, n)
    yy, xx = np.meshgrid(x, x, indexing="ij")
    zz = 0.15 * np.sin(np.pi * xx) * np.sin(np.pi * yy)
    pts = np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()])
    idx = np.arange(n * n).reshape(n, n)
    a, b = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel()
    c, d = idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    tris = np.vstack([np.column_stack([a, b, c]),
                      np.column_stack([a, c, d])]).astype(np.int64)
    path.parent.mkdir(parents=True, exist_ok=True)
    meshio.write(path, meshio.Mesh(
        points=pts, cells=[("triangle", tris)],
        cell_data={"gmsh:physical": [np.ones(len(tris), dtype=np.int32)]},
        field_data={"outer_wall": [1, 2]}), file_format="gmsh22", binary=False)
    return path


def _staged_case(store: Path, name: str, horn_mesh: Path,
                 exteriors: list[Path] | None = None) -> Path:
    case = store / "system" / "bl_horn" / name
    case.mkdir(parents=True, exist_ok=True)
    for index, exterior in enumerate(exteriors or []):
        target = case / "bl_output" / f"part_{index}" / "exterior.msh"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(exterior, target)
    provenance.write_manifest(case, {
        "kind": "bl_stage_horn_project", "project_sha256": "ab" * 32,
        "validate": {"returncode": 0, "valid": True},
        "spec": {"source": SOURCE, "horn": {"mesh_path": str(horn_mesh),
                                            "translation_mm": [0, 0, 17.0],
                                            "scale_factor": 1.0, "source_group": "driver",
                                            "mesh_role": "full_domain"}},
        "result": {"ok": True}})
    return case


@pytest.fixture()
def env(tmp_path: Path):
    root = tmp_path / "repo"
    store = root / "system_runs"
    horn = _write_grouped_mesh(store / "system" / "ref_case" / "horn_full" / "h1" / "mesh.msh")
    exterior_a = _write_grouped_mesh(tmp_path / "src" / "a" / "exterior.msh")
    exterior_b = _write_grouped_mesh(tmp_path / "src" / "b" / "exterior.msh",
                                     tags=[3, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1, 1])
    _staged_case(store, KEY.split("/")[1], horn, [exterior_a, exterior_b])
    HW._CACHE.clear()
    return root, store


def _counts(payload: dict) -> dict[str, int]:
    return {g["name"]: g["triangle_count"] for g in payload["groups"]}


# --------------------------------------------------------------------------- group identities


def test_horn_groups_are_named_by_the_file_not_by_tag_number(env) -> None:
    root, store = env
    horn = HW.hw_mesh(root, store, KEY, "horn")
    assert horn["groups_accurate"] is True and horn["decimated"] is False
    assert [g["name"] for g in horn["groups"]] == ["outer_wall", "driver", "port_mouth"]
    assert all(g["dim"] == 2 for g in horn["groups"])
    assert _counts(horn) == {"outer_wall": 5, "driver": 4, "port_mouth": 3}
    assert sum(_counts(horn).values()) == horn["triangle_count"] == 12
    # The file identity of every group row is the payload's own source file.
    assert {g["file"] for g in horn["groups"]} == set(horn["source_files"])
    assert [g["tags"] for g in horn["groups"]] == [[1], [2], [3]]
    for row in horn["groups"]:
        assert 0 <= row["tri_start"] < row["tri_end"] <= horn["triangle_count"]
        assert row["tri_end"] - row["tri_start"] >= row["triangle_count"]
        assert row["ranges"] and all(0 <= a < b <= horn["triangle_count"]
                                     for a, b in row["ranges"])
        assert sum(b - a for a, b in row["ranges"]) == row["triangle_count"]
        assert row["contiguous"] == (len(row["ranges"]) == 1)
    # outer_wall/driver alternate through the file (not one run); port_mouth is one run.
    assert [g["contiguous"] for g in horn["groups"]] == [False, False, True]
    assert horn["groups"][2]["ranges"] == [[9, 12]]
    # role_tris maps every delivered triangle to exactly one group row.
    role = horn["role_tris"]
    assert len(role) == horn["triangle_count"] == len(horn["tris"]) // 3
    assert set(role) == {0, 1, 2}
    for index, row in enumerate(horn["groups"]):
        assert role.count(index) == row["triangle_count"]
    assert horn["unassigned_triangle_count"] == 0
    json.dumps(clean(horn), allow_nan=False)
    assert all(isinstance(value, int) and not isinstance(value, bool) for value in role)


def test_box_groups_offset_correctly_across_concatenated_exteriors(env) -> None:
    root, store = env
    box = HW.hw_mesh(root, store, KEY, "box")
    assert box["triangle_count"] == 24 and len(box["tris"]) == 72
    assert len(box["source_files"]) == 2
    assert len(box["groups"]) == 6                       # three groups per source file
    # Rows follow each file's own first-appearance order; the second file starts at port_mouth.
    assert [g["name"] for g in box["groups"]] == \
        ["outer_wall", "driver", "port_mouth", "port_mouth", "driver", "outer_wall"]
    assert sum(g["triangle_count"] for g in box["groups"]) == box["triangle_count"]
    assert box["source_files"][0] in {g["file"] for g in box["groups"]}
    assert box["source_files"][1] in {g["file"] for g in box["groups"]}
    # Every offset is in the concatenated triangle space, and the roles agree with the ranges.
    role = box["role_tris"]
    assert len(role) == box["triangle_count"]
    for index, row in enumerate(box["groups"]):
        assert 0 <= row["tri_start"] < row["tri_end"] <= box["triangle_count"]
        for start, end in row["ranges"]:
            assert all(value == index for value in role[start:end])
    # The second file's triangles start after the first file's 12, not at 0.
    assert box["groups"][3]["ranges"] == [[12, 15]]
    assert box["groups"][4]["ranges"] == [[15, 18]]
    assert box["groups"][5]["ranges"] == [[18, 24]]
    assert role[0] == 0 and role[12] == 3
    json.dumps(clean(box), allow_nan=False)


def test_group_names_may_repeat_across_source_files_without_collapsing(env) -> None:
    root, store = env
    box = HW.hw_mesh(root, store, KEY, "box")
    per_file: dict[str, list[int]] = {}
    for index, row in enumerate(box["groups"]):
        per_file.setdefault(row["file"], []).append(index)
    assert len(per_file) == 2
    a, b = [per_file[name] for name in box["source_files"]]
    assert a != b                                   # same names, distinct row identities
    assert {box["groups"][i]["name"] for i in a} == {"outer_wall", "driver", "port_mouth"}
    role = box["role_tris"]
    assert all(role[start:end].count(i) == end - start
               for i in a for start, end in box["groups"][i]["ranges"])
    assert all(role[start:end].count(i) == end - start
               for i in b for start, end in box["groups"][i]["ranges"])


def test_a_triangle_without_a_named_group_publishes_no_role_map(env) -> None:
    """The viewer accepts only group indices; an unnamed tag must not become one."""
    root, store = env
    tags = list(CUBE_TAGS)
    tags[-1] = 4                     # tag 4 is never declared, so it has no name
    partial = _write_grouped_mesh(
        store / "system" / "ref_case" / "horn_full" / "partial" / "mesh.msh", tags=tags)
    name = "20261118T000012Z-part-1-hhhh"
    _staged_case(store, name, partial)
    HW._CACHE.clear()
    horn = HW.hw_mesh(root, store, f"bl_horn/{name}", "horn")
    assert horn["triangle_count"] == 12
    assert sum(g["triangle_count"] for g in horn["groups"]) == 11
    assert horn["unassigned_triangle_count"] == 1
    assert "role_tris" not in horn
    assert "no per-triangle role map" in horn["groups_note"]


def test_mesh_without_named_groups_says_so_and_emits_no_roles(env) -> None:
    from test_clearance import write_cube

    root, store = env
    plain = write_cube(store / "system" / "ref_case" / "horn_full" / "plain" / "mesh.msh",
                       (-0.1, -0.1, 0.0), (0.1, 0.1, 0.2))
    name = "20261118T000009Z-plain-9-ffff"
    _staged_case(store, name, plain)
    horn = HW.hw_mesh(root, store, f"bl_horn/{name}", "horn")
    assert horn["groups"] == [] and horn["groups_accurate"] is True
    assert "role_tris" not in horn
    assert "no named 2-D physical groups" in horn["groups_note"]
    assert horn["triangle_count"] == 12


def test_decimated_part_flags_groups_instead_of_mislabelling_triangles(env) -> None:
    root, store = env
    big = _write_grid_mesh(store / "system" / "ref_case" / "horn_full" / "big" / "mesh.msh", 200)
    name = "20261118T000010Z-big-7-dddd"
    _staged_case(store, name, big)
    HW._CACHE.clear()
    horn = HW.hw_mesh(root, store, f"bl_horn/{name}", "horn")
    assert horn["decimated"] is True
    assert horn["groups_accurate"] is False
    assert "groups" not in horn and "role_tris" not in horn
    assert "decimated" in horn["groups_note"]
    assert 0 < horn["triangle_count"] <= HW._TRI_CAP


def test_existing_mesh_fields_are_unchanged(env) -> None:
    root, store = env
    horn = HW.hw_mesh(root, store, KEY, "horn")
    # The fields the viewer already used keep their exact values and types.
    assert horn["key"] == KEY and horn["part"] == "horn" and horn["units"] == "mm"
    assert horn["triangle_count"] == 12 and len(horn["tris"]) == 36
    assert len(horn["verts"]) == 24
    # The test cube spans local z -0.36..0.0 m and is placed at +17 mm on z.
    assert horn["bbox"][0] == pytest.approx([-160.0, -250.0, -343.0])
    assert horn["bbox"][1] == pytest.approx([160.0, 250.0, 17.0])
    assert horn["decimated"] is False
    assert horn["source_files"] == ["system/ref_case/horn_full/h1/mesh.msh"]


def test_group_content_change_is_not_served_from_a_stale_cache(env) -> None:
    """Same size, same mtime, different physical names -> the tag stamp must miss."""
    root, store = env
    mesh = store / "system" / "ref_case" / "horn_full" / "h1" / "mesh.msh"
    before = HW.hw_mesh(root, store, KEY, "horn")
    assert "outer_wall" in _counts(before)
    stat = mesh.stat()

    renamed = {"outer_side": 1, "driver": 2, "port_mouth": 3}
    _write_grouped_mesh(mesh, groups=renamed)
    after_stat = mesh.stat()
    import os

    os.utime(mesh, ns=(stat.st_atime_ns, stat.st_mtime_ns))   # same mtime as the cached read
    assert after_stat.st_size == stat.st_size                 # same size: only the tag content differs
    after = HW.hw_mesh(root, store, KEY, "horn")
    assert [g["name"] for g in after["groups"]] == ["outer_side", "driver", "port_mouth"]
    assert after["role_tris"] == before["role_tris"]           # same topology, new names


# --------------------------------------------------------------------------- complex polar payload


def _polar_case(root: Path, store: Path) -> str:
    case = store / "system" / "bl_motor" / "20261119T000000Z-solved-1-aaaa"
    case.mkdir(parents=True)
    provenance.write_manifest(case, {
        "kind": "bl_motor_stage_project", "project_sha256": "cd" * 32,
        "spec": {"source": SOURCE}, "result": {"ok": True}})
    shutil.copytree(FIXTURE_RUN, case / "run")
    HW._CACHE.clear()
    return "bl_motor/20261119T000000Z-solved-1-aaaa"


def test_polar_payload_carries_the_complex_ratio(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    store = root / "system_runs"
    key = _polar_case(root, store)
    polar = HW.hw_basis(root, store, key, "observation:horizontal-polar")
    angles = polar["angles_deg"]
    assert angles and len(angles) > 1
    for excitation in polar["excitations"]:
        rel_db = excitation["rel_db"]
        assert len(excitation["rel_phase_deg"]) == len(rel_db)
        assert len(excitation["complex_rel_re"]) == len(rel_db)
        assert len(excitation["complex_rel_im"]) == len(rel_db)
        i0 = angles.index(excitation["normalised_to_deg"])
        # The reference column is exactly the unit ratio; rel_db stays 0.0 there.
        assert [row[i0] for row in rel_db] == [0.0] * len(rel_db)
        assert [row[i0] for row in excitation["complex_rel_re"]] == [1.0] * len(rel_db)
        assert [row[i0] for row in excitation["complex_rel_im"]] == [0.0] * len(rel_db)
        for freq_row, db_row, phase_row, re_row, im_row in zip(
                range(len(rel_db)), rel_db, excitation["rel_phase_deg"],
                excitation["complex_rel_re"], excitation["complex_rel_im"]):
            for column, (db, phase, re_part, im_part) in enumerate(
                    zip(db_row, phase_row, re_row, im_row)):
                if db is None:
                    assert phase is None and re_part is None and im_part is None
                    continue
                assert phase is not None and re_part is not None and im_part is not None
                magnitude = float(np.hypot(re_part, im_part))
                assert 20.0 * np.log10(magnitude) == pytest.approx(db, abs=0.02), (
                    freq_row, column)
                assert -180.0 <= phase <= 180.0
                if magnitude >= 0.2:
                    assert np.degrees(np.arctan2(im_part, re_part)) == pytest.approx(
                        phase, abs=1.0), (freq_row, column)
    json.dumps(clean(polar), allow_nan=False)


def test_point_probe_payload_is_unchanged_by_the_complex_fields(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    store = root / "system_runs"
    key = _polar_case(root, store)
    probe = HW.hw_basis(root, store, key, "observation:probe:on_axis")
    for excitation in probe["excitations"]:
        assert "spl_db" in excitation and "phase_deg" in excitation
        assert "rel_db" not in excitation
        assert "rel_phase_deg" not in excitation
        assert "complex_rel_re" not in excitation and "complex_rel_im" not in excitation
