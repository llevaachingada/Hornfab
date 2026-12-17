"""CPU-only archive analysis. No geometry creation, solver, mesh or score mutations."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
import json,gzip,math,collections,pathlib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import mean_absolute_error
ROOT=pathlib.Path(__file__).resolve().parents[2]; OUT=pathlib.Path(__file__).parent
D=ROOT/'scratch/qd_archive_2026-12-16/descriptors.jsonl.gz'
L=ROOT/'scratch/qd_archive_2026-12-16_v2/census_ledger.jsonl.gz'
def read(p):
 with gzip.open(p,'rt',encoding='utf-8') as f:
  for line in f: yield json.loads(line)
ds={r['key']:r for r in read(D) if r['status']=='ok'}
print('descriptor keys',len(ds),flush=True)
ledger={r['key']:r for r in read(L) if r['key'] in ds}
print('ledger join',len(ledger),flush=True)
reject=collections.Counter(); rows=[]; seen=set()
def fixed(p,z,k): 
 a=p['fixed_z'][str(float(z))]
 if not a['supported']: raise ValueError('fixed_z unsupported')
 return float(a[k])
def crossing(p, r, ratio):
 x=np.array(p['z_mm']); y=np.array(p['halfwidth_mm'])/r
 ids=np.flatnonzero(y>=ratio)
 if len(ids)==0 or ids[0]==0: raise ValueError('crossing unavailable')
 i=ids[0]; return float(x[i-1]+(x[i]-x[i-1])*(ratio-y[i-1])/(y[i]-y[i-1]))
for key,l in ledger.items():
 d=ds[key]; g=d['descriptor']; p=g['planes']
 try:
  if l.get('cohort_flag') or l.get('quarantined') or l.get('response_conflict') or l.get('dup_of'): raise ValueError('flagged or duplicate')
  if l.get('profile')!='80x50': raise ValueError('not 80x50')
  if l.get('distance_m')!=10.0 or l.get('features_meta',{}).get('source_motion')!='normal': raise ValueError('source/distance')
  if l.get('features_meta',{}).get('size',{}).get('scope')!='freestanding_solve_domain': raise ValueError('mount')
  if '20261216' in key and float(g.get('wall_thickness_mm') or 0)>=6: raise ValueError('Dec16 thick shell risk')
  r=float(l['driver_exit_radius_mm'])
  if not 10<=r<=26 or abs(float(p['h']['halfwidth_mm'][0])-r)>.25 or abs(float(p['v']['halfwidth_mm'][0])-r)>.25: raise ValueError('exit mismatch')
  ident=l.get('physical_id') or l.get('response_digest')
  if not ident or ident in seen: raise ValueError('physical duplicate')
  m=l['metrics_indexed']; wh=m['w1_h']; wv=m['w1_v']
  if wh['status']!='valid' or wv['status']!='valid': raise ValueError('W1 unsupported')
  # Retain all valid angles, not only historical winners.
  with np.load(ROOT/key/'response.npz',allow_pickle=False) as a:
   f=a['freqs_hz']; z=a['z_throat']
  if not (len(f)==len(z) and np.isfinite(f).all() and np.isfinite(z).all() and np.all(np.diff(f)>0) and f[0]<=700 and f[-1]>=1000): raise ValueError('impedance support')
  if np.any(z.real<0): raise ValueError('negative R')
  ff=np.geomspace(700,1000,65); x=np.log(f); xx=np.log(ff)
  zz=np.interp(xx,x,z.real)+1j*np.interp(xx,x,z.imag)
  mismatch=abs((zz-1)/(zz+1))**2
  band=np.where((f>=700)&(f<=1000))[0]
  gap=float(np.max(np.diff(np.log2(f))[np.where((f[:-1]<1000)&(f[1:]>700))[0]]))
  h=p['h']; v=p['v']; rw=lambda q,t:fixed(q,t,'halfwidth_mm')
  ang=lambda q,t:fixed(q,t,'wall_angle_deg')
  row=dict(key=key,run=l['run'],hash=l['design_hash'],family=d.get('generator_type') or g.get('generator_type') or d['family'],config=l.get('t_config_name'),grid=l['grid'],tier=l['tier'],radius=r,W=g['mouth_width_mm'],H=g['mouth_height_mm'],D=g['depth_mm'],hm=wh['mean_deg'],vm=wv['mean_deg'],hr=wh['rms_deg'],vr=wv['rms_deg'],h8=wh['bin_widths_deg'][-1],v8=wv['bin_widths_deg'][-1],R700=zz[0].real,R900=np.interp(np.log(900),x,z.real),R1000=zz[-1].real,X900=np.interp(np.log(900),x,z.imag),M=float(np.trapezoid(mismatch,x=xx)/(xx[-1]-xx[0])),native=len(band),gap=gap,h15=crossing(h,r,1.5),v15=crossing(v,r,1.5),h2=crossing(h,r,2),v2=crossing(v,r,2),hmin=min([1]+[rw(h,t)/r for t in (5,10,20,30,40,55,70)]),vmin=min([1]+[rw(v,t)/r for t in (5,10,20,30,40,55,70)]),h10=ang(h,10),v10=ang(v,10),h30=ang(h,30),v30=ang(v,30),h55=ang(h,55),v55=ang(v,55),area_proxy20=rw(h,20)*rw(v,20)/r**2,area_proxy40=rw(h,40)*rw(v,40)/r**2,aspect20=rw(h,20)/rw(v,20),aspect40=rw(h,40)/rw(v,40))
  # proxy area is ellipse-equivalent meridional product, not actual cross-section area
  row['angle_miss']=max(0,75-row['hm'],row['hm']-85)+max(0,45-row['vm'],row['vm']-55)
  row['worst_rms']=max(row['hr'],row['vr'])
  hf=m.get('hf_8_127',{}).get('h',{})
  row['hfmin']=hf.get('min_deg') if hf.get('status')=='valid' and hf.get('n_bins',0)>=3 and m.get('freq_max_hz',0)>=12690 else None
  rows.append(row); seen.add(ident)
 except (ValueError,KeyError,TypeError,FileNotFoundError,OSError,IndexError) as e: reject[str(e) if isinstance(e,ValueError) else type(e).__name__]+=1
df=pd.DataFrame(rows); df.to_csv(OUT/'archive_rows.csv',index=False)
print('eligible',len(df),'reject',reject,flush=True)
features=['D','W','H','h15','v15','h2','v2','hmin','vmin','h10','v10','h30','v30','h55','v55','area_proxy20','area_proxy40','aspect20','aspect40']
targets=['M','R900','h8','v8','hr','vr']
def clean(v): return None if not np.isfinite(v) else round(float(v),4)
summary={'descriptor_rows':len(ds),'joined':len(ledger),'eligible':len(df),'exclusions':dict(reject),'cohorts':[],'within_run':[],'models':[],'matched':[]}
for (r,tier,grid),sub in df.groupby(['radius','tier','grid']):
 if len(sub)<15: continue
 stats={'radius':r,'tier':tier,'grid':grid,'n':len(sub),'runs':sub.run.nunique(),'families':sub.family.value_counts().to_dict(),'native_bins':sub.native.value_counts().to_dict(),'median_gap_oct':clean(sub.gap.median())}
 stats['correlations']={x:{y:clean(spearmanr(sub[x],sub[y]).statistic) for y in targets} for x in features if sub[x].nunique()>1}
 # Descriptive comparison, not a hard gate; both H/V means and wobble reported.
 good=sub[(sub.angle_miss==0)&(sub.worst_rms<=5)]
 stats['soft_reference_n']=len(good)
 stats['soft_reference_medians']={k:clean(good[k].median()) for k in ['M','R900','hr','vr','h8','v8','D','h15','v15']} if len(good) else {}
 stats['best_examples']=good.nsmallest(5,'M')[['hash','run','family','M','R900','X900','hm','vm','hr','vr','h8','v8','D','h15','v15']].to_dict('records')
 summary['cohorts'].append(stats)
 for run, s in sub.groupby('run'):
  if len(s)<15: continue
  for feature in features:
   if s[feature].nunique()<5: continue
   vals={y:clean(spearmanr(s[feature],s[y]).statistic) for y in targets if s[y].nunique()>1}
   summary['within_run'].append(dict(run=run,family=s.family.iloc[0],radius=r,grid=grid,n=len(s),feature=feature,span=clean(s[feature].max()-s[feature].min()),rho=vals))
 # Leave-run-out compare size-only vs shape; exclude near duplicate runs not guaranteed independent lineages
 if len(sub)>=100 and sub.run.nunique()>=5:
  for target in ['M','h8','v8']:
   for name,fs in [('size',['W','H','D']),('shape',features)]:
    scores=[]
    for tr,te in GroupKFold(n_splits=min(5,sub.run.nunique())).split(sub,groups=sub.run):
     train=sub.iloc[tr]; test=sub.iloc[te]
     mod=HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=12,min_samples_leaf=15,l2_regularization=1,random_state=0)
     mod.fit(train[fs],train[target]); pred=mod.predict(test[fs])
     scores.append((len(te),mean_absolute_error(test[target],pred),mean_absolute_error(test[target],np.repeat(train[target].median(),len(te)))))
    summary['models'].append(dict(radius=r,tier=tier,grid=grid,n=len(sub),target=target,model=name,MAE=clean(np.average([a[1] for a in scores],weights=[a[0] for a in scores])),median_baseline=clean(np.average([a[2] for a in scores],weights=[a[0] for a in scores]))))
# Matched observational contrasts in same run, fixed source/grid. Match W,H,D within 5%, other-plane expansion within 15%; compare >=20% expansion-length difference.
for feat,other in [('h15','v15'),('v15','h15')]:
 for run,s in df.groupby('run'):
  if len(s)<15: continue
  s=s.sort_values(feat).reset_index(drop=True); used=set()
  for i,a in s.iterrows():
   if i in used: continue
   b=s.iloc[i+1:]; b=b[~b.index.isin(used)]
   b=b[(b.radius==a.radius)&(b.grid==a.grid)&(b.tier==a.tier)&(b.family==a.family)&(b[feat]>=1.2*a[feat])]
   if len(b)==0: continue
   delta=abs(b[['W','H','D',other]]/a[['W','H','D',other]].astype(float)-1)
   b=b[(delta[['W','H','D']].max(axis=1)<=.05)&(delta[other]<=.15)]
   if len(b)==0: continue
   j=delta.loc[b.index].sum(axis=1).idxmin(); c=s.loc[j]; used.update((i,j))
   summary['matched'].append(dict(feature=feat,run=run,radius=a.radius,grid=a.grid,family=a.family,short=a['hash'],long=c['hash'],short_mm=a[feat],long_mm=c[feat],**{'delta_'+k:float(c[k]-a[k]) for k in ['M','R900','h8','v8','hr','vr','hm','vm']}))
json.dump(summary,open(OUT/'summary.json','w'),indent=2,default=str)
print('cohorts',[(s['radius'],s['tier'],s['grid'],s['n'],s['runs'],s['soft_reference_n']) for s in summary['cohorts']],flush=True)
print('models',summary['models'],flush=True)
print('matched',len(summary['matched']),flush=True)
print('DONE',flush=True)
