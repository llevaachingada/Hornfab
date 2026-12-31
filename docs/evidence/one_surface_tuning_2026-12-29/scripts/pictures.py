"""Pictures of the tuned one-surface bodies.
pictures.py cut   OUT.png TITLE=REF_DIR=X.npy [...]       side cuts, before (thin grey) and after (coloured by zone)
pictures.py race  OUT.png TITLE=TUNE_DIR [...]            error of every solved step
pictures.py heat  OUT.png GOAL.npz FX TITLE=REF_DIR=STEP_DIR [...]    where pushing the wall changes the vertical blend
pictures.py views OUT.png TITLE=REF_DIR=X.npy [...]       shaded front view and a view from the side"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"evidence/one_surface_2026-12-27/scripts")); import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; import tune_surface as TS
INK, MUTE = "#1f1f1d", "#6b6a65"; ZONE = dict(horn="#2a78d6", front="#d9480f", guide="#1b8a5a", edge="#6b6a65", shell="#a5a29a", back="#a5a29a", cone="#8a7a55", ring="#8a7a55", throat=INK, port="#a5a29a"); plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "axes.edgecolor": "#c9c6bd", "text.color": INK, "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE})
def seam(X, T, g):
    """the side cut: every mesh edge on the middle plane, with its face name"""
    o = []
    for a, b in ((0, 1), (1, 2), (2, 0)): e = T[:, [a, b]]; m = (abs(X[e][:, :, 0]) < 1e-7).all(1); o += [(k, X[q]*1e3) for k, q in zip(g[m], e[m])]
    return o
def cut(out, items):
    F, A = plt.subplots(1, len(items), figsize=(3.7*len(items), 7.6), sharey=True, layout="constrained", squeeze=False)
    for ax, (t, ref, x) in zip(A[0], items):
        b = TS.Body(ref); X = b.X+np.tensordot(np.load(x), b.D, 1) if x else b.X
        for k, q in seam(b.X, b.T, b.g): ax.plot(q[:, 2], q[:, 1], color="#c4c1b8", lw=1.2, zorder=1)
        for k, q in seam(X, b.T, b.g): ax.plot(q[:, 2], q[:, 1], color=ZONE.get(str(k), INK), lw=3 if k in ("horn", "front", "guide") else 1.8, zorder=2, solid_capstyle="round")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_title(t, loc="left", fontsize=11, fontweight="bold")
    F.suptitle("Side cuts to scale. Grey: as built. Colour: tuned.\nBlue horn, orange strip and front, green woofer guide", fontsize=10.5, color=MUTE, x=.01, ha="left"); F.savefig(out, dpi=110)
def race(out, items):
    C = ["#8a8780", "#2a78d6", "#e08a00", "#1b8a5a", "#8b5cd6", "#d9480f"]; F, A = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True, layout="constrained")
    for ax, k, t in ((A[0], "V_800_2000", "Up and down"), (A[1], "H_800_2000", "Side to side")):
        ends = []
        for (n, d), c in zip(items, C): S = [json.loads(p.read_text()) for p in sorted(Path(d).glob("step*/score.json"))]; y = [s[k] for s in S]; ax.plot(range(len(y)), y, "-o", color=c, lw=2, ms=8, mec="w", mew=1.5); ends.append([y[-1], n, c, len(y)-1])
        ends.sort(); y = [e[0] for e in ends]; m = max(e[3] for e in ends)
        for i in range(1, len(y)): y[i] = max(y[i], y[i-1]+.115)
        for (v, n, c, i), yy in zip(ends, y): ax.plot([m+.32], [yy], "o", color=c, ms=7); ax.text(m+.47, yy, f"{n}  {v:.2f}", fontsize=9.5, color=INK, va="center")
        ax.set_title(t, loc="left", fontweight="bold"); ax.set_xlabel("wall steps, each one solved"); ax.set_xticks(range(m+1)); ax.set_xlim(-.2, m+2.9); ax.set_ylim(0, 2.6); ax.grid(axis="y", color="#ebe8e0"); [ax.spines[s].set_visible(False) for s in ("top", "right")]
    A[0].set_ylabel("dB off one steady beam, 800 Hz to 2 kHz"); F.suptitle("Every layout starts where its proportions put it. The wall map takes it from there. Crossover 800 Hz", fontsize=11.5, x=.01, ha="left"); F.savefig(out, dpi=120)
def heat(out, goal, fx, items):
    F, AX = plt.subplots(1, len(items), figsize=(5.1*len(items)+1.2, 7.2), layout="constrained", squeeze=False); R = [field(ref, step, goal, fx) for _, ref, step in items]; m = max(np.percentile(abs(q[0]), 99) for q in R)
    for A, (t, _, _), (val, X, L, w) in zip(AX[0], items, R): pc = paint(F, A, val, X, L, w, m); A.set_title(t, loc="left", fontsize=11, fontweight="bold")
    c = F.colorbar(pc, ax=AX[0].tolist(), shrink=.5, pad=.01, ticks=[-m, 0, m]); c.ax.set_yticklabels(["build up here", "no effect", "carve here"]); c.outline.set_visible(False); F.suptitle("Where the wall changes the up-and-down blend, 800 Hz to 2 kHz. The two pictures share one scale", x=.01, ha="left", fontsize=11, color=MUTE); F.savefig(out, dpi=110)
def field(ref, step, goal, fx):
    from scipy.spatial import cKDTree; L = TS.Loop(ref, Path(step).parent, goal, None, None, fx=float(fx)); f = np.load(Path(step)/"map.npz")["f"]; L.f = f; L.__init__(ref, Path(step).parent, goal, None, None, freqs=list(f), fx=float(fx)); X = np.load(Path(step)/"faces.npz")["X"]; L.read(Path(step), np.load(Path(step)/"x.npy")); H, W = L.H, L.W; r = L.best(H, W); b = L.both & (L.f >= 799); v = lambda H, W: np.sqrt((L.errors(H, W, r)[0][:, L.i["V"]]**2).mean(1)); w = TS.M.G.WallMap(X, L.b.T); N = np.zeros_like(X); np.add.at(N, L.b.T.ravel(), np.repeat(w.n*w.A[:, None], 3, 0)); N /= np.linalg.norm(N, axis=1)[:, None]+1e-30; idx = cKDTree(L.b.X*1e3).query(L.b.c)[1]; n = len(L.b.c); g = np.zeros(n)
    for i in range(n): e = N[idx[i]]*2.; a = L.JH[..., 3*i:3*i+3]@e, L.JW[..., 3*i:3*i+3]@e; g[i] = (v(H*(1+a[0]), W*(1+a[1]))-v(H*(1-a[0]), W*(1-a[1])))[b].mean()/4
    K = np.exp(-(np.linalg.norm(X[:, None]*1e3-L.b.c[None], axis=2)/26)**2)+np.exp(-(np.linalg.norm(X[:, None]*[-1e3, 1e3, 1e3]-L.b.c[None], axis=2)/26)**2); val = (K@g)/np.maximum(K.sum(1), 1e-9)*np.clip(K.max(1)*1.6, 0, 1); z = L.b.zone; print({k: round(float(np.abs(g[z == k]).mean()*1e3), 1) for k in np.unique(z)}, "thousandths of a dB per mm and bump"); return val, X, L, w
def paint(F, A, val, X, L, w, m):
    from matplotlib.colors import LinearSegmentedColormap as LS; import matplotlib.tri as mt; cm = LS.from_list("d", ["#1f5fb4", "#7fb0e6", "#eeede8", "#f3ab7d", "#c8480c"]); T = L.b.T; s = w.n[:, 2] > -.02; P = np.vstack([X, X*[-1, 1, 1]])*1e3; two = lambda t: np.vstack([t, t[:, ::-1]+len(X)]); TT = two(T[s]); TT = TT[np.argsort(P[TT][:, :, 2].mean(1))]; V = np.r_[val, val]; pc = A.tripcolor(mt.Triangulation(P[:, 0], P[:, 1], TT), facecolors=V[TT].mean(1), cmap=cm, vmin=-m, vmax=m, edgecolors="none")
    for k, c in (("throat", INK), ("cone", "#d9d5c8"), ("port", "#d9d5c8")): t = two(T[(L.b.g == k) & s]); A.tripcolor(mt.Triangulation(P[:, 0], P[:, 1], t), facecolors=np.zeros(len(t)), cmap=LS.from_list("x", [c, c]), edgecolors="none")
    A.set_aspect("equal"); A.axis("off"); A.text(0, P[np.unique(T[L.b.g == "cone"])][:, 1].mean(), "woofer", ha="center", va="center", fontsize=11, color=MUTE); return pc
def views(out, items):
    F, A = plt.subplots(1, len(items), figsize=(4.4*len(items), 6.8), layout="constrained", squeeze=False); light = np.array([-.45, .62, .64]); light /= np.linalg.norm(light)
    from matplotlib.collections import PolyCollection
    for ax, (t, ref, x) in zip(A[0], items):
        b = TS.Body(ref); X = b.X+np.tensordot(np.load(x), b.D, 1) if x else b.X; P = np.vstack([X, X*[-1, 1, 1]])*1e3; T = np.vstack([b.T, b.T[:, ::-1]+len(X)]); g = np.r_[b.g, b.g]; ya, el = np.radians(28), np.radians(12); R = np.array([[1, 0, 0], [0, np.cos(el), -np.sin(el)], [0, np.sin(el), np.cos(el)]])@np.array([[np.cos(ya), 0, np.sin(ya)], [0, 1, 0], [-np.sin(ya), 0, np.cos(ya)]]); Q = P@R.T; n = np.cross(Q[T[:, 1]]-Q[T[:, 0]], Q[T[:, 2]]-Q[T[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; k = n[:, 2] > 0; o = np.argsort(Q[T[k]][:, :, 2].mean(1)); nn = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); nn /= np.linalg.norm(nn, axis=1)[:, None]+1e-12
        from matplotlib.colors import to_rgb; base = np.array([to_rgb({"cone": "#4b4a46", "throat": "#141414", "port": "#2c2b28"}.get(str(q), "#ded8c8")) for q in g]); sh = np.clip(.42+.62*np.clip(nn@light, 0, 1), 0, 1.05)[:, None]; c = np.clip(base*sh, 0, 1); pc = PolyCollection(Q[T[k]][o][:, :, :2], facecolors=c[k][o], edgecolors=c[k][o], linewidths=.25); ax.add_collection(pc); ax.autoscale(); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(t, loc="left", fontsize=11, fontweight="bold")
    F.savefig(out, dpi=120)
if __name__ == "__main__":
    w, out, a = sys.argv[1], sys.argv[2], sys.argv[3:]; it = [tuple(q.split("=")) for q in a]
    if w == "cut": cut(out, [(t, r, x or None) for t, r, x in it])
    if w == "race": race(out, it)
    if w == "heat": heat(out, a[0], a[1], [tuple(q.split("=")) for q in a[2:]])
    if w == "views": views(out, [(t, r, x or None) for t, r, x in it])
