"""Thin corrugated channel: flat wave in, cylindrical wave out. Exact thin-gap equation on the real corrugated surface (metric pulled back to
flat coordinates), assembled with the scikit-fem library. CPU.
Flat design surface = conformal horn z = w + a e^{bw}: a straight duct of half width psi0 that opens to half angle thc = b psi0.
Metric per point: G = |z'|^2 I + grad(eta) grad(eta)^T, eta = height of the corrugation. Energy: h sqrt(detG)[grad p . G^-1 grad q - k^2 p q]."""
import os; os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import sys, json, numpy as np, skfem as fem
from scipy.interpolate import RectBivariateSpline, PchipInterpolator
from scipy.optimize import brentq
from scipy.sparse.linalg import splu
C=343.0
class Lens:
    def __init__(s,psi0,thc,R_out,N,mode,nphi=None,npsi=18,x0=.012,beta=.95,Rc=None):
        s.psi0,s.thc,s.b=psi0,np.radians(thc),np.radians(thc)/psi0; s.x1=R_out*s.b; s.ph=np.array([np.log(x0),np.log(s.x1)])/s.b; s.mode=mode
        g=np.linspace(*s.ph,1601); y=np.linspace(0,psi0,61); x=np.exp(s.b*g); A=np.abs(1+x[:,None]*np.exp(1j*s.b*y[None]))      # |z'|
        S=np.vstack([np.zeros(61),np.cumsum((A[1:]+A[:-1])/2*np.diff(g)[:,None],0)]); s.axis=S[-1,0]; s.debt=S[-1,0]-S[-1,-1]
        s.stretch=(A[:,[0]]/A).max(); eta=np.zeros_like(A); s.H=np.zeros((N,61))
        if mode in('corrugated','corrugated+thickness'):
            t=np.linspace(0,1,801); f=.5-np.arcsin(beta*np.cos(2*np.pi*t))/(2*np.arcsin(beta)); fp=np.gradient(f,t); ic=len(g)-1 if Rc is None else int(np.searchsorted(np.exp(s.b*g)/s.b,Rc)); e=np.searchsorted(S[:,0],np.linspace(0 if Rc is None else np.interp(np.log(.10)/s.b,g,S[:,0]),S[ic,0],N+1)); e[-1]=ic
            for i in range(N):
                L=S[e[i+1]]-S[e[i]]; T=L[0]
                for j in range(1,61):
                    if T/L[j]>1+1e-9: s.H[i,j]=brentq(lambda H:np.trapezoid(np.sqrt(1+(H*fp/L[j])**2),t)*L[j]-T,0,3*L[j])
                q=slice(e[i],e[i+1]+1); eta[q]=s.H[i][None]*np.interp((S[q]-S[e[i]])/L[None],t,f)
        s.eta=RectBivariateSpline(g,y,eta); s.max_h=s.H.max(); s.ins=0. if Rc is None else float((S[ic]-S[e[0]])[0]) if mode.startswith('corr') else 0.; s.insdebt=0. if not s.ins else float((S[ic]-S[e[0]])[0]-(S[ic]-S[e[0]])[-1]); m=fem.MeshQuad.init_tensor(np.linspace(*s.ph,(nphi or max(110 if Rc is None else 260,26*N))+1),np.linspace(0,psi0,npsi+1)); e2=fem.ElementQuad2()
        s.m=m; s.B=fem.Basis(m,e2,intorder=5); s.i=fem.FacetBasis(m,e2,facets=m.facets_satisfying(lambda q:np.abs(q[0]-s.ph[0])<1e-12)); s.o=fem.FacetBasis(m,e2,facets=m.facets_satisfying(lambda q:np.abs(q[0]-s.ph[1])<1e-12))
        s.K,s.M=s.form(False),s.form(True); s.edge()
    def fields(s,X):
        ph,ps=X[0],X[1]; x=np.exp(s.b*ph); a=np.abs(1+x*np.exp(1j*s.b*ps)); ex=np.zeros_like(a); ey=np.zeros_like(a)
        if s.mode.startswith('corr'): ex=s.eta.ev(ph.ravel(),ps.ravel(),dx=1).reshape(a.shape); ey=s.eta.ev(ph.ravel(),ps.ravel(),dy=1).reshape(a.shape)
        if s.mode=='ideal': G11=(1+x)**2
        else: G11=a*a+ex*ex
        G22=a*a+ey*ey; G12=ex*ey; h=(1+x)/np.sqrt(G22) if s.mode in('ideal','corrugated+thickness') else np.ones_like(a); return G11,G12,G22,h
    def form(s,mass):
        def f(u,v,w):
            a,b,c,h=s.fields(w.x); d=a*c-b*b; q=h*np.sqrt(d)
            if mass: return q*u*v
            ux,uy=u.grad[0],u.grad[1]; vx,vy=v.grad[0],v.grad[1]; return q/d*(c*ux*vx-b*(ux*vy+uy*vx)+a*uy*vy)
        return fem.BilinearForm(f).assemble(s.B).tocsc()
    def edge(s):
        w=lambda u,v,w:(lambda F:F[3]*np.sqrt(F[2]))(s.fields(w.x))*u*v; s.Bi,s.Bo=(fem.BilinearForm(w).assemble(q).tocsc() for q in(s.i,s.o)); s.Li=fem.LinearForm(lambda v,w:(lambda F:F[3]*np.sqrt(F[2]))(s.fields(w.x))*v).assemble(s.i)
        x=s.x1; s.curv=s.b*x/(1+x)**2/2                       # A'/(2A) for the outgoing wave, A = 1+x per unit arc length (1+x)dphi
        D=s.B.get_dofs(s.m.facets_satisfying(lambda q:np.abs(q[0]-s.ph[1])<1e-12)).all(); y=s.B.doflocs[1,D]; o=np.argsort(y); s.D,s.y=D[o],y[o]
    def solve(s,f):
        k=2*np.pi*f/C; A=s.K-k*k*s.M+1j*k*s.Bi+(1j*k+s.curv)*s.Bo; return splu(A.tocsc()).solve(2j*k*s.Li.astype(complex))[s.D],k
    def beam(s,p,k):                                            # free-space aperture integral over the outlet arc, both halves
        y=np.r_[-s.y[::-1],s.y]; P=np.r_[p[::-1],p]; w=s.ph[1]+1j*y; z=w+np.exp(s.b*w)/s.b; d=1+np.exp(s.b*w); n=d/np.abs(d); ds=np.abs(d)*np.gradient(y); t=np.radians(np.arange(0,90.5,.5)); u=np.exp(1j*t)[:,None]
        F=((1j*k*np.real(u*np.conj(n)[None])+1j*k+s.curv)*P[None]*np.exp(1j*k*np.real(u*np.conj(z)[None]))*ds[None]).sum(1); l=20*np.log10(np.abs(F)); l-=l[0]; j=np.flatnonzero(l<=-6.02); return 180. if not len(j) else 2*float(np.degrees(np.interp(6.02,[-l[j[0]-1],-l[j[0]]],[t[j[0]-1],t[j[0]]])))
