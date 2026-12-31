"""Crossover search that looks where the up-and-down null is: dips limited inside +-40 degrees (December: +-20) and 48 dB per octave allowed on both sides. CPU only.
Owner, 2026-12-29 17:03 ET, after docs/evidence/vertical_null_2026-12-29/README.md.

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/crossover40.py'
    .venv\\Scripts\\python.exe -B $S search tune_w2_1 tune_w1_3h tune_w3_2     # adds to data/crossover40.ndjson
    .venv\\Scripts\\python.exe -B $S table                                     # data/crossover40.md, the old pick of each speaker read the same way
    .venv\\Scripts\\python.exe -B $S maps                                      # figures/crossover40_maps.png, up-and-down maps, data/crossover40_chosen.json
    .venv\\Scripts\\python.exe -B $S seeds                                     # the chosen settings again from two other random starts

Loss, tolerance points, filters and optimiser are December's (final220.solve_g, best220.Best). Changed: the window of the dip rule, the slope list, the crossover list,
and two on-axis guards, 10 per dB: horn and woofer lose at most 3 dB to each other on axis, and at most 3 dB of ripple is left after the shared EQ. Without them the wider window
is met by moving the null onto the axis, because dips are read relative to the axis.
  rule worst = the deepest point inside +-40 costs 2 per dB beyond 6 (December's rule, wider window).     rule area = the share of the +-40 map deeper than 6 dB costs 0.2 per percent,
               because steep filters make the null narrow, not shallow, and the first rule cannot see that.
  rule both  = area, plus December's own limit kept for the listening window: 2 per dB beyond 6 inside +-20. Rule area alone lets 14 dB into that window.
  raw  = one shared EQ on the sum, as in December.     own = the horn channel is made flat first (speaker.flatten), then the same search.
Read for every setting:
  dip 20 / 40 / 60  worst level re on axis at the same frequency, fx/2 to 2 fx, over the 25 tolerance points (0.05 ms, 0.5 dB)
  cancel 40 / 60, share  the measure of vertical_null.py: sum minus the level without interference, 500 to 1600 Hz, and the share of the +-60 map that loses more than 6 dB
  ripple  on axis, highest minus lowest, fx/1.41 to 1.41 fx: before any EQ (December's gate, limit 3) and after the shared EQ; worst over the tolerance points"""
import json, sys, time, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore"); ROOT = Path(__file__).resolve().parents[4]; H = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"), str(ROOT / "docs/handoffs/gpu_runs_2026-12-29"), str(ROOT / "docs/evidence/vertical_null_2026-12-29")]
OUT = H / "data/crossover40.ndjson"; WINDOW = 40.; FX = (700, 750, 850, 900); SLOPES = [(a, b, p) for a, b in (("LR2", "LR8"), ("LR4", "LR8"), ("LR8", "LR8"), ("LR4", "LR4")) for p in (1., -1.)]


def speakers():
    import match as M
    return {e["name"]: e | dict(case=str(M.here(e["case"])), standalone=str(M.here(e["standalone"]))) for e in map(json.loads, open(ROOT / "runs/two_way_six_2026-12-29/results.ndjson"))}


def engine(case, stand, own):
    """December's engine with the dip rule widened to WINDOW"""
    from speaker_loop_score import load; import speaker
    c = load(case, stand)
    if getattr(c, "wide", None) != own:
        if getattr(c, "wide", None) is not None: import speaker_loop_score as Q; Q.C.clear(); c = load(case, stand)
        v = [k for k, a in enumerate(c.deg) if .1 < abs(a) <= 60.01]; c.va = c.deg[v]; c.vi = c.allv[v]; c.Hv, c.Wv = c.H[:, c.vi], c.W[:, c.vi]; c.zone = (c.va >= -10.01) & (c.va <= 20.01); c.sym = abs(c.va) <= WINDOW + .01; raw = c.H[:, c.on].copy()
        if own: speaker.flatten(c)
        c.gain_own = c.H[:, c.on] / raw; c.wide = own
    return c


