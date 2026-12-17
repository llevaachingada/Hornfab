"""FAV008 compact rollover search adapter, experimental v4.

Opens the controls frozen in the v2/v3 adapters (H return radius, superellipse exponent,
H/V terminal roll angle, H wall angle, V exit fraction and the two mouth axes) and keeps
the eight v2 knobs.  At the neutral defaults this reproduces the v2 construction bit-for-bit.

Hard admission: the measured outer envelope ``2 * max x`` of the inner and outer surfaces
must be <= ``WIDTH_MAX_MM`` (500.0 mm); a wider construction raises ``GeneratorError``.
Height and depth remain soft trade-offs (no hard refusal here).
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import numpy as np
from . import _fav008_roll_v4 as K, lame_shell, sculpted_rosse_family as P
from .registry import GeneratorError
from ...geometry.record import sample_record
from ...geometry import record

KIND="fav008_roll_v4"
SCHEMA="fav008-roll-v4"
WIDTH_MAX_MM=500.0
KNOBS={"g_rho_h_mm":(25.,80.),"g_rho_v_mm":(12.,28.),"g_join_h_mm":(165.,215.),"g_join_v_mm":(245.,282.),"g_join_d_mm":(230.,270.),"g_rect_exponent":(2.,10.),"g_wrap_h_deg":(180.,240.),"g_wrap_v_deg":(180.,240.),"g_h_angle_deg":(50.,70.),"g_v_angle_deg":(40.,60.),"g_h_entry_frac":(.15,.62),"g_h_exit_frac":(.18,.62),"g_v_entry_frac":(.18,.55),"g_v_exit_frac":(.18,.55),"g_mouth_w_mm":(450.,510.),"g_mouth_h_mm":(330.,450.)}
# Neutral recipe: the eight v2 search knobs at their stored best (roll_v2_500x390_80x60)
# plus the v2 frozen constants (rho_h 50, exponent 4.5, wrap 200/200, h_angle 60,
# v_exit 0.30, mouth 500 x 390 mm).
DEFAULTS={"g_rho_h_mm":50.,"g_rho_v_mm":17.9027966981,"g_join_h_mm":174.0236923534,"g_join_v_mm":273.4308379914,"g_join_d_mm":266.3041920265,"g_rect_exponent":4.5,"g_wrap_h_deg":200.,"g_wrap_v_deg":200.,"g_h_angle_deg":60.,"g_v_angle_deg":48.4256087806,"g_h_entry_frac":.4789744031,"g_h_exit_frac":.5062656132,"g_v_entry_frac":.5316505187,"g_v_exit_frac":.30,"g_mouth_w_mm":500.,"g_mouth_h_mm":390.}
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
        i,o,info=K.build(k["g_rho_h_mm"],k["g_rho_v_mm"],k["g_join_h_mm"],k["g_join_v_mm"],k["g_join_d_mm"],k["g_rect_exponent"],
            wrap_h=k["g_wrap_h_deg"],wrap_v=k["g_wrap_v_deg"],h_angle=k["g_h_angle_deg"],v_angle=k["g_v_angle_deg"],
            h_entry=k["g_h_entry_frac"],h_exit=k["g_h_exit_frac"],v_entry=k["g_v_entry_frac"],v_exit=k["g_v_exit_frac"],
            mouth_w=k["g_mouth_w_mm"],mouth_h=k["g_mouth_h_mm"])
        rec=sample_record(i,n_phi=73,n_s=257,route=KIND,wall_thickness_mm=3.)
        inner=rec.inner
        outer,_=lame_shell.offset_quarter_surface(inner,3.)
        gap=P._check_surface(inner,outer)
    except (ValueError,ArithmeticError) as exc:
        raise GeneratorError(str(exc)) from exc
    c=np.concatenate((inner.reshape(-1,3),outer.reshape(-1,3)))
    width_mm=2*float(c[:,0].max())
    if width_mm>WIDTH_MAX_MM:
        raise GeneratorError(f"fav008 roll v4 outer envelope {width_mm:.3f} mm exceeds the {WIDTH_MAX_MM:.1f} mm width admission")
    return {"inner_points":inner,"outer_points":outer,"wall_thickness_mm":3.,"meta":{"quarter":True,"row_span":"quarter","source_auto_angle_deg":2.,"wall_thickness_mm":3.,"throat_radius_mm":18.,"mouth_w_mm":width_mm,"mouth_h_mm":2*float(c[:,1].max()),"x_span_mm":float(np.ptp(c[:,2])),"sampled_clearance_mm":float(gap),"construction_label":SCHEMA,"record_digest":rec.digest(),"size_policy":"report_only","width_admission_mm":WIDTH_MAX_MM}}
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
