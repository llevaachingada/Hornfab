import json,sys,types,numpy as np
sys.path.insert(0,'.')
from hornlab_search.search.home_fitness import home_w1_fitness
A=json.load(open('docs/evidence/fold_study_2026-12-10/audit.json'))['arms']
def L(n):
    z=np.load(A[n]['response'],allow_pickle=True); return {k:z[k] for k in('freqs_hz','h_angles_deg','v_angles_deg','p_h','p_v','z_throat')}
def fit(b,ph,pv,z):
    r=types.SimpleNamespace(freqs_hz=b['freqs_hz'],h_angles_deg=b['h_angles_deg'],v_angles_deg=b['v_angles_deg'],
        spl_h_db=20*np.log10(abs(ph)+1e-30),spl_v_db=20*np.log10(abs(pv)+1e-30),z_throat=z)
    F,t=home_w1_fitness(r); return F,t['w1_h_rms_deg'],t['w1_v_rms_deg'],t['w1_h_mean_deg'],t['w1_v_mean_deg']
def dlog(p,p0): return np.log(p/p0)
arms={'h':[-6,-3,3,6],'v':[-6,-3,3,6],'hv':[-12,-6,-3,3,6,12],'d':[-12,-6,6,12]}
nm=lambda ax,a:f'{ax}_{"in" if a<0 else "out"}{abs(a)}'
from scipy.stats import spearmanr
for par in 'a b roll finish beak'.split():
    b=L(f'fold_{par}_neutral'); P0=(b['p_h'],b['p_v'],b['z_throat'])
    for mode in('complex','log'):
        J={}
        for ax,a in(('h',3),('v',3),('d',6)):
            q=L(f'fold_{par}_{nm(ax,a)}'); Q=(q['p_h'],q['p_v'],q['z_throat'])
            J[ax]=[ (dlog(x,x0) if mode=='log' else x-x0)/a for x,x0 in zip(Q,P0)]
        rows=[]
        for ax in arms:
            for a in arms[ax]:
                if (ax,a) in(('h',3),('v',3),('d',6)): continue
                n=f'fold_{par}_{nm(ax,a)}'
                if n not in A: continue
                q=L(n); act=fit(q,q['p_h'],q['p_v'],q['z_throat'])
                mix={'h':1,'v':0} if ax=='h' else {'v':1} if ax=='v' else {'h':1,'v':1} if ax=='hv' else {'d':1}
                D=[sum(J[k][i]*a*m for k,m in mix.items()) for i in range(3)]
                pr=[x0*np.exp(d) if mode=='log' else x0+d for x0,d in zip(P0,D)]
                pd=fit(b,*pr); rows.append((abs(a),act,pd,n))
        for lim in(6,12):
            R=[r for r in rows if r[0]<=lim]
            act=np.array([r[1] for r in R]);pd=np.array([r[2] for r in R])
            print(par,mode,f'|a|<={lim} n={len(R)} spearman F={spearmanr(act[:,0],pd[:,0])[0]:.2f}  MAE F={abs(act-pd)[:,0].mean():.2f} rmsH={abs(act-pd)[:,1].mean():.2f} rmsV={abs(act-pd)[:,2].mean():.2f} meanH={abs(act-pd)[:,3].mean():.2f} meanV={abs(act-pd)[:,4].mean():.2f}deg  F0={fit(b,*P0)[0]:.2f} F range {act[:,0].min():.2f}-{act[:,0].max():.2f}')
