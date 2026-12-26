"""PROBE. One Boundary Lab project, two live design tabs: Boundary Lab's own vented box, and a horn sent from the HornFab app. Solve it, save it, then edit the horn in its own tab."""
import json, os, sys, time, signal, subprocess
from pathlib import Path
import numpy as np
out, limit = Path(sys.argv[1]), float(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPlainTextEdit, QTextEdit
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, str(out/"settings"))
app = QApplication([])
import blab.generators.catalog as C
from blab.generators.catalog import ProviderCatalog
on = {"hornfab.link", "blab.vented_enclosure"}; cat = ProviderCatalog([Path(os.environ["PLUGIN_ROOT"]), Path(os.environ["BL_PLUGINS"])], enabled=on); cat.scan(); C._catalog = cat
from blab.ui.settings import application_settings
s = application_settings(); [s.setValue(k, v) for k, v in {"providers/enabled": sorted(on), "providers/vented_enclosure_introduced": True, "preferences/polar_angle_step_deg": 5.0, "preferences/polar_observation_distance_m": 10.0, "preferences/spherical_sampling_enabled": True, "preferences/balloon_angle_precision_deg": 15.0}.items()]; s.sync()
from blab.project.model import replace_generator_document
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1680, 1000); w.show(); t0 = time.time(); say = lambda *a: print(f"{time.time()-t0:6.1f}s", *a, flush=True); box = []
def pump(sec=0.0, until=None):
    e = time.time() + sec
    while time.time() < e and not (until and until()): app.processEvents(); time.sleep(0.004)
from PySide6.QtCore import QTimer
def reader():                                                                            # dialogs block, so a timer reads and closes them
    m = app.activeModalWidget()
    if m is not None: txt = [f() for f in (getattr(m, "text", None), getattr(m, "informativeText", None)) if f] or [x.toPlainText() if hasattr(x, "toPlainText") else x.text() for x in m.findChildren(QLabel) + m.findChildren(QPlainTextEdit) + m.findChildren(QTextEdit)]; box.append(txt); say("DIALOG", type(m).__name__, m.windowTitle(), txt); m.close()
tm = QTimer(); tm.timeout.connect(reader); tm.start(250)
idle = lambda: not (w.geometry_controller.active or w.solve_controller.active or w.preparations.active)
pump(1.5); w.symmetry = "off"; w.freq_count_spin.setValue(int(os.environ.get("NF", "3"))); w.frequency_control.set_range(100, 800); w._update_project_frequency()
for d in list(w.generator_documents):                                                    # drop the empty starter tab
    if d.provider_id == "ath": w.generator_documents = tuple(x for x in w.generator_documents if x.id != d.id)
