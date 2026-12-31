"""Closed quarter model as one chain of rings: source cap -> inner wall -> lip -> outer shell -> back. Geometry for a check, not a project mesher."""
import numpy as np
def resample(Q,n):                                   # polyline -> n equal steps, ends kept
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
    if s[-1]<1e-9: return Q[:1].copy()
    u=np.linspace(0,s[-1],n+1); return np.c_[[np.interp(u,s,Q[:,i]) for i in range(3)]].T
def rows(P,h,first=True,with_h=False):                            # wall grid (nphi, ns, 3) -> rings spaced about h(s) along the wall
    m=np.linalg.norm(np.diff(P,axis=1),axis=2).mean(0); s=np.r_[0,np.cumsum(m)]; H=np.interp(np.linspace(0,1,400),np.linspace(0,1,len(s)),[h(x) if callable(h) else h for x in s]); g=np.linspace(0,1,400); S=np.interp(g,np.linspace(0,1,len(s)),s); N=np.r_[0,np.cumsum(np.diff(S)/((H[1:]+H[:-1])/2))]; n=max(1,int(np.ceil(N[-1]))); k=np.interp(np.linspace(0,N[-1],n+1),N,S); idx=np.interp(k,s,np.arange(len(s))); out=[]
    for x in idx[(0 if first else 1):]: j=min(int(x),P.shape[1]-2); w=x-j; out.append((1-w)*P[:,j]+w*P[:,j+1])
    return (out,[h(x) if callable(h) else h for x in k[(0 if first else 1):]]) if with_h else out
def chain(parts):
    """parts: list of (list of polylines, edge length mm, tag). Consecutive parts share their joint ring."""
    V,T,G=[],[],[]; prev=None
    def add(Q,h,nmin=2):
        L=np.linalg.norm(np.diff(Q,axis=0),axis=1).sum(); n=0 if L<1e-6 else max(nmin,int(np.ceil(L/h))); R=resample(Q,n) if n else Q[:1]; R=R.copy(); R[0,1]=0.; R[-1,0]=0.; i=len(V); V.extend(R); return np.arange(i,i+len(R))
    for polys,h,tag in parts:
        for iq,Q in enumerate(polys):
            cur=add(Q,h[iq] if isinstance(h,(list,np.ndarray)) else h,2 if tag==2 else 8)
            if prev is not None:
                a,b=prev,cur; na,nb=len(a)-1,len(b)-1; i=j=0
                while i<na or j<nb:
                    ua=(i+1)/na if na and i<na else 9.; ub=(j+1)/nb if nb and j<nb else 9.
                    if ua<=ub: T.append((a[i],a[i+1],b[j])); i+=1
                    else: T.append((a[i],b[j+1],b[j])); j+=1
                    G.append(tag)
            prev=cur
    V,T,G=np.array(V),np.array(T),np.array(G); X=V[T]; vol=np.einsum('ti,ti->t',X[:,0],np.cross(X[:,1],X[:,2])).sum()/6
    if vol<0: T=T[:,[0,2,1]]                           # normals out of the solid, into the air
    return V/1e3,T,G
def shell(P,t):
    from hornlab_search.design.generators import lame_shell
    return lame_shell.offset_quarter_surface(P,t)[0]
def cap_rows(ring,front,h):                          # rings of the source surface from the axis to the start ring; front(q) -> 3D polyline for q in (0,1]
    n=max(3,int(np.ceil(np.linalg.norm(ring-ring.mean(0)*[0,0,1],axis=1).max()/h))); return [front(q) for q in np.linspace(0,1,n+1)]
def model(P,front,h,t=5.,rear=3.,back=60.,fine=.5,reach=(80.,130.)):
    """P inner wall (mm), front(q) source surface, h edge length on the front side. back = length of the closed body behind the start (driver)."""
    O=shell(P,t); hs=lambda x: h*np.interp(x,reach,(fine,1.)); inner,hi=rows(P,hs,first=False,with_h=True); lip=[(1-w)*P[:,-1]+w*O[:,-1] for w in ((.5,1.) if h<t else (1.,))]; hr=h*rear; outer=rows(O[:,::-1],hr,first=False); r0=O[:,0].copy(); z0=r0[:,2].min(); B=[]
    m=max(2,int(np.ceil(back/hr)))
    for w in np.linspace(0,1,m+1)[1:]: q=r0.copy(); q[:,2]=(1-w)*r0[:,2]+w*(z0-back); B.append(q)
    e=B[-1]; m=max(2,int(np.ceil(np.linalg.norm(e[:,:2],axis=1).max()/hr)))
    for w in np.linspace(1,0,m+1)[1:]: q=e.copy(); q[:,:2]*=w; B.append(q)
    return chain([(cap_rows(P[:,0],front,h*fine),h*fine,2),(inner,hi,1),(lip,h*1.5,1),(outer,hr,1),(B,hr,1)])
def disc(P):                                         # flat front on the start ring
    r=P[:,0]; z=r[:,2].mean(); return lambda q: np.c_[r[:,:2]*q,np.full(len(r),z)]
def sphere(P,R0):                                    # front of radius R0 centred on the origin, through the start ring
    r=P[:,0]; m=r[:,:2]/r[:,2:]
    def f(q): s=m*q; return R0*np.c_[s,np.ones(len(s))]/np.sqrt(1+(s**2).sum(1))[:,None]
    return f
def quality(V,T,G):
    X=V[T]*1e3; e=np.linalg.norm(X-np.roll(X,1,axis=1),axis=2); A=np.linalg.norm(np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]),axis=1)/2; q=4*np.sqrt(3)*A/(e**2).sum(1); return dict(vertices=len(V),triangles=len(T),driver=int((G==2).sum()),edge50=round(float(np.median(e)),2),worst_quality=round(float(q.min()),3),poor=int((q<.2).sum()))
