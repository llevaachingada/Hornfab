"""Score the round-horn launch model and the KH-048 rule against stored 3D widths. Reads launch_proxy_pool output on stdin."""
import sys, json, numpy as np
R=[json.loads(l) for l in sys.stdin if l.startswith('{')]; F=[8,10,12.7,16]
for pl in 'HV':
    q=[r for r in R if r['pl']==pl and r['W'][0] is not None]
    for m,f in enumerate(F):
        y=np.array([r['Y'][m] if r['Y'][m] is not None else np.nan for r in q]); w=np.array([r['W'][m] for r in q]); o=np.array([r['old'][m] for r in q]); g=np.isfinite(y)
        s=lambda x:(np.corrcoef(x[g],y[g])[0,1],np.mean(x[g]-y[g]),np.std(x[g]-y[g]),np.median(np.abs(x[g]-y[g])))
        print(f'{pl} {f:>5} kHz n{g.sum()} | round model r%.2f bias%+.0f sd%.0f median miss %.0f'%s(w),'| KH-048 rule r%.2f bias%+.0f sd%.0f median miss %.0f'%s(o))
