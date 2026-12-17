"""Queue for the wall-law variants (owner 2026-12-16 10:02-10:10). Starts by itself once the 25-variant run and the two full-model checks have ended; it never interrupts them.
 T  16 wide horns designed from our solved horns, P the 5 proven wide horns at 16 kHz, L 16 landscape horns, then
 0  two references: the real ATH ST260-BLD and the same body without its pinch
 A  every symmetric design solved once (23 horns)
 B  knob test on the best one: every knob moved up and down alone, 2 solves per knob -> KNOBS.md: what each knob really does to H, V, top octave, woofer match, loading. Knobs that move nothing are locked for C.
 C  the five designs fitted round the 10- and 12-inch, solved as complete speakers
 D  CMA-ES from the best 60 and the best 50 degree horn with all working knobs, 55 horns at a time in turn, same run continued (--resume). Stop rule: at least 25 per knob, then under 1 % better in the last 10 generations; cap 60 per knob
 E  the best two horns of each arm as complete speakers with both woofers
SINGLE = True (owner 2026-12-16 10:54): only 0, A and C run, one solve per design.
Controls in the work folder: PAUSE, STOP, deadline.txt. One GPU job at a time, lock respected."""
import sys, json, time, subprocess, ctypes; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import wall_cma, cma_night as N, speaker_loop as SL, handoff_cma as HC, variants_night as VN, wall_law_family as WL, wall_variants as V, wall_configs as C; import numpy as np, yaml, land_variants as LV, ten_variants as TV, lean_variants as NV
_wp = V.params; V.params = lambda k: NV.params(k) if k in NV.V else TV.params(k) if k in TV.V else LV.params(k) if k in LV.V else _wp(k); V.V = {**NV.V, **TV.V, **LV.V, **V.V}; C.V = V; _cc = C.config; C.config = lambda k, *a, **q: NV.config(k, *a, **q) if k in NV.V else _cc(k, *a, **q)          # the wide, short set goes first (owner 2026-12-16 10:56)
W = N.ROOT/"runs/wall_law_2026-12-16"; SYM = [k for k in V.V if not V.V[k][3]]; ASY = [k for k in V.V if V.V[k][3]]; REASON = "Owner request 2026-12-16 02:43 ET: soft J penalty on mouth height toward the woofer instead of a hard gate"; SINGLE = True; FIT = True;           # fitted horns sit flush in a pocket in the box (recess.py), owner 2026-12-16 11:59
KN = list(C.BOX); REFS = ("R1_ath_bld", "R2_ath_no_pinch")
_wait, _halt = N.wait, []
def wait(end):
    """a STOP once seen stays in force for this process, even if the file is removed for the next copy"""
    if (W/"STOP").exists(): _halt.append(1)
    ok = not _halt and _wait(end)
    if (W/"STOP").exists(): _halt.append(1)
    return ok and not _halt
N.wait = wait
def save(S): (W/"state.json").write_text(json.dumps(S, indent=1, default=float))
def others():
    import psutil
    for q in psutil.process_iter(["name", "cmdline"]):
        if "python" in (q.info["name"] or "").lower() and any(Path(str(a)).name in ("variants_night.py", "full_confirm.py") for a in q.info["cmdline"] or []): return True
    return False
def search(S, name, budget, end):
    """run or continue the search of one config; True when it has `budget` valid horns"""
    s = S["runs"].setdefault(name, {}); bad = 0
    while bad < 3 and N.wait(end):
        n = len(N.rows(s["run"])) if s.get("run") else 0
        if n >= budget: return True
        old = {p.name for p in (N.ROOT/"runs").glob("20261*-screen-*")}; c = [N.PY, "-B", str(Path(__file__).with_name("wall_cma.py")), "search", "--config", str(C.CF/f"{name}.yaml"), "--mode", "screen", "--budget", str(budget), "--size-policy-exception", REASON]+(["--resume", s["run"]] if s.get("run") else [])
        with open(W/f"{name}.log", "a", encoding="utf8") as lg: rc = subprocess.run(c, stdout=lg, stderr=subprocess.STDOUT, cwd=str(N.ROOT)).returncode
        if not s.get("run"):
            for p in (N.ROOT/"runs").glob("20261*-screen-*"):
                if p.name not in old and (p/"run.json").exists() and json.loads((p/"run.json").read_text(encoding="utf8")).get("config_name") == name: s["run"] = str(p)
        m = len(N.rows(s["run"])) if s.get("run") else 0; save(S); N.log(name, "exit", rc, n, "->", m, "best", round(min([r["objective"] for r in N.rows(s["run"])], default=99), 2) if m else "-")
        if rc == 0 and m >= budget: return True
        if rc == 3: time.sleep(30); continue
        bad += 1; time.sleep(20)
    return False
