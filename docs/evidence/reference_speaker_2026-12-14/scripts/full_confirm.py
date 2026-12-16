"""Full-model BEM (no left-right symmetry) of the two best 10-inch speakers so far, after the 25-variant run. Compared with their half-model losses."""
import sys, json, time, subprocess; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N, speaker_loop as SL; from concurrent.futures import ProcessPoolExecutor
def main():
    W = N.ROOT/"runs/variants25_2026-12-16"; N.W = W; end = float((W/"deadline.txt").read_text()); L = W/"loop.log"; O = W/"full_confirm.ndjson"
    import psutil; live = lambda: any("python" in (q.info["name"] or "").lower() and any(Path(str(a)).name == "variants_night.py" for a in q.info["cmdline"] or []) for q in psutil.process_iter(["name", "cmdline"]))          # a restart also writes "variants finished", so look at the process
    while time.time() < end and live(): time.sleep(30)
    for h, sp in (("112940720ff8", 205.), ("88a8041e88b8", 220.)):
        i = f"full_{h}_{sp:.0f}"; f = W/"spec"/(i+".json"); g = f.with_suffix(".done.json"); lg = f.with_suffix(".log"); f.write_text(json.dumps(dict(id=i, arm="P_"+h, woofer="10", model="full", x=dict(t=1., cut=0., u0=.25, S=sp, dp=0.))))
        for _ in range(8):
            if not N.wait(end): return
            with open(lg, "w", encoding="utf8") as q: subprocess.run([N.PY, "-B", SL.__file__, "--one", str(f)], stdout=q, stderr=subprocess.STDOUT, timeout=3600, cwd=str(N.ROOT))
            t = lg.read_text(encoding="utf8", errors="replace")
            if g.exists() or "GPU busy" not in t: break
            time.sleep(30)
        e = json.loads(g.read_text()) if g.exists() else dict(id=i, fail=(t.strip().splitlines() or ["no output"])[-1][:250])
        if "fail" not in e:
            with ProcessPoolExecutor(8) as ex: e["xo"] = list(ex.map(SL.score_job, [(e["case"], e["standalone"], fx, s) for fx in (850, 900, 1000, 1100, 1200) for s in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))]))
        open(O, "a").write(json.dumps(e, default=float)+"\n"); N.log("full model", i, e.get("fail", "ok"))
    N.log("full confirm finished")
if __name__ == "__main__": main()
