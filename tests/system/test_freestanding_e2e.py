"""End-to-end freestanding integration (senior items 1-6), CPU only.

A new request (no profile selected) defaults to freestanding, selects a
non-flush cone-overlap variant as a rankable candidate, preserves the exact
pose + placement-policy identity through stage-plan serialization/inspection,
and hands the unchanged translation to a mocked installed evaluator with no
dispatch.  Legacy flush remains available only by explicit selection.

Coordination boundary (senior item 4): the mock below proves serialization
and interface compatibility only.  Production installed-evaluator wiring
(cache lookup, dispatch guard, grant handling) stays with lane S in
``search/speaker_fitness.py`` / the crossover lane; this test must not be
read as production integration.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.system import assembly_pose as AP
from hornlab_search.system import fixed_preview as P
from hornlab_search.system import stage_plan as SP
from hornlab_search.system.placement.preview import freestanding_policy_for

DRIVER = "faitalpro_10pr320"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture()
def request_data(tmp_path):
    source = P.W.REPO_ROOT / "examples/systems"
    for sub in ("driver_ts", "driver_geometry"):
        folder = tmp_path / "examples/systems" / sub
        folder.mkdir(parents=True)
        shutil.copy(source / sub / f"{DRIVER}.yaml", folder)
    spec = yaml.safe_load((source / "two_way_80x50_700_research.yaml").read_text())
    run = tmp_path / "runs/old/fixture"
    d = run / "designs/abcdef123456"
    d.mkdir(parents=True)
    (d / "status.json").write_text('{"ok":true,"key":"abcdef123456-123456789abc-abcdefabcdef"}')
    (d / "design.json").write_text('{"family":"fixture"}')
    (run / "run.json").write_text('{"family":"fixture"}')
    # Closed box horn mesh (Gmsh ASCII text, test wiring only).
    h, depth = 0.1, 0.14
    points = [
        (-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0),
        (-h, -h, depth), (h, -h, depth), (h, h, depth), (-h, h, depth),
    ]
    triangles = [
        (1, 3, 2), (1, 4, 3), (5, 6, 8), (5, 8, 7),
        (1, 2, 6), (1, 6, 5), (2, 4, 8), (2, 8, 6),
        (4, 3, 7), (4, 7, 8), (3, 1, 5), (3, 5, 7),
    ]
    lines = ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$Nodes", str(len(points))]
    lines += [f"{i + 1} {p[0]} {p[1]} {p[2]}" for i, p in enumerate(points)]
    lines += ["$EndNodes", "$Elements", str(len(triangles))]
    lines += [f"{i + 1} 2 2 1 1 1 {a} {b} {c}"
              for i, (a, b, c) in enumerate(triangles)]
    lines += ["$EndElements"]
    (d / "mesh.msh").write_text("\n".join(lines) + "\n")
    f = np.arange(400., 1601., 100.)
    a = np.arange(-30., 31., 5.)
    spl = np.zeros((len(f), len(a)))
    np.savez(d / "response.npz", freqs_hz=f, h_angles_deg=a, v_angles_deg=a,
             spl_h_db=spl, spl_v_db=spl, p_h=spl.astype(complex),
             p_v=spl.astype(complex))
    return dict(run="old/fixture", design=d.name, spec=spec)


def test_new_request_defaults_freestanding_and_selects_nonflush_variant(request_data, tmp_path):
    out = P.preview(tmp_path, request_data)
    assert out["placement_profile"] == "freestanding"
    assert out["placement_policy_id"] == "geometry_first_placement_freestanding_v1"
    row, = out["drivers"]
    rep = row["representative"]
    pose = rep["pose"]
    # Every variant of every box is a selectable candidate assembly.
    names = {b["pose"].get("variant_name") for b in row["boxes"]}
    assert {"above_top_control", "forward_below_top",
            "cone_overlap_candidate"} <= names
    assert len({b["assembly_sha256"] for b in row["boxes"]}) == len(row["boxes"])
    # Representative is the closest-spaced non-failing variant: the cone
    # overlap candidate, forward of the baffle -- never moved back flush.
    assert pose["variant_name"] == "cone_overlap_candidate"
    assert pose["horn_z_mm"] > 0.0
    assert pose["mouth_z_mm"] > 0.0
    assert pose["placement_profile"] == "freestanding"
    policy = pose["placement_policy"]
    assert policy["id"] == "geometry_first_placement_freestanding_v1"
    assert len(policy["digest"]) == 16
    # Qualified reporting: no bare CLEAR/PASS label on the assembly.
    qual = pose["qualification"]
    assert qual["excursion_status"] == "UNPROVEN"
    assert qual["support_status"] == "UNPROVEN"
    assert qual["cone_shadow"]["status"] == "DIAGNOSTIC_ONLY"
    assert qual["mechanical_clearance_status"] in ("PASS", "UNPROVEN", "FAIL")
    # Web entrypoint (GUI) defaults the same way.
    web = P.web_preview(tmp_path, request_data)
    assert web["placement_profile"] == "freestanding"
    assert web["drivers"][0]["representative"]["pose"]["horn_z_mm"] == pose["horn_z_mm"]


def test_legacy_only_when_explicitly_selected(request_data, tmp_path):
    legacy = P.preview(tmp_path, request_data, placement_profile="legacy_flush")
    assert legacy["placement_profile"] == "legacy_flush"
    assert legacy["placement_policy_id"] == "geometry_first_placement_v1"
    row, = legacy["drivers"]
    assert all("variant_name" not in b["pose"] for b in row["boxes"])
    free = P.preview(tmp_path, request_data)
    assert legacy["request_sha256"] != free["request_sha256"]


def test_selected_pose_survives_stage_plan_and_mocked_evaluator(request_data, tmp_path):
    from hornlab_search.system.preview_identity import inspect_stage_plan

    out = P.preview(tmp_path, request_data)
    rep = out["drivers"][0]["representative"]
    pose = rep["pose"]
    box = rep["box"]
    mesh_path = tmp_path / "runs/old/fixture/designs/abcdef123456/mesh.msh"
    cabinet = {"external_width_mm": box["external_width_mm"],
               "external_height_mm": box["external_height_mm"],
               "external_depth_mm": box["external_depth_mm"]}
    from hornlab_search.system import drivers as _drivers_pre
    _doc_pre = _drivers_pre.load_driver_geometry(
        tmp_path / "examples/systems/driver_geometry" / f"{DRIVER}.yaml")
    resolved = AP.resolve_pose(
        mesh_path, cabinet=cabinet, layout=AP.LAYOUT_FREESTANDING,
        dy_mm=pose["horn_y_mm"], dz_mm=pose["horn_z_mm"],
        horn_design_hash="abcdef123456", clearance_mm=3.0,
        placement_policy=pose["placement_policy"],
        driver_frame={
            "frame_od_mm": _doc_pre.geometry.frame_od_mm,
            "depth_behind_baffle_mm": (
                _doc_pre.geometry.mounting_depth_behind_baffle_mm
                or _doc_pre.geometry.depth_mm),
            "center_y_mm": pose["woofer_y_mm"],
        })
    # Exact translation preserved, policy identity preserved.
    assert resolved.translation_mm == (0.0, pose["horn_y_mm"], pose["horn_z_mm"])
    assert resolved.detail["placement_policy"]["digest"] == \
        pose["placement_policy"]["digest"]

    ts = yaml.safe_load((tmp_path / "examples/systems/driver_ts"
                         / f"{DRIVER}.yaml").read_text(encoding="utf8"))
    from hornlab_search.system import drivers as _drivers
    doc = _drivers.load_driver_geometry(
        tmp_path / "examples/systems/driver_geometry" / f"{DRIVER}.yaml")
    plan_cabinet = {
        "external_width_mm": box["external_width_mm"],
        "external_height_mm": box["external_height_mm"],
        "external_depth_mm": box["external_depth_mm"],
        "wall_mm": box["wall_mm"], "net_volume_l": box["net_volume_l"],
        "port_length_mm": pose["port_length_mm"],
        "port_area_m2": box["port_throat_area_cm2"] * 1e-4,
    }
    driver = {
        "driver_yaml": f"examples/systems/driver_ts/{DRIVER}.yaml",
        "geometry_yaml": f"examples/systems/driver_geometry/{DRIVER}.yaml",
        "model_fidelity": "T_S_SCREEN",
        "sd_cm2": ts["sd_cm2"],
        "frame_od_mm": doc.geometry.frame_od_mm,
        "area_equivalent": False,
        "throat_driver": "UNMODELLED_1IN_EXIT",
        "t_s": ts,
    }
    mesh_rel = "runs/old/fixture/designs/abcdef123456/mesh.msh"
    kwargs = dict(
        candidate_id="0123456789abcdef", asset_id=out["asset_id"],
        horn_physical_solve_id="99e3e30d7f22215d",
        horn_mesh_sha256=_sha256(mesh_path), horn_design_hash="abcdef123456",
        horn_mesh_path=mesh_rel, source_group="SD1D1001",
        full_domain_mesh_path=mesh_rel, full_domain_group="fixture",
        cabinet=plan_cabinet, cabinet_overrides={},
        pose=resolved.to_dict(), pose_geometry_id=resolved.geometry_id,
        driver=driver,
        bl_validation={"status": "PASS",
                       "clearance": dict(resolved.to_dict()["clearance"]),
                       "min_clearance_mm": float(
                           resolved.achieved_clearance_mm or 3.0),
                       "case_state": "PLANNED_NOT_STAGED"},
        case_dir="system_runs/system/exp/case",
        spec_id=SP.stage_spec_id(
            source_group="SD1D1001", horn_mesh_sha256=_sha256(mesh_path),
            cabinet=plan_cabinet, cabinet_overrides={}, driver=driver,
            full_domain_group="fixture"),
    )
    plan = SP.StagePlanV1(**kwargs)
    payload = dict(plan.to_dict(), plan_id=plan.plan_id())
    reloaded = SP.StagePlanV1.from_dict(payload)
    assert reloaded.pose["translation_mm"] == list(resolved.translation_mm)
    assert reloaded.pose["detail"]["placement_policy"]["digest"] == \
        pose["placement_policy"]["digest"]

    checked = inspect_stage_plan(tmp_path, payload)
    assert checked["dispatch_allowed"] is False  # dry evidence only, no dispatch

    # Mocked installed evaluator: receives the serialized plan unchanged.
    calls = []

    def fake_installed_evaluator(plan_payload):
        calls.append(plan_payload)
        return {"status": "MOCKED"}

    assert fake_installed_evaluator(payload) == {"status": "MOCKED"}
    assert len(calls) == 1
    received = calls[0]
    assert received["pose"]["translation_mm"] == list(resolved.translation_mm)
    assert received["pose"]["detail"]["placement_policy"]["id"] == \
        "geometry_first_placement_freestanding_v1"
    assert received["plan_id"] == plan.plan_id()

    # Real read-only installed-side identity binds the same pose geometry.
    from hornlab_search.system.crossover_study import case_identity
    assert case_identity(reloaded) == case_identity(payload)
    assert reloaded.pose_geometry_id == resolved.geometry_id
