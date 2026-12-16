"""Locked-body waist arms to 16 kHz: 19 horns per arm (2 knobs), then the best two arms are extended to 50 (25 per knob) and checked as complete speakers. Starts after the pinched CMA runner ends."""
import sys, time, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N
def main():
    P = N.W/"STATUS.md"; N.W = W = N.ROOT/"runs/waist16k_2026-12-16"; N.SL.W = W; N.ARMS = tuple(f"T{v}_waist_{p}" for p in ("early", "mid", "late") for v in ("50", "60")); end = float((W/"deadline.txt").read_text()); S = json.loads((W/"state.json").read_text()) if (W/"state.json").exists() else {}
    while time.time() < end and not (W/"STOP").exists():
        t = P.read_text(encoding="utf8")
        if "finished: both" in t or "STOPPED" in t or P.with_name("PAUSE").exists(): break            # PAUSE: the 60 deg search yields after its current chunk (N.wait honours the GPU lock)
        time.sleep(15)
    def grow(a, n, step):
        bad = 0; N.CHUNK = step
        while bad < 3 and len(N.rows(S[a]["run"]) if (S.get(a) or {}).get("run") else []) < n:
            if not N.wait(end): return
            N.status(S, "searching "+a); rc, got = N.chunk(S, a); N.save(S); bad = bad+1 if rc or got <= 0 else 0
            if rc: time.sleep(30)
    for a in N.ARMS: grow(a, 19, 8)
    best = sorted([a for a in N.ARMS if (S.get(a) or {}).get("run") and N.rows(S[a]["run"])], key=lambda a: min(r["objective"] for r in N.rows(S[a]["run"])))[:2]; N.log("best arms", best)
    for a in best: grow(a, 50, 16); N.installed(S, a, end); N.save(S)
    N.status(S, "finished")
if __name__ == "__main__":
    try: main()
    finally: N.log("waist finished"); (N.ROOT/"runs/pinched_cma_2026-12-16/PAUSE").unlink(missing_ok=True)
