"""count.py SRC RADIUS: what does the number of handles buy? Same solved horn, same wall map, same rules, one step. Predictions only."""
import sys, types; from step4 import *
def one(job):
    src, radius, st, mm = job; a = types.SimpleNamespace(radius=radius, load=.5, wload=1., wdiag=4., rel=0., st=st, m=mm, bulge=8., diag=5., reg=.5, lip=8., nfev=40, keep=False); m = Free(src); D, tag = wall_fields(m.P, st, mm, .02, .97, 3); m.fields(D); x, s = solve_step(m, tag, a); F, t = m.score(x); p, z = m.at(x); P1 = m.wall(x)
    return f"{st * mm:3d} wall handles ({st:2d} places x {mm} around) + 3 front edge: score {F:.3f}  H +-{t['w1_h_rms_deg']:.2f}  V +-{t['w1_v_rms_deg']:.2f}  45 deg +-{width45(p)[m.f >= 1600].std():.1f}  largest move {np.linalg.norm(P1 - m.P, axis=-1).max():.1f} mm"
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    src, radius = sys.argv[1], float(sys.argv[2]); print(f'{src} solved: score {Free(src).score()[0]:.3f}')
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(one, [(src, radius, *q) for q in ((4, 3), (6, 3), (6, 5), (8, 3), (8, 5), (12, 5), (16, 5), (20, 6))]): print(r, flush=True)
