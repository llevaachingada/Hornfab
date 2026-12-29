"""The best a solved speaker can do when everything in the DSP is free. CPU only.
Owner, 2026-12-29 17:42 ET: crossover, slopes and EQ are easily changed, horn geometry and woofer physics are the hard facts. Optimize all of it together.

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/system_best.py'
    .venv\\Scripts\\python.exe -B $S run [NAME ...]        # every solved speaker, or the named ones; adds to data/system_best.ndjson
    .venv\\Scripts\\python.exe -B $S sweep NAME ...        # best score at each crossover frequency from 350 to 1200 Hz, adds to data/system_sweep.ndjson
    .venv\\Scripts\\python.exe -B $S verify [hz=best,450,700] NAME ...      # the DSP found on 28 frequencies, tested on the dense solve NAME/full (place.py)
    .venv\\Scripts\\python.exe -B $S table                 # data/system_best.md, best first; the ranking again with every weight halved and doubled

Free: both corner frequencies (300 to 2200 Hz), both slopes (12, 24, 36, 48 dB per octave), delay, gain, polarity. Each channel is first made flat on axis (minimum phase, as a DSP does it), then one shared EQ as in December.
There is no target frequency. Hard facts stay hard: the solved fields of horn and woofer, and the travel of the driver's diaphragm.

System score, lower is better. Report measure of this handoff, never to be ranked against J, F, L or the match score:
  L        December's loss (final220): on-axis and in-room response, sound power slope, floor and ceiling reflections, mean over 9 tolerance points
  lost     dB lost to interference between horn and woofer, up and down, mean over 300 to 2000 Hz and +-60 degrees (0 = nothing cancels)          x 1
           (the band starts where the solves start, so that a low crossover cannot hide below it)
  rough    how far the off-axis curves stray from their own one-octave trend, dB rms, 300 to 3500 Hz, +-60 degrees, side to side and up and down   x 0.5 each
  beam     horn alone from 1.5 (H) and 2 kHz (V) to 12.7 kHz: 0.05 per degree outside 75-85 and 45-55, 0.1 per degree of wobble. Fixed per horn
  limits   dip beyond 6 dB inside +-20 degrees 1 per dB; on-axis loss beyond 3 dB 5 per dB; diaphragm travel beyond 0.15 mm at 100 dB in 1 m, 20 per 0.1 mm
The weights are choices. The table says how the order changes when they change."""
import json, sys, time, types, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore"); ROOT = Path(__file__).resolve().parents[4]; H = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"), str(ROOT / "docs/handoffs/gpu_runs_2026-12-29"), str(ROOT / "docs/evidence/vertical_null_2026-12-29")]
OUT, SWEEP = H / "data/system_best.ndjson", H / "data/system_sweep.ndjson"; ORDERS = (2, 4, 6, 8); W = dict(L=1., lost=1., rough=.5, beam=1.); XMAX = .15


def speakers():
    """every complete speaker with its horn alone: this handoff, the December ones, the GPU batch"""
    import match as M, two_way_set as T
    S = {}
    for lab, n in T.OLD.items(): c, st, _ = T.old_case(n); S[lab] = dict(case=str(c), standalone=str(st or ROOT / "runs" / T.ALONE[n]), woofer="12" if "_12" in lab else "10")
    for f in sorted((ROOT / "docs/handoffs/gpu_runs_2026-12-29/results").glob("spk_*.json")): e = json.loads(f.read_text(encoding="utf8")); S[f.stem] = dict(case=str(M.here(e["case"])), standalone=str(M.here(e["standalone"])), woofer="10")
    for l in open(T.WORK / "results.ndjson"): e = json.loads(l); S[e["name"]] = dict(case=str(M.here(e["case"])), standalone=str(M.here(e["standalone"])), woofer=e.get("woofer", "10"))
    if (T.WORK / "place.ndjson").exists():                                              # place.py: the same horns at other places
        for l in open(T.WORK / "place.ndjson"): e = json.loads(l); S[e["name"]] = dict(case=str(M.here(e["case"])), standalone=str(M.here(e["standalone"])), woofer=e["woofer"])
    return {n: v for n, v in S.items() if Path(v["case"]).is_dir()}                         # the repo bundle holds only the dense solves of place.py


def lr(f, fc, n, kind):
    """Linkwitz-Riley of any even order: Butterworth of half the order, squared. Same numbers as hornlab_search.meh.dsp.lr; for 12 dB the high pass is turned round so that both ways add up flat"""
    s, m = 1j * np.asarray(f, float) / fc, n // 2; p = np.exp(1j * np.pi * (2 * np.arange(1, m + 1) + m - 1) / (2 * m)); d = np.prod([s - q for q in p], 0); b = (s ** m if kind == "hp" else 1.) / d; return b * b * (-1) ** (m if kind == "hp" and m % 2 else 0)


