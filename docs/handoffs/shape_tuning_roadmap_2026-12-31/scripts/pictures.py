"""Pictures of configurations 6 and 7, the two the owner pursues, and of the ruled-out ones for the record. Reads stored solves and stored bodies, solves nothing.
    python pictures.py ZIPS_DIR ONE_SURFACE_TUNING_DIR [pursue plans timing isobars ruled_out ruled_out_isobars]        (needs numpy, scipy, matplotlib, pyvista)
ZIPS_DIR = docs/evidence/two_way_solves_2026-12-29 (pull request 97), ONE_SURFACE_TUNING_DIR = docs/evidence/one_surface_tuning_2026-12-29 (pull request 95).
Beam maps: filters and delay from time_align.py, each driver flat on the axis first. Colours and pink dashes as in the project's usual maps, drawn here without hornlab_plots."""
import json, sys, zipfile
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, str(Path(__file__).resolve().parent)); import crossover_free as X, free_view, time_align as TA
HERE = Path(__file__).resolve().parents[1]; FIG = HERE / "figures"; D, E = Path(sys.argv[1]), Path(sys.argv[2]); SOFT, RED, GO = "#666666", "#b3261e", "#00795f"
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 11})
#: title, note, file, kind
CFG = [("1  Tucked,\n12-inch, 250 mm", "OUT: lip over the cone", E / "bodies/tuck", "body"), ("2  Horn B1, not wrapped,\n12-inch, 250 mm", "OUT: mouth 105 mm forward", D / "step2/B1_12p.zip", "zip"), ("3  Horn B1, wrapped,\n12-inch, 250 mm", "OUT: mouth 90 mm forward", D / "step2/B1_12w.zip", "zip"),
       ("4  Long throat, wrapped,\n12-inch, 280 mm", "OUT: mouth 60 mm forward", D / "place/spk_lt_load_12_280__0_full.zip", "zip"), ("5  Long throat, wrapped,\n10-inch, 240 mm", "OUT: mouth 80 mm forward", D / "step1/spk_long_S240.zip", "zip"),
       ("6  ONE SURFACE,\n12-inch, 265 mm", "GO: mouth level with the woofer", HERE / "bodies/open12", "body"), ("7  ONE SURFACE,\n10-inch, 240 mm", "GO: mouth level with the woofer", HERE / "bodies/open10", "body")]
INK = dict(horn="#c8712a", cone="#00a383", throat="#257de0", guide="#7a8a80", port="#999999")


def mesh(path, kind):
    """points mm, triangles, zone name per triangle; half model, x >= 0. The horn axis is put at y = 0"""
    if kind == "body":
        z = np.load(path / "faces.npz"); P, T, g = z["X"].astype(float), z["T"], z["g"].astype(str); m = path / "x.npy"
        if m.exists(): P = free_view.moved(P, T, g, np.load(m))
        return P * 1e3, T, g
    z = zipfile.ZipFile(path); t = z.read(next(i for i in z.namelist() if i.endswith("case/mesh.msh"))).decode("latin1"); c = json.loads(z.read(next(i for i in z.namelist() if i.endswith("case/case.json")))); n = t.split("$Nodes")[1].split("$EndNodes")[0].split(); a = np.array(n[1:1 + 4 * int(n[0])], float).reshape(-1, 4); P = np.zeros((int(a[:, 0].max()) + 1, 3)); P[a[:, 0].astype(int)] = a[:, 1:]
    e = [list(map(int, l.split())) for l in t.split("$Elements")[1].split("$EndElements")[0].strip().split("\n")[1:]]; e = np.array([(q[3], *q[3 + q[2]:6 + q[2]]) for q in e if q[1] == 2]); T, tag = e[:, 1:], e[:, 0]; P *= 1e3 if abs(P).max() < 20 else 1.
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    k = len(P); q = np.r_[T[:, [0, 1]], T[:, [1, 2]]]; lab = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (k, k)), directed=False)[1][T[:, 0]]; horn = lab[np.flatnonzero(tag == 2)[0]]
    g = np.where(tag == 2, "throat", np.where(tag == 3, "cone", np.where(tag == 4, "port", np.where(lab == horn, "horn", "shell")))); P[:, 1] -= c["horn_translation_m"][1] * 1e3; P[:, 2] -= P[T[g == "cone"], 2].max(); return P, T, g