def ripple(c, p, fx):
    """on-axis peak to peak within half an octave each side of the crossover, before and after the shared EQ, worst over tolerance"""
    from final220 import DD, DG
    z = np.zeros(1); e = c.eq(c.curves(p, z, z)["lw"]); a = c.curves(p, DD, DG)["on"]; k = (c.F >= fx / 2 ** .5) & (c.F <= fx * 2 ** .5); w = (c.F >= 300) & (c.F <= 8000); b = a + e; return dict(ripple_raw=float(np.ptp(a[:, k], axis=1).max()), ripple_eq=float(np.ptp(b[:, k], axis=1).max()), ripple_eq_nom=float(np.ptp((c.curves(p, z, z)["on"] + e)[0, k])), band_eq=float(np.abs(b[:, w] - b[:, w].mean(1, keepdims=True)).max()), ripple_top=float(np.ptp((c.curves(p, z, z)["on"] + e)[0, w])))


def read(c, p):
    """all numbers of one setting"""
    import final220 as F, vertical_null as VN
    d = F.row(c, p); fx = d["fx"]; z, _ = c.dips(p, fx); o = {k: d[k] for k in ("L_mean", "L_worst", "fx", "fh", "fw", "sh", "sw", "delay", "gain", "pol", "fref", "loss_w", "travel_mm")}
    o["area40"] = float((z[..., c.sym] < -6).mean())
    for a in (20, 40, 60): o[f"dip{a}"] = float(z[..., abs(c.va) <= a + .01].min())
    h, w = c.filt(p, c.f); k = (c.f >= fx / 2) & (c.f <= 2 * fx); A, B = (c.H[:, c.on] * h)[k], (c.W[:, c.on] * w)[k] * np.exp(-2j * np.pi * 1e-3 * F.DD[:, None] * c.f[k]); o["lost_axis"] = float(-20 * np.log10((abs(A + B) / (abs(A) + abs(B))).min() + 1e-9))
    q = plane(c); o["cancel40"], o["cancel60"], o["share"] = VN.read(q, VN.with_filters(q, p))[1:]; return o | ripple(c, p, fx)


def plane(c):
    """vertical cut of horn and woofer on the fine grid of vertical_null.py, the travel time to the microphone taken out before interpolating"""
    import vertical_null as VN
    f, a = c.f, c.deg; o = int(np.argmin(abs(a))); k = 2 * np.pi * f / VN.C0; X = {n: P[:, c.allv] for n, P in (("H", c.H), ("W", c.W))}; R = float(c.R); sg = min((1, -1), key=lambda s: abs(np.diff(np.unwrap(np.angle(X["W"][:, o] * np.exp(-1j * s * k * R))))).sum())
    def fine(x): y = x * np.exp(-1j * sg * k * R)[:, None]; m, ph = np.log(abs(y)), np.unwrap(np.angle(y), axis=0); return np.exp(np.array([np.interp(np.log(VN.F), np.log(f), q) for q in m.T]).T + 1j * np.array([np.interp(VN.F, f, q) for q in ph.T]).T)
    return dict(name="", a=a, o=o, H=fine(X["H"]), W=fine(X["W"]), sg=sg)


