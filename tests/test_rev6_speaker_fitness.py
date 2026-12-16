"""``speaker_v1`` (Rev 6.2 §3.3): frozen kappa, the angle gate, the cache, and the dispatch.

CPU only.  The one test that touches a stored installed case re-scores an existing
``system_runs`` field; it never solves and never needs a GPU.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.search import speaker_fitness as sf
from hornlab_search.search.gpulock import gpu_lock
from hornlab_search.system.speaker_score import score_case
from hornlab_search.system.speaker_solve import installed_frequencies, installed_grid_id

from test_search_support import SyntheticBackend, fast_cfg, install_fakes

REPO = Path(__file__).resolve().parents[1]
STORED_CASE = REPO / "system_runs" / "two_way_library" / "cases" / "FAV-001__12in"


@lru_cache(maxsize=1)
def _base_cfg_template():
    return load_config(REPO / "examples" / "search_smoke.yaml")


def _cfg(exit_r=18.0, exit_a=2.0, *, source_cap="auto", epw=None, mounting=None):
    """A resolved config with a canonical brief driver/source for physical-identity tests."""
    base = _base_cfg_template()
    brief = {
        "name": "speaker_test_brief",
        "driver": {"exit_radius_mm": float(exit_r), "exit_angle_deg": float(exit_a),
                   "throat_angle_policy": "pin"},
        "source": {"cap": source_cap},
        "target": {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0},
        "symmetry": "hv",
        "envelope": {"max_mouth_w_mm": 500.0, "max_mouth_h_mm": 390.0,
                     "max_depth_mm": 300.0, "enforce": False},
    }
    if epw is not None:
        base = dataclasses.replace(base, mesh=dataclasses.replace(base.mesh, epw=float(epw)))
    return dataclasses.replace(base, brief=brief, mounting=mounting)


def _design(design_hash: str):
    return type("D", (), {"hash": lambda self: design_hash})()


def _manifest_for(design_hash: str, *, box="12in", model="half", cfg=None,
                  pose_offset_mm=None):
    cfg = _cfg() if cfg is None else cfg
    design = _design(design_hash)
    manifest = sf.resolved_physical_inputs(
        design, cfg, box=box, model=model, design_hash=design_hash,
        pose_offset_mm=pose_offset_mm)
    return manifest, sf.physical_identity_digest(manifest), cfg, design


def _interp_complex_axis0(arr, src_freqs, dst_freqs):
    """Linear interpolation of a complex array along axis 0 in log-frequency (fixture only)."""
    arr = np.asarray(arr)
    src = np.log10(np.asarray(src_freqs, dtype=float))
    dst = np.log10(np.asarray(dst_freqs, dtype=float))
    flat = arr.reshape(arr.shape[0], -1)
    out = np.empty((dst.size, flat.shape[1]), dtype=complex)
    for j in range(flat.shape[1]):
        column = flat[:, j]
        out[:, j] = (np.interp(dst, src, column.real) + 1j * np.interp(dst, src, column.imag))
    return out.reshape((dst.size,) + arr.shape[1:])


def _fields_on_grid(case_dir: Path, manifest: dict, *, source_fields: Path | None = None,
                    freqs=None, angles=None) -> np.ndarray:
    """Write a coherent ``fields.npz`` on the *requested* physical grid.

    The search grid is not a crop of the reference grid, so a fixture may not copy the stored
    51-point arrays under a 28-point manifest.  With ``source_fields`` the stored arrays are
    interpolated onto the requested grid (a fixture transform, never production behaviour); without
    one, physically harmless synthetic arrays are written with the manifest's own tags.
    """
    case_dir = Path(case_dir)
    wanted = np.asarray(installed_frequencies() if freqs is None else freqs, dtype=float)
    tags = [int(t) for t in manifest["source"]["excitation_tags"]]
    if source_fields is None:
        angle_grid = np.linspace(-90.0, 90.0, 73) if angles is None else np.asarray(angles, float)
        pressure = np.ones((wanted.size, len(tags), 2, angle_grid.size), dtype=complex)
        balloon = np.ones((wanted.size, len(tags), 2048), dtype=complex)
        dirs = np.tile(np.array([0.0, 0.0, 1.0]), (2048, 1)).astype(float)
        impedance = np.zeros((wanted.size, len(tags), len(tags)), dtype=complex)
    else:
        with np.load(source_fields) as z:
            src_freqs = np.asarray(z["freqs_hz"], dtype=float)
            angle_grid = np.asarray(z["angles_deg"], dtype=float)
            pressure = _interp_complex_axis0(np.asarray(z["pressure"]), src_freqs, wanted)
            balloon = _interp_complex_axis0(np.asarray(z["balloon_pressure"]), src_freqs, wanted)
            impedance = _interp_complex_axis0(np.asarray(z["impedance"]), src_freqs, wanted)
            dirs = np.asarray(z["balloon_dirs"], dtype=float)
    np.savez_compressed(
        case_dir / "fields.npz", freqs_hz=wanted, angles_deg=np.asarray(angle_grid, float),
        channel_tags=np.asarray(tags), pressure=pressure, balloon_dirs=dirs,
        balloon_pressure=balloon, impedance=impedance,
        meta=np.array(json.dumps({"cuda_fused": True, "source_motion": "axial",
                                  "spl_reference": "absolute dB",
                                  "angle_convention": "ascending -90..+90 deg; +angle = +X on "
                                                      "horizontal, +Y on vertical",
                                  "balloon_layout": "theta-major"})))
    return wanted


def _coherent_case(case_dir: Path, design_hash: str, *, manifest, identity, box="12in",
                   model="half", mesh_bytes=b"synthetic installed mesh for the cache test\n",
                   fields_source=None, base_case=None, pose_offset_mm=None,
                   case_frequencies=None, field_frequencies=None):
    """Write a coherent v3 case.json + producer manifest for a synthetic cache fixture.

    The fields are written on the requested manifest grid by :func:`_fields_on_grid`; ``case_frequencies``
    and ``field_frequencies`` are overrides for the negative fixture that deliberately declares a
    different grid, never for a fixture that expects a hit.
    """
    case_dir = Path(case_dir)
    case_dir.mkdir(parents=True, exist_ok=True)
    if fields_source is None:
        _fields_on_grid(case_dir, manifest, freqs=field_frequencies)
    else:
        _fields_on_grid(case_dir, manifest, source_fields=fields_source,
                        freqs=field_frequencies)
    (case_dir / "mesh.msh").write_bytes(mesh_bytes)
    record = json.loads(Path(base_case).read_text(encoding="utf-8")) if base_case else {}
    record.update({
        "schema": record.get("schema", "hornlab-two-way-library-v1"),
        "status": "solved", "design_hash": design_hash,
        "box": box, "box_parameters": manifest["cabinet"]["box_parameters"],
        "half": model == "half", "quadrants": manifest["numerical"]["quadrants"],
        "symmetry_plane": manifest["numerical"]["symmetry_plane"],
        "cabinet_mesh_sha256": manifest["cabinet"]["cabinet_mesh_sha256"],
        "elements_per_wavelength": manifest["geometry"]["mesh_spec"]["epw"],
        "f_max_hz": manifest["geometry"]["mesh_spec"]["f_max_hz"],
        "distance_m": manifest["numerical"]["solver"]["distance_m"],
        "frequencies": int(case_frequencies if case_frequencies is not None
                           else manifest["numerical"]["n_frequencies"]),
        "pose_offset_mm": manifest["placement"]["pose_offset_mm"],
        "pose_source": "manual_offset" if manifest["placement"]["pose_offset_mm"] != [0.0, 0.0, 0.0] else "nominal",
        "solver_meta": dict(record.get("solver_meta") or {
            "angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
            "balloon_layout": "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by sin(theta)",
            "cuda_fused": True, "source_motion": "axial", "spl_reference": "absolute dB"}),
        "physical_identity": identity, "physical_inputs": manifest,
    })
    if isinstance(record.get("mesh"), dict):
        record["mesh"] = dict(record["mesh"], sha256=hashlib.sha256(mesh_bytes).hexdigest())
    else:
        record["mesh"] = {"points": 10, "triangles": 20, "tags": {"1": 1, "2": 1, "3": 1, "4": 1},
                          "sha256": hashlib.sha256(mesh_bytes).hexdigest()}
    fields_sha = hashlib.sha256((case_dir / "fields.npz").read_bytes()).hexdigest()
    record["producer_manifest"] = {
        "schema": sf.PRODUCER_MANIFEST_SCHEMA, "physical_identity": identity,
        "physical_inputs": manifest, "design_hash": design_hash,
        "mesh_sha256": hashlib.sha256(mesh_bytes).hexdigest(),
        "fields_sha256": fields_sha,
    }
    (case_dir / "case.json").write_text(json.dumps(record, default=str), encoding="utf-8")
    return fields_sha


def _score_payload(case_dir: Path, design_hash: str, *, manifest, identity, box="12in",
                   model="half", pose_offset_mm=None, bound=False):
    score = score_case(case_dir, horn_response=None)
    payload = {
        "cache_schema": sf.CACHE_SCHEMA, "score_id": sf.SCORE_ID,
        "design_hash": design_hash, "box": box,
        "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(), "model": model,
        "score_frequencies": len(score.freqs_hz),
        "mesh_sha256": hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest(),
        "fields_sha256": hashlib.sha256((case_dir / "fields.npz").read_bytes()).hexdigest(),
        "pose_offset_mm": (manifest["placement"]["pose_offset_mm"]
                           if pose_offset_mm is None else list(pose_offset_mm)),
        "physical_identity": identity, "physical_inputs": manifest,
        "seconds": 1.0, "dofs": 100, "l_spk": float(score.l_spk),
        "terms": dict(score.terms),
    }
    return payload, score


# --------------------------------------------------------------------------- kappa

def test_kappas_status_line_is_derived_and_current():
    from hornlab_search.system.speaker_solve import installed_grid_id

    text = sf.kappa_status()
    assert installed_grid_id() in text          # the grid the optimiser sees
    assert "speaker_l_spk_v2" in text
    record = sf.kappa_record()
    assert f"{record['kappa_leave_one_out_min']:.4f}" in text
    assert f"{record['kappa_leave_one_out_max']:.4f}" in text
    assert "0.271" not in text and "0.453" not in text      # the superseded full-grid range


def test_kappa_is_recorded_and_its_freeze_state_is_explicit():
    record = sf.kappa_record()
    assert sf.KAPPA == pytest.approx(record["kappa"], abs=0.0)
    assert record["n_cases"] == len(record["calibration_cases"]) == 13
    # half the L_spk spread, by construction
    assert 0.5 * record["iqr_l_spk"] == pytest.approx(sf.KAPPA * record["iqr_f"], rel=1e-5)
    # Owner rule 2026-12-11 unfroze this value; a real freeze adds the v2 key and flips the flag.
    assert sf.KAPPA_IS_FROZEN == ("frozen_utc_rev6_v2" in record)
    assert sf.kappa_sha() == _PINNED_KAPPA_SHA


#: sha256[:16] of the canonical kappa provenance record.  Changing kappa means changing this.
_PINNED_KAPPA_SHA = "2fbd08b5547c2a89"


def test_kappa_record_is_a_copy():
    a = sf.kappa_record()
    a["kappa"] = -1.0
    assert sf.kappa_record()["kappa"] == sf.KAPPA


def test_speaker_fitness_arithmetic_and_non_finite_refusal():
    assert sf.speaker_fitness(2.0, 1.0) == pytest.approx(2.0 + sf.KAPPA)
    with pytest.raises(ValueError):
        sf.speaker_fitness(float("nan"), 1.0)
    with pytest.raises(ValueError):
        sf.speaker_fitness(1.0, float("inf"))


# --------------------------------------------------------------------------- the gate

def _cfg_with_target(coverage_h, coverage_v):
    class _Cfg:
        brief = {"target": {"coverage_h_deg": coverage_h, "coverage_v_deg": coverage_v}}
        search = None
    return _Cfg()


def test_gate_passes_inside_the_window():
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
                                 _cfg_with_target(80.0, 50.0))
    assert passed and terms["speaker_gate_status"] == "passed"
    assert terms["speaker_window_delta_h_deg"] == pytest.approx(0.0)


def test_gate_boundary_is_strictly_greater_than_tolerance():
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 85.0, "w1_v_mean_deg": 45.0},
                                 _cfg_with_target(80.0, 50.0))
    assert passed, terms
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 85.01, "w1_v_mean_deg": 45.0},
                                 _cfg_with_target(80.0, 50.0))
    assert not passed and terms["speaker_gate_status"] == "failed"
    assert "h_high" in terms["speaker_gate_reason"]


def test_gate_fails_on_either_plane():
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 38.0},
                                 _cfg_with_target(80.0, 50.0))
    assert not passed and "v_low" in terms["speaker_gate_reason"]


def test_gate_without_a_window_does_not_refuse_but_an_unmeasured_mean_does():
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
                                 type("C", (), {"brief": None})())
    assert passed and terms["speaker_gate_status"] == "unwindowed"
    # Owner rule 2026-12-11: an unmeasured plane mean is refused before the solve.
    passed, terms = sf.angle_gate({"w1_h_mean_deg": None, "w1_v_mean_deg": 50.0},
                                 _cfg_with_target(80.0, 50.0))
    assert not passed and terms["speaker_gate_status"] == "unmeasured"
    passed, terms = sf.angle_gate({"w1_h_mean_deg": 80.0, "w1_v_mean_deg": None},
                                 _cfg_with_target(80.0, 50.0))
    assert not passed and terms["speaker_gate_status"] == "unmeasured"


def test_gated_candidate_costs_unsolved_value_and_never_solves(monkeypatch):
    from hornlab_search.system import speaker_solve

    def boom(*a, **k):
        raise AssertionError("the installed solve must not run for a gated-out horn")

    monkeypatch.setattr(speaker_solve, "build_installed", boom)
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})
    dummy = type("D", (), {"hash": lambda self: "0" * 12})()
    value, terms = sf.speaker_terms_for(
        dummy, object(), run_dir=Path("."), design_dir=Path("."), backend=None,
        f_value=0.5, f_terms={"w1_h_mean_deg": 120.0, "w1_v_mean_deg": 50.0})
    assert value == sf.UNSOLVED_VALUE
    assert terms["speaker_status"] == "angle_gate_failed"
    assert terms["speaker_l_spk"] is None


# --------------------------------------------------------------------------- box selector

def test_box_for_run_defaults_to_twelve_inch(monkeypatch):
    monkeypatch.delenv(sf.BOX_ENV, raising=False)
    assert sf.box_for_run(None) == "12in"


def test_box_for_run_reads_the_env_and_refuses_an_unknown_box(monkeypatch):
    monkeypatch.setenv(sf.BOX_ENV, "10in")
    assert sf.box_for_run(None) == "10in"
    monkeypatch.setenv(sf.BOX_ENV, "8in")
    with pytest.raises(ValueError):
        sf.box_for_run(None)


# --------------------------------------------------------------------------- GPU-lock nesting

def test_the_searches_own_lock_is_reentrant_for_the_in_loop_solve(tmp_path):
    """evaluate() holds the lock; the nested in-loop solve must nest, not refuse."""
    with gpu_lock("test outer", runs_root=tmp_path, policy="refuse"):
        with gpu_lock("test inner (in-loop speaker solve)", runs_root=tmp_path, policy="refuse"):
            pass
    assert not (tmp_path / ".gpu.lock").exists()


def _foreign_lock(root: Path, command: str) -> Path:
    """A live-holder lock file written by something else: no HORNLAB_GPU_LOCK_OWNER in this
    process, so the holder is foreign exactly as another lane's search looks to us."""
    import os
    from hornlab_search.search.gpulock import _lock_path
    path = _lock_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"pid": os.getpid(), "user": "other-lane", "command": command,
                                "start_time": "2026-12-12T12:02:10"}), encoding="utf-8")
    return path


