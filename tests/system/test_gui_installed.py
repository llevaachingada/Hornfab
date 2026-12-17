"""Read-only GUI surface for one installed session: selection, validation, comparison."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from hornlab_search.gui import data_installed as INS

REPO = Path(__file__).resolve().parents[2]
RUN = "campaign_home_2026-12-11_epw8"
DESIGN = "7432736f593c"
CONTROL = REPO / "system_runs" / RUN / "cases" / f"{DESIGN}__12in"


def _q(**kw):
    return {k: [str(v)] for k, v in kw.items()}


def test_selection_resolves_the_stored_control_without_building_or_solving():
    before = {p.name: p.stat().st_mtime_ns for p in CONTROL.iterdir() if p.is_file()}
    out = INS.installed_selection(REPO, _q(case=str(CONTROL)))
    assert out["ok"] is True
    sel = out["selection"]
    assert sel["design_hash"] == DESIGN and sel["box"] == "12in" and sel["model"] == "full"
    assert out["claim"].startswith("CONDITIONAL_INSTALLED_COMPARISON")
    assert out["next"].startswith("one installed solve")
    # Read-only: the stored control's bytes and mtimes are untouched.
    after = {p.name: p.stat().st_mtime_ns for p in CONTROL.iterdir() if p.is_file()}
    assert after == before


def test_selection_requires_a_case_or_a_run_and_design():
    with pytest.raises(INS.ArgError, match="case=.*run=.*design="):
        INS.installed_selection(REPO, _q(run=RUN))
    with pytest.raises(INS.ArgError, match="case=.*run=.*design="):
        INS.installed_selection(REPO, _q())


def test_selection_returns_a_typed_refusal_for_an_unknown_design():
    out = INS.installed_selection(REPO, _q(run=RUN, design="000000000000"))
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_DESIGN"
    assert out["refusal"]["remedy"]


def test_selection_returns_a_typed_refusal_for_a_missing_case_path():
    out = INS.installed_selection(REPO, _q(case="system_runs/nope/cases/none"))
    assert out["ok"] is False and out["refusal"]["code"] == "REFUSED_DESIGN"


def test_selection_rejects_a_non_numeric_pose():
    with pytest.raises(INS.ArgError, match="dz must be a number"):
        INS.installed_selection(REPO, _q(case=str(CONTROL), dz="up"))


def test_case_rejects_a_pre_manifest_historical_record_as_a_cache_hit():
    out = INS.installed_case(REPO, _q(dir=str(CONTROL)))
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_STORAGE"
    assert "historical import" in out["refusal"]["message"]


def test_case_rejects_a_tampered_manifest(tmp_path):
    case = tmp_path / "case"
    case.mkdir()
    record = json.loads((CONTROL / "case.json").read_text(encoding="utf-8"))
    record = dict(record, physical_inputs={"schema": "not-ours"}, physical_identity="0" * 64)
    (case / "case.json").write_text(json.dumps(record), encoding="utf-8")
    out = INS.installed_case(REPO, _q(dir=str(case)))
    assert out["ok"] is False and out["refusal"]["code"] == "REFUSED_STORAGE"


def test_case_requires_a_directory():
    with pytest.raises(INS.ArgError, match="dir is required"):
        INS.installed_case(REPO, _q())
