"""Search configs for the wall-law variants: every knob free except the lip wrap; the waist can open all the way to no pinch. Bounds are real 1-inch mm / deg; the generator enlarges by 18/12.7."""
import sys, yaml; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import wall_law_family as WL, wall_variants as V
CF = Path(__file__).resolve().parents[1]/"configs/handoff"
BOX = dict(waist=(4.5, 12.7), pinch_in=(14, 27), turn_h=(1., 2.1), turn_v=(.3, 1.3), a_h=(36, 49), a_d=(34, 47), a_v=(-4, 4), ridge=(0, 14), pow=(2.5, 6.), v_in=(8, 22), w=(-28, 14), h=(-20, 16), depth=(-10, 24), lead=(4, 34), sweep=(0, 26), n=(2.8, 8.), rho_h=(13, 27), rho_v=(13, 27), blend=(0., 1.), pre=(0., 45.)); WIDE = dict(a_d=None, w=(230., 520.), h=(150., 215.), pinch_in=(8., 27.), a_h=(36., 54.), v_in=(5., 22.), turn_v=(.4, 1.6), rho_v=(6., 16.), wide=(2.6, 5.), blend_v=(0., 1.)); REL = ("a_v", "w", "h", "depth")
def dead(x, b, tol=.15):
    """lock every knob that does not move this horn's wall (rms mm for a step of 18 % of its range), so the optimiser never searches a knob that does nothing"""
    import numpy as np; s = {a[4:]: v for a, v in x.items()}; I = WL.inner(s)[0]; off = []
    for a, r in b.items():
        if not r["search"]: continue
        d = .18*(r["hi"]-r["lo"]); m = 0.
        for v in (min(x[a]+d, r["hi"]), max(x[a]-d, r["lo"])):
            try: m = max(m, float(np.sqrt(((WL.inner(dict(s, **{a[4:]: v}))[0]-I)**2).sum(-1).mean())))
            except Exception: m = 9.
        if m < tol: b[a] = dict(lo=x[a], hi=x[a], search=False); off.append(a[4:])
    return off
def config(k, name=None, change=None, budget=1, seed=121900):
    p = dict(V.params(k), **(change or {})); v = V.V[k][1]; y = yaml.safe_load((CF/"TB_native_bld.yaml").read_text(encoding="utf8")); name = name or k; y.update(name=name, brief_file=f"brief_handoff2_v{v}_x18_16k.yaml", description=f"{V.V[k][0]}. Wall-angle law with the throat pinch built in, 80 x {v}, scored to 16 kHz. Exact 36 mm enlargement of a 1-inch horn; knobs are REAL 1-inch mm and deg.")
    y["generator"] = dict(name="grid", seed_policy="explicit", span="quarter", wall_thickness_mm=3., size_policy="report_only", rows=dict(type=WL.KIND, scale=18/12.7)); y["seed_params"] = {"g_w_"+q: round(float(p[q]), 4) for q in WL.P}; b = {}
    for q in WL.P:
        x = y["seed_params"]["g_w_"+q]
        if p["wide"] > 0 and q in WIDE:                        # flat-walled wide horns: a_d does nothing there, so it is never searched
            if WIDE[q] is None: b["g_w_"+q] = dict(lo=x, hi=x, search=False); continue
            lo, hi = WIDE[q]; b["g_w_"+q] = dict(lo=round(min(lo, x), 4), hi=round(max(hi, x), 4), search=True); continue
        if q not in BOX: b["g_w_"+q] = dict(lo=x, hi=x, search=False); continue
        lo, hi = BOX[q]; lo, hi = (x+lo, x+hi) if q in REL else (min(lo, x), max(hi, x)); b["g_w_"+q] = dict(lo=round(float(lo), 4), hi=round(float(hi), 4), search=True)
    if p["wide"] > 0: dead(y["seed_params"], b)
    y["bounds"] = b; y["search"].update(fitness=f"home_handoff_16k_r4v{v}_x18", budget=budget, max_attempts=4000, popsize=13, sigma0=.18, seed=seed); f = CF/f"{name}.yaml"; f.write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8"); return f
if __name__ == "__main__":
    import numpy as np, wall_geo as G; r = np.random.default_rng(5)
    for k in V.V: config(k)
    B = V.params("W01_base60")
    for nm, draw in (("uniform over the box", lambda lo, hi, x: r.uniform(lo, hi)), ("first CMA generation", lambda lo, hi, x: np.clip(x+.18*(hi-lo)*r.normal(), lo, hi))):
        S, bad = [], []
        for _ in range(150):
            p = dict(B); p.update({q: float(draw(*((B[q]+lo, B[q]+hi) if q in REL else (lo, hi)), B[q])) for q, (lo, hi) in BOX.items()})
            try: c = G.check(p); S.append((c["steepest"], c["area"], c["lead"]))
            except Exception as e: bad.append(str(e)[:90])
        S = np.array(S); print(nm, "| refused", len(bad), "of 150", set(bad), "| steepest median/max", np.percentile(S[:, 0], [50, 100]).round(2), "| passage area min", S[:, 1].min().round(2), "| lead 5/50/95 %", np.percentile(S[:, 2], [5, 50, 95]).round(0))
