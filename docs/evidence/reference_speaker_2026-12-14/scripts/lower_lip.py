"""E1 packaging screen: 7432 with the LOWER lip curl reduced only, wrap(phi) = wrap0 - D * ((-sin phi)_+)^3 (x-mirror kept; inner wall upstream of the lip untouched).
Outline model = generator rows (inner) offset 3 mm outward; checked against the real installed mesh for D = 0."""
import sys, json, math; from pathlib import Path; import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import pose_7432 as P
sys.path.insert(0, str(P.ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/scripts")); from proxy import grid
K = json.load(open(P.ROOT/"runs/optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo/designs/7432736f593c/design.json"))["params"]["grid"]["knobs"]
def cloud(D, n=61):
    pts = []
    for ph in np.linspace(-np.pi/2, np.pi/2, n):
        w = max(0., -math.sin(ph))**3; k = dict(K, g_wrap_deg=K["g_wrap_deg"]-D*w)
        m = grid._rows_osse_rollback_marches(grid._rows_osse_rollback_knobs(k), [abs(ph)], 18.0, 2.0)[0]
        x, y = np.asarray(m["x"]), np.asarray(m["y"]); tx, ty = np.gradient(x), np.gradient(y); L = np.hypot(tx, ty); nx, ny = -ty/L, tx/L     # left normal of (x,y) path
        for s in (0., 3.):
            r = y+s*ny*np.sign(np.mean(ny[:len(ny)//2]) or 1); zz = x-s*nx*np.sign(np.mean(ny[:len(ny)//2]) or 1)
            for sx in (1, -1): pts.append(np.c_[sx*r*math.cos(ph), r*math.sin(ph), zz])
    return np.concatenate(pts)
if __name__ == "__main__":
    out = {}
    for D in (0, 40, 80, 120):
        X = cloud(D); X[:, 2] -= X[:, 2].max()-P.DEPTH; P.X = X; row = []
        for F in (0, 40, 60, 70, 80, 100, 120):
            y = P.lowest(F); row.append(round(y-P.CONE_Y, 1))
        out[D] = row; print(f"lower wrap -{D:3d} deg | min wall z {X[:,2].min():6.1f} | spacing at mouth 0/40/60/70/80/100/120 mm forward:", row)
    json.dump(out, open(Path(__file__).resolve().parents[1]/"data/lower_lip_packaging.json", "w"))
