"""Steadiness-first brief: weights tested on a SELECTED set of stored responses (<=505 mm wide, 10 m). Single process, not 03_rescore.

Selection: 130 best and 120 random by home_fit, plus favourites. One scoring pass per brief; constancy and coverage are
recombined afterwards with the production functions, so every weight variant is exact."""
import copy, json, logging
from common import *
from scipy.stats import spearmanr
logging.disable(logging.CRITICAL)
from hornlab_search.objective import replay as R, scalar_v9 as V9, scalar_v10 as V10
from hornlab_search.objective.scalar_v11 import objective_v11
from hornlab_search.search import evaluate as EV
from hornlab_search.solve.cache import load_response
EV.directivity_extras = lambda *a, **k: {}; V10._diag_term = lambda *a, **k: 0.0          # report-only, weight 0
P = ROOT / "examples/briefs/home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml"
b = yaml.safe_load(P.read_text(encoding="utf-8")); b["name"] = "PROPOSED_home_two_way_80x50_xo900_w500_steady"
b["description"] = "PROPOSED, not registered. Owner goal 2026-12-08: one constant angle per plane inside H 75-85 / V 45-55, H and V equal, 500 mm wide; V free to widen below 1600 Hz. Parent: " + P.name
b["envelope"].update(max_mouth_w_mm=500.0, max_mouth_h_mm=390.0, max_depth_mm=300.0)
t = b["target"]; t["coverage_profile"]["v"][0]["hz"] = 1600; t.pop("freq_weights", None)
o = b["objective"]; o["cov_v_weight"] = 1.0; o["constancy"] = {"mode": "strict", "weight": 2.0, "tolerance": 0.0625}; o["cd"]["band_hz"] = [1600.0, 8000.0]
b["weights"].update(dislope=0.0, di_roughness=0.0); b["grid"]["screen_extra_hz"] = [250, 315, 400, 900, 1200, 1550, 2000, 2573, 3311, 4260, 5500, 7000]
(HERE / "proposed_home_two_way_steady.yaml").write_text(yaml.safe_dump(b, sort_keys=False), encoding="utf-8")
B = {"N": R.load_brief_context(HERE / "proposed_home_two_way_steady.yaml"), "P": R.load_brief_context(P)}
s = snap(); z = np.load(HERE / "home_columns.npz"); fit = z["fit"]; hs = np.array([x["design_hash"] for x in s.obs]); dims = np.array([x.get("dims_mm") or [np.nan] * 3 for x in s.obs], float)
ok = np.array([not x.get("dup_of") and not x.get("exclusion") and bool(x.get("has_response")) and (x.get("features") or {}).get("distance_m") == 10 and x["tier"] == "screen" for x in s.obs]) & np.isfinite(fit) & (dims[:, 0] <= 505)
q = np.nonzero(ok)[0]; q = q[np.argsort(fit[q])]; _, u = np.unique(hs[q], return_index=True); q = q[np.sort(u)]
rng = np.random.default_rng(3); ids = list(dict.fromkeys([*q[:130], *rng.choice(q[130:], 120, replace=False), *[s.by_key[fav_key(s, r, h)] for _, h, _, r in favorites()]]))
K = ("rip", "flat", "flat_cv", "load", "dislope", "di_roughness", "cd_lw", "cd_di_std", "cd_nacc", "offaxis_smooth"); T = {k: [] for k in B}; C = []
for i in ids:
    r = load_response(ROOT / s.obs[i]["key"] / "response.npz"); f = r.freqs_hz
    for k, br in B.items():
        m = EV.metrics_from_response(r, br.target); j, tt = objective_v11(m, r, True, br.target, br.weights, br.objective_params); T[k].append([tt[x] for x in K])
    p9 = B["N"].objective_params.v10.v9; tg = B["N"].target; band = (f >= 350) & (f <= 8000)
    C.append([V9._plane_cov_cost(m, tg, f, band, p9, a) for a in "hv"] + [V9._plane_constancy_cost(m, tg, f, band, p9, a) for a in "hv"])
