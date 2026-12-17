"""Pinched-throat 1-inch arms, 50 and 60 deg vertical (2026-12-16 02:51). Proper CMA for the horn, then a complete-speaker check of each new best. Replaces the random-mutation speaker_loop proposals (2026-12-16).
Per arm: one hornlab-search CMA run, extended in chunks with --resume and a larger cumulative --budget, so the mean, step size and covariance carry on (never restarted).
Stop rule (N = 11 knobs, lambda 11): at least 25 N = 275 valid horns; then stop when the best improved < 1 % over the last 110 (10 generations); hard cap 100 N = 1100.
Between chunks the GPU lock is free for about 20 s and anybody else's job goes first. After each chunk a new best horn is rebuilt at true size and solved installed (10- and 12-inch, full pull-up) and scored.
Controls in the work folder: PAUSE (after the current chunk), STOP, deadline.txt."""
import sys, os, json, time, subprocess, ctypes; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import handoff_cma, speaker_loop as SL; from speaker_loop import ROOT, PY, busy
W = ROOT/"runs/pinched_cma_2026-12-16"; CF = ROOT/"docs/evidence/reference_speaker_2026-12-14/configs/handoff"; ARMS = ("P50_pinched_cma", "P60_pinched_cma"); F = 12.7/18; CHUNK, NMIN, NMAX, WIN, TOL = 55, 275, 1100, 110, .01
SL.W = W; G = [k for k in "g_L_mm g_a_h_deg g_a_v_deg g_k g_k_v g_n g_s g_sf_amt g_sf_ab g_r_lip_mm g_wrap_deg".split()]
def rows(d):
    o = []
    for l in open(Path(d)/"search.ndjson", encoding="utf8") if (Path(d)/"search.ndjson").exists() else []:
        try: r = json.loads(l)
        except ValueError: continue
        if isinstance(r.get("objective"), (int, float)) and r["objective"] < 500 and not r.get("error"): o.append(r)
    return list({r["design_hash"]: r for r in o}.values())
def log(*a): print(time.strftime("%d %b %H:%M:%S"), *a, flush=True)
def wait(end):
    while time.time() < end and not (W/"STOP").exists():
        if not (W/"PAUSE").exists() and not busy(): return True
        time.sleep(15)
    return False
def save(S): (W/"state.json").write_text(json.dumps(S, indent=1))
def status(S, now):
    T = [f"# Pinched-throat horn CMA, woofer clearance and directivity scored\n\nUpdated {time.strftime('%d %b %H:%M')} ET. Now: {now}\n\nAll sizes and frequencies here are for the real 1-inch horn. Lower score is better. Lip gap = room between the lower lip and the 10-inch frame at 220 mm (negative = overlap).\n"]
    for a in ARMS:
        s = S.get(a) or {}
        if not s.get("run"): T.append(f"\n## {a}\n\nNot started.\n"); continue
        R = rows(s["run"]); B = sorted(R, key=lambda r: r["objective"])[:6]; T.append(f"\n## {a}: {len(R)} horns solved, {s.get('end', 'running')}\n\n| Horn | Score | H (RMS) | V (RMS) | Mismatch to woofer dB | Load Re z 830 / min 0.9-5.6k | Size W x H | Lip gap mm | Found at |\n|---|---|---|---|---|---|---|---|---|\n"); ix = {r["design_hash"]: i for i, r in enumerate(R)}
        for r in B: t, z = r["terms"], r["size_feasibility"]; T.append(f"| {r['design_hash']} | **{r['objective']:.2f}** | {t['w1_h_mean_deg']:.0f} ({t['w1_h_rms_deg']:.1f}) | {t['w1_v_mean_deg']:.0f} ({t['w1_v_rms_deg']:.1f}) | {t['handoff_rms_db']:.1f} | {t['rez_830']:.2f} / {t['fit_min_re_z']:.2f} | {z['width_mm']*F:.0f} x {z['height_mm']*F:.0f} | {89.5-z['height_mm']*F/2:.0f} | {ix[r['design_hash']]+1} |\n")
    T.append("\n## Complete speakers (true 1-inch size, BEM with box and woofer)\n\n| Horn | Woofer | Speaker J | L 833 | L 882 | L 980 | Forward mm | H / V true size |\n|---|---|---|---|---|---|---|---|\n")
    for e in sorted(S.get("installed", []), key=lambda e: e.get("J", 99)): T.append(f"| {e['hash']} | {e['woofer']} | **{e['J']:.2f}** | {e['L833']:.2f} | {e['L882']:.2f} | {e['L980']:.2f} | {e['projection']:.0f} | {e['pattern']['H_mean']:.0f} ({e['pattern']['H_rms']:.1f}) / {e['pattern']['V_mean']:.0f} ({e['pattern']['V_rms']:.1f}) |\n" if "J" in e else f"| {e['hash']} | {e.get('woofer','')} | failed: {e['fail'][:120]} |\n")
    (W/"STATUS.md").write_text("".join(T), encoding="utf8")
