"""Closed solids of the old draft as STL, Z up, front toward -Y. Writes ./stl"""
import numpy as np, pyvista as pv, os; from shape import P,Shape; from build import *
os.makedirs('stl',exist_ok=True); sh=Shape(P()); B=Body(sh,npsi=192); V,F=B.solid(); parts={'body':poly(V,F)}
for i,(T,b,_,_) in enumerate(plates(sh,61)): parts[f'plate_{i+1}']=poly(*plate_solid(T[:,::2],b[:,::2]))
a=np.linspace(0,2*np.pi,121)[:-1]; prof=[(18,0),(62,0),(62,-12),(76,-14),(76,-70),(70,-78),(.02,-78),(.02,-26),(8,-27.5),(15,-32),(16.5,-32)]; R=np.array([[(r*np.cos(t),r*np.sin(t),sh.zd-.3+z) for r,z in prof] for t in a]); parts['driver_envelope']=poly(*closed(R))
for n,m in parts.items():
    q=m.copy(); X=q.points.copy(); q.points=np.c_[X[:,0],-X[:,2],X[:,1]]; q=q.compute_normals(auto_orient_normals=True,consistent_normals=True); q.save(f'stl/{n}.stl'); print(n,'triangles',q.n_cells,'open edges',q.n_open_edges,'volume cm3',round(abs(q.volume)/1e3,1),'bounds',np.round(q.bounds,0))
