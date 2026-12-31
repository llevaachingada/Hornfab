"""Draws the six figures of this folder. Pictures, textbook sums and numbers other branches solved. No solver.
    python figures.py            (needs matplotlib)
The horn outline is horn B1 (ff_w29), top centre line, mm from the driver exit, read from
docs/evidence/field_first_2026-12-29/data/walls/w29_wall.npy on branch claude/eloquent-mendel-inyaoo at 8d9062ab."""
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt; from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle, Polygon
OUT = Path(__file__).resolve().parents[1] / "figures"
INK, SOFT, LINE, FILL = "#191919", "#666666", "#c9c9c9", "#f3f3f1"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"              # wave out, returned wave, woofer
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 11, "text.color": INK})
ROLL = np.array([(0, 18.0), (11, 18.4), (22, 19.3), (34, 19.8), (46, 20.4), (59, 23.0), (71, 28.6), (83, 35.2), (95, 40.9), (107, 46.0), (118, 51.5), (129, 57.5), (140, 63.8), (151, 70.3), (162, 76.7), (172, 82.8), (183, 88.3), (193, 93.3), (202, 98.5), (210, 104.4), (217, 110.5), (222, 116.3), (227, 121.6), (232, 126.6), (235, 131.4), (237, 136.0), (238, 140.3), (238, 143.0), (237, 145.5), (236, 147.7), (234, 149.7), (232, 151.5), (229, 153.0), (226, 154.2), (223, 155.1), (219, 155.6)])
TOP = ROLL[:27]
height = lambda z: np.interp(z, TOP[:, 0], TOP[:, 1])


def arrow(a, p, q, c=SOFT, lw=1.6, bend=0.): a.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13, lw=lw, color=c, connectionstyle=f"arc3,rad={bend}", shrinkA=0, shrinkB=0))


def box(a, x, y, w, h, title, text, edge=LINE, face="white"):
    a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=face, ec=edge, lw=1.6)); n = text.count("\n") + 1; c = y + h / 2
    a.text(x + w / 2, c + 1.1 * n + .4, title, ha="center", va="center", weight="bold", size=11.5); a.text(x + w / 2, c - 1.6, text, ha="center", va="center", size=9.8, color=SOFT, linespacing=1.35)


def method():
    f = plt.figure(figsize=(12, 5.6), dpi=200, facecolor="white"); a = f.add_axes([0, 0, 1, 1]); a.set_xlim(0, 120); a.set_ylim(5, 61); a.axis("off")
    a.text(2, 57.5, "One method. The two lanes only differ in how they fill the table.", size=15, weight="bold", va="center")
    a.text(2, 51.6, "WAVE-BACK LANE", size=9.5, color=SOFT, weight="bold", va="center"); a.text(18.6, 51.6, "one map, any number of handles", size=9.5, color=SOFT, va="center")
    box(a, 2, 38, 19, 11, "Wave out", "the driver plays,\nread the wall", BLUE); box(a, 2, 24.5, 19, 11, "Wave back", "the listener plays,\nread the wall", ORANGE)
    box(a, 28, 31, 20, 11.5, "Wall map", "WHERE a push matters,\nevery spot at once"); box(a, 55, 31, 20, 11.5, "B-spline bumps", "WHAT a smooth,\nbuildable push looks like")
    arrow(a, (21.4, 43.2), (27.6, 38.6)); arrow(a, (21.4, 30.2), (27.6, 34.8)); a.text(51.5, 36.7, "\u00d7", size=20, ha="center", va="center", weight="bold"); arrow(a, (75.4, 36.7), (81.6, 36.7))
    box(a, 82, 30, 17, 13.5, "Slope table", "dB per mm,\nevery handle", INK, FILL); arrow(a, (99.4, 36.7), (103.6, 36.7)); box(a, 104, 28, 14.5, 17.5, "Best step", "HOW FAR,\nwith your\nshape rules\ninside", INK, FILL)
    a.text(111.2, 23.6, "solve the new horn\nfor real, then repeat", ha="center", va="center", size=9.5, color=SOFT, linespacing=1.35)
    a.text(2, 19.2, "HANDLE SEARCH", size=9.5, color=SOFT, weight="bold", va="center"); a.text(17.6, 19.2, "one solve per handle, 12 to 21 of them, before the first step", size=9.5, color=SOFT, va="center")
    for i, t in enumerate(("Nudge 1\nsolve", "Nudge 2\nsolve", "Nudge 3\nsolve", "\u00b7 \u00b7 \u00b7", "Nudge 21\nsolve")):
        x = 2 + i * 13.2; i == 3 or a.add_patch(FancyBboxPatch((x, 8), 11, 8, boxstyle="round,pad=0,rounding_size=1", fc="white", ec=LINE, lw=1.4)); a.text(x + 5.5, 12, t, ha="center", va="center", size=10, color=SOFT, linespacing=1.4)
    arrow(a, (66.4, 12), (90.5, 29.5), bend=.28); f.savefig(OUT / "one_method.png"); plt.close(f)


