"""load21.py (same loading-aware scores) plus the version d families with the top/bottom delay knob (delay_v.py).
probes : six one-solve comparisons, only delay_v differs from a solved base horn.   starts : write the two search configs, each starting from the best horn solved so far (parent search or probe)."""
import sys, glob, json, types, runpy, yaml, numpy as np; import load21 as X, hf_family_d, wide_family_d; P = X.P; hc = X.hc; hf_family_d.register(); wide_family_d.register()
FAM = {"p3": ("load21c_p3_60", hf_family_d.KIND, 60), "wide": ("load21c_wide_50", wide_family_d.KIND, 50)}; DEL = (-6., 6., 12.)
def config(n, name, knobs):
    src, kind, v = FAM[n]; y = yaml.safe_load((P.OUT/(src+".yaml")).read_text()); y["name"] = name; y["generator"]["rows"]["type"] = kind; y["bounds"]["g_r_delay_v"] = dict(lo=hf_family_d.DV.BOX[0], hi=hf_family_d.DV.BOX[1], search=True)
    y["seed_params"] = {k: round(float(knobs.get(k, 0.)), 6) for k in y["bounds"]}; return y
def save(y): (P.OUT/(y["name"]+".yaml")).write_text(yaml.safe_dump(y, sort_keys=False))
def solved(n):
    """(score, knobs, label, terms) of every horn solved under this score for the body, parent searches and probes"""
    src, _, v = FAM[n]; o = []
    for d in sorted(glob.glob(str(P.ROOT/"runs/2026121*T*-screen-*"))):
        try: c = yaml.safe_load(open(d+"/config.yaml", encoding="utf8"))
        except Exception: continue
        m = c.get("name", "")
        if m in (src, src.replace("21c", "21"), src.replace("21c", "21d")):
            for l in open(d+"/search.ndjson"):
                r = json.loads(l); t = r.get("terms") or {}
                if t.get("load_mismatch") is not None: o.append((r["objective"], r["params"]["grid"]["knobs"], f"{m} #{r['n']}", t))
        elif m.startswith("delay21_"+n):
            f = glob.glob(d+"/designs/*/response.npz")
            if f: z = np.load(f[0]); r = types.SimpleNamespace(**{k: z[k] for k in z.files}); r.z_throat = next(z[k] for k in ("z_throat", "z_throat_norm", "impedance") if k in z.files); s, t = hc.HF.home_w1_fitness(r, 0., fitness_id=X.IDS[v]); o.append((s, c["seed_params"], m, t))
    return sorted(o, key=lambda r: r[0])
def probes():
    b = json.load(open(P.ROOT/"runs/analysis/delay_bases.json"))
    for n in FAM:
        for e in DEL: save(config(n, f"delay21_{n}_{'m' if e < 0 else 'p'}{abs(e):.0f}", dict(b[n], g_r_delay_v=e)))
def starts():
    for i, n in enumerate(FAM):
        s, k, lab, t = solved(n)[0]; y = config(n, FAM[n][0].replace("21c", "21d"), k); y["description"] = f"Loading-aware search with the top/bottom delay knob, start = {lab} ({s:.2f})"; y["search"].update(budget=250, max_attempts=450, popsize=14, sigma0=.10, seed=121771+i); save(y); print(y["name"], "start", lab, round(s, 3))
if __name__ == "__main__":
    op = sys.argv[1]
    if op in ("probes", "starts"): globals()[op]()
    elif op == "read":
        for n in FAM:
            for s, k, lab, t in [r for r in solved(n) if r[2].startswith("delay21")]+solved(n)[:4]: print(f"{lab:26s} {s:.2f} other {t['fit_raw']-t['fit_mismatch']:.2f} L {t['load_mismatch']:.3f} R830 {t['r_830']:.2f} R1k {t['r_1000']:.2f} H {t['w1_h_mean_deg']:.1f}/{t['w1_h_rms_deg']:.1f} top {t['top_h_deg']:.1f} V {t['w1_v_mean_deg']:.1f}/{t['w1_v_rms_deg']:.1f} top {t['top_v_deg']:.1f} match {t['handoff_rms10_db']:.2f} delay {k.get('g_r_delay_v', 0):.1f}")
    elif op in ("shape_check", "search_preflight", "run_campaign_night"): sys.argv = [str(P.ROOT/"tools"/(op+".py"))]+sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")
    else: from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
