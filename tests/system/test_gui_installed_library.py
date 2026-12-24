"""Slice A/B: solved-speaker library, detail, geometry, saves, CPU replay (handoff §§3–5, 8).

Real-artifact tests skip cleanly when the reference campaign is absent (reduced-capability
lane); assertions themselves are exact — anchor replay tolerance is 1e-3 dB (the implementation
reproduces the supplied settings to <1e-6 dB), never widened to pass.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from hornlab_search.gui import data_installed_library as LIB
from hornlab_search.gui import data_installed_geometry as GEO
from hornlab_search.gui import data_installed_replay as REP
from hornlab_search.system import installed_replay as R

REPO = Path(__file__).resolve().parents[2]
SETTINGS = REPO / "docs" / "handoffs" / "installed_speaker_gui_2026-12-15" / "settings.json"
CASES = REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
X04_P80 = CASES / "40a696512195__10in_28L__spacing220_p80" / "case"
X08_P80 = CASES / "570524569ede__10in_28L__spacing220_p80" / "case"

#: Every reference case these tests open; the offline fixture bundle carries only X04_P80.
REFERENCE_CASES = (X04_P80, X08_P80) + tuple(
    CASES / f"40a696512195__10in_28L__{name}" / "case"
    for name in ("control_nominal", "nominal", "spacing220_p120"))

pytestmark = pytest.mark.skipif(
    not all((c / "case.json").is_file() for c in REFERENCE_CASES) or not SETTINGS.is_file(),
    reason="reference installed campaign not present in this checkout")


def _ref_for(prefix: str) -> str:
    rows, _ = LIB.scan_case_rows(REPO)
    matches = [r["ref"] for r in rows
               if r["physical_identity"] and r["physical_identity"].startswith(prefix)]
    assert matches, prefix
    return matches[0]


def test_library_finds_reference_cases_with_metadata_only():
    # The live store has grown past 50 solved 10in_28L rows; request the documented max page
    # so the four reference rows are all in the first page (assertions unchanged).
    out = LIB.installed_library(REPO, {"box": ["10in_28L"], "state": ["solved"], "limit": ["200"]})
    assert out["ok"] is True
    by_prefix = {r["physical_identity"][:12]: r for r in out["rows"] if r["physical_identity"]}
    for prefix in ("3df315a92d14", "e980b2832663", "9f35cb20962b", "d3f60ab13142"):
        row = by_prefix[prefix]
        assert row["result_state"] == "solved" and row["discovery_status"] == "metadata"
        assert row["score_present"] is False          # a valid field may have no score
    assert by_prefix["e980b2832663"]["spacing_mm"] == pytest.approx(220.0, abs=0.6)
    assert by_prefix["e980b2832663"]["projection_mm"] == pytest.approx(80.0, abs=0.6)
    assert by_prefix["d3f60ab13142"]["spacing_mm"] == pytest.approx(220.0, abs=0.6)
    assert by_prefix["3df315a92d14"]["spacing_mm"] == pytest.approx(321.9, abs=1.0)


def test_ref_resolution_rejects_traversal_and_foreign_paths():
    import base64
    for rel in ("../outside/case", "system_runs/../../etc", "/abs/path"):
        token = base64.urlsafe_b64encode(rel.encode()).decode().rstrip("=")
        with pytest.raises(LIB.LibraryArgError):
            LIB.decode_ref(REPO, f"ir1.{token}")
    with pytest.raises(LIB.LibraryArgError):
        LIB.decode_ref(REPO, "ir1.not-base64!!")


def test_detail_verifies_x04_p80_without_a_score():
    out = LIB.installed_detail(REPO, {"ref": [_ref_for("e980b2832663")]})
    assert out["ok"] is True
    assert out["case"]["score_present"] is False
    assert out["axes"]["spacing_mm"] == pytest.approx(220.0, abs=0.6)
    assert out["placement"]["verified_clearance_mm"] == pytest.approx(12.584, abs=0.01)
    assert out["placement"]["clearance_reading"]["status"] == "measured"
    assert out["capabilities"]["replay"] is True
    assert out["dsp"]["available"] is True


def test_geometry_section_dimensions_match_reference_image():
    out = GEO.installed_geometry(REPO, {"ref": [_ref_for("e980b2832663")], "detail": ["section"]})
    assert out["ok"] is True
    dims = out["dimensions_mm"]
    assert dims["spacing_axis_to_axis"] == pytest.approx(220.0, abs=0.6)
    assert dims["projection_frontmost_ahead_of_baffle"] == pytest.approx(80.0, abs=0.6)
    assert dims["lip_below_cabinet_top"] == pytest.approx(81.9, abs=0.6)
    assert out["clearance"]["reading"]["status"] == "measured"
    assert set(out["roles"]) == {"cabinet", "horn_shell", "horn_throat", "woofer_cone", "port"}
    assert out["section"]["segments_by_role"]["horn_shell"]


def test_named_pair_save_get_and_revision_guard(tmp_path):
    ref = _ref_for("d3f60ab13142")
    point = {"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer",
             "delay_ms": 0.029290764829034182, "horn_gain_db": 2.25, "woofer_polarity": 1,
             "woofer_peq": [], "normalization": "relative_at_nearest_xo_sample"}
    saved = LIB.installed_pair_save(REPO, {"title": "X08 +80", "slots": {"A": {"ref": ref, "point": point}}},
                                    runs_root=tmp_path)
    assert saved["ok"] is True
    pair_id = saved["pair"]["id"]
    got = LIB.installed_pair_get(REPO, {"id": [pair_id]}, runs_root=tmp_path)
    assert got["ok"] is True and got["pair"]["slots"]["A"]["status"] == "available"
    assert got["pair"]["slots"]["A"]["point"]["delay_ms"] == point["delay_ms"]
    # Stale revision is refused, never overwritten.
    clash = LIB.installed_pair_save(REPO, {"id": pair_id, "revision": 99, "title": "x",
                                           "slots": {"A": {"ref": ref, "point": point}}},
                                    runs_root=tmp_path)
    assert clash["ok"] is False and clash["refusal"]["code"] == "REFUSED_STALE"


def test_replay_anchors_reproduce_settings():
    spec = json.loads(SETTINGS.read_text(encoding="utf-8"))
    for case in spec["cases"]:
        ctx = R.prepare_case(REPO / case["case"])
        assert ctx["case"]["physical_identity"] == case["physical_identity"]
        out = R.evaluate_point(ctx, R.point_from_dict(case["point"]), detail="check")
        robust = out["tolerance"]["robust_worst"]
        assert robust["seated_loss_db"]["value_db"] == pytest.approx(case["expected_db"]["worst_loss"], abs=1e-3)
        assert robust["ripple_db"]["value_db"] == pytest.approx(case["expected_db"]["worst_ripple"], abs=1e-3)
        assert robust["vertical_drop_db"]["value_db"] == pytest.approx(case["expected_db"]["worst_drop"], abs=1e-3)
        assert out["tolerance"]["overall_margin_db"] == pytest.approx(case["expected_db"]["margin"], abs=1e-3)


def test_replay_never_calls_the_session_solver(monkeypatch):
    def boom(*args, **kwargs):  # pragma: no cover - tripwire
        raise AssertionError("solver/session dispatch reached from replay")

    from hornlab_search.system import installed_session as S
    monkeypatch.setattr(S, "run_installed_session", boom)
    out = REP.installed_replay(REPO, {
        "ref": _ref_for("d3f60ab13142"), "detail": "preview",
        "point": {"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer", "delay_ms": 0.03,
                  "horn_gain_db": 2.25, "woofer_polarity": 1, "woofer_peq": []}})
    assert out["ok"] is True
    assert out["series"]["on_axis"]["total_db"]


def test_delay_channel_sign_is_physical_not_interchangeable():
    spec = json.loads(SETTINGS.read_text(encoding="utf-8"))
    case = spec["cases"][2]                       # the horn-channel anchor (p120)
    ctx = R.prepare_case(REPO / case["case"])
    good = R.evaluate_point(ctx, R.point_from_dict(case["point"]), detail="check")
    flipped = dict(case["point"], delay_channel="woofer")
    bad = R.evaluate_point(ctx, R.point_from_dict(flipped), detail="check")
    assert good["tolerance"]["overall_margin_db"] == pytest.approx(case["expected_db"]["margin"], abs=1e-3)
    assert bad["tolerance"]["overall_margin_db"] != pytest.approx(case["expected_db"]["margin"], abs=1e-3)


def test_out_of_range_point_is_refused_not_clipped():
    ctx = R.prepare_case(X08_P80)
    with pytest.raises(R.ReplayRefusal):
        R.point_from_dict({"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer",
                           "delay_ms": 5.0, "horn_gain_db": 0.0, "woofer_polarity": 1})
    assert ctx["freqs"].size == 51


def test_app_routes_library_detail_and_replay():
    from hornlab_search.gui.server import App

    app = App(REPO, runs=REPO / "runs")
    library = app.get("/api/hw/installed-library", {"box": ["10in_28L"], "limit": ["5"]})
    assert library["ok"] is True and library["rows"]
    ref = _ref_for("e980b2832663")
    detail = app.get("/api/hw/installed-detail", {"ref": [ref]})
    assert detail["ok"] is True
    replay = app.post("/api/hw/installed-replay", {
        "ref": ref, "detail": "preview",
        "point": {"xo_hz": 900, "slope": "LR8", "delay_channel": "woofer",
                  "delay_ms": 0.0686, "horn_gain_db": 3.925, "woofer_polarity": 1, "woofer_peq": []}})
    assert replay["ok"] is True and replay["series"]["freqs_hz"]
