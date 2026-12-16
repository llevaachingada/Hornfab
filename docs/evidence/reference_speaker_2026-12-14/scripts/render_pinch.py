import numpy as np, pyvista as pv, sys; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
pv.OFF_SCREEN = True; B = Path(__file__).resolve().parents[1]; F = ImageFont.truetype("arial.ttf", 21); COL = (.90, .88, .80); N = {"A": "A: closest to\nthe real part", "B": "B: long,\ngradual pinch", "C": "C: soft pinch", "D": "D: rectangular\nmouth"}; W, H = 520, 430
def parts(k, quads):
    z = np.load(B/f"geometry_pinch/option_{k}.npz"); I, O = z["inner"], z["outer"]; m = pv.MultiBlock()
    for a in (I, O, np.stack([I[:, -1], O[:, -1]], 1), np.stack([I[:, 0], O[:, 0]], 1)):
        for s in quads: X = a*[s[0], s[1], 1]; m.append(pv.StructuredGrid(X[..., 0], X[..., 1], X[..., 2]).extract_surface(algorithm=None))
    return m
def faces(k, plane):                                # solid wall shown on the cut
    z = np.load(B/f"geometry_pinch/option_{k}.npz"); i = 0 if plane == "h" else -1; m = pv.MultiBlock()
    for s in (1, -1): a = np.stack([z["inner"][i], z["outer"][i]], 1)*([s, 1, 1] if plane == "h" else [1, s, 1]); m.append(pv.StructuredGrid(a[..., 0], a[..., 1], a[..., 2]).extract_surface(algorithm=None))
    return m
ALL = [(1, 1), (-1, 1), (1, -1), (-1, -1)]; V = [("front", ALL, None, (0, 0, 1), 150, 0), ("angle", ALL, None, (.62, .5, 1), 150, 0), ("looking into the throat", ALL, None, (.28, .3, 1), 62, -60), ("cut across the middle, from above", [(1, -1), (-1, -1)], "h", (0, 1, .42), 140, 0), ("cut down the middle, from the side", [(-1, 1), (-1, -1)], "v", (1, .12, .42), 140, 0)]
def shot(k, q, pl_, d, sc, dz):
    p = pv.Plotter(off_screen=True, window_size=(W, H), lighting="none"); p.set_background("white"); p.enable_anti_aliasing("ssaa")
    for b in parts(k, q): p.add_mesh(b, color=COL, smooth_shading=True, specular=.45, specular_power=25, ambient=.16, diffuse=.75)
    if pl_:
        for b in faces(k, pl_): p.add_mesh(b, color=(.82, .30, .18), ambient=.5)
    z = np.load(B/f"geometry_pinch/option_{k}.npz")["inner"][..., 2]; c = np.array([0, 0, (z.max()+z.min())/2+dz]); d = np.array(d, float); d /= np.linalg.norm(d); up = (0, 1, 0) if abs(d[1]) < .85 else (0, 0, 1)
    for l, i in (((-900, 1100, 900), .62), ((1100, 300, 700), .38), ((0, -800, 900), .18)): p.add_light(pv.Light(position=tuple(c+np.array(l)), focal_point=tuple(c), intensity=i))
    p.camera.position = c+d*2000; p.camera.focal_point = c; p.camera.up = up; p.enable_parallel_projection(); p.camera.parallel_scale = sc; im = Image.fromarray(p.screenshot(return_img=True)); p.close(); return im
im = Image.new("RGB", (170+W*len(V), 44+H*4), "white"); D = ImageDraw.Draw(im)
for j, v in enumerate(V): D.text((180+j*W, 12), v[0], fill=(0, 0, 0), font=F)
for i, k in enumerate(N):
    D.multiline_text((8, 44+i*H+H//2-25), N[k], fill=(0, 0, 0), font=F)
    for j, v in enumerate(V): im.paste(shot(k, *v[1:]), (170+j*W, 44+i*H))
im.save(B/"figures/pinch_options_render.png")
