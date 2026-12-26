"""PROBE. Boundary Lab side: no HornFab import, only a subprocess of HornFab's own interpreter."""
import json, os, subprocess
from pathlib import Path
from threading import Event
from uuid import uuid4
from blab.config import RadiatorConfig
from blab.generators.base import GeneratedGeometry, GenerationCancelledError, GenerationResponse

class Session:
    def __init__(self, request): self.request, self.cancelled, self.process = request, Event(), None
    def stop(self):
        self.cancelled.set()
        if self.process and self.process.poll() is None: self.process.terminate()
    def generate(self, *, status_callback=None, stop_requested=None):
        out = self.request.run_root.resolve() / ("hornfab_" + uuid4().hex); out.mkdir(parents=True)
        (out/"source.json").write_text(json.dumps(dict(self.request.source)), encoding="utf-8")
        if status_callback: status_callback("HornFab: building the horn")
        self.process = subprocess.Popen([os.environ["HORNFAB_PYTHON"], str(Path(__file__).with_name("worker.py")), str(out)],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=os.environ | {"PYTHONPATH": os.environ["HORNFAB_ROOT"]})
        while True:
            if self.cancelled.is_set() or (stop_requested and stop_requested()): self.stop(); raise GenerationCancelledError("Stopped")
            try: log, _ = self.process.communicate(timeout=0.1); break
            except subprocess.TimeoutExpired: continue
        if self.process.returncode: raise ValueError("HornFab refused this shape: " + log.strip().splitlines()[-1])
        geometry = GeneratedGeometry(provider_id=self.request.provider_id, output_dir=out, mesh_path=out/"full.msh",
            reduced_cleaned_mesh_path=out/"quarter.msh", mirror_axes=("x","y"), radiators=(RadiatorConfig("SD1D1001", 2, mesh=self.request.mesh_name),))
        return GenerationResponse(request_id=self.request.request_id, geometry=geometry)

class Backend:
    def create_session(self, request): return Session(request)
    def restore(self, document): return None
def create_backend(**options): return Backend()
