"""WP5, our side. HornFab's own engine as the nights use it (fused CUDA), in the same sitting and on the same mesh file.
usage: ours.py CASE.json OUT.npz"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
import meshio  # noqa: E402
import numpy as np  # noqa: E402

from hornlab_search.solve import worker  # noqa: E402
from hornlab_search.solve.base import get_backend  # noqa: E402
from hornlab_search.types import MeshResult, ObservationSpec, SolveSpec  # noqa: E402

case = json.load(open(sys.argv[1], encoding="utf-8"))
quadrants, plane = {"xy": ("1", "yz+xz"), "x": ("14", "yz"), "off": ("1234", None)}[case["symmetry"]]
m = meshio.read(case["mesh"])
box = (*m.points.min(0), *m.points.max(0))
mesh = MeshResult(case["mesh"], sum(len(c.data) for c in m.cells if c.type == "triangle"), len(m.points), quadrants, plane, {}, box, 0.0)


def spec(freqs):
    return SolveSpec("screen", tuple(float(f) for f in freqs), "beat_cuda", ObservationSpec(float(case["distance_m"]), 73, True, case["grid"][0] * case["grid"][1]), 1e-5, {"cuda_fused": True})


def solve(freqs):
    t0 = time.perf_counter()
    got = backend.solve(mesh, spec(freqs))
    if not got.ok:
        raise SystemExit("OUR ENGINE FAILED " + str(got.error)[:900])
    return got.response, time.perf_counter() - t0


backend = get_backend("beat_cuda", timeout_s=1800.0, cuda_fused=True)
try:
    t0 = time.perf_counter()
    backend.warm()
    start = time.perf_counter() - t0
    first = solve(case.get("warm") or case["freqs"])[1]
    seconds = []
    for _ in range(case.get("repeats", 1)):
        r, s = solve(case["freqs"])
        seconds.append(s)
finally:
    worker.shutdown(verify=True)
np.savez(sys.argv[2], f=r.freqs_hz, seconds=seconds, start=start, first=first, h=r.p_h, v=r.p_v, b=r.p_balloon, z=r.z_throat)
print("RESULT " + json.dumps({"start_s": round(start, 1), "first_s": round(first, 1), "seconds": [round(s, 2) for s in seconds], "dof": r.n_dof}))
