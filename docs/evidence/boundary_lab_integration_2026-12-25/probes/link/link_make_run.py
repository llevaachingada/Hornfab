"""PROBE. A short real HornFab search on HornFab's OWN engine (CPU), so the browser app has a run to send from."""
import json, sys, time, warnings, logging; warnings.filterwarnings("ignore")
from pathlib import Path
import yaml
from hornlab_search.config import load_config
from hornlab_search.search.cma import search
src, root, budget = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]);
d = yaml.safe_load(src.read_text()); print("keys", list(d)); d["name"] = "hybrid_75x60_night"; d["brief_file"] = str(Path(__file__).with_name("toy_brief.yaml").resolve())
d["solve"] = {k: v for k, v in d["solve"].items() if k not in ("cuda_fused", "solve_precision", "freq_batch_size")} | {"backend": "beat_cpu"}; d["search"] = (d.get("search") or {}) | {"budget": budget, "popsize": 5}
d["mesh"] = (d.get("mesh") or {}) | {"epw": 6.0}; root.mkdir(parents=True, exist_ok=True); c = root.parent/"cfg_hybrid.yaml"; c.write_text(yaml.safe_dump(d)); cfg = load_config(c); t = time.perf_counter()
def main():
    best = search(cfg, root, budget=budget, cache_dir=root.parent/"cache_hybrid", config_path=c, lib_shas={"probe": "scratch"}); print(f"best J {best.objective:.3f} {best.design_hash} in {time.perf_counter()-t:.0f} s")
    for l in (root/"search.ndjson").read_text().splitlines(): r = json.loads(l); print("  ", r["n"], r["design_hash"], round(r["objective"], 2) if r["objective"] else r["objective"], r["ok"], r.get("error", "")[:120], {k: round(v, 1) for k, v in (r.get("seconds") or {}).items()})
if __name__ == "__main__": main()
