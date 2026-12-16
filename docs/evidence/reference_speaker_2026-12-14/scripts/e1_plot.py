"""Side and front views of the R4/E1 geometry arms at the R1 install pose (installed frame: baffle z = 0, cabinet top y = 310, 12-inch cone centre y = 140)."""
import numpy as np, matplotlib.pyplot as plt; from pathlib import Path
G = Path(__file__).resolve().parents[1]/"geometry_e1"; dz, dy = -211.127+80.0, 508.184-103.0
arms = [("N", "neutral D=0", "k"), ("E1_D80", "E1 lip wrap -80 deg", "tab:red"), ("F_dav-5", "F lower a_v -5 deg", "tab:blue"), ("T_beakv-15", "T lower lip -15 mm", "tab:green")]
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5), constrained_layout=True)
for k, lab, c in arms:
    z = np.load(G/f"7432_{k}.npz"); A, O = z["inner"], z["outer"]
    for row, ls in ((0, "-"), (48, ":")):
        ax[0].plot(A[row, :, 2]+dz, A[row, :, 1]+dy, c=c, ls=ls, lw=1.2, label=lab if row == 0 else None); ax[0].plot(O[row, :, 2]+dz, O[row, :, 1]+dy, c=c, ls=ls, lw=.6)
    rim = O[:, -1]; ax[1].plot(rim[:, 0], rim[:, 1]+dy, c=c, lw=1.2, label=lab); ax[1].plot(-rim[:, 0], rim[:, 1]+dy, c=c, lw=1.2)
ax[0].axvline(0, c="0.5"); ax[0].axhline(310, c="0.5", ls="--"); ax[0].fill_between([-150, 0], 0, 310, color="0.92")
ax[0].add_patch(plt.Rectangle((0, 140-130), 40, 260, color="tab:orange", alpha=.25)); ax[0].text(2, 20, "12-in cone + excursion zone (sketch)", fontsize=7)
ax[0].set_xlim(-150, 260); ax[0].set_ylim(0, 620); ax[0].set_aspect("equal"); ax[0].set_xlabel("z mm (baffle 0, + forward)"); ax[0].set_ylabel("y mm (installed)")
ax[0].set_title("Side: V meridians (solid lower, dotted upper), inner + outer", fontsize=9); ax[0].legend(fontsize=7)
ax[1].add_patch(plt.Circle((0, 140), 130, fill=False, ls="--", ec="tab:orange")); ax[1].axhline(310, c="0.5", ls="--")
ax[1].set_aspect("equal"); ax[1].set_xlabel("x mm"); ax[1].set_title("Front: outer mouth rim; 12-in cone circle", fontsize=9); ax[1].legend(fontsize=7)
fig.savefig(G/"e1_arms_R1pose.png", dpi=110); print("ok")
