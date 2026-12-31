"""spk_eq.py NAME...: the December speaker score once more, with one change: the horn channel first gets its own EQ (flat on axis, minimum phase), as any active speaker does.
Everything else is the archive's code and limits (shared EQ +-6 dB, gain +-10 dB, crossing held, dip 6 dB, tolerance average). Not the official number; reported next to it."""
import warnings; warnings.filterwarnings('ignore'); import sys, json; sys.path.insert(0, '/tmp/claude-0/s/914143562866/scratchpad/work/wrap/stubs'); import numpy as np; from concurrent.futures import ProcessPoolExecutor
def flat_eq(f, mag, lo=250., hi=16000.):                                              # minimum-phase filter with gain 1/mag on f; the slope is held outside
    n = 1 << 15; fs = 48000.; g = np.fft.rfftfreq(n, 1 / fs); m = np.interp(np.log(np.clip(g, lo, hi)), np.log(f), -np.log(mag)); c = np.fft.irfft(m, n); w = np.zeros(n); w[0] = w[n // 2] = 1; w[1:n // 2] = 2; H = np.exp(np.fft.rfft(c * w)); return np.interp(f, g, H.real) + 1j * np.interp(f, g, H.imag)
def flatten(c):
    from hornlab_search.system import speaker_score as S
    st = c.ctx['stand']; po = np.asarray(st['p_obs']); k = S.curves_from_total(po, c.ctx['obs_hi'], c.sf); hi = c.sf > c.f[-1]; on = np.abs(c.H[:, c.on]); a = 10 ** ((k.on_axis[hi] - np.interp(np.log(c.f[-1]), np.log(c.sf), k.on_axis)) / 20) * on[-1]; f = np.r_[c.f, c.sf[hi]]; G = flat_eq(f, np.r_[on, a])[:len(c.f)]
    c.H = c.H * G[:, None]; c.q = {q: ((abs(c.H) ** 2) @ w, (abs(c.W) ** 2) @ w, (c.H * c.W.conj()) @ w) for q, w in c.Q.items()}; c.Hr, c.Hv = c.H[:, c.rear_ids], c.H[:, c.vi]; c.hc = {q: getattr(k, b)[hi] - k.on_axis[hi] for q, b in (('on', 'on_axis'), ('lw', 'listening_window'), ('er', 'early_reflections'), ('sp', 'sound_power'))}; return c
def job(a):
    name, fx, sl = a; import final220 as F, spk; from speaker_loop_score import load
    try: d = f'/tmp/claude-0/s/914143562866/scratchpad/work/wrap/cases/{name}'; c = load(d, d + '/horn_alone'); c = c if getattr(c, 'flat', False) else flatten(c); c.flat = True; p = F.solve_g(c, float(fx), sl, 10., 3); return F.row(c, p) | dict(fx_target=fx, slopes="/".join(map(str, sl)))
    except Exception as e: return dict(error=repr(e)[:300], fx_target=fx)
if __name__ == "__main__":
    import spk
    for n in sys.argv[1:]:
        with ProcessPoolExecutor(4) as ex: rows = list(ex.map(job, [(n, fx, sl) for fx in (850, 900, 1000) for sl in spk.SLOPES]))
        d = f'/tmp/claude-0/s/914143562866/scratchpad/work/wrap/cases/{n}'; r = spk.total(rows, spk.pattern(d + '/horn_alone')); o = json.load(open(d + '/speaker_score.json')); json.dump(dict(r, rows=rows), open(d + '/speaker_score_horn_eq.json', 'w'), default=float)
        print(f"{n}: official J {o['J']:.3f} (loss {o['L833']:.2f} / {o['L882']:.2f} / {o['L980']:.2f}) | with the horn channel flat: J {r['J']:.3f} (loss {r['L833']:.2f} / {r['L882']:.2f} / {r['L980']:.2f}) | beam penalty {r['pen']:.2f}", r['errors'], flush=True)
