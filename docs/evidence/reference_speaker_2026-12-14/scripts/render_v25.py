import json; from pathlib import Path; s = Path(__file__).with_name("render_pinch.py").read_text(encoding="utf8").split("ALL = [")[0]; exec(s)
Q = B/"geometry_pinch/v25"; D = json.loads((Q/"variants.json").read_text()); BX = {"10": (300, 470, 320, 94, 130.5, 105), "12": (420, 620, 420, 140, 157.6, 130)}; f2 = ImageFont.truetype("arial.ttf", 17)
T = {k: k[3:].replace("_", " ") for k in D}
def quad(a, qs):
    m = pv.MultiBlock()
    for s in qs: X = a*[s[0], s[1], 1]; m.append(pv.StructuredGrid(X[..., 0], X[..., 1], X[..., 2]).extract_surface(algorithm=None))
    return m
def scene(k, d, sc, wh, box=False, cut=None, fo=None):
    z = np.load(Q/f"{k}.npz"); p = pv.Plotter(off_screen=True, window_size=wh, lighting="none"); p.set_background("white"); p.enable_anti_aliasing("ssaa"); asy = "half" in z.files; I, O = (z["half"], z["half_outer"]) if asy else (z["inner"], z["outer"]); qs = [(1, 1), (-1, 1)] if asy else [(1, 1), (-1, 1), (1, -1), (-1, -1)]; off = np.zeros(3); c = np.array([0, 0, (I[..., 2].max()+I[..., 2].min())/2])
    if cut == "h": I, O = (I[:len(I)//2+1], O[:len(O)//2+1]) if asy else (I, O); qs = [(1, 1), (-1, 1)] if asy else [(1, -1), (-1, -1)]
    if box and asy:
        w, h, dp, y, r, cone = BX[VW[k]]; S = VS[k]; off = np.array([0, y+S, D[k]["forward"]-max(I[..., 2].max(), O[..., 2].max())]); p.add_mesh(pv.Box((-w/2, w/2, -h/2, h/2, -dp, 0)), color=(.72, .62, .47), ambient=.25); p.add_mesh(pv.Disc(center=(0, y, .8), inner=cone, outer=r, normal=(0, 0, 1), c_res=90), color=(.16, .16, .18)); p.add_mesh(pv.Disc(center=(0, y, .8), inner=0, outer=cone, normal=(0, 0, 1), c_res=90), color=(.34, .34, .38)); c = np.array([0, y+S*.45, -40.])
    for a in (I, O, np.stack([I[:, -1], O[:, -1]], 1), np.stack([I[:, 0], O[:, 0]], 1)): p.add_mesh(quad(a+off, qs) if not (box and asy) else quad(a, qs).combine().translate(off), color=COL, smooth_shading=True, specular=.45, specular_power=25, ambient=.16, diffuse=.75)
    if cut == "h":
        i = -1 if asy else 0
        for s in (1, -1): a = np.stack([I[i], O[i]], 1)*[s, 1, 1]; p.add_mesh(pv.StructuredGrid(a[..., 0], a[..., 1], a[..., 2]).extract_surface(algorithm=None), color=(.82, .30, .18), ambient=.5)
    d = np.array(d, float); d /= np.linalg.norm(d); up = (0, 1, 0) if abs(d[1]) < .85 else (0, 0, 1)
    for l, i in (((-900, 1100, 900), .62), ((1100, 300, 700), .38), ((0, -800, 900), .18)): p.add_light(pv.Light(position=tuple(c+np.array(l)), focal_point=tuple(c), intensity=i))
    p.camera.position = c+d*2500; p.camera.focal_point = c; p.camera.up = up; p.enable_parallel_projection(); p.camera.parallel_scale = sc; im = Image.fromarray(p.screenshot(return_img=True)); p.close(); return im
VW = {k: ("10" if "asym10" in k else "12") for k in D if "asym" in k}; VS = {"18_asym10_best60": 205, "19_asym10_real_throat": 220, "20_asym10_flat_ridge": 205, "21_asym10_fav013": 220, "22_asym10_gentle": 210, "23_asym12_best60": 245, "24_asym12_wide": 250, "25_asym12_ridge": 245}
def sheet(ks, views, cols, wh, name):
    cw = wh[0]*len(views)+14; ch = wh[1]+50; n = -(-len(ks)//cols); im = Image.new("RGB", (cw*cols, ch*n), "white"); dr = ImageDraw.Draw(im)
    for i, k in enumerate(ks):
        x, y = (i % cols)*cw, (i//cols)*ch; d = D[k]; dr.text((x+8, y+4), f"{k[:2]}  {T[k]}", fill=(0, 0, 0), font=F); dr.text((x+8, y+28), f"{d['size'][0]} x {d['size'][1]} x {d['size'][2]} mm, throat narrows to {2*d['waist']:.0f} mm wide"+(f", {VW[k]}-inch at {VS[k]} mm" if k in VW else ""), fill=(90, 90, 90), font=f2)
        for j, v in enumerate(views): im.paste(scene(k, wh=wh, **v), (x+j*wh[0], y+48))
    im.save(B/f"figures/{name}.png")
fr, an, cu = dict(d=(0, 0, 1), sc=142), dict(d=(.62, .5, 1), sc=142), dict(d=(0, 1, .42), sc=132, cut="h"); sym = [k for k in D if k not in VW]
sheet(sym, [fr, an, cu], 2, (400, 320), "v25_symmetric"); sheet(list(VW), [dict(d=(0, 0, 1), sc=235, box=True), dict(d=(.75, .3, 1), sc=235, box=True), dict(d=(0, -.25, 1), sc=150), cu], 1, (430, 400), "v25_asymmetric")
