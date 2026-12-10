"""Stage a separate held night; no launch, no live queue edit."""
import copy,json,sys
from pathlib import Path
import numpy as np
import yaml
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.generators import directional_throat_v5gd_family as F
HERE=Path(__file__).resolve().parent
OUT=ROOT/'examples/typologies/audiohorn_followon_2026-12-09'
OUT.mkdir(exist_ok=True)
src=ROOT/'examples/typologies/home_extension_2026-12-09/xwaist.yaml'
c=yaml.safe_load(src.read_text())
brief=load_config(src).raw['brief']
best=json.loads((ROOT/'runs/20261210T034712Z-screen-b81d1d/best.json').read_text())
base=best['params']['grid']['knobs']
long=dict(base,g_dt5_waist_u=.12,g_dt5_hold_u=.08,g_dt5_recovery_frac=.68,g_dt5_depth_frac=.32,g_dt5_onset_frac=.12,g_dt5_v_relief_mm=.8,g_dt5_diagonal_mm=-.7)
env=dict(HORNLAB_GPU_LOCK='refuse',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
jobs=[]
def write(name,lip,wrap,k,search=False):
    q=copy.deepcopy(c)
    q.update(name='audiohorn_followon_'+name,description='Original X-inspired experiment; frozen 4ce8ce0fb997 lineage, not a replica.')
    p=q['generator']['rows']['parent_knobs']
    if (lip,wrap)!=(p['g_r_lip_mm'],p['g_wrap_deg']):
        p.update(g_r_lip_mm=lip,g_wrap_deg=wrap)
        q['generator']['rows']['parent_id']='derived_9c5bef58145a_roll_%g_%g'%(lip,wrap)
    q['seed_params']=k
    q['bounds']={key:dict(lo=v,hi=v,search=False) for key,v in k.items()}
    if search:
        for key,lo,hi in [('depth_frac',.23,.40),('waist_u',.085,.155),('hold_u',.045,.10),('recovery_frac',.52,.82),('crest_radius_mm',3.175,6.5),('shoulder_deg',31,42),('v_relief_mm',.3,1.5)]:
            q['bounds']['g_dt5_'+key]=dict(lo=lo,hi=hi,search=True)
        q['search'].update(budget=60,max_attempts=180,sigma0=.12,seed=121001 if lip<20 else 121002)
    else:
        q['search'].update(budget=1,max_attempts=3)
    path=OUT/(name+'.yaml')
    path.write_text(yaml.safe_dump(q,sort_keys=False),encoding='utf-8')
    cfg=load_config(path)
    i,o,m=F.build(dict(q['generator'],knobs=k),brief)
    assert np.allclose(np.hypot(i[:,0,0],i[:,0,1]),18)
    w=m['true_waist']
    print(name,'resolved',m['mouth_w_mm'],m['mouth_h_mm'],m['x_span_mm'],'waist',w['waist_radius_mm'],'recovery',w['recovery_end_z_mm'],flush=True)
    rel=path.relative_to(ROOT).as_posix()
    if search:
        jobs.append(dict(id=name,kind='search',config=rel,mode='screen',budget=60,timeout_s=4200,env=env))
    else:
        jobs.append(dict(id=name,kind='command',timeout_s=600,env=env,argv=['.venv/Scripts/hornlab-search.exe','run','--config',rel,'--mode','screen']))
p=c['generator']['rows']['parent_knobs']; l=p['g_r_lip_mm']; r=p['g_wrap_deg']
write('control',l,r,base)
write('long',l,r,long)
write('roll24_only',24,155,base)
write('long_roll24',24,155,long)
write('long_roll32',32,165,long)
# The held night contains diagnostic comparisons only. Separate continuation is dry-run validated but not auto-chained.
def night(name,entries):
    (HERE/(name+'.yaml')).write_text(yaml.safe_dump(dict(night='audiohorn_followon_'+name+'_2026-12-09',lane='gpu',watchdog=dict(no_gain_valid=0,stall_valid=0,min_attempts=50,refusal_max=.45),jobs=entries),sort_keys=False))
night('pilot',jobs[:])
jobs.clear()
write('cma_long',l,r,long,True)
write('cma_long_roll24',24,155,long,True)
night('conditional_cma',jobs[:])
