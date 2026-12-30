"""Isobar maps 250 Hz to 4 kHz in the owner's usual style (hornlab_plots, theme classic, pink dashes = -6 dB).
isobars.py one OUT.png DIR                 one shape: horn alone, woofer alone, both together; horizontal above, vertical below
isobars.py all OUT.png DIR [DIR ...]       both together for several shapes; horizontal above, vertical below
Needs blend.json in each DIR (blend.py writes it). Horn alone and woofer alone are each heard in the finished box, the other driver held still."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; import blend as B
from hornlab_plots._heatmap import prepare_heatmap_data, render_single_heatmap
NAMES = {"today": "First-round body", "tuck": "Tuck, tuned, 500 mm box", "B": "B, tuned, 650 mm box", "W3": "Horn W3, tucked, tuned", "0_separate": "Two boxes", "1_sharp": "1  Sharp box", "2_round": "2  Round edges", "3_blend": "3  Horn blended into front", "4_close": "4  Close", "5_guide": "5  Woofer guide", "6_guide_close": "6  Woofer guide, 250 mm spacing", "7_guide_sides": "7  Woofer guide, side blend"}
def db(p, i): return 20*np.log10(abs(p)/abs(p[:, [i]])+1e-9)
def panel(ax, s, p, title, fx=None):
    ia, fi, v = prepare_heatmap_data(s.a, s.f, db(p, s.i0).T); render_single_heatmap(ax, fi, ia, v, title, theme="classic")
    if ax.get_legend(): ax.get_legend().remove()
    if fx: ax.axvline(fx, color="w", lw=1.4, ls="--")
    ax.set_xlim(250, 4000); ax.set_ylim(-90, 90); ax.set_yticks([-90, -60, -30, 0, 30, 60, 90]); ax.set_xticks([250, 500, 1000, 2000, 4000]); ax.set_xticklabels(["250", "500", "1k", "2k", "4k"]); ax.minorticks_off(); ax.set_title(title, fontsize=11); ax.set_xlabel("Hz", fontsize=9); ax.set_ylabel("degrees", fontsize=9)
def one(out, d):
    s = B.Shape(d); j = json.loads((Path(d)/"blend.json").read_text()); h, w = s.total(j["filter"]); F, A = plt.subplots(2, 3, figsize=(16, 8.2), layout="constrained"); fx = j["fx"]
    for r, (k, q) in enumerate((("Horizontal", 0), ("Vertical, up is +", 1))):
        for c, (n, p) in enumerate((("horn alone", s.H[q]), ("woofer alone", s.W[q]), ("both, with crossover", h[q]+w[q]))): panel(A[r, c], s, p, f"{k}: {n}", fx)
    F.suptitle(f"{NAMES.get(s.name, s.name)}. Pink dashes: edge of the beam, 6 dB down. White dashes: crossover, {fx:.0f} Hz. Simulated, ideal drivers, box air left out", fontsize=11); F.savefig(out, dpi=110)
def several(out, D):
    n = len(D); F, A = plt.subplots(2, n, figsize=(4.6*n, 8), layout="constrained", squeeze=False)
    for c, d in enumerate(D):
        s = B.Shape(d); j = json.loads((Path(d)/"blend.json").read_text()); h, w = s.total(j["filter"])
        for r, k in enumerate(("Horizontal", "Vertical")): panel(A[r, c], s, h[r]+w[r], f"{NAMES.get(s.name, s.name)}\n{k}, both together", j["fx"])
    F.suptitle("Horn and woofer together, each shape with the plain crossover that gives it the steadiest beam."+("\n" if n < 4 else " ")+"Pink dashes: edge of the beam, 6 dB down. White dashes: crossover. Simulated", fontsize=11); F.savefig(out, dpi=110)
if __name__ == "__main__": (one(sys.argv[2], sys.argv[3]) if sys.argv[1] == "one" else several(sys.argv[2], sys.argv[3:]))
