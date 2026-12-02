"""HF950 termination experiment. Existing FREEFORM evaluator + GRID adapter.
Fixed geometry diagnostic, not registered CMA family; no change to V5 or active search.
Uses narrow-axis H, long-axis V. All dimensions mm. See TERMINATION_STUDY.md.
"""
from pathlib import Path
from dataclasses import replace
import json,copy,math
import numpy as np
import yaml,meshio
from hornlab_mesher.freeform import build_freeform_geometry
from hornlab_search.config import load_config,mesh_spec
from hornlab_search.design.generators.grid import grid_outer_points
from hornlab_search.mesh.grid_build import build_grid_mesh
from hornlab_search.design.space import DesignSpace
from tools.geometry.hf950_v3_law_bank import BASE,DOC
P=Path('runs/rcf_hf950_reconstruction_2026-12-01/termination_v1')
JOIN=200.; DZ=10.; T=2.5
def make_rows(geom,phi,kind,roll_r=18.):
    # preserve original analytic FREEFORM through join; same axial stations
    L=geom.length_mm
    z=np.linspace(0,L if kind=='control' else JOIN,101)
    rho=np.stack([geom.cross_section_radius(phi,zz/L) for zz in z],axis=1)
    def pack(r,zz):
        return np.stack([r*np.cos(phi[:,None]),r*np.sin(phi[:,None]),np.broadcast_to(zz,r.shape)],axis=-1)
    if kind=='control':return pack(rho,z)
    last=rho[:,-1]
    slope=(last-geom.cross_section_radius(phi,(JOIN-.01)/L))/.01
    if np.any(slope<=0):raise ValueError('terminal slopes must open')
    # C1 tangent-matched quadratic z(r), zero axial slope at flat baffle.
    # Shared z end plane. dr=2*dz*dr/dz at the attachment.
    u=np.linspace(0,1,25)[1:]
    rad=last[:,None]+(2*DZ*slope)[:,None]*u
    zz=JOIN+DZ*(2*u-u*u)
    rows=np.concatenate([pack(rho,z),pack(rad,zz)],axis=1)
    if kind=='roll':
        # all-azimuth circular return, start at flat tangent, end 210 deg
        th=np.deg2rad(np.linspace(90,210,37)[1:])
        rr=rad[:,-1,None]+roll_r*(-np.cos(th))
        zz=JOIN+DZ+roll_r*(np.sin(th)-1)
        rows=np.concatenate([rows,pack(rr,zz)],axis=1)
    # exact seam planes
    return rows
def main():
    b=yaml.safe_load((BASE/'hf950_v5_native_cma50_xo900.yaml').read_text())
    seed=yaml.safe_load((BASE/'hf950_v5_flare6.yaml').read_text())['seed_params']
    geom=build_freeform_geometry(seed)
    # Full cabinet asymmetric top/bottom: use half about yz, not quarter.
    # Matched free control/rolled use half too. Small pilot through 4k for cabinet cost.
    phi=np.linspace(-np.pi/2,np.pi/2,73)
    result={}
    for name,kind,W,H,D,R in [
        ('free_control','control',340,310,280,18),
        ('cab10','flat',340,650,350,18),
        ('cab12','flat',380,730,380,18),
        ('free_roll18','roll',380,340,280,18),
        ('free_roll28','roll',400,370,280,28)]:
        d=copy.deepcopy(b);d['name']='hf950_term_'+name
        d['description']='Fixed termination diagnostic, same V5 feeder; prebuilt GRID geometry, no woofer radiation, no ribs.'
        d['seed_params']=copy.deepcopy(seed);d['bounds']={'wall_thickness_mm':{'lo':T,'hi':T,'search':False}}
        d['search']['budget']=1;d['mesh']['quadrants']='14'
        d['solve']['backend']='beat_cpu'
        d['solve'].pop('cuda_fused',None)
        # same explicitly set screen frequency grid for all; reduce max f for half/cabinet first.
        d['solve']['freq_grid']={'lo_hz':500.,'hi_hz':4000.,'points_per_octave':4}
        for e in [d['brief']['envelope']]:
            e.update(max_mouth_w_mm=float(W),max_mouth_h_mm=float(H),max_depth_mm=float(D))
        p=P/name;p.mkdir(parents=True,exist_ok=True)
        try:
            inner=make_rows(geom,phi,kind,R)
            inner[0,:,0]=0.;inner[-1,:,0]=0.
            mouth=inner[:,-1,:]
            w=2*mouth[:,0].max();h=mouth[:,1].max()-mouth[:,1].min()
            if kind=='flat':
                side=(W-w)/2;top=25.;bot=H-h-top
                if min(side,top,bot)<=0:raise ValueError('insufficient cabinet margins')
                d['brief']['mounting']={'type':'enclosure','depth_mm':float(D),'margins_mm':{'l':float(side),'r':float(side),'t':top,'b':float(bot)},'edge_mm':18.,'plan':'rounded_rectangle'}
            else:d['brief'].pop('mounting',None)
            cp=p/'config.yaml';cp.write_text(yaml.safe_dump(d,sort_keys=False))
            cfg=load_config(cp)
            payload={'inner_points':inner,'wall_thickness_mm':T,'meta':{'quarter':False,'half_model':True,'row_span':'half','source_auto_angle_deg':2.}}
            if kind!='flat':
                outer=grid_outer_points(inner,T,half=True)
                payload['outer_points']=outer
                np.savez_compressed(p/'surfaces.npz',inner=inner,outer=outer)
            else:np.savez_compressed(p/'surfaces.npz',inner=inner)
            ms=mesh_spec('screen',cfg)
            # original cap remains; never relax it to get a large cabinet through.
            res=build_grid_mesh(payload,ms,p/'mesh.msh',cfg,mode='screen',mounting=cfg.mounting)
            m=meshio.read(p/'mesh.msh');tags=m.get_cell_data('gmsh:physical','triangle')
            assert 2 in tags and 12 not in tags,'invalid source or aperture cap'
            extent=np.ptp(m.points,axis=0)*1000;extent[0]*=2
            result[name]={'status':'passed','bbox_mm':extent.tolist(),'mouth_end_width_height_mm':[float(w),float(h)],'n_nodes':len(m.points),'tags':np.unique(tags).tolist(),'mesh':str(p/'mesh.msh'),'config':str(cp),'mounting':cfg.mounting}
        except Exception as e:result[name]={'status':'refused','error':f'{type(e).__name__}: {e}'}
        print(name,result[name],flush=True)
        (P/'manifest.json').write_text(json.dumps(result,indent=2))
    (DOC/'TERMINATION_GEOMETRY_VALIDATION.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
