"""Stage 2 run/study union: exact mirror join, unmirrored rows, ambiguity, no false merge."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from hornlab_search.gui import run_union as RU
from hornlab_search.gui import data as D
from hornlab_search.gui.study_index import StudyIndex
from hornlab_search.gui.server import App
from hornlab_search.studies.service import StudyService


def _study(root: Path, question: str, *, package: bool = True):
    service = StudyService(root)
    sid = service.create_study({
        "protocol": "bo-study-v1.1",
        "question": question,
        "task": {"name": "synthetic_task"},
        "policy": {"proposal_policy": "scalar"},
    }, f"create-{question}")["id"]
    package_id = None
    if package:
        package_id = hashlib.sha256(f"pkg:{sid}".encode()).hexdigest()
        db = root / "studies.sqlite3"
        conn = sqlite3.connect(db)
        try:
            conn.execute(
                "INSERT INTO packages(id,study_id,revision,package_json,active,cancelled,status,observation_seq) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (package_id, sid, 1, json.dumps({"budget": {"total_calls": 10}}), 0, 0, "pool_exhausted", 1))
            attempt = hashlib.sha256(f"att:{sid}".encode()).hexdigest()
            result = {"call_status": "called", "outcome": "success",
                      "canonical_replay": {"j": 1.25, "status": "exact_complete",
                                           "objective_version": 11, "metric_id": "m"}}
            conn.execute(
                "INSERT INTO attempts(id,study_id,package_id,solve_id,kind,candidate_json,reserved,status,result_json) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (attempt, sid, package_id, f"solve-{attempt}", "screen", "{}", 0, "resolved", json.dumps(result)))
            conn.execute(
                "INSERT INTO observations(study_id,package_id,observation_seq,attempt_id,physical_id,score_id) "
                "VALUES (?,?,?,?,?,?)", (sid, package_id, 1, attempt, f"phys-{sid}", f"score-{sid}"))
            conn.commit()
        finally:
            conn.close()
    return service, sid, package_id


def _mirror(runs: Path, name: str, study_root: Path, sid: str, package_id: str, *,
            design_hash: str = "d" * 64, objective: float = 1.25, package_prefix: str | None = None):
    run = runs / name
    run.mkdir(parents=True)
    (run / "search.ndjson").write_text(json.dumps({
        "ok": True, "objective": objective, "design_hash": design_hash,
        "created_utc": "2026-01-01T00:00:00+00:00", "mode": "screen",
        "family": "synthetic_family", "objective_version": 11,
    }) + "\n", encoding="utf-8")
    (run / "run.json").write_text(json.dumps({
        "algorithm": "scalar", "package_id": package_id, "study_id": sid,
        "source_study": study_root.relative_to(runs.parent).as_posix(),
        "mode": "screen", "objective_version": 11,
        "started_utc": "2026-01-01T00:00:00+00:00",
        "finished_utc": "2026-01-01T00:05:00+00:00",
    }), encoding="utf-8")
    (run / "bo_mirror.json").write_text(json.dumps({
        "schema": "bo-mirror-v1",
        "study": study_root.name,
        "arm_dir": str(study_root),
        "package_prefix": package_prefix or package_id[:16],
        "policy": "scalar",
        "seed": 1,
        "rows": 1,
    }), encoding="utf-8")
    return run


@pytest.fixture()
def union_fixture(tmp_path):
    runs = tmp_path / "runs"
    service, sid, package_id = _study(runs / "night" / "arm_a", "mirrored study")
    _mirror(runs, "20260101T000000Z-screen-aaa111", runs / "night" / "arm_a", sid, package_id)
    return {"root": tmp_path, "runs": runs, "service": service, "sid": sid,
            "package_id": package_id, "index": StudyIndex(tmp_path)}


def test_mirror_and_package_join_to_one_row(union_fixture):
    out = RU.build(union_fixture["runs"], union_fixture["index"])
    assert out["counts"]["joined"] == 1
    assert out["counts"]["unmirrored"] == 0
    rows = [row for row in out["rows"] if row.get("record_kind") == "run"]
    assert len(rows) == 1
    row = rows[0]
    assert row["study_id"] == union_fixture["sid"]
    assert row["package_id"] == union_fixture["package_id"]
    assert row["study_href"].startswith("#/bayes/study/")
    assert row["match_basis"] == "package_id"
    assert row["score_label"] == "J v11"
    assert row["study"]["id"] == union_fixture["sid"]


def test_unmirrored_study_is_one_explicit_study_row(union_fixture):
    _service, sid2, package2 = _study(union_fixture["runs"] / "night" / "arm_b", "unmirrored study")
    out = RU.build(union_fixture["runs"], StudyIndex(union_fixture["root"]))
    assert out["counts"]["unmirrored"] == 1
    study_rows = [row for row in out["rows"] if row.get("record_kind") == "study"]
    assert len(study_rows) == 1
    row = study_rows[0]
    assert row["id"] == sid2 and row["package_id"] == package2
    assert row["mirror_state"] == "unmirrored"
    assert row["study_href"].startswith("#/bayes/study/")


def test_ambiguous_mirrors_are_not_collapsed(union_fixture):
    _mirror(union_fixture["runs"], "20260101T000001Z-screen-bbb222",
            union_fixture["runs"] / "night" / "arm_a", union_fixture["sid"],
            union_fixture["package_id"])
    out = RU.build(union_fixture["runs"], union_fixture["index"])
    assert out["counts"]["ambiguous"] == 1
    assert out["counts"]["joined"] == 0
    study_rows = [row for row in out["rows"] if row.get("record_kind") == "study"]
    assert len(study_rows) == 1
    assert study_rows[0]["mirror_state"] == "ambiguous"
    assert sorted(study_rows[0]["mirror_run_ids"]) == [
        "20260101T000000Z-screen-aaa111", "20260101T000001Z-screen-bbb222"]


def test_same_design_in_two_runs_is_not_merged(union_fixture):
    _mirror(union_fixture["runs"], "20260101T000002Z-screen-ccc333",
            union_fixture["runs"] / "night" / "arm_a", "other-study",
            "f" * 64, design_hash="e" * 64, objective=2.0)
    out = RU.build(union_fixture["runs"], union_fixture["index"])
    run_rows = [row for row in out["rows"] if row.get("record_kind") == "run"]
    assert len(run_rows) == 2
    assert len({row["id"] for row in run_rows}) == 2


def test_unresolved_mirror_is_labelled(union_fixture):
    _mirror(union_fixture["runs"], "20260101T000003Z-screen-ddd444",
            union_fixture["runs"] / "night" / "arm_missing", "missing-study",
            "a" * 64)
    out = RU.build(union_fixture["runs"], union_fixture["index"])
    unresolved = [row for row in out["rows"] if row.get("mirror_state") == "unresolved"]
    assert len(unresolved) == 1
    assert "no study package" in unresolved[0]["mirror_reason"]


def test_duplicate_package_in_two_roots_is_not_collapsed(union_fixture):
    import shutil
    src = union_fixture["runs"] / "night" / "arm_a"
    dst = union_fixture["runs"] / "night" / "arm_dup"
    dst.mkdir(parents=True)
    shutil.copy2(src / "studies.sqlite3", dst / "studies.sqlite3")
    out = RU.build(union_fixture["runs"], StudyIndex(union_fixture["root"]))
    assert out["counts"]["joined"] == 1
    assert out["counts"]["unmirrored"] == 1
    joined = [r for r in out["rows"] if r.get("record_kind") == "run" and r.get("study_id")]
    study_rows = [r for r in out["rows"] if r.get("record_kind") == "study"]
    assert len(joined) == 1
    assert len(study_rows) == 1
    assert study_rows[0]["id"] == union_fixture["sid"]
    assert study_rows[0]["study_root"] != joined[0]["study_root"]


def test_fitness_identity_is_separate_from_native_j(union_fixture, tmp_path):
    # A run with search.fitness=home_w1_v1 is an F result, never labelled J.
    run = union_fixture["runs"] / "20260101T000004Z-screen-eee555"
    run.mkdir(parents=True)
    (run / "config.yaml").write_text("search:\n  fitness: home_w1_v1\n", encoding="utf-8")
    (run / "search.ndjson").write_text(json.dumps({
        "ok": True, "objective": 0.5, "design_hash": "f" * 64,
        "created_utc": "2026-01-01T00:00:00+00:00", "mode": "screen",
        "family": "synthetic_family", "objective_version": 11,
    }) + "\n", encoding="utf-8")
    (run / "run.json").write_text(json.dumps({
        "algorithm": "cma", "mode": "screen", "objective_version": 11,
        "started_utc": "2026-01-01T00:00:00+00:00",
    }), encoding="utf-8")
    out = RU.build(union_fixture["runs"], StudyIndex(union_fixture["root"]))
    row = next(r for r in out["rows"] if r.get("id") == "20260101T000004Z-screen-eee555")
    assert row["fitness"] == "home_w1_v1"
    assert row["score_kind"] == "F"
    assert row["score_label"] == "F home_w1_v1"
    assert row["score_key"] == "F:home_w1_v1"


def test_api_route_returns_union_rows(union_fixture):
    app = App(union_fixture["root"], runs=union_fixture["runs"])
    out = app.get("/api/runs/unified", {})
    assert out["counts"]["joined"] == 1
    assert any(row.get("study_id") == union_fixture["sid"] for row in out["rows"])
    # The legacy route keeps returning the plain list.
    plain = app.get("/api/runs", {})
    assert isinstance(plain, list)
    assert all(isinstance(row, dict) for row in plain)
