"""The HornFab panel in Boundary Lab's Generator pane.

A horn sent from the HornFab app appears here with its named sliders. Every finished solve, Boundary Lab's own Solve button
included, goes back to HornFab and its score shows here. Uses only Boundary Lab's public plugin calls.
"""
import hashlib
import json
import os
import socket
import time
from importlib import metadata
from pathlib import Path

import numpy as np
from PySide6.QtCore import QCoreApplication, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QFileOpenEvent
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSlider,
                               QTabWidget, QVBoxLayout, QWidget)

from . import courier, shared
from .picker import Picker, horn_rows, type_rows

STEPS = 1000


class Line(QLabel):
    """A label that takes no room while it has nothing to say."""

    def setText(self, text):  # noqa: N802 - Qt's own name
        super().setText(text)
        self.setVisible(bool(text))


def _text(size=0, bold=False):
    label = Line("")
    label.hide()
    label.setWordWrap(True)
    font = label.font()
    font.setPointSize(font.pointSize() + size)
    font.setBold(bold)
    label.setFont(font)
    return label


class Editor:
    def __init__(self, parent, host):
        self.host, self.source, self.rows, self.busy, self.began = host, {}, {}, False, 0.0
        self.pending = None      # a horn from the app, waiting for Boundary Lab to be free
        self.accepted = None     # the recipe of the horn Boundary Lab now holds
        self.shown = None        # the sliders of the horn whose score is on screen
        self.last_run, self.futures, self.beat, self.drawing = None, [], 0.0, False
        self.lists, self.asking = None, None      # the lists and the horn being fetched
        self._build_ui(parent)
        try:
            self.settings, problem = shared.settings(), ""
        except ValueError as exc:
            self.settings, problem = None, str(exc)
        self.folder = shared.shared_folder(self.settings) if self.settings else None
        self.status.setText(problem)
        self.settle = QTimer(self.widget)
        self.settle.setSingleShot(True)
        self.settle.setInterval(400)
        self.settle.timeout.connect(self.slid)
        self.timer = QTimer(self.widget)
        self.timer.timeout.connect(self.tick)
        if self.settings:
            self.timer.start(250)
            self._fill(shared.read(self.folder / "library.json"))
            QCoreApplication.instance().aboutToQuit.connect(self.dispose)
        host.services.subscribe(self.event)

    # ------------------------------------------------------------------ what it looks like

    def _build_ui(self, parent):
        self.widget = QTabWidget(parent)
        page = QScrollArea()
        page.setWidgetResizable(True)
        page.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)       # beside a beam map this pane is narrow: text wraps, nothing is cut off
        inner = QWidget()
        col = QVBoxLayout(inner)
        page.setWidget(inner)
        self.horns = Picker("Find a horn by name, goal or day", "Load this horn", self.pick, self.refresh_lists)
        self.types = Picker("Find a horn type", "Start from this type", self.pick, self.refresh_lists)
        for name, w in (("This horn", page), ("My horns", self.horns), ("New horn", self.types)):
            self.widget.addTab(w, name)
        top = QHBoxLayout()
        title = _text(4, True)
        title.setText("HornFab")
        self.app = QPushButton("Open the HornFab app")
        self.app.clicked.connect(self.open_app)
        top.addWidget(title, 1)
        top.addWidget(self.app)
        col.addLayout(top)
        self.name = _text()
        self.name.setText("No horn yet. Pick one under My horns or New horn, or press Open in Boundary Lab in the HornFab app.")
        self.gpu = _text()
        col.addWidget(self.name)
        col.addWidget(self.gpu)
        self.shape = QGroupBox("Shape")
        box = QVBoxLayout(self.shape)
        self.locked = _text()
        self.range = _text()
        self.grid = QGridLayout()
        self.grid.setColumnStretch(0, 2)
        self.grid.setColumnStretch(1, 3)
        self.reset = QPushButton("Back to the stored horn")
        self.reset.clicked.connect(self.restore)
        self.whole, hint = QCheckBox("Solve the whole horn"), _text()
        hint.setText("Tick this before adding a box or another horn. It takes longer to solve.")
        self.whole.toggled.connect(lambda on: self.put({**self.source, "whole": on}))
        box.addWidget(self.locked)
        box.addLayout(self.grid)
        box.addWidget(self.reset)
        box.addWidget(self.whole)
        box.addWidget(hint)
        self.shape.hide()
        col.addWidget(self.shape)
        col.addWidget(self.range)
        scored = QGroupBox("HornFab score, lower is better")
        box = QVBoxLayout(scored)
        self.goal = QComboBox()
        self.goal.setAccessibleName("Goal this horn is judged by")
        self.goal.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.goal.setMinimumContentsLength(12)
        self.goal.activated.connect(self.change_goal)
        self.judged = _text()
        box.addWidget(QLabel("Goal"))
        box.addWidget(self.goal)
        self.score, self.against, self.detail, self.notes = _text(14, True), _text(), _text(), _text()
        self.score.setText("–")
        self.detail.setText("Press Solve. The score appears here and in the HornFab app.")
        for w in (self.score, self.judged, self.against, self.detail, self.notes):
            box.addWidget(w)
        col.addWidget(scored)
        self.status = _text()
        self.again = QPushButton("Try again")
        self.again.clicked.connect(courier.retry)
        self.again.hide()
        col.addWidget(self.status)
        col.addWidget(self.again)
        col.addStretch(1)

    def _sliders(self):
        wanted = [s["key"] for s in self.source.get("sliders") or []]
        if wanted != list(self.rows):
            while self.grid.count():
                self.grid.takeAt(0).widget().deleteLater()
            self.rows = {}
            for i, spec in enumerate(self.source["sliders"]):
                slider, value, label = QSlider(Qt.Horizontal), QLabel(""), _text()
                label.setText(spec["label"])
                slider.setRange(0, STEPS)
                slider.setAccessibleName(spec["label"])
                value.setMinimumWidth(value.fontMetrics().horizontalAdvance("0000.0 mm"))
                slider.valueChanged.connect(lambda n, key=spec["key"]: self.moved(key, n))
                slider.sliderReleased.connect(self.settle.start)
                for j, w in enumerate((label, slider, value)):
                    self.grid.addWidget(w, i, j)
                self.rows[spec["key"]] = (slider, value, spec)
        for key, (slider, _value, spec) in self.rows.items():
            slider.blockSignals(True)
            slider.setValue(round(STEPS * (float(self.source["knobs"][key]) - spec["lo"]) / (spec["hi"] - spec["lo"])))
            slider.blockSignals(False)
            self._show(key)

    def _show(self, key):
        _slider, value, spec = self.rows[key]
        x, unit = float(self.source["knobs"][key]), spec["unit"]
        number = f"{x:.1f}" if unit in ("mm", "°") else f"{x:.0f}" if abs(x) >= 100 else f"{x:.3g}"
        value.setText(number + ("°" if unit == "°" else f" {unit}" if unit else ""))

    def _refresh(self):
        horn, edited = self.source.get("horn") or {}, self.edited()
        if horn:
            score = "" if horn.get("score") is None else f", scored {horn['score']:.2f} in its own run"
            what = f"The horn of speaker {self.source['speaker']['name']}" if self.source.get("speaker") else "Starting shape" if not horn.get("run") else horn["type"] if horn["type"] != horn["name"] else "Stored horn"
            self.name.setText(f"<b>{horn['name']}</b><br>{what}{score}"
                              + ("<br><b>Changed here</b>, not solved yet" if edited and not self._is_shown() else ""))
        self.shape.setVisible(bool(horn))
        self.reset.setText("Back to the stored horn" if horn.get("run") else "Back to the starting shape")
        self._goals()
        self.locked.setText(self.source.get("locked") or "")
        self.whole.blockSignals(True)
        self.whole.setChecked(bool(self.source.get("whole")))
        self.whole.blockSignals(False)
        self.whole.setEnabled(not self.busy)
        self.reset.setVisible(bool(self.rows))
        self.reset.setEnabled(edited and not self.busy)
        for slider, _v, _s in self.rows.values():
            slider.setEnabled(not self.busy)

    def _goals(self):
        """The goal list, with the horn's own goal first and the one in use picked."""
        now, own = self.source.get("goal") or {}, self.source.get("own_goal") or self.source.get("goal") or {}
        rows = [("This horn's own: " + own.get("name", "not named"), "")] + [(g["name"], g["id"]) for g in (self.known or {}).get("goals") or []]
        self.goal.blockSignals(True)
        if [self.goal.itemText(i) for i in range(self.goal.count())] != [name for name, _id in rows]:
            self.goal.clear()
            for name, key in rows:
                self.goal.addItem(name, key)
        self.goal.setCurrentIndex(max(0, self.goal.findData(now.get("id") or "")))
        self.goal.setToolTip(self.goal.currentText())
        self.goal.blockSignals(False)
        self.goal.setEnabled(bool(self.source.get("family")) and not self.busy and self.asking is None)

    def edited(self):
        return bool(self.rows) and self.source.get("knobs") != self.source.get("stored_knobs", self.source.get("knobs"))

    def _is_shown(self):
        return self.shown == self.source.get("knobs")

    # ------------------------------------------------------------------ picking a horn, a type or a goal

    known, fetched = None, False     # the last lists HornFab gave, and whether this window asked for new ones

    def _fill(self, got):
        if got and got.get("ok"):
            self.known = got
            self.horns.fill(horn_rows(got))
            self.types.fill(type_rows(got))
            self._goals()

    def refresh_lists(self):
        if self.settings and self.lists is None:
            self.lists = shared.Ask("library")

    def pick(self, row):
        """A new type is judged by the goal in use, so several types can be tried for one goal. A stored horn comes with its own."""
        if row.get("open"):
            return self.open_file(row)
        goal = (self.source.get("goal") or {}).get("id") if "type" in row["ask"] else None
        self.fetch({**row["ask"], **({"goal": goal} if goal else {})}, f"Getting {row['title'].removeprefix('★ ')}")

    def open_file(self, row):
        if self.busy or not os.path.isfile(row["open"]):
            return self.horns.note.setText("Boundary Lab is busy. Try again when it is done." if self.busy else "That file is no longer there. Press Refresh.")
        self.horns.note.setText(f"Opening {row['title']}")
        self._open_here(row["open"])

    def _open_here(self, path):
        """Open a project in this window, so the solver stays warm, with Qt's own "open this document" event. Boundary Lab takes it
        the way it takes a file opened from the desktop, and asks about unsaved work itself. If it doesn't, a new window opens."""
        if not QCoreApplication.sendEvent(QCoreApplication.instance(), QFileOpenEvent(path)):
            shared.open_window(shared.read(self.folder / "install.json", {}) or {}, path)

    def change_goal(self, _index):
        if self.source.get("family") and self.goal.currentData() != ((self.source.get("goal") or {}).get("id") or ""):
            self.fetch({"recipe": shared.recipe(self.source), "goal": self.goal.currentData()}, "Changing the goal")

    def fetch(self, question, said):
        if self.busy or self.asking is not None or not self.settings:
            return self.status.setText("Boundary Lab is busy. Try again when it is done.")
        self.widget.setCurrentIndex(0)
        self.asking = shared.Ask("horn", question)
        self.status.setText(said)
        self._refresh()

    def _answers(self):
        if self.lists is not None:
            got = self.lists.answer()
            if got and got.get("ok"):
                shared.write(self.folder / "library.json", got)
                self._fill(got)
            elif got:
                for page in (self.horns, self.types):
                    page.note.setText(got.get("message") or "HornFab could not give the list.")
            if self.lists.over():                          # pictures drawn meanwhile come on screen now
                self.lists = None
                self.horns.list.viewport().update()
                self.types.list.viewport().update()
        if self.asking is not None:
            got = self.asking.answer()
            if got:
                self.asking.over()
                self.asking = None
                if got.get("ok"):
                    self.pending = {**got["recipe"], "stored_knobs": got["stored_knobs"], "own_goal": got["own_goal"]}
                else:
                    self.status.setText(got.get("message") or "HornFab could not give this horn.")
                self._refresh()

    # ------------------------------------------------------------------ horn in

    def apply_source(self, source, revision):
        self.source = json.loads(json.dumps(source))
        self._sliders()
        self._refresh()
        known = self.source.get("solved")
        if known and self.shown is None and not self.edited():      # opened from last night's list: its solve is in the file
            self.score.setText(f"{known['score']:.2f}")
            self.judged.setText(f"<b>For the goal:</b> {known['goal']} (scoring version {known['version']})")
            self.detail.setText("Solved overnight by HornFab. Move a slider and press Solve to try a change." if self.rows else "Solved overnight by HornFab.")

    def put(self, source, draw=True):
        snap = self.host.update_source(source, expected_revision=self.host.snapshot().revision)
        self.apply_source(snap.source, snap.revision)
        if draw:
            self.drawing = True
            self.status.setText("Drawing the horn")
            self.host.generate(expected_revision=snap.revision)

    def moved(self, key, n):
        spec = self.rows[key][2]
        self.source["knobs"][key] = round(spec["lo"] + (spec["hi"] - spec["lo"]) * n / STEPS, 6)
        self._show(key)
        if not self.rows[key][0].isSliderDown():         # keys and wheel: wait for a pause, then draw once
            self.settle.start()

    def slid(self):
        if self.busy or any(s.isSliderDown() for s, _v, _p in self.rows.values()):
            self.settle.start()
        elif self.source.get("knobs") != self.host.snapshot().source.get("knobs"):
            self.put(self.source)

    def restore(self):
        self.put({**self.source, "knobs": self.source["stored_knobs"]})

    def tick(self):
        now = time.time()
        if now - self.beat > 1.0:
            self.beat = now
            shared.write(self.folder / "panel.json", {"pid": os.getpid(), "protocol": shared.PROTOCOL})
            since = shared.gpu_in_use(self.settings["runs"])
            self.gpu.setText("" if since is None else f"<b>HornFab is using the graphics card</b> (since {since}). A solve now "
                             "slows both down. Better to wait, or stop that run first.")
            self.futures.append((self.host.services.context(), self.compare_range))
        for future, then in [x for x in self.futures if x[0].done()]:
            self.futures.remove((future, then))
            then(future)
        self._answers()
        if self.pending is None:
            self._collect()
        if self.busy:
            return
        if not self.fetched and self.pending is None and not self.source.get("draw_on_open"):
            self.fetched = True                            # once per window, after the horn is drawn: the lists may have changed since
            self.refresh_lists()
        if self.host.document_id in shared.draw_again:
            shared.draw_again.discard(self.host.document_id)
            self.put(self.source)
        elif self.pending is not None and self.pending.get("open"):
            path, self.pending = self.pending["open"], None
            if os.path.isfile(path):                       # a whole speaker from the app. This panel may be gone afterwards
                return self._open_here(path)
        elif self.pending is not None:
            rec, self.pending = self.pending, None
            self.score.setText("–")
            self.judged.setText("")
            self.against.setText("")
            self.notes.setText("")
            self.detail.setText("Press Solve. The score appears here and in the HornFab app.")
            self.shown = None
            self.source.pop("solved", None)
            self.put({**rec, "stored_knobs": rec.get("stored_knobs") or rec["knobs"], "whole": bool(self.source.get("whole"))})
        elif self.source.get("draw_on_open"):
            self.put({**{k: v for k, v in self.source.items() if k != "draw_on_open"}, "stored_knobs": self.source["knobs"]})
        self._deliver()

    def compare_range(self, future):
        """A plugin can't set Boundary Lab's frequencies, so say what to set when they differ from the horn's own run."""
        try:
            now = future.result()
        except Exception:  # noqa: BLE001 - only a hint is lost
            return
        want = self.source.get("solve") or {}
        ours = (want.get("min_hz"), want.get("max_hz"), want.get("count"))
        same = not want or (round(now.freq_min_hz), round(now.freq_max_hz), now.freq_count) == ours
        self.range.setText("" if same else f"<b>Set the frequencies first:</b> {ours[0]} to {ours[1]} Hz, {ours[2]} points, "
                           "is what this horn's run used. With other ones the scores are not the same test.")

    def _collect(self):
        """The newest horn wins; older ones that were never picked up are cleared with it. The HornFab tab in front goes first."""
        found = sorted((self.folder / "to_bl").glob("[0-9]*.json"))
        if found and (self.widget.isVisible() or time.time() - int(found[-1].stem) / 1e9 > 1.5):
            rec = shared.read(found[-1])
            for p in found:
                p.unlink(missing_ok=True)
            if rec and rec.get("protocol") == shared.PROTOCOL:
                self.pending = rec
            else:
                self.status.setText("The HornFab app is a different version from this plugin. Run the plugin installer again, "
                                    "then restart Boundary Lab.")

    # ------------------------------------------------------------------ solve back

    def event(self, e):
        if e.kind == "geometry_accepted" and self.host.document_id in shared.draw_again:
            return                                       # only the step in between; tick draws the horn next
        if e.kind == "geometry_accepted":
            # Boundary Lab never accepts a mesh whose recipe changed meanwhile, so this is the horn it will solve.
            self.accepted = self.host.snapshot().source
            self.drawing = False
            self.status.setText("Ready to solve")

    def set_operation_state(self, state):                # called for every build and solve, whoever started it
        was, self.busy = self.busy, state.active
        if self.busy and not was:
            self.began = time.time()
        self._refresh()
        if was and not self.busy:
            if self.drawing and self.host.document_id not in shared.draw_again:
                self.status.setText("The horn was not drawn. Boundary Lab still holds the one before it.")
            self.drawing = False
            QTimer.singleShot(150, lambda: self.futures.append((self.host.services.current_result(), self.finished)))

    def finished(self, future):
        try:
            r = future.result()
        except Exception:  # noqa: BLE001 - after a build there is no result to read, and that is all this means
            return
        source = self.accepted or self.host.snapshot().source
        if r.run_id == self.last_run or not r.complete or not source.get("family") or not self.settings:
            return
        self.last_run = r.run_id
        try:
            packed = self._pack(r, source)
            if packed:
                courier.pack(self.folder, *packed)
        except Exception as exc:  # noqa: BLE001 - the solve stays in Boundary Lab; say what stopped it going further
            self.status.setText(f"This solve could not be sent to HornFab: {exc}")
            return
        if packed:
            self.status.setText("Scoring in HornFab")

    def _pack_speaker(self, r, source):
        """A whole speaker: one sound field per driver, and which meshes were solved."""
        ports = {p.id: p for p in r.compiled_system.excitation_ports}
        air = next(x for x in r.compiled_system.regions if str(x.kind) == "unbounded_air")
        d, p = r.domains, lambda name: np.asarray(r.quantities["acoustic:pressure:" + name].values)
        arrays = {"f": np.asarray(r.frequencies_hz)}
        for k, name in (("h", "horizontal"), ("v", "vertical")):
            at = d[f"observation:{name}-polar"].coordinates
            arrays |= {k: p(f"{name}-polar"), k + "_angles": at["angle_deg"], k + "_points": at["points_m"]}
        if "acoustic:pressure:sphere" in r.quantities:
            arrays |= {"sphere": p("sphere"), "sphere_points": d["observation:sphere"].coordinates["points_m"]}
        joined = [s for e in r.compiled_system.metadata.get("exterior_preparation") or [] for s in e["sources"]]
        meshes = [{"id": str(s["id"]), "sha256": s["sha256"], "offset_m": [float(x) for x in s["translation_m"]]} for s in joined]
        return _about(r, self.began) | {"kind": "speaker", "recipe": shared.recipe(source), "meshes": meshes,
                                       "air": [float(air.density_kg_per_m3), float(air.sound_speed_m_per_s)],
                                       "ports": [{"id": str(i), "component": str(ports[i].component_id), "kind": str(ports[i].kind)} for i in r.excitation_ids]}, arrays

    def _pack(self, r, source):
        me = self.host.document_id + "/"
        speaker = source.get("speaker")
        if speaker and any(str(x).startswith(speaker["box"] + "/") for x in r.excitation_ids):
            return self._pack_speaker(r, source)
        ours = next((i for i, x in enumerate(r.excitation_ids) if str(x).startswith(me)), None)
        if ours is None:                                 # another design was solved without this horn in it
            return None
        mesh, region, others = _mesh_of(r.compiled_system, me)
        air = next(x for x in r.compiled_system.regions if x.id == region)
        d = r.domains
        p = lambda name: np.asarray(r.quantities["acoustic:pressure:" + name].values)[:, ours, :]  # noqa: E731
        arrays = {"f": np.asarray(r.frequencies_hz)}
        for k, name in (("h", "horizontal"), ("v", "vertical")):
            at = d[f"observation:{name}-polar"].coordinates
            arrays |= {k: p(f"{name}-polar"), k + "_angles": at["angle_deg"], k + "_points": at["points_m"]}
        if "acoustic:pressure:sphere" in r.quantities:
            arrays |= {"sphere": p("sphere"), "sphere_points": d["observation:sphere"].coordinates["points_m"]}
        parts = d.get("components:radiators")
        col = None if parts is None else next((i for i, x in enumerate(parts.coordinates["component_id"]) if str(x) == me + "source"), None)
        if col is not None and "acoustic:radiation-impedance" in r.quantities:
            arrays |= {"impedance": np.asarray(r.quantities["acoustic:radiation-impedance"].values)[:, col],
                       "throat_area_m2": np.asarray(parts.coordinates["effective_area_m2"])[col]}
        meta = {**_about(r, self.began), "document": self.host.document_id, "recipe": shared.recipe(source), **mesh, "alone": len(r.excitation_ids) == 1 and not others and len(r.compiled_system.regions) == 1,
                "air": [float(air.density_kg_per_m3), float(air.sound_speed_m_per_s)],
                "symmetry": str(r.provenance.solver_options.get("symmetry") or "off"),
                "distance_m": float(np.linalg.norm(arrays["h_points"][0]))}
        return meta, arrays

    def _deliver(self):
        got = courier.step(self.folder)
        if got:
            meta, answer = got
            self.again.setVisible(bool(answer.get("kept")))
            if answer.get("ok"):
                self.shown = (meta.get("recipe") or {}).get("knobs")
                (self._answer_speaker if answer.get("kind") == "speaker" else self._answer)(answer)
            else:
                self.status.setText(answer["message"])

    def _answer_speaker(self, a):
        self.score.setText(f"{a['score']:.2f}")
        self.judged.setText(f"<b>For the whole speaker</b> {a['speaker']}, 300 Hz to 8 kHz (HornFab's speaker score, not the horn's)")
        self.against.setText(f"HornFab's own solve of it: {a['own_score']:.2f}")
        self.detail.setText(f"Best at {a['crossover_hz']:.0f} Hz, {a['slope']}. The plots here use the crossover that was sent, {a['setting']}.")
        self.notes.setText("<br>".join(a["notes"]))
        self.status.setText("Saved in HornFab, under Solved speakers")
        self._refresh()

    def _answer(self, a):
        self.score.setText("No score" if a["score"] is None else f"{a['score']:.2f}")
        self.judged.setText(f"<b>For the goal:</b> {a['goal']} (scoring version {a['objective_version']})")
        stored = "Stored horn" if a["parent"].get("run") and (self.source.get("goal") or {}).get("own", True) else "Unchanged horn"
        there = (a["parent"].get("same_points") if a["fair"] else None) or a["parent"].get("score")
        if a["score"] is None or there is None:
            self.against.setText("")
        elif a["fair"]:
            gap = a["score"] - there
            self.against.setText(f"{stored}: {there:.2f}. " + ("Same score." if abs(gap) < 0.005 else
                                 f"This one is {abs(gap):.2f} {'better' if gap < 0 else 'worse'}."))
        else:
            self.against.setText(f"{stored}: {there:.2f}, but don't rank the two. See below.")
        said = [a["refused"].removeprefix("No score. ")] if a.get("refused") else []
        if a.get("width_deg"):
            for what, x, off, want, (lo, hi) in zip(("Width", "Height"), a["width_deg"], a["wander_deg"], a["want_deg"], a["judged_hz"]):
                said.append(f"{what} " + ("not measured everywhere" if x is None else f"{x:.0f}°, wanders ±{off:.1f}°")
                            + ("" if want is None else f" (goal {want:.0f}°, {_hz(lo)} to {_hz(hi)})"))
            if a["di_db"] is not None:
                said.append(f"DI {a['di_db']:.1f} dB")
        self.detail.setText("<br>".join(said))
        self.notes.setText("<br>".join(a["notes"]))
        self.status.setText("Saved in HornFab" + (" as your changed version" if a["edited"] else ""))
        self._refresh()

    # ------------------------------------------------------------------ the browser app

    def open_app(self):
        try:
            s = shared.settings()
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        app = shared.read(shared.shared_folder(s) / "app.json", {}) or {}
        if app.get("port") and _listening(app["port"]):
            horn = self.source.get("horn") or {}
            where = f"#/run/{horn['run']}" if horn.get("run") else ""
            QDesktopServices.openUrl(QUrl(f"http://127.0.0.1:{app['port']}/{where}"))
            return
        port = next(p for p in range(8766, 8790) if not _listening(p))      # 8765 is also Boundary Lab's own server port
        shared.run(["-m", "hornlab_search.cli", "gui", "--port", str(port), "--runs-dir", s["runs"]], shared.shared_folder(s) / "app.log")
        self.status.setText("Starting the HornFab app. It opens in your browser in a few seconds.")

    def dispose(self):
        if self.timer.isActive():
            (self.folder / "panel.json").unlink(missing_ok=True)      # so the app knows at once that nobody is here
        self.timer.stop()
        self.settle.stop()


