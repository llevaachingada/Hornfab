"""Presses Boundary Lab's own buttons, so the link can be tested without anyone at the mouse. Started by gate.py.

    <Boundary Lab's python> robot.py <folder> <engine, or auto> <project>

It opens the real Boundary Lab window on <project>. Steps come in as files in <folder>/do, what the HornFab panel says goes out,
one change per line, to <folder>/robot.ndjson. Boundary Lab's own files are not touched. A question box is answered with Cancel
and written down, except the one about unsaved changes when the robot closes the window or opens another file: there it presses Discard. This is a test tool, not part of the plugin: it reaches into Boundary Lab's window, which the plugin never does.
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QDockWidget, QLabel

import blab.ui.main_window as main_window
from blab.cli import main

FOLDER, ENGINE, PROJECT = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
SEEN = ("name", "status", "score", "judged", "against", "detail", "notes", "range", "gpu")
began, last, held = time.time(), {}, {}


def say(key, value):
    with open(FOLDER / "robot.ndjson", "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": round(time.time() - began, 1), "key": key, "value": value}, ensure_ascii=False) + "\n")


def panel():
    w = held["window"]
    doc = next((d.id for d in w.generator_documents if d.provider_id == "hornfab.link"), None)
    held["project"] = {"tabs": [d.name for d in w.generator_documents], "channels": sorted(w.project.channel_config_by_name)}
    return w, (w._provider_editors.get(doc) or (None,))[0]


def click(widget, at=None):
    QTest.mouseClick(widget, Qt.LeftButton, Qt.NoModifier, at or widget.rect().center())


def act(step, w, ed):
    op = step["op"]
    if op == "solve":
        if not w.solve_button.isEnabled():
            raise RuntimeError("Boundary Lab's Solve button is greyed out")
        click(w.solve_button)
    elif op == "frequencies":
        w.freq_count_spin.setValue(step["count"])
        w.frequency_control.set_range(step["min_hz"], step["max_hz"])
        w._update_project_frequency()
    elif op == "slide":
        slider = ed.rows[step["key"]][0]
        slider.setSliderDown(True)
        slider.setValue(round(slider.maximum() * step["at"]))
        slider.setSliderDown(False)
    elif op == "whole":
        click(ed.whole, QPoint(8, ed.whole.height() // 2))
    elif op == "save":
        say("saved", bool(w.project_workflow._save_project_to_path(Path(step["to"]), True)))
    elif op == "picture":
        w.grab().save(step["to"])
    elif op == "tab":
        ed.widget.setCurrentIndex(step["at"])
    elif op == "find":                                     # type in the search box, then double-click the first row of the kind asked for
        page, held["discard"] = (ed.horns, ed.types)[step["at"] - 1], True
        ed.widget.setCurrentIndex(step["at"])
        page.box.setFocus()
        page.box.clear()
        QTest.keyClicks(page.box, step["text"])
        at = next((i for i, r in enumerate(page.rows.shown) if not r.get("head") and bool(r.get("open")) == bool(step.get("night"))), None)
        if at is None:
            raise RuntimeError(f"nothing in the list for {step['text']!r}")
        index = page.rows.index(at)
        page.list.scrollTo(index)
        where = page.list.visualRect(index).center()
        click(page.list.viewport(), where)
        QTest.mouseDClick(page.list.viewport(), Qt.LeftButton, Qt.NoModifier, where)
    elif op == "goal":
        at = ed.goal.findData(step["id"])
        if at < 0:
            raise RuntimeError(f"the goal {step['id']!r} is not in the list")
        ed.goal.setCurrentIndex(at)
        ed.goal.activated.emit(at)
    elif op == "discard":                                  # the next project may replace this one: its unsaved changes are the test's own
        held["discard"] = True
    elif op == "close":                                    # the real way, so its settings are saved and its engine is stopped
        held["discard"] = True
        QTimer.singleShot(0, w.close)
    else:
        raise ValueError(f"unknown step {op!r}")


def look():
    box = QApplication.activeModalWidget()
    if box is not None and box is not held.get("box"):
        held["box"] = box
        say("question", [type(box).__name__, box.windowTitle(), *(x.text()[:300] for x in box.findChildren(QLabel) if x.text())])
        discard = next((b for b in box.findChildren(QAbstractButton) if "discard" in b.text().lower()), None)
        QTimer.singleShot(0, discard.click if held.get("discard") and discard else box.reject)
    w, ed = panel()
    drawn = {"solved": w.solve_session.solved_count, "plots": any(a.collections for p in (w.horizontal_plot, w.vertical_plot) for a in p.figure.axes),
             "run": getattr(w.solve_session.solved_system, "run_id", None)}
    if last.get("drawn") != drawn:
        last["drawn"] = drawn
        say("drawn", drawn)
    if ed is None or not hasattr(ed, "against"):
        return
    now = {k: getattr(ed, k).text() for k in SEEN} | {"project": held["project"], "busy": ed.busy, "knobs": ed.source.get("knobs"), "horn": ed.source.get("horn"),
                                                      "goal_id": (ed.source.get("goal") or {}).get("id"), "lists": bool(ed.known and ed.fetched and (ed.lists is None or ed.lists.told)), "night": ((ed.known or {}).get("night") or {}).get("night")}
    for key, value in now.items():
        if last.get(key) != json.dumps(value):             # as text, because the panel changes its own dictionaries in place
            last[key] = json.dumps(value)
            say(key, value)
    for path in sorted((FOLDER / "do").glob("*.json")):
        step = json.loads(path.read_text(encoding="utf-8"))
        path.unlink()
        say("did", step)
        act(step, w, ed)


def tick():
    try:
        look()
    except Exception:  # noqa: BLE001 - written down, and the window goes on
        say("robot_error", traceback.format_exc()[-1500:])


def with_robot(build):
    def init(self, *args, **kwargs):
        build(self, *args, **kwargs)
        held["window"], held["timer"] = self, QTimer(self)
        self.resize(1700, 1050)
        for dock in self.findChildren(QDockWidget):        # the beam maps, whatever the saved layout hides
            if dock.windowTitle() in ("Horizontal Isobar", "Vertical Isobar"):
                dock.show()
        held["timer"].timeout.connect(tick)
        held["timer"].start(250)
        say("window", {"pid": os.getpid(), "engine": self.preferences.solve_backend})
    return init


def with_our_settings(load):
    """HornFab ticked, as in Edit > Generator Plugins, and the engine gate.py asked for. Boundary Lab saves both itself."""
    def loaded(self):
        got = load(self)
        got.enabled_geometry_providers = tuple(sorted({*got.enabled_geometry_providers, "hornfab.link"}))
        if ENGINE != "auto":
            got.solve_backend = ENGINE
        return got
    return loaded


if __name__ == "__main__":
    (FOLDER / "do").mkdir(parents=True, exist_ok=True)
    main_window.MainWindow._load_preferences = with_our_settings(main_window.MainWindow._load_preferences)
    main_window.MainWindow.__init__ = with_robot(main_window.MainWindow.__init__)
    main(["gui", PROJECT])
