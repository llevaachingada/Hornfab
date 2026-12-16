"""Four no-delay true-constriction shapes for owner approval: grids (real 1-inch mm), numbers and dimensioned cuts."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from smooth_pinch import *; import json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = Path(__file__).resolve().parents[1]; OPT = {"A": ("A: closest to the real part", "#d62728", dict(amp=36, k=3.6, q=3., a_h=40, a0=11, a_v=27, a_d=31.9), 2., 200, 155), "B": ("B: long, gradual pinch", "#1f77b4", dict(amp=24, k=5., q=3., a_h=35, a0=8, a_v=27, a_d=31), 2., 200, 155), "C": ("C: soft pinch", "#2ca02c", dict(amp=20, k=6.5, q=3., a_h=35, a0=8, a_v=27, a_d=31), 2., 200, 155), "D": ("D: rectangular mouth", "#9467bd", dict(amp=32, k=4.4, q=3., a_h=40, a0=9, a_v=26, a_d=34), 6., 215, 140)}
def make(k): n, c, d, e, rx, ry = OPT[k]; s = dict(Y["seed_params"], g_dp_delay_h=0., g_dp_delay_v=0., g_dp_rx=rx, g_dp_ry=ry, **{"g_dp_"+a: float(b) for a, b in d.items()}); g = copy.deepcopy(G); g["rows"]["parent_spec"]["laws"]["R"]["superellipse"]["n"] = e; I, O, m = N.D.build(dict(g, knobs=s), BR); return I*F, O*F, s, e
def at(I, z):
    o = []
    for r in I: p = int(r[:, 2].argmax()); q = r[:p+1]; zz = q[:, 2]-I[0, 0, 2]; o.append(np.hypot(np.interp(z, zz, q[:, 0]), np.interp(z, zz, q[:, 1])) if z <= zz[-1] else np.nan)
    return np.array(o)
def ring(r, a): x, y = r*np.cos(a), r*np.sin(a); return np.r_[x, -x[::-1], -x, x[::-1]], np.r_[y, y[::-1], -y, -y[::-1]]
if __name__ == "__main__":
    b = np.load(P/"data/handoff/bld_sections.npz"); D = {}; info = {}
    for k in OPT:
        I, O, s, e = make(k); D[k] = (I, O); w = smooth(*((lambda r: (r[:int(r[:, 2].argmax()), 2]-r[0, 2], np.hypot(r[:int(r[:, 2].argmax()), 0], r[:int(r[:, 2].argmax()), 1])))(I[0]))); a = np.arctan2(I[:, 60, 1], I[:, 60, 0]); ar = np.array([2*np.trapezoid(at(I, z)**2, a) for z in np.arange(1, 50)]); info[k] = dict(w, size=[round(2*float(O[..., 0].max())), round(2*float(O[..., 1].max())), round(float(np.ptp(O[..., 2])))], area_min=round(float(ar.min()/(np.pi*12.7**2)), 2), knobs=s, n=e); np.savez_compressed(P/f"geometry_pinch/option_{k}.npz", inner=I, outer=O); print(k, {q: v for q, v in info[k].items() if q != "knobs"})
    (P/"geometry_pinch/options.json").write_text(json.dumps(info, indent=1))
    fig, ax = plt.subplots(3, 4, figsize=(21, 17), dpi=105)
    for j, k in enumerate(OPT):
        n, c = OPT[k][:2]; I, O = D[k]; z0 = I[0, 0, 2]
        for row, (m, o, t) in enumerate(((0, 0, "Cut across the middle, seen from above (left to right)"), (-1, 1, "Cut down the middle, seen from the side (top to bottom)"))):
            x = ax[row, j]
            for sg in (1, -1): x.fill(np.r_[I[m, :, o], O[m, ::-1, o]]*sg, np.r_[I[m, :, 2], O[m, ::-1, 2]]-z0, color=c, alpha=.35, lw=0); x.plot(I[m, :, o]*sg, I[m, :, 2]-z0, color=c, lw=2.4)
            if row == 0: x.plot(np.r_[-b["r"][::-1, 0], b["r"][:, 0]], np.r_[b["z"][::-1], b["z"]], "k:", lw=1.6, label="real BLD part"); x.legend(loc="lower right", frameon=False, fontsize=10)
            if row == 1: x.plot(np.r_[-b["r"][::-1, -1], b["r"][:, -1]], np.r_[b["z"][::-1], b["z"]], "k:", lw=1.6)
            x.set_aspect("equal"); x.set_xlim(-140, 140); x.set_ylim(-12, 175); x.grid(alpha=.2); x.set_title((n+"\n" if row == 0 else "")+t, loc="left", fontsize=12 if row == 0 else 11)
        x = ax[2, j]; top = min(float(r[:, 2].max()) for r in I)-z0
        for f, q in enumerate((10, 25, 40, 60, top*.8)): r = at(I, q); a = np.arctan2(I[:, 60, 1], I[:, 60, 0]); X, Yy = ring(r, a); x.plot(X, Yy, color=plt.cm.viridis(f/4.6), lw=2.4, label=f"{q:.0f} mm from driver")
        x.add_patch(plt.Circle((0, 0), 12.7, fill=False, ls=":", color="r")); mi = I[np.arange(len(I)), I[..., 2].argmax(1)]; x.plot(np.r_[mi[:, 0], -mi[::-1, 0], -mi[:, 0], mi[::-1, 0]], np.r_[mi[:, 1], mi[::-1, 1], -mi[:, 1], -mi[::-1, 1]], color="#777", lw=1.4, label="mouth"); x.set_aspect("equal"); x.set_xlim(-140, 140); x.set_ylim(-125, 125); x.grid(alpha=.2); x.legend(fontsize=8.5, frameon=False, loc="upper right"); x.set_title("Slices straight across the horn, throat to mouth", loc="left", fontsize=11)
    fig.tight_layout(); fig.savefig(P/"figures/pinch_options_cuts.png"); plt.close(fig)
    fig, ax = plt.subplots(1, 5, figsize=(21, 5), dpi=105)
    for j, (n, c, f) in enumerate([("Real BLD part", "#111", None)]+[(OPT[k][0], OPT[k][1], k) for k in OPT]):
        for q, al in zip((5, 15, 25, 35, 50, 65), np.linspace(1, .3, 6)):
            if f is None: a = b["ang"]; r = np.array([np.interp(q, b["z"], b["r"][:, i]) for i in range(len(a))])
            else: a = np.arctan2(D[f][0][:, 60, 1], D[f][0][:, 60, 0]); r = at(D[f][0], q)
            ax[j].plot(*ring(r, a), color=c, alpha=al, lw=2.2); ax[j].text(0, r[-1]+.8, f"{q}", ha="center", fontsize=8, color="#555")
        ax[j].add_patch(plt.Circle((0, 0), 12.7, fill=False, ls=":", color="r", lw=1.4)); ax[j].set_aspect("equal"); ax[j].set_xlim(-58, 58); ax[j].set_ylim(-58, 62); ax[j].set_title(n, loc="left", fontsize=12, color=c); ax[j].grid(alpha=.2)
    fig.suptitle("Throat close-up: slices at 5 to 65 mm from the driver (red dots = 25.4 mm driver exit)", x=.01, ha="left", fontsize=13); fig.tight_layout(); fig.savefig(P/"figures/pinch_options_throat.png")
