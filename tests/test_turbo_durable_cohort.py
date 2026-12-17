"""Durable benchmark journal + strict cohort admission (B2/Q-B, D-17).

Offline only: no mesh, no solver, no GPU.  The GP retry test uses a fake fitter; the
real-engine cohort fit is exercised by the ``optimizer_benchmark.py cohort`` command.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.bo.cohort import (COORDINATE_RECONSTRUCTED, STATUS_CAPABILITY_MISSING,
                                      STATUS_CONSTANT_TARGET, STATUS_INCOMPATIBLE, STATUS_OK,
                                      admit_observations)
from tools.analysis import optimizer_benchmark as bench


def _journal(tmp_path):
    return bench.BenchmarkJournal(tmp_path / bench.JOURNAL_NAME)


def _propose(journal, *, index=0, x=(0.1, 0.2), algorithm="turbo", seed=1):
    return journal.propose(
        x=list(x), ordered_keys=["a", "b"],
        bounds={"a": {"lo": 0.0, "hi": 1.0, "log": False, "search": True},
                "b": {"lo": 0.0, "hi": 1.0, "log": False, "search": True}},
        bounds_identity="bounds-1", transform_identity="transform-1",
        algorithm=algorithm, policy="turbo_pool_v1", objective_id="objective-v11",
        fitness_id="objective-v11:native", source="turbo", fidelity="screen",
        seed=seed, proposal_index=index, coordinate_status="exact")


# --------------------------------------------------------------------------- journal


def test_journal_writes_proposal_before_resolution_and_is_idempotent(tmp_path):
    journal = _journal(tmp_path)
    record_id = _propose(journal)
    records = journal.records()
    assert len(records) == 1
    proposed = records[0]
    assert proposed["event"] == "proposed" and proposed["outcome"] == "pending"
    assert proposed["x"] == [0.1, 0.2] and proposed["x_exact"] is True
    assert proposed["ordered_keys"] == ["a", "b"]
    assert proposed["bounds_identity"] == "bounds-1"
    assert proposed["transform_identity"] == "transform-1"
    assert proposed["algorithm"] == "turbo" and proposed["policy"] == "turbo_pool_v1"
    assert proposed["record_id"] == record_id

    # Same exact proposal is one durable record, not two.
    assert _propose(journal) == record_id
    assert len(journal.records()) == 1

    journal.resolve(record_id, outcome="measured", J=1.25, design_hash="design-1")
    recovery = journal.recover()
    assert len(recovery.completed) == 1 and not recovery.unresolved
    rows = journal.resume_rows()
    assert rows == [{"n": 0, "source": "turbo", "J": 1.25, "design": "design-1",
                     "x": [0.1, 0.2], "x_exact": True, "coordinate_status": "exact",
                     "record_id": record_id}]

    # Identical resolution is a no-op; a different one is a typed conflict.
    journal.resolve(record_id, outcome="measured", J=1.25, design_hash="design-1")
    assert len(journal.records()) == 2
    with pytest.raises(bench.BenchmarkJournalConflict):
        journal.resolve(record_id, outcome="measured", J=2.0, design_hash="design-1")


def test_journal_unresolved_is_typed_interrupted_never_measured(tmp_path):
    journal = _journal(tmp_path)
    record_id = _propose(journal)
    recovery = journal.recover()
    assert len(recovery.unresolved) == 1 and not recovery.completed
    journal.mark_interrupted(record_id, error="process restarted")
    recovery = journal.recover()
    assert len(recovery.interrupted) == 1 and not recovery.completed
    assert journal.resume_rows() == []


def test_journal_incomplete_tail_is_ignored_and_repairable(tmp_path):
    journal = _journal(tmp_path)
    record_id = _propose(journal)
    with journal.path.open("ab") as handle:
        handle.write(b'{"schema":"optimizer-benchmark-journal-v1","event":"proposed"')
    recovery = journal.recover()
    assert recovery.incomplete_tail is True
    assert len(recovery.proposed) == 1 and recovery.proposed[0]["record_id"] == record_id
    assert journal.repair_incomplete_tail() is True
    recovery = journal.recover()
    assert recovery.incomplete_tail is False and len(recovery.proposed) == 1


def test_journal_refuses_measured_without_finite_output(tmp_path):
    journal = _journal(tmp_path)
    record_id = _propose(journal)
    with pytest.raises(bench.BenchmarkJournalError):
        journal.resolve(record_id, outcome="measured", J=float("nan"), design_hash="d")
    with pytest.raises(bench.BenchmarkJournalError):
        journal.resolve("missing", outcome="geometry_refusal")


# --------------------------------------------------------------------------- Problem ordering


def _fake_problem(tmp_path, journal):
    problem = object.__new__(bench.Problem)
    problem.space = SimpleNamespace(
        keys=lambda: ["a"],
        bounds={"a": SimpleNamespace(lo=0.0, hi=1.0, log=False, search=True)},
        denormalize=lambda x: SimpleNamespace(params={"a": float(np.asarray(x).reshape(-1)[0])}))
    problem.cfg = SimpleNamespace(
        raw={"name": "fake"}, brief={"name": "fake", "objective_version": 1},
        objective_version=1, search=SimpleNamespace(fitness=""),
        solve=SimpleNamespace(backend="fake"), generator=None)
    problem.d = 1
    problem.mode = "screen"
    problem.budget = 10
    problem.draws = 0
    problem.failures = 0
    problem.rows = []
    problem.arm = "test"
    problem.seed = 0
    problem.proposal_index = 0
    problem.journal = journal
    problem.identity = {
        "ordered_keys": ["a"],
        "bounds": {"a": {"lo": 0.0, "hi": 1.0, "log": False, "search": True}},
        "bounds_identity": "bounds", "transform_identity": "transform",
        "config_sha": "config", "brief_content_hash": "brief", "brief_file_sha256": None,
        "objective_version": 1, "fitness": "", "source": "fake", "fidelity": "screen",
        "space": "FakeSpace",
    }
    problem.run_dir = tmp_path
    problem.store = None
    problem.backend = None
    problem.ctx = None
    return problem


def test_problem_solve_journals_the_proposal_before_evaluate(tmp_path, monkeypatch):
    import hornlab_search.search.evaluate as evaluate_module

    journal = _journal(tmp_path)
    problem = _fake_problem(tmp_path, journal)
    seen = {}

    def fake_evaluate(*args, **kwargs):
        records = journal.records()
        seen["events_at_evaluate"] = [record["event"] for record in records]
        return SimpleNamespace(error="", objective=1.5, design_hash="design-1",
                               cached=False, params={"a": 0.4})

    monkeypatch.setattr(evaluate_module, "evaluate", fake_evaluate)
    assert problem.solve([0.4], "turbo", algorithm="turbo", seed=7) == 1.5
    assert seen["events_at_evaluate"] == ["proposed"]
    recovery = journal.recover()
    assert len(recovery.completed) == 1
    proposal, resolution = recovery.completed[0]
    assert proposal["x"] == [0.4] and proposal["seed"] == 7
    assert resolution["outcome"] == "measured" and resolution["J"] == 1.5
    assert problem.rows[0]["x_exact"] is True


def test_problem_resume_advances_the_index_past_an_interrupted_proposal(tmp_path, monkeypatch):
    import hornlab_search.search.evaluate as evaluate_module

    journal = _journal(tmp_path)
    _propose(journal, index=0, x=(0.9,))
    problem = _fake_problem(tmp_path, journal)
    info = problem.resume_from_journal()
    assert info["interrupted"] == 1 and info["restored"] == 0

    def fake_evaluate(*args, **kwargs):
        return SimpleNamespace(error="", objective=2.0, design_hash="design-next",
                               cached=False, params={"a": 0.4})

    monkeypatch.setattr(evaluate_module, "evaluate", fake_evaluate)
    assert problem.solve([0.4], "turbo") == 2.0
    proposal = [record for record in journal.records()
                if record["event"] == "proposed"][-1]
    assert proposal["proposal_index"] == 1


def test_problem_resume_marks_unresolved_and_restores_measured(tmp_path):
    journal = _journal(tmp_path)
    interrupted = _propose(journal, index=0, x=(0.9,))
    measured = _propose(journal, index=1, x=(0.2,))
    journal.resolve(measured, outcome="measured", J=0.75, design_hash="design-2")
    problem = _fake_problem(tmp_path, journal)
    info = problem.resume_from_journal()
    assert info["restored"] == 1 and info["interrupted"] == 1
    assert len(problem.rows) == 1 and problem.rows[0]["J"] == 0.75
    assert len(journal.recover().interrupted) == 1
    assert journal.recover().interrupted[0][0]["record_id"] == interrupted


# --------------------------------------------------------------------------- cohort admission


class _PerRowSpace:
    def normalize(self, design):
        return np.array([float(design.params["i"]) / 20.0, 0.5])

    def denormalize(self, x):
        value = int(round(float(np.asarray(x).reshape(-1)[0]) * 20.0))
        return SimpleNamespace(hash=lambda: f"design-{value}")


class _RefusingSpace:
    def normalize(self, design):
        raise ValueError("GeneratedSpace.normalize: design was not produced by this space")

    def denormalize(self, x):
        raise AssertionError("refused rows must not be denormalized")


def _row(i, *, design_hash=None, J=1.0, **overrides):
    row = {
        "observation_id": f"row-{i}",
        "family": "FREEFORM",
        "params": {"i": i},
        "design_hash": design_hash or f"design-{i}",
        "mesh_hash": "mesh-1",
        "solve_hash": "solve-1",
        "source": "beat_cuda|point_grid_resolved",
        "fidelity": "screen",
        "brief_content_hash": "brief-content-1",
        "fitness": "objective-v11:native",
        "objective_version": 11,
        "J": J,
    }
    row.update(overrides)
    return row


def _rows(n=16, *, J=None):
    return [_row(i, J=(float(i + 1) if J is None else J)) for i in range(n)]


def test_normalize_refusal_is_typed_and_never_fabricates_a_vector():
    result = admit_observations([_row(0)], d=2, space=_RefusingSpace(), min_rows=1, fit=False)
    assert result.status == STATUS_CAPABILITY_MISSING
    assert result.observations == ()
    assert result.counts["normalize_refused"] == 1
    assert result.refusals[0].reason == "normalize_refused"


def test_reconstructed_coordinates_are_labelled_approximate():
    result = admit_observations(_rows(16), d=2, space=_PerRowSpace(),
                                min_rows=16, fit=False)
    assert result.status == STATUS_OK, result.reasons
    assert result.observations[0].status == "ok"        # eligible for build_training_set
    assert result.coordinate_status_by_id["row-0"] == COORDINATE_RECONSTRUCTED
    payload = result.to_dict()
    assert payload["eligible"][0]["coordinate_status"] == COORDINATE_RECONSTRUCTED
    assert payload["eligible"][0]["approximate"] is True


def test_duplicate_identity_is_deduped_and_conflicting_output_refuses():
    same = _rows(16) + [_row(16, design_hash="design-0", params={"i": 0})]
    result = admit_observations(same, d=2, space=_PerRowSpace(), min_rows=16, fit=False)
    assert result.status == STATUS_OK
    assert len(result.observations) == 16 and result.counts["duplicates"] == 1
    conflict = _rows(16) + [_row(16, design_hash="design-0", params={"i": 0}, J=2.0)]
    refused = admit_observations(conflict, d=2, space=_PerRowSpace(),
                                 min_rows=16, fit=False)
    assert refused.status == STATUS_INCOMPATIBLE
    assert refused.observations == ()
    assert any(row.reason == "conflicting_output" for row in refused.refusals)


def test_nonfinite_and_constant_targets_refuse():
    bad = admit_observations([_row(0, J=float("nan"))], d=2, space=_PerRowSpace(),
                             min_rows=1, fit=False)
    assert bad.status == STATUS_CAPABILITY_MISSING
    assert bad.counts["nonfinite_output"] == 1
    constant = admit_observations(_rows(16, J=2.0), d=2,
                                  space=_PerRowSpace(), min_rows=1, fit=False)
    assert constant.status == STATUS_CONSTANT_TARGET


def _fake_fit(calls, *, first="model_unavailable", second="ok"):
    from hornlab_search.bo.model import ModelFitResult

    def fit(training_set, model_policy=None, seed=0):
        calls.append((getattr(training_set, "n", None), model_policy, seed))
        reason = first if len(calls) == 1 else second
        if reason == "ok":
            return ModelFitResult(status="ok", reason="ok", detail=None, fit={})
        return ModelFitResult(status="unavailable", reason=reason, detail=reason, fit={})
    return fit


def test_exact_coordinates_are_preferred_for_the_same_identity():
    rows = _rows(16)
    exact = _row(0, design_hash="design-0", params={"i": 0}, x=[0.0, 0.5], x_exact=True)
    result = admit_observations(rows + [exact], d=2, space=_PerRowSpace(),
                                min_rows=16, fit=False)
    assert result.status == STATUS_OK
    assert result.counts["duplicates"] == 1
    assert result.counts["coordinate_upgrades"] == 1
    assert result.coordinate_status_by_id["row-0"] == "exact"


def test_model_unavailable_retries_exactly_once_then_refuses():
    rows = _rows(16)
    calls = []
    retried = admit_observations(rows, d=2, space=_PerRowSpace(), min_rows=16, fit=True,
                                 _fit=_fake_fit(calls))
    assert retried.status == STATUS_OK
    assert len(calls) == 2
    assert retried.retry["attempted"] is True and retried.retry["bounded"] == 1

    calls = []
    refused = admit_observations(rows, d=2, space=_PerRowSpace(), min_rows=16, fit=True,
                                 _fit=_fake_fit(calls, second="model_unavailable"))
    assert refused.status == "model_unavailable"
    assert len(calls) == 2 and refused.fit is not None
    assert refused.to_dict()["fit"]["reason"] == "model_unavailable"


def test_capability_missing_fit_is_not_retried():
    rows = _rows(16)
    calls = []
    result = admit_observations(rows, d=2, space=_PerRowSpace(), min_rows=16, fit=True,
                                _fit=_fake_fit(calls, first="capability_missing"))
    assert result.status == STATUS_CAPABILITY_MISSING
    assert len(calls) == 1
