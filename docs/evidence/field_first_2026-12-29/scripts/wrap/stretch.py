"""stretch.py FROM TO E ZC: longer throat. Every slice keeps its shape, the first ZC mm are pulled apart by E mm in total, most at the driver, nothing at ZC."""
import sys; from hstep import *
P = np.load(W / f'{sys.argv[1]}_wall.npy'); E, zc = float(sys.argv[3]), float(sys.argv[4]); z = P[..., 2]; u = np.clip(z / zc, 0, 1); Q = P.copy(); Q[..., 2] = z + E * (1 - (1 - u) ** 3)
g = lambda X, a: np.interp(a, X[:, 2][:X[:, 2].argmax()], np.hypot(X[:, 0], X[:, 1])[:X[:, 2].argmax()]); D = (10, 20, 30, 40, 60, 80, 100, 130)
for n, X in (('before', P), ('after', Q)): print(n, 'side half width', [round(float(g(X[30], a)), 1) for a in D], 'top half height', [round(float(g(X[60], a)), 1) for a in D])
np.save(W / f'{sys.argv[2]}_wall.npy', Q); c = check(Q); print(c['edge_mm'], c['warnings'] or 'no warning', {k: round(float(v), 1) for k, v in position(Q).items()})
