"""Lifecycle regressions for one installed session: build, autorisation, solve, reuse, refusal.

The pose/identity arithmetic is covered in ``tests/system/test_installed_session.py``; this module
covers the paths the 2026-12-14 independent audit named as untested:

* ``run_installed_session`` -- search/full grid selection, authorisation, production-manifest
  writing, score-independent field reuse, zero-solve reopen, tamper refusal, existing-artifact
  preservation and safe retry, and a build that can never be mistaken for acoustic evidence;
* ``fields_case_record`` -- the physical field reader behind a session reopen;
* ``historical_field_record`` -- the explicit, read-only historical baseline importer.

CPU only.  Every solver is a dependency-injected fake on the requested grid; no GPU, no worker, no
process.  The fakes write the same files the real builder writes, so the production readers are
exercised against bytes on disk rather than in-memory stand-ins.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.search import speaker_fitness as sf
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_solve as ss

REPO = Path(__file__).resolve().parents[2]


# --------------------------------------------------------------------------- fixtures


def _cfg():
    base = load_config(REPO / "examples" / "search_smoke.yaml")
    brief = {
        "name": "installed_session_lifecycle",
        "driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0, "throat_angle_policy": "pin"},
        "source": {"cap": "auto"},
        "target": {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0},
        "symmetry": "hv",
        "envelope": {"max_mouth_w_mm": 500.0, "max_mouth_h_mm": 390.0,
                     "max_depth_mm": 300.0, "enforce": False},
    }
    return dataclasses.replace(base, brief=brief)


def _design(design_hash: str):
    return type("D", (), {"hash": lambda self: design_hash})()


def _fake_response(freqs):
    from types import SimpleNamespace

    freqs = np.asarray(freqs, dtype=float)
    return SimpleNamespace(
        freqs_hz=freqs, h_angles_deg=np.linspace(-90.0, 90.0, 73),
        channel_tags=np.array([2, 3, 4]),
        channel_pressure=np.ones((freqs.size, 3, 2, 73), dtype=complex),
        balloon_dirs=np.tile(np.array([0.0, 0.0, 1.0]), (2048, 1)),
        channel_sphere_pressure=np.ones((freqs.size, 3, 2048), dtype=complex),
        impedance_matrix=np.zeros((freqs.size, 3, 3), dtype=complex),
        n_dof=10, tag_areas_m2={2: 1.0, 3: 1.0, 4: 1.0},
        meta={"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, "
                                  "+angle = +Y on vertical",
              "balloon_layout": "theta-major; theta 0..180 from +Z", "cuda_fused": True,
              "source_motion": "axial", "spl_reference": "absolute dB"})


class Env:
    """A fake design/cfg/build/solve wired through the real session code paths."""

    def __init__(self, tmp_path: Path, monkeypatch, design_hash: str = "abc123abc123"):
        from types import SimpleNamespace

        self.tmp = Path(tmp_path)
        self.design_hash = design_hash
        self.cfg = _cfg()
        self.design = _design(design_hash)
        self.run_dir = self.tmp / "runs" / "20261214T000000Z-screen-lifecycle"
        (self.run_dir / "designs" / design_hash).mkdir(parents=True)
        self.solves = 0
        self.builds = 0
        self.asked = None
        self.response = None
        self.pose = None
        self.resolved = SimpleNamespace(
            design=self.design, cfg=self.cfg, cabinet_mesh=None, label=f"speaker_v1 {design_hash}",
            run_name=str(self.run_dir.name), run_dir=str(self.run_dir), stored_mesh=None,
            design_hash=design_hash, box="12in", case_json=None, pose_offset_mm=(0.0, 0.0, 0.0),
            pose_source="nominal")
        monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: self.resolved)
        monkeypatch.setattr(ss, "build_installed", self._build)
        monkeypatch.setattr(ss, "solve_installed", self._solve)
        monkeypatch.setattr(sf, "_score_stored", lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("a session run must not score")))

    def _build(self, design, cfg, box, case_dir, *, half=True, label=None, **kw):
        from types import SimpleNamespace

        self.builds += 1
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "mesh.msh").write_bytes(b"session lifecycle mesh\n")
        offset = kw.get("pose_offset_mm")
        record = {
            "schema": ss.SCHEMA, "status": "built", "design_hash": self.design_hash,
            "box": str(box), "half": bool(half), "pose_offset_mm": list(offset or (0, 0, 0)),
            "horn_translation_m": [0.0, 0.508184326301248, -0.2111270456501962],
            "horn_translation_nominal_m": [0.0, 0.508184326301248, -0.2111270456501962],
            "frame_origin_m": [0.0, 0.508184326301248, 0.0],
            "frame_origin_policy": "nominal_frozen",
            "mesh": {"sha256": hashlib.sha256(
                (case_dir / "mesh.msh").read_bytes()).hexdigest(), "points": 10, "triangles": 20},
        }
        if kw.get("pose") is not None:
            # The production builder records the verified pose it consumed verbatim (the raw
            # absolute horn_mesh_path), which is exactly the spelling the reader must portabilise.
            record["pose"] = dict(kw["pose"])
        (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
        return SimpleNamespace(record=record, mesh_path=case_dir / "mesh.msh",
                                info={"points": 10}, frame_origin_m=(0.0, 0.0, 0.0))

    def _solve(self, mesh_path, info, freqs, *args, **kwargs):
        self.solves += 1
        self.asked = np.asarray(freqs, dtype=float)
        return (self.response if self.response is not None else _fake_response(freqs)), 7.5

    def select(self, **kw):
        return S.select_assembly(str(REPO / "runs" / "x" / "designs" / self.design_hash),
                                 box="12in", model="full", **kw)


def _snapshot(case_dir: Path) -> dict:
    return {p.name: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(Path(case_dir).iterdir()) if p.is_file()}


# --------------------------------------------------------------------------- build vs solve


def test_a_build_writes_verified_solver_input_and_no_acoustic_field(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    sel = env.select()
    res = S.run_installed_session(sel, out_dir=tmp_path / "case_build", source="dummy", mode="build")
    assert res["status"] == "verified_solver_input" and res["reused"] is False
    assert res["grid_id"].startswith("g28_")
    assert res["n_frequencies"] == 28
    assert env.solves == 0 and env.builds == 1
    case_dir = Path(res["case_dir"])
    assert not (case_dir / "fields.npz").exists()
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    assert record["status"] == "built"
    assert record["physical_identity"] == res["physical_identity"]
    # A build is not acoustic evidence: the field reader and a reuse request both refuse it.
    assert sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                 expected_physical=record["physical_inputs"],
                                 expected_physical_identity=res["physical_identity"]) is None
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(sel, out_dir=tmp_path / "case_build", source="dummy", mode="reuse")
    assert exc.value.code == S.REFUSED_STALE


def test_auto_on_a_miss_without_authorisation_refuses_before_any_solve(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy", mode="auto")
    assert exc.value.code == S.REFUSED_UNAUTHORIZED
    assert env.solves == 0 and env.builds == 0
    assert not (tmp_path / "case").exists()


def test_auto_solves_once_on_the_named_full_grid_and_writes_the_producer_manifest(
        tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    sel = env.select()
    res = S.run_installed_session(sel, out_dir=tmp_path / "case", source="dummy", mode="auto",
                                  grid="full", authorized_by="owner:test")
    assert res["status"] == "solved" and res["reused"] is False
    assert env.solves == 1 and env.builds == 1
    assert env.asked.size == 51 and res["grid_id"].startswith("g51_")
    assert env.asked[0] == pytest.approx(39.685) and env.asked[-1] == pytest.approx(4031.747)
    case_dir = Path(res["case_dir"])
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    assert record["status"] == "solved"
    assert record["producer_manifest"]["schema"] == sf.PRODUCER_MANIFEST_SCHEMA
    assert record["producer_manifest"]["physical_identity"] == res["physical_identity"]
    assert record["frequencies"] == 51 and record["grid_id"].startswith("g51_")
    with np.load(case_dir / "fields.npz") as z:
        assert np.asarray(z["freqs_hz"], dtype=float).size == 51


def test_reopen_reuses_the_field_with_zero_solver_calls_and_never_rewrites_bytes(
        tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    sel = env.select()
    first = S.run_installed_session(sel, out_dir=tmp_path / "case", source="dummy", mode="auto",
                                    grid="full", authorized_by="owner:test")
    case_dir = Path(first["case_dir"])
    before = _snapshot(case_dir)
    second = S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                     mode="reuse", grid="full")
    assert second["status"] == "reused" and second["reused"] is True
    assert env.solves == 1, "a reopen must not solve"
    assert second["fields_sha256"] == first["fields_sha256"]
    assert _snapshot(case_dir) == before, "a hit may not rewrite a byte"
    assert second["score_present"] is False, "a session field is reusable without a score"


def test_reuse_mode_on_an_empty_directory_refuses_without_building_or_solving(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                mode="reuse")
    assert exc.value.code == S.REFUSED_STALE
    assert env.solves == 0 and env.builds == 0


def test_a_different_grid_or_pose_in_the_same_directory_is_refused_and_preserved(
        tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy", mode="auto",
                            grid="search", authorized_by="owner:test")
    case_dir = tmp_path / "case" / "case"
    before = _snapshot(case_dir)
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                mode="auto", grid="full", authorized_by="owner:test")
    assert exc.value.code == S.REFUSED_STORAGE
    assert env.solves == 1, "a mismatched request must not overwrite or re-solve in place"
    assert _snapshot(case_dir) == before


def test_a_tampered_case_is_refused_and_left_untouched(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    first = S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                    mode="auto", grid="full", authorized_by="owner:test")
    case_dir = Path(first["case_dir"])
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    record["physical_identity"] = "0" * 64
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    before = _snapshot(case_dir)
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                mode="reuse", grid="full")
    assert exc.value.code == S.REFUSED_STORAGE
    assert env.solves == 1
    assert _snapshot(case_dir) == before


def test_a_wrong_grid_answer_is_a_typed_refusal_and_a_retry_can_succeed(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    with np.load(REPO / "system_runs" / "two_way_library" / "cases" / "FAV-001__12in"
                 / "fields.npz") as z:
        reference = np.asarray(z["freqs_hz"], dtype=float)
    assert reference.size == 51
    env.response = _fake_response(reference)          # 51 on a 28-point request
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                mode="auto", authorized_by="owner:test")
    assert exc.value.code == S.REFUSED_SOLVER
    assert not (tmp_path / "case" / "case" / "fields.npz").exists()
    env.response = None
    retry = S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                    mode="auto", authorized_by="owner:test")
    assert retry["status"] == "solved" and env.solves == 2


# --------------------------------------------------------------------------- readers


def test_fields_case_record_refuses_a_tampered_or_incomplete_case(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    res = S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                  mode="auto", grid="full", authorized_by="owner:test")
    case_dir = Path(res["case_dir"])
    manifest = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))["physical_inputs"]
    good = sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                 expected_physical=manifest,
                                 expected_physical_identity=res["physical_identity"])
    assert good is not None and good["grid_id"] == res["grid_id"]
    assert good["n_frequencies"] == 51

    # One wrong byte in the mesh invalidates the producer binding.
    (case_dir / "mesh.msh").write_bytes(b"a different mesh\n")
    assert sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                 expected_physical=manifest,
                                 expected_physical_identity=res["physical_identity"]) is None
    # A missing producer manifest is an incomplete record.
    (case_dir / "mesh.msh").write_bytes(b"session lifecycle mesh\n")
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    record.pop("producer_manifest")
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    assert sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                 expected_physical=manifest,
                                 expected_physical_identity=res["physical_identity"]) is None


def _posed_selection(env: "Env", pose: dict, *, offset=(0.0, 0.0, 0.0)) -> "S.InstalledSelection":
    """A production ``InstalledSelection`` carrying a verified pose record.

    The real ``select_assembly`` resolves the pose against a native horn mesh; these lifecycle
    fakes never build one, so the selection is constructed directly and the **reader** under test
    is still the production one.
    """
    return S.InstalledSelection(
        design_hash=env.design_hash, box="12in", model="full",
        pose_offset_mm=tuple(float(v) for v in offset), pose_source="verified_pose",
        pose=pose, geometry_id=None, placement_policy_id=None, placement_policy_digest=None,
        clearance_status="PASS", support="seated_on_cabinet_top", horn_mesh_sha256=None,
        cabinet_sha256=None,
        design_source=f"runs/{env.run_dir.name}/designs/{env.design_hash}",
        run_name=env.run_dir.name)


def test_a_verified_pose_with_a_canonical_absolute_path_reopens_without_a_solve(
        tmp_path, monkeypatch):
    """R1 2026-12-15 read-boundary regression.

    The case writer stores the absolute ``horn_mesh_path`` the builder consumed; the canonical
    physical inputs store the portable repo-relative spelling of the same location. The reader
    must accept that as one provenance identity (pre-fix: the freshly solved case did not verify)
    and still refuse a changed pose, a changed path, changed mesh bytes and a wrong identity.
    """
    env = Env(tmp_path, monkeypatch)
    root = tmp_path / "repo"
    (root / "system_runs").mkdir(parents=True)
    monkeypatch.setattr(ss, "ROOT", root)
    abs_mesh = root / "system_runs" / "campaign" / "horns" / env.design_hash / "mesh.msh"
    abs_mesh.parent.mkdir(parents=True)
    abs_mesh.write_bytes(b"posed horn mesh\n")
    pose = {"kind": "horn_cabinet_pose_v1", "dx_mm": 0.0, "dy_mm": 0.0, "dz_mm": 0.0,
            "translation_mm": [0.0, 0.0, 0.0],
            "horn_mesh_path": abs_mesh.as_posix(),
            "horn_mesh_sha256": hashlib.sha256(abs_mesh.read_bytes()).hexdigest()}
    sel = _posed_selection(env, pose)
    res = S.run_installed_session(sel, out_dir=tmp_path / "case", source="dummy", mode="auto",
                                  grid="full", authorized_by="owner:test")
    assert res["status"] == "solved" and env.solves == 1
    case_dir = Path(res["case_dir"])
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    assert record["pose"]["horn_mesh_path"] == abs_mesh.as_posix(), "writer bytes are unchanged"
    manifest = record["physical_inputs"]
    assert manifest["placement"]["verified_pose"]["horn_mesh_path"] == \
        f"system_runs/campaign/horns/{env.design_hash}/mesh.msh"

    def read(**kw):
        return sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                     expected_physical=manifest,
                                     expected_physical_identity=res["physical_identity"], **kw)

    assert read() is not None
    # A reopen of the same case reuses the stored field and never solves again.
    again = S.run_installed_session(sel, out_dir=tmp_path / "case", source="dummy",
                                    mode="reuse", grid="full")
    assert again["status"] == "reused" and env.solves == 1

    def rewrite(mutate) -> None:
        rec = json.loads(json.dumps(record))
        mutate(rec)
        (case_dir / "case.json").write_text(json.dumps(rec), encoding="utf-8")

    # A changed pose value is a different placement.
    rewrite(lambda rec: rec["pose"].__setitem__("dy_mm", 5.0))
    assert read() is None
    # A different provenance path is not the same pose even though the key still exists.
    rewrite(lambda rec: rec["pose"].__setitem__(
        "horn_mesh_path", (root / "system_runs" / "campaign" / "horns" / "other" / "mesh.msh")
        .as_posix()))
    assert read() is None
    # A non-string path is malformed, never coerced.
    rewrite(lambda rec: rec["pose"].__setitem__("horn_mesh_path", 17))
    assert read() is None
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    assert read() is not None

    # Changed content: the producer binding, not the path spelling, is the authority.
    (case_dir / "mesh.msh").write_bytes(b"a different mesh\n")
    assert read() is None
    (case_dir / "mesh.msh").write_bytes(b"session lifecycle mesh\n")
    assert read() is not None
    # Wrong identity and a wrong requested offset both refuse.
    assert sf.fields_case_record(case_dir, env.design_hash, "12in", "full",
                                 expected_physical=manifest,
                                 expected_physical_identity="0" * 64) is None
    assert read(pose_offset_mm=(0.0, -103.0, 80.0)) is None


@pytest.mark.skipif(sys.platform != "win32", reason="backslash paths and mklink junctions are Windows-only")
def test_portable_pose_path_maps_relative_canonical_and_runtime_spellings(tmp_path, monkeypatch):
    """The provenance spelling is keyed on the resolved location, not the separator/path form."""
    root = tmp_path / "repo"
    (root / "system_runs" / "campaign").mkdir(parents=True)
    monkeypatch.setattr(ss, "ROOT", root)
    mesh = root / "system_runs" / "campaign" / "mesh.msh"
    mesh.write_bytes(b"m")
    rel = "system_runs/campaign/mesh.msh"
    assert sf._portable_pose_path(rel) == rel
    assert sf._portable_pose_path(mesh.as_posix()) == rel
    assert sf._portable_pose_path(mesh.as_posix().replace("/", "\\")) == rel
    # A frozen runtime checkout whose system_runs junction points at the canonical tree is the
    # same location (the mechanism this function exists for).
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    junction = runtime / "system_runs"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction),
                           str(root / "system_runs")], capture_output=True, text=True)
    assert made.returncode == 0, made.stdout + made.stderr
    assert sf._portable_pose_path((junction / "campaign" / "mesh.msh").as_posix()) == rel
    # A path outside both roots keeps a stable absolute spelling instead of being guessed.
    outside = tmp_path / "elsewhere" / "mesh.msh"
    outside.parent.mkdir()
    outside.write_bytes(b"x")
    assert sf._portable_pose_path(outside.as_posix()) == outside.resolve().as_posix()


def test_historical_field_record_imports_read_only_and_refuses_a_bad_grid(tmp_path, monkeypatch):
    env = Env(tmp_path, monkeypatch)
    res = S.run_installed_session(env.select(), out_dir=tmp_path / "case", source="dummy",
                                  mode="auto", grid="full", authorized_by="owner:test")
    case_dir = Path(res["case_dir"])
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    # Strip every v3 producer artefact: this is now a pre-manifest historical record.
    for key in ("physical_inputs", "physical_identity", "producer_manifest", "fields_sha256",
                "reusable"):
        record.pop(key, None)
    record.update({
        "pose_offset_mm": [0.0, 0.0, 0.0], "frame_origin_m": [0.0, 0.508184326301248, 0.0],
        "horn_translation_m": [0.0, 0.508184326301248, -0.2111270456501962],
        "horn_translation_nominal_m": [0.0, 0.508184326301248, -0.2111270456501962],
        "distance_m": float(ss.DISTANCE_M), "elements_per_wavelength": float(env.cfg.mesh.epw),
        "f_max_hz": float(ss.F_MAX_HZ), "half": False, "quadrants": None,
        "symmetry_plane": None, "cabinet_mesh_sha256": record["physical_inputs"][
            "cabinet"]["cabinet_mesh_sha256"] if "physical_inputs" in record else None,
        "drive": ("one surface at a time, unit axial ACCELERATION (solver basis); "
                  "multiply by -i*omega for unit velocity"),
        "mesh": {"sha256": hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest(),
                 "points": 10, "triangles": 20},
    })
    manifest = sf.resolved_physical_inputs(env.design, env.cfg, box="12in", model="full",
                                           design_hash=env.design_hash, grid="full")
    record["cabinet_mesh_sha256"] = manifest["cabinet"]["cabinet_mesh_sha256"]
    record["box_parameters"] = manifest["cabinet"]["box_parameters"]
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    before = _snapshot(case_dir)

    imported = S.historical_field_record(case_dir, source="dummy", box="12in", model="full",
                                         grid="full")
    assert imported["historical"] is True and imported["n_frequencies"] == 51
    assert imported["grid_id"] == res["grid_id"]
    assert _snapshot(case_dir) == before, "importing a historical baseline is read-only"

    # A field on another grid is not the requested baseline.
    with np.load(case_dir / "fields.npz") as z:
        arrays = {k: z[k] for k in z.files}
    arrays["freqs_hz"] = arrays["freqs_hz"][:-1]
    arrays["pressure"] = arrays["pressure"][:-1]
    arrays["balloon_pressure"] = arrays["balloon_pressure"][:-1]
    arrays["impedance"] = arrays["impedance"][:-1]
    np.savez_compressed(case_dir / "fields.npz", **arrays)
    with pytest.raises(S.SessionRefusal) as exc:
        S.historical_field_record(case_dir, source="dummy", box="12in", model="full", grid="full")
    assert exc.value.code == S.REFUSED_SOURCE_DATA
    assert "frequency vector" in exc.value.message
