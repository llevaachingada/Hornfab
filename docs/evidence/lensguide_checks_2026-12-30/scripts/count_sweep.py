"""Worst level difference across the outlet front against the number of corrugations, 1 to 20 kHz every 500 Hz. argv: N"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json, numpy as np
from lens2d import Lens
N=int(sys.argv[1]); L=Lens(.018,40,.110,max(N,1),'corrugated' if N else 'smooth'); F=np.arange(1000,20001,500); D=[]
for f in F: a=np.abs(L.solve(float(f))[0]); D.append(float(20*np.log10(a.max()/a.min())))
print(json.dumps(dict(N=N,pitch_mm=round(L.axis*1e3/N,1) if N else None,crest_mm=round(float(L.max_h*1e3),1),worst_dB=round(max(D),2),at_Hz=int(F[int(np.argmax(D))]),median_dB=round(float(np.median(D)),2))))
