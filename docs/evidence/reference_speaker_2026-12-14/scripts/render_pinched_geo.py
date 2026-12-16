import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from pull_up import *; import speaker_loop as SL; from hornlab_search.design.generators import grid
E = {(e["hash"], e["woofer"]): e["projection"] for e in json.loads((ROOT/"runs/pinched_cma_2026-12-16/state.json").read_text())["installed"] if "J" in e}
for n, h in (("X08", "X08"), ("P_9f2a3abf1a1b", "9f2a3abf1a1b"), ("P_112940720ff8", "112940720ff8")):
    for w, S in (("10", 220.), ("12", 250.)):
        I, _ = pull(np.load(OUT/f"parent_{n}.npz")["inner"][::2], S, SL.BX[w]["r"], 1., u0=.25, cut=0.); O = grid.grid_outer_points(I, 3., half=True); p = E.get((h, w)) or SL.position(I, dict(woofer=w, x=dict(S=S, dp=0.)))[0]; np.savez(OUT/f"rp_{h}_{w}.npz", inner=I, outer=O, p=p); print(h, w, p)
