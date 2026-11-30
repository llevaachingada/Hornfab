"""FAV-008 experimental directional throat on a resolved sculpted R-OSSE parent.

Uses the existing H-waist/extension law; does not alter either parent or RX
family. Native return, source and diagonal remain fixed. No published replica.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from . import sculpted_rosse_family as parent
from . import _directional_throat_v1 as throat
from . import lame_shell
from .registry import GeneratorError

KIND = "sculpted_rosse_throat_v1"
SCHEMA = "sculpted-rosse-throat-v1"
KNOBS = {"g_dst_h_radius_mm": ("h_waist", "radius_mm"),
         "g_dst_h_curv_per_mm": ("h_waist", "curvature_per_mm"),
         "g_dst_ext_amp_mm": ("h_extension", "amp_mm")}

def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND

def implementation_digest():
    h = sha256(KIND.encode())
    h.update(parent.implementation_digest().encode())
    for m in (__file__, throat.__file__, throat.K.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big")); h.update(b)
    return h.hexdigest()

def _terms(rows, knobs):
    terms = {k: None for k in throat.KINDS}
    if set(rows["terms"]) - {"h_waist", "h_extension"}:
        raise GeneratorError("only H waist and extension admitted in v1")
    terms.update(deepcopy(rows["terms"]))
    for k, v in knobs.items():
        if k not in KNOBS or not np.isfinite(v):
            raise GeneratorError("unknown or nonfinite throat knob")
        t, key = KNOBS[k]
        if terms[t] is None:
            raise GeneratorError("inactive throat knob")
        terms[t][key] = float(v)
    if terms["h_extension"] and not terms["h_waist"]:
        raise GeneratorError("extension requires H waist")
    return terms

def resolve_grid(block, brief):
    validate_grid_params(block)
    rows = block["rows"]
    original = parent.resolve_grid(rows["parent_spec"], brief)
    terms = _terms(rows, block["knobs"])
    if not any(terms.values()):
        return original
    inner0 = original["inner_points"]
    inner = inner0.copy()
    phi = np.linspace(0, np.pi/2, len(inner))
    peaks = np.argmax(inner0[..., 2], axis=1)
    info = []
    for i, peak in enumerate(peaks):
        row = inner0[i, :peak+1]
        z, r = row[:, 2], np.linalg.norm(row[:, :2], axis=1)
        if np.any(np.diff(z) <= 0):
            raise GeneratorError("nonmonotone parent forward branch")
        zz = np.linspace(z[0], z[-1], 1501)
        info.append({"dense_forward": (zz, CubicSpline(z, r)(zz))})
    hp, ext = terms["h_waist"], terms["h_extension"]
    a,b,c = hp["knots_mm"]
    if not (8 <= a < b < c and 0 < hp["radius_mm"] <= 18 and hp["curvature_per_mm"] > 0 and hp["end_offset_mm"] == 0):
        raise GeneratorError("invalid H waist or non-C2 endpoint")
    end = c
    if ext:
        if not (a <= ext["on_mm"] < ext["peak_mm"] < ext["end_mm"] and ext["amp_mm"] >= 0):
            raise GeneratorError("invalid H extension")
        end = max(end, ext["end_mm"])
    if any(end >= inner0[i, peak-2, 2] for i,peak in enumerate(peaks)):
        raise GeneratorError("overlay reaches protected apex")
    try:
        _,_,_,_,modify = throat.axes_and_modifier(info, terms)
        forward = []
        for i,(p,peak) in enumerate(zip(phi,peaks)):
            z,r = info[i]["dense_forward"]
            rr = r + modify(z,r,p)
            if not np.isfinite(rr).all() or np.min(rr) <= 0:
                raise ValueError("nonpositive dense forward radius")
            forward.append((z,rr))
            row = inner[i,:peak+1]
            rho = np.linalg.norm(row[:,:2],axis=1)
            delta = modify(row[:,2],rho,p)
            mask = delta != 0
            row[mask,:2] *= (1+delta[mask]/rho[mask])[:,None]
        outer,_ = lame_shell.offset_quarter_surface(inner, 3.0)
        clearance = parent._check_surface(inner,outer)
    except (ValueError, ArithmeticError) as e:
        raise GeneratorError(str(e)) from e
    if not np.array_equal(inner[:,0], inner0[:,0]) or not np.array_equal(inner[len(phi)//2:],inner0[len(phi)//2:]):
        raise GeneratorError("source or protected diagonal/V half changed")
    for i,peak in enumerate(peaks):
        if not np.array_equal(inner[i,peak-1:],inner0[i,peak-1:]) or not np.array_equal(outer[i,peak-1:],original["outer_points"][i,peak-1:]):
            raise GeneratorError("protected return changed")
    if not np.array_equal(outer[:,0], original["outer_points"][:,0]):
        raise GeneratorError("outer source changed")
    combined = np.concatenate((inner.reshape(-1,3),outer.reshape(-1,3)))
    meta = dict(original["meta"], construction_label=SCHEMA,
                mouth_w_mm=2*float(combined[:,0].max()), mouth_h_mm=2*float(combined[:,1].max()),
                x_span_mm=float(np.ptp(combined[:,2])), sampled_clearance_mm=clearance,
                directional_throat=terms, neck=throat.neck_descriptors(forward,18.0))
    return {"inner_points": inner, "outer_points": outer, "meta": meta}

def validate_grid_params(block):
    if not is_family_spec(block) or set(block)-{"rows","knobs","span","wall_thickness_mm","n_phi","n_s","size_policy"}:
        raise GeneratorError("invalid sculpted throat recipe")
    rows=block["rows"]
    if set(rows)!={"type","parent_spec","terms","schema","implementation_sha256"} or rows["schema"]!=SCHEMA or rows["implementation_sha256"]!=implementation_digest():
        raise GeneratorError("sculpted throat recipe digest mismatch")
    if (block.get("span"),block.get("wall_thickness_mm"),block.get("n_phi"),block.get("n_s"),block.get("size_policy")) != ("quarter",3.0,49,96,"report_only"):
        raise GeneratorError("sculpted throat requires parent grid")
    _terms(rows,block["knobs"])

def design_params(spec, knobs, brief):
    if set(spec)-{"name","seed_policy","rows","span","wall_thickness_mm","n_phi","n_s","size_policy"}:
        raise GeneratorError("unexpected generator fields")
    block={k:deepcopy(spec[k]) for k in ("rows","span","wall_thickness_mm","n_phi","n_s","size_policy")}
    block["rows"].update(schema=SCHEMA,implementation_sha256=implementation_digest())
    block["knobs"]=dict(knobs)
    resolve_grid(block,brief)
    return {"grid":block}

def validate_search_config(spec,seed,bounds,brief):
    if set(seed)!=set(bounds):
        raise GeneratorError("bounds and seed differ")
    for k,b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi or (not b.search and not b.lo==b.hi==seed[k]):
            raise GeneratorError("invalid throat bound")
    design_params(spec,seed,brief)
