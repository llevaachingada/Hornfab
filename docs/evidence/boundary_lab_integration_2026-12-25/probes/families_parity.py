"""PROBE. Several HornFab typologies, same mesh, our engine against the upstream engine. CPU, coarse, 4 frequencies."""
import sys, time, warnings, logging; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
from pathlib import Path
import numpy as np
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.mesh.build import build_mesh
from hornlab_search.objective.replay import load_brief_context, _dispatch
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.solve.base import get_backend
from hornlab_search.types import MeshSpec, ObservationSpec, SolveSpec
def main():
    from beat_engine_backend import BeatEngineBackend
    out, names = Path(sys.argv[1]), sys.argv[2:]; F = (630.0, 1000.0, 1400.0, 1600.0); spec = SolveSpec("screen", F, "beat_cpu", ObservationSpec(2.0, 73, True, 512), 1e-5)
    br = load_brief_context(Path(__file__).parents[1] / "scripts" / "toy_brief.yaml"); ours, up = get_backend("beat_cpu"), BeatEngineBackend(); meshes = {}
    for n in names:
        try:
            cfg = load_config(Path("examples") / n); sp = DesignSpace.from_config(cfg); meshes[n] = build_mesh(sp.seed, MeshSpec(epw=6.0, f_max_hz=1600.0, quadrants=str(cfg.mesh.quadrants), max_triangles=20000), cfg, out / Path(n).stem, mode="final")
        except Exception as e: print(f"{Path(n).stem:28s} not built: {type(e).__name__}: {str(e)[:110]}", flush=True)
    for b in (ours, up): b.warm()
    tot = {"ours": 0.0, "up": 0.0}
    for n, m in meshes.items():
        A, B = ours.solve(m, spec), up.solve(m, spec)
        if not (A.ok and B.ok): print(f"{Path(n).stem:28s} solve refused: ours {A.message[:90]!r} upstream {B.message[:140]!r}", flush=True); continue
        a, b = A.response, B.response; tot["ours"] += A.seconds; tot["up"] += B.seconds; J = [float(_dispatch(br.objective_version, metrics_from_response(r, br.target), r, br.target, br.weights, br.objective_params)[0]) for r in (a, b)]
        d = lambda k: float(np.abs(getattr(a, k) - getattr(b, k)).max()); loud = a.spl_balloon_db > a.spl_balloon_db.max(1, keepdims=True) - 30
        print(f"{Path(n).stem:28s} {str(m.quadrants):>4s} {m.n_triangles:5d} tri | H {d('spl_h_db'):.4f} V {d('spl_v_db'):.4f} sphere>-30dB {np.abs(a.spl_balloon_db-b.spl_balloon_db)[loud].max():.4f} dB | z {np.abs(a.z_throat-b.z_throat).max()/np.abs(a.z_throat).max():.0e} | J {J[0]:8.3f} {J[1]:8.3f} ({J[1]-J[0]:+.4f}) | {A.seconds:5.1f} s ours {B.seconds:5.1f} s upstream", flush=True)
    print("totals", {k: round(v, 1) for k, v in tot.items()}); up.release()
if __name__ == "__main__": main()
