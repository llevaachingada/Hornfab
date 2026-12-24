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
            bh=None, nd_ok=True, nd_error=None, mesh_hash="mesh01", solve_hash="solve01",
            response=None):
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
    if response is not None:
        # The published fixture's own format-true writer: one npz writer in the repo's tests.
        # ``response={"freqs": [...]}`` writes the stored response on another grid than metrics.json.
        from test_explorer import _write_response
        resp = dict(response)
        rf = resp.pop("freqs", list(freqs))
        _write_response(d / "response.npz", list(rf), **resp)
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
                         "error": err, "objective": 5.0, "quadrants": "1234",
                         "bbox_m": [-0.25, -0.195, 0.0, 0.25, 0.195, 0.289]})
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


# --------------------------------------------------- live feature parity (WP3+, features-v1)
#
# The live snapshot must answer every response-derived filter exactly as a published generation
# does. These tests build one synthetic root and read it both ways: the builder's own scan/derive
# path and the live index, then compare what a query returns.

def _rz(n: int, ramp) -> list[float]:
    """A throat resistance ramp padded with 1.0 to the grid's bin count."""
    return list(ramp) + [1.0] * (n - len(ramp))


def _feature_fixture(root: Path, tier: str = "t1", freqs=None, extras: bool = False):
    """Three real-response horns: a detached lobe, a censored main lobe and a clean narrowing horn.

    Distinct mesh/solve hashes keep them three physical solves (no duplicate folding); the metric
    curves differ per horn so the corridor and lobe filters genuinely discriminate.

    ``extras=True`` adds the two row kinds whose published ``features`` block is ``None``: the same
    physical solve stored again in another tier (identical bytes -> folded duplicate) and a folder
    that failed before ``metrics.json`` (excluded, no response). Parity of ``dedup=false`` /
    ``evidence=all`` is only meaningful with them present.
    """
    freqs = list(FULL_FREQS if freqs is None else freqs)
    n = len(freqs)
    names = ("lobed", "censored", "clean")
    _tier(root, tier, [(h, "mesh01", f"solve-{h}", True, None) for h in names])
    # A: a 40-deg main lobe plus a -3 dB lobe at 70 deg -> a level outside the main lobe above -6 dB.
    _design(root, tier, "lobed", freqs=freqs, bh=[80.0] * n,
            response={"half_deg": 20.0, "side": (70.0, -3.0), "re_z": _rz(n, [0.3, 0.5, 0.8, 0.9])})
    # B: the main lobe is wider than the +-90 deg cut -> censored (a 180-deg lower bound), loads late.
    _design(root, tier, "censored", freqs=freqs, bh=[180.0] * n,
            response={"half_deg": 200.0, "re_z": _rz(n, [0.2, 0.2, 0.3, 0.8, 0.9, 0.9])})
    # C: a clean 75-deg main lobe, DI narrowing with frequency, loaded from the lowest bin.
    _design(root, tier, "clean", freqs=freqs, bh=[75.0] * n,
            response={"half_deg": 37.5, "di_half": [max(60.0 - 6.0 * i, 15.0) for i in range(n)],
                      "re_z": _rz(n, [0.9, 1.0])})
    if extras:
        # The same design/solve hash and identical bytes in a second tier: one physical response,
        # so the later key folds into a duplicate on both the builder's scan and the live sweep.
        _tier(root, "t2", [("censored", "mesh01", "solve-censored", True, None)])
        _design(root, "t2", "censored", freqs=freqs, bh=[180.0] * n,
                response={"half_deg": 200.0, "re_z": _rz(n, [0.2, 0.2, 0.3, 0.8, 0.9, 0.9])})
        # A solve that failed before metrics.json: excluded, and no response to derive from.
        _design(root, tier, "broken", freqs=freqs, metrics=False, status_ok=False)
    return [f"runs/{tier}/designs/{h}" for h in names]


