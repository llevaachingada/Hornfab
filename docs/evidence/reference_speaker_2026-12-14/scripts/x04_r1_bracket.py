"""X04 (1-inch exit, 40a6) as symmetric short comparator at the R1 pose on the 12-inch control. CPU only.
1 clearance of the solved standalone surface: cone sweep r<=142.25 and frame r<=157.6 about (0,140): >=30 mm ahead of the baffle; cabinet box distance.
2 bracket: translated X04 horn field (R1 validated horn translation to 0.32 dB) with R1's SOLVED woofer field (shadowing unchanged) and with the
  flush control woofer field (no extra shadowing). The true woofer field is what a solve would supply; neither bound is a prediction.
3 refined robust search (+-0.05 ms/0.01, +-0.5 dB/0.25 around the best coarse robust or best nominal row) for R6, its control, R1 and its control."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import r6_spacing_estimate as S6, robust_v2_gated as G; from modes import *; import estimate as E; import pandas as pd, meshio; from concurrent.futures import ProcessPoolExecutor
ROOT = Path("C:/Users/hunte/Hrns/hornlab-search"); B = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
CTL = B/"7432736f593c__12in"; POS = B/"7432736f593c__12in__pose_dz80_dym103_r1b/case"; X = ROOT/"runs/20261215T050239Z-screen-5b5995/designs/40a696512195"; BODY = ROOT/"system_runs/campaign_home_2026-12-11_epw8/horns/7432736f593c_7432736f593c/mesh.msh"
TEN = B/"dd78be3866b6__10in"; R6 = B/"dd78be3866b6__10in_28L_land10p5c/case"; P_R1 = (.405184326301248, -.13112704565019623)
def surf(p, n=6):
    m = meshio.read(p); P = m.points*(.001 if np.ptp(m.points[:, 0]) > 5 else 1.); T = np.vstack([c.data for c in m.cells if c.type == "triangle"]); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    Q = np.vstack([(i*a+j*b+(n-i-j)*c)/n for i in range(n+1) for j in range(n+1-i)]); s = [Q*np.array([sx, sy, 1]) for sx in (1, -1) for sy in (1, -1)]; return np.vstack(s)
def poses(): q = surf(X/"mesh.msh"); h = q[:, 1].max(); zt = -q[:, 2].max(); return {"same axis (equal spacing)": P_R1, "same offset (-103,+80)": (.310+.020+h-.103, zt+.080)}, h, zt
def base(n): return {"R6 solved": R6, "10in control": TEN, "R1 solved": POS, "12in control": CTL}[n]
def fine(c, fc):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], float(fc))["tau_ms"]
    feas = sorted([r for r in (G.row(c, float(fc), s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in np.arange(-4, 4.01, .5) for d in S6.DD) if G.ok(r)], key=lambda r: r["drop"])
    rob = sorted([(t[1], r) for r in feas for t in [G.tol(c, r)] if t[0]], key=lambda z: z[0]); best = rob[0] if rob else None
    seeds = [rob[0][1]] if rob else feas[:3]
    for b in seeds:
        for dd in np.arange(-.05, .0501, .01):
            for dg in np.arange(-.5, .501, .25):
                q = G.row(c, float(fc), b["slope"], b["delay"]+dd, b["gain"]+dg)
                if G.ok(q):
                    t = G.tol(c, q)
                    if t[0] and (best is None or t[1] < best[0]): best = (t[1], q)
    return dict(fc=fc, n_nominal=len(feas), n_rob=len(rob), worst=best and best[0], slope=best and best[1]["slope"], delay=best and best[1]["delay"], gain=best and best[1]["gain"], best_nominal=feas[0]["drop"] if feas else None)
def job(a):
    n, fc = a
    if not n.startswith("X04"): c = rebind(ss._prepare_case(base(n)))
    else:
        _, pn, w = n.split("|"); p = poses()[0][pn]; e = E.swapped(CTL, E.standalone(X), *p)
        if w == "R1 woofer": s = ss._prepare_case(POS); x = dict(e); i = dict(e["inst"]); i["p_woofer"] = s["inst"]["p_woofer"]; x["inst"] = i; e = x
        c = rebind(e)
    return dict(case=n, **fine(c, fc))
if __name__ == "__main__":
    P, h, zt = poses(); print("X04 half height mm", round(h*1000, 1), "flush throat z", round(zt*1000, 1)); qx, q7 = surf(X/"mesh.msh"), surf(BODY); rows = []
    for lab, q, p in [("7432 R1", q7, P_R1)] + [("X04 "+k, qx, v) for k, v in P.items()]:
        w = np.c_[q[:, 0], q[:, 1]+p[0], p[1]+q[:, 2]]; r = np.hypot(w[:, 0], w[:, 1]-.140)
        g = lambda R0: round(float(w[r <= R0, 2].min()*1000), 1) if (r <= R0).any() else None
        d = np.maximum(np.maximum(np.abs(w)-np.array([.21, .31, 0]), np.array([0, 0, 0])), 0); d[:, 2] = np.maximum(np.maximum(w[:, 2], -.42-w[:, 2]), 0)
        rows.append(dict(case=lab, throat_y=round(p[0]*1000, 1), throat_z=round(p[1]*1000, 1), lower_edge_y=round(w[:, 1].min()*1000, 1), front_z=round(w[:, 2].max()*1000, 1), z_min_cone=g(.14225), z_min_frame=g(.1576), min_r=round(float(r.min()*1000), 1), box_clear=round(float(np.sqrt((d**2).sum(1)).min()*1000), 1)))
    T = pd.DataFrame(rows); print(T.to_string(index=False))
    N = ["12in control", "R1 solved", "10in control", "R6 solved"] + [f"X04|{k}|{w}" for k in P for w in ("R1 woofer", "control woofer")]
    with ProcessPoolExecutor(8) as ex: D = pd.DataFrame(ex.map(job, [(n, fc) for n in N for fc in (800, 850, 900, 1000)]))
    o = Path(__file__).resolve().parents[1]/"data/x04_r1"; o.mkdir(exist_ok=True); D.to_csv(o/"refined_robust.csv", index=False); T.to_csv(o/"clearance.csv", index=False)
    print(D.round(3).to_string(index=False))
