"""Rounded crest regression, old recipe identity, and production dispatch (CPU)."""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml
from hornlab_search.design.generators import (
    _directional_throat_v3 as K, directional_throat_v3_family as F,
    directional_throat_v2_family as V2, family_registry as R, grid,
)
from hornlab_search.design.generators.registry import GeneratorError

ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/"examples/typologies/directional_throat_2026-11-30_rounded/dt_A3_crest_s32.yaml"

def test_v2_digest_unchanged_and_v3_registered():
    assert V2.implementation_digest()=="c59ee6e0184c821ec3da5e4b9bb8b89bfcf6fa72219e5718bac2395429f980bb"
    for dispatch in (R.grid_families,R.mesh_build_families,R.generated_space_families,R.generated_knobs_families):
        assert F in dispatch()

@pytest.mark.parametrize("rotation",[0.,3.,9.,22.5,44.,45.])
def test_fourfold_reflection_slope_and_value(rotation):
    e=1e-5
    for a in (0.,np.pi/2,np.pi/4):
        a0=K._fourfold_weight(a,rotation,20.)
        plus=K._fourfold_weight(a+e,rotation,20.)
        minus=K._fourfold_weight(a-e,rotation,20.)
        assert abs(plus-minus)<1e-8
        assert abs((plus-a0)/e)<.02
        assert 0<=a0<=1

@pytest.mark.parametrize("radius",[1.,3.,6.])
def test_bezier_endpoints_and_physical_radius(radius):
    w=.26; r0=13.5; r1=18.; d1=26.; d2=10.
    h=1e-5
    f=lambda a: K._crest_bezier(a/w,w,r0,radius,r1,d1,d2)
    assert f(0)==r0 and f(w)==r1
    assert abs((f(h)-f(0))/h)<.003
    assert np.isclose(2*(f(h)-f(0))/h**2,r0+r0*r0/radius,rtol=.002)
    assert np.isclose((f(w)-f(w-h))/h,d1,rtol=.001)
    assert np.isclose((f(w)-2*f(w-h)+f(w-2*h))/h**2,d2,rtol=.02)

@pytest.mark.skipif(not CFG.exists(),reason="local config absent")
def test_real_optimizer_seed_roundness_and_frozen_source_return():
    c=yaml.safe_load(CFG.read_text(encoding="utf-8"))
    spec=c["generator"]; k=c["seed_params"]
    a=grid.design_params(spec,k,c["brief"])["grid"]
    inner,outer,m=F.build(a,c["brief"])
    assert m["schema"]==F.SCHEMA
    r=m["vocabulary"]["crest"]["estimated_signed_radius_mm"]
    assert abs(r-k["g_dt3_crest_radius_mm"])<.08
    b=grid.design_params(spec,{**k,"g_dt3_crest_radius_mm":6.},c["brief"])["grid"]
    inner2,outer2,m2=F.build(b,c["brief"])
    assert not np.array_equal(inner,inner2)
    assert abs(m2["vocabulary"]["crest"]["estimated_signed_radius_mm"]-6.)<.08
    join=spec["rows"]["parent_spec"]["n_core"]
    np.testing.assert_array_equal(inner[:,0],inner2[:,0])
    np.testing.assert_array_equal(inner[:,join:],inner2[:,join:])
    np.testing.assert_array_equal(inner[0],inner2[0])
    np.testing.assert_array_equal(inner[-1],inner2[-1])
    with pytest.raises(GeneratorError):
        F.terms_for(spec,{**k,"g_dt3_four_amp_mm":-0.7})
    with pytest.raises(GeneratorError):
        F.terms_for(spec,{**k,"g_dt3_crest_radius_mm":0.})
    with pytest.raises(GeneratorError):
        F.resolve_grid({**a,"rows":{**a["rows"],"implementation_sha256":"0"*64}},c["brief"])
