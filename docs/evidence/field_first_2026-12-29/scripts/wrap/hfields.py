"""Smooth wall movements on a half-span horn (rows -90..90 degrees), and how they move the mesh. Inner wall and outer skin move together, by the project's own skin rule."""
from hmesh import *; from scipy.interpolate import BSpline; from scipy.spatial import cKDTree
from hornlab_search.design.generators import record_handles_lip_family as LIP
M9 = [('c', 0), ('s', 1), ('c', 2), ('s', 3), ('c', 4), ('s', 5), ('c', 6), ('s', 7), ('c', 8)]                                    # 1, sin, cos2, sin3, ... : left-right even, top and bottom free
def around(n, m=9): ph = np.linspace(-np.pi / 2, np.pi / 2, n); return np.array([np.cos(k * ph) if c == 'c' else np.sin(k * ph) for c, k in M9[:m]])
def arc(P): s = np.c_[np.zeros(len(P)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)]; return s / s[:, -1:]
def normals(P):                                                                        # true surface normal, pointing out of the air (positive = horn gets wider)
    m = np.array([-1., 1., 1.]); X = np.concatenate([P[1:2] * m, P, P[-2:-1] * m]); dp = (X[2:] - X[:-2]) / 2; ds = np.gradient(P, axis=1); n = np.cross(ds, dp); n /= np.linalg.norm(n, axis=-1, keepdims=True); j = P.shape[1] // 3; return n * np.sign((n[:, j, :2] * P[:, j, :2]).sum(-1).mean())
def flat(D): D = D.copy(); D[..., 0, :, 0] = 0.; D[..., -1, :, 0] = 0.; return D
def fields(P, st=14, m=9, lo=.02, hi=.97, lip=5, grade=1.35):
    u, n, G = arc(P), normals(P), around(len(P), 9); g = np.linspace(0, 1, st + 4) ** grade * (hi - lo) + lo; D, tag = [], []
    for i in range(st):
        b_ = np.nan_to_num(BSpline.basis_element(g[i:i + 5], extrapolate=False)(u)); b_ /= max(b_.max(), 1e-9)
        for j in range(m): D.append((b_ * G[j][:, None])[..., None] * n); tag.append((i, j))
    tip = P[:, :, 2].argmax(1); z0 = P[:, :1, 2]; dep = P[np.arange(len(P)), tip, 2][:, None] - z0; x = np.where(np.arange(P.shape[1]) >= tip[:, None], 1., np.clip((P[:, :, 2] - z0) / dep, 0, 1)); s, _ = LIP.shift_law(x)
    for j in range(lip): Z = np.zeros(P.shape); Z[..., 2] = s * G[j][:, None]; D.append(Z); tag.append(('lip', j))
    return flat(np.array(D)), tag
def skin(P, t=3.): return GR.grid_outer_points(P, t, half=True, check=False)
class Carry:
    def __init__(s, V, P, t=3., up=6):
        s.P, s.t = P, t; s.a, s.b = np.linspace(0, P.shape[0] - 1, (P.shape[0] - 1) * up + 1), np.linspace(0, P.shape[1] - 1, (P.shape[1] - 1) * up + 1); s.O = skin(P, t); s.dist, s.idx = cKDTree(np.r_[s.f(P), s.f(s.O)] / 1e3).query(V); s.on = s.dist < .0015
    def f(s, X):
        i, j = np.minimum(s.a.astype(int), X.shape[0] - 2), np.minimum(s.b.astype(int), X.shape[1] - 2); u, v = (s.a - i)[:, None, None], (s.b - j)[None, :, None]; g = lambda a, b_: X[np.ix_(a, b_)]
        return ((1 - u) * (1 - v) * g(i, j) + u * (1 - v) * g(i + 1, j) + (1 - u) * v * g(i, j + 1) + u * v * g(i + 1, j + 1)).reshape(-1, 3)
    def __call__(s, D, eps=.05): R_ = np.r_[s.f(D), s.f((skin(s.P + eps * D, s.t) - s.O) / eps)][s.idx] / 1e3; R_[~s.on] = 0.; return R_
