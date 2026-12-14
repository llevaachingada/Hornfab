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

The exact-control section starts from one clean packet the inspector accepts, deep-copies
it, mutates exactly one semantic field, rebuilds ``StagePlanV1`` and recomputes ``plan_id``
(``spec_id`` only where the mutation joins the spec). Re-sealing is a *test technique*: it
lets a control reach the predicate it names instead of dying on the plan-id binding, and it
is not permission to accept a resealed packet. Each control asserts the exact exception
type and reason, and the join controls prove zero dispatch with injected spies.

No solver, no Boundary Lab, no mesh generation: the pose fixtures are a small closed box
written with meshio, exactly as the existing assembly-pose tests do.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any, Mapping

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.system import assembly_pose as AP  # noqa: E402
from hornlab_search.system import bass_reference, contracts as C  # noqa: E402
from hornlab_search.system import preview_identity as PI  # noqa: E402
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
    # Resolved WITH the declared driver frame (12PR300 geometry used by
    # _plan_kwargs): the stage inspector independently rebuilds and checks
    # this frame, so a frame-free fixture pose is no longer inspectable.
    pose = AP.resolve_pose(
        mesh, cabinet=CABINET, dz_mm=20.0, dy_mm=353.0, clearance_mm=3.0,
        horn_design_hash="deadbeefcafe",
        driver_frame={"frame_od_mm": 315.2, "depth_behind_baffle_mm": 140.6,
                      "center_y_mm": 98.0})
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


def test_dry_stage_evidence_checks_source_bytes_and_pose(synthetic_pose, tmp_path):
    import shutil
    import yaml
    from hornlab_search.system.preview_identity import inspect_stage_plan

    mesh, pose = synthetic_pose
    args = _plan_kwargs(mesh, pose)
    driver = args["driver"]
    driver["geometry_yaml"] = driver["driver_yaml"].replace("driver_ts", "driver_geometry")
    for name in ("geometry_yaml", "driver_yaml"):
        path = tmp_path / driver[name]
        path.parent.mkdir(parents=True)
        shutil.copy(REPO / driver[name], path)
    ts = tmp_path / driver["driver_yaml"]
    driver["t_s"] = yaml.safe_load(ts.read_text(encoding="utf8"))
    driver.update(sd_cm2=driver["t_s"]["sd_cm2"], frame_od_mm=driver["t_s"]["frame_od_mm"])
    args.update(full_domain_mesh_path=mesh.as_posix(), full_domain_group="fixture")
    args["spec_id"] = SP.stage_spec_id(**{k: args[k] for k in (
        "source_group", "horn_mesh_sha256", "cabinet", "cabinet_overrides", "driver",
        "full_domain_group")})
    plan = SP.StagePlanV1(**args)
    data = dict(plan.to_dict(), plan_id=plan.plan_id())
    checked = inspect_stage_plan(tmp_path, data)
    assert checked["dispatch_allowed"] is False and checked["plan_id"] == plan.plan_id()
    with pytest.raises(ValueError, match="frozen"):
        inspect_stage_plan(tmp_path, data, expected_sha256="0" * 64)
    altered = plan.to_dict()
    altered["pose"]["transform_m"][1][3] += 1e-8
    altered["plan_id"] = SP.StagePlanV1.from_dict(altered).plan_id()
    with pytest.raises(ValueError, match="pose"):
        inspect_stage_plan(tmp_path, altered)
    mesh.write_bytes(mesh.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="mesh mismatch"):
        inspect_stage_plan(tmp_path, data)


# --------------------------------------------------------------------------- exact B2 controls


def _packet_spec(payload: Mapping[str, Any]) -> str:
    return SP.stage_spec_id(**{k: payload[k] for k in (
        "source_group", "horn_mesh_sha256", "cabinet", "cabinet_overrides", "driver",
        "full_domain_group")})


