"""HF950 v2 research CAD: finite-thickness vane solids fitted to the native wall mesh.

Geometry-only preview, no source tags or BEM integration. The wall is still the
native FREEFORM recipe. Axial vane start and thickness profile are hypotheses.
The 3D vane exit plane is constrained by the front DXF and calibrated photo.
All mm. Do not use the emitted STEP/STL as a solved acoustic model.
"""
from pathlib import Path
import argparse, json
import numpy as np
from build123d import Face, Wire, loft, Compound, export_step, export_stl, import_step

def load_wall(path):
    lines=Path(path).read_text().splitlines()
    i=lines.index('$Nodes'); n=int(lines[i+1])
    points=np.array([list(map(float,l.split()[1:4])) for l in lines[i+2:i+2+n]])*1000
    lookup={int(l.split()[0]):j for j,l in enumerate(lines[i+2:i+2+n])}
    i=lines.index('$Elements'); n=int(lines[i+1]); faces=[]
    for l in lines[i+2:i+2+n]:
        q=list(map(int,l.split()))
        if q[1]==2 and q[3]==1: faces.append([lookup[x] for x in q[3+q[2]:]])
    return points[np.array(faces)]

def ray_x(tri,y,z):
    # Intersect a line parallel to X with quarter-domain triangles. No remeshing.
    y=max(abs(y),1e-5)
    a=tri[:,0]; b=tri[:,1]-a; c=tri[:,2]-a
    den=b[:,1]*c[:,2]-b[:,2]*c[:,1]
    with np.errstate(divide='ignore',invalid='ignore'):
        u=((y-a[:,1])*c[:,2]-(z-a[:,2])*c[:,1])/den
        v=(b[:,1]*(z-a[:,2])-b[:,2]*(y-a[:,1]))/den
        x=a[:,0]+u*b[:,0]+v*c[:,0]
    x=np.sort(x[np.isfinite(x)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(x>0)])
    x=x[np.r_[True,np.diff(x)>1e-5]] if len(x) else x
    if len(x)<2: raise ValueError(f"wall ray y={y}, z={z}: {x}")
    return float(x[0]),float(x[-1])

def blade(tri, center, start, end, tip_thick):
    sections=[]; rows=[]
    for z in np.linspace(start,end,18):
        t=1.5+(tip_thick-1.5)*min(1.,(z-start)/12.)
        samples=[ray_x(tri,center+t*d,z) for d in (-.5,0,.5)]
        width=max(a for a,b in samples)+.6
        outside=min(b for a,b in samples)
        if width>=outside-.15: raise ValueError(f'blade reaches outside wall: {center}, {z}, {width}, {outside}')
        f=Face(Wire.make_polygon([(-width,center-t/2,z),(width,center-t/2,z),(width,center+t/2,z),(-width,center+t/2,z)]))
        sections.append(f);rows.append([float(z),float(width),float(t),float(outside)])
    part=loft(sections,ruled=True)
    if not part.is_valid or part.volume<=0: raise ValueError("invalid vane B-rep")
    return part,rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mesh',required=True);p.add_argument('--out',required=True)
    p.add_argument('--wall-step');p.add_argument('--end',type=float,default=117.)
    p.add_argument('--center-start',type=float,default=12.);p.add_argument('--outer-start',type=float,default=55.)
    p.add_argument('--offset',type=float,default=29.85);p.add_argument('--central-thickness',type=float,default=3.5);p.add_argument('--outer-thickness',type=float,default=1.5)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    tri=load_wall(a.mesh);parts=[];meta={}
    for y in (-a.offset,0.,a.offset):
        part,rows=blade(tri,y,a.center_start if y==0 else a.outer_start,a.end,a.central_thickness if y==0 else a.outer_thickness)
        parts.append(part);meta[str(y)]={'volume_mm3':part.volume,'stations_z_halfspan_thickness_outer_mm':rows}
    fins=Compound(children=parts)
    assert export_step(fins,out/'hf950_v2_vanes.step')
    assert export_stl(fins,out/'hf950_v2_vanes.stl',tolerance=.08,angular_tolerance=.1)
    meta['status']='Three finite-thickness vane solids. Fitted to native mesh rays; not a BEM mesh or verified OEM shape.'
    if a.wall_step:
        wall=import_step(a.wall_step)
        fused=wall.fuse(*parts)
        meta['fused_valid']=bool(fused.is_valid)
        meta['fused_solid_count']=len(fused.solids())
        if not fused.is_valid or len(fused.solids())!=1: raise ValueError('invalid or disconnected fused wall/vane CAD')
        assert export_step(fused,out/'hf950_v2_vaned_shell.step')
    (out/'VANE_CAD_VALIDATION.json').write_text(json.dumps(meta,indent=2))
    print('VANE CAD',[(k,round(v['volume_mm3'],1)) for k,v in meta.items() if isinstance(v,dict)],flush=True)
if __name__=='__main__':main()
