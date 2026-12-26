"""PROBE. HornFab panel inside Boundary Lab. All HornFab work happens in HornFab's own process (brain.py)."""
import json, os, tempfile, time
from pathlib import Path
import numpy as np
from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget
from blab.generators.host import SolveCommand
KN = {"a_deg": ("Coverage half-angle", 25., 50., "°"), "L_mm": ("Depth", 150., 330., " mm"), "a0_deg": ("Throat angle", 8., 22., "°"), "s": ("Mouth flare", .2, 1., ""), "aspect_ratio": ("Width / height", 1., 1.6, "")}
class History(QWidget):
    def __init__(self): super().__init__(); self.y = []; self.setMinimumHeight(120)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); w, h = self.width(), self.height(); p.setPen(QPen(QColor("#8a8f98"), 1)); p.drawLine(34, h-18, w-6, h-18); p.drawLine(34, 6, 34, h-18)
        if not self.y: return
        y = np.minimum(self.y, 40.); lo, hi = 0., max(10., float(max(y))*1.05); X = lambda i: 40+(w-54)*i/max(1, len(y)-1); Yf = lambda v: (h-18)-(h-26)*(v-lo)/(hi-lo); best = np.minimum.accumulate(y)
        p.setPen(QPen(QColor("#d97706"), 2)); [p.drawLine(X(i-1), Yf(best[i-1]), X(i), Yf(best[i])) for i in range(1, len(y))]
        p.setPen(Qt.NoPen); p.setBrush(QColor("#2563eb")); [p.drawEllipse(int(X(i))-3, int(Yf(v))-3, 7, 7) for i, v in enumerate(y)]
        p.setPen(QColor("#6b7280")); p.drawText(2, 14, f"{hi:.0f}"); p.drawText(8, h-14, "0"); p.drawText(w-150, h-4, "each dot = one solved horn")
