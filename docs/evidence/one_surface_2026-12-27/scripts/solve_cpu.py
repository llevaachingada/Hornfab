"""Solve one x >= 0 half speaker mesh on the pinned BEAT engine, CPU backend, one frequency at a time. Restartable: every frequency is saved as it lands.
Same mesh tags (2 throat, 3 cone, 4 port, 1 wall), units, 10 m arcs and balloon as speaker_solve.solve_installed; only the backend differs (cpu instead of cuda, no fused assembly).
solve_cpu.py MESH.msh OUT.npz ORIGIN_Y_M F1,F2,...        needs HORNLAB_BEAT_RUNTIME_DIR with a provisioned cpu runtime"""
import sys, time, json; from pathlib import Path; ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); import numpy as np
from hornlab_search.system import speaker_solve as ss; from hornlab_search.solve.base import get_backend; from hornlab_search.solve.beat import _to_response; from hornlab_search.types import ObservationSpec, SolveSpec
def info_of(path):
    P, T, G = ss.read_mesh(Path(path)); return dict(points=len(P), triangles=len(T), quadrants=ss.HALF_QUADRANTS, symmetry_plane=ss.HALF_SYMMETRY_PLANE, bbox_m=[*P.min(0), *P.max(0)], tags={str(t): int((G == t).sum()) for t in np.unique(G)})
def close():
    """stop this job's own solver host. The backend's release() stops every host on the machine, so it also kills a second job that is still solving"""
    import os, signal
    for f in Path(os.environ.get("HORNLAB_BEAT_WORKER_DIR") or "/nonexistent").glob("*.json"):
        pid = 0 if f.name.endswith(".key.json") else int(json.loads(f.read_text()).get("pid") or 0)
        try:
            if pid > 1 and b"worker_host" in Path(f"/proc/{pid}/cmdline").read_bytes(): os.killpg(os.getpgid(pid), signal.SIGTERM)      # a left-over file may name a number that now belongs to something else
        except (OSError, ProcessLookupError): pass
def solve(mesh, out, y0, freqs, threads=4, balloon=2048, tags=(ss.THROAT, ss.CONE, ss.PORT), backend=None):
    out = Path(out); info = info_of(mesh); Path(mesh).with_name("mesh_meta.json").exists() or ss._write_mesh_meta(Path(mesh), info); m = ss.mesh_result_from_info(mesh, info); part = out.with_suffix(".parts"); part.mkdir(parents=True, exist_ok=True); be = backend; tags = [t for t in tags if str(t) in info["tags"]]
    for f in freqs:
        p = part/f"{f:09.3f}.npz"
        if p.exists(): continue
        new = lambda: get_backend("beat_cpu", timeout_s=7200., julia_threads=threads); be = be or new()
        sp = SolveSpec(mode="final", freqs_hz=(float(f),), backend="beat_cpu", observation=ObservationSpec(distance_m=ss.DISTANCE_M, angle_count=73, balloon=True, balloon_points=balloon), gmres_tol=1e-5, extra={"source_tags": list(tags), "source_motion": "axial"})
        t = time.time(); raw = lambda: be.solve_raw(m, sp, frame_origin_m=[0., float(y0), 0.])
        try: r = raw()
        except (RuntimeError, OSError) as e: print("solver host lost, starting a new one:", str(e)[:120], flush=True); be = new(); r = raw()
        r = _to_response(r, sp, m); s = time.time()-t
        np.savez_compressed(p, freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, channel_tags=np.array(r.channel_tags), pressure=r.channel_pressure.astype(np.complex64), balloon_dirs=r.balloon_dirs, balloon_pressure=r.channel_sphere_pressure.astype(np.complex64), impedance=r.impedance_matrix, area=np.array([r.tag_areas_m2[t] for t in r.channel_tags]), seconds=s, dofs=r.n_dof); print(f"{out.stem} {f:.0f} Hz {r.n_dof} points {s:.0f} s", flush=True)
    Z = [np.load(part/f"{f:09.3f}.npz") for f in sorted(freqs)]; cat = lambda k: np.concatenate([z[k] for z in Z])
    np.savez_compressed(out, freqs_hz=cat("freqs_hz"), angles_deg=Z[0]["angles_deg"], channel_tags=Z[0]["channel_tags"], pressure=cat("pressure"), balloon_dirs=Z[0]["balloon_dirs"], balloon_pressure=cat("balloon_pressure"), impedance=cat("impedance"), tag_areas_m2=Z[0]["area"], seconds=np.array([float(z["seconds"]) for z in Z]), dofs=np.array([int(z["dofs"]) for z in Z])); return be
if __name__ == "__main__":
    be = solve(sys.argv[1], sys.argv[2], float(sys.argv[3]), [float(x) for x in sys.argv[4].split(",")]); print("DONE", sys.argv[2], flush=True)
    if be is not None: close()