w.rebuild_generator_document_tabs(); w.add_generator_document("blab.vented_enclosure"); b = w.active_generator_document().id; w.add_generator_document("hornfab.link"); h = w.active_generator_document().id
name = lambda i, n: setattr(w, "generator_documents", replace_generator_document(w.generator_documents, i, name=n)); name(b, "15 inch ported box"); name(h, "HornFab horn"); w.rebuild_generator_document_tabs(); say("tabs:", [w.editor_tabs.tabText(i) for i in range(w.editor_tabs.count())])
be, bh = w._provider_editors[b]; he, hh = w._provider_editors[h]; doc = lambda i: next(x for x in w.generator_documents if x.id == i); geo = lambda i: w.generated_geometry_by_document_id.get(i)
new = bh.snapshot().source | {"width_m": .60, "height_m": .62, "depth_m": .42, "driver_diameter_m": .33, "cone_depth_m": .07, "surround_width_m": .02, "cap_diameter_m": .10, "driver_y_m": .095, "port_y_m": -.215, "port_length_m": .20, "port_area_m2": .0079, "port_wall_m": .004, "mesh_size_m": .07, "detail_size_m": .03}
sn = bh.update_source(new, expected_revision=bh.snapshot().revision); be.apply_source(sn.source, sn.revision); bh.generate(expected_revision=sn.revision); pump(40, lambda: geo(b) is not None and idle()); say("Boundary Lab built its box:", geo(b) is not None, [c.id for c in w.project.physical_system.components] if w.project.physical_system else None)
seen = lambda k: [x for x in he.log if x[1] == k]; pump(30, lambda: seen("accepted") and geo(h) is not None and idle()); say("horn from the HornFab app arrived:", [x[2] for x in seen("arrived")], "| parts now:", [c.id for c in w.project.physical_system.components])
g0 = geo(h); x = lambda kind: {"filter": "linkwitz_riley", "frequency_hz": 500.0, "order": 4, "type": kind}; he.put({"mesh_f_max_hz": 800.0}); he.build(); pump(25, lambda: geo(h) is not g0 and idle())
import meshio
hp = 1000*meshio.read(geo(h).meshes[0].mesh_path).points; top = 310.0; dy = round(top + 12 - float(hp[:, 1].min())); dz = round(-float(hp[:, 2].max()))
w.generator_documents = replace_generator_document(w.generator_documents, h, mesh_translation_mm=(0.0, float(dy), float(dz))); w._refresh_mesh_preview(); pump(6, idle); pump(1.0); say("horn moved on top of the box:", doc(h).mesh_translation_mm, "mm")
w.active_generator_document_id = h; w.editor_tabs.setCurrentIndex(w.active_generator_document_index()); pump(1); w.grab().save(str(out/"two_1_built.png"))
# channels like a two-way: woofer below 500 Hz, horn above
x = lambda kind: {"filter": "linkwitz_riley", "frequency_hz": 500.0, "order": 4, "type": kind}; ch = lambda **k: {"delay_ms": 0.0, "hpf": {}, "lpf": {}, "level_db": 0.0, "polarity": 1, "voltage_v": 2.83} | k
comp = [c.id for c in w.project.physical_system.components]; drv = [c for c in comp if "driver" in c]; hrn = [c for c in comp if c not in drv]
w.project.component_channel_by_id = {**{c: "woofer" for c in drv}, **{c: "horn" for c in hrn}}; w.project.channel_config_by_name = {"woofer": ch(lpf=x("lowpass")), "horn": ch(hpf=x("highpass"))}
p1 = out/"speaker.blab.json"; say("saved:", w.project_workflow._save_project_to_path(p1), f"{p1.stat().st_size/1024:.0f} KB")
if w.solve_button.isEnabled():
    t = time.time(); QTest.mouseClick(w.solve_button, Qt.LeftButton); say("pressed Boundary Lab's own Solve")
    while time.time()-t0 < limit:
        pump(8, lambda: w.solve_controller.state.phase.value in ("completed", "failed")); st = w.solve_controller.state; say("   ...", st.phase.value, st.message[:150])
        if st.phase.value in ("completed", "failed"): break
    pump(3); r = w.solved_system; say(f"solved in {time.time()-t:.1f} s:", r is not None and r.complete, "| sources:", list(r.excitation_ids) if r else None, "|", sorted(r.quantities)[:12] if r else None); w.grab().save(str(out/"two_2_solved.png")); say("panel:", *[z[1:] for z in he.log][-4:])
    p2 = out/"speaker_with_results.blab"; say("saved with results:", w.project_workflow._save_project_to_path(p2, True), f"{p2.stat().st_size/1024:.0f} KB" if p2.exists() else "")
# edit the horn from its own tab: does the box survive, and does the horn stay where it was put?
key = list(he.rows)[1]; sl = he.rows[key][0]; g = geo(h); sl.setValue(200); sl.setSliderDown(True); sl.setSliderDown(False); pump(20, lambda: geo(h) is not g and idle()); say("horn edited in its tab:", key, he.rows[key][1].text(), "| rebuilt", geo(h) is not g, "| position kept", doc(h).mesh_translation_mm, "| parts", [c.id for c in w.project.physical_system.components], "| channels", w.project.component_channel_by_id)
say("dialogs seen:", len(box))
for q in subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split(): os.kill(int(q), signal.SIGTERM)
os._exit(0)