def test_live_snapshot_grids_carry_feature_arrays(tmp_path):
    import numpy as np

    root = tmp_path / "repo"
    keys = _feature_fixture(root)
    with _open(root, tmp_path) as idx:
        rep = idx.sweep(level="full")
        stored = idx.con.execute(
            "SELECT COUNT(*) FROM occurrences WHERE features_blob IS NOT NULL").fetchone()[0]
        assert stored == 3 and rep["features_derived"] == 3 and rep.get("features_refused") == 0
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    for key in keys:
        o = snap.obs[snap.by_key[key]]
        assert o["features"]["status"] == "ok"
        assert set(o["features"]) == set(live._OBS_FEATURE_KEYS)
        assert o["features"]["distance_m"] == 2.0 and o["features"]["source_motion"] == "normal"
        gid, _pos = snap.row_grid[snap.by_key[key]]
        g = snap.grids[gid]
        assert set(live.FEATURE_ARRAYS) <= set(g)
        row = int(np.nonzero(g["rows"] == snap.by_key[key])[0][0])
        # every array the published generation stores is finite where derival produced values
        assert np.isfinite(g["ml_h"][row]).all() and np.isfinite(g["ml_v"][row]).all()
        assert np.isfinite(g["fdi"][row]).all() and np.isfinite(g["re_z"][row]).all()
    # the censored horn carries the censoring flag, the clean one does not
    for key, cens in ((keys[1], 1.0), (keys[2], 0.0)):
        gid, _pos = snap.row_grid[snap.by_key[key]]
        row = int(np.nonzero(snap.grids[gid]["rows"] == snap.by_key[key])[0][0])
        assert (snap.grids[gid]["ml_h_cens"][row] == cens).all()


_BAND = {"band_lo": "1000", "band_hi": "8000"}


def test_live_and_published_agree_on_every_filter(tmp_path):
    from hornlab_search.explorer import build as B
    from hornlab_search.explorer import query as Q

    root = tmp_path / "repo"
    _feature_fixture(root, extras=True)
    man = B.build(root, None, Path("runs/explorer"), features=True, feature_workers=1)
    published = Q.Snapshot(Path(man["path"]))
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
    lv = live.snapshot(root, db_path=tmp_path / "live.db")

    # The comparability table a conv= query is validated against, and the recorded distances a
    # distance= query is validated against: both are meta-level and must match, not just the counts.
    assert lv.meta["conventions"] == published.meta["conventions"]
    assert lv.distances == published.distances
    # A folded duplicate and an excluded row carry no features block at all in a published
    # generation; the live snapshot must not hand the distance/source/conv filters a value there.
    for key in ("runs/t2/designs/censored", "runs/t1/designs/broken"):
        assert lv.obs[lv.by_key[key]]["features"] is None
        assert published.obs[published.by_key[key]]["features"] is None
    (conv_key,) = published.meta["conventions"]

    queries = [
        {},
        {"sort": "home_fit_deg"},
        {"sort": "load_swing_db", "load_swing_max": "6"},
        dict(_BAND, width_basis="main_lobe", h_lo="60", h_hi="90", sort="corridor_worst_dev"),
        dict(_BAND, max_outside_db="-6", sort="outside_peak_db"),
        {"load_onset_max": "800", "load_threshold": "0.7", "load_dwell": "2",
         "sort": "loading_onset_hz"},
        {"size_basis": "recorded_scope", "sort": "width_mm"},
        {"distance": "2", "source_motion": "normal", "sort": "width_mm"},
        dict(_BAND, h_lo="60", h_hi="90", rank="pref", pref=["corridor_wfrac:1:0.05:2"]),
        {"conv": conv_key, "sort": "width_mm"},
        {"distance": "2", "source_motion": "normal", "dedup": "false", "sort": "width_mm"},
        {"evidence": "all", "dedup": "false", "sort": "width_mm"},
    ]
    for params in queries:
        p = dict(params, page_size="200")
        a = Q.run_query(published, dict(p))
        b = Q.run_query(lv, dict(p))
        for k in ("total", "eligible", "ranked", "unknown", "excluded"):
            assert b["counts"][k] == a["counts"][k], f"{k} differs for {params}: {a['counts']} vs {b['counts']}"
        assert [r["key"] for r in b["rows"]] == [r["key"] for r in a["rows"]], f"ranked order differs for {params}"


_FEATURE_FILTERS = [
    dict(_BAND, width_basis="main_lobe", h_lo="60", h_hi="90"),
    dict(_BAND, max_outside_db="-6"),
    dict(_BAND, max_balloon_outside_db="-3"),
    {"load_onset_max": "800", "load_threshold": "0.7", "load_dwell": "2"},
    {"size_basis": "recorded_scope"},
    {"distance": "2", "source_motion": "normal"},
]


