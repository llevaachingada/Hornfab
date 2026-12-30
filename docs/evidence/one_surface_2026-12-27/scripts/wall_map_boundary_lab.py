"""The same wall map as wall_map.py, from ONE Boundary Lab solve: horn, woofer and every listening point are sources of one project, and Boundary Lab keeps the wall pressure of each.
wall_map.py needs one full solve per source (19), here the matrix is built once per frequency.
wall_map_boundary_lab.py BODY_DIR OUT_DIR F1,F2,... BLAB JULIA [--backend=beat_cpu]       writes the files wall_step.py reads. Outside only: ideal pistons, no box air, port shut"""
import sys, json, subprocess, time, shutil; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import numpy as np, wall_map as M, to_boundary_lab as T
def project(body, out):
    z = np.load(Path(body)/"faces.npz", allow_pickle=True); M.G.BALLS = M.POINTS; X, F, g = z["X"], z["T"], z["g"].astype(str); V2, T2, n = M.G.with_balls(X, F, np.zeros(len(F), int)); names = np.r_[g, [f"point{i-M.G.FIRST_TAG:02d}" for i in n[len(F):]]]; T.write_msh(out/"speaker.msh", V2, T2, list(map(str, names)))
    P = T.project(sorted(set(map(str, names)))); P["component_channel_by_id"] = {c["id"]: "horn" if "throat" in c["id"] else "woofer" for c in P["physical_system"]["components"]}; s = P["physical_system"]
    for i in range(len(M.POINTS)):
        b = f"point{i:02d}"; next(q for q in s["boundaries"] if q["name"] == b)["kind"] = "moving"; s["components"].append(dict(id=f"component:{b}", name=b, kind="ideal_velocity_source", boundary_ids=[f"boundary:{b}"], parameters=dict(motion_profile="uniform_normal"))); s["excitation_ports"].append(dict(id=f"excitation:{b}", name=b, component_id=f"component:{b}", kind="normal_velocity")); P["component_channel_by_id"][f"component:{b}"] = "horn"
    (out/"speaker.blab.json").write_text(json.dumps(P, indent=1)); return len(X)
def read(run, nodes):
    """{frequency: (excitation names, wall pressure (excitation, node))}, Boundary Lab's exp(+iwt), velocity 1 m/s. The wall pressure is the array with one value per node, the other one per triangle"""
    man = json.loads((run/"manifest.json").read_text()); ids, o = man["excitation_port_ids"], {}; assert man["status"] == "complete" and man["phasor_convention"] == "exp(+i omega t)", man["status"]
    for f, p in zip(man["frequencies_hz"], sorted((run/"frequencies").glob("*.npz"))): z = np.load(p); o[float(f)] = (ids, min((z[k] for k in z.files if z[k].ndim == 2 and len(z[k]) == len(ids) and z[k].shape[1] >= nodes), key=lambda q: q.shape[1])[:, :nodes])
    return o
def store(run, out, nodes):
    for f, (ids, p) in read(run, nodes).items():
        q = np.conj(p)/(-2j*np.pi*f); k = {i.split(":")[-1]: j for j, i in enumerate(ids)}; np.savez_compressed(out/f"{f:07.1f}.npz", f=f, P=np.array([q[k["throat"]], q[k["cone"]]]), Q=np.array([q[k[f"point{i:02d}"]] for i in range(len(M.POINTS))]))
if __name__ == "__main__":
    A = [x for x in sys.argv[1:] if not x.startswith("--")]; body, out, freqs, blab, julia = Path(A[0]), Path(A[1]), [float(x) for x in A[2].split(",")], A[3], A[4]; be = next((x[10:] for x in sys.argv if x.startswith("--backend=")), "beat_cpu"); out.mkdir(parents=True, exist_ok=True); n = project(body, out); run = out/"run"
    if run.exists(): shutil.rmtree(run)                                          # our own folder from an earlier run
    (out/"request.json").write_text(json.dumps(dict(schema_version=1, frequencies_hz=freqs, include_project_observations=False, retain=["bem_boundary_traces"]))); t = time.time()
    for c in (["validate", out/"speaker.blab.json", "--request", out/"request.json", "--backend", be, "--json"], ["solve", out/"speaker.blab.json", "--request", out/"request.json", "--backend", be, "--julia-executable", julia, "--julia-threads", "4", "--output", run]):
        r = subprocess.run([str(q) for q in [blab, "project", *c]], capture_output=True, text=True); assert r.returncode == 0, r.stdout[-1500:]+r.stderr[-1500:]
    print(f"{len(M.POINTS)+2} sources, {len(freqs)} frequencies, {time.time()-t:.0f} s"); store(run, out, n)
