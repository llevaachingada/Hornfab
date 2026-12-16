"""Ten-knob CMA from the proven wide horn (NOT STARTED until the owner says go). Two arms, 55 horns at a time in turn, same run continued with --resume.
 C50_lean        natural front edge (front 0-0.4), 10 knobs; side angle free down to 26, because a pinch that fades before the side edges widens H to about 90 (N11, N15-N17)
 C50_lean_front  owner's front edge held (front = 1: top and bottom 14 mm ahead of the sides), 9 knobs, side angle free down to 24 deg to undo the widening seen in N06-N10
Stop rule: at least 25 solves per knob, then under 1 % better in the last 10 generations; cap 60 per knob. The older v25 set is held (PAUSE) while this runs and released at the end.
Usage: lean_cma.py check (CPU) | lean_cma.py run. Controls in runs/lean_cma_2026-12-16: STOP, PAUSE, deadline.txt (created at start, 16 h)."""
import sys, time, json, yaml; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import lean_variants as NV, proven_family as PF
ARMS = {"C50_lean": (dict(throat=15.), {}, dict(front=(0., .4), a_h=(26., 44.))), "C50_lean_front": (dict(throat=15., front=1., a_h=30.), dict(front=1.), dict(a_h=(24., 42.)))}
def configs():
    NV.V["_seed"] = ("Ten-knob search from the proven wide horn", 50, {}, None)
    for i, (n, (seed, lock, box)) in enumerate(ARMS.items()):
        f = NV.config("_seed", n, seed, budget=1, seed=123100+i); y = yaml.safe_load(f.read_text(encoding="utf8"))
        for q, (lo, hi) in box.items(): y["bounds"]["g_r_"+q] = dict(lo=lo, hi=hi, search=True)
        for q, x in lock.items(): y["bounds"]["g_r_"+q] = dict(lo=x, hi=x, search=False)
        f.write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8")
def run():
    import wall_night as Q; W = Q.N.ROOT/"runs/lean_cma_2026-12-16"; W.mkdir(exist_ok=True); (W/"deadline.txt").exists() or (W/"deadline.txt").write_text(str(time.time()+16*3600)); Q.W = Q.N.W = Q.SL.W = W; end = float((W/"deadline.txt").read_text()); S = json.loads((W/"state.json").read_text()) if (W/"state.json").exists() else {}; S.setdefault("runs", {}); S.setdefault("speakers", [])
    for n in ARMS: Q.V.V[n] = ("", 50, {}, None)
    if not S["runs"]: configs()                              # never rewrite a config whose run has started
    hold = Q.N.ROOT/"runs/variants25_2026-12-16/PAUSE"; hold.write_text("held by lean_cma.py; removed automatically\n"); live = list(ARMS)
    try:
        while live and time.time() < end and not (W/"STOP").exists():
            for n in list(live):
                k = sum(b["search"] for b in yaml.safe_load((NV.CF/f"{n}.yaml").read_text(encoding="utf8"))["bounds"].values()); m = len(Q.N.rows(S["runs"][n]["run"])) if S["runs"].get(n, {}).get("run") else 0; Q.status(S, f"{n}, {m} horns, {k} knobs")
                if not Q.search(S, n, m+55, end): live.remove(n); continue
                r = [x["objective"] for x in Q.N.rows(S["runs"][n]["run"])]
                if len(r) >= 60*k or (len(r) >= 25*k and min(r[:-110])-min(r) < .01*min(r[:-110])): Q.N.log(n, "finished", len(r), "horns, best", round(min(r), 2)); live.remove(n)
    finally: hold.unlink(missing_ok=True); Q.status(S, "finished or stopped")
if __name__ == "__main__":
    if sys.argv[1:] == ["run"]: run()
    else: configs(); print("configs written:", *ARMS)
