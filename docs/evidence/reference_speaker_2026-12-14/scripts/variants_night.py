"""25 true-pinch variants. 17 symmetric: hornlab-search CMA, seed + 7 = 8 solves each, 3 knobs (pinch strength, side-wall angle, top/bottom angle), scored to 16 kHz (home_handoff_16k_r4*).
8 fitted round the woofer: complete-speaker CMA, seed + 5 = 6 solves each, knobs pinch strength, top/bottom angle, centre spacing; every solve is the true-size horn alone (16 kHz, untrimmed twin) plus box + woofer + horn with the lower edge fitted.
Speaker value P = 0.35 L(900) + 0.4 L(1000) + 0.25 L(1100 Hz target) + 0.25 x horn score; then the best 5 symmetric horns get the same speaker solve. One CMA generation each: a screening round, the best are to be extended with --resume / more generations.
Controls: PAUSE, STOP, deadline.txt in runs/variants25_2026-12-16."""
import sys, json, time, subprocess, copy, pickle, ctypes; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N, speaker_loop as SL, handoff_cma as HC, variant_geo as VG, variants25 as V; import numpy as np, yaml; from concurrent.futures import ProcessPoolExecutor
W = N.ROOT/"runs/variants25_2026-12-16"; D = json.loads((V.OUT/"variants.json").read_text()); SYM = [k for k in V.V if not V.V[k][3]]; ASY = [k for k in V.V if V.V[k][3]]; FXS = (900, 1000, 1100); SLP = (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))
def config(k):
    d = D[k]; v = V.V[k][1]; s, kn = VG.spec(d["params"], d["amp"]); y = yaml.safe_load((N.CF/"TB_native_bld.yaml").read_text(encoding="utf8")); y["name"] = "T"+k; y["brief_file"] = f"brief_handoff2_v{v}_x18_16k.yaml"; y["description"] = f"{V.V[k][0]}. True native throat pinch, rectangular mouth, 80 x {v}, scored to 16 kHz. Exact 36 mm enlargement of a 1-inch horn (real size {d['size']} mm)."; y["generator"]["rows"]["parent_spec"] = s
    y["seed_params"] = kn; y["bounds"] = {q: dict(lo=x, hi=x, search=False) for q, x in kn.items()}
    for q, r in (("g_dp_amp", 5.), ("g_dp_a_h", 4.), ("g_dp_a_v", 4.)): y["bounds"][q] = dict(lo=round(kn[q]-r, 4), hi=round(kn[q]+r, 4), search=True)
    y["search"].update(fitness=f"home_handoff_16k_r4v{v}_x18", budget=8, max_attempts=80, popsize=7, sigma0=.25, seed=121700+int(k[:2])); f = N.CF/f"T{k}.yaml"; f.write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8"); return f
def status(S, now):
    T = [f"# 25 true-pinch horns\n\nUpdated {time.strftime('%d %b %H:%M')} ET. Now: {now}\n\nReal 1-inch sizes. Lower is better.\n\n## Horn alone (17 symmetric, 8 solves each, to 16 kHz)\n\n| Horn | Solved | First | Best | H (RMS) | V (RMS) | H / V at 16 kHz | Woofer mismatch dB | Loading 830 / worst 0.9-5.6k |\n|---|---|---|---|---|---|---|---|---|\n"]
    for k in SYM:
        r = (S.get(k) or {}).get("run"); Q = N.rows(r) if r else []
        if not Q: T.append(f"| {k} | 0 | | | | | | | |\n"); continue
        b = min(Q, key=lambda q: q["objective"]); t = b["terms"]; T.append(f"| {k} | {len(Q)} | {Q[0]['objective']:.2f} | **{b['objective']:.2f}** | {t['w1_h_mean_deg']:.0f} ({t['w1_h_rms_deg']:.1f}) | {t['w1_v_mean_deg']:.0f} ({t['w1_v_rms_deg']:.1f}) | {t['top_h_deg']:.0f} / {t['top_v_deg']:.0f} | {t['handoff_rms_db']:.1f} | {t['rez_830']:.2f} / {t['fit_min_re_z']:.2f} |\n")
    T.append("\n## Complete speakers (box + woofer)\n\nX08 reference: loss 1.68 / 1.94 / 3.13 at about 880 / 980 / 1080 Hz. Best earlier 60 degree horn: 1.69 / 1.72 / 1.81.\n\n| Horn | Woofer | Solve | Value P | Loss 900 | 1000 | 1100 | Horn score | Spacing | Forward | H / V at 16 kHz |\n|---|---|---|---|---|---|---|---|---|---|---|\n")
    for e in sorted(S.get("speakers", []), key=lambda e: e.get("P", 99)): T.append(f"| {e['k']} | {e['w']} | {e['n']} | **{e['P']:.2f}** | {e['L'][0]:.2f} | {e['L'][1]:.2f} | {e['L'][2]:.2f} | {e['horn']:.2f} | {e['S']:.0f} | {e['forward']:.0f} | {e['top'][0]:.0f} / {e['top'][1]:.0f} |\n" if "P" in e else f"| {e['k']} | {e.get('w','')} | {e['n']} | failed: {e['fail'][:110]} |\n")
    (W/"STATUS.md").write_text("".join(T), encoding="utf8")
