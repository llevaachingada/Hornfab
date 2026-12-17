"""CPU-only tests for tools/analysis/rev6_bo_arm.py (the Rev 6.2 section 4b solve half).

No mesh, no solver, no GPU, no network.  Every solve goes through an injected fake session that
appends a row exactly the way ``evaluate`` does; the row is then resolved by the proposal tool's
own ``_resolution`` logic, so the handoff between the two halves is exercised, not assumed.  The
decode/hash proof and the run identity run against a real ``examples/`` config and the real
``DesignSpace``.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.search import rundir
from hornlab_search.search.evaluate import append_ndjson, error_kind, read_ndjson
from tools.analysis import rev6_bo_arm as arm
from tools.analysis import rev6_bo_follow as follow
from tools.analysis.optimizer_benchmark import BenchmarkJournal

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "osse_baseline.yaml"


# --------------------------------------------------------------------------- fixtures


def _make_run(tmp_path: Path) -> Path:
    """A run directory shaped like a real screen run: config.yaml + run.json + rows."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "config.yaml").write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    cfg = load_config(run_dir / "config.yaml")
    (run_dir / "search.ndjson").write_text("", encoding="utf-8")
    meta = {"mode": "screen", "config_sha": rundir.config_sha(cfg.raw),
            "objective_version": int(cfg.objective_version),
            "dataset_dir": str(tmp_path / "dataset")}
    (run_dir / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    return run_dir


def _journal_path(tmp_path: Path) -> Path:
    return tmp_path / "bo_follow" / "proposal_journal.jsonl"


def _propose(journal_path: Path, spec, *, index: int, unit: float = 0.25,
             digest: str | None = None, params: dict | None = None,
             x: np.ndarray | None = None) -> dict:
    """Append one proposal the way rev6_bo_follow does; return its (design, x)."""
    x = np.full(len(spec.keys), unit + 0.1 * index) if x is None else np.asarray(x, float)
    design = spec.space.denormalize(x)
    BenchmarkJournal(journal_path).propose(
        x=x, ordered_keys=list(spec.keys),
        bounds={key: {"lo": 0.0, "hi": 1.0, "log": False, "search": True}
                for key in spec.keys},
        bounds_identity="bounds-1", transform_identity="transform-1",
        algorithm="turbo", policy="turbo-v1",
        objective_id=f"objective-v{int(spec.cfg.objective_version)}",
        fitness_id=f"objective-v{int(spec.cfg.objective_version)}:native",
        source="turbo", fidelity=spec.mode, seed=1234, proposal_index=index,
        design_hash=design.hash() if digest is None else digest,
        params=design.params if params is None else params)
    return {"design": design, "x": x}


def _journal_records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _proposal_record(path: Path, index: int) -> dict:
    return next(record for record in _journal_records(path)
                if record.get("event") == "proposed" and record.get("proposal_index") == index)


def _rewrite_journal(path: Path, mutate) -> None:
    records = _journal_records(path)
    path.write_text("".join(json.dumps(record) + "\n" for record in mutate(records)),
                    encoding="utf-8")


class FakeSession:
    """A fake ``SolveSession``: appends the standard row, never meshes or solves."""

    def __init__(self, spec, *, objective: float = 2.5, error: str = "", cached: bool = False,
                 raises: Exception | None = None):
        self.spec = spec
        self.objective = objective
        self.error = error
        self.cached = cached
        self.raises = raises
        self.calls: list[str] = []

    def evaluate(self, design):
        self.calls.append(design.hash())
        if self.raises is not None:
            raise self.raises
        rows = read_ndjson(self.spec.run_dir / "search.ndjson")
        append_ndjson(self.spec.run_dir / "search.ndjson", {
            "n": len(rows), "mode": self.spec.mode, "design_hash": design.hash(),
            "family": design.family, "params": design.params,
            "objective": self.objective, "ok": not self.error, "error": self.error,
            "kind": error_kind(self.error), "cached": self.cached})
        return SimpleNamespace(objective=self.objective, error=self.error, cached=self.cached)

    def close(self) -> None:  # pragma: no cover - the fake owns no host
        pass


def _quiet(*_args, **_kwargs) -> None:
    return None


# --------------------------------------------------------------------------- journal + list


def test_list_prints_unresolved_index_hash_and_param_keys(tmp_path, capsys):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    first = _propose(journal, spec, index=0)
    _propose(journal, spec, index=1)
    resolved_id = _proposal_record(journal, 1)["record_id"]
    BenchmarkJournal(journal).resolve(resolved_id, outcome="geometry_refusal")

    assert arm.main(["list", "--journal", str(journal)]) == 0
    out = capsys.readouterr().out
    assert "hornlab_search = " in out
    assert "proposal_index=0" in out
    assert f"design_hash={first['design'].hash()}" in out
    assert "params_keys=" in out and "a_deg" in out
    assert "proposal_index=1" not in out          # resolved records are not candidates
    assert "1 unresolved proposal(s)" in out


def test_list_refuses_a_missing_journal(tmp_path, capsys):
    assert arm.main(["list", "--journal", str(tmp_path / "missing.jsonl")]) == 2
    assert "proposal journal not found" in capsys.readouterr().err


# --------------------------------------------------------------------------- decode/hash proof


def test_decode_and_hash_proof_rebuilds_the_recorded_design(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    made = _propose(journal, spec, index=0)
    record = _proposal_record(journal, 0)

    design = arm.prove_design(record, spec)
    assert design.hash() == made["design"].hash() == record["design_hash"]
    assert design.params == made["design"].params

    # params that rebuild a different design are a typed refusal, not a crash
    bad_params = dict(record["params"])
    bad_params["L_mm"] = float(bad_params["L_mm"]) + 5.0
    with pytest.raises(arm.ArmRefusal, match="params rebuild"):
        arm.prove_design({**record, "params": bad_params}, spec)

    # a unit vector that decodes elsewhere is a typed refusal too
    bad_x = list(record["x"])
    bad_x[0] = 0.0 if bad_x[0] > 0.5 else 1.0
    with pytest.raises(arm.ArmRefusal, match="decodes x"):
        arm.prove_design({**record, "x": bad_x}, spec)


def test_proof_refuses_a_record_without_params_or_vector(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)
    record = _proposal_record(journal, 0)
    with pytest.raises(arm.ArmRefusal, match="no params"):
        arm.prove_design({**record, "params": None}, spec)
    with pytest.raises(arm.ArmRefusal, match="no unit vector"):
        arm.prove_design({**record, "x": None}, spec)


# --------------------------------------------------------------------------- duplicate guard


def test_same_design_twice_in_one_invocation_is_a_refusal(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    first = _propose(journal, spec, index=0)
    _propose(journal, spec, index=1, digest=first["design"].hash(),
             params=first["design"].params, x=first["x"])
    session = FakeSession(spec)
    report = arm.solve_arm(journal=journal, run_dir=run_dir,
                           session_factory=lambda _spec: session, print_fn=_quiet)

    assert report["exit_code"] == 2
    assert session.calls == [first["design"].hash()]
    assert report["results"][0]["status"] == "solved"
    assert report["results"][1]["status"] == "refused"
    assert "duplicate design_hash" in report["results"][1]["detail"]
    assert len(read_ndjson(run_dir / "search.ndjson")) == 1


def test_row_already_present_is_skipped_not_resolved(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    made = _propose(journal, spec, index=0)
    append_ndjson(run_dir / "search.ndjson",
                  {"n": 0, "design_hash": made["design"].hash(), "ok": True, "objective": 1.5})
    opened: list[int] = []

    def factory(_spec):
        opened.append(1)
        return FakeSession(_spec)

    report = arm.solve_arm(journal=journal, run_dir=run_dir, session_factory=factory,
                           print_fn=_quiet)
    assert report["exit_code"] == 0
    assert report["counts"]["already_solved"] == 1
    assert report["counts"]["solved"] == 0
    assert opened == []                       # no session and no GPU for cached work
    assert len(read_ndjson(run_dir / "search.ndjson")) == 1


# --------------------------------------------------------------------------- identity refusal


def test_identity_mismatch_is_a_typed_refusal_and_writes_nothing(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)

    def tamper(records):
        for record in records:
            if record.get("event") == "proposed":
                params = dict(record["params"])
                params["L_mm"] = float(params["L_mm"]) + 9.0
                record["params"] = params
        return records

    _rewrite_journal(journal, tamper)
    journal_bytes = journal.read_bytes()
    opened: list[int] = []
    report = arm.solve_arm(
        journal=journal, run_dir=run_dir,
        session_factory=lambda _spec: opened.append(1) or FakeSession(_spec), print_fn=_quiet)

    assert report["exit_code"] == 2
    assert report["counts"]["refused"] == 1
    assert "params rebuild" in report["results"][0]["detail"]
    assert opened == []                       # refused before any evaluator call
    assert read_ndjson(run_dir / "search.ndjson") == []
    assert journal.read_bytes() == journal_bytes


# --------------------------------------------------------------------------- infrastructure


def test_gpu_busy_is_an_infrastructure_abort_with_no_row(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)
    session = FakeSession(spec, raises=arm.GpuBusyError("held by nightly campaign"))

    report = arm.solve_arm(journal=journal, run_dir=run_dir,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 3
    assert report["results"][-1]["status"] == "aborted"
    assert "GPU busy" in report["results"][-1]["detail"]
    assert read_ndjson(run_dir / "search.ndjson") == []
    assert report["rows_after"] == 0


def test_solver_crash_row_stops_the_arm(tmp_path):
    """A solve/metrics failure is the evaluator's failure row, and it still aborts the arm."""
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)
    session = FakeSession(spec, objective=1e6, error="solve_failed: julia host died")

    report = arm.solve_arm(journal=journal, run_dir=run_dir,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 3
    assert report["results"][-1]["status"] == "aborted"
    assert "solve_failed" in report["results"][-1]["detail"]
    rows = read_ndjson(run_dir / "search.ndjson")
    assert len(rows) == 1 and rows[0]["ok"] is False and rows[0]["kind"] == "solve_failed"


# --------------------------------------------------------------------------- handoff proof


def test_fake_rows_are_resolved_by_the_proposal_tools_resolution(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    made = _propose(journal, spec, index=0)
    digest = made["design"].hash()
    session = FakeSession(spec, objective=2.5)
    journal_bytes = journal.read_bytes()

    report = arm.solve_arm(journal=journal, run_dir=run_dir,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 0 and session.calls == [digest]   # journal stays read-only
    assert journal.read_bytes() == journal_bytes

    rows = read_ndjson(run_dir / "search.ndjson")
    assert len(rows) == 1
    assert rows[0]["design_hash"] == digest and rows[0]["ok"] is True
    grouped = arm.rows_by_design(run_dir)
    assert follow._resolution({"design_hash": digest}, grouped) == ("measured", 2.5)
    assert follow._resolution({"design_hash": "not-there"}, grouped) == ("pending", None)


def test_geometry_refusal_is_a_normal_outcome(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)
    session = FakeSession(spec, error="invalid_geometry: mouth self-intersects")

    report = arm.solve_arm(journal=journal, run_dir=run_dir,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 0
    assert report["results"][0]["status"] == "refused-geometry"
    grouped = arm.rows_by_design(run_dir)
    digest = session.calls[0]
    assert follow._resolution({"design_hash": digest}, grouped) == ("refused", None)


# --------------------------------------------------------------------------- dry run + max


def test_dry_run_decodes_and_writes_nothing(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    _propose(journal, spec, index=0)
    _propose(journal, spec, index=1)
    journal_bytes = journal.read_bytes()

    report = arm.solve_arm(journal=journal, run_dir=run_dir, dry_run=True, print_fn=_quiet)
    assert report["exit_code"] == 0
    assert report["counts"]["dry_run"] == 2
    assert (run_dir / "search.ndjson").read_bytes() == b""
    assert journal.read_bytes() == journal_bytes


def test_max_limits_the_invocation(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    for index in range(3):
        _propose(journal, spec, index=index)
    session = FakeSession(spec)
    report = arm.solve_arm(journal=journal, run_dir=run_dir, max_solves=1,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 0
    assert report["pending_total"] == 3 and report["counts"]["candidates"] == 1
    assert len(session.calls) == 1 and len(read_ndjson(run_dir / "search.ndjson")) == 1


def test_max_does_not_count_an_already_solved_proposal(tmp_path):
    run_dir = _make_run(tmp_path)
    spec = arm.resolve_run(run_dir)
    journal = _journal_path(tmp_path)
    first = _propose(journal, spec, index=0)
    _propose(journal, spec, index=1)
    append_ndjson(run_dir / "search.ndjson",
                  {"n": 0, "design_hash": first["design"].hash(), "ok": True, "objective": 1.5})
    session = FakeSession(spec)
    report = arm.solve_arm(journal=journal, run_dir=run_dir, max_solves=1,
                           session_factory=lambda _spec: session, print_fn=_quiet)
    assert report["exit_code"] == 0
    assert report["pending_total"] == 2 and report["counts"]["candidates"] == 1
    assert report["counts"]["already_solved"] == 1
    assert len(session.calls) == 1
    rows = read_ndjson(run_dir / "search.ndjson")
    assert len(rows) == 2
    assert rows[-1]["design_hash"] != first["design"].hash()


# --------------------------------------------------------------------------- identity + import


def test_resolve_run_refuses_a_changed_config_sha(tmp_path):
    run_dir = _make_run(tmp_path)
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    meta["config_sha"] = "deadbeef"
    (run_dir / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(arm.ArmRefusal, match="config_sha"):
        arm.resolve_run(run_dir)


def test_imported_from_matches_the_proposal_tools_check():
    assert arm.imported_from() == follow.imported_from()


def test_worktree_import_is_refused(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        arm.hornlab_search, "__file__",
        str(tmp_path / "hornlab-search-wt" / "hornlab_search" / "__init__.py"))
    assert arm.imported_from()["worktree_marker"] == "-wt"
    assert arm.main(["list", "--journal", str(tmp_path / "unused.jsonl")]) == 2
    assert "worktree" in capsys.readouterr().err
