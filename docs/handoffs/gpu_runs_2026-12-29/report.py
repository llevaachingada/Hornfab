"""Last step, no GPU: collect every finished run, put it next to the prediction and write results/RESULTS.md.

    .venv\\Scripts\\python.exe -B docs\\handoffs\\gpu_runs_2026-12-29\\report.py"""
import json, sys; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; SCR = ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts"; sys.path[:0] = [str(HERE), str(SCR), str(ROOT)]
import numpy as np
def read(path):
    """Home score, beam and loading of one solved horn, all with project code."""
    from hornlab_search.solve.cache import load_response; from hornlab_search.search.home_fitness import home_w1_fitness; import speaker_loop as SL
    r = load_response(path); F, _ = home_w1_fitness(r, 0., fitness_id="home_w1_12k7_v1"); q = SL.pattern(path.parent); f, z = np.asarray(r.freqs_hz), np.asarray(r.z_throat).real; b = (f >= 800) & (f <= 5600); return dict(home=float(F), H=q["H_mean"], H_rms=q["H_rms"], V=q["V_mean"], V_rms=q["V_rms"], H12k7=q["H_top"], R826=float(np.interp(826.37, f, z)), R_low=float(z[b].min()), R_high=float(z[b].max()), points=len(f))
def solved(name, h, runs):
    from make_configs import build; from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace
    d = DesignSpace.from_config(load_config(build(name, h))).seed.hash(); out = {}
    for q in sorted(runs.glob(f"20*/designs/{d}/response.npz"), key=lambda q: q.stat().st_mtime): out["fine" if len(np.load(q)["freqs_hz"]) > 40 else "score"] = q
    return out
def main(runs):
    from make_configs import plan; pl, R, T, miss = plan(), {}, [], []; n2 = lambda v, d=2: "" if v is None else f"{v:.{d}f}"
    T += ["# GPU results against the predictions", "", "Written by `report.py`. Home score without size penalty. Lower is better for all scores.", "", "## Horn alone", "", "| Horn | Home score | predicted | Side to side | Up and down | 12.7 kHz | R at 826 Hz | predicted | Verdict |", "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for n, h in pl["horns"].items():
        g = solved(n, h, runs); e = h.get("expect") or {}
        if not g: miss.append(n); continue
        for kind in ("score", "fine"):
            if kind not in g: continue
            v = read(g[kind]); R[f"{n}:{kind}"] = v | dict(path=str(g[kind])); tol = .05 if e.get("basis") == "CPU solve" else .10; word = "no prediction" if not e else "as predicted" if abs(v["home"] - e["home"]) <= tol and abs(v["R826"] - e["R826"]) <= .04 else "OFF"
            T.append(f"| `{n}`{' fine check' if kind == 'fine' else ''} | {v['home']:.3f} | {n2(e.get('home'), 3)} | {v['H']:.1f} ± {v['H_rms']:.1f} | {v['V']:.1f} ± {v['V_rms']:.1f} | {v['H12k7']:.0f} | {v['R826']:.2f} | {n2(e.get('R826'))} | {word} |")
    T += ["", "## Complete speaker", "", "| Run | December score | predicted | Horn on its own EQ | predicted | Spacing, mm | Front edge before the box, mm |", "|---|---:|---:|---:|---:|---:|---:|"]
    for n, s in pl["speakers"].items():
        p = HERE / f"results/{n}.json"
        if not p.exists(): miss.append(n); continue
        v = json.loads(p.read_text(encoding="utf8")); e = (pl["horns"][s["horn"]].get("expect") or {}) if s["S"] == 220. and not n.startswith("spk_long_back") and not n.startswith("spk_long_fwd") else {}; R[n] = v; T.append(f"| `{n}` | {v['december']['J']:.3f} | {n2(e.get('J'))} | {v['own_eq']['J']:.3f} | {n2(e.get('J_own_eq'))} | {s['S']:.0f} | {s['pose']:.0f} |")
    m = HERE / "results/map_pilot.json"
    if m.exists(): v = json.loads(m.read_text(encoding="utf8")); T += ["", f"## Wall map on the GPU: {'PASS' if v['passed'] else 'FAIL'}", "", f"{v['solves']} solves, {v['seconds']} s.", ""] + [f"- {k}: {w}" for k, w in v["against_cpu_map"].items()]
    else: miss.append("map_pilot")
    T += ["", "Missing: " + (", ".join(miss) or "nothing")]; (HERE / "results").mkdir(exist_ok=True); (HERE / "results/RESULTS.md").write_text("\n".join(T) + "\n", encoding="utf8"); (HERE / "results/results.json").write_text(json.dumps(R, default=float, indent=1), encoding="utf8"); print("\n".join(T))
if __name__ == "__main__": main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runs")
