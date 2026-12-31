"""Can plates that fill part of the throat raise loading without moving the coverage walls? Plane-front Webster line, CPU.
Area law: median solved landscape horn (land_pool), scaled to a 36 mm exit. Fill takes away a share of the area over the first Lf mm, zero at both ends."""
import sys, numpy as np
from pathlib import Path
from scipy.special import j1, struve
D=np.load(Path(sys.argv[1])/'docs/evidence/reference_speaker_2026-12-14/data/shape_study/land_pool.npz'); C=343.; rho=1.204
def area(P,ang):                                            # flat-section area per depth from 25 meridians of a quarter
    z=np.linspace(0,min(P[j,:,0].max() for j in range(25))*.985,160); R=[]
    for j in range(25): k=int(P[j,:,0].argmax()); R.append(np.interp(z,P[j,:k+1,0],P[j,:k+1,1]))
    R=np.array(R); a=np.sort(ang) if np.ptp(ang)>1 else np.linspace(0,np.pi/2,25); return z*1e-3*18/12.7,2*np.trapezoid(R**2,np.linspace(0,np.pi/2,25),axis=0)*1e-6*(18/12.7)**2
def zt(z,A,f):
    k=2*np.pi*f/C; a=np.sqrt(A[-1]/np.pi); x=2*k*a; Z=rho*C/A[-1]*(1-2*j1(x)/x+1j*2*struve(1,x)/x)
    for i in range(len(z)-2,-1,-1):
        L=z[i+1]-z[i]; S=(A[i]+A[i+1])/2; Zc=rho*C/S; t=1j*np.tan(k*L); Z=Zc*(Z+Zc*t)/(Zc+Z*t)
    return Z*A[0]/(rho*C)
rng=np.random.default_rng(0); I=rng.choice(len(D['P']),60,replace=False); F=[700,900,1200,1600,2400]; base=[]; out={}
for i in I:
    z,A=area(D['P'][i],D['ang'][i]); base.append([zt(z,A,f).real for f in F])
    for Lf in (.03,.05,.08):
        for s in (.3,.5):
            u=np.clip(z/Lf,0,1); g=1-s*np.sin(np.pi*u)**2*(u<1); out.setdefault((Lf,s,'taper to 0'),[]).append([zt(z,A*g,f).real for f in F])
base=np.array(base); print('median Re z, no fill      ',np.round(np.median(base,0),2),'at',F,'Hz')
for k,v in out.items(): print(f'fill {k[1]*100:.0f} % peak over first {k[0]*1e3:.0f} mm',np.round(np.median(v,0),2),' ratio',np.round(np.median(np.array(v)/base,0),2))
for ext in (.02,.04): print(f'plain {ext*1e3:.0f} mm throat extension   ',np.round(np.median([[zt(np.r_[np.linspace(0,ext,9)[:-1],z+ext],np.r_[np.full(8,A[0]),A],f).real for f in F] for z,A in (area(D['P'][i],D['ang'][i]) for i in I)],0),2))
