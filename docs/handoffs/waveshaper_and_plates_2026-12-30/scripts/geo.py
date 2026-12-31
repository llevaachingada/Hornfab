"""Horn body for the plan: straight walls that point back to one apex, then a rolled lip. Starts on a spherical front of radius R0 (what the channel section would deliver).
Geometry only. Meshing is done by the project's pinned mesher (hornlab_mesher)."""
import sys, os, json, numpy as np
R97=os.environ.get('R97',''); sys.path.insert(0,R97)
def body(W=472.,H=317.,th=40.,tv=25.,R0=59.,rh=60.,rv=40.,end=150.,n=5.,nphi=49,ns=97,frac=.62):
    """(nphi, ns, 3) inner wall in mm, z = 0 at the apex of the cone. Row 0 = side (y=0), last row = top (x=0)."""
    th,tv,e=np.radians([th,tv,end]); t=np.linspace(0,np.pi/2,nphi); q=2/n
    ax,ay=np.tan(th)*np.cos(t)**q, np.tan(tv)*np.sin(t)**q                 # superellipse in slope space, so every wall line is a straight ray from the apex
    ax[-1]=0.; ay[0]=0.
    # equal steps along the outline instead of equal t
    s=np.r_[0,np.cumsum(np.hypot(np.diff(ax),np.diff(ay)))]
    tt=np.linspace(0,np.pi/2,4001); X=np.tan(th)*np.cos(tt)**q; Y=np.tan(tv)*np.sin(tt)**q; X[-1]=0; Y[0]=0; S=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))]; u=np.linspace(0,S[-1],nphi); ax,ay=np.interp(u,S,X),np.interp(u,S,Y); ax[-1]=0; ay[0]=0
    pol=np.arctan(np.hypot(ax,ay)); az=np.arctan2(ay,ax); w=np.sin(az)**2; rho=rh*(1-w)+rv*w
    R1h=(W/2-rh*(np.cos(th)-np.cos(e)))/np.sin(th); R1v=(H/2-rv*(np.cos(tv)-np.cos(e)))/np.sin(tv); zh=R1h*np.cos(th)+rh*(1-np.sin(th)); zv=R1v*np.cos(tv)+rv*(1-np.sin(tv))
    # front edge (furthest point) runs smoothly from the side to the top, straight part length follows from it
    zed=zh*(1-w)+zv*w; R1=(zed-rho*(1-np.sin(pol)))/np.cos(pol); P=np.zeros((nphi,ns,3)); k=int(round(frac*(ns-1)))
    for i in range(nphi):
        r=np.linspace(R0,R1[i],k+1); a=np.linspace(pol[i],e,ns-k); x=np.r_[r*np.sin(pol[i]),R1[i]*np.sin(pol[i])+rho[i]*(np.cos(pol[i])-np.cos(a[1:]))]; z=np.r_[r*np.cos(pol[i]),R1[i]*np.cos(pol[i])+rho[i]*(np.sin(a[1:])-np.sin(pol[i]))]
        L=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))]; v=np.linspace(0,L[-1],ns); x,z=np.interp(v,L,x),np.interp(v,L,z); P[i]=np.c_[x*np.cos(az[i]),x*np.sin(az[i]),z]
    P[0,:,1]=0; P[-1,:,0]=0; return P,dict(R1h=R1h,R1v=R1v,edge_side=zh,edge_top=zv,straight=R1)
def mesh(P,out,fmax,epw=6.,t=5.,R0=None,cap_angle=2.,rear=3.,mode='normal'):
    from hornlab_mesher.geometry import MeshDensity, PointGridHornGeometry
    from hornlab_mesher.mesher import build_mesh_with_info
    from hornlab_search.design.generators import lame_shell
    O=lame_shell.offset_quarter_surface(P,t)[0]; h=343e3/fmax/epw; kw=dict(source_shape=1,source_auto_angle_deg=cap_angle)
    if R0: kw['source_radius_mm']=float(R0)
    g=PointGridHornGeometry(inner_points=P,outer_points=O,wall_thickness_mm=t,closed=False,symmetry_planes=('x','y'),**kw)
    d=MeshDensity(throat_res_mm=min(h*.8,4.),mouth_res_mm=h,rear_res_mm=h*rear,aperture_res_scale=1.,max_triangles=400000,allow_large_mesh=True)
    build_mesh_with_info(g,d,output_path=out,scale_to_metres=True); return out
