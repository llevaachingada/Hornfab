"""trade.py SRC RADIUS: from one solved horn, what would more throat loading cost? Predictions only, one line per wanted loading floor."""
import sys, types; from step4 import *
def one(job):
    src, radius, load, wl = job; a = types.SimpleNamespace(radius=radius, load=load, wload=wl, st=12, m=5, bulge=8., diag=5., reg=.5, lip=8., nfev=40, keep=False); m = Free(src); D, tag = wall_fields(m.P, 12, 5, .02, .97, 3); m.fields(D); x, s = solve_step(m, tag, a); F, t = m.score(x); p, z = m.at(x); H, V = widths(p[:, :74]); lb = (m.f >= 800) & (m.f <= 5600)
    return f"load floor {load:.2f}: score {F:.3f} H {t['w1_h_mean_deg']:.1f} +-{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.1f} +-{t['w1_v_rms_deg']:.2f} | H top {np.round(H[m.f >= 7900]).astype(int)} | Re z lowest {z.real[lb].min():.2f} at {m.f[lb][z.real[lb].argmin()]:.0f} Hz | 45 deg wobble {width45(p)[m.f >= 1600].std():.1f} | bulge {bulges(m.wall(x))[:-2].max():.0f} | front {np.round(bulges(m.wall(x))[-2:], 1)}"
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    src, radius = sys.argv[1], float(sys.argv[2]); m = Free(src); F, t = m.score(); print(f"{src} solved: score {F:.3f} H {t['w1_h_mean_deg']:.1f} +-{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.1f} +-{t['w1_v_rms_deg']:.2f} Re z {m.z.real[0]:.2f} at {m.f[0]:.0f} Hz | 45 deg wobble {width45(m.p)[m.f >= 1600].std():.1f}")
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(one, [(src, radius, l, 1.5) for l in (.4, .5, .6, .7)]): print(r, flush=True)
