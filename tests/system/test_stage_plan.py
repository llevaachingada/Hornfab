"""The frozen StagePlanV1 packet: identity, refusal rules and port/volume semantics.

The plan is the only thing the system layer hands on about a physical assembly, so these
tests pin what must never drift:

* ``plan_id`` is a pure function of the plan (round-trip, write/load, no timestamp/path);
* the pose is ``AssemblyPose.to_dict()`` verbatim and ``pose_geometry_id`` must equal it;
* a pose resolved against another mesh/cabinet, an illegal pose and a non-PASS clearance
  verdict are refused at construction;
* the cabinet's ``port_length_mm`` is the *total* BL length (neck + both lips), while the
  acoustic neck is shorter -- the distinction the 2026-11-22 staging used;
* a screen ``candidate_id`` survives the plan unchanged.

No solver, no Boundary Lab, no mesh generation: the pose fixtures are a small closed box
written with meshio, exactly as the existing assembly-pose tests do.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.system import assembly_pose as AP  # noqa: E402
from hornlab_search.system import bass_reference, contracts as C  # noqa: E402
from hornlab_search.system import stage_plan as SP  # noqa: E402
from hornlab_search.system import woofer_seed as W  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CABINET = {"external_width_mm": 320.0, "external_height_mm": 500.0, "external_depth_mm": 360.0}
_REAL_MESH = REPO / "system_runs" / "system" / "ref_case" / "horn_full" / (
    "lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh")
_PACKET_DIR = REPO / "system_runs" / "stage_plans_2026-11-30"


# --------------------------------------------------------------------------- fixtures


def _write_box_mesh(path: Path, *, half: float = 0.1, depth: float = 0.2) -> Path:
    """A closed box double in metres (test wiring only, not a mesher)."""
    import meshio
    import numpy as np

    h = float(half)
    points = np.array([
        [-h, -h, 0.0], [h, -h, 0.0], [h, h, 0.0], [-h, h, 0.0],
        [-h, -h, depth], [h, -h, depth], [h, h, depth], [-h, h, depth],
    ], dtype=float)
    triangles = np.array([
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]], dtype=np.int64)
    meshio.write(path, meshio.Mesh(points=points, cells=[("triangle", triangles)]))
    return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


@pytest.fixture()
def synthetic_pose(tmp_path: Path) -> tuple[Path, dict]:
    mesh = _write_box_mesh(tmp_path / "horn.msh")
    pose = AP.resolve_pose(mesh, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                           horn_design_hash="deadbeefcafe")
    return mesh, pose.to_dict()


def _plan_kwargs(mesh: Path, pose: Mapping[str, Any]) -> dict[str, Any]:
    cabinet = {
        "external_width_mm": 320.0, "external_height_mm": 500.0,
        "external_depth_mm": 360.0, "wall_mm": 18.0, "net_volume_l": 42.0,
        "port_length_mm": 220.0, "port_area_m2": 0.002827433388,
    }
    driver = {
        "driver_yaml": "examples/systems/driver_ts/faitalpro_12pr300.yaml",
        "model_fidelity": "T_S_SCREEN",
        "sd_cm2": 533.0,
        "frame_od_mm": 315.2,
        "area_equivalent": False,
        "throat_driver": "UNMODELLED_1IN_EXIT",
    }
    return {
        "candidate_id": "0123456789abcdef",
        "asset_id": "fedcba9876543210",
        "horn_physical_solve_id": "99e3e30d7f22215d",
        "horn_mesh_sha256": _sha256(mesh),
        "horn_design_hash": "deadbeefcafe",
        "horn_mesh_path": mesh.as_posix(),
        "source_group": "SD1D1001",
        "full_domain_mesh_path": None,
        "full_domain_group": None,
        "cabinet": cabinet,
        "cabinet_overrides": {"width_m": 0.32, "wall_m": 0.018},
        "pose": pose,
        "pose_geometry_id": pose["geometry_id"],
        "driver": driver,
        "bl_validation": {
            "status": "PASS",
            "clearance": dict(pose["clearance"]),
            "min_clearance_mm": 3.0,
            "case_state": "PLANNED_NOT_STAGED",
        },
        "case_dir": "system_runs/system/exp/case",
        "spec_id": SP.stage_spec_id(
            source_group="SD1D1001", horn_mesh_sha256=_sha256(mesh),
            cabinet=cabinet, cabinet_overrides={"width_m": 0.32, "wall_m": 0.018},
            driver=driver),
    }


# --------------------------------------------------------------------------- identity


def test_plan_id_is_deterministic_and_survives_write_load(
        synthetic_pose: tuple[Path, dict], tmp_path: Path) -> None:
    mesh, pose = synthetic_pose
    plan = SP.StagePlanV1(**_plan_kwargs(mesh, pose))
    assert plan.plan_id() == SP.StagePlanV1(**_plan_kwargs(mesh, pose)).plan_id()
    assert len(plan.plan_id()) == 16

    target = tmp_path / "plans" / "one.json"
    plan.write(target)
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["plan_id"] == plan.plan_id()
    assert payload["kind"] == SP.STAGE_PLAN_KIND
    loaded = SP.StagePlanV1.load(target)
    assert loaded.to_dict() == plan.to_dict()
    assert loaded.plan_id() == plan.plan_id()
    # The identity covers the assembly, not the file location.
    moved = tmp_path / "elsewhere" / "copy.json"
    plan.write(moved)
    assert SP.StagePlanV1.load(moved).plan_id() == plan.plan_id()


def test_plan_id_moves_when_the_driver_or_pose_changes(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    base = SP.StagePlanV1(**_plan_kwargs(mesh, pose))
    other_driver = dict(base.driver)
    other_driver["sd_cm2"] = 347.0
    changed = SP.StagePlanV1(**{**_plan_kwargs(mesh, pose), "driver": other_driver,
                                "spec_id": "0000000000000000"})
    assert changed.plan_id() != base.plan_id()


def test_plan_reports_a_tampered_plan_id(
        synthetic_pose: tuple[Path, dict], tmp_path: Path) -> None:
    mesh, pose = synthetic_pose
    plan = SP.StagePlanV1(**_plan_kwargs(mesh, pose))
    payload = plan.to_dict()
    payload["plan_id"] = "0" * 16
    with pytest.raises(C.DataQualityError, match="plan_id"):
        SP.StagePlanV1.from_dict(payload)


@pytest.mark.skipif(not _REAL_MESH.is_file(), reason="real full-domain horn not on disk")
def test_plan_id_is_portable_for_a_resolved_pose(tmp_path: Path) -> None:
    """``AssemblyPose.to_dict()`` is repo-relative, so a resolved plan hashes the same."""
    first = AP.resolve_pose(_REAL_MESH, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                            horn_design_hash="f04827bc5973").to_dict()
    second = AP.resolve_pose(_REAL_MESH, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                             horn_design_hash="f04827bc5973").to_dict()
    assert first["horn_mesh_path"] == second["horn_mesh_path"]
    assert not Path(first["horn_mesh_path"]).is_absolute()
    kwargs = _plan_kwargs(_REAL_MESH, first)
    one = SP.StagePlanV1(**kwargs)
    two = SP.StagePlanV1(**{**kwargs, "pose": second})
    assert one.plan_id() == two.plan_id()
    # The plan stores the pose verbatim (the normalisation happens in AssemblyPose).
    assert one.to_dict()["pose"] == first


@pytest.mark.skipif(not _REAL_MESH.is_file(), reason="real full-domain horn not on disk")
def test_assembly_pose_serialises_the_canonical_mesh_repo_relative() -> None:
    pose = AP.resolve_pose(_REAL_MESH, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                           horn_design_hash="f04827bc5973")
    payload = pose.to_dict()
    assert payload["horn_mesh_path"] == _REAL_MESH.resolve().relative_to(REPO).as_posix()
    assert AP.AssemblyPose.from_dict(payload).geometry_id == pose.geometry_id


def test_plan_refuses_unknown_and_missing_keys(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    payload = SP.StagePlanV1(**_plan_kwargs(mesh, pose)).to_dict()
    payload["surprise"] = 1
    with pytest.raises(C.DataQualityError, match="unrecognised"):
        SP.StagePlanV1.from_dict(payload)
    payload = SP.StagePlanV1(**_plan_kwargs(mesh, pose)).to_dict()
    payload.pop("cabinet_overrides")
    with pytest.raises(C.DataQualityError, match="missing"):
        SP.StagePlanV1.from_dict(payload)


# --------------------------------------------------------------------------- pose rules


def test_plan_refuses_a_pose_geometry_id_mismatch(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["pose_geometry_id"] = "0" * 16
    with pytest.raises(C.DataQualityError, match="pose_geometry_id"):
        SP.StagePlanV1(**kwargs)


def test_plan_refuses_an_illegal_pose(synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose

    def _set(key: str, value: Any):
        def mutate(payload: dict) -> dict:
            payload[key] = value
            return payload
        return mutate

    for mutate, match in (
        (_set("legal", False), "not legal"),
        (_set("clearance", {"status": "VIOLATION"}), "clearance"),
        (_set("geometry_id", "ILLEGAL-TEST-ONLY"), "16-hex"),
        (_set("dy_mm", float(pose["dy_mm"]) + 10.0), "disagrees"),
    ):
        broken = mutate(json.loads(json.dumps(pose)))
        kwargs = _plan_kwargs(mesh, pose)
        kwargs["pose"] = broken
        kwargs["pose_geometry_id"] = broken["geometry_id"]
        with pytest.raises(C.DataQualityError, match=match):
            SP.StagePlanV1(**kwargs)


def test_plan_refuses_a_pose_for_another_mesh_or_cabinet(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    wrong_mesh = json.loads(json.dumps(pose))
    wrong_mesh["horn_mesh_sha256"] = "0" * 64
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["pose"] = wrong_mesh
    with pytest.raises(C.DataQualityError, match="another horn mesh"):
        SP.StagePlanV1(**kwargs)

    wrong_cab = json.loads(json.dumps(pose))
    wrong_cab["cabinet_dims_mm"] = [420.0, 620.0, 420.0]
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["pose"] = wrong_cab
    with pytest.raises(C.DataQualityError, match="another cabinet"):
        SP.StagePlanV1(**kwargs)


# --------------------------------------------------------------------------- case rules


def test_plan_refuses_a_non_pass_case_or_panel_fit(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["bl_validation"] = {"status": "FAIL", "clearance": {"status": "PASS"},
                               "min_clearance_mm": 3.0}
    with pytest.raises(C.DataQualityError, match="PASS case validation"):
        SP.StagePlanV1(**kwargs)

    kwargs = _plan_kwargs(mesh, pose)
    kwargs["bl_validation"] = {
        "status": "PASS", "clearance": {"status": "VIOLATION"},
        "min_clearance_mm": 0.0}
    with pytest.raises(C.DataQualityError, match="clearance"):
        SP.StagePlanV1(**kwargs)

    # A panel that BL's own rule cannot host is a refused box, not a warning.
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["bl_validation"] = {
        "status": "FAIL", "clearance": {"status": "PASS"},
        "min_clearance_mm": 3.0,
        "panel_fit": {"feasible": False,
                      "reason": "BL_PANEL_FIT_DRIVER_PORT_SEPARATION"}}
    with pytest.raises(C.DataQualityError, match="PASS case validation"):
        SP.StagePlanV1(**kwargs)


def test_plan_refuses_missing_cabinet_and_driver_fields(
        synthetic_pose: tuple[Path, dict]) -> None:
    mesh, pose = synthetic_pose
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["cabinet"] = {k: v for k, v in kwargs["cabinet"].items() if k != "net_volume_l"}
    with pytest.raises(C.DataQualityError, match="net_volume_l"):
        SP.StagePlanV1(**kwargs)

    kwargs = _plan_kwargs(mesh, pose)
    kwargs["cabinet"] = {**kwargs["cabinet"], "tuning_hz": 30.0}
    with pytest.raises(C.DataQualityError, match="unrecognised key"):
        SP.StagePlanV1(**kwargs)

    kwargs = _plan_kwargs(mesh, pose)
    kwargs["driver"] = {k: v for k, v in kwargs["driver"].items() if k != "frame_od_mm"}
    with pytest.raises(C.DataQualityError, match="frame_od_mm"):
        SP.StagePlanV1(**kwargs)

    kwargs = _plan_kwargs(mesh, pose)
    kwargs["driver"] = {**kwargs["driver"], "area_equivalent": "yes"}
    with pytest.raises(C.DataQualityError, match="area_equivalent"):
        SP.StagePlanV1(**kwargs)


# --------------------------------------------------------------------------- port semantics


def _d_box(net_volume_l: float = 85.689) -> C.BoxPoint:
    area_m2 = 0.002827433388
    r_eq = math.sqrt(area_m2 / math.pi)
    neck_m = 0.220 - 2.0 * 0.008          # BL total length minus both 8 mm lips
    l_eff = neck_m + bass_reference.bassbox.N_END * 0.85 * r_eq
    tuning = bass_reference.bassbox.port_tuning_hz(
        net_volume_l * 1e-3, area_m2, l_eff)
    return C.BoxPoint(
        kind="vented", external_width_mm=420.0, external_height_mm=620.0,
        external_depth_mm=420.0, net_volume_l=net_volume_l, wall_mm=18.0,
        port_type="round_flared", port_throat_area_cm2=area_m2 * 1e4, port_nfr=0.0,
        requested_tuning_hz=tuning, derived_effective_port_length_m=l_eff,
        derived_tuning_hz=tuning)


def test_port_length_is_total_and_the_acoustic_neck_is_shorter() -> None:
    point = _d_box()
    # BL's ``port_length_m`` and ``StagePlanV1.cabinet.port_length_mm`` are total lengths
    # (neck + both lips); the acoustic inversion must return the 204 mm neck, never 220.
    neck_mm = bass_reference.port_neck_length_mm(point)
    assert neck_mm == pytest.approx(204.0, abs=1e-6)
    assert neck_mm + 2.0 * 8.0 == pytest.approx(220.0, abs=1e-6)
    total = float(point.derived_effective_port_length_m)
    assert total == pytest.approx(0.255, abs=1e-9)
    assert point.derived_tuning_hz == pytest.approx(19.637, abs=0.01)


def test_the_d_box_passes_bl_panel_fit_for_both_sources() -> None:
    point = _d_box()
    for sd_cm2 in (533.0, 347.0):
        diameter = 2.0 * math.sqrt(sd_cm2 * 1e-4 / math.pi)
        feasible, reason = W.bl_panel_fit_feasible(point, driver_moving_diameter_m=diameter)
        assert feasible, reason
    # The real 315.2 mm frame is NOT what BL's panel rule checks; the recorded defect stays
    # open and is reported, not silently "fixed" here.
    separation = W.bl_panel_fit_separation(
        point, driver_moving_diameter_m=2.0 * math.sqrt(533e-4 / math.pi))
    assert separation["port_length_m"] == pytest.approx(0.220, abs=1e-9)


def test_net_volume_and_panel_fit_are_recorded_for_the_plan_cabinet() -> None:
    point = _d_box()
    internal_l = ((420.0 - 2 * 18.0) * (620.0 - 2 * 18.0) * (420.0 - 2 * 18.0)) * 1e-6
    assert internal_l == pytest.approx(86.114, abs=0.01)
    # The selected D cabinet's delivered net volume is BL's measured 85.689 L; the analytic
    # empty rectangle is larger by the driver + port hardware displacement.
    assert 85.689 < internal_l
    assert point.net_volume_l == pytest.approx(85.689)


# --------------------------------------------------------------------------- candidate id


def test_a_screen_candidate_id_is_retained_and_driver_sensitive(tmp_path: Path) -> None:
    point = _d_box()
    cid = W.candidate_id_for("0062fb59fbf63eae", "faitalpro_12pr300", point, 773.24, 13.0)
    assert cid == W.candidate_id_for("0062fb59fbf63eae", "faitalpro_12pr300", point,
                                     773.24, 13.0)
    assert cid != W.candidate_id_for("0062fb59fbf63eae", "faitalpro_10pr320", point,
                                     773.24, 13.0)
    assert cid != W.candidate_id_for("0062fb59fbf63eae", "faitalpro_12pr300", point,
                                     773.24, 40.0)
    # A plan carries the id through serialisation untouched.
    mesh, pose = _real_or_synthetic(tmp_path)
    kwargs = _plan_kwargs(mesh, pose)
    kwargs["candidate_id"] = cid
    plan = SP.StagePlanV1(**kwargs)
    again = SP.StagePlanV1.from_dict(json.loads(json.dumps({**plan.to_dict(),
                                                            "plan_id": plan.plan_id()})))
    assert again.candidate_id == cid


def _real_or_synthetic(tmp_path: Path) -> tuple[Path, dict]:
    if _REAL_MESH.is_file():
        pose = AP.resolve_pose(_REAL_MESH, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                               horn_design_hash="f04827bc5973")
        return _REAL_MESH, pose.to_dict()
    mesh = _write_box_mesh(tmp_path / "horn.msh")
    pose = AP.resolve_pose(mesh, cabinet=CABINET, dz_mm=0.0, clearance_mm=3.0,
                           horn_design_hash="deadbeefcafe")
    return mesh, pose.to_dict()


# --------------------------------------------------------------------------- recorded evidence


@pytest.mark.skipif(not _REAL_MESH.is_file(), reason="real full-domain horn not on disk")
def test_plan_reproduces_the_recorded_november_pose_on_the_d_cabinet() -> None:
    """The three recorded overhang poses, re-resolved on D with the real driver frames."""
    d = {"external_width_mm": 420.0, "external_height_mm": 620.0, "external_depth_mm": 420.0}
    frame12 = {"frame_od_mm": 315.2, "depth_behind_baffle_mm": 140.6, "center_y_mm": 98.0}
    frame10 = {"frame_od_mm": 261.0, "depth_behind_baffle_mm": 110.0, "center_y_mm": 179.0}

    above = AP.resolve_pose(_REAL_MESH, cabinet=d, layout=AP.LAYOUT_ABOVE, dz_mm=0.0,
                            clearance_mm=3.0, horn_design_hash="f04827bc5973",
                            driver_frame=frame12)
    assert above.dy_mm == pytest.approx(429.672787871, abs=1e-9)

    p2b = AP.resolve_pose(_REAL_MESH, cabinet=d, layout=AP.LAYOUT_SEATED_OVERHANG,
                          dz_mm=13.0, dy_mm=328.674157, clearance_mm=3.0,
                          horn_design_hash="f04827bc5973", driver_frame=frame12)
    assert p2b.clearance["status"] == "PASS"
    assert p2b.clearance["min_distance_m"] == pytest.approx(0.010440, abs=1e-6)
    assert p2b.support == "unmodeled_cantilever"

    p3 = AP.resolve_pose(_REAL_MESH, cabinet=d, layout=AP.LAYOUT_SEATED_OVERHANG,
                         dz_mm=40.0, dy_mm=328.674157, clearance_mm=3.0,
                         horn_design_hash="f04827bc5973", driver_frame=frame10)
    assert p3.clearance["min_distance_m"] == pytest.approx(0.03712, abs=1e-5)

    # The known-illegal control stays illegal when the 10" frame sits at BL's own maximum
    # legal moving-surface height (183.903 mm), where the real 261 mm frame overhangs the
    # cabinet top: the throat sits in the woofer frame plane at dz=0.
    frame10_max = {**frame10, "center_y_mm": 183.9031253995261}
    with pytest.raises(AP.PlacementIllegal, match="inside"):
        AP.resolve_pose(_REAL_MESH, cabinet=d, layout=AP.LAYOUT_SEATED_OVERHANG,
                        dz_mm=0.0, dy_mm=328.674157, clearance_mm=3.0,
                        horn_design_hash="f04827bc5973", driver_frame=frame10_max)
    # A frame-aware mount height (frame inside the 620 mm external height) is legal at dz=0.
    seated = AP.resolve_pose(_REAL_MESH, cabinet=d, layout=AP.LAYOUT_SEATED_OVERHANG,
                             dz_mm=0.0, dy_mm=328.674157, clearance_mm=3.0,
                             horn_design_hash="f04827bc5973", driver_frame=frame10)
    assert seated.clearance["status"] == "PASS"


@pytest.mark.skipif(not (_PACKET_DIR / "manifest.json").is_file(),
                    reason="the 2026-11-30 stage-plan packets are not on disk")
def test_the_emitted_packets_are_self_consistent() -> None:
    manifest = json.loads((_PACKET_DIR / "manifest.json").read_text(encoding="utf-8"))
    plans = [SP.StagePlanV1.load(_PACKET_DIR / row["file"])
             for row in manifest["packets"]]
    assert len(plans) == 3
    assert {plan.pose_geometry_id for plan in plans} == {
        plan.pose["geometry_id"] for plan in plans}
    for plan, row in zip(plans, manifest["packets"]):
        assert plan.plan_id() == row["plan_id"]
        assert plan.horn_mesh_sha256 == row["horn_mesh_sha256"]
        assert plan.bl_validation["status"] == "PASS"
        assert plan.bl_validation["clearance"]["status"] == "PASS"
        assert plan.bl_validation["panel_fit"]["feasible"] is True
    # The third packet is a second horn from a full-span saved mesh (no rebuild) whose
    # 12-point stored grid cannot satisfy the screen's 3-samples-in-band rule.
    third = manifest["packets"][2]
    assert third["horn_mesh_sha256"] == plans[2].horn_mesh_sha256
    assert plans[2].driver["screen"]["accepted"] is False
    assert plans[2].horn_mesh_path.startswith("runs/")
