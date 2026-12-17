"""directional expansion lengths from saved meshes; all lengths in real 1-inch mm"""
import numpy as np,pandas as pd,meshio,warnings,contextlib,io; warnings.filterwarnings("ignore")
D=pd.read_csv("runs/analysis/load_pool.csv"); D=D[D.fid.str.contains("_x18|home_nest|home_p3")].drop_duplicates("hash").copy(); S=12.7/18; out=[]; bad={}
def trace(P,a,b,r0):
    k=(abs(P[:,b])<1e-4*1000*.05)&(P[:,a]>0); z,r=P[k,2],P[k,a]; o=np.argsort(z); z,r=z[o],r[o]; e=np.linspace(0,z.max(),60); zz=[];rr=[]
    # march along the inner wall: start at the source rim, nearest next node further from the rim
    i=np.argmin(abs(z)+abs(r-r0)); cur=(z[i],r[i]); zz=[cur[0]]; rr=[cur[1]]; used={i}
    for _ in range(80):
        d=np.hypot(z-cur[0],r-cur[1]); d[list(used)]=9e9; d[(z<cur[0]-.3)]=9e9; j=int(d.argmin())
        if d[j]>25: break
        used.add(j); cur=(z[j],r[j]); zz.append(cur[0]); rr.append(cur[1])
        if cur[1]>3*r0: break
    return np.array(zz),np.array(rr)
for n,r in enumerate(D.itertuples()):
    try:
        with contextlib.redirect_stdout(io.StringIO()): m=meshio.read(f"runs/{r.run}/designs/{r.hash}/mesh.msh")
        P=m.points.copy(); 
        if np.ptp(P[:,0])<3: P=P*1000
        s=S if r.fid.endswith("_x18") else 1.; P=P*s; r0=12.7; o=dict(hash=r.hash,W=2*abs(P[:,0]).max(),Ht=np.ptp(P[:,1]),Dp=P[:,2].max())
        for p,a,b in (("h",0,1),("v",1,0)):
            z,q=trace(P,a,b,r0); i=np.flatnonzero(q>=1.5*r0)
            if abs(q[0]-r0)>.6 or not len(i): raise ValueError("trace")
            i=i[0]; o[p+"15"]=z[i-1]+(1.5*r0-q[i-1])*(z[i]-z[i-1])/(q[i]-q[i-1]); u=np.maximum.accumulate(z+1e-9*np.arange(len(z)))
            for c in (10,20,30): o[f"{p}r{c}"]=np.interp(c,u,q)
        out.append(o)
    except Exception as e: bad[type(e).__name__+str(e)[:40]]=bad.get(type(e).__name__+str(e)[:40],0)+1
E=D.merge(pd.DataFrame(out),on="hash"); E.to_csv("runs/analysis/expand_desc.csv",index=False); print(len(E),bad); print(E.groupby("name")[["h15","v15","hr20","vr20","W","Ht","Dp"]].median().assign(n=E.groupby("name").size()).query("n>=5").round(1).to_string())