def test_the_in_loop_solve_takes_the_runs_root_of_its_own_search(tmp_path, monkeypatch):
    """Regression (smoke 20261212T171750Z-screen-b62d67): ``search --runs-dir runs/smoke_x``
    locked ``runs/smoke_x/.gpu.lock`` while the in-loop installed solve fell back to the repo
    root, hit rev6c's live holder, and turned an infrastructure refusal into a J=1000 design row
    (``strict_uneligible_seed`` with 0 valid candidates).  The solve must nest under the search's
    own root; a live lock at a *different* root must not cost the candidate its score.
    """
    from types import SimpleNamespace

    from hornlab_search.system import speaker_solve as ss

    repo_runs = tmp_path / "repo_runs"          # stands in for <repo>/runs, held by another lane
    foreign = _foreign_lock(repo_runs, "hornlab-search search --config g4_v2p_wall_seed.yaml (pid "
                                       "of another lane)")

    def fake_solve(mesh_path, info, freqs, *args, **kwargs):
        # The real call is the lock + solve; keep the lock, fake only the GPU work.  ``None`` here
        # is the old behaviour (solve_installed's repo default), which the fix must not use.
        root = kwargs.get("runs_root") or repo_runs
        with gpu_lock("fake in-loop installed solve", runs_root=root, policy="refuse"):
            return _fake_response(freqs), 1.5

    design_hash = "b" * 12
    runs_root = tmp_path / "runs"
    run_dir = runs_root / "20261213T000000Z-screen-000001"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    _case(run_dir, design_hash).mkdir(parents=True)
    built = SimpleNamespace(record={"design_hash": design_hash, "box": "12in"},
                            mesh_path=tmp_path / "mesh.msh", info={"points": 10},
                            frame_origin_m=(0.0, 0.0, 0.0))
    (tmp_path / "mesh.msh").write_bytes(b"mesh")
    monkeypatch.setattr(ss, "build_installed", lambda *a, **k: built)
    monkeypatch.setattr(ss, "solve_installed", fake_solve)
    # build_installed creates the case mesh in the real path; the fake build does not.
    (_case(run_dir, design_hash) / "mesh.msh").write_bytes(b"mesh")
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})
    monkeypatch.setattr(sf, "_cache_is_current", lambda *a, **k: None)
    score = SimpleNamespace(l_spk=2.0, terms={"score_id": sf.SCORE_ID},
                            freqs_hz=list(installed_frequencies()),
                            choice=SimpleNamespace(xo_hz=800.0, crossover_type="LR2",
                                                   relative_delay_ms=0.0, polarity_woofer=-1.0))
    monkeypatch.setattr(sf, "_score_stored", lambda case_dir, design_dir: score)
    monkeypatch.delenv("HORNLAB_GPU_LOCK_OWNER", raising=False)

    dummy = type("D", (), {"hash": lambda self: design_hash})()
    value, terms = sf.speaker_terms_for(
        dummy, _cfg(), run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
        backend=None, f_value=0.5,
        f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
        cache_dir=_cache_dir(run_dir))

    assert terms["speaker_status"] == "solved", terms.get("speaker_reason")
    assert terms["speaker_l_spk"] == 2.0
    assert value == pytest.approx(2.0 + sf.KAPPA * 0.5, abs=1e-9)
    assert sf._runs_root_of(run_dir) == runs_root
    # the foreign holder is untouched: the fix nests under our own root, it never steals or
    # deletes another lane's lock
    holder = json.loads(foreign.read_text(encoding="utf-8"))
    assert holder["command"].startswith("hornlab-search search --config g4")


def test_a_mismatched_lock_root_is_what_turned_busy_into_a_penalty(tmp_path, monkeypatch):
    """The failure mode itself, pinned: the OLD behaviour (repo-root lock) refuses a live foreign
    holder and the candidate becomes UNSOLVED_VALUE.  Kept as the negative control for the fix
    above; it documents why the runs root must travel with the candidate."""
    from hornlab_search.search.gpulock import GpuBusyError

    repo_runs = tmp_path / "repo_runs"
    _foreign_lock(repo_runs, "another lane's search")
    monkeypatch.delenv("HORNLAB_GPU_LOCK_OWNER", raising=False)
    with pytest.raises(GpuBusyError):
        with gpu_lock("old in-loop default (repo root)", runs_root=repo_runs, policy="refuse"):
            pass



# --------------------------------------------------------------------------- cache / re-score

def _cache_dir(root: Path) -> Path:
    """The run's horn cache root; the speaker case cache is shared from here (2026-12-13)."""
    return Path(root) / "cache"


def _case(root: Path, design_hash: str, *, box: str = "12in", model: str = "half",
          cfg=None, design=None, pose_offset_mm=None) -> Path:
    if cfg is None:
        cfg = _cfg()
    if design is None:
        design = _design(design_hash)
    manifest, identity, _, _ = _manifest_for(design_hash, box=box, model=model, cfg=cfg,
                                            pose_offset_mm=pose_offset_mm)
    return sf.speaker_case_dir(_cache_dir(root), design_hash, box=box, model=model,
                               pose_offset_mm=pose_offset_mm, physical_identity=identity)


@pytest.fixture
def stored_speaker_case(tmp_path):
    """A coherent v3 cached case carrying the canonical physical and producer manifests."""
    record = json.loads((STORED_CASE / "case.json").read_text(encoding="utf-8"))
    design_hash = record["design_hash"]
    manifest, identity, cfg, design = _manifest_for(design_hash)
    case_dir = _case(tmp_path, design_hash, cfg=cfg, design=design)
    mesh_bytes = b"synthetic installed mesh for the cache test\n"
    _coherent_case(case_dir, design_hash, manifest=manifest, identity=identity,
                   mesh_bytes=mesh_bytes,
                   fields_source=STORED_CASE / "fields.npz",
                   base_case=STORED_CASE / "case.json")
    payload, score = _score_payload(case_dir, design_hash, manifest=manifest, identity=identity)
    (case_dir / "score.json").write_text(json.dumps(payload, default=str), encoding="utf-8")
    return tmp_path, design_hash, score


def test_a_cached_case_is_rescored_and_never_resolved(stored_speaker_case, monkeypatch):
    from hornlab_search.system import speaker_solve

    run_dir, design_hash, score = stored_speaker_case
    monkeypatch.setattr(speaker_solve, "build_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not build")))
    monkeypatch.setattr(speaker_solve, "solve_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not solve")))
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})
    dummy = type("D", (), {"hash": lambda self: design_hash})()
    value, terms = sf.speaker_terms_for(
        dummy, _cfg(), run_dir=run_dir, design_dir=STORED_CASE, backend=None,
        f_value=0.5, f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
        cache_dir=_cache_dir(run_dir))
    assert terms["speaker_cache"] == "hit"
    assert terms["speaker_status"] == "solved"
    assert terms["speaker_l_spk"] == pytest.approx(float(score.l_spk), abs=1e-9)
    assert value == pytest.approx(float(score.l_spk) + sf.KAPPA * 0.5, abs=1e-9)


def test_a_stale_cache_record_is_not_reused(stored_speaker_case):
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    record = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
    for key, bad in (("box", "10in"), ("score_id", "other"), ("design_hash", "f" * 12)):
        broken = dict(record, **{key: bad})
        (case_dir / "score.json").write_text(json.dumps(broken), encoding="utf-8")
        assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None


def test_a_killed_write_is_not_served_as_a_cache_hit(stored_speaker_case):
    """A kill mid-solve leaves fields.partial.npz; that must never look like a solved case."""
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    (case_dir / "fields.npz").replace(case_dir / "fields.partial.npz")
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None


def test_grid_id_is_derived_from_the_values(monkeypatch):
    from hornlab_search.system.speaker_solve import grid_id, installed_frequencies, installed_grid_id

    freqs = installed_frequencies()
    assert installed_grid_id() == grid_id(freqs)
    assert installed_grid_id().startswith(f"g{len(freqs)}_")
    changed = freqs.copy()
    changed[5] = float(changed[5]) + 1.0
    assert grid_id(changed) != installed_grid_id()
    # order matters, and rounding at 1e-3 is the definition of the identity
    assert grid_id(np.round(freqs, 3)) == installed_grid_id()


def test_the_grid_is_part_of_the_cache_identity(stored_speaker_case):
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is not None
    record = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
    broken = dict(record, grid_id="g51_deadbeef")
    (case_dir / "score.json").write_text(json.dumps(broken), encoding="utf-8")
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None


def test_the_in_loop_model_selector_refuses_an_unknown_value(monkeypatch):
    monkeypatch.delenv(sf.MODEL_ENV, raising=False)
    assert sf.use_half_model() is True
    for raw, expect in (("1", True), ("half", True), ("0", False), ("full", False)):
        monkeypatch.setenv(sf.MODEL_ENV, raw)
        assert sf.use_half_model() is expect
    monkeypatch.setenv(sf.MODEL_ENV, "sometimes")
    with pytest.raises(ValueError):
        sf.use_half_model()


def test_solve_and_store_writes_the_solver_meta_the_score_requires(tmp_path, monkeypatch):
    """Regression for the first smoke run: the in-loop case must carry solver_meta."""
    from types import SimpleNamespace

    import numpy as np

    from hornlab_search.system import speaker_solve as ss

    class FakeResponse:
        def __init__(self):
            freqs = np.asarray(installed_frequencies(), dtype=float)
            self.freqs_hz = freqs
            self.h_angles_deg = np.linspace(-90.0, 90.0, 73)
            self.channel_tags = np.array([2, 3, 4])
            self.channel_pressure = np.ones((freqs.size, 3, 2, 73), dtype=complex)
            self.balloon_dirs = np.tile(np.array([0.0, 0.0, 1.0]), (2048, 1))
            self.channel_sphere_pressure = np.ones((freqs.size, 3, 2048), dtype=complex)
            self.impedance_matrix = np.zeros((freqs.size, 3, 3), dtype=complex)
            self.n_dof = 10
            self.tag_areas_m2 = {2: 1.0}
            self.meta = {
                "angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
                "balloon_layout": "theta-major; theta 0..180 from +Z",
                "cuda_fused": True, "source_motion": "axial", "spl_reference": "absolute dB",
            }

    mesh = tmp_path / "mesh.msh"
    mesh.write_bytes(b"mesh")
    built = SimpleNamespace(record={"design_hash": "a" * 12, "box": "12in"},
                             mesh_path=mesh, info={"points": 10}, frame_origin_m=(0.0, 0.0, 0.0))
    monkeypatch.setattr(ss, "build_installed", lambda *a, **k: built)
    monkeypatch.setattr(ss, "solve_installed", lambda *a, **k: (FakeResponse(), 1.5))

    case_dir = tmp_path / "case"
    case_dir.mkdir(parents=True)          # build_installed creates it in the real path
    sf._solve_and_store(None, None, case_dir=case_dir, box="12in", backend=None,
                        design_hash="a" * 12, half=True)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    convention = str(case["solver_meta"]["angle_convention"])
    assert "horizontal" in convention and "vertical" in convention
    assert case["solver_meta"]["balloon_layout"].startswith("theta-major")
    with np.load(case_dir / "fields.npz") as z:
        assert "meta" in z.files and "solver_meta" not in z.files
        assert "balloon_dirs" in z.files and "balloon_pressure" in z.files


EARLY_DESIGN = REPO / "runs" / "20261120T084006Z-screen-fc4e18" / "designs" / "4140768780f0"


def test_the_standalone_response_written_before_scoring_is_enough(stored_speaker_case, tmp_path):
    """Regression (smoke 20261212T123200Z-screen-a734ae): evaluate.py writes response.npz before
    the speaker score because _persist writes it only afterwards.  A new candidate therefore has
    response.npz and NO metrics.json when it is scored; that must be enough."""
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    early = tmp_path / "early_design"
    early.mkdir()
    shutil.copyfile(EARLY_DESIGN / "response.npz", early / "response.npz")
    assert not (early / "metrics.json").exists()
    score = sf._score_stored(case_dir, early)
    assert score.terms["score_id"] == sf.SCORE_ID
    assert float(score.l_spk) > 0.0


def test_a_case_record_without_solver_meta_is_not_reused(stored_speaker_case):
    """Regression (smoke 20261212T054310Z-screen-75010c): the score refuses a case whose
    solver_meta does not declare the H/V planes, so such a cache entry must be re-solved."""
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is not None
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    case.pop("solver_meta", None)
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None


def test_the_model_is_part_of_the_cache_identity(stored_speaker_case):
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is not None
    assert sf._cache_is_current(case_dir, design_hash, "12in", "full") is None


# --------------------------------------------------------------------------- cross-run case cache

def _fake_response(freqs):
    """A fake solver response sized on the *requested* grid (not the 51-point reference grid)."""
    from types import SimpleNamespace

    freqs = np.asarray(freqs, dtype=float)
    angles = np.linspace(-90.0, 90.0, 73)
    tags = np.array([2, 3, 4])
    return SimpleNamespace(
        freqs_hz=freqs,
        h_angles_deg=angles,
        channel_tags=tags,
        channel_pressure=np.ones((freqs.size, 3, 2, 73), dtype=complex),
        balloon_dirs=np.tile(np.array([0.0, 0.0, 1.0]), (2048, 1)),
        channel_sphere_pressure=np.ones((freqs.size, 3, 2048), dtype=complex),
        impedance_matrix=np.zeros((freqs.size, 3, 3), dtype=complex),
        n_dof=10, tag_areas_m2={2: 1.0},
        meta={"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, "
                                  "+angle = +Y on vertical",
              "balloon_layout": "theta-major; theta 0..180 from +Z", "cuda_fused": True,
              "source_motion": "axial", "spl_reference": "absolute dB"})


def _install_case_fakes(monkeypatch, seconds: float = 12.5):
    """Fake build + solve + score that still write a real stored case; returns the solve counter."""
    from types import SimpleNamespace

    from hornlab_search.system import speaker_solve as ss

    calls = {"solve": 0}

    def build(design, cfg, box, case_dir, *, half=True, label=None, **kw):
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "mesh.msh").write_bytes(b"synthetic installed mesh\n")
        return SimpleNamespace(record={"design_hash": Path(case_dir).name,
                                       "box": str(box), "model": "half" if half else "full"},
                               mesh_path=case_dir / "mesh.msh", info={"points": 10},
                               frame_origin_m=(0.0, 0.0, 0.0))

    def solve(mesh_path, info, freqs, *args, **kwargs):
        calls["solve"] += 1
        return _fake_response(freqs), seconds

    def score(case_dir, design_dir):
        return SimpleNamespace(l_spk=2.0, terms={"score_id": sf.SCORE_ID},
                               freqs_hz=list(installed_frequencies()),
                               choice=SimpleNamespace(xo_hz=800.0, crossover_type="LR2",
                                                      relative_delay_ms=0.0,
                                                      polarity_woofer=-1.0))

    monkeypatch.setattr(ss, "build_installed", build)
    monkeypatch.setattr(ss, "solve_installed", solve)
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})
    monkeypatch.setattr(sf, "_score_stored", score)
    monkeypatch.delenv(sf.MODEL_ENV, raising=False)
    return calls


