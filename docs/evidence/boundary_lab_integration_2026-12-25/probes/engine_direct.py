"""PROBE. BEAT Engine package used directly (EngineWorker + JSON), no Boundary Lab import, no HornFab import. Same horn as the A/B."""
import base64, json, sys, time
from pathlib import Path
import numpy as np
from beat_engine import EngineWorker, engine_paths
import beat_engine
run, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); mesh = str(sorted(run.glob("designs/8443a5763be5/mesh.msh"))[0])
R = np.load(run/"designs/8443a5763be5/response.npz"); F = [float(f) for f in R["freqs_hz"]]; t = np.radians(R["h_angles_deg"]); D = 2.0
grp = lambda tag, n: {"mesh_id": "m", "dimension": 2, "tag": tag, "name": n}; bnd = lambda i, k, g: {"id": i, "name": i, "kind": k, "region_id": "ext", "group": g, "parameters": {}}
system = {"id": "h", "name": "h", "contract_version": 1, "source_model_version": 1, "metadata": {}, "assumptions": [], "interfaces": [],
  "meshes": [{"id": "m", "name": "horn", "file": mesh, "purpose": "bem_surface", "scale_to_m": 1.0, "translation_m": [0, 0, 0]}],
  "regions": [{"id": "ext", "name": "air", "kind": "unbounded_air", "mesh_ids": ["m"], "volume_groups": [], "sound_speed_m_per_s": 343.0, "density_kg_per_m3": 1.204, "loss_model": {}}],
  "boundaries": [bnd("wall", "rigid", grp(1, "SD1G0")), bnd("throat", "moving", grp(2, "SD1D1001"))],
  "components": [{"id": "src", "name": "throat", "kind": "ideal_velocity_source", "boundary_ids": ["throat"], "parameters": {}}],
  "excitation_ports": [{"id": "e", "name": "throat", "component_id": "src", "kind": "normal_velocity"}]}
req = {"schema_version": 1, "compiled_system": system, "frequencies_hz": F, "excitation_port_ids": ["e"], "solver_options": {"symmetry": "xy", "phasor_convention": "exp(+i omega t)"},
  "outputs": [{"id": "h", "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (np.c_[np.sin(t), 0*t, np.cos(t)]*D).tolist()}}, {"id": "v", "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (np.c_[0*t, np.sin(t), np.cos(t)]*D).tolist()}}]}
(out/"request.json").write_text(json.dumps(req)); p = engine_paths("cpu")
w = EngineWorker(julia_executable="julia", solver_script=p.system_solver, julia_project=p.project, julia_threads=4); got = {}; t0 = time.perf_counter()
try:
    w.ensure_started(); t1 = time.perf_counter(); mode = None
    for ev in w.submit(out/"request.json"):
        r = ev.get("result", ev)
        if "quantities" in r: got[r["freq_hz"]] = {q["id"]: q["values"] for q in r["quantities"]}; mode = r.get("diagnostics", {}).get("burton_miller_assembly_mode") or r.get("diagnostics", {}).get("burton_miller_assembly") or mode
        elif ev.get("type") in ("error", "failed"): print("ERR", str(ev)[:400])
    t2 = time.perf_counter()
finally: w.terminate()
arr = lambda v: (np.frombuffer(base64.b64decode(v["content_base64"]), v["dtype"]).reshape(v["shape"]) if "content_base64" in v else np.array(v["real"]) + 1j*np.array(v["imag"]) if isinstance(v, dict) and "real" in v else np.array(v))
f = np.array(F)[:, None]; worst = 0
for k in ("h", "v"):
    a = np.stack([np.conj(arr(got[min(got, key=lambda q: abs(q-x))][k])[0]) for x in F])/(-2j*np.pi*f); d = np.abs(20*np.log10(np.abs(a)/2e-5)-R[f"spl_{k}_db"]).max(); worst = max(worst, d); print(k, f"max dB difference against the same horn through the BL server: {d:.5f}")
print("blab imported:", "blab" in sys.modules, "| beat_engine", getattr(beat_engine, "__version__", "?"), "| mode", mode, f"| start {t1-t0:.1f} s, solve {t2-t1:.1f} s for {len(got)} frequencies")
