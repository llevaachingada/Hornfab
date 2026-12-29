"""Complete-speaker step: the project's own speaker loss, evaluated on linear maps of both drivers' fields, together with the horn's beam, loading and shape rules.
   sopt.py FROM TO MM [--wspk 1 ...]   needs sweeps/FROM_*.npz (horn alone) and cases/FROM/part*.npz (complete speaker, with maps)"""
import warnings; warnings.filterwarnings('ignore'); import sys; sys.path.insert(0, '/tmp/claude-0/s/914143562866/scratchpad/work/wrap/stubs'); from hstep import *; import inst, mkcase, spk; import final220 as F2; from speaker_loop_score import load as load_case; from hornlab_search.system import speaker_score as SS_
class Speaker:
    def __init__(s, name, horn=None):
        s.name = name; s.m = horn or Horn(name); case, alone = mkcase.write(name); s.c = load_case(str(case), str(alone)); c = s.c; Z = [np.load(inst.CS / name / f'part{k}.npz') for k in range(4)]; f = np.concatenate([z['f'] for z in Z]); i = np.argsort(f); s.f = f[i]; s.p = np.concatenate([z['p'] for z in Z])[i]; s.J = np.concatenate([z['J'] for z in Z])[i]
        A = [np.load(SW / f'{name}_{k}.npz') for k in 'abcd']; fo = np.concatenate([a['fo'] for a in A if len(a['fo'])]); s.Jo = np.concatenate([a['Jo'] for a in A if len(a['fo'])]); s.st = c.ctx['stand']; s.po = np.asarray(s.st['p_obs']); s.io = [int(np.abs(c.sf - q).argmin()) for q in fo]; s.hi = c.sf > c.f[-1]; assert np.allclose(c.H, s.p[:, 0].conj(), rtol=1e-5) and np.allclose(c.W, s.p[:, 1].conj(), rtol=1e-5)
    def fields(s, x):
        r = np.einsum('fsoi,i->fso', s.J, x) / s.p; P = s.p * np.exp(np.clip(r.real, -3, 3) + 1j * r.imag); po = s.po.copy(); ro = np.einsum('foi,i->fo', s.Jo, x) / s.po[s.io]; po[s.io] = s.po[s.io] * np.exp(np.clip(ro.real, -3, 3) + 1j * ro.imag); return P, po
    def put(s, x):                                                                     # load the changed fields into the project's own score object
        c = s.c; P, po = s.fields(x); c.H, c.W = P[:, 0].conj(), P[:, 1].conj(); c.q = {k: ((abs(c.H) ** 2) @ w, (abs(c.W) ** 2) @ w, (c.H * c.W.conj()) @ w) for k, w in c.Q.items()}; c.Hr, c.Wr, c.Hv, c.Wv = c.H[:, c.rear_ids], c.W[:, c.rear_ids], c.H[:, c.vi], c.W[:, c.vi]
        k = SS_.curves_from_total(po, c.ctx['obs_hi'], c.sf); c.hc = {a: getattr(k, b_)[s.hi] - k.on_axis[s.hi][0] for a, b_ in (('on', 'on_axis'), ('lw', 'listening_window'), ('er', 'early_reflections'), ('sp', 'sound_power'))}
    def cost(s, p, fx):                                                                # as solve_g in final220.py: tolerance-mean loss, crossing held, +-20 deg dip held to 6 dB
        c = s.c; dd, dg = F2.DD[F2.N9], F2.DG[F2.N9]; y = np.log2(c.f); h, w = c.filt(p, c.f); r = 20 * np.log10(abs(c.H[:, c.on] * h) / abs(c.W[:, c.on] * w)); k = np.flatnonzero((r[:-1] * r[1:] <= 0) & (c.f[:-1] > 300) & (c.f[:-1] < 3000))
        if not len(k): return 60.
        z = y[k] - r[k] * (y[k + 1] - y[k]) / (r[k + 1] - r[k]); e = max(abs(z - np.log2(fx)).min(), abs(z - np.log2(fx)).max() * .3); return float(c.L(p, dd, dg)[1].mean()) + 60 * max(0, e - .0286) + 2 * max(0, -float(c.dips(p, fx, dd, dg)[0][..., c.sym].min()) - 6)
def settings(name, file='speaker_score.json'): r = json.load(open(inst.CS / name / file)); rows = r['rows']; o = {}; return {int(k): {a: next(q[a] for q in rows if 'error' not in q and q['fx_target'] == int(k) and abs(q['L_mean'] - v['L_mean']) < 1e-9) for a in ('fh', 'fw', 'sh', 'sw', 'pol', 'fref', 'delay', 'gain')} for k, v in r['best'].items()}
WT = {850: .4, 900: .4, 1000: .2}
if __name__ == "__main__":
    s = Speaker(sys.argv[1]); st = settings(sys.argv[1]); import time; t = time.time(); s.put(np.zeros(len(s.m.D))); print({k: round(s.cost(p, float(k)), 4) for k, p in st.items()}, f'{time.time() - t:.2f} s for one full evaluation')
