"""One sheet for the picks: shape, and dispersion maps of the whole speaker (horn and woofer together at the crossover to 4 kHz, horn alone above). CPU only.

    first the views (viz environment):  python tools/render/render_views.py --out runs/two_way_six_2026-12-29/r --views a,c W1_12w=<standalone design folder> ...
    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/picks.py W1_12w W2_12w W3_12w
    other sheets:  picks.py --out tune_w1 --title "W1 before and after" W1_12w tune_w1_2
Writes figures/step2_picks.png, or figures/NAME.png with --out. Needs data/step2.json (step2.py) and data/handover.json (two_way_set.py table)."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(Path(__file__).parent), str(R), str(R / "docs/evidence/reference_speaker_2026-12-14/scripts")]
import two_way_set as T, step2


def field(case, given, st, s):
    """dB re axis, H and V: (f, angles, map)"""
    from hornlab_search.system import speaker_score as S; from hornlab_search.meh import dsp
    q = (S._prepare_case(Path(case), horn_response=Path(given)) if given else S._prepare_case(Path(case)))["inst"]; f, a, o = np.asarray(q["freqs"], float), np.asarray(q["angles"], float), q["obs"]; hc = np.asarray(o.horizontal); H0, W0 = np.asarray(q["p_horn"]), np.asarray(q["p_woofer"]); on = int(hc[int(np.argmin(abs(a)))]); O = {"LR2": 2, "LR4": 4, "LR8": 8}
    k = int(np.argmin(abs(f - s["ref"]))); P = H0 * (dsp.lr(f, s["fh"], O[s["sh"]], "hp") * 10 ** (s["g"] / 20) / abs(H0[k, on]))[:, None] + W0 * (dsp.lr(f, s["fw"], O[s["sw"]], "lp") * s["pol"] * np.exp(-2j * np.pi * f * s["d"] * 1e-3) / abs(W0[k, on]))[:, None]
    z = np.load(Path(st) / "response.npz"); fa = np.asarray(z["freqs_hz"], float); hi = fa > f[-1] * 1.02; g = np.arange(-90, 90.1, 2.5); out = {}
    for p, c, b, L in (("H", hc, z["h_angles_deg"], z["spl_h_db"]), ("V", np.asarray(o.vertical), z["v_angles_deg"], z["spl_v_db"])):
        lo = 20 * np.log10(abs(P[:, c]) + 1e-30); k1, k2 = np.argsort(a), np.argsort(b); M = np.array([np.interp(g, a[k1], r[k1]) for r in lo] + [np.interp(g, np.asarray(b, float)[k2], np.asarray(r, float)[k2]) for r in np.asarray(L)[hi]]); out[p] = M - M[:, [len(g) // 2]]
    return np.r_[f, fa[hi]], g, out


def main(names, out="step2_picks", title="The three picks as complete speakers"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.colors import BoundaryNorm
    D, B, S = json.loads((H / "data/step2.json").read_text()), json.loads((H / "data/handover.json").read_text()), step2.sources(); n = len(names); fig, ax = plt.subplots(4, n, figsize=(5.4 * n, 14.2), facecolor="white", gridspec_kw=dict(height_ratios=[1.15, .8, 1, 1]), squeeze=False); lv = np.arange(-24, 1, 3.); cm = plt.get_cmap("viridis"); X = [600, 1000, 2000, 4000, 8000, 12700]
    for j, i in enumerate(names):
        r, (c, given, st, e) = D[i], S[i]; s = min((q for q in B[i]["sets"]), key=lambda q: abs(q["fx"] - r["fx"])); f, g, M = field(c, given, st, s)
        for k, v in enumerate("ac"):
            a = ax[k, j]; a.axis("off"); p = next(iter(sorted((T.WORK / "r").glob(f"{i}*_{v}.png"))), None)
            if p is not None: im = plt.imread(p); w = np.where((im[..., :3] < .97).any(-1)); a.imshow(im[max(0, w[0].min() - 8):w[0].max() + 8, max(0, w[1].min() - 8):w[1].max() + 8])
        ax[0, j].set_title(f"{i}    match {r['match']:.2f}\n{' x '.join(f'{x:.0f}' for x in r['size'])} mm, loading {r['R830']:.2f}", loc="left", fontsize=11.5, color="#1c1c1c")
        for k, (p, lo, hi, t) in enumerate((("H", 75, 85, "side to side"), ("V", 45, 55, "up and down"))):
            a = ax[2 + k, j]; m = (f >= 500); q = a.contourf(f[m], g, np.clip(M[p][m], -24, 0).T, levels=lv, cmap=cm, norm=BoundaryNorm(lv, cm.N), extend="min"); a.contour(f[m], g, M[p][m].T, levels=[-6], colors="white", linewidths=2.2, linestyles="solid"); [a.axhline(y, color="white", lw=.9, ls=(0, (5, 4)), alpha=.8) for y in (-(lo + hi) / 4, (lo + hi) / 4)]; a.axvline(r["fx"], color="#f47230", lw=1.8); a.set_xscale("log"); a.set_xlim(500, 12700); a.set_ylim(-90, 90); a.set_yticks(range(-90, 91, 30)); a.set_xticks(X, ["600", "1k", "2k", "4k", "8k", "12.7k"]); a.minorticks_off(); a.set_title(f"{t}: misses its 12-inch by {r['own' + p]:.1f} dB" if r["woofer"] == "12" else f"{t}: misses its 10-inch by {r['own' + p]:.1f} dB", loc="left", fontsize=10.5, color="#1c1c1c")
            if j == 0: a.set_ylabel("angle off axis, degrees", color="#6b6b6b")
        ax[3, j].set_xlabel("frequency, Hz", color="#6b6b6b")
    fig.suptitle(title + ". White line: -6 dB. Dashed: 80 and 50 degrees. Orange: crossover. Horn alone above 4 kHz", x=.01, ha="left", fontsize=13); fig.tight_layout(rect=(0, .035, 1, .975)); b = fig.add_axes([.3, .018, .4, .009]); fig.colorbar(q, cax=b, orientation="horizontal", ticks=lv[::2]).set_label("dB below the axis", fontsize=9); fig.savefig(H / f"figures/{out}.png", dpi=85); plt.close(fig)


if __name__ == "__main__":
    a, k = sys.argv[1:], {}
    while a and a[0] in ("--out", "--title"): k[a[0][2:]] = a[1]; a = a[2:]
    main(a, **k)
