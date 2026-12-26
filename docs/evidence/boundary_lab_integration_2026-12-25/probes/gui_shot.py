"""PROBE. Opens the real Boundary Lab desktop window, adds the HornFab panel, runs a short search, takes screenshots."""
import json, os, sys, time
from pathlib import Path
out, tries, limit = Path(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtWidgets import QApplication
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, str(out/"settings"))
app = QApplication([])
import blab.generators.catalog as C
from blab.generators.catalog import ProviderCatalog
SHOT = os.environ.get("SHOT")
cat = ProviderCatalog([Path(os.environ["PLUGIN_ROOT"])], enabled={"hornfab.horns"}); cat.scan(); C._catalog = cat
from blab.ui.settings import application_settings
s = application_settings(); s.setValue("providers/enabled", ["hornfab.horns"]); s.setValue("providers/vented_enclosure_introduced", True); s.setValue("preferences/polar_angle_step_deg", 5.0); s.setValue("preferences/spherical_sampling_enabled", True); s.setValue("preferences/balloon_angle_precision_deg", 10.0); s.sync()
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1680, 1000); w.show(); t0 = time.time()
def pump(sec):
    e = time.time()+sec
    while time.time() < e: app.processEvents(); time.sleep(0.005)
pump(2); w.grab().save(str(out/"0_open.png")); print("window open", w.windowTitle(), flush=True)
print("menu:", [a.data() for a in w.add_design_menu.actions()], flush=True)
w.add_generator_document("hornfab.horns"); pump(1); d = w.active_generator_document(); print("document:", d.provider_id, d.name, flush=True)
first = w.generator_documents[0]
ed, host = w._provider_editors[d.id]
pass
try:
    w.freq_count_spin.setValue(22 if SHOT else 6); w.frequency_control.set_range(*((500, 2500) if SHOT else (700, 1600))); w._update_project_frequency(); w.symmetry = "xy"; print("symmetry:", w.symmetry, "freqs:", w.frequency_range(), flush=True)
except Exception as e: print("freq set via method failed:", type(e).__name__, e, [n for n in dir(w) if "freq" in n.lower()][:12], flush=True)
pump(0.5); w.grab().save(str(out/"1_panel.png")); print("panel errors so far:", [x for x in ed.log if x[0] != "try"], flush=True)
if SHOT:
    ed.put(json.loads(SHOT)); 
    for k in ("horizontal_isobar", "vertical_isobar"): w.plot_docks[k].show()
    pump(0.5)
ed.start(tries); shot = 0
while time.time()-t0 < limit:
    pump(0.25); n = len(ed.hist.y)
    if n > shot: shot = n; print(f"{time.time()-t0:6.1f}s  try {n-1}", [f"{x:.2f}" if isinstance(x, float) else x for x in ed.log[-1][1:5]], flush=True); w.grab().save(str(out/f"2_try{n-1:02d}.png"))
    if ed.phase == "idle" and n: break
    bad = [x for x in ed.log if x[0] != "try"]
    if bad: print("PROBLEM", bad[-3:], flush=True); break
pump(2); w.grab().save(str(out/"3_done.png")); print("phase", ed.phase, "| status:", ed.status.text(), "| total", round(time.time()-t0, 1), "s", flush=True)
json.dump([x for x in ed.log], open(out/"log.json", "w"), default=str)

import signal, subprocess
for q in subprocess.run(["pgrep","-P",str(os.getpid())],capture_output=True,text=True).stdout.split(): os.kill(int(q), signal.SIGTERM)
os._exit(0)