COL = dict(horn="#e2b48a", front="#cfd6da", edge="#cfd6da", guide="#b9cfc6", shell="#c3c9cc", back="#c3c9cc", ring="#9aa1a5", cone="#3a3d40", throat="#111111", port="#1d1d1d")


def shot(P, T, g, look, half, focus, size=(760, 1130)):
    """one picture of the mirrored body seen from direction look, parallel projection, half = half the picture height in mm"""
    import pyvista as pv; pv.OFF_SCREEN = True; q = pv.Plotter(off_screen=True, window_size=size, lighting="none"); q.set_background("white"); q.enable_anti_aliasing("ssaa")
    for name in np.unique(g):
        F = T[g == name]; V = np.r_[P, P * [-1, 1, 1]]; F = np.r_[F, F[:, ::-1] + len(P)]; m = pv.PolyData(V, np.c_[np.full(len(F), 3), F].ravel()).clean().compute_normals(split_vertices=True, feature_angle=32, auto_orient_normals=False, consistent_normals=False); q.add_mesh(m, color=COL.get(name, "#cccccc"), smooth_shading=True, ambient=.30, diffuse=.72, specular=.08)
    d = np.array(look, float); d /= np.linalg.norm(d); q.camera.focal_point = focus; q.camera.position = np.array(focus) + 3000 * d; q.camera.up = (0, 1, 0); q.camera.parallel_projection = True; q.camera.parallel_scale = half
    for v, i in (((-900, 1300, 1700), .72), ((1500, 300, 1200), .38), ((0, -900, 900), .16)): q.add_light(pv.Light(position=v, focal_point=(0, -150, 0), intensity=i, light_type="scene light"))
    im = q.screenshot(return_img=True); q.close(); return im


def title(f, big, small, y=.975, dy=.027, size=20): f.text(.012, y, big, fontsize=size, weight="bold", va="center"); f.text(.012, y - dy, small, fontsize=size * .64, color=SOFT, va="center")


def pursue():
    """6 and 7, large"""
    f = plt.figure(figsize=(19, 17.2), dpi=120, facecolor="white"); title(f, "6 and 7: one smooth surface, horn mouth level with the woofer", "The lower lip is shaped round the woofer and flows into the front. Nothing sits forward of the cone. Real builder geometry, one closed skin, not solved yet")
    for r, (t, name) in enumerate((("6   12-inch woofer, 265 mm below the horn's axis", "open12"), ("7   10-inch woofer, 240 mm below the horn's axis", "open10"))):
        P, T, g = mesh(HERE / "bodies" / name, "body"); z = P[np.unique(T), 2]; mid = (0, -262., (z.min() + z.max()) / 2); y0 = .478 - r * .474; f.text(.012, y0 + .444, t, fontsize=16, weight="bold", va="center")
        for i, (d, h, w) in enumerate((((0, 0, 1), 480, "front"), ((.72, .34, .82), 575, "three-quarter"), ((.95, -.10, .50), 540, "from the side, low"), ((1, 0, 0), 480, "side: flat front, no horn in front of it"))): a = f.add_axes([.004 + i * .249, y0, .246, .425]); a.imshow(shot(P, T, g, d, h, mid, (820, 1130))); a.axis("off"); a.text(.5, .0, w, transform=a.transAxes, ha="center", va="bottom", fontsize=12, color=SOFT)
    f.savefig(FIG / "pursue.png"); plt.close(f); print("pursue")


def cut(P, T, g, axis=0, at=.6):
    """segments where the plane axis = at meets the skin, with the zone name"""
    v = P[T][:, :, axis] - at; o = []
    for t, d, n in zip(P[T], v, g):
        if (d > 0).all() or (d <= 0).all(): continue
        q = [t[i] + (t[k] - t[i]) * d[i] / (d[i] - d[k]) for i, k in ((0, 1), (1, 2), (2, 0)) if (d[i] > 0) != (d[k] > 0)]
        if len(q) == 2: o.append((q[0], q[1], n))
    return o


def rim(P, T, g, kind):
    """outline of the horn seen from the front: where it meets the front of a one-surface body, else its silhouette"""
    if kind == "body":
        edges = lambda F: {tuple(sorted(e)) for t in F for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}; q = edges(T[g == "horn"]) & edges(T[~np.isin(g, ("horn", "throat"))]); return [(P[list(e), 0], P[list(e), 1]) for e in q]
    h = P[np.unique(T[g == "horn"])]; ph = np.radians(np.arange(-90, 91, 2.)); w = np.degrees(np.arctan2(h[:, 1], h[:, 0])); r = np.hypot(h[:, 0], h[:, 1]); e = np.array([r[abs(w - q) < 3].max() for q in np.degrees(ph)]); return [(e * np.cos(ph), e * np.sin(ph))]


