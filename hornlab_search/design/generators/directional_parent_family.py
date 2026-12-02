"""Unmodified directional-throat PARENT as a canonical-route family (matched-baseline control).

Same parent builder (``_directional_sculpt_v2.build_rows``), same explicit-return join, sheet
construction, outer offset, self-approach guard and envelope report as the parent-control/V5 adapters, with NO
deformation and no knobs. Its only purpose is to evaluate each parent (E6_replay, BLD L3, L4b, ...)
through the exact mesh/solve/brief identity of its parent-control/V5 campaign so improvements are measured
against the parent's own baseline (2026-11-30). Separate identity; never pooled with parent-control/V5 rows.
"""
from __future__ import annotations
import copy, hashlib, json
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import _directional_sculpt_v2 as parent
from .registry import GeneratorError

KIND="directional_parent_v1"
SCHEMA="directional-parent-family-v1"
KNOBS=()

class _Identity:
    def modify(self,z,r,phi):
        return np.asarray(r,dtype=float).copy()
    def descriptors(self):
        return {"deformation":"none"}

def is_family_spec(spec):
    return isinstance(spec,dict) and isinstance(spec.get("rows"),dict) and spec["rows"].get("type")==KIND

def implementation_digest():
    h=hashlib.sha256(SCHEMA.encode())
    for m in (__file__,parent.__file__):
        b=Path(m).read_bytes().replace(b"\r\n",b"\n");h.update(len(b).to_bytes(8,"big"));h.update(b)
    return h.hexdigest()

def _rows(spec):
    if not is_family_spec(spec) or spec.get("span","quarter")!="quarter":
        raise GeneratorError("parent-control requires quarter-symmetric parent-control recipe")
    r=spec["rows"]
    if set(r)-{"type","parent_spec","parent_id","schema","implementation_sha256"} or not isinstance(r.get("parent_spec"),dict):
        raise GeneratorError("invalid parent-control row recipe")
    return r

@lru_cache(maxsize=4)
def _parent(json_spec):
    spec=json.loads(json_spec)
    rows,phi,info,n=parent.build_rows(spec,float(spec["r0"]))
    # Cached arrays are read-only, all downstream mutable grids are separately allocated.
    for z,r in rows:
        z.setflags(write=False);r.setflags(write=False)
    phi.setflags(write=False)
    for item in info:
        for a in item["dense_forward"]:a.setflags(write=False)
    return rows,phi,info,n

def continuous_model(block,brief):
    rows=_rows(block);spec=rows["parent_spec"]
    r0=float(spec["r0"]); entry=spec.get("entry") or {}
    a0=float(entry["angle_deg"]); source_end=float(entry["length_mm"])
    drv=(brief or {}).get("driver") or {}
    if drv and (abs(float(drv.get("exit_radius_mm",r0))-r0)>1e-9 or abs(float(drv.get("exit_angle_deg",a0))-a0)>1e-9):
        raise GeneratorError("driver/parent mismatch")
    if (spec.get("return") or {}).get("native"):
        raise GeneratorError("parent-control currently requires explicit return join")
    prow,phi,info,n=_parent(json.dumps(spec,sort_keys=True,separators=(",",":")))
    if block.get("knobs"):raise GeneratorError("parent control takes no knobs")
    model=_Identity()
    return model,prow,phi,info,n

def build(block,brief):
    from . import grid, cd_backbone_family, cd_backbone_rows_family
    rows=_rows(block);spec=rows["parent_spec"]
    m,prow,phi,info,n=continuous_model(block,brief)
    wall=float(block.get("wall_thickness_mm",3.0));a0=float(spec["entry"]["angle_deg"])
    meta={"family":"grid","rows_type":SCHEMA,"source_auto_angle_deg":a0,"wall_thickness_mm":wall}
    # Make fresh arrays even if grid helpers change in the future.
    inner0,meta=grid._build_rows_grid([(z.copy(),r.copy()) for z,r in prow],phi.copy(),n,meta,resample=False)
    inner=inner0.copy();join=int(spec["n_core"])
    try:
        for i,p in enumerate(phi):
            z,r=info[i]["dense_forward"]
            rr=m.modify(z,r,p)
            if not np.isfinite(rr).all() or np.min(rr)<=0:
                raise ValueError("nonpositive forward radius")
            # D-1: no inward V-side relief; forbid reverse V flare.
            if p>=np.pi/4 and np.min(np.diff(rr))<-1e-8:
                raise ValueError("reverse V-side flare")
            row=inner[i,:join+1];r=np.hypot(row[:,0],row[:,1])
            nr=m.modify(row[:,2],r,p);changed=nr!=r
            row[changed,:2]*=(nr[changed]/r[changed])[:,None]
        if not np.array_equal(inner[:,0],inner0[:,0]) or not np.array_equal(inner[:,join:],inner0[:,join:]):
            raise ValueError("frozen source/return changed")
        outer=grid.grid_outer_points(inner,wall,check=False)
        gap=grid.check_self_approach(inner,outer,wall)
        if not np.isfinite(inner).all() or not np.isfinite(outer).all():raise ValueError("nonfinite sheet")
    except (ValueError,ArithmeticError) as exc:raise GeneratorError(str(exc)) from exc
    ext=cd_backbone_family._extents(inner,outer)
    violations=cd_backbone_rows_family._envelope(ext,brief,"report")
    meta.update(schema=SCHEMA,construction_label=SCHEMA,implementation_sha256=implementation_digest(),
                source_auto_angle_deg=a0,throat_radius_mm=float(spec["r0"]),mouth_w_mm=ext[0],mouth_h_mm=ext[1],
                x_span_mm=ext[2],L_mm=float(np.max(inner[...,2])),x_min_mm=float(np.min(inner[...,2])),
                x_max_mm=float(np.max(inner[...,2])),envelope_violations=violations,envelope_ok=not violations,
                min_self_approach_mm=float(gap),parent_control=m.descriptors(),notes=["Unmodified parent control."])
    return inner,outer,meta

def validate_grid_params(block):
    r=_rows(block)
    if r.get("schema")!=SCHEMA or r.get("implementation_sha256")!=implementation_digest():
        raise GeneratorError("parent-control saved recipe implementation/schema mismatch")
    k=block.get("knobs")
    if not isinstance(k,dict) or set(k)!=set(KNOBS) or any(isinstance(v,bool) or not isinstance(v,(float,int)) or not np.isfinite(v) for v in k.values()):
        raise GeneratorError("parent-control requires exact finite scalar knobs")

def resolve_grid(block,brief):
    validate_grid_params(block)
    a,b,m=build(block,brief)
    return {"inner_points":a,"outer_points":b,"meta":m}

def design_params(spec,knobs,brief):
    r=_rows(spec)
    block={k:copy.deepcopy(v) for k,v in spec.items() if k not in ("rows","knobs")}
    block["rows"]={**copy.deepcopy(r),"schema":SCHEMA,"implementation_sha256":implementation_digest()}
    block["knobs"]={k:float(v) for k,v in sorted(knobs.items())}
    resolve_grid(block,brief)
    return {"grid":block}

def validate_search_config(spec,seed,bounds,brief):
    if set(seed)!=set(KNOBS) or set(bounds)!=set(KNOBS):raise GeneratorError("parent-control seed/bounds require exact knob set")
    for k,b in bounds.items():
        if not b.lo<=float(seed[k])<=b.hi or (not b.search and not b.lo==b.hi==float(seed[k])):
            raise GeneratorError(f"invalid parent-control seed or fixed bound: {k}")
    build({**spec,"knobs":seed},brief)