def _terms_for(run_dir: Path, design_hash: str, cache_dir: Path, **kw):
    cfg = kw.pop("cfg", _cfg())
    design = kw.pop("design", _design(design_hash))
    return sf.speaker_terms_for(
        design, cfg, run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
        backend=None, f_value=0.5,
        f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0}, cache_dir=cache_dir, **kw)


def test_two_run_dirs_share_one_case_cache(tmp_path, monkeypatch):
    """S3 replay criterion: a fresh run dir finds the case the first run left in the shared cache."""
    calls = _install_case_fakes(monkeypatch, seconds=12.5)
    cache_dir = tmp_path / "cache"
    design_hash = "d" * 12
    run_a = tmp_path / "runs" / "20261213T000000Z-screen-aaaaaa"
    run_b = tmp_path / "runs" / "20261213T000100Z-screen-bbbbbb"
    for run_dir in (run_a, run_b):
        (run_dir / "designs" / design_hash).mkdir(parents=True)

    value_a, terms_a = _terms_for(run_a, design_hash, cache_dir)
    value_b, terms_b = _terms_for(run_b, design_hash, cache_dir)

    assert terms_a["speaker_status"] == "solved" and terms_a["speaker_cache"] == "solved"
    assert terms_b["speaker_status"] == "solved" and terms_b["speaker_cache"] == "hit"
    assert terms_b["speaker_solve_seconds"] == terms_a["speaker_solve_seconds"] == 12.5
    assert value_b == pytest.approx(value_a, abs=0.0)
    assert calls["solve"] == 1, "the replay must not solve the design a second time"
    # the case really is shared and it is not inside either run dir
    assert Path(terms_b["speaker_case_dir"]) == _case(tmp_path, design_hash)
    assert not str(terms_b["speaker_case_dir"]).startswith(str(run_b))


@pytest.mark.parametrize("change", ["box", "model", "score_id", "grid_id"])
def test_a_changed_identity_or_stored_record_resolves_again(tmp_path, monkeypatch, change):
    """A different box/model/score/grid (or a tampered record) is a miss; never a stale hit."""
    calls = _install_case_fakes(monkeypatch, seconds=12.5)
    cache_dir = tmp_path / "cache"
    design_hash = "e" * 12
    run_dir = tmp_path / "runs" / "20261213T000000Z-screen-cccccc"
    (run_dir / "designs" / design_hash).mkdir(parents=True)

    _, terms = _terms_for(run_dir, design_hash, cache_dir)
    assert terms["speaker_cache"] == "solved"
    assert calls["solve"] == 1

    if change == "box":
        _, terms = _terms_for(run_dir, design_hash, cache_dir, box="10in")
        expected_cache, expected_solves = "solved", 2
    elif change == "model":
        monkeypatch.setenv(sf.MODEL_ENV, "full")
        _, terms = _terms_for(run_dir, design_hash, cache_dir)
        expected_cache, expected_solves = "solved", 2
    else:
        case_dir = _case(tmp_path, design_hash)
        record = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
        bad = {"score_id": "speaker_l_spk_v1", "grid_id": "g99_deadbeef"}[change]
        (case_dir / "score.json").write_text(json.dumps(dict(record, **{change: bad})),
                                            encoding="utf-8")
        # The field is still this request's verified physical case: the stale derived score is
        # recomputed with zero solver calls (2026-12-14 audit R2), never re-solved.
        _, terms = _terms_for(run_dir, design_hash, cache_dir)
        expected_cache, expected_solves = "field_hit", 1

    assert terms["speaker_status"] == "solved"
    assert terms["speaker_cache"] == expected_cache, f"{change} must not serve a stale record"
    assert calls["solve"] == expected_solves, "never an extra solve for a verified field"


def test_the_case_dir_ends_with_the_design_hash(tmp_path):
    """smoke_check derives the design hash from case_dir.name; the identity is a parent dir."""
    design_hash = "f" * 12
    case_dir = sf.speaker_case_dir(tmp_path / "cache", design_hash, box="12in", model="half")
    assert case_dir.name == design_hash
    assert case_dir.parent.parent.name == sf.CASE_CACHE_SUBDIR == "speaker_cases"
    assert case_dir.parent.name == sf.speaker_identity("12in", "half")
    assert sf.speaker_identity("12in", "half") != sf.speaker_identity("10in", "half")
    assert sf.speaker_identity("12in", "half") != sf.speaker_identity("12in", "full")


def test_a_superseded_score_definition_is_refused_by_the_guard(stored_speaker_case, monkeypatch):
    """A stored field scored by an older definition must never be presented under the new id."""
    run_dir, design_hash, _ = stored_speaker_case
    # Force the scoring path; the valid cache skips the solve, which is exactly the case we want.
    # Pretend the score module still produces v1 while the fitness expects v2.
    class _Old:
        l_spk = 2.0
        terms = {"score_id": "speaker_l_spk_v1"}
        freqs_hz = np.linspace(300.0, 8000.0, 20)
        choice = type("C", (), {"xo_hz": 800.0, "crossover_type": "LR2",
                                "relative_delay_ms": 0.0, "polarity_woofer": -1.0})()

    monkeypatch.setattr(sf, "_score_stored", lambda case_dir, design_dir: _Old())
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})
    dummy = type("D", (), {"hash": lambda self: design_hash})()
    value, terms = sf.speaker_terms_for(
        dummy, _cfg(), run_dir=run_dir, design_dir=STORED_CASE, backend=None,
        f_value=0.5, f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
        cache_dir=_cache_dir(run_dir))
    assert value == sf.UNSOLVED_VALUE
    assert terms["speaker_status"] == "score_id_mismatch"
    assert terms["speaker_l_spk"] is None


def test_changing_one_mesh_byte_invalidates_the_cache(stored_speaker_case):
    """Owner rule 2026-12-11: the installed mesh sha256 is part of the cache identity."""
    run_dir, design_hash, _ = stored_speaker_case
    case_dir = _case(run_dir, design_hash)
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is not None
    with (case_dir / "mesh.msh").open("ab") as fh:
        fh.write(b"x")
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None
    (case_dir / "mesh.msh").unlink()
    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None


def test_speaker_terms_never_raise_on_a_broken_design(monkeypatch):
    monkeypatch.setattr(sf, "_windows", lambda cfg: {"h": 80.0, "v": 50.0})

    class Bad:
        def hash(self):
            raise RuntimeError("generator exploded")

    value, terms = sf.speaker_terms_for(
        Bad(), object(), run_dir=Path("."), design_dir=Path("."), backend=None,
        f_value=0.5, f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0})
    assert value == sf.UNSOLVED_VALUE
    assert terms["speaker_l_spk"] is None


# --------------------------------------------------------------------------- dispatch

def _run_eval(tmp_path, cfg, monkeypatch):
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search.evaluate import evaluate
    from hornlab_search.design.space import DesignSpace

    backend = SyntheticBackend()
    install_fakes(monkeypatch, backend)
    space = DesignSpace.from_config(cfg)
    store = DatasetStore(tmp_path / "ds")
    ev = evaluate(space.seed, space, cfg, "screen", tmp_path / "run", store, backend,
                  ctx=None)
    return ev


def test_fitness_absent_never_enters_the_fitness_block(smoke_cfg, tmp_path, monkeypatch):
    """With the key absent the speaker path is unreachable and no fitness key is written."""
    from hornlab_search.search import speaker_fitness

    monkeypatch.setattr(speaker_fitness, "speaker_terms_for", _never)
    base = fast_cfg(smoke_cfg)
    ev = _run_eval(tmp_path / "a", base, monkeypatch)
    assert ev.error == ""
    assert not any(k.startswith("speaker_") for k in ev.terms)
    assert "J_v11" not in ev.terms and "fit_raw" not in ev.terms


def test_home_w1_v1_keeps_its_own_branch_and_never_calls_speaker(smoke_cfg, tmp_path, monkeypatch):
    """``home_w1_v1`` must behave exactly as before speaker_v1 existed."""
    from hornlab_search.search import speaker_fitness
    from hornlab_search.search.home_fitness import UNMEASURED_FITNESS

    monkeypatch.setattr(speaker_fitness, "speaker_terms_for", _never)
    home = fast_cfg(smoke_cfg, fitness="home_w1_v1")
    ev = _run_eval(tmp_path / "b", home, monkeypatch)
    # The synthetic response carries no valid W1 loading/angle measurement -> F is UNMEASURED.
    assert ev.objective == UNMEASURED_FITNESS
    assert ev.terms["fit_raw"] == UNMEASURED_FITNESS
    assert ev.terms["fitness_id"] == "home_w1_v1"
    assert not any(k.startswith("speaker_") for k in ev.terms)
    assert "J_v11" in ev.terms


def _never(*a, **k):
    raise AssertionError("speaker code must not run for a non-speaker fitness key")


def test_evaluate_passes_the_context_cache_dir_to_the_speaker_case(smoke_cfg, tmp_path,
                                                                   monkeypatch):
    """The shared case root is the run's horn cache: evaluate must hand ctx.cache_dir over."""
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.design.space import DesignSpace
    from hornlab_search.search import speaker_fitness
    from hornlab_search.search.evaluate import evaluate, make_context

    seen: dict = {}

    def capture(design, cfg, **kwargs):
        seen.update(kwargs)
        return 0.5, {"fitness_id": speaker_fitness.FITNESS_ID, "speaker_status": "solved"}

    monkeypatch.setattr(speaker_fitness, "speaker_terms_for", capture)
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1")
    backend = SyntheticBackend()
    install_fakes(monkeypatch, backend)
    store = DatasetStore(tmp_path / "ds")
    cache_dir = tmp_path / "horn_cache"
    ctx = make_context(cfg, store, cache_dir=cache_dir)
    space = DesignSpace.from_config(cfg)
    evaluate(space.seed, space, cfg, "screen", tmp_path / "run", store, backend, ctx=ctx)
    assert seen["cache_dir"] == cache_dir
    assert seen["run_dir"] == tmp_path / "run"


def test_speaker_v1_gates_before_any_installed_solve(smoke_cfg, tmp_path, monkeypatch):
    from hornlab_search.search import speaker_fitness

    monkeypatch.setattr(speaker_fitness, "angle_gate",
                        lambda f_terms, cfg: (False, {"speaker_gate_status": "failed",
                                                      "speaker_gate_reason": "test gate"}))
    from hornlab_search.system import speaker_solve

    monkeypatch.setattr(speaker_solve, "build_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not build")))
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1")
    ev = _run_eval(tmp_path / "c", cfg, monkeypatch)
    assert ev.terms["speaker_status"] == "angle_gate_failed"
    assert ev.objective == speaker_fitness.UNSOLVED_VALUE
    assert ev.terms["J_v11"] is not None and ev.terms["F"] is not None


def test_three_consecutive_speaker_refusals_stop_the_search_resumably(smoke_cfg, tmp_path,
                                                                     monkeypatch):
    """Smoke 20261212T123200Z-screen-a734ae: error-free 1000-point speaker rows counted as valid
    and the run finished "clean" after 15 of them.  Now they are speaker_invalid and 3 in a row
    abort the run (resumable), so a broken whole-speaker path cannot burn a queue slot."""
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search import cma as cma_mod
    from hornlab_search.search import speaker_fitness
    from hornlab_search.search.evaluate import read_ndjson
    from test_search_support import LIBS

    def refusing_terms(*a, **k):
        return speaker_fitness.UNSOLVED_VALUE, {
            "fitness_id": speaker_fitness.FITNESS_ID, "speaker_status": "score_failed",
            "speaker_reason": "synthetic refusal", "speaker_l_spk": None}

    monkeypatch.setattr(speaker_fitness, "speaker_terms_for", refusing_terms)
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1", budget_counts="valid", max_attempts=9)
    backend = SyntheticBackend()
    install_fakes(monkeypatch, backend)
    with pytest.raises(cma_mod.SpeakerUnhealthyError, match="consecutive speaker_v1 refusals"):
        cma_mod.search(cfg, tmp_path / "r", "screen", backend=backend, budget=6,
                       store=DatasetStore(tmp_path / "ds"), lib_shas=LIBS)
    rows = read_ndjson(tmp_path / "r" / "search.ndjson")
    assert 2 <= len(rows) <= cma_mod.MAX_CONSECUTIVE_SPEAKER_FAILURES + 1
    assert all(r["objective"] == speaker_fitness.UNSOLVED_VALUE for r in rows)
    meta = json.loads((tmp_path / "r" / "run.json").read_text(encoding="utf-8"))
    assert meta["status"] == "aborted" and "SpeakerUnhealthyError" in meta["stop_reason"]
    assert meta["budget_counts"]["valid"] == 0
    assert meta["budget_counts"]["speaker_invalid"] >= cma_mod.MAX_CONSECUTIVE_SPEAKER_FAILURES


def test_angle_gate_refusals_are_counted_but_never_abort_the_search(smoke_cfg, tmp_path,
                                                                   monkeypatch):
    """A horn outside the one-constant-angle window is a legitimate refusal, not a broken
    pipeline: three (or nine) in a row must be counted speaker_invalid, not abort the run."""
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search import cma as cma_mod
    from hornlab_search.search import speaker_fitness
    from hornlab_search.search.evaluate import read_ndjson
    from test_search_support import LIBS

    monkeypatch.setattr(speaker_fitness, "angle_gate",
                        lambda f_terms, cfg: (False, {"speaker_gate_status": "failed",
                                                      "speaker_gate_reason": "synthetic"}))
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1", budget_counts="valid", max_attempts=6)
    backend = SyntheticBackend()
    install_fakes(monkeypatch, backend)
    cma_mod.search(cfg, tmp_path / "r", "screen", backend=backend, budget=3,
                   store=DatasetStore(tmp_path / "ds"), lib_shas=LIBS)
    rows = read_ndjson(tmp_path / "r" / "search.ndjson")
    assert all(r["terms"]["speaker_status"] == "angle_gate_failed" for r in rows)
    meta = json.loads((tmp_path / "r" / "run.json").read_text(encoding="utf-8"))
    assert meta["status"] == "finished" and meta["stop_reason"] == "budget"
    assert meta["budget_counts"]["valid"] == 0
    assert meta["budget_counts"]["speaker_invalid"] == len(rows) == 6


