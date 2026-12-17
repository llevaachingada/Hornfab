import json, math, collections as C, pathlib as P, numpy as np, yaml, re, os
root=P.Path(__file__).resolve().parents[1]
def readj(p):
 try: return json.loads(p.read_text(encoding='utf-8-sig'))
 except Exception: return {}
def config(p):
 d=readj(p/'run.json').get('config')
 if isinstance(d,dict) and d.get('bounds'): return d
 try: return yaml.safe_load((p/'config.yaml').read_text(encoding='utf-8-sig')) or {}
 except Exception: return {}
def num(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def params(r):
 p=r.get('params') or {}
 return (p.get('grid') or {}).get('knobs',p)
def bounds(c):
 return {k:(float(v['lo']),float(v['hi'])) for k,v in (c.get('bounds') or {}).items() if isinstance(v,dict) and v.get('search') is not False and num(v.get('lo')) and num(v.get('hi')) and v['hi']>v['lo']}
def family(c):
 return (((c.get('generator') or {}).get('rows') or {}).get('type') or c.get('family') or '?')
paths=[p.parent for p in (root/'runs').glob('*/search.ndjson') if (p.parent/'cma').is_dir() and p.stat().st_size>=350000]
import sys
paths.sort(key=lambda p:(p.name[:8].isdigit(),p.name),reverse=True)
allcount=len(paths)
paths=[p for p in paths if (p/'search.ndjson').stat().st_size>=100000]
print('SIZE FILTER',len(paths),flush=True)
start=int(sys.argv[1]) if len(sys.argv)>1 else 0
limit=int(sys.argv[2]) if len(sys.argv)>2 else 400
paths=paths[start:start+limit]
print('LOGS',allcount,'slice',start,len(paths),flush=True)
out=[]; skips=C.Counter(); total=C.Counter()
for i,p in enumerate(paths):
 try:
  c=config(p); b=bounds(c); rows=[]; raw=0; ok=0; cached=0; invalid=0; seen=set()
  with (p/'search.ndjson').open(encoding='utf-8-sig',errors='replace') as f:
   for line in f:
    try:r=json.loads(line)
    except Exception:continue
    raw+=1
    if r.get('ok') is not True: invalid+=1;continue
    ok+=1
    if r.get('cached'):cached+=1;continue
    if not num(r.get('objective')):continue
    # count new valid scored observations; retain one mode per run later
    a=params(r)
    if not isinstance(a,dict):continue
    rows.append((r.get('mode','?'),r['objective'],a,r.get('design_hash'),r.get('seconds',{})))
  total.update(raw=raw,ok=ok,cached=cached,invalid=invalid,new_scored=len(rows))
  if not b:skips['no_bounds']+=1;continue
  if not rows:skips['no_new_valid']+=1;continue
  mode=C.Counter(x[0] for x in rows).most_common(1)[0][0]
  rr=[x for x in rows if x[0]==mode]
  keys=[k for k in b if all(num(r[2].get(k)) for r in rr)]
  if not keys:skips['no_matching_knobs']+=1;continue
  if len(keys)!=len(b):skips['partial_knobs']+=1;continue
  lo=np.array([b[k][0] for k in keys]); hi=np.array([b[k][1] for k in keys])
  x=(np.array([[r[2][k] for k in keys] for r in rr])-lo)/(hi-lo)
  bad=np.any((x< -1e-6)|(x>1+1e-6),axis=1)
  if bad.any():skips['out_of_box_runs']+=1
  rr=[r for r,z in zip(rr,bad) if not z];x=x[~bad]
  if not rr:skips['all_out_of_box']+=1;continue
  n=len(rr); dim=len(keys); y=np.array([r[1] for r in rr]); order=np.argsort(y); top=order[:max(3,math.ceil(n/10))]
  near=(x<=.03)|(x>=.97); exact=(x<=1e-6)|(x>=1-1e-6)
  fl=np.mean(x[top]<=.03,axis=0); fh=np.mean(x[top]>=.97,axis=0)
  al=np.mean(x<=.03,axis=0); ah=np.mean(x>=.97,axis=0)
  span=np.ptp(x,axis=0); qspan=np.quantile(x,.95,axis=0)-np.quantile(x,.05,axis=0)
  tail=x[n//2:]; tailspan=np.ptp(tail,axis=0); step=np.sqrt(np.mean(np.diff(x,axis=0)**2,axis=1)) if n>1 else np.array([])
  wall=[(k,'lo' if fl[j]>=.5 else 'hi',round(float(max(fl[j],fh[j])),3),round(float(al[j] if fl[j]>=.5 else ah[j]),3),b[k]) for j,k in enumerate(keys) if max(fl[j],fh[j])>=.5]
  bestwall=[(k,'lo' if x[order[0],j]<=.03 else 'hi',round(float(x[order[0],j]),4)) for j,k in enumerate(keys) if near[order[0],j]]
  gain=float((min(y[:max(1,n//2)])-min(y))/max(abs(min(y[:max(1,n//2)])),1e-12))
  d=dict(path=str(p.relative_to(root)),name=c.get('name'),family=family(c),algorithm=(c.get('search') or {}).get('algorithm','?'),sigma=(c.get('search') or {}).get('sigma0'),budget=(c.get('search') or {}).get('budget'),n=n,dim=dim,mode=mode,raw=raw,invalid=invalid,cached=cached,bad=int(bad.sum()),near=int(near.any(axis=1).sum()),exact=int(exact.any(axis=1).sum()),cells=int(near.sum()),exact_cells=int(exact.sum()),top_n=len(top),top_near=int(near[top].any(axis=1).sum()),top_cells=int(near[top].sum()),wall=wall,bestwall=bestwall,span10=int((span<.10).sum()),span25=int((span<.25).sum()),qspan25=int((qspan<.25).sum()),tailspan10=int((tailspan<.10).sum()),spanmed=float(np.median(span)),qspanmed=float(np.median(qspan)),tailspanmed=float(np.median(tailspan)),stepmed=float(np.median(step)) if len(step) else None,step01=int((step<.01).sum()),step02=int((step<.02).sum()),best=float(min(y)),gain=gain,unique=len({r[3] for r in rr if r[3]}),knobs=[dict(k=k,lo=b[k][0],hi=b[k][1],span=round(float(span[j]),4),qspan=round(float(qspan[j]),4),tail=round(float(tailspan[j]),4),best=round(float(x[order[0],j]),4),lo_all=round(float(al[j]),4),hi_all=round(float(ah[j]),4),lo_top=round(float(fl[j]),4),hi_top=round(float(fh[j]),4)) for j,k in enumerate(keys)])
  out.append(d)
 except Exception as e:skips[type(e).__name__]+=1
 if i%5==0 or i==len(paths)-1:
  dest=root/'scratch'/f'cma_bounds_census_20261216_{start}.json'
  dest.write_text(json.dumps(dict(total=total,skips=skips,logs=i+1,runs=out)),encoding='utf-8')
  print('PROGRESS',i,len(out),flush=True)
print('DONE',total,skips,len(out),flush=True)