class Editor:
    def __init__(self, parent, host):
        self.host, self.source, self.revision, self.left, self.phase, self.t = host, {}, "", 0, "idle", {}; self.log = []; self.futures = []
        self.widget = QWidget(parent); col = QVBoxLayout(self.widget); head = QLabel("HornFab"); f = QFont(); f.setPointSize(15); f.setBold(True); head.setFont(f); col.addWidget(head)
        col.addWidget(QLabel("Family: OSSE   ·   Brief: 75° × 60°, 700 Hz up   ·   probe build"))
        g = QGroupBox("Shape"); grid = QGridLayout(g); self.sl = {}
        for i, (k, (name, lo, hi, unit)) in enumerate(KN.items()):
            s = QSlider(Qt.Horizontal); s.setRange(0, 1000); v = QLabel(""); v.setMinimumWidth(64); grid.addWidget(QLabel(name), i, 0); grid.addWidget(s, i, 1); grid.addWidget(v, i, 2); s.sliderReleased.connect(self.edited); self.sl[k] = (s, v)
        col.addWidget(g); g = QGroupBox("HornFab score (lower is better)"); v = QVBoxLayout(g); self.score = QLabel("—"); f = QFont(); f.setPointSize(24); f.setBold(True); self.score.setFont(f); self.detail = QLabel("Generate and solve once to score this horn."); self.detail.setWordWrap(True); v.addWidget(self.score); v.addWidget(self.detail); col.addWidget(g)
        g = QGroupBox("Search"); v = QVBoxLayout(g); row = QHBoxLayout(); self.n = QSpinBox(); self.n.setRange(1, 500); self.n.setValue(12); self.go = QPushButton("Search for a better horn"); self.go.clicked.connect(lambda: self.start(self.n.value())); row.addWidget(QLabel("Tries")); row.addWidget(self.n); row.addWidget(self.go, 1); v.addLayout(row); self.hist = History(); v.addWidget(self.hist); self.status = QLabel("Ready"); v.addWidget(self.status); col.addWidget(g); col.addStretch(1)
        self.brain = QProcess(self.widget); env = QProcessEnvironment.systemEnvironment(); env.insert("PYTHONPATH", os.environ["HORNFAB_ROOT"]); self.brain.setProcessEnvironment(env); self.brain.setStandardErrorFile(os.environ.get("HORNFAB_LOG", os.devnull)); self.brain.readyReadStandardOutput.connect(self.reply); self.brain.start(os.environ["HORNFAB_PYTHON"], [str(Path(__file__).with_name("brain.py"))]); self.wait = []
        host.services.subscribe(self.event); self.timer = QTimer(self.widget); self.timer.timeout.connect(self.poll); self.timer.start(15)
    def later(self, fut, fn): self.futures.append((fut, fn))
    def poll(self):
        for it in [x for x in self.futures if x[0].done()]:
            self.futures.remove(it)
            try: it[1](it[0].result())
            except Exception as e: self.status.setText(f"{type(e).__name__}: {e}"); self.log.append(("error", str(e)))
    def ask(self, fn, **q): self.wait.append(fn); self.brain.write((json.dumps(q)+"\n").encode())
    def reply(self):
        while self.brain.canReadLine(): self.wait.pop(0)(json.loads(bytes(self.brain.readLine()).decode()))
    def apply_source(self, source, revision):
        self.source, self.revision = dict(source), revision
        for k, (s, v) in self.sl.items(): _, lo, hi, u = KN[k]; x = float(source["params"][k]); s.blockSignals(True); s.setValue(int(1000*(x-lo)/(hi-lo))); s.blockSignals(False); v.setText(f"{x:.4g}{u}")
    def put(self, params):
        s = self.host.update_source(self.source | {"params": self.source["params"] | params}, expected_revision=self.host.snapshot().revision); self.apply_source(s.source, s.revision); return s
    def edited(self): self.put({k: KN[k][1]+(KN[k][2]-KN[k][1])*s.value()/1000 for k, (s, _) in self.sl.items()})
    def start(self, n): self.left, self.hist.y = n, []; self.go.setEnabled(False); self.ask(lambda _: self.next(first=True), cmd="start", knobs={k: v[1:3] for k, v in KN.items()}, x0={k: self.source["params"][k] for k in KN})
    def next(self, first=False):
        if first: return self.run_one({}, tell=False)
        if self.left <= 0: self.phase = "idle"; self.go.setEnabled(True); self.finish(); return
        self.left -= 1; self.ask(lambda r: self.run_one(r["params"], tell=True), cmd="ask")
    def run_one(self, params, tell):
        self.tell = tell; self.t = {"t0": time.perf_counter()}; s = self.put(params) if params else self.host.snapshot(); self.phase = "generating"; self.status.setText("Building the horn"); self.host.generate(expected_revision=s.revision)
    def event(self, e):
        if e.kind == "geometry_accepted" and self.phase == "generating":
            self.t["geometry"] = time.perf_counter(); self.phase = "solving"; self.status.setText("Solving in Boundary Lab"); QTimer.singleShot(0, lambda: self.later(self.host.services.context(), lambda c: self.later(self.host.services.solve(SolveCommand(expected_revision=c.project_revision)), lambda j: None)))
        elif e.job is not None and self.phase == "solving":
            if e.job.state == "completed": self.phase = "scoring"; self.t["solve"] = time.perf_counter(); self.later(self.host.services.result(e.job.job_id), self.scored)
            elif e.job.state in ("failed", "cancelled"): self.log.append(("job", e.job.state, e.job.message)); self.status.setText(e.job.message)
    def scored(self, r):
        q = lambda i: r.quantity(i).values[:, 0, :]; d = r.domains; p = Path(tempfile.mkdtemp())/"r.npz"
        np.savez(p, f=r.frequencies_hz, ang=d["observation:horizontal-polar"].coordinates["angle_deg"], h=q("acoustic:pressure:horizontal-polar"), v=q("acoustic:pressure:vertical-polar"), s=q("acoustic:pressure:sphere"), th=d["observation:sphere"].coordinates["theta_polar_rad"], ph=d["observation:sphere"].coordinates["phi_azimuth_rad"])
        self.ask(self.show_score, cmd="score", npz=str(p), tell=self.tell)
    def show_score(self, s):
        self.t["score"] = time.perf_counter(); t = self.t; self.hist.y.append(s["J"]); self.hist.update(); best = min(self.hist.y); a = lambda x: float(np.nanmean(x))
        self.score.setText(f"{s['J']:.2f}"); self.detail.setText(f"Width {a(s['bw_h']):.0f}° (want {s['th']:.0f}°)   Height {a(s['bw_v']):.0f}° (want {s['tv']:.0f}°)   DI {a(s['di']):.1f} dB\nBest so far {best:.2f}, started at {self.hist.y[0]:.2f}")
        self.log.append(("try", s["J"], round(t["geometry"]-t["t0"], 2), round(t["solve"]-t["geometry"], 2), round(t["score"]-t["solve"], 2), dict(self.source["params"]))); self.status.setText(f"Try {len(self.hist.y)-1}: build {t['geometry']-t['t0']:.1f} s, solve {t['solve']-t['geometry']:.1f} s, score {t['score']-t['solve']:.2f} s"); QTimer.singleShot(0, self.next)
    def finish(self): self.status.setText(f"Done. {len(self.hist.y)-1} tries. Best {min(self.hist.y):.2f}, started at {self.hist.y[0]:.2f}")
    def set_operation_state(self, state): [s.setEnabled(not state.active) for s, _ in self.sl.values()]
    def dispose(self): self.timer.stop(); self.brain.kill()
def create_editor(parent, host): return Editor(parent, host)
