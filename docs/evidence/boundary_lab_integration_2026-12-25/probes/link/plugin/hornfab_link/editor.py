"""PROBE. The cable between the HornFab app and Boundary Lab. Lives in Boundary Lab's Generator pane and uses only its public plugin calls.
A horn sent from HornFab becomes this project's design. Any finished solve (Boundary Lab's own Solve button included) goes back to HornFab."""
import base64, io, json, os, time
import numpy as np
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget
URL = os.environ.get("HORNFAB_URL", "http://127.0.0.1:8790")
def big(label, size): f = QFont(); f.setPointSize(size); f.setBold(True); label.setFont(f); return label
class Editor:
    def __init__(self, parent, host):
        self.host, self.source, self.seen, self.pending, self.busy, self.last_run, self.asking, self.log, self.futures, self.rows, self.accepted = host, {}, 0, None, False, None, False, [], [], {}, None
        self.widget = QWidget(parent); col = QVBoxLayout(self.widget); top = QHBoxLayout(); top.addWidget(big(QLabel("HornFab"), 15)); top.addStretch(1); self.lamp = QLabel(""); top.addWidget(self.lamp); col.addLayout(top)
        b = QPushButton("Open the HornFab app"); b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(URL))); col.addWidget(b); self.name = QLabel("No horn yet. Send one from the HornFab app."); self.name.setWordWrap(True); col.addWidget(self.name)
        self.shape = QGroupBox("Shape"); self.grid = QGridLayout(self.shape); col.addWidget(self.shape)
        g = QGroupBox("HornFab score (lower is better)"); v = QVBoxLayout(g); self.score = big(QLabel("–"), 24); self.detail = QLabel("Press Solve. The score appears here and in the HornFab app."); self.detail.setWordWrap(True); v.addWidget(self.score); v.addWidget(self.detail); col.addWidget(g)
        self.status = QLabel(""); self.status.setWordWrap(True); col.addWidget(self.status); col.addStretch(1)
        self.net = QNetworkAccessManager(self.widget); self.timer = QTimer(self.widget); self.timer.timeout.connect(self.tick); self.timer.start(250); self.lit(False); host.services.subscribe(self.event)
    def note(self, kind, *a): self.log.append((time.time(), kind, *a))
    def lit(self, on): self.lamp.setText(f"<span style='color:{'#0d8a5f' if on else '#b45309'}'>●</span> {'linked to the HornFab app' if on else 'HornFab app is not running'}")
    # -- the cable: three small web calls to the app that HornFab already runs
    def call(self, path, fn, body=None):
        q = QNetworkRequest(QUrl(URL + path)); q.setHeader(QNetworkRequest.ContentTypeHeader, "application/json"); r = self.net.get(q) if body is None else self.net.post(q, json.dumps(body).encode())
        r.finished.connect(lambda: (fn(json.loads(bytes(r.readAll())) if r.error() == QNetworkReply.NetworkError.NoError else None), r.deleteLater()))
    def tick(self):
        for it in [x for x in self.futures if x[0].done()]:
            self.futures.remove(it)
            try: it[1](it[0].result())
            except Exception as e: self.note("future", type(e).__name__, str(e))
        if not self.asking: self.asking = True; self.call(f"/api/bl/outbox?after={self.seen}", self.mail)
    def mail(self, r):
        self.asking = False; self.lit(r is not None)
        for it in (r or {}).get("items", []): self.seen, self.pending = it["seq"], it
        if self.pending and not self.busy: it, self.pending = self.pending, None; self.note("arrived", it["design"]); self.put({k: it[k] for k in ("family", "params", "knobs", "config", "epw", "mesh_f_max_hz")} | {"hornfab": {k: it[k] for k in ("run", "design", "type", "score")}}); self.build()
    # -- horn in
    def put(self, new): s = self.host.update_source(self.source | new, expected_revision=self.host.snapshot().revision); self.apply_source(s.source, s.revision)
    def build(self): self.status.setText("Building the horn"); self.host.generate(expected_revision=self.host.snapshot().revision)
    def knobs(self): p = self.source["params"]; return p["grid"]["knobs"] if "grid" in p else p
    def apply_source(self, source, revision):
        self.source = json.loads(json.dumps(source)); h = source.get("hornfab") or {}
        if h: self.name.setText(f"<b>{h['type']}</b><br>from run {h['run']}, horn {h['design']}, scored {h['score']:.2f} there")
        want = [k["key"] for k in source.get("knobs", [])]
        if want != list(self.rows):
            while self.grid.count(): self.grid.takeAt(0).widget().deleteLater()
            self.rows = {}
            for i, k in enumerate(source["knobs"]): s = QSlider(Qt.Horizontal); s.setRange(0, 1000); v = QLabel(""); v.setMinimumWidth(58); self.grid.addWidget(QLabel(k["label"]), i, 0); self.grid.addWidget(s, i, 1); self.grid.addWidget(v, i, 2); s.sliderReleased.connect(lambda key=k["key"]: self.edited(key)); self.rows[k["key"]] = (s, v, k)
        for key, (s, v, k) in self.rows.items(): x = float(self.knobs()[key]); s.blockSignals(True); s.setValue(round(1000*(x-k["lo"])/(k["hi"]-k["lo"]))); s.blockSignals(False); v.setText(f"{x:.4g} {k['unit'] or ''}")
    def edited(self, key):
        s, _, k = self.rows[key]; self.knobs()[key] = k["lo"] + (k["hi"]-k["lo"])*s.value()/1000; self.note("edited", key, self.knobs()[key]); self.put({"params": self.source["params"]}); self.build()
    # -- solve back. Boundary Lab solves its own cleaned copy of the mesh, so the solve does not name our file. It never accepts a mesh whose recipe
    # changed meanwhile, and never builds while solving, so the recipe at the last acceptance is the horn that was solved.
    def event(self, e):
        if e.kind == "geometry_accepted": self.accepted = self.host.snapshot().source; self.note("accepted")
    def set_operation_state(self, state):                              # called for every solve, also one started with Boundary Lab's own button
        was, self.busy = self.busy, state.active; [s.setEnabled(not self.busy) for s, _, _ in self.rows.values()]
        if was and not self.busy: self.status.setText(""); QTimer.singleShot(150, lambda: self.futures.append((self.host.services.current_result(), self.finished)))
    def finished(self, r):
        if r.run_id == self.last_run or not r.complete or not (self.accepted or {}).get("family"): return
        self.last_run, src, n = r.run_id, self.accepted, r.excitation_ids; self.note("solve ended", r.run_id[:8], f"{len(r.frequencies_hz)} frequencies", list(n), [f"{m.id}" for m in r.compiled_system.meshes], r.provenance.backend_id)
        me = next((i for i, x in enumerate(n) if x.startswith(self.host.document_id + "/")), 0); self.note("source used", n[me])          # a whole speaker has several sources: take the horn's own, never just the first
        q = lambda i: r.quantity(i).values[:, me, :]; d = r.domains; f = io.BytesIO()
        np.savez(f, f=r.frequencies_hz, ang=d["observation:horizontal-polar"].coordinates["angle_deg"], h=q("acoustic:pressure:horizontal-polar"), v=q("acoustic:pressure:vertical-polar"), s=q("acoustic:pressure:sphere"), th=d["observation:sphere"].coordinates["theta_polar_rad"], ph=d["observation:sphere"].coordinates["phi_azimuth_rad"])
        self.status.setText("Sending the solve to HornFab"); self.note("sending", len(f.getvalue())); self.call("/api/bl/result", self.scored, {"run": src["hornfab"]["run"], "parent": src["hornfab"]["design"], "family": src["family"], "params": src["params"], "bl_run": r.run_id, "engine": r.provenance.backend_id, "npz_b64": base64.b64encode(f.getvalue()).decode()})
    def scored(self, s):
        if s is None: self.status.setText("HornFab did not answer. The solve is still here."); return
        self.note("scored", s["J"], s["design"], s["edited"]); self.score.setText(f"{s['J']:.2f}"); self.detail.setText(f"Width {s['bw_h']:.0f}° (want {s['th']:.0f}°)   Height {s['bw_v']:.0f}° (want {s['tv']:.0f}°)   DI {s['di']:.1f} dB"); self.status.setText(f"Saved in HornFab as horn {s['design']}" + (" (your edit)" if s["edited"] else ""))
    def dispose(self): self.timer.stop()
def create_editor(parent, host): return Editor(parent, host)
