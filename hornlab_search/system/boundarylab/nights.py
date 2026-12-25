"""The best horns of the last night, waiting in Boundary Lab with their plots drawn. Nothing is solved again.

    python -m hornlab_search.system.boundarylab.link night <runs folder> [<date the night began on>]

One command for the end of a night. It writes five files to ``runs/.boundary_lab/nights/<date>/`` and a list the panel reads. Run by hand it
does the same for the newest night on disk, or for the one that is named. A night is the stretch from noon to noon on this computer's clock. Its horns are only ranked
against each other when goal, score version and search score are the same: the largest such group of the night is used.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from ... import config as config_mod
from ...search import evaluate as ev_mod
from ...search import rundir
from ...solve.cache import load_response
from . import dialect, link, library
from .speaker import AIR_BL

BEST = 5


def night_of(stamp: str) -> str:
    """The date a night began on, for a UTC time stamp: anything up to noon belongs to the evening before."""
    when = dt.datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone()
    return (when - dt.timedelta(hours=12)).date().isoformat()


def pick(runs: Path, best: int = BEST, only: str | None = None) -> tuple[str, list[dict]]:
    """(night, its best horns) for the newest finished night with at least ``best`` horns that can be ranked together."""
    from ...gui import data
    nights = defaultdict(lambda: defaultdict(list))
    for s in data.list_runs(runs):
        if not s.get("best_hash") or not (s.get("last") or s.get("started")) or str(s.get("name") or "").endswith(" in Boundary Lab"):
            continue
        same = (s.get("brief"), s.get("objective_version"), s.get("fitness"))
        nights[night_of(s.get("last") or s["started"])][same].append(s)
    now = dt.datetime.now().astimezone()
    tonight = (now - dt.timedelta(hours=12)).date().isoformat()
    for night in sorted(nights if only is None else {only} & set(nights), reverse=True):
        if any(s.get("active") for group in nights[night].values() for s in group) and night == tonight:
            continue                                       # still running
        for _same, group in sorted(nights[night].items(), key=lambda kv: -sum(s.get("n_ok") or 0 for s in kv[1])):
            found = {}
            for s in group:
                run_dir = data._resolve_run(runs, s["id"])
                for r in ev_mod.read_ndjson(run_dir / "search.ndjson"):
                    h = r.get("design_hash")
                    if r.get("ok") and h and r.get("objective") is not None and (h not in found or r["objective"] < found[h]["score"]) \
                            and (run_dir / "designs" / h / "response.npz").is_file():
                        found[h] = {"run": s["id"], "design": h, "score": float(r["objective"]), "name": s.get("name") or h, "dir": run_dir}
            rows = []
            for row in sorted(found.values(), key=lambda x: x["score"]):
                try:
                    row["recipe"] = link.recipe(row["dir"], row["run"], row["design"])
                    row["solve"] = _solve(row["dir"], row["design"])
                except (link.LinkRefusal, ValueError, KeyError, OSError):
                    continue                               # solved in a way the link can't pass on
                rows.append(row)
                if len(rows) == best:
                    return night, rows
    raise link.LinkRefusal(f"No night on this computer has {best} horns that can be ranked together and shown in Boundary Lab.")


def _solve(run_dir: Path, design: str) -> dict:
    """One stored solve in Boundary Lab's terms."""
    r = load_response(run_dir / "designs" / design / "response.npz")
    if r.p_h is None or r.p_v is None or r.p_balloon is None or r.z_throat is None:
        raise ValueError("this solve kept no phase")
    cfg, rho = config_mod.load_config(run_dir / "config.yaml"), AIR_BL[0]
    area = {"xy": 4.0, "x": 2.0, "off": 1.0}[link._symmetry(cfg.mesh.quadrants)] * link.mshio.read_msh(run_dir / "designs" / design / "mesh.msh").tag_areas()[2]
    return {"f": np.asarray(r.freqs_hz, float), "angles": np.asarray(r.h_angles_deg, float), "dirs": np.asarray(r.balloon_dirs, float),
            "h": dialect.pressure_to_bl(r.p_h, r.freqs_hz, rho), "v": dialect.pressure_to_bl(r.p_v, r.freqs_hz, rho),
            "sphere": dialect.pressure_to_bl(r.p_balloon, r.freqs_hz, rho), "impedance": dialect.impedance_to_bl(r.z_throat, area, rho),
            "distance_m": float(cfg.solve.distance_m)}


