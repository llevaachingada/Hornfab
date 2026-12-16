"""Comparative normalised H/V maps 250 Hz-18 kHz (native points only, joined across main response and HF bands). White: -6 dB half-angle; dashed: 40 / 25 deg."""
import numpy as np, matplotlib.pyplot as plt; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; A = ROOT/"runs/analysis"; OUT = Path(__file__).resolve().parents[1]/"figures"
ARMS = [("36 mm exit (S00 / 7432), matched", [ROOT/"runs/20261214T174608Z-screen-e27674/designs/2e92fec2ee09/response.npz"] + [ROOT/f"runs/analysis/senior_review_2026-12-14/hf/f1/7432736f593c/bands/{b}/response.npz" for b in "AB"], 1.0),
        ("25.4 mm exit (310ddd), matched", [ROOT/"runs/20261214T175112Z-screen-310ddd/designs/2e92fec2ee09/response.npz", A/"reference_speaker_2026-12-14/hf16k_aperture_bandB/2e92fec2ee09/bands/B/response.npz"], 1.0),
        ("X05 actual 1 in (kh2 kv4 ah42)", [ROOT/"runs/20261215T050407Z-screen-585c3b/designs/1ee25749aa88/response.npz"], 1.0),
        ("4f95 similarity (36 mm solve read at f/0.706)", [ROOT/"runs/20261215T050537Z-screen-905857/designs/4f9521493af3/response.npz"], 25.4/36)]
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
fig.colorbar(m, ax=ax, shrink=.3, label="dB re on-axis"); fig.savefig(OUT/"aperture_matched_polars.png", dpi=110); print("ok")
