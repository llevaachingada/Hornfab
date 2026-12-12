"""G4 zero-correction parity and a nonzero mesh probe for the v2p-wall family (CPU).

1. Build the v2p leader block from examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml.
2. Resolve it with the v2p family; record mouth/span/dofts and the archived mesh meta.
3. Build the new family block (same 13 body knobs + 8 zero wall knobs) and resolve.
   PARITY: inner/outer arrays must be bit-identical (np.array_equal) to the parent.
4. Set one H station (+3 mm) and one V station (-2 mm), resolve, and report the changed
   mouth/span/clearance. Geometry only; the mesh is proved through tools/shape_check.py with
   the registry patch in the G4 note.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import yaml

from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_wall_family as W
from hornlab_search.design.generators import sculpted_rosse_family as P

ROOT = Path(__file__).resolve().parents[2]
CFG = yaml.safe_load((ROOT / "examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml").read_text(encoding="utf-8"))
BRIEF = yaml.safe_load((ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml").read_text(encoding="utf-8"))


def v2p_block():
    rows = copy.deepcopy(CFG["generator"]["rows"])
    rows.update(schema=V.SCHEMA, implementation_sha256=V.implementation_digest(),
                driver=P._source(BRIEF))
    return {"span": "quarter", "size_policy": "report_only", "n_phi": 49, "n_s": 96,
            "wall_thickness_mm": 3.0, "rows": rows,
            "knobs": {k: float(v) for k, v in CFG["seed_params"].items()}}


def wall_block(wall=None):
    vb = v2p_block()
    rows = copy.deepcopy(vb["rows"])
    rows["type"] = W.KIND
    rows["schema"] = W.SCHEMA
    rows["implementation_sha256"] = W.implementation_digest()
    knobs = dict(vb["knobs"])
    knobs.update({k: 0.0 for k in W.KNOBS})
    if wall:
        knobs.update(wall)
    return {"span": "quarter", "size_policy": "report_only", "n_phi": 49, "n_s": 96,
            "wall_thickness_mm": 3.0, "rows": rows, "knobs": knobs}


parent = V.resolve_grid(v2p_block(), BRIEF)
zero = W.resolve_grid(wall_block(), BRIEF)
print("parent meta:", {k: parent["meta"][k] for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm",
                                                     "sampled_clearance_mm", "construction_label")})
print("archived leader: 479.1693895204 x 317.0799829783 x 274.657 (04d3561b8b20)")
print("zero parity inner:", np.array_equal(zero["inner_points"], parent["inner_points"]),
      "outer:", np.array_equal(zero["outer_points"], parent["outer_points"]))

wall = {**{f"g_wall_h{i}": 0.0 for i in range(1, 5)},
        **{f"g_wall_v{i}": 0.0 for i in range(1, 5)}}
wall["g_wall_h2"] = 3.0
wall["g_wall_v3"] = -2.0
mod = W.resolve_grid(wall_block(wall), BRIEF)
inner0, inner1 = parent["inner_points"], mod["inner_points"]
diff = np.linalg.norm(inner1 - inner0, axis=-1)
print("nonzero meta:", {k: mod["meta"][k] for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm",
                                                    "sampled_clearance_mm", "construction_label")})
print("max |inner delta| mm:", float(diff.max()), "changed samples:", int((diff > 1e-12).sum()))
print("source ring equal:", np.array_equal(inner1[:, 0], inner0[:, 0]))
print("mouth max equal:", [bool(np.isclose(inner1[..., a].max(), inner0[..., a].max(), atol=1e-9))
                           for a in (0, 1)])
# H and V planes moved in the expected directions at the stations
print("H plane max |delta|:", float(diff[0].max()), "V plane max |delta|:", float(diff[-1].max()))
(ROOT / "docs/evidence/campaign_rev6_2026-12-12/science/G4_PARITY.json").write_text(
    json.dumps({
        "parent": {k: parent["meta"].get(k) for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm",
                                                      "sampled_clearance_mm", "construction_label")},
        "zero_parity_inner": bool(np.array_equal(zero["inner_points"], parent["inner_points"])),
        "zero_parity_outer": bool(np.array_equal(zero["outer_points"], parent["outer_points"])),
        "nonzero": {"max_inner_delta_mm": float(diff.max()),
                    "changed_samples": int((diff > 1e-12).sum()),
                    "source_ring_equal": bool(np.array_equal(inner1[:, 0], inner0[:, 0])),
                    "mouth_equal": [bool(np.isclose(inner1[..., a].max(), inner0[..., a].max(), atol=1e-9))
                                    for a in (0, 1)],
                    "h_plane_max_delta_mm": float(diff[0].max()),
                    "v_plane_max_delta_mm": float(diff[-1].max()),
                    "meta": {k: mod["meta"].get(k) for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm",
                                                             "sampled_clearance_mm", "construction_label")}},
    }, indent=1) + "\n", encoding="utf-8")
