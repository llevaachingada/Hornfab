"""HTTP/CLI surface for the CPU-only component assembly preview (2026-12-16 closeout).

The 10in_28L matching-source cabinet artifact is registered in this checkout, so the real
X04 p80 occurrence and an edited draft preview succeed as approximate research results while
the 12in box stays on the typed refusal path.  No solver, mesher or job is reachable.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from hornlab_search.gui.data_installed_library import encode_ref

REPO = Path(__file__).resolve().parents[2]
CASE = (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
        / "40a696512195__10in_28L__spacing220_p80" / "case")
CASE_12IN = (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
             / "359540d37d77__12in__nominal" / "case")
POINT = {"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer", "delay_ms": 0.0,
         "horn_gain_db": 0.0, "woofer_polarity": 1, "woofer_peq": []}


def _ref(case: Path = CASE) -> str:
    return encode_ref(REPO, case)


def _app(runs: Path | None = None):
    from hornlab_search.gui.server import App

    return App(REPO, runs=(runs or REPO / "runs"))


def _draft(projection: float = 80.0, ref: str | None = None) -> dict:
    return {"clone_ref": ref or _ref(), "box": "10in_28L", "model": "full", "grid": "full",
            "placement": {"kind": "spacing", "spacing_mm": 220.0,
                          "projection_mm": float(projection)}}


def test_inventory_reports_verified_matching_cabinet_for_10in_28l():
    app = _app()
    inv = app.get("/api/hw/component-inventory", {"ref": [_ref()]})
    assert inv["ok"] is True
    assert inv["solver_called"] is False
    assert inv["horn"]["available"] is True
    assert inv["cabinet"]["usable_for_coherent_sum"] is True
    assert inv["cabinet"]["verification"] == "field_verified"
    json.dumps(inv, allow_nan=False)


def test_inventory_reports_typed_missing_cabinet_for_unsupported_box():
    app = _app()
    inv = app.get("/api/hw/component-inventory", {"ref": [_ref(CASE_12IN)]})
    assert inv["ok"] is False
    assert inv["solver_called"] is False
    assert inv["horn"]["available"] is True
    assert inv["cabinet"]["usable_for_coherent_sum"] is False
    assert inv["cabinet"]["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert inv["piston_fallback"]["fidelity"] == "SCREEN_MAGNITUDE"
    assert inv["piston_fallback"]["usable_for_coherent_sum"] is False
    json.dumps(inv, allow_nan=False)


def test_inventory_box_filter_does_not_borrow_another_box_artifact():
    app = _app()
    inv = app.get("/api/hw/component-inventory", {"design_hash": ["40a696512195"], "box": ["12in"]})
    assert inv["cabinet"]["usable_for_coherent_sum"] is False


def test_inventory_conflicting_ref_and_design_is_refused():
    app = _app()
    out = app.get("/api/hw/component-inventory", {"ref": [_ref()],
                                                  "design_hash": ["570524569ede"]})
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_CONFLICTING_IDENTITY"


def test_positive_ref_preview_never_calls_solver(monkeypatch):
    from hornlab_search.system import installed_session, speaker_solve

    def _boom(*args, **kwargs):  # pragma: no cover - must not be reached
        raise AssertionError("preview must not call a solver or installed session")

    monkeypatch.setattr(speaker_solve, "solve_installed", _boom)
    monkeypatch.setattr(installed_session, "run_installed_session", _boom)
    app = _app()
    out = app.post("/api/hw/assembly-preview", {"ref": _ref(), "detail": "preview", "point": POINT})
    assert out["ok"] is True
    assert out["solver_called"] is False
    assert out["installed_pass_badge"] is False
    assert out["fidelity"] == "SCREEN_COMPLEX_APPROX"
    assert out["series"]["freqs_hz"]
    assert out["vertical"]["angles_deg"]
    assert out["metrics"] is None                       # native frequency support is interpolated
    assert out["frequency"]["native_support_qualified"] is False
    assert out["gate"]["verdict"] == "NOT_APPLICABLE"
    assert out["tolerance"]["status"] == "not_evaluated"
    json.dumps(out, allow_nan=False)


def test_positive_draft_placement_change_stale_and_fit_refusal():
    app = _app()
    out80 = app.post("/api/hw/assembly-preview", {
        "draft": _draft(80.0), "point": POINT, "detail": "preview", "revision": 3})
    assert out80["ok"] is True
    assert out80["draft_digest"] and out80["scene_digest"]
    assert out80["selection"]["clearance_status"] == "PASS"
    assert out80["selection"]["pose_offset_mm"] == pytest.approx([0.0, -101.9185, 80.0], abs=1e-4)
    assert out80["series"]["freqs_hz"]
    assert out80["revision"] == 3
    out120 = app.post("/api/hw/assembly-preview", {
        "draft": _draft(120.0), "point": POINT, "detail": "preview"})
    assert out120["ok"] is True
    assert out120["draft_digest"] != out80["draft_digest"]
    assert out120["scene_digest"] != out80["scene_digest"]
    assert out120["selection"]["pose_offset_mm"] == pytest.approx([0.0, -101.9185, 120.0], abs=1e-4)
    stale = app.post("/api/hw/assembly-preview", {
        "draft": _draft(80.0), "point": POINT, "expected": {"scene_digest": "0" * 32}})
    assert stale["ok"] is False and stale["refusal"]["code"] == "REFUSED_STALE"
    # Approximate fit must not rank on interpolated/unqualified native frequency support.
    fit = app.post("/api/hw/assembly-fit", {"draft": _draft(80.0), "point": POINT, "budget": 20})
    assert fit["ok"] is False
    assert fit["refusal"]["code"] == "REFUSED_NATIVE_SUPPORT"
    assert fit["solver_called"] is False
    json.dumps(fit, allow_nan=False)


def test_draft_preview_refuses_when_the_recorded_horn_mesh_is_missing(monkeypatch):
    """A lost horn mesh is a refusal; the run's quarter mesh would shift the horn by 156 mm."""
    from hornlab_search.system import component_assembly as CA

    real = CA._read_json_optional

    def moved(path):
        record = real(path)
        if isinstance(record, dict) and isinstance(record.get("pose"), dict):
            record = {**record, "pose": {**record["pose"],
                                         "horn_mesh_path": "system_runs/gone/horn_full.msh"}}
        return record

    monkeypatch.setattr(CA, "_read_json_optional", moved)
    out = CA.preview_for_draft(REPO, {**_draft(80.0), "clone_ref": str(CASE)})
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_SOURCE_DATA"
    assert "missing" in out["refusal"]["message"]


