"""Reproduce the additional family, matched-pair and sensitivity tables; CPU only."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
d=pd.read_csv(P/'archive_rows.csv')
s=json.loads((P/'summary.json').read_text())
a=pd.DataFrame(s['matched'])
fam={}
for run,g in d.groupby('run'):
    try:
        j=json.loads((ROOT/g.iloc[0].key/'design.json').read_text(encoding='utf-8'))
        gen=j.get('generator',{})
        fam[run]=gen.get('spec',{}).get('rows',{}).get('type') or gen.get('name') or j.get('family')
    except Exception:
        fam[run]='unknown'
d['kind']=d.run.map(fam)
a['kind']=a.run.map(fam)
d.to_csv(P/'archive_rows_with_kind.csv',index=False)
a.to_csv(P/'matched_pairs.csv',index=False)
b=d.set_index(['run','hash'])
cols=['delta_M','delta_R900','delta_h8','delta_v8','delta_hr','delta_vr','delta_hm','delta_vm']
for k in ['W','H','D','h15','v15','h10','v10']:
    a[k+'_short']=[b.loc[(r,h),k] for r,h in zip(a.run,a.short)]
    a[k+'_long']=[b.loc[(r,h),k] for r,h in zip(a.run,a.long)]
out={'family_counts':d.kind.value_counts().to_dict(),'matched':[]}
for feat,other in [('h15','v15'),('v15','h15')]:
    q=a[a.feature==feat]
    for tol,otol in [(.05,.15),(.03,.10),(.025,.075)]:
        keep=np.ones(len(q),dtype=bool)
        for k,lim in [('W',tol),('H',tol),('D',tol),(other,otol)]:
            keep &= abs(q[k+'_long']/q[k+'_short']-1)<=lim+1e-10
        z=q[keep]; runs=z.groupby('run')[cols].median()
        out['matched'].append(dict(feature=feat,dim_tolerance=tol,other_tolerance=otol,n=len(z),runs=len(runs),medians=z[cols].median().to_dict(),run_medians=runs.median().to_dict(),run_sign_M=int((runs.delta_M<0).sum()),run_sign_H=int((runs.delta_h8>0).sum()),joint_M_H=int(((z.delta_M<0)&(z.delta_h8>0)).sum()),families=z.kind.value_counts().to_dict()))
out['same_run_kind_medians']=a.groupby(['feature','kind'])[cols].median().reset_index().to_dict('records')
g=d[(d.radius==18)&(d.worst_rms<=5)&d.h8.between(75,85)&d.v8.between(45,55)]
out['soft_display_subset_n']=len(g)
out['examples']=g.nsmallest(10,'M').to_dict('records')
(P/'sensitivity.json').write_text(json.dumps(out,indent=2,default=str),encoding='utf-8')
print('Wrote sensitivity.json, matched_pairs.csv, archive_rows_with_kind.csv')
