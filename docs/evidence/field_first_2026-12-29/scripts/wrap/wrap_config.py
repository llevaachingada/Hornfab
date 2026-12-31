"""wrap_config.py WALL.npy NAME: a finished wrapped horn as a normal project config (configs/wr_NAME.yaml, half span, its own points), plus a fine check.
Same generator block as the project's speaker_loop.py writes for wrap051: canonical_record_v2, 3 mm wall, 25.4 mm exit, 2 degrees."""
import sys; from pathlib import Path; ROOT = Path(__file__).resolve().parents[5]; sys.path.insert(0, str(ROOT))
import numpy as np, yaml
from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord
C = ROOT / "docs/evidence/crowex_1in_loading_2026-12-14/configs"; OUT = Path(__file__).resolve().parents[2] / "configs"
P, name = np.round(np.load(sys.argv[1]), 6), "wr_" + sys.argv[2]; P[0, :, 0] = P[-1, :, 0] = 0.
br = yaml.safe_load((C / "brief_r12p7_a2.yaml").read_text(encoding="utf8")); (OUT / "wr_brief.yaml").write_text(yaml.safe_dump(br, sort_keys=False), encoding="utf8")
sp = rb.spec_from_record(SurfaceRecord(inner=P, arc_length_mm=np.zeros(P.shape[:2]), route="wall map", meta={"edit": name}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="half")
y = yaml.safe_load((C / "X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(name=name, brief_file="wr_brief.yaml", description="wrapped speaker horn from the returned-wave map, docs/evidence/field_first_2026-12-29", generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}); y["mesh"]["quadrants"] = "14"
import json; (OUT / f"{name}.yaml").write_text(json.dumps(y), encoding="utf8"); f = 12699.21 * 2 ** (-np.arange(0, 51) / 12); y["name"] = name + "_dense"; y["mesh"]["epw"] = 6.0; y["solve"]["screen_grid"] = {"freqs_hz": sorted({round(float(x), 2) for x in f if x > 700} | {250., 400., 560., 900.})}; (OUT / f"{name}_dense.yaml").write_text(json.dumps(y), encoding="utf8")
from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; from hornlab_search.geometry.record import record_for_design
cfg = load_config(OUT / f"{name}.yaml"); r = record_for_design(DesignSpace.from_config(cfg).seed, cfg, n_phi=121, n_s=97); print(name, "written;", "points", P.shape, "| read back", np.asarray(r.inner).shape)
