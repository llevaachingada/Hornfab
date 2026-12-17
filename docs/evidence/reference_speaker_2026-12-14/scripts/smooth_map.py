import sys, itertools; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from smooth_pinch import *; from concurrent.futures import ProcessPoolExecutor
def one(a):
    amp, k, q, ah, a0, av, n = a; s = dict(Y["seed_params"], g_dp_amp=amp, g_dp_k=k, g_dp_q=q, g_dp_a_h=ah, g_dp_a0=a0, g_dp_a_v=av, g_dp_delay_h=0., g_dp_delay_v=0.); g = copy.deepcopy(G); g["rows"]["parent_spec"]["laws"]["R"]["superellipse"]["n"] = n
    try: I, _, m = N.D.build(dict(g, knobs=s), BR); return smooth(*side(I)), a, (round(m["mouth_w_mm"]*F), round(m["mouth_h_mm"]*F), round(m["x_span_mm"]*F))
    except Exception as e: return None, a, str(e)[:60]
if __name__ == "__main__":
    b = np.load(H.ROOT/"docs/evidence/reference_speaker_2026-12-14/data/handoff/bld_sections.npz"); print("real BLD", smooth(b["z"], b["r"][:, 0])); t = dict(Y["seed_params"], g_dp_amp=30.1, g_dp_k=2.5, g_dp_q=3., g_dp_a_h=40., g_dp_a0=8., g_dp_delay_h=25., g_dp_a_v=25.); print("Track C with delay", smooth(*side(grid(t)[0])))
    J = list(itertools.product((16, 20, 24, 28, 32, 36), (2.5, 3.6, 5., 6.5), (3., 4.2), (40., 35.), (8., 11.), (27.,), (2., 4.)))
    with ProcessPoolExecutor(8) as ex: L = list(ex.map(one, J, chunksize=4))
    ok = [x for x in L if x[0]]; print(len(ok), "of", len(J)); import collections; print(collections.Counter(x[2] for x in L if not x[0]).most_common(5))
    for n in (2., 4.):
        for lo, hi in ((4.5, 6), (6, 7.5), (7.5, 9), (9, 11)): print(f"mouth n={n:g} waist {lo}-{hi}"); [print("  ", *x) for x in sorted([x for x in ok if x[1][6] == n and lo <= x[0]["waist"] < hi], key=lambda x: x[0]["steepest"])[:3]]
