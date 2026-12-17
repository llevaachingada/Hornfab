"""Valid winners of final220 (coherent: worst seated loss <= 6 dB, so no on-axis null passes as a small relative dip), reseeded, with shared-EQ demand, and the woofer-shadow comparison."""
import final220 as F; from final220 import *
if __name__ == "__main__":
    D = pd.read_csv(OUT/"final.csv"); D = D[(D.sym_tol <= 6.1) & (abs(D.fx/D.fx_target-1) < .025) & (D.loss_w <= 6)]; g = D.loc[D.groupby(["case", "fx_target"]).L_mean.idxmin()]; g.to_csv(OUT/"final_valid.csv", index=False)
    print(g.pivot(index="case", columns="fx_target", values="L_mean").round(2).to_string()); print(g.pivot(index="case", columns="fx_target", values="slopes").to_string())
    J = [(r["case"], r.fx_target, (r.slopes.split()[0].split("/")[0], r.slopes.split()[0].split("/")[1], -1. if "inv" in r.slopes else 1.), 10., s) for _, r in g.iterrows() if r["case"] in ("X08 220/+80", "X04 220/+80", "X04 nominal", "dd78 10in compact", MIX) for s in (11, 12)]
    with ProcessPoolExecutor(16) as ex: S = pd.DataFrame(ex.map(F.jobf, J))
    S = S[(S.loss_w <= 6) & (S.sym_tol <= 6.1)]; S.to_csv(OUT/"final_seeds.csv", index=False); print("\nreseeds L_mean:"); print(S.groupby(["case", "fx_target", "slopes"]).L_mean.agg(["min", "max"]).round(3).to_string())
    print("\nshared EQ over 400-2500 Hz for the winners (dB, min/max) and gain-tolerance-free details")
    for _, r in g[g["case"].isin(["X08 220/+80", "X04 220/+80", "X04 nominal", "dd78 10in compact"])].iterrows():
        c = Best(str(MAIN[r["case"]])); p = {k: r[k] for k in ("fh", "fw", "sh", "sw", "pol", "fref", "delay", "gain")}; e = c.eq(c.curves(p, np.zeros(1), np.zeros(1))["lw"])[0]; k = (c.F >= 400) & (c.F <= 2500); h, w = c.filt(p, c.f); q = np.interp([500, r.fx, 2000], c.f, 20*np.log10(abs(h))+e[:len(c.f)]); print(r["case"], int(r.fx_target), r.slopes, "EQ", e[k].min().round(1), e[k].max().round(1), "| horn drive re 2 kHz at 500 Hz / fx:", (q[:2]-q[2]).round(1))
    print("\nwoofer field change re X04 nominal woofer, on-axis and rms over V+-20, dB"); n = Best(str(MAIN["X04 nominal"])); f = n.f; k = (f >= 500) & (f <= 1500)
    T = {"f": f[k].round(0)}
    for lab in ("X04 220/+80", "X08 220/+80", "X04 220/+120"):
        c = Best(str(MAIN[lab])); r = 20*np.log10(abs(c.W[:, n.dirs]/n.W[:, n.dirs])); T[lab+" on"] = r[k, 0].round(1); T[lab+" -20"] = r[k, 1].round(1); T[lab+" +20"] = r[k, -1].round(1); b7 = (f >= 700) & (f <= 1200); print(lab, "rms 700-1200", round(float(np.sqrt((r[b7]**2).mean())), 2))
    print(pd.DataFrame(T).to_string(index=False))
