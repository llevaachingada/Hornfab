"""Two physically seeded, local-only research families. Run via paired21.py."""
import hashlib
import os
from functools import lru_cache
from pathlib import Path
import sys
import numpy as np
from pull_up import ROOT, half, pull
from hornlab_search.design.generators import family_registry, record_body as rb, grid
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.geometry.record import SurfaceRecord
import proven_family as pf

os.environ.update(E1_RUN="runs/20261216T020641Z-screen-3b8eca",E1_HASH="570524569ede")
import e1_geometry as e1

KIND="nest_pair_21_v1"
LEAN={"g_r_a_h":(28.,42.),"g_r_a_v":(23.,31.),"g_r_waist":(8.,12.7),
      "g_r_throat":(10.,30.),"g_r_h":(174.,198.)}
XBOX={"g_L_mm":(155.,195.),"g_a_h_deg":(36.,43.),"g_a_v_deg":(22.,29.),
      "g_k_v":(1.,1.65),"g_r_throat":(0.,24.)}
STARTS={
    "lean_open":(LEAN,[37.3252288,25.5646161,12.7,24.,184.]),
    "lean_waist":(LEAN,[32.3,25.5646161,8.5,25.,190.]),
    "x08_e1":(XBOX,[190.,39.6,25.,1.,0.]),
    "x08_d60":(XBOX,[165.,39.6,25.,1.,14.]),
}
SOURCES=(Path(__file__),Path(pf.__file__),Path(e1.__file__),Path(rb.__file__),Path(grid.__file__),
         Path(__file__).with_name("pull_up.py"),e1.RUN/"config.yaml",e1.RUN/"designs"/e1.H/"design.json")
DIGEST=hashlib.sha256(b"".join(p.read_bytes().replace(b"\r\n",b"\n") for p in SOURCES)).hexdigest()


def xbody(k,arm):
    original=e1.knobs
    e1.knobs=dict(original,**{q:v for q,v in k.items() if q!="g_r_throat"})
    try:
        h,_=e1.build("half",97,**({"D":80} if arm=="x08_e1" else {"D":60,"dav":-3}))
    finally:
        e1.knobs=original
    h=h.copy()
    z=h[...,2]
    x=np.clip(z/80.,0,1)
    z+=k["g_r_throat"]*np.where(np.arange(z.shape[1])<=z.argmax(1)[:,None],(15*x-10*x**3+3*x**5)/8,1.)
    return h


@lru_cache(maxsize=8)
def surface(arm,items):
    k=dict(items)
    if arm.startswith("lean"):
        p=dict(pf.SEED,**{name[4:]:val for name,val in k.items()})
        q=pf.inner(p)[0]
        h,_=pull(half(q),220.,142.5,1.,u0=.40,sm=3.)
    else:
        h=xbody(k,arm)
    if not np.allclose(np.linalg.norm(h[:,0,:2],axis=1),12.7) or not np.allclose(h[:,0,2],0):
        raise GeneratorError("driver ring changed")
    h.setflags(write=False)
    return h


def is_family_spec(spec):
    return isinstance(spec,dict) and (spec.get("rows") or {}).get("type")==KIND


def validate_grid_params(block):
    r=block["rows"]
    if r.get("implementation_sha256")!=DIGEST or r.get("schema") not in STARTS:
        raise GeneratorError("paired saddle identity mismatch")
    box=STARTS[r["schema"]][0]
    if set(block["knobs"])!=set(box):
        raise GeneratorError("wrong paired controls")


def resolve_grid(block,brief):
    validate_grid_params(block)
    arm=block["rows"]["schema"]
    h=surface(arm,tuple(sorted(block["knobs"].items())))
    rec=SurfaceRecord(inner=h,arc_length_mm=np.zeros(h.shape[:2]),route="pull_up",meta={})
    spec=rb.spec_from_record(rec,wall_thickness_mm=3.,source_auto_angle_deg=2.,row_span="half")
    result=rb.resolve_grid(spec,brief)
    a=np.vstack([h,result["outer_points"]])
    result["meta"].update(mouth_w_mm=float(2*a[...,0].max()),mouth_h_mm=float(np.ptp(a[...,1])),
                          x_span_mm=float(np.ptp(a[...,2])),implementation_sha256=DIGEST,
                          rows_type=KIND,throat_radius_mm=12.7,knobs=block["knobs"])
    return result


def design_params(spec,knobs,brief):
    block=dict(spec,knobs=dict(knobs),rows=dict(spec["rows"],implementation_sha256=DIGEST))
    resolve_grid(block,brief)
    return {"grid":block}


def validate_search_config(spec,seed,bounds,brief):
    box=STARTS[spec["rows"]["schema"]][0]
    if set(bounds)!=set(box) or any(bounds[k].lo<lo or bounds[k].hi>hi for k,(lo,hi) in box.items()):
        raise GeneratorError("outside paired domain")
    design_params(spec,seed,brief)


def register():
    old=family_registry._added
    me=sys.modules[__name__]
    if me not in old():
        family_registry._added=lambda:old()+(me,)
