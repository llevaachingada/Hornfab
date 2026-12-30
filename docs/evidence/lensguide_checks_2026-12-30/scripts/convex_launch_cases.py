"""Refined runs of convex_launch_axisym: one case per process. argv: case sagitta_mm refine"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from convex_launch_axisym import mesh,width,Z,H2,V2,H14,V14
case,sag,ref=sys.argv[1],float(sys.argv[2])*1e-3,float(sys.argv[3])
if case=='harman':
    ze=np.linspace(0,.267,80); re=.019*np.exp(np.log(212.5/19)*ze/.267); a=dict(R_out=.34,h=3e-3/ref,ns=int(70*ref)); F=[8000,10000,11000,12000,13000,14000,16000]
else:
    ze=Z; H,V=(H2,V2) if case.startswith('w2') else (H14,V14); re={'e':np.sqrt(H*V),'h':H,'v':V}[case[-1]]*1e-3; a=dict(R_out=.20,h=2.2e-3/ref,ns=int(28*ref)); F=[8000,10000,11300,12000,12700,14250,16000]
q=mesh(ze,re,sag,**a); o=width(*q,F); X=[]
print(json.dumps(dict(case=case,sag=sag*1e3,ref=ref,F=F,W=[round(float(x[0]),1) for x in o],peak=[round(float(x[1]),1) for x in o])))
