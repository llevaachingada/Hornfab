"""GUI freeze fix (2026-12-08, plan D): the seed-shape gate runs in ONE child process.

Acceptance, exercised for real here:

* with a cold cache ``/api/status`` answers within 2 s while the check runs;
* two simultaneous ``/api/configs`` / ``/api/typologies`` requests start exactly ONE check
  (counted fake spawn);
* a crashed child gives a clear message and can be retried;
* the finished check returns the same ``disabled`` answer as the old synchronous path on a
  fixture (real child, real generator march).

Everything is offline: no solver, no GPU, no real catalog tree.
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

from hornlab_search.gui import data as D
from hornlab_search.gui.seed_check import ABANDONED
from hornlab_search.gui.server import App, make_handler

ROOT = Path(__file__).resolve().parents[1]


class _RunningProc:
    """A check that stays in flight (poll -> None) so request latency can be measured."""

    def poll(self):
        return None

    def kill(self):
        pass

    def wait(self, timeout=None):
        return 0


class _ExitedProc:
    """A child that already exited successfully; its result file is written up front."""

    def __init__(self, rc: int = 0):
        self.rc = rc

    def poll(self):
        return self.rc

    def kill(self):
        pass

    def wait(self, timeout=None):
        return self.rc


@pytest.fixture()
def tree(tmp_path, monkeypatch):
    """Synthetic examples tree: one shipped config whose seed materializes, one that cannot."""
    root = tmp_path / "repo"
    ex = root / "examples"
    (ex / "typologies").mkdir(parents=True)
    (root / "runs").mkdir()
    shutil.copytree(ROOT / "examples" / "briefs", ex / "briefs")   # the gate reads the brief
    shutil.copy(ROOT / "examples" / "typologies" / "conical.yaml", ex / "typologies" / "conical_good.yaml")
    (ex / "typologies" / "broken.yaml").write_text("name: broken\nfamily: FREEFORM\n")
    (ex / "catalog.yaml").write_text(
        "entries:\n"
        "- name: conical\n"
        "  config: typologies/conical_good.yaml\n"
        "  group: classical\n"
        "  symmetry: axisymmetric\n")
    monkeypatch.setenv("HORNLAB_GUI_NO_DISK_CACHE", "1")
    D._SEED_GATE_CACHE.clear()
    D._SEED_DISK = None
    D._SEED_DISK_DIRTY = False
    D._seed_check_reset()
    yield root
    D._seed_check_reset()
    D._SEED_GATE_CACHE.clear()
    D._SEED_DISK = None
    D._SEED_DISK_DIRTY = False


def _wait_for_check(timeout: float = 180.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = D.seed_check_status()
        if not st["checking"]:
            return st
        time.sleep(0.1)
    raise AssertionError(f"seed check did not finish within {timeout}s: {D.seed_check_status()}")


def _by_name(rows):
    return {r["name"]: r for r in rows}


# ------------------------------------------------------------------ 1. finished answer == old path


def test_finished_check_returns_the_synchronous_answer(tree):
    """The child runs the same gate, so its ``disabled`` column must equal the old in-line one."""
    root = tree
    sync = {}
    for p in D._config_files(root):
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        sync[raw.get("name") or p.stem] = not D._config_seed_materializes(p)
    assert sync == {"broken": True, "conical": False}           # fixture premise, the real gate

    first = _by_name(D.list_configs(root, defer=True))
    assert {n: r["seed_check"] for n, r in first.items()} == {
        "broken": "checking", "conical": "checking"}            # names at once, no gate in-line
    assert all(r["disabled"] is None for r in first.values())   # unknown, never guessed

    st = _wait_for_check()
    assert st["checking"] is False and st["error"] is None
    done = _by_name(D.list_configs(root, defer=True))
    assert {n: (r["seed_check"], r["disabled"]) for n, r in done.items()} == {
        "broken": ("known", True), "conical": ("known", False)}
    assert {n: r["disabled"] for n, r in done.items()} == sync


def test_a_check_ends_when_the_app_closes(tree):
    """A closed or restarted GUI leaves no check behind: each one held a core and grew past 2 GB."""
    cfg = tree / "examples" / "typologies" / "conical_good.yaml"
    started = D._seed_check_start([{"id": i, "path": str(cfg)} for i in range(200_000)])
    proc = started["proc"]
    try:
        assert proc.poll() is None
        proc.stdin.close()              # what the operating system does when the parent goes away
        assert proc.wait(timeout=90) == ABANDONED
        assert not started["result"].exists()
    finally:
        proc.kill()
        proc.wait(timeout=10)
        shutil.rmtree(started["workdir"], ignore_errors=True)


# ------------------------------------------------------------------ 2. single flight


def test_two_simultaneous_requests_start_one_check(tree, monkeypatch):
    root = tree
    starts: list[list[dict]] = []

    def fake_start(items):
        starts.append(list(items))
        return {"proc": _RunningProc(), "result": Path("unused.json"),
                "stderr": Path("unused.log"), "workdir": None}

    monkeypatch.setattr(D, "_seed_check_start", fake_start)
    barrier = threading.Barrier(2)

    def call():
        barrier.wait()
        D.list_configs(root, defer=True)

    threads = [threading.Thread(target=call) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert not any(t.is_alive() for t in threads)
    assert len(starts) == 1, f"two simultaneous requests started {len(starts)} checks"
    assert len(starts[0]) == 2                     # one check covering both pending configs
    assert D.seed_check_status()["checking"] is True


# ------------------------------------------------------------------ 3. crash + retry


def test_crashed_child_is_a_clear_retryable_state(tree, monkeypatch):
    root = tree
    starts = {"n": 0}

    def crashing_start(items):
        starts["n"] += 1
        work = Path(tempfile.mkdtemp(prefix="seed-crash-"))
        err, res = work / "stderr.log", work / "result.json"
        with open(err, "wb") as errf:
            subprocess.Popen([sys.executable, "-c",
                              "import sys; sys.stderr.write('RuntimeError: boom: seed march exploded\\n'); sys.exit(7)"],
                             stdout=subprocess.DEVNULL, stderr=errf).wait(timeout=60)
        return {"proc": _ExitedProc(7), "result": res, "stderr": err, "workdir": work}

    monkeypatch.setattr(D, "_seed_check_start", crashing_start)
    rows = D.list_configs(root, defer=True)
    assert {r["seed_check"] for r in rows} == {"checking"}

    st = D.seed_check_status()
    assert st["checking"] is False
    assert st["error"] and "exit code 7" in st["error"] and "boom: seed march exploded" in st["error"]
    assert st["reason"] == st["error"]
    rows = _by_name(D.list_configs(root, defer=True))
    assert {n: r["seed_check"] for n, r in rows.items()} == {"broken": "error", "conical": "error"}
    assert "exit code 7" in rows["broken"]["seed_check_reason"]   # the message rides the rows too
    assert all(r["disabled"] is None for r in rows.values())     # never a guess from a crash

    # A plain retry-less call must NOT spawn a crash loop.
    D.list_configs(root, defer=True)
    assert starts["n"] == 1

    def good_start(items):
        starts["n"] += 1
        work = Path(tempfile.mkdtemp(prefix="seed-good-"))
        res = work / "result.json"
        res.write_text(json.dumps({"results": [[it["id"], it["path"].endswith("broken.yaml")]
                                               for it in items]}), encoding="utf-8")
        return {"proc": _ExitedProc(0), "result": res, "stderr": work / "stderr.log",
                "workdir": work}

    monkeypatch.setattr(D, "_seed_check_start", good_start)
    retried = _by_name(D.list_configs(root, defer=True, retry=True))
    assert {n: r["seed_check"] for n, r in retried.items()} == {
        "broken": "checking", "conical": "checking"}
    assert starts["n"] == 2
    st = _wait_for_check()
    assert st["error"] is None and st["checking"] is False
    done = _by_name(D.list_configs(root, defer=True))
    assert {n: (r["seed_check"], r["disabled"]) for n, r in done.items()} == {
        "broken": ("known", True), "conical": ("known", False)}


# ------------------------------------------------------------------ 4. /api/status while checking


@pytest.fixture()
def server(tree, monkeypatch):
    """Real ThreadingHTTPServer on an ephemeral port; the check stays in flight (fake spawn)."""
    monkeypatch.setattr(D, "_seed_check_start",
                        lambda items: {"proc": _RunningProc(), "result": Path("unused.json"),
                                       "stderr": Path("unused.log"), "workdir": None})
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(App(tree), port))
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
    httpd.server_close()


def _get(base: str, path: str, timeout: float = 30.0):
    with urllib.request.urlopen(base + path, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read() or b"null")


def test_status_answers_within_2s_while_the_check_runs(server):
    t0 = time.time()
    code, configs = _get(server, "/api/configs")
    configs_s = time.time() - t0
    assert code == 200
    assert {c["seed_check"] for c in configs} == {"checking"}
    assert configs_s < 2.0, f"/api/configs waited {configs_s:.2f}s on the seed check"

    code, st = _get(server, "/api/seed-check")
    assert code == 200 and st["checking"] is True and st["reason"]
    assert st["pending"] == 2

    t0 = time.time()
    code, status = _get(server, "/api/status")
    status_s = time.time() - t0
    assert code == 200 and isinstance(status, dict)
    assert status_s < 2.0, f"/api/status waited {status_s:.2f}s behind the seed check"

    code, typs = _get(server, "/api/typologies")     # the second route also must not wait
    assert code == 200
    assert {t["seed_check"] for t in typs} == {"checking"}      # catalog row -> config row status
