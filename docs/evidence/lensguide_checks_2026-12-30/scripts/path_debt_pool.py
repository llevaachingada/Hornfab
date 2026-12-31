"""Path-debt rule against the solved-horn pool. CPU, seconds. No solve.
Path debt: for circular wavefronts normal to axis and wall, L_axis - L_wall = int (b/2) sec^2(theta/2) dtheta,
b = local half width, theta = wall angle. Release rule tested: beam half angle = wall angle where debt reaches kappa*lambda."""
import sys, numpy as np
from pathlib import Path
ROOT=Path(sys.argv[1]); D0=ROOT/'docs/evidence/reference_speaker_2026-12-14/data/shape_study'
FQ=np.array([900,1000,1200,1500,2000,2500,3150,4000,5000,6300,8000,10000,11300,12700,14250,16000.]); C=343000.
def wall(P):                                   # same smoothing as scripts/shape_rule.py so the comparison is fair
    k=int(P[:,0].argmax()); z,r=P[:k+1,0],P[:k+1,1]; zz=np.arange(0,z[-1],.5); rr=np.interp(zz,z,r)
    rr=np.convolve(np.pad(rr,3,mode='edge'),np.ones(7)/7,'valid'); return zz,rr,np.arctan(np.gradient(rr,zz))
def old_rule(P,c=.30):                         # KH-048 rule
    z,r,t=wall(P); t=np.degrees(t); w=int(r[:max(3,int(len(r)*.7))].argmin()); r,t=r[w:],t[w:]; o=[]
    for l in C/FQ:
        n=np.degrees(np.arcsin(np.clip(c*l/r,0,1))); d=t-n; k=np.flatnonzero(d>=0)
        if not len(k): o.append(2*n[-1]); continue
        k=k[0]; q=0. if k==0 else d[k-1]/(d[k-1]-d[k]); o.append(2*(n[k] if k==0 else n[k-1]+q*(n[k]-n[k-1])))
    return np.array(o)
def debt_rule(P,kap):
    z,r,t=wall(P); w=int(r[:max(3,int(len(r)*.7))].argmin()); r,t=r[w:],np.maximum.accumulate(np.maximum(t[w:],0))
    d=np.cumsum(np.r_[r[0]*np.tan(t[0]/2), .5*(r[1:]+r[:-1])/2/np.cos((t[1:]+t[:-1])/4)**2*np.diff(t)])
    return 2*np.degrees(np.interp(kap*C/FQ,d,t)), d, t, r
def score(X,Y,k):
    m=np.isfinite(Y[:,k])&np.isfinite(X[:,k]); x,y=X[m,k],Y[m,k]
    return m.sum(),np.corrcoef(x,y)[0,1] if x.std()>1e-9 else np.nan,(x-y).mean(),(x-y).std()
if __name__=='__main__':
    for fn in ('pool.npz','land_pool.npz'):
        D=np.load(D0/fn); P=D['P']; I=[list(FQ).index(x) for x in (6300,8000,10000,12700,16000)]
        for nm,Y,j in (('H',D['H'],0),('V',D['V'],-1)):
            A=np.array([old_rule(p[j]) for p in P]); print(f'\n{fn} {nm} n={len(P)}'); 
            print('  KH-048 c=.30      ',' | '.join('%gk n%d r%.2f bias%+.0f sd%.0f'%((FQ[k]/1e3,)+score(A,Y,k)) for k in I))
            for kap in (.15,.20,.25,.30,.40):
                B=np.array([debt_rule(p[j],kap)[0] for p in P])
                print(f'  path debt k={kap:.2f}  ',' | '.join('%gk n%d r%.2f bias%+.0f sd%.0f'%((FQ[k]/1e3,)+score(B,Y,k)) for k in I))
