"""Live index (WP2, plan 2026-12-08): states, accounting, determinism, one writer, live reads.

These tests build a synthetic ``runs/`` tree so they never touch the real solve library. The
builder's own snapshot tests live in ``test_explorer.py``.
"""
from __future__ import annotations

import contextlib
import json
import os
import socket
import sqlite3
import threading
import time
from pathlib import Path

import pytest

from hornlab_search.explorer import live

FULL_FREQS = [250.0, 400.0, 700.0, 900.0, 1200.0, 1600.0, 2500.0, 4000.0, 6300.0, 8000.0]
SHORT_FREQS = [1600.0, 2500.0, 4000.0, 6300.0, 8000.0]


def _metrics(freqs, *, bh=None, bv=None, di=None, n_multilobe=0):
    n = len(freqs)
    return {
        "freqs_hz": freqs,
        "bw_h_deg": bh if bh is not None else [80.0] * n,
        "bw_v_deg": bv if bv is not None else [50.0] * n,
        "di_db": di if di is not None else [10.0] * n,
        "on_axis_db": [0.0] * n,
        "ripple_h_db": [0.0] * n,
        "ripple_v_db": [0.0] * n,
        "z_throat_real": [1.0] * n,
        "di_source": "balloon",
        "scalars": {"n_multilobe_h": n_multilobe, "n_multilobe_v": 0, "di_mean_db": 10.0},
    }


def _design(root: Path, tier: str, h: str, *, freqs=FULL_FREQS, metrics=True, status_ok=True,
            bh=None, nd_ok=True, nd_error=None, mesh_hash="mesh01", solve_hash="solve01"):
    d = root / "runs" / tier / "designs" / h
    d.mkdir(parents=True, exist_ok=True)
    if metrics:
        (d / "metrics.json").write_text(json.dumps(_metrics(freqs, bh=bh)), encoding="utf-8")
    (d / "mesh_meta.json").write_text(json.dumps({
        "result": {"bbox_m": [-0.25, -0.195, 0.0, 0.25, 0.195, 0.289]},
        "mesher_config": {"mode": "freestanding"},
    }), encoding="utf-8")
    (d / "status.json").write_text(json.dumps(
        {"ok": status_ok, "error": "" if status_ok else "solve diverged",
         "size_feasibility": {"surface_scope": "freestanding"}}), encoding="utf-8")
    return d


def _tier(root: Path, name: str, design_rows, *, status="finished", brief="home_80x50_pm5",
          radius=18.0, cap="auto", distance=10.0):
    t = root / "runs" / name
    (t / "designs").mkdir(parents=True, exist_ok=True)
    (t / "run.json").write_text(json.dumps({
        "run_id": name, "config_name": name, "family": "FREEFORM", "mode": "screen",
        "objective_version": 11, "status": status, "brief": None,
    }), encoding="utf-8")
    (t / "config.yaml").write_text(
        "name: {n}\nfamily: FREEFORM\nbrief:\n  name: {b}\n  driver:\n    exit_radius_mm: {r}\n"
        "  source:\n    cap: {c}\n  symmetry: hv\nsolve:\n  distance_m: {d}\n"
        .format(n=name, b=brief, r=radius, c=cap, d=distance), encoding="utf-8")
    lines = [json.dumps({"design_hash": h, "mesh_hash": mh, "solve_hash": sh, "ok": ok,
                         "error": err, "objective": 5.0, "bbox_m": [-0.25, -0.195, 0.0, 0.25, 0.195, 0.289]})
             for (h, mh, sh, ok, err) in design_rows]
    (t / "search.ndjson").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return t


def _rows_for(names, *, ok=True, error=None):
    return [(n, "mesh01", "solve01", ok, error) for n in names]


def _open(root: Path, tmp: Path, **kw):
    return live.LiveIndex(root, db_path=tmp / "live.db", **kw)


def _content(db: Path) -> list:
    con = sqlite3.connect(str(db))
    try:
        return con.execute(
            "SELECT key, state, coalesce(dup_of,''), coalesce(metrics_sha,''), coalesce(dims_json,''), "
            "coalesce(scalars_json,''), coalesce(native_j,''), coalesce(method,''), coalesce(brief_name,'') "
            "FROM occurrences ORDER BY key").fetchall()
    finally:
        con.close()


