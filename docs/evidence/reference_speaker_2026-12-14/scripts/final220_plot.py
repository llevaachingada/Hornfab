"""Official-gate confirmation of the overall winners and the comparison figure (combined speaker, shared EQ applied, ideal sources)."""
from best220 import *; import matplotlib.pyplot as plt
G = pd.read_csv(OUT/"gate_table.csv"); G = G[(G.window == "own") & (G.budget == "A")]; W = pd.read_csv(OUT/"final_valid.csv")
def gate_p(n, fc): r = G[(G["case"] == n) & (G.fc == fc)].iloc[0]; return dict(fh=float(fc), fw=float(fc), sh=r.slope, sw=r.slope, pol=POL[r.slope], fref=float(fc), delay=r.delay, gain=r.gain)
def win_p(n, fx): r = W[(W["case"] == n) & (W.fx_target == fx)].iloc[0]; return {k: r[k] for k in ("fh", "fw", "sh", "sw", "pol", "fref", "delay", "gain")}
if __name__ == "__main__":
    C = {n: Best(str(MAIN[n])) for n in ("X04 220/+80", "X08 220/+80", "X04 nominal", "dd78 10in compact")}; rows = []
    for n in C:
        for fx in (800, 850, 900, 1000):
            if not len(W[(W["case"] == n) & (W.fx_target == fx)]): continue
            p = win_p(n, fx); d = row(C[n], p); ok, w = C[n].official(p, d["fx"]); rows.append(dict(case=n, fx=d["fx"], official_pass=ok, seated=w[0], ripple=w[1], drop=w[2], L_mean=d["L_mean"], dip_nom=d["sym_nom"], dip_tol=d["sym_tol"], limit_f=d["sym_f"], limit_deg=d["sym_deg"], phase=d["phase_at_fx"], travel_mm=d["travel_mm"]))
    T = pd.DataFrame(rows); T.to_csv(OUT/"winners_official.csv", index=False); print(T.round(2).to_string(index=False))
    P = [("X04, matched LR8 at 900 (gate-first, misses)", "X04 220/+80", gate_p("X04 220/+80", 900)), ("X08, matched LR8 at 900 (gate-first, passes)", "X08 220/+80", gate_p("X08 220/+80", 900)), ("X08, gentle horn / steep woofer, 882 Hz", "X08 220/+80", win_p("X08 220/+80", 900)), ("X08, gentle horn / steep woofer, 833 Hz", "X08 220/+80", win_p("X08 220/+80", 850))]
    fig, ax = plt.subplots(3, 4, figsize=(17, 9), constrained_layout=True, sharex=True)
    for j, (lab, n, p) in enumerate(P):
        c = C[n]; h, w = c.filt(p, c.f); t = c.H*h[:, None]+c.W*w[:, None]; q = c.curves(p, np.zeros(1), np.zeros(1)); e = c.eq(q["lw"]); L, tt = c.L(p); on = 20*np.log10(abs(t[:, c.on]))
        for i, (ids, nm, lim) in enumerate(((c.allv, "vertical (+ = up)", 60), (c.allh, "horizontal", 90))):
            k = abs(c.deg) <= lim; m = 20*np.log10(abs(t[:, ids[k]]))-on[:, None]; im = ax[i, j].pcolormesh(c.f, c.deg[k], np.clip(m, -24, 3).T, shading="nearest", cmap="turbo", vmin=-24, vmax=3); ax[i, j].contour(c.f, c.deg[k], m.T, levels=[-6], colors="w", linewidths=1.4)
            for a in ((-20, 20) if i == 0 else (-40, 40)): ax[i, j].axhline(a, c="k", ls="--", lw=.7)
            ax[i, j].set_ylabel(nm+", deg" if j == 0 else "")
        ax[0, j].set_title(f"{lab}\nL_spk {tt.mean():.2f} (lower is better)", fontsize=10); F_ = c.F; z = F_ <= 8000; pir = 10*np.log10(.12*10**(q["lw"]/10)+.44*10**(q["er"]/10)+.44*10**(q["sp"]/10)); b = np.mean((q["lw"]+e)[0][(F_ > 500) & (F_ < 4000)])
        for y, l, s in ((q["on"], "on axis", "-"), (q["lw"], "listening window", "-"), (pir, "predicted in-room", "-")): ax[2, j].plot(F_[z], (y+e)[0][z]-b, s, label=l, lw=1.8)
        ax[2, j].set_ylim(-12, 5); ax[2, j].grid(alpha=.3, which="both"); ax[2, j].set_xscale("log"); ax[2, j].set_xlim(300, 4000); ax[2, j].set_xticks([300, 500, 1000, 2000, 4000]); ax[2, j].set_xticklabels(["300", "500", "1k", "2k", "4k"]); ax[2, j].minorticks_off(); ax[2, j].set_xlabel("Hz"); ax[2, j].set_ylabel("dB, after shared EQ" if j == 0 else "")
    ax[2, 0].legend(fontsize=9, loc="lower left"); fig.colorbar(im, ax=ax[:2], shrink=.6, label="dB re on-axis"); fig.savefig(Path(__file__).resolve().parents[1]/"figures/xo220_overall.png", dpi=100)
