"""Area-fraction-guided HF950 vane prototype on an existing native wall mesh.
Gunness US4685532: preserve relative passage area, adapt 2 vanes to 3.
No claim of OEM leading edges or acoustics. Finite-thickness, CAD only.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
from scipy.optimize import brentq
from build123d import Face, Wire, loft, Compound, export_step, export_stl, import_step
from tools.cad.hf950_v2_vane_prototype import load_wall,ray_x

PHI=np.linspace(0,np.pi/2,361)
D=np.stack([np.cos(PHI),np.sin(PHI)],axis=1)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def outline(tri,z):
    ts=tri[(tri[:,:,2].min(1)<z)&(tri[:,:,2].max(1)>z)]
    seg=[]
    for t in ts:
        xy=[]
        for i,j in ((0,1),(1,2),(2,0)):
            a,b=t[i],t[j]
            if (a[2]-z)*(b[2]-z)<0:
                xy.append((a+(b-a)*(z-a[2])/(b[2]-a[2]))[:2])
        if len(xy)==2:seg.append(xy)
    s=np.array(seg);a=s[:,0];v=s[:,1]-a
    with np.errstate(divide='ignore',invalid='ignore'):
        den=cross(D[:,None,:],v[None,:,:])
        t=cross(a,v)[None,:]/den
        u=cross(a[None,:,:],D[:,None,:])/den
    t[(u<-1e-7)|(u>1+1e-7)|(t<=0)|~np.isfinite(t)]=np.inf
    r=t.min(axis=1)
    if not np.isfinite(r).all():raise ValueError(f'no inner contour at {z}')
    return np.vstack([[0.,0.],D*r[:,None]])

def below(poly,y):
    # Convex or nonconvex simple quadrant polygon, clipped to horizontal half-plane.
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        ia=a[1]<=y; ib=b[1]<=y
        if ia:out.append(a)
        if ia!=ib:out.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
    if len(out)<3:return 0.
    q=np.array(out)
    return abs(float(np.sum(cross(q,np.roll(q,-1,axis=0)))))/2

def fractions(poly,y,tc,to):
    hi=float(poly[:,1].max())
    if not tc/2<y-to/2<y+to/2<hi:return None
    c=below(poly,y-to/2)-below(poly,tc/2)
    o=below(poly,hi)-below(poly,y+to/2)
    return c/(c+o),2*c,2*o

def vane(tri,schedule):
    sections=[];evidence=[]
    for z,y,t in schedule:
        with np.errstate(invalid='ignore'):
            samples=[ray_x(tri,y+t*d,z) for d in (-.5,0,.5)]
        w=max(a for a,b in samples)+.6
        outer=min(b for a,b in samples)
        if w>=outer-.15:raise ValueError(f'outside shell at {z}, {y}')
        sections.append(Face(Wire.make_polygon([(-w,y-t/2,z),(w,y-t/2,z),(w,y+t/2,z),(-w,y+t/2,z)])))
        evidence.append([float(z),float(y),float(t),float(w),float(outer)])
    part=loft(sections,ruled=True)
    if not part.is_valid or part.volume<=0:raise ValueError('invalid vane')
    return part,evidence

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mesh',required=True);p.add_argument('--out',required=True);p.add_argument('--wall-step')
    p.add_argument('--outer-start',type=float,default=30.);p.add_argument('--center-start',type=float,default=12.);a=p.parse_args()
    tri=load_wall(a.mesh);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    end=117.; target=fractions(outline(tri,end),29.85,3.5,1.5)[0]
    def tc(z):return 1.5+2*min(1.,(z-a.center_start)/12)
    rows=[];outer=[]
    for z in np.linspace(a.outer_start,end,37):
        poly=outline(tri,z);v=float(poly[:,1].max());t=tc(z)
        y=brentq(lambda yy:fractions(poly,yy,t,1.5)[0]-target,t/2+.75001,v-.75001)
        q,c,o=fractions(poly,y,t,1.5);fixed=fractions(poly,29.85,t,1.5)
        rows.append({'z_mm':float(z),'y_mm':float(y),'inner_fraction_of_half_open_area':float(q),'inner_cell_area_mm2':float(c),'outer_cell_area_mm2':float(o),'fixed_v2_offset_fraction':None if fixed is None else float(fixed[0])})
        outer.append([z,y,1.5])
    center=[[z,0.,tc(z)] for z in np.linspace(a.center_start,end,37)]
    parts=[];meta={'target_inner_fraction':target,'tip_y_mm':29.85,'central_start_mm':a.center_start,'outer_start_mm':a.outer_start,'end_mm':end,'rows':rows,'caveat':'Sectional area ratios, not equal phase or equal acoustic power. Leading edges and physical thickness are hypotheses. Same tip as photo fit. No acoustic adapter.'}
    for k,ss in [('center',center),('outer_positive',outer),('outer_negative',[[z,-y,t] for z,y,t in outer])]:
        v,ev=vane(tri,ss);parts.append(v);meta[k]={'volume_mm3':v.volume,'z_y_thickness_halfspan_outer_mm':ev}
    fins=Compound(children=parts)
    assert export_step(fins,out/'hf950_v3_area_guided_vanes.step')
    assert export_stl(fins,out/'hf950_v3_area_guided_vanes.stl',tolerance=.08,angular_tolerance=.1)
    if a.wall_step:
        fused=import_step(a.wall_step).fuse(*parts)
        meta['fused_valid']=bool(fused.is_valid);meta['fused_solid_count']=len(fused.solids())
        if not fused.is_valid or len(fused.solids())!=1:raise ValueError('invalid fused shell')
        assert export_step(fused,out/'hf950_v3_area_guided_shell.step')
    (out/'V3_VANE_AREA_VALIDATION.json').write_text(json.dumps(meta,indent=2))
    print('area target',target,'outer offset start',rows[0]['y_mm'],'end',rows[-1]['y_mm'],'maximum area ratio error',max(abs(r['inner_fraction_of_half_open_area']-target) for r in rows),flush=True)
    print('fixed offset valid',sum(r['fixed_v2_offset_fraction'] is not None for r in rows),'/',len(rows),flush=True)
if __name__=='__main__':main()