def test_accounting_partitions_every_folder(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["good", "short", "missing", "bad", "blocked"]))
    _design(root, "t1", "good")
    _design(root, "t1", "short", freqs=SHORT_FREQS)
    _design(root, "t1", "missing", metrics=False)
    _design(root, "t1", "bad", metrics=False, status_ok=False)
    d = _design(root, "t1", "blocked", metrics=False, status_ok=False)
    (d / "status.json").write_text(json.dumps(
        {"ok": False, "error": "invalid_geometry: generator: beak folds the lip back"}), encoding="utf-8")

    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        acc = idx.accounting()
        assert acc["counts"] == {"scorable": 1, "band_short": 1, "duplicate": 0, "no_metrics": 1,
                                 "refused": 1, "failed": 1, "pending": 0, "error": 0}
        assert acc["total"] == 5
        assert acc["reasons"]["band_short"]  # every state carries a reason
        assert acc["reasons"]["failed"]
        assert any("invalid_geometry" in r for r in acc["reasons"]["refused"])


def test_pending_then_finished(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]), status="running")
    _design(root, "t1", "h1", metrics=False)

    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
        assert idx.accounting()["counts"]["pending"] == 1
        # the solve finishes: metrics.json appears without the parent folder's mtime changing twice
        d = root / "runs" / "t1" / "designs" / "h1"
        (d / "metrics.json").write_text(json.dumps(_metrics(FULL_FREQS)), encoding="utf-8")
        (root / "runs" / "t1" / "run.json").write_text(json.dumps({
            "run_id": "t1", "config_name": "t1", "family": "FREEFORM", "mode": "screen",
            "objective_version": 11, "status": "finished", "brief": None,
        }), encoding="utf-8")
        rep = idx.sweep(level="active")
        assert rep["pending_checked"] == 1
        assert idx.accounting()["counts"]["scorable"] == 1


def test_duplicate_folding_and_response_conflict(tmp_path):
    root = tmp_path / "repo"
    # A physical solve is (design, mesh, solve) hash, not a folder: the same design solved in two
    # tiers is one physical response. Three tiers carry the same design hash, one with other curves.
    _tier(root, "t1", _rows_for(["a"]))
    _tier(root, "t1/verify", _rows_for(["a"]))
    _tier(root, "t2", _rows_for(["a"]))
    _design(root, "t1", "a")
    _design(root, "t1/verify", "a")                                   # identical bytes -> duplicate
    _design(root, "t2", "a", bh=[70.0] * len(FULL_FREQS))             # same id, other curves -> conflict

    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        states = dict(idx.con.execute("SELECT key, state FROM occurrences"))
        assert states["runs/t1/designs/a"] == "scorable"
        assert states["runs/t1/verify/designs/a"] == "duplicate"
        assert states["runs/t2/designs/a"] == "scorable"
        assert idx.con.execute("SELECT dup_of FROM occurrences WHERE key='runs/t1/verify/designs/a'"
                               ).fetchone()[0] == "runs/t1/designs/a"
        assert idx.con.execute("SELECT COUNT(*) FROM occurrences WHERE response_conflict=1").fetchone()[0] == 3


