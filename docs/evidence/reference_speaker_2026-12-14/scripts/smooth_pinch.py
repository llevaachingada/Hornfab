"""Smoothness of the side-wall pinch against the measured ST260-BLD (real 1-inch mm), and a map of no-delay seeds. Metric: side-wall angle range and the steepest change of wall angle (deg per mm) between 3 and 70 mm."""
import sys, yaml, copy, itertools, pickle; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import handoff_cma as H, native_pinch as N, numpy as np
R = H.ROOT/"docs/evidence/reference_speaker_2026-12-14/configs/handoff"; Y = yaml.safe_load((R/"TB_native_bld.yaml").read_text(encoding="utf8")); BR = yaml.safe_load((R/Y["brief_file"]).read_text(encoding="utf8")); G = {k: v for k, v in Y["generator"].items() if k not in ("name", "seed_policy")}; F = 12.7/18
def grid(k): return N.D.build(dict(copy.deepcopy(G), knobs=k), BR)
def side(I): r = I[0]; p = int(r[:, 2].argmax()); return (r[:p, 2]-r[0, 2])*F, np.hypot(r[:p, 0], r[:p, 1])*F
def smooth(z, w):
    g = np.arange(3, 70, 1.); y = np.interp(g, z, w); y = np.convolve(np.pad(y, 2, "edge"), np.ones(5)/5, "valid"); a = np.degrees(np.arctan(np.gradient(y, g))); j = int(w[(z > 1) & (z < 70)].argmin()); return dict(waist=round(float(w[(z > 1) & (z < 70)][j]), 1), at=round(float(z[(z > 1) & (z < 70)][j]), 1), angle_in=round(float(a.min()), 1), angle_70=round(float(a[-3]), 1), steepest=round(float(abs(np.diff(a))[2:-3].max()), 2), back_to_exit=round(float(g[np.flatnonzero((y >= 12.7) & (g > z[(z > 1) & (z < 70)][j]))[0]]), 0) if ((y >= 12.7) & (g > 20)).any() else None)
if __name__ == "__main__":
    b = dict(Y["seed_params"]); t = dict(b, g_dp_amp=30.1, g_dp_k=2.5, g_dp_q=3., g_dp_a_h=40., g_dp_a0=8., g_dp_delay_h=25., g_dp_a_v=25.)
    for n, k in (("with delay (Track C)", t), ("TB seed, no delay", b)): print(n, smooth(*side(grid(k)[0])))
    import throat_compare as TC
    print("real BLD", smooth(TC.ZB, TC.B[:, 0])); o = []
    for amp, k, q, ah, a0 in itertools.product((18, 22, 26, 30, 34), (2.5, 3.6, 4.6), (3., 4.2), (40., 36.), (8., 11.)):
        s = dict(b, g_dp_amp=amp, g_dp_k=k, g_dp_q=q, g_dp_a_h=ah, g_dp_a0=a0)
        try: I, _, m = grid(s); o.append((smooth(*side(I)), (amp, k, q, ah, a0), (round(m["mouth_w_mm"]*F), round(m["mouth_h_mm"]*F), round(m["x_span_mm"]*F))))
        except Exception: pass
    for lo, hi in ((4.5, 6), (6, 7.5), (7.5, 9), (9, 11)): print(f"waist {lo}-{hi} mm:"); [print("  ", *x) for x in sorted([x for x in o if lo <= x[0]["waist"] < hi], key=lambda x: x[0]["steepest"])[:3]]
