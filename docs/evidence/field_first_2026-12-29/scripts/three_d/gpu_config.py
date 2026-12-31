"""gpu_config.py WALL.npy NAME [normal|grid]: freeze a wall found by the wall-map method as a normal project config, all handles at zero.

Writes ../../configs/NAME.yaml (23 score frequencies plus the 5 low ones, 6 elements per wavelength) and ../../configs/NAME_dense.yaml
(1/12 octave to 12.7 kHz, 8 elements per wavelength). Base: spline_handles_2026-12-26/configs/h15_fav13.yaml, so score, brief, solver settings and
handle family are the archive's own and the result can be compared with ledger L24 row by row. No GPU is used here."""
import json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[5]; sys.path.insert(0, str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.generators import family_registry
from tools.horn_sections import check
wall, name, mode = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "grid"
OLD = ROOT / "docs/evidence/spline_handles_2026-12-26/configs/h15_fav13.yaml"; OUT = Path(__file__).resolve().parents[2] / "configs"; OUT.mkdir(exist_ok=True)
raw, brief = yaml.safe_load(OLD.read_text(encoding="utf8")), load_config(OLD).brief; rows = raw["generator"]["rows"]
R = next(f for f in family_registry.mesh_build_families() if f.is_family_spec(raw["generator"])); P = np.round(np.load(wall), 6)
spec = R.spec_from_points(P, host_id=f"field_first_2026-12-29/{name}", wall_thickness_mm=raw["generator"]["wall_thickness_mm"], source_auto_angle_deg=rows["source_auto_angle_deg"], outer_offset=mode, knots=rows["knots"])
zero = {k: 0.0 for k in R.KNOBS}; g = R.resolve_grid(R.design_params(spec, zero, brief)["grid"], brief); half = {k: (raw["bounds"][k]["hi"] - raw["bounds"][k]["lo"]) / 2 for k in R.KNOBS}
raw.update(name=name, description="wall from the returned-wave map, docs/evidence/field_first_2026-12-29, all handles zero", generator=spec, seed_params=zero, bounds={k: {"lo": -h, "hi": h} for k, h in half.items()})
(OUT / f"{name}.yaml").write_text(json.dumps(raw), encoding="utf8")
f = 12699.21 * 2 ** (-np.arange(0, 51) / 12); raw["name"] = f"{name}_dense"; raw["mesh"]["epw"] = 8.0
raw["solve"]["screen_grid"] = {"freqs_hz": sorted({round(float(x), 2) for x in f if x > 700} | {250., 400., 560., 900.})}; (OUT / f"{name}_dense.yaml").write_text(json.dumps(raw), encoding="utf8")
c = check(g["inner_points"]); print(name, "wall read back exactly:", bool(np.array_equal(g["inner_points"], P)), "| skin", mode, "thinnest", float(np.linalg.norm(g["outer_points"] - P, axis=-1).min().round(2)), "mm | edges", c["edge_mm"], "| warnings", c["warnings"] or "none")
