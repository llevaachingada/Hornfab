"""Mesh check of lens2d and the 180 degree spike. argv: half_in half_angle R_out N mode nphi npsi"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys, json
from lens2d import run
a=sys.argv; kw={} if len(a)<7 else dict(nphi=int(a[6]),npsi=int(a[7])); d=run(float(a[1]),float(a[2]),float(a[3]),int(a[4]),a[5],[8000,12700,14000,15000,16000,17000,20000],**kw); print(json.dumps({k:d[k] for k in('mode','half_in_mm','half_angle','N','dofs','F','mag_dB','beam_deg')}))