def plans():
    """6 and 7 cut open, with sizes in mm"""
    f = plt.figure(figsize=(19, 17.6), dpi=120, facecolor="white"); title(f, "6 and 7 in section, sizes in mm", "Orange horn, green cone, blue driver exit, grey port. The green dashed line is the front: mouth and woofer edge both sit on it. Cabinet height, depth and port are start values")
    def draw(a, S, swap=False, both=False): [a.plot([m * u[i], m * v[i]] if both else [u[i], v[i]], [u[j], v[j]], color=INK.get(n, "#333333"), lw=2.8 if n in ("horn", "cone", "throat") else 1.6, solid_capstyle="round") for u, v, n in S for i, j in [(0, 2) if both else (2, 1)] for m in ((1, -1) if both else (1,))]; a.set_aspect("equal"); a.axis("off")
    def size(a, p, q, text, at, rot=0): a.annotate("", p, q, arrowprops=dict(arrowstyle="<->", color=SOFT, lw=1.1)); a.text(*at, text, fontsize=12.5, rotation=rot, ha="center", va="center")
    for r, (t, name) in enumerate((("6   12-inch", "open12"), ("7   10-inch", "open10"))):
        P, T, g = mesh(HERE / "bodies" / name, "body"); u = P[np.unique(T)]; X0, X1 = u.min(0), u.max(0); c = P[np.unique(T[g == "cone"])]; cy, rc = (c[:, 1].min() + c[:, 1].max()) / 2, np.ptp(c[:, 1]) / 2; h = P[np.unique(T[g == "horn"])]; e = np.array([[x[k], y[k]] for x, y in rim(P, T, g, "body") for k in (0, 1)]); lip = e[(e[:, 0] < 9) & (e[:, 1] < 0), 1].mean(); top = e[(e[:, 0] < 9) & (e[:, 1] > 0), 1].mean(); low = e[:, 1].min(); xl = e[e[:, 1].argmin(), 0]; zt = P[np.unique(T[g == "throat"]), 2].mean(); y0 = .478 - r * .476
        a = f.add_axes([.012, y0, .30, .435]); draw(a, cut(P, T, g)); a.set_xlim(X0[2] - 95, 105); a.set_ylim(-790, 262); f.text(.012, y0 + .444, f"{t}: down the middle", fontsize=15, weight="bold", va="center"); a.plot([0, 0], [X0[1] - 18, X1[1] + 18], color=GO, lw=1.3, ls="--"); a.plot([-6, 48], [0, 0], color=SOFT, lw=.8, ls=":"); a.plot([-6, 48], [cy, cy], color=SOFT, lw=.8, ls=":")
        size(a, (42, 0), (42, cy), f"{-cy:.0f}", (66, cy / 2), 90); size(a, (X0[2], X1[1] + 26), (0, X1[1] + 26), f"{-X0[2]:.0f}", (X0[2] / 2, X1[1] + 46)); size(a, (X0[2] - 30, X0[1]), (X0[2] - 30, X1[1]), f"{X1[1] - X0[1]:.0f}", (X0[2] - 54, (X0[1] + X1[1]) / 2), 90); size(a, (zt, -62), (0, -62), f"{-zt:.0f}", (zt / 2 - 58, -82)); a.text(-250, cy + 40, f"strip between lip\nand cone {lip - cy - rc:.0f}", fontsize=12.5, ha="center", va="center"); a.annotate("", (-4, (lip + cy + rc) / 2), (-165, cy + 58), arrowprops=dict(arrowstyle="->", color=SOFT, lw=1))
        a = f.add_axes([.318, y0, .215, .435]); draw(a, cut(P, T, g, 0, xl)); a.set_xlim(X0[2] - 30, 60); a.set_ylim(-790, 262); a.plot([0, 0], [X0[1] - 18, X1[1] + 18], color=GO, lw=1.3, ls="--"); f.text(.318, y0 + .444, f"{xl:.0f} mm to the side: lip at its lowest", fontsize=13, weight="bold", va="center"); a.text(-215, low - 60, f"lip {-low:.0f} below the axis here,\n{-lip:.0f} in the middle", fontsize=12.5, ha="center", va="top")
        a = f.add_axes([.542, y0 + .225, .235, .21]); draw(a, cut(P, T, g, 1, .4), both=True); a.set_xlim(-335, 335); a.set_ylim(-445, 45); a.plot([-310, 310], [0, 0], color=GO, lw=1.3, ls="--"); f.text(.542, y0 + .444, "from above, through the horn", fontsize=13, weight="bold", va="center"); size(a, (-X1[0], -430), (X1[0], -430), f"{2 * X1[0]:.0f}", (0, -408))
        a = f.add_axes([.542, y0, .235, .205]); draw(a, cut(P, T, g, 1, cy + .3), both=True); a.set_xlim(-335, 335); a.set_ylim(-445, 45); a.plot([-310, 310], [0, 0], color=GO, lw=1.3, ls="--"); f.text(.542, y0 + .209, "from above, through the woofer", fontsize=13, weight="bold", va="center")
        a = f.add_axes([.785, y0 + .01, .21, .425]); [a.plot(m * x, y, color=INK["horn"], lw=2.6) for x, y in rim(P, T, g, "body") for m in (1, -1)]; w = np.linspace(0, 2 * np.pi, 200); a.plot(rc * np.cos(w), cy + rc * np.sin(w), color=INK["cone"], lw=2.6); a.plot([-X1[0], X1[0], X1[0], -X1[0], -X1[0]], [X0[1], X0[1], X1[1], X1[1], X0[1]], color="#333333", lw=1.4); a.set_aspect("equal"); a.axis("off"); a.set_xlim(-310, 310); a.set_ylim(-790, 262); f.text(.785, y0 + .444, "front", fontsize=13, weight="bold", va="center")
        size(a, (-e[:, 0].max(), 12), (e[:, 0].max(), 12), f"{2 * e[:, 0].max():.0f}", (0, 34)); size(a, (-52, lip), (-52, top), f"{top - lip:.0f}", (-76, -40), 90); a.text(0, cy, f"{2 * rc:.0f}", fontsize=12.5, ha="center", va="center")
    f.savefig(FIG / "plans.png"); plt.close(f); print("plans")


