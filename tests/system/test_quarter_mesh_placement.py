"""A horn stored as a quarter or half is placed as the whole horn.

A search stores a quarter of the horn. Until 2026-12-24 the installed review and the preview read that file as if it were
the whole horn: 40a696512195 at 220/80 mm came out 156 mm off and was refused as "inside the cabinet". The bundle holds
that horn twice, as its run's own quarter and as the whole horn of the speaker solved with it.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.gui import data_installed_plan as PLAN
from hornlab_search.search import speaker_fitness as SF
from hornlab_search.system import assembly_pose as AP
from hornlab_search.system import component_assembly as CA
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_solve as ss

BUNDLE = Path(__file__).resolve().parents[1] / "fixtures" / "runs_minimal"
RUN, HORN, BOX = "20261215T050239Z-screen-5b5995", "40a696512195", "10in_28L"
QUARTER = BUNDLE / "runs" / RUN / "designs" / HORN / "mesh.msh"
CASE = BUNDLE / "system_runs/campaign_home_2026-12-11_epw8/cases" / f"{HORN}__{BOX}__spacing220_p80" / "case"
SPACING = {"kind": "spacing", "spacing_mm": 220.0, "projection_mm": 80.0}


def _record() -> dict:
    return json.loads((CASE / "case.json").read_text(encoding="utf-8"))


def _part(points, tris, tags, axes):
    """What a mesher stores of a whole horn: the triangles on the positive side of each symmetry plane."""
    keep = np.all([points[tris][:, :, a].min(axis=1) >= 0 for a in axes], axis=0) if axes else np.ones(len(tris), bool)
    used, index = np.unique(tris[keep], return_inverse=True)
    return points[used], index.reshape(-1, 3), tags[keep]


def _horn():
    """A closed square horn about the axis, its walls split on both symmetry planes. Throat = tag 2."""
    ring = lambda r, z: [[r * x, r * y, z] for x, y in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))]
    points = np.array([[0, 0, 0], *ring(0.02, 0.0), *ring(0.15, 0.2), [0, 0, 0.2]], float)
    tris, tags = [], []
    for k in range(8):
        a, b = 1 + k, 1 + (k + 1) % 8
        for tri, tag in (((0, b, a), 2), ((a, b, b + 8), 1), ((a, b + 8, a + 8), 1), ((17, a + 8, b + 8), 1)):
            tris.append(tri), tags.append(tag)
    return points, np.array(tris), np.array(tags)


@pytest.mark.parametrize("code, axes", [("1234", ()), ("14", (0,)), ("12", (1,)), ("1", (0, 1))])
def test_a_mesh_says_which_part_of_the_horn_it_holds_and_expands_to_all_of_it(tmp_path, code, axes):
    whole = _horn()
    ss.check_closed(whole[0], whole[1], "test horn")
    part = _part(*whole, axes)
    assert ss.mesh_quadrants(part[0]) == code
    path = tmp_path / "horn.msh"
    ss.write_mesh(path, *part)
    points, tris, tags = ss.read_whole_horn(path)
    ss.check_closed(points, tris, "expanded")                                 # no seam, no doubled wall, normals outward
    assert ss.signed_volume(points, tris) == pytest.approx(ss.signed_volume(*whole[:2]))
    assert sorted(tags) == sorted(whole[2]) and len(points) == len(whole[0])
    # every way in agrees on where the horn goes
    assert SF.spacing_pose_offset_from_mesh(path, BOX, spacing_mm=220, projection_mm=80) == pytest.approx(
        SF.spacing_pose_offset_mm(whole[0] * 1e3, whole[1], whole[2], BOX, 220, 80))
    assert np.sort(AP.load_horn_points_mm(path), axis=0) == pytest.approx(np.sort(whole[0] * 1e3, axis=0))


def test_an_unknown_part_is_refused():
    with pytest.raises(ValueError, match="unknown quadrants"):
        ss.expand_quadrants(*_horn(), "34")


def test_a_whole_horn_keeps_the_pose_identity_it_was_stored_with():
    rec = _record()
    got = S.select_assembly(str(CASE), box=BOX, pose_offset_mm=tuple(rec["pose_offset_mm"]),
                            horn_mesh=CASE / "horn_full.msh", runs_root=BUNDLE / "runs")
    assert got.geometry_id == rec["pose_geometry_id"]
    assert "horn_mesh_quadrants" not in got.pose["detail"]["geometry_payload"]


def test_the_quarter_of_a_run_lands_where_the_solved_speaker_stands():
    rec = _record()
    offset = SF.spacing_pose_offset_from_mesh(QUARTER, BOX, spacing_mm=220, projection_mm=80)
    assert offset == pytest.approx(rec["pose_offset_mm"], abs=0.01)           # two meshes of one horn: 0.005 mm
    got = S.select_assembly((RUN, HORN), box=BOX, pose_offset_mm=offset, runs_root=BUNDLE / "runs")
    stored = rec["pose"]
    assert got.pose["dy_mm"] == pytest.approx(314.0)
    assert got.pose["horn_world_bbox_mm"] == pytest.approx(stored["horn_world_bbox_mm"], abs=0.1)
    assert got.pose["achieved_clearance_mm"] == pytest.approx(stored["achieved_clearance_mm"], abs=0.1)
    assert got.support == stored["support"] and got.clearance_status == "PASS"
    # said in the identity: a pose resolved when this file was taken for the whole horn cannot share its id
    assert got.pose["detail"]["geometry_payload"]["horn_mesh_quadrants"] == "1"
    assert got.geometry_id != rec["pose_geometry_id"]


def test_the_lower_half_of_a_quarter_mesh_can_collide():
    """The point of the clearance check: this height is clear of the box only if the horn had no lower half."""
    quarter = ss.read_mesh(QUARTER)[0] * 1e3
    top = ss.BOXES[BOX]["height_m"] * 500
    dy = top + 5.0 - quarter[:, 1].min()                                      # its lowest stored point 5 mm above the top
    dims = {"external_width_mm": ss.BOXES[BOX]["width_m"] * 1e3, "external_height_mm": 2 * top,
            "external_depth_mm": ss.BOXES[BOX]["depth_m"] * 1e3}
    with pytest.raises(AP.PlacementIllegal, match="inside the cabinet"):
        AP.resolve_pose(QUARTER, cabinet=dims, dy_mm=dy, dz_mm=-300.0, layout=AP.LAYOUT_FREESTANDING)


def test_the_review_of_a_run_and_design_passes_and_finds_the_solved_speaker(tmp_path):
    draft = {"run": RUN, "design": HORN, "box": BOX, "model": "full", "grid": "full", "placement": SPACING}
    out = PLAN.installed_plan(BUNDLE, {"draft": draft}, runs_root=tmp_path)
    assert out["ok"] is True, out.get("refusal")
    s = out["summary"]
    assert s["clearance_status"] == "PASS" and s["pose_offset_mm"] == pytest.approx([0, -101.914, 80], abs=1e-3)
    assert s["exact_hit"] is True and s["needs_build"] is False
    assert [r["result_state"] for r in s["reuse"]] == ["solved"] and s["reuse"][0]["exact_identity"] is False
    # a placement nobody solved is not mistaken for it
    other = PLAN.installed_plan(BUNDLE, {"draft": {**draft, "placement": {**SPACING, "spacing_mm": 220.1}}}, runs_root=tmp_path)
    assert other["summary"]["reuse"] == [] and other["summary"]["needs_build"] is True


def test_the_preview_of_a_run_and_design_uses_the_same_place():
    out = CA.preview_for_draft(root=BUNDLE, runs_root=BUNDLE / "runs",
                               draft={"run": RUN, "design": HORN, "box": BOX, "placement": SPACING})
    assert out["ok"] is True, out.get("refusal")
    rec = _record()
    assert out["pose"]["translation_mm"] == pytest.approx([1e3 * v for v in rec["horn_translation_m"]], abs=0.05)
    assert out["frame_origin_m"] == pytest.approx(rec["frame_origin_m"], abs=1e-4)
    assert out["solver_called"] is False
