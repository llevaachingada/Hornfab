"""Pictures for system_best.py: whole-speaker maps with the best DSP, and the score against the crossover frequency. CPU only.

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/system_maps.py'
    .venv\\Scripts\\python.exe -B $S sweep                                                          # figures/system_sweep.png
    .venv\\Scripts\\python.exe -B $S maps OUT "NAME|Hz or best or december|Title~second line" ...               # figures/OUT.png, one column each
Horn and woofer together up to 4 kHz, the horn alone above (that is where the speaker solves end). Every column is drawn from solved fields, the DSP is applied in the computer."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import system_best as B
H = B.H; INK, SUB, GRID = "#191919", "#666666", "#e6e6e6"; BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"


def setting(name, which):
    """engine and DSP of a column"""
    import speaker_loop_score as Q; S = B.speakers()[name]; Q.C.clear()
    if which == "december":
        import crossover40 as X; e = X.speakers()[name]; p = X.before(e, True); return X.engine(e["case"], e["standalone"], True), p, S, float(p["fx"])
    rows = [json.loads(l) for l in open(H / "data/system_verify.ndjson" if name.endswith("/full") else B.OUT if which == "best" else B.SWEEP)]; r = min((r for r in rows if r["name"] == name and "error" not in r and (r["band"] is None if which == "best" else r["band"] == float(which))), key=lambda r: r["score"]); return B.engine(S["case"], S["standalone"]), r["dsp"], S, r["fx"]


def total(c, p, st):
    """level re axis in both planes, and the on-axis and in-room response after the shared EQ"""
    h, w = c.filt(p, c.f); T = c.H * h[:, None] + c.W * w[:, None]; z = np.load(Path(st) / "response.npz"); f0 = z["freqs_hz"].astype(float); hi = f0 > c.f[-1] * 1.02; g = np.arange(-90, 90.1, 2.5); out = {}
    for k, i, a, L in (("H", c.allh, z["h_angles_deg"], z["spl_h_db"]), ("V", c.allv, z["v_angles_deg"], z["spl_v_db"])):
        o, q = np.argsort(c.deg), np.argsort(a); lo = 20 * np.log10(abs(T[:, i]) + 1e-12); M = np.array([np.interp(g, np.asarray(c.deg)[o], r[o]) for r in lo] + [np.interp(g, np.asarray(a, float)[q], np.asarray(r, float)[q]) for r in np.asarray(L)[hi]]); out[k] = M - M[:, [len(g) // 2]]
    n = np.zeros(1); C = c.curves(p, n, n); e = c.eq(C["lw"]); on = (C["on"] + e)[0]; room = (10 * np.log10(.12 * 10 ** (C["lw"] / 10) + .44 * 10 ** (C["er"] / 10) + .44 * 10 ** (C["sp"] / 10)) + e)[0]; return np.r_[c.f, f0[hi]], g, out, c.F, on, room


def maps(out, cols):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.colors import BoundaryNorm
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; n = len(cols); fig, ax = plt.subplots(3, n, figsize=(4.7 * n + .6, 10.6), facecolor="white", squeeze=False, gridspec_kw=dict(height_ratios=[1, 1, .72])); lv = np.array([-30, -24, -18, -15, -12, -9, -6, -3, 0, 3.]); cm = plt.get_cmap("viridis"); X = [300, 500, 1000, 2000, 4000, 8000, 12700]
    for j, q in enumerate(cols):
        name, which, title = q.split("|"); c, p, S, fx = setting(name, which); f, g, M, F, on, room = total(c, p, S["standalone"]); ax[0, j].set_title(title.replace("~", "\n"), loc="left", fontsize=12.5, color=INK, pad=10)
        for i, (k, lo, hi, t) in enumerate((("V", 45, 55, "up and down"), ("H", 75, 85, "side to side"))):
            a = ax[i, j]; z = a.contourf(f, g, np.clip(M[k], -30, 3).T, levels=lv, cmap=cm, norm=BoundaryNorm(lv, cm.N)); a.contour(f, g, M[k].T, levels=[-6], colors="white", linewidths=2, linestyles="solid"); [a.axhline(y, color="white", lw=.9, ls=(0, (5, 4)), alpha=.8) for y in (-(lo + hi) / 4, (lo + hi) / 4)]; a.axvline(fx, color=ORANGE, lw=2); a.set_ylim(-75, 75); a.set_yticks(range(-60, 61, 30))
            if j == 0: a.set_ylabel(f"{t}, degrees", color=SUB, fontsize=10.5)
        a = ax[2, j]; k = (F >= 300) & (F <= 10000); m = (F >= 500) & (F <= 2000); r = on[m].mean(); a.plot(F[k], on[k] - r, color=BLUE, lw=2, label="on axis"); a.plot(F[k], room[k] - r, color=AQUA, lw=2, label="in the room"); a.set_ylim(-14, 5); a.set_yticks([-12, -9, -6, -3, 0, 3]); a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True); a.axvline(fx, color=ORANGE, lw=1.4, alpha=.8); [a.spines[s].set_visible(False) for s in ("top", "right")]; a.set_xlabel("frequency, Hz", color=SUB)
        if j == 0: a.set_ylabel("level, dB", color=SUB, fontsize=10.5); a.legend(frameon=False, fontsize=9.5, loc="lower left")
        for a in ax[:, j]: a.set_xscale("log"); a.set_xlim(300, 12700); a.set_xticks(X, ["300", "500", "1k", "2k", "4k", "8k", ""]); a.minorticks_off(); a.tick_params(colors=SUB, labelsize=9)
    fig.suptitle("White line: -6 dB. Dashed: 50 and 80 degrees. Orange: crossover", x=.012, ha="left", fontsize=11.5, color=SUB); fig.tight_layout(rect=(0, .045, 1, .985)); b = fig.add_axes([.33, .022, .34, .009]); fig.colorbar(z, cax=b, orientation="horizontal").set_label("dB relative to on axis", fontsize=9.5, color=SUB); fig.savefig(H / f"figures/{out}.png", dpi=90); plt.close(fig)


def sweep():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; R = [json.loads(l) for l in open(B.SWEEP)]; fig, a = plt.subplots(figsize=(10.5, 5.6), facecolor="white")
    for n, t, col, dy in (("B1_12p", "B1 with the 12-inch", BLUE, 0), ("tune_w2_1", "Tuned W2 with the 12-inch", ORANGE, 0), ("tune_w3_2S220", "Tuned W3, 12-inch at 220 mm", AQUA, 0), ("spk_lt_load", "Long-throat horn with the 10-inch", YELLOW, 0)):
        o = {}
        for r in R:
            if r["name"] == n and "error" not in r and r["travel"] <= .16 and r["score"] < 7.2: o[r["band"]] = min(o.get(r["band"], 99), r["score"])
        x = sorted(o); a.plot(x, [o[k] for k in x], color=col, lw=2.2, marker="o", ms=7, mec="white", mew=1.6, label=t)
    a.set_xscale("log"); a.set_xlim(330, 1280); a.set_xticks([350, 400, 450, 500, 600, 700, 830, 1000, 1200], ["350", "400", "450", "500", "600", "700", "830", "1000", "1200"]); a.minorticks_off(); a.set_ylim(7.2, 1.7); a.set_ylabel("system score, better is up", color=SUB); a.set_xlabel("crossover frequency, Hz. At each point slopes, EQ, delay and gain are the best ones found", color=SUB); a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True); [a.spines[s].set_visible(False) for s in ("top", "right")]
    for x, t in ((700, "HF1440 rated\nfrom here"), (833, "compared here\nuntil today")): a.axvline(x, color=SUB, lw=1, ls=(0, (4, 3))); a.text(x, 1.66, t, color=SUB, fontsize=9, va="bottom", ha="center")
    a.text(335, 6.95, "1.4-inch coaxial drivers (B&C DCX464, BMS 4594)\nare rated from 300 Hz", color=SUB, fontsize=9.5, va="bottom"); a.legend(frameon=False, fontsize=10, loc="upper right"); a.set_title("Every speaker is best with a crossover between 400 and 600 Hz", loc="left", fontsize=14, color=INK, pad=36); fig.tight_layout(); fig.savefig(H / "figures/system_sweep.png", dpi=100); plt.close(fig)


if __name__ == "__main__": sweep() if sys.argv[1] == "sweep" else maps(sys.argv[2], sys.argv[3:])
