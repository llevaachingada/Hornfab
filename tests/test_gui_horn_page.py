"""One horn answers for itself: its angle, its place in its own run, what costs it points, and what was tried from it
(2026-12-24). The page must work for a horn solved a minute ago, and must say what is missing instead of guessing."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from hornlab_search.explorer import build as B
from hornlab_search.explorer import launchpad as LP
from hornlab_search.explorer import query as Q
from hornlab_search.gui import data_horn as H
from hornlab_search.gui import favorites as FAV
from tests.test_explorer_live import _api, _get
from tests.test_gui_run_page import RUN, _h, _horn
from tests.test_gui_score_breakdown import BEST_J, BEST_TERMS, V11_OBJECTIVE, V11_WEIGHTS, _seed_terms

ROOT = Path(__file__).resolve().parents[1]
KEY = f"runs/{RUN}/designs/"


def _rows(run: Path, *edits) -> None:
    """Merge ``edits`` (one dict per stored row, None keeps a row) into the run's log."""
    p = run / "search.ndjson"
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    p.write_text("".join(json.dumps({**r, **(e or {})}) + "\n" for r, e in zip(rows, [*edits, *[None] * len(rows)])),
                 encoding="utf-8")


def _knobs(**k):
    return {"generator": {"name": "grid", "knobs": k}}


@pytest.fixture()
def run(tmp_path):
    d = tmp_path / "runs" / RUN
    (d / "designs").mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"mode": "screen", "family": "FREEFORM"}))
    (d / "config.yaml").write_text(yaml.safe_dump({
        "name": "probe", "family": "FREEFORM", "weights": V11_WEIGHTS, "objective": V11_OBJECTIVE,
        "target": {"coverage_h_deg": 80, "coverage_v_deg": 50},
        "bounds": {"g_n": {"lo": 1.0, "hi": 3.0}, "g_T": {"lo": 0.0, "hi": 2.0}, "g_fixed": {"value": 7.0, "search": False}}}))
    return d


# ── one horn as its own run sees it ─────────────────────────────────────────────────────────────────

def test_a_horn_knows_its_place_its_angle_and_what_costs_it_points(tmp_path, run):
    seed = _seed_terms()
    _horn(tmp_path, 1, j=seed["total"], h=78.0, v=52.0)
    _horn(tmp_path, 2, j=BEST_J)
    _horn(tmp_path, 3, j=None, ok=False, metrics=False)
    _rows(run, {"n": 0, "terms": seed, **_knobs(g_n=1.0, g_T=0.4, g_fixed=7.0)},
          {"n": 44, "terms": BEST_TERMS, **_knobs(g_n=2.5, g_T=1.1, g_fixed=7.0)})
    out = H.horn_in_run(run, RUN, _h(1))
    assert (out["rank"], out["of"], out["j"]) == (2, 2, pytest.approx(seed["total"]))
    assert out["best"] == {"hash": _h(2), "j": BEST_J}
    assert out["hold"]["h_deg"] == pytest.approx(78) and out["hold"]["v_deg"] == pytest.approx(52)
    assert out["dims"] == [500.0, 390.0, 280.0] and out["run"]["name"] == "probe" and out["run"]["objective_version"] == 11
    # Same terms the run page lists, this horn on one side and the run's best on the other; both sums are the stored J.
    rows = [r for r in out["breakdown"]["rows"] if r.get("key") != "unattributed"]
    assert out["breakdown"]["available"]
    assert sum(r["seed"] or 0 for r in rows) == pytest.approx(BEST_J)
    assert sum(r["best"] or 0 for r in rows) == pytest.approx(seed["total"])
    at = {p["key"]: (p["value"], p["lo"], p["hi"]) for p in out["limits"]}
    assert at == {"g_n": (1.0, 1.0, 3.0), "g_T": (0.4, 0.0, 2.0)} and out["fixed"] == {"g_fixed": 7.0}


def test_a_design_solved_twice_counts_once_and_keeps_its_better_score(tmp_path, run):
    _horn(tmp_path, 1, j=5.0)
    _horn(tmp_path, 2, j=4.0)
    with (run / "search.ndjson").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"design_hash": _h(1), "ok": True, "objective": 3.0, "bbox_m": [0, 0, 0, 1, 1, 1]}) + "\n")
    out = H.horn_in_run(run, RUN, _h(1))
    assert (out["rank"], out["of"], out["j"]) == (1, 2, 3.0)


