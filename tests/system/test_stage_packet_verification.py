"""P0 stage-packet verification (reaudit 2026-12-14, senior corrections 1-3).

* The inspector rebuilds the woofer frame from independently verified driver
  geometry + the declared mounting position; a packet resolved without
  driver_frame can no longer pass merely by omitting the frame check.
* The declared placement policy is reconstructed from its values and its
  digest independently verified -- including against a resealed forgery.
* Mechanically failed preview variants are retained for research but can
  never become the representative; UNPROVEN variants stay eligible with
  explicit qualification, and cone shadow remains diagnostic only.
"""
from __future__ import annotations

import copy
import hashlib
import shutil
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.system import assembly_pose as AP
from hornlab_search.system import contracts as C
from hornlab_search.system import drivers as _drivers
from hornlab_search.system import stage_plan as SP
from hornlab_search.system.preview_identity import inspect_stage_plan
from hornlab_search.system.placement.contract import (
    PlacementPolicyError,
    freestanding_policy,
    policy_from_record,
)

REPO = Path(__file__).resolve().parents[2]
CABINET = {"external_width_mm": 320.0, "external_height_mm": 500.0,
           "external_depth_mm": 360.0}
FRAME = {"frame_od_mm": 315.2, "depth_behind_baffle_mm": 140.6,
         "center_y_mm": 98.0}
POLICY = freestanding_policy(dz_bounds_mm=(-100.0, 100.0),
                             dy_bounds_mm=(-500.0, 1000.0))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_box_mesh(path: Path, *, half: float = 0.1, depth: float = 0.2) -> Path:
    import meshio
    path.parent.mkdir(parents=True, exist_ok=True)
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


def _packet(tmp_path: Path, *, dy_mm: float, dz_mm: float,
            layout: str = "seated_overhang", with_frame: bool = True,
            frame: dict | None = None, with_policy: bool = False) -> dict:
    mesh = _write_box_mesh(tmp_path / "stage/horn.msh")
    pose = AP.resolve_pose(
        mesh, cabinet=CABINET, layout=layout, dy_mm=dy_mm, dz_mm=dz_mm,
        clearance_mm=3.0, horn_design_hash="deadbeefcafe",
        driver_frame=(frame or FRAME) if with_frame else None,
        placement_policy=POLICY.to_dict() if with_policy else None).to_dict()
    for sub in ("driver_ts", "driver_geometry"):
        target = tmp_path / "examples/systems" / sub / "faitalpro_12pr300.yaml"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / "examples/systems" / sub / "faitalpro_12pr300.yaml",
                    target)
    ts = yaml.safe_load((tmp_path / "examples/systems/driver_ts"
                         / "faitalpro_12pr300.yaml").read_text(encoding="utf8"))
    doc = _drivers.load_driver_geometry(
        tmp_path / "examples/systems/driver_geometry/faitalpro_12pr300.yaml")
    driver = {
        "driver_yaml": "examples/systems/driver_ts/faitalpro_12pr300.yaml",
        "geometry_yaml": "examples/systems/driver_geometry/faitalpro_12pr300.yaml",
        "model_fidelity": "T_S_SCREEN", "sd_cm2": ts["sd_cm2"],
        "frame_od_mm": doc.geometry.frame_od_mm,
        "area_equivalent": False, "throat_driver": "UNMODELLED_1IN_EXIT",
        "t_s": ts,
    }
    cabinet = {**CABINET, "wall_mm": 18.0, "net_volume_l": 42.0,
               "port_length_mm": 220.0, "port_area_m2": 0.002827433388}
    mesh_rel = "stage/horn.msh"
    kwargs = dict(
        candidate_id="0123456789abcdef", asset_id="fedcba9876543210",
        horn_physical_solve_id="99e3e30d7f22215d",
        horn_mesh_sha256=_sha256(mesh), horn_design_hash="deadbeefcafe",
        horn_mesh_path=mesh_rel, source_group="SD1D1001",
        full_domain_mesh_path=mesh_rel, full_domain_group="fixture",
        cabinet=cabinet, cabinet_overrides={}, pose=pose,
        pose_geometry_id=pose["geometry_id"], driver=driver,
        bl_validation={"status": "PASS", "clearance": dict(pose["clearance"]),
                       "min_clearance_mm": float(
                           pose.get("achieved_clearance_mm") or 3.0),
                       "case_state": "PLANNED_NOT_STAGED"},
        case_dir="system_runs/system/exp/case",
        spec_id=SP.stage_spec_id(
            source_group="SD1D1001", horn_mesh_sha256=_sha256(mesh),
            cabinet=cabinet, cabinet_overrides={}, driver=driver,
            full_domain_group="fixture"),
    )
    plan = SP.StagePlanV1(**kwargs)
    return {"root": tmp_path, "mesh": mesh, "plan": plan,
            "payload": dict(plan.to_dict(), plan_id=plan.plan_id())}


