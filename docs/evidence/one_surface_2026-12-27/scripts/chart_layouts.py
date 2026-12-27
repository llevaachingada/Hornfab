"""Side views to scale: today's speaker, the three layouts to compare next, and the one master curve with its handles. Horn = FAV-013 tuned from its own point grid, as it is or 1.3 times larger. Drawings, not solved shapes. chart_layouts.py LAYOUTS.png CURVE.png"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, one_body as ob; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
W = ob.WOOFERS["12PR300"]; INK, MUTE, HORN, SAD, WOOF, BOX = "#1f1f1e", "#6b6a65", "#2a78d6", "#d9480f", "#1b8a5a", "#f1eee6"
def horn(scale):
    """upper and lower centre line, z = 0 at the lip"""
    I, _ = ob.horn_grid(ob.HOST, scale); q = I[-1]; j = int(q[:, 2].argmax()); return q[:j+1, 2]-q[j, 2], q[:j+1, 1]
def bez(*P): t = np.linspace(0, 1, 60)[:, None]; a, b, c, d = np.array(P, float); return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
def woofer(ax, S, d, c="#8d8a80", turn=0., at=None):
    """cone, frame and magnet in outline; turn = degrees the woofer looks up, at = where the middle of its opening sits when turned"""
    r = np.radians(turn); T = lambda P: (np.array(P, float)-[-d, -S])@np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])+(at if at is not None else [-d, -S]); L = lambda P, w: ax.plot(*T(P).T, color=c, lw=w); u = np.linspace(-1, 1, 30); cap = np.c_[-d-62+16*(1-u*u), -S+42*u]
    ax.fill(*T(np.vstack([[(-d, -S-W["ring"]), (-d, -S-W["rc"])], cap, [(-d, -S+W["rc"]), (-d, -S+W["ring"])]])).T, color="white"); L(cap, 2.2); L([(-d-141, -S-85), (-d-141, -S+85)], 1.1)
    for q in (1, -1): L([(-d-62, -S+q*42), (-d, -S+q*W["rc"]), (-d, -S+q*W["ring"])], 2.2); L([(-d-6, -S+q*W["ring"]), (-d-6, -S+q*W["frame"]), (-d-20, -S+q*W["frame"]), (-d-75, -S+q*110), (-d-75, -S+q*85), (-d-141, -S+q*85)], 1.1)
def panel(ax, title, scale, S, d, note, paper, cut=False, shared=False):
    z, y = horn(scale); h = y[-1]; top = h+45; ax.add_patch(plt.Rectangle((-420, top-950), 420, 950, fc=BOX, ec="none")); ax.plot([0, -420, -420, 0], [top, top, top-950, top-950], color=INK, lw=1.4); ax.fill(np.r_[z, z[::-1]], np.r_[y, -y[::-1]], color="white"); ax.plot(z, y, color=HORN, lw=2.6); ax.plot([0, 0], [h, top], color=INK, lw=1.4)
    lo = -S-W["ring"]; up = -S+W["ring"]; ax.plot([0, 0], [-h if shared else lo-(38 if d else 0), top-950], color=INK, lw=1.4)
    if shared: ax.plot(z[z < -95], -y[z < -95], color=HORN, lw=2.6); ax.plot(z[z > -28], -y[z > -28], color=HORN, lw=2.6); m = (z >= -95) & (z <= -28); ax.plot(z[m], -y[m], color=HORN, lw=2.6, ls=(0, (1.2, 1.2)))
    else: ax.plot(z, -y, color=HORN, lw=2.6)
    if not shared:
        if d: ax.fill([0, -d, -d, 0], [lo-38, lo, up, -h-8], color="white"); ax.plot([-d, 0], [lo, lo-38], color=WOOF, lw=2.6); ax.plot([0, 0], [-h, -h-8], color=SAD, lw=3); ax.plot([0, -d], [-h-8, up], color=SAD, lw=2.6)
        else: ax.plot([0, 0], [-h, up], color=SAD, lw=3)
    woofer(ax, S, d, **(dict(turn=60., at=np.array([-143., -146.])) if shared else {})); ax.plot([z[0], z[0]], [y[0], -y[0]], color=INK, lw=3); ax.add_patch(plt.Rectangle((z[0]-88, -52), 86, 104, fc="#d8d5cb", ec="#8d8a80", lw=1))
    if not shared: ax.annotate("", (38, 0), (38, -S), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2)); ax.text(48, -S/2, f"{S:.0f}", va="center", fontsize=11, color=INK)
    ax.annotate("", (-452, h), (-452, -h), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2)); ax.text(-462, 0, f"{2*h:.0f}", va="center", ha="right", fontsize=11, color=INK)
    ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=8); ax.text(-420, top-985, note, fontsize=9.3, color=MUTE, va="top", linespacing=1.35); ax.text(-28, top-925, paper, fontsize=17, fontweight="bold", color=INK, ha="right", va="bottom"); ax.set_aspect("equal"); ax.set_xlim(-545, 110); ax.set_ylim(top-1075, top+12); ax.axis("off")
def layouts(out):
    F, A = plt.subplots(1, 4, figsize=(14.6, 6.9), layout="constrained"); panel(A[0], "Today", 1., 300, 57, "Horn finished first, woofer hung\nunder it. A step where the\nmorph should be.", "2.0 dB"); panel(A[1], "A  Taller mouth", 1.3, 342, 57, "Horn 30 % larger in all directions.\nHorn and woofer side by side.\nBox about 650 mm wide.", "1.5 dB")
    panel(A[2], "B  Woofer tucked under the horn", 1.3, 275, 75, "The same larger horn. The woofer\nslides back and up behind the\nhorn's floor. The lip stays whole.", "1.1 dB"); panel(A[3], "C  One mouth for both", 1.3, 175, 108, "The woofer plays through openings\nin the horn's own floor.\nOnly if you want to go there.", "not known", shared=True)
    F.suptitle("Side views to scale, mm. Large number: how far the vertical beam is off a steady one, 800 to 2000 Hz, best filter. Today solved, A and B on paper", fontsize=11, color=INK); F.savefig(out, dpi=110); plt.close(F)
def curve(out):
    """layout B as ONE line from the top edge to the bottom edge, coloured by zone, with the handles"""
    z, y = horn(1.3); h = y[-1]; S, d = 290., 72.; F, ax = plt.subplots(figsize=(11.2, 9.4), layout="constrained"); top = h+62; bot = top-900; up, lo = -S+W["ring"], -S-W["ring"]; q = np.flatnonzero(z < -42)[-1]; wall = np.c_[z, y][:q+1]; e = wall[-1]; t = wall[-1]-wall[-3]; t /= np.hypot(*t); M = np.array([1, -1])
    roll = np.vstack([bez(e, e+20*t, (-6, h-22), (-6, h+2)), bez((-6, h+2), (-6, top-14), (-42, top), (-95, top))]); a, b = np.array([-7., -h+4]), np.array([-21., -h-9])
    crest = np.vstack([bez(e*M, (e+20*t)*M, a+[0, 14], a), bez(a, a-[0, 9], b+[9, -1], b), bez(b, b+[-15, 2], (-d+22, up-15), (-d, up))]); guide = bez((-d, lo), (-44, lo-22), (-4, lo-40), (-2, lo-100)); edge = np.vstack([[(-2, lo-100), (-2, bot+100)], bez((-2, bot+100), (-2, bot+26), (-34, bot), (-95, bot))])
    cone = np.array([(-d-62, -S+42), (-d-46, -S), (-d-62, -S-42)]); P = np.vstack([roll[::-1], wall[::-1], wall*M, crest, cone, guide, edge]); ax.fill(np.r_[-420, P[:, 0], -420], np.r_[top, P[:, 1], bot], color=BOX); ax.plot([-95, -420, -420, -95], [top, top, bot, bot], color=INK, lw=1.4)
    for c, L in ((MUTE, roll), (HORN, wall), (HORN, wall*M), (SAD, crest), (WOOF, guide), (MUTE, edge)): ax.plot(*L.T, color=c, lw=4, solid_capstyle="round")
    woofer(ax, S, d); ax.plot([z[0]]*2, [y[0], -y[0]], color=INK, lw=3); ax.add_patch(plt.Rectangle((z[0]-88, -52), 86, 104, fc="#d8d5cb", ec="#8d8a80", lw=1))
    def tag(n, xy, yt, s, c): ax.plot([xy[0], 62], [xy[1], yt], color=c, lw=1.1); ax.plot(*xy, "o", ms=9, mfc="white", mec=c, mew=2, zorder=5); ax.text(70, yt, f"{n}  {s}", fontsize=11.5, color=INK, va="center")
    tag(1, roll[75], h+44, "roll of the top lip", MUTE); tag(2, (float(np.interp(100, y, z)), 100.), 100, "horn wall: angle and flare", HORN); tag(3, a, -h+46, "crest: how far forward, how high", SAD); tag(4, b, -h-4, "crest: radius, and how much it dips in the middle", SAD); tag(5, crest[150], -h-54, "back of the crest: slope", SAD); tag(6, (-d-46, -S), -S, "woofer: distance to the horn axis, depth", WOOF); tag(7, guide[28], lo-18, "guide floor: slope and length", WOOF); tag(8, edge[34], bot+40, "edge: radius, taper", MUTE)
    for s, c, yy in (("HORN ZONE", HORN, 118), ("ZONE BETWEEN", SAD, -128), ("WOOFER ZONE", WOOF, -S-30)): ax.text(-405, yy, s, color=c, fontsize=12.5, fontweight="bold", va="center")
    ax.set_title("One curve, top edge to bottom edge. Three zones, eight groups of handles", loc="left", fontsize=14, fontweight="bold", color=INK); ax.text(-420, bot-26, "Side cut. A drawing, not a solved shape. The same handles fade out towards the side walls, so the front stays one surface.", fontsize=10.5, color=MUTE); ax.set_aspect("equal"); ax.set_xlim(-430, 420); ax.set_ylim(bot-40, top+12); ax.axis("off"); F.savefig(out, dpi=110); plt.close(F)
if __name__ == "__main__": layouts(sys.argv[1]); curve(sys.argv[2])
