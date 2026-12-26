"""PROBE. Opens a whole speaker staged by HornFab's existing bridge in the real Boundary Lab window, solves it there, takes a picture."""
import json, os, sys, time, signal, subprocess
from pathlib import Path
src, out, limit = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
d = json.loads(src.read_text()); ch = lambda v: {"delay_ms": 0.0, "hpf": {}, "level_db": 0.0, "lpf": {}, "polarity": 1, "voltage_v": v}
d["component_channel_by_id"] = {"vented/driver": "woofer", "component:horn": "horn"}; d["channel_config_by_name"] = {"woofer": ch(2.83), "horn": ch(2.83)}; d["max_spl_limits_by_channel"] = {"woofer": {"pmax_w": 200.0, "xmax_mm": 6.0}}
pp = d.get("project_preferences") or {}; pp |= {"freq_min_hz": 60, "freq_max_hz": 1600, "freq_count": 10, "polar_angle_step_deg": 5.0, "polar_observation_distance_m": 2.0, "spherical_sampling_enabled": False}; d["project_preferences"] = pp
prj = src.parent / "gui_copy.blab.json"; prj.write_text(json.dumps(d))
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, str(out/"settings"))
app = QApplication([])
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1680, 1000); w.show(); t0 = time.time(); msgs = []
def pump(sec):
    e = time.time()+sec
    while time.time() < e: app.processEvents(); time.sleep(0.005)
pump(1.5)
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QTimer
def closer():
    m = app.activeModalWidget()
    if m is not None:
        msgs.append((type(m).__name__, getattr(m, "text", lambda: "")()[:160] if hasattr(m, "text") else "")); 
        for b in (m.buttons() if isinstance(m, QMessageBox) else []):
            if m.buttonRole(b) in (QMessageBox.AcceptRole, QMessageBox.YesRole): b.click(); return
        m.accept() if hasattr(m, "accept") else m.close()
tm = QTimer(); tm.timeout.connect(closer); tm.start(300)
w.open_recent_project(prj); pump(6); w.grab().save(str(out/"0_loaded.png")); print("loaded, dialogs:", msgs, flush=True)
for k in ("electrical_impedance", "excursion", "transducer_excursion", "max_spl"):
    if k in w.plot_docks: w.plot_docks[k].show()
print("docks:", list(w.plot_docks), flush=True); w.start_solve(); last = -1
while time.time()-t0 < limit:
    pump(0.5); s = w.solved_system; n = len(getattr(s, "frequencies_hz", [])) if s is not None else 0
    if n != last: last = n; print(f"{time.time()-t0:5.1f} s solved {n}", flush=True)
    if s is not None and getattr(s, "complete", False): break
pump(3); w.grab().save(str(out/"1_done.png")); print("done", round(time.time()-t0, 1), "s | dialogs:", msgs, flush=True)
for q in subprocess.run(["pgrep","-P",str(os.getpid())],capture_output=True,text=True).stdout.split(): os.kill(int(q), signal.SIGTERM)
os._exit(0)