def horn(a, lw=2.2, lower=True):
    for m in (1, -1) if lower else (1,): a.plot(ROLL[:, 0], m * ROLL[:, 1], color=INK, lw=lw, solid_capstyle="round", solid_joinstyle="round")
    a.plot([0, 0], [-18, 18], color=BLUE, lw=5, solid_capstyle="butt")


def ports():
    f = plt.figure(figsize=(12, 5.2), dpi=200, facecolor="white"); f.text(.02, .945, "The same two waves answer three questions about a port, at every spot of the wall", size=15, weight="bold", va="center")
    say = (("1  How would it sound?", "Returned wave alone", "Level, timing and spread a woofer\nwould have if it came out here."), ("2  Does it hurt the treble?", "Wave out \u00d7 returned wave", "Where the product is small, a hole\nin the wall is almost unheard."), ("3  Does it load the driver?", "Wave out \u00d7 itself", "What the hole does to the load\nof the compression driver."))
    s = np.array([122., height(122.)])
    for i, (t, m, d) in enumerate(say):
        a = f.add_axes([.02 + i * .33, .02, .31, .86]); a.set_xlim(-45, 345); a.set_ylim(-285, 170); a.axis("off"); horn(a); a.plot(*s, "o", ms=11, mfc=AQUA, mec="white", mew=2, zorder=5); a.text(s[0] - 8, s[1] + 22, "port here?", ha="right", size=10.5, color=SOFT)
        if i in (1, 2): arrow(a, (7, 3), s - [11, 24], BLUE, 2.4)
        if i in (0, 1): arrow(a, (312, 0), s + [13, -7], ORANGE, 2.4); a.text(312, -10, "listener", ha="center", va="top", size=10, color=SOFT)
        if i == 2: arrow(a, s - [4, 33], (9, -9), BLUE, 2.4)
        a.text(-6, -30, "driver", ha="center", va="top", size=10, color=SOFT); a.text(-40, -188, t, size=13.5, weight="bold", va="center"); a.text(-40, -213, m, size=11, va="center"); a.text(-40, -251, d, size=10.5, color=SOFT, va="center", linespacing=1.4)
    f.savefig(OUT / "port_questions.png"); plt.close(f)