def test_one_writer(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    with _open(root, tmp_path):
        with pytest.raises(live.LiveIndexBusy):
            live.LiveIndex(root, db_path=tmp_path / "live.db").open()
        # readers do not need the writer lock
        ro = live.LiveIndex(root, db_path=tmp_path / "live.db").open(writable=False)
        ro.close()


def test_interrupted_sweep_rebuilds_to_the_same_content(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    names = [f"h{i:02d}" for i in range(5)]
    _tier(root, "t1", _rows_for(names))
    for n in names:
        _design(root, "t1", n)

    clean = tmp_path / "clean"
    clean.mkdir()
    with _open(root, clean) as idx:
        idx.sweep(level="full")
    expected = _content(clean / "live.db")

    real = live.LiveIndex._upsert
    monkeypatch.setattr(live, "BATCH", 1)
    # twenty kills at different points, as the plan's acceptance asks
    for i in range(20):
        k = 1 + (i % 5)
        crash = tmp_path / f"crash{i:02d}"
        crash.mkdir()
        calls = {"n": 0}

        def flaky(self, rows, trow, k=k, calls=calls):
            calls["n"] += 1
            if calls["n"] == k:
                raise RuntimeError(f"simulated kill before batch {k}")
            return real(self, rows, trow)

        monkeypatch.setattr(live.LiveIndex, "_upsert", flaky)
        try:
            with _open(root, crash) as idx:
                idx.sweep(level="full")
        except RuntimeError:
            pass
        monkeypatch.setattr(live.LiveIndex, "_upsert", real)
        with _open(root, crash) as idx:
            idx.sweep(level="full")
            assert idx.accounting()["counts"]["scorable"] == 5
        assert _content(crash / "live.db") == expected, f"content differs after kill at batch {k}"


def test_revision_changes_only_with_content(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    with _open(root, tmp_path) as idx:
        r1 = idx.sweep(level="folders")["revision"]
        r2 = idx.sweep(level="folders")["revision"]
        assert r1 == r2
        assert idx.status(since_revision=r1 - 1)["new_since_revision"] == 1
        _tier(root, "t2", _rows_for(["h2"]))
        _design(root, "t2", "h2")
        r3 = idx.sweep(level="folders")["revision"]
        assert r3 == r1 + 1
        assert idx.status(since_revision=r1)["new_since_revision"] == 1


def test_active_pending_nested_prefix_and_unchanged_tier_writes(tmp_path, monkeypatch):
    from hornlab_search.explorer import archive

    root = tmp_path / "repo"
    parent = _tier(root, "old", _rows_for(["complete"]))
    nested = _tier(root, "old/verify", _rows_for(["pending"]), status="running")
    unrelated = _tier(root, "oldish", _rows_for(["complete"]))
    _design(root, "old", "complete")
    pending = _design(root, "old/verify", "pending", metrics=False)
    _design(root, "oldish", "complete")
    monkeypatch.setattr(archive, "discover_tiers", lambda *_: [parent, nested, unrelated])
    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
        old = time.time() - live.ACTIVE_WINDOW_S - 10
        for tier in (parent, nested, unrelated):
            os.utime(tier, (old, old))
        calls = []
        real = idx._upsert_tier
        monkeypatch.setattr(idx, "_upsert_tier", lambda row: (calls.append(row["tier_root"]), real(row))[1])
        rev = idx.revision()
        report = idx.sweep(level="active")
        assert report["tiers"] == 2  # parent prefix and nested owner, not oldish
        assert report["pending_checked"] == 1
        assert calls == []
        assert idx.revision() == rev
        (pending / "metrics.json").write_text(json.dumps(_metrics(FULL_FREQS)), encoding="utf-8")
        report = idx.sweep(level="active")
        assert report["changed"] == 1
        assert idx.con.execute("SELECT state FROM occurrences WHERE key=?",
                               ("runs/old/verify/designs/pending",)).fetchone()[0] != "pending"


def test_folder_sweep_refreshes_tier_and_discovers_new_design(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    tier = _tier(root, "t1", _rows_for(["first"]))
    _design(root, "t1", "first")
    monkeypatch.setattr(live, "_utc", lambda: "2026-01-01T00:00:00Z")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
        before = idx.con.execute(
            "SELECT config_sha, designs_mtime_ns FROM tiers WHERE tier_root='runs/t1'"
        ).fetchone()
        calls = []
        real = idx._upsert_tier
        monkeypatch.setattr(idx, "_upsert_tier", lambda row: (calls.append(row["tier_root"]), real(row))[1])
        idx.sweep(level="active")
        assert calls == []

        run_path = tier / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        run.update(status="running", algorithm="cma")
        run_path.write_text(json.dumps(run), encoding="utf-8")
        config = tier / "config.yaml"
        config.write_text(config.read_text(encoding="utf-8").replace("home_80x50_pm5", "updated_brief"),
                          encoding="utf-8")
        _design(root, "t1", "second")
        designs = tier / "designs"
        os.utime(designs, ns=(before[1] + 2_000_000_000, before[1] + 2_000_000_000))
        monkeypatch.setattr(live, "_utc", lambda: "2026-01-02T00:00:00Z")
        report = idx.sweep(level="folders")
        row = idx.con.execute(
            "SELECT run_status, brief_name, method, method_source, config_sha, designs_mtime_ns, updated_utc "
            "FROM tiers WHERE tier_root='runs/t1'"
        ).fetchone()
        assert row[:4] == ("running", "updated_brief", "run_algorithm:cma", "run.json.algorithm")
        assert row[4] != before[0]
        assert row[5] == designs.stat().st_mtime_ns and row[5] != before[1]
        assert row[6] == "2026-01-02T00:00:00Z"
        assert calls == ["runs/t1"]
        assert report["new"] == 1
        assert idx.con.execute("SELECT state FROM occurrences WHERE key=?",
                               ("runs/t1/designs/second",)).fetchone() is not None


def test_brief_identity_comes_from_config_yaml(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]), brief="proposed_home700_pm5", radius=18.0, cap="auto")
    _design(root, "t1", "h1")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
        row = idx.con.execute("SELECT brief_name, driver_exit_radius_mm, distance_m "
                              "FROM occurrences").fetchone()
        assert row == ("proposed_home700_pm5", 18.0, 10.0)
        t = idx.con.execute("SELECT brief_name, driver_exit_radius_mm, source_cap, distance_m FROM tiers "
                            "WHERE tier_root='runs/t1'").fetchone()
        assert t == ("proposed_home700_pm5", 18.0, "auto", 10.0)


def test_live_snapshot_serves_the_goal_ranking(tmp_path):
    from hornlab_search.explorer import query

    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["steady", "wobble"]))
    # steady: constant 80/50. wobble: horizontal jumps between 60 and 100 degrees.
    _design(root, "t1", "steady")
    _design(root, "t1", "wobble", bh=[60.0, 100.0, 60.0, 100.0, 60.0, 100.0, 60.0, 100.0, 60.0, 100.0])
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        rev = idx.revision()
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    assert isinstance(snap, query.Snapshot)
    assert snap.generation == f"live-{rev}"
    out = query.run_query(snap, {"sort": "home_fit_deg", "page_size": "10"})
    keys = [r["key"] for r in out["rows"]]
    assert keys[0] == "runs/t1/designs/steady"
    assert "runs/t1/designs/wobble" in keys