def measure(run, h):
    """real-Hz acoustic results of one solved horn"""
    z = np.load(Path(run)/"designs"/h/"response.npz"); f = np.asarray(z["freqs_hz"], float)/HC.SX; wh, wv = (HC.width(f, np.asarray(z[a], float), z[b]) for a, b in (("h_angles_deg", "spl_h_db"), ("v_angles_deg", "spl_v_db"))); g = lambda y, lo, hi: np.interp(np.log(np.geomspace(lo, hi, 40)), np.log(f), y); zt = next((np.real(z[k]) for k in ("z_throat", "z_throat_norm", "impedance") if k in z.files), None)
    return dict(H1200=g(wh, 1100, 1300).mean(), H_mid=g(wh, 2000, 8000).mean(), H_wobble=g(wh, 1500, 12700).std(), H_12k=g(wh, 11300, 12700).mean(), H_16k=float(wh[-1]), V_mid=g(wv, 2000, 8000).mean(), V_wobble=g(wv, 2000, 12700).std(), V_12k=g(wv, 11300, 12700).mean(), V_16k=float(wv[-1]), load_900=float(np.interp(900., f, zt)) if zt is not None else np.nan, load_min=float(g(zt, 900, 5600).min()) if zt is not None else np.nan, ripple=float(g(zt, 1000, 6000).std()) if zt is not None else np.nan)