def zones():
    f = plt.figure(figsize=(12, 6.6), dpi=200, facecolor="white"); f.text(.02, .955, "How far out may a woofer enter the horn? Horn B1, side cut, to scale", size=15, weight="bold", va="center")
    a = f.add_axes([.005, .0, .60, .91]); a.set_xlim(-100, 300); a.set_ylim(-245, 172); a.axis("off"); a.set_aspect("equal", adjustable="box")
    for z0, z1, c, al in ((0, 95, ORANGE, .30), (95, 170, AQUA, .22)): z = np.linspace(z0, z1, 60); a.add_patch(Polygon(np.r_[np.c_[z, height(z)], np.c_[z[::-1], -height(z[::-1])]], closed=True, fc=c, alpha=al, ec="none"))
    horn(a); a.add_patch(Rectangle((-78, -76), 76, 152, fc=FILL, ec=SOFT, lw=1.3)); a.text(-40, 0, "1.4-inch\ncoaxial\ndriver", ha="center", va="center", size=9.8, color=SOFT, linespacing=1.35)
    for m in (1, -1): z = np.linspace(104, 136, 9); a.plot(z, m * height(z), color="white", lw=6, zorder=4); a.plot(z, m * height(z), color=AQUA, lw=3, ls=(0, (1.4, 1.1)), zorder=5)
    a.annotate("example port,\ndrawn, not solved", (119, 54), (62, 112), size=10, color=SOFT, ha="center", va="center", arrowprops=dict(arrowstyle="-", color=SOFT, lw=1), linespacing=1.3)
    for z1, c, t, yy in ((95, ORANGE, "95 mm, crossover at 1000 Hz", -182), (170, AQUA, "170 mm, crossover at 475 Hz", -208)): a.plot([0, z1], [yy, yy], color=c, lw=4, solid_capstyle="butt"); a.plot([z1, z1], [yy, -height(z1)], color=c, lw=1.2, ls=(0, (3, 2)), zorder=1); a.text(z1 + 6, yy, t, va="center", size=10.5, bbox=dict(fc="white", ec="none", pad=1.5))
    b = f.add_axes([.61, .0, .38, .91]); b.set_xlim(0, 100); b.set_ylim(0, 100); b.axis("off"); b.text(0, 86, "What the lower crossover changes", size=12.5, weight="bold", va="center")
    R = (("", "1000 Hz", "475 Hz"), ("Allowed section of the horn there", "94 cm\u00b2", "415 cm\u00b2"), ("Horn height at that spot", "82 mm", "163 mm"), ("Quarter wave from the diaphragm", "86 mm", "181 mm"), ("8-inch cone: first sideways mode\nof its chamber, over the crossover", "1.2 \u00d7", "2.6 \u00d7"), ("10-inch cone, the same", "0.96 \u00d7", "2.0 \u00d7"))
    for i, (k, u, v) in enumerate(R): y = 78 - i * 9.6 - (2 if i > 4 else 0); b.text(0, y, k, size=10.3, color=SOFT, va="center", linespacing=1.3); b.text(77, y, u, size=10.8, ha="right", va="center", color=SOFT if not i else INK); b.text(99, y, v, size=10.8, ha="right", va="center", weight="bold" if i else "normal", color=SOFT if not i else INK); i and b.plot([0, 99], [y + 4.9 + (.8 if i == 4 else 0), y + 4.9 + (.8 if i == 4 else 0)], color="#e6e6e6", lw=.8)
    b.text(0, 15.5, "Limit drawn here: the horn's section reaches a circle one\nwavelength round (rule from the Synergy patent).\nTextbook sums, no solve.", size=9.6, color=SOFT, va="center", linespacing=1.45); f.savefig(OUT / "entry_zone.png"); plt.close(f)


def family():
    f = plt.figure(figsize=(12, 8.2), dpi=200, facecolor="white"); f.text(.02, .963, "One family, one skin. The woofer plays in the open, or through ports. Never from under the lip", size=15, weight="bold", va="center")
    names = (("Horn on a box", "Woofer in the open, 310 mm below the horn.\nA gap and two edges between them."), ("One surface, woofer in the open", "The lip keeps curving and becomes the front.\nCone flush, nothing in front of it."), ("Multiple entry", "The woofer plays into the horn through\na chamber, a canal and a port."))
    low = ROLL[:27] * [1, -1]; rim = ROLL * [1, -1]; s = np.linspace(0, 1, 40); t = s * np.pi / 2
    for i, (name, d) in enumerate(names):
        a = f.add_axes([.015 + i * .333, .0, .315, .93]); a.set_xlim(-95, 315); a.set_ylim(-690, 200); a.axis("off"); a.set_aspect("equal", adjustable="box", anchor="N"); a.text(-90, -596, name, size=13.5, weight="bold", va="center"); a.text(-90, -648, d, size=10.3, color=SOFT, va="center", linespacing=1.4)
        a.plot([0, 0], [-18, 18], color=BLUE, lw=5, solid_capstyle="butt"); ink = lambda *q: a.plot(*np.array(q, float).T, color=INK, lw=2, solid_joinstyle="round"); i == 1 or a.plot(*ROLL.T, color=INK, lw=2)
        def cone(p, q, dep, core=32.): p, q = np.array(p, float), np.array(q, float); u = (q - p) / np.linalg.norm(q - p); n = np.array([u[1], -u[0]]); c = (p + q) / 2 + n * dep; a.add_patch(Polygon([p, c - u * core, c + u * core, q], closed=False, fill=False, ec=AQUA, lw=3.2, joinstyle="round"))
        if i == 0: a.plot(*rim.T, color=INK, lw=2); ink((-60, -160), (200, -160), (200, -168.5)); ink((200, -451.5), (200, -540), (-60, -540)); cone((200, -168.5), (200, -451.5), 62)
        if i == 1:
            a.plot(*ROLL[:27].T, color=INK, lw=2); ink(*np.c_[168 + 70 * np.cos(t), 143 + 40 * np.sin(t)], (-60, 183)); a.plot(*low.T, color=INK, lw=2); ink(*np.c_[238 - 16 * (3 * s ** 2 - 2 * s ** 3), -143 - 25.5 * s]); cone((222, -168.5), (222, -451.5), 62); ink((222, -451.5), *np.c_[222 - 74 * (1 - np.cos(t)), -494 - 46 * np.sin(t)], (-60, -540))
            a.plot([224, 306], [-166.5, -84.5], color=AQUA, lw=1.6, ls=(0, (4, 3))); a.text(246, -178, "free view,\n45\u00b0 or more", size=10.3, color=SOFT, ha="left", va="top", linespacing=1.3)
        if i == 2:
            z = low[:, 0]; ink(*low[z < 104], (104, -height(104.))); ink((136, -height(136.)), *low[z > 136]); a.plot(*rim[26:].T, color=INK, lw=2); u = np.array([.891, -.454]); n = np.array([-.454, -.891]); w = lambda q, off: np.array([q, -height(q)]) + n * off; p0 = w(66., 64); p1 = p0 + u * 200
            ink(w(136., 0), w(136., 30) + u * 5, p1 - u * 14 + n * -24, p1); ink(w(104., 0), w(104., 30) - u * 5, p0 - n * 22, p0); cone(p0, p1, 46, 26)
            for q, p, o in (("port", w(120., -3), (152, 22)), ("canal", w(121., 17), (196, -16)), ("chamber", w(172., 44), (246, -56))): a.annotate(q, tuple(p), o, size=10.5, color=SOFT, ha="center", va="center", arrowprops=dict(arrowstyle="-", color=SOFT, lw=1))
    f.savefig(OUT / "one_family.png"); plt.close(f)