def chunk(S, a):
    s = S.setdefault(a, {}); n = len(rows(s["run"])) if s.get("run") else 0; b = min(NMAX, n+(CHUNK if n else 11)); b = max(b, s.get("budget", 0)); c = [PY, "-B", str(Path(__file__).with_name("handoff_cma.py")), "search", "--config", str(CF/(a+".yaml")), "--mode", "screen", "--budget", str(b), "--size-policy-exception", "Owner request 2026-12-16 02:43 ET: soft J penalty on mouth height toward the woofer instead of a hard gate (height free to 200 mm real size, weight 0.6, tolerance 0.3, refusal only past 1.8x)"]
    if s.get("run"): c += ["--resume", s["run"]]
    t0 = time.time(); old = {p.name for p in (ROOT/"runs").glob("20261*-screen-*")}; lg = W/f"{a}.log"
    with open(lg, "a", encoding="utf8") as f: f.write(f"\n=== {time.strftime('%H:%M:%S')} budget {b} (had {n})\n"); f.flush(); rc = subprocess.run(c, stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT)).returncode
    if not s.get("run"):
        for p in sorted((ROOT/"runs").glob("20261*-screen-*")):
            if p.name not in old and (p/"run.json").exists() and json.loads((p/"run.json").read_text(encoding="utf8")).get("config_name") == a: s["run"] = str(p)
    m = len(rows(s["run"])) if s.get("run") else 0; s["budget"] = b if rc == 0 else s.get("budget", 0); log(a, f"exit {rc}, {n} -> {m} horns in {(time.time()-t0)/60:.1f} min, cumulative budget {b}"); return rc, m-n
def done(S, a):
    R = [r["objective"] for r in rows(S[a]["run"])]; n = len(R)
    if n >= NMAX: return f"cap {NMAX} reached"
    if n >= max(NMIN, WIN+1) and min(R[:-WIN])-min(R) < TOL*min(R[:-WIN]): return f"converged (under 1 % better in the last {WIN} horns)"
