"""Three questions answered with coarse solves, 800 to 2000 Hz: is the size of the FRONT to blame for the uneven vertical beam (tall_front, big_front), and does the paper table of proportions.py hold for a taller mouth (tall_mouth)? Same horn, same woofer, flat rounded front, no guide.
layout_checks.py OUT.csv WORKDIR REF_SHAPE_DIR      REF = the solved 2_round folder: gives the goal and the paper values. Builds and solves what is missing, about a minute per body on 4 CPU cores. Needs HORNLAB_BEAT_RUNTIME_DIR as solve_cpu.py"""
import sys, csv; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; import blend as B, perfect_filter as PF, proportions as PR
F = [800., 900., 1000., 1130., 1270., 1400., 1600.]; ROUND = dict(a=36., b=36., a_low=36., r_in=24.); BIG = 1.3
def bodies():
    import one_body as ob, sizing as z; I, _ = ob.horn_grid(ob.HOST, BIG); p, _ = z.layout(I, W=650., guide=False, side=36.); return dict(box_as_is=dict(ROUND), tall_front=dict(ROUND, top=600., H=1365.), big_front=dict(ROUND, top=600., H=1700., W=1300.), tall_mouth=dict(p, horn_scale=BIG, b=36., r_in=24.))
def read(d, ref, g):
    """per frequency: f, V horn alone, H and V with the best level and phase, one pair for both planes (as perfect_filter.py)"""
    z = np.load(d/"fields.npz"); a = z["angles_deg"]; m, i0 = abs(a) <= 60.01, int(np.argmin(abs(a))); assert np.allclose(a, ref.a); R = PF.RATIO; loss = 20*np.log10((1+abs(R))/abs(1+R)); o = []
    for k, f in enumerate(z["freqs_hz"]):
        e = []
        for q in (0, 1): h, w = [z["pressure"][k, c, q].conj() for c in (0, 1)]; P = h/h[i0]+R[:, None]*(w/w[i0]); L = 20*np.log10(abs(P)/abs(P[:, [i0]])+1e-9); e.append(np.sqrt(((np.maximum(L, PF.FLOOR)-g[q])[:, m]**2).mean(1)))
        j = int(np.argmin(np.hypot(*e)/2**.5+2*np.maximum(loss-2, 0))); o.append((f, e[1][0], e[0][j], e[1][j]))
    return np.array(o)
if __name__ == "__main__":
    out = Path(sys.argv[2]); ref = B.Shape(sys.argv[3]); g = [PF.goal(ref, q) for q in (0, 1)]; import sweep as sw, solve_cpu as sc; L = bodies(); be = None; rows = []
    for k, v in L.items():
        print(sw.make((k, dict(v), str(out), 28.)), flush=True)
        if not (out/k/"fields.npz").exists(): be = sc.solve(out/k/"mesh.msh", out/k/"fields.npz", 0., F+[2000.], balloon=512, tags=(2, 3), backend=be, threads=3) or be
        o = read(out/k, ref, g); rows.append(dict(body=k, how="solved, 28 mm mesh", **{f"V {f:.0f}": round(float(np.interp(f, o[:, 0], o[:, 3])), 2) for f in F}, V_mean=round(float(np.mean(np.interp(F, o[:, 0], o[:, 3]))), 2), H_mean=round(float(np.mean(np.interp(F, o[:, 0], o[:, 2]))), 2), V_horn_alone=round(float(np.mean(np.interp(F, o[:, 0], o[:, 1]))), 2)))
    if be is not None: sc.close()
    for k, s, mv in (("box_as_is", 1., 0.), ("tall_mouth", BIG, (L["tall_mouth"]["S"]-300)/1e3)): o = PR.limit(ref, s, mv); y = lambda c: np.interp(np.log(F), np.log(o[:, 0]), o[:, c]); rows.append(dict(body=k, how="paper (proportions.py)", **{f"V {f:.0f}": round(float(v), 2) for f, v in zip(F, y(4))}, V_mean=round(float(y(4).mean()), 2), H_mean=round(float(y(3).mean()), 2), V_horn_alone=round(float(y(2).mean()), 2)))
    w = csv.DictWriter(open(sys.argv[1], "w", newline=""), rows[0].keys()); w.writeheader(); w.writerows(rows); [print(r) for r in rows]
