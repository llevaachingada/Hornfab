import sys,json,glob,numpy as np,pandas as pd; sys.path.insert(0,"docs/evidence/reference_speaker_2026-12-14/scripts"); import hf_family_c as F, wide_family_c as W
E=pd.read_csv("runs/analysis/expand_desc.csv"); E=E[~E.name.isin(["hf21_p3_60"])]; D=pd.read_csv("runs/analysis/load_pool.csv"); out=[]
def h15(I,i,a): z,r=I[i,:,2],I[i,:,a]; j=int(np.flatnonzero(r>=19.05)[0]); return z[j-1]+(19.05-r[j-1])*(z[j]-z[j-1])/(r[j]-r[j-1])
for r in D[D.name.isin(["hf21_p3_60","wide21_lean_waist"])].drop_duplicates("hash").itertuples():
    k=json.load(open(f"runs/{r.run}/designs/{r.hash}/design.json"))["params"]["grid"]["knobs"]; I=(F.quarter if r.name[0]=="h" else W.lean)(k); o=r._asdict(); o.pop("Index"); out.append(dict(o,h15=h15(I,0,0),v15=h15(I,-1,1),W=2*I[...,0].max(),Ht=2*I[...,1].max(),Dp=I[...,2].max()))
A=pd.concat([E,pd.DataFrame(out)]); A["Ht"]=np.where(A.Ht<135,2*A.Ht,A.Ht); A.to_csv("runs/analysis/expand_all.csv",index=False)
T=["Le","r_830","r_900","h127","hm","hr","vm","vr","hand","nl60"]
for n in ("P50_pinched_cma","P60_pinched_cma","hf21_p3_60","wide21_lean_waist"):
    d=A[A.name==n]; d=d[d.nl60<d.nl60.quantile(.9)]; X=d[["h15","v15","W","Ht","Dp"]]; Z=((X-X.mean())/X.std()).assign(c=1).values; 
    print("\n",n,len(d),"h15 %.0f-%.0f v15 %.0f-%.0f"%(*d.h15.quantile([.1,.9]),*d.v15.quantile([.1,.9])),"corr h15~v15 %.2f"%d.h15.corr(d.v15)); R={}
    for t in T:
        b,*_=np.linalg.lstsq(Z,d[t].values,rcond=None); R[t]=[b[0]/X.h15.std()*10,b[1]/X.v15.std()*10]
    print(pd.DataFrame(R,index=["+10 mm side","+10 mm top"]).round(3).to_string())
print("\nmatched pairs (W,H,D 5%; other plane 10%; this plane >=15% longer), no row reused")
for lab,x,o in (("side longer","h15","v15"),("top longer","v15","h15")):
    res=[]
    for n,d in A.groupby("run"):
        d=d[d.nl60<25]; d=d.sort_values(x); used=set(); v=d[["W","Ht","Dp",o,x]].values; Y=d[T].values
        for i in range(len(d)):
            if i in used: continue
            q=(abs(v[:,:3]/v[i,:3]-1)<.05).all(1)&(abs(v[:,3]/v[i,3]-1)<.10)&(v[:,4]/v[i,4]>1.15); c=[j for j in np.flatnonzero(q) if j not in used]
            if c: j=min(c,key=lambda j:abs(v[j,:4]/v[i,:4]-1).sum()); used|={i,j}; res.append((d.name.iloc[0],v[j,4]-v[i,4],*(Y[j]-Y[i])))
    R=pd.DataFrame(res,columns=["name","mm"]+T); print(lab,len(R)); print(R.groupby("name").median(numeric_only=True).assign(n=R.groupby("name").size()).round(3).to_string()); print("  share Le better %.0f%%, H127 wider %.0f%%"%(100*(R.Le<0).mean(),100*(R.h127>0).mean()))
