"""Strict lane-coverage semantics (C2 validation, 2026-12-10).

These fixtures pin the repaired contract: only an actual pass in a lane is coverage; a
failure/error in either lane fails unless explicitly routed; missing and skip (including a
capability or environment skip in both lanes) never count; duplicate node IDs are reported with
every occurrence. Synthetic JUnit XML only; no suite is run.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.agent import lane_coverage


def _xml(cases) -> str:
    """cases: list of (classname, name, state, message). Duplicates are intentional."""
    body = []
    for classname, name, state, message in cases:
        inner = ""
        if state == "failure":
            inner = f'<failure message="{message}">trace</failure>'
        elif state == "error":
            inner = f'<error message="{message}">trace</error>'
        elif state == "skipped":
            inner = f'<skipped message="{message}" />'
        body.append(f'<testcase classname="{classname}" name="{name}">{inner}</testcase>')
    return ('<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite>'
            + "".join(body) + "</testsuite></testsuites>")


def _write(tmp_path: Path, tag: str, cases) -> Path:
    path = tmp_path / f"{tag}.xml"
    path.write_text(_xml(cases), encoding="utf-8")
    return path


def _report(tmp_path: Path, prod, bayes, *args) -> tuple[int, dict]:
    out = tmp_path / "report.json"
    code = lane_coverage.main([str(_write(tmp_path, "prod", prod)),
                               str(_write(tmp_path, "bayes", bayes)),
                               "--json", str(out), *args])
    return code, json.loads(out.read_text(encoding="utf-8"))


def test_pass_in_one_lane_with_capability_skip_in_the_other_is_coverage(tmp_path):
    code, report = _report(
        tmp_path,
        [("t", "a", "passed", ""), ("t", "b", "passed", "")],
        [("t", "a", "skipped", "gpytorch not installed"), ("t", "b", "passed", "")],
    )
    assert code == 0
    assert report["passed_in_at_least_one"] == 2
    assert report["unresolved_non_passes"] == []


def test_capability_skip_in_both_lanes_is_never_coverage(tmp_path, capsys):
    code, report = _report(
        tmp_path,
        [("t", "a", "skipped", "could not import 'botorch'")],
        [("t", "a", "skipped", "could not import 'botorch'")],
    )
    assert code == 2
    assert [r["id"] for r in report["unresolved_non_passes"]] == ["t::a"]
    assert report["expected_capability_exclusions"][0]["classification"] == "capability_skip_both"
    assert "EXCLUDED   t::a" in capsys.readouterr().out


def test_env_gate_skip_in_both_lanes_is_recorded_but_not_green(tmp_path):
    message = "real Boundary Lab workflow gated off (set HORNLAB_BL_REAL_TESTS=1)"
    code, report = _report(
        tmp_path,
        [("t", "a", "skipped", message)],
        [("t", "a", "skipped", message)],
    )
    assert code == 2
    assert report["expected_env_exclusions"][0]["classification"] == "env_gate_skip_both"
    assert report["passed_in_at_least_one"] == 0


def test_unexpected_error_in_one_lane_fails_even_when_the_other_passes(tmp_path, capsys):
    code, report = _report(
        tmp_path,
        [("t", "a", "error", "RuntimeError: boom")],
        [("t", "a", "passed", "")],
    )
    assert code == 1
    assert [r["id"] for r in report["real_failures"]] == ["t::a"]
    assert "FAIL       t::a" in capsys.readouterr().out


def test_routed_failure_is_explicit_but_never_counted_as_a_pass(tmp_path):
    code, report = _report(
        tmp_path,
        [("t", "a", "failure", "known pre-existing")],
        [("t", "a", "passed", "")],
        "--routed", "t::a=ISSUE-123",
    )
    assert code == 0
    assert report["real_failures"] == []
    assert report["routed_failures"][0]["routed_to"] == "ISSUE-123"
    assert report["passed_in_at_least_one"] == 1


@pytest.mark.parametrize("prod_state,bayes_state", [
    ("skipped", "absent"),
    ("absent", "skipped"),
    ("skipped", "passed_but_absent"),
    ("passed_but_absent", "skipped"),
])
def test_missing_or_skip_combination_is_unresolved(tmp_path, prod_state, bayes_state):
    message = "horn mesh not on disk: C:/old/worktree/system_runs/x/mesh.msh"

    def case(state):
        if state in ("absent", "passed_but_absent"):
            return []
        if state == "skipped":
            return [("t", "a", "skipped", message)]
        return [("t", "a", "passed", "")]

    code, report = _report(tmp_path, case(prod_state), case(bayes_state))
    assert code == 2
    assert [r["id"] for r in report["unresolved_non_passes"]] == ["t::a"]


def test_duplicate_node_id_is_reported_and_a_failure_is_not_overwritten(tmp_path):
    code, report = _report(
        tmp_path,
        [("t", "a", "passed", ""), ("t", "a", "failure", "the second occurrence failed")],
        [("t", "a", "passed", "")],
    )
    assert code == 1
    assert report["real_failures"][0]["id"] == "t::a"
    duplicate = report["duplicates"][0]
    assert duplicate["id"] == "t::a"
    assert duplicate["prod_occurrences"] == 2
    assert duplicate["prod_states"] == ["passed", "failed"]


def test_duplicate_all_pass_is_reported_but_remains_coverage(tmp_path, capsys):
    code, report = _report(
        tmp_path,
        [("t", "a", "passed", ""), ("t", "a", "passed", "")],
        [("t", "a", "passed", "")],
    )
    assert code == 0
    assert report["duplicates"][0]["id"] == "t::a"
    assert "DUPLICATE  t::a" in capsys.readouterr().out


def test_duplicate_in_both_lanes_reports_every_occurrence(tmp_path):
    code, report = _report(
        tmp_path,
        [("t", "a", "passed", ""), ("t", "a", "skipped", "gpytorch not installed")],
        [("t", "a", "passed", ""), ("t", "a", "skipped", "gpytorch not installed")],
    )
    assert code == 0
    duplicate = report["duplicates"][0]
    assert duplicate["prod_occurrences"] == 2 and duplicate["bayes_occurrences"] == 2
    assert duplicate["prod_states"] == ["passed", "capability_skip"]


def test_baseline_comparison_reports_new_and_resolved_ids(tmp_path):
    baseline_out = tmp_path / "baseline.json"
    base_prod = _write(tmp_path, "base_prod", [("t", "a", "passed", "")])
    base_bayes = _write(tmp_path, "base_bayes", [("t", "a", "passed", "")])
    assert lane_coverage.main([str(base_prod), str(base_bayes),
                               "--json", str(baseline_out)]) == 0

    prod = _write(tmp_path, "prod", [("t", "a", "passed", ""), ("t", "b", "failure", "new")])
    bayes = _write(tmp_path, "bayes", [("t", "a", "passed", ""), ("t", "b", "passed", "")])
    current_out = tmp_path / "current.json"
    code = lane_coverage.main([str(prod), str(bayes), "--json", str(current_out),
                               "--baseline", str(baseline_out)])
    report = json.loads(current_out.read_text(encoding="utf-8"))
    assert code == 1
    assert report["baseline"]["new_real_failures"] == ["t::b"]
    assert report["baseline"]["new_unresolved_non_passes"] == []
    assert report["baseline"]["counts"]["real_failures"] == [1, 0]

    # A passing current report resolves the baseline failure.
    passing_prod = _write(tmp_path, "passing_prod", [("t", "a", "passed", ""),
                                                     ("t", "b", "passed", "")])
    passing_bayes = _write(tmp_path, "passing_bayes", [("t", "a", "passed", ""),
                                                       ("t", "b", "passed", "")])
    resolved_out = tmp_path / "resolved.json"
    failing_out = tmp_path / "failing.json"
    lane_coverage.main([str(prod), str(bayes), "--json", str(failing_out)])
    assert lane_coverage.main([str(passing_prod), str(passing_bayes),
                               "--json", str(resolved_out),
                               "--baseline", str(failing_out)]) == 0
    resolved = json.loads(resolved_out.read_text(encoding="utf-8"))
    assert resolved["baseline"]["new_real_failures"] == []
    assert resolved["baseline"]["resolved_real_failures"] == ["t::b"]


def test_node_id_counts_are_separate_from_occurrence_counts(tmp_path):
    code, report = _report(
        tmp_path,
        [("t", "a", "passed", ""), ("t", "a", "passed", "")],
        [("t", "a", "passed", "")],
    )
    assert code == 0
    assert report["prod_cases"] == 2 and report["prod_node_ids"] == 1
    assert report["union_cases"] == 1


def test_baseline_detects_an_id_absent_from_both_current_lanes(tmp_path, capsys):
    baseline_out = tmp_path / "baseline.json"
    base_prod = _write(tmp_path, "base_prod", [("t", "a", "passed", ""),
                                               ("t", "b", "passed", "")])
    base_bayes = _write(tmp_path, "base_bayes", [("t", "a", "passed", ""),
                                                 ("t", "b", "passed", "")])
    assert lane_coverage.main([str(base_prod), str(base_bayes),
                               "--json", str(baseline_out)]) == 0

    current_prod = _write(tmp_path, "current_prod", [("t", "a", "passed", "")])
    current_bayes = _write(tmp_path, "current_bayes", [("t", "a", "passed", "")])
    current_out = tmp_path / "current.json"
    code = lane_coverage.main([str(current_prod), str(current_bayes),
                               "--json", str(current_out),
                               "--baseline", str(baseline_out)])
    report = json.loads(current_out.read_text(encoding="utf-8"))
    assert code == 2
    assert report["baseline"]["missing_from_current"] == ["t::b"]
    assert "MISSING    t::b" in capsys.readouterr().out
