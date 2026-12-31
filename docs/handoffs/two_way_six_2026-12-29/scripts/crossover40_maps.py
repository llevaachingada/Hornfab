"""Up-and-down maps of the complete speakers, old crossover against the new search. Called by crossover40.py maps. Real filters, horn on its own EQ, no ideal phase."""
import json
import numpy as np
import crossover40 as X, vertical_null as VN
ROWS = (("tune_w1_3h", "Tuned W1, 12-inch, 250 mm"), ("tune_w2_1", "Tuned W2, 12-inch, 250 mm"), ("tune_w3_2", "Tuned W3, 12-inch, 250 mm"), ("tune_w3_2S220", "Tuned W3, 12-inch, 220 mm"), ("tune_w3_2T190", "Tuned W3, 10-inch, 190 mm"))


def deepest(q, HW, lim=60):
    H, W = HW; C = 20 * np.log10(abs(H + W) + 1e-9); C = C - C[:, [q["o"]]]; m = (VN.F >= 500) & (VN.F <= 1600); a = abs(q["a"]) <= lim; Z = C[m][:, a]; i, j = np.unravel_index(Z.argmin(), Z.shape); return float(Z.min()), float(VN.F[m][i]), float(q["a"][a][j])


def maps(names=()):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.colors import BoundaryNorm
    S = X.speakers(); R = [json.loads(l) for l in open(X.OUT)]; rows = [r for r in ROWS if r[0] in S]; lv = np.array([-36, -30, -24, -18, -15, -12, -9, -6, -3, 0, 3.]); cm = plt.get_cmap("viridis")
    fig, ax = plt.subplots(len(rows), 3, figsize=(15, 3.35 * len(rows) + 1.3), facecolor="white", squeeze=False, sharex=True, sharey=True); chosen = {}
    for i, (n, t) in enumerate(rows):
        P = X.picks(R, n, True, "both"); hi = [p for p in P if p["fx"] > 800]; lo = [p for p in P if p["fx"] <= 800]; b = X.before(S[n], True); q = X.plane(X.engine(S[n]["case"], S[n]["standalone"], True))
        for j, (p, h) in enumerate(((b, "Before: December's search"), (min(hi, key=lambda r: r["cost"]) if hi else None, "New search, same crossover range"), (min(lo, key=lambda r: r["cost"]) if lo else None, "New search, 690 to 750 Hz"))):
            a = ax[i, j]
            if i == 0: a.set_title(h, fontsize=13, loc="center", pad=26)
            if p is None: a.text(.5, .5, "no setting keeps the on-axis limits", ha="center", va="center", transform=a.transAxes, color="#666"); a.set_facecolor("#f3f3f3"); continue
            HW = VN.with_filters(q, p); T = 20 * np.log10(abs(HW[0] + HW[1]) + 1e-9); T -= T[:, [q["o"]]]; z = a.contourf(VN.F, q["a"], np.clip(T, -36, 3).T, levels=lv, cmap=cm, norm=BoundaryNorm(lv, cm.N)); a.contour(VN.F, q["a"], T.T, levels=[-6], colors="white", linewidths=1.8, linestyles="solid"); a.axvline(p["fx"], color="#ff7b3a", lw=1.8)
            for y in (-40, -20, 20, 40): a.axhline(y, color="white", lw=.8, ls=(0, (5, 4)), alpha=.75)
            d = deepest(q, HW); chosen.setdefault(n, []).append(dict({k: p[k] for k in ("fx", "sh", "sw", "fh", "fw", "delay", "gain", "pol", "fref", "L_mean", "dip20", "dip40", "dip60", "cancel40", "cancel60", "share", "ripple_raw", "ripple_eq", "lost_axis")}, column=j, deepest=d))
            a.text(0, 1.02, f"{p['fx']:.0f} Hz, {6 * int(p['sh'][2:])}/{6 * int(p['sw'][2:])} dB per octave.  Hole {p['share']:.1f} %.  Loss {p['L_mean']:.2f}, ripple {p['ripple_eq']:.1f} dB", transform=a.transAxes, fontsize=9.3, color="#1c1c1c", va="bottom")
            a.set_xscale("log"); a.set_xlim(460, 1850); a.set_ylim(-75, 75); a.set_yticks(range(-60, 61, 20)); a.set_xticks([500, 700, 1000, 1500], ["500", "700", "1k", "1.5k"]); a.minorticks_off()
        ax[i, 0].set_ylabel(t.replace(", ", "\n", 1) + "\n\nup and down, degrees", fontsize=10.5)
    for a in ax[-1]: a.set_xlabel("frequency, Hz", color="#555")
    fig.suptitle("Up and down, horn and woofer together. White line: -6 dB. Orange: crossover. Dashed: 20 and 40 degrees.\nHole = share of the map (500 to 1600 Hz, 60 degrees up and down) that loses more than 6 dB because the two work against each other", x=.01, ha="left", fontsize=12.5); fig.tight_layout(rect=(0, .03, 1, .985)); c = fig.add_axes([.3, .016, .4, .008]); fig.colorbar(z, cax=c, orientation="horizontal").set_label("dB relative to on axis", fontsize=9); fig.savefig(X.H / "figures/crossover40_maps.png", dpi=85); plt.close(fig)
    (X.H / "data/crossover40_chosen.json").write_text(json.dumps(chosen, indent=1, default=float) + "\n", encoding="utf8", newline="\n")
    for n, v in chosen.items():
        for p in v: print(n, ("before", "same range", "lower")[p["column"]], {k: (round(float(x), 1) if not isinstance(x, (str, tuple, list)) else x) for k, x in p.items() if k in ("fx", "sh", "sw", "L_mean", "dip20", "dip40", "cancel40", "cancel60", "share", "ripple_raw", "ripple_eq")}, "deepest", [round(x) for x in p["deepest"]])