def tab(rec: dict) -> dict:
    """The one-horn project of a recipe, as runner_tabs.py wants it."""
    s, h, g = rec["solve"], rec["horn"], rec["goal"]
    return {"id": link.uuid.uuid4().hex[:12], "name": "HornFab horn", "provider_id": link.PROVIDER_ID, "translation_mm": [0, 0, 0],
            "source": {**rec, "stored_knobs": rec["knobs"], "own_goal": g, "solved": {"score": h["score"], "goal": g["name"], "version": g["version"]}}}, {
        "freq_min_hz": s["min_hz"], "freq_max_hz": s["max_hz"], "freq_count": s["count"], "polar_angle_step_deg": s["angle_step_deg"],
        "polar_observation_distance_m": s["distance_m"], "spherical_sampling_enabled": True, "balloon_angle_precision_deg": s["sphere_step_deg"],
        "normalized_channel_correction": False, "horizontal_normalization_angle": 0.0, "vertical_normalization_angle": 0.0}


def feed(runs: Path, best: int = BEST, only: str | None = None) -> dict:
    installed = link._read(link.folder(runs) / "install.json")
    if not installed:
        raise link.LinkRefusal("Boundary Lab isn't connected yet. Run the plugin installer first.")
    night, rows = pick(Path(runs), best, only)
    out = link.folder(runs) / "nights" / night
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
        jobs = []
        for i, row in enumerate(rows):
            solve, first = Path(tmp) / f"{i}.npz", tab(row["recipe"])
            np.savez(solve, **row["solve"])
            jobs.append({"solve": str(solve), "out": str(out / f"{i + 1}_{row['design']}.blab"), "engine": "solved overnight by HornFab's own engine",
                         "spec": {"out": str(Path(tmp) / f"{i}" / "p.blab.json"), "folder": str(Path(tmp) / f"{i}" / "parts"), "plugins": str(Path(installed["plugin"]).parent),
                                  "tabs": [first[0]], "channels": {"horn": {"voltage_v": 2.83, "level_db": 0.0, "polarity": 1, "delay_ms": 0.0, "hpf": None, "lpf": None, "peq": []}},
                                  "component_channels": {}, "preferences": first[1]}})
        (Path(tmp) / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
        done = subprocess.run([installed["command"][0], str(Path(__file__).with_name("runner_results.py")), str(Path(tmp) / "jobs.json")], cwd=installed["cwd"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = next((x for x in done.stdout.splitlines() if x.startswith("ANSWER ")), None)
    if line is None:
        raise RuntimeError((done.stderr or done.stdout).strip()[-800:])
    answers, listed = json.loads(line[7:]), []
    for row, got in zip(rows, answers):
        if not got["ok"]:
            print(f"{row['name']}: {got['message']}\n{got.get('trace', '')}")
            continue
        library.draw_horn((row["dir"] / "designs" / row["design"] / "mesh.msh", library.pictures(runs) / f"{row['design']}.png"))
        listed.append({"file": got["out"], "run": row["run"], "design": row["design"], "name": row["name"], "score": row["score"],
                       "goal": row["recipe"]["goal"]["name"], "version": row["recipe"]["goal"]["version"]})
    answer = {"ok": bool(listed), "night": night, "written_utc": rundir.utc_now(), "horns": listed}
    rundir.write_json_atomic(link.folder(runs) / "nights" / "latest.json", answer)
    return answer
