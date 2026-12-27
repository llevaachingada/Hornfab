"""Build and solve a list of bodies on the CPU, coarse mesh, crossover region only: which woofer guide sizes do what. sweep.py LIST.json OUTDIR [size_mm]
LIST.json: {"name": {parameter: value, ...}, ...}; the parameters are those of one_body.BASE. Restartable. Coarse mesh is checked against the fine one in the README."""
import sys, json, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from concurrent.futures import ProcessPoolExecutor
FREQS = [500., 650., 750., 825., 900., 1050., 1300.]
def make(a):
    name, p, out, size = a; import one_body as ob; d = Path(out)/name
    if (d/"mesh.msh").exists(): return name, "kept"
    try: I, h = ob.horn_grid(p.pop("horn", ob.HOST)); b = ob.Body(p, I); X, T, g = ob.build(b, size); ob.save(d, X, T, g, dict(shape=name, horn=h, size_mm=size, p=b.p, facts=b.facts(), check=ob.check(X, T, g, b, I))); return name, "built"
    except Exception as e: return name, "FAILED "+repr(e)[:200]
if __name__ == "__main__":
    L = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2]); size = float(sys.argv[3]) if len(sys.argv) > 3 else 28.; t = time.time()
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(make, [(k, dict(v), str(out), size) for k, v in L.items()]))
    print({k: v for k, v in R.items()}, round(time.time()-t), "s", flush=True); import solve_cpu as sc; be = None
    for k in L:
        if R[k].startswith("FAILED") or (out/k/"fields.npz").exists(): continue
        be = sc.solve(out/k/"mesh.msh", out/k/"fields.npz", 0., FREQS, balloon=512, tags=(2, 3), backend=be) or be
    print("DONE", round(time.time()-t), "s", flush=True)
    if be is not None: be.release()
