"""How good can the handover get with THIS surface, whatever the filter? At every frequency the best level and phase between horn and woofer is taken freely, one pair for both planes. What is left is the surface's own limit: use it to judge a shape before any crossover is tuned.
perfect_filter.py OUT.csv OUT.png DIR [DIR ...]
Goal pattern per plane: the horn's own beam, mean of 2 to 4 kHz, made symmetric. Error = rms difference in dB within 60 degrees, both patterns cut off at -15 dB. Research measure, not a score in force."""
import sys, csv; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; import blend as B
FLOOR = -15.; G = np.r_[-80, np.arange(-26, 14.1, 1.)]; PH = np.radians(np.arange(-180, 180, 10.)); RATIO = ((10**(G/20))[:, None]*np.exp(1j*PH)[None]).ravel(); BANDS = {"800-1000": (800, 1000), "1000-1500": (1000, 1500), "1500-2000": (1500, 2000)}
def goal(s, q): k = s.f >= 2000; m = (20*np.log10(abs(s.H[q][k])/abs(s.H[q][k][:, [s.i0]]))).mean(0); return np.maximum((m+m[::-1])/2, FLOOR)
def limit(s, lo=500., hi=2300.):
    """rows: f, error H and V of the horn alone, error H and V of the best mix, woofer level (dB) and phase (deg) re the horn on the axis"""
    z = abs(s.a) <= 60.01; g = [goal(s, q) for q in (0, 1)]; o = []
    for k in np.flatnonzero((s.f >= lo) & (s.f <= hi)):
        e = []
        for q in (0, 1): P = s.H[q][k]/s.H[q][k, s.i0]+RATIO[:, None]*(s.W[q][k]/s.W[q][k, s.i0]); L = 20*np.log10(abs(P)/abs(P[:, [s.i0]])+1e-9); e.append(np.sqrt(((np.maximum(L, FLOOR)-g[q])[:, z]**2).mean(1)))
        loss = 20*np.log10((1+abs(RATIO))/abs(1+RATIO)); j = int(np.argmin(np.hypot(*e)/2**.5+2*np.maximum(loss-2, 0))); o.append((s.f[k], e[0][0], e[1][0], e[0][j], e[1][j], 20*np.log10(abs(RATIO[j])), np.degrees(np.angle(RATIO[j]))))
    return np.array(o)
def table(D):
    T = []
    for d in D:
        s = B.Shape(d); o = limit(s); r = dict(shape=s.name)
        for n, (a, b) in BANDS.items(): k = (o[:, 0] >= a) & (o[:, 0] < b*1.001); r.update({f"H horn alone {n}": round(o[k, 1].mean(), 2), f"V horn alone {n}": round(o[k, 2].mean(), 2), f"H best {n}": round(o[k, 3].mean(), 2), f"V best {n}": round(o[k, 4].mean(), 2)})
        T.append((r, o))
    return T
if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from isobars import NAMES
    T = table(sys.argv[3:]); w = csv.DictWriter(open(sys.argv[1], "w", newline=""), T[0][0].keys()); w.writeheader(); [w.writerow(r) for r, _ in T]; [print(r) for r, _ in T]
    C = ["#2a78d6", "#eb6834", "#1baa78", "#eda100", "#e87ba4", "#4a3aa7"]; F, A = plt.subplots(1, 2, figsize=(13, 4.9), layout="constrained", sharey=True)
    for ax, t, i in ((A[0], "Up and down", 4), (A[1], "Side to side", 3)):
        for (r, o), c in zip(T, C): ax.plot(o[:, 0], o[:, i], color=c, lw=2, label=NAMES.get(r["shape"], r["shape"]).split("  ")[-1])
        o = T[0][1]; ax.plot(o[:, 0], o[:, i-2], color="#888", lw=1.6, ls="--", label="horn alone, no woofer"); ax.set_xscale("log"); ax.set_xticks([500, 700, 1000, 1500, 2000]); ax.set_xticklabels(["500", "700", "1k", "1.5k", "2k"]); ax.minorticks_off(); ax.set_xlim(500, 2300); ax.set_ylim(0, 8); ax.set_title(t, loc="left", fontweight="bold"); ax.set_xlabel("Hz"); ax.axvspan(900, 1500, color="#f3efe4", zorder=0); [ax.spines[k].set_visible(False) for k in ("top", "right")]; ax.grid(axis="y", color="#ddd", lw=.7)
    A[0].set_ylabel("dB off the goal pattern (lower is better)"); A[0].legend(frameon=False, fontsize=9); F.suptitle("What is left with a perfect filter: the surface's own limit. Goal: the horn's own beam at 2 to 4 kHz. Simulated", fontsize=11); F.savefig(sys.argv[2], dpi=120)
