"""HF950 V4 smooth meridians, offline native FREEFORM compiler.
V radius arc angle integrated after C2 source blend; no area-inverted V wall.
No OEM or live family claim. V3 retained. Source, aperture and fin-tip plane fixed.
"""
import copy,json,math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import CubicHermiteSpline
import yaml
from tools.geometry import hf950_v3_law_bank as old
from hornlab_search.design.generators._cd_backbone_v1 import _S
L=old.L; R0=old.R0; M0=old.M0
Z=np.linspace(0,L,2151)
def vertical(R,entrance):
    def integ(c):
        t=(Z-c)/R
        slope=M0+(t/np.sqrt(1-t*t)-M0)*_S(Z/entrance)
        return R0+np.r_[0.,cumulative_trapezoid(slope,Z)],slope
    c=brentq(lambda c:integ(c)[0][-1]-old.VEND,L-R+.001,-R*M0/np.sqrt(1+M0*M0))
    v,d=integ(c)
    return CubicHermiteSpline(Z,v,d),c
def horizontal(z,entry,crest=38.,start=109.,slot=13.3,body=40.5):
    z=np.asarray(z); e=_S(z/entry)
    h=R0+(slot-R0)*e+M0*z*(1-e)
    t=np.maximum(z-start,0);d=L-start;b=np.tan(np.deg2rad(body))
    residual=old.HEND-slot-b*old.integrated_S(d,crest)
    if residual<0:raise ValueError('negative residual')
    return h+b*old.integrated_S(t,crest)+residual*(t/d)**4
def compile_case(R,entrance,crest,start,slot):
    v,c=vertical(R,entrance)
    # choose shortest matching transition that preserves area, not an arbitrary local waist
    z=np.linspace(0,L,431)
    selected=None
    for entry in [36.,44.,52.,60.,68.,76.,84.]:
        h=lambda zz:horizontal(zz,entry,crest,start,slot)
        area=np.array([old.area(zz,float(h(zz)),float(v(zz))) for zz in z])
        if np.min(np.diff(area))>=0:
            selected=(entry,h,area);break
    if selected is None:raise ValueError('no monotone area feasible')
    entry,h,area=selected
    zs=np.unique(np.r_[np.linspace(0,L,25),entrance,entry,start,117.,start+crest])
    def rows(f,deriv=None):
        result=[]
        for zz in zs:
            a=max(0,zz-.01);b=min(L,zz+.01)
            m=float(deriv(zz)) if deriv is not None else (float(f(b))-float(f(a)))/(b-a)
            result.append([float(zz),float(f(zz)),float(np.rad2deg(np.arctan(m))) if zz else 2.])
        return result
    meta=dict(radius_mm=R,source_blend_mm=entrance,entry_constriction_mm=entry,crest_mm=crest,bell_start_mm=start,slot_mm=2*slot,arc_center_z_mm=c,tip_H_mm=2*float(h(117)),tip_V_mm=2*float(v(117)),min_analytic_area_step_mm2=float(np.diff(area).min()),min_V_slope_change=float(np.diff(v(Z,1)).min()),V_mouth_angle_deg=float(np.rad2deg(np.arctan(v(L,1)))))
    seed=dict(profileH=dict(points=rows(h)),profileV=dict(points=rows(v,lambda zz:v(zz,1))),crossSections=copy.deepcopy(old.STATIONS),inflectionPolicy='warn',wall_thickness_mm=2.5)
    return seed,meta
def main():
    base=yaml.safe_load((old.BASE/'hf950_v3_area_plus.yaml').read_text())
    # radius 500 CAD prior; 750 smoother comparator; earlier bell shortens feeder
    cases=[('arc500',500.,15.,38.,109.,13.3),('arc500_blend30',500.,30.,38.,109.,13.3),('arc750',750.,50.,38.,109.,13.3),('arc500_early',500.,15.,38.,98.,13.3)]
    result={}
    for tag,*args in cases:
        try:seed,meta=compile_case(*args)
        except ValueError as e:print(tag,'refused',e);result[tag]={'refused':str(e)};continue
        d=copy.deepcopy(base);d['name']='hf950_v4_'+tag;d['description']='Smooth V arc law, wall-only inference; '+tag;d['seed_params']=seed
        p=old.BASE/(d['name']+'.yaml')
        if p.exists():raise FileExistsError(p)
        p.write_text(yaml.safe_dump(d,sort_keys=False),encoding='utf-8')
        result[tag]=meta;print(tag,meta,flush=True)
    (old.DOC/'V4_LAW_BANK.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
