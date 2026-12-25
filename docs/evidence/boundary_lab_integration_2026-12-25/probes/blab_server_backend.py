"""PROBE. One new file behind HornFab's existing Backend protocol: solve on a Boundary Lab server. Standard library + numpy, no blab import."""
import base64, hashlib, io, json, time, urllib.error, urllib.request, zipfile
import meshio, numpy as np
from pathlib import Path
from hornlab_search.solve.base import arc_angles_deg, balloon_dirs_from_angles, balloon_grid_shape, spl_from_pressure
from hornlab_search.types import Response, SolveOutcome
RHO, C = 1.204, 343.0
class BlabServerBackend:
    name = "blab_server"
    def __init__(self, url, token=None): self.url, self.token = url.rstrip("/"), token; self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def _call(self, path, data=None, method="GET"):
        h = {"Content-Type": "application/zip"} | ({"Authorization": f"Bearer {self.token}"} if self.token else {})
        try: return json.loads(self.http.open(urllib.request.Request(self.url+path, data=data, method=method, headers=h), timeout=60).read())
        except urllib.error.HTTPError as e: raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:300]}") from None
    def available(self):
        try: s = self._call("/v1/capabilities"); return s["state"] in ("ready", "starting", "busy"), str(s["backend_ids"])
        except Exception as e: return False, str(e)
    def warm(self):
        while (s := self._call("/v1/capabilities"))["state"] == "starting": time.sleep(0.5)
        self.caps = s
    def release(self): pass
    def solve(self, mesh, spec):
        t0 = time.perf_counter()
        try: return SolveOutcome(True, self._solve(mesh, spec), time.perf_counter()-t0, None)
        except Exception as e: return SolveOutcome(False, None, time.perf_counter()-t0, None, f"{type(e).__name__}: {e}")
    def _solve(self, mesh, spec):
        msh = Path(mesh.path).read_bytes(); sha = hashlib.sha256(msh).hexdigest(); asset = f"assets/{sha}.msh"; ob = spec.observation
        a = arc_angles_deg(ob.angle_count); t = np.radians(a); R = ob.distance_m; nt, nph = balloon_grid_shape(ob.balloon_points)
        th, ph = np.meshgrid(np.linspace(0, 180, nt), np.arange(nph)*360/nph, indexing="ij"); dirs = balloon_dirs_from_angles(th.ravel(), ph.ravel())
        pts = {"h": np.c_[np.sin(t), 0*t, np.cos(t)], "v": np.c_[0*t, np.sin(t), np.cos(t)], "b": dirs}
        outs = [{"id": k, "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (v*R).tolist()}} for k, v in pts.items()] + [{"id": "z", "quantity": "radiation_impedance", "target_ids": ["components:radiators"], "options": {}}]
        grp = lambda tag, n: {"mesh_id": "m", "dimension": 2, "tag": tag, "name": n}; bnd = lambda i, k, g: {"id": i, "name": i, "kind": k, "region_id": "ext", "group": g, "parameters": {}}
        system = {"id": "hornfab", "name": "HornFab candidate", "contract_version": 1, "source_model_version": 1, "metadata": {}, "assumptions": [], "interfaces": [],
            "meshes": [{"id": "m", "name": "horn", "file": asset, "purpose": "bem_surface", "scale_to_m": 1.0, "translation_m": [0, 0, 0]}],
            "regions": [{"id": "ext", "name": "air", "kind": "unbounded_air", "mesh_ids": ["m"], "volume_groups": [], "sound_speed_m_per_s": C, "density_kg_per_m3": RHO, "loss_model": {}}],
            "boundaries": [bnd("wall", "rigid", grp(1, "SD1G0")), bnd("throat", "moving", grp(2, "SD1D1001"))],
            "components": [{"id": "src", "name": "throat", "kind": "ideal_velocity_source", "boundary_ids": ["throat"], "parameters": {}}],
            "excitation_ports": [{"id": "e", "name": "throat", "component_id": "src", "kind": "normal_velocity"}]}
        sym = {None: "off", "yz": "x", "yz+xz": "xy"}[mesh.symmetry_plane]
        job = {"protocol": "blab-remote", "version": 2, "observation_planes": False, "assets": [{"name": asset, "size": len(msh), "sha256": sha}],
               "request": {"schema_version": self.caps["request_schema_version"], "compiled_system": system, "frequencies_hz": [float(f) for f in spec.freqs_hz], "excitation_port_ids": ["e"], "outputs": outs, "solver_options": {"symmetry": sym}}}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z: z.writestr("job.json", json.dumps(job)); z.writestr(asset, msh)
        jid, cur, got = self._call("/v1/jobs", buf.getvalue(), "POST")["job_id"], 0, {}
        while True:
            r = self._call(f"/v1/jobs/{jid}?cursor={cur}"); cur = r["next_cursor"]; ev = r["events"]
            for e in ev:
                if e["type"] == "result": got[float(e["result"]["freq_hz"])] = {q["id"]: np.frombuffer(base64.b64decode(q["values"]["content_base64"]), q["values"]["dtype"]).reshape(q["values"]["shape"]) for q in e["result"]["quantities"]}
                if e["type"] == "failed": raise RuntimeError(e["error"])
            if any(e["type"] == "completed" for e in ev): break
            if not ev: time.sleep(0.05)
        f = np.asarray(spec.freqs_hz, float); near = lambda x: got[min(got, key=lambda k: abs(k-x))]; w = 2*np.pi*f[:, None]
        p = {k: np.stack([np.conj(near(x)[k][0]) for x in f])/(-1j*w) for k in "hvb"}                       # exp(+iwt), 1 m/s  ->  exp(-iwt), 1 m/s2
        g = meshio.read(mesh.path); tri = np.vstack([c.data[d == 2] for c, d in zip(g.cells, g.cell_data["gmsh:physical"]) if c.type == "triangle"]); q = g.points[tri]
        area = 0.5*np.linalg.norm(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]), axis=1).sum() * {"off": 1, "x": 2, "xy": 4}[sym]
        z = np.array([np.conj(np.ravel(near(x)["z"])[0]) for x in f])/(RHO*C*area)
        return Response(f, a, a.copy(), spl_from_pressure(p["h"]), spl_from_pressure(p["v"]), dirs, spl_from_pressure(p["b"]), z, p["h"], p["v"], p["b"], self.name, None, {"balloon_grid": [nt, nph], "distance_m": R})
