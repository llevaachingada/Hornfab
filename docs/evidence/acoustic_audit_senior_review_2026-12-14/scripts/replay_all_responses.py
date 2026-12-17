"""CPU-only: W1 HOME_POLICY_V1 replay of EVERY stored response.npz under runs/ (read only)."""
import os, sys, csv, json, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
REPO=Path(r"C:/Users/hunte/Hrns/hornlab-search"); sys.path.insert(0,str(REPO))
import numpy as np
from hornlab_search.metrics.home_measurement import HOME_POLICY_V1, measure_home
COLS="path tier utc status reason h_mean h_rms v_mean v_rms worst rec_worst objective fitness_id re700_900 re900_5600 w h d n_f fmin fmax".split()
def one(p):
    r=dict.fromkeys(COLS,""); d=os.path.dirname(p); r["path"]=os.path.relpath(d,REPO).replace("\\","/")
    r["tier"]="verify" if "/verify/" in r["path"] else "screen"
    try:
        r["utc"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime(os.path.getmtime(p)))
        z=np.load(p,allow_pickle=False); f=z["freqs_hz"]; r["n_f"]=len(f); r["fmin"]=float(f.min()); r["fmax"]=float(f.max())
        m=measure_home(h_freqs_hz=f,h_angles_deg=z["h_angles_deg"],h_spl_db=z["spl_h_db"],v_freqs_hz=f,v_angles_deg=z["v_angles_deg"],v_spl_db=z["spl_v_db"],policy=HOME_POLICY_V1)
        r["status"]=m.status; r["reason"]=m.reason[:80]
        if m.status=="valid":
            r["h_mean"],r["h_rms"],r["v_mean"],r["v_rms"]=m.h.mean.value,m.h.rms.value,m.v.mean.value,m.v.rms.value
            r["worst"]=max(r["h_rms"],r["v_rms"])
        if "z_throat" in z.files:
            re=np.real(z["z_throat"])
            for k,a,b in(("re700_900",700,900),("re900_5600",900,5600)):
                s=(f>=a)&(f<=b)&np.isfinite(re)
                if s.any(): r[k]=float(re[s].min())
    except Exception as e: r["status"]="error"; r["reason"]=repr(e)[:80]
    try:
        s=json.load(open(os.path.join(d,"status.json"),encoding="utf8")); t=s.get("terms") or {}
        r["objective"]=s.get("objective"); r["fitness_id"]=t.get("fitness_id",""); r["rec_worst"]=t.get("w1_worst_rms_deg","")
        q=s.get("size_feasibility") or {}; r["w"],r["h"],r["d"]=q.get("width_mm",""),q.get("height_mm",""),q.get("depth_mm","")
    except Exception: pass
    return r
if __name__=="__main__":
    L=open(sys.argv[1],encoding="utf8").read().split("\n"); L=[x for x in L if x]
    t=time.time()
    with ProcessPoolExecutor(6) as ex, open(sys.argv[2],"w",newline="",encoding="utf8") as o:
        w=csv.DictWriter(o,COLS); w.writeheader()
        for i,r in enumerate(ex.map(one,L,chunksize=64)):
            w.writerow(r)
            if i%5000==0: print(i,round(time.time()-t,1),flush=True)
    print("done",len(L),round(time.time()-t,1))