def save(S): (W/"state.json").write_text(json.dumps(S, indent=1, default=float))
def symmetric(S, k, end):
    f = config(k); bad = 0; s = S.setdefault(k, {})
    while bad < 3 and N.wait(end):
        status(S, "horn "+k); old = {p.name for p in (N.ROOT/"runs").glob("20261*-screen-*")}; c = [N.PY, "-B", str(Path(__file__).with_name("handoff_cma.py")), "search", "--config", str(f), "--mode", "screen", "--budget", "8", "--size-policy-exception", "Owner request 2026-12-16 02:43 ET: soft J penalty on mouth height toward the woofer instead of a hard gate"]+(["--resume", s["run"]] if s.get("run") else [])
        with open(W/f"{k}.log", "a", encoding="utf8") as lg: rc = subprocess.run(c, stdout=lg, stderr=subprocess.STDOUT, cwd=str(N.ROOT)).returncode
        if not s.get("run"):
            for p in (N.ROOT/"runs").glob("20261*-screen-*"):
                if p.name not in old and (p/"run.json").exists() and json.loads((p/"run.json").read_text(encoding="utf8")).get("config_name") == "T"+k: s["run"] = str(p)
        Q = N.rows(s["run"]) if s.get("run") else []; N.log(k, "exit", rc, len(Q), "horns, best", round(min([q["objective"] for q in Q], default=99), 2)); save(S)
        if rc == 0 and len(Q) >= 6: return
        bad += 1; time.sleep(30)
def speaker(S, k, n, p, amp, w, sp, t, end, tag):
    """true-size horn alone + installed solve + score; returns P (6 on failure)"""
    i = f"{tag}_{k}_{n}"; e = dict(k=k, n=n, w=w, S=sp)
    if any(q["k"] == k and q["n"] == n and q["w"] == w and "P" in q for q in S["speakers"]): return next(q["P"] for q in S["speakers"] if q["k"] == k and q["n"] == n and q["w"] == w and "P" in q)
    for _ in range(8):
        if not N.wait(end): return None
        try:
            I = VG.build(p, amp)[0]*VG.F; u = np.linspace(0, I.shape[1]-1, 97); j = np.floor(u).astype(int).clip(0, I.shape[1]-2); Q = I[:, j]+(I[:, j+1]-I[:, j])*(u-j)[None, :, None]
            arm = N.true_size(None, i, Q); f = W/"spec"/(i+".json"); g = f.with_suffix(".done.json"); lg = f.with_suffix(".log"); f.write_text(json.dumps(dict(id=i, arm=arm, woofer=w, x=dict(t=t, cut=0., u0=.2, S=sp, dp=0.))))
            with open(lg, "w", encoding="utf8") as L: subprocess.run([N.PY, "-B", SL.__file__, "--one", str(f)], stdout=L, stderr=subprocess.STDOUT, timeout=1800, cwd=str(N.ROOT))
            tx = lg.read_text(encoding="utf8", errors="replace")
            if not g.exists(): raise RuntimeError("GPU busy" if "GPU busy" in tx else (tx.strip().splitlines() or ["no output"])[-1])
            r = json.loads(g.read_text())
            with ProcessPoolExecutor(8) as ex: X = list(ex.map(SL.score_job, [(r["case"], r["standalone"], fx, s) for fx in FXS for s in SLP]))
            b = {}
            for q in X:
                if "error" in q or q["sym_tol"] > 6.1 or q["loss_w"] > 6 or abs(q["fx"]/q["fx_target"]-1) > .025: continue
                b[q["fx_target"]] = min(b.get(q["fx_target"], 5.), q["L_mean"])
            L3 = [b.get(x, 5.) for x in FXS]; (h, tm), _ = HC.rescore(r["standalone"], HC.R4[0 if V.V[k][1] == 50 else 1]); e.update(P=.35*L3[0]+.4*L3[1]+.25*L3[2]+.25*h, L=L3, horn=h, forward=r["projection"], low=r["low_centre"], top=[tm["top_h_deg"], tm["top_v_deg"]], rez=tm["rez_830"], amp=amp, a_v=p.get("a_v"), a_h=p.get("a_h"), case=r["case"], standalone=r["standalone"]); break
        except Exception as x:
            if "GPU busy" in repr(x): time.sleep(30); continue
            e["fail"] = repr(x)[:260]; break
    else: e["fail"] = "GPU busy 8 times"
    S["speakers"].append(e); save(S); status(S, "complete speakers"); N.log("speaker", i, round(e["P"], 2) if "P" in e else e["fail"][:200]); return e.get("P", 6.)
