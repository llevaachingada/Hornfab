from pathlib import Path; s = (Path(__file__).with_name("render_pull.py")).read_text(encoding="utf8").split("N = {")[0]; exec(s)
G2 = G; C = [("X08", "X08, reference\n481 x 305 mm before trimming"), ("9f2a3abf1a1b", "Pinched, 50° search\n266 x 232 mm"), ("112940720ff8", "Pinched, 60° search\n239 x 223 mm")]; V = [("front", (0, 0, 1)), ("angle", (.75, .25, 1)), ("side", (1, 0, .0001))]; sw, sh = 400, 470
def sp(h, w, d):
    b = BOX[w]; z = np.load(G/f"rp_{h}_{w}.npz"); y0 = b["y"]+b["S"]; I, O = z["inner"], z["outer"]; dz = float(z["p"])-max(O[..., 2].max(), I[..., 2].max()); pl = pv.Plotter(off_screen=True, window_size=(sw, sh)); pl.set_background("white")
    for a in (I, O, np.stack([I[:, -1], O[:, -1]], 1)): pl.add_mesh(surf(a+[0, y0, dz]), color=(.62, .64, .67), smooth_shading=True, specular=.25)
    H = b["h"]/2; pl.add_mesh(pv.Box((-b["w"]/2, b["w"]/2, -H, H, -b["d"], 0)), color=(.80, .74, .64)); pl.add_mesh(pv.Disc((0, b["y"], .8), b["c"], b["r"], (0, 0, 1), c_res=90), color=(.2, .2, .22)); pl.add_mesh(pv.Disc((0, b["y"], .8), 0, b["c"], (0, 0, 1), c_res=90), color=(.36, .36, .4))
    fo = np.array((0, 110, -100.)); d = np.array(d, float); d /= np.linalg.norm(d); pl.camera.position = fo+d*3000; pl.camera.focal_point = fo; pl.camera.up = (0, 1, 0); pl.enable_parallel_projection(); pl.camera.parallel_scale = 440; im = Image.fromarray(pl.screenshot(return_img=True)); pl.close(); return im
for w in ("10", "12"):
    im = Image.new("RGB", (250+3*sw, 45+3*sh), "white"); D = ImageDraw.Draw(im); D.text((10, 10), f"{w}-inch woofer", fill=(0, 0, 0), font=F)
    for j, (v, d) in enumerate(V):
        D.text((250+j*sw+170, 10), v, fill=(0, 0, 0), font=F)
        for i, (h, l) in enumerate(C): im.paste(sp(h, w, d), (250+j*sw, 45+i*sh))
    for i, (h, l) in enumerate(C): D.multiline_text((10, 220+i*sh), l.replace(" before", "\nbefore"), fill=(0, 0, 0), font=F)
    im.save(B/f"figures/render_pinched_{w}in.png")