def test_live_view_adopts_one_new_revision(tmp_path):
    """The server view keeps answering the held revision and adopts the next one once, on refresh."""
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
    view = live.LiveView(root, db_path=tmp_path / "live.db")
    assert view.current() == (None, None)
    assert view.refresh() is True
    snap, rev = view.current()
    assert rev == 1 and len(snap.obs) == 1
    assert view.refresh() is False            # same revision: no rebuild
    assert view.current()[0] is snap          # the page keeps its object
    _tier(root, "t2", _rows_for(["h2"]))
    _design(root, "t2", "h2")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="folders")
    assert live.revision(root, db_path=tmp_path / "live.db") == 2
    assert view.current()[1] == 1             # not adopted until the view refreshes
    assert view.refresh() is True
    snap2, rev2 = view.current()
    assert rev2 == 2 and len(snap2.obs) == 2

def test_deep_sweep_notices_an_in_place_metrics_change(tmp_path):
    """A rewritten metrics.json with an unchanged folder mtime is caught by the daily deep sweep,
    not by the 60 s folder sweep (that is the plan's measured trade-off)."""
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    q = "SELECT response_digest FROM occurrences WHERE key='runs/t1/designs/h1'"
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        first = idx.con.execute(q).fetchone()[0]
        _design(root, "t1", "h1", bh=[70.0] * len(FULL_FREQS))
        rep = idx.sweep(level="folders")
        assert idx.con.execute(q).fetchone()[0] == first
        assert rep["changed"] == 0
        rep = idx.sweep(level="full")
        assert idx.con.execute(q).fetchone()[0] != first
        assert rep["changed"] == 1


# ------------------------------------------------------------------ hardening (2026-12-09)
# The plan's hardening list: the live route over HTTP (ready, deferred, crashed/index-less), a
# single-flight LiveView that never publishes half a view, seal() through the published reader and
# the DI companion index, and schema/logic migration on a populated database.


def _get(url):
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"null")


@contextlib.contextmanager
def _api(root):
    """A real loopback GUI server: the Explorer live route is exercised over HTTP, not mocked."""
    from http.server import ThreadingHTTPServer

    from hornlab_search.gui.server import App, make_handler

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    app = App(root)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app, port))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", app
    finally:
        httpd.shutdown()
        httpd.server_close()
        if app._live_view is not None:
            app._live_view.stop()


