"""beam_run.py CASE f1,f2,... [throat refinement] [elements per wavelength] [tag]   needs R97, writes to $WP_OUT. One closed quarter model per frequency, several source fronts on the same matrix.
Cases: B1 (flat driver, as stored) | LT_<W>_<H>_<R0> (straight 80 x 50 walls on a curved front). Saves far field and mean source pressure."""
import sys,time,os; HERE=os.path.dirname(os.path.abspath(__file__)); case=sys.argv[1]; F=[float(x) for x in sys.argv[2].split(',')]; FINE=float(sys.argv[3]) if len(sys.argv)>3 else .5; EPW=float(sys.argv[4]) if len(sys.argv)>4 else 6.; TAG=sys.argv[5] if len(sys.argv)>5 else ''; OUT_DIR=os.environ.get('WP_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')); os.makedirs(OUT_DIR,exist_ok=True); sys.path.insert(0,HERE); from bem import *; sys.path.insert(0,R97); from stitch import *; from geo import body
from fast3 import Fast
from solve3 import dense_matrix, reduce_test_vector, api, RHO
def b1_wall():
    import json; return np.asarray(json.load(open(R97+'/runs/20261229T074646Z-screen-d111b8/designs/5e0c072158b8/design.json'))['params']['grid']['rows']['points'],float)
def draft(which):
    from shape import P as Par,Shape; from build import Body
    return np.ascontiguousarray(getattr(Body(Shape(Par()),npsi=240),which)[:61])
def fronts(case,C,k,R0):
    """relative normal acceleration on every driver triangle (centre C in metres). Edge lead = phase of a front that is flatter than the wall asks for"""
    if R0 is None: return dict(flat=np.ones(len(C),complex))
    r=np.linalg.norm(C,axis=1); th=np.arccos(C[:,2]/r); sag=R0/1e3*(1-np.cos(th)); y=np.degrees(np.arctan2(C[:,1],C[:,2])); band=np.minimum((np.abs(y)/10).astype(int),2) # five fan channels of 10 degrees; quarter sees 0-5, 5-15, 15-25
    b5=np.digitize(np.abs(y),[5,15]); o=dict(ideal=np.ones(len(C),complex)); o['three_quarter']=np.exp(-1j*k*.25*sag); o['half']=np.exp(-1j*k*.5*sag); o['none']=np.exp(-1j*k*sag)
    e=np.array([0.,1.,-1.])*1e-3; o['channels_1mm']=np.exp(1j*k*e[b5]); g=np.array([0.,1.,-1.]); o['channels_1dB']=10**(g[b5]/20)+0j; o['edge_minus3dB']=10**(-3*(th/th.max())**2/20)+0j; return o
def run(f):
    lam=343e3/f; h=min(lam/EPW,8.); R0=None
    if case=='B1': P=b1_wall(); fr=disc(P)
    elif case=='draftnoplates': P=draft('smooth'); P[0,:,1]=0; P[-1,:,0]=0; fr=disc(P)
    elif case=='draftfront': P=draft('horn'); P[0,:,1]=0; P[-1,:,0]=0; R0=59.; fr=sphere(P,R0)
    else: _,W,H,R0=case.split('_'); R0=float(R0); P,_=body(W=float(W),H=float(H),R0=R0); fr=sphere(P,R0)
    V,T,G=model(P,fr,h,fine=FINE); q=Fast(V,T,G); t=time.time(); q.factor(f); k=q.k; c=q.c; d=q.drv; C=V[T[d]].mean(1); X=listen(); out={}; m=c.image_count; Hp=api.operators.potential.helmholtz; A=np.ascontiguousarray(X.T); B=dense_matrix(api.operators.boundary.helmholtz.single_layer(q.src,c.test_p1,c.test_p1,k,**q.kw)); import scipy.linalg as sl
    for n,a in fronts(case,C,k,R0).items():
        g=-RHO*np.tile(a,m); p=sl.lu_solve(q.lu,reduce_test_vector(B@g,c)); far=(Hp.double_layer(c.full_p1,A,k,**q.kw)*c.wrap_expanded_pressure(p)-Hp.single_layer(q.src,A,k,**q.kw)*api.GridFunction(q.src,coefficients=g)).ravel(); L=20*np.log10(abs(far)+1e-30); N=len(DEG); z=(p[q.dof[d]].mean(1)*q.A[d]).sum()/q.A[d].sum()*(-1j*2*np.pi*f)/(1.21*343.); out[n]=(far,z,2*half(L[:N]),2*half(L[N:]))
    Q=quality(V,T,G); print(f'{case} {f:7.0f} Hz '+' | '.join(f'{n} {v[2]:.0f}x{v[3]:.0f}' for n,v in out.items())+f' | z {np.round(out[list(out)[0]][1],3)} | {Q["vertices"]} v, worst {Q["worst_quality"]}, {time.time()-t:.0f} s',flush=True)
    np.savez(f'{OUT_DIR}/{case}{TAG}_{int(f)}.npz',f=f,names=list(out),far=np.array([v[0] for v in out.values()]),z=np.array([v[1] for v in out.values()]),w=np.array([v[2:4] for v in out.values()]),capA=q.A[d].sum()*4)
for f in F: run(f)
