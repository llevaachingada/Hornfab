"""Assembled-speaker renders: real horn meshes on the 10in_28L box (300 x 470 x 320, 10PR320 at y 94 mm), horn axis 314 mm, foremost point +70 mm. Woofer and port are simplified drawings.
Colour on the asymmetric horns = distance from symmetric X08 (mm). Run in the viz env."""
import numpy as np, meshio, pyvista as pv, sys; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
pv.OFF_SCREEN = True; ROOT = Path(__file__).resolve().parents[4]; A = ROOT/"runs/analysis/woofer_live48_20261215/asym_x08_native"; SP = Path(sys.argv[1]); OUT = Path(__file__).resolve().parents[1]/"figures"
def full(p):
    m = meshio.read(p); T = np.vstack([c.data for c in m.cells if c.type == "triangle"]); P = m.points.copy(); P *= 1000 if np.ptp(P[:, 0]) < 5 else 1
    for ax in (0, 1):
        if P[:, ax].min() > -1: n = len(P); Q = P.copy(); Q[:, ax] *= -1; P = np.vstack([P, Q]); T = np.vstack([T, T[:, ::-1]+n])
    return pv.PolyData(P, np.c_[np.full(len(T), 3), T]).clean(tolerance=1e-5)
H = {"X08 symmetric": full(A/"N/horn_full.msh"), "Reshaped lower lip (E1_D80)": full(A/"E1_D80/horn_full.msh"), "Shallower lower half (F_dav-5)": full(A/"F_dav-5/horn_full.msh"), "Lip + shallower half (D60_F3)": full(A/"D60_F3/horn_full.msh"), "Hourglass mouth (X09, strong pinch)": full(SP/"mesh/hg_a40_ab71/mesh.msh")}
REF = H["X08 symmetric"]
def scene(pl, h, box=True, diff=False, z=70.):
    g = h.copy(); g = g.translate((0, 314., z-g.points[:, 2].max()), inplace=False); n = g.compute_normals(feature_angle=40, split_vertices=True, auto_orient_normals=False)
    if diff:
        r = REF.translate((0, 314., z-REF.points[:, 2].max()), inplace=False); d = np.abs(np.asarray(n.compute_implicit_distance(r)["implicit_distance"])); n["mm"] = d; pl.add_mesh(n, scalars="mm", cmap="YlOrRd", clim=(0, 20), smooth_shading=True, show_scalar_bar=False, specular=.2)
    else: pl.add_mesh(n, color=(.62, .64, .67), smooth_shading=True, specular=.25)
    if box:
        pl.add_mesh(pv.Box((-150, 150, -235, 235, -320, 0)), color=(.80, .74, .64), show_edges=False); pl.add_mesh(pv.Disc((0, 94, .8), 105, 130.5, (0, 0, 1), c_res=90), color=(.2, .2, .22)); c = pv.Cone(center=(0, 94, 2), direction=(0, 0, 1), height=36, radius=104, resolution=90, capping=False)
        pl.add_mesh(pv.Disc((0, 94, 1.2), 0, 104, (0, 0, 1), c_res=90), color=(.33, .33, .36)); pl.add_mesh(pv.Disc((0, -145, .8), 0, 49, (0, 0, 1), c_res=60), color=(.1, .1, .1))
VIEW = {"front": ((0, .0, 1), (0, 118, 0), 375), "three-quarter": ((.75, .35, 1), (0, 115, -60), 400), "side": ((1, 0, 0), (0, 118, -110), 375), "from below": ((.35, -.75, 1), (0, 240, 20), 300)}
def shot(h, v, box=True, diff=False, size=(560, 620), fov=None):
    pl = pv.Plotter(off_screen=True, window_size=size); pl.set_background("white"); scene(pl, h, box, diff); d, f, s = VIEW[v]; d = np.array(d, float); d /= np.linalg.norm(d); pl.camera.position = np.array(f)+d*2500; pl.camera.focal_point = f; pl.camera.up = (0, 1, 0); pl.enable_parallel_projection(); pl.camera.parallel_scale = fov or s; pl.enable_anti_aliasing("ssaa"); im = pl.screenshot(return_img=True); pl.close(); return Image.fromarray(im)
F = ImageFont.truetype("arial.ttf", 22)
def sheet(names, views, out, **k):
    S = [[shot(H[n], v, diff=(k.get("diff", False) and n != "X08 symmetric"), size=k.get("size", (560, 620)), fov=k.get("fov")) for v in views] for n in names]; w, h = S[0][0].size; I = Image.new("RGB", (w*len(views)+10, (h+36)*len(names)), "white"); D = ImageDraw.Draw(I)
    for i, n in enumerate(names):
        D.text((12, i*(h+36)+6), n+(k.get("note", "") if n != "X08 symmetric" else ""), fill=(20, 20, 20), font=F)
        for j, im in enumerate(S[i]): I.paste(im, (j*w+5, i*(h+36)+36))
    I.save(OUT/out); print(out, I.size)
sheet(list(H), list(VIEW), "render_speakers_asym_hourglass.png", size=(480, 520))
