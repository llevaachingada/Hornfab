"""Flat exit plane with a delay profile (centre leads) instead of a curved cap. argv: case edge_delay_mm mode(smooth|rings4)"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from convex_launch_axisym import mesh,width,Z,H2,H14
case,d,mode=sys.argv[1],float(sys.argv[2])*1e-3,sys.argv[3]
if case=='harman': ze=np.linspace(0,.267,80); re=.019*np.exp(np.log(212.5/19)*ze/.267); a=dict(R_out=.34,h=3e-3,ns=70); F=[8000,10000,11000,12000,13000,14000,16000]
else: ze=Z; re={'w2h':H2,'w14h':H14}[case]*1e-3; a=dict(R_out=.20,h=2.2e-3,ns=28); F=[8000,10000,11300,12000,12700,14250,16000]
r0=re[0]; smooth=lambda r:d*(r/r0)**2
rings=lambda r:np.array([0,.2034,.5593,1.])[np.clip((r/r0*4).astype(int),0,3)]*d      # 2.4 / 6.6 / 11.8 us pattern of US20260149917A1
q=mesh(ze,re,1e-5,**a); o=width(*q,F,delay=smooth if mode=='smooth' else rings); print(json.dumps(dict(case=case,edge_mm=d*1e3,mode=mode,F=F,W=[round(float(x[0]),1) for x in o])))