def ruled_out():
    """all seven side by side: how far each mouth hangs forward"""
    n = len(CFG); f, A = plt.subplots(3, n, figsize=(3.3 * n, 18.4), dpi=110, facecolor="white", gridspec_kw=dict(height_ratios=(1, 1, 1.05))); f.subplots_adjust(0.004, .01, .996, .915, .01, .02); f.text(.006, .982, "Why 1 to 5 are out and 6 and 7 are in", fontsize=20, weight="bold", va="center"); f.text(.006, .964, "Owner, 31 December: the horn's mouth must not hang in front of the woofer. Red number: how far it does, mm. 1 to 5 were solved and only lend their measurements. Same scale everywhere", fontsize=13, color=SOFT, va="center")
    for j, (t, s, p, k) in enumerate(CFG):
        P, T, g = mesh(p, k); z = P[np.unique(T), 2]; mid = (0, -282., (z.min() + z.max()) / 2); col = RED if j < 5 else GO
        for r, (d, h) in enumerate((((0, 0, 1), 505), ((.72, .34, .82), 585))): A[r, j].imshow(shot(P, T, g, d, h, mid)); A[r, j].axis("off")
        A[0, j].set_title(f"{t}\n", fontsize=13, weight="bold", loc="center"); A[0, j].text(.5, 1.008, s, transform=A[0, j].transAxes, ha="center", va="bottom", fontsize=11.5, color=col)
        a = A[2, j]; c = P[np.unique(T[g == "cone"])]; cy = (c[:, 1].min() + c[:, 1].max()) / 2; ahead = P[np.unique(T[g == "horn"]), 2].max() - c[:, 2].max(); P = P - [0, 0, c[:, 2].max()]
        [a.plot([u[2], v[2]], [u[1], v[1]], color=INK.get(m, "#333333"), lw=2.6 if m in ("cone", "throat", "horn") else 1.4, solid_capstyle="round") for u, v, m in cut(P, T, g)]; a.set_xlim(-440, 135); a.set_ylim(-790, 215); a.set_aspect("equal"); a.axis("off"); a.plot([0, 0], [-700, 205], color=col, lw=1.2, ls="--")
        if ahead > 3: a.axvspan(0, ahead, ymin=.17, ymax=.98, color=RED, alpha=.08, lw=0); a.text(max(ahead / 2, 34), -300, f"{ahead:.0f}", ha="center", fontsize=17, color=RED, weight="bold")
        else: a.text(34, -300, "0", ha="center", fontsize=17, color=GO, weight="bold")
    f.savefig(FIG / "ruled_out.png"); plt.close(f); print("ruled_out")


