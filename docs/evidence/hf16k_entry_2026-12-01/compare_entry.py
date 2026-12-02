"""HF16K WP3 batch 2: qt_style_entry V +6/+12 vs v04+waist parent; piston table (all 25 freqs) + a01=0.2 bracket robust-gain rule."""
import json, sys, numpy as np
D='docs/evidence/'
par=json.load(open(D+'hf16k_src_2026-12-01/wp2a_v04w.json'))
var={k:json.load(open(D+f'hf16k_entry_2026-12-01/wp2a_entry_{k}.json')) for k in ('v6','v12','vm6','vm12')}
F=[r['f'] for r in par['S0']]
print("f_kHz | parent H/V/D45 DI | v6 dH dV dD dDI dAxis | v12 ... | vm6 ... | vm12 dH dV dD dDI dAxis")
for i,f in enumerate(F):
    p=par['S0'][i]; s=f"{f/1e3:6.2f} | {p['bw_h']:5.1f}/{p['bw_v']:4.1f}/{p['bw_d45']:4.1f} {p['di']:5.1f}"
    for k in ('v6','v12','vm6','vm12'):
        q=var[k]['S0'][i]; s+=f" | {q['bw_h']-p['bw_h']:+5.1f} {q['bw_v']-p['bw_v']:+5.1f} {q['bw_d45']-p['bw_d45']:+5.1f} {q['di']-p['di']:+4.1f} {q['axis_db']-p['axis_db']:+4.1f}"
    print(s)
print("\nRobust-gain rule (a01=0.2, phases 0/90/180/270): min over phases of (variant - parent) per plane, f >= 10 kHz")
for i,f in enumerate(F):
    if f<10000: continue
    s=f"{f/1e3:6.2f}"
    for k in ('v6','v12','vm6','vm12'):
        dmin={pl:min(var[k]['bracket'][f'a01=0.2@{ph}'][i][pl]-par['bracket'][f'a01=0.2@{ph}'][i][pl] for ph in (0,90,180,270)) for pl in ('bw_h','bw_v','bw_d45')}
        dmax={pl:max(var[k]['bracket'][f'a01=0.2@{ph}'][i][pl]-par['bracket'][f'a01=0.2@{ph}'][i][pl] for ph in (0,90,180,270)) for pl in ('bw_h','bw_v','bw_d45')}
        s+=f" | {k}: H[{dmin['bw_h']:+.1f},{dmax['bw_h']:+.1f}] V[{dmin['bw_v']:+.1f},{dmax['bw_v']:+.1f}] D[{dmin['bw_d45']:+.1f},{dmax['bw_d45']:+.1f}]"
    print(s)
