"""Solve one shape as a complete speaker (throat, cone, port) on the CPU, with a mesh that suits each band. speaker.py OUTDIR SHAPE [SHAPE ...] [--bands=low,mid,high,top] [--threads=4]
SHAPE = a name in one_body.SHAPES, or a .json file with one_body.BASE parameters. Restartable: finished frequencies are kept. Bands: 20 mm mesh to 1.2 kHz, 14 mm to 4 kHz, 7 mm round the horn to 8 kHz (throat only: the woofer is 50 dB down there)."""
import sys, json, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np
BANDS = dict(low=dict(size=20., rear=2., reach=None, tags=(2, 3, 4), f=[200., 280., 400., 500., 600., 650., 700., 750., 800., 850., 900., 950., 1000., 1070., 1130., 1200.]),
             mid=dict(size=14., rear=2., reach=None, tags=(2, 3, 4), f=[1350., 1500., 1700., 2000., 2300., 2600., 3000., 3400., 4000.]),
             high=dict(size=7., rear=3.5, reach=250., tags=(2,), f=[4600., 5300., 6100., 7000., 8000.]),
             top=dict(size=4.8, rear=5., reach=250., tags=(2,), f=[9200., 10600., 12700.]))
def params(k):
    import one_body as ob; p = dict(ob.SHAPES[k]) if k in ob.SHAPES else json.loads(Path(k).read_text()); return (k if k in ob.SHAPES else Path(k).stem), p
def make(out, k, band):
    """build one mesh, unless it is there already"""
    d = Path(out)/Path(k).stem/band; q = BANDS[band]                                          # shape 0 comes ready-made from separate.py
    if not (d/"mesh.msh").exists(): import one_body as ob; name, p = params(k); p.pop("fc", None); I, h = ob.horn_grid(p.pop("horn", ob.HOST), p.pop("horn_scale", 1.)); b = ob.Body(p, I); X, T, g = ob.build(b, q["size"], rear=q["rear"], reach=q["reach"]); ob.save(d, X, T, g, dict(shape=name, horn=h, size_mm=q["size"], p=b.p, facts=b.facts(), throat_radius_mm=float(np.hypot(*I[:, 0, :2].T).mean()), check=ob.check(X, T, g, b, I)))
    return d
def run(out, k, bands=("low", "mid", "high"), be=None, threads=4):
    import solve_cpu as sc
    for band in bands:
        d = make(out, k, band)
        if not (d/"fields.npz").exists(): be = sc.solve(d/"mesh.msh", d/"fields.npz", 0., BANDS[band]["f"], tags=BANDS[band]["tags"], backend=be, threads=threads) or be
    return be
if __name__ == "__main__":
    a = [x for x in sys.argv[2:] if not x.startswith("--")]; bands = next((x[8:].split(",") for x in sys.argv if x.startswith("--bands=")), ("low", "mid", "high")); n = int(next((x[10:] for x in sys.argv if x.startswith("--threads=")), 4)); be = None; t = time.time()
    for k in a: be = run(sys.argv[1], k, bands, be, n); print("SHAPE DONE", k, round(time.time()-t), "s", flush=True)
    if be is not None: import solve_cpu; solve_cpu.close()
