"""Per-plane round-horn launch model against solved horns. For each horn take the H (or V) wall, spin it into a round horn, solve the
first part of it (scikit-fem), read the -6 dB width, compare with the stored 3D BEM width. argv: repo part nparts file"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from pathlib import Path
from convex_launch_axisym import mesh,width
from path_debt_pool import wall,FQ,old_rule
ROOT,part,n,fn=Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
D=np.load(ROOT/'docs/evidence/reference_speaker_2026-12-14/data/shape_study'/fn); F=[8000,10000,12700,16000]; I=[list(FQ).index(f) for f in F]
sel=[i for i in range(len(D['P'])) if np.isfinite(D['H'][i,I[2]])]
if fn=='pool.npz': sel=[i for i in sel if np.isfinite(D['H'][i,I[3]])]
rng=np.random.default_rng(1); 
if len(sel)>90: sel=sorted(rng.choice(sel,90,replace=False))
for i in sel[part::n]:
    for nm,j,Y in (('H',0,D['H']),('V',-1,D['V'])):
        P=D['P'][i,j]; z,r,t=wall(P); k=np.flatnonzero((t>np.radians(48))|(z>80)); k=k[0] if len(k) else len(z)-1; k=max(k,20)
        zz,rr=np.r_[0,z[1:k+1]]*1e-3,np.r_[P[0,1],r[1:k+1]]*1e-3
        a0=max(np.degrees(np.arctan2(rr[4]-rr[0],zz[4]-zz[0])),.5); sag=rr[0]*np.tan(np.radians(2)/2)
        try:
            q=mesh(zz[::3],rr[::3],sag,R_out=max(.16,1.5*rr[k]),h=2.2e-3,ns=24); o=width(*q,F); W=[round(float(x[0]),1) for x in o]
        except Exception as e: W=[None]*4
        print(json.dumps(dict(i=int(i),pl=nm,W=W,Y=[None if not np.isfinite(Y[i,m]) else round(float(Y[i,m]),1) for m in I],old=[round(float(old_rule(P)[m]),1) for m in I],cone=round(float(np.degrees(2*t[k])),1))),flush=True)
