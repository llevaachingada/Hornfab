"""PROBE, reference only. Transport 1: the upstream `beat_engine` package on this machine. Fits HornFab's existing Backend protocol."""
import json, tempfile, time
from pathlib import Path
from beat_engine import EngineWorker, engine_paths
from hornlab_search.types import SolveOutcome
from engine_request import build_request, decode, to_response

class BeatEngineBackend:
    name = "beat_engine"
    def __init__(self, backend="cpu", julia="julia", threads=4):
        p = engine_paths(backend); self.kind = backend
        self.worker = EngineWorker(julia_executable=julia, solver_script=p.system_solver, julia_project=p.project, julia_threads=threads)
    def available(self): return True, self.kind
    def warm(self): self.worker.ensure_started()
    def release(self): self.worker.terminate()
    def solve(self, mesh, spec):
        t0 = time.perf_counter()
        try:
            request = build_request(str(Path(mesh.path).resolve()), mesh.symmetry_plane, spec); request["solver_options"]["bem_backend"] = self.kind
            job = Path(tempfile.mkdtemp()) / "request.json"; job.write_text(json.dumps(request)); got = {}
            for event in self.worker.submit(job):
                r = event.get("result", event)
                if "quantities" in r: got[float(r["freq_hz"])] = {q["id"]: decode(q["values"]) for q in r["quantities"]}; self.last_diagnostics = r.get("diagnostics", {})
                elif event.get("type") in ("error", "failed"): raise RuntimeError(str(event)[:400])
            return SolveOutcome(True, to_response(got, mesh, spec, self.name), time.perf_counter() - t0, None)
        except Exception as e: return SolveOutcome(False, None, time.perf_counter() - t0, None, f"{type(e).__name__}: {e}")
