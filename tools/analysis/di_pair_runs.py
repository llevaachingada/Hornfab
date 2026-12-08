"""Run saved Design Intelligence experiment arms one at a time, then measure each knob's effect.

    .venv\\Scripts\\python.exe tools/analysis/di_pair_runs.py --arms <arms.json> --out <run folder> run
    .venv\\Scripts\\python.exe tools/analysis/di_pair_runs.py --arms <arms.json> --out <run folder> report

``run`` uses the GPU: one screen solve at a time, stopping if the GPU lock is held. An arm that is
already solved is skipped, so it can be restarted. ``report`` is CPU only and compares every
treatment with its parent's fresh control, never with an archived solve at another fidelity.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
#: Rulebook resolution floors. A smaller change is reported as "no measurable effect".
WIDTH_FLOOR_DEG, LOAD_FLOOR = 1.0, 0.02


def response_of(folder: Path, design_hash: str) -> Path | None:
    hits = [p for p in folder.rglob("response.npz") if design_hash.startswith(p.parent.name) or p.parent.name == design_hash]
    return max(hits, key=lambda p: p.stat().st_mtime) if hits else None


def band_mean(features: dict, name: str, band) -> tuple[float | None, set[float]]:
    """Log-frequency-neutral mean over stored points in ``band``; censored widths are left out."""
    values = features.get(name)
    if not values:
        return None, set()
    cens = features.get(f"{name}_cens") or [0.0] * len(values)
    used = {f: v for f, v, c in zip(features["freqs"], values, cens)
            if band[0] - 1e-6 <= f <= band[1] + 1e-6 and v is not None and not c}
    return (sum(used.values()) / len(used) if used else None), set(used)


def effect(control: dict, treated: dict, name: str, band, floor: float) -> dict:
    """Change in the band mean over exactly the frequencies both solves support."""
    if control["conv_key"] != treated["conv_key"] or control["freqs"] != treated["freqs"]:
        return {"status": "not_comparable", "reason": "frequency grid or source convention differs"}
    both = band_mean(control, name, band)[1] & band_mean(treated, name, band)[1]
    if not both:
        return {"status": "no_supported_points"}
    pick = lambda d: sum(v for f, v in zip(d["freqs"], d[name]) if f in both) / len(both)  # noqa: E731
    a, b = pick(control), pick(treated)
    return {"status": "measured" if abs(b - a) >= floor else "no_measurable_effect", "points": len(both),
            "control": round(a, 3), "treated": round(b, 3), "change": round(b - a, 3)}


def run(arms: list[dict], out: Path) -> int:
    env = {**os.environ, "HORNLAB_GPU_LOCK": "refuse"}
    todo = [a for a in arms if a["run"]]
    for n, a in enumerate(todo, 1):
        folder, label = out / Path(a["config"]).stem, f"[{n}/{len(todo)}] {a['knob']} {a['role']} {a['dose']:+g}"
        if response_of(folder, a["hash"]):
            print(f"{label}: already solved", flush=True)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "job.log").open("w", encoding="utf-8") as log:
            rc = subprocess.run([sys.executable, "-m", "hornlab_search.cli", "run", "--config", a["config"], "--mode", "screen",
                                 "--runs-dir", str(folder), "--cache-dir", str(out / "cache")],
                                cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        print(f"{label}: {'ok' if rc == 0 else f'FAILED (exit {rc}), see ' + str(folder / 'job.log')}", flush=True)
        if rc == 3:
            print("The GPU is busy. Run this again when it is free.", flush=True)
            return 3
    return 0


def report(arms: list[dict], out: Path) -> dict:
    from hornlab_search.explorer.features import derive
    def load(a):
        path = response_of(out / Path(a["config"]).stem, a["hash"])
        return derive(path) if path else {"status": "not_solved"}
    controls = {a["parent"]: load(a) for a in arms if a["role"] == "same_route_control" and a["run"]}
    rows = []
    for a in arms:
        if a["role"] != "treatment":
            continue
        control, treated = controls[a["parent"]], load(a)
        row = {"parent": a["parent"].rsplit("/", 1)[1], "knob": a["knob"], "dose": a["dose"], "design": a["hash"]}
        if control.get("status") != "ok" or treated.get("status") != "ok":
            rows.append({**row, "status": f"control {control.get('status')}, treatment {treated.get('status')}"})
            continue
        band, plane = a["primary"]["band_hz"], a["primary"]["plane"]
        other = {"h": "v", "v": "h"}[plane]
        lo = (a["goal_band"] or band)[0]
        rows.append({**row, "band_hz": band, "plane": plane,
                     "primary": effect(control, treated, f"ml_{plane}", band, WIDTH_FLOOR_DEG),
                     "other_plane": effect(control, treated, f"ml_{other}", band, WIDTH_FLOOR_DEG),
                     "loading": effect(control, treated, "re_z", [lo, 2 * lo], LOAD_FLOOR)})
    return {"schema": "hornlab-di-pairs-v1", "fidelity": "screen", "remesh_noise": "not measured", "review": "unreviewed",
            "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arms", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("action", choices=("run", "report"))
    a = ap.parse_args(argv)
    arms, out = json.loads(a.arms.read_text(encoding="utf-8")), a.out.resolve()
    if any(not math.isfinite(float(x["dose"])) for x in arms):
        raise SystemExit("arms file holds a non-finite dose")
    if a.action == "run":
        return run(arms, out)
    result = report(arms, out)
    target = a.arms.with_name("results.json")
    target.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    for r in result["rows"]:
        show = lambda e: f"{e['change']:+.2f}" + ("" if e["status"] == "measured" else " (too small)") if "change" in e else e["status"]  # noqa: E731
        print(f"{r['parent']} {r['knob']} {r['dose']:+g}: " + (r["status"] if "status" in r else
              f"{r['plane'].upper()} width {show(r['primary'])} deg, other plane {show(r['other_plane'])} deg, loading {show(r['loading'])}"))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