T = {k: np.array(v) for k, v in T.items()}; C = np.array(C); ids = np.array(ids); top = slice(0, 130)
sz = (np.maximum(0, (dims[ids] / np.array([500, 390, 300])).max(1) - 1) / .05) ** 2; W = lambda br: np.array([br.weights.get(k, 0) for k in K[:6]] + [1.5, .75, .75, 1.0])
print("selected", len(ids), "| median weighted J by term, best 130:", {k: round(float(np.median(T['N'][top][:, n] * W(B['N'])[n])), 2) for n, k in enumerate(K)})
print("same under the parent brief P (CD band from 900 Hz):", {k: round(float(np.median(T['P'][top][:, n] * W(B['P'])[n])), 2) for n, k in enumerate(K)})
print("Spearman of each term with H wobble / V wobble / V width at 900 (all selected)")
for n, k in enumerate(K): print(f"  {k:14s} N " + "/".join(f"{spearmanr(T['N'][:, n], z[x][ids])[0]:+.2f}" for x in ("hw", "vw", "v900")) + "   P " + "/".join(f"{spearmanr(T['P'][:, n], z[x][ids])[0]:+.2f}" for x in ("hw", "vw", "v900")))
print("weight test: ratio = constancy weight/tolerance. J of a 2.89 deg rms (random) plane = ratio*0.0835")
def rep(nm, J):
    o = np.argsort(J); t20 = o[:20]; g = lambda x: np.median(z[x][ids[t20]]); print(f"  {nm:34s} rho(fit) {spearmanr(J, fit[ids])[0]:.2f} | top20: fit {np.median(fit[ids[t20]]):.1f} H {g('hl'):.0f}+-{g('hw'):.1f} V {g('vl'):.0f}+-{g('vw'):.1f} load {g('rez'):.2f} loadJ {np.median(T['N'][t20, 3]):.2f} offaxis {np.median(T['N'][t20, 9]):.2f} lw {np.median(T['N'][t20, 6]):.2f} | in fit-top20 {len(set(t20) & set(np.argsort(fit[ids])[:20]))}"); return o
rep("parent P as written", T["P"] @ W(B["P"]) + (C[:, 0] + .5 * C[:, 1]) / 3 + (C[:, 2] + .5 * C[:, 3]) / .25)
for ratio in (4, 8, 16, 32, 64): rep(f"N ratio {ratio}, V weight 1", T["N"] @ W(B["N"]) + (C[:, 0] + C[:, 1]) / 3 + ratio * (C[:, 2] + C[:, 3]) + sz)
JN = T["N"] @ W(B["N"]) + (C[:, 0] + C[:, 1]) / 3 + 16 * (C[:, 2] + C[:, 3]) + sz
w = T["N"] @ W(B["N"]); print("spread (sd) over best 130: other terms", round(float(w[top].std()), 2), "| constancy at ratio 8/16/32", [round(float((x * (C[top, 2] + C[top, 3])).std()), 2) for x in (8, 16, 32)])
print("rest-of-v11 only (no constancy) vs fit: rho", round(float(spearmanr(w, fit[ids])[0]), 2))
for l, H in (("sum", z["hw"] + z["vw"]), ("rss", np.hypot(z["hw"], z["vw"])), ("max", np.maximum(z["hw"], z["vw"]))):
    miss = fit - z["hw"] - z["vw"]; v = (H + miss)[q]; o = q[np.argsort(v)][:20]; print(f"combine planes by {l}: top-20 H wobble {np.median(z['hw'][o]):.1f} V {np.median(z['vw'][o]):.1f}, worst plane max {np.maximum(z['hw'], z['vw'])[o].max():.1f}")
np.savez_compressed(HERE / "scoring_terms.npz", ids=ids, C=C, N=T["N"], P=T["P"])
