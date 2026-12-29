"""The six two-way candidates of 2026-12-29 as complete speakers: horn over a 10- or 12-inch woofer, plain or wrapped round it.

    $S='docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py'
    .venv\\Scripts\\python.exe -B $S list            # what is defined, what is solved
    .venv\\Scripts\\python.exe -B $S check [ID ...]  # CPU only: builds the solver input, never solves
    .venv\\Scripts\\python.exe -B $S solve ID ...    # GPU, about 4 minutes each: speaker to 4 kHz, then the same horn alone to 12.7 kHz
    .venv\\Scripts\\python.exe -B $S adopt NAME ... # CPU: takes in speakers of gpu_runs_2026-12-29, for example spk_long_throat
    .venv\\Scripts\\python.exe -B $S table           # losses and hand-over smoothness of everything solved, old reference speakers included

Reuses the December speaker code (docs/evidence/reference_speaker_2026-12-14/scripts/speaker_loop.py: boxes, position, crossover
search, loss L) so the numbers can be read next to positions.ndjson. New here: the hand-over measure. J of speaker_loop is not used,
because its beam penalty punishes a horn for opening toward the woofer. Nothing in shared code is changed.
"""
import json, sys, time, subprocess, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore"); ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"), str(ROOT / "docs/handoffs/gpu_runs_2026-12-29")]
WORK = ROOT / "runs/two_way_six_2026-12-29"; AUTH = "owner-chat-2026-12-29"
HORNS = {  # name: run, design, one line
    "W1": ("20261216T135407Z-screen-fa137e", "59e439151221", "small, opens toward the woofer, clean shape (88a8041e88b8 at true 1-inch size)"),
    "W2": ("20261216T134843Z-screen-733732", "be3333a6bd3b", "small, closest match to a 12-inch (0c3b7f992827 at true size); shape rules broken"),
    "W3": ("20261212T060645Z-screen-54599b", "7e305d5ec4c2", "36 mm exit, opens to 100 degrees AND loads well, clean shape; solved to 8 kHz only"),
    "B1": ("20261229T074646Z-screen-d111b8", "5e0c072158b8", "ff_w29, steadiest beam and best loading, does not open; 36 mm exit"),
    "A1": ("20261217T082301Z-screen-9c004b", "20c6d4bc5aec", "wrap051, wrapped round a 10-inch; its successors wr_short and wr_long_throat are in gpu_runs_2026-12-29"),
    "A2": ("20261217T065004Z-screen-19c1a6", "afac24f9d5e6", "wrap027, wrapped round a 12-inch"),
}
SPACING = {"10": 220., "12": 250.}
CASES = {f"{h}_{w}{'w' if t else 'p'}": dict(horn=h, woofer=w, x=dict(t=t, cut=0., u0=.3, S=SPACING[w], dp=0., pin_tb=.15 if t else 0.))
         for h in ("W3", "B1") for w in ("10", "12") for t in (0., .6)}
CASES |= {f"{h}_{w}w": dict(horn=h, woofer=w, x=dict(t=.6, cut=0., u0=.3, S=SPACING[w], dp=0., pin_tb=.15)) for h, w in (("W1", "10"), ("W1", "12"), ("W2", "12"))}
OLD = {"W1_10 (Dec)": "sloop_q10_88a8041e88b8_220_0", "W1_12 (Dec)": "sloop_q12_88a8041e88b8_250_0", "W2_10 (Dec)": "sloop_q10_0c3b7f992827_220_0", "W2_12 (Dec)": "sloop_q12_0c3b7f992827_250_0", "A1_10 wrap051": "sloop_wrap051", "wrap054 10-inch": "sloop_wrap054", "A2_12 wrap027": "sloop_wrap027"}
ALONE = {"sloop_wrap051": "20261217T082301Z-screen-9c004b/designs/20c6d4bc5aec", "sloop_wrap054": "20261217T083402Z-screen-046b0b/designs/689ce4b2251f", "sloop_wrap027": "20261217T065004Z-screen-19c1a6/designs/afac24f9d5e6"}
JOBS = lambda case, alone: [(str(case), str(alone), fx, sl) for fx in (850, 900, 1000, 1100, 1200) for sl in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))]