def _reseal(payload: dict) -> dict:
    payload.pop("plan_id", None)
    payload["plan_id"] = SP.StagePlanV1.from_dict(payload).plan_id()
    return payload


def test_valid_freestanding_packet_inspects_with_verified_frame_and_policy(tmp_path):
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=20.0,
                     layout="freestanding", with_policy=True)
    checked = inspect_stage_plan(tmp_path, packet["payload"])
    assert checked["dispatch_allowed"] is False
    assert checked["driver_frame_verified"]["frame_od_mm"] == 315.2
    assert checked["driver_frame_verified"]["center_y_mm"] == 98.0
    assert checked["placement_policy"]["digest"] == POLICY.digest()
    assert checked["placement_policy"]["id"] == POLICY.id


def test_intersecting_horn_refused_even_when_packet_omitted_driver_frame(tmp_path):
    # Resolved cabinet-only at dz=0 (legal vs cabinet), but the rear face sits
    # in the verified woofer-frame plane.  Declaring the (verified) frame in
    # the packet must make the inspector refuse it on physical grounds --
    # the old frame-free re-resolution accepted this pose.
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=0.0, with_frame=False)
    payload = copy.deepcopy(packet["payload"])
    payload["pose"]["detail"]["driver_frame"] = dict(FRAME)
    resealed = _reseal(payload)
    with pytest.raises(AP.PlacementIllegal):
        inspect_stage_plan(tmp_path, resealed)


def test_missing_driver_frame_declaration_is_refused(tmp_path):
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=20.0, with_frame=False)
    with pytest.raises(ValueError, match="lacks declared driver frame"):
        inspect_stage_plan(tmp_path, packet["payload"])


def test_stored_frame_disagreeing_with_verified_geometry_is_refused(tmp_path):
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=20.0,
                     frame={**FRAME, "frame_od_mm": 999.0})
    with pytest.raises(ValueError, match="does not match verified driver geometry"):
        inspect_stage_plan(tmp_path, packet["payload"])


def test_altered_policy_values_refused_despite_recomputed_outer_seal(tmp_path):
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=20.0,
                     layout="freestanding", with_policy=True)
    payload = copy.deepcopy(packet["payload"])
    payload["pose"]["detail"]["placement_policy"]["values"]["c_req_mm"] = 3.5

    def attempt():
        resealed = _reseal(copy.deepcopy(payload))
        return inspect_stage_plan(tmp_path, resealed)

    with pytest.raises((ValueError, C.DataQualityError),
                       match="placement policy"):
        attempt()


def test_forged_policy_digest_refused_by_reconstruction(tmp_path):
    packet = _packet(tmp_path, dy_mm=353.0, dz_mm=20.0,
                     layout="freestanding", with_policy=True)
    payload = copy.deepcopy(packet["payload"])
    # Digest correctly recomputed for the altered values: reconstruction now
    # passes, but the pose geometry was resolved under the original policy,
    # so the inspector's exact re-resolution must refuse it.
    import dataclasses
    forged = dataclasses.replace(POLICY, c_req_mm=3.5).to_dict()
    payload["pose"]["detail"]["placement_policy"] = forged
    resealed = _reseal(payload)
    with pytest.raises(ValueError, match="stage pose no longer matches"):
        inspect_stage_plan(tmp_path, resealed)


