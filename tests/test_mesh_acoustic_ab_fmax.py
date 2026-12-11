"""WP-3: mesh_acoustic_ab passes --f-max-hz through to every arm; default is unchanged.

The solver, mesher and metrics are replaced with deterministic fakes: this pins the CLI wiring
(flag -> ``mesh_policy_ab.run_arm``), which is the WP-3 contract.  The actual mesh override is
pinned in tests/test_mesh_policy_ab.py at the run_arm level.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "analysis" / "mesh_acoustic_ab.py"

_spec = importlib.util.spec_from_file_location("mesh_acoustic_ab", TOOL)
mac = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("mesh_acoustic_ab", mac)
_spec.loader.exec_module(mac)

from hornlab_search.config import load_config, solve_spec  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.search import rundir  # noqa: E402
from hornlab_search.types import MeshResult, SolveOutcome  # noqa: E402
from test_search_support import synthetic_response  # noqa: E402

EXAMPLES = REPO_ROOT / "examples"


class _FakeBackend:
    name = "fake_be"

    def __init__(self):
        self.specs = []

    def available(self):
        return True, "fake"

    def warm(self):
        pass

    def release(self):
        pass

    def solve(self, mesh, spec):
        self.specs.append(tuple(spec.freqs_hz))
        resp = synthetic_response({}, spec.freqs_hz, spec.observation.angle_count,
                                  max(spec.observation.balloon_points, 8))
        return SolveOutcome(True, resp, 0.0, None, "")


@pytest.fixture
def wired(monkeypatch, tmp_path):
    cfg = load_config(EXAMPLES / "search_smoke.yaml")
    design = DesignSpace.from_config(cfg).seed
    run = tmp_path / "run"
    run.mkdir()
    rundir.write_config_snapshot(run, cfg)
    ddir = run / "designs" / design.hash()
    ddir.mkdir(parents=True)
    (ddir / "design.json").write_text(json.dumps({
        "family": design.family, "params": design.params,
        "design_hash": design.hash()}), encoding="utf-8")

    arm_dir = tmp_path / "out" / "mesh" / "rear1_epw1"
    arm_dir.mkdir(parents=True)
    (arm_dir / "mesh.msh").write_text("$MeshFormat\n", encoding="utf-8")
    calls: list[float | None] = []

    def run_arm(cfg_, design_, factor, epw_mult, out_dir, *, f_max_hz=None):
        calls.append(f_max_hz)
        return {
            "arm": "rear1_epw1", "rear_res_factor": 1.0, "epw_multiplier": 1.0,
            "epw": 6.0, "f_max_hz": 4500.0 if f_max_hz is None else f_max_hz,
            "n_triangles": 10, "n_vertices": 6, "dof_estimate": 5,
            "mesh_seconds": 0.0,
            "res_mm": {"throat": 1.0, "mouth": 2.0, "rear": 3.0},
            "regions": [], "report": {"unknown_triangle_fraction": 0.0, "regions": []},
            "mesh_path": str(arm_dir / "mesh.msh"),
        }

    def mesh_result_for(arm):
        return MeshResult(path=arm["mesh_path"], n_triangles=10, n_dof=None, quadrants="1",
                          symmetry_plane="yz+xz",
                          res_mm={"throat": 1.0, "mouth": 2.0, "rear": 3.0},
                          bbox_m=(0.0,) * 6, seconds=0.0)

    def fake_metrics(resp, target, mesh=None, design=None):
        nf = np.asarray(resp.freqs_hz).size
        return SimpleNamespace(
            on_axis_db=np.zeros(nf), di_db=np.zeros(nf),
            bw_h_deg=np.full(nf, 80.0), bw_v_deg=np.full(nf, 50.0),
            z_throat_real=np.zeros(nf), z_throat=np.zeros(nf, dtype=complex))

    be = _FakeBackend()
    monkeypatch.setattr(mac, "load_config", lambda path, **kw: cfg)
    monkeypatch.setattr(mac, "solve_spec", lambda mode, cfg_: solve_spec("screen", cfg_))
    monkeypatch.setattr(mac, "make_context", lambda cfg_: SimpleNamespace(target=object()))
    monkeypatch.setattr(mac, "metrics_from_response", fake_metrics)
    monkeypatch.setattr(mac, "metrics_to_json", lambda metrics: {})
    monkeypatch.setattr(mac, "get_backend", lambda name, **kw: be)
    monkeypatch.setattr(mac.policy, "run_arm", run_arm)
    monkeypatch.setattr(mac.policy, "mesh_result_for", mesh_result_for)
    from hornlab_search.solve import cache as solve_cache
    from hornlab_search.solve import worker

    monkeypatch.setattr(solve_cache, "save_response", lambda path, resp: None)
    monkeypatch.setattr(worker, "warm", lambda backend: None)
    monkeypatch.setattr(worker, "shutdown", lambda **kw: None)
    return {"run": run, "design": design, "out": tmp_path / "out", "calls": calls, "backend": be}


def test_f_max_flag_reaches_every_arm(wired):
    rc = mac.main(["--run", str(wired["run"]), "--design", wired["design"].hash(),
                   "--out", str(wired["out"]), "--arms", "1.0:1",
                   "--reference-arm", "rear1_epw1", "--f-max-hz", "8000"])
    assert rc == 0
    assert wired["calls"] == [8000.0]
    payload = json.loads((wired["out"] / "ARMS.json").read_text(encoding="utf-8"))
    assert payload["arms"][0]["f_max_hz"] == 8000.0
    assert (wired["out"] / "ACOUSTIC_CONVERGENCE.csv").is_file()


def test_default_f_max_is_none_and_unchanged(wired):
    rc = mac.main(["--run", str(wired["run"]), "--design", wired["design"].hash(),
                   "--out", str(wired["out"]), "--arms", "1.0:1",
                   "--reference-arm", "rear1_epw1"])
    assert rc == 0
    assert wired["calls"] == [None]
    payload = json.loads((wired["out"] / "ARMS.json").read_text(encoding="utf-8"))
    assert payload["arms"][0]["f_max_hz"] == 4500.0
