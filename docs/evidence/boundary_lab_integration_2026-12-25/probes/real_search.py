"""PROBE. HornFab's real search() on a Boundary Lab server, then the same horns re-solved on our own engine to check the numbers."""
import json, sys, time, logging, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, yaml
from hornlab_search.config import load_config
from hornlab_search.search.cma import search
sys.path.insert(0, str(Path(__file__).parent)); from blab_server_backend import BlabServerBackend
url, root, budget = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]); root.mkdir(parents=True, exist_ok=True)
d = yaml.safe_load(Path("examples/osse_baseline.yaml").read_text()); d["name"] = "probe_on_boundary_lab"; d["target"] |= {"band_hi_hz": 1600.0, "coverage_v_deg": 60.0}; d["solve"] |= {"backend": "beat_cpu"}; d["search"] |= {"budget": budget, "popsize": 5}
(root/"cfg.yaml").write_text(yaml.safe_dump(d)); cfg = load_config(root/"cfg.yaml"); t = time.perf_counter()
best = search(cfg, root/"run", backend=BlabServerBackend(url), budget=budget, cache_dir=root/"cache", config_path=root/"cfg.yaml", lib_shas={"probe": "scratch"})
print(f"search() returned: best J {best.objective:.4f} design {best.design_hash} in {time.perf_counter()-t:.0f} s")
rows = [json.loads(l) for l in (root/"run"/"search.ndjson").read_text().splitlines()]
for r in rows: print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in ("n", "J", "objective", "design_hash", "ok", "solve_s", "mesh_s", "error")})
print("run folder:", sorted(p.name for p in (root/"run").iterdir())); dd = root/"run"/"designs"/best.design_hash; print("best design folder:", sorted(p.name for p in dd.iterdir()))
