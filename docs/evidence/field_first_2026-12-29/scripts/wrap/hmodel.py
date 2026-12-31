"""Read solved half horns: beam widths in every direction, the home score, and the pattern part of the speaker score."""
import types; from hsweep2 import *; from hornlab_search.search.home_fitness import home_w1_fitness
FULL = np.r_[-DEG[:0:-1], DEG]; MAIN = [slice(COL[i], COL[i + 1]) for i in range(len(PHI))]; ix = {g: i for i, g in enumerate(PHI)}
def half_width(p, g):                                                                  # -6 dB half width of one direction, re the axis
    a = p[:, MAIN[ix[g]]]; s = 20 * np.log10(np.abs(a / a[:, :1]) + 1e-12); w = []
    for row in s: i = np.flatnonzero(row < -6); w.append(DEG[a.shape[1] - 1] if not len(i) else DEG[i[0] - 1] + 2.5 * (row[i[0] - 1] + 6) / (row[i[0] - 1] - row[i[0]]))
    return np.array(w)
def beam(p): h = {g: half_width(p, g) for g in PHI}; return 2 * h[0], h[90] + h[-90], h           # H, V (up + down), all half widths
def home(f, p, z, size=0.):
    db = lambda a, b_: 20 * np.log10(np.abs(np.c_[a[:, :0:-1], b_]) / np.abs(b_[:, :1]) + 1e-12); h, u, d = (p[:, MAIN[ix[g]]] for g in (0, 90, -90)); r = types.SimpleNamespace(freqs_hz=f, h_angles_deg=FULL, v_angles_deg=FULL, spl_h_db=db(h, h), spl_v_db=db(d, u), z_throat=z); return home_w1_fitness(r, size, fitness_id="home_w1_12k7_v1")
def pattern(f, H, V):                                                                  # as speaker_loop.pattern / total: 1.6 kHz to the top, log-frequency mean and rms
    g = np.log(np.geomspace(1600, f[-1], 200)); a, b_ = np.interp(g, np.log(f), H), np.interp(g, np.log(f), V); q = dict(H_mean=a.mean(), H_rms=a.std(), V_mean=b_.mean(), V_rms=b_.std()); q['pen'] = .05 * (max(0, abs(q['H_mean'] - 80) - 3) + max(0, abs(q['V_mean'] - 50) - 3)) + .1 * (max(0, q['H_rms'] - 2) + max(0, q['V_rms'] - 2.5)); return q
def load(name, parts='abcd'):
    Z = [np.load(SW / f'{name}_{t}.npz') for t in parts if (SW / f'{name}_{t}.npz').exists()]; f = np.concatenate([z['f'] for z in Z]); i = np.argsort(f); return f[i], np.concatenate([z['p'] for z in Z])[i], np.concatenate([z['z'] for z in Z])[i], Z
def say(name, f, p, z):
    H, V, h = beam(p); F, t = home(f, p, z); q = pattern(f, H, V); up = f >= 1600; r = lambda x: ' '.join(f'{v:.0f}' for v in x); lb = (f >= 800) & (f <= 5600)
    print(f"{name}: home score {F:.3f} | 1.6 kHz up: H {q['H_mean']:.1f} +-{q['H_rms']:.1f}, V {q['V_mean']:.1f} +-{q['V_rms']:.1f}, speaker pattern penalty {q['pen']:.2f} | Re z at 826 Hz {z.real[0]:.2f}, lowest {z.real[lb].min():.2f}\n   Hz  {r(f)}\n   H   {r(H)}\n   V   {r(V)}\n   up  {r(h[90])}\n   dn  {r(h[-90])}"); print('   wobble of the half width 1.6 kHz up, by direction:', '  '.join(f'{g}: {h[g][up].mean():.0f} +-{h[g][up].std():.1f}' for g in sorted(PHI))); return F, q
if __name__ == "__main__":
    for n in sys.argv[1:]: f, p, z, Z = load(n); say(n, f, p, z); print('   reciprocity, worst per part:', [float(q['rec'].max().round(4)) if len(q['rec']) else None for q in Z])