CM = LinearSegmentedColormap.from_list("iso", [(0, "#ffffff"), (5 / 30, "#5b7fd0"), (10 / 30, "#2f8fb5"), (15 / 30, "#38b27a"), (20 / 30, "#7bc043"), (24 / 30, "#e8e337"), (27 / 30, "#f39a2e"), (1, "#e31a1c")])


def panel(a, s, P, title, fx=None, sub=None):
    f = np.geomspace(300, 4000, 260); L = X.db(P, s["i0"]); Z = np.array([np.interp(np.log(f), np.log(s["f"]), L[:, i]) for i in range(len(s["a"]))]); m = a.pcolormesh(f, s["a"], np.clip(Z, -30, 0), cmap=CM, vmin=-30, vmax=0, shading="gouraud", rasterized=True); a.contour(f, s["a"], Z, levels=[-20, -15, -10, -3], colors="white", linewidths=.9, linestyles=":"); a.contour(f, s["a"], Z, levels=[-6], colors="#c2189b", linewidths=2, linestyles="--"); fx and a.axvline(fx, color="white", lw=1.6, ls="--")
    a.set_xscale("log"); a.set_xlim(300, 4000); a.set_ylim(-90, 90); a.set_yticks(range(-90, 91, 30)); a.set_xticks([300, 500, 1000, 2000, 4000]); a.set_xticklabels(["300", "500", "1k", "2k", "4k"]); a.xaxis.minorticks_off(); a.grid(color="white", lw=.4, alpha=.5); a.set_title(title, fontsize=11.5, weight="bold", pad=20 if sub else 6); sub and a.text(.5, 1.015, sub, transform=a.transAxes, ha="center", va="bottom", fontsize=8.6, color=SOFT); return m


def speaker(c, fx, how="textbook"):
    r = TA.settings((D, c, fx, how, None)); s = r["s"]; r["P"] = [s["H"][:, q] * r["hh"][:, None] + s["W"][:, q] * r["w"][:, None] for q in (0, 1)]; return r


def sheet(cols, title, note, out):
    n = len(cols); W = 4.1 * n + 1.6; f, A = plt.subplots(2, n, figsize=(W, 9.6), dpi=130, facecolor="white", squeeze=False); f.subplots_adjust(.72 / W, .055, 1 - 1.15 / W, .825, .16, .34)
    for j, (t, s, P, j_, fx, sub) in enumerate(cols):
        for r, (q, k) in enumerate(((0, "Side to side"), (1, "Up and down"))):
            u = sub if r == 0 else (f"beam {j_['v'].mean():.0f} ±{j_['v'].std():.0f} degrees, 800 Hz to 4 kHz" if j_ else None); m = panel(A[r, j], s, P[q], f"{t}\n{k}" if r == 0 else k, fx, u)
        A[1, j].set_xlabel("Hz")
    A[0, 0].set_ylabel("degrees"); A[1, 0].set_ylabel("degrees, up is +"); c = f.add_axes([1 - .98 / W, .2, .16 / W, .5]); f.colorbar(m, cax=c, label="dB below the axis"); f.text(.012, .975, title, fontsize=17, weight="bold", va="center"); f.text(.012, .955, note, fontsize=11, color=SOFT, va="top", linespacing=1.4); f.savefig(FIG / out); plt.close(f); print(out)


def cols(c, picks):
    """beam maps of one configuration: horn, woofer, then both together at each crossover"""
    R = [speaker(c, x) for x in picks]; s = R[0]["s"]; inch = "12-inch" if "12" in R[0]["name"] else "10-inch"; o = [("Horn alone", s, [s["H"][:, q] for q in (0, 1)], None, picks[0], None), (f"{inch} alone", s, [s["W"][:, q] for q in (0, 1)], None, picks[0], None)]
    return o + [(f"Both, crossed at {r['fx']:.0f} Hz", r["s"], r["P"], dict(v=r["v"], h=r["h"]), r["fx"], f"24 dB per octave both, woofer {r['delay']:.2f} ms later") for r in R]


