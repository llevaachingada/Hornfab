import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from handoff_cma import *; import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = Path(__file__).resolve().parents[1]; D = pd.read_csv(R/"data/handoff/scaled_replay.csv"); B = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
def wof(c): z = np.load(B/c/"case/fields.npz", allow_pickle=True); k = list(z["channel_tags"]).index(3); return z["freqs_hz"], width(z["freqs_hz"], z["angles_deg"], 20*np.log10(abs(z["pressure"][:, k, 0])+1e-12))
H = [("X08 (best so far), 481 x 305 mm", ROOT/"runs/20261216T020641Z-screen-3b8eca/designs/570524569ede", 1., "#8a8f98")]
for h, n, c in (("dfd40d0bea35", "Pinched, 50° vertical, 305 x 226 mm", "#1f77b4"), ("14ee2e80052b", "Pinched, 60° vertical, 282 x 228 mm", "#d95f02")): e = D[D.hash == h].iloc[0]; H.append((n, ROOT/"runs"/e.run/"designs"/h, e.s, c))
fig, ax = plt.subplots(1, 3, figsize=(17, 5.2), dpi=130)
for n, d, s, c in H:
    z = np.load(d/"response.npz"); f = z["freqs_hz"]/s
    ax[0].plot(f, width(f, z["h_angles_deg"], z["spl_h_db"]), color=c, lw=2.2, label=n); ax[1].plot(f, width(f, z["v_angles_deg"], z["spl_v_db"]), color=c, lw=2.2, label=n); ax[2].plot(f, np.real(z["z_throat"]), color=c, lw=2.2, label=n)
for c, n, l in (("sloop_0002", "10-inch woofer in box", "--"), ("sloop_0004", "12-inch woofer in box", ":")): f, w = wof(c); k = f < 1700; ax[0].plot(f[k], w[k], "k"+l, lw=1.8, label=n)
ax[0].axhspan(75, 85, xmin=0, color="#2a9d8f", alpha=.13); ax[1].axhspan(45, 55, color="#1f77b4", alpha=.10); ax[1].axhspan(55, 65, color="#d95f02", alpha=.10)
for a, t in zip(ax, ("Horizontal -6 dB width (deg)", "Vertical -6 dB width (deg)", "Throat loading, Re z (1 = fully loaded)")):
    a.set_xscale("log"); a.set_xlim(500, 13000); a.set_xticks([500, 800, 1200, 2000, 4000, 8000, 12700]); a.set_xticklabels(["500", "800", "1.2k", "2k", "4k", "8k", "12.7k"]); a.minorticks_off(); a.grid(alpha=.25); a.set_title(t, loc="left", fontsize=12); a.axvspan(784, 980, color="#999", alpha=.15)
ax[0].set_ylim(40, 185); ax[1].set_ylim(30, 185); ax[2].set_ylim(0, 1.6); ax[2].axhline(.5, color="#444", lw=1, ls="--"); ax[0].legend(fontsize=9, loc="upper right", frameon=False)
fig.text(.01, .01, "Grey band: crossover region. Pinched horns are exact 1-inch scalings of solved 36 mm horns and stop near 11.3 kHz; true-size solves are running.", fontsize=9, color="#444"); fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(R/"figures/pinched_vs_x08_handoff.png")
for n, d, s, c in H: z = np.load(d/"response.npz"); f = z["freqs_hz"]/s; q = np.real(z["z_throat"]); print(n, "Re z", {k: round(float(np.interp(np.log(k), np.log(f), q)), 2) for k in (830, 900, 1000, 1200, 1500, 2000)})