def test_live_feature_filter_does_not_silently_empty(tmp_path):
    from hornlab_search.explorer import query as Q

    root = tmp_path / "repo"
    _feature_fixture(root)
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    for params in _FEATURE_FILTERS:
        r = Q.run_query(snap, dict(params, sort="width_mm", page_size="200"))
        c = r["counts"]
        assert c["eligible"] + c["unknown"] + c["excluded"] == c["total"], f"{params}: {c}"
        # This fixture derives DI, main-lobe, detached-lobe and Re(z) on every horn, so a filter that
        # reports "unknown" here means the arrays did not arrive - not that the horn lacks them.
        assert c["unknown"] == 0, f"{params}: {r['unknown_reasons']}"
        assert c["eligible"] > 0, f"{params}: a passing fixture must keep at least one horn"


def test_live_band_short_rows_are_unknown_not_excluded(tmp_path):
    from hornlab_search.explorer import query as Q

    root = tmp_path / "repo"
    short = [250.0, 400.0, 700.0, 900.0, 1200.0, 1600.0, 2500.0, 4000.0, 6300.0]
    _feature_fixture(root, freqs=short)
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        states = [r[0] for r in idx.con.execute("SELECT DISTINCT state FROM occurrences")]
        assert states == ["band_short"]
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    assert all(o["features"]["status"] == "ok" for o in snap.obs)

    corridor = Q.run_query(snap, dict(_BAND, h_lo="60", h_hi="90", sort="corridor_worst_dev"))
    assert corridor["counts"]["unknown"] == corridor["counts"]["total"] == 3
    assert corridor["counts"]["excluded"] == 0 and corridor["counts"]["eligible"] == 0
    assert "corridor: insufficient frequency support or invalid curve" in corridor["unknown_reasons"]
    why = Q.run_query(snap, dict(_BAND, h_lo="60", h_hi="90", show="unknown", page_size="200"))
    assert all("does not span 1000-8000 Hz" in r["corridor"]["reason"] for r in why["rows"])

    plain = Q.run_query(snap, {"sort": "width_mm", "page_size": "200"})
    assert plain["counts"]["unknown"] == 0 and plain["counts"]["eligible"] == 3


def test_feature_blob_round_trip_and_dedup_masking(tmp_path):
    import numpy as np

    from hornlab_search.explorer.features import derive

    root = tmp_path / "repo"
    n = len(FULL_FREQS)
    # A physical solve is (design, mesh, solve) hash, not a folder: the same design stored in two
    # tiers with identical bytes is one physical response, so the later key folds into a duplicate.
    _tier(root, "t1", [("dup", "mesh01", "solve01", True, None)])
    _tier(root, "t2", [("dup", "mesh01", "solve01", True, None)])
    for tier in ("t1", "t2"):
        _design(root, tier, "dup", bh=[75.0] * n,
                response={"half_deg": 37.5, "di_half": [max(60.0 - 6.0 * i, 15.0) for i in range(n)],
                          "re_z": _rz(n, [0.9, 1.0])})
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        dup = idx.con.execute("SELECT key, dup_of FROM occurrences WHERE dup_of IS NOT NULL").fetchall()
        assert dup == [("runs/t2/designs/dup", "runs/t1/designs/dup")]
        blob, meta = idx.con.execute(
            "SELECT features_blob, features_json FROM occurrences "
            "WHERE key='runs/t1/designs/dup'").fetchone()
    meta = json.loads(meta)
    assert meta["arrays"] == list(live.FEATURE_ARRAYS) and meta["n_freqs"] == n
    assert meta["freqs_sha"] and meta["blob_sha"]
    decoded = live._decode_features(bytes(blob), len(meta["arrays"]), meta["n_freqs"])
    f = derive(root / "runs/t1/designs/dup" / "response.npz")
    assert f["status"] == "ok"
    for i, name in enumerate(live.FEATURE_ARRAYS):
        expect = np.asarray([np.nan if x is None else float(x)
                             for x in (f[live._FEAT_SRC.get(name, name)] or [None] * n)], float)
        assert np.array_equal(decoded[i], expect, equal_nan=True), name

    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    head, copy = snap.by_key["runs/t1/designs/dup"], snap.by_key["runs/t2/designs/dup"]
    gid, _pos = snap.row_grid[head]
    g = snap.grids[gid]
    hrow = int(np.nonzero(g["rows"] == head)[0][0])
    crow = int(np.nonzero(g["rows"] == copy)[0][0])
    for name in live.FEATURE_ARRAYS:
        assert np.isfinite(g[name][hrow]).all(), name
        assert np.isnan(g[name][crow]).all(), name
    assert snap.obs[copy]["features"] is None   # build.py gives a folded duplicate no features block


