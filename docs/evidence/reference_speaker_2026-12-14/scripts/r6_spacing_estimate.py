"""R6 decomposition, spacing part [estimate]: dd78 horn moved 10 mm up on the dd78__10in control's own woofer field (validated translation estimate,
crowex_1in_system/scripts/estimate.py), vs the estimate at the nominal position (same estimator, so estimator bias cancels). Robust search as robust_q2
(gate v2 at every tested point), fc 800-950. The R6 solve minus this spacing effect = box effect."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import robust_v2_gated as G; from modes import *; import estimate as E; import pandas as pd
CASE = Path("C:/Users/hunte/Hrns/hornlab-search/system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in"); Y0, Z0 = 0.48211955355290004, -0.2581733809900938
GAINS = np.arange(-4, 4.01, 1.0); DD = np.arange(-.65, .651, .05)
def robust(c, fc):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"])
    tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], float(fc))["tau_ms"]
    feas = sorted([r for r in (G.row(c, float(fc), s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in GAINS for d in DD) if G.ok(r)], key=lambda r: r["drop"])
    best = None
    for r in feas:
        t = G.tol(c, r)
        if t[0] and (best is None or t[1] < best[0]): best = (t[1], r)
    return dict(fc=fc, n_nominal=len(feas), robust=best is not None, worst=None if not best else best[0], slope=None if not best else best[1]["slope"], best_nominal=feas[0]["drop"] if feas else None)
if __name__ == "__main__":
    rows = []
    for name, dy in (("est nominal", 0.0), ("est +10 mm", 0.010)):
        c = rebind(E.swapped(CASE, E.horn_of(CASE), Y0 + dy, Z0))
        for fc in (800, 850, 900, 950): rows.append(dict(set=name, **robust(c, fc)))
    D = pd.DataFrame(rows); out = Path(__file__).resolve().parents[1]/"data/r6"; out.mkdir(exist_ok=True); D.to_csv(out/"r6_spacing_estimate.csv", index=False); print(D.round(2).to_string(index=False))
