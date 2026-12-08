"""Read-only atlas of observed ranked results. Bins are not equivalence groups."""
import math
from collections import Counter
import hashlib
import re

import numpy as np
from . import contracts as C
from ..explorer import query as Q

AXES = {"width_mm": "Width", "height_mm": "Height", "depth_mm": "Depth"}
STEPS = (25, 50, 100, 200)
N = 24
PAGE_SIZE = 20


def _id(data):
    return hashlib.sha256(C.canon(data)).hexdigest()


def _cohort(snap, i):
    row = snap.obs[i]
    f = row.get("features") or {}
    conv = f.get("conv_key")
    grid, pos = snap.row_grid.get(i, (None, None))
    tier = row.get("tier")
    conventions = (snap.meta.get("conventions") or {}).get(conv, {}).get("conventions") or {}
    if (f.get("status") != "ok" or not grid or row.get("grid") != grid
            or tier not in ("screen", "verify") or not conv
            or conventions.get("source_motion") not in ("normal", "axial")
            or not conventions.get("distance_m")):
        return None
    return {"conv": conv, "grid": grid, "tier": tier,
            "distance_m": conventions["distance_m"], "source_motion": conventions["source_motion"]}


def _means(snap, i, support):
    grid, pos = snap.row_grid[i]
    g = snap.grids[grid]
    if grid not in support:
        raise AssertionError("support not initialized")
    sup = support[grid]
    if sup["status"] != "ok":
        return None
    m, w = sup["mask"], sup["w"]
    vals = []
    for plane in ("h", "v"):
        if "ml_"+plane not in g or "ml_"+plane+"_cens" not in g:
            return None
        a = g["ml_"+plane][pos,m]
        c = g["ml_"+plane+"_cens"][pos,m]
        if (not np.isfinite(a).all() or not np.isfinite(c).all()
                or (c > .5).any() or (a <= 0).any() or (a > 180).any()):
            return None
        vals.append(float(a @ w / w.sum()))
    return vals


