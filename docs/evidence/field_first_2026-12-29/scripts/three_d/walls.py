"""Handles as wall movement on any mesh. Inner wall AND outer shell move, as in the project (shell = inner wall + thickness along the normal)."""
from mesh3 import *; from scipy.spatial import cKDTree; from scipy.ndimage import zoom
from scipy.interpolate import BSpline, RectBivariateSpline
from hornlab_search.design.generators import record_handles_family as R, lame_shell
def arc(P): s = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)], axis=1); return s / s[:, -1:]
def unit_normal(P): return lame_shell.offset_quarter_surface(P, 1.)[0] - P
def push(P, d):                                            # move the inner wall by d mm (49 x 97) along the outward normal
    out = P + unit_normal(P) * d[..., None]; out[0, :, 1] = 0.; out[-1, :, 0] = 0.; return out
def shell(P, t): return lame_shell.offset_quarter_surface(P, t)[0]
def archive_fields(h, P=None):                             # the project's 12 handles, mm of outward movement per mm of handle
    P = h.host if P is None else P; return np.array([R.displacement(P, {**{k: 0. for k in h.knobs}, kn: 1.}, h.knots) for kn in h.knobs])
def dense_fields(P, stations, m=5, lo=.03, hi=.97):        # smooth spline stations x (1, cos 2phi, cos 4phi, ...)
    u = arc(P); g = np.linspace(0, 1, stations + 4) ** 1.35 * (hi - lo) + lo; phi = np.linspace(0, np.pi / 2, len(P)); F = []
    for i in range(stations):
        b = np.nan_to_num(BSpline.basis_element(g[i:i + 5], extrapolate=False)(u)); b = b / max(b.max(), 1e-9)
        for j in range(m): F.append(b * np.cos(2 * j * phi)[:, None])
    return np.array(F)
class Carry:                                               # wall movement -> movement of mesh vertices (metres)
    def __init__(s, V, P, t, up=6):
        s.P, s.t = P, t; f = lambda X: np.stack([RectBivariateSpline(np.arange(X.shape[0]), np.arange(X.shape[1]), X[..., c], kx=1, ky=1)(s.a, s.b) for c in range(X.shape[-1])], -1)
        s.a, s.b = np.linspace(0, P.shape[0] - 1, (P.shape[0] - 1) * up + 1), np.linspace(0, P.shape[1] - 1, (P.shape[1] - 1) * up + 1); s.f = f; s.O = shell(P, t); I, O = f(P).reshape(-1, 3), f(s.O).reshape(-1, 3)
        s.dist, s.idx = cKDTree(np.r_[I, O] / 1e3).query(V); s.on = s.dist < .0012; s.n = unit_normal(P)
    def __call__(s, d, eps=.05):                           # d: (49, 97) mm per unit; first order in the unit
        Pi = push(s.P, eps * d); Di = (Pi - s.P) / eps; Do = (shell(Pi, s.t) - s.O) / eps; D = np.r_[s.f(Di).reshape(-1, 3), s.f(Do).reshape(-1, 3)][s.idx] / 1e3; D[~s.on] = 0.; return D
