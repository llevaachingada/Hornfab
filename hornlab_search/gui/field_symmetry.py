"""Exact cache reuse for even-pressure quarter-symmetry observation planes.

The observation plane is parametrized as l*u(a)+d*n(a)+z*ez.
A diagonal reflection maps it into the first quadrant. Central inversion
can then make the signed normal offset positive by reversing lateral rows.
No pressure interpolation or approximate angle substitution is used.
"""
from __future__ import annotations
import math


def canonical_plane(angle, offset_mm, symmetry):
    angle=float(angle)
    offset=float(offset_mm)
    if not math.isfinite(angle) or not 0 <= angle <= 360 or not math.isfinite(offset):
        raise ValueError("Invalid angle or offset")
    a=round(angle % 360,3) % 360
    if symmetry != "yz+xz":
        return a,offset,False
    if a <= 90:
        c,sign=a,1
    elif a <= 180:
        c,sign=180-a,-1
    elif a <= 270:
        c,sign=a-180,1
    else:
        c,sign=360-a,-1
    return float(c),abs(offset),sign*offset<0


def restore_plane(result, angle, offset_mm, reverse):
    """Restore the requested plane coordinates, retaining exact complex values."""
    out=dict(result)
    if reverse:
        n=len(result["z"])
        m=len(result["lateral"])
        for key in ("re","im","valid"):
            x=result[key]
            if len(x)!=n*m:
                raise ValueError("Invalid field grid")
            out[key]=[v for j in range(m-1,-1,-1) for v in x[j*n:(j+1)*n]]
        out["lateral"]=[-v for v in reversed(result["lateral"])]
        out["section"]=[[[p[0],-p[1]] for p in seg] for seg in result["section"]]
    a=round(float(angle)%360,3)%360
    d=float(offset_mm)/1000
    out["angle"]=a
    out["offset"]=d
    if reverse or a!=result["angle"] or d!=result["offset"]:
        out["source"]=result["source"]+" / symmetry"
        out["symmetry_reuse"]=True
    return out


def nested_grid(viewer, angle, frequency, preset, n, offset):
    """Reuse only coincident observation points from a verified finer cache."""
    import json
    import time
    import numpy as np
    from acoustic_field_3d import digest

    start=time.perf_counter()
    if (n is None or not 21<=n<=151 or frequency not in viewer.freqs
            or preset not in viewer.presets or not 0<abs(offset)<=200):
        return None
    spec=viewer.presets[preset]
    def key(m):
        return digest(dict(angle=angle,freq=frequency,n=m,offset=offset/1000,
                           clearance=viewer.clearance,zlim=spec["zlim"],side=spec["side"]))
    # Prefer an existing exact-size result, otherwise check nested finer grids.
    target=key(n)
    if target in viewer.cache or (viewer.cache_dir/(target+".json")).is_file():
        return None
    for m in sorted({41,61,101,121,151}):
        if m<=n or (m-1)%(n-1):
            continue
        source=key(m)
        try:
            q=viewer.cache.get(source)
            if q is None:
                q=json.loads((viewer.cache_dir/(source+".json")).read_text(encoding="utf-8"))
            if q["key"]!=source or q["frequency"]!=frequency or q["angle"]!=angle or q["offset"]!=offset/1000:
                continue
            stride=(m-1)//(n-1)
            z=np.asarray(q["z"])[::stride]
            lateral=np.asarray(q["lateral"])[::stride]
            if (z.size!=n or lateral.size!=n
                or not np.allclose(z,np.linspace(*spec["zlim"],n),rtol=0,atol=1e-12)
                or not np.allclose(lateral,np.linspace(-spec["side"],spec["side"],n),rtol=0,atol=1e-12)):
                continue
            r=dict(q,z=z.tolist(),lateral=lateral.tolist(),key=target,
                   derived_from_key=source,derived_from_samples=m,source="nested-grid cache")
            for k in ("re","im","valid"):
                values=np.asarray(q[k]).reshape(m,m)[::stride,::stride]
                if not np.isfinite(values).all():
                    raise ValueError("nonfinite cache")
                r[k]=values.ravel().tolist()
            r["elapsed_s"]=time.perf_counter()-start
            return r
        except (OSError,ValueError,TypeError,KeyError,IndexError):
            continue
    return None


def evaluate(viewer, angle, frequency, preset, samples, offset_mm):
    offset=viewer.offset*1000 if offset_mm is None else float(offset_mm)
    a,d,reverse=canonical_plane(angle,offset,viewer.t.get("symmetry_plane"))
    n=viewer.args.samples if samples is None else samples
    result=nested_grid(viewer,a,frequency,preset,n,d)
    if result is None:
        result=viewer.field(a,frequency,preset,n,d)
    return restore_plane(result,angle,offset,reverse)
