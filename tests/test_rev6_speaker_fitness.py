"""``speaker_v1`` (Rev 6.2 §3.3): frozen kappa, the angle gate, the cache, and the dispatch.

CPU only.  The one test that touches a stored installed case re-scores an existing
``system_runs`` field; it never solves and never needs a GPU.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.search import speaker_fitness as sf
from hornlab_search.search.gpulock import gpu_lock
from hornlab_search.system.speaker_score import score_case
from hornlab_search.system.speaker_solve import installed_grid_id

from test_search_support import SyntheticBackend, fast_cfg, install_fakes

REPO = Path(__file__).resolve().parents[1]
STORED_CASE = REPO / "system_runs" / "two_way_library" / "cases" / "FAV-001__12in"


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

    class FakeResponse:
        freqs_hz = np.array([300.0, 400.0])
        h_angles_deg = np.linspace(-90.0, 90.0, 73)
        channel_tags = np.array([2, 3, 4])
        channel_pressure = np.zeros((2, 3, 2, 73), dtype=complex)
        balloon_dirs = np.tile(np.array([0.0, 0.0, 1.0]), (8, 1))
        channel_sphere_pressure = np.zeros((2, 3, 8), dtype=complex)
        impedance_matrix = np.zeros((2, 3, 3), dtype=complex)
        n_dof = 10
        tag_areas_m2 = {2: 1.0}
        meta = {"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, "
                                    "+angle = +Y on vertical",
                "balloon_layout": "theta-major; theta 0..180 from +Z", "cuda_fused": True,
                "source_motion": "axial", "spl_reference": "absolute dB"}

    repo_runs = tmp_path / "repo_runs"          # stands in for <repo>/runs, held by another lane
    foreign = _foreign_lock(repo_runs, "hornlab-search search --config g4_v2p_wall_seed.yaml (pid "
                                       "of another lane)")

    def fake_solve(*args, **kwargs):
        # The real call is the lock + solve; keep the lock, fake only the GPU work.  ``None`` here
        # is the old behaviour (solve_installed's repo default), which the fix must not use.
        root = kwargs.get("runs_root") or repo_runs
        with gpu_lock("fake in-loop installed solve", runs_root=root, policy="refuse"):
            return FakeResponse(), 1.5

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
                            freqs_hz=list(FakeResponse.freqs_hz),
                            choice=SimpleNamespace(xo_hz=800.0, crossover_type="LR2",
                                                   relative_delay_ms=0.0, polarity_woofer=-1.0))
    monkeypatch.setattr(sf, "_score_stored", lambda case_dir, design_dir: score)
    monkeypatch.delenv("HORNLAB_GPU_LOCK_OWNER", raising=False)

    dummy = type("D", (), {"hash": lambda self: design_hash})()
    value, terms = sf.speaker_terms_for(
        dummy, object(), run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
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


def _case(root: Path, design_hash: str, *, box: str = "12in", model: str = "half") -> Path:
    return sf.speaker_case_dir(_cache_dir(root), design_hash, box=box, model=model)


@pytest.fixture
def stored_speaker_case(tmp_path):
    """A real stored field copied into the shared case cache, scored once, with the cache written."""
    record = json.loads((STORED_CASE / "case.json").read_text(encoding="utf-8"))
    design_hash = record["design_hash"]
    case_dir = _case(tmp_path, design_hash)
    case_dir.mkdir(parents=True)
    shutil.copyfile(STORED_CASE / "fields.npz", case_dir / "fields.npz")
    shutil.copyfile(STORED_CASE / "case.json", case_dir / "case.json")
    # The cache identity includes the installed mesh sha256; a synthetic mesh is enough here
    # because this test exercises the cache, not the mesh.
    (case_dir / "mesh.msh").write_bytes(b"synthetic installed mesh for the cache test\n")
    mesh_sha = hashlib.sha256((case_dir / "mesh.msh").read_bytes()).hexdigest()
    score = score_case(case_dir, horn_response=None)
    (case_dir / "score.json").write_text(json.dumps({
        "cache_schema": sf.CACHE_SCHEMA, "score_id": sf.SCORE_ID, "design_hash": design_hash,
        "box": "12in", "n_frequencies": 28, "grid_id": installed_grid_id(), "model": "half", "score_frequencies": len(score.freqs_hz),
        "mesh_sha256": mesh_sha, "seconds": 1.0, "dofs": 100,
        "l_spk": float(score.l_spk), "terms": dict(score.terms),
    }, default=str), encoding="utf-8")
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
        dummy, object(), run_dir=run_dir, design_dir=STORED_CASE, backend=None,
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
        freqs_hz = np.array([300.0, 400.0])
        h_angles_deg = np.linspace(-90.0, 90.0, 73)
        channel_tags = np.array([2, 3, 4])
        channel_pressure = np.zeros((2, 3, 2, 73), dtype=complex)
        balloon_dirs = np.tile(np.array([0.0, 0.0, 1.0]), (8, 1))
        channel_sphere_pressure = np.zeros((2, 3, 8), dtype=complex)
        impedance_matrix = np.zeros((2, 3, 3), dtype=complex)
        n_dof = 10
        tag_areas_m2 = {2: 1.0}
        meta = {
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

class _FakeResponse:
    freqs_hz = np.array([300.0, 400.0])
    h_angles_deg = np.linspace(-90.0, 90.0, 73)
    channel_tags = np.array([2, 3, 4])
    channel_pressure = np.zeros((2, 3, 2, 73), dtype=complex)
    balloon_dirs = np.tile(np.array([0.0, 0.0, 1.0]), (8, 1))
    channel_sphere_pressure = np.zeros((2, 3, 8), dtype=complex)
    impedance_matrix = np.zeros((2, 3, 3), dtype=complex)
    n_dof = 10
    tag_areas_m2 = {2: 1.0}
    meta = {"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, "
                                "+angle = +Y on vertical",
            "balloon_layout": "theta-major; theta 0..180 from +Z", "cuda_fused": True,
            "source_motion": "axial", "spl_reference": "absolute dB"}


def _install_case_fakes(monkeypatch, seconds: float = 12.5):
    """Fake build + solve + score that still write a real stored case; returns the solve counter."""
    from types import SimpleNamespace

    from hornlab_search.system import speaker_solve as ss

    calls = {"solve": 0}

    def build(design, cfg, box, case_dir, *, half=True, label=None):
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "mesh.msh").write_bytes(b"synthetic installed mesh\n")
        return SimpleNamespace(record={"design_hash": Path(case_dir).name,
                                       "box": str(box), "model": "half" if half else "full"},
                               mesh_path=case_dir / "mesh.msh", info={"points": 10},
                               frame_origin_m=(0.0, 0.0, 0.0))

    def solve(*args, **kwargs):
        calls["solve"] += 1
        return _FakeResponse(), seconds

    def score(case_dir, design_dir):
        return SimpleNamespace(l_spk=2.0, terms={"score_id": sf.SCORE_ID},
                               freqs_hz=list(_FakeResponse.freqs_hz),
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
    dummy = type("D", (), {"hash": lambda self: design_hash})()
    return sf.speaker_terms_for(
        dummy, object(), run_dir=run_dir, design_dir=run_dir / "designs" / design_hash,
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
    elif change == "model":
        monkeypatch.setenv(sf.MODEL_ENV, "full")
        _, terms = _terms_for(run_dir, design_hash, cache_dir)
    else:
        case_dir = _case(tmp_path, design_hash)
        record = json.loads((case_dir / "score.json").read_text(encoding="utf-8"))
        bad = {"score_id": "speaker_l_spk_v1", "grid_id": "g99_deadbeef"}[change]
        (case_dir / "score.json").write_text(json.dumps(dict(record, **{change: bad})),
                                            encoding="utf-8")
        # Same identity dir, stale record: the authority in _cache_is_current must miss.
        _, terms = _terms_for(run_dir, design_hash, cache_dir)

    assert terms["speaker_status"] == "solved"
    assert terms["speaker_cache"] == "solved", f"{change} must re-solve, not hit"
    assert calls["solve"] == 2, "exactly one extra solve: a miss, never a stale hit"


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
        dummy, object(), run_dir=run_dir, design_dir=STORED_CASE, backend=None,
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
    cfg = fast_cfg(smoke_cfg, fitness="speaker_v1", budget_counts="valid",
                   infeasible_penalty="resample_strict", max_attempts=200)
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
