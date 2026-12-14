import sys,json,csv,glob,os,math,numpy as np,collections
sys.path.insert(0,'.')
from scipy.stats import spearmanr
from hornlab_search.system import speaker_score as ss
import hornlab_search.system.score as sc
S=[s for s in json.load(open(r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/scores.json')) if 'l' in s]
g=lambda s:(s['diag']['driver_spacing_mm'],s['diag']['f_fitness'],s['l'])
new='6fb3054c3a3f 5fe365795748 ad0f100fd1c8 0e53d881a4a2 2ce83d8cfd0d e914a2d42736 29c776e4f4f4 d3c79e648fd3'.split()
sets={'EPW8 12in F<1':lambda s:s['case'].startswith(('campaign','home_next')) and 'pose' not in s['case'] and s['case'].endswith('12in') and s['diag']['f_fitness']<1,
'EPW8 12in all':lambda s:s['case'].startswith(('campaign','home_next')) and 'pose' not in s['case'] and s['case'].endswith('12in'),
'recent8':lambda s:any(n in s['case'] for n in new),
'EPW8 10in':lambda s:s['case'].startswith(('campaign','home_next')) and s['case'].endswith('10in'),
'EPW6 12in':lambda s:s['case'].startswith('two_way') and s['case'].endswith('12in'),'EPW6 10in':lambda s:s['case'].startswith('two_way') and s['case'].endswith('10in')}
for k,f in sets.items():
    x=[g(s) for s in S if f(s)]
    for n,fn in(('|axial|',lambda a:abs(a[0]['axial_mm'])),('F',lambda a:a[1])):
        q=spearmanr([fn(a) for a in x],[a[2] for a in x]); print(k,n,len(x),'rho %.2f p %.2g'%(q.statistic,q.pvalue))
# SYS-18 at narrower angle sets, reusing the module's own functions
orig=sc.flag_off_axis_cancellation
cap={}
def spy(resp,**k):
    cap['k']=k; return orig(resp,**k)
sc.flag_off_axis_cancellation=spy
tot=collections.Counter(); det={}
_f=ss._installed_system_facts
def facts(inst,p,ch):
    out=_f(inst,p,ch)
    f=np.asarray(inst['freqs'],float);a=np.asarray(inst['angles'],float);v=np.asarray(inst['obs'].vertical);h=np.asarray(inst['obs'].horizontal)
    db=20*np.log10(np.maximum(abs(p)/2e-5,1e-30)); i0=int(inst['i0'])
    for A in(10,15,20,25,30,40):
        ang=[x for x in a if 0<abs(x)<=A]; R={'on_axis':db[:,h[i0]]}; R.update({f'v{int(x)}':db[:,v[int(np.argmin(abs(a-x)))]] for x in ang})
        q=orig(R,on_axis_key='on_axis',off_axis_keys=[k for k in R if k!='on_axis'],freqs_hz=f,xo_hz=float(ch.xo_hz),max_off_axis_deg=float(A))
        cap.setdefault('r',{})[A]=(q['status'][:6],round(q['worst_drop_db'],1),q['worst_direction'])
    return out
ss._installed_system_facts=facts
for s in S:
    cap.pop('r',None); ss.score_case('system_runs/'+s['case'])
    for A,q in cap['r'].items(): tot[(A,q[0])]+=1
    det[s['case']]=dict(cap['r'])
print(sorted(tot.items()))
for k in det:
    if any(n in k for n in('e914','6fb','a6b3','ffef','FAV-009','HOME-A__10','7b8c')): print(k.split('/')[-1],det[k])
for d in(346,306,289,236):
    print('spacing',d,'first two-source null deg:',{f:(round(math.degrees(math.asin(343e3/f/2/d)),1) if 343e3/f/2/d<1 else None) for f in(700,800,900,1131)})
# independent census
rows=list(csv.DictReader(open('docs/evidence/acoustic_progress_audit_2026-12-14/data/run_ledger.csv',encoding='utf-8-sig')))
def day(r):
    for k in('created_utc','started_utc','first_row_utc'):
        t=r.get(k) or ''
        if len(t)>=10 and t[:4].isdigit(): return t[:10]
    n=(r.get('path') or r.get('run_id') or '').replace('\\','/').split('/')[-1]; return f'{n[:4]}-{n[4:6]}-{n[6:8]}' if n[:8].isdigit() else ''
m=[r for r in rows if day(r)>='2026-11-14']; f=lambda r,k:float(r[k] or 0)
print('C1',len(m),sum(f(r,'n_rows') for r in m),sum(f(r,'n_ok') for r in m),round(sum(f(r,'solve_seconds_sum') for r in m)/3600,2))
for nm,c in(('n_ok',lambda r:1<=f(r,'n_ok')<=2),('n_unique_designs',lambda r:1<=f(r,'n_unique_designs')<=2),('n_solved',lambda r:1<=f(r,'n_solved')<=2),('top-level n_ok',lambda r:1<=f(r,'n_ok')<=2 and (r['path'] or '').count('\\')==1)):
    s=[r for r in m if c(r)]; print('C16',nm,len(s),round(sum(f(r,'solve_seconds_sum') for r in s)/3600,2),collections.Counter(r['mode'] for r in s))
Q=list(csv.DictReader(open('docs/evidence/acoustic_progress_audit_2026-12-14/data/queue_ledger.csv',encoding='utf-8-sig')))
b=collections.Counter()
for r in Q:
    t=r['dispatch_utc'] or ''
    b['M0' if t<'2026-11-25T00' else 'M1' if t<'2026-11-30T05' else 'M2' if t<'2026-12-07T05' else 'M3']+=float(r['gpu_seconds'] or 0)/3600
print('C2',{k:round(v,2) for k,v in b.items()},round(sum(b.values()),2))
print('C3 469.43h window=',round(469.43/24,2),'days; true 14-day',(0.72+42.38)/344.43,(147.64+69.10)/344.43,'w1 alone',.72/168,147.64/168)
st=0;n=0
for p in glob.glob('runs/*/best.json'):
    try:
        x=json.load(open(p))['objective'];y=json.load(open(p.replace('best.json','run.json'))).get('best')or{}; y=y.get('objective'); n+=1
        if y is not None and abs(x-y)>1e-9: st+=1; print('stale',p,y,x)
    except Exception: pass
print('C13 now',n,st)
