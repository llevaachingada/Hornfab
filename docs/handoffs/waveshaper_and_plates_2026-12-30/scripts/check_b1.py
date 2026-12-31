"""check_b1.py f1,f2,...   horn B1: stored GPU answer against this CPU model. Needs R97."""
import sys,os,json; F=[float(x) for x in sys.argv[1].split(',')]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from bem import *; sys.path.insert(0,R97); from stitch import *
D=R97+'/runs/20261229T074646Z-screen-d111b8/designs/5e0c072158b8'; P=np.asarray(json.load(open(D+'/design.json'))['params']['grid']['rows']['points'],float); r=np.load(D+'/response.npz',allow_pickle=True); f=r['freqs_hz']
def w(a,L):
    s=0
    for sg in (1,-1):
        m=a*sg>=0; x=abs(a[m]); o=np.argsort(x); x=x[o]; l=L[m][o]-L[m][o][0]; i=np.flatnonzero(l<-6); s+=90 if not len(i) else x[i[0]-1]+(x[i[0]]-x[i[0]-1])*(l[i[0]-1]+6)/(l[i[0]-1]-l[i[0]])
    return s
for x in F:
    i=np.argmin(abs(f-x)); fx=f[i]; h=min(343e3/fx/6,14.); V,T,G=model(P,disc(P),h); q=quality(V,T,G); o=solve(V,T,G,[fx],quiet=True)[0]; k=2*np.pi*fx/343; z=o[3]*k/1.21 if False else None
    # specific throat impedance: p / (rho c v), acceleration a=1 -> v = a/( -i w)  (e^-iwt)
    zt=o[3]*(-1j*2*np.pi*fx)/(1.21*343.); print(f'{fx:7.0f} Hz | GPU archive H {w(r["h_angles_deg"],r["spl_h_db"][i]):5.1f} V {w(r["v_angles_deg"],r["spl_v_db"][i]):5.1f} z {np.round(r["z_throat"][i],3)} | stitched CPU H {o[1]:5.1f} V {o[2]:5.1f} z {np.round(zt,3)} | {q["vertices"]} vertices, worst triangle {q["worst_quality"]}, poor {q["poor"]}',flush=True)