#: up-and-down error after tuning, dB, from docs/evidence/one_surface_tuning_2026-12-29/data/tune_today.json and tune_tuck.json, last step, branch claude/nifty-bell-hrfrn9 at da9b8754
HZ = [800, 850, 900, 1000, 1130, 1270, 1430, 1600, 1800, 2000]
OPEN = [2.519, 2.545, 2.114, 1.403, 1.427, .993, .828, .75, .765, .786]
TUCK = [1.374, 1.587, 1.441, .876, .604, .851, .667, .918, .658, .686]


def tuck():
    f = plt.figure(figsize=(12, 5.4), dpi=200, facecolor="white"); f.text(.02, .94, "The tuck only helped next to an 800 Hz crossover", size=15, weight="bold", va="center"); f.text(.02, .875, "Up-and-down error after tuning, dB. Lower is better. Both bodies cross at 800 Hz", size=11, color=SOFT, va="center")
    a = f.add_axes([.055, .13, .60, .68]); a.axvspan(765, 1190, color=FILL, lw=0); a.plot(HZ, TUCK, color="#8a8a8a", lw=2, marker="o", ms=6, mec="white", mew=1.2); a.plot(HZ, OPEN, color=AQUA, lw=2.4, marker="o", ms=7, mec="white", mew=1.2)
    a.set_xscale("log"); a.set_xlim(765, 2060); a.set_ylim(0, 3); a.set_xticks([800, 1000, 1270, 1600, 2000]); a.set_xticklabels(["800 Hz", "1000", "1270", "1600", "2000"]); a.xaxis.minorticks_off(); a.set_yticks([0, 1, 2, 3]); a.grid(axis="y", color="#e6e6e6", lw=.8); a.set_axisbelow(True); a.tick_params(length=0, colors=SOFT, labelsize=10.5); [a.spines[k].set_visible(False) for k in ("top", "right", "left")]; a.spines["bottom"].set_color(LINE)
    a.text(905, 2.32, "Woofer in the open", size=11.5, weight="bold", va="bottom"); a.text(818, 1.06, "Tucked", size=11.5, color=SOFT, weight="bold", va="top"); a.text(1270, 1.3, "From here up: no real difference", size=10.5, color=SOFT, ha="left", va="center")
    b = f.add_axes([.69, .13, .30, .72]); b.set_xlim(0, 100); b.set_ylim(0, 100); b.axis("off"); b.text(0, 92, "A slightly lower crossover does the job", size=12.5, weight="bold", va="center"); b.text(0, 84, "Horn B1, 12-inch in the open at 310 mm.\nBeam up and down, 800 Hz to 2 kHz:", size=10.8, color=SOFT, va="top", linespacing=1.5)
    for y, k, v in ((62, "Cross at 700 Hz", "56\u00b0 \u00b1 3"), (53, "750 Hz", "53\u00b0 \u00b1 3"), (44, "900 Hz", "56\u00b0 \u00b1 6"), (35, "1000 Hz", "56\u00b0 \u00b1 13")): b.text(0, y, k, size=10.8, va="center"); b.text(84, y, v, size=10.8, va="center", ha="right", weight="bold"); b.plot([0, 84], [y - 4.5, y - 4.5], color="#e6e6e6", lw=.8)
    b.text(0, 27, "Stored solves replayed, no tuning,\nwoofer moved 30 mm on paper.", size=9.8, color=SOFT, va="top", linespacing=1.45); f.savefig(OUT / "no_tuck.png"); plt.close(f)


