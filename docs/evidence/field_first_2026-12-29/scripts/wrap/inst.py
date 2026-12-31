"""Complete speaker (horn + 10-inch woofer + box) as one half model: joined by the project's own builder, solved with my half solver, stored in the project's own case format.
   inst.py fixture | inst.py build NAME | inst.py solve NAME PART (0..3)"""
import sys, os, time, json; from hsweep2 import *; from hornlab_search.system import speaker_solve as ss
FIX = Path('/home/user/Hornfab/tests/fixtures/runs_minimal/system_runs'); CAB = FIX / 'two_way_library/cabinets/10in_28L/exterior.msh'; CS = W / 'cases'; CS.mkdir(exist_ok=True); GPU = FIX / 'campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__spacing220_p80/case'
ANG = np.arange(-90, 90.1, 2.5); _a = np.radians(ANG); ARC = np.r_[np.c_[np.sin(_a), 0 * _a, np.cos(_a)], np.c_[0 * _a, np.sin(_a), np.cos(_a)]]; BAL = np.load(GPU / 'fields.npz')['balloon_dirs']; OBS = np.r_[ARC, BAL]; GRID = ss.installed_frequencies()
class Multi(Fast):                                                                     # several sources, each a surface moving along z with unit acceleration
    def factor(s, f, tags=(2, 3)):
        s.k = k = 2 * np.pi * f / C; c = s.c; t = time.time(); s.lu = sl.lu_factor(s.lhs(k), overwrite_a=True, check_finite=False)
        if not hasattr(s, 'srcs'):
            s.srcs = []
            for g in tags: e = np.flatnonzero(s.tags == g); full = np.concatenate([e + j * s.nt for j in range(c.image_count)]); s.srcs.append((api.function_space(c.expanded_grid, "DP", 0, support_elements=full.astype(np.uint32)), np.tile(-RHO * s.n[e, 2] * np.sign(s.n[e, 2].mean()), c.image_count).astype(complex), e))
        B = np.stack([reduce_test_vector(dense_matrix(api.operators.boundary.helmholtz.single_layer(sp_, c.test_p1, c.test_p1, k, **s.kw)) @ g, c) for sp_, g, _ in s.srcs], 1); s.pp = sl.lu_solve(s.lu, B); s.sec = time.time() - t; return s.pp
    def field(s, P):                                                                   # (n sources, n points)
        c = s.c; H = api.operators.potential.helmholtz; X = np.ascontiguousarray(np.asarray(P, float).T); D = H.double_layer(c.full_p1, X, s.k, **s.kw)
        return np.stack([(D * c.wrap_expanded_pressure(s.pp[:, i]) - H.single_layer(sp_, X, s.k, **s.kw) * api.GridFunction(sp_, coefficients=g)).ravel() for i, (sp_, g, _) in enumerate(s.srcs)])
UX = np.flatnonzero(OBS[:, 0] >= -1e-9); _t = cKDTree(OBS[UX]); UI = _t.query(OBS * [np.where(1, 1, 1), 1, 1] if False else np.c_[np.abs(OBS[:, 0]), OBS[:, 1:]])[1]          # listening points with x >= 0, and where each of the 2194 finds its value
def half_of(path): p, t, g = ss.read_mesh(Path(path)); return ss.halve(p, t, g)
def pose_ok(H, S, p, woofer='10', t=3.):                                               # exact clearances at a given projection
    b = BX[woofer]; O = GR.grid_outer_points(H, t, half=True); P = np.vstack([dense(H), dense(O)]); Q = P + [0, b['y'] + S, p - P[:, 2].max()]; d = np.maximum(np.c_[abs(Q[:, 0]) - b['w'] / 2, abs(Q[:, 1]) - b['h'] / 2, np.maximum(Q[:, 2], -b['d'] - Q[:, 2])], 0); rr = np.hypot(Q[:, 0], Q[:, 1] - b['y']); g, c = np.sqrt((d ** 2).sum(1)).min(), Q[rr <= b['r'], 2].min() if (rr <= b['r']).any() else 999.; assert g >= 11.5 and c >= 31.5, f'not legal at {p}: gap {g:.1f}, over cone {c:.1f}'; return g, c
def build(H, name, S=220., p=None, epw=8., woofer='10'):
    cfg = load_config(config(H, name + '_inst', 3., epw)); des = DesignSpace.from_config(cfg).seed; out = CS / name; out.mkdir(parents=True, exist_ok=True); q = ss._pose_points(des, cfg, out, epw, 4000., reference_mesh=None); b = BX[woofer]; p = position(H, S)['p'] if p is None else p; g_ = pose_ok(H, S, p)
    ny = ss.nominal_translation_m(q, b['box'])[1] * 1e3; r = ss.build_installed(des, cfg, b['box'], out, half=True, horn_epw=epw, f_max_hz=4000., cabinet_path=CAB, pose_offset_mm=(0., b['y'] + S - ny, p)); return r
