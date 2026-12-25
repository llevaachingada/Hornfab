"""A run answers "what did it find" at a glance: the angle its best horn holds, its different horns with near copies
folded, and links that stay inside the run (2026-12-24)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q
from hornlab_search.gui import data as D
from hornlab_search.gui import data_run_designs as R
from hornlab_search.gui.server import App
from hornlab_search.gui.study_index import StudyIndex
from hornlab_search.studies.service import StudyService
from tests.test_explorer import _design, _run
from tests.test_explorer_live import _api, _get

ROOT = Path(__file__).resolve().parents[1]
RUN = "20261126T023830Z-screen-8991b8"
FIXTURE = ROOT / "tests/fixtures/runs_minimal/runs/20261120T084006Z-screen-fc4e18/designs/4140768780f0/mesh.msh"
F = [250.0, 500.0, 900.0, 1200.0, 1700.0, 2400.0, 3400.0, 4800.0, 6200.0, 8000.0]


def _h(i: int) -> str:
    return f"{i:012x}"


def _horn(root, i, *, h=80.0, v=50.0, dims=(500.0, 390.0, 280.0), j=1.0, freqs=F, wobble=0.0, run=RUN, **kw):
    """One solved design holding `h` by `v` degrees; `wobble` swings every other sample by that many degrees."""
    swing = [wobble if k % 2 else -wobble for k in range(len(freqs))]
    _design(root, f"runs/{run}", _h(i), bw_h=[h + s for s in swing], bw_v=[v + s for s in swing], freqs=freqs, dims=dims, j=j,
            solve_hash=f"{run}{i}", **kw)
    return _h(i)


@pytest.fixture()
def run(tmp_path):
    return _run(tmp_path, f"runs/{RUN}")


def _shown(out):
    return [d["hash"] for d in out["designs"]]


# ── the different horns of one run ──────────────────────────────────────────────────────────────────

def test_near_copies_fold_onto_the_better_score_and_say_how_many(tmp_path, run):
    best = _horn(tmp_path, 1, j=1.0)
    _horn(tmp_path, 2, j=1.1, dims=(510.0, 392.0, 284.0), h=81.0)          # within 15 mm and 3 degrees
    wide = _horn(tmp_path, 3, j=1.2, h=88.0)                               # same box, another beam: another horn
    small = _horn(tmp_path, 4, j=1.3, dims=(420.0, 330.0, 220.0))
    out = R.run_designs(run)
    assert _shown(out) == [best, wide, small]
    assert [d["similar"] for d in out["designs"]] == [1, 0, 0] and [d["rank"] for d in out["designs"]] == [1, 2, 3]
    assert (out["kinds"], out["solved"], out["folded_by"]) == (3, 4, "size and held angle")
    assert out["designs"][0]["hold"]["h_deg"] == pytest.approx(80) and out["designs"][0]["dims"] == [500.0, 390.0, 280.0]
    assert out["designs"][0]["curve"]["bw_h_deg"][0] == pytest.approx(80)


def test_a_starred_near_copy_stays_visible_under_the_horn_it_copies(tmp_path, run):
    best, copy = _horn(tmp_path, 1, j=1.0), _horn(tmp_path, 2, j=1.1)
    out = R.run_designs(run, keep={copy: "FAV-009"})
    assert _shown(out) == [best, copy]
    assert out["designs"][1]["near_copy_of"] == best and "rank" not in out["designs"][1]


def test_the_steadiest_and_the_smallest_horn_are_listed_however_low_they_score(tmp_path, run):
    for i in range(12):                                                    # sizes far apart, so every one is its own horn
        _horn(tmp_path, i, j=1.0 + i, dims=(900.0 - 30 * i, 390.0, 280.0), wobble=1.0 if i == 11 else 4.0)
    out = R.run_designs(run, limit=3)
    assert _shown(out) == [_h(0), _h(1), _h(2), _h(5), _h(11)]
    why = {d["hash"]: d["why"] for d in out["designs"]}
    assert why[_h(5)] == ["smallest"]                                      # of the better-scoring half, not of the whole run
    assert why[_h(11)] == ["steadiest"] and why[_h(0)] == []
    assert out["designs"][-1]["rank"] == 12


def test_a_run_solved_over_a_short_band_folds_by_size_and_gives_no_angle(tmp_path, run):
    short = [500.0, 1000.0, 2000.0, 3000.0, 5500.0]
    _horn(tmp_path, 1, j=1.0, freqs=short)
    _horn(tmp_path, 2, j=1.1, freqs=short, h=95.0)                         # another beam, but no angle is known for either
    out = R.run_designs(run)
    assert out["folded_by"] == "size" and out["kinds"] == 1
    assert "h_deg" not in out["designs"][0]["hold"] and "does not cover" in out["designs"][0]["hold"]["reason"]


def test_designs_without_a_stored_response_are_counted_not_guessed(tmp_path, run):
    _horn(tmp_path, 1, j=0.5, metrics=False)
    _horn(tmp_path, 2, j=1.0)
    _horn(tmp_path, 3, j=2.0, ok=False)
    out = R.run_designs(run)
    assert _shown(out) == [_h(2)] and out["no_response"] == 1 and out["solved"] == 2
    empty = _run(tmp_path, "runs/empty")
    assert R.run_designs(empty) == {"designs": [], "kinds": 0, "solved": 0, "read": 0, "no_response": 0, "folded_by": "size and held angle"}


def test_a_very_long_run_says_where_reading_stopped_and_still_shows_its_star(tmp_path, run, monkeypatch):
    monkeypatch.setattr(R, "MAX_READ", 3)
    for i in range(6):
        _horn(tmp_path, i, j=1.0 + i, dims=(500.0 + 40 * i, 390.0, 280.0))
    out = R.run_designs(run, keep={_h(5): "FAV-001"})
    assert (out["read"], out["solved"]) == (3, 6) and _h(5) in _shown(out) and _h(4) not in _shown(out)


def test_each_horn_brings_its_wall_when_its_mesh_is_there(tmp_path, run):
    _horn(tmp_path, 1, j=1.0)
    _horn(tmp_path, 2, j=2.0, dims=(700.0, 390.0, 280.0))
    shutil.copy(FIXTURE, run / "designs" / _h(1) / "mesh.msh")
    with_mesh, without = R.run_designs(run)["designs"]
    assert with_mesh["profile"]["kind"] == "section" and len(with_mesh["profile"]["h"]) > 10
    assert without["profile"] is None                                      # never another horn's wall, never an empty drawing


def test_the_route_reads_one_run_and_refuses_an_unknown_one(tmp_path, run):
    for i in range(4):
        _horn(tmp_path, i, j=1.0 + i, dims=(500.0 + 40 * i, 390.0, 280.0))
    (tmp_path / "docs/favorites").mkdir(parents=True)
    (tmp_path / "docs/favorites/FAVORITES.yaml").write_text(
        "schema: hornlab-favorites-v1\nfavorites:\n- id: FAV-001\n  status: active\n"
        f"  design_hash: '{_h(3)}'\n  run_id: {RUN}\n", encoding="utf-8")
    with _api(tmp_path) as (base, _app):
        status, out = _get(f"{base}/api/run/{RUN}/designs?limit=1")
        assert status == 200 and _shown(out)[0] == _h(0) and _h(3) in _shown(out)      # the star, past the limit
        for asked, code in ((f"{RUN[:-1]}0", 404), ("not-a-run", 400)):               # as /api/run/<id> itself answers
            assert _get(f"{base}/api/run/{asked}/designs")[0] == _get(f"{base}/api/run/{asked}")[0] == code
        status, runs = _get(f"{base}/api/runs")
        assert status == 200 and runs[0]["hold"]["h_deg"] == pytest.approx(80)


# ── the angle on every run row ──────────────────────────────────────────────────────────────────────

def test_a_run_row_carries_the_angle_its_best_horn_holds(tmp_path, run):
    assert D.run_summary(run)["hold"] == {"reason": "no design solved yet"}
    _horn(tmp_path, 1, j=2.0, h=70.0)
    _horn(tmp_path, 2, j=1.0, h=80.0, v=52.0)
    held = D.run_summary(run)["hold"]
    assert held["h_deg"] == pytest.approx(80) and held["v_deg"] == pytest.approx(52)
    m = json.loads((run / "designs" / _h(2) / "metrics.json").read_text())
    assert held == D.clean(Q.home_hold(m["freqs_hz"], m["bw_h_deg"], m["bw_v_deg"]))      # one definition for run and horn


def test_the_leaderboard_row_shows_the_angle_of_the_horn_it_names(tmp_path, run):
    _horn(tmp_path, 1, h=80.0, v=52.0)
    facts = D._leader_run_facts(D.run_summary(run))
    assert facts["hold"]["h_deg"] == pytest.approx(80) and D._leader_run_facts(None)["hold"] is None


def test_a_summary_cached_before_angles_existed_or_before_the_response_landed_is_read_again(tmp_path, run):
    _horn(tmp_path, 1, j=1.0, metrics=False)
    assert D.run_summary(run)["hold"] == {"reason": D.NO_RESPONSE}
    (run / "designs" / _h(1) / "metrics.json").write_text(json.dumps(
        {"freqs_hz": F, "bw_h_deg": [80.0] * len(F), "bw_v_deg": [50.0] * len(F), "scalars": {}}))
    assert D.run_summary(run)["hold"]["h_deg"] == pytest.approx(80)        # the row did not change, the response file did
    for stamp, body in D._RUN_SUMMARY_CACHE.values():
        for key in ("hold", "load_swing", "reading"):
            body.pop(key)                                                 # a cache file from an older version
    assert D.run_summary(run)["hold"]["v_deg"] == pytest.approx(50)


def test_sensitivity_says_how_far_apart_the_best_designs_are():
    rows = [{"ok": True, "objective": float(j), "params": {"w": float(j % 7)}} for j in range(20)]
    one, = D.sensitivity(rows, {"w": {"lo": 0.0, "hi": 10.0}})
    assert (one["top_lo"], one["top_hi"], one["best"]) == (0.0, 5.0, 0.0)  # the best six are rows 0..5


def test_a_run_links_the_study_that_proposed_it_only_when_that_study_is_here(tmp_path, run):
    sid = StudyService(tmp_path / "runs/night/arm").create_study({"protocol": "bo-study-v1.1", "question": "q"}, "create")["id"]
    _horn(tmp_path, 1, metrics=False)
    meta = json.loads((run / "run.json").read_text())
    app = App(tmp_path, runs=tmp_path / "runs")
    links = []
    for study in (sid, "0" * 32, None):
        (run / "run.json").write_text(json.dumps({**meta, **({"study_id": study, "source_study": "runs/study-x"} if study else {})}))
        links.append(app.get(f"/api/run/{RUN}", {})["summary"].get("study_href"))
    assert links[0].startswith(f"#/bayes/study/{sid}/overview?root=") and links[1:] == [None, None]


# ── the Explorer narrowed to one run ────────────────────────────────────────────────────────────────

def test_the_explorer_can_show_one_run_without_calling_the_others_excluded(tmp_path, run):
    _run(tmp_path, "runs/other")
    _horn(tmp_path, 1, j=1.0)
    _horn(tmp_path, 2, j=2.0, h=88.0)
    _horn(tmp_path, 3, j=1.0, run="other")
    snap = Q.Snapshot(Path(B.build(tmp_path, None, Path("runs/explorer"), features=False)["path"]))
    out = Q.run_query(snap, {"run": RUN, "sort": "home_fit_deg"})
    assert {r["key"].split("/")[1] for r in out["rows"]} == {RUN} and out["counts"]["excluded"] == 0
    assert "run" not in Q.normalize({}, snap)                              # earlier links keep their query identity
    assert Q.run_query(snap, {"sort": "home_fit_deg", "run": "gone"})["rows"] == []


def test_inside_one_run_a_solve_shared_with_an_older_run_is_still_its_design(tmp_path, run):
    older = "20261101T000000Z-screen-000001"
    _run(tmp_path, f"runs/{older}")
    for r in (older, RUN):
        _design(tmp_path, f"runs/{r}", _h(1), bw_h=[80.0] * len(F), bw_v=[50.0] * len(F), freqs=F, solve_hash="same")
    snap = Q.Snapshot(Path(B.build(tmp_path, None, Path("runs/explorer"), features=False)["path"]))
    rows = lambda **p: [r["key"].split("/")[1] for r in Q.run_query(snap, {"sort": "home_fit_deg", **p})["rows"]]
    assert len(rows()) == 1 and rows(run=RUN) == [RUN] and rows(run=older) == [older]


# ── the study index ─────────────────────────────────────────────────────────────────────────────────

def test_no_studies_is_an_answer_too_and_is_not_looked_for_again_at_once(tmp_path, monkeypatch):
    (tmp_path / "runs/a/designs").mkdir(parents=True)
    index = StudyIndex(tmp_path, primary_root=tmp_path / "runs/studies")
    walks = []
    monkeypatch.setattr(index, "_discover", lambda: walks.append(1) or [])
    assert index.roots() == [] and index.roots() == [] and len(walks) == 1
    index.roots(force=True)
    assert len(walks) == 2


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_run_pages_in_the_browser_code():
    done = subprocess.run([shutil.which("node"), str(ROOT / "tests/run_page.mjs")], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-3000:]
