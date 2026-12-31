"""Dense check of a horn: the 22 frequencies BETWEEN the search points plus the top four again on a finer mesh (8 elements per wavelength). No maps.
   dense4.py NAME PART   (PART a: below 6 kHz, b: 6 to 9 kHz, c: above)"""
import sys, time; from sweep4 import *
_a = np.radians(DEG); PHI = (10, 20, 30, 40, 50, 60, 70, 80); PTS_D = np.r_[PTS, np.concatenate([10. * np.c_[np.sin(_a) * np.cos(np.radians(g)), np.sin(_a) * np.sin(np.radians(g)), np.cos(_a)] for g in PHI])]      # columns 0 H, 37 V, 74 45 deg, 111 35 deg, then every 10 deg around the axis
MID = [float(np.sqrt(x * y)) for x, y in zip(FREQ[:-1], FREQ[1:])]; ALL = sorted(MID + FREQ[-4:]); PART = dict(a=(0, 6000., 9000., 6.), b=(6000., 9100., 12699.21, 6.), c=(9100., 2e4, 12699.21, 8.))
if __name__ == "__main__":
    name, part = sys.argv[1:3]; lo, hi, fm, epw = PART[part]; h = Horn(); P = np.load(SW / f'{name}_wall.npy') if (SW / f'{name}_wall.npy').exists() else h.host; mode = open(SW / f'{name}_mode.txt').read().strip() if (SW / f'{name}_mode.txt').exists() else 'normal'; t = time.time()
    L = load_mesh(mesh_points(h, P, fm, f'{name}_dense_{part}', mode, epw), native_symmetry_plane='yz+xz'); q = Fast(np.asarray(L.grid.vertices).T.copy(), np.asarray(L.grid.elements).T.copy(), L.physical_tags); F, Pp, Z = [], [], []
    for f in [x for x in ALL if lo < x <= hi]:
        q.factor(f); a = q.at(PTS_D); A = q.A[q.drv].sum(); F.append(f); Pp.append(a); Z.append((q.A[q.drv][:, None] / 3 * q.p[q.dof[q.drv]]).sum() * -2j * np.pi * f / (RHO * C) / A); print(f'{name} {part} {f:.0f} Hz {q.sec:.1f} s', flush=True)
    np.savez(SW / f'{name}_dense_{part}.npz', f=F, p=Pp, z=Z); print(f'{name} dense {part}: {q.nt} triangles, {time.time() - t:.0f} s total', flush=True)
