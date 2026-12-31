"""Cutaway renders of the old draft.   render_cut.py OUTDIR side,close"""
import numpy as np, sys, pyvista as pv, vtk; from shape import P,Shape; from build import *
GREY,EDGE=(.70,.72,.75),(.25,.26,.28); APR,AE=(.91,.55,.20),(.42,.20,.03); DARK=(.33,.35,.38); FACE=(.86,.87,.89)
sh=Shape(P()); p=sh.p; B=Body(sh); body=poly(*B.solid()); PL=[poly(*plate_solid(T,b)) for T,b,_,_ in plates(sh)]
a=np.linspace(0,2*np.pi,181)[:-1]; prof=[(18,0),(62,0),(62,-12),(76,-14),(76,-70),(70,-78),(.02,-78),(.02,-26),(8,-27.5),(15,-32),(16.5,-32)]; drv=poly(*closed(np.array([[(r*np.cos(t),r*np.sin(t),sh.zd-.05+z) for r,z in prof] for t in a])))
def cut(m,planes,faces=True):
    col=vtk.vtkPlaneCollection()
    for n,o in planes: q=vtk.vtkPlane(); q.SetNormal(n); q.SetOrigin(o); col.AddItem(q)
    f=vtk.vtkClipClosedSurface(); f.SetInputData(m); f.SetClippingPlanes(col); f.SetScalarModeToLabels(); f.GenerateFacesOn(); f.SetTolerance(1e-7); f.Update(); return pv.wrap(f.GetOutput())
def split(m):                                             # cut faces apart from skin
    lab=m.cell_data[m.cell_data.keys()[0]] if len(m.cell_data.keys()) else None; 
    if lab is None: return m,None
    v=np.unique(lab); skin=m.extract_cells(np.flatnonzero(lab==v[0])).extract_surface(algorithm='dataset_surface'); cap=m.extract_cells(np.flatnonzero(lab!=v[0])).extract_surface(algorithm='dataset_surface') if len(v)>1 else None; return skin,cap
def scene(size): q=pv.Plotter(off_screen=True,window_size=size,lighting='none'); q.set_background('white'); return q
def add(q,m,col,edge=EDGE,w=1.4): q.add_mesh(m.compute_normals(split_vertices=True,feature_angle=42),color=col,smooth_shading=True,ambient=.36,diffuse=.72,specular=.2,specular_power=18,silhouette=dict(color=edge,line_width=w))
def addcut(q,m,planes,col,face,edge=EDGE):
    s,c=split(cut(m,planes)); add(q,s,col,edge)
    if c is not None and c.n_cells: q.add_mesh(c,color=face,ambient=.62,diffuse=.42,show_edges=False); q.add_mesh(c.extract_feature_edges(boundary_edges=True,feature_edges=False,manifold_edges=False,non_manifold_edges=False),color=edge,line_width=2.2)
def shoot(q,out,cam,foc,angle=26,zoom=1.,ssao=9.,up=(0,1,0)):
    q.camera_position=[tuple(cam),tuple(foc),up]; q.camera.view_angle=angle
    for pos,i in (((-1.,1.2,1.),.95),((1.2,-.2,.8),.45),((.3,1.,-1.2),.35)): q.add_light(pv.Light(position=pos,focal_point=(0,0,0),light_type='camera light',intensity=i))
    q.enable_ssao(radius=ssao,bias=.4,kernel_size=96,blur=True); q.enable_anti_aliasing('ssaa'); q.camera.zoom(zoom); q.screenshot(out); 
    def px(P3): 
        r=q.renderer; r.SetWorldPoint(*P3,1.); r.WorldToDisplay(); x,y,_=r.GetDisplayPoint(); return x,q.window_size[1]-y
    return px
if __name__=='__main__':
    which=sys.argv[2].split(','); O=sys.argv[1]; H=[((-1,0,0),(0,0,0))]
    if 'side' in which:                                   # near half removed, seen from the side and a little in front
        q=scene((2000,1250)); addcut(q,body,H,GREY,FACE); [addcut(q,m,H,APR,(.95,.66,.36),AE) for m in PL]; addcut(q,drv,H,DARK,(.55,.57,.60)); px=shoot(q,O+'/side_cut.png',(620,150,300),(0,2,42),angle=24)
        import json; pts=dict(flange=(0,-45,sh.zd+5),entry=(0,0,sh.zd+15),noses=(0,9,p.z_in+3),crests=(0,16,18),outlet=(0,-8,58),wall=(0,-60,130),lip=(0,140,175),drv=(0,40,sh.zd-40)); json.dump({k:px(v) for k,v in pts.items()},open(O+'/side_cut.json','w')); q.close(); print('ok side')
    if 'close' in which:                                  # the same cut, close to the entry and plates
        q=scene((2000,1250)); addcut(q,body,H,GREY,FACE); [addcut(q,m,H,APR,(.95,.66,.36),AE) for m in PL]; addcut(q,drv,H,DARK,(.55,.57,.60)); px=shoot(q,O+'/close_cut.png',(250,78,95),(0,0,4),angle=26,ssao=4.)
        import json; pts=dict(exit=(0,0,sh.zd),flange=(0,-34,sh.zd+5),e0=(0,-24,sh.zd),e1=(0,-24,p.z_in),noses=(0,3.2,p.z_in),c0=(0,-24,p.z_in),c1=(0,-34,59),gap=(0,6.5,10),front=(0,0,59),bolt=(0,51,sh.zd+5)); json.dump({k:px(v) for k,v in pts.items()},open(O+'/close_cut.json','w')); q.close(); print('ok close')
