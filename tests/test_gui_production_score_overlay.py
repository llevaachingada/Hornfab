"""The production-score overlay for reference runs (owner direction 2026-12-01 section 3).

A reference run carries a regenerated ``score.json``; the GUI must present that J (and keep the
stored solve-time value visible) without rewriting ``search.ndjson``.
"""
from __future__ import annotations

import json
from pathlib import Path

from hornlab_search.gui.data import production_score, run_summary

ROW = {
    "design_hash": "abc123def456",
    "ok": True,
    "family": "ath_reference",
    "mode": "reference",
    "objective": 4.8227,
    "created_utc": "2026-12-01T00:00:00Z",
    "terms": {"total": 4.8227, "load": 1.3},
}


def _make_run(tmp_path: Path, *, with_score: bool) -> Path:
    run = tmp_path / "REF_case"
    run.mkdir()
    (run / "search.ndjson").write_text(json.dumps(ROW) + "\n", encoding="utf-8")
    (run / "run.json").write_text(json.dumps({"name": "ref", "mode": "reference"}),
                                  encoding="utf-8")
    if with_score:
        (run / "score.json").write_text(json.dumps({
            "J": 5.4109,
            "status": "exact_complete",
            "objective": {"metric_source": "regenerated"},
            "terms": {"total": 5.4109, "load": 1.3},
            "metadata": {"identity": "ATH_DERIVED test", "provenance": "ATH_DERIVED",
                         "mounting": {"kind": "enclosure"}, "throat_diameter_mm": 25.4},
        }), encoding="utf-8")
    return run


def test_stored_value_without_score_json(tmp_path: Path) -> None:
    run = _make_run(tmp_path, with_score=False)
    assert production_score(run) is None
    out = run_summary(run)
    assert out["best_j"] == 4.8227
    assert "production_score" not in out


def test_production_overlay_keeps_history(tmp_path: Path) -> None:
    run = _make_run(tmp_path, with_score=True)
    out = run_summary(run)
    assert out["best_j"] == 5.4109
    assert out["stored_best_j"] == 4.8227
    assert out["score_source"] == "production_regenerated"
    assert out["production_score"]["mounting"]["kind"] == "enclosure"
    assert out["production_score"]["terms"]["total"] == 5.4109
    # the historical row on disk is untouched
    assert json.loads((run / "search.ndjson").read_text(encoding="utf-8"))["objective"] == 4.8227
