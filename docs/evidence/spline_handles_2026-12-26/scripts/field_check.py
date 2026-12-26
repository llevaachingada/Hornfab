"""field_check.py HOST_DESIGN_DIR BEST_DESIGN_DIR [--png OUT]: what the score cannot see (diagonal, on-axis, DI, rear)."""
import argparse, json
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("host"); ap.add_argument("best"); ap.add_argument("--png"); a = ap.parse_args()
def get(d):
    z = np.load(Path(d) / "response.npz", allow_pickle=True); m = json.loads((Path(d) / "metrics.json").read_text()); return z, m
def cut(z, phi):
    """dB re axis along azimuth phi, 0-90 degrees off axis, nearest balloon directions interpolated"""
    from scipy.interpolate import LinearNDInterpolator
    d = z["balloon_dirs"]
    th = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); ph = np.degrees(np.arctan2(np.abs(d[:, 1]), np.abs(d[:, 0])))
    k = th <= 95; x = np.c_[th * np.cos(np.radians(ph)), th * np.sin(np.radians(ph))][k]
    t = np.arange(0, 91, 1.0); q = np.c_[t * np.cos(np.radians(min(phi, 89.9))), t * np.sin(np.radians(min(phi, 89.9)))]
    _, u = np.unique(np.round(x, 6), axis=0, return_index=True)
    s = np.array([LinearNDInterpolator(x[u], row[k][u])(q) for row in z["spl_balloon_db"]]); return t, s - s[:, :1]
def width(t, s):
    out = []
    for r in s:
        i = np.flatnonzero(r < -6); out.append(np.nan if not len(i) else 2 * np.interp(6, [-r[i[0] - 1], -r[i[0]]], [t[i[0] - 1], t[i[0]]]))
    return np.array(out)
R = {}
for n, d in (("host", a.host), ("best", a.best)):
    z, m = get(d); f = z["freqs_hz"]; R[n] = {"f": f, "di": np.array(m["di_db"]), "ax": np.array(m["on_axis_db"]), "zr": z["z_throat"]}
    for phi in (0, 30, 45, 60, 90):
        t, s = cut(z, phi)
        if phi in (0, 90):                          # the solved principal cuts, not interpolated
            p = "h" if phi == 0 else "v"; x = z[f"{p}_angles_deg"]; s = np.array([np.interp(t, x, row) for row in z[f"spl_{p}_db"]]); s = s - s[:, :1]
        R[n][phi] = width(t, s); R[n][f"s{phi}"] = s
f = R["host"]["f"]; k = f >= 1500; ki = np.flatnonzero(k)[:: max(1, int(k.sum() // 16))]
print("Hz      " + " ".join(f"{x:6.0f}" for x in f[ki]))
for n in ("host", "best"):
    for phi in (0, 45, 90): print(f"{n} {phi:2d}deg " + " ".join(f"{x:6.0f}" for x in R[n][phi][ki]))
    print(f"{n} DI    " + " ".join(f"{x:6.1f}" for x in R[n]["di"][ki])); print(f"{n} axis  " + " ".join(f"{x:6.1f}" for x in (R[n]["ax"] - R[n]["ax"][f >= 1500][0])[ki]))
    print(f"{n} hump  " + " ".join(f"{max(np.nanmax(R[n][f's{p}'][i][:20]) for p in (0,45,90)):6.1f}" for i in ki) + "  (loudest off-axis within 20 deg, dB over axis)")
lz = (f > 700) & (f < 13000)
for n in ("host", "best"):
    z = R[n]["zr"][lz]; g = np.abs((z - 1) / (z + 1)); print(n, "Re z min %.2f max %.2f, |reflection| mean %.2f max %.2f" % (z.real.min(), z.real.max(), g.mean(), g.max()))
    for phi in (0, 30, 45, 60, 90):
        b = R[n][phi][(f >= 1600) & (f <= 12800)]; print(f"   {phi:2d} deg: mean {np.nanmean(b):.1f} sd {np.nanstd(b):.1f} min {np.nanmin(b):.0f} max {np.nanmax(b):.0f}")
if a.png:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True, sharey=True)
    for i, n in enumerate(("host", "best")):
        for j, (phi, l) in enumerate(((0, "horizontal"), (45, "45 degrees"), (90, "vertical"))):
            c = ax[i, j].contourf(f, t, R[n][f"s{phi}"].T, levels=[-30, -24, -18, -15, -12, -9, -6, -3, 0, 3, 6], cmap="viridis", extend="both")
            ax[i, j].contour(f, t, R[n][f"s{phi}"].T, levels=[-6], colors="w", linewidths=1.5); ax[i, j].set(xscale="log", xlim=(800, f.max()), title=f"{n}, {l}")
            ax[i, j].set_xticks([1000, 2000, 4000, 8000, 12700], ["1k", "2k", "4k", "8k", "12.7k"]); ax[i, j].minorticks_off()
    for x in ax[:, 0]: x.set_ylabel("degrees off axis")
    fig.colorbar(c, ax=ax, label="dB relative to axis (white line = -6 dB)"); fig.savefig(a.png, dpi=120)
