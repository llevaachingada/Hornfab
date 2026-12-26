"""PROBE, reference only. The one place that knows both dialects: HornFab (MeshResult, SolveSpec) <-> BEAT Engine request / result.

Everything here was checked against BEAT Engine 0.15.0 (compiled-system contract v1) on 2026-12-25. numpy + meshio, no `blab` import.
  ours : exp(-i w t), pressure per unit normal ACCELERATION on tag 2, z_throat = p_avg / (rho c v), theta-phi balloon grid
  BEAT : exp(+i w t), pressure per 1 m/s normal VELOCITY, radiation impedance = force per unit velocity in N s/m over ALL symmetry copies
"""
import base64
import meshio, numpy as np
from hornlab_search.solve.base import arc_angles_deg, balloon_dirs_from_angles, balloon_grid_shape, spl_from_pressure
from hornlab_search.types import Response

RHO, C = 1.204, 343.0
SYMMETRY = {None: ("off", 1), "yz": ("x", 2), "yz+xz": ("xy", 4)}      # "xz" alone does not exist in BEAT: refuse, never remap

def observation(spec):
    ob = spec.observation; a = arc_angles_deg(ob.angle_count); t = np.radians(a); nt, nph = balloon_grid_shape(ob.balloon_points)
    th, ph = np.meshgrid(np.linspace(0, 180, nt), np.arange(nph) * 360 / nph, indexing="ij"); dirs = balloon_dirs_from_angles(th.ravel(), ph.ravel())
    return a, dirs, [nt, nph], {"h": np.c_[np.sin(t), 0 * t, np.cos(t)], "v": np.c_[0 * t, np.sin(t), np.cos(t)], "b": dirs}

def build_request(mesh_file: str, symmetry_plane, spec, schema_version: int = 1) -> dict:
    sym, _ = SYMMETRY[symmetry_plane]; R = float(spec.observation.distance_m); pts = observation(spec)[3]
    group = lambda tag, name: {"mesh_id": "horn", "dimension": 2, "tag": tag, "name": name}
    wall = lambda i, kind, g: {"id": i, "name": i, "kind": kind, "region_id": "air", "group": g, "parameters": {}}
    system = {"id": "hornfab", "name": "HornFab candidate", "contract_version": 1, "source_model_version": 1, "metadata": {}, "assumptions": [], "interfaces": [],
        "meshes": [{"id": "horn", "name": "horn", "file": mesh_file, "purpose": "bem_surface", "scale_to_m": 1.0, "translation_m": [0, 0, 0]}],
        "regions": [{"id": "air", "name": "air", "kind": "unbounded_air", "mesh_ids": ["horn"], "volume_groups": [], "sound_speed_m_per_s": C, "density_kg_per_m3": RHO, "loss_model": {}}],
        "boundaries": [wall("wall", "rigid", group(1, "SD1G0")), wall("throat", "moving", group(2, "SD1D1001"))],
        "components": [{"id": "driver", "name": "throat", "kind": "ideal_velocity_source", "boundary_ids": ["throat"], "parameters": {}}],
        "excitation_ports": [{"id": "drive", "name": "throat", "component_id": "driver", "kind": "normal_velocity"}]}
    outputs = [{"id": k, "quantity": "exterior_pressure", "target_ids": [], "options": {"points_m": (v * R).tolist()}} for k, v in pts.items()]
    outputs.append({"id": "z", "quantity": "radiation_impedance", "target_ids": ["components:radiators"], "options": {}})
    return {"schema_version": schema_version, "compiled_system": system, "frequencies_hz": [float(f) for f in spec.freqs_hz],
            "excitation_port_ids": ["drive"], "outputs": outputs, "solver_options": {"symmetry": sym, "phasor_convention": "exp(+i omega t)"}}

def decode(values) -> np.ndarray:
    if isinstance(values, dict) and "content_base64" in values: return np.frombuffer(base64.b64decode(values["content_base64"]), values["dtype"]).reshape(values["shape"])
    if isinstance(values, dict) and "real" in values: return np.array(values["real"]) + 1j * np.array(values["imag"])
    return np.asarray(values)

def throat_area_m2(path, copies) -> float:
    m = meshio.read(path); tri = np.vstack([c.data[t == 2] for c, t in zip(m.cells, m.cell_data["gmsh:physical"]) if c.type == "triangle"]); q = m.points[tri]
    return 0.5 * float(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum()) * copies

def to_response(results: dict, mesh, spec, backend: str) -> Response:
    """results: {freq_hz: {output id: array}} straight from the engine."""
    a, dirs, grid, _ = observation(spec); f = np.asarray(spec.freqs_hz, float); w = 2 * np.pi * f[:, None]
    at = lambda x: results[min(results, key=lambda k: abs(k - x))]
    if len(results) != len(f): raise RuntimeError(f"engine returned {len(results)} of {len(f)} frequencies: never score a partial sweep")
    p = {k: np.stack([np.conj(at(x)[k][0]) for x in f]) / (-1j * w) for k in "hvb"}
    z = np.array([np.conj(np.ravel(at(x)["z"])[0]) for x in f]) / (RHO * C * throat_area_m2(mesh.path, SYMMETRY[mesh.symmetry_plane][1]))
    return Response(f, a, a.copy(), spl_from_pressure(p["h"]), spl_from_pressure(p["v"]), dirs, spl_from_pressure(p["b"]), z, p["h"], p["v"], p["b"],
                    backend, None, {"balloon_grid": grid, "distance_m": float(spec.observation.distance_m)})