def archive(S, k, end):
    """a proven archived horn: exact shape, enlarged to the 36 mm exit, solved once to 16 kHz (real) and scored like the others"""
    from hornlab_search.config import load_config; from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord; from tools.shape_check import DesignSpace
    A = S.setdefault("archive", {})
    if A.get(k, {}).get("run"): return
    v = LV.PAR[k][1]; z = np.load(LV.OUT/f"{k}.npz"); Q = z["inner"]*18/12.7; d = N.ROOT/"runs"/f"land_{k}"; d.mkdir(exist_ok=True); (d/"brief.yaml").write_text((C.CF/f"brief_handoff2_v{v}_x18_16k.yaml").read_text(encoding="utf8"), encoding="utf8"); X = yaml.safe_load((N.ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs/X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); T = yaml.safe_load((C.CF/"TB_native_bld.yaml").read_text(encoding="utf8"))
    sp = rb.spec_from_record(SurfaceRecord(inner=Q, arc_length_mm=np.zeros(Q.shape[:2]), route="archive", meta={"edit": k}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="quarter"); X.update(name=f"land_{k}", brief_file="brief.yaml", description=f"{LV.PAR[k][0]}: archived {z['hash']}, exact shape, solved to 16 kHz real", generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}, solve=T["solve"], mesh=T["mesh"])
    for epw in (6., 6.4, 5.7, 6.8):
        X["mesh"]["epw"] = epw; (d/"config.yaml").write_text(yaml.safe_dump(X, sort_keys=False), encoding="utf8"); t = subprocess.run([N.PY, str(N.ROOT/"tools/shape_check.py"), str(d/"config.yaml")], capture_output=True, text=True, cwd=str(N.ROOT))
        if t.returncode == 0: break
    else: A[k] = dict(fail="does not mesh"); return
    if CHECK: A[k] = dict(run="checked", epw=epw); return
    for _ in range(6):
        if not N.wait(end): return
        e = subprocess.run([SL.HS, "run", "--config", str(d/"config.yaml"), "--mode", "screen", "--size-policy-exception", REASON], capture_output=True, text=True, timeout=900, cwd=str(N.ROOT)); (d/"run.log").write_text(e.stdout[-6000:]+e.stderr[-4000:], encoding="utf8")
        if "GPU busy" in e.stdout+e.stderr: time.sleep(30); continue
        h = DesignSpace.from_config(load_config(d/"config.yaml")).seed.hash(); r = sorted((N.ROOT/"runs").glob(f"2026*/designs/{h}/response.npz")); A[k] = dict(run=str(r[-1].parents[2]), hash=h, score=HC.rescore(r[-1].parent, f"home_handoff_16k_r4v{v}_x18")[0][0]) if r else dict(fail="no response"); break
    save(S); N.log("archive", k, A.get(k))
CHECK = False
def best(S, name): R = N.rows(S["runs"][name]["run"]); return min(R, key=lambda r: r["objective"])
def knobs(r): q = r["params"]["grid"]; q = q.get("knobs") or q["rows"]["knobs"]; return {k[4:]: float(v) for k, v in q.items()}
def status(S, now):
    T = [f"# Corrected throat-pinch horns (top and bottom lead)\n\nUpdated {time.strftime('%d %b %H:%M')} ET. Now: {now}\n\nReal 1-inch sizes and frequencies. Lower score is better. The GUI shows these runs enlarged: its Hz x 1.42 and its mm x 0.71 are the real values.\n\n| Design | Solved | Best score | H 2-8k / 12.7k / 16k | V 2-8k / 12.7k / 16k | Wobble H / V | H at 1.2k | Loading 900 / worst |\n|---|---|---|---|---|---|---|---|\n"]; L = []
    for n, s in S["runs"].items():
        if n.startswith("K_") or not s.get("run") or not N.rows(s["run"]): continue
        r = best(S, n); m = measure(s["run"], r["design_hash"]); L.append((r["objective"], f"| {n} | {len(N.rows(s['run']))} | **{r['objective']:.2f}** | {m['H_mid']:.0f} / {m['H_12k']:.0f} / {m['H_16k']:.0f} | {m['V_mid']:.0f} / {m['V_12k']:.0f} / {m['V_16k']:.0f} | {m['H_wobble']:.1f} / {m['V_wobble']:.1f} | {m['H1200']:.0f} | {m['load_900']:.2f} / {m['load_min']:.2f} |\n"))
    for n, a in S.get("archive", {}).items():
        if a.get("hash"): m = measure(a["run"], a["hash"]); L.append((a["score"], f"| {n} ({LV.PAR[n][0]}) | 1 | **{a['score']:.2f}** | {m['H_mid']:.0f} / {m['H_12k']:.0f} / {m['H_16k']:.0f} | {m['V_mid']:.0f} / {m['V_12k']:.0f} / {m['V_16k']:.0f} | {m['H_wobble']:.1f} / {m['V_wobble']:.1f} | {m['H1200']:.0f} | {m['load_900']:.2f} / {m['load_min']:.2f} |\n"))
    T += [x for _, x in sorted(L)]; T.append("\n## Complete speakers\n\nLoss at about 900 / 1000 / 1100 Hz. Reference X08: 1.68 / 1.94 / 3.13. Best earlier 60 degree horn: 1.69 / 1.72 / 1.81.\n\n| Horn | Woofer | Value P | 900 | 1000 | 1100 | Horn score | Spacing | Forward |\n|---|---|---|---|---|---|---|---|---|\n")
    for e in sorted(S.get("speakers", []), key=lambda e: e.get("P", 99)): T.append(f"| {e['k']} | {e['w']} | **{e['P']:.2f}** | {e['L'][0]:.2f} | {e['L'][1]:.2f} | {e['L'][2]:.2f} | {e['horn']:.2f} | {e['S']:.0f} | {e['forward']:.0f} |\n" if "P" in e else f"| {e['k']} | {e.get('w', '')} | failed: {e['fail'][:110]} |\n")
    (W/"STATUS.md").write_text("".join(T), encoding="utf8")
def knob_test(S, k, end):
    """returns the knobs that do something"""
    b = knobs(best(S, k)); R0 = best(S, k); m0 = measure(S["runs"][k]["run"], R0["design_hash"]); o = {}
    for q in KN:
        lo, hi = C.BOX[q]; lo, hi = (b[q]+lo, b[q]+hi) if q in C.REL else (lo, hi); d = .18*(hi-lo); r = {}
        for t, x in (("up", min(b[q]+d, max(hi, b[q]))), ("down", max(b[q]-d, min(lo, b[q])))):
            if abs(x-b[q]) < .25*d: continue
            n = f"K_{q}_{t}"; C.config(k, n, dict(b, **{q: x})); status(S, f"knob test: {q} {t}")
            if not search(S, n, 1, end):
                if time.time() >= end or (W/"STOP").exists(): return None
                continue
            e = best(S, n); r[t] = dict(x=x, score=e["objective"], **measure(S["runs"][n]["run"], e["design_hash"]))
        o[q] = r
    col = list(m0); T = [f"# What each knob does, measured by solving\n\nHorn: {k}, score {R0['objective']:.2f}. Each knob was moved alone by 18 % of its range, up and down; numbers are the change per upward move (half the up-minus-down difference). Degrees, real Hz; loading is Re z.\n\n| Knob | step | score up / down | "+" | ".join(col)+" | acts? |\n|---|---|---|"+"---|"*(len(col)+1)+"\n| *start* | | "+f"{R0['objective']:.2f} | "+" | ".join(f"{m0[c]:.2f}" if "load" in c or c == "ripple" else f"{m0[c]:.0f}" for c in col)+" | |\n"]; act = []; big = dict(H1200=3, H_mid=1.2, H_wobble=.6, H_12k=2.5, H_16k=5, V_mid=1.2, V_wobble=.6, V_12k=2.5, V_16k=6, load_900=.03, load_min=.02, ripple=.03)
    for q, r in o.items():
        if not r: act.append(q); continue
        g = {c: ((r["up"][c]-r["down"][c])/2 if len(r) == 2 else (r["up"][c]-m0[c] if "up" in r else m0[c]-r["down"][c])) for c in col}; far = {c: max(abs(v[c]-m0[c]) for v in r.values()) for c in col}; ds = max(abs(v["score"]-R0["objective"]) for v in r.values()); a = ds > .15 or any(far[c] >= big[c] for c in col)
        if a: act.append(q)
        T.append(f"| {q} | {max(abs(v['x']-b[q]) for v in r.values()):.1f} | "+" / ".join(f"{r[t]['score']:.2f}" if t in r else "-" for t in ("up", "down"))+" | "+" | ".join((f"**{g[c]:+.2f}**" if abs(g[c]) >= big[c] else f"{g[c]:+.2f}") if "load" in c or c == "ripple" else (f"**{g[c]:+.1f}**" if abs(g[c]) >= big[c] else f"{g[c]:+.1f}") for c in col)+f" | {'yes' if a else 'no'} |\n")
    (W/"KNOBS.md").write_text("".join(T), encoding="utf8"); (W/"knobs.json").write_text(json.dumps(dict(horn=k, base=m0, start=b, tests=o, active=act), indent=1, default=float)); N.log("knob test done, working knobs:", act); return act
def speaker(S, name, p, v, w, sp, end, n=0):
    VN.SL.__file__ = str(Path(__file__).with_name("recess.py")); VN.VG.build = lambda p_, a_: (np.array(WL.inner(p_)[0])/VN.VG.F,); VN.V.V[name] = ("", v); VN.W = W; VN.save = save; VN.status = lambda S_, now: status(S_, now); return VN.speaker(S, name, n, p, 0., w, sp, 1., end, "w")
def main():
    import msvcrt; W.mkdir(exist_ok=True); lock = open(W/"runner.lock", "w")
    try: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError: N.log("another copy is running, leaving"); return
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); (W/"spec").mkdir(exist_ok=True); N.W = SL.W = W; N.ARMS = ("T",); S = json.loads((W/"state.json").read_text()) if (W/"state.json").exists() else {}; S.setdefault("runs", {}); S.setdefault("speakers", []); end = float((W/"deadline.txt").read_text())
    hold = N.ROOT/"runs/variants25_2026-12-16/PAUSE"                      # owner 2026-12-16 11:42: the newest horns go to the front. The old set finishes its current horn, holds, and goes on when these are done
    if not S.get("front_done"):
        hold.write_text("held by wall_night.py while the T and P horns are solved; removed automatically\n")
        try:
            for k in [k for k in NV.V if k[0] == 'N' and not (S['runs'].get(k, {}).get('run') and N.rows(S['runs'][k]['run']))]: C.config(k); status(S, "design "+k); search(S, k, 1, end)          # from the proven horn, ten knobs: first
            for k in [k for k in SYM if k in TV.V and not (S['runs'].get(k, {}).get('run') and N.rows(S['runs'][k]['run']))]: C.config(k); status(S, "design "+k); search(S, k, 1, end)          # designed from our solved horns: first
            for k in LV.PAR: status(S, "proven horn "+k); archive(S, k, end)
            for k in [k for k in ASY if FIT and (k in TV.V or k in LV.V)]: status(S, "complete speaker "+k); speaker(S, k, V.params(k), V.V[k][1], V.V[k][3]["w"], V.V[k][3]["S"], end); speaker(S, k, V.params(k), V.V[k][1], V.V[k][3]["w"], V.V[k][3]["S"], end, 1)          # 0: centre of the lips flush, 1: whole front edge flush
            S["front_done"] = not _halt; save(S)
        finally: hold.unlink(missing_ok=True)
    while others() and time.time() < end and not (W/"STOP").exists(): status(S, "waiting for the running variant queue to finish"); time.sleep(30)
    if (W/"STOP").exists(): N.log("stopped before starting"); return
    for k in [k for k in SYM if k in LV.V and not (S['runs'].get(k, {}).get('run') and N.rows(S['runs'][k]['run']))]: C.config(k); status(S, "design "+k); search(S, k, 1, end)
    for k in [k for k in ASY if FIT and (k in TV.V or k in LV.V)]: status(S, "design "+k); speaker(S, k, V.params(k), V.V[k][1], V.V[k][3]["w"], V.V[k][3]["S"], end)
    for k in REFS: status(S, "reference "+k); search(S, k, 1, end)          # the real ATH BLD and the same body without its pinch: the cleanest test of the pinch
    for k in [k for k in SYM if k not in TV.V and k not in LV.V and k not in NV.V and not (S['runs'].get(k, {}).get('run') and N.rows(S['runs'][k]['run']))]: C.config(k); status(S, "design "+k); search(S, k, 1, end)
    if SINGLE:                                              # owner 2026-12-16 10:54: one solve per design, nothing more (stages B, D and E stay in the code, off)
        for k in ASY if FIT else []: status(S, "design "+k); speaker(S, k, V.params(k), V.V[k][1], V.V[k][3]["w"], V.V[k][3]["S"], end)
        status(S, "finished, one solve per design"); N.log("single solves finished"); return
    ok = [k for k in SYM if S["runs"].get(k, {}).get("run") and N.rows(S["runs"][k]["run"])]
    if not ok: N.log("no design solved, stopping"); return
    top = {v: min([k for k in ok if V.V[k][1] == v], key=lambda k: best(S, k)["objective"], default=None) for v in (60, 50)}; N.log("best starts", top); S["top"] = top; save(S)
    if "active" not in S:
        a = knob_test(S, top[60] or top[50], end)
        if a is None: return
        S["active"] = a; save(S)
    for k in ASY: speaker(S, k, V.params(k), V.V[k][1], V.V[k][3]["w"], V.V[k][3]["S"], end)
    arms = {}
    for v, k in top.items():
        if not k: continue
        n = f"C{v}_wall_cma"; b = knobs(best(S, k)); kt = json.loads((W/"knobs.json").read_text()) if (W/"knobs.json").exists() else {}
        if v == 60 and kt.get("horn") == k:                # start from the best horn seen so far, nudged ones included
            for q, r in kt["tests"].items():
                for x in r.values():
                    if x["score"] < best(S, k)["objective"] and x["score"] < S.get("start_score", 1e9): S["start_score"] = x["score"]; b = dict(knobs(best(S, k)), **{q: x["x"]})
        if not (C.CF/f"{n}.yaml").exists() or not S["runs"].get(n, {}).get("run"):
            f = C.config(k, n, b, budget=1, seed=122000+v); y = yaml.safe_load(f.read_text(encoding="utf8"))
            for q in KN:
                if q not in S["active"]: x = y["seed_params"]["g_w_"+q]; y["bounds"]["g_w_"+q] = dict(lo=x, hi=x, search=False)
            f.write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8")
        arms[n] = v
    nk = len(S["active"]); lo, cap = 25*nk, 60*nk; live = dict(arms)
    while live and time.time() < end and not (W/"STOP").exists():
        for n in list(live):
            m = len(N.rows(S["runs"][n]["run"])) if S["runs"].get(n, {}).get("run") else 0; status(S, f"CMA {n}, {m} horns, {nk} knobs")
            if not search(S, n, m+55, end): N.log(n, "stopped early"); live.pop(n); continue
            r = [x["objective"] for x in N.rows(S["runs"][n]["run"])]
            if len(r) >= cap or (len(r) >= lo and min(r[:-130])-min(r) < .01*min(r[:-130])): N.log(n, "finished at", len(r), "horns, best", round(min(r), 2)); live.pop(n)
    for n, v in arms.items():
        if not S["runs"].get(n, {}).get("run"): continue
        for i, r in enumerate(sorted(N.rows(S["runs"][n]["run"]), key=lambda r: r["objective"])[:2]):
            for j, (w, sp) in enumerate((("10", 212.), ("12", 246.))): speaker(S, f"{n}_{r['design_hash']}", knobs(r), v, w, sp, end, j)
    status(S, "finished"); N.log("wall-law queue finished")
if __name__ == "__main__": main()
