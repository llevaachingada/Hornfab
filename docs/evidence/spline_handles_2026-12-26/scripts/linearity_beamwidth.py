import json,glob,os,numpy as np
A={}
for r in json.load(open('docs/evidence/fold_study_2026-12-10/audit.json')).get('arms',{}).items() if isinstance(json.load(open('docs/evidence/fold_study_2026-12-10/audit.json')).get('arms'),dict) else []:
    A[r[0]]=r[1]
if not A:
    for p in glob.glob('runs/20261210T1[1-7]*-screen-*/run.json'):
        d=json.load(open(p)); n=d.get('name') or d.get('config',{}).get('name')
        if n and n.startswith('fold_'): A[n]=os.path.dirname(p)
print(len(A), list(A.items())[0] if A else None)
def bw(n):
    v=A[n]; run=os.path.dirname(v['response'])


    m=json.load(open(run+'/metrics.json')); f=np.array(m['freqs_hz'])
    z=np.array(m['z_throat_real'],float)
    return f,np.array(m['bw_h_deg'],float),np.array(m['bw_v_deg'],float),z
rms=lambda x:np.sqrt(np.mean(x**2))
for par in 'a b roll finish beak'.split():
    try:
        f,H0,V0,Z0=bw(f'fold_{par}_neutral')
        mh,mv=f>=900,f>=1600; mz=(f>=700)
        def d(arm):
            _,H,V,Z=bw(f'fold_{par}_{arm}'); return np.r_[(H-H0)[mh],(V-V0)[mv]],(Z-Z0)[mz]
        nat=d('native')[0]
        out=[par,'noise(native-neutral) %.3f'%rms(nat)]
        for amp in (3,6):
            h,v,hv=d(f'h_out{amp}')[0],d(f'v_out{amp}')[0],d(f'hv_out{amp}')[0]
            out.append(f'add{amp}: |hv|={rms(hv):.2f} err={rms(hv-h-v)/rms(hv):.0%}')
        for ax in 'hv':
            p3,m3,p6=d(f'{ax}_out3')[0],d(f'{ax}_in3')[0],d(f'{ax}_out6')[0]
            out.append(f'{ax}: |+3|={rms(p3):.2f}deg antisym err={rms(p3+m3)/rms(p3):.0%} scale err={rms(p6-2*p3)/rms(p6):.0%}')
        z=d('hv_out3')[1]; zz=d('h_out3')[1]+d('v_out3')[1]; out.append(f'Rez add err={rms(z-zz)/rms(z):.0%}')
        print(' | '.join(out))
    except Exception as e: print(par,type(e).__name__,e)
