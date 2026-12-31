"""One full-band solve of a quarter horn with the wall map for every angle. Saves p at 0..90 deg H and V, throat loading, and the map per mesh vertex.
   sweep3.py NAME TIER   (TIER lo: 9 kHz mesh for f < 9.1 kHz, hi: 12.7 kHz mesh above)"""
import sys, time, copy; from walls import *; from fast3 import *; from map3 import maps; from hornlab_bempp_bem.mesh import load_mesh
FREQ = [826.37, 900.0, 1065.04, 1200.0, 1370.0, 1550.0, 1763.0, 2000.0, 2269.0, 2573.0, 2919.0, 3311.0, 3756.0, 4260.0, 4832.0, 5500.0, 6218.0, 7000.0, 8000.0, 8979.7, 10079.37, 11313.71, 12699.21]
DEG = np.arange(0, 90.1, 2.5); _a = np.radians(DEG); _c = np.radians(35.); PTS = np.r_[far_points(DEG), 10. * np.c_[np.sin(_a) / 2 ** .5, np.sin(_a) / 2 ** .5, np.cos(_a)], 10. * np.c_[np.sin(_a) * np.cos(_c), np.sin(_a) * np.sin(_c), np.cos(_a)]]; SW = Path('/tmp/claude-0/s/914143562866/scratchpad/work/sweeps'); SW.mkdir(exist_ok=True)
def mesh_points(h, P, fm, tag, mode='normal', epw=6.):                            # any inner wall, through the project's own mesher
    d = copy.deepcopy(h.sp.seed); r = d.params['grid']['rows']; r['points'] = np.asarray(P).tolist(); r['host_sha256'] = R.host_digest(P); r['outer_offset'] = mode
    return str(b.build_mesh(d, b.MeshSpec(epw=epw, f_max_hz=fm, quadrants="1", max_triangles=200000), h.cfg, OUT / tag, mode='screen').path)
def run(name, tier, epw=6.):
    h = Horn(); P = np.load(SW / f'{name}_wall.npy') if (SW / f'{name}_wall.npy').exists() else h.host; fr = [f for f in FREQ if (f > 9100) == (tier == 'hi')]; fm = 12699.21 if tier == 'hi' else 9000.; t = time.time(); sub = os.environ.get('SUB') or '0'; fr = {'0': fr, '1': fr[::2] if tier == 'lo' else fr[::-2][::-1], '2': fr[1::2]}[sub]      # SUB=1 every other frequency, SUB=2 the ones in between
    mode = open(SW / f'{name}_mode.txt').read().strip() if (SW / f'{name}_mode.txt').exists() else 'normal'; L = load_mesh(mesh_points(h, P, fm, f'{name}_{tier}', mode), native_symmetry_plane='yz+xz'); V, T = np.asarray(L.grid.vertices).T.copy(), np.asarray(L.grid.elements).T.copy(); q = Fast(V, T, L.physical_tags); nv = len(V); out = dict(f=[], p=[], z=[], rec=[], S=[], Sz=[])
    for f in fr:
        q.factor(f); a = q.at(PTS); q.back(PTS); S = maps(q, q.q); Sz = maps(q, q.p[:, None])[:, :, 0] / RHO; A = q.A[q.drv].sum(); fac = -2j * np.pi * f / (RHO * C) / A
        z = (q.A[q.drv][:, None] / 3 * q.p[q.dof[q.drv]]).sum() * fac; out['f'].append(f); out['p'].append(a); out['z'].append(z); out['rec'].append(np.abs(q.recip() - a).max() / np.abs(a).max()); out['S'].append(S.astype(np.complex64)); out['Sz'].append(Sz * fac); print(f'{name} {tier} {f:.0f} Hz {q.sec:.1f} s  z {z:.3f}  reciprocity {out["rec"][-1]:.1e}', flush=True)
    np.savez(SW / f'{name}_{tier}.npz', V=V, T=T, wall=P, **{k: np.array(v) for k, v in out.items()}); print(f'{name} {tier}: {len(T)} triangles, {time.time() - t:.0f} s total', flush=True)
if __name__ == "__main__": run(*sys.argv[1:3])
