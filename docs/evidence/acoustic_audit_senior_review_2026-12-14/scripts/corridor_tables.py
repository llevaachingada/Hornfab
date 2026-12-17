import csv,re,collections,statistics as st
R=list(csv.DictReader(open(r'C:/Users/hunte/Hrns/hornlab-search/runs/analysis/senior_review_2026-12-14/full.csv',encoding='utf8')))
F=lambda x: float(x) if x not in('',None) else None
print(len(R),collections.Counter((r['tier'],r['status']) for r in R))
def day(p):
    m=re.search(r'/(20\d{6})T\d{6}Z',p); return m.group(1) if m else None
mm=0;mx=0;nn=0
for r in R:
    r['dh']=r['path'].split('/')[-1]; r['day']=day(r['path']) or r['utc'][:10].replace('-','')
    for k in('h_mean','h_rms','v_mean','v_rms','worst','rec_worst','objective','re700_900','re900_5600','w','h','d'): r[k]=F(r[k]) 
    if r['worst'] is not None and r['rec_worst'] is not None:
        nn+=1; d=abs(r['worst']-r['rec_worst']); mx=max(mx,d); mm+=d>1e-6
print('recorded-w1 comparisons',nn,'mismatch>1e-6',mm,'max',mx)
V=[r for r in R if r['status']=='valid']
first={}
for r in V:
    if r['dh'] not in first or r['day']<first[r['dh']]: first[r['dh']]=r['day']
best={}
for r in V:
    if r['dh'] not in best or r['worst']<best[r['dh']]['worst']: best[r['dh']]=r
D=list(best.values()); print('unique valid designs',len(D))
ok=lambda r:75<=r['h_mean']<=85 and 45<=r['v_mean']<=55
E=[r for r in D if ok(r)]
print('both corridor',len(E))
def era(d): return 'pre1114' if d<'20261114' else 'm1' if d<'20261125' else 'm2' if d<'20261130' else 'w1' if d<'20261207' else 'w2'
for e in('pre1114','m1','m2','w1','w2'):
    a=[r for r in D if era(first[r['dh']])==e]; b=[r for r in a if ok(r)]
    w=sorted(r['worst'] for r in b)
    print(e,'valid',len(a),'corr',len(b),round(len(b)/max(1,len(a))*100,1),'% best corr',w[:3],'n<=3',sum(x<=3 for x in w),'n<=4',sum(x<=4 for x in w),'median(all)',round(st.median([r['worst'] for r in a]),3) if a else None,'n<2',sum(x<2 for x in w))
def show(L,n=15):
    for r in sorted(L,key=lambda r:r['worst'])[:n]:
        print(first[r['dh']],r['tier'],r['dh'],'W%.3f H%.2f/%.2f V%.2f/%.2f'%(r['worst'],r['h_mean'],r['h_rms'],r['v_mean'],r['v_rms']),'nf',r['n_f'],'wxhxd',[round(r[k]) if r[k] else None for k in'whd'],'re79',r['re700_900'] and round(r['re700_900'],3),'re956',r['re900_5600'] and round(r['re900_5600'],3),r['path'][:75])
print('\nTOP corridor before Dec 7'); show([r for r in E if first[r['dh']]<'20261207'],15)
print('\nTOP corridor before Dec 9'); show([r for r in E if first[r['dh']]<'20261209'],6)
print('\nTOP corridor before Dec10'); show([r for r in E if first[r['dh']]<'20261210'],6)
print('\nTOP corridor overall by run'); 
br={}
for r in sorted(E,key=lambda r:r['worst']): br.setdefault(re.sub(r'/(verify/)?designs/.*','',r['path']),r)
show(br.values(),25)
print('\nany angle top'); show(D,8)
print('\n<=355.6 wide, corridor'); show([r for r in E if r['w'] and r['w']<=355.6],12)
print('\n<=356 wide any angle (|miss|<3)'); show([r for r in D if r['w'] and r['w']<=356 and 72<=r['h_mean']<=88 and 42<=r['v_mean']<=58],8)
print('\n<=420 wide'); show([r for r in E if r['w'] and r['w']<=420],12)
print('\n<=420 before dec7'); show([r for r in E if r['w'] and r['w']<=420 and first[r['dh']]<'20261207'],4)
for h in('e914a2d42736','570c5fce85a0','34c1edbce8ec','11f1bdb1a69f','0bd4e9795ca3','b8675f98dee6','9dbd798a252a','099892745abd','bc883f25e3f6'):
    print(h); show([r for r in V if r['dh']==h],6)
