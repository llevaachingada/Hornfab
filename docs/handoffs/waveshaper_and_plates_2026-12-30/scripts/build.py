"""Solid parts of the first draft: one continuous body (exit, adapter, corrugated channel walls, horn, lip) and the plates. Also measures gaps, areas and the outline."""
import numpy as np, sys, json
from shape import P, Shape
def ring_dir(npsi): psi=np.linspace(0,2*np.pi,npsi,endpoint=False); return psi,np.cos(psi),np.sin(psi)
def ab(c,s,n): k=(np.abs(c)**n+np.abs(s)**n)**(-1/n); return k*c,k*s
class Body:
    def __init__(s,sh,npsi=240,nad=16,nh=90):
        p=sh.p; s.sh=sh; psi,c,q=ring_dir(npsi); a,b=ab(c,q,p.n_out); s.a,s.b,s.psi=a,b,psi; A,Q,n,D=sh.amp(a,b); s.A,s.Q=A,Q; lens=Q+A[:,None,None]*sh.wave(sh.t)[None,:,None]*n; s.lens=lens
        u=np.linspace(0,1,nad); w=(.5-.5*np.cos(np.pi*u))[None,:,None]; e=np.stack([p.r_exit*c,p.r_exit*q],-1)[:,None]; f=Q[:,:1,:2]; ad=np.concatenate([e+(f-e)*w,np.broadcast_to((sh.zd+u*p.adapter)[None,:,None],(npsi,nad,1))],-1); s.ad=ad
        d=Q[:,-1]/p.R0; pol=np.arccos(d[:,2]); az=np.arctan2(d[:,1],d[:,0]); w=np.sin(az)**2; rho=p.rh*(1-w)+p.rv*w; th,tv,e=np.radians([p.th_h,p.th_v,p.end]); R1h=(p.W/2-p.rh*(np.cos(th)-np.cos(e)))/np.sin(th); R1v=(p.H/2-p.rv*(np.cos(tv)-np.cos(e)))/np.sin(tv); s.zs=R1h*np.cos(th)+p.rh*(1-np.sin(th)); s.zt=R1v*np.cos(tv)+p.rv*(1-np.sin(tv)); zed=s.zs*(1-w)+s.zt*w; R1=(zed-rho*(1-np.sin(pol)))/np.cos(pol); s.R1h,s.R1v=R1h,R1v
        H=np.zeros((npsi,nh,3)); k=int(nh*.5)
        for i in range(npsi):
            r=np.linspace(p.R0,R1[i],200); g=np.linspace(pol[i],e,200)[1:]; x=np.r_[r*np.sin(pol[i]),R1[i]*np.sin(pol[i])+rho[i]*(np.cos(pol[i])-np.cos(g))]; z=np.r_[r*np.cos(pol[i]),R1[i]*np.cos(pol[i])+rho[i]*(np.sin(g)-np.sin(pol[i]))]; l=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))]; v=np.linspace(0,l[-1],nh); x,z=np.interp(v,l,x),np.interp(v,l,z); H[i]=np.c_[x*np.cos(az[i]),x*np.sin(az[i]),z]
        s.horn=H; s.inner=np.concatenate([ad,lens[:,1:],H[:,1:]],1); s.smooth=np.concatenate([ad,Q[:,1:],H[:,1:]],1); s.k_lens=nad-1; s.k_horn=nad-1+lens.shape[1]-1
    def outer(s):
        p=s.sh.p; G=s.smooth; dp=np.roll(G,-1,0)-np.roll(G,1,0); ds=np.gradient(G,axis=1); n=np.cross(dp,ds); n/=np.linalg.norm(n,axis=-1,keepdims=True); n*=np.sign((n[:,:1,:2]*G[:,:1,:2]).sum(-1,keepdims=True)); kl,kh=s.k_lens,s.k_horn; t=np.full(G.shape[1],p.wall); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=1),axis=-1).mean(0))]; q=np.clip(np.minimum((L-L[0])/18.,(L[kh]+45.-L)/55.),0,1); bump=2.4*q*q*(3-2*q); return G+n*(t+bump)[None,:,None]
    def solid(s,flange_r=62.,flange_t=10.):
        p=s.sh.p; O=s.outer(); I=s.inner; c,q=np.cos(s.psi),np.sin(s.psi); zf=s.sh.zd+flange_t; k=int(np.argmax(O[:,:,2].min(0)>zf+3)); circ=lambda r,z: np.stack([r*c,r*q,np.full_like(c,z)],-1)[:,None]
        e=O[:,-1]; m=I[:,-1]; nose=((e+m)/2)[:,None]+0.; rows=np.concatenate([I,nose,O[:,:k-1:-1],circ(flange_r,zf),circ(flange_r,s.sh.zd)],1); return closed(rows)
