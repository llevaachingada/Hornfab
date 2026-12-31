"""Chart: woofer beam at the crossover without and with the waveguide, against the horn's beam, for several base horns. chart_reuse.py OUT.png ROW...   ROW = "label|SWEEPDIR|flat name|guide name|crossover Hz" (guide name empty = no room for one)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import polar_tools as pt; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#c9c9c9", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919"}); R = [r.split("|") for r in sys.argv[2:]]
def read(d, n, fc): z = pt.load(Path(d)/n/"fields.npz"); return pt.at(z, pt.widths(z, pt.WOOFER, pt.H), fc), pt.at(z, pt.widths(z, pt.HORN, pt.H), fc), pt.match(z, fc*600/825, fc*1200/825, pt.H, 40.)
fig, ax = plt.subplots(figsize=(9.6, 1.75+.5*len(R)), layout="constrained")
for i, (lab, d, a, b, fc) in enumerate(R):
    fc = float(fc); y = len(R)-1-i; w0, h0, m0 = read(d, a, fc); g = read(d, b, fc) if b else None; h = g[1] if g else h0
    if g: ax.annotate("", (g[0]+1.6, y), (w0-1.6, y), arrowprops=dict(arrowstyle="-|>", color="#9a9a9a", lw=1.4, shrinkA=0, shrinkB=0, mutation_scale=11))
    ax.plot([h, h], [y-.3, y+.3], c="#f47230", lw=4, solid_capstyle="round", zorder=2, label="horn" if not i else None); ax.scatter(w0, y, s=85, c="#666666", ec="white", lw=1.2, zorder=3, label="woofer, flat front" if not i else None)
    if g: ax.scatter(g[0], y, s=85, c="#338ced", ec="white", lw=1.2, zorder=4, label="woofer with waveguide" if not i else None)
    ax.text(161, y, f"{m0:.2f} to {g[2]:.2f} dB" if g else f"{m0:.2f} dB, no room", va="center", ha="center", fontsize=10.5)
ax.text(161, len(R)-.35, "mismatch", ha="center", va="bottom", fontsize=10, color="#666666"); ax.set_yticks(range(len(R)), [r[0] for r in R][::-1]); ax.set_ylim(-.6, len(R)-.1); ax.set_xlim(75, 173); ax.set_xticks([80, 100, 120, 140]); ax.set_xlabel("Horizontal beam at the crossover, -6 dB, full angle (degrees)"); ax.xaxis.set_label_coords(.36, -.085)
ax.grid(axis="x", color="#ebebeb", lw=.8); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0); ax.spines[["top", "right", "left"]].set_visible(False); fig.suptitle("The same recipe brings the woofer to the horn's beam on other horns too\n", x=.01, ha="left", weight="bold", fontsize=13); fig.legend(loc="upper left", bbox_to_anchor=(0., 1-.42/fig.get_figheight()), ncols=3, frameon=False, fontsize=10.5)
fig.supxlabel("Simulated, coarse mesh, stiff cone. Mismatch = average difference between both patterns, 0.73 to 1.45 x crossover, within 40 degrees.", fontsize=9, color="#666666"); fig.savefig(sys.argv[1], dpi=150)
