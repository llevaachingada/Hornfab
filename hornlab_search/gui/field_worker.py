"""Private persistent CPU worker for the GUI acoustic field bridge."""
from __future__ import annotations
import argparse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
from threading import Lock, BoundedSemaphore, Thread
from urllib.parse import urlparse, parse_qs
import sys
from .field_bridge import trace_path, portable_mesh
from .field_symmetry import evaluate


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--runs",type=Path,required=True)
    p.add_argument("--ready",type=Path,required=True)
    a=p.parse_args()
    token=os.environ["HORNLAB_FIELD_TOKEN"]
    sys.path.insert(0,str(a.root/"tools"/"visualizations"))
    from acoustic_field_3d_v3 import SweepViewer
    viewers=OrderedDict()
    viewer_lock=Lock()
    evaluator=BoundedSemaphore(1)

    def get_viewer(trace_id):
        with viewer_lock:
            if trace_id not in viewers:
                trace=trace_path(a.root,trace_id)
                import numpy as np
                with np.load(trace,allow_pickle=False) as archive:
                    mesh=portable_mesh(str(archive["mesh_path"]),a.runs)
                if mesh is None:
                    raise ValueError("Archived solved mesh unavailable in the configured runs tree")
                args=argparse.Namespace(trace=trace,mesh=mesh,frequency=1849.28,samples=31,
                    offset_mm=.123,clearance_mm=5,forward=2.5,
                    cache_dir=a.root/"scratch"/"acoustic_field_cache_v2")
                viewers[trace_id]=SweepViewer(args)
            viewers.move_to_end(trace_id)
            while len(viewers)>2:
                viewers.popitem(last=False)
            return viewers[trace_id]

    class Handler(BaseHTTPRequestHandler):
        def reply(self,data,status=200):
            try:
                body=json.dumps(data,allow_nan=False,separators=(",",":")).encode()
                self.send_response(status)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (ConnectionError,TimeoutError):
                self.close_connection=True

        def do_GET(self):
            if not hmac.compare_digest(self.headers.get("X-HornFab-Field",""),token):
                return self.reply({"error":"Unauthorized"},403)
            u=urlparse(self.path)
            q=parse_qs(u.query)
            try:
                if u.path not in ("/meta","/surface","/field"):
                    return self.reply({"error":"Not found"},404)
                v=get_viewer(q["trace"][0])
                if u.path=="/meta":
                    meta=v.metadata()
                    meta["sample_options"]=sorted(set([21,31]+meta["sample_options"]))
                    return self.reply(meta)
                if u.path=="/surface":
                    return self.reply(v.surface(float(q["frequency"][0])))
                if not evaluator.acquire(blocking=False):
                    return self.reply({"error":"Another field is evaluating. Retry after it finishes."},429)
                try:
                    data=evaluate(v,float(q["angle"][0]),float(q["frequency"][0]),
                        q.get("preset",["near"])[0],
                        int(q["samples"][0]) if "samples" in q else None,
                        float(q["offset"][0]) if "offset" in q else None)
                finally:
                    evaluator.release()
                return self.reply(data)
            except Exception as e:
                return self.reply({"error":str(e)},400)

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as srv:
        ready=a.ready.with_suffix(".tmp")
        ready.write_text(json.dumps({"port":srv.server_port}),encoding="utf-8")
        ready.replace(a.ready)
        # EOF also arrives when the owning GUI process is terminated unexpectedly.
        def watch_parent():
            sys.stdin.buffer.read(1)
            srv.shutdown()
        Thread(target=watch_parent,daemon=True).start()
        srv.serve_forever()


if __name__=="__main__":
    main()
