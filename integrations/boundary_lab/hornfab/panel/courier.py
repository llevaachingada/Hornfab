"""Carries finished solves to HornFab, one at a time, and never loses one.

A solve is first written to the shared folder, then HornFab is asked to score and file it. If that is interrupted by
anything, a crash, a closed window, a full disk, the files stay and go again when the panel next opens.
"""
import os
from pathlib import Path

import numpy as np

from . import shared

_state = {"process": None, "solve": None, "held": set()}


def pack(folder, meta, arrays):
    """Arrays first, description last: a description on disk means the solve is complete."""
    box = Path(folder) / "from_bl"
    box.mkdir(parents=True, exist_ok=True)
    tmp = box / f".{meta['bl_run']}.tmp"
    with open(tmp, "wb") as f:
        np.savez(f, **arrays)
    os.replace(tmp, box / f"{meta['bl_run']}.npz")
    return shared.write(box / f"{meta['bl_run']}.json", meta)


def waiting(folder):
    box = Path(folder) / "from_bl"
    return sorted(p for p in box.glob("*.json") if not p.name.startswith(".") and not p.name.endswith(".answer.json"))


def retry():
    _state["held"].clear()


def scoring():
    return _state["process"] is not None


def step(folder):
    """Called by the panel's timer. Returns (description, answer) once per solve, when its answer is in."""
    if _state["process"] is None:
        todo = [p for p in waiting(folder) if p.name not in _state["held"]]
        if todo:
            _state["solve"] = todo[0]
            _state["process"] = shared.start("file", todo[0], todo[0].with_suffix(".log"))
        return None
    if _state["process"].poll() is None:
        return None
    solve, _state["process"] = _state["solve"], None
    meta, reply = shared.read(solve, {}), solve.with_name(solve.stem + ".answer.json")
    answer = shared.read(reply)
    reply.unlink(missing_ok=True)
    if answer is None:                                   # HornFab itself broke: keep the solve, say so, don't loop on it
        _state["held"].add(solve.name)
        return meta, {"ok": False, "kept": True, "message": "HornFab stopped while scoring. The solve is safe. "
                      + shared.last_line(solve.with_suffix(".log"))}
    if answer.get("ok"):
        for end in (".json", ".npz", ".log"):
            solve.with_suffix(end).unlink(missing_ok=True)
    else:                                                # refused for a reason the user can fix by solving again
        away = solve.parent / "refused"
        away.mkdir(exist_ok=True)
        for end in (".json", ".npz", ".log"):
            if solve.with_suffix(end).exists():
                os.replace(solve.with_suffix(end), away / (solve.stem + end))
    return meta, answer