def test_policy_record_reconstruction_roundtrip_and_tamper() -> None:
    record = POLICY.to_dict()
    assert policy_from_record(record).digest() == POLICY.digest()
    tampered = copy.deepcopy(record)
    tampered["values"]["dz_bounds_mm"] = [-999.0, 100.0]
    with pytest.raises(PlacementPolicyError, match="digest mismatch"):
        policy_from_record(tampered)


# ---------------------------------------------------------------------------
# Representative eligibility (fixed_preview): FAIL retained, never selected.

def test_failed_variant_retained_but_never_representative(monkeypatch, tmp_path):
    from hornlab_search.system import fixed_preview as P

    source = P.W.REPO_ROOT / "examples/systems"
    driver_id = "faitalpro_10pr320"
    for sub in ("driver_ts", "driver_geometry"):
        folder = tmp_path / "examples/systems" / sub
        folder.mkdir(parents=True)
        shutil.copy(source / sub / f"{driver_id}.yaml", folder)
    spec = yaml.safe_load(
        (source / "two_way_80x50_700_research.yaml").read_text())
    run = tmp_path / "runs/old/fixture"
    d = run / "designs/abcdef123456"
    d.mkdir(parents=True)
    (d / "status.json").write_text(
        '{"ok":true,"key":"abcdef123456-123456789abc-abcdefabcdef"}')
    (d / "design.json").write_text('{"family":"fixture"}')
    (run / "run.json").write_text('{"family":"fixture"}')
    h, depth = 0.1, 0.14
    points = [(-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0),
              (-h, -h, depth), (h, -h, depth), (h, h, depth), (-h, h, depth)]
    triangles = [(1, 3, 2), (1, 4, 3), (5, 6, 8), (5, 8, 7),
                 (1, 2, 6), (1, 6, 5), (2, 4, 8), (2, 8, 6),
                 (4, 3, 7), (4, 7, 8), (3, 1, 5), (3, 5, 7)]
    lines = ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$Nodes",
             str(len(points))]
    lines += [f"{i + 1} {p[0]} {p[1]} {p[2]}" for i, p in enumerate(points)]
    lines += ["$EndNodes", "$Elements", str(len(triangles))]
    lines += [f"{i + 1} 2 2 1 1 1 {a} {b} {c}"
              for i, (a, b, c) in enumerate(triangles)]
    lines += ["$EndElements"]
    (d / "mesh.msh").write_text("\n".join(lines) + "\n")
    f = np.arange(400., 1601., 100.)
    a = np.arange(-30., 31., 5.)
    spl = np.zeros((len(f), len(a)))
    np.savez(d / "response.npz", freqs_hz=f, h_angles_deg=a,
             v_angles_deg=a, spl_h_db=spl, spl_v_db=spl,
             p_h=spl.astype(complex), p_v=spl.astype(complex))

    real_panel_pose = P.panel_pose

    def failing_cone_pose(envelope, driver, box, ranges, *, profile="legacy_flush"):
        pose = real_panel_pose(envelope, driver, box, ranges, profile=profile)
        if profile == "freestanding":
            for variant in pose["variants"]:
                if variant["name"] == "cone_overlap_candidate":
                    variant["status"] = "FAIL"  # mechanically failed
        return pose

    monkeypatch.setattr(P, "panel_pose", failing_cone_pose)
    out = P.preview(tmp_path, dict(run="old/fixture", design=d.name, spec=spec))
    row, = out["drivers"]
    # Failed cone variants retained for research...
    assert any(b["pose"].get("variant_name") == "cone_overlap_candidate"
               and b["pose"]["status"] == "FAIL" for b in row["boxes"])
    assert row["counts"].get("eligible", 0) < len(row["boxes"])
    # ...but never selected; the closest eligible (UNPROVEN) variant wins.
    rep = row["representative"]
    assert rep is not None
    assert rep["pose"]["status"] != "FAIL"
    assert rep["pose"]["variant_name"] == "forward_below_top"
    assert rep["pose"]["qualification"]["excursion_status"] == "UNPROVEN"
    assert rep["pose"]["qualification"]["support_status"] == "UNPROVEN"