def _reseal(payload: dict, *, spec: bool) -> dict:
    """Recompute the declared identities a control needs to reach the check it names."""
    payload.pop("plan_id", None)
    if spec:
        payload["spec_id"] = _packet_spec(payload)
    payload["plan_id"] = SP.StagePlanV1.from_dict(payload).plan_id()
    return payload


@pytest.fixture()
def clean_packet(tmp_path: Path) -> dict:
    """One packet the inspector accepts, carrying its own driver YAML and full-domain mesh."""
    mesh = _write_box_mesh(tmp_path / "horn.msh")
    # Declared driver frame required: the inspector rebuilds the frame from
    # verified geometry and this mounting position (dz=20 keeps the horn
    # 20 mm clear of the frame plane).
    pose = AP.resolve_pose(
        mesh, cabinet=CABINET, dz_mm=20.0, dy_mm=353.0, clearance_mm=3.0,
        horn_design_hash="deadbeefcafe",
        driver_frame={"frame_od_mm": 315.2, "depth_behind_baffle_mm": 140.6,
                      "center_y_mm": 98.0}).to_dict()
    args = _plan_kwargs(mesh, pose)
    driver = args["driver"]
    driver["geometry_yaml"] = driver["driver_yaml"].replace("driver_ts", "driver_geometry")
    for name in ("geometry_yaml", "driver_yaml"):
        target = tmp_path / driver[name]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / driver[name], target)
    driver["t_s"] = yaml.safe_load((tmp_path / driver["driver_yaml"]).read_text(encoding="utf8"))
    driver["sd_cm2"] = driver["t_s"]["sd_cm2"]
    driver["frame_od_mm"] = driver["t_s"]["frame_od_mm"]
    args.update(full_domain_mesh_path=mesh.as_posix(), full_domain_group="fixture")
    args["spec_id"] = _packet_spec(args)
    plan = SP.StagePlanV1(**args)
    return {"root": tmp_path, "mesh": mesh, "plan": plan,
            "payload": dict(plan.to_dict(), plan_id=plan.plan_id()),
            "resolve": {"cabinet": CABINET, "dz_mm": 20.0, "dy_mm": 353.0,
                        "clearance_mm": 3.0,
                        "horn_design_hash": "deadbeefcafe",
                        "driver_frame": {"frame_od_mm": 315.2,
                                         "depth_behind_baffle_mm": 140.6,
                                         "center_y_mm": 98.0}}}


@pytest.fixture()
def join_spies(monkeypatch):
    """Inject the capability probe and inspector; tripwire every dispatch path."""
    import subprocess as subprocess_module

    from hornlab_search.system.boundarylab import probe as bl_probe
    from hornlab_search.system.boundarylab import stage as bl_stage

    tool_dir = REPO / "tools" / "analysis"
    if str(tool_dir) not in sys.path:
        sys.path.insert(0, str(tool_dir))
    import rev6_b2_join as join  # noqa: PLC0415 - the tool is a script, not a package

    calls = {"probe": 0, "inspect": 0, "dispatch": 0}

    def fake_probe():
        calls["probe"] += 1
        return bl_probe.BLProbeResult(found=True, roots=(), capability_missing=())

    def spy_inspect(root, payload, **kwargs):
        calls["inspect"] += 1
        return PI.inspect_stage_plan(root, payload, **kwargs)

    def forbidden(*_args, **_kwargs):
        calls["dispatch"] += 1
        raise AssertionError("the dry join must never stage, solve or dispatch")

    monkeypatch.setattr(join, "probe_boundarylab", fake_probe)
    monkeypatch.setattr(join, "inspect_stage_plan", spy_inspect)
    for name in ("stage_horn_project", "stage_reference_project", "_stage"):
        monkeypatch.setattr(bl_stage, name, forbidden)
    monkeypatch.setattr(subprocess_module, "run", forbidden)
    monkeypatch.setattr(subprocess_module, "Popen", forbidden)
    return join, calls


