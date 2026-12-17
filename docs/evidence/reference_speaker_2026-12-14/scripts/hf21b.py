"""HF-hold searches. Scores home_nest_hf_12699_w10_v60_v1 / _v50_v1 = the paired 12699 Hz score (10-inch handoff) + the existing top-octave term of home_handoff_16k_r4:
hold = rms over 8 kHz-12699 Hz of (width - that plane's own 2-8 kHz mean) / 3 deg. H counts 2/3 and V 1/3 here (the fault is horizontal): + (2 H + V)/9 per degree, i.e. H 3 deg = 2/3, V 3 deg = 1/3. Never rank against other ids."""
import sys, runpy, yaml, numpy as np; from dataclasses import replace; import wide21b as Q, hf_family_b as F; P = Q.P; hc = P.hc; F.register()
IDS = {60: "home_nest_hf_12699_w10_v60_v1", 50: "home_nest_hf_12699_w10_v50_v1"}; _prev = hc.HF.home_w1_fitness
for v, i in IDS.items(): hc.HF.POLICIES[i] = replace(hc.HF.POLICIES[P.ID], v=replace(hc.HF.POLICIES[P.ID].v, angle_lo_deg=v-5., angle_hi_deg=v+5.)); hc.IDS += (i,); hc.R3 += (i,)
def score(resp, size_penalty=0., *, fitness_id=hc.HF.FITNESS_ID):
    if fitness_id not in IDS.values(): return _prev(resp, size_penalty, fitness_id=fitness_id)
    f = np.asarray(resp.freqs_hz, float)
    if f[-1] < 12699.-1e-6 or f[0] > 800.: raise ValueError("HF study needs support to 12699 Hz")
    v, t = P.p.original(resp, size_penalty, fitness_id=fitness_id)
    if v < hc.HF.UNMEASURED_FITNESS:
        d = (t["handoff_rms10_db"]-t["handoff_rms_db"])/2; h, ht = hc.hold(f, np.asarray(resp.h_angles_deg, float), resp.spl_h_db); u, ut = hc.hold(f, np.asarray(resp.v_angles_deg, float), resp.spl_v_db); e = (2*h+u)/9
        t.update(fit_handoff=t["fit_handoff"]+d, top_hold_h_deg=h, top_hold_v_deg=u, top_h_deg=ht, top_v_deg=ut, fit_top=e, fit_raw=t["fit_raw"]+d+e); v = min(t["fit_raw"], hc.HF.FITNESS_CAP)
    return float(v), t
hc.HF.home_w1_fitness = score
def prepare():
    for i, (arm, v, brief) in enumerate((("p3_60", 60, "p3_brief.yaml"), ("p3_50", 50, "brief.yaml"))):
        box, s = F.STARTS[arm]; y = yaml.safe_load(P.p.CONFIG.read_text()); y.update(name="hf21b_"+arm, brief_file=brief, description=f"HF hold search from the P3 body, 80 x {v}, 12 knobs, 220 mm / 10 inch", seed_params={k: round(float(a), 6) for k, a in zip(box, s)}, bounds={k: dict(lo=l, hi=h, search=True) for k, (l, h) in box.items()}); y["generator"].update(wall_thickness_mm=5., rows=dict(type=F.KIND, row_span="half", schema=arm)); y["mesh"]["rear_res_factor"] = 3.; y["search"].update(fitness=IDS[v], budget=300, max_attempts=600, popsize=14, sigma0=.10, seed=121731+i); (P.OUT/(y["name"]+".yaml")).write_text(yaml.safe_dump(y, sort_keys=False))
if __name__ == "__main__":
    op = sys.argv[1]
    if op == "prepare": prepare()
    elif op in ("shape_check", "search_preflight", "run_campaign_night"): sys.argv = [str(P.ROOT/"tools"/(op+".py"))]+sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")
    else: from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
