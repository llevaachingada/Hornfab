"""PROBE. Is an "Open in Boundary Lab" button just "write the project, start the app with it"? Uses Boundary Lab's own start-up code (blab.gui.main) unmodified; a
timer only reads the window state and closes it. usage: open_button.py <project.blab.json> <settings dir>"""
import sys, time
from pathlib import Path
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, sys.argv[2])
import blab.gui as gui
t0 = time.time(); prj = Path(sys.argv[1]).resolve(); before = prj.read_bytes(); seen = []
_exec = QApplication.exec
def run(*a):
    def look():
        app = QApplication.instance(); m = app.activeModalWidget()
        if m is not None: seen.append(f"{type(m).__name__}: {m.text()[:120] if hasattr(m, 'text') else ''}"); m.close(); return
        w = next((x for x in app.topLevelWidgets() if type(x).__name__ == "MainWindow"), None)
        if w is None: return
        if (w.project_path and Path(w.project_path).resolve() == prj) or time.time()-t0 > 40:
            QTimer.singleShot(1500, lambda: report(w))
    def report(w):
        if getattr(report, "done", False): return
        report.done = True
        print(f"window: {w.windowTitle()} | project open in it: {w.project_path.name if w.project_path else None}"); print("messages on screen:", seen); print(f"opened by the app's own command line in {time.time()-t0:.1f} s"); w.close(); QApplication.exit(0)
    t = QTimer(); t.timeout.connect(look); t.start(200); run.t = t
    return _exec()
QApplication.exec = staticmethod(run)
try: gui.main([str(prj)])
except SystemExit: pass
print("project file untouched:", prj.read_bytes() == before)
