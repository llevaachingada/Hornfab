"""Where the spline handles sit, which way they push and how far they may go: today against a distance-scaled proposal.

    .venv\\Scripts\\python.exe docs\\evidence\\spline_handles_2026-12-26\\scripts\\handle_layout.py [--effects] [--fold-test]

CPU only, no solve. Host = the L24 horn, frozen in configs/h15_fav13_wide.yaml. Writes figures/handles_*.png and
figures/handles_layout_3d.html. The proposed diagonal follows the corner (tools/handle_lines.py, ledger L28). ``--effects`` reads the stored probe solves in runs/ again (not in git) and rewrites
data/handle_effects.json. ``--fold-test`` builds random shapes of the proposal and checks walls and owner shape rules.
The proposal is a drawing with a fold test, not a generator: nothing here changes a recipe.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; EV = Path(__file__).resolve().parents[1]; RUN = ROOT / "runs/spline_handles_2026-12-26"
sys.path.insert(0, str(ROOT))
from scipy.interpolate import BSpline
from hornlab_search.design.generators import lame_shell, record_handles_family as W, record_handles_lip_family as L
from tools import handle_lines as HL

SHARE = 0.10                                                    # proposal: limit = this share of the distance to the driver centre
KNOTS = (.018, .045, .085, .145, .24, .39, .59, .78, .93)       # five places, each about 1.5 x farther out than the last
WALLS = (("h", "Side wall"), ("d", "Diagonal"), ("v", "Top / bottom wall"))
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"


def host(name="h15_fav13_wide"):
    c = yaml.safe_load((EV / f"configs/{name}.yaml").read_text()); g = c["generator"]["rows"]; P = np.asarray(g["points"], float)
    return (L.move_front_edge(P, c["seed_params"]) if g["type"] == L.KIND else P), g["knots"], c["bounds"]


def arc(P): return np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)], 1)


def basis(u, kn): return np.stack([np.nan_to_num(BSpline.basis_element(np.asarray(kn[i:i + 5]), extrapolate=False)(u)) for i in range(len(kn) - 4)], -1)


def mouth(P): tip = P[np.arange(len(P)), P[:, :, 2].argmax(1)]; return HL.mouth_corner(tip[0, 0], tip[-1, 1])


def on_wall(P, q, u, deg):
    """field ``q`` of the wall at share ``u`` of its length and ``deg`` degrees around the axis (row parameter)"""
    s = arc(P); j = np.clip(deg / 90 * (len(P) - 1), 0, len(P) - 1); k = min(int(j), len(P) - 2); row = lambda i: np.array([np.interp(u * s[i, -1], s[i], q[i, :, c]) for c in range(3)]); return row(k) * (k + 1 - j) + row(k + 1) * (j - k)


def nodes(P, kn, corner=45.0):
    """place, outward normal and straight-line distance to the centre of the driver exit, for every wall handle"""
    u = np.linspace(0, 1, 20001); up = u[basis(u, kn).argmax(0)]; unit = lame_shell.offset_quarter_surface(P, 1.0)[0] - P
    O = np.array([0, 0, P[:, 0, 2].mean()]); out = []
    for a in "hdv":
        for i, t in enumerate(up):
            g = {"h": 0.0, "v": 90.0}.get(a, float(HL.corner_along(t, corner))); x, n = on_wall(P, P, t, g), on_wall(P, unit, t, g)
            out.append(dict(name=f"{a}{i + 1}", wall=a, i=i, x=x, n=n / np.linalg.norm(n), R=float(np.linalg.norm(x - O)), r=float(np.hypot(*x[:2])), deg=g))
    return out


def diagonal(P, corner): return np.array([on_wall(P, P, t, float(HL.corner_along(t, corner))) for t in np.linspace(0, 1, 97)])


def edges(P, corner=45.0):
    O = np.array([0, 0, P[:, 0, 2].mean()]); out = []; l = diagonal(P, corner)
    for a, l in (("h", P[0]), ("d", l), ("v", P[-1])):
        x = l[l[:, 2].argmax()]; out.append(dict(wall=a, x=x, radial=np.array([x[0], x[1], 0]) / np.hypot(*x[:2]), R=float(np.linalg.norm(x - O))))
    return out


def layouts():
    P, kn, bd = host(); c = mouth(P); now, new = nodes(P, kn), nodes(P, KNOTS, c)
    for n in now: n["lim"] = float(bd["g_" + n["name"]]["hi"])
    for n in new: n["lim"] = SHARE * n["R"]
    A = [dict(q, dir=np.array([0, 0, 1.0]), lim=float(bd["g_l" + q["wall"]]["hi"]), kind="forward / back") for q in edges(P)]
    B = [dict(q, dir=d, lim=SHARE * q["R"], kind=k) for q in edges(P, c) for d, k in ((q["radial"], "in / out"), (np.array([0, 0, 1.0]), "forward / back"))]
    return P, dict(today=(now, A, diagonal(P, 45.0)), proposed=(new, B, diagonal(P, c)))


# ---------- picture ----------
def camera(az, el):
    a, e = np.radians(az), np.radians(el); c = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)]); r = np.cross([0, 1, 0], c); r /= np.linalg.norm(r); return np.stack([r, np.cross(c, r), c])


def draw3d(ax, P, wall, edge, diag, cam):
    from matplotlib.collections import PolyCollection
    import matplotlib.patheffects as pe
    M = np.array([1, -1, 1.0]); V = camera(*cam); pr = lambda q: (np.asarray(q) * M) @ V.T                        # bottom right quarter, seen from the axis side
    Q = P[::2, ::2]; a, b, c, d = Q[:-1, :-1], Q[1:, :-1], Q[1:, 1:], Q[:-1, 1:]; quad = np.stack([a, b, c, d], 2).reshape(-1, 4, 3)
    n = np.cross(quad[:, 2] - quad[:, 0], quad[:, 3] - quad[:, 1]) * M; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    sh = .70 + .30 * np.abs(n @ (V[2] * .55 + V[1] * .75 - V[0] * .35)); q2 = pr(quad); o = np.argsort(q2[..., 2].mean(1)); base = np.array([.925, .915, .895])
    halo = [pe.withStroke(linewidth=3.2, foreground="white")]
    def arrow(x, dr, mm, col, z):
        p, t = pr(x)[:2], pr(x + dr * mm)[:2]; k = min(1.0, np.hypot(*(t - p)) / 16)
        ax.annotate("", t, p, zorder=z, arrowprops=dict(arrowstyle=f"-|>,head_width={.12 + .13 * k:.2f},head_length={.2 + .28 * k:.2f}", color=col, lw=2.2, shrinkA=0, shrinkB=0)); return t
    def label(x, dr, mm, gap):
        p, t = pr(x)[:2], pr(x + dr * mm)[:2]; v = (t - p) / (np.hypot(*(t - p)) + 1e-9); ax.text(*(p + v * max(np.hypot(*(t - p)) + gap, 11)), f"±{mm:.0f}", fontsize=13, color=INK, ha="center", va="center", zorder=11, path_effects=halo)
    for h in wall: arrow(h["x"], h["n"], h["lim"], BLUE, 2)                                                         # outward half: behind the wall
    ax.add_collection(PolyCollection(q2[o][..., :2], facecolors=np.clip(base * sh[o][:, None], 0, 1), edgecolors="none", alpha=.80, zorder=3, antialiaseds=False))
    for j in range(0, len(P), 8): l = pr(P[j]); ax.plot(l[:, 0], l[:, 1], color="#8a867d", lw=.5, alpha=.55, zorder=4)
    for k in range(0, P.shape[1], 8): l = pr(P[:, k]); ax.plot(l[:, 0], l[:, 1], color="#8a867d", lw=.5, alpha=.55, zorder=4)
    for l in (P[0], diag, P[-1]): l = pr(l); ax.plot(l[:, 0], l[:, 1], color=INK, lw=1.5, zorder=5)
    ring = P[:, 0]; t = np.linspace(0, 2 * np.pi, 90); r = np.hypot(*ring[0, :2]); l = pr(np.c_[r * np.cos(t), r * np.sin(t), 0 * t + ring[:, 2].mean()]); ax.fill(l[:, 0], l[:, 1], color="#d9e8fb", zorder=1, lw=0); ax.plot(l[:, 0], l[:, 1], color=MUTED, lw=1.2, zorder=1)
    p = pr(np.array([0, 0, ring[:, 2].mean()])); ax.plot(*p[:2], "o", ms=8, color=INK, zorder=9)
    ax.annotate("centre of the\ndriver exit", p[:2], (p[0] - 4, p[1] + 62), fontsize=13, color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=MUTED, lw=1), zorder=12, path_effects=halo)
    for h in wall:
        arrow(h["x"], -h["n"], h["lim"], BLUE, 6); q = pr(h["x"]); ax.plot(*q[:2], "o", ms=8.5, color=BLUE, mec="white", mew=1.4, zorder=8)
        label(h["x"], -h["n"] if h["wall"] == "d" else h["n"], h["lim"], 8)                                         # side and bottom walls: outside the horn; corner wall: inside
    for h in edge:
        for sg in (1, -1): arrow(h["x"], h["dir"] * sg, h["lim"], ORANGE, 7)
        q = pr(h["x"]); ax.plot(*q[:2], "o", ms=8.5, color=ORANGE, mec="white", mew=1.4, zorder=8); label(h["x"], h["dir"], h["lim"], 11)
    ax.set_aspect("equal"); ax.axis("off"); return pr


def thumbnail(ax, P, diag):
    """front view of the whole horn with the drawn quarter filled"""
    tip = P[np.arange(len(P)), P[:, :, 2].argmax(1)][:, :2]; q = np.vstack([tip, tip[::-1] * [-1, 1], tip * [-1, -1], tip[::-1] * [1, -1]]); ax.fill(q[:, 0], q[:, 1], color="#efede8", lw=0); ax.plot(q[:, 0], q[:, 1], color=MUTED, lw=1)
    f = np.vstack([[0, 0], tip * [1, -1]]); ax.fill(f[:, 0], f[:, 1], color="#cfccc4", lw=0)
    for l in (P[0], diag, P[-1]): l = l[: l[:, 2].argmax() + 1]; ax.plot(l[:, 0], -l[:, 1], color=INK, lw=1.3)
    r = P[0, 0, 0]; t = np.linspace(0, 2 * np.pi, 60); ax.fill(r * np.cos(t), r * np.sin(t), color="#d9e8fb", ec=MUTED, lw=1, zorder=3); ax.set_aspect("equal"); ax.axis("off")
    ax.text(0, -tip[:, 1].max() - 16, "front view: the quarter shown", ha="center", va="top", fontsize=11, color=MUTED)


def ruler(ax, wall, edge, a, title, last, proposed):
    w = [h for h in wall if h["wall"] == a]; e = [h for h in edge if h["wall"] == a]; R = e[0]["R"]
    if proposed: ax.fill_between([0, R], [0, SHARE * R], [0, -SHARE * R], color=BLUE, alpha=.10, lw=0)
    else: ax.fill_between([w[0]["R"], w[-1]["R"]], -w[0]["lim"], w[0]["lim"], color=BLUE, alpha=.10, lw=0)
    ax.plot([0, R], [0, 0], color=INK, lw=1.4, zorder=2)
    for h in w:
        ax.plot([h["R"]] * 2, [-h["lim"], h["lim"]], color=BLUE, lw=2.6, solid_capstyle="round", zorder=3); ax.plot(h["R"], 0, "o", ms=8, color=BLUE, mec="white", mew=1.3, zorder=4); ax.text(h["R"], h["lim"] + 3, f"±{h['lim']:.0f}", ha="center", va="bottom", fontsize=11, color=INK)
    for k, h in enumerate(e):
        x = R + 10 * k; ax.plot([x] * 2, [-h["lim"], h["lim"]], color=ORANGE, lw=2.6, solid_capstyle="round", zorder=3)
    ax.plot(R, 0, "o", ms=8, color=ORANGE, mec="white", mew=1.3, zorder=4); ax.text(R + 5 * (len(e) - 1), e[0]["lim"] + 3, f"±{e[0]['lim']:.0f}", ha="center", va="bottom", fontsize=11, color=INK)
    if not proposed: ax.annotate("", (w[-1]["R"] + 6, -14), (R - 6, -14), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=1)); ax.text((w[-1]["R"] + R) / 2, -17, "no wall handle", ha="center", va="top", fontsize=10.5, color=MUTED)
    ax.set_xlim(-6, 332); ax.set_ylim(-41, 41); ax.set_aspect("equal"); ax.set_title(title, loc="left", fontsize=12.5, color=INK, pad=2)
    ax.set_yticks([-20, 0, 20], ["20 in", "0", "20 out"]); ax.set_xticks(range(0, 301, 50), [str(x) for x in range(0, 301, 50)] if last else []); ax.tick_params(colors=MUTED, labelsize=10, length=0); ax.grid(axis="y", color="#e6e4df", lw=.8); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    if last: ax.set_xlabel("distance from the centre of the driver exit, mm", fontsize=11, color=MUTED)


def picture(P, lay, key, cam, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; wall, edge, diag = lay[key]; new = key == "proposed"
    fig = plt.figure(figsize=(16, 9), facecolor="white"); ax = fig.add_axes([.01, .085, .60, .775]); V = camera(*cam); draw3d(ax, P, wall, edge, diag, cam)
    q = (P.reshape(-1, 3) * [1, -1, 1]) @ V.T; x0, y0, x1, y1 = *(q[:, :2].min(0) - [22, 30]), *(q[:, :2].max(0) + [44, 34]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)      # same frame for both pictures
    fig.text(.02, .945, "Proposed: movement grows with distance from the driver" if new else "Today: every wall handle gets the same ±10 mm", fontsize=23, color=INK, weight="bold", va="center")
    q = [h for h in wall if h["wall"] == "h"]
    sub = (f"Limit = ±{SHARE:.0%} of the distance. Five places per line plus the mouth edge, each about 1.5 times farther out. The diagonal follows the corner." if new else
           f"Four places per wall, already closer together near the driver ({q[0]['R']:.0f}, {q[1]['R']:.0f}, {q[2]['R']:.0f}, {q[3]['R']:.0f} mm on the side wall). The outer part has none.")
    fig.text(.02, .895, sub, fontsize=14, color=MUTED, va="center"); thumbnail(fig.add_axes([.02, .13, .13, .17]), P, diag)
    for k, (a, t) in enumerate(WALLS): ruler(fig.add_axes([.635, .635 - .265 * k, .355, .225]), wall, edge, a, t + ("" if a != "d" else f", follows the corner (45° at the driver to {mouth(P):.0f}°)" if new else ", fixed at 45° (misses the corner)"), k == 2, new)
    y = .055; fig.text(.02, y, "●", color=BLUE, fontsize=13, va="center"); fig.text(.034, y, "wall handle: pushes straight in or out of the wall", color=INK, fontsize=12.5, va="center")
    fig.text(.33, y, "●", color=ORANGE, fontsize=13, va="center"); fig.text(.344, y, "mouth edge: moves " + ("in / out and forward / back" if new else "forward / back only"), color=INK, fontsize=12.5, va="center")
    fig.text(.02, .02, "Arrows at true length, labels in mm. Working FAV-013 horn (3c0f5201c601), one quarter; the other three mirror it.", color=MUTED, fontsize=11, va="center")
    fig.savefig(out, dpi=110); plt.close(fig)


def beam_by_angle(path, angles):
    """mean and wobble (standard deviation over frequency, 1.6-12.7 kHz) of the -6 dB beam width at each angle around the axis"""
    from scipy.spatial import Delaunay
    z = np.load(path, allow_pickle=True); d = z["balloon_dirs"]; th = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); ph = np.arctan2(d[:, 1], d[:, 0]); keep = np.flatnonzero(th <= 100); xy = np.c_[th * np.cos(ph), th * np.sin(ph)][keep]
    _, u = np.unique(np.round(xy, 6), axis=0, return_index=True); keep, xy = keep[u], xy[u]; tri = Delaunay(xy); S = 20 * np.log10(np.abs(z["p_balloon"]) + 1e-12)[:, keep]; f = z["freqs_hz"]; S = S[(f >= 1590) & (f <= 12800)]; out = []
    for A in np.radians(angles):
        q = np.arange(91.0)[:, None] * [np.cos(A), np.sin(A)]; i = tri.find_simplex(q); T = tri.transform[i]; b = np.einsum("kij,kj->ki", T[:, :2], q - T[:, 2]); b = np.c_[b, 1 - b.sum(1)]; s = np.einsum("fkj,kj->fk", S[:, tri.simplices[i]], b); s = s - s[:, :1]; w = []
        for r in s: k = np.flatnonzero(r < -6); w.append(180.0 if not len(k) else 2 * (k[0] - 1 + (r[k[0] - 1] + 6) / (r[k[0] - 1] - r[k[0]])))
        out.append((float(np.mean(w)), float(np.std(w))))
    return out


def lines_picture(P, B, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from tools.horn_sections import as_half, section
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; fig = plt.figure(figsize=(16, 8.2), facecolor="white"); c = mouth(P); ax = fig.add_axes([.03, .09, .50, .73]); h = as_half(P); tip = P[np.arange(len(P)), P[:, :, 2].argmax(1)]; z0 = min(tip[0, 2], tip[-1, 2])
    for k, z in enumerate((3, 37, 65, 93, 121, 149, 175)): q = section(h, z); q = q[len(q) // 2:]; q = q[~np.isnan(q).any(1)]; ax.plot(q[:, 0], q[:, 1], color=("#b9b5ab", "#a5a197", "#918d83")[min(k // 3, 2)], lw=1.4, zorder=2)
    ax.plot(tip[:, 0], tip[:, 1], color=INK, lw=2.2, zorder=3)
    for l, col, w, lab, at, off in ((diagonal(P, 45.0), MUTED, 2.2, "today: fixed at 45°,\nends almost on the top edge", .80, (-97, 0)), (diagonal(P, c), BLUE, 3.4, f"proposed: follows the corner,\n45° at the driver, {c:.0f}° at the mouth", .62, (14, -40))):
        l = l[: l[:, 2].argmax() + 1]; ax.plot(l[:, 0], l[:, 1], color=col, lw=w, ls="-" if col == BLUE else (0, (5, 3)), zorder=4); ax.plot(*l[-1, :2], "o", ms=11, color=col, mec="white", mew=1.6, zorder=5); q = l[int(at * len(l))]; ax.annotate(lab, q[:2], (q[0] + off[0], q[1] + off[1]), fontsize=13.5, color=INK, ha="left", va="center", bbox=dict(fc="white", ec="none", pad=3), arrowprops=dict(arrowstyle="-", color=col, lw=1), zorder=6)
    ax.plot([0, tip[0, 0]], [0, 0], color=INK, lw=1.2, zorder=1); ax.plot([0, 0], [0, tip[-1, 1]], color=INK, lw=1.2, zorder=1); ax.text(tip[0, 0] + 5, 0, "side (H)", fontsize=12.5, color=MUTED, va="center"); ax.text(0, tip[-1, 1] + 5, "top (V)", fontsize=12.5, color=MUTED, ha="center"); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-14, 238); ax.set_ylim(-8, 154)
    bx = fig.add_axes([.60, .17, .375, .60]); x, y = B["angles_deg"], B["wobble_deg"]; bx.plot(x, y, color=BLUE, lw=2.6, zorder=3); 
    for g, lab in ((0, "H"), (90, "V")): v = np.interp(g, x, y); bx.plot(g, v, "o", ms=11, color=ORANGE, mec="white", mew=1.6, zorder=4, clip_on=False)
    k = int(np.argmax(y)); bx.annotate(f"worst: ±{y[k]:.1f}° at {x[k]:.0f}°", (x[k], y[k]), (x[k] - 4, y[k] + .5), ha="center", fontsize=13.5, color=INK); bx.annotate("the score looks only\nat these two ends", (3, y[0] - .05), (15, 1.0), fontsize=13, color=INK, va="center", arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1)); bx.annotate("", (88, y[-1] - .08), (47, 1.0), arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1)); bx.plot(45, np.interp(45, x, y), "o", ms=11, color="white", mec=ORANGE, mew=2.2, zorder=4); bx.annotate("search guard at 45°,\nallowed up to ±5°", (46.5, np.interp(45, x, y) + .05), (60, 5.35), fontsize=13, color=INK, va="center", arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1))
    bx.set_xlim(0, 90); bx.set_ylim(0, 6.4); bx.set_xticks([0, 15, 30, 45, 60, 75, 90], ["0\nside", "15", "30", "45", "60", "75", "90\ntop"]); bx.set_yticks([0, 2, 4, 6], ["0", "±2°", "±4°", "±6°"]); bx.grid(axis="y", color="#e6e4df", lw=.8); bx.set_axisbelow(True); bx.tick_params(colors=MUTED, length=0, labelsize=11.5); bx.set_xlabel("listening angle around the horn axis, degrees", color=MUTED, fontsize=12)
    for q in bx.spines.values(): q.set_visible(False)
    bx.set_title("Beam wobble around the axis, 1.6 to 12.7 kHz", loc="left", fontsize=14.5, color=INK, pad=12)
    fig.text(.03, .935, "The diagonal belongs on the corner, and so does a listening angle", fontsize=23, color=INK, weight="bold", va="center"); fig.text(.03, .875, "One quarter of the working FAV-013 horn (3c0f5201c601), seen from the front. Thin lines are slices from driver to mouth, the dark line is the front edge.", fontsize=13, color=MUTED, va="center"); fig.savefig(out, dpi=110); plt.close(fig)


def viewer(P, lay, out):
    """the same two layouts as one page that can be turned; data goes into handle_layout_3d.template.html"""
    v3 = lambda q, n=2: [round(float(t), n) for t in q]; D = dict(surf=[[v3(q, 1) for q in row] for row in P[::3, ::4]], r0=round(float(P[0, 0, 0]), 2), z0=round(float(P[:, 0, 2].mean()), 2), layouts={})
    for k, (wall, edge, diag) in lay.items():
        D["layouts"][k] = dict(path=[v3(q, 1) for q in diag[::4]], wall=[dict(w=h["wall"], p=h["i"] + 1, x=v3(h["x"]), n=v3(h["n"], 4), R=round(h["R"]), l=round(h["lim"], 2)) for h in wall],
                               edge=[dict(w=h["wall"], x=v3(h["x"]), n=v3(h["dir"], 4), R=round(h["R"]), l=round(h["lim"], 2)) for h in edge])
    t = (Path(__file__).parent / "handle_layout_3d.template.html").read_text(encoding="utf8"); assert t.count("/*DATA*/null") == 1
    out.write_text(t.replace("/*DATA*/null", json.dumps(D, separators=(",", ":"))), encoding="utf8", newline="\n")


# ---------- does the proposal build? ----------
def fold_test(P, wall, count=40):
    """random proposed shapes: wall handles along the normal, mouth edge in/out and forward/back, 5 mm wall, shell mode grid"""
    from hornlab_search.design.generators.registry import GeneratorError
    from tools.horn_sections import check
    R = np.array([[next(h["R"] for h in wall if h["name"] == f"{a}{i + 1}") for a in "hdv"] for i in range(5)]); E = np.array([e["R"] for e in edges(P, mouth(P))]); ph = np.linspace(0, np.pi / 2, len(P)); az = HL.weights(ph, 3, mouth(P))
    u = np.linspace(0, 1, 20001); pk = basis(u, KNOTS).max(0); tip = P[:, :, 2].argmax(1)
    def shape(C, out, fwd):
        z0 = P[:, :1, 2]; dp = P[np.arange(len(P)), tip, 2][:, None] - z0; sh, rate = L.shift_law(np.where(np.arange(P.shape[1]) >= tip[:, None], 1.0, np.clip((P[:, :, 2] - z0) / dp, 0, 1))); mv = (az @ fwd)[:, None]
        if (1 + mv / dp * rate).min() < L.MIN_STRETCH: raise ValueError("front edge moved too far")
        Q = P.copy(); Q[:, :, 2] += mv * sh; s = arc(Q); t = np.clip((s / s[np.arange(len(P)), tip][:, None] - .35) / .65, 0, 1); d = (az @ out)[:, None] * t**3 * (10 - 15 * t + 6 * t * t)
        phi = np.arctan2(P[:, -1, 1], P[:, -1, 0])[:, None]; Q[..., 0] += d * np.cos(phi); Q[..., 1] += d * np.sin(phi); Q[0, :, 1] = Q[-1, :, 0] = 0
        s = arc(Q); u_ = s / s[:, -1:]; d = np.einsum("psi,psj,ij->ps", basis(u_, KNOTS) / pk, HL.weights(np.broadcast_to(ph[:, None], u_.shape), 3, HL.corner_along(u_, mouth(P))), C); Q = Q + (lame_shell.offset_quarter_surface(Q, 1.0)[0] - Q) * d[..., None]; Q[0, :, 1] = Q[-1, :, 0] = 0; return Q
    def ok(Q):
        if np.any(W._turns(Q) > W._turns(P)): return False
        try: W._shell(Q, 5.0, "grid"); return True
        except (GeneratorError, ValueError): return False
    zero = shape(np.zeros((5, 3)), np.zeros(3), np.zeros(3)); print("all zero = host:", float(np.abs(zero - P).max()), "mm")
    for share in (.10, .15):
        rng = np.random.default_rng(1); good = warn = 0
        for _ in range(count):
            try: Q = shape(rng.uniform(-1, 1, (5, 3)) * R * share, rng.uniform(-1, 1, 3) * E * share, rng.uniform(-1, 1, 3) * E * share); g = ok(Q)
            except ValueError: g = False
            good += g; warn += bool(g and check(Q)["warnings"])
        one = 0
        for k in range(21):
            for sg in (-1, 1): x = np.zeros(21); x[k] = sg * share; one += ok(shape(x[:15].reshape(5, 3) * R, x[15:18] * E, x[18:] * E))
        print(f"limit {share:.0%} of distance: {good}/{count} random shapes build, {warn} with a shape warning; one handle at its limit: {one}/42 build")


# ---------- measured effect ----------
def effects():
    """dB per mm in the H and V cuts (0-60 degrees, 1-12.7 kHz, log-frequency rms) of every stored one-handle probe"""
    db = lambda p: 20 * np.log10(np.abs(p) + 1e-12); T = []
    for name in ("h12_04d3", "h12_x08", "h12_beak", "h12_fav13", "h15_fav13", "h15_fav13_wide"):
        P, kn, _ = host(name); N = {"g_" + n["name"]: n for n in nodes(P, kn)}; keys = json.loads((RUN / name / "keys.json").read_text()); rows = [json.loads(l) for l in (RUN / name / "ledger.jsonl").read_text().splitlines()]
        def cuts(r):
            z = np.load(RUN / name / "designs" / r["hash"] / "response.npz", allow_pickle=True); out = []
            for c, a in (("p_h", "h_angles_deg"), ("p_v", "v_angles_deg")): d = db(z[c]); ang = z[a]; d = d - d[:, [np.argmin(abs(ang))]]; out.append(d[:, abs(ang) <= 60])
            return z["freqs_hz"], out
        f, b = cuts(rows[0]); m = (f >= 990) & (f <= 12800); w = np.gradient(np.log(f))[m]; w = w / w.sum()
        for r in rows:
            k = r["kind"].removeprefix("probe:")
            if not r["kind"].startswith("probe:") or not r["ok"] or k not in N: continue
            i = keys.index(k); mm = r["x"][i] - rows[0]["x"][i]; q = cuts(r)[1]; e = np.sqrt(sum(np.sum(w * np.mean(((q[c] - b[c])[m] / mm) ** 2, 1)) for c in (0, 1)) / 2)
            T.append(dict(run=name, handle=k, wall=k[2], distance_mm=round(N[k]["R"], 1), radius_mm=round(N[k]["r"], 1), db_per_mm=round(float(e), 4)))
    x, y = np.log([t["distance_mm"] for t in T]), np.log([t["db_per_mm"] for t in T]); g = [t["run"] + t["wall"] for t in T]; G = np.array([[a == b for b in sorted(set(g))] for a in g], float); X = np.c_[x, G]
    c = np.linalg.lstsq(X, y, rcond=None)[0]; res = y - X @ c; se = float(np.sqrt(res @ res / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X)[0, 0])); c1 = np.polyfit(x, y, 1)
    out = dict(what=effects.__doc__, power=round(-float(c[0]), 3), power_se=round(se, 3), one_line_fit=dict(power=round(-float(c1[0]), 3), at_100mm=round(float(np.exp(np.polyval(c1, np.log(100)))), 4)), rows=T)
    (EV / "data/handle_effects.json").write_text(json.dumps(out, indent=1) + "\n"); return out


def effect_chart(E, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; fig, ax = plt.subplots(figsize=(9.5, 5.6), facecolor="white"); T = E["rows"]
    for (a, lab), col in zip(WALLS, (BLUE, ORANGE, "#00b894")): q = [t for t in T if t["wall"] == a]; ax.plot([t["distance_mm"] for t in q], [t["db_per_mm"] for t in q], "o", ms=8, color=col, mec="white", mew=1.2, label=lab)
    x = np.geomspace(42, 215, 50); F = E["one_line_fit"]; ax.plot(x, F["at_100mm"] * (x / 100) ** -F["power"], color=INK, lw=2); ax.text(150, F["at_100mm"] * 1.5 ** -F["power"] * 1.42, "fit over all handles", color=INK, fontsize=11)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([50, 75, 100, 150, 200], ["50", "75", "100", "150", "200"]); ax.set_yticks([.04, .06, .1, .15, .25], ["0.04", "0.06", "0.10", "0.15", "0.25"]); ax.minorticks_off()
    ax.set_xlabel("distance from the centre of the driver exit, mm", color=MUTED); ax.set_ylabel("change in the sound pattern per mm of movement, dB", color=MUTED); ax.tick_params(colors=MUTED, length=0); ax.grid(color="#e6e4df", lw=.8); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.legend(frameon=False, loc="upper right"); ax.set_title(f"The farther a handle is from the driver, the less 1 mm does\n", loc="left", fontsize=15, color=INK, weight="bold")
    ax.text(0, 1.02, f"{len(T)} one-handle test solves on 6 runs (4 horns). Effect falls as distance to the power {E['power']:.2f} ± {E['power_se']:.2f}.", transform=ax.transAxes, color=MUTED, fontsize=11); fig.tight_layout(); fig.savefig(out, dpi=110); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--effects", action="store_true"); ap.add_argument("--fold-test", action="store_true"); ap.add_argument("--cam", nargs=2, type=float, default=(-92, 30)); a = ap.parse_args()
    P, lay = layouts(); fig = EV / "figures"
    for key in ("today", "proposed"):
        picture(P, lay, key, a.cam, fig / f"handles_{key}.png")
        for w, _ in WALLS: print(key, w, " ".join(f"{h['R']:.0f}mm ±{h['lim']:.1f}" for h in lay[key][0] if h["wall"] == w), "| edge", " ".join(f"{h['R']:.0f}mm ±{h['lim']:.0f} {h['kind']}" for h in lay[key][1] if h["wall"] == w))
    viewer(P, lay, fig / "handles_layout_3d.html"); f = EV / "data/beam_by_angle_L24.json"; dense = ROOT / "runs/20261227T020256Z-screen-a3004d/designs/e3f715270e27/response.npz"
    if a.effects or not f.exists(): g = list(range(0, 91, 5)); q = beam_by_angle(dense, g); f.write_text(json.dumps(dict(what=beam_by_angle.__doc__, design="3c0f5201c601, dense solve e3f715270e27", angles_deg=g, width_deg=[round(x[0], 1) for x in q], wobble_deg=[round(x[1], 2) for x in q])) + "\n")
    lines_picture(P, json.loads(f.read_text()), fig / "handle_lines.png")
    if a.fold_test: fold_test(P, lay["proposed"][0])
    f = EV / "data/handle_effects.json"; E = effects() if a.effects or not f.exists() else json.loads(f.read_text()); effect_chart(E, fig / "handle_effect_vs_distance.png"); print("power", E["power"], "+-", E["power_se"], "rows", len(E["rows"]))
