"""Free wall: any number of smooth fields, each a 3D movement of the inner grid (mm per unit). New wall = old wall + sum x_i D_i. The skin follows by the project's own rule."""
from walls import *; from model3 import score, widths, SW, DEG; from hornlab_search.design.generators import record_handles_lip_family as LIP, grid as GR; from tools.horn_sections import check, as_half, section, DEPTHS
def width45(p, c=74):                                      # -6 dB width on the 45 degree line, columns 74..110, against the axis (c=111: the 35 degree line)
    s_ = 20 * np.log10(np.abs(p[:, c:c + 37] / p[:, c:c + 1]) + 1e-12); w = []
    for row in s_: i = np.flatnonzero(row < -6); w.append(180. if not len(i) else 2 * (DEG[i[0] - 1] + 2.5 * (row[i[0] - 1] + 6) / (row[i[0] - 1] - row[i[0]])))
    return np.array(w)
def bulges(P): c = check(P); e = c['edge_mm']; return np.nan_to_num(np.r_[c['bulge_pct']['top'], c['bulge_pct']['side'], e['corner'] - e['top'], e['side'] - e['top']])   # as handle_search.py
def skin(P, t, mode): return lame_shell.offset_quarter_surface(P, t)[0] if mode == 'normal' else GR.grid_outer_points(P, t)
def plane(D): D = D.copy(); D[:, 0, :, 1] = 0.; D[:, -1, :, 0] = 0.; return D
def bump(u, st, m, lo, hi, grade=1.35):                    # smooth stations along the wall x (1, cos 2phi, ...)
    g = np.linspace(0, 1, st + 4) ** grade * (hi - lo) + lo; phi = np.linspace(0, np.pi / 2, len(u)); F = []
    for i in range(st):
        b = np.nan_to_num(BSpline.basis_element(g[i:i + 5], extrapolate=False)(u)); b = b / max(b.max(), 1e-9)
        for j in range(m): F.append(b * np.cos(2 * j * phi)[:, None])
    return np.array(F)
def wall_fields(P, st=12, m=5, lo=.02, hi=.97, lip=3):
    F = bump(arc(P), st, m, lo, hi); n = unit_normal(P); D = F[..., None] * n; tag = [(i, j) for i in range(st) for j in range(m)]; phi = np.linspace(0, np.pi / 2, len(P))
    if lip:
        tip = P[:, :, 2].argmax(1); z0 = P[:, :1, 2]; dep = P[np.arange(len(P)), tip, 2][:, None] - z0; x = np.where(np.arange(P.shape[1]) >= tip[:, None], 1., np.clip((P[:, :, 2] - z0) / dep, 0, 1)); s, _ = LIP.shift_law(x); Z = np.zeros((lip,) + P.shape)
        for j in range(lip): Z[j, :, :, 2] = s * np.cos(2 * j * phi)[:, None]
        D = np.concatenate([D, Z]); tag += [('lip', j) for j in range(lip)]
    return plane(D), tag
class Carry3:                                              # inner-grid movement -> mesh vertex movement (metres)
    def __init__(s, V, P, t, mode, up=6):
        s.P, s.t, s.mode = P, t, mode; s.a, s.b = np.linspace(0, P.shape[0] - 1, (P.shape[0] - 1) * up + 1), np.linspace(0, P.shape[1] - 1, (P.shape[1] - 1) * up + 1); s.O = skin(P, t, mode); I, O = s.f(P), s.f(s.O); s.dist, s.idx = cKDTree(np.r_[I, O] / 1e3).query(V); s.on = s.dist < .0015
        n = P.shape[0] * P.shape[1]; s.nI = len(I)
    def f(s, X):                                           # bilinear refinement of a (49, 97, 3) grid
        i, j = np.minimum(s.a.astype(int), X.shape[0] - 2), np.minimum(s.b.astype(int), X.shape[1] - 2); u, v = (s.a - i)[:, None, None], (s.b - j)[None, :, None]; g = lambda a, b_: X[np.ix_(a, b_)]
        return ((1 - u) * (1 - v) * g(i, j) + u * (1 - v) * g(i + 1, j) + (1 - u) * v * g(i, j + 1) + u * v * g(i + 1, j + 1)).reshape(-1, 3)
    def __call__(s, D, eps=.05): Do = (skin(s.P + eps * D, s.t, s.mode) - s.O) / eps; R_ = np.r_[s.f(D), s.f(Do)][s.idx] / 1e3; R_[~s.on] = 0.; return R_
class Free:
    def __init__(s, name, h=None):
        s.h = h or Horn(); s.name = name; Z = [np.load(SW / f'{name}_{t}.npz') for t in ('lo', 'hi')]; s.Z = Z; s.P = Z[0]['wall']; s.mode = open(SW / f'{name}_mode.txt').read().strip() if (SW / f'{name}_mode.txt').exists() else 'normal'; s.f = np.concatenate([z['f'] for z in Z]); s.p = np.concatenate([z['p'] for z in Z]); s.z = np.concatenate([z['z'] for z in Z]); s.car = [Carry3(z['V'], s.P, s.h.t, s.mode) for z in Z]
    def fields(s, D):
        s.D = D; J, K = [], []
        for z, c in zip(s.Z, s.car): W = np.array([c(d) for d in D]).reshape(len(D), -1); S = z['S']; J.append(np.stack([W @ S[i].reshape(-1, S.shape[-1]) for i in range(len(S))]).transpose(0, 2, 1)); K.append(np.stack([W @ q.ravel() for q in z['Sz']]))
        s.J, s.K = np.concatenate(J), np.concatenate(K); return s
    def at(s, x): dp, dz = s.J @ x, s.K @ x; r = dp / s.p; return s.p * np.exp(np.clip(r.real, -3, 3) + 1j * r.imag), s.z + dz
    def wall(s, x): return s.P + np.tensordot(x, s.D, 1)
    def score(s, x=None): p, z = (s.p, s.z) if x is None else s.at(x); return score(s.f, p[:, :74], z)
if __name__ == "__main__":
    import time; from model3 import Model; t = time.time(); m = Free('base2'); A = archive_fields(m.h); m.fields(plane(A[..., None] * unit_normal(m.P))); o = Model('base2').fields(A); x = np.random.default_rng(0).uniform(-2, 2, 12); print('same as the earlier model:', np.abs(m.J - o.J).max() / np.abs(o.J).max(), m.score(x)[0], o.score(x)[0], f'{time.time() - t:.0f} s')
