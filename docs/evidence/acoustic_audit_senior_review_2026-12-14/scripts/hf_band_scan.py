import csv,sys,numpy as np,glob,os,json
sys.path.insert(0,'.')
from hornlab_search.metrics.home_measurement import HomePolicy,PlanePolicy,measure_plane
from hornlab_search.metrics.polar import beamwidth_deg
R=[r for r in csv.DictReader(open(r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/full.csv',encoding='utf8')) if r['fmax'] and float(r['fmax'])>=12000]
print('responses reaching >=12 kHz',len(R))
out=[];seen=set()
paths=[(r['path'],r['w']) for r in R]+[(os.path.dirname(p).replace('\\','/'),'') for p in glob.glob('cache/solve/*/*/response.npz')]
def conn(a,s):
    i0=int(np.argmin(abs(a)));t=s[i0]-6.0206;w=0
    for st in(1,-1):
        i=i0
        while 0<=i+st<len(a) and s[i+st]>t: i+=st
        if not 0<=i+st<len(a): return np.nan
        w+=abs(a[i])+abs(a[i+st]-a[i])*(s[i]-t)/(s[i]-s[i+st])
    return w
for p,w in paths:
    try: z=np.load(p+'/response.npz'); f=z['freqs_hz']
    except Exception: continue
    s=(f>=8000)&(f<=12700)
    if s.sum()<3 or f.max()<12000: continue
    h=np.array([conn(z['h_angles_deg'],x) for x in z['spl_h_db'][s]]);v=np.array([conn(z['v_angles_deg'],x) for x in z['spl_v_db'][s]])
    if np.isnan(h).any() or np.isnan(v).any(): continue
    out.append((np.ptp(h),h.mean(),h.min(),v.mean(),np.ptp(v),int(s.sum()),f.min(),p,w))
d={}
for o in out:
    k=o[7].split('/')[-1].split('-')[0]
    if k not in d or o[5]>d[k][5]: d[k]=o
print('unique with >=3 valid bins 8-12.7k',len(d))
g=[o for o in d.values() if 70<=o[2] and o[1]<=90 and 40<=o[3]<=60]
print('H min>=70 over 8-12.7k & V mean 40-60:',len(g))
for o in sorted(d.values(),key=lambda o:-o[2] if o[1]<=90 and 40<=o[3]<=60 else 0)[:12]: print('Hmean %.1f Hmin %.1f Hrange %.1f | Vmean %.1f Vr %.1f n%d fmin %.0f'%(o[1],o[2],o[0],o[3],o[4],o[5],o[6]),o[7][:110],o[8][:6])
print([ (k,'%.1f %.1f'%(d[k][1],d[k][2])) for k in d if k in('e914a2d42736','d18619ed243c','31fa70323106','4086770a3c43')])
