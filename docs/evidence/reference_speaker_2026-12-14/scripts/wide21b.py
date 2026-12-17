"""Wide-box searches with the paired 80 x 50 score (home_nest_pair_12699_w10_v50_v1, unchanged). prepare | shape_check | search_preflight | run_campaign_night | policy | any hornlab-search argument."""
import sys, runpy, yaml; import paired21 as P, wide_family_b as W; W.register()
BUD = {"lean": 250, "x08_": 200}
# one change each, just outside the old boxes, from the best pinned-run horn (n19); "both" = the two suspected directions together
PROBE = {"base": {}, "ah47": dict(g_r_a_h=47.), "ah52": dict(g_r_a_h=52.), "open8": dict(g_r_open=8.), "open15": dict(g_r_open=15.), "h160": dict(g_r_h=160.), "w380": dict(g_r_w=380.), "ad4": dict(g_r_a_d=-5.), "both": dict(g_r_a_h=47., g_r_open=10.)}
def write(name, arm, change, n, seed, why):
    box, start = W.STARTS[arm]; y = yaml.safe_load(P.p.CONFIG.read_text()); y.update(name=name, brief_file="brief.yaml", description=why, seed_params={k: round(float(v), 6) for k, v in dict(dict(zip(box, start)), **change).items()}, bounds={k: dict(lo=l, hi=h, search=True) for k, (l, h) in box.items()}); y["generator"]["wall_thickness_mm"] = 5.; y["mesh"]["rear_res_factor"] = 3.; y["generator"]["rows"] = dict(type=W.KIND, row_span="half", schema=arm); y["search"].update(fitness=P.ID, budget=n, max_attempts=2*n, popsize=12, sigma0=.10, seed=seed); (P.OUT/(name+".yaml")).write_text(yaml.safe_dump(y, sort_keys=False))
def prepare():
    for i, arm in enumerate(W.STARTS): write("wide21b_"+arm, arm, {}, BUD[arm[:4]], 121721+i, f"Wide box, {arm}, 220 mm / 10 inch")
    for k, c in PROBE.items(): write("probe21b_"+k, "lean_open", c, 1, 121700, "Probe outside the old box: "+(str(c) or "start"))
if __name__ == "__main__":
    op = sys.argv[1]
    if op == "prepare": prepare()
    elif op in ("shape_check", "search_preflight", "run_campaign_night"): sys.argv = [str(P.ROOT/"tools"/(op+".py"))]+sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")
    elif op == "policy": sys.argv = sys.argv[1:]; runpy.run_module("hornlab_search.search.campaign_size_policy", run_name="__main__")
    else: from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
