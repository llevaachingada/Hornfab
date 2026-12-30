"""Reference case: US11626098B2 Fig. 3. 90 deg bend, inner radius 100 mm, 50 mm between side walls, 5 mm gap (thin-gap equation), piston at
the inlet, infinite duct at the outlet. Patent: none -> irregular by up to 20 dB above 3.4 kHz; one crest -> no better; five -> about 1 dB."""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np, skfem as fem
from scipy.interpolate import RectBivariateSpline
from scipy.optimize import brentq
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
C=343.0; r1,r2,Ld=.100,.150,.100; Lb=r2*np.pi/2; N=int(sys.argv[1]); over=float(sys.argv[3]) if len(sys.argv)>3 else 1.; thick=len(sys.argv)>4; Ltot=2*Ld+Lb; W=r2-r1; beta=float(sys.argv[2]) if len(sys.argv)>2 else .97
g=np.linspace(0,Lb,2001); r=np.linspace(r1,r2,41); eta=np.zeros((2001,41)); H=np.zeros(41); t=np.linspace(0,1,2001); f=.5-np.arcsin(beta*np.cos(2*np.pi*t))/(2*np.arcsin(beta)); fp=np.gradient(f,t)
if N:
    T=Lb/N
    for j,q in enumerate(r):
        l=q*np.pi/2/N; H[j]=0 if over*T<=l*(1+1e-12) else brentq(lambda h:np.trapezoid(np.sqrt(1+(h*fp/l)**2),t)*l-over*T,0,4*l)
    eta=H[None]*np.interp(np.mod(g,T)/T,t,f)[:,None]
S=RectBivariateSpline(g,r,eta); el=float(np.trapezoid(np.sqrt(1+np.gradient(H,r)**2),r)/W-1)
nx=max(150,int(150+30*N)); xb=np.unique(np.r_[np.linspace(0,Ld,34),np.linspace(Ld,Ld+Lb,nx),np.linspace(Ld+Lb,Ltot,34)]); m=fem.MeshQuad.init_tensor(xb,np.linspace(r1,r2,21)); e=fem.ElementQuad2(); B=fem.Basis(m,e,intorder=5)
def G(X):
    s,q=X[0]-Ld,X[1]; b=(s>0)&(s<Lb); a=np.where(b,q/r2,1.); ex=np.where(b,S.ev(np.clip(s,0,Lb).ravel(),q.ravel(),dx=1).reshape(q.shape),0) if N else 0*q; ey=np.where(b,S.ev(np.clip(s,0,Lb).ravel(),q.ravel(),dy=1).reshape(q.shape),0) if N else 0*q
    return a*a+ex*ex,ex*ey,1+ey*ey
def K(u,v,w):
    a,b,c=G(w.x); d=a*c-b*b; ux,uy=u.grad[0],u.grad[1]; vx,vy=v.grad[0],v.grad[1]; return (c*ux*vx-b*(ux*vy+uy*vx)+a*uy*vy)/np.sqrt(d)*(1/np.sqrt(c) if thick else 1)
def M(u,v,w): a,b,c=G(w.x); return np.sqrt(a*c-b*b)*u*v*(1/np.sqrt(c) if thick else 1)
k0,m0=fem.BilinearForm(K).assemble(B).tocsc(),fem.BilinearForm(M).assemble(B).tocsc()
fi=fem.FacetBasis(m,e,facets=m.facets_satisfying(lambda x:x[0]<1e-9)); fo=fem.FacetBasis(m,e,facets=m.facets_satisfying(lambda x:x[0]>Ltot-1e-9)); src=fem.LinearForm(lambda v,w:v).assemble(fi)
modes=[fem.LinearForm(lambda v,w,n=n:v*np.cos(n*np.pi*(w.x[1]-r1)/W)).assemble(fo) for n in range(9)]; nr=[W if n==0 else W/2 for n in range(9)]
X=B.doflocs; at=lambda x,y:int(np.argmin((X[0]-x)**2+(X[1]-y)**2)); xe=xb[np.argmin(abs(xb-Ld-Lb))]; pts=[at(xe,r1),at(xe,(r1+r2)/2),at(xe,r2)]
F=np.r_[np.arange(500,3500,500),np.arange(3500,20001,550)]; D=[]
for q in F:
    k=2*np.pi*q/C; A=k0-k*k*m0
    for n,(b,c) in enumerate(zip(modes,nr)): kn=np.sqrt(complex(k*k-(n*np.pi/W)**2)); kn=kn if kn.imag<=0 else -kn; v=csc_matrix(b[:,None]); A=A+(1j*kn/c)*(v@v.T)
    p=splu(csc_matrix(A)).solve(1j*k*src.astype(complex)); D.append(20*np.log10(np.abs(p[pts])))
D=np.array(D); hi=F>3430; print(json.dumps(dict(corrugations=N,path_over_length=over,thickness_corrected=thick,dofs=int(B.N),crest_height_mm=round(float(H.max()*1e3),1),wavefront_elongation_pct=round(el*100,1),below_cuton_dev_dB=round(float(np.abs(D[~hi]).max()),2),above_cuton_max_dev_dB=round(float(np.abs(D[hi]).max()),1),above_cuton_rms_dB=round(float(np.sqrt((D[hi]**2).mean())),2),spread_across_front_max_dB=round(float(np.ptp(D[hi],axis=1).max()),1))),flush=True)
