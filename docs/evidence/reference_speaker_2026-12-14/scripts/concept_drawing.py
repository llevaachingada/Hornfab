"""Dimensioned concept: 12-inch reference box with the adjustable horn sled, nominal and proposed pose. Real 7432 mesh outline."""
import json, sys; from pathlib import Path; import numpy as np, meshio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle, Circle
ROOT = Path(__file__).resolve().parents[4]; H = Path(__file__).resolve().parents[1]; c = json.load(open(ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in/case.json"))
X = meshio.read(c["horn_mesh_path"]).points*1e3; D = X[:, 2].max()
fig, ax = plt.subplots(1, 2, figsize=(15, 8.5))
def side(a, y, mouth, col, lab, ls="-"):
    k = abs(X[:, 0]) < 4; z = X[k, 2]-D+mouth; a.scatter(z, X[k, 1]+y, s=1, color=col); a.scatter(z, -X[k, 1]+y, s=1, color=col)
    tz = mouth-D; a.add_patch(Rectangle((tz-75, y-62), 75, 124, fc="none", ec=col, ls=ls, lw=1.5)); a.add_patch(Rectangle((tz-105, y-20), 30, 40, fc="none", ec=col, ls=":", lw=1)); a.plot([], [], color=col, ls=ls, label=lab)
a = ax[0]; a.add_patch(Rectangle((-420, -310), 420, 620, fc="#efebe3", ec="#333")); a.add_patch(Rectangle((-36, -310), 36, 620, fc="#d9d2c3", ec="#333"))
a.plot([0, 0], [140-130, 140+130], color="#b03030", lw=6); a.add_patch(Rectangle((-140.6, 140-157.6), 140.6, 315.2, fc="none", ec="#b03030", ls="--"))
a.add_patch(Rectangle((-380, 310), 360, 20, fc="#9aa", ec="#333")); a.text(-375, 334, "sled rails: z 0-160 mm forward, y by spacers 0-140 mm", fontsize=8)
side(a, 508.2, 0., "#888888", "nominal (solved): mouth at baffle, spacing 368")
side(a, 405.2, 80., "#1f6fb4", "proposed: mouth 80 mm forward, 103 mm lower, spacing 265", "--")
for y, t in ((140, "cone centre y 140"), (310, "cabinet top y 310"), (405.2, "horn axis 405")): a.axhline(y, color="#bbb", lw=.6); a.text(150, y+4, t, fontsize=8)
a.annotate("", (120, 140), (120, 405.2), arrowprops=dict(arrowstyle="<->")); a.text(124, 270, "265", fontsize=9)
a.set_aspect("equal"); a.set_xlim(-460, 330); a.set_ylim(-340, 720); a.set_title("Side section, 12-inch reference (mm; baffle z = 0)"); a.legend(loc="lower right", fontsize=8); a.grid(alpha=.2)
b = ax[1]; b.add_patch(Rectangle((-210, -310), 420, 620, fc="#efebe3", ec="#333")); b.add_patch(Circle((0, 140), 157.6, fc="none", ec="#b03030", ls="--")); b.add_patch(Circle((0, 140), 130.2, fc="#e5c9c9", ec="#b03030"))
b.add_patch(Rectangle((-60, -150), 120, 40, fc="#cfd", ec="#333")); b.text(-58, -170, "slot port ~117 cm2 (front or rear, tested)", fontsize=8)
b.add_patch(Rectangle((-200, -300), 400, 120, fc="none", ec="#777", ls=":")); b.text(-195, -292, "replaceable lower baffle insert / terminal + test access", fontsize=8)
Y = 405.2; ring = X[(X[:, 2] > D-8)]; b.scatter(ring[:, 0], ring[:, 1]+Y, s=1, color="#1f6fb4"); b.scatter(ring[:, 0], -ring[:, 1]+Y, s=1, color="#1f6fb4")
b.add_patch(Rectangle((-180, -180), 360, 360, fc="none", ec="#bbb", ls="--")); b.text(-200, 690, "replaceable 36 mm baffle insert: 12-in (283 cutout) or 10-in (230)", fontsize=8)
b.set_aspect("equal"); b.set_xlim(-300, 300); b.set_ylim(-340, 720); b.set_title("Front view, proposed pose (horn mouth outline at 405 mm axis)"); b.grid(alpha=.2)
plt.tight_layout(); plt.savefig(H/"figures/reference_concept.png", dpi=115)
