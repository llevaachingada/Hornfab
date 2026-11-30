"""Mirror directional-sculpt matched screens into ordinary run folders so the GUI lists them.

The directional runners write ``runs/<screen>/<case>/{mesh.msh,response.npz,metrics.json,result.json}``; the GUI
only lists folders with ``search.ndjson``/``run.json`` and ``designs/<hash>/``. Per source folder this makes
``runs/<started>-sculpt-<name>/`` with HARD LINKS to the case files plus run.json, search.ndjson, best.json and
config.yaml of its own (one row per case; design hash = mesh SHA256[:12]). Report-only sweeps (no J) get
``objective: null``. Nothing in the source folders changes; idempotent (re-run after new solves).

    .venv\\Scripts\\python.exe tools\\night_queue\\mirror_directional_screens.py
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "runs"
SOURCES = {
    "relief": "directional_sculpt_relief_screen_2026-11-28",
    "photo": "directional_sculpt_photo_throat_screen_2026-11-28_r1",
    "convergence": "directional_sculpt_convergence_screen_2026-11-28",
    "hfsweep": "directional_sculpt_hf_sweep_2026-11-28",
}
MARKER = "directional_mirror.json"


def _link(src: Path, dst: Path):
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def _metrics(dd: Path, r: dict):
    from hornlab_search.objective.replay import load_brief_context
    from hornlab_search.search.evaluate import metrics_from_response, metrics_to_json
    from hornlab_search.solve.cache import load_response
    resp = load_response(dd / "response.npz")
    m = metrics_from_response(resp, load_brief_context(Path(r["brief"])).target, mesh=None)
    (dd / "metrics.json").write_text(json.dumps(metrics_to_json(m)))


def mirror(tag: str, name: str) -> Path | None:
    src = RUNS / name
    cases = sorted(d for d in src.iterdir() if (d / "result.json").is_file()) if src.is_dir() else []
    results = [(d, json.loads((d / "result.json").read_text())) for d in cases]
    results = [(d, r) for d, r in results if r.get("status") == "ok"]
    if not results:
        return None
    started = min(r["started_utc"] for _, r in results)
    stamp = started.replace("-", "").replace(":", "").split(".")[0].replace("+0000", "")
    stamp = stamp[:15] + "Z" if not stamp.endswith("Z") else stamp
    dst = RUNS / f"{stamp}-sculpt-{tag}"
    (dst / "designs").mkdir(parents=True, exist_ok=True)
    rows, best = [], None
    for n, (d, r) in enumerate(sorted(results, key=lambda x: x[1]["started_utc"])):
        h = r["input_mesh_sha256"][:12]
        dd = dst / "designs" / h
        dd.mkdir(exist_ok=True)
        for f in ("mesh.msh", "response.npz", "metrics.json"):
            if (d / f).is_file():
                _link(d / f, dd / f)
        if not (dd / "metrics.json").exists():          # report-only sweeps: the GUI needs per-frequency metrics
            _metrics(dd, r)
        J = r.get("J_v11")
        params = {"case": r["case"], "source": str(d.relative_to(REPO)), "mesh_epw": r.get("mesh_epw"),
                  "throat_res_scale": r.get("throat_res_scale"), "tier": r.get("tier")}
        (dd / "design.json").write_text(json.dumps({"family": "DIRECTIONAL_SCULPT", "params": params}, indent=1))
        (dd / "status.json").write_text(json.dumps({"ok": True, "label": r["case"]}, indent=1))
        sol = r.get("solve_spec") or {}
        row = {"n": n, "mode": "screen", "key": f"{h}-{h}-{r['solve_hash']}", "design_hash": h, "mesh_hash": h,
               "solve_hash": r["solve_hash"], "family": "DIRECTIONAL_SCULPT", "label": r["case"], "params": params,
               "objective_version": 11, "objective": J, "terms": r.get("terms") or {}, "ok": J is not None,
               "error": "" if J is not None else "report-only HF sweep: no v11 J (open the design for polars)",
               "kind": "", "cached": False, "seconds": {"solve": r.get("solve_s"), "total": r.get("solve_s")},
               "n_dof": r["mesh_summary"].get("n_nodes_used"), "n_triangles": r["mesh_summary"].get("n_triangles"),
               "quadrants": "1", "symmetry_plane": "yz+xz", "freqs_hz": sol.get("freqs_hz")}
        rows.append(row)
        if J is not None and (best is None or J < best["objective"]):
            best = {"design_hash": h, "eval_no": n, "objective": J, "label": r["case"]}
    (dst / "search.ndjson").write_text("".join(json.dumps(x) + "\n" for x in rows))
    rj = {"backend": "beat_cuda", "command": f"directional matched screen ({name})", "mode": "screen",
          "started_utc": started, "budget": len(rows), "best": best, "algorithm": "matched_screen",
          "brief": results[0][1].get("brief"), "source_folder": str(src.relative_to(REPO))}
    (dst / "run.json").write_text(json.dumps(rj, indent=1))
    if best:
        (dst / "best.json").write_text(json.dumps(best, indent=1))
    (dst / "config.yaml").write_text(f"# mirror of runs/{name}; brief {rj['brief']}\n")
    (dst / MARKER).write_text(json.dumps({"source": name, "cases": [r["case"] for _, r in results]}, indent=1))
    return dst


if __name__ == "__main__":
    for tag, name in SOURCES.items():
        print(tag, mirror(tag, name))
