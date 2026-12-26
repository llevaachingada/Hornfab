"""PROBE. Boundary Lab's real window plus the HornFab page in a web view. MODE words: early (web part loaded before the app starts), late, nofmt, pane"""
import sys, os, time
mode, url, png = sys.argv[1], sys.argv[2], sys.argv[3]
from pathlib import Path
from PySide6.QtCore import QSettings, QUrl, Qt, QCoreApplication
if "early" in mode: import PySide6.QtWebEngineWidgets
if "share" in mode: QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PySide6.QtWidgets import QApplication, QDockWidget
QSettings.setDefaultFormat(QSettings.IniFormat)
for sc in (QSettings.UserScope, QSettings.SystemScope): QSettings.setPath(QSettings.IniFormat, sc, png + "_settings")
app = QApplication([]); t0 = time.time()
def pump(s):
    e = time.time()+s
    while time.time() < e: app.processEvents(); time.sleep(.004)
from PySide6.QtWebEngineWidgets import QWebEngineView
if "webfirst" in mode: v = QWebEngineView(); v.setUrl(QUrl(url)); v.resize(900, 700); v.show(); pump(3); print("web first, title:", v.title(), flush=True)
import blab.generators.catalog as C
from blab.generators.catalog import ProviderCatalog
cat = ProviderCatalog([], enabled=set()); cat.scan(); C._catalog = cat
from blab.ui.main_window import MainWindow
w = MainWindow(); w.resize(1500, 950); w.show(); pump(1.5); print("Boundary Lab up", flush=True)
if "webfirst" not in mode: v = QWebEngineView(); print("view made", flush=True); v.setUrl(QUrl(url)); v.resize(900, 700); v.show()
got = []; v.loadFinished.connect(got.append); pump(7); print(mode, "| loaded:", got, "| title:", v.title(), flush=True); app.primaryScreen().grabWindow(0).save(png + ".png"); os._exit(0)
