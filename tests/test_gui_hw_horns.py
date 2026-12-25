"""One horn list for the speaker pages (``/api/hw/horns``): any solved horn, by name, code or star (2026-12-24)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

import pytest

from hornlab_search.explorer import query as Q
from hornlab_search.gui import data_hw_horns as H
from tests.test_explorer_live import _api, _get
from tests.test_gui_jump import archive  # noqa: F401 - the same small archive: two horns, one of them starred

ROOT = Path(__file__).resolve().parents[1]
RUN = "runs/20261126T010000Z-screen-aaaaaa"
A, B = (f"{RUN}/designs/{c * 12}" for c in "ab")


def _keys(body):
    return {g["label"]: [r["key"] for r in g["rows"]] for g in body["groups"]}


def test_the_list_opens_on_starred_horns_and_finds_others_by_name_and_code(archive):  # noqa: F811
    with _api(archive) as (base, _app):
        code, body = _get(f"{base}/api/hw/horns?q=")
        assert code == 200 and _keys(body)["Starred"] == [B]      # the starred horn whose run is elsewhere is left out
        row = body["groups"][0]["rows"][0]
        assert row["favorite"] == "FAV-001 here" and row["name"] == "first_try" and row["has_curves"]
        assert row["home"]["h_deg"] == pytest.approx(80) and row["home"]["v_deg"] == pytest.approx(50)
        assert row["load_swing_db"] is None                       # no throat load stored: unknown, never 0
        assert A in _keys(_get(f"{base}/api/hw/horns?q=aaaa")[1])["Design code"]
        assert any(k.startswith("Runs") for k in _keys(_get(f"{base}/api/hw/horns?q=first_try")[1]))
        assert _get(f"{base}/api/hw/horns?q=a")[1]["groups"] == []


def test_a_named_horn_is_that_horn_or_an_error_never_a_namesake(archive):  # noqa: F811
    with _api(archive) as (base, _app):
        ask = lambda h: _get(f"{base}/api/hw/horns?horn={quote(h, safe='')}")  # noqa: E731
        assert ask(A)[1]["horn"]["key"] == A and ask("a" * 12)[1]["horn"]["key"] == A
        assert ask("runs/elsewhere/designs/" + "a" * 12)[0] == 404
        assert ask("not-a-code")[0] == 400


def test_speaker_pages_start_on_a_starred_horn_and_keep_the_pinned_index(archive):  # noqa: F811
    from hornlab_search.gui.favorites import load_favorites
    snap = Q.load_snapshot(archive)
    assert H.default_horn(snap, load_favorites(archive)["favorites"]) == B
    assert H.default_horn(snap, []) in (A, B)                     # nothing starred: the steadiest one
    with _api(archive) as (base, _app):
        assert _get(f"{base}/api/hw/horns?q=&gen={snap.generation}")[1]["generation"] == snap.generation
        assert _get(f"{base}/api/hw/horns?q=&gen=20200101T000000Z-aaaaaaaaaa")[0] in (400, 404)


def test_an_unreadable_favorites_file_is_named_not_silently_empty(archive):  # noqa: F811
    (archive / "docs/favorites/FAVORITES.yaml").write_text("favorites: [", encoding="utf-8")
    with _api(archive) as (base, _app):
        assert [u["label"] for u in _get(f"{base}/api/hw/horns?q=first")[1]["unavailable"]] == ["Starred"]


def test_horn_picker_module():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/horn_picker.mjs` where it is")
    r = subprocess.run([node, str(ROOT / "tests/horn_picker.mjs")], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, cwd=str(ROOT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout.strip().splitlines()[-1]) == "horn picker ok"
