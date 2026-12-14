"""Summary table and figures for the 1-inch study. CPU, stored responses and CPU meshes only."""
import sys, json; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from proxy import *; import scaled_hf as S, numpy as np, meshio, yaml
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FIG = Path(__file__).resolve().parents[1]/"figures"; W = ROOT/"runs/analysis/crowex_1in_2026-12-14/mesh"
def get(h):
    if h == "crowe": return S.load(ROOT/"runs/20261214T173425Z-screen-12ddf7/designs/2e92fec2ee09/response.npz"), 1.0
    if h == "crowe36": return S.load(ROOT/"runs/20261214T174608Z-screen-e27674/designs"/next((ROOT/"runs/20261214T174608Z-screen-e27674/designs").iterdir()).name/"response.npz"), 1.0
    if h == "884b10da3d16":
        r = S.load(ROOT/"runs/20261201T052731Z-screen-536421/designs/884b10da3d16/response.npz"); q = S.load(ROOT/"runs/20261201T152553Z-screen-0448bf/designs/884b10da3d16/response.npz")
        a, b = r.freqs_hz <= 8000.1, q.freqs_hz > 8000.1
        return S.NS(h_angles_deg=r.h_angles_deg, v_angles_deg=r.v_angles_deg, **{k: np.concatenate([getattr(r,k)[a], getattr(q,k)[b]]) for k in ("freqs_hz","spl_h_db","spl_v_db","z_throat")}), 12.7/18
    if h == "4f9521493af3": return S.joined(h)[0], 12.7/18
    p = S.F[(S.F.id == h)&(S.F.fmin < 600)].iloc[-1].path; return S.load(ROOT/p/"response.npz"), 12.7/18
D = {"crowe36": ("Crowe-X 36 mm (control)", 511, 356, 214), "crowe": ("Crowe-X 25.4 mm (control)", 509, 354, 214), "4f9521493af3": ("R-OSSE 4f95 scaled to 25.4 mm", 400, 308, 286), "884b10da3d16": ("R-OSSE 884b scaled to 25.4 mm", 400, 332, 315), "ddef6e303c05": ("R-OSSE ddef scaled to 25.4 mm", 369, 240, 199)}
C_ = ["#777777", "#1f6fb4", "#d1662a", "#8b5fb0", "#2a8f57"]; fig, ax = plt.subplots(3, 1, figsize=(9, 10), sharex=True)
for (h, (n, w, hh, d)), c in zip(D.items(), C_):
    r, s = get(h); top = min(12699.2, r.freqs_hz[-1]/s*.9999); out = []
    for lo in (900, 1200):
        m = S.m(r, s, lo=(lo, 1600), hi=top); out += [m.h.mean.value, m.h.rms.value]
    m = S.m(r, s, hi=top); f = r.freqs_hz/s; z = [np.interp(np.log(q), np.log(f), r.z_throat.real) for q in (900, 1000, 1200)]
    hb = dict(zip(m.h.bin_freqs_hz, m.h.bin_widths_deg)); lo8 = S.m(r, s, hi=8000.)
    dev = [np.sqrt(np.mean([(x-a)**2 for q, x in zip(pl.bin_freqs_hz, pl.bin_widths_deg) if q >= 8000])) for pl, a in ((m.h, lo8.h.mean.value), (m.v, lo8.v.mean.value))]
    sp = 190+hh/2; null = lambda q, dd: 20*np.log10(max(abs(np.cos(np.pi*dd*1e-3*np.sin(np.radians(20))*q/343)), 1e-3))
    print(f"{n:32s} {w}x{hh}x{d} top {top/1000:.1f}k H {out[0]:.1f}/{out[1]:.2f} (from 1.2k {out[2]:.1f}/{out[3]:.2f}) V {m.v.mean.value:.1f}/{m.v.rms.value:.2f} HFdev {dev[0]:.1f}/{dev[1]:.1f} z {z[0]:.2f}/{z[1]:.2f}/{z[2]:.2f} spacing12 {sp:.0f} ideal@20deg 900/1000/1200 12in "+"/".join(f"{null(q, sp):.1f}" for q in (900,1000,1200))+" 10in(-39mm) "+"/".join(f"{null(q, sp-39):.1f}" for q in (900,1000,1200)))
    ax[0].semilogx(m.h.bin_freqs_hz, m.h.bin_widths_deg, color=c, label=n, lw=2); ax[1].semilogx(m.v.bin_freqs_hz, m.v.bin_widths_deg, color=c, lw=2)
    k = (f > 500)&(f < 6000); ax[2].semilogx(f[k], r.z_throat.real[k], color=c, lw=2)
