"""V5gd = V5g with shape guards as diagnostics (senior direction 2026-12-01). CPU only."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from hornlab_search.design.generators import directional_throat_v5g_family as FG
from hornlab_search.design.generators import directional_throat_v5gd_family as FD
from hornlab_search.design.generators import grid as G
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav001_home700.yaml"
# Sobol seed 77 point 8 of the FAV-001 refusal set (tools/geometry/v5gd_refusal_revisit.py)
KNOBS = {"g_dt5_depth_frac": 0.3335, "g_dt5_waist_u": 0.0745, "g_dt5_onset_frac": 0.2, "g_dt5_hold_u": 0.02,
         "g_dt5_recovery_frac": 0.8, "g_dt5_crest_radius_mm": 6.0, "g_dt5_shoulder_deg": 32.7,
         "g_dt5_diagonal_mm": 0.0, "g_dt5_v_relief_mm": 1.0, "g_dt5_crest_growth": 1.0}


def _setup():
    c = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    pg = {k: v for k, v in c["generator"].items() if k != "seed_policy"}
    pk = dict(c["seed_params"])
    return c["brief"], pg, pk, c["name"]


def _block(fam, pg, pk, name):
    return {"name": "grid", "span": "quarter", "wall_thickness_mm": 3.0,
            "rows": {"type": fam.KIND, "parent_grid": pg, "parent_knobs": pk, "parent_id": name}}


def test_v5gd_builds_a_v5g_refusal_and_records_shape_diagnostics():
    brief, pg, pk, name = _setup()
    with pytest.raises(GeneratorError):
        FG.resolve_grid(FG.design_params(_block(FG, pg, pk, name), KNOBS, brief)["grid"], brief)
    g = FD.resolve_grid(FD.design_params(_block(FD, pg, pk, name), KNOBS, brief)["grid"], brief)
    tw = g["meta"]["true_waist"]
    assert tw["shape_diagnostics"], "a shape-guard event must be recorded, not hidden"
    assert any(d.startswith("lobe_enters_shoulder") for d in tw["shape_diagnostics"])
    assert np.isfinite(g["inner_points"]).all() and np.isfinite(g["outer_points"]).all()


def test_v5gd_empty_knobs_is_the_parent_grid_bit_identical():
    brief, pg, pk, name = _setup()
    inner_p, _ = G.rows_grid_points(pg, pk, brief)
    g = FD.resolve_grid(FD.design_params(_block(FD, pg, pk, name), {}, brief)["grid"], brief)
    assert np.array_equal(np.asarray(inner_p), g["inner_points"])


def test_v5gd_keeps_physical_refusals():
    brief, pg, pk, name = _setup()
    bad = dict(KNOBS, g_dt5_depth_frac=0.95)          # outside the kernel's physical range
    with pytest.raises(GeneratorError):
        FD.design_params(_block(FD, pg, pk, name), bad, brief)


def test_v5gd_is_a_separate_identity_from_v5g():
    assert FD.KIND != FG.KIND and FD.SCHEMA != FG.SCHEMA
    assert FD.implementation_digest() != FG.implementation_digest()
