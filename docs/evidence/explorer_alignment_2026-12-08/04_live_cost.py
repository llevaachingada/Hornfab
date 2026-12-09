"""Measured cost of noticing new work without a rebuild (read-only). Run while a GPU queue is live."""
import os, time, json
from common import *
from hornlab_search.explorer import archive as A
from hornlab_search.explorer.features import derive
out = {}
t = time.perf_counter(); tiers = A.discover_tiers(ROOT); out["discover_tiers_s"] = time.perf_counter() - t; out["n_tiers"] = len(tiers)
t = time.perf_counter(); sig = [(os.stat(d / "designs").st_mtime_ns, (d / "search.ndjson").stat().st_size if (d / "search.ndjson").exists() else 0) for d in tiers]
out["stat_all_tiers_s"] = time.perf_counter() - t
t = time.perf_counter(); n = 0
for d in tiers:
    for e in os.scandir(d / "designs"):
        n += e.is_dir()
out["list_all_design_dirs_s"] = time.perf_counter() - t; out["n_design_dirs"] = n
t = time.perf_counter(); m = 0
for d in tiers:
    for e in os.scandir(d / "designs"):
        try: os.stat(e.path + "/metrics.json"); m += 1
        except OSError: pass
out["stat_all_metrics_json_s"] = time.perf_counter() - t; out["n_metrics_json"] = m
s = snap()
out["in_snapshot"] = len(s.obs)
keys = {str(d.relative_to(ROOT)).replace("\\", "/") + "/designs/" + e.name for d in tiers for e in os.scandir(d / "designs") if e.is_dir()}
new = sorted(keys - set(s.by_key)); out["dirs_not_in_snapshot"] = len(new); out["example_new"] = new[:3]
t = time.perf_counter(); z = [derive(ROOT / s.obs[i]["key"] / "response.npz") for i in range(len(s.obs) - 1, 0, -6000) if s.obs[i].get("has_response")]
out["features_per_row_s"] = (time.perf_counter() - t) / len(z)
t = time.perf_counter(); Q.Snapshot(s.path); out["reload_whole_snapshot_s"] = time.perf_counter() - t
print(json.dumps(out, indent=1)); (HERE / "04_live_cost.json").write_text(json.dumps(out, indent=1))
