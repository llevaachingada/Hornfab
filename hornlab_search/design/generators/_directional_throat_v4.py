"""Experimental finite-arc directional throat; independent of mesh resolution.

Original hypothesis, not a Bezzola/ATH reproduction. A true circular crest
at the waist joins a C2 quintic shoulder. A C2 axial window transports the
waist section displacement to the parent. Source and return remain frozen.
See docs/research/typologies/rx_freestanding_2026-11-28/10_FINITE_ARC_V4_2026-11-30.md.
"""
from __future__ import annotations
import math
import numpy as np
from scipy.interpolate import CubicSpline

KEYS = ("g_dt4_waist_radius_mm", "g_dt4_crest_radius_mm",
        "g_dt4_shoulder_deg", "g_dt4_waist_z_mm",
        "g_dt4_onset_fraction", "g_dt4_hold_fraction",
        "g_dt4_recovery_fraction", "g_dt4_diagonal_mm", "g_dt4_v_relief_mm")

def smooth(t):
    t=np.clip(t,0.,1.)
    return t**3*(10.-15.*t+6.*t*t)

def quintic(t, h, y0, d0, dd0, y1, d1, dd1):
    """Quintic Hermite interpolation matching position and two derivatives."""
    p0=y0; p1=y0+h*d0/5.; p2=y0+2*h*d0/5.+h*h*dd0/20.
    p5=y1; p4=y1-h*d1/5.; p3=y1-2*h*d1/5.+h*h*dd1/20.
    u=1.-t
    return p0*u**5+5*p1*u**4*t+10*p2*u**3*t*t+10*p3*u*u*t**3+5*p4*u*t**4+p5*t**5

def circle(phi,a,R):
    """Near intersection with circle centered at (a+R,0), including derivatives."""
    c=a+R; p=np.asarray(phi,dtype=float)
    q=R*R-c*c*np.sin(p)**2
    if np.any(q<=0): raise ValueError("crest arc outside its visible polar domain")
    # rationalized expression avoids cancellation for large R
    r=(c*c-R*R)/(c*np.cos(p)+np.sqrt(q))
    den=r-c*np.cos(p)
    d=-c*r*np.sin(p)/den
    dd=-(d*d+2*c*np.sin(p)*d+c*np.cos(p)*r)/den
    return r,d,dd

class FiniteArc:
    """Continuous section displacement; no dependence on output grid or BEM mesh."""
    def __init__(self, parent_phi, info, knobs, source_end):
        if set(knobs)!=set(KEYS): raise ValueError("exact V4 scalar knob set required")
        k={key:float(knobs[key]) for key in KEYS}
        if not all(np.isfinite(list(k.values()))): raise ValueError("nonfinite knobs")
        self.a,self.R,self.shoulder,self.waist,on,hold,recovery,self.diag,self.v=[k[key] for key in KEYS]
        self.shoulder=math.radians(self.shoulder)
        depth=min(float(row["dense_forward"][0][-1]) for row in info)
        if not (0<self.a and 3.175<=self.R<=12 and 0<=self.v<=5 and abs(self.diag)<=5):
            raise ValueError("invalid physical radius or relief")
        if not (source_end<self.waist<depth and 0<on<1 and 0<=hold<1 and 0<recovery<1):
            raise ValueError("invalid axial fractions")
        self.start=source_end+on*(self.waist-source_end)
        self.hold_end=self.waist+hold*(depth-self.waist)
        self.end=self.hold_end+recovery*(depth-self.hold_end)
        self.parent=CubicSpline(parent_phi, [np.interp(self.waist,*r["dense_forward"]) for r in info],bc_type="clamped")
        # Fixed arc subtends 35 degrees in circle coordinates, not polar angle.
        beta=math.radians(35.)
        self.arc_phi=math.atan2(self.R*math.sin(beta),self.a+self.R*(1-math.cos(beta)))
        if not (self.arc_phi+math.radians(3)<self.shoulder<math.radians(44)):
            raise ValueError("insufficient shoulder span for finite crest arc")
        self.arc_end=circle(self.arc_phi,self.a,self.R)
        self.shoulder_end=tuple(float(self.parent(self.shoulder,nu=i)) for i in range(3))
        # Validate shape rather than hiding nonmonotone shoulder overshoot.
        p=np.linspace(0,self.shoulder,241)
        r=self.target(p)
        if np.min(r)<=0 or np.any(np.diff(r)<-1e-7):
            raise ValueError("rounded H section has a reverse shoulder or nonpositive radius")
    def target(self,phi):
        p=np.asarray(phi,dtype=float)
        pc=np.minimum(p,self.arc_phi)
        arc=circle(pc,self.a,self.R)[0]
        h=self.shoulder-self.arc_phi
        blend=quintic(np.clip((p-self.arc_phi)/h,0,1),h,*self.arc_end,*self.shoulder_end)
        return np.where(p<=self.arc_phi,arc,np.where(p<self.shoulder,blend,self.parent(p)))
    def delta(self,phi):
        p=np.asarray(phi,dtype=float)
        # Independent C2 angular regions; diagonal term zero at both axes,
        # vertical term zero at and below diagonal, both outward V-axis.
        diag=np.sin(2*p)**4
        v=smooth((p-math.pi/4)/(math.pi/4))
        # Keep the true circular crest intact; smoothly activate diagonal beyond shoulder.
        diag*=smooth((p-self.arc_phi)/(self.shoulder-self.arc_phi))
        return self.target(p)-self.parent(p)+self.diag*diag+self.v*v
    def weight(self,z):
        z=np.asarray(z,dtype=float)
        return smooth((z-self.start)/(self.waist-self.start)) * smooth((self.end-z)/(self.end-self.hold_end))
    def modify(self,z,r,phi):
        return np.asarray(r)+self.weight(z)*self.delta(phi)
    def descriptors(self):
        return dict(waist_z_mm=self.waist,waist_radius_mm=self.a,crest_radius_mm=self.R,
                    crest_arc_half_angle_deg=35.,crest_arc_half_length_mm=self.R*math.radians(35.),
                    crest_polar_support_deg=math.degrees(self.arc_phi),
                    shoulder_deg=math.degrees(self.shoulder),start_mm=self.start,
                    hold_end_mm=self.hold_end,recovery_end_mm=self.end)