def test_preview_refusal_without_cabinet_and_stale_case_identity(monkeypatch):
    from hornlab_search.system import installed_session, speaker_solve

    def _boom(*args, **kwargs):  # pragma: no cover
        raise AssertionError("refusal path must not call a solver")

    monkeypatch.setattr(speaker_solve, "solve_installed", _boom)
    monkeypatch.setattr(installed_session, "run_installed_session", _boom)
    app = _app()
    out = app.post("/api/hw/assembly-preview", {
        "ref": _ref(CASE_12IN), "detail": "preview", "point": POINT})
    assert out["ok"] is False
    assert out["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert out["solver_called"] is False
    assert out["installed_replay_available"] is True
    stale = app.post("/api/hw/assembly-preview", {
        "ref": _ref(), "expected": {"fields_sha256": "0" * 64}, "detail": "preview"})
    assert stale["ok"] is False and stale["refusal"]["code"] == "REFUSED_STALE"


def test_save_reopen_preview_and_deliberate_plan_with_real_store():
    app = _app()
    draft = _draft(80.0)
    preview = app.post("/api/hw/assembly-preview", {
        "draft": draft, "point": POINT, "detail": "preview"})
    assert preview["ok"] is True
    saved = app.post("/api/hw/installed-previews/save", {
        "title": "p80 draft", "draft": draft, "point": POINT,
        "expected": {"draft_digest": preview["draft_digest"]}})
    assert saved["ok"] is True
    preview_id = saved["preview"]["id"]
    path = REPO / "runs" / "gui_installed" / "previews" / f"{preview_id}.json"
    review_path = None
    try:
        listing = app.get("/api/hw/installed-previews", {})
        assert listing["ok"] is True and any(p["id"] == preview_id for p in listing["previews"])
        reopened = app.get("/api/hw/installed-preview", {"id": [preview_id]})
        assert reopened["ok"] is True
        assert reopened["preview"]["status"] == "available"
        assert reopened["preview"]["label"] == "approximate_preview"
        assert reopened["preview"]["verified"] is False
        assert reopened["preview"]["point"]["xo_hz"] == pytest.approx(900.0)
        # A changed saved draft is reported stale rather than silently rebound.
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["draft"]["placement"]["projection_mm"] = 120.0
        path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        stale = app.get("/api/hw/installed-preview", {"id": [preview_id]})
        assert stale["ok"] is True and stale["preview"]["status"] == "stale"
        assert stale["preview"]["reason"]
        # Deliberate installed review remains the existing pure plan; no job is launched.
        plan = app.post("/api/hw/installed-plan", {"draft": draft})
        assert plan["ok"] is True and plan["review_id"]
        assert plan["summary"]["design_hash"] == "40a696512195"
        review_path = (REPO / "runs" / "gui_installed" / "reviews"
                       / f"{plan['review_id']}.json")
        jobs = app.get("/api/jobs", {})
        job_rows = jobs.get("jobs", []) if isinstance(jobs, dict) else (jobs or [])
        assert not any(isinstance(j, dict) and j.get("kind") in (
            "installed-bem", "hw-installed-build") for j in job_rows)
    finally:
        path.unlink(missing_ok=True)
        if review_path is not None:
            review_path.unlink(missing_ok=True)


def test_cli_positive_preview_draft_fit_and_strict_refusal(capsys, tmp_path):
    from hornlab_search.system import cli

    assert cli.main(["component-inventory", "--design", "40a696512195",
                     "--box", "10in_28L"]) == 0
    inv = json.loads(capsys.readouterr().out)
    assert inv["cabinet"]["usable_for_coherent_sum"] is True

    assert cli.main(["assembly-preview", "--case-dir", str(CASE)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["series"]["freqs_hz"]
    assert out["solver_called"] is False

    draft_path = tmp_path / "draft.json"
    draft_cli = _draft(120.0)
    draft_cli["clone_ref"] = str(CASE.resolve())
    draft_path.write_text(json.dumps(draft_cli), encoding="utf-8")
    assert cli.main(["assembly-preview", "--draft", f"@{draft_path}"]) == 0
    draft_out = json.loads(capsys.readouterr().out)
    assert draft_out["ok"] is True
    assert draft_out["selection"]["pose_offset_mm"] == pytest.approx([0.0, -101.9185, 120.0], abs=1e-4)
    # CLI and API service agree on the draft digest for the same draft/point.
    app = _app()
    api_out = app.post("/api/hw/assembly-preview", {
        "draft": _draft(120.0), "point": POINT, "detail": "preview"})
    assert api_out["ok"] is True
    assert draft_out["draft_digest"] == api_out["draft_digest"]
    assert draft_out["series"]["freqs_hz"] == api_out["series"]["freqs_hz"]

    # Strict mode exposes a typed refusal as nonzero exit for automation.
    assert cli.main(["assembly-preview", "--case-dir", str(CASE_12IN), "--strict"]) == 1
    refused = json.loads(capsys.readouterr().out)
    assert refused["ok"] is False
    assert refused["refusal"]["code"] == "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"
    assert cli.main(["assembly-preview", "--case-dir", str(CASE_12IN)]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is False

    assert cli.main(["assembly-fit", "--case-dir", str(CASE), "--budget", "10", "--strict"]) == 1
    fit = json.loads(capsys.readouterr().out)
    assert fit["ok"] is False
    assert fit["refusal"]["code"] in ("REFUSED_NATIVE_SUPPORT", "REFUSED_METRIC_GRID")