def test_strict_resample_replaces_a_gate_refusal_instead_of_stopping(smoke_cfg, tmp_path,
                                                                    monkeypatch):
    """Queue 2 runs are strict.  A gate-failed design must be replaced like a geometry refusal,
    not end the run with `strict_uneligible` (which is what the 11:47 smoke did on its first
    out-of-window horn)."""
    from hornlab_search.dataset.store import DatasetStore
    from hornlab_search.search import cma as cma_mod
    from hornlab_search.search import speaker_fitness
    from hornlab_search.search.evaluate import read_ndjson
    from test_search_support import LIBS

    calls = {"n": 0}

    def gate(f_terms, cfg):
        calls["n"] += 1
        if calls["n"] == 1:                     # the seed passes, later draws fail
            return True, {"speaker_gate_status": "passed", "speaker_gate_reason": ""}
        return False, {"speaker_gate_status": "failed", "speaker_gate_reason": "synthetic"}

    from types import SimpleNamespace

    choice = SimpleNamespace(xo_hz=800.0, crossover_type="LR2", relative_delay_ms=0.5,
                             polarity_woofer=1.0)
    fake_score = SimpleNamespace(terms={"score_id": speaker_fitness.SCORE_ID,
                                        "l_spk_installed_only": 2.0},
                                 l_spk=2.9, choice=choice, freqs_hz=[800.0])
    monkeypatch.setattr(speaker_fitness, "angle_gate", gate)

    def fake_solve(*a, **k):
        case_dir = Path(k["case_dir"])
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "mesh.msh").write_bytes(b"synthetic installed mesh\n")
        return {"seconds": 1.0, "dofs": 100, "n_frequencies": 28}

    monkeypatch.setattr(speaker_fitness, "_solve_and_store", fake_solve)
    monkeypatch.setattr(speaker_fitness, "_score_stored", lambda *a, **k: fake_score)
    cfg = dataclasses.replace(fast_cfg(smoke_cfg, fitness="speaker_v1", budget_counts="valid",
                                       infeasible_penalty="resample_strict", max_attempts=200),
                              brief=_cfg().brief)
    backend = SyntheticBackend()
    install_fakes(monkeypatch, backend)
    cma_mod.search(cfg, tmp_path / "r", "screen", backend=backend, budget=3,
                   store=DatasetStore(tmp_path / "ds"), lib_shas=LIBS)
    rows = read_ndjson(tmp_path / "r" / "search.ndjson")
    statuses = [r["terms"]["speaker_status"] for r in rows]
    assert statuses[0] == "solved" and statuses[1] == "angle_gate_failed"
    assert len(rows) == 1 + cma_mod.STRICT_REPLACEMENTS + 1   # seed + initial + replacements
    meta = json.loads((tmp_path / "r" / "run.json").read_text(encoding="utf-8"))
    assert meta["stop_reason"] == "strict_refused_slot"
    assert meta["budget_counts"]["valid"] == 1
    assert meta["budget_counts"]["speaker_invalid"] == cma_mod.STRICT_REPLACEMENTS + 1


# --------------------------------------------------------------------------- verified cache
#
# The opt-in B2 guard.  Every test here is CPU-only: the stored field is a real one copied into
# the case cache, the builder/solver are dependency-injected spies, and subprocess/Popen plus the
# in-loop solve boundary are tripwires.  No test starts a solver, a worker or a stage run.

def _physical_inputs(case_dir: Path) -> dict:
    """The eleven discriminants the inspector requires, with the true fields sha256."""
    inputs = {name: f"declared {name}" for name in sf.VERIFIED_CACHE_INPUT_KEYS
              if name != "fields_sha256"}
    inputs["fields_sha256"] = hashlib.sha256(
        (Path(case_dir) / "fields.npz").read_bytes()).hexdigest()
    return inputs


def _guard(design_hash: str, case_dir: Path, *, box: str = "12in", model: str = "half",
           authorized_by: str = "owner:rev6-campaign", physical_identity=None, **over) -> dict:
    if physical_identity is None:
        case = json.loads((Path(case_dir) / "case.json").read_text(encoding="utf-8"))
        physical_identity = case["physical_identity"]
    guard = {"authorized_by": authorized_by,
             "request": sf.verified_cache_request(design_hash, box, model,
                                                  physical_identity=physical_identity),
             "physical_inputs": _physical_inputs(case_dir)}
    guard.update(over)
    return guard


def _write_score(case_dir: Path, design_hash: str, *, bound: bool) -> dict:
    """Write the current score.json exactly as the guarded route does; return the payload."""
    case = json.loads((Path(case_dir) / "case.json").read_text(encoding="utf-8"))
    identity = case["physical_identity"]
    manifest = case["physical_inputs"]
    score = score_case(case_dir, horn_response=None)
    fields_sha = hashlib.sha256((Path(case_dir) / "fields.npz").read_bytes()).hexdigest()
    payload = {
        "cache_schema": sf.CACHE_SCHEMA, "score_id": sf.SCORE_ID, "design_hash": design_hash,
        "box": "12in", "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(), "model": "half",
        "score_frequencies": len(score.freqs_hz),
        "mesh_sha256": hashlib.sha256((Path(case_dir) / "mesh.msh").read_bytes()).hexdigest(),
        "fields_sha256": fields_sha,
        "pose_offset_mm": manifest["placement"]["pose_offset_mm"],
        "physical_identity": identity, "physical_inputs": manifest,
        "seconds": 1.0, "dofs": 100, "l_spk": float(score.l_spk),
        "terms": dict(score.terms),
    }
    if bound:
        payload["verified_cache"] = sf._verified_binding(
            case_dir, design_hash=design_hash, box="12in", model="half",
            physical_inputs=_physical_inputs(case_dir), authorized_by="owner:rev6-campaign",
            physical_identity=identity)
    (Path(case_dir) / "score.json").write_text(json.dumps(payload, default=str), encoding="utf-8")
    return payload


@pytest.fixture
def verified_case(tmp_path):
    """The real stored field in the shared cache, under the v3 producer manifest."""
    source = json.loads((STORED_CASE / "case.json").read_text(encoding="utf-8"))
    design_hash = source["design_hash"]
    manifest, identity, cfg, design = _manifest_for(design_hash)
    case_dir = _case(tmp_path, design_hash, cfg=cfg, design=design)
    mesh = b"synthetic installed mesh for the verified-cache guard\n"
    _coherent_case(case_dir, design_hash, manifest=manifest, identity=identity,
                   mesh_bytes=mesh, fields_source=STORED_CASE / "fields.npz",
                   base_case=STORED_CASE / "case.json")
    return tmp_path, design_hash, case_dir


def _vc_cfg():
    return _cfg()


def _vc_terms(run_dir: Path, design_hash: str, guard: dict):
    dummy = _design(design_hash)
    return sf.speaker_terms_for(
        dummy, _vc_cfg(), run_dir=run_dir, design_dir=Path(run_dir) / "designs" / design_hash,
        backend=None, f_value=0.5,
        f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
        cache_dir=_cache_dir(run_dir), verified_cache=guard)


def _no_solver(monkeypatch) -> None:
    """Tripwire every route from the guard to a builder, solver, in-loop store or process."""
    import subprocess

    from hornlab_search.system import speaker_solve

    def boom(*a, **k):
        raise AssertionError("the verified-cache route must not build/solve/spawn")

    for name in ("run", "Popen", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, boom)
    monkeypatch.setattr(speaker_solve, "build_installed", boom)
    monkeypatch.setattr(speaker_solve, "solve_installed", boom)
    monkeypatch.setattr(sf, "_solve_and_store", boom)


def _assert_blocked(value, terms, token: str) -> None:
    assert value == sf.UNSOLVED_VALUE
    assert terms["speaker_status"] == "verified_cache_blocked"
    assert terms["speaker_verified_cache_blocker"] == token
    assert terms["speaker_reason"].startswith(token + ":")
    assert terms["speaker_l_spk"] is None
    assert "speaker_value" in terms and terms["speaker_value"] == sf.UNSOLVED_VALUE


def test_verified_cache_reuses_a_bound_case_with_zero_solver_calls(verified_case, monkeypatch):
    """A verified, authorized, unchanged case is served from the cache: no builder, no solver."""
    run_dir, design_hash, case_dir = verified_case
    payload = _write_score(case_dir, design_hash, bound=True)
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))

    assert terms["speaker_status"] == "solved", terms
    assert terms["speaker_cache"] == "verified_hit"
    assert terms["speaker_verified_cache"] == "reuse"
    assert terms["speaker_l_spk"] == pytest.approx(payload["l_spk"], abs=0.0)
    assert value == pytest.approx(payload["l_spk"] + sf.KAPPA * 0.5, abs=0.0)


def _stored_response(freqs=None):
    """The stored complex field as a solver response **on the requested grid**.

    The stored control is a 51-point reference field.  A fake solver must answer on the grid it was
    asked for; the reference arrays are therefore interpolated onto ``freqs`` (a fixture transform,
    never production behaviour).  Returning the 51-point arrays under a 28-point request is the
    exact defect the 2026-12-14 audit closed.
    """
    from types import SimpleNamespace

    wanted = np.asarray(installed_frequencies() if freqs is None else freqs, dtype=float)
    with np.load(STORED_CASE / "fields.npz") as z:
        src = np.asarray(z["freqs_hz"], dtype=float)
        arrays = {
            "pressure": _interp_complex_axis0(np.asarray(z["pressure"]), src, wanted),
            "balloon_pressure": _interp_complex_axis0(np.asarray(z["balloon_pressure"]), src, wanted),
            "impedance": _interp_complex_axis0(np.asarray(z["impedance"]), src, wanted),
            "angles_deg": np.asarray(z["angles_deg"], dtype=float),
            "channel_tags": np.asarray(z["channel_tags"]),
            "balloon_dirs": np.asarray(z["balloon_dirs"], dtype=float),
        }
    payload = json.loads((STORED_CASE / "case.json").read_text(encoding="utf-8"))
    return SimpleNamespace(
        freqs_hz=wanted,
        h_angles_deg=arrays["angles_deg"],
        channel_tags=arrays["channel_tags"],
        channel_pressure=arrays["pressure"],
        balloon_dirs=arrays["balloon_dirs"],
        channel_sphere_pressure=arrays["balloon_pressure"],
        impedance_matrix=arrays["impedance"],
        n_dof=100,
        tag_areas_m2={int(tag): float(area) for tag, area in payload["tag_areas_m2"].items()},
        meta=dict(payload["solver_meta"]),
    )


def _count_solver(monkeypatch) -> dict:
    """Dependency-injected builder/solver spies that write a verifiable stored case."""
    from types import SimpleNamespace

    from hornlab_search.system import speaker_solve as ss

    counts = {"build": 0, "solve": 0}

    def build(design, cfg, box, case_dir, *, half=True, label=None, **kw):
        counts["build"] += 1
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(STORED_CASE / "mesh.msh", case_dir / "mesh.msh")
        case = json.loads((STORED_CASE / "case.json").read_text(encoding="utf-8"))
        return SimpleNamespace(record=case, mesh_path=case_dir / "mesh.msh", info={"points": 10},
                               frame_origin_m=(0.0, 0.0, 0.0))

    def solve(mesh_path, info, freqs, *args, **kwargs):
        counts["solve"] += 1
        return _stored_response(freqs), 12.5

    monkeypatch.setattr(ss, "build_installed", build)
    monkeypatch.setattr(ss, "solve_installed", solve)
    return counts


def _fake_score():
    from types import SimpleNamespace

    return SimpleNamespace(
        l_spk=2.0, terms={"score_id": sf.SCORE_ID, "l_spk_installed_only": 2.0},
        freqs_hz=[100.0, 200.0],
        choice=SimpleNamespace(xo_hz=800.0, crossover_type="LR2", relative_delay_ms=0.0,
                               polarity_woofer=-1.0))


def test_verified_cache_binds_a_scoreless_verified_field_without_solving(verified_case,
                                                                          monkeypatch):
    """A verified field without a score or binding is re-scored and bound: zero solver calls.

    2026-12-14 audit R2: the field is the expensive evidence and a missing derived score is not a
    physical miss.  Re-solving it would rewrite a fully verified case.
    """
    run_dir, design_hash, case_dir = verified_case
    counts = _count_solver(monkeypatch)
    monkeypatch.setattr(sf, "_score_stored", lambda *a, **k: _fake_score())

    _, terms = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))
    assert terms["speaker_verified_cache"] == "solve"
    assert terms["speaker_cache"] == "verified_field_reuse", terms
    assert terms["speaker_verified_field_reuse"] is True
    assert counts == {"build": 0, "solve": 0}, "a stored verified field must never be re-solved"
    stored = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
    assert "verified_cache" in stored
    _, again = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))
    assert again["speaker_cache"] == "verified_hit"
    assert counts == {"build": 0, "solve": 0}


def test_verified_cache_legacy_case_without_a_binding_is_a_miss_not_a_reuse(verified_case,
                                                                           monkeypatch):
    """A score written before the guard existed is re-verified from the field and bound."""
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=False)
    counts = _count_solver(monkeypatch)
    monkeypatch.setattr(sf, "_score_stored", lambda *a, **k: _fake_score())

    _, terms = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))
    assert terms["speaker_verified_cache"] == "solve"
    assert terms["speaker_cache"] == "verified_field_reuse"
    assert counts == {"build": 0, "solve": 0}
    assert "verified_cache" in json.loads((case_dir / "score.json").read_text(encoding="utf-8"))


def test_verified_cache_blocks_a_replay_miss(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    guard = _guard(design_hash, case_dir)
    shutil.rmtree(case_dir)                      # the replay target is gone
    guard["replay_case_dir"] = str(case_dir)
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_REPLAY_MISS)


def test_verified_cache_blocks_a_replay_of_an_unbound_case(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=False)
    guard = _guard(design_hash, case_dir)
    guard["replay_case_dir"] = str(case_dir)
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_REPLAY_MISS)


def test_verified_cache_blocks_stale_evidence(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    with (case_dir / "mesh.msh").open("ab") as fh:      # one byte changes the installed mesh
        fh.write(b"x")
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_STALE_EVIDENCE)


def test_verified_cache_blocks_a_malformed_guard(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    guard = _guard(design_hash, case_dir)
    del guard["physical_inputs"]
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_MALFORMED)


def test_verified_cache_blocks_an_unauthorized_request(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash,
                             _guard(design_hash, case_dir, authorized_by="   "))
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_NO_GRANT)


def test_verified_cache_blocks_a_changed_request(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    guard = _guard(design_hash, case_dir)
    guard["request"] = sf.verified_cache_request("f" * 12, "12in", "half")
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_REQUEST_CHANGED)


def test_verified_cache_blocks_an_unverified_case(verified_case, monkeypatch):
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    case["status"] = "built"                    # claims to be current but not solved
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, _guard(design_hash, case_dir))
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_UNVERIFIED_CASE)


def test_verified_cache_blocks_a_changed_physical_declaration(verified_case, monkeypatch):
    """Same bytes, different declared basis: the binding no longer describes this case."""
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    guard = _guard(design_hash, case_dir)
    guard["physical_inputs"] = dict(guard["physical_inputs"], solver="declared something else")
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_STALE_EVIDENCE)


def test_verified_cache_blocks_on_a_broken_guard_instead_of_raising(verified_case, monkeypatch):
    """A guard that cannot even be evaluated is a blocker row, never an exception."""
    run_dir, design_hash, case_dir = verified_case
    _write_score(case_dir, design_hash, bound=True)
    guard = _guard(design_hash, case_dir)
    guard["replay_case_dir"] = 12345             # not path-like: Path() raises
    _no_solver(monkeypatch)

    value, terms = _vc_terms(run_dir, design_hash, guard)
    _assert_blocked(value, terms, sf.VERIFIED_CACHE_MALFORMED)


def test_frozen_v2_scoring_is_unaffected_by_the_guard(verified_case, monkeypatch):
    """The default path (no guard) still writes the v2 score and no verified-cache key at all."""
    run_dir, design_hash, case_dir = verified_case
    payload = _write_score(case_dir, design_hash, bound=False)
    _no_solver(monkeypatch)

    value, terms = _terms_for(run_dir, design_hash, _cache_dir(run_dir))   # default path

    assert terms["speaker_status"] == "solved", terms
    assert terms["speaker_cache"] == "hit"
    assert terms["speaker_score_id"] == "speaker_l_spk_v2"
    assert terms["speaker_l_spk"] == pytest.approx(payload["l_spk"], abs=0.0)
    assert value == pytest.approx(payload["l_spk"] + sf.KAPPA * 0.5, abs=0.0)
    assert not any(key.startswith("speaker_verified_cache") for key in terms)
    written = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
    assert "verified_cache" not in written
    assert written["score_id"] == "speaker_l_spk_v2"


