"""Front and from-below renders of the pulled horns on the 10- and 12-inch speakers (viz env)."""
import numpy as np, pyvista as pv; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
pv.OFF_SCREEN = True; B = Path(__file__).resolve().parents[1]; G = B/"geometry_pull"; F = ImageFont.truetype("arial.ttf", 20)
BOX = {"10": dict(w=300, h=470, d=320, y=94, r=130.5, c=105, S=220, z=70), "12": dict(w=420, h=620, d=420, y=140, r=157.6, c=130, S=250, z=70)}
def surf(a, flip=False):
    q = []
    for s in (1, -1): X = a*[s, 1, 1]; g = pv.StructuredGrid(X[..., 0], X[..., 1], X[..., 2]); q.append(g.extract_surface())
    return q[0].merge(q[1])
def speaker(f, w, view, size):
    b = BOX[w]; z = np.load(f); pl = pv.Plotter(off_screen=True, window_size=size); pl.set_background("white"); y0 = b["y"]+b["S"]; dz = b["z"]-z["outer"][..., 2].max()
    I, O = z["inner"], z["outer"]; rim = np.stack([I[:, -1], O[:, -1]], 1)
    for a in (I, O, rim): pl.add_mesh(surf(a+[0, y0, dz]), color=(.62, .64, .67), smooth_shading=True, specular=.25)
    H = b["h"]/2; pl.add_mesh(pv.Box((-b["w"]/2, b["w"]/2, -H, H, -b["d"], 0)), color=(.80, .74, .64)); pl.add_mesh(pv.Disc((0, b["y"], .8), b["c"], b["r"], (0, 0, 1), c_res=90), color=(.2, .2, .22)); pl.add_mesh(pv.Disc((0, b["y"], .8), 0, b["c"], (0, 0, 1), c_res=90), color=(.36, .36, .4))
    d, fo, s = {"front": ((0, 0, 1), (0, y0-.25*H, 0), 300), "below": ((.4, -.7, 1), (0, y0-60, 20), 290)}[view]; d = np.array(d, float); d /= np.linalg.norm(d); pl.camera.position = np.array(fo)+d*3000; pl.camera.focal_point = fo; pl.camera.up = (0, 1, 0); pl.enable_parallel_projection(); pl.camera.parallel_scale = s; im = Image.fromarray(pl.screenshot(return_img=True)); pl.close(); return im
N = {"X08": "X08 (X shape, ATH/Crowe)", "X09_a40": "X09 hourglass", "ATH_twinray": "ATH, low mouth", "JBL_biradial": "JBL bi-radial style", "AH_X": "AudioHorn-style X", "small_a6b3": "Small sculpted", "FAV013": "Favourite FAV-013"}
for w in ("10", "12"):
    C = [(t, v) for t in (0, 50, 100) for v in ("front", "below")]; sw, sh = 330, 300; I = Image.new("RGB", (150+sw*6, 40+sh*len(N)), "white"); D = ImageDraw.Draw(I)
    for j, t in enumerate(("original", "half pull-up", "full pull-up (follows the woofer)")): D.text((160+j*2*sw, 8), f"{w}-inch: {t}", fill=(0, 0, 0), font=F)
    for i, (n, l) in enumerate(N.items()):
        for k, s in enumerate(l.replace("(", "\n(").split("\n")): D.multiline_text((6, 120+i*sh+k*46), "\n".join([" ".join(s.split()[:2]), " ".join(s.split()[2:])]), fill=(0, 0, 0), font=F)
        for j, (t, v) in enumerate(C): I.paste(speaker(G/f"{n}_w{w}_t{t}.npz", w, v, (sw, sh)), (150+j*sw, 40+i*sh))
    I.save(B/f"figures/render_pullup_{w}in.png")
