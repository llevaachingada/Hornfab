"""WP5, their side. BEAT Engine 0.15.0 alone, in its own Python environment, on the graphics card.
usage: theirs.py CASE.json OUT.npz     CASE: {mesh, symmetry, freqs, repeats, distance_m, grid: [theta, phi], warm: [hz]}
Asks for HornFab's own points, so nothing is interpolated. Air as HornFab's: 1.2041 kg/m3, 343 m/s."""
import base64
import json
import os
import sys
import time

import numpy as np
from beat_engine import EngineWorker, __version__, engine_paths

case = json.load(open(sys.argv[1], encoding="utf-8"))
RHO, C = 1.2041, 343.0
R = float(case["distance_m"])
a = np.radians(np.linspace(-90, 90, 73))
nt, nph = case["grid"]
th, ph = np.meshgrid(np.radians(np.linspace(0, 180, nt)), np.radians(np.arange(nph) * 360 / nph), indexing="ij")
points = {"h": np.c_[np.sin(a), 0 * a, np.cos(a)], "v": np.c_[0 * a, np.sin(a), np.cos(a)],
          "b": np.c_[(np.sin(th) * np.cos(ph)).ravel(), (np.sin(th) * np.sin(ph)).ravel(), np.cos(th).ravel()]}
group = lambda tag, name: {"mesh_id": "horn", "dimension": 2, "tag": tag, "name": name}  # noqa: E731
side = lambda i, kind, g: {"id": i, "name": i, "kind": kind, "region_id": "air", "group": g, "parameters": {}}  # noqa: E731
system = {
    "id": "hornfab", "name": "HornFab", "contract_version": 1, "source_model_version": 1, "metadata": {}, "assumptions": [], "interfaces": [],
    "meshes": [{"id": "horn", "name": "horn", "file": case["mesh"], "purpose": "bem_surface", "scale_to_m": 1.0, "translation_m": [0, 0, 0]}],
    "regions": [{"id": "air", "name": "air", "kind": "unbounded_air", "mesh_ids": ["horn"], "volume_groups": [], "sound_speed_m_per_s": C,
                 "density_kg_per_m3": RHO, "loss_model": {}}],
    "boundaries": [side("wall", "rigid", group(1, "SD1G0")), side("throat", "moving", group(2, "SD1D1001"))],
    "components": [{"id": "driver", "name": "throat", "kind": "ideal_velocity_source", "boundary_ids": ["throat"], "parameters": {}}],
    "excitation_ports": [{"id": "drive", "name": "throat", "component_id": "driver", "kind": "normal_velocity"}]}
outputs = [{"id": k, "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (p * R).tolist()}} for k, p in points.items()]
outputs.append({"id": "z", "quantity": "radiation_impedance", "target_ids": ["components:radiators"], "options": {}})


def request(freqs):
    return {"schema_version": 1, "compiled_system": system, "frequencies_hz": [float(f) for f in freqs], "excitation_port_ids": ["drive"], "outputs": outputs,
            "solver_options": {"symmetry": case["symmetry"], "phasor_convention": "exp(+i omega t)", "bem_backend": "cuda"}}


def decode(v):
    if isinstance(v, dict) and "content_base64" in v:
        return np.frombuffer(base64.b64decode(v["content_base64"]), v["dtype"]).reshape(v["shape"])
    return np.asarray(v["real"]) + 1j * np.asarray(v["imag"]) if isinstance(v, dict) else np.asarray(v)


paths = engine_paths("cuda")
worker = EngineWorker(julia_executable="julia", solver_script=paths.system_solver, julia_project=paths.project, julia_threads=4)


def solve(freqs):
    got, diag, t0 = {}, {}, time.perf_counter()
    for ev in worker.submit(request(freqs)):
        if ev.get("type") in ("failed", "error"):
            raise SystemExit("ENGINE FAILED " + str(ev)[:900])
        r = ev.get("result", ev)
        if "quantities" in r:
            got[float(r["freq_hz"])] = {q["id"]: decode(q["values"]) for q in r["quantities"]}
            diag = r.get("diagnostics") or diag
    return got, diag, time.perf_counter() - t0


try:
    t0 = time.perf_counter()
    worker.ensure_started()
    start = time.perf_counter() - t0
    first = solve(case.get("warm") or case["freqs"])[2]                # thrown away: compiling
    seconds = []
    for _ in range(case.get("repeats", 1)):
        got, diag, s = solve(case["freqs"])
        seconds.append(s)
    pid = worker._process.pid
    if case.get("kill"):                                              # the last pass line: memory after a killed worker
        os.kill(pid, 9)
finally:
    worker.terminate()
f = np.array(case["freqs"], float)
near = lambda x: got[min(got, key=lambda k: abs(k - x))]  # noqa: E731
if len(got) != len(f):
    raise SystemExit(f"partial: {len(got)} of {len(f)}")
w = 2 * np.pi * f[:, None]
out = {k: np.stack([np.conj(near(x)[k][0]) for x in f]) / (-1j * w) for k in "hvb"}
out["z_n_s_per_m"] = np.array([np.conj(np.ravel(near(x)["z"])[0]) for x in f])
np.savez(sys.argv[2], f=f, seconds=seconds, start=start, first=first, **out)
print("RESULT " + json.dumps({"engine": __version__, "start_s": round(start, 1), "first_s": round(first, 1), "seconds": [round(s, 2) for s in seconds],
                              "mode": diag.get("burton_miller_assembly"), "dof": diag.get("p1_dof_count") or diag.get("dofs"), "timings": diag.get("timings")}))