def solve(mesh_path, origin, freqs, tag, half=True):
    P, T, g = ss.read_mesh(Path(mesh_path)) if half else half_of(mesh_path); q = Multi(P, T, g); X = np.asarray(origin) + 10. * OBS; out = []; t = time.time()
    for f in freqs: t1 = time.time(); q.factor(f); out.append(q.field(X)); print(f'{tag} {f:.0f} Hz {time.time() - t1:.1f} s', flush=True)
    print(f'{tag}: {len(T)} triangles, {q.nd} unknowns, {time.time() - t:.0f} s total', flush=True); return np.array(out)
def solve_map(name, freqs, tag):                                                       # both sources, all listening points, and what every wall movement of the horn does to them
    from hmap3 import fieldmap; from hback import back
    c = json.load(open(CS / name / 'case.json')); P, T, g = ss.read_mesh(CS / name / 'mesh.msh'); q = Multi(P, T, g); H = np.load(W / f'{name}_wall.npy'); o = np.asarray(c['frame_origin_m']); X = o + 10. * OBS; Xu = X[UX]; D, _ = fields(H); ca = Carry(q.V - np.asarray(c['horn_translation_m']), H); DN = np.array([np.einsum('tic,tc->ti', ca(d)[T], q.n) for d in D]); out = dict(f=[], p=[], J=[], rec=[])
    for f in freqs:
        t1 = time.time(); q.factor(f); quick = os.environ.get('RECIP') == '1'; p = None if quick else q.field(X); back(q, Xu); J = []
        if quick: p = np.stack([-np.einsum('t,tij,t->j', q.A[e], q.q[q.dof[e]] / 3, g_[:len(e)])[UI] for _, g_, e in q.srcs])      # in-between steps only: sound at the listener read from the returned wave
        for i, (_, g_, e) in enumerate(q.srcs): r = -np.einsum('t,tij,t->j', q.A[e], q.q[q.dof[e]] / 3, g_[:len(e)]); out['rec'].append(np.abs(r[UI] - p[i]).max() / np.abs(p[i]).max()); q.p = q.pp[:, i]; J.append(fieldmap(q, DN, [q.q])[0][UI].astype(np.complex64))
        out['f'].append(f); out['p'].append(p); out['J'].append(np.stack(J)); print(f'{tag} {f:.0f} Hz {time.time() - t1:.1f} s, driver-to-listener against listener-to-driver: horn {out["rec"][-2]:.1e} woofer {out["rec"][-1]:.1e}', flush=True)
    return {k: np.array(v) for k, v in out.items()}
if __name__ == "__main__":
    if sys.argv[1] == 'fixture':
        z = np.load(GPU / 'fields.npz'); c = json.load(open(GPU / 'case.json')); fr = [float(x) for x in sys.argv[2:]]; k = [int(np.abs(z['freqs_hz'] - f).argmin()) for f in fr]; r = solve(GPU / 'mesh.msh', c['frame_origin_m'], z['freqs_hz'][k], 'fixture', half=False)
        for i, j in enumerate(k):
            for s, nm in ((0, 'horn'), (1, 'woofer')):
                a = np.r_[z['pressure'][j, s, 0], z['pressure'][j, s, 1]]; b_ = r[i, s, :146]; b2, a2 = r[i, s, 146:], z['balloon_pressure'][j, s]; on = 36; d = 20 * np.log10(np.abs(b_) / np.abs(a)); w = np.abs(a) > np.abs(a).max() / 10
                print(f"{z['freqs_hz'][j]:.0f} Hz {nm:6s} level difference on axis {d[on]:+.2f} dB, worst within 20 dB of the peak {np.abs(d[w]).max():.2f} dB, phase on axis {np.degrees(np.angle(b_[on] / a[on])):+.1f} deg, whole sphere rms {np.linalg.norm(np.abs(b2) - np.abs(a2)) / np.linalg.norm(a2) * 100:.1f} %")
    if sys.argv[1] == 'build': H_ = np.load(W / f'{sys.argv[2]}_wall.npy'); p_ = float(sys.argv[3]) if len(sys.argv) > 3 else None; r = build(H_, sys.argv[2], p=p_); print('clearances', pose_ok(H_, 220., p_ or position(H_)['p']), 'projection', p_ or position(H_)['p']); print(sys.argv[2], r.mesh_path, r.info.get('triangles'), 'origin', r.frame_origin_m, 'translation', r.record['horn_translation_m'])
    if sys.argv[1] == 'solve': n, k = sys.argv[2], int(sys.argv[3]); c = json.load(open(CS / n / 'case.json')); fr = GRID[k::4]; r = solve_map(n, fr, f'{n} inst{k}'); np.savez(CS / n / f'part{k}.npz', **r); print(f'{n} inst{k} total done')