# --------------------------------------------------------------------------- driver-exit physical cache identity
# Required regression coverage (2026-12-14): changing the resolved driver exit must never return
# an incompatible installed result; repeated identical physics hits; historical v2 reuse only
# under explicit legacy justification; malformed/missing identity refuses without fallback.

def _exit_sensitive_fakes(monkeypatch):
    """CPU spies: build writes a mesh keyed by the resolved exit; score derives L_spk from it."""
    from types import SimpleNamespace
    from hornlab_search.system import speaker_solve as ss

    calls = {"build": 0, "solve": 0}

    def build(design, cfg, box, case_dir, *, half=True, label=None, **kw):
        calls["build"] += 1
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        drv = (getattr(cfg, "brief", None) or {}).get("driver") or {}
        tag = f"{drv.get('exit_radius_mm')}:{drv.get('exit_angle_deg')}:{box}:{half}:{kw.get('pose_offset_mm')}"
        (case_dir / "mesh.msh").write_bytes(tag.encode())
        return SimpleNamespace(record={"design_hash": Path(case_dir).name, "box": str(box)},
                               mesh_path=case_dir / "mesh.msh", info={"points": 10},
                               frame_origin_m=(0.0, 0.0, 0.0))

    def solve(mesh_path, info, freqs, *args, **kwargs):
        calls["solve"] += 1
        return _fake_response(freqs), 2.5

    def score(case_dir, design_dir):
        manifest = json.loads((Path(case_dir) / "case.json").read_text(encoding="utf-8"))["physical_inputs"]
        ex = manifest["driver_exit"]
        l_spk = 1.0 + float(ex["radius_mm"]) / 10.0 + float(ex["angle_deg"]) / 100.0
        return SimpleNamespace(l_spk=l_spk, terms={"score_id": sf.SCORE_ID,
                                                   "l_spk_installed_only": l_spk},
                               freqs_hz=list(installed_frequencies()),
                               choice=SimpleNamespace(xo_hz=900.0, crossover_type="LR4",
                                                      relative_delay_ms=0.0,
                                                      polarity_woofer=1.0))

    monkeypatch.setattr(ss, "build_installed", build)
    monkeypatch.setattr(ss, "solve_installed", solve)
    monkeypatch.setattr(sf, "_score_stored", score)
    monkeypatch.delenv(sf.MODEL_ENV, raising=False)
    return calls


def test_driver_exit_change_cannot_reuse_installed_result(tmp_path, monkeypatch):
    """The verified reproducer, fixed: three exits solve once each and never cross-hit."""
    calls = _exit_sensitive_fakes(monkeypatch)
    cache_dir = tmp_path / "cache"
    design_hash = "abcdef123456"
    design = _design(design_hash)
    run_dir = tmp_path / "run"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    exits = [(18.0, 2.0), (12.7, 2.0), (12.7, 7.0)]
    cfgs = {e: _cfg(*e) for e in exits}
    manifests = {e: sf.resolved_physical_inputs(design, cfgs[e], box="12in", model="half",
                                                 design_hash=design_hash) for e in exits}
    digests = {e: sf.physical_identity_digest(m) for e, m in manifests.items()}
    identities = {e: sf.speaker_identity("12in", "half", physical_identity=digests[e],
                                         pose_offset_mm=None) for e in exits}
    dirs = {e: sf.speaker_case_dir(cache_dir, design_hash, box="12in", model="half",
                                   physical_identity=digests[e]) for e in exits}
    assert len(set(digests.values())) == len(exits) == len(set(identities.values()))
    assert len(set(str(p) for p in dirs.values())) == len(exits)
    assert [manifests[e]["driver_exit"]["legacy"] for e in exits] == [True, False, False]

    first = {}
    for e in exits:
        value, terms = sf.speaker_terms_for(
            design, cfgs[e], run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
            backend=None, f_value=0.5,
            f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0}, cache_dir=cache_dir)
        first[e] = (value, terms)
        assert terms["speaker_status"] == "solved" and terms["speaker_cache"] == "solved"
        assert terms["speaker_case_dir"] == str(dirs[e])
        expected_l = 1.0 + e[0] / 10.0 + e[1] / 100.0
        assert terms["speaker_l_spk"] == pytest.approx(expected_l)
    assert calls == {"build": 3, "solve": 3}
    # Repeat identical physical configuration: hit, no solver call, same result.
    for e in exits:
        value, terms = sf.speaker_terms_for(
            design, cfgs[e], run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
            backend=None, f_value=0.5,
            f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0}, cache_dir=cache_dir)
        assert terms["speaker_cache"] == "hit" and terms["speaker_status"] == "solved"
        assert value == pytest.approx(first[e][0])
    assert calls == {"build": 3, "solve": 3}


def test_physical_input_manifest_binds_exit_source_geometry_cabinet_placement_numerical():
    design_hash = "abcdef123456"
    cfg = _cfg()
    manifest = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in",
                                           model="half", design_hash=design_hash)
    assert manifest["schema"] == sf.PHYSICAL_IDENTITY_SCHEMA
    assert manifest["driver_exit"]["radius_mm"] == 18.0
    assert manifest["driver_exit"]["angle_deg"] == 2.0
    assert manifest["driver_exit"]["legacy"] is True
    assert manifest["source"]["cap"] == "auto" and manifest["source"]["source_motion"] == "axial"
    assert manifest["geometry"]["effective_scale"] == 1.0
    assert manifest["geometry"]["mesh_spec"]["epw"] == float(cfg.mesh.epw)
    assert manifest["geometry"]["mesh_spec"]["f_max_hz"] == 4000.0
    assert manifest["geometry"]["mesh_cache_key"]
    assert manifest["cabinet"]["box"] == "12in"
    assert manifest["cabinet"]["box_parameters"]["width_m"] == pytest.approx(0.42)
    assert len(manifest["cabinet"]["cabinet_mesh_sha256"]) == 64
    assert manifest["placement"]["pose_offset_mm"] == [0.0, 0.0, 0.0]
    assert manifest["numerical"]["model"] == "half"
    assert manifest["numerical"]["grid_id"] == installed_grid_id()
    assert manifest["numerical"]["solver"]["mesh_scale"] == 1.0
    assert manifest["numerical"]["solver"]["backend"] == "beat_cuda"

    base_digest = sf.physical_identity_digest(manifest)
    variants = {
        "exit_radius": _cfg(12.7, 2.0),
        "exit_angle": _cfg(18.0, 7.0),
        "source_cap": _cfg(18.0, 2.0, source_cap=60.0),
        "epw": _cfg(18.0, 2.0, epw=float(cfg.mesh.epw) + 1.0),
    }
    for label, variant in variants.items():
        changed = sf.resolved_physical_inputs(_design(design_hash), variant, box="12in",
                                               model="half", design_hash=design_hash)
        assert sf.physical_identity_digest(changed) != base_digest, label
    for change in ({"box": "10in"}, {"model": "full"},
                   {"pose_offset_mm": (0.0, 5.0, 0.0)},
                   {"design_hash": "123456abcdef"}):
        kwargs = {"box": "12in", "model": "half", "design_hash": design_hash,
                  "pose_offset_mm": None}
        kwargs.update(change)
        dh = kwargs["design_hash"]
        changed = sf.resolved_physical_inputs(_design(dh), cfg, **kwargs)
        assert sf.physical_identity_digest(changed) != base_digest, change


def test_dsp_only_change_keeps_physical_identity_and_cache_hit(tmp_path, monkeypatch):
    calls = _install_case_fakes(monkeypatch, seconds=7.5)
    cache_dir = tmp_path / "cache"
    design_hash = "c0ffee123456"
    run_dir = tmp_path / "runs" / "20261214T000000Z-screen-dsp001"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    base_cfg = _cfg()
    base_manifest = sf.resolved_physical_inputs(_design(design_hash), base_cfg, box="12in",
                                                model="half", design_hash=design_hash)
    base_digest = sf.physical_identity_digest(base_manifest)
    value_a, terms_a = _terms_for(run_dir, design_hash, cache_dir, cfg=base_cfg)
    assert terms_a["speaker_cache"] == "solved"

    dsp_cfg = dataclasses.replace(
        base_cfg,
        weights={"cov_profile": 2.0, "flat": 1.0},
        target_raw={"band_lo_hz": 350.0, "band_hi_hz": 8000.0},
        search=dataclasses.replace(base_cfg.search, fitness="home_w1_v1"),
        brief={**base_cfg.brief, "weights": {"cov_profile": 2.0},
               "target": {**base_cfg.brief["target"], "band_hi_hz": 8000.0}})
    dsp_manifest = sf.resolved_physical_inputs(_design(design_hash), dsp_cfg, box="12in",
                                               model="half", design_hash=design_hash)
    assert sf.physical_identity_digest(dsp_manifest) == base_digest
    assert dsp_manifest == base_manifest
    value_b, terms_b = _terms_for(run_dir, design_hash, cache_dir, cfg=dsp_cfg)
    assert terms_b["speaker_cache"] == "hit" and terms_b["speaker_status"] == "solved"
    assert value_b == pytest.approx(value_a, abs=0.0)
    assert calls["solve"] == 1, "a DSP/scoring-only change must retain the compatible physical fields"


def test_tampered_or_incompatible_manifests_fail_closed(tmp_path, monkeypatch):
    calls = _install_case_fakes(monkeypatch, seconds=3.0)
    cache_dir = tmp_path / "cache"
    design_hash = "deadbeef0001"
    run_dir = tmp_path / "runs" / "20261214T000000Z-screen-tamp01"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    cfg = _cfg()
    manifest = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in",
                                           model="half", design_hash=design_hash)
    ident = sf.physical_identity_digest(manifest)
    _terms_for(run_dir, design_hash, cache_dir, cfg=cfg)
    case_dir = sf.speaker_case_dir(cache_dir, design_hash, box="12in", model="half",
                                   physical_identity=ident)
    assert calls["solve"] == 1

    def changed(score_fn, case_fn):
        score = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
        case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        score_fn(score)
        case_fn(case)
        (case_dir / "score.json").write_text(json.dumps(score), encoding="utf-8")
        (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")

    def reset():
        # Rebuild from scratch by deleting and solving again.
        shutil.rmtree(case_dir)
        calls_before = calls["solve"]
        _terms_for(run_dir, design_hash, cache_dir, cfg=cfg)
        assert calls["solve"] == calls_before + 1

    tamper = [
        (lambda s: s["physical_inputs"]["driver_exit"].__setitem__("angle_deg", 7.0), lambda c: None),
        (lambda s: s.__setitem__("physical_identity", "0" * 64), lambda c: None),
        (lambda s: None, lambda c: c["producer_manifest"].__setitem__("fields_sha256", "0" * 64)),
        (lambda s: None, lambda c: c["physical_inputs"]["cabinet"]["box_parameters"].__setitem__("width_m", 0.999)),
        (lambda s: None, lambda c: c.__setitem__("physical_identity", "1" * 64)),
        (lambda s: None, lambda c: c["producer_manifest"].__setitem__("mesh_sha256", "2" * 64)),
    ]
    for i, (score_fn, case_fn) in enumerate(tamper):
        changed(score_fn, case_fn)
        assert sf._cache_is_current(case_dir, design_hash, "12in", "half",
                                    expected_physical=manifest,
                                    expected_physical_identity=ident) is None, i
        reset()


def _write_legacy_v2_case(cache_dir: Path, design_hash: str, *, cfg, l_spk: float = 4.2):
    """A pre-manifest v2 case in the historical legacy directory.

    The v2 record has no driver-exit record at all, which is the point: ``cfg`` is the configuration
    that *claims* to have produced it, and a test can write the same directory from an alternate
    exit to reproduce the reverse collision.
    """
    manifest = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in",
                                           model="half", design_hash=design_hash)
    legacy_dir = sf.legacy_speaker_case_dir(cache_dir, design_hash, box="12in", model="half")
    legacy_dir.mkdir(parents=True, exist_ok=True)
    mesh = b"legacy v2 installed mesh\n"
    (legacy_dir / "mesh.msh").write_bytes(mesh)
    _fields_on_grid(legacy_dir, manifest)
    fields = (legacy_dir / "fields.npz").read_bytes()
    case = {
        "schema": "hornlab-two-way-library-v1", "status": "solved",
        "design_hash": design_hash, "box": "12in",
        "box_parameters": manifest["cabinet"]["box_parameters"],
        "cabinet_mesh_sha256": manifest["cabinet"]["cabinet_mesh_sha256"],
        "elements_per_wavelength": manifest["geometry"]["mesh_spec"]["epw"],
        "f_max_hz": manifest["geometry"]["mesh_spec"]["f_max_hz"],
        "distance_m": manifest["numerical"]["solver"]["distance_m"],
        "frequencies": int(manifest["numerical"]["n_frequencies"]),
        "mesh": {"sha256": hashlib.sha256(mesh).hexdigest()},
        "solver_meta": {
            "angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
            "balloon_layout": "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by sin(theta)",
            "cuda_fused": True, "source_motion": "axial", "spl_reference": "absolute dB"},
    }
    (legacy_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    score = {
        "cache_schema": sf.LEGACY_CACHE_SCHEMA, "score_id": sf.SCORE_ID,
        "design_hash": design_hash, "box": "12in",
        "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(), "model": "half",
        "score_frequencies": int(manifest["numerical"]["n_frequencies"]),
        "mesh_sha256": hashlib.sha256(mesh).hexdigest(),
        "fields_sha256": hashlib.sha256(fields).hexdigest(),
        "seconds": 9.0, "dofs": 50, "l_spk": float(l_spk), "terms": {"score_id": sf.SCORE_ID},
    }
    (legacy_dir / "score.json").write_text(json.dumps(score), encoding="utf-8")
    return legacy_dir


def _fake_choice_score(l_spk=4.2):
    from types import SimpleNamespace

    return SimpleNamespace(l_spk=l_spk, terms={"score_id": sf.SCORE_ID,
                                               "l_spk_installed_only": l_spk},
                           freqs_hz=list(installed_frequencies()),
                           choice=SimpleNamespace(xo_hz=900.0, crossover_type="LR4",
                                                  relative_delay_ms=0.0, polarity_woofer=1.0))


def test_ambiguous_legacy_v2_is_never_served_automatically(tmp_path, monkeypatch):
    """2026-12-14 audit FAIL 2, both directions.

    The requested configuration cannot prove which exit produced a pre-manifest v2 field, so an
    18 mm / 2 deg request must never be answered from the shared legacy directory - even when that
    directory was in fact produced by a 12.7 mm exit.  The automatic path re-solves into this
    request's v3 identity; the historical bytes stay untouched; the explicit legacy predicate still
    shows why the automatic refusal is required.
    """
    from types import SimpleNamespace
    from hornlab_search.system import speaker_solve as ss

    cache_dir = tmp_path / "cache"
    design_hash = "1e6ac1234567"
    run_dir = tmp_path / "run"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    legacy_cfg = _cfg()                                   # 18 mm / 2 deg request
    alternate_cfg = _cfg(12.7, 2.0)                       # the exit that actually produced it
    legacy_dir = _write_legacy_v2_case(cache_dir, design_hash, cfg=alternate_cfg)
    original_score = (legacy_dir / "score.json").read_bytes()
    original_fields = (legacy_dir / "fields.npz").read_bytes()

    # The ambiguity is real: asked directly, the legacy predicate accepts this directory.
    legacy_manifest = sf.resolved_physical_inputs(
        _design(design_hash), legacy_cfg, box="12in", model="half", design_hash=design_hash)
    assert sf._legacy_reuse_justified(legacy_manifest) is True
    assert sf._cache_is_current(
        legacy_dir, design_hash, "12in", "half", expected_physical=legacy_manifest,
        expected_physical_identity=sf.physical_identity_digest(legacy_manifest),
        legacy=True) is not None

    monkeypatch.setattr(ss, "build_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no build expected")))
    monkeypatch.setattr(ss, "solve_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no solve expected")))
    monkeypatch.setattr(sf, "_score_stored", lambda *a, **k: _fake_choice_score(4.2))
    solved_calls = {"n": 0}

    def fake_store(design, cfg_, *, case_dir, box, backend, design_hash, half=True,
                   runs_root=None, pose_offset_mm=None, physical_inputs=None,
                   physical_identity=None):
        solved_calls["n"] += 1
        Path(case_dir).mkdir(parents=True, exist_ok=True)
        (Path(case_dir) / "mesh.msh").write_bytes(b"new exit mesh")
        (Path(case_dir) / "fields.npz").write_bytes(b"new exit fields")
        return {"case_dir": str(case_dir), "seconds": 1.0, "dofs": 10, "n_frequencies": 28}

    monkeypatch.setattr(sf, "_solve_and_store", fake_store)

    value, terms = _terms_for(run_dir, design_hash, cache_dir, cfg=legacy_cfg)
    assert terms["speaker_status"] == "solved"
    assert terms["speaker_cache"] == "solved", "an ambiguous v2 record must never be a hit"
    assert terms["speaker_legacy_v2_refused"] is True
    assert terms["speaker_legacy_cache_refused"] == str(legacy_dir)
    assert solved_calls["n"] == 1
    assert terms["speaker_case_dir"] != str(legacy_dir)
    assert (legacy_dir / "score.json").read_bytes() == original_score
    assert (legacy_dir / "fields.npz").read_bytes() == original_fields

    # The alternate exit solves into its own v3 identity directory: never the legacy one.
    value2, terms2 = _terms_for(run_dir, design_hash, cache_dir, cfg=alternate_cfg)
    assert terms2["speaker_status"] == "solved" and terms2["speaker_cache"] == "solved"
    assert solved_calls["n"] == 2 and terms2["speaker_case_dir"] != str(legacy_dir)
    assert (legacy_dir / "score.json").read_bytes() == original_score

    # Malformed exit must refuse outright, never fall back to the legacy record or solve.
    bad_cfg = dataclasses.replace(legacy_cfg, brief={**legacy_cfg.brief,
                                                    "driver": {"exit_radius_mm": "bad", "exit_angle_deg": 2.0}})
    value3, terms3 = _terms_for(run_dir, design_hash, cache_dir, cfg=bad_cfg)
    assert value3 == sf.UNSOLVED_VALUE
    assert terms3["speaker_status"] == "physical_identity_invalid"
    assert solved_calls["n"] == 2
    assert (legacy_dir / "score.json").read_bytes() == original_score


