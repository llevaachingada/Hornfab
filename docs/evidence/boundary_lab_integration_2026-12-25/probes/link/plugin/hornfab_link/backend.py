"""PROBE. Boundary Lab side of a HornFab horn. No HornFab import, only a subprocess of HornFab's own interpreter.
Answers with a named assembly (the same kind Boundary Lab's own box plugin uses), so the horn can join a project that already holds other parts, in any order."""
import json, os, subprocess
from pathlib import Path
from threading import Event
from uuid import uuid4
from blab.generators import GeneratedGeometry, GeneratedMesh, GenerationResponse, generated_mesh_id
from blab.generators.base import GenerationCancelledError
def patch(request):
    me, mesh = request.document_id + "/", generated_mesh_id(request.document_id, "horn"); conf = request.configuration; system = conf.get("physical_system") or {}; name = request.mesh_name
    air = next((r["id"] for r in system.get("regions", []) if r["kind"] == "unbounded_air"), None); region = air or me + "exterior"                    # join the outside air that is already there
    side = lambda key, group, kind: {"id": me + key, "name": f"{name} {key}", "region_id": region, "group": {"mesh_id": mesh, "dimension": 2, "name": group}, "kind": kind}; new = not any(c["id"] == me + "source" for c in system.get("components", []))
    out = {"surface_assignments": {"upsert": [side("wall", "SD1G0", "rigid"), side("throat", "SD1D1001", "moving")]},
           "component_assignments": {"upsert": [{"id": me + "source", "name": f"{name} throat", "kind": "ideal_velocity_source", "boundary_ids": [me + "throat"]} | ({"parameters": {"boundary_motion_weights": {me + "throat": 1.0}, "motion_profile": "uniform"}} if new else {})]},
           "excitation_ports": {"upsert": [{"id": me + "velocity", "name": f"{name} throat velocity", "component_id": me + "source", "kind": "normal_velocity"}]}}
    if air: out["stitching_config"] = {"enabled": False}               # our horn is a closed body, there is no edge to sew to its neighbour
    else: out["regions"] = {"upsert": [{"id": region, "name": "Exterior air", "kind": "unbounded_air", "mesh_ids": [mesh]}]}
    xo = request.source.get("crossover") or {}
    if new and xo: out["channel_config"] = {"upsert": [{"name": "horn", **xo["horn"]}, {"name": "woofer", **xo["woofer"]}]}; out["component_channels"] = {"upsert": [{"id": me + "source", "channel": "horn"}]}   # HornFab's crossover travels with the horn
    elif new: out["component_channels"] = {"upsert": [{"id": me + "source", "channel": "main"}]}
    return out
class Session:
    def __init__(self, request): self.request, self.cancelled, self.process = request, Event(), None
    def stop(self):
        self.cancelled.set()
        if self.process and self.process.poll() is None: self.process.terminate()
    def generate(self, *, status_callback=None, stop_requested=None):
        out = self.request.run_root.resolve() / ("hornfab_" + uuid4().hex); out.mkdir(parents=True); (out/"source.json").write_text(json.dumps(dict(self.request.source)), encoding="utf-8")
        if status_callback: status_callback("HornFab: building the horn")
        self.process = subprocess.Popen([os.environ["HORNFAB_PYTHON"], str(Path(__file__).with_name("worker.py")), str(out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=os.environ | {"PYTHONPATH": os.environ["HORNFAB_ROOT"]})
        while True:
            if self.cancelled.is_set() or (stop_requested and stop_requested()): self.stop(); raise GenerationCancelledError("Stopped")
            try: log, _ = self.process.communicate(timeout=0.1); break
            except subprocess.TimeoutExpired: continue
        if self.process.returncode: raise ValueError("HornFab refused this shape: " + (log.strip().splitlines() or ["no message"])[-1])
        mode = (self.request.configuration.get("symmetry_config") or {}).get("mode", "off"); quarter = mode == "xy"
        if mode == "x": raise ValueError("This test build has no half model. Set symmetry to Off or XY.")
        geometry = GeneratedGeometry(self.request.provider_id, out, None, (), source_path=out/"source.json", meshes=(GeneratedMesh("horn", "bem_surface", mesh_path=out/("quarter.msh" if quarter else "full.msh")),), reduced=quarter, provider_metadata={"hornfab": dict(self.request.source.get("hornfab") or {})})
        return GenerationResponse(self.request.request_id, geometry, patch(self.request))
class Backend:
    def create_session(self, request): return Session(request)
    def restore(self, document): return None                            # Boundary Lab reopens its saved copy without running us
def create_backend(**options): return Backend()
