"""Lane coverage verdict (D-04, runbook 2.2/2.5).

Compares two JUnit XML files - the production `.venv` lane and the sanctioned `bayes-venv` lane -
and decides the release validation gate by **union coverage**:

* every collected test ID passed in at least one lane; and
* every non-pass is either a capability-class skip (an optional dependency the other lane
  provides), an explicit environment gate (`set HORNLAB_...`), or a residual the caller has
  routed to an issue with ``--routed <id>=<issue>``.

Exit codes: 0 gate met; 1 a test ID failed in both lanes (a real failure); 2 unresolved residual
non-passes (each must be routed or fixed). Stdlib only; no test is ever re-run or re-classified by
guessing: the classification is printed with the exact skip message.

Usage:
  python tools/agent/lane_coverage.py PROD.xml BAYES.xml [--routed ID=ISSUE]... [--json OUT]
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


def load_lane(path: Path) -> dict[str, tuple[str, str]]:
    tree = ET.parse(path)
    lane: dict[str, tuple[str, str]] = {}
    for case in tree.iter("testcase"):
        lane[_test_id(case)] = _classify(case)
    return lane


def verdict(prod: dict[str, tuple[str, str]], bayes: dict[str, tuple[str, str]],
            routed: dict[str, str]) -> tuple[int, dict]:
    ids = sorted(set(prod) | set(bayes))
    uncovered: list[dict] = []
    real_failures: list[dict] = []
    routed_ids: list[dict] = []
    for test_id in ids:
        prod_state = prod.get(test_id, ("absent", ""))
        bayes_state = bayes.get(test_id, ("absent", ""))
        if "passed" in (prod_state[0], bayes_state[0]):
            continue
        if "failed" in (prod_state[0], bayes_state[0]):
            real_failures.append({"id": test_id, "prod": prod_state[0],
                                  "bayes": bayes_state[0],
                                  "detail": prod_state[1] or bayes_state[1]})
            continue
        reasons = [state for state in (prod_state[0], bayes_state[0])
                   if state in ("capability_skip", "env_gate_skip")]
        if len(reasons) == 2:
            continue
        record = {"id": test_id, "prod": prod_state[0], "bayes": bayes_state[0],
                  "detail": prod_state[1] or bayes_state[1]}
        if test_id in routed:
            record["routed_to"] = routed[test_id]
            routed_ids.append(record)
        else:
            uncovered.append(record)
    report = {
        "prod_cases": len(prod), "bayes_cases": len(bayes), "union_cases": len(ids),
        "only_in_prod": len(set(prod) - set(bayes)), "only_in_bayes": len(set(bayes) - set(prod)),
        "real_failures": real_failures, "unresolved_non_passes": uncovered,
        "routed_residuals": routed_ids,
        "passed_in_at_least_one": sum(
            1 for test_id in ids
            if "passed" in (prod.get(test_id, ("absent", ""))[0],
                            bayes.get(test_id, ("absent", ""))[0])),
    }
    if real_failures:
        return 1, report
    if uncovered:
        return 2, report
    return 0, report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prod_xml", type=Path)
    parser.add_argument("bayes_xml", type=Path)
    parser.add_argument("--routed", action="append", default=[],
                        metavar="ID=ISSUE", help="accept one residual non-pass as routed")
    parser.add_argument("--json", type=Path, default=None, help="write the full report here")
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
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")

    print(f"prod cases {report['prod_cases']}  bayes cases {report['bayes_cases']}  "
          f"union {report['union_cases']}  passed in >=1 lane {report['passed_in_at_least_one']}")
    print(f"only-in-prod {report['only_in_prod']}  only-in-bayes {report['only_in_bayes']}")
    for failure in report["real_failures"]:
        print(f"FAIL BOTH  {failure['id']}  ({failure['prod']}/{failure['bayes']}) "
              f"{failure['detail']}")
    for residual in report["routed_residuals"]:
        print(f"ROUTED     {residual['id']}  -> {residual['routed_to']}  "
              f"({residual['prod']}/{residual['bayes']}) {residual['detail']}")
    for residual in report["unresolved_non_passes"]:
        print(f"RESIDUAL   {residual['id']}  ({residual['prod']}/{residual['bayes']}) "
              f"{residual['detail']}")
    if code == 0:
        print("coverage verdict: PASS (union coverage; every non-pass capability/env-gated or routed)")
    elif code == 1:
        print("coverage verdict: FAIL (test ID failed in both lanes)")
    else:
        print("coverage verdict: UNRESOLVED (residual non-passes; fix or route with --routed)")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
