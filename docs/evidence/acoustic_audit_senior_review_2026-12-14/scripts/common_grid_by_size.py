import sys,csv,json,re,glob,os,collections,numpy as np
sys.path.insert(0,'.')
from hornlab_search.metrics.home_measurement import HOME_POLICY_V1 as P, measure_home
SC=r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/'
R=[r for r in csv.DictReader(open(SC+'full.csv',encoding='utf8')) if r['status']=='valid']
for r in R:
    r['dh']=r['path'].split('/')[-1].split('-')[0]; m=re.findall(r'/(20\d{6})T\d{6}Z',r['path']); r['day']=m[0] if m else r['utc'][:10].replace('-','')
    for k in('h_mean','h_rms','v_mean','v_rms','worst'): r[k]=float(r[k])
first={}
for r in R: first[r['dh']]=min(first.get(r['dh'],'9'),r['day'])
print('unique valid',len(first))
ok=lambda r:75<=r['h_mean']<=85 and 45<=r['v_mean']<=55
F18=np.array([250,315,400,500,643,828,1065,1370,1763,2269,2573,2919,3311,3756,4260,4832,6218,8000.])
def load(p): z=np.load(p+'/response.npz'); return {k:z[k] for k in('freqs_hz','h_angles_deg','v_angles_deg','spl_h_db','spl_v_db')}
ref=np.load(glob.glob('runs/20261201T024417Z-screen-89002b/designs/4f9521493af3/response.npz')[0])['freqs_hz']
def common(p):
    z=load(p); f=z['freqs_hz']; fn=ref[(ref>=f.min()-1e-6)&(ref<=f.max()+1e-6)]
    if len(f)==18 and np.allclose(f,ref): q=z
    else:
        q=dict(z)
        for k in('spl_h_db','spl_v_db'): q[k]=np.stack([np.interp(np.log(fn),np.log(f),z[k][:,j]) for j in range(z[k].shape[1])],1)
        q['freqs_hz']=fn
    f=q['freqs_hz']; o=measure_home(h_freqs_hz=f,h_angles_deg=q['h_angles_deg'],h_spl_db=q['spl_h_db'],v_freqs_hz=f,v_angles_deg=q['v_angles_deg'],v_spl_db=q['spl_v_db'],policy=P)
    return (max(o.h.rms.value,o.v.rms.value),o.h.mean.value,o.v.mean.value) if o.status=='valid' else None
def width(p):
    for d in(p,):
        try:
            q=json.load(open(d+'/status.json'))['size_feasibility']; return q['width_mm'],q['height_mm'],q['depth_mm']
        except Exception: pass
    try:
        rd=re.sub(r'/(verify/)?designs/.*','',p); h=p.split('/')[-1]
        for l in open(rd+'/search.ndjson',encoding='utf8'):
            if h in l:
                x=json.loads(l)
                if x['design_hash']==h: return 'bbox_m',x.get('bbox_m'),x.get('quadrants')
    except Exception as e: return repr(e)[:60]
C=[]
seen=set()
for r in sorted(R,key=lambda r:r['worst']):
    if r['dh'] in seen or not ok(r) or r['worst']>3.0: continue
    seen.add(r['dh']); C.append(r)
for lab,s in(('OLD <Dec7',[r for r in C if first[r['dh']]<'20261207']),('NEW',[r for r in C if first[r['dh']]>='20261207'][:150])):
    o=[]
    for r in s:
        c=common(r['path'])
        if c: o.append((c[0],r['worst'],r['dh'],first[r['dh']],r['n_f'],c[1],c[2],width(r['path']),r['path']))
    o.sort(key=lambda x:x[0]); print('\n',lab,'on common 18-bin grid, n',len(o))
    for x in o[:7]: print('%.3f native %.3f'%x[:2],x[2:5],'H%.1f V%.1f'%x[5:7],x[7],x[8][:60])
def tab(cap):
    for lab,f in(('old',lambda r:first[r['dh']]<'20261207'),('new',lambda r:first[r['dh']]>='20261207')):
        x=[r for r in R if ok(r) and f(r) and r['w'] and float(r['w'])<=cap]; b=min(x,key=lambda r:r['worst']); c=common(b['path']); print(cap,lab,b['dh'],first[b['dh']],'native',round(b['worst'],3),'nf',b['n_f'],'common18',round(c[0],3),[round(float(b[k])) for k in'whd'])
for cap in(355.6,420,500,600): tab(cap)
miss=[r for r in R if ok(r) and not r['w'] and r['worst']<4.19 and '/cache/' not in r['path']]
W=[(r['worst'],r['dh'],width(r['path'])) for r in miss]
print('corridor <4.19 rows w/o recorded width',len(W)); 
s=[]
for a,h,w in W:
    if w and w[0]=='bbox_m' and w[1]:
        b=np.array(w[1],float); s.append((a,h,np.round(b.ravel()*1000).tolist(),w[2]))
    else: s.append((a,h,w,None))
s.sort(key=lambda x: (x[2][1]-x[2][0]) if isinstance(x[2],list) and len(x[2])==6 else (x[2][0] if isinstance(x[2],list) else 0)); print(s[:6])
# pair shift 24->29
