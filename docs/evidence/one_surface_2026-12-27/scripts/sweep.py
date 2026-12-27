"""Build and solve a list of bodies on the CPU, coarse mesh, crossover region only: which woofer guide sizes do what. sweep.py LIST.json OUTDIR [size_mm] [threads]
LIST.json: {"name": {parameter: value, ...}, ...}; the parameters are those of one_body.BASE, plus horn (a config or grid file), horn_scale and fc (crossover, 825 Hz if absent). Restartable. Coarse mesh is checked against the fine one in the README."""
import sys, json, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from concurrent.futures import ProcessPoolExecutor
FREQS = [500., 650., 750., 825., 900., 1050., 1300.]                                    # for 825 Hz, scaled with fc
def freqs(p): k = p.get("fc", 825.)/825.; return FREQS if k == 1 else [round(k*f/5)*5. for f in FREQS]
def make(a):
    name, p, out, size = a; import one_body as ob; d = Path(out)/name
    if (d/"mesh.msh").exists(): return name, "kept"
    p.pop("fc", None)
    try: I, h = ob.horn_grid(p.pop("horn", ob.HOST), p.pop("horn_scale", 1.)); b = ob.Body(p, I); X, T, g = ob.build(b, size); ob.save(d, X, T, g, dict(shape=name, horn=h, size_mm=size, p=b.p, facts=b.facts(), check=ob.check(X, T, g, b, I))); return name, "built"
    except Exception as e: return name, "FAILED "+repr(e)[:200]
def run(L, out, size=28., threads=4):
    """build all, solve what is not solved yet, return {name: "built" / "kept" / "FAILED why"}"""
    t = time.time(); out = Path(out)
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(make, [(k, dict(v), str(out), size) for k, v in L.items()]))
    print(R, round(time.time()-t), "s", flush=True); import solve_cpu as sc; be = None
    for k in L:
        if R[k].startswith("FAILED") or (out/k/"fields.npz").exists(): continue
        be = sc.solve(out/k/"mesh.msh", out/k/"fields.npz", 0., freqs(L[k]), balloon=512, tags=(2, 3), backend=be, threads=threads) or be
    if be is not None: sc.close()
    print("DONE", round(time.time()-t), "s", flush=True); return R
if __name__ == "__main__": run(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 28., int(sys.argv[4]) if len(sys.argv) > 4 else 4)
