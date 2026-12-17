"""Complete-speaker position solves for the pinched finalists; starts when the CMA runner has finished. Results: runs/pinched_cma_2026-12-16/positions.ndjson (crossings 850-1200 Hz)."""
import sys, json, time, subprocess, ctypes; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N, speaker_loop as SL; from concurrent.futures import ProcessPoolExecutor
def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); W = N.W; O = W/"positions.ndjson"; end = float((W/"deadline.txt").read_text())
    while time.time() < end and ("finished: both" not in (W/"STATUS.md").read_text(encoding="utf8") or "waist finished" not in (N.ROOT/"runs/waist16k_2026-12-16/loop.log").read_text(encoding="utf8", errors="replace")):
        if (W/"STOP").exists(): return
        time.sleep(15)
    S = json.loads((W/"state.json").read_text()); H = []
    for a in N.ARMS: H.append((S[a]["run"], min(N.rows(S[a]["run"]), key=lambda r: r["objective"])["design_hash"]))
    H.append((S["P60_pinched_cma"]["run"], "112940720ff8"))
    q = N.ROOT/"runs/waist16k_2026-12-16/state.json"; H += [(T[e["horn_arm"]]["run"], e["hash"]) for T in ([json.loads(q.read_text())] if q.exists() else []) for e in T.get("installed", []) if "J" in e][:1]        # the waist winner, if it was checked
    H = list(dict.fromkeys(H)); P = [("10", 220., 0.), ("12", 250., 0.), ("10", 205., 0.), ("10", 235., 0.), ("10", 220., 20.), ("12", 240., 0.)]
    Q = [(r, h, w, s, d) for w, s, d in P for r, h in H if not (h == "112940720ff8" and (w, s, d) in P[:2])]
    N.log("positions queued", len(Q))
    for r, h, w, sp, d in Q:
        i = f"q{w}_{h}_{sp:.0f}_{d:.0f}"; f = W/"spec"/(i+".json"); lg = f.with_suffix(".log"); g = f.with_suffix(".done.json"); e = None
        for k in range(8):
            if not N.wait(end): return
            try:
                arm = N.true_size(r, h); f.write_text(json.dumps(dict(id=i, arm=arm, woofer=w, x=dict(t=1., cut=0., u0=.25, S=sp, dp=d))))
                with open(lg, "w", encoding="utf8") as L: subprocess.run([N.PY, "-B", SL.__file__, "--one", str(f)], stdout=L, stderr=subprocess.STDOUT, timeout=1800, cwd=str(N.ROOT))
                if g.exists(): e = json.loads(g.read_text()); break
                t = lg.read_text(encoding="utf8", errors="replace")
                if "GPU busy" not in t: e = dict(id=i, fail=(t.strip().splitlines() or ["no output"])[-1][:250]); break
            except Exception as x:
                if "GPU busy" not in repr(x): e = dict(id=i, fail=repr(x)[:250]); break
            time.sleep(30)
        e = e or dict(id=i, fail="GPU busy 8 times")
        if "fail" not in e:
            with ProcessPoolExecutor(12) as ex: e["xo"] = list(ex.map(SL.score_job, [(e["case"], e["standalone"], fx, s) for fx in (850, 900, 1000, 1100, 1200) for s in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))]))
        open(O, "a").write(json.dumps(dict(e, hash=h), default=float)+"\n"); N.log("position", i, e.get("fail", "ok"))
    N.log("positions finished")
if __name__ == "__main__": main()
