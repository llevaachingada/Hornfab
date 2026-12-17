"""WO-R2: GRID-family wall analysis reads the evaluated point-grid knobs (no silent drops).

The defect: a point-grid design carries ``params == {"grid": {...}}`` and its search keys live in
``params["grid"]["knobs"]``. The family path finder cannot walk that, so every grid knob raised
``KeyError`` inside a blanket ``except Exception`` and ``wall_analysis`` returned ``knobs == {}``
for every grid family — the wall report was empty, not "no walls".

Measured on the real run the plan cites (``runs/20261211T022459Z-screen-c0ec91``, 161 valid rows,
``g_width_mm`` in 360-420 mm, default ``wall_frac`` 0.03 so the wall band starts at 418.2 mm):
12 of the 17 top-decile designs sit at that wall. The plan's parenthetical "11/16" was an earlier
snapshot; the fixture below is the current slice and the assertion pins the measured numbers.
"""
from __future__ import annotations

import json
from pathlib import Path

from hornlab_search.search import pin_from_cma

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "rev6" / "c0ec91_grid_top20.json"


def _fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _grid_row(n: int, objective: float, width_mm: float) -> dict:
    return {"n": n, "ok": True, "objective": objective,
            "params": {"grid": {"knobs": {"g_width_mm": width_mm, "g_height_mm": 320.0}}}}


def test_synthetic_grid_top_decile_at_the_hi_wall_is_reported():
    # 20 valid rows -> top decile = 2 rows; both sit 0.01 mm inside the 420 mm bound.
    rows = [_grid_row(i, float(i), 419.99) for i in range(2)]
    rows += [_grid_row(i, float(i), 380.0) for i in range(2, 20)]
    bounds = {"g_width_mm": {"lo": 360.0, "hi": 420.0, "search": True}}
    analysis = pin_from_cma.wall_analysis(rows, bounds, family="FREEFORM")
    info = analysis["knobs"]["g_width_mm"]
    assert "status" not in info, "a resolvable grid knob must be reported as resolved"
    assert info["n_top"] == 2
    assert info["wall_hi_frac_top"] >= 0.5
    assert info["wall_hi_frac_top"] == 1.0


def test_real_grid_fixture_reports_the_width_wall_and_widen_proposes_a_change():
    payload = _fixture()
    rows, bounds = payload["rows"], payload["bounds"]
    assert len(rows) == 20 and payload["source_rows_ok"] == 161

    analysis = pin_from_cma.wall_analysis(rows, bounds, family="FREEFORM")
    assert analysis["n_valid"] == 20
    width = analysis["knobs"]["g_width_mm"]
    assert width.get("status") != "unsupported"
    # top decile of 20 rows = 2 rows, and both are the run's two lowest-objective designs.
    assert width["n_top"] == 2
    assert width["wall_hi_frac_top"] == 1.0
    assert width["top_hi"] >= 418.2

    _, changes, _ = pin_from_cma.narrow_bounds(
        analysis, bounds, wall_mass=pin_from_cma.DEFAULT_WALL_MASS,
        pad_frac=pin_from_cma.DEFAULT_PAD_FRAC, widen=True)
    widened = [c for c in changes if c["key"] == "g_width_mm"]
    assert widened, "a walled side must produce a proposal under --widen"
    assert widened[0]["new_hi"] > 420.0 == widened[0]["old_hi"]


def test_unresolvable_knob_is_reported_as_unsupported_not_omitted():
    rows = [_grid_row(i, float(i), 419.99) for i in range(20)]
    bounds = {"g_width_mm": {"lo": 360.0, "hi": 420.0, "search": True},
              "g_not_in_rows": {"lo": 0.0, "hi": 1.0, "search": True}}
    analysis = pin_from_cma.wall_analysis(rows, bounds, family="FREEFORM")
    missing = analysis["knobs"]["g_not_in_rows"]
    assert missing["status"] == "unsupported"
    assert "g_not_in_rows" in str(missing["reason"])
    # an unsupported entry must not become a fabricated bound change
    _, changes, _ = pin_from_cma.narrow_bounds(analysis, bounds, widen=True)
    assert not [c for c in changes if c["key"] == "g_not_in_rows"]


def test_osse_rows_still_resolve_through_the_family_path():
    # Regression: non-grid designs keep reading the family path, with no new keys.
    rows = [{"n": 1, "ok": True, "objective": 1.0, "params": {"walled_hi": 10.0, "free_mid": 5.0}},
            {"n": 2, "ok": True, "objective": 2.0, "params": {"walled_hi": 9.9, "free_mid": 4.0}},
            {"n": 3, "ok": True, "objective": 3.0, "params": {"walled_hi": 10.0, "free_mid": 6.0}},
            {"n": 4, "ok": True, "objective": 4.0, "params": {"walled_hi": 3.0, "free_mid": 7.0}},
            {"n": 5, "ok": True, "objective": 5.0, "params": {"walled_hi": 2.0, "free_mid": 8.0}}]
    bounds = {"walled_hi": {"lo": 0.0, "hi": 10.0, "search": True},
              "free_mid": {"lo": 0.0, "hi": 10.0, "search": True}}
    analysis = pin_from_cma.wall_analysis(rows, bounds, family="OSSE")
    assert analysis["knobs"]["walled_hi"]["wall_hi_frac_top"] == 1.0
    assert analysis["knobs"]["free_mid"]["wall_hi_frac_top"] == 0.0
    assert set(analysis["knobs"]["free_mid"]) == {
        "lo", "hi", "n_top", "top_lo", "top_hi", "wall_lo_frac_top", "wall_hi_frac_top",
        "wall_lo_frac_all", "wall_hi_frac_all"}