def atlas(snap, params, *, members=False):
    p = dict(params or {})
    def one(name, default=None):
        v = p.pop(name, default)
        if isinstance(v, (tuple,list)):
            if len(v) != 1:
                raise C.DIError("bad_value", name+" must occur once")
            return v[0]
        return v

    mode = one("atlas_mode","physical")
    if mode not in ("physical","beamwidth"):
        raise C.DIError("bad_value","unknown atlas mode")
    x, y = one("atlas_x","width_mm"), one("atlas_y","height_mm")
    try:
        step = float(one("atlas_step",50))
    except (ValueError,TypeError):
        raise C.DIError("bad_value","invalid atlas step") from None
    cohort_id = one("atlas_cohort")
    if mode == "physical":
        if x not in AXES or y not in AXES or x == y or cohort_id:
            raise C.DIError("bad_value", "choose two different physical axes without an acoustic cohort")
        if step not in STEPS:
            raise C.DIError("bad_value","atlas step must be 25, 50, 100 or 200 mm")
        labels = AXES[x], AXES[y]
        unit, n = "mm", N
    else:
        # Acoustic mode fixes the axes; no width-basis ambiguity or mixed grids.
        x,y = "mean_main_lobe_h_deg","mean_main_lobe_v_deg"
        labels = "Mean H main-lobe width","Mean V main-lobe width"
        unit, step, n = "deg", 10, 18
        if cohort_id is not None and (not isinstance(cohort_id,str) or not re.fullmatch("[0-9a-f]{64}",cohort_id)):
            raise C.DIError("bad_value","invalid acoustic cohort ID")
    wanted = None
    page = 0
    token = None
    if members:
        token = one("atlas_id")
        cell = one("cell")
        if not isinstance(token,str) or not re.fullmatch("[0-9a-f]{64}",token):
            raise C.DIError("bad_value","atlas_id required")
        if not isinstance(cell,str) or not re.fullmatch(r"[0-9]{1,2},[0-9]{1,2}",cell):
            raise C.DIError("bad_value","cell must be x,y")
        wanted = tuple(map(int,cell.split(",")))
        if max(wanted)>=n:
            raise C.DIError("bad_value","cell outside atlas")
        page_raw = one("member_page","0")
        if not re.fullmatch("[0-9]{1,5}",str(page_raw)):
            raise C.DIError("bad_value","invalid member page")
        page=int(page_raw)
    if one("show","ranked") != "ranked":
        raise C.DIError("bad_value","atlas requires ranked observations")
    gen = one("gen")
    if gen != snap.generation:
        raise C.DIError("bad_value","atlas requires exact pinned generation")
    p["gen"] = gen
    p["page"],p["page_size"] = "0","1"
    cells = {}
    member_rows = []
    missing = outside = unmeasured = outside_cohort = 0
    cohorts = {}
    support = {}
    identity = None
    band = None
    def collect(q, ranked, sv):
        nonlocal missing,outside,unmeasured,outside_cohort,identity,band
        if mode == "beamwidth":
            if q["band_lo"] is None or q["band_hi"] is None:
                raise C.DIError("bad_value","beamwidth atlas requires an explicit frequency band")
            band = {"hz":[q["band_lo"],q["band_hi"]],"max_gap_oct":min(q["max_gap_oct"] or .5,.5),
                    "require_endpoints":q["require_endpoints"],"basis":"uncensored main-lobe total angle; log-frequency weighted observed span"}
        identity = _id({"schema":"di-atlas-selection-v2","generation":gen,
                        "snapshot":snap.meta.get("content_identity"),"query":q,
                        "mode":mode,"axes":[x,y],"step":step,"cohort":cohort_id,"band":band})
        if members and token != identity:
            raise C.DIError("bad_value","atlas selection changed; reload the atlas before viewing members")
        for rank,i in enumerate(ranked):
            i=int(i); row=snap.obs[i]
            if row.get("exclusion") is not None:
                unmeasured+=1; continue
            if mode=="beamwidth":
                c = _cohort(snap,i)
                if c is None:
                    missing+=1; continue
                cid = _id(c)
                g = c["grid"]
                if g not in support:
                    support[g] = Q.band_support(snap.grids[g]["freqs"],{**q,"max_gap_oct":band["max_gap_oct"]})
                if support[g]["status"]!="ok":
                    missing+=1; continue
                vals = _means(snap,i,support)
                if vals is None:
                    missing+=1; continue
                opt = cohorts.setdefault(cid,{"id":cid,**c,"count":0})
                opt["count"]+=1
                if cid!=cohort_id:
                    outside_cohort+=1; continue
                a,b = vals
            else:
                a,b = float(snap._cols[x][i]),float(snap._cols[y][i])
                if not (math.isfinite(a) and math.isfinite(b) and a>0 and b>0):
                    missing+=1; continue
            ix,iy=int(a//step),int(b//step)
            # Exact 180 degrees belongs to the last closed acoustic bin only.
            if mode=="beamwidth":
                ix,iy=min(ix,n-1),min(iy,n-1)
            if ix>=n or iy>=n:
                outside+=1; continue
            cell=cells.setdefault((ix,iy),{"x":ix,"y":iy,"count":0,"methods":Counter(),"leader":None})
            cell["count"]+=1
            cell["methods"][str(row.get("method") or "unknown")]+=1
            if cell["leader"] is None or (wanted==(ix,iy) and page*PAGE_SIZE < cell["count"] <= (page+1)*PAGE_SIZE):
                public=Q._row_public(row,{"rank":rank,"sort_value":float(sv[i]),"atlas_values":[a,b]})
                if cell["leader"] is None:
                    cell["leader"]=public
                if wanted==(ix,iy) and page*PAGE_SIZE < cell["count"] <= (page+1)*PAGE_SIZE:
                    member_rows.append(public)
    response=Q.run_query(snap,p,_rank_consumer=collect)
    if mode=="beamwidth" and cohort_id is not None and cohort_id not in cohorts:
        raise C.DIError("bad_value","acoustic cohort no longer has supported ranked observations; choose again")
    if members:
        if wanted not in cells:
            raise C.DIError("bad_value","cell is empty in this atlas")
        count=cells[wanted]["count"]
        return {"schema":"di-atlas-members-v1","atlas_id":identity,"generation":gen,"cell":list(wanted),
                "count":count,"page":page,"page_size":PAGE_SIZE,"has_more":(page+1)*PAGE_SIZE<count,
                "rows":member_rows}
    result=[]
    for cell in sorted(cells.values(),key=lambda c:(c["y"],c["x"])):
        cell["methods"]=dict(cell["methods"])
        result.append(cell)
    plotted=sum(c["count"] for c in result)
    assert plotted+missing+outside+unmeasured+outside_cohort==response["counts"]["ranked"]
    return {"schema":"di-observed-atlas-v1","generation":gen,
            "snapshot_content_identity":response["content_identity"],"query_hash":response["query_hash"],
            "atlas_id":identity,"mode":mode,"status":"choose_cohort" if mode=="beamwidth" and not cohort_id else "available",
            "cohorts":sorted(cohorts.values(),key=lambda c:(-c["count"],c["id"])),"cohort":cohort_id,"band":band,
            "ranking":response["ranking"],"axes":{"x":x,"y":y,"x_label":labels[0],"y_label":labels[1],
                "step_mm":int(step) if unit=="mm" else None,"step":int(step),"unit":unit,"n_bins":n,
                "range_mm":[0,n*step] if unit=="mm" else None,"range":[0,n*step]},
            "counts":{"ranked":response["counts"]["ranked"],"plotted":plotted,"missing_dimensions":missing,
                      "outside_display":outside,"unmeasured_excluded":unmeasured,"outside_cohort":outside_cohort,
                      "occupied_cells":len(result),"unobserved_cells":n*n-len(result)},
            "cells":result,"note":"Best ranked observed occurrence per cell under this query. Empty means no eligible ranked observation in this cell, not infeasible. No similarity grouping, prediction, or optimizer superiority."}
