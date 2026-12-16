"""Self-refilling search over COMPLETE speakers (horn shape + lower-edge pull-up + lip + position + 10/12-inch woofer + crossover). Owner request 2026-12-16 01:22 ET.
It never runs out of jobs before its deadline: every design comes from the results so far, a failed design is recorded and the next one starts. Research objective, not a score identity:
  J = 0.4 L(833 Hz) + 0.4 L(882) + 0.2 L(980)  + pattern penalty;   L = tolerance-mean L_spk with the +-20 deg dip held to 6 dB and coherence kept (final220 rules; 5 where no setting exists)
  pattern = 0.05 (|H-80| and |V-50| beyond 3 deg) + 0.1 (RMS beyond 2 / 2.5 deg), standalone horn, 1.6 kHz to the top of its data. Nothing is refused for its angle.
Controls in the work folder: PAUSE, STOP, inbox/*.json (specs to run first). One GPU job at a time, the normal lock is respected, other users' jobs are waited for."""
import sys, os, json, time, subprocess, random, shutil, traceback; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from pull_up import *
W = ROOT/"runs/speaker_loop_2026-12-16"; PY = str(ROOT/".venv/Scripts/python.exe"); HS = str(ROOT/".venv/Scripts/hornlab-search.exe"); CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
BX = {"10": dict(box="10in_28L", w=300, h=470, d=320, y=94., r=130.5, S=(205., 250.)), "12": dict(box="12in", w=420, h=620, d=420, y=140., r=157.6, S=(240., 290.))}
KN = dict(g_L_mm=(172, 216), g_a_h_deg=(37.5, 41.5), g_a_v_deg=(21, 28), g_k_v=(.7, 1.8), g_sf_amt=(.08, .42), g_sf_ab=(.6, 1.), g_r_lip_mm=(13, 24), g_wrap_deg=(100, 172)); COMMON = ("t", "cut", "u0", "S", "dp")
OTHER = ("AH_X", "ATH_twinray", "small_a6b3", "JBL_biradial"); X0 = dict(g_L_mm=190., g_a_h_deg=39.6, g_a_v_deg=25., g_k_v=1., g_sf_amt=.1504, g_sf_ab=.7095, g_r_lip_mm=20.39, g_wrap_deg=157.12)
def rng(s): return dict(KN if s["arm"] == "X" else {}, t=(0., 1.), cut=(0., 1.), u0=(.15, .5), S=BX[s["woofer"]]["S"], dp=(0., 15.))
def shape(s):
    """half-span inner grid and the quarter config (X arm) or None"""
    from hornlab_search.config import load_config; from hornlab_search.geometry.record import record_for_design; from tools.shape_check import DesignSpace; import yaml
    if s["arm"] != "X": H = np.load(OUT/f"parent_{s['arm']}.npz")["inner"][::2]; q = None
    else:
        C = ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs"; y = yaml.safe_load((C/"X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); d = ROOT/"runs"/f"sloop_{s['id']}_q"; d.mkdir(parents=True, exist_ok=True); shutil.copyfile(C/"brief_r12p7_a2.yaml", d/"brief.yaml"); y["name"] = "sloop_"+s["id"]+"_q"; y["brief_file"] = "brief.yaml"
        for k in [k for k in s["x"] if k.startswith("g_")]: v = float(s["x"][k]); y["seed_params"][k] = v; y["bounds"].setdefault(k, {"search": False}).update(lo=v, hi=v)
        q = d/"config.yaml"; q.write_text(yaml.safe_dump(y, sort_keys=False)); cfg = load_config(q); r = record_for_design(DesignSpace.from_config(cfg).seed, cfg, n_phi=121, n_s=97); H = half(np.asarray(r.inner, float))[::4] if False else half(np.asarray(r.inner, float)[::4])
    b = BX[s["woofer"]]; x = s["x"]; H, D = pull(H, x["S"], b["r"], x["t"], u0=x["u0"], cut=x["cut"]); return H, q
