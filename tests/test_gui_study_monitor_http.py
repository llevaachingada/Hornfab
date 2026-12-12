"""Real HTTP fixture for the Stage 1 monitor routes (private loopback port, no live 8765)."""
from __future__ import annotations

import hashlib
import json
import socket
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from hornlab_search.gui.server import App, make_handler
from hornlab_search.studies.service import StudyService


def _fixture(tmp_path: Path):
    runs = tmp_path / "runs"
    ids = {}
    for arm in ("arm_a", "arm_b"):
        service = StudyService(runs / "night" / arm)
        for n in range(3):
            question = f"{arm} study {n}"
            sid = service.create_study({"protocol": "bo-study-v1.1", "question": question},
                                       f"create-{arm}-{n}")["id"]
            ids[sid] = str(runs / "night" / arm)
    return runs, ids


def _digest(root: Path):
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.name.endswith(("-wal", "-shm")):
            out[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


@pytest.fixture()
def http_server(tmp_path):
    runs, ids = _fixture(tmp_path)
    app = App(tmp_path, runs=runs)
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app, port))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, runs, ids
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _get(port, path):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=20) as response:
        return response.status, response.read()


def test_monitor_http_payload_and_read_only(http_server):
    port, runs, ids = http_server
    before = _digest(runs)
    status, raw = _get(port, "/api/studies/monitor?limit=50&cursor=0")
    assert status == 200
    assert len(raw) <= 128 * 1024
    payload = json.loads(raw)
    assert payload["total"] == 6
    assert len(payload["studies"]) == 6
    assert payload["coverage"]["complete_census"] is True
    row = payload["studies"][0]
    assert row["source"] == "sqlite_read_only"

    status, raw = _get(port, f"/api/studies/{row['id']}/monitor?root={row['root']}")
    assert status == 200
    detail = json.loads(raw)
    # Same record contract as the legacy get_study endpoint, plus the monitor projection.
    assert {"id", "revision", "spec", "spec_hash", "root"} <= set(detail)
    assert detail["monitor"]["status"] == detail["status"]
    assert detail["generated_utc"]

    # Legacy list remains available and keeps its shape (no invented status field).
    status, raw = _get(port, "/api/studies")
    assert status == 200
    legacy = json.loads(raw)
    assert len(legacy["studies"]) == 6
    assert "status" not in legacy["studies"][0]

    after = _digest(runs)
    assert before == after
