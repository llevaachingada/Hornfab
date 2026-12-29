"""One complete speaker: horn on the 10-inch box, solved on the GPU, scored with December's own code, then scored once more with the horn channel on its own EQ.

    .venv\\Scripts\\python.exe -B docs\\handoffs\\gpu_runs_2026-12-29\\speaker.py spk_lt_vert          (names: plan.json, "speakers")

Same box, solver call, crossover search and score as wrap051 (speaker_loop.py). Two GPU solves: the speaker to 4 kHz and the horn alone to 12.7 kHz. Writes results/<name>.json."""
import json, subprocess, sys; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; SCR = ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"; sys.path[:0] = [str(HERE), str(SCR), str(ROOT)]
import numpy as np; from concurrent.futures import ProcessPoolExecutor
SLOPES = [("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.), ("LR4", "LR4", 1.), ("LR4", "LR4", -1.)]; ASK = [(fx, sl) for fx in (850, 900, 1000) for sl in SLOPES]
def flat_eq(f, mag, lo=250., hi=16000.):                                               # minimum-phase filter with gain 1/mag
    n = 1 << 15; g = np.fft.rfftfreq(n, 1 / 48000.); m = np.interp(np.log(np.clip(g, lo, hi)), np.log(f), -np.log(mag)); c = np.fft.irfft(m, n); w = np.zeros(n); w[0] = w[n // 2] = 1; w[1:n // 2] = 2; H = np.exp(np.fft.rfft(c * w)); return np.interp(f, g, H.real) + 1j * np.interp(f, g, H.imag)
def flatten(c):                                                                        # horn channel flat on axis before the crossover; every December limit stays
    from hornlab_search.system import speaker_score as S
    st = c.ctx["stand"]; k = S.curves_from_total(np.asarray(st["p_obs"]), c.ctx["obs_hi"], c.sf); hi = c.sf > c.f[-1]; on = np.abs(c.H[:, c.on]); a = 10 ** ((k.on_axis[hi] - np.interp(np.log(c.f[-1]), np.log(c.sf), k.on_axis)) / 20) * on[-1]; G = flat_eq(np.r_[c.f, c.sf[hi]], np.r_[on, a])[:len(c.f)]
    c.H = c.H * G[:, None]; c.q = {q: ((abs(c.H) ** 2) @ w, (abs(c.W) ** 2) @ w, (c.H * c.W.conj()) @ w) for q, w in c.Q.items()}; c.Hr, c.Hv = c.H[:, c.rear_ids], c.H[:, c.vi]; c.hc = {q: getattr(k, b)[hi] - k.on_axis[hi] for q, b in (("on", "on_axis"), ("lw", "listening_window"), ("er", "early_reflections"), ("sp", "sound_power"))}; return c
def job_eq(a):
    case, stand, fx, sl = a; import final220 as F; from speaker_loop_score import load
    try: c = load(case, stand); c = c if getattr(c, "flat", False) else flatten(c); c.flat = True; return F.row(c, F.solve_g(c, float(fx), sl, 10., 3)) | dict(fx_target=fx, slopes="/".join(map(str, sl)))
    except Exception as e: return dict(error=repr(e)[:300], fx_target=fx)
def horn_alone(horn, h):
    """Folder of the newest solved response of this horn on the 28 score points; solves it if there is none. (December's script only looks in runs/2026*, which would break on 1 January.)"""
    from make_configs import build; from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace
    p = build(horn, h); d = DesignSpace.from_config(load_config(p)).seed.hash(); top = lambda q: abs(float(np.load(q)["freqs_hz"][-1]) - 12699.21) < 1 and len(np.load(q)["freqs_hz"]) == 28; find = lambda: [q for q in sorted((ROOT / "runs").glob(f"20*/designs/{d}/response.npz"), key=lambda q: q.stat().st_mtime) if top(q)]
    if not find():
        r = subprocess.run([str(ROOT / ".venv/Scripts/hornlab-search.exe"), "run", "--config", str(p), "--mode", "screen"], capture_output=True, text=True, timeout=1500, cwd=str(ROOT)); print((r.stdout + r.stderr)[-1500:], flush=True)
        if r.returncode == 3 or "GPU busy" in r.stdout + r.stderr: raise SystemExit("GPU busy")
    assert find(), "the horn alone left no response"; return str(find()[-1].parent)
def main(name):
    import speaker_loop as SL; from make_configs import gaps, plan, wall
    pl = plan(); s = pl["speakers"][name]; H = np.round(wall(s["horn"]), 6); H[0, :, 0] = H[-1, :, 0] = 0.; g, c = gaps(H, s["S"], s["pose"]); assert g >= 11.5 and c >= 31.5, f"not legal: {g:.1f} mm to the box, {c:.1f} mm in front of the cone"
    alone = horn_alone(s["horn"], pl["horns"][s["horn"]]); print("horn alone:", alone, flush=True); SL.shape = lambda q: (H.copy(), None)
    t = dict(id="gb29_" + name, arm="X", woofer="10", x=dict(S=s["S"], dp=0., t=1., cut=0., u0=.25), how="docs/handoffs/gpu_runs_2026-12-29", standalone=alone); t["x"]["dp"] = s["pose"] - SL.position(H, t)[0]
    f = ROOT / "runs/gpu_batch_2026-12-29/spec" / f"{name}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(t)); SL.one(str(f)); e = json.loads(f.with_suffix(".done.json").read_text()); assert abs(e["projection"] - s["pose"]) < .01
    with ProcessPoolExecutor(6) as ex: A = list(ex.map(SL.score_job, [(e["case"], alone, *q) for q in ASK])); B = list(ex.map(job_eq, [(e["case"], alone, *q) for q in ASK]))
    a, b = SL.total(e, A), SL.total(e, B); out = dict(name=name, horn=s["horn"], S=s["S"], pose=s["pose"], gap_box=g, gap_cone=c, case=e["case"], standalone=alone, solve_s=e.get("solve_s"), december=a, own_eq=b); (HERE / "results").mkdir(exist_ok=True); (HERE / f"results/{name}.json").write_text(json.dumps(out, default=float, indent=1), encoding="utf8")
    q = a["pattern"]; print(f"{name}: December J {a['J']:.3f} (wrap051 2.03) | horn channel on its own EQ {b['J']:.3f} | loss {a['L833']:.2f} / {a['L882']:.2f} / {a['L980']:.2f} | H {q['H_mean']:.1f} +-{q['H_rms']:.1f} V {q['V_mean']:.1f} +-{q['V_rms']:.1f}", a["errors"], b["errors"], flush=True)
if __name__ == "__main__": main(sys.argv[1])
