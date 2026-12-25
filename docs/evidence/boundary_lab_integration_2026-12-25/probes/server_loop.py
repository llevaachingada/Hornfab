"""PROBE: HornFab search loop using a Boundary Lab SERVER as its solver. HornFab interpreter; no blab import anywhere."""
import base64, hashlib, io, json, sys, time, urllib.request, zipfile, os
from pathlib import Path
import cma, numpy as np
from hornlab_search.config import load_config
from hornlab_search.mesh.build import build_mesh
from hornlab_search.objective.replay import load_brief_context, _dispatch
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.types import Design, MeshSpec, Response
URL, out, evals = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
F = [700.0, 850.0, 1000.0, 1200.0, 1400.0, 1600.0]; R = 2.0; ANG = np.linspace(-90, 90, 37); nt, npz = 19, 36
t = np.radians(ANG); H = np.c_[np.sin(t), 0*t, np.cos(t)]; V = np.c_[0*t, np.sin(t), np.cos(t)]
TH, PH = np.meshgrid(np.linspace(0, np.pi, nt), np.arange(npz)*2*np.pi/npz, indexing="ij")
B = np.c_[(np.sin(TH)*np.cos(PH)).ravel(), (np.sin(TH)*np.sin(PH)).ravel(), np.cos(TH).ravel()]
OUTS = [{"id": f"p:{n}", "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (d*R).tolist()}} for n, d in (("h",H),("v",V),("b",B))]
OUTS.append({"id": "acoustic:radiation-impedance", "quantity": "radiation_impedance", "target_ids": ["components:radiators"], "options": {}})
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(path, data=None, method="GET"):
    r = urllib.request.Request(URL+path, data=data, method=method, headers={"Content-Type": "application/zip"})
    try: return json.loads(opener.open(r, timeout=60).read())
    except urllib.error.HTTPError as e: raise RuntimeError(f"HTTP {e.code} {e.read().decode()[:400]}") from None
def job(msh: bytes, area):
    name = f"assets/{hashlib.sha256(msh).hexdigest()}.msh"; grp = lambda tag, n: {"mesh_id": "m", "dimension": 2, "tag": tag, "name": n}
    cs = {"id": "hornfab", "name": "HornFab candidate", "contract_version": 1, "source_model_version": 1, "metadata": {}, "assumptions": [],
      "meshes": [{"id": "m", "name": "horn", "file": name, "purpose": "bem_surface", "scale_to_m": 1.0, "translation_m": [0,0,0]}],
      "regions": [{"id": "ext", "name": "air", "kind": "unbounded_air", "mesh_ids": ["m"], "volume_groups": [], "sound_speed_m_per_s": 343.0, "density_kg_per_m3": 1.204, "loss_model": {}}],
      "boundaries": [{"id": "wall", "name": "wall", "kind": "rigid", "region_id": "ext", "group": grp(1,"SD1G0"), "parameters": {}}, {"id": "thr", "name": "throat", "kind": "moving", "region_id": "ext", "group": grp(2,"SD1D1001"), "parameters": {}}],
      "interfaces": [], "components": [{"id": "src", "name": "throat", "kind": "ideal_velocity_source", "boundary_ids": ["thr"], "parameters": {}}],
      "excitation_ports": [{"id": "e", "name": "throat", "component_id": "src", "kind": "normal_velocity"}]}
    env = {"protocol": "blab-remote", "version": 2, "observation_planes": False, "assets": [{"name": name, "size": len(msh), "sha256": hashlib.sha256(msh).hexdigest()}],
      "request": {"schema_version": SCHEMA, "compiled_system": cs, "frequencies_hz": F, "excitation_port_ids": ["e"], "outputs": OUTS, "solver_options": {"symmetry": "xy"}}}
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w") as z: z.writestr("job.json", json.dumps(env)); z.writestr(name, msh)
    return s.getvalue()
def solve(msh, area):
    jid = call("/v1/jobs", job(msh, area), "POST")["job_id"]; cur, res = 0, {}
    while True:
        rep = call(f"/v1/jobs/{jid}?cursor={cur}"); cur = rep["next_cursor"]
        for ev in rep["events"]:
            if ev["type"] == "result": res[ev["result"]["freq_hz"]] = {q["id"]: np.frombuffer(base64.b64decode(q["values"]["content_base64"]), dtype=q["values"]["dtype"]).reshape(q["values"]["shape"]) for q in ev["result"]["quantities"]}
            if ev["type"] == "failed": raise RuntimeError(ev["error"][:400])
            if ev["type"] == "completed": return res
        if not rep["events"]: time.sleep(0.05)
while (caps := call("/v1/capabilities"))["state"] == "starting": time.sleep(0.5)
SCHEMA = caps["request_schema_version"]; print("server:", caps["state"], caps["backend_ids"], "| request schema", SCHEMA)
cfg = load_config(Path(os.environ["HORNFAB_ROOT"])/"examples"/"osse_baseline.yaml"); br = load_brief_context(Path(__file__).with_name("toy_brief.yaml"))
KN = {"a_deg": (25., 50.), "a0_deg": (8., 22.), "L_mm": (150., 330.), "s": (0.2, 1.0), "aspect_ratio": (1.0, 1.6)}
BASE = dict(r0_mm=17.78, a_deg=37.5, a0_deg=15.5, L_mm=260.0, n=4.0, s=0.7, q=0.995, k=1.0, exponent=4.0, aspect_ratio=1.25)
def score(x):
    p = dict(BASE); p.update({k: float(lo+(hi-lo)*np.clip(v, 0, 1)) for v, (k, (lo, hi)) in zip(x, KN.items())}); T = {}
    t0 = time.perf_counter(); d = Design("OSSE", p)
    try: m = build_mesh(d, MeshSpec(epw=6.0, f_max_hz=1600.0, quadrants="1", max_triangles=20000), cfg, out/d.hash(), mode="final")
    except Exception as e: return 1e3, p, {"refused": str(e)[:80]}
    T["mesh"] = time.perf_counter()-t0; t0 = time.perf_counter(); r = solve(Path(m.path).read_bytes(), None); T["solve"] = time.perf_counter()-t0; t0 = time.perf_counter()
    f = np.array(sorted(r)); acc = lambda i: np.stack([np.conj(r[k][i][0])/(-2j*np.pi*k) for k in f]); db = lambda q: 20*np.log10(np.abs(q)/20e-6)
    h, v, b = acc("p:h"), acc("p:v"), acc("p:b"); resp = Response(f, ANG, ANG.copy(), db(h), db(v), B, db(b), None, h, v, b, "blab_server", None, {"balloon_grid": [nt, npz], "distance_m": R})
    J, terms = _dispatch(br.objective_version, metrics_from_response(resp, br.target), resp, br.target, br.weights, br.objective_params); T["score"] = time.perf_counter()-t0
    return float(J), p, {**T, "tri": m.n_triangles}
x0 = [(BASE[k]-lo)/(hi-lo) for k, (lo, hi) in KN.items()]; es = cma.CMAEvolutionStrategy(x0, 0.25, {"popsize": 5, "seed": 7, "bounds": [0, 1], "verbose": -9}); log = []
J, p, T = score(x0); log.append((J, p, T)); print(f"seed      J={J:7.3f}  {T}"); t_all = time.perf_counter()
while len(log) < evals:
    X = es.ask(); Y = []
    for x in X:
        J, p, T = score(x); Y.append(J); log.append((J, p, T)); print(f"try {len(log)-1:3d}   J={J:7.3f}  best={min(l[0] for l in log):7.3f}  " + " ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in T.items()), flush=True)
    es.tell(X, Y)
best = min(log, key=lambda l: l[0]); print(f"\n{len(log)} horns in {time.perf_counter()-t_all:.0f} s after the seed. seed J {log[0][0]:.3f} -> best J {best[0]:.3f}\nbest knobs", {k: round(best[1][k], 2) for k in KN}); json.dump(log, open(out/"log.json", "w"), default=float)
