"""Design ten wide horns against the measured weak spots. A model learned from 755 solved wide horns (archive_learn.py) predicts each result from the shape; knobs of the wall law are tuned against it under size and shape rules.
The model knows no pinched horns: for pinched ones it judges body and mouth only. It is a guide for choosing starts, never a result."""
import sys, json, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, pandas as pd, wall_law_family as WL; from shape_study import R; from shape_rule import wall; from concurrent.futures import ProcessPoolExecutor
def feats(I):
    """same features as archive_learn, from the side, 45 deg and top rows"""
    o = {}; at = lambda r, t, x: t[np.flatnonzero(r >= x)[0]] if (r >= x).any() else np.nan; S = {}
    for nm, i in (("side", 0), ("top", -1)):
        q = np.c_[I[i, :, 2], np.hypot(I[i, :, 0], I[i, :, 1])]; z, r, t = S[nm] = wall(q); w = int(r[:len(r)//2].argmin()); k = np.flatnonzero(t >= 60); m = r[k[0]] if len(k) else r[-1]; o[nm+"_mouth"] = 2*m; o[nm+"_mouth_z"] = z[k[0]] if len(k) else z[-1]
        for x in (15., 20., 30.): o[f"{nm}_ang{x:.0f}"] = at(r[w:], t[w:], x)
        b = (r > .35*m) & (r < .7*m); o[nm+"_body"] = np.median(t[b]); o[nm+"_late"] = np.interp(.85*m, r[w:], t[w:])-o[nm+"_body"]; o[nm+"_z20"] = np.interp(20., r[w:], z[w:]); o[nm+"_lip"] = q[:, 0].max()
    d = I[len(I)//2, :, 2].max(); o["lead"] = o["top_lip"]-o["side_lip"]; o["corner_lead"] = d-max(o["top_lip"], o["side_lip"]); o["W"] = 2*I[0, :, 0].max(); o["Ht"] = 2*I[-1, :, 1].max(); g = lambda n, x: np.interp(x, S[n][0], S[n][1]); o["area30"] = g("side", 30)*g("top", 30); o["area60"] = g("side", 60)*g("top", 60); return o
M = None
def model():
    global M
    if M is None:
        from sklearn.ensemble import RandomForestRegressor as RF; X = pd.read_csv(R/"data/shape_study/land_X.csv", index_col=0); Y = pd.read_csv(R/"data/shape_study/land_Y.csv", index_col=0); ok = X.notna().all(axis=1) & Y.drop(columns=["id", "pool"]).notna().all(axis=1) & Y.H_body.between(60, 110) & Y.V_body.between(30, 85); M = (list(X.columns), {y: RF(160, min_samples_leaf=3, random_state=0, n_jobs=1).fit(X[ok].values, Y[y][ok].values) for y in Y.columns if y not in ("id", "pool")})
    return M
def predict(o): c, f = model(); x = np.array([[o[k] for k in c]]); return {y: float(m.predict(x)[0]) for y, m in f.items()}
def cost(y, v, kl): p = lambda a, s: (max(0., a)/s)**2; return p(abs(y["H_body"]-79)-1, 4)+p(-y["H_mid_dip"]-1.5, 3)+p(-y["H_top_drop"]-1, 4)+p(abs(y["V_body"]-v)-1, 4)+p(-y["V_top_drop"]-1, 4)+p(y["V_wobble"]-2, 2)+p(y["H_wobble"]-2, 2)+p(y["V_2k"]-v-4, 10)+kl*p(.36-y["load_900"], .08)+kl*p(.95-y["load_1200"], .2)
KN = dict(pinch_in=(10, 26), turn_h=(1., 2.), turn_v=(.5, 1.6), a_h=(38, 52), a_v=(18, 33), v_in=(5, 22), w=(0, 0), h=(0, 0), depth=(95, 200), lead=(10, 40), sweep=(0, 12), n=(2.8, 5.5), rho_h=(10, 24), rho_v=(6, 11), blend=(.1, .9), wide=(2.6, 4.5))
def tune(job):
    """CMA on the wall-law knobs against the learned model; hard shape rules: top/bottom lead >= 8 mm, steepest turn <= 2.1 deg/mm"""
    os.environ["OMP_NUM_THREADS"] = "1"; import cma; WL.NPHI = 3; WL._rows.cache_clear(); k, v, fix, wr, hr, kl, seed = job; K = dict(KN, w=wr, h=hr); K.update(dict(a_h=(42, 62), rho_h=(14, 45), depth=(120, 235), a_v=(15, 30), turn_h=(1.3, 2.1), lead=(4, 30)) if wr[0] >= 350 else {}); K = {a: b for a, b in K.items() if a not in fix}; nm = list(K); lo, hi = np.array([K[a][0] for a in nm], float), np.array([K[a][1] for a in nm], float); hist = []
    def f(u):
        p = dict(WL.BASE, pow=4., ridge=0., wrap=190., a_d=45., blend_v=0., **fix); p.update({a: float(l+(h-l)*c) for a, l, h, c in zip(nm, lo, hi, np.clip(u, 0, 1))})
        try: I, info, _ = WL.inner(p)
        except Exception: return 60.
        o = feats(I)
        if not all(np.isfinite(list(o.values()))): return 55.
        y = predict(o); c = cost(y, v, kl)+(max(0, 8-o["lead"])/3)**2+(max(0., float(np.abs(info[:, 3]).max())-2)/3)**2+.4*(np.clip(p["w"]-450, 0, None)/40)**2+.6*(np.clip(p["h"]-170, 0, None)/30)**2; hist.append((c, p, o, y)); return c
    es = cma.CMAEvolutionStrategy([.5]*len(nm), .25, dict(popsize=14, maxfevals=520, bounds=[0, 1], seed=seed, verbose=-9)); es.optimize(f)
    if not hist: return k, None
    c, p, o, y = min(hist, key=lambda h: h[0]); return k, dict(cost=round(c, 2), v=v, params=p, shape={a: round(float(b), 1) for a, b in o.items()}, guess={a: round(b, 2) for a, b in y.items()})
OPEN, PIN = dict(waist=12.7, pre=0.), dict(waist=8.5, pre=0.)
JOBS_450 = [("T11_360_open", 50, OPEN, (355, 365), (200, 212), 1., 21), ("T12_400_open", 50, OPEN, (395, 405), (180, 195), 1., 22), ("T13_400_pinch", 50, PIN, (395, 405), (180, 195), 1., 23), ("T14_450_pinch", 50, PIN, (440, 450), (185, 200), 1., 24), ("T15_380_sixty", 60, OPEN, (375, 385), (165, 178), 1., 25), ("T16_450_open", 50, OPEN, (440, 450), (200, 212), 1., 26)]
JOBS_WIDE = [("T01_mid_open", 50, OPEN, (290, 470), (170, 192), 1., 11), ("T02_mid_pinch", 50, PIN, (290, 470), (170, 192), 1., 12), ("T03_low_open", 60, OPEN, (270, 470), (150, 175), 1., 13), ("T04_low_pinch", 60, PIN, (270, 470), (150, 175), 1., 14), ("T05_tall_open", 50, OPEN, (300, 470), (195, 215), 1., 15), ("T06_tall_pinch", 50, PIN, (300, 470), (195, 215), 1., 16), ("T07_load_first", 50, dict(waist=9.5, pre=32.), (290, 470), (178, 198), 2., 17), ("T09_small", 60, OPEN, (230, 300), (140, 160), 1., 9)]      # owner 11:19: up to 450 mm wide, soft
JOBS = [("T01_mid_open", 50, OPEN, (270, 330), (170, 192), 1., 1), ("T02_mid_pinch", 50, PIN, (270, 330), (170, 192), 1., 2), ("T03_low_open", 60, OPEN, (250, 310), (150, 175), 1., 3), ("T04_low_pinch", 60, PIN, (250, 310), (150, 175), 1., 4), ("T05_tall_open", 50, OPEN, (290, 340), (195, 215), 1., 5), ("T06_tall_pinch", 50, PIN, (290, 340), (195, 215), 1., 6), ("T07_load_first", 50, dict(waist=9.5), (270, 330), (175, 195), 3., 7), ("T09_small", 60, OPEN, (225, 265), (140, 160), 1., 9)]
if __name__ == "__main__":
    t = JOBS_450
    with ProcessPoolExecutor(6) as ex: D = dict(ex.map(tune, t))
    (R/"data/shape_study/ten_450.json").write_text(json.dumps(D, indent=1))
    print('no buildable horn:', [k for k, d in D.items() if not d]); D = {k: d for k, d in D.items() if d}; (R/"data/shape_study/ten_450.json").write_text(json.dumps(D, indent=1))
    for k, d in D.items(): s, g, p = d["shape"], d["guess"], d["params"]; print(k, d["cost"], f"| {p['w']:.0f}x{p['h']:.0f} working {s['side_mouth']:.0f}x{s['top_mouth']:.0f} depth {s['top_lip']:.0f} lead {s['lead']:.0f} corner {s['corner_lead']:.0f} | side body {s['side_body']:.0f} top body {s['top_body']:.0f} waist {p['waist']:.1f} | guess H {g['H_body']:.0f} dip {g['H_mid_dip']:.0f} top {g['H_top_drop']:.0f} wob {g['H_wobble']:.1f} V {g['V_body']:.0f} top {g['V_top_drop']:.0f} wob {g['V_wobble']:.1f} V2k {g['V_2k']:.0f} load {g['load_900']:.2f}/{g['load_1200']:.2f}")
