"""cmp_cli.py RUN_DIR NAME: the project's own run (pinned Bempp solver, its own mesh) against my sweep of the same wall"""
import sys; from flex import *
from pathlib import Path
d = sorted(Path(sys.argv[1]).glob('designs/*/response.npz'))[0]; R = np.load(d, allow_pickle=True); n = sys.argv[2]
if len(sys.argv) > 3: print({k: getattr(R[k], 'shape', None) for k in R.files})
Z = [np.load(SW / f'{n}_{t}.npz') for t in ('lo', 'hi')]; f, p, z = (np.concatenate([q[k] for q in Z]) for k in 'fpz')
def w6(spl, ang):
    s = spl - spl[np.abs(ang).argmin()]; out = []
    for sg in (1, -1):
        m = ang * sg >= 0; a = np.abs(ang[m]); o = a.argsort(); a, q = a[o], s[m][o]; i = np.argmax(q < -6)
        out.append(np.nan if i == 0 else a[i - 1] + (a[i] - a[i - 1]) * (q[i - 1] + 6) / (q[i - 1] - q[i]))
    out = [x for x in out if x == x]; return 2 * np.mean(out)
H, V = widths(p[:, :74])
for i, x in enumerate(R['freqs_hz']):
    k = np.abs(f - x).argmin(); a, b = w6(R['spl_h_db'][i], R['h_angles_deg']), w6(R['spl_v_db'][i], R['v_angles_deg']); zt = np.asarray(R['z_throat']).ravel()[i]
    print(f'{x:7.0f} Hz | H project {a:5.1f}, mine {H[k]:5.1f} | V project {b:5.1f}, mine {V[k]:5.1f} | throat z project {zt:.3f}, mine {z[k]:.3f}')
