"""The browser app's side of the Boundary Lab link: hand a horn over, open Boundary Lab when it is closed, list what came back.

The work is in ``system/boundarylab/link.py``; this only decides where a horn goes and starts the other program.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from ..search.rundir import write_json_atomic
from ..system.boundarylab import link
from . import data as D

NOT_SET_UP = ("Boundary Lab isn't connected yet. One time only: run the plugin installer, integrations/boundary_lab/install.py, "
              "then tick HornFab in Boundary Lab under Edit, Generator Plugins.")

#: A second click while Boundary Lab is still starting must not open a second window.
STARTING_S = 60.0
_started: dict[Path, float] = {}


def _installed(runs: Path) -> dict | None:
    try:
        got = json.loads((link.folder(runs) / "install.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) and got.get("command") and Path(got["command"][0]).is_file() else None


def state(runs: Path) -> dict:
    return {"installed": _installed(runs) is not None, "open": link.panel_open(runs), "results": link.results(runs), "speakers": _speakers(runs)}


def _speakers(runs: Path) -> list[dict]:
    log = link.folder(runs) / "speakers.ndjson"
    return link.ev_mod.read_ndjson(log)[-50:] if log.is_file() else []


def send(runs: Path, body: dict) -> dict:
    run_id, h = str(body.get("run") or ""), str(body.get("design") or "")
    if not D.HASH.match(h):
        raise ValueError(f"not a design hash: {h!r}")
    rec = link.recipe(D._resolve_run(runs, run_id), run_id, h)
    if link.panel_open(runs):
        link.hand_over(runs, rec)
        return {"sent": "panel", "note": "Sent. Boundary Lab is drawing it now."}
    install = _installed(runs)
    if install is None:
        raise ValueError(NOT_SET_UP)
    if time.monotonic() - _started.get(runs, -STARTING_S) < STARTING_S:
        link.hand_over(runs, rec)
        return {"sent": "starting", "note": "Boundary Lab is still starting. This horn shows up when it is ready."}
    _open(runs, install, link.save_starter(runs, rec))
    return {"sent": "opening", "note": "Opening Boundary Lab with this horn. The first start can take a while. If the horn doesn't "
                                       "show, tick HornFab there under Edit, Generator Plugins."}


def speaker(root: Path, runs: Path, body: dict) -> dict:
    """A solved speaker as one Boundary Lab project. An open window loads it itself and keeps its solver warm."""
    from ..system.boundarylab import speaker as sp
    install = _installed(runs)
    if install is None:
        raise ValueError(NOT_SET_UP)
    got = sp.project(Path(root), runs, str(body.get("name") or ""), str(body.get("setting") or ""), installed=json.loads(
        (link.folder(runs) / "install.json").read_text(encoding="utf-8")))
    if here := link.panel_open(runs):
        link.hand_over_project(runs, got["project"])
    else:
        _open(runs, install, Path(got["project"]))
    return {"sent": "panel" if here else "opening", "setting": got["setting"], "note": f"Opening {got['speaker']} in Boundary Lab with its {got['setting']} crossover: horn, box, "
                                                                   "real woofer and the air in the box. Press Solve there." + (
                                                                       " This horn needs a very fine mesh, so the solve may not fit on an 8 GB graphics card." if got.get("horn_epw", 0) > 7 else "")}


def _open(runs: Path, install: dict, project: Path) -> None:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHONPATH", "PYTHONHOME"))}
    try:                                                # the graphics card picked in Boundary Lab's own start script
        gpu = (Path(install["cwd"]) / "boundary_lab_gpu_choice.txt").read_text(encoding="utf-8").strip()
    except (OSError, KeyError, UnicodeDecodeError):
        gpu = ""
    if gpu.startswith("GPU-"):
        env.setdefault("CUDA_VISIBLE_DEVICES", gpu)
    with open(link.folder(runs) / "boundary_lab.log", "wb") as log:
        subprocess.Popen([*install["command"], str(project)], cwd=install.get("cwd") or None, env=env, stdin=subprocess.DEVNULL,
                         stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                         start_new_session=True)        # closing this app must not close Boundary Lab
    _started[runs] = time.monotonic()


def announce(runs: Path, port: int) -> None:
    """Where this app is, so the panel's button opens it instead of starting a second one."""
    try:
        write_json_atomic(link.folder(runs) / "app.json", {"port": int(port), "pid": os.getpid()})
    except OSError:
        pass                                            # a read-only runs folder must not stop the app
