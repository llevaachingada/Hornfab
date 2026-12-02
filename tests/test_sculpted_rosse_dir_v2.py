"""sculpted_rosse_dir_v2: seed reproduces the FAV-010 parent exactly; v1 unchanged; explicit refusals."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.design.generators import sculpted_rosse_dir_v2_family as V, sculpted_rosse_family as P
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav010_home700.yaml"
V2 = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30/rd2_fav010_s91.yaml"
V2S = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30/size5/rd2s_fav010_s91.yaml"


def _gen(c):
    return {k: v for k, v in c["generator"].items() if k not in ("name", "seed_policy")}


def test_seed_reproduces_fav010_parent_exactly():
    a, b = yaml.safe_load(PARENT.read_text()), yaml.safe_load(V2.read_text())
    r1 = P.resolve_grid(P.design_params(_gen(a), a["seed_params"], a["brief"])["grid"], a["brief"])
    r2 = V.resolve_grid(V.design_params(_gen(b), b["seed_params"], b["brief"])["grid"], b["brief"])
    assert np.array_equal(r1["inner_points"], r2["inner_points"])
    assert np.array_equal(r1["outer_points"], r2["outer_points"])


def test_v1_identity_not_part_of_v2_kind():
    assert V.KIND != P.KIND and V.SCHEMA != P.SCHEMA and V.implementation_digest() != P.implementation_digest()


def test_oversize_is_not_refused_by_the_family():
    """Owner size policy: the family never refuses on the product box; the brief's soft_penalty scores it."""
    b = yaml.safe_load(V2S.read_text())
    assert b["brief"]["envelope"]["enforce"] is False and "soft_penalty" in b["brief"]["envelope"]
    r = V.resolve_grid(V.design_params(_gen(b), {**b["seed_params"], "g_height_mm": 495.0}, b["brief"])["grid"], b["brief"])
    assert r["meta"]["mouth_h_mm"] > 480.0


def test_knob_set_refusal():
    b = yaml.safe_load(V2.read_text())
    with pytest.raises(GeneratorError):
        V.design_params(_gen(b), {k: v for k, v in b["seed_params"].items() if k != "g_k"}, b["brief"])