def _mut_stale_spec(packet: dict) -> bool:
    packet["payload"]["spec_id"] = "0" * 16
    return False


def _mut_missing_mesh(packet: dict) -> bool:
    packet["payload"]["horn_mesh_path"] = "scratch/does_not_exist/mesh.msh"
    return False


def _mut_mesh_bytes(packet: dict) -> bool:
    packet["mesh"].write_bytes(packet["mesh"].read_bytes() + b"\n")
    return False


def _mut_wrong_driver_yaml(packet: dict) -> bool:
    wrong = packet["payload"]["driver"]["driver_yaml"].replace(
        "faitalpro_12pr300", "faitalpro_10pr320")
    target = packet["root"] / wrong
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / wrong, target)
    packet["payload"]["driver"]["driver_yaml"] = wrong
    return True


def _mut_illegal_pose(packet: dict) -> bool:
    pose = packet["payload"]["pose"]
    dy = float(pose["dy_mm"])
    pose.update(dx_mm=0.0, dy_mm=dy, dz_mm=6000.0, translation_mm=[0.0, dy, 6000.0])
    pose["transform_m"] = [
        [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, dy / 1e3],
        [0.0, 0.0, 1.0, 6.0], [0.0, 0.0, 0.0, 1.0]]
    return False


_EVIDENCE_CONTROLS = [
    pytest.param(_mut_stale_spec, ValueError, "stale stage spec", id="stale-spec"),
    pytest.param(_mut_missing_mesh, ValueError, "mesh evidence missing", id="missing-mesh"),
    pytest.param(_mut_mesh_bytes, ValueError,
                 "mesh mismatch or distinct full-domain join unsupported", id="mesh-byte-change"),
    pytest.param(_mut_wrong_driver_yaml, ValueError, "driver evidence mismatch",
                 id="wrong-driver-yaml"),
    pytest.param(_mut_illegal_pose, AP.PlacementIllegal, "pose offset exceeds",
                 id="illegal-pose"),
]


def test_exact_controls_start_from_a_packet_the_inspector_accepts(
        clean_packet: dict, join_spies) -> None:
    """The positive control first: this packet is accepted, and the join never dispatches."""
    join, calls = join_spies
    checked = PI.inspect_stage_plan(clean_packet["root"], clean_packet["payload"])
    assert type(checked) is dict
    assert checked["status"] == "DRY_EVIDENCE_ONLY"
    assert checked["dispatch_allowed"] is False
    assert checked["backend_validated"] is False
    assert len(checked["evidence_sha256"]) == 64
    assert checked["plan_id"] == clean_packet["payload"]["plan_id"]

    row = join.join_one(clean_packet["root"], clean_packet["payload"])
    assert row["dispatch_allowed"] is False
    assert "NO_CASE_FOR_PLAN" in row["blockers"]
    assert "DRY_EVIDENCE_ONLY" in row["blockers"]
    assert calls["dispatch"] == 0
    assert calls["probe"] == 1 and calls["inspect"] == 1


@pytest.mark.parametrize("mutate,expected,reason", _EVIDENCE_CONTROLS)
def test_one_semantic_mutation_is_refused_with_its_exact_reason(
        clean_packet: dict, mutate, expected, reason) -> None:
    joins_spec = mutate(clean_packet)
    payload = _reseal(clean_packet["payload"], spec=joins_spec)
    # The control really is coherent: the declared plan_id matches the mutated body.
    assert payload["plan_id"] == SP.StagePlanV1.from_dict(payload).plan_id()

    with pytest.raises(expected) as info:
        PI.inspect_stage_plan(clean_packet["root"], payload)
    assert type(info.value) is expected, f"{type(info.value).__name__}: {info.value}"
    assert reason in str(info.value), str(info.value)


