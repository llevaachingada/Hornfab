"""PROBE. Which sphere sampling is closer to the truth? Same horn on HornFab's own engine, sphere points raised step by step."""
import sys, warnings, logging, json; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
from pathlib import Path
import numpy as np
from hornlab_search.config import load_config
from hornlab_search.mesh.build import build_mesh
from hornlab_search.objective.replay import brief_from_config
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.solve.base import get_backend
from hornlab_search.types import Design, MeshSpec, ObservationSpec, SolveSpec
def main():
    run, design, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); cfg = load_config(run/"config.yaml"); d = json.loads((run/"designs"/design/"design.json").read_text()); br = brief_from_config(run/"config.yaml"); F = (500.0, 942.99, 1600.0)
    m = build_mesh(Design(d["family"], d["params"]), MeshSpec(epw=6.0, f_max_hz=1600.0, quadrants="1", max_triangles=40000), cfg, out, mode="screen"); b = get_backend("beat_cpu"); b.warm()
    for n in (512, 2048, 8192): r = b.solve(m, SolveSpec("screen", F, "beat_cpu", ObservationSpec(10.0, 73, True, n), 1e-5)); print(n, "sphere points, grid", r.response.meta["balloon_grid"], "DI", np.round(metrics_from_response(r.response, br.target).di_db, 3), f"{r.seconds:.0f} s", flush=True)
if __name__ == "__main__": main()
