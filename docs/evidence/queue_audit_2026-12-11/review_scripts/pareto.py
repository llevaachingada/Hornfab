import json, sys, numpy as np
sys.path.insert(0,'.')
from hornlab_search.system import angular_match as am
def rec(r, plane):
    f=r['freqs_hz']; a=r[f'{plane.lower()}_angles_deg']; s=r[f'spl_{plane.lower()}_db']
    k=(a>=-90)&(a<=90); a=a[k]; s=s[:,k]; i0=int(np.argmin(abs(a)))
    rel=s-s[:,[i0]]
    return am.PatternRecord(plane=plane,freqs_hz=f,angles_deg=a,levels_db=rel,null_mask=np.zeros_like(rel,bool),
        reference='on_axis_0deg',source='bem',fidelity='SCREEN_MAGNITUDE level-only')
out=[]
for run in sys.argv[1:]:
    for l in open(f'runs/{run}/search.ndjson'):
        x=json.loads(l); t=x.get('terms') or {}
        if not x.get('ok') or t.get('w1_worst_rms_deg') is None: continue
        d=f"runs/{run}/designs/{x['design_hash']}"
        try:
            r=np.load(d+'/response.npz'); m=json.load(open(d+'/metrics.json'))
        except Exception: continue
        e={}
        for p in 'HV':
            lm=am.level_mismatch(rec(r,p),a_m=0.1304,f_band_hz=(700,1150))
            e[p]=lm.e_level_db if lm.accepted else np.nan
        f=np.array(m['freqs_hz']); i=int(np.argmin(abs(f-900)))
        elig = 75<=t['w1_h_mean_deg']<=85 and 45<=t['w1_v_mean_deg']<=55
        kn=x['params']['grid']['knobs']
        out.append((run[-6:],x['design_hash'],t['w1_worst_rms_deg'],e['H'],e['V'],m['bw_h_deg'][i],m['bw_v_deg'][i],m['di_db'][i],kn['g_width_mm'],kn['g_height_mm'],elig,f[i]))
a=np.array([o[2:10] for o in out],float); el=np.array([o[10] for o in out])
print('rows',len(out),'eligible',el.sum(), 'freq used', out[0][11])
A=a[el]
for j,nm in ((1,'E_H'),(2,'E_V'),(3,'bwH900'),(4,'bwV900'),(5,'DI900'),(6,'width'),(7,'height')):
    from scipy.stats import spearmanr
    print('spearman W1 vs %-7s %.2f   width vs %s %.2f'%(nm,spearmanr(A[:,0],A[:,j])[0],nm,spearmanr(A[:,6],A[:,j])[0]))
# pareto on (W1, E_H+E_V)
c=A[:,1]+A[:,2]; idx=np.argsort(A[:,0]); best=np.inf; pf=[]
for i in idx:
    if c[i]<best: best=c[i]; pf.append(i)
names=[o for o,e in zip(out,el) if e]
print('\nPareto (W1 worst vs E_H+E_V 12in 700-1150, eligible rows):')
for i in pf:
    o=names[i]; print('  %s %s W1 %.3f  E_H %.2f E_V %.2f  bw900 %.0f/%.0f DI900 %.2f  %0.f x %.0f'%(o[0],o[1],o[2],o[3],o[4],o[5],o[6],o[7],o[8],o[9]))
