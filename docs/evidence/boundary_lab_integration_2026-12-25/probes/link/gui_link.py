"""PROBE. The real Boundary Lab window with the HornFab link panel. Waits for a horn from the HornFab browser app, then presses Boundary Lab's own Solve button."""
import os, sys, time, signal, subprocess
from pathlib import Path
out, limit = Path(sys.argv[1]), float(sys.argv[2]); NF = int(os.environ.get("NF", "12")); out.mkdir(parents=True, exist_ok=True)
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, str(out/"settings"))
app = QApplication([])
import blab.generators.catalog as C
from blab.generators.catalog import ProviderCatalog
cat = ProviderCatalog([Path(os.environ["PLUGIN_ROOT"])], enabled={"hornfab.link"}); cat.scan(); C._catalog = cat
from blab.ui.settings import application_settings
s = application_settings(); [s.setValue(k, v) for k, v in {"providers/enabled": ["hornfab.link"], "providers/vented_enclosure_introduced": True, "preferences/polar_angle_step_deg": 2.5, "preferences/polar_observation_distance_m": 10.0, "preferences/spherical_sampling_enabled": True, "preferences/balloon_angle_precision_deg": 10.0}.items()]; s.sync()
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1680, 1000); w.show(); t0 = time.time(); say = lambda *a: print(f"{time.time():.3f} {time.time()-t0:6.1f}s", *a, flush=True); box = []
def pump(sec=0.0, until=None):
    e = time.time() + sec
    while time.time() < e and not (until and until()):
        app.processEvents(); time.sleep(0.004); m = app.activeModalWidget()
        if m is not None and m not in box: box.append(m); say("DIALOG", type(m).__name__, getattr(m, "text", lambda: "")()[:200]); m.close()
pump(1.5); w.add_generator_document("hornfab.link"); w.freq_count_spin.setValue(NF); w.frequency_control.set_range(500, 1600); w._update_project_frequency(); w.symmetry = "xy"; pump(0.5); d = w.active_generator_document(); ed, _ = w._provider_editors[d.id]
say("window open, panel says:", ed.lamp.text().split("</span>")[-1].strip()); w.grab().save(str(out/"bl_1_waiting.png"))
seen = lambda k: [x for x in ed.log if x[1] == k]; docs = lambda: w.generated_geometry_by_document_id.get(d.id)
def solve(tag):
    pump(1.0); say("pressing Boundary Lab's own button:", w.solve_button.text(), "enabled", w.solve_button.isEnabled()); n = len(seen("scored")); t = time.time(); QTest.mouseClick(w.solve_button, Qt.LeftButton)
    while time.time()-t0 < limit and len(seen("scored")) == n:
        pump(8, lambda: len(seen("scored")) > n); st = w.solve_controller.state; say("   ...", st.phase.value, st.message[:150])
        if st.phase.value == "completed" and not ed.busy and len(seen("scored")) == n: say("PANEL LOG", *[x[1:] for x in ed.log][-4:]); break
    x = seen("scored"); say(f"solve and score came back in {time.time()-t:.1f} s:" if len(x) > n else "NOTHING CAME BACK", x[-1][2:] if x else ""); pump(1.5); w.grab().save(str(out/f"bl_{tag}.png"))
pump(40, lambda: seen("arrived") and docs() is not None and not ed.busy); a = seen("arrived"); say("horn arrived and is drawn" if a and docs() is not None else "NO HORN", a[0][2] if a else "", f"arrived at {a[0][0]:.3f}" if a else ""); pump(1.0); w.grab().save(str(out/"bl_2_arrived.png"))
if a: solve("3_solved"); say("saved with results:", w.project_workflow._save_project_to_path(out/"horn_with_results.blab", True))
if a and len(sys.argv) > 3:
    key, frac = sys.argv[3], float(sys.argv[4]); sl = ed.rows[key][0]; g = docs(); sl.setSliderDown(True); sl.setValue(round(1000*frac)); sl.setSliderDown(False); pump(20, lambda: docs() is not g and not ed.busy); say("slider moved in Boundary Lab:", key, "->", ed.rows[key][1].text(), "| rebuilt", docs() is not g); solve("4_edited")
print("panel log:", *[x[1:] for x in ed.log], sep="\n   ", flush=True); (out/"project.blab.json").unlink(missing_ok=True)
say("dialogs seen:", len(box))
for q in subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split(): os.kill(int(q), signal.SIGTERM)
os._exit(0)
