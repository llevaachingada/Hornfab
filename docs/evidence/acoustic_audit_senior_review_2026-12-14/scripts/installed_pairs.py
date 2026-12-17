import sys,json,numpy as np,collections
sys.path.insert(0,'.')
from hornlab_search.system import speaker_score as ss
from hornlab_search.system.score import flag_off_axis_cancellation as flag
from scipy.stats import spearmanr
S=[s for s in json.load(open(r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/scores.json')) if 'l' in s]
# 10/12 pairs
L={s['case']:s for s in S}
d10=[]
for c,s in L.items():
    if c.endswith('__10in') and c[:-4]+'12in' in L:
        t=L[c[:-4]+'12in']; d10.append((c.split('/')[-1],round(t['l']-s['l'],4),round(t['diag']['driver_spacing_mm']['vertical_mm']-s['diag']['driver_spacing_mm']['vertical_mm'],1)))
print('pairs',len(d10),'12in better:',[x for x in d10 if x[1]<0]); print(sorted(d10,key=lambda x:x[1]))
print('choice fc counts',collections.Counter((s['choice'].split('xo_hz=')[1].split(',')[0],s['choice'].split("type='")[1][:3]) for s in S))
rec='6fb3054c3a3f 5fe365795748 ad0f100fd1c8 0e53d881a4a2 2ce83d8cfd0d e914a2d42736 29c776e4f4f4 d3c79e648fd3'.split()
def r(s): return next((h for h in rec if h in s['case']),None)
for s in S:
    if r(s) or 'a6b3' in s['case'] or 'ffef' in s['case'] or 'HOME-A' in s['case'] or 'FAV-009' in s['case']:
        d=s['diag']; a=d['at_700']; b=d['delay_rule']['best_free_delay']; print(s['case'].split('/')[-1],round(s['l'],4),'@700',round(a['l_spk'],4),a['crossover_type'],'free',{k:(round(v,4) if isinstance(v,float) else v) for k,v in b.items() if k!='note'},'inst-only',s['terms'].get('l_spk_installed_only'),{k:round(s['terms'][k],3) for k in('nbd_on','nbd_pir','r_pir') if k in s['terms']})
f=[(s['l'],s['diag']['at_700']['l_spk']) for s in S]; print('700 better than selected in',sum(b<a for a,b in f),'of',len(f))
e=[s for s in S if s['case'].startswith(('campaign','home_next')) and 'pose' not in s['case'] and s['case'].endswith('12in')]
def col(fn): return [fn(s) for s in e]
l=col(lambda s:s['l'])
for n,fn in {'F':lambda s:s['diag']['f_fitness'],'W1 worst':lambda s:max(s['diag']['w1']['w1_h_rms_deg'],s['diag']['w1']['w1_v_rms_deg']),'vert spacing':lambda s:-s['diag']['driver_spacing_mm']['vertical_mm'],'axial':lambda s:abs(s['diag']['driver_spacing_mm']['axial_mm']),'driver dist':lambda s:s['diag']['driver_spacing_mm']['driver_distance_mm'],'h mean':lambda s:s['diag']['w1']['w1_h_mean_deg'],'v mean':lambda s:s['diag']['w1']['w1_v_mean_deg']}.items():
    for lab,sel in(('all',lambda s:True),('F<1',lambda s:s['diag']['f_fitness']<1)):
        x=[(fn(s),s['l']) for s in e if sel(s)]; q=spearmanr(*zip(*x)); print(n,lab,len(x),'rho %.2f p %.3f'%(q.statistic,q.pvalue))