def test_physical_scale_and_placement_changes_invalidate_reuse(tmp_path, monkeypatch):
    calls = _install_case_fakes(monkeypatch, seconds=4.0)
    cache_dir = tmp_path / "cache"
    design_hash = "5ca1e1234567"
    run_dir = tmp_path / "runs" / "20261214T000000Z-screen-scale1"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    base = _cfg()
    _, terms0 = _terms_for(run_dir, design_hash, cache_dir, cfg=base)
    assert terms0["speaker_cache"] == "solved" and calls["solve"] == 1
    base_manifest = sf.resolved_physical_inputs(_design(design_hash), base, box="12in",
                                                model="half", design_hash=design_hash)
    base_id = sf.physical_identity_digest(base_manifest)

    variants = [
        ("epw", _cfg(18.0, 2.0, epw=float(base.mesh.epw) + 1.0), {}),
        ("source_cap", _cfg(18.0, 2.0, source_cap=60.0), {}),
        ("box", base, {"box": "10in"}),
        ("pose", base, {"pose_offset_mm": (0.0, 5.0, 0.0)}),
    ]
    expected_solves = 1
    for label, cfg_, kw in variants:
        value, terms = _terms_for(run_dir, design_hash, cache_dir, cfg=cfg_, **kw)
        expected_solves += 1
        assert terms["speaker_cache"] == "solved", label
        assert calls["solve"] == expected_solves, label
        manifest = sf.resolved_physical_inputs(
            _design(design_hash), cfg_, box=kw.get("box", "12in"),
            model="half", design_hash=design_hash,
            pose_offset_mm=kw.get("pose_offset_mm"))
        assert sf.physical_identity_digest(manifest) != base_id, label


def test_malformed_or_missing_source_identity_is_refused_without_fallback(tmp_path, monkeypatch):
    cache_dir = tmp_path / "cache"
    design_hash = "ab5e21234567"
    run_dir = tmp_path / "run"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    base = _cfg()
    _write_legacy_v2_case(cache_dir, design_hash, cfg=base)
    solves = {"n": 0}

    from hornlab_search.system import speaker_solve as ss
    monkeypatch.setattr(ss, "build_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no build on refusal")))
    monkeypatch.setattr(ss, "solve_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no solve on refusal")))
    monkeypatch.setattr(sf, "_solve_and_store",
                        lambda *a, **k: (solves.__setitem__("n", solves["n"] + 1),
                                         (_ for _ in ()).throw(AssertionError("no solve on refusal")))[1])
    bad_cfgs = [
        dataclasses.replace(base, brief=None),
        dataclasses.replace(base, brief={**base.brief, "driver": {"exit_radius_mm": 18.0}}),
        dataclasses.replace(base, brief={**base.brief, "driver": {"exit_radius_mm": "18", "exit_angle_deg": 2.0}}),
        dataclasses.replace(base, brief={**base.brief, "driver": {"exit_radius_mm": float("nan"), "exit_angle_deg": 2.0}}),
        dataclasses.replace(base, brief={**base.brief, "driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0},
                                         "source": {"cap": -1.0}}),
    ]
    for cfg_bad in bad_cfgs:
        with pytest.raises(sf.PhysicalIdentityError):
            sf.resolved_physical_inputs(_design(design_hash), cfg_bad, box="12in",
                                        model="half", design_hash=design_hash)
        with pytest.raises(sf.PhysicalIdentityError):
            sf.speaker_identity("12in", "half", cfg=cfg_bad, design=_design(design_hash))
        value, terms = _terms_for(run_dir, design_hash, cache_dir, cfg=cfg_bad)
        assert value == sf.UNSOLVED_VALUE
        assert terms["speaker_status"] == "physical_identity_invalid"
    # malformed pose offset is also refused before any cache/solver path
    value, terms = _terms_for(run_dir, design_hash, cache_dir, cfg=base,
                              pose_offset_mm=(0.0, "up"))
    assert value == sf.UNSOLVED_VALUE and terms["speaker_status"] == "physical_identity_invalid"
    assert solves["n"] == 0


def test_no_real_solver_is_called_during_cpu_cache_regression(stored_speaker_case, monkeypatch):
    from hornlab_search.system import speaker_solve as ss

    run_dir, design_hash, score = stored_speaker_case
    monkeypatch.setattr(ss, "build_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no real build")))
    monkeypatch.setattr(ss, "solve_installed",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no real solve")))
    value, terms = _terms_for(run_dir, design_hash, _cache_dir(run_dir))
    assert terms["speaker_status"] == "solved" and terms["speaker_cache"] == "hit"
    assert value == pytest.approx(float(score.l_spk) + sf.KAPPA * 0.5)


# --------------------------------------------------------------------------- grid integrity (P0-A)
#
# 2026-12-14 independent audit FAIL 1: ``_solve_and_store`` published a 51-frequency reference
# field under a requested 28-frequency physical identity, and ``_cache_is_current`` never read the
# stored frequency vector.  These are the negative regressions: every one of them must refuse, and
# a refusal must leave no reusable artifact behind.

def _grid_fixture(tmp_path, *, request_grid="search", return_freqs=None, mutate=None):
    """Build a fake solver that answers on ``return_freqs`` (default: the requested grid)."""
    from types import SimpleNamespace

    from hornlab_search.system import speaker_solve as ss
    from hornlab_search.system.speaker_solve import installed_grid_frequencies

    requested = np.asarray(installed_grid_frequencies(request_grid), dtype=float)
    returned = np.asarray(requested if return_freqs is None else return_freqs, dtype=float)
    response = _fake_response(returned)
    if mutate is not None:
        mutate(response)
    state = {"requested": requested, "calls": 0}

    def build(design, cfg, box, case_dir, *, half=True, label=None, **kw):
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "mesh.msh").write_bytes(b"synthetic installed mesh\n")
        return SimpleNamespace(record={"design_hash": Path(case_dir).name, "box": str(box),
                                       "model": "half" if half else "full"},
                               mesh_path=case_dir / "mesh.msh", info={"points": 10},
                               frame_origin_m=(0.0, 0.0, 0.0))

    def solve(mesh_path, info, freqs, *args, **kwargs):
        state["calls"] += 1
        state["asked"] = np.asarray(freqs, dtype=float)
        return state["response"], 1.0

    orig_build, orig_call = ss.build_installed, ss.solve_installed
    ss.build_installed, ss.solve_installed = build, solve
    state["response"] = response
    return SimpleNamespace(state=state, restore=lambda: (
        setattr(ss, "build_installed", orig_build), setattr(ss, "solve_installed", orig_call)))


def test_a_reference_grid_answer_to_a_search_request_is_refused_without_publishing(
        tmp_path, monkeypatch):
    with np.load(STORED_CASE / "fields.npz") as z:
        reference = np.asarray(z["freqs_hz"], dtype=float)
    assert reference.size == 51
    fixture = _grid_fixture(tmp_path, return_freqs=reference)
    try:
        case_dir = tmp_path / "case"
        with pytest.raises(sf.PhysicalIdentityError) as err:
            sf._solve_and_store(None, None, case_dir=case_dir, box="12in", backend=None,
                                design_hash="a" * 12, half=True)
    finally:
        fixture.restore()
    assert "51 frequencies" in str(err.value) and "28-point" in str(err.value)
    assert fixture.state["asked"].size == 28
    assert not (case_dir / "fields.npz").exists()
    assert not (case_dir / "fields.partial.npz").exists()
    if (case_dir / "case.json").exists():
        record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        assert record.get("status") != "solved"
        assert record.get("physical_identity") is None


def test_a_search_grid_answer_to_a_reference_request_is_refused(tmp_path):
    with np.load(STORED_CASE / "fields.npz") as z:
        reference = np.asarray(z["freqs_hz"], dtype=float)
    search = np.asarray(installed_frequencies(), dtype=float)
    assert reference.size == 51 and search.size == 28
    design_hash = "b" * 12
    manifest = sf.resolved_physical_inputs(
        _design(design_hash), _cfg(), box="12in", model="half", design_hash=design_hash,
        grid="full")
    assert manifest["numerical"]["n_frequencies"] == 51
    fixture = _grid_fixture(tmp_path, request_grid="full", return_freqs=search)
    try:
        case_dir = tmp_path / "case"
        with pytest.raises(sf.PhysicalIdentityError) as err:
            sf._solve_and_store(None, None, case_dir=case_dir, box="12in", backend=None,
                                design_hash=design_hash, half=True,
                                physical_inputs=manifest,
                                physical_identity=sf.physical_identity_digest(manifest))
    finally:
        fixture.restore()
    assert "28 frequencies" in str(err.value) and "51-point" in str(err.value)
    assert fixture.state["asked"].size == 51
    assert not (case_dir / "fields.npz").exists()


@pytest.mark.parametrize("label,tweaks", [
    ("same_count_shifted", {"values": "shift"}),
    ("reordered", {"order": "swap"}),
    ("duplicated", {"values": "dup"}),
    ("nonfinite", {"values": "nan"}),
])
def test_a_grid_that_is_not_the_requested_vector_is_refused(label, tweaks):
    from hornlab_search.system.speaker_solve import installed_grid_frequencies

    wanted = np.asarray(installed_grid_frequencies("search"), dtype=float)
    got = wanted.copy()
    if tweaks.get("values") == "shift":
        got[7] = got[7] + 0.25
    elif tweaks.get("values") == "dup":
        got[7] = got[6]
    elif tweaks.get("values") == "nan":
        got[7] = np.nan
    if tweaks.get("order") == "swap":
        got[4], got[5] = got[5], got[4]
    problem = sf._grid_problem(got, wanted)
    assert problem is not None, label
    with pytest.raises(sf.PhysicalIdentityError):
        sf._check_grid_vector(got, wanted, where=label)
    # A matching count alone never satisfies the guard.
    assert got.size == wanted.size


def test_field_arrays_dimensioned_on_another_grid_are_refused():
    from hornlab_search.system.speaker_solve import installed_grid_frequencies

    wanted = np.asarray(installed_grid_frequencies("search"), dtype=float)
    with np.load(STORED_CASE / "fields.npz") as z:
        reference = np.asarray(z["pressure"])          # 51 frequencies
        reference_freqs = np.asarray(z["freqs_hz"], dtype=float)
        angles = np.asarray(z["angles_deg"], dtype=float)
    assert reference.shape[0] == 51
    with pytest.raises(sf.PhysicalIdentityError):
        sf._check_field_arrays(freqs=wanted, angles=angles, tags=[2, 3, 4],
                               pressure=reference, balloon=reference[:, :, 0, :],
                               where="fixture")
    # The same arrays on their own grid are accepted: the guard is about consistency, not size.
    sf._check_field_arrays(freqs=reference_freqs, angles=angles, tags=[2, 3, 4],
                           pressure=reference, balloon=np.ones((reference.shape[0], 3, 2048)),
                           where="fixture")


def test_a_persisted_case_whose_fields_are_on_another_grid_is_not_served(tmp_path, monkeypatch):
    """Both read boundaries refuse a case whose manifest says 28 but whose fields are 51."""
    with np.load(STORED_CASE / "fields.npz") as z:
        reference = np.asarray(z["freqs_hz"], dtype=float)
    design_hash = "c" * 12
    manifest, identity, cfg, design = _manifest_for(design_hash)
    case_dir = _case(tmp_path, design_hash, cfg=cfg, design=design)
    _coherent_case(case_dir, design_hash, manifest=manifest, identity=identity,
                   fields_source=STORED_CASE / "fields.npz", field_frequencies=reference)
    payload = {
        "cache_schema": sf.CACHE_SCHEMA, "score_id": sf.SCORE_ID,
        "design_hash": design_hash, "box": "12in",
        "n_frequencies": int(installed_frequencies().size),
        "grid_id": installed_grid_id(), "model": "half", "score_frequencies": 28,
        "mesh_sha256": hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest(),
        "fields_sha256": hashlib.sha256((case_dir / "fields.npz").read_bytes()).hexdigest(),
        "pose_offset_mm": manifest["placement"]["pose_offset_mm"],
        "physical_identity": identity, "physical_inputs": manifest,
        "seconds": 1.0, "dofs": 100, "l_spk": 2.0, "terms": {"score_id": sf.SCORE_ID},
    }
    (case_dir / "score.json").write_text(json.dumps(payload, default=str), encoding="utf-8")

    assert sf._cache_is_current(case_dir, design_hash, "12in", "half") is None
    assert sf.fields_case_record(case_dir, design_hash, "12in", "half",
                                 expected_physical=manifest,
                                 expected_physical_identity=identity) is None

    # The scoring path must re-solve rather than serve the mismatched field.
    calls = _install_case_fakes(monkeypatch, seconds=3.0)
    run_dir = tmp_path / "runs" / "20261214T000000Z-screen-gridbad"
    (run_dir / "designs" / design_hash).mkdir(parents=True)
    _, terms = sf.speaker_terms_for(
        design, cfg, run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
        backend=None, f_value=0.5,
        f_terms={"w1_h_mean_deg": 80.0, "w1_v_mean_deg": 50.0},
        cache_dir=_cache_dir(run_dir))
    assert terms["speaker_cache"] == "solved" and calls["solve"] == 1


