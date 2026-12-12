import json, numpy as np
rows=[json.loads(l) for l in open('runs/20261211T144842Z-screen-f95f7c/search.ndjson')]
K=['g_width_mm','g_height_mm','g_angle_v_deg','g_apex_shift_v','g_angle_h_deg','g_angle_d_deg','g_apex_shift','g_apex_radius','g_apex_radius_v','g_k','g_q']
X=[];y=[];yh=[];yv=[]
for r in rows:
    t=r.get('terms') or {}
    if not r.get('ok') or t.get('w1_worst_rms_deg') is None: continue
    kn=r['params']['grid']['knobs']
    X.append([kn[k] for k in K]); y.append(t['w1_worst_rms_deg']); yh.append(t['w1_h_rms_deg']); yv.append(t['w1_v_rms_deg'])
X=np.array(X);y=np.array(y);yh=np.array(yh);yv=np.array(yv)
print('n',len(y),'W1 range %.2f-%.2f'%(y.min(),y.max()))
mu=X.mean(0);sd=X.std(0)
print('knob spans (min..max):'); [print('  %-16s %8.3f .. %8.3f'%(k,a,b)) for k,a,b in zip(K,X.min(0),X.max(0))]
Z=(X-mu)/sd
# restrict to near-basin rows (W1 < 3) to keep local
sel=y<3.0
for name,yy in (('worst',y),('H rms',yh),('V rms',yv)):
    A=np.c_[np.ones(sel.sum()),Z[sel]]
    lam=1.0
    beta=np.linalg.solve(A.T@A+lam*np.diag([0]+[1]*len(K)),A.T@yy[sel])
    res=yy[sel]-A@beta; r2=1-res.var()/yy[sel].var()
    # loo-ish: 5-fold CV r2
    idx=np.arange(sel.sum()); rng=np.random.default_rng(0); rng.shuffle(idx); cvres=np.zeros_like(yy[sel])
    for f in range(5):
        te=idx[f::5]; tr=np.setdiff1d(idx,te)
        b=np.linalg.solve(A[tr].T@A[tr]+lam*np.diag([0]+[1]*len(K)),A[tr].T@yy[sel][tr]); cvres[te]=yy[sel][te]-A[te]@b
    cvr2=1-cvres.var()/yy[sel].var()
    print(f'\n{name}: n={sel.sum()} fit R2={r2:.2f} 5-fold CV R2={cvr2:.2f}; effect per +36.9 mm width = {beta[1]/sd[0]*36.9:+.3f} deg; per -1.05 deg angle_v = {-beta[3]/sd[2]*1.05:+.3f}; per +0.029 apex_shift_v = {beta[4]/sd[3]*0.029:+.3f}; per -8.9 mm height {-beta[2]/sd[1]*8.9:+.3f}')
