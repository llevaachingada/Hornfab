"""CPU-only prospective geometry/config staging. No mesher, solve, or launch."""
import copy, json, sys
from pathlib import Path
import numpy as np
import yaml
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.generators import directional_throat_v5gd_family as F
HERE=Path(__file__).resolve().parent
OUT=ROOT/'examples/typologies/audiohorn_followon_2026-12-09'
src=ROOT/'examples/typologies/home_extension_2026-12-09/xwaist.yaml'
c=yaml.safe_load(src.read_text())
brief=load_config(src).raw['brief']
best=json.loads((ROOT/'runs/20261210T034712Z-screen-b81d1d/best.json').read_text())
base=best['params']['grid']['knobs']
parent=c['generator']['rows']['parent_knobs']
def gen(lip,wrap):
    g=copy.deepcopy(c['generator'])
    if (lip,wrap)!=(parent['g_r_lip_mm'],parent['g_wrap_deg']):
        g['rows']['parent_knobs'].update(g_r_lip_mm=lip,g_wrap_deg=wrap)
        g['rows']['parent_id']='derived_9c5bef58145a_roll_%g_%g'%(lip,wrap)
    return g
def profile(i,z):
    a=i[:np.argmax(i[:,2])+1]
    return np.interp(z,a[:,2],np.hypot(a[:,0],a[:,1]))
def check(g,k):
    i,o,m=F.build(dict(g,knobs=k),brief)
    assert np.all(np.isfinite(i)) and np.all(np.isfinite(o))
    assert np.allclose(np.hypot(i[:,0,0],i[:,0,1]),18)
    p,_,_=F.build(dict(g,knobs={}),brief)
    z=np.array([25,50,75,100,125,150])
    dh=profile(i[0],z)-profile(p[0],z)
    dv=profile(i[-1],z)-profile(p[-1],z)
    assert np.allclose(i[:,0],p[:,0]) and np.allclose(i[:,-1],p[:,-1])
    w=m.get('true_waist',{})
    roll=[round(float(np.max(a[:,2])-a[-1,2]),1) for a in (i[0],i[-1])]
    return {'WHD':[round(m[x],2) for x in ('mouth_w_mm','mouth_h_mm','x_span_mm')], 'H_delta_25_150':dh.round(1).tolist(),'V_delta_25_150':dv.round(1).tolist(),'roll_axial_HV':roll,'waist':{x:w.get(x) for x in ('waist_radius_mm','waist_center_z_mm','recovery_end_z_mm','shape_diagnostics')},'min_clearance':m['min_self_approach_mm']}
orig=gen(parent['g_r_lip_mm'],parent['g_wrap_deg'])
print('archived winner',best['design_hash'],check(orig,base),flush=True)
records=[]
for lip,wrap in [(parent['g_r_lip_mm'],parent['g_wrap_deg']),(24,155),(32,165),(40,175)]:
    g=gen(lip,wrap)
    for u,hold,rec,dep in [(base['g_dt5_waist_u'],base['g_dt5_hold_u'],.55,.15),(.12,.08,.68,.32),(.16,.10,.82,.40),(.20,.14,.85,.45),(.12,.055,.9,.23)]:
        k=dict(base,g_dt5_waist_u=u,g_dt5_hold_u=hold,g_dt5_recovery_frac=rec,g_dt5_depth_frac=dep,g_dt5_onset_frac=.12,g_dt5_v_relief_mm=.8,g_dt5_diagonal_mm=-.7)
        try:
            m=check(g,k)
            print('PASS',lip,wrap,u,hold,rec,dep,m,flush=True)
            records.append(dict(lip=lip,wrap=wrap,k=k,meta=m))
        except Exception as e:
            print('REFUSED',lip,wrap,u,hold,rec,dep,str(e),flush=True)
(HERE/'geometry_candidates.json').write_text(json.dumps(records,indent=2))
