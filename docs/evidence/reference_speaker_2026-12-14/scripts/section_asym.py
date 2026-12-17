"""Centre-line cut (x = 0) and front outlines of the real horn surfaces on the 10in_28L box, 220 mm spacing, +70 mm."""
import numpy as np, sys, matplotlib.pyplot as plt; from pathlib import Path; from matplotlib.patches import Rectangle, Circle
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); from hornlab_search.system import speaker_solve as ss
A = ROOT/"runs/analysis/woofer_live48_20261215/asym_x08_native"; S = {"symmetric X08": ("N", "0.45"), "reshaped lip (E1_D80)": ("E1_D80", "#d62728"), "shallower half (F_dav-5)": ("F_dav-5", "#1f77b4"), "both (D60_F3)": ("D60_F3", "#2ca02c")}
fig, ax = plt.subplots(1, 3, figsize=(17, 6.4), constrained_layout=True, gridspec_kw=dict(width_ratios=[1, 1.15, 1.25]))
for lab, (n, c) in S.items():
    a = np.load(A/f"5705_{n}.npz"); dz = 70-a["inner"][..., 2].max(); dz = min(dz, 70-a["outer"][..., 2].max())
    for k in (0, 1):
        for row in (0, -1): 
            p = np.vstack([a["inner"][row], a["outer"][row][::-1]]); ax[k].plot(p[:, 2]+dz, p[:, 1]+314, color=c, lw=1.8 if n != "N" else 2.6, label=lab if row == 0 else None)
for k in (0, 1): ax[k].add_patch(Rectangle((-320, -235), 320, 470, fc="#e9e2d3", ec="k")); ax[k].plot([0, 0], [94-130.5, 94+130.5], color="k", lw=5); ax[k].set_aspect("equal"); ax[k].set_xlabel("mm, baffle at 0, front to the right")
ax[0].set_xlim(-330, 110); ax[0].set_ylim(-245, 500); ax[0].set_title("cut through the centre"); ax[1].set_xlim(-45, 85); ax[1].set_ylim(140, 260); ax[1].set_title("lower lip, close up (black = woofer frame)"); ax[1].legend(loc="lower left", fontsize=9)
b = ax[2]; b.add_patch(Rectangle((-150, -235), 300, 470, fc="#e9e2d3", ec="k")); b.add_patch(Circle((0, 94), 130.5, fc="0.6", ec="k")); b.add_patch(Circle((0, 94), 105, fc="0.75", ec="k")); SP = Path(sys.argv[1])
def outline(P):
    P = abs(P)*1000; t = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); g = np.linspace(0, np.pi/2, 61); q = np.array([r[abs(t-u) < .035].max() for u in g]); q = np.convolve(np.r_[q[2:0:-1], q, q[-2:-4:-1]], np.ones(3)/3, "same")[2:-2]; x, y = q*np.cos(g), q*np.sin(g); return np.r_[x, -x[::-1], -x, x[::-1]], np.r_[y, y[::-1], -y, -y[::-1]]
for lab, p, c in (("symmetric X08", ROOT/"runs/20261216T020641Z-screen-3b8eca/designs/570524569ede/mesh.msh", "0.45"), ("hourglass X09, medium", SP/"mesh/hg_a30_ab71/mesh.msh", "#ff7f0e"), ("hourglass X09, strong", SP/"mesh/hg_a40_ab71/mesh.msh", "#9467bd")):
    x, y = outline(ss.read_mesh(p)[0]); b.plot(x, y+314, color=c, lw=2.2, label=lab)
b.set_aspect("equal"); b.set_xlim(-275, 275); b.set_ylim(-245, 485); b.set_title("hourglass mouths, front view"); b.legend(loc="lower right", fontsize=9)
fig.savefig(Path(__file__).resolve().parents[1]/"figures/section_asym_hourglass.png", dpi=110)
