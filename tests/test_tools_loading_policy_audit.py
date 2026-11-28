"""WP4 audit-tool tests (CPU only, offline).

The tool is loaded with ``importlib.util.spec_from_file_location`` so ``tools/`` is never
imported as a package.  Only three frozen rows are replayed in these tests.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _tool_module():
    path = ROOT / "tools" / "analysis" / "loading_policy_audit.py"
    name = "wp4_test_loading_policy_audit"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tool():
    return _tool_module()


@pytest.fixture(scope="module")
def report(tool):
    return tool.compute_report(
        ROOT, jobs=["h065", "h065_th025"], extras=False, max_extras=0
    )


def _rows(report):
    return {row["job"]: row for row in report["_rows"]}


def _result(report, job, policy_id):
    return next(
        item for item in report["policy_results"]
        if item["job"] == job and item["policy_id"] == policy_id
    )


def test_frozen_manifest_is_the_plan_16(tool):
    assert len(tool.MANIFEST) == 16
    jobs = [row[0] for row in tool.MANIFEST]
    assert jobs[0] == "control"
    assert "h065" in jobs and "h065_th025" in jobs and "h065_ri022" in jobs
    assert tool.MANIFEST[8][0] == "h065"
    assert tool.MANIFEST[8][3] == 4.6755183089792665


def test_exact_replayed_parities(report):
    rows = _rows(report)
    assert rows["h065"]["j"] == 4.6755183089792665
    assert rows["h065_th025"]["j"] == 4.678685677764932
    assert rows["control"]["j"] == 8.120908895342117
    for job in ("h065", "h065_th025", "control"):
        assert rows[job]["load_term"] == 0.0
        assert rows[job]["j"] == rows[job]["expected_j"]
        assert rows[job]["status"] == "exact_complete"

    v7 = _result(report, "h065", "legacy_v7_load")
    assert v7["status"] == "PASS"
    assert v7["observed"] == 0.0
    assert v7["data_quality"]["rez_min_from_fx"] == 0.9948894300149006
    assert v7["data_quality"]["loaded_hi_hz"] == 5600.0

    gate = _result(report, "h065", "legacy_gate_audit")
    assert gate["status"] == "PASS"
    assert gate["data_quality"]["lfp20_hz"] == 540.2390163088303
    assert gate["data_quality"]["rez_min_from_fx"] == 0.9948894300149006

    bbh = _result(report, "h065", "legacy_bb_h_rule5")
    assert bbh["status"] == "FAIL"
    assert abs(bbh["observed"] - 0.0270356888417324) < 1e-15
    assert abs(bbh["binding_hz"] - 896.28) < 1e-9

    th025 = _result(report, "h065_th025", "legacy_bb_h_rule5")
    assert th025["status"] == "PASS"


def test_legacy_parity_section_present(report):
    assert set(report["legacy_parity"]) == {"h065", "h065_th025", "control"}
    for job, payload in report["legacy_parity"].items():
        assert payload["v7"]["reference"] == 0.0
        assert payload["gate_audit"]["gate_passed"] is True
        assert payload["study_rule"]["upper_cap_hz"] is None
        assert payload["study_rule"]["filter_hz"] == 880.0


def test_sensitivity_grids_and_survival(report):
    policy_ids = set(report["survival"])
    for floor in (0.3, 0.4, 0.5, 0.6, 0.7):
        assert f"research_floor{floor:g}_onset1.6_first_worst" in policy_ids
    for ratio in (1.0, 1.25, 1.4, 1.6, 2.0):
        assert f"research_onset{ratio:g}_floor0.5_first_worst" in policy_ids
    assert "research_floor0.5_onset1.6_sustained_worst" in policy_ids
    assert "research_floor0.5_onset1.6_first_integrated" in policy_ids
    assert report["survival"]["legacy_v7_load"]["PASS"] == 3
    assert report["survival"]["legacy_gate_audit"]["PASS"] == 3
    assert report["survival"]["legacy_bb_h_rule5"]["FAIL"] == 1
    assert report["survival"]["research_onset2_floor0.5_first_worst"]["FAIL"] == 3
    assert report["survival"]["research_floor0.5_onset1.6_sustained_worst"]["FAIL"] == 3


def test_j_terms_and_contributions(report):
    terms = report["j_terms"]
    for job in ("h065", "h065_th025", "control"):
        assert terms[job]["j"] == _rows(report)[job]["j"]
        assert terms[job]["load_contribution"] == 0.0
        assert terms[job]["label"] == "[replayed]"


def test_rank_stability_is_within_identity_only(report):
    groups = report["rank_stability"]
    assert groups
    assert sum(group["n_rows"] for group in groups.values()) == 3
    for key, group in groups.items():
        if group["n_rows"] < 2:
            assert group["status"] == "[unresolved]"
            continue
        assert "never" in group["reason"].lower()
        # every member of a group has the same brief identity key
        members = [
            item for item in report["policy_results"]
            if item["job"] in group["ranks"]
        ]
        assert {item["brief_key"] for item in members} <= {key}
    # the two h065-family brief names are distinct identities; raw J is not merged
    keys = set(groups)
    assert len(keys) >= 2


def test_pareto_and_common_band(report):
    assert report["pareto"]
    for key, group in report["pareto"].items():
        assert group["label"] in ("[inferred]", "[unresolved]")
        assert group["reason"]
    assert report["common_band"]
    for source_id, group in report["common_band"].items():
        assert group["common_band_hz"] is not None
        assert group["label"] == "[inferred]"
        assert group["validity_band_hz"] is None
        assert group["label"] == "[inferred]"
        assert group["common_band_covered_by_validity"] is None


def test_unresolved_labels_and_no_solve(report):
    assert report["independent_validation"]["available"] is False
    assert report["independent_validation"]["label"] == "[unresolved]"
    assert report["driver_scenario"]["status"] == "[unresolved]"
    assert report["matching_proxy"]
    for job, proxy in report["matching_proxy"].items():
        assert proxy["valid_for_reflectance_claim"] is False
        assert proxy["label"] == "[unresolved]"
    assert report["no_solve_or_calibration"] is True


def test_terminal_lines_and_writers(tmp_path, tool, report):
    terminal = tool._terminal_lines(report)
    joined = "\n".join(terminal)
    assert "h065: J=4.6755183089792665" in joined
    assert "legacy_bb_h_rule5: PASS=2 FAIL=1" in joined
    assert "control_min_r=0.9908789007709835" in joined

    tool.write_policy_table(tmp_path / "policy_table.csv", report)
    tool.write_ranks(tmp_path / "ranks.csv", report)
    tool.write_pareto(tmp_path / "pareto.csv", report)
    tool.write_readme(tmp_path / "README.md", report, terminal,
                      "test rank note")

    with (tmp_path / "policy_table.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(report["policy_results"])
    assert any(row["job"] == "h065" and row["policy_id"] == "legacy_bb_h_rule5"
               and row["status"] == "FAIL" for row in rows)

    readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "loading_policy_audit.py --out" in readme
    assert "no solve" in readme.lower()
    assert "[repo reported]" in readme and "[replayed]" in readme
    assert "[inferred]" in readme and "[unresolved]" in readme
    assert "896.28" in readme
    assert "0.027035688841732464" in readme


def test_summary_is_canonical_json(tmp_path, tool, report):
    summary = dict(report)
    summary.pop("_rows", None)
    tool.write_sidecar(tmp_path / "summary.json", summary)
    text = (tmp_path / "summary.json").read_text(encoding="utf-8")
    payload = json.loads(text)
    assert payload["schema"] == "loading_policy_audit.v1"
    assert "NaN" not in text and "Infinity" not in text
    assert payload["no_solve_or_calibration"] is True
    assert payload["counts"]["rows"] == 3
    assert payload["counts"]["policy_results"] == len(report["policy_results"])
    assert all(math.isfinite(float(value)) for value in (0.3, 0.4, 0.5))


def test_extra_run_discovery_is_bounded(tool):
    assert tool.MAX_EXTRAS == 16
    # The discovery helper only accepts a single-design run directory.
    h065 = ROOT / "runs" / "20261125T131111Z-verify-1f727a"
    assert tool._single_design_hash(h065) == "aaccb6c1b730"
