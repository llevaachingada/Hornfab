"""Is the woofer in the open? Geometry only, no solver. Owner's rule of 2026-12-31: the woofer is never tucked under the horn's lip.
    python free_view.py BODY_DIR [MOVE.npy]        (needs numpy, scipy)
BODY_DIR = a body of the one-surface builder (faces.npz with X, T, g and body.json), for instance
docs/evidence/one_surface_tuning_2026-12-29/bodies/tuck on branch claude/nifty-bell-hrfrn9 at da9b8754. MOVE.npy = its tuned move (x.npy there).
Prints how much of the cone the skin hides when seen from straight ahead (the rule wants 0), and the free view upward from the cone's top edge (45 degrees or more is a proposal)."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
SKIN = ("horn", "guide", "front", "edge")


def moved(X, T, g, x, gap=36.0, sig=42.0):
    """the smooth bumps of tune_surface.py (class Body), so a stored move can be put on its mesh"""
    on = lambda *n: np.unique(T[np.isin(g, n)]); q = X * 1e3; fixed = X[on("throat", "cone", "ring", "port", "shell", "back")]
    free = lambda P: (lambda t: t * t * (3 - 2 * t))(np.clip(cKDTree(fixed).query(P)[0] * 1e3 / 30, 0, 1))
    k = on(*SKIN); P = q[k]; P = P[(free(X[k]) > .3) & (P[:, 2] > -130)]; pick = [int(np.argmin(np.hypot(P[:, 0], P[:, 1] + 145)))]; d = np.linalg.norm(P - P[pick[0]], axis=1)
    while d.max() > gap: j = int(d.argmax()); pick.append(j); d = np.minimum(d, np.linalg.norm(P - P[j], axis=1))
    c = P[pick]; assert len(x) == 3 * len(c), "this move belongs to another mesh"
    K = sum(np.exp(-(np.linalg.norm(q * m - c[:, None], axis=2) / sig) ** 2) for m in ([1, 1, 1], [-1, 1, 1])); K = np.minimum(K, 1.) * free(X); s = np.clip(q[:, 0] / 40, 0, 1)
    return X + np.stack([(x[a::3] @ K) * (s if a == 0 else 1.) for a in range(3)], 1) / 1e3


def view(X, T, g, S):
    """share of the cone hidden (%), how far the lip reaches below the cone's top edge (mm, negative = clear of it), free view upward from that edge (deg)"""
    q = X * 1e3; of = lambda *n: q[np.unique(T[np.isin(g, n)])]; face = of("ring", "cone")[:, 2].max(); cone = of("cone"); r = np.hypot(cone[:, 0], cone[:, 1] + S).max(); top = r - S
    A = q[T[np.isin(g, SKIN)]]; A = A[A[:, :, 2].max(1) > face + 3][:, :, :2]; u, v = np.meshgrid(np.linspace(0, r, 90), np.linspace(-r, r, 180) - S); P = np.c_[u.ravel(), v.ravel()]; P = P[np.hypot(P[:, 0], P[:, 1] + S) <= r]; hid = np.zeros(len(P), bool)
    for t in A:
        k = np.flatnonzero(np.all((P >= t.min(0)) & (P <= t.max(0)), 1) & ~hid); M = np.array([t[1] - t[0], t[2] - t[0]]).T
        if len(k) and abs(np.linalg.det(M)) > 1e-9: w = np.linalg.solve(M, (P[k] - t[0]).T); hid[k[(w > -1e-9).all(0) & (w.sum(0) < 1 + 1e-9)]] = True
    m = of("horn", "guide", "front"); m = m[(m[:, 0] < 25) & (m[:, 2] > face + 8) & (m[:, 1] > -S) & (m[:, 1] < top + 90)]
    if not len(m): return 100 * hid.mean(), float("nan"), 90.
    return 100 * hid.mean(), top - m[:, 1].min(), float(np.degrees(np.arctan2(m[:, 1] - top, m[:, 2] - face)).min())


if __name__ == "__main__":
    d = Path(sys.argv[1]); z = np.load(d / "faces.npz"); X, T, g = z["X"], z["T"], z["g"].astype(str); S = json.loads((d / "body.json").read_text(encoding="utf-8"))["p"]["S"]
    h, o, a = view(moved(X, T, g, np.load(sys.argv[2])) if len(sys.argv) > 2 else X, T, g, S)
    print(f"{d.name}{' + move' if len(sys.argv) > 2 else ''}: cone hidden {h:.1f} %, lip {abs(o):.0f} mm {'over the cone' if o > 0 else 'clear of the cone'}, free view upward {'none' if a <= 0 else f'{a:.0f} degrees'} | {'IN THE OPEN' if h == 0 and a >= 45 else 'open but close' if h == 0 else 'TUCKED: not allowed'}")
