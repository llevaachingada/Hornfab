"""Pulled variants for every parent: t = 0, 0.5, 1.0 for the 10-inch (S 220, R 130.5) and 12-inch (S 250, R 157.6). Reports lower-edge height and wall/fold checks."""
from pull_up import *
from hornlab_search.design.generators import grid
def ok(H, O): 
    s = np.linalg.norm(np.diff(H, axis=1), axis=2).min(); return dict(min_wall=round(float(np.linalg.norm(O-H, axis=2).min()), 2), min_step=round(float(s), 2))
if __name__ == "__main__":
    rows = []
    for n in PARENTS:
        H0 = np.load(OUT/f"parent_{n}.npz")["inner"][::2]                         # 61 rows, 3 deg
        for w, p in WOOF.items():
            for t in (0., .5, 1.):
                H, D = pull(H0, p["S"], p["R"], t)
                try: O = grid.grid_outer_points(H, 3., half=True); st = ok(H, O)
                except Exception as e: O = H; st = dict(error=str(e)[:80])
                i = info(O); gap = min((np.hypot(O[..., 0], O[..., 1]+p["S"])).min()-p["R"], 999); np.savez_compressed(OUT/f"{n}_w{w}_t{int(100*t)}.npz", inner=H, outer=O); rows.append(dict(horn=n, woofer=w, t=t, w=i["w"], low_centre=i["low_centre"], low_any=i["low_any"], max_pull=D.max(), overlap_frame=-gap, **st))
    import pandas as pd; T = pd.DataFrame(rows); T.to_csv(OUT/"variants.csv", index=False); print(T.round(1).to_string(index=False))
