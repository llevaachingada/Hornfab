"""One real speaker at four frequencies with HornFab's own directions and two sphere spacings: which fit rebuilds it?"""
import json, subprocess, sys; from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[5]; sys.path.insert(0, str(ROOT))
from hornlab_search.search.gpulock import gpu_lock
from hornlab_search.system.boundarylab import dialect as d, link, speaker
runs = ROOT / "runs"; out = Path(sys.argv[1]); out.mkdir(exist_ok=True, parents=True)
def fib(n):
    i = np.arange(n); z = 1 - 2 * (i + .5) / n; r = np.sqrt(1 - z * z); p = np.pi * (3 - 5 ** .5) * i
    return np.c_[r * np.cos(p), r * np.sin(p), z]
sp = speaker.find(ROOT, "wrap051"); a = np.radians(np.arange(-180, 180.1, 2.5))
sets = {"arcs": np.vstack([np.c_[np.sin(a), 0 * a, np.cos(a)], np.c_[0 * a, np.sin(a), np.cos(a)]]), "own": np.load(sp.case_dir / "fields.npz")["balloon_dirs"], "s33": fib(3788), "s23": fib(7798)}
f = [1000., 2500., 3200., 4000.]
(out / "ask.json").write_text(json.dumps({"schema_version": 1, "frequencies_hz": f, "include_project_observations": False, "probes": [{"id": k, "points_m": (10 * v).tolist()} for k, v in sets.items()]}))
inst = link._read(link.folder(runs) / "install.json")
if not (out / "run/manifest.json").is_file():
    with gpu_lock("sphere check", runs, "refuse"):
        r = subprocess.run([inst["command"][0], "-m", "blab.cli", "project", "solve", str(runs / ".boundary_lab/r3/bare/wrap051/speaker.blab.json"), "--request", str(out / "ask.json"), "--backend", "beat_cuda", "--output", str(out / "run")], cwd=inst["cwd"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: raise SystemExit(r.stderr[-800:])
man = json.loads((out / "run/manifest.json").read_text()); got = {k: [] for k in sets}
for r in man["results"]:
    md = json.loads((out / "run" / r["metadata_file"]).read_text()); z = np.load(out / "run" / r["arrays_file"])
    for q in md["quantities"]:
        for k in sets:
            if k in (q["id"] + str(q.get("target_id"))).split(":")[-1]: got[k].append(z[q["key"]])
got = {k: np.conj(np.array(v)) for k, v in got.items()}; print({k: v.shape for k, v in got.items()}, man["excitation_port_ids"])
for i, port in enumerate(man["excitation_port_ids"]):
    own = got["own"][:, i]; lev = 20 * np.log10(np.sqrt((abs(got["arcs"][:, i]) ** 2).mean(1)))
    m = np.abs(got["arcs"][:, i, :145] - got["arcs"][:, i, :145][:, ::-1]); print(port, "level", np.round(lev, 1), "left-right gap on the horizontal arc %", np.round(100 * np.sqrt((m ** 2).mean(1)) / np.sqrt((abs(got["arcs"][:, i, :145]) ** 2).mean(1)), 2))
    for s in ("s33", "s23"):
        for sym in ("x", "off"):
            for n in (36, 50, 68):
                if d._n_unknowns(n, sym) * 1.2 > len(sets[s]): continue
                fit = d.SphereFit(n, sym, d._least_squares(d.harmonics(sets[s], n, sym), got[s][:, i].T), np.zeros(0))
                err = lambda k: np.round(100 * np.linalg.norm(fit.at(sets[k]) - got[k][:, i], axis=1) / np.linalg.norm(got[k][:, i], axis=1), 2)
                print("  ", s, sym, n, "own dirs %", err("own"), "arcs %", err("arcs"), flush=True)
