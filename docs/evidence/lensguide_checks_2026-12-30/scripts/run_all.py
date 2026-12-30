"""Run every check, four at a time, and write what each one printed to ../results. About two minutes on 4 cores.
python run_all.py REPO_ROOT   (needs numpy, scipy, matplotlib and scikit-fem in a scratch environment, not in .venv)"""
import sys, subprocess, time; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
H=Path(__file__).resolve().parent; O=H.parent/'results'; O.mkdir(exist_ok=True); R=sys.argv[1]
J={'r5_and_harman':[['convex_launch_cases.py',*c.split()] for c in ('w2h 0.31 1','w2h 2.29 1','w14h 0.31 1','w14h 2.29 1','w2h 2.29 1.5','w14h 2.29 1.5','harman 0 1','harman 2.5 1','harman 5 1','harman -5 1','harman 0 1.35','harman 5 1.35')],
 'delay_source':[['delay_cases.py',*c.split()] for c in ('harman 0 smooth','harman 2.5 smooth','harman 5 smooth','harman 4.05 rings4','w2h 2.29 smooth','w2h 6.5 smooth','w14h 2.29 smooth','w14h 6.5 smooth')],
 'sign_check':[['sign_check.py']],'handover_station':[['handover_station.py',z,'fit'] for z in '0 10 20 30 40 50'.split()],
 'lens':[['lens2d.py',*c.split()] for c in ('18 40 110 6 smooth','18 40 110 6 ideal','18 40 110 6 corrugated','18 40 110 6 corrugated+thickness','10 50 100 5 smooth','10 50 100 5 corrugated','10 90 100 6 smooth','10 90 100 6 corrugated','12.7 40 80 5 smooth','12.7 40 80 5 corrugated')],
 'corrugation_count':[['count_sweep.py',n] for n in '0 3 4 6 9 14'.split()],
 'insert_length':[['insert_length.py',*c.split()] for c in ('18 46 140 0 0','18 46 140 20 2','18 46 140 30 3','18 46 140 45 5','18 46 140 70 6','18 46 140 140 12','12.7 46 110 0 0','12.7 46 110 30 4')],
 'patent_corner':[['patent_corner.py',*c.split()] for c in ('0','1','5','8','5 0.97 1.0 t','5 0.97 1.03 t')],
 'convergence':[['convergence.py',*c.split()] for c in ('18 40 110 6 corrugated','18 40 110 6 corrugated 330 30','18 40 110 14 corrugated','18 40 110 14 corrugated 620 30','10 90 100 6 corrugated','10 90 100 6 corrugated 340 30','10 90 100 10 corrugated','10 90 100 14 corrugated')],
 'losses_and_budget':[['losses_and_budget.py']],'loading_fill':[['loading_fill.py',R]],'path_debt_pool':[['path_debt_pool.py',R]],
 'launch_proxy_pool':[['launch_proxy_pool.py',R,p,'4','pool.npz'] for p in '0123']}
def go(a): p=subprocess.run([sys.executable,*a],cwd=H,capture_output=True,text=True); return p.stdout if p.returncode==0 else f'FAILED {a}\n{p.stderr[-800:]}\n'
t=time.time()
with ThreadPoolExecutor(4) as X: Q={k:[X.submit(go,a) for a in v] for k,v in J.items()}; T={k:''.join(f.result() for f in v) for k,v in Q.items()}
for k,v in T.items(): (O/f'{k}.txt').write_text(v,encoding='utf-8',newline='\n')
(O/'launch_proxy_summary.txt').write_text(subprocess.run([sys.executable,'proxy_summary.py'],cwd=H,input=T['launch_proxy_pool'],capture_output=True,text=True).stdout,encoding='utf-8',newline='\n')
print(f'{sum(map(len,J.values()))} runs, {time.time()-t:.0f} s, failed: {[k for k,v in T.items() if "FAILED" in v] or "none"}')
