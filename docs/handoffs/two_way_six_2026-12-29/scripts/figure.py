"""figures/handover.png: beam width of the six horns against the woofer. CPU only. Run ``two_way_set.py table`` first (it writes data/handover.json)."""
import json, sys
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path.insert(0, str(Path(__file__).parent)); from archive_map import widths; from two_way_set import HORNS
D = json.loads((H / "data/handover.json").read_text()); BLUE, ORANGE, INK, SUB = "#257de0", "#f47230", "#1c1c1c", "#6b6b6b"
P = [("W1", "W1_10 (Dec)", 1, "W1  small, opens up, clean shape\n10-inch, solved together"), ("W2", "W2_12 (Dec)", 1, "W2  closest match to a 12-inch\n12-inch, solved together"), ("W3", None, 0, "W3  opens up and loads well\nnever solved with a woofer"),
     ("B1", None, 0, "B1  steadiest beam, best loading\nnever solved with a woofer"), ("A1", "A1_10 wrap051", 1, "A1  wrapped round a 10-inch\n10-inch, solved together"), ("A2", "A2_12 wrap027", 1, "A2  wrapped round a 12-inch\n12-inch, solved together")]
fig, ax = plt.subplots(2, 3, figsize=(13, 8), sharex=True, sharey=True, facecolor="white"); T = [600, 800, 1000, 1500, 2000, 4000, 8000, 12700]
for a, (n, k, i, t) in zip(ax.flat, P):
    z = np.load(R / "runs" / HORNS[n][0] / "designs" / HORNS[n][1] / "response.npz"); f = z["freqs_hz"]; w = widths(np.asarray(z["spl_h_db"], float), np.asarray(z["h_angles_deg"], float)); m = f >= 560
    a.axhspan(75, 85, color="#e9e9e9", lw=0); a.semilogx(f[m], w[m], color=SUB, lw=1.6, ls=(0, (4, 2)), label="horn alone"); q = D[k or "W2_12 (Dec)"]; g = np.array(q["f"]); s = (g >= 560) & (g <= 1650); a.semilogx(g[s], np.array(q["woofer"])[s], color=ORANGE, lw=2, label="woofer in its box")
    if k: b = q["sets"][i]; s = (g >= 560) & (g <= 4000); a.semilogx(g[s], np.array(b["width"])[s], color=BLUE, lw=2.6, label="horn and woofer together"); a.text(.97, .95, f"crossover {b['fx']:.0f} Hz\nstep in the hand-over {b['bump']:.0f} deg", transform=a.transAxes, ha="right", va="top", fontsize=10, color=INK)
    else: a.text(.97, .95, "12-inch shown for comparison", transform=a.transAxes, ha="right", va="top", fontsize=10, color=INK)
    a.set_title(t, loc="left", fontsize=11, color=INK); a.set_ylim(40, 185); a.set_xlim(560, 13500); a.set_xticks(T, ["600", "800", "1k", "1.5k", "2k", "4k", "8k", "12.7k"]); a.minorticks_off(); a.grid(color="#ececec", lw=.8); a.set_axisbelow(True); [a.spines[x].set_visible(False) for x in ("top", "right")]
for a in ax[:, 0]: a.set_ylabel("horizontal beam width, degrees (-6 dB)", color=SUB)
for a in ax[1]: a.set_xlabel("frequency, Hz", color=SUB)
fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="upper right", ncol=3, frameon=False, fontsize=11, bbox_to_anchor=(.99, .955)); fig.suptitle("A good hand-over is one smooth blue line. W1 and W2 have it, the wrapped horns drop and come back", x=.01, ha="left", fontsize=14, color=INK); fig.tight_layout(rect=(0, 0, 1, .955)); (H / "figures").mkdir(exist_ok=True); fig.savefig(H / "figures/handover.png", dpi=110)
