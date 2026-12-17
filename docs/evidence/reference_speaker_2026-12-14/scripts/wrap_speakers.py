"""Complete speakers with an X08 horn whose lower lip wraps round the woofer (owner 2026-12-16 23:47: combined horn + woofer solves first, at most 60 in this pass).
Every design: box + woofer + horn solved together, 28 points 300-4000 Hz (18 of them 600-1600), the SAME wrapped horn alone to 12.7 kHz (28 points), then crossover, delay, gain, slope and polarity solved at 833-1000 Hz.
Reuses speaker_loop.py (geometry, position, score, penalty); the one change is that the horn-alone response is the wrapped horn, not its symmetric parent. Value J as in speaker_loop.py but not comparable with it for that reason.
wrap_speakers.py run N | one SPEC | status"""
import sys, os, json, time, subprocess, random; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import speaker_loop as SL; import numpy as np
from concurrent.futures import ProcessPoolExecutor
W = SL.ROOT/"runs/wrap_speakers_2026-12-17"; LOG = W/"evals.ndjson"; CAP = 60
SLOPES = [("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.), ("LR4", "LR4", 1.), ("LR4", "LR4", -1.)]
_shape = SL.shape
def shape(s):
    """X08 + wrap, then the owner's two corrections, each 0 = unchanged:
    lead    mm the centre of the top and bottom reaches further forward than the sides and corners (sin^4 round the axis, grows along the wall)
    pin_tb  top and bottom centreline pulled in toward the driver axis, fraction of the local height, strongest mid-depth, gone at the driver and the lip
    pin_s   the same on the left and right walls near the throat (the pair the Keele, Altec and Krix patents squeeze)"""
    H, q = _shape(s); x = s["x"]; S5 = SL.smooth; H = H.copy(); n = len(H); ph = np.linspace(-np.pi/2, np.pi/2, n); sv, ch = np.sin(ph)**2, np.cos(ph)**2
    for i in range(n):
        z = H[i, :, 2].copy(); j = int(z.argmax()); u = np.where(np.arange(len(z)) <= j, z/z[j], 1.)
        H[i, :, :2] *= (1-x.get("pin_tb", 0.)*sv[i]**3*S5(u/.35)*(1-S5((u-.4)/.5))-x.get("pin_s", 0.)*ch[i]**3*S5(u/.12)*(1-S5((u-.15)/.45)))[:, None]
        H[i, :, 2] = z+x.get("lead", 0.)*sv[i]**2*S5(u)
    return H, q
SL.shape = shape; FIX = ("g_sf_ab", "g_r_lip_mm", "g_wrap_deg")
def rng(w): return dict({k: v for k, v in SL.KN.items() if k not in FIX}, t=(0., 1.), cut=(0., 1.), u0=(.15, .5), S=SL.BX[w]["S"], dp=(0., 25.), lead=(0., 30.), pin_tb=(0., .22), pin_s=(0., .3))
def seeds():
    b = dict(SL.X0, t=1., cut=0., u0=.25, S=220., dp=0.); o = []
    for w, S0, ch in (("10", 220., (dict(), dict(S=213.), dict(S=235.), dict(cut=.6), dict(t=.3), dict(t=.6), dict(t=.6, lead=20.), dict(t=.6, pin_tb=.15), dict(t=.6, pin_s=.2), dict(t=.6, g_L_mm=174.), dict(t=.6, u0=.4), dict(t=.6, g_a_v_deg=22.), dict(t=.6, dp=15.))), ("12", 250., (dict(), dict(t=.6), dict(t=.6, lead=20.), dict(S=242.)))): o += [dict(arm="X", woofer=w, x=dict(b, S=S0, **{k: v for k, v in c.items() if k != "S"}) | ({"S": c["S"]} if "S" in c else {}), how="base" if not c else "change: "+", ".join(f"{k} {v:g}" for k, v in c.items())) for c in ch]
    return o
def one(f):
    s = json.loads(Path(f).read_text()); g = Path(f).with_suffix(".done.json")
    s["standalone"] = "pending"; Path(f).write_text(json.dumps(s)); SL.one(f); e = json.loads(g.read_text()); g.unlink()      # installed solve; also writes runs/sloop_<id>/config.yaml for the wrapped horn
    d = SL.ROOT/"runs"/("sloop_"+s["id"]); h = next((d/"designs").iterdir()).name; r = subprocess.run([SL.HS, "run", "--config", str(d/"config.yaml"), "--mode", "screen"], capture_output=True, text=True, timeout=900, cwd=str(SL.ROOT)); (d/"run.log").write_text(r.stdout[-8000:]+r.stderr[-4000:], encoding="utf8")
    D = sorted((SL.ROOT/"runs").glob(f"2026*/designs/{h}/response.npz")); assert D, "horn alone left no response: "+(r.stdout+r.stderr).strip()[-200:]
    e["standalone"] = str(D[-1].parent); g.write_text(json.dumps(e))
def propose(E, n):
    w = "10" if random.random() < .7 else "12"; B = rng(w); P = sorted([e for e in E if e.get("J") and e["woofer"] == w], key=lambda e: e["J"])[:6]
    if len(P) < 3: w = "10"; B = rng(w); P = sorted([e for e in E if e.get("J") and e["woofer"] == w], key=lambda e: e["J"])[:6]
    a, b = random.choice(P[:3]), random.choice(P); x = {k: SL.X0[k] for k in FIX}
    for k, (lo, hi) in B.items(): x[k] = float(np.clip((a if random.random() < .65 else b)["x"].get(k, 0.)+(random.gauss(0, random.choice((.08, .2)))*(hi-lo) if random.random() < .4 else 0), lo, hi))
    return dict(arm="X", woofer=w, x=x, how=f"from {a['id']} and {b['id']}")
def read(): return [json.loads(l) for l in open(LOG)] if LOG.exists() else []
def save_settings(e):
    """the solved crossovers beside the case, so the GUI directivity panel uses them"""
    o = []
    for k, b in e["best"].items(): a, d, _ = b["slopes"].split("/"); o.append(dict(name=f"{b['fx']:.0f} Hz", ref_hz=float(k), crossing_hz=b["fx"], horn_hz=b["fh"], woofer_hz=b["fw"], horn_slope=a, woofer_slope=d, delay_ms=b["delay"], horn_gain_db=b["gain"], polarity=b["pol"], loss=b["L_mean"]))
    q = e["pattern"]; u = dict(series="X08 wrapped round the woofer", score=e["J"], h_deg=q["H_mean"], h_rms_deg=q["H_rms"], v_deg=q["V_mean"], v_rms_deg=q["V_rms"], horn_w_mm=e["w"], horn_h_mm=e["h"], horn_d_mm=e["depth"], horn_run=Path(e["standalone"]).parents[1].name)
    for t in (f"sloop_{e['id']}", f"sloop_{e['id']}_full8k"):
        if (SL.CASES/t).is_dir(): (SL.CASES/t/"crossovers.json").write_text(json.dumps(dict(schema="hornlab-solved-crossovers-v1", source="wrap_speakers.py "+e["id"], settings=o, summary=u), indent=1))
def status():
    E = read(); ok = sorted([e for e in E if e.get("J")], key=lambda e: e["J"]); T = [f"# Horn-plus-woofer speakers\n\n{time.strftime('%d %b %H:%M')}. Scored {len(ok)}, failed {sum('fail' in e for e in E)}, cap {CAP}. Lower is better.\n\n| id | woofer | J | loss 833 | 882 | 980 Hz | horn W x H x D | spacing / forward | H (rms) | V (rms) | change |\n|---|---|---|---|---|---|---|---|---|---|---|\n"]
    for e in ok: q = e["pattern"]; T.append(f"| {e['id']} | {e['woofer']} | **{e['J']:.2f}** | {e['L833']:.2f} | {e['L882']:.2f} | {e['L980']:.2f} | {e['w']:.0f} x {e['h']:.0f} x {e['depth']:.0f} | {e['x']['S']:.0f} / {e['projection']:.0f} | {q['H_mean']:.0f} ({q['H_rms']:.1f}) | {q['V_mean']:.0f} ({q['V_rms']:.1f}) | {e.get('how', '')} |\n")
    T += [f"\nFailed {e['id']}: {e['fail'][:180]}\n" for e in E if "fail" in e]; (W/"STATUS.md").write_text("".join(T), encoding="utf8"); return "".join(T)
def wide(E, k):
    """the best k as one model to 8 kHz (full_band.py), one per woofer first"""
    ok = sorted([e for e in E if e.get("J")], key=lambda e: e["J"]); T = ok[:k]
    for e in T:
        if (SL.CASES/f"sloop_{e['id']}_full8k").exists(): continue
        with open(W/"spec"/(e["id"]+".wide.log"), "w", encoding="utf8") as lg: r = subprocess.run([SL.PY, "-B", str(Path(__file__).with_name("full_band.py")), e["id"]], stdout=lg, stderr=subprocess.STDOUT, timeout=5400, cwd=str(SL.ROOT)).returncode
        save_settings(e)
        print("to 8 kHz", e["id"], "exit", r, flush=True)
def main(N):
    (W/"spec").mkdir(parents=True, exist_ok=True); random.seed(1217); E = read(); n = len(E); q = seeds()[n:]; pend = {}
    def harvest():
        for k in list(pend):
            e, fs = pend[k]
            if all(f.done() for f in fs):
                try: e.update(SL.total(e, [f.result() for f in fs])); save_settings(e)
                except Exception as x: e["fail"] = "score: "+repr(x)[:200]
                open(LOG, "a").write(json.dumps(e, default=float)+"\n"); del pend[k]; status()
    with ProcessPoolExecutor(7) as ex:
        while sum("fail" not in e for e in E) < min(N, CAP) and n < 2*CAP and not (W/"STOP").exists():
            harvest(); good = sum("fail" not in e for e in E)
            if good >= 17 and not q and not (W/"wide1").exists() and not pend: (W/"wide1").touch(); wide(E, 2)
            if len(pend) > 3 or (good >= 17 and not (W/"wide1").exists()) or (not q and len([e for e in E if e.get("J")]) < 4 and pend): time.sleep(5); continue
            s = q.pop(0) if q else propose(E, n); s["id"] = f"wrap{n:03d}"; n += 1; f = W/"spec"/(s["id"]+".json"); f.write_text(json.dumps(s)); g = f.with_suffix(".done.json"); L = f.with_suffix(".log"); t = time.time()
            try:
                with open(L, "w", encoding="utf8") as lg: subprocess.run([SL.PY, "-B", __file__, "one", str(f)], stdout=lg, stderr=subprocess.STDOUT, timeout=2400, cwd=str(SL.ROOT))
                assert g.exists(), (L.read_text(encoding="utf8", errors="replace").strip().splitlines() or ["no output"])[-1][:240]; e = json.loads(g.read_text()); E.append(e); print(s["id"], s["how"], "solved", round(time.time()-t), "s", flush=True)
                pend[s["id"]] = (e, [ex.submit(SL.score_job, (e["case"], e["standalone"], fx, sl)) for fx in (850, 900, 1000) for sl in SLOPES])
            except Exception as x: e = dict(s, fail=repr(x)[:260]); E.append(e); open(LOG, "a").write(json.dumps(e)+"\n"); print(s["id"], "failed", e["fail"], flush=True)
        while pend: harvest(); time.sleep(3)
    wide(E, 3); print(status())
if __name__ == "__main__":
    if sys.argv[1] == "one": one(sys.argv[2])
    elif sys.argv[1] == "status": print(status())
    else: main(int(sys.argv[2]))
