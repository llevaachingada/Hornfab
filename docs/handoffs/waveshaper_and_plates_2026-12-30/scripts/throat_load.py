"""What the open entry does to the throat load: outlet load from the 3D run, carried back through the real air area (plates taken out) and an entry of 0 to 45 mm."""
import numpy as np, glob; from shape import P,Shape; from build import Body,plates
import csv,os; R=list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../data/beam_runs.csv')))); pick=lambda c:{float(r['hz']):float(r['resistance'])-1j*float(r['reactance']) for r in R if r['case']==c and r['front'] in('perfect','flat')}; Z=pick('draft_400x300_perfect_front')
F=[f for f in sorted(Z) if f<=2600]; sh=Shape(P()); B=Body(sh,npsi=120); pl=plates(sh,61); p=sh.p
def area(j): r=B.Q[:,j]-B.Q[:,j].mean(0); return np.linalg.norm(np.cross(r,np.roll(r,-1,0)),axis=1).sum()/2
A=np.array([area(j) for j in range(0,sh.t.size,4)]); w=np.array([np.mean([np.linalg.norm(np.diff(q[2][:,j],axis=0),axis=1).sum() for q in pl]) for j in range(0,sh.t.size,4)]); h=sh.thick(sh.L0)[::4]; net=(A-(p.N-1)*w*h)*1e-6; print('air area mm2 along the channels',(net[::6]*1e6).round(0),' smallest',(net.min()*1e6).round(0))
def back(f,z,A,L):
    k=2*np.pi*f/343.; Zt=np.conj(z)/A[-1]; dx=L/(len(A)-1)
    for i in range(len(A)-2,-1,-1): Zc=2/(A[i]+A[i+1]); t=1j*np.tan(k*dx); Zt=Zc*(Zt+Zc*t)/(Zc+Zt*t)
    return Zt*A[0]
print('throat resistance (1 = fully loaded) at',[int(f) for f in F])
for e in (0,15,30,45):
    S0=np.pi*.018**2; r=[]
    for f in F:
        z=back(f,Z[f],net,.08); Zt=np.conj(np.conj(z))/net[0]; k=2*np.pi*f/343.; Zc=1/S0; t=1j*np.tan(k*e*1e-3); r.append((Zc*(Zt+Zc*t)/(Zc+Zt*t)*S0).real)
    print(f'  entry {e:2d} mm',np.round(r,2))
q=pick('B1_flat_driver'); print('  B1         ',[round(q[f].real,2) if f in q else None for f in F])
