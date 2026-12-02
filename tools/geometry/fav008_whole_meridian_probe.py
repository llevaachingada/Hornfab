"""Geometry-only E6 whole-meridian reference transfer for FAV008 size. No proprietary reconstruction."""
from pathlib import Path
import copy,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tools.geometry.directional_sculpt_v2 import size_to,solve_waist
from tools.geometry.directional_sculpt_continuous_return import continuous_rows
from hornlab_search.design.generators import grid,lame_shell,sculpted_rosse_family as P
base=json.loads((ROOT/'runs/directional_sculpt_v3_2026-11-28_r2/E6_replay/case.json').read_text())['resolved_spec']
out=ROOT/'scratch/fav008_whole_meridian_v1';out.mkdir(exist_ok=True)
def make(name,rho,plane,pow,ratio,join=65):
    s=copy.deepcopy(base);s.update(n_phi=73,n_core=144,n_ret=64,join_deg=join,front_plane=plane)
    s['return'].update(rho_mm=rho,end_deg=205.,blend_mm=18.)
    s['laws']['a0']['pinch']['pow']=pow
    size_to(s,18,500,390,iters=6)
    solve_waist(s,18,ratio)
    for _ in range(3):
        rows,psi,rec=continuous_rows(s)
        width,height=2*max(rows[0][1]),2*max(rows[-1][1])
        se=s['laws']['R']['superellipse'];se['a']*=500/width;se['b']*=390/height
    rows,psi,rec=continuous_rows(s)
    i,m=grid._build_rows_grid(rows,psi,s['n_core']+s['n_ret'],{'family':'grid','rows_type':'fav008-whole-meridian-probe','source_auto_angle_deg':2.,'wall_thickness_mm':3.},resample=False)
    o,_=lame_shell.offset_quarter_surface(i,3.);gap=P._check_surface(i,o)
    points=np.concatenate((i.reshape(-1,3),o.reshape(-1,3)))
    d=dict(name=name,status='sampled_valid',bbox_mm=[2*float(points[:,0].max()),2*float(points[:,1].max()),float(np.ptp(points[:,2]))],gap=float(gap),H_min=float(min(rows[0][1])),H_min_z=float(rows[0][0][np.argmin(rows[0][1])]),H_return=float(max(rows[0][0])-rows[0][0][-1]),V_return=float(max(rows[-1][0])-rows[-1][0][-1]),spec=s)
    np.savez_compressed(out/(name+'.npz'),inner=i,outer=o);return d
records=[]
for args in [('E6_R42_broad',42.,235.,4.,.82),('E6_R42_fold',42.,235.,8.,.75),('E6_R50_fold',50.,225.,8.,.75),('E6_R50_medium',50.,225.,6.,.82)]:
 try:r=make(*args)
 except Exception as e:r=dict(name=args[0],status='refused',reason=str(e))
 records.append(r);print(json.dumps({k:v for k,v in r.items() if k!='spec'}),flush=True)
(out/'report.json').write_text(json.dumps(records,indent=2))
