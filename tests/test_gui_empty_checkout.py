"""Release smoke test: the GUI must open without downloaded simulation data.

Uses a minimal synthetic checkout with one shipped brief/config and the real
HTTP handler/static files. No GPU, solver, external installs or user run data.
"""
from __future__ import annotations

import json
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from hornlab_search.gui.server import App, make_handler
from hornlab_search.search import hygiene


def test_gui_starts_without_local_simulation_data(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[1]
    root = tmp_path / "clean checkout"
    for name in ("examples/briefs/axi_90x90_1in.yaml", "examples/osse_baseline.yaml"):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)
    # The UI must tolerate absent GPU/Julia; never inspect the owner's live workers.
    monkeypatch.setattr(hygiene, "list_project_julia", lambda: [])
    monkeypatch.setattr(hygiene, "vram_used_mib", lambda: None)
    assert not (root / "runs").exists()
    assert not (root / "system_runs").exists()

    app = App(root)
    with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app, 0)) as httpd:
        port = httpd.server_port
        httpd.RequestHandlerClass = make_handler(app, port)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(base + "/", timeout=20) as response:
                assert response.status == 200
                assert b"<html" in response.read().lower()
            with urlopen(base + "/app.js", timeout=20) as response:
                assert response.status == 200
                assert len(response.read()) > 1000

            def get(path):
                with urlopen(base + path, timeout=20) as response:
                    assert response.status == 200, path
                    return json.load(response)

            for path in ("/api/runs", "/api/campaigns", "/api/leaders"):
                assert get(path) == [], path
            assert get("/api/briefs")
            assert get("/api/configs")
            assert get("/api/status")["gpu_lock"] is None
            assert get("/api/studies")["studies"] == []
            assert isinstance(get("/api/hw/cases"), (dict, list))
            assert isinstance(get("/api/hw/readiness"), dict)
            assert get("/api/research/snapshots")["snapshots"] == []
        finally:
            httpd.shutdown()
            thread.join(timeout=5)