def test_a_schema_invalid_packet_is_refused_before_any_byte_is_read(
        clean_packet: dict, monkeypatch) -> None:
    """Schema tier: the packet never becomes a plan, so no evidence file is opened."""
    payload = copy.deepcopy(clean_packet["payload"])
    payload["surprise"] = 1

    def forbidden(*_args, **_kwargs):
        raise AssertionError("evidence bytes were read for a schema-invalid packet")

    monkeypatch.setattr(PI, "_files_digest", forbidden)
    with pytest.raises(C.DataQualityError) as info:
        SP.StagePlanV1.from_dict(payload)
    assert type(info.value) is C.DataQualityError
    assert "unrecognised key(s) ['surprise']" in str(info.value)
    with pytest.raises(C.DataQualityError) as info:
        PI.inspect_stage_plan(clean_packet["root"], payload)
    assert type(info.value) is C.DataQualityError
    assert "unrecognised key(s) ['surprise']" in str(info.value)


def test_a_resealed_coherent_forgery_is_refused_by_the_deeper_predicate(
        clean_packet: dict) -> None:
    """Re-sealed identity is not permission: the body is still compared to source bytes."""
    payload = copy.deepcopy(clean_packet["payload"])
    payload["driver"]["t_s"] = {**payload["driver"]["t_s"], "sd_cm2": 999.0}
    payload = _reseal(payload, spec=True)
    assert payload["spec_id"] == _packet_spec(payload)
    with pytest.raises(ValueError) as info:
        PI.inspect_stage_plan(clean_packet["root"], payload)
    assert type(info.value) is ValueError
    assert "driver evidence mismatch" in str(info.value)

    payload = copy.deepcopy(clean_packet["payload"])
    payload["pose"]["transform_m"][1][3] += 1e-8
    payload = _reseal(payload, spec=False)
    assert payload["plan_id"] == SP.StagePlanV1.from_dict(payload).plan_id()
    with pytest.raises(ValueError) as info:
        PI.inspect_stage_plan(clean_packet["root"], payload)
    assert type(info.value) is ValueError
    assert "stage pose no longer matches exact geometry" in str(info.value)


def test_a_totally_resealed_forgery_needs_the_retained_frozen_digest(clean_packet: dict) -> None:
    """Change mesh bytes and re-seal every declaration: only the frozen digest refuses it."""
    baseline = PI.inspect_stage_plan(clean_packet["root"], clean_packet["payload"])
    frozen = baseline["evidence_sha256"]

    clean_packet["mesh"].write_bytes(clean_packet["mesh"].read_bytes() + b"\n")
    fresh = AP.resolve_pose(clean_packet["mesh"], **clean_packet["resolve"])
    payload = copy.deepcopy(clean_packet["payload"])
    payload["horn_mesh_sha256"] = fresh.horn_mesh_sha256
    payload["pose"] = fresh.to_dict()
    payload["pose_geometry_id"] = payload["pose"]["geometry_id"]
    payload = _reseal(payload, spec=True)
    assert payload["horn_mesh_sha256"] != baseline["files"][0]["sha256"]

    # Every declared identity is now coherent with the changed bytes, so the byte-vs-declaration
    # predicate alone cannot tell this packet from the original.
    checked = PI.inspect_stage_plan(clean_packet["root"], payload)
    assert checked["evidence_sha256"] != frozen
    assert checked["dispatch_allowed"] is False
    with pytest.raises(ValueError) as info:
        PI.inspect_stage_plan(clean_packet["root"], payload, expected_sha256=frozen)
    assert type(info.value) is ValueError
    assert "stage evidence differs from frozen request" in str(info.value)


def test_a_replay_miss_blocks_and_the_join_never_dispatches(
        clean_packet: dict, join_spies) -> None:
    join, calls = join_spies
    payload = copy.deepcopy(clean_packet["payload"])
    payload["case_dir"] = "system_runs/system/no_such_experiment/no_such_case"
    _reseal(payload, spec=False)

    row = join.join_one(clean_packet["root"], payload)
    assert row["dispatch_allowed"] is False
    assert row["case"]["contained"] is True and row["case"]["exists"] is False
    assert row["case"]["reuse"] == "none"
    assert "NO_CASE_FOR_PLAN" in row["blockers"]
    assert calls["dispatch"] == 0
    assert calls["probe"] == 1 and calls["inspect"] == 1


