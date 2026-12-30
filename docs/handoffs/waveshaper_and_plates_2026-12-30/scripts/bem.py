"""Scratch helper: quarter-model exterior solve with the project's pinned Bempp check solver (fast assembly from the PR 97 evidence folder)."""
import sys, os, time, numpy as np
R97=os.environ.get('R97','')      # an unpacked copy of the PR 97 branch, see 01_WHAT_WAS_TRIED.md, "Run it again"
sys.path.insert(0,R97+'/docs/evidence/field_first_2026-12-29/scripts/three_d')
import meshio
DEG=np.arange(0,90.1,2.5)
def read(path):
    m=meshio.read(path); g=np.asarray(m.get_cell_data('gmsh:physical','triangle')); return m.points,m.get_cells_type('triangle'),g
def listen(r=10.):
    a=np.radians(DEG); z=np.zeros_like(a); return np.r_[np.c_[r*np.sin(a),z,r*np.cos(a)],np.c_[z,r*np.sin(a),r*np.cos(a)]]
def half(L):                      # -6 dB half width, first crossing from the axis
    L=L-L[0]; i=np.flatnonzero(L<-6)
    return 90. if not len(i) else DEG[i[0]-1]+2.5*(L[i[0]-1]+6)/(L[i[0]-1]-L[i[0]])
def solve(V,T,g,F,quiet=False):
    from fast3 import Fast
    t=time.time(); q=Fast(V,T,g); P=listen(); out=[]
    for f in F:
        q.factor(f); p=q.at(P); L=20*np.log10(abs(p)+1e-30); n=len(DEG); d=q.drv; pm=(q.p[q.dof[d]].mean(1)*q.A[d]).sum()/q.A[d].sum()
        out.append((f,2*half(L[:n]),2*half(L[n:]),pm,p))
        if not quiet: print(f'  {f:7.0f} Hz  H {out[-1][1]:5.1f}  V {out[-1][2]:5.1f}   ({q.sec:.0f} s, {q.nd} unknowns)',flush=True)
    return out
