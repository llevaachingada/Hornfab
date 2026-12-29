"""Why the up-and-down map has a null at the crossover, and what removes it. CPU only, under a minute, reads the solve bundle in the repo.

    python -B docs/evidence/vertical_null_2026-12-29/vertical_null.py            (prints all tables, writes vertical_null.json and vertical_null.png)

Input: complex pressure of horn and woofer, each alone, in the solved box (bundle two_way_solves_2026-12-29). No solver, no scoring change.
  cancellation = level of the sum minus the level the two would have without interference (10 log(|H|^2 + |W|^2)). 0 or +3 is fine, -20 is a null.
                 Read from 500 to 1600 Hz inside 30, 40 and 60 degrees up and down, plus the share of the 60-degree map that loses more than 6 dB.
  ideal filters = both ways flat on axis, Linkwitz-Riley slopes, in phase on axis (active DSP can come close). What is left is geometry.
  moved on paper = the woofer's phase shifted by k * d * sin(angle). Ignores that shadowing changes. Checked against real solves for 20 mm only."""
import io, json, sys, zipfile
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT)); B = ROOT / "docs/evidence/two_way_solves_2026-12-29"; C0 = 343.2; F = np.geomspace(450, 1900, 110)


def load(name):
    z = zipfile.ZipFile(B / f"{name}.zip"); get = lambda e: z.read(next(n for n in z.namelist() if n.endswith(e))); d = np.load(io.BytesIO(get("case/fields.npz"))); c = json.loads(get("case/case.json")); f, a, p = d["freqs_hz"].astype(float), d["angles_deg"].astype(float), d["pressure"][:, :, 1].conj()     # conj: the project's sign convention
    o = int(np.argmin(abs(a))); k = 2 * np.pi * f / C0; sg = min((1, -1), key=lambda s: abs(np.diff(np.unwrap(np.angle(p[:, 1, o] * np.exp(-1j * s * k * 10))))).sum())
    def fine(x): y = x * np.exp(-1j * sg * k * 10)[:, None]; m, ph = np.log(abs(y)), np.unwrap(np.angle(y), axis=0); return np.exp(np.array([np.interp(np.log(F), np.log(f), q) for q in m.T]).T + 1j * np.array([np.interp(F, f, q) for q in ph.T]).T)
    return dict(name=name, a=a, o=o, H=fine(p[:, 0]), W=fine(p[:, 1]), sg=sg, spacing=round(c["pose"]["dy_mm"] - c["cone_center_m"][1] * 1e3))


def ideal(q, fx, order, closer_mm=0.):
    r = (F / fx) ** order; k = 2 * np.pi * F / C0; H = q["H"] / q["H"][:, [q["o"]]] * (r / (1 + r))[:, None]; return H, q["W"] / q["W"][:, [q["o"]]] * (1 / (1 + r))[:, None] * np.exp(-1j * q["sg"] * closer_mm / 1e3 * k[:, None] * np.sin(np.radians(q["a"])))


def with_filters(q, x):
    """a stored crossover of the project search"""
    from hornlab_search.meh import dsp
    n = lambda s: int(s[2:]); k = int(np.argmin(abs(F - x["fref"]))); o = q["o"]; return q["H"] / abs(q["H"][k, o]) * (dsp.lr(F, x["fh"], n(x["sh"]), "hp") * 10 ** (x["gain"] / 20))[:, None], q["W"] / abs(q["W"][k, o]) * (dsp.lr(F, x["fw"], n(x["sw"]), "lp") * x["pol"] * np.exp(-2j * np.pi * F * x["delay"] * 1e-3))[:, None]


def plain_filters(q, fx, order):
    """ordinary LR filters, one gain, delay and polarity, chosen for phase match on axis (no EQ, no FIR)"""
    best = None
    for pol in (1., -1.):
        for d0 in np.arange(-1.2, 1.21, .4):
            mk = lambda v: dict(fh=fx * np.clip(v[0], .6, 1.6), fw=fx * np.clip(v[1], .6, 1.6), gain=v[2], delay=v[3], pol=pol, fref=fx, sh=f"LR{order}", sw=f"LR{order}")
            def cost(v): H, W = (y[:, q["o"]] for y in with_filters(q, mk(v))); r = 20 * np.log10(abs(H / W)); w = np.exp(-(r / 8) ** 2); return float((w * np.angle(H / W) ** 2).sum() / w.sum()) + (r[int(np.argmin(abs(F - fx)))] / 4) ** 2 + 5 * max(0, abs(v[0] - 1.1) - .5) + 5 * max(0, abs(v[1] - 1.1) - .5)
            m = minimize(cost, [1., 1., 0., d0], method="Nelder-Mead", options=dict(maxiter=250))
            if best is None or m.fun < best[0]: best = m.fun, mk(m.x)
    return best[1]


