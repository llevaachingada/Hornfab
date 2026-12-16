import sys; from pathlib import Path; s = (Path(__file__).with_name("render_v25.py")).read_text(encoding="utf8").split("VW = {k:")[0].replace("geometry_pinch/v25", "geometry_pinch/ten").replace("k[3:].replace", "k[4:].replace"); exec(s)
import re; tx = (Path(__file__).with_name("ten_variants.py")).read_text(encoding="utf8"); TT = dict(re.findall(r'"(T\d\d\w*)": \("([^"]+)"', tx)); VW = {k: ("10" if "ten" in k else "12") for k in D if "low" in D[k]}; VS = {k: float(v) for k, v in re.findall(r'"(T10\w+)": .*?S=(\d+)', tx)}
def top(k, sc, wh):
    z = np.load(Q/f"{k}.npz"); a = "half" in z.files; I, O = (z["half"], z["half_outer"]) if a else (z["inner"], z["outer"]); p = pv.Plotter(off_screen=True, window_size=wh, lighting="none"); p.set_background("white"); p.enable_anti_aliasing("ssaa"); qs = [(1, 1), (-1, 1)] if a else [(1, 1), (-1, 1), (1, -1), (-1, -1)]; c = np.array([0, 0, I[..., 2].max()/2])
    for m in (I, O, np.stack([I[:, -1], O[:, -1]], 1), np.stack([I[:, 0], O[:, 0]], 1)): p.add_mesh(quad(m, qs), color=COL, smooth_shading=True, specular=.45, specular_power=25, ambient=.16, diffuse=.75)
    for l, i in (((-700, 1000, 300), .7), ((900, 700, 500), .4)): p.add_light(pv.Light(position=tuple(c+np.array(l)), focal_point=tuple(c), intensity=i))
    p.camera.position = c+np.array([0, 2500, 0]); p.camera.focal_point = c; p.camera.up = (0, 0, -1); p.enable_parallel_projection(); p.camera.parallel_scale = sc; im = Image.fromarray(p.screenshot(return_img=True)); p.close(); return im
def sheet(ks, views, cols, wh, name):
    cw = wh[0]*len(views)+16; ch = wh[1]+52; n = -(-len(ks)//cols); im = Image.new("RGB", (cw*cols, ch*n), "white"); dr = ImageDraw.Draw(im)
    for i, k in enumerate(ks):
        x, y = (i % cols)*cw, (i//cols)*ch; d = D[k]; dr.text((x+8, y+4), f"{k[:3]}  {TT[k]}", fill=(0, 0, 0), font=F); dr.text((x+8, y+29), f"{d['size'][0]} x {d['size'][1]} x {d['size'][2]} mm, working mouth {d['work'][0]} x {d['work'][1]}, throat narrows to {2*d['waist']:.0f} mm, top and bottom lead by {d['lead']:.0f} mm"+(f", {VW[k]}-inch at {VS[k]:.0f} mm" if k in VW else ""), fill=(90, 90, 90), font=f2)
        for j, v in enumerate(views): im.paste(top(k, v["sc"], wh) if v.get("top") else scene(k, wh=wh, **v), (x+j*wh[0], y+50))
    im.save(B/f"figures/{name}.png")
fr, an, tp, cu = dict(d=(0, 0, 1), sc=178), dict(d=(.75, .5, 1), sc=178), dict(top=True, sc=200), dict(d=(0, 1, .42), sc=195, cut="h"); sym = [k for k in D if k not in VW]
if len(sys.argv) > 1: sheet(sys.argv[1].split(","), [fr, an, tp, cu], 1, (460, 380), sys.argv[2])
else:
    sheet(sym, [fr, an, tp, cu], 2, (400, 270), "ten_symmetric"); sheet(list(VW), [dict(d=(0, 0, 1), sc=235, box=True), dict(d=(.75, .3, 1), sc=235, box=True), tp, cu], 1, (400, 380), "ten_asymmetric")
