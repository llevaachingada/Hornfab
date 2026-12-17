"""Puts gate-first settings (gate_table.csv, own windows) on the overall measures: L_spk over 25 points, EQ-invariant vertical dips, driver travel."""
from best220 import *
if __name__ == "__main__":
    G = pd.read_csv(OUT/"gate_table.csv"); G = G[G.window == "own"]; rows = []
    for n, g in G.groupby("case"):
        c = Best(CASES[n])
        for _, r in g.iterrows():
            p = dict(fh=float(r.fc), fw=float(r.fc), sh=r.slope, sw=r.slope, pol=POL[r.slope], fref=float(r.fc), delay=r.delay, gain=r.gain); d = row(c, p); rows.append(dict(case=n, budget=r.budget, fc=r.fc, gate_margin_table=r.margin, **{k: d[k] for k in ("fx", "L_nom", "L_mean", "L_worst", "zone_nom", "zone_tol", "sym_nom", "sym_tol", "sym_f", "sym_deg", "V-10", "V+10", "V-20", "V+20", "travel_mm", "phase_at_fx")}, eq=r.eq))
    D = pd.DataFrame(rows); D.to_csv(OUT/"gate_vs_overall.csv", index=False); print(D.sort_values(["budget", "case", "fc"]).drop(columns="eq").round(2).to_string(index=False))
