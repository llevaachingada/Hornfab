"""PROBE. Same config and seed on HornFab's own engine; compare run folders design by design."""
import json, sys, time, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
from hornlab_search.config import load_config
from hornlab_search.search.cma import search
def main():
    root, budget = Path(sys.argv[1]), int(sys.argv[2]); cfg = load_config(root/"cfg.yaml"); t = time.perf_counter()
    if "--compare-only" not in sys.argv: search(cfg, root/"run_own", budget=budget, cache_dir=root/"cache_own", config_path=root/"cfg.yaml", lib_shas={"probe": "scratch"}); print(f"own engine: {time.perf_counter()-t:.0f} s")
    J = lambda r: {x["design_hash"]: x["objective"] for x in map(json.loads, (root/r/"search.ndjson").read_text().splitlines())}
    a, b = J("run"), J("run_own")
    for h in b:
        A, B = (np.load(root/r/"designs"/h/"response.npz") for r in ("run", "run_own")); s = {}
        for k in ("spl_h_db", "spl_v_db", "spl_balloon_db"): s[k] = float(np.abs(A[k]-B[k]).max())
        z = np.abs(A["z_throat"]-B["z_throat"]).max()/np.abs(B["z_throat"]).max(); pk = B["spl_balloon_db"] > B["spl_balloon_db"].max(1, keepdims=True)-30
        print(h, f"J boundary-lab {a[h]:.4f} own {b[h]:.4f} diff {a[h]-b[h]:+.4f} | nf {len(A['freqs_hz'])} | max dB diff H {s['spl_h_db']:.4f} V {s['spl_v_db']:.4f} sphere {s['spl_balloon_db']:.4f} (above -30 dB: {np.abs(A['spl_balloon_db']-B['spl_balloon_db'])[pk].max():.4f}) | z_throat rel {z:.1e}")
if __name__ == "__main__": main()
