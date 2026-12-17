"""Loading-aware searches (experiment, owner direction 2026-12-16 21:38). home_nest_load_12699_w10_v60_v1 / _v50_v1 =
home_nest_hf_12699_w10_v60_v1 / _v50_v1 with ALL its loading terms removed (R deficit x 2/3 and the resonance guard) + WEIGHT * L,
L = log-frequency mean of |(z-1)/(z+1)|^2 over 650-5600 Hz with a smooth emphasis (1 + GAIN, 700-1500 Hz) -- see load_match.py. Directivity, top-octave hold, 10-inch handoff, angle and size terms are unchanged.
WEIGHT 8: the replaced terms already act like about 3 per unit L on under-loaded horns, so 1, 2 or 4 would push no harder than before; at 8 a typical within-search loading gain (IQR 0.04) equals about 1 degree of H + V wobble (0.33).
No gate: weak R or large X only costs score. Missing impedance costs the maximum (L = 1). True-size 1-inch solves only (stored Hz = physical Hz). Never rank against other ids."""
import sys, runpy, yaml, json, numpy as np; import hf21b as H, load_match as M, hf_family_c, wide_family_c; P = H.P; hc = H.hc; hf_family_c.register(); wide_family_c.register()
WEIGHT, GAIN = 8., 2.; IDS = {v: f"home_nest_load_12699_w10_v{v}_v1" for v in (60, 50)}; BASE = {IDS[v]: H.IDS[v] for v in IDS}; _prev = hc.HF.home_w1_fitness
for i, b in BASE.items(): hc.HF.POLICIES[i] = hc.HF.POLICIES[b]; hc.IDS += (i,)
def score(resp, size_penalty=0., *, fitness_id=hc.HF.FITNESS_ID):
    if fitness_id not in BASE: return _prev(resp, size_penalty, fitness_id=fitness_id)
    v, t = _prev(resp, size_penalty, fitness_id=BASE[fitness_id]); t["fitness_id"] = fitness_id
    if v >= hc.HF.UNMEASURED_FITNESS: return v, t
    old = hc.HF.LOAD_WEIGHT*(t["fit_load"] or 0.)+t["fit_load_extra"]+t["fit_resonance"]; z = getattr(resp, "z_throat", None); L, s = M.cost(resp.freqs_hz, z, gain=GAIN); e = WEIGHT*L
    t.update(M.report(resp.freqs_hz, z) if s.startswith("ok") else {}, load_replaced_cost=old, load_mismatch=L, load_mismatch_uniform=M.cost(resp.freqs_hz, z)[0], load_mismatch_status=s, fit_load_extra=0., fit_resonance=0., fit_mismatch=e, fit_raw=t["fit_raw"]-old+e)
    return float(min(t["fit_raw"], hc.HF.FITNESS_CAP)), t
hc.HF.home_w1_fitness = score
def prepare():
    """same body, box and target as the two searches they are compared with; start = that search's best horn under this score"""
    import pandas as pd; D = pd.read_csv(P.ROOT/"runs/analysis/load_pool.csv")
    for name, src, run, v, seed in (("load21_p3_60", "hf21b_p3_60", "hf21_p3_60", 60, 121751), ("load21_wide_50", "wide21b_lean", "wide21_lean_waist", 50, 121752)):
        d = D[D.name == run]; r = d.loc[(d[f"nl{v}"]+WEIGHT*d.Le).idxmin()]; y = yaml.safe_load((P.OUT/(src+".yaml")).read_text()); k = json.loads((P.ROOT/"runs"/r.run/"designs"/r.hash/"design.json").read_text())["params"]["grid"]["knobs"]
        y.update(name=name, description=f"Loading-aware 80 x {v} test search, start = {run} {r.hash}", seed_params={q: round(float(np.clip(k[q], b["lo"], b["hi"])), 6) for q, b in y["bounds"].items()}); y["search"].update(fitness=IDS[v], budget=50, max_attempts=100, popsize=10, sigma0=.13, seed=seed); (P.OUT/(name+".yaml")).write_text(yaml.safe_dump(y, sort_keys=False)); print(name, "start", r.hash, "n", r.n, "expected", round(r[f"nl{v}"]+WEIGHT*r.Le, 3), y["seed_params"])
if __name__ == "__main__":
    op = sys.argv[1]
    if op == "prepare": prepare()
    elif op in ("shape_check", "search_preflight", "run_campaign_night"): sys.argv = [str(P.ROOT/"tools"/(op+".py"))]+sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")
    else: from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
