"""Smallest change: keep today's query engine, only ask it the owner's question (80x50 +-5 deg, 600x480x480, loading)."""
import json
from common import *
s = snap(); c = descriptors(s); strict = (c["h_min"] >= 70) & (c["h_max"] <= 90) & (c["v_in"] >= .9) & (c["di_std"] <= 1)
base = dict(w_max="600", h_max="480", d_max="480", band_lo="700", band_hi="8000", h_lo="75", h_hi="85", v_lo="45", v_hi="55", distance="10", rank="pref")
V = {"A1 corridor only": ["corridor_mean_dev:0:2:1"], "A2 corridor + DI slope + loading": ["corridor_mean_dev:0:2:1", "di_band_slope_db_per_dec:0:1.5:1:target", "loading_onset_hz:700:300:1"],
     "A3 as A2 without loading": ["corridor_mean_dev:0:2:1", "di_band_slope_db_per_dec:0:1.5:1:target"]}
for n, p in V.items():
    g = {}; r0 = Q.run_query(s, dict(base, pref=p), _rank_consumer=lambda q, r, sv: g.update(r=r)); r = g["r"]; t = r[:20]; pos = {s.obs[i]["key"]: k + 1 for k, i in enumerate(r)}
    print(n, "ranked", len(r), "strict in top100", int(strict[r[:100]].sum()), "outside ledger in top100", int((~np.isfinite(s._cols["canonical_j"][r[:100]])).sum()), "runs", len({s.obs[i]["run"] for i in t}), {k: round(float(np.nanmedian(c[k][t])), 2) for k in ("h_mean", "h_std", "v_mean", "v_std", "di_std", "di_slope", "rez_min_700_1000")}, "fav", {f: pos.get(fav_key(s, rr, h)) for f, h, _, rr in favorites()})
small = (np.array([(o.get("dims_mm") or [9e9] * 3) for o in s.obs]) <= np.array([420, 357, 262.5])).all(1); el = np.array([not o.get("dup_of") and not o.get("exclusion") for o in s.obs])
m = small & el & np.isfinite(c["h_mean"]); print("in 400x340x250 +5%:", m.sum(), "strict", (m & strict).sum(), "with |DI slope|<=2", (m & (abs(c["di_slope"]) <= 2)).sum(), "median slope", round(float(np.median(c["di_slope"][m])), 2))
