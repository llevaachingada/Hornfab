"""HTTP surface for the CPU-only component assembly preview (2026-12-16 amendment).

No solver, mesher or job is reachable: the current on-disk registry has no independent complex
cabinet field for 10in_28L, so the endpoint must return the typed refusal plus the labelled
piston fallback while verified installed replay stays available.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from hornlab_search.gui.data_installed_library import encode_ref

REPO = Path(__file__).resolve().parents[2]
CASE = (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
        / "40a696512195__10in_28L__spacing220_p80" / "case")


def _ref() -> str:
    return encode_ref(REPO, CASE)


def _app():
    from hornlab_search.gui.server import App

    return App(REPO, runs=REPO / "runs")


def test_inventory_endpoint_reports_horn_and_missing_independent_cabinet():
    app = _app()
    inv = app.get("/api/hw/component-inventory", {"ref": [_ref()]})
    assert inv["ok"] is False
    assert inv["solver_called"] is False
    assert inv["horn"]["available"] is True
    assert inv["cabinet"]["usable_for_coherent_sum"] is False
    assert inv["cabinet"]["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert inv["piston_fallback"]["fidelity"] == "SCREEN_MAGNITUDE"
    assert inv["piston_fallback"]["usable_for_coherent_sum"] is False
    json.dumps(inv, allow_nan=False)


def test_inventory_accepts_design_hash_without_a_case_ref():
    app = _app()
    inv = app.get("/api/hw/component-inventory", {"design_hash": ["40a696512195"]})
    assert inv["horn"]["available"] is True
    assert inv["cabinet"]["usable_for_coherent_sum"] is False


def test_preview_refuses_without_cabinet_field_and_never_calls_solver(monkeypatch):
    from hornlab_search.system import installed_session, speaker_solve

    def _boom(*args, **kwargs):  # pragma: no cover - must not be reached
        raise AssertionError("preview must not call a solver or installed session")

    monkeypatch.setattr(speaker_solve, "solve_installed", _boom)
    monkeypatch.setattr(installed_session, "run_installed_session", _boom)
    app = _app()
    out = app.post("/api/hw/assembly-preview", {
        "ref": _ref(), "detail": "preview",
        "point": {"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer",
                  "delay_ms": 0.0, "horn_gain_db": 0.0, "woofer_polarity": 1,
                  "woofer_peq": []},
    })
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert out["refusal"]["remedy"]
    assert out["solver_called"] is False
    assert out["installed_replay_available"] is True
    assert out["piston_fallback"]["usable_for_coherent_sum"] is False
    json.dumps(out, allow_nan=False)


def test_preview_refuses_stale_expected_identity():
    app = _app()
    out = app.post("/api/hw/assembly-preview", {
        "ref": _ref(), "expected": {"fields_sha256": "0" * 64}, "detail": "preview",
    })
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_STALE"


def test_cli_component_inventory_and_preview_refusal(capsys):
    from hornlab_search.system import cli

    assert cli.main(["component-inventory", "--design", "40a696512195"]) == 0
    inv = json.loads(capsys.readouterr().out)
    assert inv["horn"]["available"] is True
    assert inv["cabinet"]["usable_for_coherent_sum"] is False

    assert cli.main(["assembly-preview", "--case-dir", str(CASE)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert out["solver_called"] is False