def test_a_response_without_a_stored_score_says_so_and_still_shows_its_angle(tmp_path, run):
    _horn(tmp_path, 1, j=4.0)
    (run / "search.ndjson").write_text("")
    out = H.horn_in_run(run, RUN, _h(1))
    assert out["hold"]["h_deg"] == pytest.approx(80)
    for k in ("j", "rank", "best", "dims", "breakdown"):
        assert out[k] is None, k                                           # missing, never zero and never another horn's number
    assert out["of"] == 0 and out["limits"] == []


def test_the_verified_solve_of_a_horn_is_read_from_its_own_folder(tmp_path, run):
    _horn(tmp_path, 1, j=4.0, h=80.0)
    _horn(tmp_path, 1, j=4.4, h=74.0, run=f"{RUN}/verify")
    screen, verify = (H.horn_in_run(run, RUN, _h(1), tier=t) for t in ("screen", "verify"))
    assert (screen["hold"]["h_deg"], verify["hold"]["h_deg"]) == (pytest.approx(80), pytest.approx(74))
    assert (screen["j"], verify["j"]) == (4.0, 4.4)


def test_a_regenerated_reference_score_replaces_the_stored_one_and_keeps_it_visible(tmp_path, run):
    _horn(tmp_path, 1, j=4.0)
    (run / "best.json").write_text(json.dumps({"design_hash": _h(1), "objective": 4.0}))
    (run / "score.json").write_text(json.dumps({"J": 4.75, "terms": BEST_TERMS}))
    out = H.horn_in_run(run, RUN, _h(1))
    assert out["j"] == 4.75 and out["regenerated"] == {"stored_j": 4.0}


# ── routes ──────────────────────────────────────────────────────────────────────────────────────────

def test_the_route_refuses_an_unknown_horn_run_and_a_bad_request(tmp_path, run):
    _horn(tmp_path, 1, j=4.0)
    with _api(tmp_path) as (base, _app):
        status, body = _get(f"{base}/api/run/{RUN}/horn/{_h(1)}")
        assert status == 200 and body["hash"] == _h(1) and body["run"]["id"] == RUN
        for path, want in ((f"run/{RUN}/horn/{_h(9)}", 404), (f"run/20261126T023830Z-screen-000000/horn/{_h(1)}", 404),
                           (f"run/{RUN}/horn/..", 400), (f"run/{RUN}/horn/{_h(1)}?tier=guess", 400),
                           (f"run/{RUN}/horn/{_h(1)}?tier=verify", 404), ("horn/nothex/follow-ups", 400)):
            assert _get(f"{base}/api/{path}")[0] == want, path


def test_the_explorer_detail_brings_the_held_angle_and_the_run_it_came_from(tmp_path, run):
    _horn(tmp_path, 1, j=4.0, h=78.0)
    _horn(tmp_path, 2, j=5.0, metrics=False)
    B.build(tmp_path, None, Path("runs/explorer"), features=False)
    with _api(tmp_path) as (base, _app):
        ok, lost = (_get(f"{base}/api/explorer/obs?key={KEY}{_h(i)}")[1] for i in (1, 2))
    assert ok["home"]["h_deg"] == pytest.approx(78) and ok["run"]["name"] == "probe" and ok["run"]["objective_version"] == 11
    assert "h_deg" not in lost["home"] and lost["home"]["reason"]


def test_a_horn_only_the_live_index_holds_can_be_prepared_and_a_pin_still_means_that_generation(tmp_path, run, monkeypatch):
    _horn(tmp_path, 1, j=4.0)
    snap = Q.Snapshot(Path(B.build(tmp_path, None, Path("runs/explorer"), features=False)["path"]))

    class Live:                                                            # an index newer than anything published
        def current(self):
            live = Q.Snapshot(snap.path)
            live.generation = "live-7"
            return live, 7

        def stop(self):
            pass

    seen = []
    monkeypatch.setattr(LP, "build_draft", lambda root, s, key, **kw: seen.append(s.generation) or {"ok": True})
    monkeypatch.setattr(LP, "save_draft", lambda root, s, key, **kw: seen.append(s.generation) or {"ok": True})
    with _api(tmp_path) as (_base, app):
        app._live_view = Live()
        for path in ("/api/explorer/draft", "/api/explorer/save-draft"):
            app.post(path, {"key": KEY + _h(1)})
            app.post(path, {"key": KEY + _h(1), "gen": snap.generation})
            with pytest.raises(FileNotFoundError):                         # a generation that is gone never becomes another one
                app.post(path, {"key": KEY + _h(1), "gen": "20200101T000000Z-0000000000"})
        app._live_view = None
        app.post("/api/explorer/draft", {"key": KEY + _h(1)})
    assert seen == ["live-7", snap.generation] * 2 + [snap.generation]


