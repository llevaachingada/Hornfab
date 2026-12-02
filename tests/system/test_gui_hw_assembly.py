"""Assembly walk: pose/mesh allow-list, stage-plan join and the per-case workflow ladder.

Everything is a throwaway repository+store under ``tmp_path``: a committed example spec, one tiny
allow-listed horn mesh written with ``meshio`` (test wiring, not a mesher) and cases whose run
directories are copies of the committed BL headless fixture.  No solver, no mesher run, no GPU.

The pose JSON is hand-written here on purpose: ``hw_poses`` must reject a hand-written *identity*
(``geometry_id``/``horn_mesh_sha256``/``legal``) even when the file sits in an allowed folder.

One deliberate note: a pose that is otherwise well-formed but was resolved against another mesh is
reported by ``hw_poses`` as ``usable: false`` with an empty ``rejected_reasons`` and a ``skipped``
line naming the mesh sha — ``rejected_reasons`` is reserved for payload-level refusals, and the test
asserts exactly that instead of inventing a reason the module does not produce.

Not covered offline: a real resolved ``AssemblyPose`` from ``tools/system/pose.py`` and a real
Boundary Lab stage (both need the stage/BL lane).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.gui import data_hw_assembly as ASM  # noqa: E402
from hornlab_search.gui import data_hw_stage as HWS  # noqa: E402
from hornlab_search.system import provenance  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
COMMITTED_SPEC = REPO / HWS.DEFAULT_SPEC_REL
FIXTURE_RUN = Path(__file__).resolve().parent / "fixtures" / "bl_results" / "reference_run"

MESH_REL = "system/ref_case/horn_full/case1/mesh.msh"
KEY = "bl_src/20261119T000000Z-solved-1-aaaa"
SCREEN_KEY = "bl_src/20261119T000000Z-solved-3-cccc"
GID = "0123456789abcdef"
SCREEN_GID = "aaaabbbbccccdddd"
RUN_MANIFEST_GID = "ffffffffffffffff"


# --------------------------------------------------------------------------- fixtures

def _write_mesh(path: Path) -> Path:
    """A tiny closed box with two named 2D physical groups (test wiring only, not a mesher)."""
    import meshio

    h = 0.1
    points = np.array([
        [-h, -h, -h], [h, -h, -h], [h, h, -h], [-h, h, -h],
        [-h, -h, h], [h, -h, h], [h, h, h], [-h, h, h],
    ], dtype=float)
    wall = [(0, 2, 1), (0, 3, 2), (0, 4, 7), (0, 7, 3), (1, 2, 6), (1, 6, 5),
            (0, 1, 5), (0, 5, 4), (3, 6, 2), (3, 7, 6)]
    throat = [(4, 5, 6), (4, 6, 7)]
    tris = np.array(wall + throat, dtype=np.int64)
    tags = np.array([1] * len(wall) + [2] * len(throat), dtype=np.int32)
    field = {"horn_wall": [1, 2], "horn_throat": [2, 2]}
    mesh = meshio.Mesh(points=points, cells=[("triangle", tris)],
                       cell_data={"gmsh:physical": [tags]}, field_data=field)
    path.parent.mkdir(parents=True, exist_ok=True)
    meshio.write(path, mesh, file_format="gmsh22", binary=False)
    return path


def _pose(mesh_sha: str, *, gid: str = GID, legal: bool = True,
          clearance: str = "PASS") -> dict:
    """A complete ``horn_cabinet_pose_v1`` payload (the shape ``data_hw_stage`` validates)."""
    return {
        "kind": "horn_cabinet_pose_v1",
        "geometry_id": gid,
        "layout": "side",
        "legal": legal,
        "ok": True,
        "support": "floor",
        "translation_mm": [0.0, 0.0, 20.0],
        "dx_mm": 0.0, "dy_mm": 0.0, "dz_mm": 20.0,
        "clearance_mm": 1.0,
        "clearance": {"status": clearance, "aabb_gap_m": 0.001},
        "cabinet_dims_mm": [371.2, 800.0, 500.0],
        "horn_mesh_sha256": mesh_sha,
    }


def _stage_case(store: Path, key: str, *, gid: str, screen_id: str | None = None,
                driver_m: float = 0.146, port_m2: float = 0.0012) -> Path:
    """A staged+solved case: stage manifest with a spec, plus a copy of the fixture run.

    The copied run manifest carries a *different* pose geometry id on purpose, so a reader that
    picked ``case/run/manifest.json`` instead of ``case/manifest.json`` would be visible.
    """
    case = store / "system" / key
    case.mkdir(parents=True)
    spec = {
        "pose": {"geometry_id": gid, "layout": "side", "legal": True, "support": "floor",
                 "translation_mm": [0.0, 0.0, 20.0], "clearance_mm": 1.0,
                 "cabinet_dims_mm": [371.2, 800.0, 500.0]},
        "horn": {"mesh_path": MESH_REL, "source_group": "horn_throat",
                 "translation_mm": [0.0, 0.0, 20.0]},
        "overrides": {"driver_diameter_m": driver_m, "port_area_m2": port_m2,
                      "port_length_m": 0.15},
    }
    if screen_id is not None:
        spec["screen_id"] = screen_id
        spec["candidate_id"] = f"candidate-from-{screen_id}"
    provenance.write_manifest(case, {
        "kind": "bl_stage_horn_project",
        "result": {"ok": True},
        "validate": {"valid": True, "returncode": 0,
                     "parsed": {"solve_kind": "exterior_bem",
                                "backend_requested": "beat_cpu"}},
        "spec": spec,
    })
    shutil.copytree(FIXTURE_RUN, case / "run")
    run_manifest = case / "run" / "manifest.json"
    body = json.loads(run_manifest.read_text(encoding="utf-8"))
    body["pose"] = {"geometry_id": RUN_MANIFEST_GID}
    run_manifest.write_text(json.dumps(body, indent=2), encoding="utf-8")
    return case


@pytest.fixture()
def store_env(tmp_path: Path):
    root = tmp_path / "repo"
    (root / "examples" / "systems").mkdir(parents=True)
    if COMMITTED_SPEC.is_file():
        shutil.copyfile(COMMITTED_SPEC, root / HWS.DEFAULT_SPEC_REL)
    store = root / "system_runs"
    mesh = _write_mesh(store / MESH_REL)
    sha = hashlib.sha256(mesh.read_bytes()).hexdigest()
    return SimpleNamespace(root=root, store=store, mesh_rel=MESH_REL, mesh_sha=sha)


@pytest.fixture()
def poses_env(store_env):
    poses = store_env.store / "poses_test"
    poses.mkdir(parents=True)
    (poses / "fits.json").write_text(json.dumps(_pose(store_env.mesh_sha)), encoding="utf-8")
    (poses / "other_mesh.json").write_text(
        json.dumps(_pose("ef" * 32, gid="fedcba9876543210")), encoding="utf-8")
    (poses / "hand_written.json").write_text(
        json.dumps(_pose(store_env.mesh_sha, gid="NOT-HEX")), encoding="utf-8")
    (poses / "illegal.json").write_text(
        json.dumps(_pose(store_env.mesh_sha, gid="1111222233334444", legal=False)),
        encoding="utf-8")
    (poses / "clearance_fail.json").write_text(
        json.dumps(_pose(store_env.mesh_sha, gid="2222333344445555", clearance="FAIL")),
        encoding="utf-8")
    return store_env


@pytest.fixture()
def staged_env(store_env):
    _stage_case(store_env.store, KEY, gid=GID)
    _stage_case(store_env.store, SCREEN_KEY, gid=SCREEN_GID, screen_id="screen-0007")
    plans = store_env.store / "stage_plans_night"
    plans.mkdir(parents=True)
    packet = {
        "kind": "system.stage_plan_v1",
        "plan_id": "plan-match",
        "candidate_id": "cand-match",
        "asset_id": "asset-1",
        "spec_id": "spec-1",
        "horn_design_hash": "ab" * 8,
        "horn_physical_solve_id": "solve-1",
        "horn_mesh_sha256": store_env.mesh_sha,
        "horn_mesh_path": MESH_REL,
        "source_group": "horn_throat",
        "cabinet": {"external_width_mm": 371.2},
        "cabinet_overrides": {"driver_diameter_m": 0.146, "port_area_m2": 0.0012},
        "pose": _pose(store_env.mesh_sha),
        "pose_geometry_id": GID,
        "driver": {"frame_od_mm": 146.0},
        "bl_validation": {"valid": True},
        "case_dir": f"system/{KEY}",
    }
    (plans / "match.json").write_text(json.dumps(packet), encoding="utf-8")
    (plans / "driver_differs.json").write_text(json.dumps({
        **packet,
        "plan_id": "plan-driver-differs",
        "candidate_id": "cand-driver-differs",
        "cabinet_overrides": {"driver_diameter_m": 0.200, "port_area_m2": 0.0012},
    }), encoding="utf-8")
    return store_env


# --------------------------------------------------------------------------- 1. pose / mesh

def test_a_pose_is_usable_only_for_the_allow_listed_mesh_it_was_resolved_on(poses_env) -> None:
    out = ASM.hw_poses(poses_env.root, poses_env.store)

    assert [m["rel"] for m in out["meshes"]] == [MESH_REL]
    mesh = out["meshes"][0]
    assert mesh["sha256"] == poses_env.mesh_sha
    assert mesh["groups"] == ["horn_throat", "horn_wall"]   # read from the file, not a string
    assert mesh["triangles"] == 12

    by_id = {row["geometry_id"]: row for row in out["poses"]}
    fits = by_id[GID]
    assert fits["usable"] is True and fits["usable_for_meshes"] == [MESH_REL]
    assert fits["rel"] == "poses_test/fits.json"
    assert fits["clearance_status"] == "PASS" and fits["rejected_reasons"] == []

    other = by_id["fedcba9876543210"]
    assert other["usable"] is False and other["usable_for_meshes"] == []
    assert other["horn_mesh_sha256"] == "ef" * 32
    # a mesh mismatch is a stage-list fact, not a payload-level rejection reason
    assert other["rejected_reasons"] == []
    assert any("not an allow-listed stage mesh" in line and "poses_test/other_mesh.json" in line
               for line in out["skipped"])
    assert out["usable_count"] == 1


def test_a_hand_written_identity_or_an_illegal_pose_is_never_usable(poses_env) -> None:
    out = ASM.hw_poses(poses_env.root, poses_env.store)
    by_id = {row["geometry_id"]: row for row in out["poses"]}

    hand = by_id["NOT-HEX"]
    assert hand["usable"] is False
    assert any("geometry_id is not a 16-hex" in reason for reason in hand["rejected_reasons"])

    illegal = by_id["1111222233334444"]
    assert illegal["legal"] is False and illegal["usable"] is False
    assert any("illegal" in reason for reason in illegal["rejected_reasons"])
    # still reported (never hidden) even when the mesh would have matched
    assert illegal["usable_for_meshes"] == [MESH_REL]
    assert any(line.startswith("poses_test/illegal.json:") for line in out["skipped"])

    # the staged clearance gate is re-checked here, exactly as data_hw_stage re-checks it
    failing = by_id["2222333344445555"]
    assert failing["clearance_status"] == "FAIL" and failing["usable"] is False
    assert any("clearance status is 'FAIL'" in reason for reason in failing["rejected_reasons"])
    assert out["usable_count"] == 1


# --------------------------------------------------------------------------- 2. plan join

def test_a_packet_joins_a_case_only_on_exact_pose_driver_and_port(staged_env) -> None:
    out = ASM.hw_stage_plans(staged_env.root, staged_env.store)

    plans = {row["plan_id"]: row for row in out["plans"]}
    match = plans["plan-match"]
    differ = plans["plan-driver-differs"]

    assert match["staged_case_key"] == KEY
    assert differ["staged_case_key"] is None          # same pose, different driver diameter
    assert differ["pose_geometry_id"] == match["pose_geometry_id"]

    assert out["joined_count"] == 1
    assert out["stageable_count"] == 2                # both meshes are allow-listed+grouped
    assert match["stageable"] is True and match["mesh_rel"] == MESH_REL
    assert match["blockers"] == []
    assert match["pose_usable"] is True
    assert match["source_group"] == "horn_throat"
    assert match["cabinet_overrides"]["driver_diameter_m"] == 0.146

    assert [c["key"] for c in out["cases"]] == [KEY, SCREEN_KEY]
    assert out["allow_listed_meshes"][0]["sha256"] == staged_env.mesh_sha


# --------------------------------------------------------------------------- 3. workflow

def test_case_steps_reports_the_done_ladder_and_names_the_missing_screen(staged_env) -> None:
    out = ASM.hw_case_steps(staged_env.root, staged_env.store, KEY)

    states = {step["id"]: step["state"] for step in out["steps"]}
    assert out["order"] == list(ASM.STEP_ORDER)
    for step_id in ("saved", "plan_resolved", "staged", "validated", "solved"):
        assert states[step_id] == "done", (step_id, states)
    assert states["screened"] == "not_recorded"

    screened = next(step for step in out["steps"] if step["id"] == "screened")
    assert screened["blockers"] == ["no screen_id / candidate_id in the case manifest"]
    assert out["blockers"]                       # non-empty for a directly staged case
    assert any("no screen_id / candidate_id" in blocker for blocker in out["blockers"])

    # a solved case with no stored record is blocked at calibration, not silently green
    assert states["calibrated"] == "blocked"
    assert states["crossover_study"] == "blocked"
    assert out["furthest"] == "solved"
    assert out["blocked_now"] == "screened"      # the first rung without evidence
    assert out["packet"]["plan_id"] == "plan-match"


def test_case_steps_marks_screened_done_when_the_spec_carries_a_screen(staged_env) -> None:
    out = ASM.hw_case_steps(staged_env.root, staged_env.store, SCREEN_KEY)

    states = {step["id"]: step["state"] for step in out["steps"]}
    assert states["screened"] == "done"
    screened = next(step for step in out["steps"] if step["id"] == "screened")
    assert screened["evidence"]["screen_id"] == "screen-0007"
    assert screened["evidence"]["candidate_id"] == "candidate-from-screen-0007"
    assert screened["blockers"] == []
    assert not any("no screen_id / candidate_id" in blocker for blocker in out["blockers"])


def test_case_steps_reads_pose_identity_from_the_stage_manifest_not_the_run(staged_env) -> None:
    case = staged_env.store / "system" / KEY
    run_manifest = json.loads((case / "run" / "manifest.json").read_text(encoding="utf-8"))
    assert run_manifest["pose"]["geometry_id"] == RUN_MANIFEST_GID   # the trap is on disk

    out = ASM.hw_case_steps(staged_env.root, staged_env.store, KEY)

    assert out["pose"]["geometry_id"] == GID
    assert out["pose"]["layout"] == "side"
    assert out["pose"]["support"] == "floor"
    assert out["source_group"] == "horn_throat"
    assert out["driver"]["driver_diameter_m"] == 0.146
    assert out["driver"]["port_area_m2"] == 0.0012
    assert out["steps"][2]["id"] == "plan_resolved"
    assert out["steps"][2]["evidence"]["geometry_id"] == GID
