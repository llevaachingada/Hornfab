"""OLD DRAFT, WITHOUT THE WAVESHAPER. Kept for the equal-path method of the plates, not for its sizes. Everything drawn came from this file. Units mm, z forward, apex of the 80 x 50 walls at the origin.
Round exit -> open entry, round to square, same area, no plates -> 5 fanned channels with equal path length -> straight 80 x 50 walls -> rolled lip."""
import numpy as np
from dataclasses import dataclass
@dataclass
class P:
    r_exit:float=18.; half_sq:float=0.; adapter:float=30.; z_in:float=-21.; swell:bool=True; R0:float=59.; th_h:float=40.; th_v:float=25.; N:int=5; crests:int=6; t_plate:float=1.2; t_tip:float=.4; taper:float=12.; win:tuple=(.07,.93); beta:float=.92; W:float=400.; H:float=300.; rh:float=55.; rv:float=42.; end:float=150.; n_in:float=6.; n_out:float=6.; bend:float=1.15; wall:float=5.
def gamma_area(n):                                        # area of |x|^n+|y|^n<=1
    from math import gamma; return 4*gamma(1+1/n)**2/gamma(1+2/n)
class Shape:
    def __init__(s,p=P(),ns=241):
        s.p=p; s.a_sq=np.sqrt(np.pi*p.r_exit**2/gamma_area(p.n_in)); s.t=np.linspace(0,1,ns); s.bn=np.linspace(-1,1,p.N+1); s.zd=p.z_in-p.adapter; s.L0=None; s.L0=s.path(np.zeros(1),np.zeros(1))[0]
    # ---- base (uncorrugated) lines: flat square front -> spherical 80 x 50 front
    def ends(s,a,b):
        p=s.p; a,b=np.asarray(a,float),np.asarray(b,float); q0=np.stack([s.a_sq*a,s.a_sq*b,np.full_like(a,p.z_in)],-1); f=np.radians(p.th_v)*b; m=np.arctan(np.tan(np.radians(p.th_h))*np.cos(f)); t=a*m; d=np.stack([np.sin(t),np.cos(t)*np.sin(f),np.cos(t)*np.cos(f)],-1); return q0,p.R0*d,d
    def base(s,a,b,t=None):                               # (..., nt, 3)
        t=s.t if t is None else np.asarray(t,float); q0,q1,d=s.ends(a,b); c=s.p.bend*np.linalg.norm(q1-q0,axis=-1)[...,None,None]; e=np.zeros_like(d); e[...,2]=1; h=t[:,None]; h2,h3=h*h,h*h*h
        w=s.room(t); y=np.zeros(3); y[1]=1; add=np.asarray(b,float)[...,None,None]*w[:,None]*y
        return add+(2*h3-3*h2+1)*q0[...,None,:]+(h3-2*h2+h)*c*e[...,None,:]+(-2*h3+3*h2)*q1[...,None,:]+(h3-h2)*c*d[...,None,:]
    def room(s,t):
        p=s.p
        if not p.swell: return np.zeros_like(t)
        S=lambda x: (lambda q:q*q*(3-2*q))(np.clip(x,0,1)); k=p.taper/80.; return (p.N-1)/2*p.t_plate*S(t/(1.05*k))*(1-S((t-.35)/.6))
    def even(s,Q):                                        # resample every line to equal steps of its own length
        l=np.concatenate([np.zeros(Q.shape[:-2]+(1,)),np.cumsum(np.linalg.norm(np.diff(Q,axis=-2),axis=-1),-1)],-1); D=l[...,-1]; F=Q.reshape(-1,*Q.shape[-2:]); l=l.reshape(-1,l.shape[-1]); o=np.stack([np.stack([np.interp(s.t*l[i,-1],l[i],F[i,:,k]) for k in range(3)],-1) for i in range(len(F))]); return o.reshape(Q.shape),D
    def adapter_path(s,a,b):                              # length through the round-to-square part, straight-line S curve
        p=s.p; a,b=np.asarray(a,float),np.asarray(b,float); r=np.hypot(a,b)+1e-12; m=np.maximum(abs(a),abs(b)); k=m/r*p.r_exit; x0,y0=a*k,b*k; dx=np.hypot(s.a_sq*a-x0,s.a_sq*b-y0); u=np.linspace(0,1,41); w=.5-.5*np.cos(np.pi*u); return np.sqrt((np.diff(u)*p.adapter)**2+(np.diff(w)*dx[...,None])**2).sum(-1)
    def path(s,a,b): Q,D=s.even(s.base(a,b)); return D+s.adapter_path(a,b)
    # ---- the wave of the corrugation: rounded zigzag between the two smooth ends
    def wave(s,t):
        p=s.p; x=np.clip((np.asarray(t)-p.win[0])/(p.win[1]-p.win[0]),0,1); y=np.arcsin(p.beta*np.sin(2*np.pi*p.crests*x))/np.arcsin(p.beta); e=.5/p.crests; r=np.clip(np.minimum(x,1-x)/e,0,1); return y*(r*r*(3-2*r))
    def normal(s,a,b,Q):                                  # across the plate: from the neighbour lines in b, made square to the path
        h=.02; up=s.even(s.base(a,np.asarray(b)+h))[0]-s.even(s.base(a,np.asarray(b)-h))[0]; T=np.gradient(Q,axis=-2); T/=np.linalg.norm(T,axis=-1,keepdims=True); up-=(up*T).sum(-1,keepdims=True)*T; up/=np.linalg.norm(up,axis=-1,keepdims=True); return up
    def amp(s,a,b):                                       # wave height at each line so that its length becomes that of the axis
        a,b=np.asarray(a,float),np.asarray(b,float); Q,D=s.even(s.base(a,b)); n=s.normal(a,b,Q); need=s.L0-s.adapter_path(a,b); w=s.wave(s.t)[...,None]; lo,hi=np.zeros(a.shape),np.full(a.shape,12.)
        ln=lambda A: np.linalg.norm(np.diff(Q+A[...,None,None]*w*n,axis=-2),axis=-1).sum(-1)
        for _ in range(32): m=(lo+hi)/2; g=ln(m)<need; lo,hi=np.where(g,m,lo),np.where(g,hi,m)
        A=(lo+hi)/2; return np.where(need<=D+1e-6,0.,A),Q,n,D
    def sheet(s,b,na=61,aw=None):                         # mid surface of a plate (or wall) at height b, corrugated. (na, nt, 3)
        a=np.linspace(-1,1,na) if aw is None else aw; b=np.broadcast_to(np.asarray(b,float),a.shape); A,Q,n,D=s.amp(a,b); return Q+A[:,None,None]*s.wave(s.t)[None,:,None]*n,n,A,D
    def thick(s,L):                                       # plate thickness along the path, pointed at both ends
        p=s.p; l=s.t*L; d=np.minimum(l,L-l); r=np.clip(d/p.taper,0,1); return p.t_tip+(p.t_plate-p.t_tip)*np.sin(np.pi/2*r)
    def plate(s,i,na=61): M,n,A,D=s.sheet(s.bn[i],na); h=s.thick(s.L0)[None,:,None]/2; T=np.gradient(M,axis=1); U=np.gradient(M,axis=0); N=np.cross(U,T); N/=np.linalg.norm(N,axis=-1,keepdims=True); N*=np.sign((N*n).sum(-1,keepdims=True)); return M+N*h,M-N*h,M,A
if __name__=='__main__':
    s=Shape(); p=s.p; print('square half side',round(s.a_sq,2),'axis path exit to outlet',round(s.L0,2)); a=np.linspace(-1,1,41)
    for b in (0,.2,.4,.6,.8,1.):
        A,Q,n,D=s.amp(a,np.full(41,b)); M=Q+A[:,None,None]*s.wave(s.t)[None,:,None]*n; L=np.linalg.norm(np.diff(M,axis=1),axis=-1).sum(1)+s.adapter_path(a,np.full(41,b)); T=np.gradient(M,axis=1); T/=np.linalg.norm(T,axis=-1,keepdims=True); T0=np.gradient(Q,axis=1); T0/=np.linalg.norm(T0,axis=-1,keepdims=True); sl=np.degrees(np.arccos(np.clip((T*T0).sum(-1),-1,1)))
        print(f'b {b:.1f} ({25*b:4.1f} deg) smooth path centre {D[20]:.2f} side {D[0]:.2f} | wave height peak to valley centre {2*A[20]:.2f} half {2*A[30]:.2f} side {2*A[0]:.2f} | steepest {sl[20].max():.0f} / {sl[0].max():.0f} deg | length spread {np.ptp(L):.3f} mm')