def solve(c, fx, sl, rule="worst", seed=3, gmax=10.):
    """final220.solve_g with the guards and the area rule added; everything else is the same line by line"""
    import final220 as F
    from scipy.optimize import differential_evolution, minimize
    tau = F.tau_phys(c, fx); T = 1000 / fx; bnd = [(tau - .6 * T, tau + .6 * T), (-gmax, gmax), (.65 * fx, 1.9 * fx), (.65 * fx, 1.9 * fx)]; mk = lambda x: dict(fh=x[2], fw=x[3], sh=sl[0], sw=sl[1], pol=sl[2], fref=fx, delay=x[0], gain=x[1]); dd, dg = F.DD[F.N9], F.DG[F.N9]; y = np.log2(c.f); near = (c.f >= fx / 2) & (c.f <= 2 * fx)
    def cost(x):
        p = mk(x); h, w = c.filt(p, c.f); a, b = c.H[:, c.on] * h, c.W[:, c.on] * w; r = 20 * np.log10(abs(a) / abs(b)); k = np.flatnonzero((r[:-1] * r[1:] <= 0) & (c.f[:-1] > 300) & (c.f[:-1] < 3000))
        if not len(k): return 60.
        z = y[k] - r[k] * (y[k + 1] - y[k]) / (r[k + 1] - r[k]); e = max(abs(z - np.log2(fx)).min(), abs(z - np.log2(fx)).max() * .3); B = b[near] * np.exp(-2j * np.pi * 1e-3 * dd[:, None] * c.f[near]); lost = -20 * np.log10((abs(a[near] + B) / (abs(a[near]) + abs(B))).min() + 1e-9)
        C, e_ = c.curves(p, dd, dg), c.eq(c.curves(p, np.zeros(1), np.zeros(1))["lw"]); rip = np.ptp((C["on"] + e_)[:, (c.F >= fx / 2 ** .5) & (c.F <= fx * 2 ** .5)], axis=1).max(); q = c.dips(p, fx, dd, dg)[0][..., c.sym]
        return float(c.loss(C, e_).mean()) + 60 * max(0, e - .0286) + (2 * max(0, -float(q.min()) - 6) if rule == "worst" else 20 * float(np.clip((-6 - q) / 3, 0, 1).mean())) + (2 * max(0, -float(q[..., abs(c.va[c.sym]) <= 20.01].min()) - 6) if rule == "both" else 0) + 10 * max(0, lost - 3) + 10 * max(0, rip - 3)
    r = differential_evolution(cost, bnd, seed=seed, popsize=10, maxiter=90, tol=1e-6, init="sobol", polish=False); q = minimize(cost, r.x, method="Nelder-Mead", bounds=bnd, options=dict(maxiter=900, xatol=1e-5, fatol=1e-6)); return mk(q.x if q.fun < r.fun else r.x)


def job(a):
    name, case, stand, own, fx, sl, rule, seed = a; b = dict(name=name, own=own, rule=rule, target=fx, slopes="/".join(map(str, sl)), seed=seed)
    try:
        c = engine(case, stand, own); r = read(c, solve(c, float(fx), sl, rule, seed)); g = 10 * max(0, r["lost_axis"] - 3) + 10 * max(0, r["ripple_eq"] - 3); r["cost"] = r["L_mean"] + g + (2 * max(0, -r["dip40"] - 6) if rule == "worst" else 20 * r["area40"]) + (2 * max(0, -r["dip20"] - 6) if rule == "both" else 0); return b | r
    except Exception as e: return b | dict(error=repr(e)[:300])


def search(names, fx=FX, slopes=SLOPES, seeds=(3,), rules=("worst", "both")):
    S = speakers(); J = [(n, S[n]["case"], S[n]["standalone"], own, f, sl, rule, s) for n in names for own in (False, True) for f in fx for sl in slopes for rule in rules for s in seeds]; t = time.time(); n = 0
    with ProcessPoolExecutor(16) as ex, open(OUT, "a", newline="\n") as o:
        for r in ex.map(job, J, chunksize=4): o.write(json.dumps(r, default=float) + "\n"); o.flush(); n += "error" in r
    print(f"{len(J)} searches in {time.time() - t:.0f} s, {n} errors", flush=True)