for a, b, t in ((ax[0], (75, 85), "Horizontal width, deg (-6 dB)"), (ax[1], (45, 55), "Vertical width, deg (-6 dB)")): a.axhspan(*b, color="#000", alpha=.07); a.set_ylabel(t); a.grid(alpha=.25)
ax[2].axhline(.5, color="#000", lw=1, ls="--"); ax[2].set_ylabel("Throat resistance (1 = plane-wave tube)"); ax[2].grid(alpha=.25); ax[2].set_xlabel("Frequency, Hz"); ax[0].legend(fontsize=8, frameon=False); ax[0].set_title("Stored solves only; scaled horns use exact acoustic similarity"); ax[2].set_xlim(700, 13500)
ax[2].set_xticks([800,1000,1200,2000,4000,8000,12700]); ax[2].set_xticklabels(["800","1k","1.2k","2k","4k","8k","12.7k"]); ax[2].minorticks_off()
plt.tight_layout(); plt.savefig(FIG/"coverage_loading.png", dpi=130); plt.close()
import glob
V = ["X01_ctrl_r12p7","X02_r12p7_wall36","X04_kv3","X05_kh2_kv4_ah42","X06_compact_L185"]; fig, ax = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
for n, c in zip(V, ["#1f6fb4","#777777","#2a8f57","#d1662a","#8b5fb0"]):
    g = marches(yaml.safe_load(open(FIG.parent/f"configs/{n}.yaml"))["seed_params"], 12.7, 2.)[1]
    for a, m in zip(ax, (g[0], g[-1])): a.plot(m["x"], m["y"], color=c, label=n, lw=1.8)
ax[0].set_title("Horizontal half-section"); ax[1].set_title("Vertical half-section"); ax[0].set_ylabel("radius, mm"); ax[1].legend(fontsize=8, frameon=False)
for a in ax: a.set_aspect("equal"); a.grid(alpha=.25); a.set_xlabel("depth from driver, mm")
plt.tight_layout(); plt.savefig(FIG/"sections.png", dpi=130); plt.close()
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P = [("X01 Crowe-X control", W/"X01_ctrl_r12p7", 1), ("X05 loading bracket", W/"X05_kh2_kv4_ah42", 1), ("X06 compact", W/"X06_compact_L185", 1), ("R02 R-OSSE rectangle", W/"R02_rosserect_r12p7", 1)]
P += [(D[h][0], ROOT/S.F[(S.F.id == h)&(S.F.fmin < 600)].iloc[-1].path, 12.7/18) for h in ("4f9521493af3","ddef6e303c05")]
fig = plt.figure(figsize=(13, 8.5))
for i, (n, p, s) in enumerate(P):
    q = next(Path(p).rglob("*.msh")); m = meshio.read(q); X = m.points.copy(); X *= (1000. if np.ptp(X, 0).max() < 5 else 1.)*s; t = m.cells_dict["triangle"]; T = []
    for a, b in ((1,1),(-1,1),(1,-1),(-1,-1)): T.append((X*[a,b,1])[t])
    T = np.concatenate(T); nrm = np.cross(T[:,1]-T[:,0], T[:,2]-T[:,0]); nrm /= np.linalg.norm(nrm, axis=1)[:,None]+1e-12; sh = .35+.6*abs(nrm@np.array([.35,.5,.79]))
    a = fig.add_subplot(2, 3, i+1, projection="3d"); a.add_collection3d(Poly3DCollection(T[:,:,[2,0,1]], facecolors=np.c_[sh*.95, sh*.88, sh*.78, np.ones(len(sh))], edgecolor="none"))
    a.set_xlim(-30, 330); a.set_ylim(-270, 270); a.set_zlim(-270, 270); a.set_box_aspect((360,540,540)); a.view_init(18, 28); a.set_axis_off(); e = np.ptp(T.reshape(-1,3), 0); a.set_title(f"{n}\n{e[0]:.0f} x {e[1]:.0f} x {e[2]:.0f} mm", fontsize=10)
plt.tight_layout(); plt.savefig(FIG/"renders.png", dpi=120)