def _about(r, began):
    """What every solve says about itself."""
    engine = (r.provenance.engine_runs[0].get("engine") or {}) if r.provenance.engine_runs else {}
    return {"protocol": shared.PROTOCOL, "bl_run": r.run_id, "seconds": round(time.time() - began, 1),
            "engine": {"backend": r.provenance.backend_id, "name": engine.get("name"), "version": engine.get("version")},
            "app": _boundary_lab(), "solved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def _hz(f):
    return f"{f / 1000:.3g} kHz" if f >= 1000 else f"{f:.0f} Hz"


def _mesh_of(system, me):
    """(our mesh as it was solved, its air region, whether other meshes share that air).

    Boundary Lab joins several meshes into one and records what went in. A single mesh is solved as the file itself.
    """
    place = lambda scale, offset: {"scale": float(scale), "offset_m": [float(x) for x in offset]}  # noqa: E731
    for entry in system.metadata.get("exterior_preparation") or []:
        for s in entry["sources"]:
            if str(s["id"]).startswith(me):
                return ({"mesh_sha256": s["sha256"], **place(s["scale_to_m"], s["translation_m"])}, entry["region_id"],
                        len(entry["sources"]) > 1)
    mesh = next(m for m in system.meshes if str(m.id).startswith(me))
    region = next(x for x in system.regions if mesh.id in x.mesh_ids)
    # Every drawing goes to its own new folder and is never written again, so this file is the one that was solved.
    return ({"mesh_sha256": hashlib.sha256(Path(mesh.file).read_bytes()).hexdigest(), **place(mesh.scale_to_m, mesh.translation_m)},
            region.id, len(region.mesh_ids) > 1)


def _listening(port):
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", int(port))) == 0


def _boundary_lab():
    """Version, and the exact commit when this is a source checkout, because the version alone is not an identity."""
    try:
        version = metadata.version("boundary-lab")
    except metadata.PackageNotFoundError:
        version = None
    import blab
    git, commit = Path(blab.__file__).resolve().parents[2] / ".git", None
    try:
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        commit = head if not head.startswith("ref:") else (git / head[5:]).read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return {"name": "Boundary Lab", "version": version, "commit": commit}


def create_editor(parent, host):
    return Editor(parent, host)
