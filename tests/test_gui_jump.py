"""One search box over the whole app, a menu that always says where you are, and family cards that open quickly
(2026-12-24)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q
from hornlab_search.gui import data as D
from hornlab_search.gui import data_jump as J
from tests.test_explorer import _design, _run
from tests.test_explorer_live import _api, _get

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "hornlab_search/gui/static"

RUNS = [{"id": "20261126T115134Z-screen-2f0c92", "name": "sculpted_sweep_r3", "family": "FREEFORM", "brief": "room_80x50",
         "started": "2026-11-26T11:51:34Z", "best_hash": "29362ea758c4", "mode": "screen"},
        {"id": "20261126T140315Z-screen-63ee9e", "name": "sculpted_sweep_r4", "family": "FREEFORM", "brief": "room_80x50",
         "started": "2026-11-26T14:03:15Z", "best_hash": "0ae816f04c06", "mode": "verify"},
        {"id": "20261101T000000Z-screen-000001", "name": "old_sculpted", "family": "OSSE", "brief": "axi",
         "started": "2026-11-01T00:00:00Z", "best_hash": None, "mode": "screen"}]
FAVS = [{"id": "FAV-008", "title": "beak", "design_hash": "6a04b927cdaa", "status": "active", "owner_note": "make it smaller"},
        {"id": "FAV-010", "title": "sweep", "design_hash": "29362ea758c4", "status": "retired"}]


def _find(q, **sources):
    made = {"run": lambda: RUNS, "favorite": lambda: FAVS, **sources}
    return J.jump(q, made, favorite_link=lambda f: (f"#/horn/{f['design_hash']}", None))


def _titles(out, kind):
    return [i["title"] for g in out["groups"] if g["kind"] == kind for i in g["items"]]


@pytest.mark.parametrize("typed", ["fav8", "FAV-008", "fav 8", "008", "6a04b927cdaa", "beak", "smaller"])
def test_a_favorite_is_found_by_number_code_title_or_note(typed):
    assert _titles(_find(typed), "favorite")[0] == "FAV-008  beak"


def test_names_that_start_with_the_text_come_first_and_newest_first_among_them():
    assert _titles(_find("sculpted"), "run") == ["sculpted_sweep_r4", "sculpted_sweep_r3", "old_sculpted"]
    assert _titles(_find("sweep freeform"), "run") == ["sculpted_sweep_r4", "sculpted_sweep_r3"]    # every word must match
    out = _find("sculpted", run=lambda: [dict(RUNS[0], id=f"r{i}") for i in range(30)])
    assert out["groups"][0]["total"] == 30 and len(out["groups"][0]["items"]) == J.PER_GROUP       # a cut list says so


@pytest.mark.parametrize("pasted", ["runs/20261126T115134Z-screen-2f0c92", r"C:\Hrns\runs\20261126T115134Z-screen-2f0c92" + "\\",
                                    "20261126T115134Z", "2f0c92", "runs/x/designs/29362ea758c4/mesh.msh"])
def test_a_pasted_path_or_part_of_an_id_finds_the_run(pasted):
    assert _titles(_find(pasted), "run") == ["sculpted_sweep_r3"]


def test_an_empty_box_offers_recent_work_and_one_letter_asks_nothing():
    out = _find("", typology=lambda: 1 / 0, campaign=lambda: 1 / 0)
    assert [g["kind"] for g in out["groups"]] == ["favorite", "run"]
    assert _find("s", run=lambda: 1 / 0)["groups"] == []


def test_a_list_that_cannot_be_read_is_named_not_silently_empty():
    def broken():
        raise OSError("disk went away")
    out = _find("sculpted", run=broken)
    assert out["groups"] == [] and out["unavailable"] == [{"kind": "run", "label": "Runs", "reason": "disk went away"}]


@pytest.fixture()
def archive(tmp_path):
    root, rel = tmp_path / "repo", "runs/20261126T010000Z-screen-aaaaaa"
    f = [float(x) for x in np.round(np.geomspace(500, 10000, 14), 1)]
    run = _run(root, rel, family="OSSE")
    _design(root, rel, "a" * 12, freqs=f, bw_h=[82.0] * 14, bw_v=[50.0] * 14, solve_hash="1", j=1.0)
    _design(root, rel, "b" * 12, freqs=f, bw_h=[80.0] * 14, bw_v=[50.0] * 14, solve_hash="2", j=2.0)
    (run / "config.yaml").write_text(yaml.safe_dump({"name": "first_try", "brief": {"name": "room_80x50"}}), encoding="utf-8")
    (root / "docs/favorites").mkdir(parents=True)
    (root / "docs/favorites/FAVORITES.yaml").write_text(yaml.safe_dump({"schema": "hornlab-favorites-v1", "favorites": [
        {"id": "FAV-001", "title": "here", "design_hash": "b" * 12, "status": "active",
         "runs": {"screen": {"run_dir": "runs/20261126T010000Z-screen-aaaaaa"}}},
        {"id": "FAV-002", "title": "elsewhere", "design_hash": "c" * 12, "status": "active",
         "runs": {"screen": {"run_dir": "runs/20261201T010000Z-screen-cccccc"}}}]}), encoding="utf-8")
    B.build(root, None, Path("runs/explorer"), features=False)
    return root


def test_the_route_opens_the_starred_horn_itself_and_says_when_a_run_is_not_here(archive):
    """A run's best design is often not the one that was starred, so the run page would show another horn."""
    with _api(archive) as (base, _app):
        fav = lambda q: next(g for g in _get(f"{base}/api/jump?q={q}")[1]["groups"] if g["kind"] == "favorite")["items"][0]
        assert f"designs%2F{'b' * 12}" in fav("fav1")["href"] and fav("fav1")["badge"] is None
        assert fav("fav2")["href"] is None and fav("fav2")["badge"] == "run not on this computer"
        code, body = _get(f"{base}/api/jump?q=bbbb")
        horn = next(g for g in body["groups"] if g["kind"] == "horn")["items"][0]
        assert code == 200 and horn["title"].startswith("b" * 12) and "first_try" in horn["title"]
        assert "H 80° ±0.0  V 50° ±0.0" in horn["sub"]
        (archive / "docs/favorites/FAVORITES.yaml").write_text("favorites: [", encoding="utf-8")
        _app._jump_held.clear()
        assert [u["kind"] for u in _get(f"{base}/api/jump?q=first")[1]["unavailable"]] == ["favorite"]