def asymmetric(S, k, end):
    import cma; d = D[k]; a = V.V[k][3]; lo, hi = (198., 238.) if a["w"] == "10" else (236., 275.); c = np.array([d["amp"], d["params"]["a_v"], a["S"]]); sc = np.array([2.5, 2.2, 8.]); f = W/f"{k}.cma.pkl"
    run = lambda n, x: speaker(S, k, n, dict(d["params"], a_v=float(x[1])), float(x[0]), a["w"], float(np.clip(x[2], lo, hi)), 1., end, "s")
    v0 = run(0, c)
    if v0 is None: return
    es = pickle.loads(f.read_bytes()) if f.exists() else cma.CMAEvolutionStrategy([0., 0., 0.], 1., dict(popsize=5, seed=121800+int(k[:2]), bounds=[[-2.2]*3, [2.2]*3], verbose=-9)); X = es.ask(); Y = []
    for n, x in enumerate(X, 1):
        v = run(n, c+sc*np.array(x))
        if v is None: return
        Y.append(v)
    es.tell(X, Y); f.write_bytes(pickle.dumps(es)); S.setdefault(k, {})["done"] = True; save(S)
def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); N.W = SL.W = W; N.ARMS = ("T25",); S = json.loads((W/"state.json").read_text()) if (W/"state.json").exists() else {}; S.setdefault("speakers", []); end = float((W/"deadline.txt").read_text()); P = N.ROOT/"runs/pinched_cma_2026-12-16/positions.log"
    while time.time() < end and "positions finished" not in P.read_text(encoding="utf8", errors="replace") and not (W/"STOP").exists(): status(S, "waiting for the last position tests"); time.sleep(15)
    k = "18_asym10_best60"; speaker(S, k, 0, D[k]["params"], D[k]["amp"], "10", 205., 1., end, "s")          # first: prove the whole speaker path on one horn
    for k in SYM:
        if len(N.rows(S[k]["run"])) >= 6 if (S.get(k) or {}).get("run") else False: continue
        symmetric(S, k, end)
    for k in ASY:
        if not (S.get(k) or {}).get("done"): asymmetric(S, k, end)
    B = sorted([k for k in SYM if (S.get(k) or {}).get("run") and N.rows(S[k]["run"])], key=lambda k: min(r["objective"] for r in N.rows(S[k]["run"])))[:5]; N.log("best symmetric", B)
    for k in B:
        r = min(N.rows(S[k]["run"]), key=lambda r: r["objective"]); q = r["params"]["grid"]; q = q.get("knobs") or q["rows"]["knobs"]
        for w, sp in (("10", 220.), ("12", 250.)): speaker(S, k, 0 if w == "10" else 1, dict(D[k]["params"], a_h=q["g_dp_a_h"], a_v=q["g_dp_a_v"]), q["g_dp_amp"], w, sp, 1., end, "b")
    status(S, "finished"); N.log("variants finished")
if __name__ == "__main__": main()
