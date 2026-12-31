"""probe.py NAME [f,f,...]: quick look without wall maps: loading at three low frequencies, beam at three high ones. PART lo or hi."""
import sys; from hsweep2 import *; from hmodel import beam
def probe(name, fr, fm):
    H = np.load(W / f'{name}_wall.npy'); V, T, g = mesh(H, f'{name}_probe{int(fm)}', fm); q = Fast(V, T, g); P = pts(); f_, p_, z_ = [], [], []
    for f in fr: q.factor(f); A = q.A[q.drv].sum(); f_.append(f); p_.append(q.at(P)); z_.append((q.A[q.drv][:, None] / 3 * q.p[q.dof[q.drv]]).sum() * -2j * np.pi * f / (RHO * C) / A)
    return np.array(f_), np.array(p_), np.array(z_)
if __name__ == "__main__":
    for n in sys.argv[2:]:
        t = time.time(); f, p, z = probe(n, *(([826.37, 1200., 2000.], 6300.) if sys.argv[1] == 'lo' else ([8000., 12699.21], 12699.21))); H, V, h = beam(p); print(n, '|', '  '.join(f'{a:.0f} Hz: H {b:.0f} V {c:.0f} R {d.real:.2f} X {-d.imag:.2f}' for a, b, c, d in zip(f, H, V, z)), f'| {time.time() - t:.0f} s', flush=True)
