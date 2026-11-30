"""Frequency-sweep research viewer, using the existing validated field evaluator/cache."""
from __future__ import annotations
import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse
import os

from acoustic_field_3d import Viewer, make_handler, HERE

GUI_CSS = HERE.parents[1]/"hornlab_search"/"gui"/"static"/"app.css"


class SweepViewer(Viewer):
    def __init__(self, args):
        super().__init__(args)
        # Keep original presets/cache keys intact. Wide planes have their own physical key.
        self.presets.update({
            "wide-"+name: dict(zlim=p["zlim"],side=p["side"]*1.5)
            for name,p in list(self.presets.items())
        })
        self.field_lock = Lock()
        self.surface_lock = Lock()

    def field(self, *args, **kwargs):
        # One numerical evaluator at a time; metadata and surface reads stay responsive.
        with self.field_lock:
            return super().field(*args, **kwargs)

    def surface(self, freq):
        with self.surface_lock:
            return dict(super().surface(freq), frequency=freq)


def handler(viewer):
    parent = make_handler(viewer)

    class Handler(parent):
        def send_bytes(self, *args, **kwargs):
            try:
                super().send_bytes(*args, **kwargs)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                self.send_bytes((HERE/"acoustic_field_3d_v3.html").read_bytes(),"text/html; charset=utf-8")
            elif path == "/gui-style.css":
                self.send_bytes(GUI_CSS.read_bytes(),"text/css; charset=utf-8")
            else:
                super().do_GET()

    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("--mesh",type=Path)
    p.add_argument("--frequency",type=float,default=1849.28)
    p.add_argument("--samples",type=int,default=61)
    p.add_argument("--offset-mm",type=float,default=.123)
    p.add_argument("--clearance-mm",type=float,default=5)
    p.add_argument("--forward",type=float,default=2.5)
    p.add_argument("--port",type=int,default=8766)
    p.add_argument("--cache-dir",type=Path,default=HERE.parents[1]/"scratch"/"acoustic_field_cache_v2")
    a=p.parse_args()
    if not 21<=a.samples<=151 or a.offset_mm==0 or a.clearance_mm<=0 or not .5<=a.forward<=5:
        p.error("Invalid sampling, offset, clearance or extent")
    viewer=SweepViewer(a)
    print(f"Frequency sweep viewer http://127.0.0.1:{a.port}/; Ctrl+C to stop",flush=True)
    with ThreadingHTTPServer(("127.0.0.1",a.port),handler(viewer)) as srv:
        srv.serve_forever()


if __name__=="__main__":
    main()