def run(psi0,thc,R,N,mode,F,**kw):
    L=Lens(psi0*1e-3,thc,R*1e-3,N,mode,**kw); mag,pha,bw,lev=[],[],[],[]
    for f in F:
        p,k=L.solve(f); a=np.abs(p); mag.append(float(20*np.log10(a.max()/a.min()))); ph=np.unwrap(np.angle(p)); pha.append(float(np.degrees(np.ptp(ph)))); bw.append(L.beam(p,k)); lev.append(float(20*np.log10(a.mean())))
    return dict(mode=mode,half_in_mm=psi0,half_angle=thc,R_out_mm=R,N=N,axis_len_mm=round(L.axis*1e3,1),path_debt_mm=round(L.debt*1e3,2),max_stretch=round(float(L.stretch),4),max_corrugation_mm=round(float(L.max_h*1e3),2),dofs=int(L.B.N),F=list(F),mag_dB=[round(q,2) for q in mag],phase_deg=[round(q,1) for q in pha],beam_deg=[round(q,1) for q in bw],level_dB=[round(q,2) for q in lev])
if __name__=='__main__':
    a=sys.argv; print(json.dumps(run(float(a[1]),float(a[2]),float(a[3]),int(a[4]),a[5],[1000,2000,4000,6000,8000,10000,12700,16000,20000])),flush=True)
