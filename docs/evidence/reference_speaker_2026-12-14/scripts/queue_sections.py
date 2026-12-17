"""front-to-back sections of every queued horn. Section at depth z = inner wall contour; trench/pinch = centreline radius minus the straight/rounded section beside it"""
import sys,glob,json,yaml,numpy as np; sys.path.insert(0,"docs/evidence/reference_speaker_2026-12-14/scripts")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import load21d as X, hf_family_c as HC, hf_family_d as HD, wide_family_c as WC, wide_family_d as WD
def surf(kind,schema,k): m={"nest_hf_21c_v1":HC,"nest_hf_21d_v1":HD,"nest_wide_21c_v1":WC,"nest_wide_21d_v1":WD}[kind]; return m.surface(schema,tuple(sorted(k.items())))
def cut(I,z):
    """(x,y) of the half horn at depth z, rows phi -90..90; forward branch only"""
    o=[]
    for r in I:
        j=int(r[:,2].argmax()); q=r[:j+1]
        if z>q[-1,2]: o.append([np.nan,np.nan]); continue
        o.append([np.interp(z,q[:,2],q[:,0]),np.interp(z,q[:,2],q[:,1])])
    return np.array(o)
def ridge(C,side):
    """mm the centreline sticks OUT (+ trench) or IN (- pinch) against the points beside it. side: t top, b bottom, s side"""
    if np.isnan(C).any(): return np.nan
    if side=="s": a,b=C[:,1],C[:,0]; h=np.nanmax(C[:,1]); c=np.interp(0,a,b); w=.45*h; return c-max(np.interp(w,a,b),np.interp(-w,a,b))
    C=C if side=="t" else C*[1,-1]; n=len(C); D=C[n//2:][::-1] if side=="t" else C[:n//2+1]; x,y=D[:,0],D[:,1]; w=.45*C[:,0].max(); k=np.argsort(x); return y[0]-np.interp(w,x[k],y[k])
def edge(I): t=I[:,:,2].max(1); n=len(t); return dict(top=t[-1],bottom=t[0],side=t[n//2],corner=t[3*n//4-2:3*n//4+3].max())
def load():
    H={}
    for n in ("delay21_p3_m6","delay21_p3_p6","delay21_p3_p12","delay21_wide_m6","delay21_wide_p6","delay21_wide_p12","load21d_wide_50","load21d_p3_60","load21c_x08_d60","load21c_x08_e1"):
        y=yaml.safe_load(open(f"runs/nest21_2026-12-16/{n}.yaml")); g=y["generator"]["rows"]; H[n]=surf(g["type"],g["schema"],y["seed_params"])
    R=[json.loads(l) for l in open("runs/20261217T040117Z-screen-5c62ed/search.ndjson")]; R=[r for r in R if r["objective"]<100]; b=min(R,key=lambda r:r["objective"]); H[f"P3 best #{b['n']} ({b['objective']:.2f})"]=surf("nest_hf_21c_v1","p3_60",b["params"]["grid"]["knobs"]); return H
if __name__=="__main__":
    H=load(); Z=(10,20,30,45,60,80,100); F,A=plt.subplots(3,4,figsize=(20,13)); A=A.ravel()
    for a,(n,I) in zip(A,H.items()):
        e=edge(I); print(f"{n:24s} reach top {e['top']:.0f} bottom {e['bottom']:.0f} side {e['side']:.0f} corner {e['corner']:.0f} | top minus side {e['top']-e['side']:+.0f}, top minus corner {e['top']-e['corner']:+.0f}"); L=dict(t=[],b=[],s=[])
        for i,z in enumerate(Z):
            C=cut(I,z); [L[s].append(ridge(C,s)) for s in L]; a.plot(np.r_[C[:,0],-C[::-1,0]],np.r_[C[:,1],C[::-1,1]],color=plt.cm.viridis(i/7),label=f"{z} mm")
        for s,q in (("t","top"),("b","bottom"),("s","side")): print("     ",q.ljust(7),"centreline out(+)/in(-) mm at",*[f"{z}:{v:+.1f}" for z,v in zip(Z,L[s])])
        a.set_title(n); a.set_aspect("equal"); a.axhline(0,c="#ccc",lw=.5); a.axvline(0,c="#ccc",lw=.5)
    A[0].legend(fontsize=8); A[-1].axis("off"); F.tight_layout(); F.savefig("runs/analysis/slices_queue.png",dpi=70)
