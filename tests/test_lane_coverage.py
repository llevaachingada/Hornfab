"""D-04 lane union-coverage tool (Phase 2.2). Synthetic JUnit XML only; no real suite is run."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.agent import lane_coverage


def _xml(cases) -> str:
    """cases: list of (classname, name, state, message)."""
    body = []
    for classname, name, state, message in cases:
        inner = ""
        if state == "failed":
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


def test_capability_skip_in_one_lane_and_pass_in_the_other_is_covered(tmp_path, capsys):
    prod = _write(tmp_path, "prod", [
        ("t", "a", "passed", ""),
        ("t", "b", "skipped", "gpytorch not installed"),
    ])
    bayes = _write(tmp_path, "bayes", [("t", "a", "passed", ""), ("t", "b", "passed", "")])
    assert lane_coverage.main([str(prod), str(bayes)]) == 0
    assert "PASS (union coverage" in capsys.readouterr().out


def test_failure_in_one_lane_is_covered_by_a_pass_in_the_other(tmp_path):
    prod = _write(tmp_path, "prod", [("t", "a", "failed", "boom")])
    bayes = _write(tmp_path, "bayes", [("t", "a", "passed", "")])
    assert lane_coverage.main([str(prod), str(bayes)]) == 0


def test_failure_in_both_lanes_fails_the_gate(tmp_path, capsys):
    prod = _write(tmp_path, "prod", [("t", "a", "failed", "boom")])
    bayes = _write(tmp_path, "bayes", [("t", "a", "error", "boom")])
    assert lane_coverage.main([str(prod), str(bayes)]) == 1
    assert "FAIL BOTH  t::a" in capsys.readouterr().out


def test_capability_skip_in_both_lanes_is_accepted(tmp_path):
    prod = _write(tmp_path, "prod", [("t", "a", "skipped", "could not import 'botorch'")])
    bayes = _write(tmp_path, "bayes", [("t", "a", "skipped", "could not import 'botorch'")])
    assert lane_coverage.main([str(prod), str(bayes)]) == 0


def test_explicit_env_gate_skip_is_accepted(tmp_path):
    message = "real Boundary Lab workflow gated off (set HORNLAB_BL_REAL_TESTS=1)"
    prod = _write(tmp_path, "prod", [("t", "a", "skipped", message)])
    bayes = _write(tmp_path, "bayes", [("t", "a", "skipped", message)])
    assert lane_coverage.main([str(prod), str(bayes)]) == 0


def test_residual_skip_in_both_lanes_is_unresolved_then_routable(tmp_path, capsys):
    message = "horn mesh not on disk: C:/old/worktree/system_runs/x/mesh.msh"
    prod = _write(tmp_path, "prod", [("t", "a", "skipped", message)])
    bayes = _write(tmp_path, "bayes", [("t", "a", "skipped", message)])
    assert lane_coverage.main([str(prod), str(bayes)]) == 2
    assert "RESIDUAL   t::a" in capsys.readouterr().out
    assert lane_coverage.main([str(prod), str(bayes),
                               "--routed", "t::a=ISSUES-WP7a"]) == 0


def test_test_only_in_one_lane_counts_only_when_it_passed(tmp_path):
    prod = _write(tmp_path, "prod", [("t", "a", "passed", "")])
    bayes = _write(tmp_path, "bayes", [])
    assert lane_coverage.main([str(prod), str(bayes)]) == 0
    prod = _write(tmp_path, "prod", [("t", "b", "skipped", "gpytorch not installed")])
    assert lane_coverage.main([str(prod), str(bayes)]) == 2


def test_report_json_records_counts_and_routes(tmp_path):
    message = "horn mesh not on disk: C:/old/x.msh"
    prod = _write(tmp_path, "prod", [("t", "a", "passed", ""),
                                     ("t", "b", "skipped", message)])
    bayes = _write(tmp_path, "bayes", [("t", "a", "skipped", "gpytorch not installed"),
                                       ("t", "b", "skipped", message)])
    out = tmp_path / "report.json"
    code = lane_coverage.main([str(prod), str(bayes), "--routed", "t::b=ISSUES-WP7a",
                               "--json", str(out)])
    report = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0
    assert report["union_cases"] == 2
    assert report["only_in_prod"] == 0 and report["only_in_bayes"] == 0
    assert report["passed_in_at_least_one"] == 1
    assert report["routed_residuals"][0]["id"] == "t::b"
    assert report["routed_residuals"][0]["routed_to"] == "ISSUES-WP7a"
    assert report["exit"] == 0


def test_routed_argument_requires_an_issue_id(tmp_path):
    prod = _write(tmp_path, "prod", [("t", "a", "passed", "")])
    bayes = _write(tmp_path, "bayes", [("t", "a", "passed", "")])
    with pytest.raises(SystemExit):
        lane_coverage.main([str(prod), str(bayes), "--routed", "t::a"])
