"""HF950 V5 mechanism bank. Reuse V4 law and native FREEFORM; no registry changes."""
import copy,json
import numpy as np
import yaml
from tools.geometry import hf950_v4_smooth_arc_bank as v4
from hornlab_search.design.generators._cd_backbone_v1 import _S
old=v4.old
L=v4.L; M0=v4.M0; R0=v4.R0
def make(entry=36., exponent=4., bulge=0.):
    v,c=v4.vertical(500.,30.)
    def h(z):
        z=np.asarray(z); e=_S(z/entry)
        base=R0+(13.3-R0)*e+M0*z*(1-e)
        t=np.maximum(z-109.,0.); d=L-109.; b=np.tan(np.deg2rad(40.5))
        res=old.HEND-13.3-b*old.integrated_S(d,38.)
        w=np.clip((z-36.)/(109.-36.),0.,1.)
        return base+b*old.integrated_S(t,38.)+res*(t/d)**exponent+bulge*64*w**3*(1-w)**3
    z=np.linspace(0,L,431)
    area=np.array([old.area(zz,float(h(zz)),float(v(zz))) for zz in z])
    if np.min(np.diff(area))<0:raise ValueError('sampled area decreases')
    zs=np.unique(np.r_[np.linspace(0,L,25),30.,36.,entry,109.,117.,147.])
    def rows(f,deriv=None):
        result=[]
        for zz in zs:
            a=max(0,zz-.01);b=min(L,zz+.01)
            m=float(deriv(zz)) if deriv else (float(f(b))-float(f(a)))/(b-a)
            result.append([float(zz),float(f(zz)),float(np.rad2deg(np.arctan(m))) if zz else 2.])
        return result
    meta=dict(entry_mm=entry,secondary_exponent=exponent,feeder_bulge_mm=bulge,tip_H_mm=2*float(h(117)),tip_V_mm=2*float(v(117)),min_area_step=float(np.diff(area).min()))
    return dict(profileH=dict(points=rows(h)),profileV=dict(points=rows(v,lambda z:v(z,1))),crossSections=copy.deepcopy(old.STATIONS),inflectionPolicy='warn',wall_thickness_mm=2.5),meta
def main():
    base=yaml.safe_load((old.BASE/'hf950_v4_arc500_blend30.yaml').read_text())
    bank={}
    for tag,args in [('flare25',dict(exponent=2.5)),('flare6',dict(exponent=6.)),('entry64',dict(entry=64.)),('feeder_bulge',dict(bulge=1.5))]:
        try:s,m=make(**args)
        except ValueError as e:bank[tag]={'refused':str(e)};print(tag,e);continue
        d=copy.deepcopy(base);d['name']='hf950_v5_'+tag;d['description']='V5 independent mechanism screen, wall-only; '+tag;d['seed_params']=s
        p=old.BASE/(d['name']+'.yaml')
        if p.exists():raise FileExistsError(p)
        p.write_text(yaml.safe_dump(d,sort_keys=False),encoding='utf-8')
        bank[tag]=m;print(tag,m,flush=True)
    (old.DOC/'V5_LAW_BANK.json').write_text(json.dumps(bank,indent=2))
if __name__=='__main__':main()
