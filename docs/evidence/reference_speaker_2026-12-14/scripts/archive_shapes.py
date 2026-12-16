"""Shapes + responses of 800 solved wide horns (best of each height band + a random draw), all brought to a 12.7 mm exit. -> data/shape_study/land_pool.npz"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, pandas as pd; from shape_study import one, R, ROOT; from concurrent.futures import ProcessPoolExecutor
def fam(run):
    try:
        import yaml; g = yaml.safe_load((ROOT/"runs"/run/"config.yaml").read_text(encoding="utf8")); q = g.get("generator") or {}; return str((q.get("rows") or {}).get("type") or q.get("name") or g.get("family"))
    except Exception: return "?"
if __name__ == "__main__":
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"); P = pd.read_csv(ROOT/"runs/analysis/land_pick.csv"); F = {r: fam(r) for r in P.run.unique()}; J = [(r, h, F[r]) for r, h in zip(P.run, P.hash)]
    with ProcessPoolExecutor(6) as ex: O = list(ex.map(one, J, chunksize=4))
    ok = [o for o in O if "fail" not in o]; print("ok", len(ok), "failed", len(O)-len(ok)); import collections; print(collections.Counter(o["pool"] for o in ok).most_common(12)); print(collections.Counter(o["fail"][:60] for o in O if "fail" in o).most_common(5))
    np.savez_compressed(R/"data/shape_study/land_pool.npz", **{k: np.array([o[k] for o in ok]) for k in ok[0]})