#: full beam up and down, degrees, part F of crossover_replay.txt
BHZ = [504, 534, 566, 599, 635, 673, 713, 755, 800, 848, 898, 951, 1008, 1068, 1131, 1199, 1270, 1345, 1425, 1510, 1600, 1695, 1796, 1903, 2016, 2136, 2263, 2397, 2540, 2691, 2851, 3020, 3200, 3390, 3592, 3805, 4032]
B475 = [76, 72, 72, 74, 78, 80, 81, 116, 118, 81, 78, 75, 74, 74, 72, 70, 66, 64, 63, 60, 58, 58, 56, 56, 59, 60, 62, 60, 54, 54, 50, 52, 54, 54, 54, 55, 54]
B700 = [177, 166, 106, 82, 68, 60, 58, 56, 55, 53, 50, 49, 52, 57, 58, 58, 57, 58, 58, 57, 56, 56, 55, 56, 58, 60, 62, 58, 54, 54, 50, 52, 54, 54, 54, 55, 54]
B1000 = [180, 180, 180, 180, 152, 132, 114, 98, 88, 86, 62, 48, 39, 38, 42, 46, 50, 54, 58, 58, 57, 56, 56, 56, 59, 60, 62, 60, 54, 54, 50, 52, 54, 54, 54, 55, 54]


def crossover():
    f = plt.figure(figsize=(12, 5.6), dpi=200, facecolor="white"); f.text(.02, .945, "Crossing at 700 Hz holds one beam. 475 Hz wanders, 1000 Hz pinches", size=15, weight="bold", va="center"); f.text(.02, .885, "Full beam up and down, 6 dB down, degrees. Horn B1, 12-inch in the open 310 mm below. Stored solves replayed, nothing tuned", size=11, color=SOFT, va="center")
    a = f.add_axes([.055, .11, .925, .72]); a.axhspan(45, 55, color=AQUA, alpha=.13, lw=0); a.plot(BHZ, B475, color="#9a9a9a", lw=2); a.plot(BHZ, B1000, color=ORANGE, lw=2); a.plot(BHZ, B700, color=AQUA, lw=3.2)
    a.set_xscale("log"); a.set_xlim(462, 4200); a.set_ylim(0, 185); a.set_xticks([500, 700, 1000, 1500, 2000, 3000, 4000]); a.set_xticklabels(["500 Hz", "700", "1000", "1500", "2000", "3000", "4000"]); a.xaxis.minorticks_off(); a.set_yticks([0, 50, 100, 150]); a.grid(axis="y", color="#e6e6e6", lw=.8); a.set_axisbelow(True); a.tick_params(length=0, colors=SOFT, labelsize=10.5); [a.spines[k].set_visible(False) for k in ("top", "right", "left")]; a.spines["bottom"].set_color(LINE)
    a.text(812, 121, "475 Hz", size=11.5, color=SOFT, weight="bold", va="bottom"); a.text(700, 128, "1000 Hz", size=11.5, weight="bold", va="center"); a.text(1085, 30, "pinches to 38\u00b0", size=10.5, color=SOFT, va="top"); a.text(548, 33, "700 Hz", size=11.5, weight="bold", va="center"); a.annotate("", (668, 58), (612, 40), arrowprops=dict(arrowstyle="-", color=SOFT, lw=1)); a.text(4120, 41, "your window, 45 to 55\u00b0", size=10.5, color=SOFT, ha="right", va="top")
    f.savefig(OUT / "crossover.png"); plt.close(f)


if __name__ == "__main__": OUT.mkdir(exist_ok=True); method(); ports(); zones(); family(); tuck(); crossover(); print("ok", OUT)
