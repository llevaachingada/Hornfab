import sys,json,numpy as np
sys.path.insert(0,'.')
from scipy.interpolate import BSpline
from hornlab_search.config import load_config
from hornlab_search.design.generators import family_registry, lame_shell, sculpted_rosse_family as P, grid
def host(run,h):
    p=f'runs/{run}'; cfg=load_config(p+'/config.yaml'); d=json.load(open(f'{p}/designs/{h}/design.json')); b=d['params']['grid']
    fam=next(f for f in family_registry.mesh_build_families() if f.is_family_spec(b)); o=fam.resolve_grid(b,cfg.brief)
    return np.asarray(o['inner_points']),np.asarray(o['outer_points']),o['meta'],cfg,fam.KIND
def normals(p):
    o,_=lame_shell.offset_quarter_surface(p,1e-3); return (o-p)/1e-3
def arc(p): 
    s=np.c_[np.zeros(len(p)),np.cumsum(np.linalg.norm(np.diff(p,axis=1),axis=-1),axis=1)]; return s
def basis(u,n,u0=0.0,u1=1.0,free_end=True):
    """n cubic B-splines on [u0,u1]; first three removed -> value, slope, curvature zero at u0"""
    m=n+3; t=np.r_[[u0]*3,np.linspace(u0,u1,m-2),[u1]*3]
    x=np.clip(u,u0,u1); B=np.stack([BSpline(t,np.eye(m)[i],3)(x) for i in range(m)],-1)[...,3:]
    B[u<u0]=0; return B
def az(phi):
    c,s=np.cos(phi)**2,np.sin(phi)**2; q=4*c*s; return np.stack([c-q/2,q,s-q/2],-1)   # H, 45, V
def displace(p,q,u0):
    s=arc(p); u=s/s[:,-1:]; phi=np.linspace(0,np.pi/2,len(p)); B=basis(u,q.shape[0],u0); d=np.einsum('psi,pj,ij->ps',B,az(phi),q)
    N=normals(p); out=p+N*d[...,None]; out[0,:,1]=0; out[-1,:,0]=0; return np.where(d[...,None]==0,p,out),d
if __name__=='__main__':
    p,o,meta,cfg,K=host('20261210T081511Z-screen-cb8e6f','04d3561b8b20'); s=arc(p); u=s/s[:,-1:]
    print(K,p.shape,'arc len H,D,V',s[0,-1],s[24,-1],s[-1,-1],'apex u',[round(float(u[i,np.argmax(p[i,:,2])]),3) for i in(0,24,48)])
    for i in(0,48): print('u->z',[(round(x,2),round(float(np.interp(x,u[i],p[i,:,2])),0),round(float(np.interp(x,u[i],np.hypot(p[i,:,0],p[i,:,1]))),0)) for x in np.linspace(0,1,11)])
    z0,_=displace(p,np.zeros((5,3)),.05); print('identity',np.array_equal(z0,p))
    # refit residual: how well does the handle space represent the owner's +3 mm V bump
    q=np.load if 0 else None
    c=json.load(open('runs/20261210T152135Z-screen-619e73/designs/633722def7dc/design.json')); t=np.asarray(c['params']['grid']['rows']['points']); N=normals(p); dn=np.sum((t-p)*N,-1); print('bump normal max',dn.max(),dn.min())
    phi=np.linspace(0,np.pi/2,len(p))
    for n in(4,5,6,8,10):
        B=basis(u,n,.05); X=np.einsum('psi,pj->psij',B,az(phi)).reshape(dn.size,-1); a,*_=np.linalg.lstsq(X,dn.ravel(),rcond=None); r=dn.ravel()-X@a; print(n,'x3 handles: residual rms %.3f max %.3f mm'%(np.sqrt((r**2).mean()),abs(r).max()))
    rng=np.random.default_rng(0)
    for amp in(2,3,4,6,8):
        ok=0;why={}
        for _ in range(60):
            qq=rng.uniform(-amp,amp,(5,3)); x,_=displace(p,qq,.05)
            try: oo,_=lame_shell.offset_quarter_surface(x,3.0); P._check_surface(x,oo); ok+=1
            except Exception as e: why[str(e)[:60]]=why.get(str(e)[:60],0)+1
        print('amp',amp,'valid',ok,'/60',why)
