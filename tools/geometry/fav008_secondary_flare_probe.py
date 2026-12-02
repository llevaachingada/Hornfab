"""CPU-only FAV008 geometry experiment; no registered recipe or BEM admission.

A C2 radial displacement in normalized forward arc. A negative mid/late bump
increases radial slope on its recovery flank; a positive bump bows the wall.
This is a fixed-endpoint secondary-flare proxy, NOT a true constant-radius
return or a claim of CD improvement. Grounding: Keele 1975 and the repo's
RETURNED_LIP_CD_BACKBONE_RESEARCH_2026-11-25 dossier.
"""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.design.generators import sculpted_rosse_family as P, lame_shell
from hornlab_search.design.generators._directional_throat_v1 import bump

def prototype(inner0,outer0,amplitude_mm,on,peak,end):
    if not (0.15 <= on < peak < end <= .94):
        raise ValueError("ordered internal arc window required")
    inner=inner0.copy()
    angles=np.linspace(0,np.pi/2,len(inner))
    peaks=np.argmax(inner0[...,2],axis=1)
    records=[]
    for i,(phi,j) in enumerate(zip(angles,peaks)):
        row=inner[i,:j+1]
        rho=np.linalg.norm(row[:,:2],axis=1)
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(row,axis=0),axis=1))]
        u=arc/arc[-1]
        delta=amplitude_mm*(1-np.sin(phi)**2)*bump(u,on,peak,end)
        if i==len(angles)-1: delta[:]=0
        active=delta!=0
        if np.any(active[:3]) or np.any(active[-2:]):
            raise ValueError("displacement touches protected shell derivative stencil")
        if np.any(rho+delta<=0):
            raise ValueError("nonpositive radius")
        row[active,:2]*=(1+delta[active]/rho[active])[:,None]
        dr=np.diff(rho+delta)-np.diff(rho)
        recovery=(u[:-1]>=peak)&(u[1:]<=end)
        records.append({"row":i,"max_delta_mm":float(np.max(np.abs(delta))),
                        "mean_recovery_radial_increment_mm":float(np.mean(dr[recovery])) if np.any(recovery) else None})
    if amplitude_mm==0:
        outer=outer0.copy()
    else:
        outer,_=lame_shell.offset_quarter_surface(inner,3.0)
    clearance=P._check_surface(inner,outer)
    for i,j in enumerate(peaks):
        for a,b in ((inner,inner0),(outer,outer0)):
            if not np.array_equal(a[i,0],b[i,0]) or not np.array_equal(a[i,j:],b[i,j:]):
                raise ValueError("source/return changed")
    np.testing.assert_array_equal(inner[-1],inner0[-1])
    xyz=np.concatenate((inner.reshape(-1,3),outer.reshape(-1,3)))
    return inner,outer,dict(clearance_mm=float(clearance),bbox_mm=[2*float(xyz[:,0].max()),2*float(xyz[:,1].max()),float(np.ptp(xyz[:,2]))],H=records[0],V=records[-1])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--config",required=True)
    ap.add_argument("--out",required=True)
    a=ap.parse_args()
    c=load_config(a.config)
    p=P.resolve_grid(DesignSpace.from_config(c).seed.params["grid"],c.brief)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    results=[]
    for name,amp,on,pk,end in [("neutral",0,.40,.65,.91),("flare5",-5,.40,.65,.91),("flare10",-10,.40,.65,.91),("flare15",-15,.40,.65,.91),("bow5",5,.23,.48,.85),("bow10",10,.23,.48,.85),("bow20",20,.23,.48,.85)]:
        try:
            x,y,m=prototype(p["inner_points"],p["outer_points"],amp,on,pk,end)
            if name=="neutral":
                np.testing.assert_array_equal(x,p["inner_points"])
                np.testing.assert_array_equal(y,p["outer_points"])
            np.savez_compressed(out/(name+".npz"),inner_points=x,outer_points=y)
            row=dict(name=name,amplitude_mm=amp,window=[on,pk,end],status="sampled_geometry_ok",**m)
        except (ValueError,AssertionError) as e:
            row=dict(name=name,status="refused",reason=str(e))
        print(json.dumps(row),flush=True);results.append(row)
    (out/"report.json").write_text(json.dumps(results,indent=2))
if __name__=="__main__":
    main()
