"""Smallest forward projection (10 mm steps) with >= 10 mm to the box and >= 30 mm ahead of the moving cone and frame, per variant. Point cloud of the shell, densified."""
from pull_up import *; import pandas as pd
BX = {"10": (300, 470, 320, 94, 130.5, 220), "12": (420, 620, 420, 140, 157.6, 250)}
def dense(a, n=3):
    for ax in (0, 1):
        s = a.shape[ax]; t = np.linspace(0, s-1, (s-1)*n+1); i = np.minimum(t.astype(int), s-2); w = (t-i).reshape([-1 if k == ax else 1 for k in range(3)]); a = np.take(a, i, ax)*(1-w)+np.take(a, i+1, ax)*w
    return a.reshape(-1, 3)
def fit(f, w):
    W, H, D, yc, r, S = BX[w]; z = np.load(f); P = np.vstack([dense(z["inner"]), dense(z["outer"])]); P = P+[0, yc+S, -P[:, 2].max()]; rr = np.hypot(P[:, 0], P[:, 1]-yc)
    for p in range(40, 201, 10):
        Q = P[:, 2]+p; d = np.maximum(np.c_[abs(P[:, 0])-W/2, abs(P[:, 1])-H/2, np.maximum(Q, -D-Q)], 0); g = np.sqrt((d**2).sum(1)).min(); c = Q[rr <= r].min() if (rr <= r).any() else 999
        if g >= 10 and c >= 30: return p, g, c
    return None, g, c
if __name__ == "__main__":
    R = []
    for n in PARENTS:
        for w in BX:
            for t in (0, 50, 100): p, g, c = fit(OUT/f"{n}_w{w}_t{t}.npz", w); R.append(dict(horn=n, woofer=w, t=t, proj=p, gap=g, over_cone=c))
    T = pd.DataFrame(R); T.to_csv(OUT/"fit.csv", index=False); print(T.pivot(index="horn", columns=["woofer", "t"], values="proj").to_string())
