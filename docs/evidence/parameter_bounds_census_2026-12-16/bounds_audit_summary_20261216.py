import json, pathlib as P, collections as C, numpy as np, sys
root=P.Path(__file__).resolve().parent
files=list(root.glob('cma_bounds_census_20261216_*.json'))
print('files',[p.name for p in files])
d=[json.loads(p.read_text()) for p in files]
total=C.Counter(); skips=C.Counter()
for z in d:total.update(z['total']);skips.update(z['skips'])
allr=list({r['path']:r for z in d for r in z['runs']}.values())
print('logs',sum(z['logs'] for z in d),'totals',total,'skips',skips,'matched',len(allr))
def stat(rs):
 n=sum(r['n'] for r in rs); k=sum(r['dim']*r['n'] for r in rs); t=sum(r['top_n'] for r in rs)
 div=lambda a,b: round(100*a/b,1) if b else None
 return dict(runs=len(rs),rows=n,dims=k,near=sum(r['near'] for r in rs),near_pct=div(sum(r['near'] for r in rs),n),exact=sum(r['exact'] for r in rs),exact_pct=div(sum(r['exact'] for r in rs),n),cell_pct=div(sum(r['cells'] for r in rs),k),top_near_pct=div(sum(r['top_near'] for r in rs),t),top_cell_pct=div(sum(r['top_cells'] for r in rs),sum(r['top_n']*r['dim'] for r in rs)),wall=sum(bool(r['wall']) for r in rs),bestwall=sum(bool(r['bestwall']) for r in rs),wall2=sum(len(r['wall'])>=2 for r in rs),knobspan10=sum(r['span10'] for r in rs),knobspan25=sum(r['span25'] for r in rs),knobtotal=sum(r['dim'] for r in rs),smallspan=sum(r['spanmed']<.25 for r in rs),smallsigma=sum(isinstance(r['sigma'],(float,int)) and r['sigma']<=.075 for r in rs),tiny_tail=sum(r['tailspanmed']<.1 for r in rs),flat=sum(r['gain']<.01 for r in rs),flat_small=sum(r['gain']<.01 and r['tailspanmed']<.1 for r in rs),flat_wall=sum(r['gain']<.01 and bool(r['wall']) for r in rs),step02=sum(r['step02'] for r in rs),steps=sum(r['n']-1 for r in rs),unique=sum(r['unique'] for r in rs))
for label,rs in [('all',allr),('>=30',[r for r in allr if r['n']>=30]),('>=100',[r for r in allr if r['n']>=100]),('Dec12+', [r for r in allr if P.Path(r['path']).name[:8]>='20261212' and P.Path(r['path']).name[:8].isdigit() and r['n']>=30]),('Dec1+', [r for r in allr if P.Path(r['path']).name[:8]>='20261201' and P.Path(r['path']).name[:8].isdigit() and r['n']>=30])]:
 print(label,stat(rs))
rs=[r for r in allr if r['n']>=30]
for field in ['algorithm','family']:
 for name,n in C.Counter(r[field] for r in rs).most_common(15):
  sub=[r for r in rs if r[field]==name];print(field,name,stat(sub))
print('top wall knobs',C.Counter((w[0],w[1]) for r in rs for w in r['wall']).most_common(25))
for r in sorted(rs,key=lambda r:(len(r['wall']),r['n']),reverse=True)[:12]:
 print('WALL',r['path'],r['name'],r['n'],r['sigma'],'gain',round(r['gain'],4),'span',round(r['spanmed'],3),'wall',r['wall'])
for r in sorted([r for r in rs if r['gain']<.01],key=lambda r:r['tailspanmed'])[:12]:
 print('FLAT',r['path'],r['name'],r['n'],r['sigma'],'gain',round(r['gain'],4),'span',round(r['spanmed'],3),'tail',round(r['tailspanmed'],3),'step',round(r['stepmed'],4),'wall',r['wall'])
for r in sorted([r for r in rs if r['family']=='sculpted_rosse_dir_v2p'],key=lambda r:r['path'],reverse=True)[:12]:
 print('V2P',r['path'],r['name'],r['n'],r['sigma'],'gain',round(r['gain'],4),'span',round(r['spanmed'],3),'wall',r['wall'])
