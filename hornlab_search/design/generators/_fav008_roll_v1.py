"""Experimental FAV008 independent roll/body law; see the 2026-11-29 geometry study."""
import math
import numpy as np
from scipy.integrate import cumulative_trapezoid
from . import _directional_sculpt_v2 as K,lame_shell,sculpted_rosse_family as P

def rounded_return(z, r, theta, k0, rho, end, requested_blend):
    """Preserve signed seam curvature and integrate smoothstep curvature analytically for tangent."""
    k1 = 1 / rho
    turn = end - theta
    if turn <= 0:
        raise ValueError("end angle must exceed the actual post-stretch roll-on angle")
    rate = (k0 + k1) / 2
    blend = min(requested_blend, 0.5 * turn / rate) if rate > 0 else requested_blend
    blend_turn = blend * rate
    total = blend + (turn - blend_turn) / k1
    s = np.linspace(0, total, 4001)
    theta_s = theta + np.where(s < blend,
                              k0 * s + (k1 - k0) * blend * K._G(s / blend),
                              blend_turn + k1 * (s - blend))
    if np.any(theta_s <= 0):
        raise ValueError("signed return reverses radial advance near the seam")
    return (z + cumulative_trapezoid(np.cos(theta_s), s, initial=0),
            r + cumulative_trapezoid(np.sin(theta_s), s, initial=0), blend)



def core(z,L,rj,theta,entry_frac,exit_frac):
    # integral of smooth wall-angle/slope ramps, zero curvature at source and return seam
    a=entry_frac*L;b=(1-exit_frac)*L;d=L-b
    m0=np.tan(np.deg2rad(2));m1=np.tan(theta)
    m=(rj-18-m0*a/2-m1*d/2)/(L-a/2-d/2)
    if m<=0:raise ValueError("negative body slope")
    return 18+m0*z+(m-m0)*a*K._G(z/a)+np.maximum(z-a,0)*(m-m0)+(m1-m)*d*K._G((z-b)/d)

def build(rhoH,rhoV,joinH,joinV,joinD,exponent,wrap=200,v_angle=52.,h_angle=60.,h_entry=.30,h_exit=.30,v_entry=.30,v_exit=.30):
    phi=np.linspace(0,np.pi/2,73)
    # broad smooth variation; diagonal depth is an independent geometric control.
    depth=P.sculpt.Planes(joinH,joinD,joinV).at(phi)
    rho=rhoH*np.cos(phi)**2+rhoV*np.sin(phi)**2
    target=((np.cos(phi)/250)**exponent+(np.sin(phi)/195)**exponent)**(-1/exponent)
    angle=np.radians(h_angle+(v_angle-h_angle)*np.sin(phi)**2)
    # Signed curvature transition from zero to an explicit circular radius.
    returns=[rounded_return(0.,0.,t,0.,rr,np.radians(wrap),16) for t,rr in zip(angle,rho)]
    joins=target-np.array([r.max() for z,r,_ in returns])
    dense=[];rows=[];records=[]
    for j,(p,L,rj,t,rr,(rz,rad,blend)) in enumerate(zip(phi,depth,joins,angle,rho,returns)):
        z=np.linspace(0,L,2401);r=core(z,L,rj,t,h_entry if h_entry==v_entry else h_entry*np.cos(p)**2+v_entry*np.sin(p)**2,h_exit if h_exit==v_exit else h_exit*np.cos(p)**2+v_exit*np.sin(p)**2)
        dense.append((z,r))
    for j,(p,L,rj,t,rr,(rz,rad,blend),(z,r)) in enumerate(zip(phi,depth,joins,angle,rho,returns,dense)):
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


