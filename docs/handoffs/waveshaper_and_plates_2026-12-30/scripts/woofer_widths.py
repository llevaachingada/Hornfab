"""woofer_widths.py R97_FOLDER   -6 dB half beam width, H and V, of woofer and horn inside the solved complete speakers (dense grid)."""
import numpy as np, sys
R=sys.argv[1]
def width(a,L,drop=6.):
    # walk out from the axis on each side until the level first falls below axis-drop
    a=np.asarray(a,float); i0=np.argmin(abs(a)); L=L-L[i0]; out=[]
    for d in (1,-1):
        i=i0; w=None
        while 0<=i+d<len(a):
            if L[i+d]<=-drop:
                w=abs(np.interp(-drop,[L[i+d],L[i]],[a[i+d],a[i]])) ; break
            i+=d
        out.append(w if w is not None else np.inf)
    return out
def show(name):
    z=np.load(f'{R}/system_runs/campaign_home_2026-12-11_epw8/cases/{name}/case/fields.npz',allow_pickle=True)
    f=z['frequencies_hz'] if 'frequencies_hz' in z.files else z[[k for k in z.files if 'freq' in k][0]]
    a=z[[k for k in z.files if 'angle' in k][0]]
    p=z['pressure']
    return f,np.asarray(a,float),p,z.files
f,a,p,files=show('sloop_pl_B1_12p_12_280__0_full'); print(files); print(p.shape,a[:3],a[-3:],len(f)); print(np.round(f,0))
fmt=lambda w: '  >90' if not np.isfinite(w) else f'{w:5.0f}'
for name in ('sloop_pl_B1_12p_12_280__0_full','sloop_pl_spk_lt_load_12_280__0_full'):
    f,a,p,_=show(name); print('\n',name); print('  Hz | woofer: H(+/-)  V up/down | horn: H(+/-)  V up/down   (half widths, deg)')
    for i in range(len(f)):
        if f[i]<250 or f[i]>4100: continue
        db=lambda s,c: 20*np.log10(abs(p[i,s,c])+1e-30)
        w=[width(a,db(1,0)),width(a,db(1,1)),width(a,db(0,0)),width(a,db(0,1))]
        print(f'{f[i]:6.0f}|',' '.join(fmt(x) for x in w[0]),' ',' '.join(fmt(x) for x in w[1]),' |',' '.join(fmt(x) for x in w[2]),' ',' '.join(fmt(x) for x in w[3]))
