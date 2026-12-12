"""CPU-only tests for tools/analysis/rev6_bo_follow.py (Rev 6.2 section 4b).

No mesh, no solver, no GPU, no Torch at import.  The real-engine fit and the
round trip run only where the stored runs exist; the state machine is exercised
with an explicit fit/propose seam so a resumed run can be proved not to issue a
duplicate proposal.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.bo.cohort import CohortAdmission
from hornlab_search.bo.data import TrainingObservation
from hornlab_search.bo.model import ModelFitResult
from hornlab_search.design.space import Bound
from tools.analysis import rev6_bo_follow as follow

ROOT = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------- trigger


def test_trigger_rows_match_section_4b():
    assert follow.trigger_rows(8) == 24
    assert follow.trigger_rows(11) == 33
    assert follow.trigger_rows(20) == 60
    assert follow.trigger_rows(1) == 20
    assert follow.trigger_rows(7) == 21
    with pytest.raises(ValueError):
        follow.trigger_rows(0)


def test_trigger_refusal_names_the_shortfall_in_one_line():
    message = follow.trigger_shortfall(17, 24, 24, 8, "RUN")
    assert "17 unique valid solves < 24" in message
    assert "short by 7" in message
    assert "8 searched controls" in message
    assert "REFUSED: REFUSED" not in message
    assert "\n" not in message
    strict = follow.trigger_shortfall(30, 100, 24, 8, "RUN")
    assert "30 unique valid solves < 100" in strict
    assert "--min-rows 100" in strict


def test_cost_rule_defaults_to_batch_4_above_the_idle_ceiling():
    over = follow.recommend_batch(8.0, 2.0, 20.0)
    assert over["batch"] == 4
    assert "batch 4" in over["text"]
    under = follow.recommend_batch(3.0, 1.0, 38.0)
    assert under["batch"] == 1
    assert under["idle"][1] < follow.IDLE_CEILING
    unavailable = follow.recommend_batch(None, 1.0, 38.0)
    assert unavailable["batch"] is None


# --------------------------------------------------------------------------- identity


def _identity(**overrides):
    identity = {
        "brief_content_hash": "brief-1", "objective_version": 11,
        "fitness_id": "objective-v11:native", "fidelity": "screen",
        "mesh_hash": "mesh-1", "solve_hash": "solve-1",
        "ordered_keys": ["a", "b"], "generator": '{"name":"grid"}', "family": None,
        "links": None, "pinned": {"p": 1.0}, "source": "beat_cuda|x",
        "grid_signature": "grid-1", "bounds_identity": "bounds-1",
        "transform_identity": "transform-1",
    }
    identity.update(overrides)
    return identity


def _plan(identity=None):
    return SimpleNamespace(identity=dict(identity or _identity()))


def test_identity_comparison_names_score_and_grid_mismatches():
    anchor = _plan()
    assert follow.compare_run_identity(anchor, _plan()) == []
    score = follow.compare_run_identity(
        anchor, _plan(_identity(objective_version=4, fitness_id="objective-v4:native")))
    assert set(score) == {"objective_version", "fitness_id"}
    grid = follow.compare_run_identity(anchor, _plan(_identity(grid_signature="grid-two")))
    assert grid == ["grid_signature"]


def test_changed_bounds_are_not_an_identity_mismatch():
    """Section 4b: changed bounds reuse earlier solves inside the new bounds."""
    narrow = _plan()
    narrow.identity["bounds"] = {"a": {"lo": 0.0, "hi": 1.0}, "b": {"lo": 0.0, "hi": 1.0}}
    wide = _plan()
    wide.identity["bounds"] = {"a": {"lo": 0.2, "hi": 0.8}, "b": {"lo": 0.1, "hi": 0.9}}
    assert follow.compare_run_identity(narrow, wide) == []


# --------------------------------------------------------------------------- state seam


class _FakeSpace:
    family = "FAKE"

    def __init__(self):
        self.bounds = {"a": Bound(0.0, 1.0), "b": Bound(0.0, 1.0)}

    def keys(self):
        return ["a", "b"]

    def denormalize(self, x):
        x = np.asarray(x, dtype=float)
        return SimpleNamespace(params={"a": float(x[0]), "b": float(x[1])},
                               hash=lambda: f"design-{x[0]:.3f}-{x[1]:.3f}")


def _observations(n):
    rows = []
    for i in range(n):
        rows.append(TrainingObservation(f"run:{i}", np.array([i / max(1, n), 0.5]),
                                        float(3.0 + i / 100.0),
                                        geometry_hash=f"design-{i}", solve_hash=f"solve-{i}"))
    return tuple(rows)


def _fake_cohort(tmp_path, *, n_rows=20, rows_by_design=None, records=None, run_metas=None):
    observations = _observations(n_rows)
    X = np.vstack([obs.x for obs in observations])
    J = np.asarray([obs.J for obs in observations], dtype=float).reshape(-1, 1)
    training = SimpleNamespace(status="ok", X=X, J=J, Y=-J, n=n_rows, d=2, n_min=6,
                               ids=tuple(obs.observation_id for obs in observations))
    admission = CohortAdmission(status="ok", observations=observations, training=training,
                                counts={"duplicates": 0}, identity={})
    return follow.Cohort(
        anchor=tmp_path / "run", runs=[{"run": str(tmp_path / "run"), "status": "finished",
                                        "records": n_rows, "ok": n_rows, "encoded": n_rows,
                                        "refusals": 0, "incomplete_tail": False,
                                        "designs": [obs.geometry_hash for obs in observations]}],
        identity=_identity(), d=2, keys=("a", "b"), space=_FakeSpace(),
        cfg=SimpleNamespace(search=SimpleNamespace(seed=7)), admission=admission,
        rows_by_design=dict(rows_by_design or {}), refusals=[],
        counts={"records": n_rows, "ok": n_rows, "not_ok": 0}, incomplete_tail=[],
        trigger=follow.trigger_rows(2), floor=follow.trigger_rows(2), study_seed=7,
        records=list(records or []), run_metas=list(run_metas or []), cohort_cache=[])


def _fake_fit(timing=0.02):
    calls = []

    def fit(training_set, model_policy=None, seed=0):
        calls.append({"n": getattr(training_set, "n", None), "seed": seed})
        return ModelFitResult(status="ok", reason="ok", detail=None, d=2,
                              n=getattr(training_set, "n", 20),
                              hyperparameters={"lengthscales": [0.5, 0.5]},
                              train_X=training_set.X, timing_s=timing, seed=seed)

    return fit, calls


def _fake_propose(timing=0.01):
    calls = []

    def propose(fitted, space, cfg, state, *, seed, index, excluded_hashes, excluded_vectors):
        calls.append(index)
        x = np.array([0.05 + 0.01 * index, 0.10 + 0.005 * index])
        return {"x": x, "design_hash": f"design-{index}", "params": {"index": index},
                "predicted": {"j_mean": 3.0, "j_lower": 2.9, "j_upper": 3.1},
                "acquisition": {"value": 0.1}, "timing_s": timing,
                "state_after": state.to_dict()}

    return propose, calls


def _journal_records(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def test_refuses_below_trigger_before_any_fit(tmp_path):
    cohort = _fake_cohort(tmp_path, n_rows=17)
    fit, calls = _fake_fit()
    with pytest.raises(follow.FollowRefusal,
                       match=r"17 unique valid solves < 20 .*short by 3"):
        follow.run_follow([], _cohort=cohort, out=tmp_path / "out", budget=60,
                          batch=2, _fit=fit)
    assert calls == []


def test_resume_issues_no_duplicate_proposal(tmp_path):
    out = tmp_path / "out"
    cohort = _fake_cohort(tmp_path, n_rows=20)
    fit, fit_calls = _fake_fit()
    propose, propose_calls = _fake_propose()

    first = follow.run_follow([], _cohort=cohort, out=out, budget=60, batch=2,
                              _fit=fit, _propose=propose)
    records = _journal_records(out / follow.JOURNAL_NAME)
    assert [r["proposal_index"] for r in records] == [0, 1]
    assert [r["design_hash"] for r in records] == ["design-0", "design-1"]
    assert len(fit_calls) == 1 and propose_calls == [0, 1]
    assert first["dry_run"] is False

    state_path = out / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["schema"] == follow.STATE_SCHEMA
    assert state["proposal_index"] == 2 and state["batch"] == 2
    assert state["rows_digest"] and state["fitted"]["status"] == "ok"

    # Stop/restart with no new solve: nothing is refitted and no proposal repeats.
    resumed = follow.run_follow([], _cohort=cohort, out=out, resume=state_path,
                                budget=60, _fit=fit, _propose=propose)
    assert len(fit_calls) == 1 and propose_calls == [0, 1]
    assert len(_journal_records(out / follow.JOURNAL_NAME)) == 2
    assert resumed["resumed"]["refit"] is False
    assert resumed["resumed"]["pending"] == 2

    # Two solves arrive: the trust region replays them and the next two indices issue.
    observations = _observations(20) + (
        TrainingObservation("run:20", np.array([0.05, 0.10]), 2.9, geometry_hash="design-0",
                            solve_hash="solve-20"),
        TrainingObservation("run:21", np.array([0.06, 0.105]), 2.8, geometry_hash="design-1",
                            solve_hash="solve-21"))
    X = np.vstack([obs.x for obs in observations])
    J = np.asarray([obs.J for obs in observations], dtype=float).reshape(-1, 1)
    training = SimpleNamespace(status="ok", X=X, J=J, Y=-J, n=22, d=2, n_min=6,
                               ids=tuple(obs.observation_id for obs in observations))
    updated = replace(cohort, admission=replace(cohort.admission, observations=observations,
                                                training=training),
                      rows_by_design={"design-0": [{"ok": True, "objective": 2.9}],
                                      "design-1": [{"ok": True, "objective": 2.8}]},
                      counts={"records": 22, "ok": 22, "not_ok": 0})
    third = follow.run_follow([], _cohort=updated, out=out, resume=state_path,
                              budget=60, _fit=fit, _propose=propose)
    records = _journal_records(out / follow.JOURNAL_NAME)
    assert [r["proposal_index"] for r in records] == [0, 1, 2, 3]
    assert len({r["design_hash"] for r in records}) == 4
    assert propose_calls == [0, 1, 2, 3]
    assert len(fit_calls) == 2
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["issued"][0]["resolution"] == "measured"
    assert state["issued"][1]["resolution"] == "measured"
    assert third["resumed"]["refit"] is True
    assert third["state"] == str(state_path)


def test_cost_rule_sets_batch_4_when_fit_would_starve_the_gpu(tmp_path):
    records = [{"ok": True, "cached": False, "seconds": {"total": 20.0}}]
    cohort = _fake_cohort(tmp_path, n_rows=20, records=records)
    fit, _fit_calls = _fake_fit(timing=8.0)
    propose, propose_calls = _fake_propose(timing=2.0)
    report = follow.run_follow([], _cohort=cohort, out=tmp_path / "out", budget=60,
                               _fit=fit, _propose=propose)
    assert follow.idle_fraction(8.0, 2.0, 20.0, 1) > follow.IDLE_CEILING
    assert follow.idle_fraction(8.0, 2.0, 20.0, 4) <= follow.IDLE_CEILING
    assert report["idle"]["batch"] == 4
    assert propose_calls == [0, 1, 2, 3]
    state = json.loads((tmp_path / "out" / "state.json").read_text(encoding="utf-8"))
    assert state["batch"] == 4
    assert any("auto-batch 4" in note for note in state["notes"])


def test_resume_refuses_a_changed_identity(tmp_path):
    out = tmp_path / "out"
    cohort = _fake_cohort(tmp_path, n_rows=20)
    fit, _calls = _fake_fit()
    propose, _pcalls = _fake_propose()
    follow.run_follow([], _cohort=cohort, out=out, budget=60, batch=2,
                      _fit=fit, _propose=propose)
    state_path = out / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["identity"]["objective_version"] = 4
    state["identity"]["fitness_id"] = "objective-v4:native"
    state_path.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(follow.FollowRefusal, match="objective_version"):
        follow.run_follow([], _cohort=cohort, out=out, resume=state_path, budget=60,
                          _fit=fit, _propose=propose)


# --------------------------------------------------------------------------- real designs


def test_roundtrip_on_real_fav008_and_osse_rollback():
    if not (ROOT / "runs").is_dir():
        pytest.skip("runs/ is absent; stored designs are unavailable on this checkout")
    report = follow.roundtrip_check(root=ROOT)
    converted = set(report["converted"])
    assert {"fav008_roll_v2", "osse_rollback"} <= converted, report["failed"]
    by_type = {row["type"]: row for row in report["types"]}
    for name in ("fav008_roll_v2", "osse_rollback"):
        assert by_type[name]["n"] >= 1
        assert by_type[name]["max_unit_error"] <= 1e-9


def test_roundtrip_covers_every_target_type_when_runs_exist():
    if not (ROOT / "runs").is_dir():
        pytest.skip("runs/ is absent; stored designs are unavailable on this checkout")
    report = follow.roundtrip_check(root=ROOT)
    assert not report["failed"], report["failed"]
    assert set(report["converted"]) == {"fav008_roll_v2", "osse_rollback", "biradial",
                                       "sculpted_rosse_dir_v2p", "native_v2_OSSE"}


# --------------------------------------------------------------------------- import


def test_module_imports_without_the_bayesian_stack():
    code = (
        "import sys\n"
        "sys.modules['torch'] = None\n"
        "sys.modules['botorch'] = None\n"
        "sys.modules['gpytorch'] = None\n"
        "import tools.analysis.rev6_bo_follow as m\n"
        "print(m.trigger_rows(11))\n"
    )
    completed = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                               capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip().endswith("33")