def isobars():
    NOTE = "ESTIMATE, not a solve of this body: the same horn and woofer were solved as separate boxes, then moved on paper until the mouth is level with the woofer.\nPink dashes: edge of the beam, 6 dB down. White dashes: crossover. Ideal drivers, nothing tuned"
    sheet(cols("6", (850., 1000.)), "Configuration 6: one surface, 12-inch, 265 mm. Time-aligned", NOTE, "isobars_6.png"); sheet(cols("7", (900., 1000.)), "Configuration 7: one surface, 10-inch, 240 mm. Time-aligned", NOTE, "isobars_7.png")


def ruled_out_isobars():
    C = []
    for c, t in (("3", "3  B1, wrapped,\n12-inch, 250 mm"), ("4", "4  Long throat, wrapped,\n12-inch, 280 mm"), ("5", "5  Long throat, wrapped,\n10-inch, 240 mm")): r = speaker(c, 850.); C.append((t, r["s"], r["P"], dict(v=r["v"], h=r["h"]), 850., f"24 dB per octave both, woofer {r['delay']:.2f} ms later"))
    sheet(C, "Ruled out, for the record: 3, 4 and 5 as solved, crossed at 850 Hz", "REAL SOLVES. Mouth 90, 60 and 80 mm forward of the woofer: not to be built. Kept because 6 and 7 borrow from 4 and 5.\nPink dashes: edge of the beam, 6 dB down. White dashes: crossover. Ideal drivers, time-aligned, nothing tuned", "isobars_ruled_out.png")


def timing():
    """a short burst at the crossover, as it arrives from horn and woofer"""
    N, fs = 1 << 15, 96000.; g = np.fft.rfftfreq(N, 1 / fs); t = (np.arange(N) - N // 2) / fs * 1e3; f, A = plt.subplots(2, 2, figsize=(15, 9.4), dpi=130, facecolor="white", sharex=True, sharey=True); f.subplots_adjust(.045, .075, .985, .82, .06, .26); title(f, "Time alignment of 6 and 7: the woofer has to wait for the horn", "The horn's driver sits 244 mm behind the front, so its sound comes out late. A short burst at the crossover, through the filters, heard on the axis. Each driver made flat first", .965, .04, 18)
    for j, (c, fx) in enumerate((("6", 850.), ("7", 900.))):
        gap = TA.settings((D, c, fx, "textbook", None))["gap"]; b = np.exp(-(t / .75) ** 2) * np.cos(2 * np.pi * fx * t / 1e3); B = np.fft.rfft(np.fft.ifftshift(b)); hp, lp = X.lr(np.maximum(g, 1e-3) / fx, 4, "hp"), X.lr(np.maximum(g, 1e-3) / fx, 4, "lp"); w = lambda Q, late: np.fft.fftshift(np.fft.irfft(B * Q * np.exp(-2j * np.pi * g * late / 1e3), N)); level = lambda late: 20 * np.log10(abs(.5 * (1 + np.exp(-2j * np.pi * fx * (late - gap) / 1e3))) + 1e-9)
        for i, (late, say) in enumerate(((0., f"No delay: the woofer is {gap:.2f} ms early"), (gap, f"Woofer delayed {gap:.2f} ms: both arrive together"))):
            a = A[i, j]; h, l = w(hp, gap), w(lp, late); a.plot(t, h + l, color="#333333", lw=1.4, ls="--", label="sum"); a.plot(t, h, color=INK["horn"], lw=3.4 if i else 2.4, label="horn"); a.plot(t, l, color=INK["cone"], lw=1.8 if i else 2.4, label="woofer"); a.set_xlim(-2, 4.2); a.set_ylim(-1.05, 1.12); a.set_yticks([]); a.grid(axis="x", color="#eeeeee"); [a.spines[k].set_visible(False) for k in ("top", "right", "left")]; a.set_title(f"{c}   {'12-inch' if c == '6' else '10-inch'}, crossed at {fx:.0f} Hz\n{say}", fontsize=13, weight="bold", loc="left", color=GO if i else RED); a.text(.985, .9, f"sum at the crossover {level(late):+.0f} dB" if late == 0 else "sum at the crossover 0 dB", transform=a.transAxes, ha="right", fontsize=12, color=SOFT); i and a.set_xlabel("ms"); a.legend(loc="lower right", frameon=False, fontsize=11.5)
    f.savefig(FIG / "time_align.png"); plt.close(f); print("time_align")


if __name__ == "__main__":
    for w in sys.argv[3:] or ("pursue", "plans", "timing", "isobars", "ruled_out", "ruled_out_isobars"): globals()[w]()