def test_live_route_covers_ready_deferred_and_crashed_index(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    # The server reads the default runs/explorer/live.db, not a private test path.
    with _open(root, root / "runs" / "explorer") as idx:
        idx.sweep(level="full")
        rev = idx.revision()

    with _api(root) as (base, app):
        deadline = time.time() + 30
        while time.time() < deadline and (app._live_view is None
                                          or app._live_view.current()[1] is None):
            time.sleep(0.02)
        code, body = _get(base + "/api/explorer/live")
        assert code == 200 and body["available"] is True
        assert body["folder_total"] == 1 and body["counts"]["scorable"] == 1
        assert body["revision"] == rev
        assert body["view_revision"] == rev          # the ready view announces its revision

        # Deferred: the index is ready but this view has not materialised. The route must report
        # the database truth and a null view, and a query must fall through to the published
        # generation (here: none, so an honest 404) rather than serve an empty live result.
        app._live_view.stop()
        app._live_view = live.LiveView(root)
        code, body = _get(base + "/api/explorer/live")
        assert code == 200 and body["available"] is True
        assert body["view_revision"] is None and body["view_error"] is None
        assert _get(base + "/api/explorer/query?page_size=5")[0] == 404

    empty = tmp_path / "empty"
    empty.mkdir()
    with _api(empty) as (base, _app):
        code, body = _get(base + "/api/explorer/live")
        assert code == 200 and body["available"] is False
        assert "no live index" in body["reason"]

    bad = tmp_path / "bad"
    (bad / "runs" / "explorer").mkdir(parents=True)
    (bad / "runs" / "explorer" / "live.db").write_bytes(b"not a sqlite database")
    with _api(bad) as (base, _app):
        code, body = _get(base + "/api/explorer/live")
        assert code == 200 and body["available"] is False
        assert "unreadable" in body["reason"]


def test_live_view_is_single_flight_and_publishes_whole(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")

    view = live.LiveView(root, db_path=tmp_path / "live.db")
    entered, gate = threading.Event(), threading.Event()
    calls = {"n": 0}
    real = live.snapshot

    def blocking(*a, **k):
        calls["n"] += 1
        entered.set()
        assert gate.wait(30)
        return real(*a, **k)

    monkeypatch.setattr(live, "snapshot", blocking)
    results = []

    def worker():
        results.append(view.refresh())

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    assert entered.wait(30)
    deadline = time.time() + 30
    while time.time() < deadline and len(results) < 7:
        time.sleep(0.01)
    assert len(results) == 7, "the other refreshers must return while one materialisation is in flight"
    assert view.current() == (None, None), "nothing is published before the snapshot is whole"
    gate.set()
    for t in threads:
        t.join(30)
    assert calls["n"] == 1, "exactly one materialisation"
    assert results.count(True) == 1
    snap, rev = view.current()
    assert rev == 1 and snap.generation == f"live-{rev}" and len(snap.obs) == 1


def test_seal_round_trip_through_the_reader_and_di_index(tmp_path):
    from hornlab_search.design_intelligence import index_build
    from hornlab_search.explorer import query

    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    out = root / "runs" / "explorer"
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        man = idx.seal(ledger_dir=None, out_dir=out)
        st = idx.status()
        assert st["sealed_generation"] == man["generation"]
        assert st["sealed_revision"] == str(idx.revision())

    snap = query.load_snapshot(root, generation=man["generation"])
    assert snap.generation == man["generation"] and len(snap.obs) == 1
    di = index_build.build(root, man["generation"], workers=1)
    assert di["generation"] == man["generation"]
    assert di["counts"]["occurrences"] == 1

    ro = live.LiveIndex(root, db_path=tmp_path / "live.db").open(writable=False)
    try:
        assert ro.status()["sealed_generation"] == man["generation"]
    finally:
        ro.close()


def test_logic_bump_forces_a_full_reread_and_keeps_content(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1", "h2"]))
    _design(root, "t1", "h1")
    _design(root, "t1", "h2")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        rev = idx.revision()
    before = _content(tmp_path / "live.db")

    monkeypatch.setattr(live, "LIVE_LOGIC", live.LIVE_LOGIC + ";test-bump")
    with _open(root, tmp_path) as idx:
        rep = idx.sweep(level="folders")
        assert rep["changed"] == 2                  # every row was re-read under the new rule
        assert rep["revision"] == rev               # same content: no new revision
        assert idx._get_meta("logic") == live.LIVE_LOGIC
    assert _content(tmp_path / "live.db") == before


def test_schema_adds_missing_columns_on_a_populated_db(tmp_path):
    root = tmp_path / "repo"
    _tier(root, "t1", _rows_for(["h1"]))
    _design(root, "t1", "h1")
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
    before = _content(tmp_path / "live.db")

    con = sqlite3.connect(str(tmp_path / "live.db"))
    try:
        con.execute("ALTER TABLE occurrences DROP COLUMN sig_deep")
        con.execute("ALTER TABLE tiers DROP COLUMN designs_mtime_ns")
        con.commit()
    finally:
        con.close()

    with _open(root, tmp_path) as idx:
        cols = {r[1] for r in idx.con.execute("PRAGMA table_info(occurrences)")}
        tcols = {r[1] for r in idx.con.execute("PRAGMA table_info(tiers)")}
        assert "sig_deep" in cols and "designs_mtime_ns" in tcols
        idx.sweep(level="full")
        assert idx.accounting()["counts"]["scorable"] == 1
    assert _content(tmp_path / "live.db") == before
