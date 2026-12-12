"""CPU tests for the sys-block leader adapter (identity, ambiguity, pose, skip rules).

No GPU, mesher or native marker: every test uses synthetic run/case trees and pure helpers.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "docs" / "evidence" / "sys_block_2026-12-11"))

import library_leaders as L  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _design(run_dir: Path, family: str = "FREEFORM", params: dict | None = None) -> tuple[str, dict]:
    from hornlab_search.types import Design
    params = dict(params or {"g_L_mm": 260.0, "g_a_h_deg": 35.0})
    design_hash = Design(family=family, params=params).hash()
    target = run_dir / "designs" / design_hash
    target.mkdir(parents=True, exist_ok=True)
    (target / "design.json").write_text(json.dumps({
        "design_hash": design_hash, "family": family, "params": params,
    }), encoding="utf-8")
    return design_hash, params


def _box_parameters() -> dict:
    return {
        "cap_diameter_m": 0.05, "cone_depth_m": 0.04, "depth_m": 0.42,
        "height_m": 0.62, "width_m": 0.42, "wall_m": 0.018,
        "port_area_m2": 0.002827433388, "port_length_m": 0.22, "port_nr": 0.12,
        "driver_diameter_m": 0.21019374919894776, "driver_y_m": 0.179,
    }


def _make_library(tmp_path: Path, *, solved: bool = True, pose=(0.0, 0.0),
                  cabinet_epw: float | None = 6.0, scalar_epw: float = 8.0,
                  box: str = "12in", entry_id: str = "TEST", design_hash: str = "0123456789ab",
                  include_horn_epw: bool = True,
                  include_distance: bool = True) -> tuple[L.LibraryEntry, Path]:
    library = tmp_path / "library"
    base = tmp_path / "base"
    (base / "cabinets" / box).mkdir(parents=True, exist_ok=True)
    (base / "cabinets" / box / "exterior.msh").write_bytes(b"cabinet-bytes")
    (library / "cabinets" / box).mkdir(parents=True, exist_ok=True)
    (library / "cabinets" / box / "exterior.msh").write_bytes(b"cabinet-bytes")

    entry = L.LibraryEntry(entry_id=entry_id, run_name="20260101T000000Z-screen-abcdef",
                           design_hash=design_hash, box=box, library_root=library,
                           base_library_root=base)
    case_dir = entry.case_dir_for(pose)
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "mesh.msh").write_bytes(b"merged-mesh-bytes")
    mesh_sha = _sha(case_dir / "mesh.msh")
    tags = {"1": 3000, "2": 72, "3": 1142, "4": 412}
    (case_dir / "mesh_meta.json").write_text(json.dumps({"summary": {"tags": tags}}),
                                             encoding="utf-8")
    (case_dir / "mesh.sha256").write_text(mesh_sha + "\n", encoding="utf-8")

    angles = np.linspace(-90.0, 90.0, 73)
    freqs = np.geomspace(40.0, 4000.0, 51)
    pressure = (np.ones((51, 3, 2, 73), dtype=complex)
                * np.exp(1j * 0.01 * np.arange(51)[:, None, None, None]))
    balloon_dirs = np.zeros((0, 3))
    balloon = np.zeros((0, 3, 0), dtype=complex)
    if solved:
        np.savez_compressed(
            case_dir / "fields.npz",
            freqs_hz=freqs, angles_deg=angles,
            channel_tags=np.array([2, 3, 4]),
            pressure=pressure.astype(np.complex64),
            balloon_dirs=balloon_dirs, balloon_pressure=balloon,
        )
    record = {
        "schema": L.CASE_SCHEMA, "horn": entry_id, "design_hash": design_hash,
        "leader_run": entry.run_name, "box": box, "box_parameters": _box_parameters(),
        "frame_origin_m": [0.0, 0.5, 0.0], "cone_center_m": [0.0, 0.179, 0.0],
        "port_center_m": [0.0, -0.13, 0.0],
        "mesh": {"sha256": mesh_sha, "triangles": 4626, "points": 2500, "tags": tags},
        "frequencies": 51,
        "elements_per_wavelength": scalar_epw,
        "pose_offset_mm": [float(pose[0]), float(pose[1])],
        "status": "solved" if solved else "built",
    }
    if include_distance:
        record["distance_m"] = L.DISTANCE_M
    if include_horn_epw:
        record["horn_epw"] = 8.0
    if cabinet_epw is not None:
        record["cabinet_epw"] = float(cabinet_epw)
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    return entry, case_dir


# --------------------------------------------------------------------------- run/design identity

def test_resolve_exact_run_and_recipe(tmp_path: Path) -> None:
    run = tmp_path / "runs" / "20260101T000000Z-screen-abcdef"
    design_hash, params = _design(run)
    resolved = L.resolve_run_design(tmp_path / "runs", run.name, design_hash)
    assert resolved.run_name == run.name
    assert resolved.design_hash == design_hash
    assert resolved.family == "FREEFORM"
    assert resolved.mesh_path is None

    # Same recorded hash but a changed recipe must be refused, not silently used.
    meta = json.loads((resolved.design_json).read_text(encoding="utf-8"))
    meta["params"] = dict(params, g_L_mm=999.0)
    resolved.design_json.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(L.DesignResolutionError, match="recipe hashes"):
        L.resolve_run_design(tmp_path / "runs", run.name, design_hash)


def test_resolve_refuses_bad_run_names_and_missing_design(tmp_path: Path) -> None:
    with pytest.raises(L.DesignResolutionError, match="basename"):
        L.resolve_run_design(tmp_path / "runs", "../escape", "0123456789ab")
    with pytest.raises(L.DesignResolutionError, match="12 lowercase hex"):
        L.resolve_run_design(tmp_path / "runs", "run", "NOTAHASH")
    with pytest.raises(L.DesignResolutionError, match="no saved design"):
        L.resolve_run_design(tmp_path / "runs", "missing", "0123456789ab")


def test_hash_scan_refuses_ambiguity_and_honours_an_exact_hint(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    first = runs / "20260101T000000Z-screen-aaaaaa"
    second = runs / "20260102T000000Z-verify-bbbbbb"
    design_hash, _ = _design(first)
    second_design = second / "designs" / design_hash
    second_design.mkdir(parents=True, exist_ok=True)
    (second_design / "design.json").write_text(json.dumps({
        "design_hash": design_hash, "family": "FREEFORM",
        "params": {"g_L_mm": 260.0, "g_a_h_deg": 35.0},
    }), encoding="utf-8")

    with pytest.raises(L.AmbiguousDesignError, match="ambiguous"):
        L.resolve_design_hash(runs, design_hash)
    chosen = L.resolve_design_hash(runs, design_hash, first.name)
    assert chosen.run_name == first.name
    with pytest.raises(L.AmbiguousDesignError, match="does not select"):
        L.resolve_design_hash(runs, design_hash, "no-such-run")


def test_additional_entries_use_frozen_hashes_and_need_an_explicit_run(tmp_path: Path) -> None:
    assert L.W1_ADDITIONAL == {"W1-2": "d22f9a6d46cd", "W1-3": "cd7f1fa3199c"}
    entry = L.additional_entry("W1-3", "12in", run_name="20261210T110453Z-screen-4b1fea",
                               library_root=tmp_path / "lib", base_library_root=tmp_path / "base")
    assert entry.design_hash == "cd7f1fa3199c"
    assert entry.run_name == "20261210T110453Z-screen-4b1fea"
    with pytest.raises(ValueError, match="entry_id"):
        L.additional_entry("W1-9", "12in", run_name="run")


# --------------------------------------------------------------------------- pose / case naming

def test_additional_cli_uses_run_name_and_rejects_bare_run() -> None:
    # The night preflight treats a bare `--run <value>` as a directory path; only `--run-name`
    # may carry the exact run basename for the additional job.
    accepted = L.main(["additional", "--entry", "W1-2", "--box", "12in",
                       "--run-name", "no-such-run"])
    assert accepted == 2  # parser accepted; the fake run is refused before any staging
    with pytest.raises(SystemExit):
        L.main(["additional", "--entry", "W1-2", "--box", "12in",
                "--run", "no-such-run"])


def test_case_dir_naming_and_frozen_pose_offsets() -> None:
    assert L.case_dir_name("LEAD-500", "12in") == "LEAD-500__12in"
    assert L.case_dir_name("LEAD-500", "12in", (25, 0)) == "LEAD-500__12in__pose_x25_y0"
    assert L.case_dir_name("LEAD-500", "10in", (0, 50)) == "LEAD-500__10in__pose_x0_y50"
    assert L.require_frozen_pose((100, 0)) == (100.0, 0.0)
    with pytest.raises(ValueError, match="not one of the frozen J6"):
        L.require_frozen_pose((12, 0))


# --------------------------------------------------------------------------- case identity

def test_verify_case_identity_accepts_a_well_formed_case(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path)
    identity = L.verify_case_identity(case_dir, entry, (0.0, 0.0),
                                      expected_box_parameters=_box_parameters())
    assert identity.ok, identity.tokens
    assert identity.horn_epw == 8.0 and identity.cabinet_epw == 6.0
    assert identity.mixed_epw is True
    assert identity.solved is True
    assert identity.pose_offset_mm == (0.0, 0.0)


def test_verify_refuses_mesh_pose_and_false_epw(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path)
    (case_dir / "mesh.msh").write_bytes(b"different-mesh")
    identity = L.verify_case_identity(case_dir, entry, (0.0, 0.0),
                                      expected_box_parameters=_box_parameters())
    assert not identity.ok and "MESH_SHA_MISMATCH" in identity.tokens

    entry2, case_dir2 = _make_library(tmp_path / "second", pose=(25.0, 0.0))
    identity2 = L.verify_case_identity(case_dir2, entry2, (0.0, 0.0),
                                       expected_box_parameters=_box_parameters())
    assert not identity2.ok and "POSE_MISMATCH" in identity2.tokens

    entry3, case_dir3 = _make_library(tmp_path / "third", cabinet_epw=8.0)
    identity3 = L.verify_case_identity(case_dir3, entry3, (0.0, 0.0),
                                       expected_box_parameters=_box_parameters())
    assert not identity3.ok and "EPW_IDENTITY_FALSE" in identity3.tokens


def test_old_installed_campaign_case_is_verified_by_the_copied_cabinet_sha(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path, cabinet_epw=None, scalar_epw=6.0)
    identity = L.verify_case_identity(case_dir, entry, (0.0, 0.0),
                                      expected_box_parameters=_box_parameters())
    assert identity.ok, identity.tokens
    assert identity.cabinet_epw == 6.0
    assert identity.mixed_epw is True
    assert "cabinet copied byte-identically" in identity.details["cabinet_epw_proof"]


def test_old_stage_without_distance_is_accepted_at_the_library_constant(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path, solved=False, cabinet_epw=None,
                                    scalar_epw=6.0, include_distance=False)
    identity = L.verify_case_identity(case_dir, entry, (0.0, 0.0),
                                      expected_box_parameters=_box_parameters())
    assert identity.ok, identity.tokens
    assert identity.details["distance_source"] == "library_constant_10m"
    decision = L.solve_decision(case_dir, entry, (0.0, 0.0),
                                expected_box_parameters=_box_parameters())
    assert decision["action"] == "solve"


def test_verify_requires_epw_provenance(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path, cabinet_epw=None, include_horn_epw=False)
    identity = L.verify_case_identity(case_dir, entry, (0.0, 0.0),
                                      expected_box_parameters=_box_parameters())
    assert not identity.ok and "EPW_IDENTITY_UNRECORDED" in identity.tokens


def test_skip_only_when_solved_fields_and_identity_agree(tmp_path: Path) -> None:
    entry, case_dir = _make_library(tmp_path, solved=True)
    decision = L.solve_decision(case_dir, entry, (0.0, 0.0),
                                expected_box_parameters=_box_parameters())
    assert decision["action"] == "skip"

    entry2, case_dir2 = _make_library(tmp_path / "partial", solved=False)
    decision2 = L.solve_decision(case_dir2, entry2, (0.0, 0.0),
                                 expected_box_parameters=_box_parameters())
    assert decision2["action"] == "solve"

    (case_dir2 / "fields.npz").write_bytes(b"partial-fields")
    decision3 = L.solve_decision(case_dir2, entry2, (0.0, 0.0),
                                 expected_box_parameters=_box_parameters())
    assert decision3["action"] == "refuse"
    assert "partial solve" in decision3["reason"]