def closed(R):                                            # (npsi, m, 3) rings -> closed torus-like triangle mesh
    n,m=R.shape[:2]; V=R.reshape(-1,3); i=np.arange(n)[:,None]; j=np.arange(m)[None]; a=i*m+j; b=((i+1)%n)*m+j; c=((i+1)%n)*m+(j+1)%m; d=i*m+(j+1)%m; return V,np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([a,c,d],-1).reshape(-1,3)])
def plate_solid(T,B):                                     # two faces + rim
    na,nt=T.shape[:2]; V=np.concatenate([T.reshape(-1,3),B.reshape(-1,3)]); k=na*nt; F=[]; i,j=np.meshgrid(np.arange(na-1),np.arange(nt-1),indexing='ij'); a=i*nt+j; b=a+nt; c=b+1; d=a+1; F+=[np.stack([a,b,c],-1),np.stack([a,c,d],-1),np.stack([a+k,c+k,b+k],-1),np.stack([a+k,d+k,c+k],-1)]; F=[f.reshape(-1,3) for f in F]
    rim=np.r_[np.arange(nt),(np.arange(1,na)*nt+nt-1),((na-1)*nt+np.arange(nt-2,-1,-1)),(np.arange(na-2,0,-1)*nt)]; x,y=rim,np.roll(rim,-1); F+=[np.stack([x,y,y+k],-1),np.stack([x,y+k,x+k],-1)]; return V,np.concatenate(F)
def poly(V,F):
    import pyvista as pv; m=pv.PolyData(V,np.c_[np.full(len(F),3),F].ravel()); m=m.compute_normals(auto_orient_normals=True,consistent_normals=True,split_vertices=False,inplace=False); return m
def plates(sh,na=81):
    out=[]; a=np.linspace(-1.012,1.012,na)
    for i in range(1,sh.p.N):
        M,n,A,D=sh.sheet(sh.bn[i],aw=a); h=sh.thick(sh.L0)[None,:,None]/2; N=np.cross(np.gradient(M,axis=0),np.gradient(M,axis=1)); N/=np.linalg.norm(N,axis=-1,keepdims=True); N*=np.sign((N*n).sum(-1,keepdims=True)); out.append((M+N*h,M-N*h,M,A))
    return out
if __name__=='__main__':
    sh=Shape(P()); p=sh.p; B=Body(sh); pl=plates(sh); V,F=B.solid(); m=poly(V,F); print('body: open edges',m.n_open_edges,'manifold',m.is_manifold,'volume cm3',round(abs(m.volume)/1e3))
    for i,(T,Bm,M,A) in enumerate(pl): q=poly(*plate_solid(T,Bm)); print(f'plate {i+1}: open edges {q.n_open_edges}, manifold {q.is_manifold}, volume cm3 {abs(q.volume)/1e3:.1f}, wave height centre {2*A[len(A)//2]:.2f} side {2*A[0]:.2f}')
    print('outline W x H',np.ptp(B.horn[...,0]).round(1),np.ptp(B.horn[...,1]).round(1),'| exit z',sh.zd,'front edge side',B.zs.round(1),'top',B.zt.round(1),'| depth exit to front edge',round(B.zt-sh.zd,1),'| straight wall ends R side',round(B.R1h,1),'top',round(B.R1v,1))
    # real clear gap of every channel: shortest distance between facing surfaces, along the path, at centre / half / side
    from scipy.spatial import cKDTree
    na=81; a=np.linspace(-1.012,1.012,na); top,_,_,_=sh.sheet(1.,aw=np.clip(a,-1,1)); bot,_,_,_=sh.sheet(-1.,aw=np.clip(a,-1,1)); low=[bot]+[x[0] for x in pl]; up=[x[1] for x in pl]+[top]; print('clear gap mm at inlet, middle, outlet (centre line) and smallest anywhere between 5 and 95 % of the path')
    for i in range(p.N):
        d=cKDTree(up[i].reshape(-1,3)).query(low[i].reshape(-1,3))[0].reshape(low[i].shape[:2]); k=sh.t.size; print(f'  channel {i+1}: {d[na//2,0]:.1f} {d[na//2,k//2]:.1f} {d[na//2,-1]:.1f} | smallest {d[3:-3,int(.05*k):int(.95*k)].min():.1f}')
    # area along the path, smooth walls minus plates
    t=np.linspace(0,1,11); 
    def area(j): R=B.Q[:,j]; c=R.mean(0); r=R-c; x=np.cross(r,np.roll(r,-1,0)); return np.linalg.norm(x,axis=1).sum()/2
    J=[int(x*(sh.t.size-1)) for x in t]; Ag=np.array([area(j) for j in J]); w=np.array([np.linalg.norm(np.diff(pl[2][2][:,j],axis=0),axis=1).sum() for j in J]); th=sh.thick(sh.L0)[J]; An=Ag-(p.N-1)*w*th; print('area along path, without plates',Ag.round(0)); print('                  minus plates ',An.round(0)); print('  share blocked by plates %',(100*(1-An/Ag)).round(1))
