import json
from pathlib import Path
import numpy as np
import pandas as pd
from asym_x08_search import arms
from best220 import Best, MAIN

out=Path(__file__).resolve().parents[1]/'data/xo220/replay_x08_fixed.json'
df=pd.read_csv(out.parent/'asym_x08_p70.csv')
v=df[(df['case']=='X08 220/+70 E1_D80') & (df.fx_target==900) & (df.sym_tol<=6.1) & (abs(df.fx/df.fx_target-1)<.025) & (df.loss_w<=6)]
r=v.loc[v.L_mean.idxmin()]
p={k: (str(r[k]) if k in ('sh','sw') else float(r[k])) for k in ('fh','fw','sh','sw','pol','fref','delay','gain')}
base=Best(str(MAIN['X08 220/+70']))
from copy import copy
from hashlib import sha256
e1=copy(base)
sources={}
for label,path,c in [('baseline',MAIN['X08 220/+70'],base),('E1',arms()['X08 220/+70 E1_D80'],e1)]:
 path=Path(path)
 meta=json.loads((path/'case.json').read_text())
 assert sha256((path/'fields.npz').read_bytes()).hexdigest()==meta['fields_sha256']
 sources[label]={k:meta[k] for k in ('fields_sha256','drive','frame_origin_m','horn_translation_m','distance_m','tag_areas_m2','design_hash','grid_id')}
 z=np.load(path/'fields.npz')
 assert np.allclose(z['freqs_hz'],base.f) and np.allclose(z['angles_deg'],base.deg)
 # Use each case's actual signed vertical cuts. No symmetric HF splice or translation.
 def channel(tag):
  v=z['pressure'][:,list(z['channel_tags']).index(tag),1].conj()
  return v
 if label=='baseline':
  np.testing.assert_allclose(channel(2),base.H[:,base.allv])
  np.testing.assert_allclose(channel(3),base.W[:,base.allv])
 c.H,c.W=channel(2),channel(3)
 c.on=int(np.argmin(abs(c.deg)))
 c.allv=np.arange(len(c.deg))
assert all(sources['baseline'][k]==sources['E1'][k] for k in ('drive','distance_m','grid_id'))
assert np.array_equal(base.f,e1.f) and np.allclose(base.deg,e1.deg)
# Freeze actual complex coefficients, including normalizations, derived from E1.
h,w=e1.filt(p,e1.f)
fx=float(r.fx); k=(base.f>=fx/2)&(base.f<=2*fx)
results={}
for name,c in [('baseline',base),('E1',e1)]:
 t=c.H*h[:,None]+c.W*w[:,None]
 levels=20*np.log10(np.maximum(abs(t[k][:,c.allv])/abs(t[k][:,[c.on]]),1e-15))
 def minimum(mask):
  ids=np.flatnonzero(mask); z=levels[:,ids]; i,j=np.unravel_index(np.argmin(z),z.shape)
  return {'relative_db':float(z[i,j]),'frequency_hz':float(c.f[k][i]),'angle_deg':float(c.deg[ids[j]])}
 results[name]={'within_20':minimum(abs(c.deg)<=20.001),'outside_20_to_90':minimum((abs(c.deg)>20.001)&(abs(c.deg)<=90.001)),'negative_20':minimum((c.deg>=-20.001)&(c.deg<0)),'positive_20':minimum((c.deg>0)&(c.deg<=20.001)),'acoustic_crossing_hz':float(c.crossing(c.H*h[:,None],c.W*w[:,None],fx))}
res={'note':'CPU replay; same complex filters including E1 normalization on both cases; nominal, relative to on-axis at each frequency, sampled vertical directions, fx/2 to 2fx. No refit. Existing Arm substitutes installed fields into +80 context; standalone upper band not used here. Basis calibration and source area identity unverified.','filter_source':'E1 best valid target 900 row, asym_x08_p70.csv','filter':p,'reference_crossing_hz':fx,'frequency_samples_hz':base.f[k].tolist(),'vertical_angles_deg':base.deg.tolist(),'results':results}
res['sources']=sources
res['note']='Fixed E1 filters, same normalization. Each case uses its own installed vertical cuts and observation origin. Relative to its axis at each frequency. Ideal acceleration, no real-driver calibration or full-band synthesis.'
for name,c in [('baseline',base),('E1',e1)]:
 trials=[]
 for delay in np.linspace(-.05,.05,5):
  for gain in np.linspace(-.5,.5,5):
   total=c.H*(h*10**(gain/20))[:,None]+c.W*(w*np.exp(-2j*np.pi*c.f*delay*.001))[:,None]
   levels=20*np.log10(np.maximum(abs(total[k])/abs(total[k][:,[c.on]]),1e-15))
   trials.append(dict(minimum(abs(c.deg)<=20.001),delay_ms=delay,gain_db=gain))
 results[name]['worst_25_within_20']=min(trials,key=lambda x:x['relative_db'])
out.write_text(json.dumps(res,indent=2)); print(json.dumps(res['results'],indent=2)); print('filter',p,'reference',fx)

