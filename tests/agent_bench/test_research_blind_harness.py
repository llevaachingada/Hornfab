"""Unit tests for the blind-set harness path (hash gate, pilot guard, default regression set).

This file owns no production code. It loads ``tools/agent/research_retrieval_bench.py`` by path so
the test does not depend on ``tools`` being an importable package, and it never executes an arm or
runs the blind set: it calls the loader and state helpers only.

The default regression set is asserted at 30 cases (12 development / 18 validation_seen) so a blind
change cannot silently shrink or replace it.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BENCH_PATH = REPO / "tools" / "agent" / "research_retrieval_bench.py"
GOLD = REPO / "tests" / "agent_bench" / "research_retrieval.yaml"
BLIND_YAML = REPO / "tests" / "agent_bench" / "research_blind_v1.yaml"
BLIND_QRELS = REPO / "tests" / "agent_bench" / "research_blind_v1.qrels.json"


def _load_bench_module():
    spec = importlib.util.spec_from_file_location("research_retrieval_bench_under_test", BENCH_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


bench = _load_bench_module()


def _tiny_spec() -> dict:
    return {
        "schema": "tiny-blind-v1",
        "top_k": 5,
        "corpus_roots": ["docs/knowledge"],
        "pilot_unseen": [{"id": "p1", "category": "source_citation",
                          "query": "q1", "required_paths": []}],
        "confirmatory": [{"id": "c1", "category": "unknown_routine_noindex",
                          "query": "q2", "required_paths": []}],
    }


def _write_pair(tmp_path: Path, *, bad_hash: bool = False, name: str = "tiny_v1"):
    import yaml

    cases = tmp_path / f"{name}.yaml"
    cases.write_text(yaml.safe_dump(_tiny_spec(), sort_keys=False), encoding="utf-8")
    qrels = {
        "schema": "tiny-blind-v1-qrels",
        "source_cases_file": cases.name,
        "source_cases_sha256": ("0" * 64) if bad_hash else bench.sha256_file(cases),
        "cases": [{"id": "p1"}, {"id": "c1"}],
    }
    (tmp_path / f"{name}.qrels.json").write_text(json.dumps(qrels), encoding="utf-8")
    return cases


# ---------------------------------------------------------------- hash gate


def test_missing_qrels_is_refused(tmp_path: Path):
    import yaml

    cases = tmp_path / "nokey_v1.yaml"
    cases.write_text(yaml.safe_dump(_tiny_spec(), sort_keys=False), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        bench.load_bench(cases, "pilot_unseen")
    assert "no paired machine key" in str(exc.value)


def test_tampered_hash_is_refused(tmp_path: Path):
    cases = _write_pair(tmp_path, bad_hash=True)
    with pytest.raises(SystemExit) as exc:
        bench.load_bench(cases, "all")
    message = str(exc.value)
    assert "hash gate FAILED" in message
    assert "source_cases_sha256" in message


def test_matching_hash_passes_and_selects_split(tmp_path: Path):
    cases = _write_pair(tmp_path)
    loaded = bench.load_bench(cases, "confirmatory")
    assert loaded["blind"] is True
    assert [c["id"] for c in loaded["cases"]] == ["c1"]
    assert loaded["qrels"]["_cases_sha256"] == bench.sha256_file(cases)

    with pytest.raises(SystemExit):
        bench.load_bench(cases, "development")  # regression split on a blind file


def test_unknown_case_id_in_qrels_is_refused(tmp_path: Path):
    cases = _write_pair(tmp_path)
    qrels_path = tmp_path / "tiny_v1.qrels.json"
    qrels = json.loads(qrels_path.read_text(encoding="utf-8"))
    qrels["cases"] = [{"id": "p1"}]  # c1 missing
    qrels_path.write_text(json.dumps(qrels), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        bench.load_bench(cases, "all")
    assert "no key for case id" in str(exc.value)


# ---------------------------------------------------------------- pilot guard


def test_pilot_rerun_guard_and_acknowledgement():
    state = {"pilot_executed": True, "runs": [{"at": "2026-12-01T00:00:00+00:00"}]}
    assert bench.pilot_guard_reason(state, "pilot_unseen", False)
    assert bench.pilot_guard_reason(state, "all", False)
    assert bench.pilot_guard_reason(state, "pilot_unseen", True) is None
    assert bench.pilot_guard_reason(state, "confirmatory", False) is None
    assert bench.pilot_guard_reason({}, "pilot_unseen", False) is None


def test_pilot_state_is_persisted_and_not_cleared(tmp_path: Path):
    state_path = tmp_path / "tiny_v1.runs.json"
    assert bench.load_run_state(state_path) == {}

    bench.record_pilot_execution(state_path, "pilot_unseen", False)
    first = bench.load_run_state(state_path)
    assert first["pilot_executed"] is True
    assert len(first["runs"]) == 1

    # A second execution appends; it must not clear the first marker.
    bench.record_pilot_execution(state_path, "pilot_unseen", True)
    second = bench.load_run_state(state_path)
    assert second["pilot_executed"] is True
    assert len(second["runs"]) == 2
    assert second["runs"][-1]["acknowledged_tuned"] is True

    # The guard now refuses again with no acknowledgement.
    assert bench.pilot_guard_reason(second, "pilot_unseen", False)


def test_corrupt_state_fails_closed(tmp_path: Path):
    state_path = tmp_path / "tiny_v1.runs.json"
    state_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit):
        bench.load_run_state(state_path)


# ---------------------------------------------------------------- default regression set


def test_default_regression_set_still_has_30_cases():
    loaded = bench.load_bench(GOLD, "all")
    assert loaded["blind"] is False
    assert len(loaded["cases"]) == 30
    counts = {}
    for case in loaded["cases"]:
        counts[case["split"]] = counts.get(case["split"], 0) + 1
    assert counts == {"development": 12, "validation_seen": 18}
    assert bench.split_names(loaded["spec"]) == ["development", "validation_seen"]


def test_frozen_blind_v1_matches_pinned_hashes():
    """The frozen v1 pair must match the pins the harness hard-codes."""
    assert bench.sha256_file(BLIND_YAML) == bench.PINNED_BLIND_V1["yaml_sha256"]
    assert bench.sha256_file(BLIND_QRELS) == bench.PINNED_BLIND_V1["qrels_sha256"]


def test_wilson_interval_is_bounded():
    low = bench.wilson_interval(0, 10)
    high = bench.wilson_interval(10, 10)
    mid = bench.wilson_interval(22, 24)
    assert low["low"] == 0.0
    assert high["high"] == 1.0
    assert 0.70 < mid["low"] < 0.80 and 0.95 < mid["high"] < 1.0
    assert bench.wilson_interval(0, 0) is None
