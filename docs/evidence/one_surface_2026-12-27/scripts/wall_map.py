"""Wall map of a one-surface body: what does pushing every spot of the wall do to horn AND woofer, up and down and side to side? CPU, the project's own solver, no solver change.
Method: docs/knowledge/ADJOINT_METHOD.md. Horn plays, woofer plays, then a 20 mm ball plays back from every listening point. Two wall pressures multiplied give the change of the sound per mm of wall.
The multiplication (WallMap) and the balls come from gpu_map.py of the two-way work (pull request 97), copied unchanged to docs/evidence/one_surface_tuning_2026-12-29/scripts/. Another copy: path in HORNFAB_GPU_MAP.
wall_map.py BODY_DIR OUT_DIR F1,F2,... [--threads=4]      saves the wall pressures, one file per frequency, restartable. Reading them: wall_step.py"""
import sys, os, time, dataclasses; from pathlib import Path; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; sys.path[:0] = [str(HERE), str(ROOT), str(Path(os.environ.get("HORNFAB_GPU_MAP") or ROOT/"docs/evidence/one_surface_tuning_2026-12-29/scripts/gpu_map.py").parent)]
import numpy as np, gpu_map as G; from hornlab_search.system import speaker_solve as ss
#: (name, direction round the axis, degrees off the axis); -90 = down, towards the woofer
POINTS = [("axis", 0, 0.)]+[("V", 90, float(a)) for a in range(10, 61, 10)]+[("V", -90, float(a)) for a in range(10, 61, 10)]+[("H", 0, float(a)) for a in (15, 30, 45, 60)]
def run(body, out, freqs, threads=4):
    import solve_cpu as sc; from hornlab_search.solve.base import get_backend; from hornlab_search.types import ObservationSpec, SolveSpec
    out = Path(out); out.mkdir(parents=True, exist_ok=True); G.BALLS = POINTS; X, T, g = ss.read_mesh(Path(body)/"mesh.msh"); V2, T2, g2 = G.with_balls(X, T, g); d = out/f"mesh_{os.getpid()}"; path = d/"mesh.msh"; ss.write_mesh(path, V2, T2, g2)
    info = sc.info_of(path); ss._write_mesh_meta(path, info); m = ss.mesh_result_from_info(path, info); be = None
    for f in freqs:
        p = out/f"{f:07.1f}.npz"
        if p.exists(): continue
        be = be or get_backend("beat_cpu", timeout_s=7200., julia_threads=threads); sp = SolveSpec(mode="screen", freqs_hz=(float(f),), backend="beat_cpu", observation=ObservationSpec(distance_m=12., angle_count=5, balloon=False, balloon_points=0), gmres_tol=1e-5); base = be.make_config(m, sp, surface_traces=True); t = time.time()
        def trace(tag, motion): q = np.asarray(be.solve_raw(m, sp, cfg=dataclasses.replace(base, velocity_sources={int(tag): 1.}, source_motion=motion)).surface_pressure_complex); assert q.shape == (1, len(V2)), q.shape; return q[0, :len(X)]
        P = np.array([trace(ss.THROAT, "axial"), trace(ss.CONE, "axial")]); Q = np.array([trace(G.FIRST_TAG+i, "normal") for i in range(len(POINTS))]); np.savez_compressed(p, f=f, P=P, Q=Q); print(f"{f:.0f} Hz, {len(POINTS)+2} solves, {time.time()-t:.0f} s", flush=True)
    if be is not None: sc.close()
if __name__ == "__main__": run(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")], int(next((x[10:] for x in sys.argv if x.startswith("--threads=")), 4)))
