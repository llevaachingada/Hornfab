"""final220 search for named cases (argv: output csv, case names ...), three seeds; invalid/incoherent settings removed in the summary."""
from final220 import *
if __name__ == "__main__":
    name, N = sys.argv[1], sys.argv[2:]; J = [(n, fx, sl, 10., s) for n in N for fx in (800, 850, 900, 1000) for sl in SL[:6]+SL[8:] for s in (3, 11, 12)]
    with ProcessPoolExecutor(18) as ex: D = pd.DataFrame(ex.map(jobf, J))
    D.to_csv(OUT/name, index=False); print("errors", D.get("error", pd.Series(dtype=object)).dropna().unique()[:3]); V = D[(D.sym_tol <= 6.1) & (abs(D.fx/D.fx_target-1) < .025) & (D.loss_w <= 6)]; g = V.loc[V.groupby(["case", "fx_target"]).L_mean.idxmin()]
    print(g[["case", "fx_target", "slopes", "L_nom", "L_mean", "L_worst", "fx", "fh", "fw", "delay", "gain", "phase_at_fx", "zone_nom", "sym_nom", "sym_tol", "sym_f", "sym_deg", "loss_w", "ripple_w", "drop_w", "gate_margin", "travel_mm"]].round(2).to_string(index=False))
    print(V.groupby(["case", "fx_target", "slopes"]).L_mean.agg(["min", "max", "size"]).round(3).reset_index().sort_values(["fx_target", "min"]).groupby(["case", "fx_target"]).head(3).to_string(index=False))
