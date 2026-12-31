"""If thin channels deliver a wave front that already fits the wall, how far down the horn must they reach?
R5 body, H wall (2 deg start) as a round horn. The horn is cut at station z*, driven there by a front that is normal to the wall."""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from scipy.interpolate import PchipInterpolator as PI
from convex_launch_axisym import mesh,width,Z,H2
zs=float(sys.argv[1])*1e-3; kind=sys.argv[2]; w=PI(Z,H2*1e-3); z=np.linspace(zs,.08,40); r=w(z); th=np.arctan(w.derivative()(zs)); sag=r[0]*np.tan(th/2) if kind=='fit' else 1e-5
q=mesh(z-zs,r,float(sag),R_out=.20,h=2.2e-3,ns=36,Lb=.02); F=[8000,10000,12700,14250,16000,18000]; o=width(*q,F)
print(json.dumps(dict(z_mm=zs*1e3,half_width_mm=round(float(r[0]*1e3),1),wall_deg=round(float(np.degrees(th)),1),front=kind,path_debt_mm=round(float(sag*1e3),2),F=F,W=[round(float(x[0]),1) for x in o])))