def test_typing_walks_the_runs_folder_once_not_once_per_letter(archive, monkeypatch):
    calls = []
    real = D.list_runs
    monkeypatch.setattr(D, "list_runs", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    with _api(archive) as (base, _app):
        for q in ("fi", "fir", "firs", "first"):
            assert _get(f"{base}/api/jump?q={q}")[0] == 200
        assert len(calls) == 1
        _app._jump_held["run"] = (-1e9, [])                       # held too long: read again
        assert any(g["kind"] == "run" for g in _get(f"{base}/api/jump?q=first_try")[1]["groups"]) and len(calls) == 2


def test_find_designs_counts_every_match_and_says_nothing_about_an_unsupported_reading(archive):
    snap = Q.load_snapshot(archive)
    rows, total = Q.find_designs(snap, "a", limit=1)
    assert total == 1 and rows[0]["home"]["h_deg"] == pytest.approx(82)
    snap._cols["home_fit_deg"][:] = float("nan")
    assert Q.find_designs(snap, "a")[0][0]["home"] is None
    assert Q.find_designs(snap, "ffff") == ([], 0)


# ------------------------------------------------------------------ the menu


def _menu():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    return re.findall(r'<a href="([^"]+)" data-rail="([^"]+)" title="([^"]+)" aria-label="([^"]+)">([^<]+)</a>', html)


def test_every_menu_item_has_its_own_name_a_page_and_a_highlight():
    items, app = _menu(), (STATIC / "app.js").read_text(encoding="utf-8")
    assert len(items) >= 20
    for field in (0, 1, 4):
        seen = [i[field] for i in items]
        assert len(set(seen)) == len(seen), f"two menu items share {sorted({x for x in seen if seen.count(x) > 1})}"
    routes = [re.compile(r.replace(r"\/", "/")) for r in re.findall(r"\{ re: /(.+?)/,\s", app)]
    for href, *_ in items:
        if href.startswith("#"):
            assert any(r.match(href) for r in routes), f"{href} opens nothing"
            assert f'h === "{href}"' in app, f"{href} never shows as the current page"


# ------------------------------------------------------------------ family cards


def test_family_cards_parse_only_the_configs_they_show(tmp_path, monkeypatch):
    """The tree holds well over a thousand configs; the page lists about sixty."""
    root = tmp_path / "repo"
    typ = root / "examples/typologies"
    typ.mkdir(parents=True)
    (root / "runs").mkdir()
    for name in ("shown", "variant_1", "variant_2"):
        (typ / f"{name}.yaml").write_text(yaml.safe_dump({"name": name, "family": "OSSE", "bounds": {"L": {"lo": 1, "hi": 2}}}))
    (root / "examples/catalog.yaml").write_text(yaml.safe_dump({"entries": [
        {"name": "shown", "config": "typologies/shown.yaml", "group": "classical", "symmetry": "hv"}]}))
    monkeypatch.setenv("HORNLAB_GUI_NO_DISK_CACHE", "1")
    monkeypatch.setattr(D, "_config_seed_materializes", lambda p: True)
    monkeypatch.setattr(D, "_SEED_GATE_CACHE", {})
    read = []
    real = D._yaml_load
    monkeypatch.setattr(D, "_yaml_load", lambda text: (read.append(text), real(text))[1])
    [row] = D.typologies(root, root / "runs")
    assert row["name"] == "shown" and row["n_knobs"] == 1 and row["config"] == "examples/typologies/shown.yaml"
    assert not any("variant_" in t for t in read)
    full = {c["name"]: c for c in D.list_configs(root)}
    assert set(full) == {"shown", "variant_1", "variant_2"}                      # the full listing is unchanged
    assert D.list_configs(root, only={"typologies/shown.yaml"}) == [full["shown"]]


def test_a_family_card_draws_the_same_section_as_the_design_payload(tmp_path):
    from tests.test_gui_perf_snapshot import _mk_run
    run = _mk_run(tmp_path / "runs", "20261026T010000Z-screen-aaaaaa", "cell_one", 9.0, "bbbbbbbbbbbb")
    section = D._best_profile(tmp_path / "runs", run.name)
    assert section and section["h"] and D.clean(section) == D.design_curves(run, "bbbbbbbbbbbb")["profile"]
    assert D._best_profile(tmp_path / "runs", "20261026T010000Z-screen-ffffff") is None
    assert D._best_profile(tmp_path / "runs", None) is None


def test_remembered_config_text_cannot_be_changed_by_a_caller_or_outlive_an_edit(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("a: {b: 1}\n")
    first = D._yaml_load(p.read_text())
    first["a"]["b"] = 99
    assert D._yaml_load(p.read_text()) == {"a": {"b": 1}}
    p.write_text("a: {b: 2}\n")
    assert D._yaml_load(p.read_text()) == {"a": {"b": 2}}
    with pytest.raises(yaml.YAMLError):
        D._yaml_load("a: [")


def test_search_box_module():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/jump_box.mjs` where it is")
    r = subprocess.run([node, str(ROOT / "tests/jump_box.mjs")], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, cwd=str(ROOT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout.strip().splitlines()[-1]) == "jump box ok"
