"""V4 finite-arc mathematical, recipe and BO capability regressions (no BEM)."""
from pathlib import Path
import numpy as np
import pytest
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.design.generators import (
    _directional_throat_v4 as K, directional_throat_v4_family as F,
    directional_throat_v2_family as V2, directional_throat_v3_family as V3,
    family_registry as registry, grid,
)
from hornlab_search.bo import data, surface_contract
from hornlab_search.bo.encoding import ActiveProjection

ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/"examples/typologies/directional_throat_2026-11-30_finite_arc/dt_A4_finite_arc_s52.yaml"

@pytest.fixture(scope="module")
def task():
    cfg=load_config(CFG)
    space=DesignSpace.from_config(cfg)
    return cfg,space,ActiveProjection.from_space(space)

@pytest.mark.parametrize("radius",[3.175,6.35,9.525,12.])
def test_exact_finite_circle(radius):
    a=13.1
    beta=np.linspace(0,np.deg2rad(35),101)
    x=a+radius*(1-np.cos(beta));y=radius*np.sin(beta)
    phi=np.arctan2(y,x)
    r,d,dd=K.circle(phi,a,radius)
    np.testing.assert_allclose(r,np.hypot(x,y),atol=1e-10,rtol=0)
    np.testing.assert_allclose(np.hypot(r*np.cos(phi)-(a+radius),r*np.sin(phi)),
                               radius,atol=1e-10,rtol=0)
    assert abs(d[0])<1e-12
    assert abs(dd[0]-(a+a*a/radius))<1e-9

def test_waist_and_c2_joins(task):
    cfg,space,_=task
    m,_,phi,info,_=F.continuous_model(space.seed.params["grid"],cfg.brief)
    p=np.linspace(0,m.arc_phi,91);r=m.parent(p)+m.delta(p)
    np.testing.assert_allclose(np.hypot(r*np.cos(p)-(m.a+m.R),r*np.sin(p)),m.R,atol=1e-9,rtol=0)
    # One-sided derivatives at the actual angular joins including independent diagonal field.
    for j in (m.arc_phi,m.shoulder):
        h=1e-5
        f=lambda p:float(m.parent(p)+m.delta(p))
        a,b,c,d,e=[f(j+v*h) for v in (-2,-1,0,1,2)]
        assert abs((3*c-4*b+a)/(2*h)-(-3*c+4*d-e)/(2*h))<1e-4
        assert abs((a-2*b+c)/h**2-(e-2*d+c)/h**2)<.2
    assert m.weight(m.start)==0 and m.weight(m.end)==0
    assert m.weight(m.waist)==1 and m.weight(m.hold_end)==1
    assert m.start<m.waist<m.hold_end<m.end
    assert m.delta(np.pi/2)==pytest.approx(m.v)

def test_recipe_and_closed_surface_contract(task):
    cfg,space,enc=task
    assert enc.d==9 and F in registry.bo_surface_families()
    assert V2.implementation_digest()=="c59ee6e0184c821ec3da5e4b9bb8b89bfcf6fa72219e5718bac2395429f980bb"
    assert V3.implementation_digest()=="96861525468f9d6ef2875d87ef06c81858d927d7803e967f879682da1946ae37"
    d=space.seed
    x=enc.normalize_design(d,verify_round_trip=True)
    assert space.denormalize(x).hash()==d.hash()
    m=data.materialize_geometry(d,cfg,resolution_mm=5.)
    m2=data.materialize_geometry(d,cfg,resolution_mm=30.)
    assert m["surface_contract"]==surface_contract.SCHEMA
    assert data.materialized_geometry_hash(m)==data.materialized_geometry_hash(m2)
    assert data.geometry_checks(m,cfg,d.params)[1:]==(True,True)
    # The rear/outer sheet matters to scattering; do not hash inner only.
    changed={**m,"outer_points":m["outer_points"].copy()}
    changed["outer_points"][5,20,0]+=.01
    assert data.materialized_geometry_hash(changed)!=data.materialized_geometry_hash(m)
    model,prow,phi,info,n=F.continuous_model(d.params["grid"],cfg.brief)
    parent,_=grid._build_rows_grid([(z.copy(),r.copy()) for z,r in prow],phi.copy(),n,{},resample=False)
    join=d.params["grid"]["rows"]["parent_spec"]["n_core"]
    np.testing.assert_array_equal(m["inner_points"][:,0],parent[:,0])
    np.testing.assert_array_equal(m["inner_points"][:,join:],parent[:,join:])

def test_ranked_shortlist_uses_normalized_vectors_and_real_surface_hash(task):
    cfg,space,enc=task
    x=enc.normalize_design(space.seed,verify_round_trip=True)
    first=data.materialized_geometry_hash(data.materialize_geometry(space.seed,cfg))
    k=enc.active_keys.index("g_dt4_crest_radius_mm")
    y=x.copy();y[k]+=.05
    z=x.copy();z[k]+=.10
    pool=data.build_candidate_pool(space,enc,cfg,seed=31,ranked_vectors=np.stack((x,y,z)),
                max_accepted=1,known_geometry_hashes=[first])
    assert pool.status=="ok"
    assert pool.counts["generated"]==2 and pool.counts["known_duplicate"]==1
    assert pool.requested==3 and len(pool.candidates)==1
    c=pool.candidates[0]
    np.testing.assert_array_equal(c.active_vector,y)
    assert c.geometry_hash!=first and c.checks["bem_called"] is False
    assert pool.seed_reports[0]["method"]=="caller_ranked_vectors"
    with pytest.raises(data.DataError):
        data.build_candidate_pool(space,enc,cfg,ranked_vectors=[[-1]*enc.d])
