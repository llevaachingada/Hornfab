"""`sculpted_rosse_dir_v2p_throat_v1` (H-only throat waist on a frozen v2p parent): parity, protected geometry, guards.

Fixture is the tracked v04 example config (no gitignored runs/). Generator-family skill requirements: neutral parity,
declared protected geometry, recipe tamper refusal, and the existing v2p digest unchanged by the new kind.
"""
import copy
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_brief, load_config
from hornlab_search.design.generators import family_registry
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
from hornlab_search.design.generators.registry import GeneratorError

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30/home400B_w08/rd2c_B_v04.yaml"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml"
V2P_DIGEST_PREFIX = "880554ca5e61415e"  # pinned 2026-12-01: adding the throat kind must not move the v2p digest


@pytest.fixture(scope="module")
def parent():
    cfg = load_config(CFG)
    brief = load_brief(BRIEF)
    spec = copy.deepcopy(cfg.generator)
    pspec = V.design_params(spec, dict(cfg.seed_params), brief)["grid"]
    return pspec, brief, V.resolve_grid(copy.deepcopy(pspec), brief)


def _block(pspec, terms, knobs=None):
    return {"rows": {"type": T.KIND, "parent_spec": copy.deepcopy(pspec), "terms": terms, "schema": T.SCHEMA,
                     "implementation_sha256": T.implementation_digest()},
            "knobs": knobs or {}, "span": "quarter", "wall_thickness_mm": 3.0, "n_phi": 49, "n_s": 96,
            "size_policy": "report_only"}


def _waist(r, z=30.0, a=14.0):
    return {"h_waist": {"knots_mm": [a, z, 75.0], "radius_mm": r, "curvature_per_mm": 0.008, "end_offset_mm": 0.0}}


def test_v2p_digest_unchanged():
    assert V.implementation_digest().startswith(V2P_DIGEST_PREFIX)


def test_registered_in_all_four_routes():
    assert T in family_registry._added()


def test_neutral_parity_is_bitwise(parent):
    pspec, brief, g0 = parent
    g = T.resolve_grid(_block(pspec, {}), brief)
    assert np.array_equal(g["inner_points"], g0["inner_points"])
    assert np.array_equal(g["outer_points"], g0["outer_points"])


@pytest.mark.parametrize("r", [17.5, 16.0, 14.5])
def test_waist_changes_only_the_h_half(parent, r):
    pspec, brief, g0 = parent
    g = T.resolve_grid(_block(pspec, _waist(r)), brief)
    inner, inner0 = g["inner_points"], g0["inner_points"]
    half = inner.shape[0] // 2
    assert np.array_equal(inner[half:], inner0[half:])              # diagonal..V untouched
    assert np.array_equal(inner[:, 0], inner0[:, 0])                # source ring untouched
    assert np.array_equal(g["outer_points"][:, 0], g0["outer_points"][:, 0])
    rh = np.linalg.norm(inner[0, :, :2], axis=1)
    assert np.interp(30.0, inner[0, :, 2], rh) == pytest.approx(r, abs=0.05)
    assert np.abs(inner[:half] - inner0[:half]).max() > 1.0        # the H half really moved


def test_waist_starting_inside_the_throat_samples_is_refused(parent):
    pspec, brief, _ = parent
    with pytest.raises(GeneratorError, match="outer source changed"):
        T.resolve_grid(_block(pspec, _waist(16.0, a=8.0)), brief)


def test_wider_than_source_waist_is_refused(parent):
    pspec, brief, _ = parent
    with pytest.raises(GeneratorError):
        T.resolve_grid(_block(pspec, _waist(19.0)), brief)


def test_v_channel_term_not_admitted(parent):
    pspec, brief, _ = parent
    bad = dict(_waist(16.0), v_channel={"breaks_mm": [4.0, 18.0, 28.0, 36.0], "slope": 0.035, "lift_mm": 0.8})
    with pytest.raises(GeneratorError, match="only H waist"):
        T.resolve_grid(_block(pspec, bad), brief)


@pytest.mark.parametrize("field,value", [("schema", "x"), ("implementation_sha256", "0" * 64)])
def test_recipe_tamper_refused(parent, field, value):
    pspec, brief, _ = parent
    b = _block(pspec, _waist(16.0))
    b["rows"][field] = value
    with pytest.raises(GeneratorError):
        T.resolve_grid(b, brief)


def test_parent_must_be_v2p(parent):
    pspec, brief, _ = parent
    b = _block(pspec, _waist(16.0))
    b["rows"]["parent_spec"]["rows"]["type"] = "sculpted_rosse_meridians_v1"
    with pytest.raises(GeneratorError):
        T.resolve_grid(b, brief)
