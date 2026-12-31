"""throats.py: candidates for a longer throat. E mm pulled in over the first ZC mm, power p (higher = more of it right at the driver)."""
from hstep import *
P = np.load(W / 'parent_wall.npy'); D = (5, 10, 15, 20, 30, 40, 50, 60, 80, 100)
def longer(P, E, zc, p=3.): z = P[..., 2]; u = np.clip(z / zc, 0, 1); Q = P.copy(); Q[..., 2] = z + E * (1 - (1 - u) ** p); return Q
def area(X, z): s = section(X, z); s = s[~np.isnan(s).any(1)]; return float(np.sum((s[1:, 0] + s[:-1, 0]) * np.diff(s[:, 1])))
if __name__ == "__main__":
    for n, E, zc, p in (('parent', 0, 50, 3), ('long40', 40, 120, 3), ('e15', 15, 30, 3), ('e25', 25, 40, 3), ('e25w', 25, 60, 3), ('e35', 35, 60, 3)):
        Q = longer(P, E, zc, p) if E else P; np.save(W / f'{n}_wall.npy', Q); g = lambda r, a: np.interp(a, Q[r, :60, 2], np.hypot(Q[r, :60, 0], Q[r, :60, 1])); print(f'{n:7s} side', [round(float(g(30, a)), 1) for a in D], 'top', [round(float(g(60, a)), 1) for a in D[:7]], 'area growth', [round(area(Q, a) / 506.7, 1) for a in (10, 20, 30, 40, 60)])