# ── what was tried from this horn ───────────────────────────────────────────────────────────────────

def test_setups_saved_from_a_horn_name_the_searches_that_ran_them(tmp_path, run):
    _horn(tmp_path, 1, j=4.0)
    ex = tmp_path / "examples" / "explorer"
    ex.mkdir(parents=True)
    v1 = {"schema": "horn_explorer_launchpad_v1", "design_hash": _h(1), "created_utc": "2026-12-01T00:00:00+00:00",
          "settings": {"goal": "refine"}}
    (ex / "probe.explorer.json").write_text(json.dumps(v1))                                   # the fixture run's own name
    (ex / "never_launched.explorer.json").write_text(json.dumps({**v1, "settings": {"goal": "bayes"}}))
    (ex / "arm.explorer.json").write_text(json.dumps({"schema": "horn_explorer_launchpad_v2", "parent_design_hash": _h(1),
                                                      "child_design_hash": _h(5), "arm_role": "treatment"}))
    (ex / "other.explorer.json").write_text(json.dumps({**v1, "design_hash": _h(2)}))
    (ex / "broken.explorer.json").write_text("{")
    out = {f["setup"]: f for f in H.follow_ups(tmp_path, tmp_path / "runs", _h(1))}
    assert set(out) == {"probe", "never_launched", "arm"}
    assert [r["id"] for r in out["probe"]["runs"]] == [RUN] and out["probe"]["runs"][0]["best_j"] == 4.0
    assert out["never_launched"]["runs"] == [] and out["never_launched"]["goal"] == "bayes"
    assert out["arm"]["arm"] == "treatment" and H.follow_ups(tmp_path, tmp_path / "runs", _h(7)) == []


# ── a star for any horn, not only its run's best score ──────────────────────────────────────────────

def test_any_solved_horn_can_be_starred_with_its_own_numbers(tmp_path, run):
    _horn(tmp_path, 1, j=4.0)
    _horn(tmp_path, 2, j=4.5)
    _horn(tmp_path, 3, j=9.0, ok=False)
    knobs = {"params": {"grid": {"knobs": {"g_n": 2.25}}}}
    _rows(run, {"n": 3, **knobs}, {"n": 17, "mode": "screen", **knobs})
    (run / "best.json").write_text(json.dumps({"design_hash": _h(1), "objective": 4.0, "eval_no": 3, "params": {"grid": {"knobs": {"g_n": 1.0}}}}))
    r = FAV.star_run(tmp_path, tmp_path / "runs", RUN, "the smoother one", design_hash=_h(2))
    e = yaml.safe_load(FAV.favorites_path(tmp_path).read_text(encoding="utf-8"))["favorites"][0]
    assert r["id"] == "FAV-001" and e["design_hash"] == _h(2)
    assert e["runs"]["screen"] == {"run_dir": f"runs/{RUN}", "eval_no": 17, "J": 4.5} and e["knobs"] == {"g_n": 2.25}
    assert e["gui"].endswith(f"#/explorer?horn=runs%2F{RUN}%2Fdesigns%2F{_h(2)}")          # opens this horn, not the run's best
    assert FAV.load_favorites(tmp_path)["by_hash"] == {_h(2): "FAV-001"}
    with pytest.raises(ValueError, match="already favorite FAV-001"):
        FAV.star_run(tmp_path, tmp_path / "runs", RUN, "again", design_hash=_h(2))
    for h in (_h(3), _h(8)):
        with pytest.raises(ValueError, match="no solved design"):
            FAV.star_run(tmp_path, tmp_path / "runs", RUN, "x", design_hash=h)
    best = FAV.star_run(tmp_path, tmp_path / "runs", RUN, "the best score too", design_hash=_h(1))
    assert best["id"] == "FAV-002" and yaml.safe_load(FAV.favorites_path(tmp_path).read_text(encoding="utf-8"))["favorites"][1]["gui"].endswith(f"#/run/{RUN}")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_horn_page_the_compare_list_and_the_comparison_in_the_browser_code():
    done = subprocess.run([shutil.which("node"), str(ROOT / "tests/horn_page.mjs")], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