def seeds():
    """the settings shown in the maps, searched again from two other random starts"""
    S = speakers(); C = json.loads((H / "data/crossover40_chosen.json").read_text()); J, K = [], []
    for n, v in C.items():
        for p in v:
            if p["column"]: J += [(n, S[n]["case"], S[n]["standalone"], True, int(p["fref"]), (p["sh"], p["sw"], p["pol"]), "both", sd) for sd in (11, 23)]; K += [p, p]
    with ProcessPoolExecutor(16) as ex: out = list(ex.map(job, J))
    for j, p, r in zip(J, K, out): print(f"{j[0]:15s} {p['fx']:.0f} Hz seed {j[-1]}: loss {r['L_mean']:.2f} ({p['L_mean']:.2f}), hole {r['share']:.1f} % ({p['share']:.1f}), dip in 20 / 40 {r['dip20']:.0f} / {r['dip40']:.0f} ({p['dip20']:.0f} / {p['dip40']:.0f}), interference in 40 {r['cancel40']:.0f} ({p['cancel40']:.0f}), ripple {r['ripple_eq']:.1f} ({p['ripple_eq']:.1f})")
    (H / "data/crossover40_seeds.json").write_text("[\n" + ",\n".join(json.dumps(r, default=float) for r in out) + "\n]\n", encoding="utf8", newline="\n")


def ok(r): return "error" not in r and abs(r["fx"] / r["target"] - 1) <= .025 and r["lost_axis"] <= 3.3 and r["ripple_eq"] <= 3.3


def picks(rows, name, own, rule):
    """best setting per crossover: the search's own cost"""
    o = {}
    for r in rows:
        if r["name"] == name and r["own"] == own and r["rule"] == rule and ok(r) and (r["target"] not in o or r["cost"] < o[r["target"]]["cost"]): o[r["target"]] = r
    return [o[k] for k in sorted(o)]


def before(e, own):
    """the setting shown so far (December's rules, +-20), read with the new measures"""
    import two_way_set as T
    s = [x for x in T.best_settings(e["xo_eq" if own else "xo"]) if x["ref"] < 1010]
    if not s: return None
    b = min(s, key=lambda x: x["L"]); c = engine(e["case"], e["standalone"], own); return dict(read(c, dict(fh=b["fh"], fw=b["fw"], sh=b["sh"], sw=b["sw"], pol=b["pol"], fref=b["ref"], delay=b["d"], gain=b["g"])), name=e["name"], own=own, rule="old pick", target="old pick")


def table(names=None):
    R = [json.loads(l) for l in open(OUT)]; S = speakers(); names = names or list(dict.fromkeys(r["name"] for r in R)); T = ["| Speaker | Horn EQ | Rule | Crossover, Hz | Slopes horn / woofer | Loss L | Dip in 20 / 40 / 60 deg, dB | Interference in 40 / 60, dB | Map losing 6 dB | On-axis ripple, before / after EQ, dB |", "|---|---|---|---:|---|---:|---:|---:|---:|---:|"]
    for n in names:
        for own in (False, True):
            for r in [before(S[n], own)] + picks(R, n, own, "worst") + picks(R, n, own, "area") + picks(R, n, own, "both"):
                if r: T.append(f"| {n} | {'own' if own else 'shared'} | {r['rule']} | {r['fx']:.0f} | {6 * int(r['sh'][2:])} / {6 * int(r['sw'][2:])} | {r['L_mean']:.2f} | {r['dip20']:.0f} / {r['dip40']:.0f} / {r['dip60']:.0f} | {r['cancel40']:.0f} / {r['cancel60']:.0f} | {r['share']:.1f} % | {r['ripple_raw']:.1f} / {r['ripple_eq']:.1f} |")
    t = "\n".join(T); (H / "data/crossover40.md").write_text(t + "\n", encoding="utf8", newline="\n"); print(t)


if __name__ == "__main__":
    a = sys.argv[1:] or ["table"]
    if a[0] == "search": search(a[1:])
    elif a[0] == "both": search(a[1:], rules=("both",))
    elif a[0] == "seeds": seeds()
    elif a[0] == "table": table(a[1:])
    elif a[0] == "maps": from crossover40_maps import maps; maps(a[1:])
