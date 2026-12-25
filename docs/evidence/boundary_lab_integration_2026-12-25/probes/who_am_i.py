"""PROBE. Prove the two solvers are different installs."""
import json, sys, warnings, logging; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
def main():
    import beat_engine, hornlab_beat_bem
    from beat_engine import engine_paths
    from beat_engine_backend import BeatEngineBackend
    p = engine_paths("cpu"); print("upstream package:", beat_engine.__file__.split("probe/")[-1], getattr(beat_engine, "__version__", "?")); print("upstream solver script:", str(p.system_solver).split("probe/")[-1])
    print("our fork package:", hornlab_beat_bem.__file__.split("probe/")[-1], getattr(hornlab_beat_bem, "__version__", "?")); b = BeatEngineBackend(); b.warm(); i = b.worker.worker_info; print("upstream worker says:", {k: i[k] for k in i if any(s in k for s in ("version", "engine", "sha", "protocol"))} if isinstance(i, dict) else str(i)[:300]); print("blab imported:", "blab" in sys.modules); b.release()
if __name__ == "__main__": main()
