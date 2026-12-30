"""Sign check: 19 mm radius source opening straight into a 70 deg half-angle cone (almost a flat baffle). Convex must be wider than flat,
concave narrower or split. Flat must be close to the baffled piston: full -6 dB angle = 2 asin(2.215/ka)."""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import numpy as np
from convex_launch_axisym import mesh,width,C
r0=.019; t=np.radians(70); s=np.linspace(0,.03,20); F=[8000,10000,12000,14000,16000]
print('piston theory',[round(float(2*np.degrees(np.arcsin(min(1,2.215/(2*np.pi*f/C*r0))))),1) for f in F])
for sag in (1e-5,2.5e-3,5e-3,-2.5e-3):
    q=mesh(s*np.cos(t),r0+s*np.sin(t),sag,R_out=.16,h=2.2e-3,ns=60,Lb=.02); o=width(*q,F); print(f'sagitta {sag*1e3:+5.2f} mm',[round(float(x[0]),1) for x in o],'peak re axis',[round(float(x[1]),1) for x in o])