def quarter(name):
    """inner wall of the horn, rows from the side (0) to the top (90 degrees) or the whole half, mm, throat at z = 0"""
    from hornlab_search.config import load_config; from hornlab_search.types import Design; from hornlab_search.geometry.record import record_for_design; from hornlab_search.design.generators import family_registry as F
    run, h, _ = HORNS[name]; d = ROOT / "runs" / run; j = json.loads((d / "designs" / h / "design.json").read_text(encoding="utf8")); g = j["params"].get("grid") or {}; rows = g.get("rows") or {}; f = next((x for x in F.mesh_build_families() if x.is_family_spec(g)), None)
    if rows.get("type") == "canonical_record_v2": P = np.asarray(rows["points"], float)
    elif str(rows.get("type", "")).startswith("record_handles"): P = np.asarray(f.resolve_grid(g, {})["inner_points"], float)
    else: P = np.asarray(record_for_design(Design(family=str(j["family"]), params=dict(j["params"])), load_config(d / "config.yaml"), n_phi=121, n_s=97).inner, float)[::4]
    P = P.copy(); P[..., 2] -= P[:, :1, 2].min(); return P


def shape(s):
    """half horn, rows -90 (toward the woofer) to +90; t pulls the lower lip onto the woofer's circle, pin_tb pinches top and bottom centre (wrap_speakers.py)"""
    import speaker_loop as SL
    P = quarter(s["horn"]); H = P if P[..., 1].min() < -1 else SL.half(P); x = s["x"]
    if x["t"]: H, _ = SL.pull(H, x["S"], SL.BX[s["woofer"]]["r"], x["t"], u0=x["u0"], cut=x["cut"])
    if x.get("pin_tb"):
        n, H = len(H), H.copy(); sv = np.sin(np.linspace(-np.pi / 2, np.pi / 2, n)) ** 2
        for i in range(n): z = H[i, :, 2]; j = int(z.argmax()); u = np.where(np.arange(len(z)) <= j, z / z[j], 1.); H[i, :, :2] *= (1 - x["pin_tb"] * sv[i] ** 3 * SL.smooth(u / .35) * (1 - SL.smooth((u - .4) / .5)))[:, None]
    return H, None


def one(i, mode):
    """child process. mode build = CPU only"""
    import speaker_loop as SL; from hornlab_search.system import installed_session as SS; from tools.horn_sections import check
    SL.shape = shape; s = dict(CASES[i], id="tw_" + i, arm="tw", standalone="pending"); real = SS.run_installed_session
    if mode == "build": SS.run_installed_session = lambda sel, **k: real(sel, **(k | dict(mode="build", out_dir=WORK / "check" / i)))
    else: SS.run_installed_session = lambda sel, **k: real(sel, **(k | dict(authorized_by=AUTH)))
    f = WORK / "spec" / f"{i}.{mode}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(s)); SL.one(str(f)); g = f.with_suffix(".done.json"); e = json.loads(g.read_text()); c = check(shape(s)[0]); e.update(edge_mm=c["edge_mm"], warnings=c["warnings"]); g.write_text(json.dumps(e, default=float)); print(json.dumps({k: e.get(k) for k in ("id", "projection", "w", "h", "depth", "low_centre", "status", "warnings")}, default=float))


def child(i, mode):
    L = WORK / "spec" / f"{i}.{mode}.log"; L.parent.mkdir(parents=True, exist_ok=True)
    with open(L, "w", encoding="utf8") as lg: r = subprocess.run([sys.executable, "-B", __file__, "--one", i, mode], stdout=lg, stderr=subprocess.STDOUT, cwd=str(ROOT), timeout=2400)
    t = L.read_text(encoding="utf8", errors="replace").strip().splitlines(); return i, r.returncode, (t or ["no output"])[-1][:400]


def solve(ids):
    """GPU jobs one after the other. The crossover search of a finished speaker runs on the CPU while the next one solves"""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(1) as cpu:
        q = []
        for i in ids:
            e = gpu(i)
            if e: q.append((i, cpu.submit(store, e, i)))
        for i, f in q: f.result(); print(i, "scored", flush=True)


