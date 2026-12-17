"""B: cross-horn validation. D: candidate map (horn x box x pose x crossover). All candidate rows are screening estimates."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from estimate import *
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
D = {"12in": CASES/"7432736f593c__12in", "10in": CASES/"dd78be3866b6__10in"}; S = 12.7/18; F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False)
old = lambda h: str(ROOT/[p for p in F[(F.path.str.endswith(h))&(F.fmin < 600)].path][-1])
R12 = str(next((ROOT/"runs/20261214T175112Z-screen-310ddd/designs").iterdir())); HORN = {"7432 (36 mm)": (old("7432736f593c"), 1), "X01 1-in Crowe-X ctrl": (R12, 1), "4f95 scaled": (old("4f9521493af3"), S), "ddef scaled": (old("ddef6e303c05"), S)}
KEY = {"7432 (36 mm)": "7432 (36 mm)", "X01 1-in Crowe-X ctrl": "X01 ctrl", "4f95 scaled": "4f95 x0.706", "ddef scaled": "ddef x0.706"}
def drop(c, fc, r):
    """SYS-18 worst drop over +/-20 deg for one setting (6 dB is the contract limit)."""
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(r["horn_gain_db"]/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, r["slope"], r["woofer_delay_ms"])), lh, lw); return A.sys18(c, h+w, fc, 20.)["worst_drop_db"]
def vjob(name):
    d = CASES/name; box = name.split("__")[1]; T = json.load(open(d/"case.json"))["horn_translation_m"]; o = []
    try: c, s = ctx(d), swapped(D[box], horn_of(d), T[1], T[2])
    except Exception: return []
    for fc in FC: a, b = best(c, fc)[0], best(s, fc)[0]; o.append((name, fc, val(a), val(b), None if a is None else drop(c, fc, a), None if b is None else drop(s, fc, b)))
    return o
def cjob(a):
    n, box, sp, back, tag, cover = a; p, s = HORN[n]; cy = {"12in": .140, "10in": .179}[box]; c = swapped(D[box], standalone(p, s), cy+sp/1e3, -back/1e3); o = []
    for fc in FC:
        r, _ = best(c, fc); q = None if r is None else drop(c, fc, r)
        o.append(dict(horn=n, box=box, pose=tag, spacing=sp, throat_back=back, cover=cover, fc=fc, drop20=q, floor20=val(r), seated=val(r, "seated"), edge25=val(r, "coverage_edge"), refl=val(r, "reflection"), slope=None if r is None else r["slope"], gain=None if r is None else r["horn_gain_db"]))
    return o
if __name__ == "__main__":
    H = Path(__file__).resolve().parents[1]; P = pd.read_csv(H/"data/poses.csv"); J = []
    for n in HORN:
        for box in D:
            t = P[(P.horn == KEY[n])&(P.box == box)].set_index("fwd"); J.append((n, box, int(t.spacing[0])+10, int(t.throat_back[0]), "current rule (flush, 20 mm gap)", 0.))
            for f in (0, 40, 60, 80, 120): J.append((n, box, int(t.spacing[f]), int(t.throat_back[f]), f"{f} mm forward, lowest", float(t.cone_cover[f])))
    with ProcessPoolExecutor(6) as ex:
        V = [x for r in ex.map(vjob, [p.parent.name for p in CASES.glob("*/fields.npz") if "pose" not in str(p) and p.parent not in D.values()]) for x in r]
        M = pd.DataFrame([x for r in ex.map(cjob, J) for x in r])
        pose = [vjob("LEAD-500__12in__pose_x0_y50")]
    V = pd.DataFrame(V, columns=["case","fc","solved","est","drop_solved","drop_est"]); V.to_csv(H/"data/cross_validation.csv", index=False); M.to_csv(H/"data/crossover_map.csv", index=False)
    print("cross-horn validation, best +/-20 deg floor (dB), n cases", V.case.nunique())
    for fc, q in V.groupby("fc"):
        m = q.dropna(); g = (m.drop_est-m.drop_solved).astype(float); print(f"   SYS-18 drop: bias {g.mean():+.2f} sd {g.std():.2f}; verdict agrees {int(((m.drop_est<=6)==(m.drop_solved<=6)).sum())}/{len(m)}", end="  "); e = m.est-m.solved; print(f"{fc:.0f}: solved-feasible {q.solved.notna().sum()} est-feasible {q.est.notna().sum()} both {len(m)}", "" if not len(m) else f"median {m.solved.median():.1f} / {m.est.median():.1f} bias {e.mean():+.2f} sd {e.std():.2f} max {e.abs().max():.2f} rho {m.solved.corr(m.est, method='spearman'):.2f}")
    print("solved +50 mm pose", pose)
    print("\nbest +/-20 deg floor (dB), '-' = no alignment meets seated -3 dB and 3 dB ripple")
    print(M.pivot_table(index=["horn","box","pose","spacing","cover"], columns="fc", values="drop20", dropna=False, sort=False).dropna(how="all").astype(float).round(1).to_string()); print("(above: SYS-18 worst drop, limit 6 dB; below: cancellation floor)")
    M["lab"] = M.spacing.astype(str)+" mm"; print(M.pivot_table(index=["horn","box","pose","spacing","cover"], columns="fc", values="floor20", dropna=False, sort=False).dropna(how="all").round(1).to_string())
