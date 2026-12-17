"""Front and three-quarter renders of solved archive horns with pinched (sideways hourglass) mouths. Same scale for all."""
import sys; sys.argv = [sys.argv[0], sys.argv[1]]; exec(open(__file__.replace("render_archive_hourglass", "render_asym")).read().split("H = {")[0])
import csv; from types import SimpleNamespace as NS
D = {r["hash"]: NS(**{k: (float(v) if k in ("w", "h", "centre_h", "bw_h", "bw_v", "rms_h", "rms_v") and v else v) for k, v in r.items()}) for r in csv.DictReader(open(Path(__file__).resolve().parents[1]/"data/hourglass/pinched.csv"))}
N = ["96fbce12e4f8", "b102a46e544a", "318efcdc0f28", "bba5f39b825b", "293583ca457d"]
I = Image.new("RGB", (len(N)*420, 900), "white"); d = ImageDraw.Draw(I); F = ImageFont.truetype("arial.ttf", 17)
for j, h in enumerate(N):
    r = D[h]; g = full(ROOT/"runs"/r.run/"designs"/h/"mesh.msh"); g.points -= [0, 0, g.points[:, 2].max()]
    d.text((j*420+10, 6), f"{h}  ({str(r.fam).replace('?', 'Crowe-X type')})\n{r.w:.0f} wide, {r.h:.0f} tall, {r.centre_h:.0f} at centre\ncoverage {r.bw_h:.0f} x {r.bw_v:.0f}, wobble {r.rms_h:.1f} / {r.rms_v:.1f}", fill=(20, 20, 20), font=F)
    for k, v in enumerate(((0, 0, 1), (.75, .4, 1))):
        pl = pv.Plotter(off_screen=True, window_size=(420, 400)); pl.set_background("white"); pl.add_mesh(g.compute_normals(feature_angle=40, split_vertices=True, auto_orient_normals=False), color=(.62, .64, .67), smooth_shading=True, specular=.25); q = np.array(v)/np.linalg.norm(v); pl.camera.position = q*3000+[0, 0, -120*k]; pl.camera.focal_point = (0, 0, -120*k); pl.camera.up = (0, 1, 0); pl.enable_parallel_projection(); pl.camera.parallel_scale = 300; I.paste(Image.fromarray(pl.screenshot(return_img=True)), (j*420, 75+k*410)); pl.close()
I.save(OUT/"render_archive_hourglass.png"); print(N)
