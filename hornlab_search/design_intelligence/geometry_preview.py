"""Read-only changed-child preview. Direct geometry, not acoustic authority."""
from copy import deepcopy
from dataclasses import replace
import math

import numpy as np

from . import contracts as C, operators as O
from ..design import families
from ..design.space import DesignSpace
from ..design.generated import GENERATOR_ERROR_KEY
from ..geometry.record import RecordRefusal, record_for_design
from ..geometry.sensitivity import INACTIVE_MM, shared_descriptors


def _parent(snap, root, obs):
    host = O._host(snap, root, obs)
    if not host.get("ok"):
        raise C.DIError("unsupported_route", host.get("reason") or "source config unavailable")
    if not host["seed_gate"]:
        raise C.DIError("unsupported_route", "neutral replay does not reproduce the archived parent")
    if not host["record_ok"]:
        raise C.DIError("unsupported_route", host.get("record_reason") or "geometry record unavailable")
    # Linked dimensions cannot be treated as independent interventions.
    if getattr(host["cfg"].search, "links", None) or getattr(host["space"], "links", None):
        raise C.DIError("unsupported_route", "linked search dimensions require a separate intervention contract")
    return host


def _knobs(host):
    space, cfg = host["space"], host["cfg"]
    result = []
    for key in space.keys():
        value = O._fin(O._seed_value(space, key))
        b = space.bounds[key]
        if value is None or not b.lo <= value <= b.hi:
            continue
        meta = O.knob_meta(cfg, host["family"], key)
        lo = max(b.lo, meta["hard_lo"]) if meta["hard_lo"] is not None else b.lo
        hi = min(b.hi, meta["hard_hi"]) if meta["hard_hi"] is not None else b.hi
        if lo <= value <= hi:
            result.append({"id": "knob:" + key, "label": meta["label"] or key,
                           "unit": meta["unit"], "parent_value": value,
                           "dose_min": lo-value, "dose_max": hi-value})
    return result


def options(snap, root, obs):
    host = _parent(snap, root, obs)
    return {"parent": obs, "operators": _knobs(host),
            "note": "Searchable parameters, not ranked advice. Each dose must pass actual geometry validation."}


def _child(host, key, dose):
    cfg, space = host["cfg"], host["space"]
    seed = deepcopy(space.seed_knobs if hasattr(space, "seed_knobs") else space.seed.params)
    value = O._seed_value(space, key) + dose
    if hasattr(space, "seed_knobs"):
        seed[key] = value
    else:
        families.param_set(space.family, seed, key, value)
    child_cfg = replace(cfg, seed_params=seed)
    child_space = DesignSpace.from_config(child_cfg)
    child = child_space.seed
    if GENERATOR_ERROR_KEY in child.params:
        raise ValueError(child.params[GENERATOR_ERROR_KEY])
    families.validate(child)
    return child, child_cfg, value


def _measure(parent, child):
    if parent.inner.shape != child.inner.shape or parent.route != child.route:
        raise C.DIError("unsupported_route", "canonical record route or grid changed")
    d = np.linalg.norm(child.inner-parent.inner, axis=-1)
    if not np.isfinite(d).all():
        raise C.DIError("nonfinite", "record displacement is nonfinite")
    u = np.linspace(0, 1, parent.n_s)
    rms = lambda a: float(np.sqrt(np.mean(a*a)))
    p, c = shared_descriptors(parent), shared_descriptors(child)
    deltas = {k: float(c[k]-v) for k,v in p.items() if math.isfinite(v) and math.isfinite(c[k])}
    def mer(rec, i):
        wall = rec.inner[i]
        return np.column_stack((wall[:,2], np.hypot(wall[:,0],wall[:,1]))).tolist()
    return {"rms_wall_displacement_mm": rms(d), "max_displacement_mm": float(d.max()),
            "by_region_mm": {"throat_u0_0.1": rms(d[:,u<=.1]),
                             "mid_u0.1_0.7": rms(d[:,(u>.1)&(u<.7)]),
                             "mouth_u0.7_1": rms(d[:,u>=.7])},
            "throat_ring_moved_mm": float(d[:,0].max()),
            "descriptor_deltas": deltas,
            "meridians": {plane: {"parent":mer(parent,i),"child":mer(child,i)}
                          for plane,i in (("h",0),("v",-1))}}, float(d[:,u<.6].max())


def preview(snap, root, obs, operator_id, dose):
    if isinstance(dose, bool) or not isinstance(dose,(float,int)) or not math.isfinite(dose):
        raise C.DIError("bad_value", "dose must be finite")
    host = _parent(snap, root, obs)
    item = next((x for x in _knobs(host) if x["id"] == operator_id), None)
    if item is None:
        raise C.DIError("unknown_operator", "not an admitted searched scalar knob")
    if not item["dose_min"] <= dose <= item["dose_max"]:
        raise C.DIError("bad_value", "dose leaves original search box or documented hard limits")
    key = operator_id.removeprefix("knob:")
    try:
        neutral, neutral_cfg, _ = _child(host,key,0)
        if neutral.hash() != host["seed_hash"]:
            raise C.DIError("unsupported_route","neutral replay does not reproduce the parent")
        child, cfg, value = _child(host,key,dose)
        par_rec = record_for_design(neutral,neutral_cfg)
        child_rec = record_for_design(child,cfg)
        geometry, upstream = _measure(par_rec,child_rec)
    except C.DIError:
        raise
    except (ValueError, TypeError, RuntimeError, KeyError) as exc:
        raise C.DIError("unsupported_route", f"geometry refused: {type(exc).__name__}: {str(exc)[:250]}") from exc
    if dose != 0 and (child.hash()==neutral.hash() or geometry["rms_wall_displacement_mm"]<INACTIVE_MM):
        raise C.DIError("unsupported_route","inert_dose: no meaningful wall displacement")
    warnings = []
    if geometry["throat_ring_moved_mm"]>.01:
        warnings.append("source_boundary_changed")
    if O.role_for(host["family"],key) in ("termination_rollback","lip_radius","beak_projection") and upstream>.1:
        warnings.append("upstream_change_for_local_operator")
    return C.make_preview({"schema":"di-preview-v1","parent":obs,
        "operator":{"id":operator_id,"version":O.OPERATOR_VERSION},"dose":float(dose),
        "child":{"params_change":{key:value},"design_hash":child.hash(),
                 "neutral_check":{"zero_dose_hash":neutral.hash(),"equals_parent":True}},
        "validity":{"family_validate":"pass","hard_limits":"pass","inside_source_box":"pass",
                    "record":"ok","size_policy":"deferred_to_DI5"},
        "geometry":geometry,"warnings":warnings,
        # 06 section 1.4: any warning forces preview-only. The mesh is checked at save time.
        "route":{"mode":"changed_child_preview_only","supported":True,
                 "gap":"Preview only: the warnings above rule out a runnable experiment."} if warnings else
                {"mode":"changed_child_run","supported":True,
                 "gap":"Saving an experiment also needs a CPU mesh dry-run of every arm."},
        "not_claimed":["mesh parity","acoustic effect","manufacturability","product fit"]})
