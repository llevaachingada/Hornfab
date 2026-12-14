import sys,glob,json,numpy as np,csv,re
sys.path.insert(0,'.')
from hornlab_search.metrics.home_measurement import HOME_POLICY_V1 as P, measure_home
def load(d): 
    z=np.load(d+'/response.npz'); return {k:z[k] for k in('freqs_hz','h_angles_deg','v_angles_deg','spl_h_db','spl_v_db','z_throat') if k in z.files}
def m(z,idx=None):
    f=z['freqs_hz']; i=np.arange(len(f)) if idx is None else np.asarray(idx)
    o=measure_home(h_freqs_hz=f[i],h_angles_deg=z['h_angles_deg'],h_spl_db=z['spl_h_db'][i],v_freqs_hz=f[i],v_angles_deg=z['v_angles_deg'],v_spl_db=z['spl_v_db'][i],policy=P)
    return o
def w(o): return max(o.h.rms.value,o.v.rms.value) if o.status=='valid' else o.status
g=lambda p: glob.glob('runs/'+p)[0]
D={'e914':g('20261211T144842Z*/designs/e914a2d42736'),'4f95':g('20261201T024417Z-screen-89002b/designs/4f9521493af3'),'5605':g('20261116T145634Z-screen-e4c778/designs/560560538705'),'9d5f':g('20261201T011511Z*/designs/9d5f6c424b9a'),'34c1':g('20261201T002755Z*/designs/34c1edbce8ec'),'570c_s':g('20261116T145634Z*/designs/570c5fce85a0'),'570c_v':g('20261116T145634Z*/verify/designs/570c5fce85a0'),'4086_s':g('20261211T144842Z*/designs/4086770a3c43'),'4086_v':g('20261211T144842Z*/verify/designs/4086770a3c43'),'0998_v':g('20261203T023110Z*/verify/designs/099892745abd')}
Z={k:load(v) for k,v in D.items()}
for k in('4f95','5605','e914','4086_v'): print(k,len(Z[k]['freqs_hz']),np.round(Z[k]['freqs_hz']).astype(int).tolist(),'ang',Z[k]['h_angles_deg'].min(),Z[k]['h_angles_deg'].max(),len(Z[k]['h_angles_deg']))
def drift(o):
    r=[]
    for p,lo,hi in((o.h,900,8000),(o.v,1600,8000)):
        f=np.array(p.bin_freqs_hz);x=np.array([np.nan if q is None else q for q in p.bin_widths_deg]);c=(lo*hi)**.5
        r.append((round(float(np.nanmean(x[f>c])-np.nanmean(x[f<=c])),2),round(float(np.nanmax(abs(x-p.mean.value))),2)))
    return r
f18=Z['4f95']['freqs_hz']
for k,z in Z.items():
    f=z['freqs_hz']; o=m(z); idx=sorted({int(np.argmin(abs(np.log2(f/x)))) for x in f18}); 
    re=np.real(z['z_throat']) if 'z_throat' in z else None
    print(k,'native',len(f),round(w(o),3),'| nearest-18 grid',len(idx),w(m(z,idx)),'| H/V drift,maxres',drift(o),'| Re z interp@900',None if re is None else round(float(np.interp(np.log(900),np.log(f),re)),3),'700-900 bins',None if re is None else [(int(a),round(float(b),3)) for a,b in zip(f,re) if 650<=a<=1150])
# interpolate each design's dB cuts from 29-grid onto the exact 18 grid (bounds the grid effect)
def rs(z,fn):
    f=z['freqs_hz'];o=dict(z);o['freqs_hz']=fn
    for k in('spl_h_db','spl_v_db'): o[k]=np.stack([np.interp(np.log(fn),np.log(f),z[k][:,j]) for j in range(z[k].shape[1])],1)
    return o
for k in('4086_v','570c_v','0998_v','e914'): print(k,'resampled to exact 18',round(w(m(rs(Z[k],f18))),3))
# screen->verify shift, by n_f, over all pairs
R=list(csv.DictReader(open(r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/full.csv',encoding='utf8')))
s={};v={}
for r in R:
    if r['status']!='valid': continue
    h=r['path'].split('/')[-1]; (v if r['tier']=='verify' else s).setdefault(h,[]).append((int(r['n_f']),float(r['worst']),r['path']))
import collections
P2=collections.defaultdict(list)
for h in v:
    for nf,wv,p in v[h][:1]:
        if h in s:
            for a in {x[0]:x for x in s[h]}.values(): P2[(a[0],nf)].append((wv-a[1],h,a[1],wv))
for k,x in sorted(P2.items()):
    d=np.array([i[0] for i in x]); lo=[i for i in x if i[2]<4]; dl=np.array([i[0] for i in lo])
    print(k,'n',len(d),'median shift',round(float(np.median(d)),3),'p10/p90',np.round(np.percentile(d,[10,90]),3),'| screen<4: n',len(dl),np.round([np.median(dl),*np.percentile(dl,[10,90])],3) if len(dl) else '')
