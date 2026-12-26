"""Freeze a solved horn and write a 12-handle config: make_config.py RUN HASH NAME SHELL_MODE [BRIEF_FILE]

SHELL_MODE is the one the host was solved with (PLAN.md, step 8). Without BRIEF_FILE the run's own brief is written
beside the config; it must be a 12.7 kHz brief. Run hornlab_search.mesh.policy on the result before solving.
"""
import json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.generators import family_registry, grid, record_handles_family as R
run, h, name, mode = sys.argv[1:5]
OUT = ROOT / "docs/evidence/spline_handles_2026-12-26/configs"
cfg = load_config(ROOT / "runs" / run / "config.yaml")
block = json.loads((ROOT / "runs" / run / "designs" / h / "design.json").read_text())["params"]["grid"]
fam = next((f for f in family_registry.mesh_build_families() if f.is_family_spec(block)), None)
wall = float(block.get("wall_thickness_mm", 3.0))
if fam:
    g = fam.resolve_grid(block, cfg.brief); inner, outer, meta = g["inner_points"], g["outer_points"], g["meta"]
else:
    inner, meta = grid.rows_grid_points({k: v for k, v in block.items() if k != "knobs"}, block["knobs"], cfg.brief)
    outer = grid.grid_outer_points(inner, wall)
spec = R.spec_from_points(inner, host_id=f"{run}/{h}", wall_thickness_mm=wall,
                          source_auto_angle_deg=meta["source_auto_angle_deg"], outer_offset=mode)
same = R.resolve_grid(R.design_params(spec, {k: 0.0 for k in R.KNOBS}, cfg.brief)["grid"], cfg.brief)
print("inner exact", np.array_equal(same["inner_points"], inner), "| outer max diff mm", float(np.abs(same["outer_points"] - outer).max()))
base = yaml.safe_load((ROOT / "docs/evidence/hf_narrowing_candidate_designs_2026-12-14/configs/be_cx36_hv3_angles.yaml").read_text())
raw = {k: base[k] for k in ("mesh", "solve", "search")}
if len(sys.argv) > 5: raw["brief_file"] = sys.argv[5]
else:
    (OUT / f"{name}.brief.yaml").write_text(yaml.safe_dump(json.loads(json.dumps(cfg.raw["brief"])), sort_keys=False), encoding="utf8"); raw["brief_file"] = f"docs/evidence/spline_handles_2026-12-26/configs/{name}.brief.yaml"  # repo-relative
raw.update(name=name, description=f"12 spline handles on {h}", family="FREEFORM", generator=spec,
           seed_params={k: 0.0 for k in R.KNOBS}, bounds={k: {"lo": -6.0, "hi": 6.0} for k in R.KNOBS})
raw["search"].update(budget=50, max_attempts=60, sigma0=0.1, fitness="home_w1_12k7_v1")
(OUT / f"{name}.yaml").write_text(json.dumps(raw), encoding="utf8"); print(OUT / f"{name}.yaml")