def test_a_refused_solve_leaves_no_reusable_artifact_and_a_retry_can_succeed(tmp_path):
    with np.load(STORED_CASE / "fields.npz") as z:
        reference = np.asarray(z["freqs_hz"], dtype=float)
    good = _fake_response(np.asarray(installed_frequencies(), dtype=float))
    case_dir = tmp_path / "case"
    fixture = _grid_fixture(tmp_path, return_freqs=reference)
    try:
        with pytest.raises(sf.PhysicalIdentityError):
            sf._solve_and_store(None, None, case_dir=case_dir, box="12in", backend=None,
                                design_hash="d" * 12, half=True)
        assert not (case_dir / "fields.npz").exists()
        assert not (case_dir / "fields.partial.npz").exists()

        # A later, correct answer on the requested grid publishes normally.
        fixture.state["response"] = good
        result = sf._solve_and_store(None, None, case_dir=case_dir, box="12in", backend=None,
                                     design_hash="d" * 12, half=True)
    finally:
        fixture.restore()
    assert fixture.state["calls"] == 2 and result["n_frequencies"] == 28
    with np.load(case_dir / "fields.npz") as z:
        assert np.array_equal(np.asarray(z["freqs_hz"], dtype=float),
                              np.asarray(installed_frequencies(), dtype=float))


# --------------------------------------------------------------------------- spacing-first placement
#: A minimal asymmetric horn: a planar throat ring at y = 0 (centroid), a mouth whose midpoint is
#: 16.67 mm below it, and max(local_z) = 100 mm.  Millimetres, as the helper takes them.
_THROAT_MESH = (
    np.array([[0.0, -10.0, 5.0], [0.0, 10.0, 5.0], [0.0, 0.0, 5.0],
              [-30.0, -50.0, 100.0], [30.0, -50.0, 100.0], [0.0, 50.0, 100.0]]),
    np.array([[0, 1, 2],
              [0, 3, 4], [0, 4, 1], [1, 4, 5], [1, 5, 2], [2, 5, 3], [2, 3, 0]]),
    np.array([2, 1, 1, 1, 1, 1, 1]),
)


def _placement_cfg(cfg, block):
    """A cfg whose raw ``search:`` block carries the opt-in placement (the validated dataclass
    does not know the key yet, so the reader is cfg.raw-based by design)."""
    raw = dict(cfg.raw)
    raw["search"] = dict(raw["search"], speaker_placement=block)
    return dataclasses.replace(cfg, raw=raw)


def test_spacing_pose_offset_is_the_handoff_transform():
    """horn_axis_y = woofer_y + spacing; translate_y = axis - THROAT centroid y; dz = projection."""
    points, tris, tags = _THROAT_MESH
    offset = sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0)
    # nominal flush translation: (0, top 235 + GAP 20 - min(y) -50, -max(z) -100) = (0, 305, -100)
    # translate: (0, 94 + 220 - 0 = 314, 80 - 100 = -20) -> additive (0, 9, 80)
    assert offset == pytest.approx((0.0, 9.0, 80.0))
    # The mouth midpoint is deliberately NOT the axis: it would give dy = 25.67.
    assert offset[1] != pytest.approx(25.6666666, abs=1e-3)
    assert offset[0] == 0.0


def test_spacing_pose_offset_uses_the_box_driver_y_and_refuses_an_unknown_box():
    points, tris, tags = _THROAT_MESH
    ten = sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0)
    twelve = sf.spacing_pose_offset_mm(points, tris, tags, "12in", 220.0, 80.0)
    # driver_y rises by 46 mm while the taller 12-inch cabinet raises the nominal rim by 75 mm.
    assert twelve[1] - ten[1] == pytest.approx(1.0e3 * ((0.14 - 0.094) - (0.62 - 0.47) / 2.0))
    with pytest.raises(ValueError, match="not a wired speaker box"):
        sf.spacing_pose_offset_mm(points, tris, tags, "15in", 220.0, 80.0)


def test_spacing_pose_offset_moves_only_with_the_projection():
    points, tris, tags = _THROAT_MESH
    near = sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0)
    far = sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 120.0)
    assert far[2] - near[2] == pytest.approx(40.0)
    assert far[0] == near[0] and far[1] == near[1]


def test_spacing_pose_offset_refuses_a_missing_throat_tag():
    points, tris, tags = _THROAT_MESH
    no_throat = np.where(tags == 2, 1, tags)
    with pytest.raises(ValueError, match="no throat"):
        sf.spacing_pose_offset_mm(points, tris, no_throat, "10in_28L", 220.0, 80.0)


@pytest.mark.parametrize("bad", [0.0, -220.0, float("nan")])
def test_spacing_pose_offset_refuses_a_bad_spacing(bad):
    points, tris, tags = _THROAT_MESH
    with pytest.raises(ValueError):
        sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", bad, 80.0)


def test_spacing_pose_offset_refuses_malformed_inputs():
    points, tris, tags = _THROAT_MESH
    with pytest.raises(ValueError, match="finite"):
        sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, float("inf"))
    with pytest.raises(ValueError, match="points must be"):
        sf.spacing_pose_offset_mm(points[:, :2], tris, tags, "10in_28L", 220.0, 80.0)
    with pytest.raises(ValueError, match="one tag per triangle"):
        sf.spacing_pose_offset_mm(points, tris, tags[:-1], "10in_28L", 220.0, 80.0)
    with pytest.raises(ValueError, match="unknown quadrants"):
        sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0, quadrants="12a")


def _quarter_mesh():
    """The x >= 0, y >= 0 fundamental domain of a synthetic symmetric horn (mm)."""
    points = np.array([[0.0, 0.0, 5.0], [6.0, 0.0, 5.0], [0.0, 4.0, 5.0],
                       [0.0, 0.0, 90.0], [20.0, 0.0, 90.0], [0.0, 40.0, 90.0]])
    tris = np.array([[0, 2, 1],
                     [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]])
    tags = np.array([2, 1, 1, 1, 1, 1, 1])
    return points, tris, tags


def test_spacing_pose_offset_expands_a_fundamental_domain_to_the_whole_horn():
    """A quarter mesh must give the whole-horn throat centroid, not the quarter's."""
    from hornlab_search.system import speaker_solve as solver

    points, tris, tags = _quarter_mesh()
    full = solver.mirror_quarter(points, tris, tags)
    whole = sf.spacing_pose_offset_mm(full[0], full[1], full[2], "10in_28L", 220.0, 80.0)
    quarter = sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0,
                                        quadrants="1")
    assert quarter == pytest.approx(whole)
    # whole horn: throat centroid y = 0, min y = -40, max z = 90 -> (0, 94+220-0-295, 80)
    assert whole == pytest.approx((0.0, 19.0, 80.0))
    # The quarter alone is biased in both y and min(y): proof the expansion matters.
    assert sf.spacing_pose_offset_mm(points, tris, tags, "10in_28L", 220.0, 80.0) != pytest.approx(
        whole)

    # x >= 0 half (y signed) with quadrants "14" and the y >= 0 half with "12" both restore it.
    full_points, full_tris, full_tags = full
    keep_x = full_points[full_tris][:, :, 0].min(axis=1) >= 0.0
    half_x = _subset(full_points, full_tris, full_tags, keep_x)
    assert sf.spacing_pose_offset_mm(*half_x, "10in_28L", 220.0, 80.0,
                                     quadrants="14") == pytest.approx(whole)
    keep_y = full_points[full_tris][:, :, 1].min(axis=1) >= 0.0
    half_y = _subset(full_points, full_tris, full_tags, keep_y)
    assert sf.spacing_pose_offset_mm(*half_y, "10in_28L", 220.0, 80.0,
                                     quadrants="12") == pytest.approx(whole)


def _subset(points, tris, tags, keep):
    kept = np.asarray(tris)[keep]
    used = sorted({int(i) for i in kept.ravel()})
    remap = {old: new for new, old in enumerate(used)}
    return (np.asarray(points, float)[used],
            np.array([[remap[int(i)] for i in tri] for tri in kept]),
            np.asarray(tags)[keep])


def test_spacing_pose_offset_from_mesh_reads_a_written_msh(tmp_path):
    from hornlab_search.system import speaker_solve as solver

    points, tris, tags = _THROAT_MESH
    path = tmp_path / "horn_full.msh"
    solver.write_mesh(path, points * 1.0e-3, tris, tags)
    assert sf.spacing_pose_offset_from_mesh(path, "10in_28L", spacing_mm=220.0,
                                            projection_mm=80.0) == pytest.approx((0.0, 9.0, 80.0))


