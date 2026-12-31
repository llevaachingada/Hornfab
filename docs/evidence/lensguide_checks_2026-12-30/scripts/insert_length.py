"""How long must the corrugated part be? Same flat-to-80-degree horn, corrugated only from the throat to radius Rc, smooth afterwards."""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from lens2d import Lens
psi0,thc,R,Rc,N=float(sys.argv[1])*1e-3,float(sys.argv[2]),float(sys.argv[3])*1e-3,float(sys.argv[4])*1e-3,int(sys.argv[5]); F=[4000,6000,8000,10000,12700,16000,18000]
L=Lens(psi0,thc,R,max(N,1),'corrugated' if N else 'smooth',Rc=Rc if N else None); o=[]; d=[]
for f in F: p,k=L.solve(f); a=np.abs(p); o.append(round(L.beam(p,k),1)); d.append(round(float(20*np.log10(a.max()/a.min())),1))
print(json.dumps(dict(half_in=psi0*1e3,half_angle=thc,Rc=Rc*1e3 if N else 0,N=N,insert_len=round(L.ins*1e3,1),insert_debt=round(L.insdebt*1e3,2),height=round(float(L.max_h*1e3),1),F=F,dB=d,beam=o)))