def test_case_reuse_is_byte_checked_and_never_claimed_from_the_label(
        clean_packet: dict, join_spies) -> None:
    """Task C: a solved label over changed mesh bytes is not reuse evidence."""
    join, calls = join_spies
    root = clean_packet["root"]
    case = root / "system_runs" / "system" / "demo_case"
    case.mkdir(parents=True)
    (case / "mesh.msh").write_bytes(b"mesh-bytes")
    (case / "fields.npz").write_bytes(b"fields-bytes")
    (case / "case.json").write_text(json.dumps({
        "status": "solved",
        "mesh": {"sha256": hashlib.sha256(b"mesh-bytes").hexdigest()},
        "solver_meta": {"angle_convention": "horizontal and vertical"},
        "drive": "unit acceleration", "frame_origin_m": [0.0, 0.0, 0.0],
        "distance_m": 10.0, "frequencies": 1}), encoding="utf-8")
    payload = copy.deepcopy(clean_packet["payload"])
    payload["case_dir"] = "system_runs/system/demo_case"
    _reseal(payload, spec=False)

    row = join.join_one(root, payload)
    assert row["case"]["solved"] is True
    assert row["case"]["reuse"] == "label-only, not verified reuse"
    assert row["case"]["byte_evidence"]["mesh_msh"] == hashlib.sha256(b"mesh-bytes").hexdigest()
    assert "CASE_NOT_SOLVED" not in row["blockers"]
    assert row["dispatch_allowed"] is False

    (case / "mesh.msh").write_bytes(b"changed-mesh")
    row = join.join_one(root, payload)
    assert row["case"]["solved"] is False
    assert row["case"]["reuse"] == "none"
    assert "CASE_NOT_SOLVED" in row["blockers"]
    assert row["dispatch_allowed"] is False
    assert calls["dispatch"] == 0


def test_case_dir_outside_the_approved_root_is_refused(
        clean_packet: dict, join_spies) -> None:
    join, calls = join_spies
    payload = copy.deepcopy(clean_packet["payload"])
    payload["case_dir"] = "../../escaped_case"
    _reseal(payload, spec=False)

    row = join.join_one(clean_packet["root"], payload)
    assert row["case"]["contained"] is False
    assert row["case"]["reuse"] == "refused"
    assert "CASE_DIR_ESCAPES_ROOT" in row["blockers"]
    assert "NO_CASE_FOR_PLAN" not in row["blockers"]
    assert row["dispatch_allowed"] is False
    assert calls["dispatch"] == 0


def test_every_resolved_stage_path_must_stay_inside_the_root(clean_packet: dict) -> None:
    """Task D: mesh, full-domain mesh and driver documents are all containment-checked."""
    edits = [
        ("horn_mesh_path",
         lambda p: p.__setitem__("horn_mesh_path", "../outside/mesh.msh"), False),
        ("full_domain_mesh_path",
         lambda p: p.__setitem__("full_domain_mesh_path", "../outside/full.msh"), False),
        ("driver.driver_yaml",
         lambda p: p["driver"].__setitem__("driver_yaml", "../outside/driver.yaml"), True),
        ("driver.geometry_yaml",
         lambda p: p["driver"].__setitem__("geometry_yaml", "../outside/geometry.yaml"), True),
    ]
    for label, edit, joins_spec in edits:
        payload = copy.deepcopy(clean_packet["payload"])
        edit(payload)
        _reseal(payload, spec=joins_spec)
        with pytest.raises(ValueError) as info:
            PI.inspect_stage_plan(clean_packet["root"], payload)
        assert type(info.value) is ValueError, label
        assert "escapes root" in str(info.value), label