def read(q, HW):
    H, W = HW; X = 20 * np.log10(abs(H + W) + 1e-9) - 10 * np.log10(abs(H) ** 2 + abs(W) ** 2); m = (F >= 500) & (F <= 1600); a = abs(q["a"]); return [round(float(X[m][:, a <= w].min()), 1) for w in (30, 40, 60)] + [round(100 * float((X[m][:, a <= 60] < -6).mean()), 1)]


def stored(name):
    z = zipfile.ZipFile(B / "shared/tables.zip"); L = [json.loads(l) for l in z.read(next(n for n in z.namelist() if n.endswith("two_way_six_2026-12-29/results.ndjson"))).decode().splitlines()]; e = next(e for e in L if e["name"] == name); return min((x for x in e["xo"] if x["fx"] < 900), key=lambda x: x["L_nom"])


def main():
    out = {}; S = {n: load(p) for n, p in dict(W2="tune/w2_1", W1="tune/w1_3h", W3="tune/w3_2", W3_10="step2/W3_10w").items()}; say = lambda k, v: (out.__setitem__(k, v), print(f"{k:66s} {v}"))
    print("cancellation dB inside 30 / 40 / 60 degrees, % of the map losing more than 6 dB")
    for n, t in (("W2", "tune_w2_1"), ("W1", "tune_w1_3h"), ("W3", "tune_w3_2")): x = stored(t); say(f"{n} {S[n]['spacing']} mm, project crossover {x['fx']:.0f} Hz {x['sh']}/{x['sw']}", read(S[n], with_filters(S[n], x)))
    for n, fx, r in (("W2", 833, 4), ("W2", 833, 8), ("W3", 833, 8), ("W3", 750, 8), ("W3", 700, 8)): x = plain_filters(S[n], fx, r); say(f"{n} {S[n]['spacing']} mm, ordinary filters {fx} Hz LR{r}", read(S[n], with_filters(S[n], x)))
    for n in S:
        for fx in (700, 750, 833):
            for r in (4, 8):
                for mm in [m for m in (250, 220, 200, 190, 180, 160) if m <= S[n]["spacing"]]: say(f"{n} ideal {fx} Hz LR{r}, {mm} mm{'' if mm == S[n]['spacing'] else ' on paper'}", read(S[n], ideal(S[n], fx, r, S[n]["spacing"] - mm)))
    a, b = load("step1/spk_long_throat"), load("step1/spk_long_S240")
    for fx in (700, 833): say(f"check, 10-inch {fx} Hz LR8: solved at 240 mm", read(b, ideal(b, fx, 8))); say(f"check, 10-inch {fx} Hz LR8: solved at 220 mm", read(a, ideal(a, fx, 8))); say(f"check, 10-inch {fx} Hz LR8: 240 moved to 220 on paper", read(b, ideal(b, fx, 8, 20)))
    (HERE / "vertical_null.json").write_text(json.dumps(out, indent=1) + "\n"); figure(S)


def figure(S):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    P = [("Today: W2, 250 mm, 833 Hz", "solved", S["W2"], with_filters(S["W2"], stored("tune_w2_1")), 833), ("Same speaker, better crossover:\nboth ways 48 dB/octave, in phase", "calculated from the solve", S["W2"], ideal(S["W2"], 833, 8), 833), ("W3 (1.4-inch), 250 mm,\ncrossover at 700 Hz", "calculated from the solve", S["W3"], ideal(S["W3"], 700, 8), 700), ("W3 (1.4-inch), 180 mm,\ncrossover at 700 Hz", "predicted, woofer moved on paper", S["W3"], ideal(S["W3"], 700, 8, 70), 700)]
    fig, ax = plt.subplots(1, 4, figsize=(15, 4.9), sharey=True, constrained_layout=True)
    for x, (t, l, q, (H, W), fx) in zip(ax, P):
        T = 20 * np.log10(abs(H + W) + 1e-9); T -= T[:, [q["o"]]]; m = x.contourf(F, q["a"], np.clip(T, -30, 3).T, levels=[-30, -24, -18, -12, -9, -6, -3, 3], cmap="viridis"); x.contour(F, q["a"], T.T, levels=[-6], colors="w", linewidths=1.8, linestyles="solid"); x.axvline(fx, color="#ff7b3a", lw=1.8); x.set(xscale="log", xlim=(450, 1900), ylim=(-75, 75), yticks=range(-60, 61, 20)); x.set_xticks([500, 700, 1000, 1500]); x.set_xticklabels(["500", "700", "1k", "1.5k"]); x.minorticks_off(); x.set_title(t, fontsize=11.5, loc="left"); x.set_xlabel(f"frequency, Hz\n({l})", fontsize=10)
    ax[0].set_ylabel("up and down, degrees off axis"); fig.colorbar(m, ax=ax, label="dB relative to on axis", shrink=.9, pad=.01); fig.suptitle("The up-and-down null. White line: -6 dB. Orange: crossover", x=.01, ha="left", fontsize=14); fig.savefig(HERE / "vertical_null.png", dpi=150)


if __name__ == "__main__": main()
