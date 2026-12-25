"""PROBE. A fresh Boundary Lab window opens a saved .blab file. Are the tabs live, are the stored solves drawn without solving again?"""
import os, sys, time, signal, subprocess
from pathlib import Path
src, out, docks = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].split(","); out.parent.mkdir(parents=True, exist_ok=True)
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QLabel
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, str(out.parent/("settings_"+out.stem)))
app = QApplication([])
import blab.generators.catalog as C
from blab.generators.catalog import ProviderCatalog
on = {"hornfab.link", "blab.vented_enclosure"}; cat = ProviderCatalog([Path(os.environ["PLUGIN_ROOT"]), Path(os.environ["BL_PLUGINS"])], enabled=on); cat.scan(); C._catalog = cat
from blab.ui.settings import application_settings
s = application_settings(); s.setValue("providers/enabled", sorted(on)); s.setValue("providers/vented_enclosure_introduced", True); s.sync()
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1680, 1000); w.show(); t0 = time.time(); say = lambda *a: print(f"{time.time()-t0:6.1f}s", *a, flush=True)
def pump(sec, until=None):
    e = time.time() + sec
    while time.time() < e and not (until and until()): app.processEvents(); time.sleep(0.004)
def reader():
    m = app.activeModalWidget()
    if m is not None: say("DIALOG", m.windowTitle(), [x.text() for x in m.findChildren(QLabel)][:3]); m.close()
tm = QTimer(); tm.timeout.connect(reader); tm.start(250); pump(1.0); say("plot panes on offer:", list(w.plot_docks)); t = time.time(); w.open_recent_project(src); pump(15, lambda: w.solved_system is not None and not w.preparations.active); r = w.solved_system
say(f"opened in {time.time()-t:.1f} s | tabs:", [(d.name, d.provider_id, "live" if d.id in w._provider_editors else "placeholder") for d in w.generator_documents]); say("stored solve:", None if r is None else f"{len(r.frequencies_hz)} frequencies, complete {r.complete}, status {r.status}, engine {r.provenance.backend_id}", "| solving now:", w.solve_controller.active)
for d in w.generator_documents:
    if d.provider_id == "hornfab.link": e = w._provider_editors[d.id][0]; say("horn tab:", d.source["hornfab"], "| sliders", len(e.rows), "| position", d.mesh_translation_mm); w.active_generator_document_id = d.id; w.editor_tabs.setCurrentIndex(w.active_generator_document_index())
for k in docks:
    if k in w.plot_docks: w.plot_docks[k].show(); w.plot_docks[k].raise_()
pump(5); w.grab().save(str(out)); say("picture:", out.name)
for q in subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split(): os.kill(int(q), signal.SIGTERM)
os._exit(0)
