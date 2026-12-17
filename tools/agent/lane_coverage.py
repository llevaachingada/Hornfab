"""Lane coverage verdict (D-04, runbook 2.2/2.5).

Compares two JUnit XML files - the production `.venv` lane and the sanctioned `bayes-venv` lane -
and decides the release validation gate from **actual passes**, never from a pair of exclusions:

* every collected test ID must have a real ``passed`` result in at least one lane, or be
  explicitly routed to an issue with ``--routed <id>=<issue>``;
* a ``failure``/``error`` in either lane fails the gate even when the other lane passed,
  unless that exact ID is explicitly routed (a pass in one lane does not erase a real failure);
* a capability skip or an explicit environment gate in **both** lanes is not coverage - the
  appropriate lane must actually run and pass the test. Such exclusions are reported
  separately and never count as green;
* missing and skipped (including duplicate, conflicting) test IDs are never covered;
* duplicate node IDs in one or both XML files are reported with every occurrence instead of the
  last one silently overwriting the first.

Exit codes: 0 gate met (every ID passed in at least one lane or was explicitly routed); 1 an
unrouted failure/error (a real failure); 2 unresolved non-passes (missing/skip/double-skip) or a
duplicate ID that cannot be trusted. Stdlib only; no test is ever re-run or re-classified by
guessing: the classification is printed with the exact skip/failure message.

Usage:
  python tools/agent/lane_coverage.py PROD.xml BAYES.xml [--routed ID=ISSUE]... [--json OUT]
  python tools/agent/lane_coverage.py PROD.xml BAYES.xml --baseline previous_report.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# A skip whose reason says a capability is absent. These are exactly the reasons the sanctioned
# bayes-venv lane exists to cover, and they never hide a failed assertion (only <skipped> entries
# are classified; a <failure>/<error> is always a failure).
CAPABILITY_PATTERNS = (
    re.compile(r"not installed", re.I),
    re.compile(r"No module named", re.I),
    re.compile(r"could not import", re.I),
    re.compile(r"optional BoTorch engine", re.I),
    re.compile(r"required capability", re.I),
    re.compile(r"not available", re.I),
)
# Explicit "this category is switched off" gates. Deliberate, documented, visible in every lane.
ENV_GATE_PATTERNS = (
    re.compile(r"gated off \(set HORNLAB_", re.I),
    re.compile(r"requires HORNLAB_", re.I),
)

#: A lane's entries for one test ID are a list; duplicates are never collapsed.
Lane = dict[str, list[tuple[str, str]]]


def _test_id(case: ET.Element) -> str:
    classname = case.get("classname") or ""
    name = case.get("name") or ""
    return f"{classname}::{name}" if classname else name


def _classify(case: ET.Element) -> tuple[str, str]:
    """Return ``(state, detail)`` for one testcase element."""
    for tag in ("failure", "error"):
        element = case.find(tag)
        if element is not None:
            return "failed", (element.get("message") or "").strip()[:300]
    element = case.find("skipped")
    if element is not None:
        message = (element.get("message") or "").strip()
        if any(pattern.search(message) for pattern in CAPABILITY_PATTERNS):
            return "capability_skip", message[:300]
        if any(pattern.search(message) for pattern in ENV_GATE_PATTERNS):
            return "env_gate_skip", message[:300]
        return "residual_skip", message[:300]
    return "passed", ""


def load_lane(path: Path) -> Lane:
    """Every testcase occurrence, grouped by ID. Duplicate IDs keep every entry."""
    tree = ET.parse(path)
    lane: Lane = {}
    for case in tree.iter("testcase"):
        lane.setdefault(_test_id(case), []).append(_classify(case))
    return lane


def _entry_detail(entries: list[tuple[str, str]]) -> str:
    for state, detail in entries:
        if state == "failed" and detail:
            return detail
    for state, detail in entries:
        if detail:
            return detail
    return ""


def _lane_state(entries: list[tuple[str, str]]) -> tuple[str, str]:
    """Collapse all occurrences of one ID in one lane conservatively.

    A failure/error always wins over a pass (a suite cannot both prove and disprove the ID).
    A pass wins over skips when no failure exists. Among skips, the least-acceptable class wins
    so a mixture cannot hide a residual problem.
    """
    states = [state for state, _ in entries]
    if not states:
        return "absent", ""
    if "failed" in states:
        return "failed", _entry_detail(entries)
    if "passed" in states:
        return "passed", ""
    if "residual_skip" in states:
        return "residual_skip", _entry_detail(entries)
    if "env_gate_skip" in states:
        return "env_gate_skip", _entry_detail(entries)
    return "capability_skip", _entry_detail(entries)


def _duplicate_record(test_id: str, prod_entries, bayes_entries) -> dict:
    return {
        "id": test_id,
        "prod_occurrences": len(prod_entries),
        "bayes_occurrences": len(bayes_entries),
        "prod_states": [state for state, _ in prod_entries],
        "bayes_states": [state for state, _ in bayes_entries],
    }


def verdict(prod: Lane, bayes: Lane, routed: dict[str, str]) -> tuple[int, dict]:
    ids = sorted(set(prod) | set(bayes))
    uncovered: list[dict] = []
    real_failures: list[dict] = []
    routed_failures: list[dict] = []
    routed_ids: list[dict] = []
    expected_capability: list[dict] = []
    expected_env: list[dict] = []
    duplicates: list[dict] = []
    passed_ids: list[str] = []

    for test_id in ids:
        prod_entries = prod.get(test_id, [])
        bayes_entries = bayes.get(test_id, [])
        prod_state, prod_detail = _lane_state(prod_entries)
        bayes_state, bayes_detail = _lane_state(bayes_entries)
        if len(prod_entries) > 1 or len(bayes_entries) > 1:
            duplicates.append(_duplicate_record(test_id, prod_entries, bayes_entries))

        record = {
            "id": test_id,
            "prod": prod_state,
            "bayes": bayes_state,
            "detail": prod_detail or bayes_detail,
        }
        if prod_state == "passed" or bayes_state == "passed":
            passed_ids.append(test_id)
        if prod_state == "failed" or bayes_state == "failed":
            record["classification"] = "failure"
            if test_id in routed:
                record["routed_to"] = routed[test_id]
                routed_failures.append(record)
            else:
                real_failures.append(record)
            continue
        if prod_state == "passed" or bayes_state == "passed":
            continue

        # No actual pass in either lane. Missing, skipped and double-skip are all non-coverage.
        if prod_state == "capability_skip" and bayes_state == "capability_skip":
            record["classification"] = "capability_skip_both"
            expected_capability.append(record)
        elif prod_state == "env_gate_skip" and bayes_state == "env_gate_skip":
            record["classification"] = "env_gate_skip_both"
            expected_env.append(record)
        elif prod_state == "absent" and bayes_state == "absent":
            record["classification"] = "absent_both"
        else:
            record["classification"] = "skip_or_absent"

        if test_id in routed:
            record["routed_to"] = routed[test_id]
            routed_ids.append(record)
        else:
            uncovered.append(record)

    report = {
        "prod_cases": sum(len(entries) for entries in prod.values()),
        "bayes_cases": sum(len(entries) for entries in bayes.values()),
        "prod_node_ids": len(prod),
        "bayes_node_ids": len(bayes),
        "union_cases": len(ids),
        "only_in_prod": len(set(prod) - set(bayes)),
        "only_in_bayes": len(set(bayes) - set(prod)),
        "real_failures": real_failures,
        "routed_failures": routed_failures,
        "unresolved_non_passes": uncovered,
        "routed_residuals": routed_ids,
        "expected_capability_exclusions": expected_capability,
        "expected_env_exclusions": expected_env,
        "duplicates": duplicates,
        "passed_in_at_least_one": len(passed_ids),
        "passed_ids": passed_ids,
        "union_ids": ids,
    }
    # Exit 1 is reserved for an untrusted failure. A routed real failure is reported but does
    # not claim coverage: it is an explicit exception, not a green pass.
    if real_failures:
        return 1, report
    if uncovered:
        return 2, report
    return 0, report


def _baseline_compare(report: dict, path: Path) -> dict:
    """Compare ID sets against a previous ``--json`` report (read-only, additive)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: baseline must be a JSON object")

    def ids_for(key: str) -> set[str]:
        out: set[str] = set()
        for item in data.get(key) or []:
            if isinstance(item, dict) and item.get("id"):
                out.add(str(item["id"]))
            elif isinstance(item, str):
                out.add(item)
        return out

    current_failures = {item["id"] for item in report["real_failures"]}
    current_unresolved = {item["id"] for item in report["unresolved_non_passes"]}
    current_duplicates = {item["id"] for item in report["duplicates"]}
    current_ids = set(report.get("union_ids") or [])
    baseline_ids = set(data.get("union_ids") or [])
    if not baseline_ids:
        for key in ("passed_ids", "real_failures", "routed_failures",
                    "unresolved_non_passes", "routed_residuals"):
            baseline_ids |= ids_for(key)
    return {
        "path": str(path),
        "new_real_failures": sorted(current_failures - ids_for("real_failures")),
        "resolved_real_failures": sorted(ids_for("real_failures") - current_failures),
        "new_unresolved_non_passes": sorted(current_unresolved - ids_for("unresolved_non_passes")),
        "resolved_unresolved_non_passes": sorted(
            ids_for("unresolved_non_passes") - current_unresolved),
        "new_duplicate_ids": sorted(current_duplicates - ids_for("duplicates")),
        # A test ID that the baseline collected but the current XMLs no longer collect is
        # missing, not covered. This is how an absent-from-both regression is caught.
        "missing_from_current": sorted(baseline_ids - current_ids),
        "counts": {
            "prod_cases": [report["prod_cases"], data.get("prod_cases")],
            "bayes_cases": [report["bayes_cases"], data.get("bayes_cases")],
            "union_cases": [report["union_cases"], data.get("union_cases")],
            "passed_in_at_least_one": [
                report["passed_in_at_least_one"], data.get("passed_in_at_least_one")],
            "real_failures": [len(report["real_failures"]), len(data.get("real_failures") or [])],
            "unresolved_non_passes": [
                len(report["unresolved_non_passes"]), len(data.get("unresolved_non_passes") or [])],
            "duplicates": [len(report["duplicates"]), len(data.get("duplicates") or [])],
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prod_xml", type=Path)
    parser.add_argument("bayes_xml", type=Path)
    parser.add_argument("--routed", action="append", default=[],
                        metavar="ID=ISSUE", help="accept one non-pass/failure as routed")
    parser.add_argument("--json", type=Path, default=None, help="write the full report here")
    parser.add_argument("--baseline", type=Path, default=None,
                        help="compare against a previous --json report (read-only)")
    args = parser.parse_args(argv)

    routed: dict[str, str] = {}
    for item in args.routed:
        test_id, _, issue = item.partition("=")
        if not test_id or not issue:
            parser.error(f"--routed needs ID=ISSUE, got {item!r}")
        routed[test_id.strip()] = issue.strip()

    prod = load_lane(args.prod_xml)
    bayes = load_lane(args.bayes_xml)
    code, report = verdict(prod, bayes, routed)
    report["prod_xml"] = str(args.prod_xml)
    report["bayes_xml"] = str(args.bayes_xml)
    report["exit"] = code
    if args.baseline is not None:
        try:
            report["baseline"] = _baseline_compare(report, args.baseline)
        except (OSError, ValueError) as exc:
            print(f"baseline comparison failed: {exc}")
            report["baseline"] = {"path": str(args.baseline), "error": str(exc)}
        missing = report["baseline"].get("missing_from_current") or []
        if missing and code != 1:
            code = 2
            report["exit"] = code

    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")

    print(f"prod cases {report['prod_cases']} ({report['prod_node_ids']} node IDs)  "
          f"bayes cases {report['bayes_cases']} ({report['bayes_node_ids']} node IDs)  "
          f"union {report['union_cases']}  passed in >=1 lane {report['passed_in_at_least_one']}")
    print(f"only-in-prod {report['only_in_prod']}  only-in-bayes {report['only_in_bayes']}")
    for failure in report["real_failures"]:
        print(f"FAIL       {failure['id']}  ({failure['prod']}/{failure['bayes']}) "
              f"{failure['detail']}")
    for failure in report["routed_failures"]:
        print(f"ROUTED FAIL {failure['id']}  -> {failure['routed_to']}  "
              f"({failure['prod']}/{failure['bayes']}) {failure['detail']}")
    for exclusion in report["expected_capability_exclusions"]:
        print(f"EXCLUDED   {exclusion['id']}  (capability skip in both lanes) "
              f"{exclusion['detail']}")
    for exclusion in report["expected_env_exclusions"]:
        print(f"EXCLUDED   {exclusion['id']}  (environment gate in both lanes) "
              f"{exclusion['detail']}")
    for residual in report["routed_residuals"]:
        print(f"ROUTED     {residual['id']}  -> {residual['routed_to']}  "
              f"({residual['prod']}/{residual['bayes']}) {residual['detail']}")
    for residual in report["unresolved_non_passes"]:
        print(f"RESIDUAL   {residual['id']}  ({residual['prod']}/{residual['bayes']}) "
              f"{residual['detail']}")
    for duplicate in report["duplicates"]:
        print(f"DUPLICATE  {duplicate['id']}  prod {duplicate['prod_occurrences']} "
              f"{duplicate['prod_states']}  bayes {duplicate['bayes_occurrences']} "
              f"{duplicate['bayes_states']}")
    baseline = report.get("baseline") or {}
    if baseline:
        print(f"baseline {baseline.get('path')}: "
              f"new failures {len(baseline.get('new_real_failures', []))}, "
              f"new unresolved {len(baseline.get('new_unresolved_non_passes', []))}, "
              f"new duplicates {len(baseline.get('new_duplicate_ids', []))}, "
              f"missing {len(baseline.get('missing_from_current', []))}")
        if baseline.get("missing_from_current"):
            print("MISSING    " + ", ".join(baseline["missing_from_current"]))
    if code == 0:
        print("coverage verdict: PASS (every union test ID actually passed in a lane, "
              "or was explicitly routed; exclusions are not coverage)")
    elif code == 1:
        print("coverage verdict: FAIL (unrouted failure/error; a pass in the other lane "
              "does not erase it)")
    else:
        print("coverage verdict: UNRESOLVED (missing/skip/double-skip is not coverage; "
              "fix or route with --routed)")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
