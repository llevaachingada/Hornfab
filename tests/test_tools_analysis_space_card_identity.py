"""Evidence runs are keyed on the recorded brief/objective identity, not the config name alone.

Two runs can share a config name and be scored under different briefs.  The old tools inferred
the run's "brief" from ``run.json``'s ``config_name`` and attached a ``--run``'s walls/links
evidence to any card, so a run under another brief could stand in for the card's config.  The
identity is now ``(config_name, brief.name, objective_version)``; a known mismatch refuses the
evidence for that card.
"""
from __future__ import annotations

import types
from pathlib import Path

import pytest

from test_tools_analysis_common import BASE_CONFIG, load_tool, make_row, write_run

links = load_tool("links")


def _config(brief_name: str) -> dict:
    cfg = dict(BASE_CONFIG)
    cfg["brief"] = {"name": brief_name,
                    "driver": {"exit_radius_mm": 12.7, "exit_angle_deg": 15.0},
                    "envelope": {"max_mouth_w_mm": 500.0, "max_mouth_h_mm": 500.0}}
    return cfg


def _rows() -> list[dict]:
    return [make_row(i, 100.0 - i, params={"a_deg": 10.0 + i, "n": 2.0 + 0.1 * i})
            for i in range(20)]


def _cfg_ns(brief_name: str):
    return types.SimpleNamespace(name=BASE_CONFIG["name"], family="OSSE", generator=False,
                                 brief={"name": brief_name}, objective_version=4)


@pytest.fixture()
def brief_runs(tmp_path: Path):
    a = write_run(_rows(), tmp_path, "run_same_a", config=_config("brief_a"))
    b = write_run(_rows(), tmp_path, "run_same_b", config=_config("brief_b"))
    return a, b


def test_run_identity_carries_the_brief_not_the_config_name(brief_runs):
    a, b = brief_runs
    id_a = links.analyse_run(a)["identity"]
    id_b = links.analyse_run(b)["identity"]
    assert id_a == {"config_name": BASE_CONFIG["name"], "brief": "brief_a",
                    "objective_version": 4}
    assert id_b == {"config_name": BASE_CONFIG["name"], "brief": "brief_b",
                    "objective_version": 4}
    # same config name, different briefs: NOT the same task
    assert id_a != id_b


def test_space_card_refuses_evidence_from_another_brief(brief_runs):
    from tools.analysis import space_card as SC

    a, b = brief_runs
    assert SC._evidence_mismatch(a, _cfg_ns("brief_a")) is None
    mismatch = SC._evidence_mismatch(b, _cfg_ns("brief_a"))
    assert mismatch is not None and "brief" in mismatch


def test_card_for_skips_a_run_under_another_brief(brief_runs, monkeypatch):
    from tools.analysis import space_card as SC
    from hornlab_search.geometry import sensitivity as S

    a, b = brief_runs
    cfg = _cfg_ns("brief_a")
    geo = {"keys": ["a_deg"], "knobs": {}, "links": [], "legal_points": 1, "n_points": 1,
           "effective_dimension": 1, "feasible_from_seed": {}}
    monkeypatch.setattr("hornlab_search.config.load_config", lambda p: cfg)
    monkeypatch.setattr("hornlab_search.design.space.DesignSpace.from_config",
                        classmethod(lambda cls, c: types.SimpleNamespace(keys=lambda: ["a_deg"])))
    monkeypatch.setattr(S, "analyze_space", lambda space, c, n_points: geo)
    monkeypatch.setattr(S, "box_feasibility", lambda space, c, n: {"per_knob": {}, "counts": {},
                                                                   "ok_frac": 1.0})
    monkeypatch.setattr(S, "sigma_refusal_curve", lambda space, c, n: {})
    monkeypatch.setattr(S, "margin_model", lambda space, c, n: {"available": False})

    matching = SC.card_for(Path("synthetic.yaml"), run=a, points=2, box_n=2, sigma_n=2)
    assert "note" not in matching["data"]
    assert set(matching["data"]) >= {"walls", "links"}

    other = SC.card_for(Path("synthetic.yaml"), run=b, points=2, box_n=2, sigma_n=2)
    assert "note" in other["data"]
    assert "brief_b" in other["data"]["note"] and "brief_a" in other["data"]["note"]