def engine(case, stand):
    """December's engine, both channels flat on axis, fields for the directivity terms ready"""
    from speaker_loop_score import load; import speaker, match as M
    c = load(case, stand)
    if hasattr(c, "sys"): return c
    raw = abs(c.H[:, c.on]).copy(); speaker.flatten(c); c.eqh = abs(c.H[:, c.on]) / raw; w = abs(c.W[:, c.on]); ref = np.exp(np.interp(np.log(np.geomspace(400, 900, 30)), np.log(c.f), np.log(w)).mean()); G = speaker.flat_eq(c.f, np.maximum(w, ref * 10 ** (-12 / 20)), 300., 4000.); c.W = c.W * G[:, None]
    c.q = {k: ((abs(c.H) ** 2) @ v, (abs(c.W) ** 2) @ v, (c.H * c.W.conj()) @ v) for k, v in c.Q.items()}; c.Wr, c.Wv = c.W[:, c.rear_ids], c.W[:, c.vi]
    def filt(p, f): return lr(f, p["fh"], p["nh"], "hp") * 10 ** (p["gain"] / 20), lr(f, p["fw"], p["nw"], "lp") * p["pol"] * np.exp(-2j * np.pi * np.asarray(f) * p["delay"] * 1e-3)
    c.filt = filt; g = np.asarray(c.deg); k = np.flatnonzero((abs(g) <= 60.01) & (abs(np.round(g / 5) * 5 - g) < 1e-6)); c.ga = g[k]; kv = (c.f >= 299) & (c.f <= 3600); c.kd = np.flatnonzero(kv); x = np.log2(c.f[kv])
    K = np.zeros((len(x), len(x)))                                                     # local straight line, one octave wide: what is left is the roughness
    for i in range(len(x)): q = np.exp(-.5 * ((x - x[i]) / .42) ** 2); A = np.c_[np.ones_like(x), x - x[i]]; K[i] = np.linalg.solve(A.T @ (q[:, None] * A), A.T * q)[0]
    c.rough = np.eye(len(x)) - K; c.wf = np.gradient(x); c.wf = c.wf / c.wf.sum(); c.D = {p: (c.H[np.ix_(c.kd, i[k])], c.W[np.ix_(c.kd, i[k])]) for p, i in (("H", c.allh), ("V", c.allv))}; c.kl = c.f[c.kd] <= 2050; c.wl = np.gradient(x)[c.kl]; c.wl = c.wl / c.wl.sum(); c.listen = abs(c.ga) <= 20.01; c.o0 = int(np.argmin(abs(c.ga)))
    from final220 import tau_phys; c.tau = float(tau_phys(c, 900.)); z = np.load(Path(stand) / "response.npz"); r = types.SimpleNamespace(**{q: z[q] for q in ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")}); c.beam = beam(r); c.sys = True; return c


def beam(r):
    """constancy of the horn alone, same bands and windows as the owner's rule"""
    from archive_map import widths
    f = np.asarray(r.freqs_hz, float); o = {}
    for p, S, a, lo in (("H", r.spl_h_db, r.h_angles_deg, 1500.), ("V", r.spl_v_db, r.v_angles_deg, 2000.)): y = np.interp(np.log(np.geomspace(lo, min(f[-1], 12700.), 80)), np.log(f), widths(np.asarray(S, float), np.asarray(a, float))); o[p], o[p + "w"], o[p + "top"] = float(y.mean()), float(y.std()), float(y[-1])
    q = lambda v, lo, hi: max(0., lo - v, v - hi); o["pen"] = .05 * (q(o["H"], 75, 85) + q(o["V"], 45, 55)) + .1 * (o["Hw"] + o["Vw"]); return o


def terms(c, p, full=False):
    from final220 import DD, DG, N9
    z0 = np.zeros(1); dd, dg = (DD, DG) if full else (DD[N9], DG[N9]); C, e = c.curves(p, dd, dg), c.eq(c.curves(p, z0, z0)["lw"]); L = c.loss(C, e); f = c.f[c.kd]; h, w = c.filt(p, f); t = dict(L=float(L.mean()))
    for k, (A, B) in c.D.items():
        a, b = A * h[:, None], B * w[:, None]; s = a + b; n = abs(s) + 1e-9; lv = np.maximum(20 * np.log10(n / n[:, [c.o0]]), -25.); t["rough" + k] = float(np.sqrt((c.wf @ (c.rough @ lv) ** 2).mean()))
        if k == "V": q = 10 * np.log10(abs(a) ** 2 + abs(b) ** 2 + 1e-18) - 20 * np.log10(n); t["lost"] = float(c.wl @ np.clip(q[c.kl], 0, 15).mean(1)); t["hole"] = float(c.wl @ (q[c.kl] > 6).mean(1) * 100)
    near = f <= 2500; B = c.D["V"]; o = c.o0; a, b = (B[0][:, o] * h)[near], (B[1][:, o] * w)[near] * np.exp(-2j * np.pi * 1e-3 * dd[:, None] * f[near]); t["axis"] = float(-20 * np.log10((abs(a + b) / (abs(a) + abs(b))).min() + 1e-9))
    l = c.listen; a, b = (B[0][:, l] * h[:, None])[near], (B[1][:, l] * w[:, None])[near]; o2 = int(np.argmin(abs(c.ga[l]))); s = a[None] + b[None] * np.exp(-2j * np.pi * 1e-3 * dd[:, None, None] * f[near][None, :, None]); t["dip20"] = float(20 * np.log10((abs(s) / abs(s[..., [o2]])).min() + 1e-9))
    h, w = c.filt(p, c.f); e1 = 10 ** (e[0][:len(c.f)] / 20); on = abs(c.H[:, c.on] * h + c.W[:, c.on] * w) * e1; k = (c.f >= 500) & (c.f <= 2000); x = abs(h) * c.eqh * e1 * (2 / c.R) / np.sqrt(np.mean(on[k] ** 2)) * c.At / (2 * np.pi * c.f) ** 2 / c.Sd * 2 ** .5 * 1e3; t["travel"] = float(x.max()); t["travel_hz"] = float(c.f[x.argmax()])
    r = 20 * np.log10(abs(c.H[:, c.on] * h) / abs(c.W[:, c.on] * w)); q = np.flatnonzero((r[:-1] < 0) & (r[1:] >= 0)); y = np.log2(c.f); t["fx"] = float(2 ** (y[q[0]] - r[q[0]] * (y[q[0] + 1] - y[q[0]]) / (r[q[0] + 1] - r[q[0]]))) if len(q) else float("nan"); return t


def score(t, bm, w=W): return w["L"] * t["L"] + w["lost"] * t["lost"] + w["rough"] * (t["roughH"] + t["roughV"]) + w["beam"] * bm + max(0., -t["dip20"] - 6) + 5 * max(0., t["axis"] - 3) + 200 * max(0., t["travel"] - XMAX) + (0 if t["fx"] == t["fx"] else 30)


def optimise(c, seed=1, band=None, w=W):
    from scipy.optimize import differential_evolution, minimize
    b = np.log2([300., 2200.]); bnd = [tuple(b), tuple(b), (c.tau - .9, c.tau + .9), (-4, 4), (0, 3), (0, 3), (0, 1)]; mk = lambda x: dict(fh=float(2 ** x[0]), fw=float(2 ** x[1]), delay=float(x[2]), gain=float(x[3]), nh=ORDERS[int(round(x[4]))], nw=ORDERS[int(round(x[5]))], pol=1. if round(x[6]) else -1.)
    def cost(x): t = terms(c, mk(x)); v = score(t, c.beam["pen"], w); return v if band is None else v + (100 * max(0., abs(np.log2(t["fx"] / band)) - .03) if t["fx"] == t["fx"] else 60.)
    r = differential_evolution(cost, bnd, seed=seed, popsize=11, maxiter=110, tol=1e-6, init="sobol", polish=False, integrality=[0, 0, 0, 0, 1, 1, 1]); k = r.x[4:]; q = minimize(lambda y: cost(np.r_[y, k]), r.x[:4], method="Nelder-Mead", bounds=bnd[:4], options=dict(maxiter=500, xatol=1e-4, fatol=1e-5)); x = np.r_[q.x, k] if q.fun < r.fun else r.x; return mk(x)


def job(a):
    name, case, stand, woofer, seed, band = a
    try: t0 = time.time(); c = engine(case, stand); p = optimise(c, seed, band); t = terms(c, p, True); return dict(name=name, woofer=woofer, seed=seed, band=band, score=score(t, c.beam["pen"]), **t, **{"beam_" + k: v for k, v in c.beam.items()}, dsp=p, seconds=time.time() - t0)
    except Exception as e: import traceback; return dict(name=name, seed=seed, band=band, error=traceback.format_exc()[-400:])


def many(J, out):
    t = time.time(); bad = []
    with ProcessPoolExecutor(16) as ex, open(out, "a", newline="\n") as o:
        for r in ex.map(job, J): o.write(json.dumps(r, default=float) + "\n"); o.flush(); bad += [r["error"]] if "error" in r else []
    print(f"{len(J)} searches in {time.time() - t:.0f} s, {len(bad)} errors", *bad[:1], flush=True)


def run(names, seeds=(1, 2, 3)): S = speakers(); many([(n, S[n]["case"], S[n]["standalone"], S[n]["woofer"], s, None) for n in names or S for s in seeds], OUT)
def sweep(names): S = speakers(); many([(n, S[n]["case"], S[n]["standalone"], S[n]["woofer"], s, float(f)) for n in names for f in (350, 400, 450, 500, 600, 700, 830, 1000, 1200) for s in (1, 2)], SWEEP)


def verify(names, bands=(None, 450., 500.)):
    """the DSP found on the usual 28 frequencies, put unchanged on the dense solve of the same speaker (NAME/full), next to a fresh search there"""
    S = speakers(); R = [json.loads(l) for f in (OUT, SWEEP) for l in open(f)]; J = [(n + "/full", S[n + "/full"]["case"], S[n + "/full"]["standalone"], S[n]["woofer"], s, b) for n in names for b in bands for s in (1, 2)]
    with ProcessPoolExecutor(16) as ex: new = list(ex.map(job, J))
    say = lambda t, r: print(f"  {t:44s} score {r['score']:.2f} | {r['fx']:.0f} Hz | L {r['L']:.2f}, lost {r['lost']:.2f} dB, hole {r['hole']:.1f} %, rough {r['roughH']:.2f} / {r['roughV']:.2f}, dip in 20 deg {r['dip20']:.1f}, on axis {r['axis']:.1f} dB, travel {r['travel']:.2f} mm")
    with open(H / "data/system_verify.ndjson", "a", newline="\n") as o: [o.write(json.dumps(r, default=float) + "\n") for r in new]
    for n in names:
        c = engine(S[n + "/full"]["case"], S[n + "/full"]["standalone"]); print(n)
        for b in bands:
            old = min((r for r in R if r["name"] == n and r["band"] == b and "error" not in r), key=lambda r: r["score"]); t = terms(c, old["dsp"], True); say(f"{'free' if b is None else f'{b:.0f} Hz'}: found on 28 frequencies", old); say("   same DSP on the dense solve", dict(t, score=score(t, c.beam["pen"]))); say("   searched on the dense solve", min((r for r in new if r["name"] == n + "/full" and r["band"] == b and "error" not in r), key=lambda r: r["score"]))


def best(rows, w=None):
    o = {}
    for r in rows:
        if "error" in r: continue
        v = r["score"] if w is None else score(r, r["beam_pen"], w)
        if r["name"] not in o or v < o[r["name"]][0]: o[r["name"]] = (v, r)
    return dict(sorted(o.items(), key=lambda q: q[1][0]))


def table():
    R = [json.loads(l) for l in open(OUT)]; B = best(R); alt = {f"{k} x{m}": list(best(R, dict(W, **{k: W[k] * m}))) for k in W for m in (.5, 2)}; T = ["| Speaker | Woofer | **System score** | Crossover, Hz | Slopes horn / woofer, dB per octave | Loss L | Lost up and down, dB | Hole | Rough H / V, dB | Beam H, V, wobble | at 12.7 kHz | Driver travel at 100 dB, mm | Place if a weight is halved or doubled |", "|---|---|---:|---:|---|---:|---:|---:|---:|---|---|---:|---|"]
    for n, (v, r) in B.items(): d = r["dsp"]; k = [a.index(n) + 1 for a in alt.values()]; T.append(f"| {n} | {r['woofer']} | **{v:.2f}** | {r['fx']:.0f} | {6 * d['nh']} / {6 * d['nw']} | {r['L']:.2f} | {r['lost']:.2f} | {r['hole']:.1f} % | {r['roughH']:.2f} / {r['roughV']:.2f} | {r['beam_H']:.0f} +-{r['beam_Hw']:.1f}, {r['beam_V']:.0f} +-{r['beam_Vw']:.1f} | {r['beam_Htop']:.0f} x {r['beam_Vtop']:.0f} | {r['travel']:.2f} | {min(k)} to {max(k)} |")
    t = "\n".join(T); (H / "data/system_best.md").write_text(t + "\n", encoding="utf8", newline="\n"); print(t)


if __name__ == "__main__":
    a = sys.argv[1:] or ["table"]; {"run": lambda: run(a[1:]), "sweep": lambda: sweep(a[1:]), "verify": lambda: verify([x for x in a[1:] if not x.startswith("hz=")], *[tuple(None if y == "best" else float(y) for y in x[3:].split(",")) for x in a[1:] if x.startswith("hz=")]), "table": table}[a[0]]()
