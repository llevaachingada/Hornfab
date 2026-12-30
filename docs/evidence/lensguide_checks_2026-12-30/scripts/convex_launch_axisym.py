"""Does a convex wave front at the driver exit widen or narrow the top octave? Axisymmetric interior FEM (scikit-fem library), CPU.
Horn wall -> cone extension -> spherical absorbing arc. Reads -6 dB full angle on that arc. No mouth, no lip: throat and wall launch only."""
import sys, numpy as np, skfem as fem
from skfem.helpers import dot, grad
from scipy.sparse.linalg import splu
C=343.0
K=fem.BilinearForm(lambda u,v,w: dot(grad(u),grad(v))*w.x[1]); M=fem.BilinearForm(lambda u,v,w:u*v*w.x[1])
B=fem.BilinearForm(lambda u,v,w:u*v*w.x[1]); 
def stations(z,r,R_out,h):                                   # resample the wall, extend as a cone, wall angle per station
    s=np.r_[0,np.cumsum(np.hypot(np.diff(z),np.diff(r)))]; n=int(s[-1]/h)+1; q=np.linspace(0,s[-1],n)
    from scipy.interpolate import PchipInterpolator as PI
    zz,rr=PI(s,z)(q),PI(s,r)(q); th=np.arctan2(np.gradient(rr),np.gradient(zz)); te=th[-1]
    L=max(R_out-rr[-1]/np.sin(te),2*h); m=int(L/h)+1; e=np.linspace(0,L,m+1)[1:]
    return np.r_[zz,zz[-1]+e*np.cos(te)],np.r_[rr,rr[-1]+e*np.sin(te)],np.r_[th,np.full(m,te)]
def mesh(z,r,sag,R_out=.20,h=2.2e-3,ns=26,Lb=.03):
    zz,rr,th=stations(z,r,R_out,h); s=np.r_[0,np.cumsum(np.hypot(np.diff(zz),np.diff(rr)))]
    ac=2*np.arctan(sag/rr[0]); q=np.clip(s/Lb,0,1); w=q*q*(3-2*q); al=ac*(1-w)+th*w; al=np.where(np.abs(al)<1e-4,1e-4,al)
    m0=fem.MeshQuad.init_tensor(np.arange(len(zz))*1.,np.linspace(0,1,ns)); i=m0.p[0].round().astype(int); sg=m0.p[1]
    R=rr[i]/np.sin(al[i]); a=al[i]*sg; P=np.array([zz[i]-R*np.cos(al[i])+R*np.cos(a),R*np.sin(a)])
    m=fem.MeshQuad(P,m0.t); fs=m0.facets_satisfying(lambda x:x[0]<1e-9); fo=m0.facets_satisfying(lambda x:x[0]>len(zz)-1-1e-9)
    return m,fs,fo,al[-1],rr[-1]/np.sin(al[-1])
def width(m,fs,fo,am,Ro,F,delay=None):
    e=fem.ElementQuad2(); b=fem.Basis(m,e); bs=fem.FacetBasis(m,e,facets=fs); bo=fem.FacetBasis(m,e,facets=fo)
    k0,m0,bo_=K.assemble(b).tocsc(),M.assemble(b).tocsc(),B.assemble(bo).tocsc(); D=bo.get_dofs(fo).all() if False else b.get_dofs(fo).all()
    X=b.doflocs[:,D]; zc=X[0].max()-Ro; ang=np.degrees(np.arctan2(X[1],X[0]-zc)); o=np.argsort(ang); out=[]
    for f in F:
        k=2*np.pi*f/C; src=fem.LinearForm(lambda v,w:v*w.x[1]*(np.exp(-1j*k*delay(w.x[1])) if delay else 1.),dtype=complex).assemble(bs)
        p=splu((k0-k*k*m0+(1j*k+1/Ro)*bo_).tocsc()).solve(src.astype(complex)); a,l=ang[o],20*np.log10(np.abs(p[D][o])); l-=l[0]
        j=np.flatnonzero(l<=-6.02); full=2*(a[-1] if not len(j) else np.interp(6.02,[-l[j[0]-1],-l[j[0]]],[a[j[0]-1],a[j[0]]])); out.append((full,l.max(),l))
    return out
Z=np.array([0,2,5,10,20,40,80])*1e-3
H2,V2=np.array([18,18.14,18.59,19.95,24.4,36.99,67.46]),np.array([18,18.1,18.36,19.08,21.45,28.72,48.12])
H14,V14=np.array([18,18.58,19.64,21.87,27.5,41.13,72.18]),np.array([18,18.54,19.43,21.09,24.92,33.89,54.54])
if __name__=='__main__':
    F=[8000,10000,11300,12700,16000]
    print('R5 body (area-equivalent round), full -6 dB angle, deg'); 
    for nm,r in (('wall 2 deg',np.sqrt(H2*V2)),('wall 14.5 deg',np.sqrt(H14*V14))):
        for sag in (.31,2.29):
            q=mesh(Z,r*1e-3,sag*1e-3); o=width(*q,F); print(f'  {nm:14s} sagitta {sag:4.2f} mm',' '.join(f'{f/1e3:g}k:{x[0]:5.1f}' for f,x in zip(F,o)),'| dofs',q[0].p.shape[1])
    ze=np.linspace(0,.267,60); re=.019*np.exp(np.log(212.5/19)*ze/.267); F2=[8000,10000,12000,14000,16000,18000]
    print('Harman exponential horn 38 -> 425 mm in 267 mm'); 
    for sag in (0.,2.5,5.,-5.):
        q=mesh(ze,re,sag*1e-3,R_out=.45,h=3e-3,ns=60); o=width(*q,F2); print(f'  sagitta {sag:+4.1f} mm',' '.join(f'{f/1e3:g}k:{x[0]:5.1f}' for f,x in zip(F2,o)))