def test_speaker_placement_is_none_by_default(monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    assert sf.speaker_placement_of(None) is None
    assert sf.speaker_placement_of(type("C", (), {"raw": {"search": {}}})()) is None


def test_speaker_placement_reads_the_raw_search_block(monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = type("C", (), {"raw": {"search": {"speaker_placement": {"spacing_mm": 220,
                                                                 "projection_mm": 80}}}})()
    assert sf.speaker_placement_of(cfg) == {"spacing_mm": 220.0, "projection_mm": 80.0}


def _field_cfg(cfg, block, *, raw_block=None):
    """A config whose *validated* search field carries the block (the parent's new field)."""
    raw = dict(cfg.raw)
    raw["search"] = dict(raw["search"])
    if raw_block is not None:
        raw["search"]["speaker_placement"] = raw_block
    return dataclasses.replace(cfg, search=dataclasses.replace(cfg.search,
                                                              speaker_placement=block),
                               raw=raw)


def test_speaker_placement_reads_the_validated_search_field(smoke_cfg, monkeypatch):
    """A programmatic Config with the field set but no raw copy must not be silently ignored."""
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = _field_cfg(smoke_cfg, {"spacing_mm": 220, "projection_mm": 80})
    assert "speaker_placement" not in cfg.raw["search"]
    assert sf.speaker_placement_of(cfg) == {"spacing_mm": 220.0, "projection_mm": 80.0}


def test_speaker_placement_prefers_the_field_and_accepts_an_agreeing_raw_copy(smoke_cfg,
                                                                            monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = _field_cfg(smoke_cfg, {"spacing_mm": 220.0, "projection_mm": 80.0, "box": "10in_28L"},
                     raw_block={"spacing_mm": 220, "projection_mm": 80, "box": "10in_28L"})
    assert sf.speaker_placement_of(cfg) == {"spacing_mm": 220.0, "projection_mm": 80.0,
                                            "box": "10in_28L"}


def test_speaker_placement_refuses_a_raw_and_field_disagreement(smoke_cfg, monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = _field_cfg(smoke_cfg, {"spacing_mm": 220, "projection_mm": 80},
                     raw_block={"spacing_mm": 220, "projection_mm": 100})
    with pytest.raises(ValueError, match="refusing to pick one silently"):
        sf.speaker_placement_of(cfg)
    different_box = _field_cfg(smoke_cfg, {"spacing_mm": 220, "projection_mm": 80},
                              raw_block={"spacing_mm": 220, "projection_mm": 80,
                                         "box": "12in"})
    with pytest.raises(ValueError, match="refusing to pick one silently"):
        sf.speaker_placement_of(different_box)


def test_speaker_placement_may_pin_its_box(monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = type("C", (), {"raw": {"search": {"speaker_placement": {
        "spacing_mm": 220, "projection_mm": 80, "box": "10in_28L"}}}})()
    block = sf.speaker_placement_of(cfg)
    assert block == {"spacing_mm": 220.0, "projection_mm": 80.0, "box": "10in_28L"}
    # The pinned box drives the transform: 10in_28L, not the 12in default.
    points, tris, tags = _THROAT_MESH
    pinned = sf.spacing_pose_offset_mm(points, tris, tags, block["box"], 220.0, 80.0)
    assert pinned == pytest.approx((0.0, 9.0, 80.0))
    default = sf.spacing_pose_offset_mm(points, tris, tags, sf.box_for_run(None), 220.0, 80.0)
    assert pinned[1] - default[1] == pytest.approx(29.0)      # the 12in default sits 29 mm lower


def test_speaker_placement_without_a_box_keeps_box_for_run(monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = type("C", (), {"raw": {"search": {"speaker_placement": {"spacing_mm": 220,
                                                                 "projection_mm": 80}}}})()
    assert "box" not in sf.speaker_placement_of(cfg)


@pytest.mark.parametrize("box", ["15in", "10in_28l", ""])
def test_speaker_placement_refuses_an_unknown_box(box, monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = type("C", (), {"raw": {"search": {"speaker_placement": {
        "spacing_mm": 220, "projection_mm": 80, "box": box}}}})()
    with pytest.raises(ValueError, match="not a wired speaker box"):
        sf.speaker_placement_of(cfg)


def test_speaker_placement_env_mirror(monkeypatch):
    monkeypatch.setenv(sf.PLACEMENT_ENV, '{"spacing_mm": 220, "projection_mm": 80}')
    assert sf.speaker_placement_of(None) == {"spacing_mm": 220.0, "projection_mm": 80.0}
    monkeypatch.setenv(sf.PLACEMENT_ENV, "220,80")
    assert sf.speaker_placement_of(None) == {"spacing_mm": 220.0, "projection_mm": 80.0}
    monkeypatch.setenv(sf.PLACEMENT_ENV, "not a placement")
    with pytest.raises(ValueError):
        sf.speaker_placement_of(None)


@pytest.mark.parametrize("block, match", [
    ({"spacing_mm": 220}, "projection_mm is required"),
    ({"projection_mm": 80}, "spacing_mm is required"),
    ({"spacing_mm": 0, "projection_mm": 80}, "spacing_mm must be positive"),
    ({"spacing_mm": "wide", "projection_mm": 80}, "spacing_mm must be a number"),
    ({"spacing_mm": 220, "projection_mm": 80, "extra": 1}, "unknown key"),
    (["220", "80"], "must be a mapping"),
])
def test_speaker_placement_refuses_a_malformed_block(monkeypatch, block, match):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    cfg = type("C", (), {"raw": {"search": {"speaker_placement": block}}})()
    with pytest.raises(ValueError, match=match):
        sf.speaker_placement_of(cfg)


def test_a_placement_block_is_absent_from_a_legacy_config(smoke_cfg, tmp_path, monkeypatch):
    """Default-off: the speaker call is exactly the historical one and no placement key appears."""
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    seen: dict = {}

    def capture(design, cfg, **kwargs):
        seen.update(kwargs)
        return 0.5, {"fitness_id": sf.FITNESS_ID, "speaker_status": "solved"}

    def never_read(*args, **kwargs):
        raise AssertionError("a flush candidate must not read the built mesh for a pose")

    monkeypatch.setattr(sf, "speaker_terms_for", capture)
    monkeypatch.setattr(sf, "spacing_pose_offset_from_mesh", never_read)
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1")
    ev = _run_eval(tmp_path / "a", cfg, monkeypatch)
    assert "pose_offset_mm" not in seen
    assert "box" not in seen                  # the historical call passes neither
    assert not any(k.startswith("speaker_placement") for k in ev.terms)
    assert ev.objective == pytest.approx(0.5)
    assert ev.terms["speaker_status"] == "solved"
    assert ev.terms["fitness_id"] == sf.FITNESS_ID


def test_a_placement_block_derives_the_pose_and_passes_it(smoke_cfg, tmp_path, monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    seen: dict = {}
    derive: dict = {}

    def capture(design, cfg, **kwargs):
        seen.update(kwargs)
        return 0.5, {"fitness_id": sf.FITNESS_ID, "speaker_status": "solved"}

    def derived(mesh_path, box, *, spacing_mm, projection_mm, quadrants=None):
        derive.update({"mesh_path": str(mesh_path), "box": box,
                       "spacing_mm": spacing_mm, "projection_mm": projection_mm,
                       "quadrants": quadrants})
        return (0.0, -101.91851991984834, 80.0)

    monkeypatch.setattr(sf, "speaker_terms_for", capture)
    monkeypatch.setattr(sf, "spacing_pose_offset_from_mesh", derived)
    cfg = _placement_cfg(fast_cfg(smoke_cfg, fitness="speaker_v1"),
                         {"spacing_mm": 220.0, "projection_mm": 80.0})
    ev = _run_eval(tmp_path / "b", cfg, monkeypatch)
    assert seen["pose_offset_mm"] == pytest.approx((0.0, -101.91851991984834, 80.0))
    assert (derive["spacing_mm"], derive["projection_mm"]) == (220.0, 80.0)
    assert derive["box"] == sf.box_for_run(cfg)
    # The installed build gets the SAME box the offset was derived on, not its own default.
    assert seen["box"] == derive["box"] == sf.box_for_run(cfg)
    assert ev.terms["speaker_placement_spacing_mm"] == 220.0
    assert ev.terms["speaker_placement_projection_mm"] == 80.0
    assert ev.terms["speaker_placement_box"] == sf.box_for_run(cfg)
    assert ev.terms["speaker_status"] == "solved"
    assert ev.objective == pytest.approx(0.5)


def test_a_pinned_box_reaches_the_installed_build_as_well_as_the_offset(smoke_cfg, tmp_path,
                                                                       monkeypatch):
    """A pinned block must not derive on 10in_28L and then build/score on the 12in default."""
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    seen: dict = {}
    derive: dict = {}

    def capture(design, cfg, **kwargs):
        seen.update(kwargs)
        return 0.5, {"fitness_id": sf.FITNESS_ID, "speaker_status": "solved"}

    def derived(mesh_path, box, *, spacing_mm, projection_mm, quadrants=None):
        derive["box"] = box
        return (0.0, -93.70871510346467, 80.0)

    monkeypatch.setattr(sf, "speaker_terms_for", capture)
    monkeypatch.setattr(sf, "spacing_pose_offset_from_mesh", derived)
    cfg = _placement_cfg(fast_cfg(smoke_cfg, fitness="speaker_v1"),
                         {"spacing_mm": 220.0, "projection_mm": 80.0, "box": "10in_28L"})
    assert sf.box_for_run(cfg) == "12in"          # the run default really is elsewhere
    ev = _run_eval(tmp_path / "pinned", cfg, monkeypatch)
    assert derive["box"] == "10in_28L"
    assert seen["box"] == "10in_28L"              # speaker_terms_for is told the pinned box
    assert seen["pose_offset_mm"] == pytest.approx((0.0, -93.70871510346467, 80.0))
    assert ev.terms["speaker_placement_box"] == "10in_28L"
    assert ev.terms["speaker_status"] == "solved"


def test_a_validated_field_block_reaches_the_evaluator(smoke_cfg, tmp_path, monkeypatch):
    """The validated ``search.speaker_placement`` field alone must enable the placement."""
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)
    seen: dict = {}
    derive: dict = {}

    def capture(design, cfg, **kwargs):
        seen.update(kwargs)
        return 0.5, {"fitness_id": sf.FITNESS_ID, "speaker_status": "solved"}

    def derived(mesh_path, box, *, spacing_mm, projection_mm, quadrants=None):
        derive["box"] = box
        return (0.0, -93.70871510346467, 80.0)

    monkeypatch.setattr(sf, "speaker_terms_for", capture)
    monkeypatch.setattr(sf, "spacing_pose_offset_from_mesh", derived)
    cfg = _field_cfg(fast_cfg(smoke_cfg, fitness="speaker_v1"),
                     {"spacing_mm": 220.0, "projection_mm": 80.0, "box": "10in_28L"})
    assert "speaker_placement" not in cfg.raw["search"]
    ev = _run_eval(tmp_path / "field", cfg, monkeypatch)
    assert derive["box"] == seen["box"] == "10in_28L"
    assert seen["pose_offset_mm"] == pytest.approx((0.0, -93.70871510346467, 80.0))
    assert ev.terms["speaker_placement_box"] == "10in_28L"
    assert ev.objective == pytest.approx(0.5)


def test_an_underivable_placement_is_a_refusal_not_a_flush_fallback(smoke_cfg, tmp_path,
                                                                   monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)

    def refuse(*args, **kwargs):
        raise ValueError("the built horn mesh has no throat tag")

    def never(*args, **kwargs):
        raise AssertionError("an underivable placement must not fall back to a flush solve")

    monkeypatch.setattr(sf, "speaker_terms_for", never)
    monkeypatch.setattr(sf, "spacing_pose_offset_from_mesh", refuse)
    cfg = _placement_cfg(fast_cfg(smoke_cfg, fitness="speaker_v1"),
                         {"spacing_mm": 220.0, "projection_mm": 80.0})
    ev = _run_eval(tmp_path / "c", cfg, monkeypatch)
    assert ev.terms["speaker_status"] == "speaker_placement_unsupported"
    assert ev.terms["fitness_id"] == sf.FITNESS_ID
    assert "no throat tag" in ev.terms["speaker_reason"]
    assert ev.terms["speaker_l_spk"] is None
    assert ev.objective == sf.UNSOLVED_VALUE
    assert ev.terms["speaker_value"] == sf.UNSOLVED_VALUE
    # The requested placement is still visible, and the v11 J is preserved beside it.
    assert ev.terms["speaker_placement_spacing_mm"] == 220.0
    assert ev.terms["speaker_placement_projection_mm"] == 80.0
    assert "J_v11" in ev.terms and "F" in ev.terms


def test_a_malformed_placement_block_is_a_refusal_not_a_flush_solve(smoke_cfg, tmp_path,
                                                                   monkeypatch):
    monkeypatch.delenv(sf.PLACEMENT_ENV, raising=False)

    def never(*args, **kwargs):
        raise AssertionError("a malformed placement must not fall back to a flush solve")

    monkeypatch.setattr(sf, "speaker_terms_for", never)
    cfg = _placement_cfg(fast_cfg(smoke_cfg, fitness="speaker_v1"),
                         {"spacing_mm": 0.0, "projection_mm": 80.0})
    ev = _run_eval(tmp_path / "d", cfg, monkeypatch)
    assert ev.terms["speaker_status"] == "speaker_placement_unsupported"
    assert "spacing_mm must be positive" in ev.terms["speaker_reason"]
    assert ev.objective == sf.UNSOLVED_VALUE


# ------------------------------------------------- explicit geometry (stored point-grid arrays)
#
# A build from stored arrays (the E1_D80 surface) is a DIFFERENT physical case from the same
# design's recipe rebuild, even when the two surfaces look similar.  The arrays' canonical content
# digest is therefore part of the physical inputs, and it is the ONLY field an explicit manifest
# adds: the neutral manifest must stay byte-identical.

def _half_cfg(**kw):
    """A resolved config whose generator declares the signed-y half (the E1 arrays' span)."""
    cfg = _cfg(**kw)
    return dataclasses.replace(cfg, raw={**(cfg.raw or {}), "generator": {"span": "half"}})


def _explicit_half_grid(shift_mm: float = 0.0):
    """(n_phi, n_s + 1, 3) MILLIMETRE point grid as a rows generator emits a half model."""
    phi = np.linspace(-90.0, 90.0, 5)
    s = np.linspace(0.0, 1.0, 3)
    inner = np.zeros((phi.size, s.size, 3))
    for i, p in enumerate(phi):
        for j, t in enumerate(s):
            inner[i, j] = (70.0 + 30.0 * t + float(shift_mm),
                           (20.0 + 40.0 * t) * np.sin(np.radians(p)),
                           120.0 * t)
    return inner


def _explicit_geometry(shift_mm: float = 0.0):
    from hornlab_search.system import speaker_solve as ss

    inner = _explicit_half_grid(shift_mm)
    return {"inner_points": inner,
            "meta": {"row_span": "half", "span": "half", "half_model": True, "quarter": False,
                     "symmetry_plane": "yz", "source_auto_angle_deg": 22.5},
            "wall_thickness_mm": 3.0, "kind": "e1_d80_half",
            "sha256": ss.explicit_geometry_digest(inner)}


def test_explicit_geometry_is_the_only_added_physical_input_and_changes_the_identity():
    design_hash = "abcdef123456"
    cfg = _half_cfg()
    explicit = _explicit_geometry()
    kwargs = dict(box="12in", model="half", design_hash=design_hash)
    neutral = sf.resolved_physical_inputs(_design(design_hash), cfg, **kwargs)
    bound = sf.resolved_physical_inputs(_design(design_hash), cfg, explicit_geometry=explicit,
                                        **kwargs)
    # absent => historical payload, no new key anywhere
    assert "explicit_geometry" not in neutral["geometry"]
    assert neutral["geometry"]["mesh_spec"]["quadrants"] == "1"
    # present => ONE added field under geometry, carrying the recomputed digest
    assert set(bound) == set(neutral)
    assert set(bound["geometry"]) - set(neutral["geometry"]) == {"explicit_geometry"}
    assert bound["geometry"]["explicit_geometry"] == {
        "sha256": explicit["sha256"], "kind": "e1_d80_half", "shape": [5, 3, 3],
        "row_span": "half", "declared_span": "half"}
    assert {k: bound["geometry"][k] for k in neutral["geometry"]} == neutral["geometry"]
    # the same design/box/pose on another surface cannot share the neutral identity
    assert sf.physical_identity_digest(bound) != sf.physical_identity_digest(neutral)
    other = sf.resolved_physical_inputs(_design(design_hash), cfg,
                                        explicit_geometry=_explicit_geometry(shift_mm=1.0),
                                        **kwargs)
    assert sf.physical_identity_digest(other) != sf.physical_identity_digest(bound)


def test_explicit_geometry_identity_refuses_a_tampered_digest():
    design_hash = "abcdef123456"
    cfg = _half_cfg()
    tampered = dict(_explicit_geometry(), sha256="0" * 64)
    with pytest.raises(sf.PhysicalIdentityError, match="explicit geometry refused"):
        sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in", model="half",
                                    design_hash=design_hash, explicit_geometry=tampered)
    inconsistent = _explicit_geometry()
    inconsistent["meta"] = dict(inconsistent["meta"], row_span="quarter")   # half_model still True
    with pytest.raises(sf.PhysicalIdentityError, match="half_model=True"):
        sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in", model="half",
                                    design_hash=design_hash,
                                    explicit_geometry=inconsistent)


def test_the_recipe_declaration_is_bound_beside_the_arrays_span():
    """The X04 shape: half arrays under a quarter-declared recipe are a distinct, bound case."""
    design_hash = "abcdef123456"
    explicit = _explicit_geometry()
    half_declared = sf.resolved_physical_inputs(_design(design_hash), _half_cfg(), box="12in",
                                                model="half", design_hash=design_hash,
                                                explicit_geometry=explicit)
    quarter_declared = sf.resolved_physical_inputs(_design(design_hash), _cfg(), box="12in",
                                                   model="half", design_hash=design_hash,
                                                   explicit_geometry=explicit)
    for manifest, declared in ((half_declared, "half"), (quarter_declared, "quarter")):
        binding = manifest["geometry"]["explicit_geometry"]
        assert binding["row_span"] == "half"            # the ARRAYS govern the mesh
        assert binding["declared_span"] == declared     # the recipe is recorded, not obeyed
        assert binding["sha256"] == explicit["sha256"]
    # Two declarations, two identities: a case built under one is never served for the other.
    assert sf.physical_identity_digest(half_declared) != sf.physical_identity_digest(
        quarter_declared)
    only = {k for k in half_declared["geometry"]["explicit_geometry"]
            if half_declared["geometry"]["explicit_geometry"][k]
            != quarter_declared["geometry"]["explicit_geometry"][k]}
    assert only == {"declared_span"}


def test_fields_case_record_accepts_an_explicit_case_and_refuses_a_tampered_binding(tmp_path):
    design_hash = "abcdef123456"
    cfg = _half_cfg()
    explicit = _explicit_geometry()
    manifest = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in", model="half",
                                           design_hash=design_hash,
                                           explicit_geometry=explicit)
    identity = sf.physical_identity_digest(manifest)
    case_dir = tmp_path / "case"
    _coherent_case(case_dir, design_hash, manifest=manifest, identity=identity)
    case_path = case_dir / "case.json"
    record = json.loads(case_path.read_text(encoding="utf-8"))
    assert record["quadrants"] == "14" and record["symmetry_plane"] == "yz"
    # the builder records the same hash-only binding in case.json (build_installed does this)
    record["explicit_geometry"] = manifest["geometry"]["explicit_geometry"]
    case_path.write_text(json.dumps(record, default=str), encoding="utf-8")
    verified = sf.fields_case_record(case_dir, design_hash, "12in", "half",
                                     expected_physical=manifest,
                                     expected_physical_identity=identity)
    assert verified is not None
    assert verified["physical_inputs"]["geometry"]["explicit_geometry"]["sha256"] == \
        explicit["sha256"]

    # a different explicit surface on the same design/box/pose is a different case
    other = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in", model="half",
                                        design_hash=design_hash,
                                        explicit_geometry=_explicit_geometry(shift_mm=1.0))
    assert sf.fields_case_record(case_dir, design_hash, "12in", "half",
                                 expected_physical=other,
                                 expected_physical_identity=sf.physical_identity_digest(other)) is None
    # the neutral recipe case is not this case either
    neutral = sf.resolved_physical_inputs(_design(design_hash), cfg, box="12in", model="half",
                                          design_hash=design_hash)
    assert sf.fields_case_record(case_dir, design_hash, "12in", "half",
                                 expected_physical=neutral,
                                 expected_physical_identity=sf.physical_identity_digest(
                                     neutral)) is None
    # the same arrays requested under a DIFFERENT recipe declaration are a different case too
    quarter_declared = sf.resolved_physical_inputs(
        _design(design_hash), _cfg(), box="12in", model="half", design_hash=design_hash,
        explicit_geometry=explicit)
    assert quarter_declared["geometry"]["explicit_geometry"]["declared_span"] == "quarter"
    assert sf.fields_case_record(
        case_dir, design_hash, "12in", "half", expected_physical=quarter_declared,
        expected_physical_identity=sf.physical_identity_digest(quarter_declared)) is None
    # an edited case-side binding is a tamper, not a hit
    record["explicit_geometry"] = dict(record["explicit_geometry"], sha256="f" * 64)
    case_path.write_text(json.dumps(record, default=str), encoding="utf-8")
    assert sf.fields_case_record(case_dir, design_hash, "12in", "half",
                                 expected_physical=manifest,
                                 expected_physical_identity=identity) is None
