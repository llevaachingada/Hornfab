"""hdense.py NAME PART: fine check without wall maps. Parts e, f: the frequencies halfway between the search points (6.3 and 9 kHz mesh); g: halfway above 9 kHz (12.7 kHz mesh); h: 12.7 kHz again with 7 elements per wavelength.
   hdense.py NAME read"""
import sys; from hmodel import *
MID = [float(np.sqrt(a * b)) for a, b in zip(FREQ[:-1], FREQ[1:])]; DP = dict(e=([f for f in MID if f < 5600], 6300., 6.), f=([f for f in MID if 5600 < f < 8990], 9000., 6.), g=([f for f in MID if f > 8990], 12699.21, 6.), h=([12699.21], 12699.21, 7.))
def run_(name, part):
    H = np.load(W / f'{name}_wall.npy'); fr, fm, epw = DP[part]; t = time.time(); V, T, g = mesh(H, f'{name}_d{part}', fm, epw=epw); q = Fast(V, T, g); P = pts(); f_, p_, z_ = [], [], []
    for f in fr: q.factor(f); A = q.A[q.drv].sum(); f_.append(f); p_.append(q.at(P)); z_.append((q.A[q.drv][:, None] / 3 * q.p[q.dof[q.drv]]).sum() * -2j * np.pi * f / (RHO * C) / A); print(f'{name} dense {part} {f:.0f} Hz', flush=True)
    np.savez(SW / f'{name}_dense_{part}.npz', f=f_, p=p_, z=z_); print(f'{name} dense {part}: {len(T)} triangles, {time.time() - t:.0f} s total', flush=True)
def read(name):
    f0, p0, z0, _ = load(name); D = [np.load(SW / f'{name}_dense_{k}.npz') for k in 'efg' if (SW / f'{name}_dense_{k}.npz').exists()]; f = np.r_[f0, np.concatenate([d['f'] for d in D])]; i = np.argsort(f); p = np.r_[p0, np.concatenate([d['p'] for d in D])][i]; z = np.r_[z0, np.concatenate([d['z'] for d in D])][i]; f = f[i]
    for l, a in (('search points', (f0, p0, z0)), (f'all {len(f)} points', (f, p, z))): F, _ = home(*a); H, V, h = beam(a[1]); q = pattern(a[0], H, V); print(f"{name} {l:16s} home {F:.3f} H {q['H_mean']:.1f} +-{q['H_rms']:.2f} V {q['V_mean']:.1f} +-{q['V_rms']:.2f} pen {q['pen']:.2f} lowest Re z {a[2].real[(a[0] >= 800) & (a[0] <= 5600)].min():.2f} highest {a[2].real.max():.2f}")
    H, V, h = beam(p); print('  widest and narrowest H from 1.6 kHz:', f'{H[f >= 1600].min():.0f} to {H[f >= 1600].max():.0f}', ' V from 2 kHz:', f'{V[f >= 1990].min():.0f} to {V[f >= 1990].max():.0f}')
    if (SW / f'{name}_dense_h.npz').exists(): d = np.load(SW / f'{name}_dense_h.npz'); a, b_, _ = beam(d['p']); print(f'  12.7 kHz, 6 against 7 elements per wavelength: H {H[-1]:.1f} / {a[0]:.1f}  V {V[-1]:.1f} / {b_[0]:.1f}')
if __name__ == "__main__": read(sys.argv[1]) if sys.argv[2] == 'read' else run_(*sys.argv[1:3])
