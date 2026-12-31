"""Full-band solve of a half-span horn with the returned waves for 13 directions around the axis.   hsweep2.py NAME PART   (a, b: 6.3 kHz mesh, c: 9 kHz mesh, d: 12.7 kHz mesh)
Columns: H 0..90 | V up 0..90 | V down 0..90 (2.5 deg steps, 37 each) | then +-15, 30, 45, 60, 75 degrees around the axis, 0..60 in 2.5 deg steps (25 each)."""
import sys, time; from hmesh import *; from hfast import *; from hmap3 import fieldmap; from hfields import fields, Carry; from hback import back as fastback
FREQ = [826.37, 900.0, 1065.04, 1200.0, 1370.0, 1550.0, 1763.0, 2000.0, 2269.0, 2573.0, 2919.0, 3311.0, 3756.0, 4260.0, 4832.0, 5500.0, 6218.0, 7000.0, 8000.0, 8979.7, 10079.37, 11313.71, 12699.21]
PART = dict(a=(FREQ[:8], 6300.), b=(FREQ[8:16], 6300.), c=(FREQ[16:20], 9000.), d=(FREQ[20:], 12699.21)); DEG = np.arange(0, 90.1, 2.5); PHI = (0, 90, -90, 15, 30, 45, 60, 75, -15, -30, -45, -60, -75); NA = [37] * 3 + [25] * 10; COL = np.r_[0, np.cumsum(NA)]
ANG = np.arange(-90, 90.1, 2.5); _a = np.radians(ANG); BAL = np.load('/home/user/Hornfab/tests/fixtures/runs_minimal/system_runs/campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__spacing220_p80/case/fields.npz')['balloon_dirs']; OBSH = 10. * np.r_[np.c_[np.sin(_a), 0 * _a, np.cos(_a)], np.c_[0 * _a, np.sin(_a), np.cos(_a)], BAL]      # the project's own listening set, for the speaker score
from scipy.spatial import cKDTree
UX = np.flatnonzero(OBSH[:, 0] >= -1e-8); UI = cKDTree(OBSH[UX]).query(np.c_[np.abs(OBSH[:, 0]), OBSH[:, 1:]])[1]
def pts():
    o = []
    for g, n in zip(PHI, NA): a, c = np.radians(DEG[:n]), np.radians(g); o.append(10. * np.c_[np.sin(a) * np.cos(c), np.sin(a) * np.sin(c), np.cos(a)])
    return np.concatenate(o)
SW = W / 'sweeps'; SW.mkdir(exist_ok=True)
def run(name, part, back=True):
    H = np.load(W / f'{name}_wall.npy'); fr, fm = PART[part]; t = time.time(); V, T, g = mesh(H, f'{name}_{part}', fm); q = Fast(V, T, g); P = pts(); out = dict(f=[], p=[], z=[], rec=[], J=[], K=[], obs=[], Jo=[], fo=[])
    if back: c = Carry(V, H); D, tag = fields(H); DN = np.array([np.einsum('tic,tc->ti', c(d)[T], q.n) for d in D])
    for f in fr:
        t1 = time.time(); q.factor(f); a = q.at(P); out['obs'].append((q.at(OBSH) if f > 4000 else np.zeros(len(OBSH), complex)).astype(np.complex64)); A = q.A[q.drv].sum(); fac = -2j * np.pi * f / (RHO * C) / A; z = (q.A[q.drv][:, None] / 3 * q.p[q.dof[q.drv]]).sum() * fac; out['f'].append(f); out['p'].append(a); out['z'].append(z)
        if back: fastback(q, P); out['rec'].append(np.abs(q.recip() - a).max() / np.abs(a).max()); j, k_ = fieldmap(q, DN, [q.q, q.p[:, None]]); out['J'].append(j.astype(np.complex64)); out['K'].append(k_[0] / RHO * fac)
        if back and 4000 < f < 8100: fastback(q, OBSH[UX]); out['Jo'].append(fieldmap(q, DN, [q.q])[0][UI].astype(np.complex64)); out['fo'].append(f)      # 4 to 8 kHz: the part of the speaker score that comes from the horn alone
        print(f'{name} {part} {f:.0f} Hz {time.time() - t1:.1f} s  z {z:.3f}' + (f'  reciprocity {out["rec"][-1]:.1e}' if back else ''), flush=True)
    np.savez(SW / f'{name}_{part}.npz', V=V, T=T, wall=H, **{k: np.array(v) for k, v in out.items()}); print(f'{name} {part}: {len(T)} triangles, {time.time() - t:.0f} s total', flush=True)
if __name__ == "__main__": run(sys.argv[1], sys.argv[2], len(sys.argv) < 4)
