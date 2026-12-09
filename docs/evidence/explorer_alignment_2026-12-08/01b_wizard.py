"""All 64 answers of the three-question start screen (explorer.js guidedQuery), measured like 01_reproduce."""
import json
from common import *
s = snap(); c = descriptors(s)
SZ = dict(small=dict(w_max="300", h_max="200"), compact=dict(w_max="500", h_max="300"), medium=dict(w_max="600", h_max="400"), any={})
CV = dict(wide=("80", "100", "50", "70"), std=("80", "100", "40", "60"), narrow=("50", "70", "30", "50"), any=None)
favk = {f: fav_key(s, r, h) for f, h, t, r in favorites()}; L = []; allr = []
for sz, sq in SZ.items():
    for cv, cq in CV.items():
        for goal in ("even", "small", "load", "narrowing"):
            q = dict(sq)
            if cq or goal == "narrowing": q.update(band_lo="700" if goal == "narrowing" else "1000", band_hi="8000")
            pr = []
            if cq:
                q.update(zip(("h_lo", "h_hi", "v_lo", "v_hi"), cq)); q.update(width_basis="main_lobe", max_outside_db="-6")
                pr.append("corridor_wfrac:1:0.05:2" if goal == "even" else "corridor_wfrac:1:0.1:1")
                if goal == "even": pr.append("corridor_mean_dev:0:5:1")
            pr += dict(small=["box_volume_l:5:5:2"], load=["loading_onset_hz:500:200:2"], narrowing=["di_band_slope_db_per_dec:3:1:2:target", "outside_peak_db:-6:3:1"]).get(goal, [])
            q.update(rank="pref", pref=pr or ["box_volume_l:5:5:1"]); g = {}
            Q.run_query(s, q, _rank_consumer=lambda _q, r, sv: g.update(r=r))
            r = g["r"]; t = r[:20]; pos = {s.obs[i]["key"]: k + 1 for k, i in enumerate(r)}; fr = {f: pos[k] for f, k in favk.items() if k in pos}
            M = lambda k: float(np.nanmedian(c[k][t])) if len(t) and np.isfinite(c[k][t]).any() else float("nan")
            d = np.array([s.obs[i]["dims_mm"] for i in t if s.obs[i].get("dims_mm")]); dm = "x".join(str(round(x)) for x in np.median(d, 0)) if len(d) else "-"
            row = (f"{sz:7s} {cv:6s} {goal:9s} n={len(r):5d} designs_in_top20={len({s.obs[i]['design_hash'] for i in t}):2d} runs={len({s.obs[i]['run'] for i in t}):2d} {dm:12s} H {M('h_mean'):.0f} sd {M('h_std'):.0f} V {M('v_mean'):.0f} sd {M('v_std'):.0f} "
                   f"DIslope {M('di_slope'):.1f} DIsd {M('di_std'):.2f} Rez {M('rez_min_700_1000'):.2f} favs_in_top100={sum(v <= 100 for v in fr.values())} favs_listed={len(fr)}")
            L.append(row); allr.append((M('di_slope'), sum(v <= 20 for v in fr.values()), sum(v <= 100 for v in fr.values()), M('h_std')))
            if (sz, cv, goal) == ("compact", "std", "even"): L += ["    " + fmt_row(s, c, i) for i in t]
(HERE / "01b_wizard.txt").write_text("\n".join(L), encoding="utf-8")
a = np.array(allr); print("\n".join(L[:0] + [x for x in L if x.startswith(("compact std", "medium  std", "any     std")) or x.startswith("    ")]))
print("64 answers: any fav in top20:", (a[:, 1] > 0).sum(), " in top100:", (a[:, 2] > 0).sum(), " median DI slope > 3 dB/dec:", (a[:, 0] > 3).sum(), "nan", np.isnan(a[:,0]).sum())
