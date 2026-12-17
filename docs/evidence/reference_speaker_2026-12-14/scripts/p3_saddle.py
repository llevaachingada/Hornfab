"""Research-only P3 signed saddle adapter. No shared registry or archive edits."""
from pathlib import Path
import hashlib
import sys
import numpy as np
from pull_up import half, pull
from hornlab_search.geometry import edits
from hornlab_search.geometry.record import SurfaceRecord
from hornlab_search.design.generators import record_body as rb, grid, family_registry
from hornlab_search.design.generators.registry import GeneratorError

KIND = SCHEMA = "p3_saddle_21_v1"
FILE = Path(__file__).resolve().parents[1]/"geometry_pinch/land/P3.npz"
Q = np.load(FILE)["inner"]
HOST = SurfaceRecord(inner=Q,arc_length_mm=np.zeros(Q.shape[:2]),route="archive",meta={})
BOX = {"g_vt_mm":(174.,202.),"g_vt_hold":(0.,.34),"g_beak_v_mm":(-9.,5.),"g_r_throat":(0.,30.)}
SEED = dict(zip(BOX,[184.,.12,-3.,16.]))
DIGEST = hashlib.sha256(FILE.read_bytes()+b"".join(p.read_bytes().replace(b"\r\n",b"\n") for p in (
    Path(__file__),Path(__file__).with_name("pull_up.py"),Path(edits.__file__),Path(rb.__file__)))).hexdigest()


def shape(k):
    # Apply quarter-only edits before constructing the signed vertical span.
    rec = edits.vertical_timing(HOST,mouth_height_mm=k["g_vt_mm"],strength=k["g_vt_hold"])
    rec = edits.vertical_beak(rec,projection_mm=k["g_beak_v_mm"],start=.68)
    q = rec.inner.copy()
    z = q[...,2]
    x = np.clip(z/80.,0,1)
    forward = np.arange(q.shape[1]) <= z.argmax(axis=1)[:,None]
    z += k["g_r_throat"]*np.where(forward,(15*x-10*x**3+3*x**5)/8,1.)
    h,_ = pull(half(q),220.,146.5,1.,u0=.55)
    if not np.array_equal(h[:,0],half(Q)[:,0]):
        raise GeneratorError("source ring moved")
    return h


def is_family_spec(spec):
    return isinstance(spec,dict) and (spec.get("rows") or {}).get("type")==KIND


def validate_grid_params(block):
    rows=block["rows"]
    if rows.get("implementation_sha256")!=DIGEST or rows.get("schema")!=SCHEMA:
        raise GeneratorError("P3 saddle recipe digest changed")
    if set(block["knobs"])!=set(BOX):
        raise GeneratorError("P3 saddle knobs differ")


def resolve_grid(block,brief):
    validate_grid_params(block)
    h=shape(block["knobs"])
    rec=SurfaceRecord(inner=h,arc_length_mm=np.zeros(h.shape[:2]),route="pull_up",meta={})
    spec=rb.spec_from_record(rec,wall_thickness_mm=3.,source_auto_angle_deg=2.,row_span="half")
    result=rb.resolve_grid(spec,brief)
    a=np.vstack([h,result["outer_points"]])
    result["meta"].update(mouth_w_mm=float(2*a[...,0].max()),mouth_h_mm=float(np.ptp(a[...,1])),
                          x_span_mm=float(np.ptp(a[...,2])),implementation_sha256=DIGEST,
                          rows_type=KIND,throat_radius_mm=12.7,knobs=block["knobs"])
    return result

def design_params(spec,knobs,brief):
    b=dict(spec,knobs=dict(knobs),rows=dict(spec["rows"],schema=SCHEMA,implementation_sha256=DIGEST))
    resolve_grid(b,brief)
    return {"grid":b}


def validate_search_config(spec,seed,bounds,brief):
    if set(bounds)!=set(BOX) or any(bounds[k].lo<lo or bounds[k].hi>hi for k,(lo,hi) in BOX.items()):
        raise GeneratorError("P3 saddle outside experimental domain")
    design_params(spec,seed,brief)


def register():
    old=family_registry._added
    me=sys.modules[__name__]
    if me not in old():
        family_registry._added=lambda:old()+(me,)

