"""WP5: both engines, same mesh files, same sitting, one job at a time under HornFab's GPU lock. Measures, changes nothing.

usage (HornFab's Python, from the repo root):  run_gpu_test.py ENGINE_PYTHON OUT_FOLDER [case ...]
Every engine and case gets its own process inside tools/bench/run_with_memwatch.py. It stops by itself after one hour of card time.
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from hornlab_search import config as config_mod  # noqa: E402
from hornlab_search.compare import mshio  # noqa: E402
from hornlab_search.search.gpulock import gpu_lock  # noqa: E402
from hornlab_search.solve.base import arc_angles_deg, balloon_dirs_from_angles, balloon_grid_shape, spl_from_pressure  # noqa: E402
from hornlab_search.system.boundarylab import dialect, link  # noqa: E402
from hornlab_search.types import Design, Response  # noqa: E402

RUNS = ROOT / "runs"
BUDGET_S = 3600.0
HORNS = {"campaign": ("20261211T144842Z-screen-f95f7c", "e914a2d42736"), "osse": ("20261209T224740Z-screen-e3f217", "8ba7846b4d70"),
         "morph": ("20261028T200311Z-screen-8001a6", "c558c5e25df7")}
THREE = [1000.0, 4000.0, 8000.0]
WIDTH_LINE, BEAM_LINE, SCORE_LINE, TIME_LINE = 1.0, 0.2, 0.01, 1.15


def stored(name):
    run, h = HORNS[name]
    return RUNS / run, h, RUNS / run / "designs" / h / "mesh.msh"


def cases(out):
    ring = out / "osse_full.msh"
    mshio.write_msh(mshio.mirror_to_full(mshio.read_msh(stored("osse")[2]), "1"), ring)
    three = {"freqs": THREE, "repeats": 1, "distance_m": 10.0, "grid": [16, 32]}
    yield "typical", {"mesh": str(stored("osse")[2]), "symmetry": "xy", **three}
    yield "mid", {"mesh": str(stored("campaign")[2]), "symmetry": "xy", **three}
    yield "known 8919", {"mesh": str(RUNS / "ceiling_m6.72_t3.36/mesh.msh"), "symmetry": "xy", **three}
    yield "ceiling 15878", {"mesh": str(RUNS / "ceiling_m5.03_t2.515/mesh.msh"), "symmetry": "xy", **three}
    yield "ceiling 20152", {"mesh": str(RUNS / "ceiling_m4.46_t2.23/mesh.msh"), "symmetry": "xy", **three}
    yield "full ring", {"mesh": str(ring), "symmetry": "off", **three}
    for name in HORNS:
        run, _h, mesh = stored(name)
        cfg = config_mod.load_config(run / "config.yaml")
        yield "score " + name, {"mesh": str(mesh), "symmetry": "xy", "freqs": list(config_mod.mode_freqs("screen", cfg)), "repeats": 1,
                                "distance_m": float(cfg.solve.distance_m), "warm": [1000.0],
                                "grid": list(balloon_grid_shape(cfg.solve.balloon_points("screen")))}
    yield "killed", {"mesh": str(stored("osse")[2]), "symmetry": "xy", "freqs": [1000.0], "repeats": 1, "distance_m": 10.0, "grid": [16, 32],
                     "kill": True}


def memory():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
    return int(out.split()[0])


def settle(before, seconds=20):
    end = time.time() + seconds
    while time.time() < end and memory() > before + 60:
        time.sleep(1)
    return memory()


def measure(python, script, case_path, npz):
    before, t0 = memory(), time.time()
    rec = npz.with_suffix(".mem.json")
    done = subprocess.run([sys.executable, str(ROOT / "tools/bench/run_with_memwatch.py"), "--out", str(rec), "--", str(python), str(HERE / script),
                           str(case_path), str(npz)], capture_output=True, text=True, cwd=ROOT)
    spent = time.time() - t0
    line = next((x for x in done.stdout.splitlines() if x.startswith("RESULT ")), None)
    npz.with_suffix(".log").write_text(done.stdout + "\n--- stderr\n" + done.stderr, encoding="utf-8")
    mem = json.loads(rec.read_text(encoding="utf-8")) if rec.is_file() else {}
    return {"ok": bool(line) and npz.is_file(), "said": json.loads(line[7:]) if line else (done.stdout + done.stderr)[-600:], "wall_s": round(spent, 1),
            "before_mib": before, "after_mib": settle(before), "peak_mib": mem.get("dedicated_peak_mib"), "shared_mib": mem.get("shared_peak_mib"),
            "spilled": mem.get("spilled")}


def width(level, angles):
    """Full -6 dB width of one cut, relative to on axis, by straight lines between samples; NaN when it never drops that far."""
    mid = len(angles) // 2
    rel = level - level[mid]

    def side(step):
        i = mid
        while 0 <= i + step < len(angles):
            if rel[i + step] <= -6.0:
                a, b = rel[i], rel[i + step]
                return abs(angles[i] + (angles[i + step] - angles[i]) * (a + 6.0) / (a - b))
            i += step
        return np.nan
    return side(1) + side(-1)


def compare(ours, theirs):
    angles, got = arc_angles_deg(73), {}
    for k, name in (("h", "horizontal"), ("v", "vertical"), ("b", "sphere")):
        a, b = (20 * np.log10(np.abs(x[k]) + 1e-30) for x in (ours, theirs))
        loud = a > a.max(1, keepdims=True) - 20.0
        got[name + "_db"], got[name + "_loud_db"] = float(np.abs(a - b).max()), float(np.abs(a - b)[loud].max())
        if k != "b":
            gap = [abs(width(x, angles) - width(y, angles)) for x, y in zip(a, b)]
            got[name + "_width_deg"] = float(np.nanmax(gap)) if np.isfinite(gap).any() else None
    return got


def scored(name, z, theirs, folder):
    """HornFab's own scoring on one engine's answer, the way the link files a delivered solve."""
    run, h, mesh = stored(name)
    cfg, d = config_mod.load_config(run / "config.yaml"), json.loads((run / "designs" / h / "design.json").read_text(encoding="utf-8"))
    ang = arc_angles_deg(73)
    nt, nph = balloon_grid_shape(cfg.solve.balloon_points("screen"))
    th, ph = np.meshgrid(np.linspace(0, 180, nt), np.arange(nph) * 360 / nph, indexing="ij")
    if theirs:
        area = 4.0 * mshio.read_msh(mesh).tag_areas()[2]            # the whole throat, from its quarter
        load = z["z_n_s_per_m"] / (dialect.RHO_AIR * dialect.C_AIR * area)
    else:
        load = z["z"]
    resp = Response(np.asarray(z["f"], float), ang, ang.copy(), spl_from_pressure(z["h"]), spl_from_pressure(z["v"]),
                    balloon_dirs_from_angles(th.ravel(), ph.ravel()), spl_from_pressure(z["b"]), load, z["h"], z["v"], z["b"], "boundary_lab", None,
                    {"balloon_grid": [nt, nph], "distance_m": float(cfg.solve.distance_m)})
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        ev, _n = link._score(Design(d["family"], d["params"]), cfg, resp, Path(tmp), link._sha256(mesh), "xy", 0.0)
    if ev.error:
        raise RuntimeError(ev.error)
    return float(ev.objective)


def main():
    python, out, only = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), set(sys.argv[3:])
    out.mkdir(parents=True, exist_ok=True)
    table, used = out / "table.json", 0.0
    rows = json.loads(table.read_text(encoding="utf-8")) if table.is_file() else {}
    used = sum(r[s]["wall_s"] for r in rows.values() for s in ("ours", "theirs") if s in r)
    with gpu_lock("wp5 engine test", RUNS, "refuse"):
        for name, case in cases(out):
            if (only and name not in only) or (not only and name in rows):
                continue
            path = out / (name.replace(" ", "_") + ".json")
            path.write_text(json.dumps(case), encoding="utf-8")
            row = {}
            for side, exe, script in (("ours", sys.executable, "ours.py"), ("theirs", python, "theirs.py")):
                if case.get("kill") and side == "ours":
                    continue
                if used > BUDGET_S:
                    print("One hour of card time is used. Stopping here.", flush=True)
                    return 2
                row[side] = measure(exe, script, path, out / f"{path.stem}.{side}.npz")
                used += row[side]["wall_s"]
                print(f"{name:14s} {side:6s} {json.dumps(row[side])[:420]}", flush=True)
            if "ours" in row and row["ours"]["ok"] and row["theirs"]["ok"]:
                a, b = (np.load(out / f"{path.stem}.{s}.npz") for s in ("ours", "theirs"))
                row["gap"] = compare(a, b)
                row["time_ratio"] = float(np.sum(b["seconds"]) / np.sum(a["seconds"]))
                if name.startswith("score "):
                    horn = name.split()[1]
                    row["score_ours"], row["score_theirs"] = scored(horn, a, False, out), scored(horn, b, True, out)
                print(f"{name:14s} {json.dumps({k: v for k, v in row.items() if k not in ('ours', 'theirs')})}", flush=True)
            rows[name] = row
            table.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"card time used {used:.0f} s of {BUDGET_S:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