def test_backfill_is_resumable(tmp_path):
    root = tmp_path / "repo"
    keys = _feature_fixture(root)
    db = tmp_path / "live.db"
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")

    def blobs():
        con = sqlite3.connect(str(db))
        try:
            return dict(con.execute("SELECT key, features_blob FROM occurrences").fetchall())
        finally:
            con.close()

    full = blobs()
    con = sqlite3.connect(str(db))
    try:                                        # pretend half the index predates the feature columns
        con.executemany("UPDATE occurrences SET features_blob=NULL WHERE key=?", [(k,) for k in keys[:2]])
        con.commit()
    finally:
        con.close()

    with _open(root, tmp_path) as idx:
        first = idx.backfill_features()
        assert first["selected"] == 2 and first["derived"] == 2 and first["failed"] == 0
        assert first["batches"] == 1
        second = idx.backfill_features()
        assert second["selected"] == 0 and second["derived"] == 0 and second["batches"] == 0
        assert blobs() == full, "re-derivation must reproduce the same bytes"


def test_live_grid_mismatch_features_are_not_mixed(tmp_path):
    """A response derived on another frequency grid contributes NaN bins, never mixed values.

    build.py's rule (``features`` on a different grid -> ``grid_mismatch``) is mirrored: the stored
    metric curves define the grid, so a response solved on a different grid cannot be laid over it.
    """
    import numpy as np

    root = tmp_path / "repo"
    n = len(FULL_FREQS)
    other = [200.0, 400.0, 800.0, 1600.0, 3150.0, 6300.0]
    _tier(root, "t1", [("mixed", "mesh01", "solve01", True, None)])
    _design(root, "t1", "mixed", bh=[75.0] * n,                  # metrics: FULL_FREQS
            response={"half_deg": 37.5, "freqs": other, "di_half": [40.0] * len(other),
                      "re_z": [1.0] * len(other)})
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        assert idx.con.execute("SELECT COUNT(*) FROM occurrences WHERE features_blob IS NOT NULL"
                               ).fetchone()[0] == 1          # the response itself derived fine
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    o = snap.obs[0]
    assert o["features"]["status"] == "grid_mismatch"
    gid, _pos = snap.row_grid[0]
    g = snap.grids[gid]
    assert len(g["freqs"]) == n
    for name in live.FEATURE_ARRAYS:
        assert np.isnan(g[name][0]).all(), name


def test_live_rows_without_derived_features_say_so(tmp_path):
    """An old row with a response but no stored derivation is ``not_indexed``, never silently "ok"."""
    import numpy as np

    root = tmp_path / "repo"
    _tier(root, "t1", [("with", "mesh01", "solve01", True, None), ("without", "mesh02", "solve02", True, None)])
    _design(root, "t1", "with", response={"half_deg": 37.5})
    _design(root, "t1", "without")                                # metrics only, no response.npz
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
    # The pre-features database: the columns exist but nothing was derived into them.
    con = sqlite3.connect(str(tmp_path / "live.db"))
    try:
        con.execute("UPDATE occurrences SET features_blob=NULL, features_json=NULL")
        con.commit()
    finally:
        con.close()
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    with_idx = snap.by_key["runs/t1/designs/with"]
    f = snap.obs[with_idx]["features"]
    # a row whose features are unknown must not look like a distance/source match
    assert f["status"] == "not_indexed"
    assert f["distance_m"] is None and f["source_motion"] is None
    gid, _pos = snap.row_grid[with_idx]
    row = int(np.nonzero(snap.grids[gid]["rows"] == with_idx)[0][0])
    for name in live.FEATURE_ARRAYS:
        assert np.isnan(snap.grids[gid][name][row]).all(), name
    # the row genuinely without a response says so rather than "not indexed"
    assert snap.obs[snap.by_key["runs/t1/designs/without"]]["features"]["status"] == "missing_response"
    # the backfill fills the one with a stored response and leaves the other alone
    with _open(root, tmp_path) as idx:
        rep = idx.backfill_features()
        assert rep["selected"] == 1 and rep["derived"] == 1
    snap = live.snapshot(root, db_path=tmp_path / "live.db")
    assert snap.obs[snap.by_key["runs/t1/designs/with"]]["features"]["status"] == "ok"
    assert snap.obs[snap.by_key["runs/t1/designs/without"]]["features"]["status"] == "missing_response"


