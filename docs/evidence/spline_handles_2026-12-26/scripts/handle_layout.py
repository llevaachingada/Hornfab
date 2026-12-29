"""Where the spline handles sit, which way they push and how far they may go: today against a distance-scaled proposal.

    .venv\\Scripts\\python.exe docs\\evidence\\spline_handles_2026-12-26\\scripts\\handle_layout.py [--effects] [--fold-test]

CPU only, no solve. Host = the L24 horn, frozen in configs/h15_fav13_wide.yaml. Writes figures/handles_*.png and
figures/handles_layout_3d.html. ``--effects`` reads the stored probe solves in runs/ again (not in git) and rewrites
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

SHARE = 0.10                                                    # proposal: limit = this share of the distance to the driver centre
KNOTS = (.018, .045, .085, .145, .24, .39, .59, .78, .93)       # five places, each about 1.5 x farther out than the last
WALLS = (("h", "Side wall"), ("d", "45° corner wall"), ("v", "Top / bottom wall"))
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"


def host(name="h15_fav13_wide"):
    c = yaml.safe_load((EV / f"configs/{name}.yaml").read_text()); g = c["generator"]["rows"]; P = np.asarray(g["points"], float)
    return (L.move_front_edge(P, c["seed_params"]) if g["type"] == L.KIND else P), g["knots"], c["bounds"]


def arc(P): return np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)], 1)


def basis(u, kn): return np.stack([np.nan_to_num(BSpline.basis_element(np.asarray(kn[i:i + 5]), extrapolate=False)(u)) for i in range(len(kn) - 4)], -1)


def nodes(P, kn):
    """place, outward normal and straight-line distance to the centre of the driver exit, for every wall handle"""
    u = np.linspace(0, 1, 20001); up = u[basis(u, kn).argmax(0)]; s = arc(P); unit = lame_shell.offset_quarter_surface(P, 1.0)[0] - P
    O = np.array([0, 0, P[:, 0, 2].mean()]); out = []
    for a, j in zip("hdv", (0, (len(P) - 1) // 2, len(P) - 1)):
        for i, t in enumerate(up * s[j, -1]):
            at = lambda q: np.array([np.interp(t, s[j], q[j, :, k]) for k in range(3)])
            x, n = at(P), at(unit); out.append(dict(name=f"{a}{i + 1}", wall=a, i=i, x=x, n=n / np.linalg.norm(n), R=float(np.linalg.norm(x - O)), r=float(np.hypot(*x[:2])), s=float(t)))
    return out


def edges(P):
    O = np.array([0, 0, P[:, 0, 2].mean()]); tip = P[:, :, 2].argmax(1); out = []
    for a, j, d in (("h", 0, (1, 0, 0)), ("d", (len(P) - 1) // 2, None), ("v", len(P) - 1, (0, 1, 0))):
        x = P[j, tip[j]]; d = np.array(d, float) if d else np.array([x[0], x[1], 0]) / np.hypot(*x[:2]); out.append(dict(wall=a, x=x, radial=d, R=float(np.linalg.norm(x - O))))
    return out


def layouts():
    P, kn, bd = host(); now = nodes(P, kn); new = nodes(P, KNOTS); e = edges(P)
    for n in now: n["lim"] = float(bd["g_" + n["name"]]["hi"])
    for n in new: n["lim"] = SHARE * n["R"]
    A = [dict(q, dir=np.array([0, 0, 1.0]), lim=float(bd["g_l" + q["wall"]]["hi"]), kind="forward / back") for q in e]
    B = [dict(q, dir=d, lim=SHARE * q["R"], kind=k) for q in e for d, k in ((q["radial"], "in / out"), (np.array([0, 0, 1.0]), "forward / back"))]
    return P, dict(today=(now, A), proposed=(new, B))


# ---------- picture ----------
def camera(az, el):
    a, e = np.radians(az), np.radians(el); c = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)]); r = np.cross([0, 1, 0], c); r /= np.linalg.norm(r); return np.stack([r, np.cross(c, r), c])


def draw3d(ax, P, wall, edge, cam):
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
    for j in (0, (len(P) - 1) // 2, len(P) - 1): l = pr(P[j]); ax.plot(l[:, 0], l[:, 1], color=INK, lw=1.5, zorder=5)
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


def thumbnail(ax, P):
    """front view of the whole horn with the drawn quarter filled"""
    tip = P[np.arange(len(P)), P[:, :, 2].argmax(1)][:, :2]; q = np.vstack([tip, tip[::-1] * [-1, 1], tip * [-1, -1], tip[::-1] * [1, -1]]); ax.fill(q[:, 0], q[:, 1], color="#efede8", lw=0); ax.plot(q[:, 0], q[:, 1], color=MUTED, lw=1)
    f = np.vstack([[0, 0], tip * [1, -1]]); ax.fill(f[:, 0], f[:, 1], color="#cfccc4", lw=0)
    for j in (0, (len(P) - 1) // 2, len(P) - 1): ax.plot([0, tip[j, 0]], [0, -tip[j, 1]], color=INK, lw=1.3)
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
    ax.set_xlim(-6, 322); ax.set_ylim(-41, 41); ax.set_aspect("equal"); ax.set_title(title, loc="left", fontsize=12.5, color=INK, pad=2)
    ax.set_yticks([-20, 0, 20], ["20 in", "0", "20 out"]); ax.set_xticks(range(0, 301, 50), [str(x) for x in range(0, 301, 50)] if last else []); ax.tick_params(colors=MUTED, labelsize=10, length=0); ax.grid(axis="y", color="#e6e4df", lw=.8); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    if last: ax.set_xlabel("distance from the centre of the driver exit, mm", fontsize=11, color=MUTED)


def picture(P, lay, key, cam, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]; wall, edge = lay[key]; new = key == "proposed"
    fig = plt.figure(figsize=(16, 9), facecolor="white"); ax = fig.add_axes([.01, .085, .60, .775]); V = camera(*cam); draw3d(ax, P, wall, edge, cam)
    q = (P.reshape(-1, 3) * [1, -1, 1]) @ V.T; x0, y0, x1, y1 = *(q[:, :2].min(0) - [22, 30]), *(q[:, :2].max(0) + [44, 34]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)      # same frame for both pictures
    fig.text(.02, .945, "Proposed: movement grows with distance from the driver" if new else "Today: every wall handle gets the same ±10 mm", fontsize=23, color=INK, weight="bold", va="center")
    q = [h for h in wall if h["wall"] == "h"]
    sub = (f"Limit = ±{SHARE:.0%} of the distance. Five places per wall plus the mouth edge, each about 1.5 times farther out than the last." if new else
           f"Four places per wall, already closer together near the driver ({q[0]['R']:.0f}, {q[1]['R']:.0f}, {q[2]['R']:.0f}, {q[3]['R']:.0f} mm on the side wall). The outer part has none.")
    fig.text(.02, .895, sub, fontsize=14, color=MUTED, va="center"); thumbnail(fig.add_axes([.02, .13, .13, .17]), P)
    for k, (a, t) in enumerate(WALLS): ruler(fig.add_axes([.635, .635 - .265 * k, .355, .225]), wall, edge, a, t, k == 2, new)
    y = .055; fig.text(.02, y, "●", color=BLUE, fontsize=13, va="center"); fig.text(.034, y, "wall handle: pushes straight in or out of the wall", color=INK, fontsize=12.5, va="center")
    fig.text(.33, y, "●", color=ORANGE, fontsize=13, va="center"); fig.text(.344, y, "mouth edge: moves " + ("in / out and forward / back" if new else "forward / back only"), color=INK, fontsize=12.5, va="center")
    fig.text(.02, .02, "Arrows at true length, labels in mm. Working FAV-013 horn (3c0f5201c601), one quarter; the other three mirror it.", color=MUTED, fontsize=11, va="center")
    fig.savefig(out, dpi=110); plt.close(fig)


def viewer(P, lay, out):
    """the same two layouts as one page that can be turned; data goes into handle_layout_3d.template.html"""
    v3 = lambda q, n=2: [round(float(t), n) for t in q]; D = dict(surf=[[v3(q, 1) for q in row] for row in P[::3, ::4]], r0=round(float(P[0, 0, 0]), 2), z0=round(float(P[:, 0, 2].mean()), 2), layouts={})
    for k, (wall, edge) in lay.items():
        D["layouts"][k] = dict(wall=[dict(w=h["wall"], p=h["i"] + 1, x=v3(h["x"]), n=v3(h["n"], 4), R=round(h["R"]), l=round(h["lim"], 2)) for h in wall],
                               edge=[dict(w=h["wall"], x=v3(h["x"]), n=v3(h["dir"], 4), R=round(h["R"]), l=round(h["lim"], 2)) for h in edge])
    t = (Path(__file__).parent / "handle_layout_3d.template.html").read_text(encoding="utf8"); assert t.count("/*DATA*/null") == 1
    out.write_text(t.replace("/*DATA*/null", json.dumps(D, separators=(",", ":"))), encoding="utf8", newline="\n")


# ---------- does the proposal build? ----------
def fold_test(P, wall, count=40):
    """random proposed shapes: wall handles along the normal, mouth edge in/out and forward/back, 5 mm wall, shell mode grid"""
    from hornlab_search.design.generators.registry import GeneratorError
    from tools.horn_sections import check
    R = np.array([[next(h["R"] for h in wall if h["name"] == f"{a}{i + 1}") for a in "hdv"] for i in range(5)]); E = np.array([e["R"] for e in edges(P)]); az = W.azimuth(np.linspace(0, np.pi / 2, len(P)))
    u = np.linspace(0, 1, 20001); pk = basis(u, KNOTS).max(0); tip = P[:, :, 2].argmax(1)
    def shape(C, out, fwd):
        Q = L.move_front_edge(P, dict(zip(L.LIP_KNOBS, fwd))).copy(); s = arc(Q); t = np.clip((s / s[np.arange(len(P)), tip][:, None] - .35) / .65, 0, 1); d = (az @ out)[:, None] * t**3 * (10 - 15 * t + 6 * t * t)
        phi = np.arctan2(P[:, -1, 1], P[:, -1, 0])[:, None]; Q[..., 0] += d * np.cos(phi); Q[..., 1] += d * np.sin(phi); Q[0, :, 1] = Q[-1, :, 0] = 0
        s = arc(Q); d = np.einsum("psi,pj,ij->ps", basis(s / s[:, -1:], KNOTS) / pk, az, C); Q = Q + (lame_shell.offset_quarter_surface(Q, 1.0)[0] - Q) * d[..., None]; Q[0, :, 1] = Q[-1, :, 0] = 0; return Q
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
    viewer(P, lay, fig / "handles_layout_3d.html")
    if a.fold_test: fold_test(P, lay["proposed"][0])
    f = EV / "data/handle_effects.json"; E = effects() if a.effects or not f.exists() else json.loads(f.read_text()); effect_chart(E, fig / "handle_effect_vs_distance.png"); print("power", E["power"], "+-", E["power_se"], "rows", len(E["rows"]))
