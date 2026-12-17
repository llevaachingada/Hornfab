"""Shortlist directivity sheet: normalised H and V maps (0-90 deg, symmetric quarter solves) from stored responses, main grid (to 8 kHz) joined with the
stored f1 HF bands (8-18 kHz, legacy source) where they exist. White line: -6 dB half-angle. Dashed: owner target half-angles 40 (H) / 25 (V).
Horn-level, ideal source, standalone. S3's horn is plotted at its stored scale; the one-inch variant is a similarity scaling and is not shown."""
import json, numpy as np, matplotlib.pyplot as plt; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1]/"figures"; OUT.mkdir(exist_ok=True)
HF = ROOT/"runs/analysis/senior_review_2026-12-14/hf/f1"
ROWS = [("S1", "dd78be3866b6", "runs/smoke_speaker_v1d/20261214T183530Z-screen-1e4445/designs/dd78be3866b6"),
        ("S2", "e914a2d42736", "runs/20261214T164111Z-verify-a058b7/designs/e914a2d42736"),
        ("S2 alt", "cc281ea5e199", "runs/20261211T144842Z-screen-f95f7c/designs/cc281ea5e199"),
        ("S3 (stored scale)", "4f9521493af3", "runs/senior_verify_2026-12-14/4f9521493af3/designs/4f9521493af3"),
        ("S4", "f9e06f122c15", "runs/20261211T015220Z-screen-0b19f9/verify/designs/f9e06f122c15"),
        ("S4 alt", "c9c87b86c8b7", "runs/20261209T204746Z-screen-fad467/designs/c9c87b86c8b7"),
        ("S5", "b8675f98dee6", "runs/20261212T033943Z-screen-e1d1be/verify/designs/b8675f98dee6"),
        ("Ref", "7432736f593c", "runs/optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo/designs/7432736f593c")]
def load(path, hid):
    parts = [np.load(ROOT/path/"response.npz")] + [np.load(HF/hid/"bands"/b/"response.npz") for b in "AB" if (HF/hid/"bands"/b/"response.npz").exists()]
    f = np.concatenate([p["freqs_hz"] for p in parts]); H = np.concatenate([p["spl_h_db"] for p in parts]); V = np.concatenate([p["spl_v_db"] for p in parts])
    f, k = np.unique(f, return_index=True); a = parts[0]["h_angles_deg"]; return f, H[k], V[k], a, f.max() > 8500
def half(S, a):
    pos = a >= 0; out = []
    for row in S:
        n = row[pos] - row[np.argmin(abs(a))]; aa = a[pos]; j = np.where(n < -6)[0]; out.append(aa[-1] if not len(j) else aa[j[0]-1] + (aa[j[0]]-aa[j[0]-1])*(-6-n[j[0]-1])/(n[j[0]]-n[j[0]-1]))
    return np.array(out)
fig, ax = plt.subplots(len(ROWS), 2, figsize=(11, 2.3*len(ROWS)), sharex=True, constrained_layout=True)
for r, (lab, hid, path) in enumerate(ROWS):
    f, H, V, a, hf = load(path, hid); pos = a >= 0
    for c, (S, tgt, nm) in enumerate(((H, 40, "H"), (V, 25, "V"))):
        n = S[:, pos] - S[:, [np.argmin(abs(a))]]; m = ax[r, c].pcolormesh(f, a[pos], np.clip(n, -24, 3).T, shading="nearest", cmap="turbo", vmin=-24, vmax=3)
        ax[r, c].plot(f, half(S, a), "w-", lw=1.6); ax[r, c].axhline(tgt, color="k", ls="--", lw=.8); ax[r, c].axvline(12700, color="0.4", ls=":", lw=.8)
        ax[r, c].set_xscale("log"); ax[r, c].set_ylim(0, 90); ax[r, c].set_xlim(250, 18000)
        ax[r, c].set_title(f"{lab}  {hid}  {nm}{'' if hf else '  (no stored HF above 8 kHz)'}", fontsize=8, loc="left"); ax[r, c].set_ylabel("deg", fontsize=7); ax[r, c].tick_params(labelsize=7)
for c in (0, 1): ax[-1, c].set_xlabel("Hz")
fig.colorbar(m, ax=ax, shrink=.3, label="dB re on-axis")
fig.savefig(OUT/"shortlist_directivity.png", dpi=110); print("wrote", OUT/"shortlist_directivity.png")
