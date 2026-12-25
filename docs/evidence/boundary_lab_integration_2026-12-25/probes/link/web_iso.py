"""PROBE. Which mix crashes? usage: web_iso.py MODE URL   MODE: web | vtk+web | bl+web | bl+web-late"""
import sys, os, time
mode, url = sys.argv[1], sys.argv[2]
from PySide6.QtCore import Qt, QCoreApplication, QTimer, QUrl, QSettings
from PySide6.QtWidgets import QApplication, QMainWindow
if "gles" in mode: QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
if "early" in mode: import PySide6.QtWebEngineWidgets
a = QApplication([]); t0 = time.time()
def pump(s):
    e = time.time()+s
    while time.time() < e: a.processEvents(); time.sleep(.004)
if mode.startswith("vtk"):
    import pyvista as pv; from pyvistaqt import QtInteractor
    m = QMainWindow(); q = QtInteractor(m); m.setCentralWidget(q); q.add_mesh(pv.Sphere()); m.resize(500, 400); m.show(); pump(1.5); print("3D view up", flush=True)
from PySide6.QtWebEngineWidgets import QWebEngineView
v = QWebEngineView(); got = []; v.loadFinished.connect(got.append); v.resize(900, 700); v.setUrl(QUrl(url)); v.show(); pump(9); print(mode, "| loaded:", got, "| title:", v.title(), flush=True); v.grab().save(sys.argv[3]) if len(sys.argv) > 3 else None
os._exit(0)
