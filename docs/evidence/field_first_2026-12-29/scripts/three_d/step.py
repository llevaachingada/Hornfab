"""Option B step on the real score: from ONE solve + its wall map, find the wall move that lowers the score most inside a trust distance.
   step.py FROM TO RADIUS_MM [stations m]   writes sweeps/TO_wall.npy"""
import sys, json; from model3 import *; from scipy.optimize import least_squares
sys.path.insert(0, '/home/user/Hornfab')
def weights(f, lo, hi):
    x = np.log2(f); w = np.zeros(len(f)); on = (f >= lo * .999) & (f <= hi * 1.001); i = np.flatnonzero(on)
    for a, b in zip(i[:-1], i[1:]): w[a] += (x[b] - x[a]) / 2; w[b] += (x[b] - x[a]) / 2
    return w / w.sum()
def rough(F, reg):                                          # second differences of the movement field, so the wall stays smooth
    a = np.diff(F, 2, axis=2)[:, ::4, ::2]; b = np.diff(F, 2, axis=1)[:, ::2, ::4]; return reg * np.concatenate([a.reshape(len(F), -1), b.reshape(len(F), -1)], 1).T
def step(m, F, radius, x0=None, reg=.6, wload=1., nfev=60, target=(80., 50.), pull=.15, log=True):
    m.fields(F); wh, wv = weights(m.f, 900., 12699.21), weights(m.f, 1600., 12699.21); band = (m.f >= 900) & (m.f <= 5600); Rg = rough(F, reg); lim = F[:, ::4, ::6].reshape(len(F), -1).T
    def res(x):
        p, z = m.at(x, log); H, V = widths(p); mh, mv = wh @ H, wv @ V; d = lim @ x
        return np.r_[np.sqrt(wh) * (H - mh) / 3, np.sqrt(wv) * (V - mv) / 3, pull * max(0, abs(mh - target[0]) - 4), pull * max(0, abs(mv - target[1]) - 4), wload * np.clip(.5 - z.real[band], 0, None) / .15 / np.sqrt(band.sum()), Rg @ x, 3 * np.clip(np.abs(d) - radius, 0, None)]
    s = least_squares(res, np.zeros(len(F)) if x0 is None else x0, method='trf', max_nfev=nfev, x_scale=1., diff_step=1e-4); return s.x, s.cost
if __name__ == "__main__":
    a, bname, radius = sys.argv[1], sys.argv[2], float(sys.argv[3]); st, mm = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (10, 5); m = Model(a); F = dense_fields(m.P, st, mm); F0, t0 = m.score(); t = time.time() if 'time' in globals() else 0
    x, c = step(m, F, radius); d = np.tensordot(x, F, 1); F1, t1 = m.score(x); P1 = push(m.P, d); np.save(SW / f'{bname}_wall.npy', P1); K = ('w1_h_mean_deg', 'w1_h_rms_deg', 'w1_v_mean_deg', 'w1_v_rms_deg', 'fit_load', 'fit_min_re_z')
    print(f'{a}: solved F {F0:.3f}', {k: round(t0[k], 2) for k in K}); print(f'{bname}: PREDICTED F {F1:.3f}', {k: round(t1[k], 2) for k in K}, f'largest wall move {np.abs(d).max():.2f} mm, {len(F)} handles'); json.dump(dict(pred=F1, terms={k: t1[k] for k in K}, from_=a, x=x.tolist(), stations=st, m=mm, radius=radius), open(SW / f'{bname}_pred.json', 'w'))
