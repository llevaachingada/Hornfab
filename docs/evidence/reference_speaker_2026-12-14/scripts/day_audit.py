"""GPU occupancy and failure audit for a window, from night summaries, installed case files and search runs."""
import json,glob,time,datetime as dt,collections as C,numpy as np,sys,yaml; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); from hf16k_metrics import width
now=time.time(); t0=now-24*3600; I=[]; ts=lambda s:dt.datetime.fromisoformat(s.replace("Z","+00:00")).timestamp(); ex=C.Counter(); bad=[]
for p in glob.glob("runs/nights/*/summary.jsonl"):
    for l in open(p):
        x=json.loads(l)
        if not x.get("start") or ts(x["end"] or x["start"])<t0: continue
        I.append((max(ts(x["start"]),t0),ts(x["end"]),x["id"])); ex[x["exit_code"]]+=1
        if x["exit_code"]: bad.append((time.strftime("%d %H:%M",time.localtime(ts(x["start"]))),x["id"],x["exit_code"],round(x["seconds"]),x["evals_ndjson"],str(x.get("note"))[:130]))
for p in glob.glob("system_runs/campaign_home_2026-12-11_epw8/cases/**/fields.npz",recursive=True):
    m=Path(p).stat().st_mtime
    if m>t0:
        c=json.load(open(Path(p).parent/"case.json")); s=c.get("seconds") or 0; I.append((m-s,m,"case "+Path(p).parts[4]))
for d in glob.glob("runs/2026121[56]*"):
    q=Path(d)/"run.json"
    if q.exists():
        j=json.load(open(q)); a,b=j.get("started_utc") or j.get("created_utc"),j.get("finished_utc")
        if a and b and ts(b)>t0: I.append((max(ts(a),t0),ts(b),Path(d).name))
I=[(a,b,n) for a,b,n in I if b>a]; I.sort(); M=[]
for a,b,n in I:
    if M and a<=M[-1][1]+120: M[-1][1]=max(M[-1][1],b)
    else: M.append([a,b])
f=lambda t:time.strftime("%d %H:%M",time.localtime(t)); print("BUSY h",round(sum(b-a for a,b in M)/3600,1),"of 24"); print("gaps >20 min:",[(f(x[1]),f(y[0]),round((y[0]-x[1])/3600,1)) for x,y in zip(M,M[1:]) if y[0]-x[1]>1200]); print("night exit codes",dict(ex)); [print(*b) for b in bad]
S=[]; st=C.Counter()
for d in sorted(glob.glob("runs/2026121[56]*")):
    p=Path(d)/"search.ndjson"
    if not p.exists(): continue
    r=[json.loads(l) for l in open(p)]; j=json.load(open(Path(d)/"run.json")); st[j.get("stop_reason")]+=1; k=C.Counter(str((x.get("terms") or {}).get("speaker_status")) if x.get("ok") else "no solve" for x in r)
    if len(r)>1: print(Path(d).name,len(r),dict(k),j.get("stop_reason"))
    S+=[(Path(d).name,x.get("design_hash"),(x.get("terms") or {})) for x in r]
print("stop reasons",dict(st)); G=[s for s in S if s[2].get("speaker_status")=="angle_gate_failed"]; v=np.array([s[2]["speaker_mean_v_deg"] for s in G]); h=np.array([s[2]["speaker_mean_h_deg"] for s in G]); print("angle rejected",len(G),"V high",int((v>55).sum()),"V low",int((v<45).sum()),"H out",int((abs(h-80)>5).sum()),"| V miss <1:",int(((v>55)&(v<56)).sum()),"<2:",int(((v>55)&(v<57)).sum()),"<5:",int(((v>55)&(v<60)).sum()))
L={Path(json.loads(l)["run_dir"]).name for l in open("runs/nights/woofer_live48_20261215/summary.jsonl") if json.loads(l).get("run_dir")}; T={}
for n,hh,t in S:
    p=Path("runs")/n/"designs"/str(hh)/"response.npz"
    if n in L and hh not in T and p.exists():
        z=np.load(p); F=z["freqs_hz"]; q=np.log(np.geomspace(1600,F[-1],200)); w=lambda S_,a:np.interp(q,np.log(F),[width(S_,a,i) for i in range(len(F))]); H,V=w(z["spl_h_db"],z["h_angles_deg"]),w(z["spl_v_db"],z["v_angles_deg"]); T[hh]=(yaml.safe_load(open(f"runs/{n}/config.yaml",encoding="utf8"))["name"],H.mean(),H.std(),V.mean(),V.std(),*np.interp([900,1200],F,np.real(z["z_throat"])))
print("live48: runs",len(L),"distinct horns",len(T)); [print(hh,t[0],*[round(float(x),2) for x in t[1:]]) for hh,t in sorted(T.items(),key=lambda r:abs(r[1][1]-80)+abs(r[1][3]-50)+r[1][2]+r[1][4])[:8]]
