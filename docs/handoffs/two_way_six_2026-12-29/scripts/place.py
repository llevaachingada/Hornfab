"""Any horn at any place over the 10- or 12-inch, solved as a complete speaker and then given its own best DSP (system_best.py).

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/place.py'
    .venv\\Scripts\\python.exe -B $S check B1_12p 12 250 280 310          # CPU: legal distances ahead of the box for these spacings
    .venv\\Scripts\\python.exe -B $S solve B1_12p:12:280:0 B1_12p:12:310:40  # GPU, one after the other. horn of which speaker : woofer : spacing : mm further ahead than the closest legal place
    .venv\\Scripts\\python.exe -B $S solve B1_12p:12:250:0:full        # the 51 frequencies from 40 Hz, dense round 450 Hz; the usual 28 are dense round 850 only
    .venv\\Scripts\\python.exe -B $S list

The horn is taken as it is, wall and all, so its solve alone is reused. Results: runs/two_way_six_2026-12-29/place.ndjson, read by system_best.py."""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import tune12 as T
ROOT = T.ROOT; WORK = ROOT / "runs/two_way_six_2026-12-29"; LOG = WORK / "place.ndjson"


def horn(src):
    """wall and the solve of the horn alone, of a named speaker"""
    import system_best as B, two_way_set as TW
    st = B.speakers()[src]["standalone"]
    if src.startswith("tune_"): return T.wall(src[5:]), st
    if src in TW.CASES: P = np.asarray(TW.shape(TW.CASES[src])[0], float); P[0, :, 0] = P[-1, :, 0] = 0.; return P, st
    j = json.loads((Path(st) / "design.json").read_text(encoding="utf8")); P = np.asarray(j["params"]["grid"]["rows"]["points"], float); return P, st


def legal(P, S, w):
    import speaker_loop as SL
    return SL.position(P, dict(woofer=w, x=dict(S=float(S), dp=0.)))[0]


def name(q): s, w, S, d, *g = q.split(":"); return f"{s}@{w}/{float(S):.0f}/{float(d):+.0f}" + ("/" + g[0] if g else "")


def one(q):
    import speaker_loop as SL
    s, w, S, d, *g = q.split(":"); P, st = horn(s); p = legal(P, S, w) + float(d); gap, c = T.clearance(P, float(S), p, w); assert gap >= 11.5 and c >= 31.5, f"not legal: {gap:.1f} mm to the box, {c:.1f} in front of the cone"; SL.shape = lambda a: (P.copy(), None); i = "pl_" + "".join(k if k.isalnum() else "_" for k in name(q)); a = dict(id=i, arm="tune", woofer=w, standalone=st, x=dict(S=float(S), dp=float(d), t=0., cut=0., u0=.3)); f = WORK / "place" / f"{i}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(a)); from hornlab_search.system import installed_session as SS; real = SS.run_installed_session; SS.run_installed_session = (lambda sel, **k: real(sel, **(k | dict(grid=g[0])))) if g else real; SL.one(str(f)); e = json.loads(f.with_suffix(".done.json").read_text())
    with open(LOG, "a", newline="\n") as o: o.write(json.dumps(dict(e, name=name(q), clear=[gap, c]), default=float) + "\n")


def solve(l):
    import speaker_loop as SL
    done = {json.loads(x)["name"] for x in open(LOG)} if LOG.exists() else set()
    for q in l:
        if name(q) in done: print(name(q), "already solved", flush=True); continue
        if SL.busy(): raise SystemExit("GPU busy: stop and wait")
        t = time.time(); f = WORK / "place" / ("log_" + "".join(k if k.isalnum() else "_" for k in name(q)) + ".txt"); f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "w", encoding="utf8") as g: rc = subprocess.run([sys.executable, "-B", __file__, "--one", q], stdout=g, stderr=subprocess.STDOUT, cwd=str(ROOT), timeout=2400).returncode
        print(name(q), f"solved in {time.time() - t:.0f} s" if not rc else "FAILED: " + f.read_text(encoding="utf8", errors="replace").strip()[-300:], flush=True)


if __name__ == "__main__":
    a = sys.argv[1:] or ["list"]
    if a[0] == "--one": one(a[1])
    elif a[0] == "check":
        P, _ = horn(a[1]); print(a[1], "outer width, height, depth", [round(float(v)) for v in (2 * P[..., 0].max() + 6, np.ptp(P[..., 1]) + 6, np.ptp(P[..., 2]) + 3)])
        for S in a[3:]:
            try: p = legal(P, S, a[2]); print(f"  {a[2]}-inch at {S} mm: closest place {p:.0f} mm ahead of the box, clear {[round(v, 1) for v in T.clearance(P, float(S), p, a[2])]}")
            except RuntimeError as x: print(f"  {a[2]}-inch at {S} mm:", x)
    elif a[0] == "solve": solve(a[1:])
    else: [print(json.loads(l)["name"], json.loads(l)["projection"]) for l in open(LOG)]
