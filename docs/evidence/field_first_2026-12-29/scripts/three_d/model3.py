"""Turn one full-band solve + wall maps into the project's own score for ANY small wall change, with no further solve."""
import types; from walls import *; import numpy as np; from hornlab_search.search.home_fitness import home_w1_fitness
SW = Path('/tmp/claude-0/s/914143562866/scratchpad/work/sweeps'); DEG = np.arange(0, 90.1, 2.5); NA = len(DEG); FULL = np.r_[-DEG[:0:-1], DEG]
def cuts(p):                                               # (nf, 74) complex -> dB re axis at -90..90
    h, v = p[:, :NA], p[:, NA:]; f = lambda a: 20 * np.log10(np.abs(np.c_[a[:, :0:-1], a]) / np.abs(a[:, :1]) + 1e-12); return f(h), f(v)
def score(f, p, z, size=0.):
    H, V = cuts(p); r = types.SimpleNamespace(freqs_hz=f, h_angles_deg=FULL, v_angles_deg=FULL, spl_h_db=H, spl_v_db=V, z_throat=z); return home_w1_fitness(r, size, fitness_id="home_w1_12k7_v1")
def widths(p):                                             # -6 dB full width per frequency, first crossing from the axis
    out = []
    for a in (p[:, :NA], p[:, NA:]):
        s = 20 * np.log10(np.abs(a / a[:, :1]) + 1e-12); w = []
        for row in s:
            i = np.flatnonzero(row < -6)
            w.append(180. if not len(i) else 2 * (DEG[i[0] - 1] + 2.5 * (row[i[0] - 1] + 6) / (row[i[0] - 1] - row[i[0]])))
        out.append(w)
    return np.array(out)
class Model:
    def __init__(s, name, h=None):
        s.h = h or Horn(); s.name = name; Z = [np.load(SW / f'{name}_{t}.npz') for t in ('lo', 'hi') if (SW / f'{name}_{t}.npz').exists()]; s.Z = Z; s.P = Z[0]['wall']; s.f = np.concatenate([z['f'] for z in Z]); s.p = np.concatenate([z['p'] for z in Z]); s.z = np.concatenate([z['z'] for z in Z]); s.rec = np.concatenate([z['rec'] for z in Z]); s.car = [Carry(z['V'], s.P, s.h.t) for z in Z]
    def fields(s, F):                                      # F (n,49,97) mm per unit -> d p (nf, 74, n), d z (nf, n) per unit
        J, K = [], []
        for z, c in zip(s.Z, s.car):
            D = np.array([c(d) for d in F]); J.append(np.einsum('fvca,nvc->fan', z['S'], D, optimize=True)); K.append(np.einsum('fvc,nvc->fn', z['Sz'], D, optimize=True))
        s.J, s.K = np.concatenate(J), np.concatenate(K); return s
    def at(s, x, log=True):                                # log: extrapolate level and phase instead of re/im (better for larger moves)
        dp, dz = s.J @ x, s.K @ x; return (s.p * np.exp(np.clip((dp / s.p).real, -3, 3) + 1j * (dp / s.p).imag) if log else s.p + dp), s.z + dz
    def score(s, x=None, log=True): p, z = (s.p, s.z) if x is None else s.at(x, log); return score(s.f, p, z)