def gpu(i):
    """GPU: the installed speaker, then the same horn alone to 12.7 kHz"""
    import speaker_loop as SL
    if SL.busy(): raise SystemExit("GPU busy: stop and wait")
    out = WORK / "spec" / f"{i}.auto.done.json"; n, rc, last = child(i, "auto")
    if rc: return print(i, "failed:", last, flush=True)
    e = json.loads(out.read_text()); d = ROOT / "runs" / f"sloop_tw_{i}"; h = next((d / "designs").iterdir()).name
    r = subprocess.run([SL.HS, "run", "--config", str(d / "config.yaml"), "--mode", "screen"], capture_output=True, text=True, timeout=900, cwd=str(ROOT)); (d / "run.log").write_text(r.stdout[-8000:] + r.stderr[-4000:], encoding="utf8")
    D = sorted((ROOT / "runs").glob(f"2026*/designs/{h}/response.npz")); assert D, "horn alone left no response: " + (r.stdout + r.stderr).strip()[-300:]
    e["standalone"] = str(D[-1].parent); print(i, "solved", time.strftime("%H:%M:%S"), flush=True); return e


def store(e, name):
    """crossover search on the CPU, December's way and with the horn on its own EQ, added to results.ndjson"""
    import speaker_loop as SL; from speaker import job_eq
    J = JOBS(e["case"], e["standalone"])
    with ProcessPoolExecutor(12) as ex: e["xo"] = list(ex.map(SL.score_job, J)); e["xo_eq"] = list(ex.map(job_eq, J))
    WORK.mkdir(parents=True, exist_ok=True)
    with open(WORK / "results.ndjson", "a") as o: o.write(json.dumps(dict(e, name=name, utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), default=float) + "\n")


def adopt(n):
    """a speaker solved by gpu_runs_2026-12-29 (results/NAME.json), scored the same way. CPU only"""
    r = json.loads((ROOT / f"docs/handoffs/gpu_runs_2026-12-29/results/{n}.json").read_text(encoding="utf8")); store(dict(case=r["case"], standalone=r["standalone"]), n); print(n, "added")


def best_settings(rows):
    """lowest mean loss per crossover, with the December rules (dip within 6.1 dB, ripple within 6, crossing within 2.5 %)"""
    L = {}
    for r in rows:
        if "error" in r or r.get("sym_tol", r.get("drop_w", 9)) > 6.1 or r["loss_w"] > 6 or abs(r["fx"] / r["fref"] - 1) > .025: continue
        if r["fref"] not in L or r["L_mean"] < L[r["fref"]]["L"]: L[r["fref"]] = dict(L=r["L_mean"], ref=r["fref"], fx=r["fx"], fh=r["fh"], fw=r["fw"], sh=r["sh"], sw=r["sw"], d=r["delay"], g=r["gain"], pol=r["pol"])
    return [L[k] for k in sorted(L)]


def handover(case, standalone, sets):
    """Horizontal -6 dB width of horn + woofer with the solved crossover, and how far it strays from one smooth curve, 600-2000 Hz.
    bump = rms distance (degrees) from the best parabola over log frequency. 3 to 5 is a smooth hand-over, 12 and more is a visible step."""
    from hornlab_search.system import speaker_score as S; from hornlab_search.meh import dsp; from hornlab_search.gui.data_installed_directivity import _width
    c = S._prepare_case(Path(case), horn_response=Path(standalone)) if standalone else S._prepare_case(Path(case)); q = c["inst"]; f, a, hc = np.asarray(q["freqs"]), np.asarray(q["angles"], float), np.asarray(q["obs"].horizontal); H0, W0 = np.asarray(q["p_horn"]), np.asarray(q["p_woofer"]); on = int(hc[int(np.argmin(abs(a)))]); O = {"LR2": 2, "LR4": 4, "LR8": 8}
    w = lambda p: np.array([_width(r, a) or 180. for r in 20 * np.log10(abs(p[:, hc]) + 1e-30) - 20 * np.log10(abs(p[:, [on]]) + 1e-30)]); m = (f >= 600) & (f <= 2000); x = np.log2(f[m]); out = []
    for s in sets:
        k = int(np.argmin(abs(f - s["ref"]))); h = dsp.lr(f, s["fh"], O[s["sh"]], "hp") * 10 ** (s["g"] / 20); v = dsp.lr(f, s["fw"], O[s["sw"]], "lp") * s["pol"] * np.exp(-2j * np.pi * f * s["d"] * 1e-3); y = w(H0 * (h / abs(H0[k, on]))[:, None] + W0 * (v / abs(W0[k, on]))[:, None]); out.append(dict(s, bump=float(np.sqrt(np.mean((y[m] - np.polyval(np.polyfit(x, y[m], 2), x)) ** 2))), H=np.interp(np.log((800, 900, 1000, 1100, 1250, 1600, 2000)), np.log(f), y).round().tolist(), f=f.tolist(), width=y.tolist()))
    return dict(sets=out, f=f.tolist(), horn=w(H0).tolist(), woofer=w(W0).tolist())


