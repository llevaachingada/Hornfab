"""FAV008 geometry-only redesign: integrated slope law, broad directional waist, true G2 return.
Not a replica or production generator. Reuses the existing signed-curvature return and shell.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.interpolate import BPoly
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tools.geometry.directional_sculpt_continuous_return import rounded_return
from hornlab_search.design.generators import _directional_sculpt_v2 as K,lame_shell,sculpted_rosse_family as P

def core(z,L,rj,theta):
    # integral of smooth wall-angle/slope ramps, zero curvature at source and return seam
    a=0.30*L;b=0.70*L;d=L-b
    m0=np.tan(np.deg2rad(2));m1=np.tan(theta)
    m=(rj-18-m0*a/2-m1*d/2)/(L-a/2-d/2)
    if m<=0:raise ValueError("negative body slope")
    return 18+m0*z+(m-m0)*a*K._G(z/a)+np.maximum(z-a,0)*(m-m0)+(m1-m)*d*K._G((z-b)/d)

def build(rhoH,rhoV,joinH,joinV,joinD,exponent,waist=None,relief=0,wrap=200,angular_power=2):
    phi=np.linspace(0,np.pi/2,73)
    # broad smooth variation; diagonal depth is an independent geometric control.
    depth=P.sculpt.Planes(joinH,joinD,joinV).at(phi)
    rho=rhoH*np.cos(phi)**2+rhoV*np.sin(phi)**2
    target=((np.cos(phi)/250)**exponent+(np.sin(phi)/195)**exponent)**(-1/exponent)
    angle=np.radians(60-8*np.sin(phi)**2)
    # Signed curvature transition from zero to an explicit circular radius.
    returns=[rounded_return(0.,0.,t,0.,rr,np.radians(wrap),16) for t,rr in zip(angle,rho)]
    joins=target-np.array([r.max() for z,r,_ in returns])
    dense=[];rows=[];records=[]
    for j,(p,L,rj,t,rr,(rz,rad,blend)) in enumerate(zip(phi,depth,joins,angle,rho,returns)):
        z=np.linspace(0,L,2401);r=core(z,L,rj,t)
        dense.append((z,r))
    if waist:
        z,r=dense[0];from scipy.interpolate import CubicSpline
        h=CubicSpline(z,r)
        start=10.;wz,wr,recover,delay=waist
        mid=(wz+recover)/2
        # H axis alone is fully redesigned; smooth broad azimuth blend, not a sector notch.
        # Match value and derivatives at both ends. At waist enforce tangent=0.
        v=lambda x:[float(h(x,nu=k)) for k in range(3)]
        knots=[start,wz,mid,recover]
        vals=[[0,0,0],[wr-h(wz),-h(wz,1),.003-h(wz,2)],[-delay,0,0],[0,0,0]]
        delta=BPoly.from_derivatives(knots,vals)
    for j,(p,L,rj,t,rr,(rz,rad,blend),(z,r)) in enumerate(zip(phi,depth,joins,angle,rho,returns,dense)):
        if waist:
            active=(z>start)&(z<recover);r=r.copy();r[active]+=np.cos(p)**angular_power*delta(z[active])
        if relief:
            # broad, optional outward V opening; no near-throat channel plateau.
            r=r+relief*np.sin(p)**6*K._S((z-12)/45)*(1-K._S((z-70)/80))
        if np.min(r)<=0:raise ValueError("nonpositive radius")
        ar=K._arc(z,r);ret=K._arc(rz,rad)
        stations=np.linspace(0,1,145)**1.35
        u=np.linspace(0,1,65)[1:]
        zz=np.r_[np.interp(stations*ar[-1],ar,z),L+np.interp(u*ret[-1],ret,rz)]
        rad2=np.r_[np.interp(stations*ar[-1],ar,r),rj+np.interp(u*ret[-1],ret,rad)]
        rows.append(np.c_[rad2*np.cos(p),rad2*np.sin(p),zz])
        idx=int(np.argmin(r));records.append(dict(phi_deg=float(np.degrees(p)),radius_mm=float(rr),join_z_mm=float(L),join_r_mm=float(rj),return_depth_mm=float(rz.max()-rz[-1]),return_arc_mm=float(ret[-1]),min_r_mm=float(r[idx]),min_r_z_mm=float(z[idx])))
    inner=np.array(rows);inner[0,:,1]=0;inner[-1,:,0]=0
    outer,_=lame_shell.offset_quarter_surface(inner,3.)
    clearance=P._check_surface(inner,outer)
    coords=np.concatenate((inner.reshape(-1,3),outer.reshape(-1,3)))
    return inner,outer,dict(bbox_mm=[2*float(coords[:,0].max()),2*float(coords[:,1].max()),float(np.ptp(coords[:,2]))],clearance_mm=float(clearance),H=records[0],D=records[len(records)//2],V=records[-1])

def main():
    out=ROOT/'scratch/fav008_rebuild_v1';out.mkdir(exist_ok=True)
    cases=[
      ('R42_dished',42,42,167,224,222,5,None,0,200),
      ('R55_dished',55,42,157,219,214,5,None,0,210),
      ('R50_balanced',50,42,185,223,230,4.5,None,0,200),
      ('R50_long_waist',50,42,185,223,230,4.5,(43,15,155,20),0,200),
      ('R50_deep_waist',50,42,185,223,230,4.5,(43,12,165,23),0,200),
      ('R55_long_waist',55,42,172,219,224,5,(43,15,150,20),0,210),
      ('R50_waist_relief',50,42,185,223,230,4.5,(43,15,155,20),5,200),
    ]
    records=[]
    for name,*args in cases:
        try:
            i,o,m=build(*args);np.savez_compressed(out/(name+'.npz'),inner=i,outer=o)
            row=dict(name=name,status='sampled_valid',**m)
        except Exception as e:row=dict(name=name,status='refused',reason=str(e))
        records.append(row);print(json.dumps(row),flush=True)
    (out/'report.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':main()
