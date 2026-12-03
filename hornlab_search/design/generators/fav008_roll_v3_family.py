"""FAV008 compact rollover search adapter, experimental v3 (v1 law unchanged; widened entry/exit caps and the v2 boxes kept; V-return radius and H join depth lowered only)."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import numpy as np
from . import _fav008_roll_v1 as K, lame_shell, sculpted_rosse_family as P
from .registry import GeneratorError
from ...geometry.record import sample_record
from ...geometry import record
KIND="fav008_roll_v3"
SCHEMA="fav008-roll-v3"
KNOBS={"g_rho_v_mm":(6.,28.),"g_join_h_mm":(150.,215.),"g_join_v_mm":(245.,282.),"g_join_d_mm":(230.,270.),"g_h_entry_frac":(.15,.62),"g_h_exit_frac":(.18,.62),"g_v_angle_deg":(40.,60.),"g_v_entry_frac":(.18,.55)}
SPEC_KEYS={"rows","span","wall_thickness_mm","n_phi","n_s","size_policy"}
def is_family_spec(spec):
    return isinstance(spec,dict) and isinstance(spec.get("rows"),dict) and spec["rows"].get("type")==KIND
def implementation_digest():
    h=sha256(KIND.encode())
    for f in (__file__,K.__file__,K.K.__file__,P.sculpt.__file__,P.__file__,lame_shell.__file__,record.__file__):
        b=Path(f).read_bytes().replace(b"\r\n",b"\n")
        h.update(len(b).to_bytes(8,"big"));h.update(b)
    return h.hexdigest()
def _validate(block,brief=None):
    if not is_family_spec(block) or set(block)-SPEC_KEYS-{"knobs"}:
        raise GeneratorError("invalid fav008 roll recipe")
    if (block.get("span"),block.get("wall_thickness_mm"),block.get("n_phi"),block.get("n_s"),block.get("size_policy"))!=("quarter",3.0,73,257,"report_only"):
        raise GeneratorError("invalid fixed sampling or shell")
    rows=block["rows"]
    if set(rows)!={"type","schema","implementation_sha256"} or rows["schema"]!=SCHEMA or rows["implementation_sha256"]!=implementation_digest():
        raise GeneratorError("fav008 roll recipe digest mismatch")
    k=block["knobs"]
    if set(k)!=set(KNOBS) or any(not np.isfinite(v) or not KNOBS[n][0]<=v<=KNOBS[n][1] for n,v in k.items()):
        raise GeneratorError("invalid fav008 roll knobs")
    if brief is not None:P._source(brief)
    return k
def resolve_grid(block,brief):
    k=_validate(block,brief)
    try:
        i,o,info=K.build(50.,k["g_rho_v_mm"],k["g_join_h_mm"],k["g_join_v_mm"],k["g_join_d_mm"],4.5,
            h_entry=k["g_h_entry_frac"],h_exit=k["g_h_exit_frac"],v_angle=k["g_v_angle_deg"],v_entry=k["g_v_entry_frac"])
        rec=sample_record(i,n_phi=73,n_s=257,route=KIND,wall_thickness_mm=3.)
        inner=rec.inner
        outer,_=lame_shell.offset_quarter_surface(inner,3.)
        gap=P._check_surface(inner,outer)
    except (ValueError,ArithmeticError) as exc:
        raise GeneratorError(str(exc)) from exc
    c=np.concatenate((inner.reshape(-1,3),outer.reshape(-1,3)))
    return {"inner_points":inner,"outer_points":outer,"wall_thickness_mm":3.,"meta":{"quarter":True,"row_span":"quarter","source_auto_angle_deg":2.,"wall_thickness_mm":3.,"throat_radius_mm":18.,"mouth_w_mm":2*float(c[:,0].max()),"mouth_h_mm":2*float(c[:,1].max()),"x_span_mm":float(np.ptp(c[:,2])),"sampled_clearance_mm":float(gap),"construction_label":SCHEMA,"record_digest":rec.digest(),"size_policy":"report_only"}}
def validate_grid_params(block):
    _validate(block)
def design_params(spec,knobs,brief):
    if set(spec)-SPEC_KEYS-{"name","seed_policy"}:raise GeneratorError("unexpected generator field")
    block={k:deepcopy(spec[k]) for k in SPEC_KEYS}
    block["rows"].update(schema=SCHEMA,implementation_sha256=implementation_digest())
    block["knobs"]=dict(knobs)
    resolve_grid(block,brief)
    return {"grid":block}
def validate_search_config(spec,seed,bounds,brief):
    if set(seed)!=set(bounds) or set(seed)!=set(KNOBS):raise GeneratorError("knob/bounds mismatch")
    for k,b in bounds.items():
        if b.log or not KNOBS[k][0]<=b.lo<=seed[k]<=b.hi<=KNOBS[k][1]:raise GeneratorError("invalid bound "+k)
        if not b.search and b.lo!=b.hi:raise GeneratorError("invalid fixed bound "+k)
    design_params(spec,seed,brief)
