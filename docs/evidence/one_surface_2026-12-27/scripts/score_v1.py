"""Research code for the proposed score `one_surface_v1` (docs/handoffs/one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md). NOT in force, never ranked against another score, no search uses it.
score(readings) -> (value, parts). Lower is better. value = beam wobble of the whole speaker in degrees + soft costs, all in degrees: inside a limit the cost is zero, outside it grows smoothly.
readings: spk = the repository's speaker score L_spk (lower is better), f (Hz), H, V, D = -6 dB width of the whole speaker per frequency (degrees; D = 45 degree plane), dip = worst drop within 20 degrees up or down with small delay and level errors (dB, positive), load_f, load_db = driver output against a perfect load per frequency (dB), size_mm (W, H, D), shape_mm = how far the shape rules are broken"""
import numpy as np
LIMITS = dict(H=(75., 85.), V=(45., 55.), dip=6., spk=2., load=1., even=3., size=(500., 950., 420.), top=12700.)
WEIGHTS = dict(H=1., V=1., D=.5, angle=.5, dip=1., spk=10., load=1., even=.5, size=20., shape=.1, missing=10.)
def over(x, k=.25): """0 inside the limit, straight line outside, with a short soft bend"""; x = np.maximum(np.asarray(x, float), 0.); return float(x*x/(x+k))
def wobble(f, w, lo, hi): g = np.geomspace(lo, hi, 80); return float(np.interp(np.log(g), np.log(f), w).std()), float(np.interp(np.log(g), np.log(f), w).mean())
def score(r, limits=LIMITS, weights=WEIGHTS):
    L, W = limits, weights; f = np.asarray(r["f"], float); p = {}; top = float(min(f[-1], L["top"])); m = {}
    for k, lo in (("H", 1200.), ("V", 1600.), ("D", 1600.)): v, m[k] = wobble(f, np.asarray(r[k], float), lo, top); p["wobble_"+k] = W[k]*v
    for k in "HV": p["angle_"+k] = W["angle"]*over(max(L[k][0]-m[k], m[k]-L[k][1]))
    p["dip"] = W["dip"]*(over(r["dip"]-L["dip"]) if r.get("dip") is not None else W["missing"]); p["spk"] = W["spk"]*over(r["spk"]-L["spk"]) if r.get("spk") is not None else W["missing"]; d = r.get("load_db")
    if d is None or not np.isfinite(d).all(): p["load"] = W["missing"]                                    # no data costs the most, so leaving it out never pays
    else: d = np.asarray(d, float); p["load"] = W["load"]*over(-np.minimum(d, 0.).mean()-L["load"]); p["load_even"] = W["even"]*over(np.ptp(d)-L["even"])       # no credit above a perfect load
    p["size"] = W["size"]*sum(over(s/q-1, .02) for s, q in zip(r["size_mm"], L["size"])) if r.get("size_mm") is not None else 0.; p["shape"] = W["shape"]*over(r.get("shape_mm", 0.)); p["top_missing"] = 0. if top >= L["top"]-1 else 4.*np.log2(L["top"]/top)
    return float(sum(p.values())), {k: round(float(v), 3) for k, v in p.items()}