def true_size(run, h, Q=None):
    """rebuild the enlarged horn at real 1-inch size, solve it alone to 12.7 kHz, store it as a speaker_loop parent; returns the arm name"""
    import numpy as np, yaml; from pull_up import quarter, half, OUT; arm = "P_"+h; f = OUT/f"parent_{arm}.npz"
    if f.exists(): return arm
    from hornlab_search.config import load_config; from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord; from tools.shape_check import DesignSpace
    if Q is None: Q, _ = quarter(Path(run).name, h); Q = np.asarray(Q)*F
    d = ROOT/"runs"/f"pcma_{h}_true"; d.mkdir(exist_ok=True); C = ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs"; (d/"brief.yaml").write_text((CF/"brief_true_16k.yaml" if any(q.startswith("T") for q in ARMS) else C/"brief_r12p7_a2.yaml").read_text(encoding="utf8"), encoding="utf8")
    sp = rb.spec_from_record(SurfaceRecord(inner=Q, arc_length_mm=np.zeros(Q.shape[:2]), route="cma", meta={"edit": h}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="quarter"); y = yaml.safe_load((C/"X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(name=f"pcma_{h}_true", brief_file="brief.yaml", description=f"{h} rebuilt at true 1-inch size", generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}); y["solve"]["screen_grid"]["freqs_hz"] = [250., 500., 642.79, 826.37, 900., 1065.04, 1200., 1370., 1550., 2000., 2269., 2573., 3311., 4260., 5500., 7000., 8000., 8979.7, 11313.71, 12699.21]          # owner 2026-12-16 14:40: 20-point screening grid; (d/"config.yaml").write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8")
    # the mesher sometimes leaves a triangle in the y = 0 plane at a sharp pinch (docs/evidence/hf16k_symplane_mesh_2026-12-01): pick the first density that meshes on the CPU, never switch the guard off
    for epw in (6., 6.4, 5.7, 6.8, 7.3):
        y["mesh"]["epw"] = epw; (d/"config.yaml").write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8"); t = subprocess.run([PY, str(ROOT/"tools/shape_check.py"), str(d/"config.yaml")], capture_output=True, text=True, cwd=str(ROOT))
        if t.returncode == 0: break
    e = subprocess.run([SL.HS, "run", "--config", str(d/"config.yaml"), "--mode", "screen"], capture_output=True, text=True, timeout=900, cwd=str(ROOT)); (d/"run.log").write_text(e.stdout[-6000:]+e.stderr[-4000:], encoding="utf8")
    if "GPU busy" in e.stdout+e.stderr: raise RuntimeError("GPU busy")
    hq = DesignSpace.from_config(load_config(d/"config.yaml")).seed.hash(); D = sorted((ROOT/"runs").glob(f"2026*/designs/{hq}/response.npz"))
    if not D: raise RuntimeError(f"true-size solve left no response (exit {e.returncode}): {(e.stderr or e.stdout).strip()[-200:]}")
    np.savez_compressed(f, inner=half(Q), run=D[-1].parents[2].name, hash=hq); return arm
def installed(S, a, end):
    """new best by 3 % or more: true-size solve, then box + 10-inch (220 mm) and 12-inch (250 mm), lower edge fitted round the woofer, scored"""
    r = min(rows(S[a]["run"]), key=lambda r: r["objective"]); h = r["design_hash"]; I = S.setdefault("installed", []); last = S[a].get("checked", 99.)
    if r["objective"] > last*.97: return
    ok = True
    for w, sp in (("10", 220.), ("12", 250.)):
        if any(e["hash"] == h and e.get("woofer") == w for e in I): continue
        if not wait(end): return
        status(S, f"complete-speaker check of {h}, {w}-inch"); f = W/"spec"/f"{h}_{w}.json"; lgf = f.with_suffix(".log")
        try:
            arm = true_size(S[a]["run"], h); f.write_text(json.dumps(dict(id=f"p{w}_{h}", arm=arm, woofer=w, x=dict(t=1., cut=0., u0=.25, S=sp, dp=0.))))
            with open(lgf, "w", encoding="utf8") as lg: subprocess.run([PY, "-B", SL.__file__, "--one", str(f)], stdout=lg, stderr=subprocess.STDOUT, timeout=1800, cwd=str(ROOT))
            g = f.with_suffix(".done.json"); tx = lgf.read_text(encoding="utf8", errors="replace")
            if not g.exists(): raise RuntimeError("GPU busy" if "GPU busy" in tx else (tx.strip().splitlines() or ["no output"])[-1])
            e = json.loads(g.read_text()); from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(12) as ex: e.update(SL.total(e, list(ex.map(SL.score_job, [(e["case"], e["standalone"], fx, sl) for fx in (850, 900, 1000) for sl in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))]))))
            I.append(dict(e, hash=h, horn_arm=a, horn_score=r["objective"])); log("installed", h, w, "horn", round(r["objective"], 2), "speaker J", round(e["J"], 2))
        except Exception as x:
            if "GPU busy" in repr(x): ok = False; log("GPU busy, speaker check postponed", h, w); continue
            I.append(dict(hash=h, horn_arm=a, woofer=w, fail=repr(x)[:250])); log("installed failed", h, w, repr(x)[:250])
        save(S)
    if ok: S[a]["checked"] = r["objective"]
def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); (W/"spec").mkdir(parents=True, exist_ok=True); S = json.loads((W/"state.json").read_text()) if (W/"state.json").exists() else {}; end = float((W/"deadline.txt").read_text()); bad = 0
    for a in ARMS:                                                               # pending speaker checks first
        if (S.get(a) or {}).get("run"): installed(S, a, end); save(S); status(S, "starting")
    while any(not (S.get(a) or {}).get("end") for a in ARMS):                     # the arms take turns, one chunk each
        for a in ARMS:
            if (S.get(a) or {}).get("end"): continue
            if not wait(end): status(S, "stopped or past the deadline"); return
            status(S, f"searching {a}"); rc, got = chunk(S, a); save(S)
            if rc or got <= 0:
                bad += 1; time.sleep(60)
                if bad >= 5: log("five chunks without progress; stopping instead of wasting the GPU"); status(S, f"STOPPED: no progress in 5 chunks, see {a}.log"); return
                continue
            bad = 0; installed(S, a, end); e = done(S, a)
            if e: S[a]["end"] = e; log(a, e)
            save(S); status(S, f"searched {a}"); time.sleep(20)
    status(S, "finished: both starts ended")
if __name__ == "__main__": main()
