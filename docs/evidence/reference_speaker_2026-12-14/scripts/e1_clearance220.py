"""Explicit X04 half-span arrays (N, E1_D80, F_dav-5) placed at throat y 314 mm, foremost point +80 mm, on 10in_28L. Dense interpolation of the shell arrays; CPU geometry only."""
import numpy as np, hashlib; from pathlib import Path
G = Path(__file__).resolve().parents[1]/"geometry_e1_1in"
def dense(a, n=4): 
    for ax in (0, 1):
        s = a.shape[ax]; t = np.linspace(0, s-1, (s-1)*n+1); i = np.minimum(t.astype(int), s-2); w = (t-i).reshape([-1 if k == ax else 1 for k in range(3)]); a = np.take(a, i, ax)*(1-w)+np.take(a, i+1, ax)*w
    return a.reshape(-1, 3)
for n in ("N", "E1_D80", "F_dav-5"):
    f = G/f"40a6_{n}.npz"; z = np.load(f); P = np.vstack([dense(z["inner"]), dense(z["outer"])]); P = np.vstack([P, P*[-1, 1, 1]]); Q = P+[0, 314., 80.-P[:, 2].max()]; r = np.hypot(Q[:, 0], Q[:, 1]-94.); d = np.maximum(np.c_[abs(Q[:, 0])-150, abs(Q[:, 1])-235, np.maximum(Q[:, 2], -320-Q[:, 2])], 0)
    low = Q[(Q[:, 1] < 235)]; print(n, "lower edge y %.1f (%.1f below top)" % (Q[:, 1].min(), 235-Q[:, 1].min()), "| box gap %.1f" % np.sqrt((d**2).sum(1)).min(), "| frame/cone ahead of baffle", [round(float(Q[r <= q, 2].min()), 1) if (r <= q).any() else None for q in (130.5, 117.1)], "| rearmost point over the baffle %.1f" % low[:, 2].min(), "| sha", hashlib.sha256(f.read_bytes()).hexdigest()[:16])
