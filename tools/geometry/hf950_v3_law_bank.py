"""Research-only HF950 staged feeder recipe compiler; emits native FREEFORM seeds.
No registry changes, no solver/mesher implementation. See V3_RESEARCH_BASIS.md.
The external coefficients are offline study variables, not new YAML schema keys.
"""
from pathlib import Path
import argparse,copy,json,math
import numpy as np
import yaml
from scipy.optimize import brentq
from scipy.interpolate import CubicHermiteSpline
from hornlab_search.design.generators._cd_backbone_v1 import _S
from hornlab_search.design.generators.crowe_hv_area_aspect_v1 import _area_mid_window
from hornlab_mesher.freeform import _resolve_active_station_blend,_station_radius

BASE=Path('examples/typologies/rcf_hf950_reconstruction_2026-12-01')
DOC=Path('docs/research/typologies/rcf_hf950_reconstruction_2026-12-01')
L=215.; TIP=117.; R0=18.; HEND=131.695; VEND=135.; VTIP=65.5
THETA0=math.radians(2.); M0=math.tan(THETA0)
PHI=np.linspace(0,np.pi/2,361)
STATIONS=[{'t':0.,'shape':'circle'}, {'t':.18,'shape':'rounded_rectangle','cornerRadiusMm':7.}, {'t':.48,'shape':'rounded_rectangle','cornerRadiusMm':7.},{'t':.65,'shape':'rounded_rectangle','cornerRadiusMm':10.},{'t':.84,'shape':'rounded_rectangle','cornerRadiusMm':19.},{'t':1.,'shape':'rounded_rectangle','cornerRadiusMm':26.}]

def integrated_S(t,d):
    x=np.clip(t/d,0,1)
    return d*(2.5*x**4-3*x**5+x**6)+np.maximum(t-d,0)

def h_law(z,crest_len=28.,bell_start=109.,body_deg=40.5,n=4):
    # C2 entry and bell ramp, shared backbone window; terminal power residual
    # closes exact mouth. Signed constriction deliberately not a rows_bb parent.
    z=np.asarray(z,float)
    e=_S(z/36.)
    h=R0+(13.3-R0)*e+M0*z*(1-e)
    b=np.tan(np.deg2rad(body_deg))
    d=L-bell_start
    t=np.maximum(z-bell_start,0)
    residual=HEND-13.3-b*integrated_S(d,crest_len)
    if residual<0: raise ValueError('negative secondary flare residual')
    return h+b*integrated_S(t,crest_len)+residual*(t/d)**n

def v_arc(z):
    # R=500 mm circular-arc hypothesis based on CAD exterior radii.
    # Exact source-independent fit to the inferred interior tip and mouth.
    dx=L-TIP; dy=VEND-VTIP; chord=math.hypot(dx,dy)
    q=math.sqrt(500.**2-chord**2/4)/chord
    cz=(L+TIP)/2-dy*q
    cv=(VEND+VTIP)/2+dx*q
    return cv-np.sqrt(500.**2-(np.asarray(z)-cz)**2)

def area(z,h,v):
    b=_resolve_active_station_blend(STATIONS,float(z/L))
    rho=(1-b.weight)*_station_radius(STATIONS[b.first_index],PHI,h,v)+b.weight*_station_radius(STATIONS[b.second_index],PHI,h,v)
    return float(2*np.trapezoid(rho*rho,PHI))

def compile_case(bias=0.,crest_len=28.,body_deg=40.5):
    h=lambda z:h_law(z,crest_len=crest_len,body_deg=body_deg)
    def loga_arc(z):return math.log(area(z,float(h(z)),float(v_arc(z))))
    eps=.02
    a0=np.pi*R0**2; a1=math.exp(loga_arc(TIP))
    m1=(loga_arc(TIP+eps)-loga_arc(TIP-eps))/(2*eps)
    loga=CubicHermiteSpline([0,TIP],np.log([a0,a1]),[2*M0/R0,m1])
    def target(z):return np.exp(loga(z)+bias*_area_mid_window(z/TIP))
    zz=np.linspace(0,TIP,471)
    if np.min(np.diff(target(zz)))<=0:raise ValueError('nonmonotone target area')
    def v(z):
        if z>=TIP:return float(v_arc(z))
        if z<=0:return R0
        a=target(z); hh=float(h(z))
        return brentq(lambda vv:area(z,hh,vv)-a,1.,150.,xtol=1e-9)
    # physical anchor coordinates. Exact source angles; interior angles from laws.
    zs=np.unique(np.r_[np.linspace(0,L,44),36.,109.,117.,109.+crest_len])
    def rows(f):
        out=[]
        for z in zs:
            dz=.01
            deriv=(float(f(min(L,z+dz)))-float(f(max(0,z-dz))))/(min(L,z+dz)-max(0,z-dz))
            out.append([float(z),float(f(z)),float(math.degrees(math.atan(deriv))) if z>0 else 2.])
        return out
    H=rows(h);V=rows(v)
    meta={'area_mid_bias':bias,'crest_ramp_length_mm':crest_len,'body_half_angle_deg':body_deg,'target_area_tip_mm2':a1,'target_log_area_slope_tip_per_mm':m1,'H_tip_mm':float(h(TIP)),'V_tip_mm':VTIP,'H_end_mm':float(h(L)),'V_end_mm':float(v_arc(L)),'H_mouth_angle_deg':H[-1][-1],'V_mouth_angle_deg':V[-1][-1],'profile_anchor_count':len(zs),'sampled_target_area':[ [float(z),float(target(z))] for z in np.linspace(0,TIP,118)]}
    return {'profileH':{'points':H},'profileV':{'points':V},'crossSections':STATIONS,'inflectionPolicy':'warn','wall_thickness_mm':2.5},meta

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    base=yaml.safe_load((BASE/'hf950_inferred_staged_v2_wall_baseline.yaml').read_text())
    cases=[('area0',0.,28.,40.5),('area_plus',.15,28.,40.5),('area_minus',-.15,28.,40.5),('crest_long',0.,38.,40.5)]
    result={}
    for tag,bias,crest,theta in cases:
        try:
            seed,meta=compile_case(bias,crest,theta)
        except ValueError as e:
            result[tag]={'refused':str(e)};print(tag,'refused',e);continue
        d=copy.deepcopy(base);d['name']='hf950_v3_'+tag;d['description']='Research law-compiled CD feeder/bell wall-only screen, not OEM geometry.'
        d['seed_params']=seed;d['bounds']={};d['search']['budget']=1
        # Native run does not require searched parameters, but one fixed physical
        # dimension keeps the DesignSpace contract explicit.
        d['bounds']['wall_thickness_mm']={'lo':2.5,'hi':2.5,'search':False}
        f=BASE/(d['name']+'.yaml')
        if a.write:f.write_text(yaml.safe_dump(d,sort_keys=False),encoding='utf-8')
        result[tag]=meta
        print(tag,{k:round(v,4) for k,v in meta.items() if isinstance(v,(int,float))},flush=True)
    if a.write:(DOC/'V3_LAW_BANK.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
if __name__=='__main__':main()
