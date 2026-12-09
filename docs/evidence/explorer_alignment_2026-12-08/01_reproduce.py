"""Top 20 of the default view and of each GUI preset, with measured behaviour, and the favourites' ranks."""
import json
import numpy as np
from common import *
s = snap(); c = descriptors(s)
P = {
 "DEFAULT": {},
 "Compact home": dict(w_max="500", h_max="300", band_lo="1000", band_hi="8000", h_lo="60", h_hi="100", v_lo="40", v_hi="70",
    width_basis="main_lobe", max_outside_db="-6", rank="pref", pref=["corridor_wfrac:1:0.05:2", "corridor_mean_dev:0:5:1", "depth_mm:250:50:1"]),
 "CD 90x50": dict(band_lo="1000", band_hi="8000", h_lo="80", h_hi="100", v_lo="40", v_hi="60", width_basis="main_lobe", max_gap_oct="1.0",
    rank="pref", pref=["corridor_wfrac:1:0.05:2", "corridor_worst_dev:0:10:1", "di_band_slope_db_per_dec:0:0.5:1:target"]),
 "Smooth narrowing": dict(band_lo="700", band_hi="8000", rank="pref",
    pref=["di_band_slope_db_per_dec:3:1:2:target", "outside_peak_db:-6:3:1", "box_volume_l:30:10:1"]),
 "Loading first": dict(sort="loading_onset_hz", load_onset_max="800", source_motion="normal"),
 "Home700 V11": dict(cohort="v11_ledger", sort="canonical_j"),
 "sort brief_a": dict(sort="brief_a_j_total"), "sort brief_b": dict(sort="brief_b_j_total"),
 "sort DI slope": dict(sort="di_slope_db_per_dec"), "sort f_load": dict(sort="f_load_hz"),
}
out = []; favs = favorites(); summary = {}
for name, q in P.items():
    got = {}
    Q.run_query(s, q, _rank_consumer=lambda _q, r, sv: got.update(r=r, sv=sv))
    r = got["r"]; top = r[:20]
    pos = {s.obs[i]["key"]: k + 1 for k, i in enumerate(r)}
    fr = {}
    for fid, h, t, run in favs:
        fr[fid] = pos.get(fav_key(s, run, h))
    med = {k: round(float(np.nanmedian(c[k][top])), 2) if np.isfinite(c[k][top]).any() else None
           for k in ("h_mean", "h_in", "v_mean", "v_in", "di_std", "di_slope", "rez_min_700_1000")}
    dm = [s.obs[i]["dims_mm"] for i in top if s.obs[i].get("dims_mm")]
    summary[name] = dict(n_ranked=int(len(r)), runs_in_top20=len({s.obs[i]["run"] for i in top}),
        no_700_8k_support=int(np.isnan(c["h_mean"][top]).sum()), median=med,
        median_dims=[round(float(v)) for v in np.median(np.array(dm), 0)] if dm else None, fav_rank=fr)
    out.append(f"\n## {name}: ranked {len(r)}")
    for k, i in enumerate(top):
        o = s.obs[i]; nb = ((o.get("ledger") or {}).get("native") or {}).get("brief")
        out.append(f"{k+1:2d} {got['sv'][i]:.3f} {fmt_row(s, c, i)} | {o['run'][5:]} {str(nb)[:44]}")
out.append("\n## FAVOURITES (measured)")
for fid, h, t, run in favs:
    k = fav_key(s, run, h)
    out.append(f"{fid} {t[:30]:30s} " + (fmt_row(s, c, s.by_key[k]) if k else "NOT IN SNAPSHOT"))
(HERE / "01_top20.txt").write_text("\n".join(out), encoding="utf-8")
(HERE / "01_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
for n, v in summary.items(): print(n, json.dumps(v))
