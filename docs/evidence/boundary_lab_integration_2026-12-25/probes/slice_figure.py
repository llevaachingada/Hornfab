"""PROBE figure. Side slice through a whole speaker, sampled by Boundary Lab's own `blab results plane` from its coupled solve."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, meshio, numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
out, run = Path(sys.argv[1]), Path(sys.argv[2]); mode = sys.argv[4] if len(sys.argv) > 4 else "spl"
m = json.loads((run / "manifest.json").read_text()); proj = json.loads((run / m["project_file"]).read_text())["physical_system"]; shift = {x["id"]: np.array(x.get("translation_m") or [0, 0, 0]) for x in proj["meshes"]}
segs = []
for x in m["meshes"]:
    g = meshio.read(x["file"]); p = g.points * 1.0 + shift[x["id"]]; tri = [c.data for c in g.cells if c.type == "triangle"]
    for t in np.vstack(tri):
        q = p[t]; s = q[:, 0]; pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if s[i] * s[j] < 0: k = s[i] / (s[i] - s[j]); pts.append(q[i] + k * (q[j] - q[i]))
            elif s[i] == 0: pts.append(q[i])
        if len(pts) >= 2 and np.linalg.norm(pts[0] - pts[1]) > 1e-9: segs.append([(pts[0][2], pts[0][1]), (pts[1][2], pts[1][1])])
seq = LinearSegmentedColormap.from_list("teal", ["#f4f9fa", "#cfe6e9", "#93c6cc", "#4f9fa9", "#0d6e7a", "#083f47"]); div = LinearSegmentedColormap.from_list("div", ["#7a4a1a", "#c08a50", "#eceff0", "#4f9fa9", "#08505a"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#a9b4bb", "text.color": "#15202a", "axes.labelcolor": "#5a6873", "xtick.color": "#5a6873", "ytick.color": "#5a6873"})
fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.35), constrained_layout=True)
for ax, (hz, title, note) in zip(axes, ((370, "Woofer playing, 370 Hz", "Boundary Lab sees the standing wave trapped inside the box"), (1200, "Horn playing, 1200 Hz", "the waves leaving the HornFab horn, box shadow included"))):
    d = json.loads((out / f"plane_{hz}.json").read_text()); f = d["fields"]; ny, nx = d["shape_yx"]; pts = np.array(f["points_m"], float); Z, Y = pts[:, 2].reshape(ny, nx), pts[:, 1].reshape(ny, nx)
    num = lambda v: np.array([np.nan if a is None else a for a in v], float).reshape(ny, nx)
    if mode == "spl":
        v = num(f["spl_db"]); top = np.nanpercentile(v, 99.5); im = ax.pcolormesh(Z, Y, v, cmap=seq, vmin=top - 60, vmax=top, shading="gouraud", rasterized=True); label = "sound level, dB"
    else:
        pr = num(f["pressure_pa"]["real"]) + 1j * num(f["pressure_pa"]["imag"]); a = np.abs(pr); s = pr * np.exp(-1j * np.angle(pr.ravel()[np.nanargmax(a)])); v = np.sign(s.real) * np.abs(s.real) ** 0.4; lim = np.nanpercentile(np.abs(v), 99.7); im = ax.pcolormesh(Z, Y, v, cmap=div, vmin=-lim, vmax=lim, shading="gouraud", rasterized=True); label = "pressure, push / pull (compressed scale)"
    ax.add_collection(LineCollection(segs, colors="#15202a", linewidths=1.1)); ax.set_aspect("equal"); ax.set_xlim(Z.min(), Z.max()); ax.set_ylim(Y.min(), Y.max()); ax.set_xlabel("metres in front of the baffle"); ax.set_title(f"{title}\n{note}", fontsize=10.5, loc="left", color="#15202a", linespacing=1.4)
axes[0].set_ylabel("metres, up")
from matplotlib.patches import Patch
if mode != "spl": axes[1].legend(handles=[Patch(color="#4f9fa9", label="air pushed together"), Patch(color="#c08a50", label="air pulled apart")], loc="lower right", frameon=True, facecolor="#ffffff", edgecolor="#a9b4bb", framealpha=0.94, fontsize=8.5)
fig.savefig(sys.argv[3], dpi=200, facecolor="#ffffff")