def position(H, s):
    from hornlab_search.design.generators import grid; from pull_fit import dense; O = grid.grid_outer_points(H, 3., half=True); b = BX[s["woofer"]]; P = np.vstack([dense(H), dense(O)]); P = P+[0, b["y"]+s["x"]["S"], -P[:, 2].max()]; rr = np.hypot(P[:, 0], P[:, 1]-b["y"])
    for p in range(30, 141, 5):
        Q = P[:, 2]+p; d = np.maximum(np.c_[abs(P[:, 0])-b["w"]/2, abs(P[:, 1])-b["h"]/2, np.maximum(Q, -b["d"]-Q)], 0)
        if np.sqrt((d**2).sum(1)).min() >= 11.5 and (not (rr <= b["r"]).any() or Q[rr <= b["r"]].min() >= 31.5): return p+s["x"]["dp"], 2*O[..., 0].max(), O[..., 1].max()-O[..., 1].min(), np.ptp(O[..., 2])
    raise RuntimeError("no legal position within 140 mm")
def one(f):
    """child process: geometry, standalone (X arm), installed solve. Writes result json."""
    s = json.loads(Path(f).read_text()); res = dict(s); t0 = time.time()
    import yaml; from hornlab_search.system import speaker_solve as ss, installed_session as SS; from hornlab_search.config import load_config; from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord; from tools.analysis import oneinch_installed_pair as pair; from tools.shape_check import DesignSpace
    H, q = shape(s); p, w, h, dep = position(H, s); b = BX[s["woofer"]]; res.update(projection=p, w=w, h=h, depth=dep, low_centre=float(-H[0, :, 1].min()))
    if s.get("standalone"): res["standalone"] = s["standalone"]                      # already solved by the horn CMA
    elif q is not None:
        e = subprocess.run([HS, "run", "--config", str(q), "--mode", "screen"], capture_output=True, text=True, timeout=700, cwd=str(ROOT)); (q.parent/"run.log").write_text(e.stdout[-8000:]+e.stderr[-4000:], encoding="utf8")
        hq = DesignSpace.from_config(load_config(q)).seed.hash(); 
        if e.returncode == 3 or "GPU busy" in e.stdout+e.stderr: raise RuntimeError("GPU busy")
        D = sorted((ROOT/"runs").glob(f"2026*/designs/{hq}/response.npz")); assert D, "standalone solve left no response (exit %s)" % e.returncode; res["standalone"] = str(D[-1].parent)
    else: n = np.load(OUT/f"parent_{s['arm']}.npz"); res["standalone"] = str(ROOT/"runs"/str(n["run"])/"designs"/str(n["hash"]))
    d = ROOT/"runs"/f"sloop_{s['id']}"; d.mkdir(parents=True, exist_ok=True); C = ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs"; br = yaml.safe_load((C/"brief_r12p7_a2.yaml").read_text(encoding="utf8")); r0 = float(np.hypot(*H[len(H)//2, 0, :2])); br["driver"] = dict(br["driver"], exit_radius_mm=round(r0, 3), exit_angle_deg=2.0); (d/"brief.yaml").write_text(yaml.safe_dump(br, sort_keys=False))
    sp = rb.spec_from_record(SurfaceRecord(inner=H, arc_length_mm=np.zeros(H.shape[:2]), route="loop", meta={"edit": s["id"]}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="half"); y = yaml.safe_load((C/"X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(name="sloop_"+s["id"], brief_file="brief.yaml", description="speaker_loop "+s["id"], generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}); y["mesh"]["quadrants"] = "14"; (d/"config.yaml").write_text(yaml.safe_dump(y, sort_keys=False))
    cfg = load_config(d/"config.yaml"); des = DesignSpace.from_config(cfg).seed; hh = des.hash(); dd = d/"designs"/hh; dd.mkdir(parents=True, exist_ok=True); (dd/"design.json").write_text(json.dumps(dict(design_hash=hh, params=des.params, family=des.family))); mesh = ss._horn_full_from_design(des, cfg, d, 8., ss.F_MAX_HZ); ax = pair._mesh_axis(mesh)
    sel = SS.select_assembly((d, hh), box=b["box"], model=s.get("model", "half"), pose_request=dict(dx_mm=0., dy_mm=b["y"]+s["x"]["S"], dz_mm=p-ax["local_max_z_mm"], layout="freestanding"), horn_mesh=mesh); out = CASES/f"sloop_{s['id']}"; r = SS.run_installed_session(sel, out_dir=out, source=(d, hh), mode="auto", grid="search", horn_epw=8., authorized_by="owner-chat-2026-12-16T0122")
    res.update(case=str(r["case_dir"]), status=r.get("status"), solve_s=r.get("seconds"), gpu_s=time.time()-t0); Path(f).with_suffix(".done.json").write_text(json.dumps(res))
def score_job(a):
    """one crossover target x slope pair"""
    case, stand, fx, sl = a; import final220 as F; from speaker_loop_score import load
    try: c = load(case, stand); p = F.solve_g(c, float(fx), sl, 10., 3); return F.row(c, p) | dict(fx_target=fx, slopes="/".join(map(str, sl)))
    except Exception as e: return dict(error=repr(e)[:200], fx_target=fx)
def pattern(stand):
    from hf16k_metrics import width; z = np.load(Path(stand)/"response.npz"); f = z["freqs_hz"]; o = {}
    for k, S, a in (("H", z["spl_h_db"], z["h_angles_deg"]), ("V", z["spl_v_db"], z["v_angles_deg"])): w = np.array([width(S, a, i) for i in range(len(f))]); g = np.interp(np.log(np.geomspace(1600, f[-1], 200)), np.log(f), w); o |= {k+"_mean": float(np.nanmean(g)), k+"_rms": float(np.nanstd(g)), k+"_top": float(w[-1])}
    return o | dict(top_hz=float(f[-1]))
def total(res, rows):
    L = {}
    for r in rows:
        if "error" in r or r["sym_tol"] > 6.1 or r["loss_w"] > 6 or abs(r["fx"]/r["fx_target"]-1) > .025: continue
        if r["fx_target"] not in L or r["L_mean"] < L[r["fx_target"]]["L_mean"]: L[r["fx_target"]] = r
    g = lambda k: L[k]["L_mean"] if k in L else 5.; q = pattern(res["standalone"]); pen = .05*(max(0, abs(q["H_mean"]-80)-3)+max(0, abs(q["V_mean"]-50)-3))+.1*(max(0, q["H_rms"]-2)+max(0, q["V_rms"]-2.5)); keep = ("L_mean", "L_worst", "fx", "slopes", "fh", "fw", "delay", "gain", "pol", "sym_nom", "gate_margin", "travel_mm")
    return dict(J=.4*g(850)+.4*g(900)+.2*g(1000)+pen, pen=pen, L833=g(850), L882=g(900), L980=g(1000), pattern=q, best={str(k): {a: (v[a] if isinstance(v[a], str) else float(v[a])) for a in keep} for k, v in L.items()}, errors=sorted({r["error"] for r in rows if "error" in r})[:2])
def busy():
    """another GPU job holds the lock, or another night runner is alive (its clean-up step would fight with ours)"""
    import psutil
    try:
        if psutil.pid_exists(json.loads((ROOT/"runs/.gpu.lock").read_text())["pid"]): return True
    except Exception: pass
    for q in psutil.process_iter(["name", "cmdline"]):
        if "python" in (q.info["name"] or "").lower() and any("run_campaign_night" in str(a) for a in q.info["cmdline"] or []): return True
    return False
def propose(E, n):
    """elite mutation per (arm kind, woofer); 1 in 6 uniform random. Arms: X 60 %, other families 40 %; 10-inch 60 %, 12-inch 40 %."""
    w = "10" if random.random() < .6 else "12"; arm = "X" if random.random() < .6 else random.choice(OTHER); s = dict(id=f"{n:04d}", arm=arm, woofer=w); B = rng(s); P = sorted([e for e in E if e.get("J") and e["arm"] == arm and e["woofer"] == w], key=lambda e: e["J"])[:8]
    if len(P) < 3 or random.random() < 1/6: s["x"] = {k: random.uniform(*v) for k, v in B.items()}; s["how"] = "random"
    else:
        a, b = random.choice(P[:5]), random.choice(P); sg = random.choice((.05, .12, .25)); s["how"] = f"from {a['id']}x{b['id']}"; s["x"] = {}
        for k, (lo, hi) in B.items(): m = a["x"][k] if random.random() < .7 else b["x"][k]; s["x"][k] = float(np.clip(m+(random.gauss(0, sg)*(hi-lo) if random.random() < .6 else 0), lo, hi))
    if random.random() < .15: s["x"]["t"] = 0.
    return s
def seeds():
    o = [dict(arm="X", woofer=w, x=X0 | dict(t=t, cut=c, u0=.25, S=S, dp=0.)) for w, S in (("10", 220.), ("12", 250.)) for t, c in ((0., .8), (.3, .8))]+[dict(arm="X", woofer=w, x=X0 | dict(g_sf_amt=.33, t=.2, cut=.8, u0=.25, S=S, dp=0.)) for w, S in (("10", 220.), ("12", 250.))]
    return o+[dict(arm="X", woofer="10", x=X0 | dict(g_sf_amt=.4, t=.5, cut=0., u0=.25, S=220., dp=0.)), dict(arm="X", woofer="10", x=X0 | dict(t=1., cut=0., u0=.25, S=220., dp=0.)), dict(arm="AH_X", woofer="10", x=dict(t=0., cut=0., u0=.25, S=220., dp=0.)), dict(arm="ATH_twinray", woofer="10", x=dict(t=0., cut=0., u0=.25, S=220., dp=0.))]+[dict(arm=a, woofer=w, x=dict(t=1. if a == "ATH_twinray" else .5, cut=0., u0=.25, S=S, dp=0.)) for a in OTHER for w, S in (("10", 220.), ("12", 250.))]
def status(E, end, now=""):
    ok = [e for e in E if e.get("J")]; T = [f"# Speaker loop\n\nUpdated {time.strftime('%d %b %H:%M')} ET. Deadline {time.strftime('%d %b %H:%M', time.localtime(end))}. Solved and scored **{len(ok)}**, failed {sum('fail' in e for e in E)}, waiting for a score {sum('J' not in e and 'fail' not in e for e in E)}. Now: {now}\n\nLower is better. L = overall loss at that actual crossover.\n"]
    for w in ("10", "12"):
        T.append(f"\n## {w}-inch\n\n| # | Horn | J | 833 | 882 | 980 Hz | Size W x H x D | Spacing / forward | Pull / lip | H x V (RMS) |\n|---|---|---|---|---|---|---|---|---|---|\n"); P = sorted([e for e in ok if e["woofer"] == w], key=lambda e: e["J"])[:12]
        for e in P: q, x = e["pattern"], e["x"]; T.append(f"| {e['id']} | {e['arm']} | **{e['J']:.2f}** | {e['L833']:.2f} | {e['L882']:.2f} | {e['L980']:.2f} | {e['w']:.0f} x {e['h']:.0f} x {e['depth']:.0f} | {x['S']:.0f} / {e['projection']:.0f} | {x['t']:.2f} / {x['cut']:.2f} | {q['H_mean']:.0f} x {q['V_mean']:.0f} ({q['H_rms']:.1f} / {q['V_rms']:.1f}) |\n")
    F = [e for e in E if "fail" in e][-6:]; T.append("\nLast failures: "+("; ".join(f"{e['id']} {e['arm']}: {e['fail'][:110]}" for e in F) or "none")+"\n"); (W/"STATUS.md").write_text("".join(T), encoding="utf8")
def main(hours, limit=None):
    import ctypes; from concurrent.futures import ProcessPoolExecutor
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); [(W/k).mkdir(parents=True, exist_ok=True) for k in ("spec", "inbox", "inbox/done")]; log = W/"evals.ndjson"; L = {json.loads(l)["id"]: json.loads(l) for l in open(log)} if log.exists() else {}; E = list(L.values()); n = max([int(e["id"]) for e in E], default=-1)+1; dl = W/"deadline.txt"
    if not dl.exists(): dl.write_text(str(time.time()+hours*3600))
    q = seeds() if n == 0 else []; pend = {}; bad = 0
    def save(e): open(log, "a").write(json.dumps(e)+"\n")
    def harvest():
        for k in list(pend):
            e, fs = pend[k]
            if all(f.done() for f in fs):
                try: e.update(total(e, [f.result() for f in fs]))
                except Exception as x: e["fail"] = "score: "+repr(x)[:200]
                save(e); del pend[k]
    with ProcessPoolExecutor(14) as ex:
        while True:
            end = float(dl.read_text())
            if (W/"STOP").exists() or time.time() > end or (limit and n >= limit): break
            harvest()
            if (W/"PAUSE").exists() or busy() or shutil.disk_usage("C:/").free < 15e9 or len(pend) > 6: status(E, end, "waiting (paused, GPU in use, low disk or scoring backlog)"); time.sleep(15); continue
            box = sorted((W/"inbox").glob("*.json"))
            if box: s = json.loads(box[0].read_text()); box[0].replace(W/"inbox/done"/box[0].name)
            elif q: s = q.pop(0)
            else: s = propose(E, n)
            s["id"] = f"{n:04d}"; n += 1; s["x"] = {k: float(v) for k, v in s["x"].items()}; f = W/"spec"/f"{s['id']}.json"; f.write_text(json.dumps(s)); status(E, end, f"solving {s['id']} ({s['arm']}, {s['woofer']}-inch)")
            try:
                with open(W/"spec"/f"{s['id']}.log", "w", encoding="utf8") as lg: rc = subprocess.run([PY, "-B", __file__, "--one", str(f)], stdout=lg, stderr=subprocess.STDOUT, timeout=1800, cwd=str(ROOT)).returncode
                g = f.with_suffix(".done.json"); assert g.exists(), "exit %s: %s" % (rc, (W/"spec"/f"{s['id']}.log").read_text(encoding="utf8").strip().splitlines()[-1][:180]); e = json.loads(g.read_text()); E.append(e); bad = 0
                pend[s["id"]] = (e, [ex.submit(score_job, (e["case"], e["standalone"], fx, sl)) for fx in (850, 900, 1000) for sl in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))])
            except Exception as x:
                if "GPU busy" in repr(x) or "GPU busy" in ((W/"spec"/f"{s['id']}.log").read_text(encoding="utf8", errors="replace") if (W/"spec"/f"{s['id']}.log").exists() else ""): q.insert(0, {k: s[k] for k in ("arm", "woofer", "x")} | dict(how="retry after GPU busy")); time.sleep(20); continue
                e = dict(s, fail=repr(x)[:260]); E.append(e); save(e); legal = "no legal position" in e["fail"] or "Error" in e["fail"] and "GeneratorError" in e["fail"]; bad += 0 if legal else 1
                if not legal: subprocess.run([HS, "gpu-clean"], capture_output=True, cwd=str(ROOT))
                if bad >= 6: time.sleep(600); bad = 3                                  # persistent fault: back off and retry, never exit
            if n % 5 == 0 and not busy(): subprocess.run([HS, "gpu-clean"], capture_output=True, cwd=str(ROOT))
        while pend: harvest(); time.sleep(3)
    status(E, end, "finished")
if __name__ == "__main__":
    if sys.argv[1] == "--one": one(sys.argv[2])
    else: main(float(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else None)
