"""One-inch throat-law trade, 250 Hz-18 kHz, native points only. White: -6 dB half-angle; dashed: 40 / 25 deg (target 80 x 50)."""
import numpy as np, matplotlib.pyplot as plt; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; A = ROOT/"runs/analysis"; OUT = Path(__file__).resolve().parents[1]/"figures"
ARMS = [("310ddd: fast V throat (k_v 1), Re z 0.16 at 900 Hz", [ROOT/"runs/20261214T175112Z-screen-310ddd/designs/2e92fec2ee09/response.npz", A/"reference_speaker_2026-12-14/hf16k_aperture_bandB/2e92fec2ee09/bands/B/response.npz"], 1.0),
        ("X04: slow V throat (k_v 3), Re z 0.21 at 900 Hz", [ROOT/"runs/20261215T050239Z-screen-5b5995/designs/40a696512195/response.npz", A/"crowex_1in_loading_2026-12-14/x04_bandB/40a696512195/bands/B/response.npz"], 1.0),
        ("X06: X04 with H wall 42 deg (no data above 12.7 kHz)", [ROOT/"runs/20261215T132440Z-screen-dd01b1/designs/a2e1dc63af98/response.npz"], 1.0)]
def half(S, a):
    pos = a >= 0; o = []
    for r in S:
        n = r[pos]-r[np.argmin(abs(a))]; aa = a[pos]; j = np.where(n < -6)[0]; o.append(aa[-1] if not len(j) else aa[j[0]-1]+(aa[j[0]]-aa[j[0]-1])*(-6-n[j[0]-1])/(n[j[0]]-n[j[0]-1]))
    return np.array(o)
fig, ax = plt.subplots(len(ARMS), 2, figsize=(11, 2.4*len(ARMS)), sharex=True, constrained_layout=True)
for r, (lab, ps, sc) in enumerate(ARMS):
    zs = [np.load(p) for p in ps]; f = np.concatenate([z["freqs_hz"] for z in zs])/sc; H = np.concatenate([z["spl_h_db"] for z in zs]); V = np.concatenate([z["spl_v_db"] for z in zs])
    f, k = np.unique(f, return_index=True); H, V = H[k], V[k]; a = zs[0]["h_angles_deg"]; pos = a >= 0
    for c, (S, t, nm) in enumerate(((H, 40, "H"), (V, 25, "V"))):
        n = S[:, pos]-S[:, [np.argmin(abs(a))]]; m = ax[r, c].pcolormesh(f, a[pos], np.clip(n, -24, 3).T, shading="nearest", cmap="turbo", vmin=-24, vmax=3)
        ax[r, c].plot(f, half(S, a), "w-", lw=1.6); ax[r, c].axhline(t, c="k", ls="--", lw=.8); ax[r, c].axvline(16000, c="0.4", ls=":", lw=.8)
        ax[r, c].set_xscale("log"); ax[r, c].set_xlim(250, 18500); ax[r, c].set_ylim(0, 90); ax[r, c].set_title(f"{lab} — {nm}", fontsize=8, loc="left"); ax[r, c].tick_params(labelsize=7)
fig.colorbar(m, ax=ax, shrink=.3, label="dB re on-axis"); fig.savefig(OUT/"onein_throat_trade.png", dpi=110); print("ok")
