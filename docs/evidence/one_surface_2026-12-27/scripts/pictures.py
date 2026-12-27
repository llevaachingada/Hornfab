"""Pictures of one-surface bodies from their saved meshes (faces.npz): side cuts, front views and shaded 3/4 views. pictures.py OUT.png DIR [DIR ...]"""
import sys, json; from pathlib import Path; import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.collections import LineCollection, PolyCollection
COL = dict(throat="#d63b3b", horn="#2a78d6", front="#eda100", edge="#eda100", guide="#1baf7a", ring="#1baf7a", cone="#0e6b49", port="#8c8b85", shell="#6f6e69", back="#6f6e69"); INK, SOFT = "#1f1e1b", "#6f6e69"
NAME = {"0_separate": "0 Separate horn", "1_sharp": "1 Sharp edges", "2_round": "2 Large roundover", "3_blend": "3 Full blend", "4_close": "4 Blend, woofer closer", "5_guide": "5 Woofer waveguide", "6_guide_close": "6 Waveguide, closer", "7_guide_sides": "7 Waveguide, sides only"}
def cut(X, T, g, axis, at):
    """segments where the plane x[axis] = at cuts the triangles, and the face name of each"""
    s = X[T][:, :, axis]-at; out, nm = [], []
    for t, v, k in zip(T, s, g):
        p = [X[t[a]]+(X[t[(a+1) % 3]]-X[t[a]])*v[a]/(v[a]-v[(a+1) % 3]) for a in range(3) if (v[a] > 0) != (v[(a+1) % 3] > 0)]
        if len(p) == 2: out.append(p); nm.append(k)
    return np.array(out), np.array(nm)
def load(d): z = np.load(Path(d)/"faces.npz"); return z["X"]*1e3, z["T"], z["g"], json.loads((Path(d)/"body.json").read_text())
def shaded(ax, X, T, g, view=(38, 14)):
    """simple shaded view with hidden faces removed by painting from far to near; both halves"""
    P = np.vstack([X, X*[-1, 1, 1]]); F = np.vstack([T, T[:, ::-1]+len(X)]); G = np.r_[g, g]; a, e = np.radians(view); R = np.array([[np.cos(a), 0, -np.sin(a)], [-np.sin(e)*np.sin(a), np.cos(e), -np.sin(e)*np.cos(a)], [np.cos(e)*np.sin(a), np.sin(e), np.cos(e)*np.cos(a)]]); Q = P@R.T
    n = np.cross(Q[F[:, 1]]-Q[F[:, 0]], Q[F[:, 2]]-Q[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]; k = n[:, 2] > 0; L = np.array([-.35, .55, .76]); sh = np.clip(n@L/np.linalg.norm(L), 0, 1)*.75+.25; o = np.argsort(Q[F].mean(1)[:, 2]); o = o[k[o]]; c = np.array([matplotlib.colors.to_rgb(COL[x]) for x in G])*sh[:, None]; c = np.clip(c*.75+.25*sh[:, None], 0, 1); ax.add_collection(PolyCollection(Q[F][o][:, :, :2], facecolors=c[o], edgecolors=c[o], linewidths=.3)); ax.set_xlim(Q[:, 0].min()-10, Q[:, 0].max()+10); ax.set_ylim(Q[:, 1].min()-10, Q[:, 1].max()+10); ax.set_aspect("equal"); ax.axis("off")
def sheet(out, dirs, title="", dpi=110, cols=4):
    n = min(cols, len(dirs)); rows = -(-len(dirs)//n); fig, ax = plt.subplots(2*rows, n, figsize=(2.75*n, 9.2*rows), gridspec_kw=dict(height_ratios=[1, 1.05]*rows)); ax = np.array(ax).reshape(2*rows, n); fig.patch.set_facecolor("#fcfcfa"); [q.axis("off") for q in ax.ravel()]
    for i, d in enumerate(dirs):
        X, T, g, m = load(d); r, c = divmod(i, n); a = ax[2*r, c]; s, k = cut(X, T, g, 0, .4); a.add_collection(LineCollection(s[:, :, [2, 1]], colors=[COL[x] for x in k], linewidths=2)); a.set_xlim(-440, 75); a.set_ylim(-790, 200); a.set_aspect("equal"); a.set_title(NAME.get(m["shape"], m["shape"]), fontsize=11, color=INK, fontweight="bold"); a.annotate("", (50, 0), (50, -m["p"]["S"]), arrowprops=dict(arrowstyle="<->", color=SOFT, lw=1)); a.text(56, -m["p"]["S"]/2, f"{m['p']['S']:.0f}", fontsize=9, color=SOFT, va="center"); a.text(-420, X[:, 1].min()+22, f"cone {m['p']['d']:.0f} mm back" if m["p"]["d"] else "cone flush", fontsize=9, color=SOFT); shaded(ax[2*r+1, c], X, T, g); ax[2*r+1, c].set_xlim(-335, 455); ax[2*r+1, c].set_ylim(-800, 290)
    if title: fig.suptitle(title, fontsize=13, color=INK, x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 1-.03/rows if title else 1)); fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor()); plt.close(fig)
if __name__ == "__main__": sheet(sys.argv[1], sys.argv[2:])