def test_live_published_feature_contract_is_pinned(tmp_path):
    """The live array names and features fields ARE the builder's, not a lookalike that drifts."""
    from hornlab_search.explorer import build as B
    from hornlab_search.explorer import query as Q

    root = tmp_path / "repo"
    _feature_fixture(root)
    man = B.build(root, None, Path("runs/explorer"), features=True, feature_workers=1)
    published = Q.Snapshot(Path(man["path"]))
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
    lv = live.snapshot(root, db_path=tmp_path / "live.db")

    assert live.FEATURE_ARRAYS == B.FEATURE_ARRAYS      # same names, same order (blob layout)
    key = "runs/t1/designs/clean"
    pub_obs, live_obs = published.obs[published.by_key[key]], lv.obs[lv.by_key[key]]
    assert set(pub_obs["features"]) == set(live._OBS_FEATURE_KEYS)
    assert set(live_obs["features"]) == set(pub_obs["features"])
    # every per-grid array the builder publishes for this grid has a live counterpart
    pub_gid, _pos = published.row_grid[published.by_key[key]]
    live_gid, _pos = lv.row_grid[lv.by_key[key]]
    assert set(lv.grids[live_gid]) == set(published.grids[pub_gid])


def test_live_stale_feature_derivation_is_recomputed(tmp_path):
    """A stored derivation is reused across re-reads only while it is today's derivation.

    The deep signature proves the *files* did not change, not that the derivation code did. A row
    written by an older features implementation must be re-derived; an unchanged one is reused
    verbatim (no recompute), which is what keeps a cheap folder sweep cheap.
    """
    root = tmp_path / "repo"
    key = "runs/t1/designs/clean"
    _feature_fixture(root)
    ddir = root / key
    q = "SELECT features_blob, features_json FROM occurrences WHERE key=?"
    with _open(root, tmp_path) as idx:
        idx.sweep(level="full")
        blob, meta = idx.con.execute(q, (key,)).fetchone()
        good = json.loads(meta)
        assert live._reusable_features(meta)
        assert blob is not None and good["schema"] and good["method"] and good["arrays"]

        # 1) an older schema on an otherwise unchanged folder: re-derive, byte-identically.
        #    ``os.utime`` moves only the folder's shallow signature, so this is a re-read that leaves
        #    the deep signature alone - exactly the path that is allowed to reuse a derivation.
        stale = dict(good, schema="explorer-features-v0")
        idx.con.execute("UPDATE occurrences SET features_blob=?, features_json=? WHERE key=?",
                        (b"STALE", json.dumps(stale), key))
        os.utime(ddir, None)
        rep = idx.sweep(level="full")
        assert rep["changed"] == 1 and rep["features_derived"] == 1
        blob2, meta2 = idx.con.execute(q, (key,)).fetchone()
        assert bytes(blob2) == bytes(blob), "the re-derivation must reproduce the stored arrays"
        assert json.loads(meta2) == good, "the re-derivation must reproduce the stored metadata"

        # 2) today's schema: reused verbatim, no derivation at all.
        idx.con.execute("UPDATE occurrences SET features_blob=? WHERE key=?", (b"KEEP", key))
        os.utime(ddir, None)
        rep = idx.sweep(level="full")
        assert rep["changed"] == 1
        assert rep.get("features_derived") is None, "an unchanged derivation must not be recomputed"
        kept = idx.con.execute("SELECT features_blob FROM occurrences WHERE key=?", (key,)).fetchone()[0]
        assert bytes(kept) == b"KEEP"