def old_case(n):
    from json import loads
    B = ROOT / "system_runs/campaign_home_2026-12-11_epw8/cases" / n; p = B / "crossovers.json"
    if p.exists(): return B / "case", None, [dict(L=s["loss"], ref=s["ref_hz"], fx=s["crossing_hz"], fh=s["horn_hz"], fw=s["woofer_hz"], sh=s["horn_slope"], sw=s["woofer_slope"], d=s["delay_ms"], g=s["horn_gain_db"], pol=s["polarity"]) for s in loads(p.read_text())["settings"]]
    e = next(x for x in map(loads, open(ROOT / "runs/pinched_cma_2026-12-16/positions.ndjson")) if x["id"] == n.replace("sloop_", "")); return B / "case", e["standalone"], best_settings(e["xo"])


def old_eq():
    """own-EQ losses of the December speakers, once, CPU only"""
    f = WORK / "old_own_eq.json"
    if f.exists(): return json.loads(f.read_text())
    from speaker import job_eq
    J, K = [], []
    for lab, n in OLD.items(): case, st, _ = old_case(n); q = JOBS(case, st or ROOT / "runs" / ALONE[n]); J += q; K += [lab] * len(q)
    with ProcessPoolExecutor(12) as ex: R = list(ex.map(job_eq, J))
    out = {lab: [r for k, r in zip(K, R) if k == lab] for lab in OLD}; WORK.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(out, default=float)); return out


def table():
    R, EQ = {}, old_eq()
    for lab, n in OLD.items():
        try: R[lab] = handover(*old_case(n))
        except Exception as x: print(lab, "failed", repr(x)[:160])
    for l in (open(WORK / "results.ndjson") if (WORK / "results.ndjson").exists() else []): e = json.loads(l); R[e["name"]] = handover(e["case"], e["standalone"], best_settings(e["xo"])); EQ[e["name"]] = e["xo_eq"]
    print("| speaker | crossover | loss L, December | loss L, horn on its own EQ | bump, deg | H width at 800 / 900 / 1000 / 1100 / 1250 / 1600 / 2000 Hz |\n|---|---:|---:|---:|---:|---|")
    for lab, r in R.items():
        q = {round(s["ref"]): s["L"] for s in best_settings(EQ.get(lab, []))}; r["own_eq"] = q
        for s in r["sets"]: print(f"| {lab} | {s['fx']:.0f} | {s['L']:.2f} | {q.get(round(s['ref']), float('nan')):.2f} | {s['bump']:.0f} | {' / '.join(f'{x:.0f}' for x in s['H'])} |")
    (Path(__file__).resolve().parents[1] / "data").mkdir(exist_ok=True); (Path(__file__).resolve().parents[1] / "data/handover.json").write_text(json.dumps(R, default=float) + "\n"); return R


if __name__ == "__main__":
    a = sys.argv[1:] or ["list"]
    if a[0] == "--one": one(a[1], a[2])
    elif a[0] == "check":
        with ProcessPoolExecutor(6) as ex: [print(i, "OK  " if not rc else "FAIL", last) for i, rc, last in ex.map(child, a[1:] or list(CASES), ["build"] * 99)]
    elif a[0] == "solve": solve(a[1:])
    elif a[0] == "adopt": [adopt(n) for n in a[1:]]
    elif a[0] == "table": table()
    else:
        done = {json.loads(l)["name"] for l in open(WORK / "results.ndjson")} if (WORK / "results.ndjson").exists() else set()
        for n, (r, h, t) in HORNS.items(): print(f"{n}  {r}/{h}  {t}")
        for i, c in CASES.items(): print(f"  {i:8s} horn {c['horn']}, {c['woofer']}-inch, spacing {c['x']['S']:.0f} mm, {'wrapped' if c['x']['t'] else 'plain'}, {'SOLVED' if i in done else 'not solved'}")
