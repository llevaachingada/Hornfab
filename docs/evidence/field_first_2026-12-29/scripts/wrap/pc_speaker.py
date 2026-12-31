"""Complete speaker with a finished wrapped horn, on the PC with the GPU: horn on the 10-inch box, solved, scored with the project's own December code.

    .venv\\Scripts\\python.exe -B docs\\evidence\\field_first_2026-12-29\\scripts\\wrap\\pc_speaker.py wr_NAME [wr_OTHER ...]

Reads ..\\..\\configs\\wr_NAME.yaml and wr_poses.json (how far the front edge stood in front of the box in the cloud solve), takes the horn's points from it and hands them to wrap_speakers.py (same box, 220 mm spacing, same pose rule, same
crossover search as wrap051). Two GPU solves per horn: complete speaker to 4 kHz (about 4 minutes) and the horn alone to 12.7 kHz (about 1 minute).
Prints J next to wrap051 (2.03) and writes data/pc_NAME.json. "--check" stops before any solve: geometry, pose and the solver mesh only."""
import json, sys; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
HERE = Path(__file__).resolve(); ROOT = HERE.parents[5]; SCR = ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"; sys.path.insert(0, str(SCR)); sys.path.insert(0, str(ROOT))
import numpy as np, yaml
def horn(name): return np.array(yaml.safe_load((HERE.parents[2] / f"configs/{name}.yaml").read_text(encoding="utf8"))["generator"]["rows"]["points"], float)
def clear(SL, H, p, S=220.):                                                           # exact gaps, same formula as speaker_loop.position (which only tries 5 mm steps)
    from hornlab_search.design.generators import grid; from pull_fit import dense
    b = SL.BX["10"]; Q = np.vstack([dense(H), dense(grid.grid_outer_points(H, 3., half=True))]); Q = Q + [0, b["y"] + S, p - Q[:, 2].max()]; d = np.maximum(np.c_[abs(Q[:, 0]) - b["w"] / 2, abs(Q[:, 1]) - b["h"] / 2, np.maximum(Q[:, 2], -b["d"] - Q[:, 2])], 0); rr = np.hypot(Q[:, 0], Q[:, 1] - b["y"]); return np.sqrt((d ** 2).sum(1)).min(), Q[rr <= b["r"], 2].min()
def main(names, check=False):
    import speaker_loop as SL, wrap_speakers as WS
    for n in names:
        H = horn(n); SL.shape = lambda s, H=H: (H.copy(), None); s = dict(id=n, arm="X", woofer="10", x=dict(S=220., dp=0., t=1., cut=0., u0=.25), how="wall map, field_first_2026-12-29"); p, w, h, d = SL.position(H, s); want = json.loads((HERE.parents[2] / "configs/wr_poses.json").read_text()).get(n, p); g, c = clear(SL, H, want); assert g >= 11.5 and c >= 31.5, f"{n}: not legal at {want}: {g:.1f} mm to the box, {c:.1f} mm in front of the cone"; s["x"]["dp"] = want - p; p = want
        print(f"{n}: {w:.0f} x {h:.0f} x {d:.0f} mm, front edge {p:.1f} mm in front of the box, {g:.1f} mm to the box, {c:.1f} mm in front of the cone", flush=True)
        if check: continue
        f = SL.ROOT / "runs/wrap_speakers_2026-12-17/spec" / f"{n}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(s)); WS.one(str(f)); e = json.loads(f.with_suffix(".done.json").read_text())
        with ProcessPoolExecutor(7) as ex: rows = list(ex.map(SL.score_job, [(e["case"], e["standalone"], fx, sl) for fx in (850, 900, 1000) for sl in WS.SLOPES]))
        e.update(SL.total(e, rows)); q = e["pattern"]; print(f"   J {e['J']:.3f} (wrap051 2.03, its parent 2.22) | loss 833/882/980 Hz {e['L833']:.2f} / {e['L882']:.2f} / {e['L980']:.2f} | H {q['H_mean']:.1f} +-{q['H_rms']:.1f} V {q['V_mean']:.1f} +-{q['V_rms']:.1f}", flush=True)
        (HERE.parents[2] / f"data/pc_{n}.json").write_text(json.dumps(e, default=float, indent=1), encoding="utf8")
        try: WS.save_settings(e)
        except Exception as x: print("   crossover settings not stored for the app:", repr(x)[:160])
if __name__ == "__main__": a = [x for x in sys.argv[1:] if x != "--check"]; main(a, "--check" in sys.argv)
