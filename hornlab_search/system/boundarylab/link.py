"""The link: a horn goes from HornFab into Boundary Lab's window, its solve comes back scored and filed.

Contract: ``docs/guides/BOUNDARY_LAB_LINK.md``. The two programs share one folder, ``runs/.boundary_lab/``, and nothing
else: no port, no import in either direction. The plugin in ``integrations/boundary_lab/hornfab`` reads and writes that
folder and runs this module in HornFab's own Python for anything that needs HornFab:

    python -m hornlab_search.system.boundarylab.link mesh <folder>      folder/recipe.json -> meshes + built.json
    python -m hornlab_search.system.boundarylab.link file <solve.json>  a finished solve   -> score, filed as a run
    python -m hornlab_search.system.boundarylab.link library <folder>   -> the horns, horn types and goals to pick from
    python -m hornlab_search.system.boundarylab.link horn <folder>      folder/ask.json    -> the recipe of the one picked
    python -m hornlab_search.system.boundarylab.link night <runs>       the newest night   -> its best horns as files with plots

A solve is scored by ``search.evaluate`` itself. Boundary Lab only takes the solver's place (:class:`_Delivered`), so there
is no second copy of the scoring, the gates or the run format, and it refuses to answer for any mesh it did not solve.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from pathlib import Path

import numpy as np
import yaml

from ... import config as config_mod
from ...compare import mshio
from ...constants import C_AIR
from ...design import families
from ...design.generated import GENERATOR_ERROR_KEY
from ...design.space import DesignSpace
from ...mesh.build import MeshConsistencyError, build_mesh
from ...objective.scalar import PENALTY_FAILED
from ...search import evaluate as ev_mod
from ...search import rundir
from ...search.home_fitness import UNMEASURED_FITNESS
from ...search.links import apply_links
from ...solve.base import arc_angles_deg, balloon_dirs_from_angles, balloon_grid_shape, spl_from_pressure
from ...solve.cache import load_response
from ...types import Design, Response, SolveOutcome
from . import dialect

PROTOCOL = 2
#: Recipes of these versions are still understood, so a project saved by an older panel opens. Version 2 added the goal.
READS = (1, 2)
FOLDER = ".boundary_lab"
BACKEND = "boundary_lab"
PROVIDER_ID = "hornfab.link"
#: Two frequency lists name the same frequency when they agree to this fraction (Boundary Lab stores float32).
FREQ_TOL = 2e-3
#: A re-score of the stored horn on fewer points that moves less than this leaves the two scores in one ranking.
SCORE_TOL = 5e-3


class LinkRefusal(ValueError):
    """Something the person in front of Boundary Lab can fix. The message is shown to them as it is."""


def folder(runs) -> Path:
    return Path(runs) / FOLDER


def _read(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ horn out


_WORDS = {"h": "horizontal", "v": "vertical", "d": "diagonal", "profileH": "horizontal curve", "profileV": "vertical curve", "mouthAngleDeg": "mouth angle",
          "icw": "rollback", "seed": "", "tmax": "extent"}
_UNITS = {"deg": "°", "mm": "mm", "hz": "Hz"}


def _spelled(knob: str) -> tuple[str, str]:
    """(words, unit) from a knob's own name, for the ones the catalogue has no words for: g_angle_h_deg -> Angle horizontal, °."""
    parts = [w for w in re.sub(r"points\.(\d+)\.1$", r"point_\1_width", knob).replace(".", "_").split("_") if w and w != "g"]
    unit = _UNITS.get(parts[-1].lower(), "") if len(parts) > 1 else ""
    words = " ".join(x for w in (parts[:-1] if unit else parts) if (x := _WORDS.get(w, w)))
    return words[:1].upper() + words[1:], unit


def _labels(family: str, knobs: dict) -> tuple[str | None, dict]:
    """(horn type in words, knob -> (label, unit)) from the parameter catalogue the GUI already ships."""
    cat = _read(Path(__file__).resolve().parents[2] / "gui" / "static" / "param-catalog.v1.json", {}) or {}
    kin = [t for t in (cat.get("typologies") or {}).values() if t.get("family") == family]
    fits = [t for t in kin if {k["knob"] for k in t.get("knobs", [])} >= set(knobs)]
    fits = [t for t in fits if not str(t.get("description") or "").startswith("Config present in")] or fits
    best = min(fits, key=lambda t: len(t["knobs"]), default=None)
    names = {k: _spelled(k) for k in knobs}
    if not knobs:                                          # nothing to tell one type from another by
        return None, names
    for k in (k for t in [*kin, *([best] if best else [])] for k in t.get("knobs", [])):       # the best fit has the last word
        if k["knob"] in names:
            names[k["knob"]] = (_plain(k["label"]) or names[k["knob"]][0], {"deg": "°"}.get(k.get("unit"), k.get("unit") or ""))
    from .library import NAMES
    return NAMES.get((best or {}).get("name")), names


def _plain(label: str) -> str:
    """A catalogue label as a person reads it, or "" when it only makes sense to someone who has the file open."""
    if "[" in label or "here" in label.split() or label.startswith(("Present but", "Alias into")):
        return ""
    for a, b in ((" (rows)", ""), (" in this config", ""), ("H-plane ", "Horizontal "), ("V-plane ", "Vertical "), ("Labeled ", ""), ("Verified ", ""),
                 ("Searched ", ""), ("Inferred ", ""), ("Reconstructed ", ""), ("Utility comparison ", ""), ("Native ", ""), ("Diagnostic-out ", ""), ("Rows ", "")):
        label = label.replace(a, b)
    return label[:1].upper() + label[1:]


def _load_cfg(text: str):
    with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
        p = Path(tmp) / "config.yaml"
        p.write_text(text, encoding="utf-8")
        return config_mod.load_config(p)


def _same_physics(cfg) -> None:
    """Refuse, by name, the solver settings Boundary Lab would silently leave out: it would be another horn's sound."""
    s = cfg.solve
    odd = [name for name, on in (("a throat that moves as a stiff piston", s.source_motion != "normal"),
                                 ("a throat that is louder in the middle", bool(s.source_profile_alpha)),
                                 ("the close-surface correction", bool(s.near_correction))) if on]
    if odd:
        raise LinkRefusal(f"This horn's run was solved with {' and '.join(odd)}. The link can't pass that to Boundary Lab yet, "
                          "and without it the two solves would not be the same test.")


def horn_of(recipe: dict):
    """(design, config, space) for a recipe, built the way a search builds it: sliders, links, then the throat rule."""
    if recipe.get("protocol") not in READS:
        raise LinkRefusal("The HornFab plugin and the HornFab app are from different versions. Run the plugin installer "
                          "again, then restart Boundary Lab.")
    if not recipe.get("family"):
        raise LinkRefusal("No horn yet. Press Open in Boundary Lab on a horn in the HornFab app.")
    cfg = _load_cfg(recipe["config"])
    _same_physics(cfg)
    space = DesignSpace.from_config(cfg)
    knobs, params = recipe.get("knobs") or {}, recipe["params"]
    if cfg.generator and recipe.get("sliders"):
        design = space.design_from_knobs(space.apply_knob_links({**space.seed_knobs, **knobs}))
        why = design.params.get(GENERATOR_ERROR_KEY)
        if why:
            raise LinkRefusal(f"That shape is not a horn HornFab can build: {str(why).split(': ', 1)[-1]}")
    else:
        params = copy.deepcopy(params)
        for s in recipe.get("sliders") or []:
            v = float(knobs[s["key"]])
            whole = isinstance(families.param_get(recipe["family"], params, s["key"]), int)
            families.param_set(recipe["family"], params, s["key"], int(round(v)) if whole else v)
        design = Design(recipe["family"], params)
    return ev_mod._derive_throat_coupling(apply_links(design, space, cfg), cfg), cfg, space


def frequency_plan(freqs_hz, band_lo_hz: float) -> dict:
    """Boundary Lab's evenly spaced list (lowest, highest, count) that lands on a run's own frequencies.

    Points below the scored band are given up first, because the score does not read them. ``exact`` is False when no
    list of reasonable length lands on all scored points; the plan is then just as dense over the same range.
    """
    f = np.asarray(sorted(freqs_hz), dtype=float)
    first_scored = int(np.searchsorted(f, float(band_lo_hz) * (1.0 - FREQ_TOL)))
    for i in range(min(first_scored, len(f) - 2) + 1):
        want, lo, hi = f[i:], int(round(f[i])), int(round(f[-1]))
        for n in range(max(3, len(want)), 2 * len(want) + 8):
            grid = np.geomspace(lo, hi, n)
            if all(np.min(np.abs(grid / x - 1.0)) < FREQ_TOL for x in want):
                return {"min_hz": lo, "max_hz": hi, "count": n, "exact": True}
    return {"min_hz": int(round(f[0])), "max_hz": int(round(f[-1])), "count": max(3, len(f)), "exact": False}


def _rows(run_dir: Path) -> list[dict]:
    return ev_mod.read_ndjson(run_dir / "search.ndjson")


def run_folder(runs, run_id: str, design_hash: str) -> Path:
    """The folder of a run named by a project or the panel. Those can come from anyone, so the name must be a plain one."""
    if not re.fullmatch(r"[\w.+~-]+", str(run_id)) or ".." in str(run_id) or not re.fullmatch(r"[0-9a-f]{12}", str(design_hash)):
        raise LinkRefusal("This project does not name a HornFab run.")
    return Path(runs).joinpath(*str(run_id).split("~"))


def recipe(run_dir: Path, run_id: str, design_hash: str) -> dict:
    """Everything the panel needs to draw, change and solve one stored horn."""
    run_dir = Path(run_dir)
    stored = _read(run_dir / "designs" / design_hash / "design.json")
    if not isinstance(stored, dict):
        raise FileNotFoundError(f"run {run_id} has no design {design_hash}")
    text = (run_dir / "config.yaml").read_text(encoding="utf-8")
    cfg = _load_cfg(text)
    row = min((r for r in _rows(run_dir) if r.get("design_hash") == design_hash and r.get("ok")),
              key=lambda r: r["objective"], default={})
    family, params = stored["family"], stored["params"]
    grid = params.get("grid") if isinstance(params.get("grid"), dict) else {}
    knobs = (stored.get("generator") or row.get("generator") or {}).get("knobs") or grid.get("knobs") or {}
    return recipe_of(cfg, text, family, params, knobs, {"run": run_id, "design": design_hash, "name": cfg.name, "score": row.get("objective")},
                     row.get("bbox_m"))


def recipe_of(cfg, text: str, family: str, params: dict, knobs: dict, horn: dict, bbox_m=None) -> dict:
    """The recipe itself, for a stored horn or for a horn type's starting shape (``horn["run"]`` is then empty)."""
    if ev_mod.meh_block_of(cfg) is not None or ev_mod.band_split_of(cfg) is not None:
        raise LinkRefusal("This horn is fed by several drivers or solved on several meshes. The link handles one driver "
                          "and one mesh for now.")
    _same_physics(cfg)
    moving = {k: b for k, b in cfg.bounds_raw.items() if b.get("search", True) and float(b["hi"]) > float(b["lo"])}
    if not cfg.generator:
        knobs = {k: families.param_get(family, params, k) for k in moving}
    knobs = {k: v for k, v in knobs.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    kind, names = _labels(family, knobs)
    sliders = [{"key": k, "label": names[k][0], "unit": names[k][1],
                "lo": float(b["lo"]), "hi": float(b["hi"])} for k, b in moving.items() if k in knobs]
    spec = config_mod.mesh_spec("screen", cfg)
    out = {"protocol": PROTOCOL, "family": family, "params": params, "knobs": knobs, "sliders": sliders, "config": text,
           "horn": {"type": kind or cfg.name, **horn, "objective_version": cfg.objective_version},
           "goal": {"id": "", "name": _goal_of(cfg), "version": cfg.objective_version, "own": True},
           "good_to_hz": spec.f_max_hz}
    if cfg.generator and sliders:
        # Moving a slider rebuilds the horn from its sliders, so they must give back this exact horn first.
        try:
            same = horn_of(out)[0].hash() == horn["design"] or not horn["run"]
        except (LinkRefusal, ValueError):
            same = False
        if not same:
            out["sliders"] = []
            out["locked"] = "Made with an older recipe, so its shape is locked here. It can still be solved."
    if not out["sliders"] and "locked" not in out:
        out["locked"] = "This run had no free dimensions, so there is nothing to slide."
    box = np.abs(np.asarray(bbox_m or [0.35, 0.35, 0.35], dtype=float))
    out["solve"] = solve_plan(cfg, float(np.linalg.norm(np.maximum(box[:3], box[3:]) if box.size == 6 else box)))
    return out


def solve_plan(cfg, radius_m: float | None) -> dict:
    """What Boundary Lab has to be set to for this horn's own test. ``radius_m`` is the horn's farthest corner."""
    freqs, radius_m = config_mod.mode_freqs("screen", cfg), float(radius_m or 0.61)
    # The largest arc step that still contains every one of HornFab's own angles.
    return {**frequency_plan(freqs, float(cfg.target_raw.get("band_lo_hz") or 0.0)),
            "angle_step_deg": 180.0 / (int(cfg.solve.angle_count) - 1), "distance_m": float(cfg.solve.distance_m), "size_m": radius_m,
            "sphere_step_deg": dialect.sphere_step_deg(radius_m, max(freqs), _symmetry(cfg.mesh.quadrants))}


def _goal_of(cfg) -> str:
    """The run's own goal in words, from its numbers."""
    from .library import goal_words
    brief = (cfg.raw or {}).get("brief") or {}
    return goal_words({"target": cfg.target_raw, "envelope": brief.get("envelope")})


def _symmetry(quadrants: str) -> str:
    try:
        return dialect.blab_symmetry(quadrants)
    except ValueError:
        return "off"                    # top-bottom mirror only: Boundary Lab has no such mode, so it gets the full horn


def starter_project(rec: dict) -> dict:
    """A ``.blab.json`` that opens with this horn and the solve settings its run used. The panel draws it on opening."""
    s, doc = rec["solve"], uuid.uuid4().hex[:12]
    return {
        "schema_version": 10, "active_generator_document_id": doc, "imported_meshes": [],
        "generator_documents": [{"id": doc, "name": "HornFab horn", "provider_id": PROVIDER_ID,
                                 "provider_schema_version": 1, "source": {**rec, "draw_on_open": True},
                                 "mesh_enabled": True, "mesh_scale_factor": 1.0, "mesh_translation_mm": [0, 0, 0],
                                 "artifact": None}],
        "stitch_exterior_meshes": False,
        "symmetry": "off",                       # the plugin sets the horn's own; only "off" lets every mesh in first
        "project_preferences": {
            "freq_min_hz": s["min_hz"], "freq_max_hz": s["max_hz"], "freq_count": s["count"],
            "polar_angle_step_deg": s["angle_step_deg"], "polar_observation_distance_m": s["distance_m"],
            "spherical_sampling_enabled": True, "balloon_angle_precision_deg": s["sphere_step_deg"]},
    }


# ------------------------------------------------------------------ the mesh


def _write_full(mesh_path: Path, quadrants: str, out: Path) -> Path:
    mshio.write_msh(mshio.mirror_to_full(mshio.read_msh(mesh_path), quadrants), out)
    return out


def build(rec: dict, out: Path) -> dict:
    """Draw the horn: ``reduced.msh`` (when Boundary Lab knows its symmetry), ``full.msh`` and what they are."""
    out = Path(out)
    design, cfg, _space = horn_of(rec)
    try:
        mesh = build_mesh(design, config_mod.mesh_spec("screen", cfg), cfg, out / "work", mode="screen")
    except MeshConsistencyError:
        raise
    except Exception as exc:  # noqa: BLE001 - every refusal of the mesher is about the shape
        if "dof cap" in str(exc):
            raise LinkRefusal(f"This horn is too big to solve up to {config_mod.mesh_spec('screen', cfg).f_max_hz / 1000:.3g} kHz here. Make it smaller, or pick a goal "
                              "that ends lower.") from exc
        raise LinkRefusal(f"HornFab can't draw this shape: {exc}") from exc
    q = cfg.mesh.quadrants
    symmetry = _symmetry(q)
    files = {"full": _write_full(mesh.path, q, out / "full.msh")}
    if symmetry != "off":
        (out / "reduced.msh").write_bytes(Path(mesh.path).read_bytes())
        files["reduced"] = out / "reduced.msh"
    box = mshio.read_msh(files["full"]).bbox()
    built = {"design": design.hash(), "symmetry": symmetry, "sha256": {k: _sha256(p) for k, p in files.items()},
             "size_mm": [round(1000.0 * (box[i + 3] - box[i]), 1) for i in range(3)], "triangles": mesh.n_triangles}
    rundir.write_json_atomic(out / "built.json", built)
    return built


# ------------------------------------------------------------------ solve in


class _Delivered:
    """The solver's place in ``evaluate``, answering with a solve Boundary Lab already did."""
    name = BACKEND

    def __init__(self, response: Response, sha256: str | None, symmetry: str | None, seconds: float):
        self.response, self.sha256, self.symmetry, self.seconds = response, sha256, symmetry, float(seconds)

    def available(self):
        return True, "solved in Boundary Lab"

    def warm(self):
        pass

    def release(self):
        pass

    def solve(self, mesh, spec) -> SolveOutcome:
        with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
            whole = _sha256(_write_full(Path(mesh.path), mesh.quadrants, Path(tmp) / "full.msh"))
        # A quarter horn is only this horn when it was solved with its mirror planes, a whole one only without.
        if (self.sha256, self.symmetry) not in {(_sha256(mesh.path), _symmetry(mesh.quadrants)), (whole, "off")}:
            raise MeshConsistencyError("the solved mesh is not this horn's mesh")
        return SolveOutcome(True, self.response, self.seconds, None, "")


def _match(have: np.ndarray, want) -> np.ndarray | None:
    """Index into ``have`` for each wanted frequency, -1 where it was not solved."""
    idx = np.array([int(np.argmin(np.abs(have / w - 1.0))) for w in want], dtype=int)
    return np.where(np.abs(have[idx] / np.asarray(want, float) - 1.0) < FREQ_TOL, idx, -1)


def _response(meta: dict, z, cfg, symmetry: str) -> tuple[Response, float]:
    """The delivered arrays as a HornFab ``Response`` on HornFab's own angles, plus the measured rebuild error."""
    order = np.argsort(z["f"])
    f = z["f"][order].astype(float)
    rho, c = (float(x) for x in meta["air"])
    if abs(c - C_AIR) > 0.05:
        raise LinkRefusal(f"This solve used a sound speed of {c:g} m/s. HornFab uses {C_AIR:g}, and scores can't be converted "
                          "between the two. Set the air in Boundary Lab to 343 m/s and solve again.")
    if "sphere" not in z.files or not z["sphere"].size:
        raise LinkRefusal("This solve has no sphere samples, so there is no score. In Boundary Lab open Edit, Project Configuration, "
                          "turn on spherical sampling, and solve again.")
    to_ours = lambda p: dialect.pressure_from_bl(p[order], f, rho)  # noqa: E731
    unit = lambda p: p / np.linalg.norm(p, axis=1, keepdims=True)   # noqa: E731
    if len(z["sphere_points"]) < dialect.FEWEST:
        raise LinkRefusal(f"This solve has only {len(z['sphere_points'])} sphere samples, too few for a score. In Boundary Lab open "
                          f"Edit, Project Configuration, set the balloon to {meta['recipe']['solve']['sphere_step_deg']:g} degrees, and solve again.")
    fit = dialect.sphere_fit(unit(z["sphere_points"]), to_ours(z["sphere"]), symmetry,
                             unit(np.vstack([z["h_points"], z["v_points"]])),
                             np.hstack([to_ours(z["h"]), to_ours(z["v"])]))
    ang = arc_angles_deg(int(cfg.solve.angle_count))
    t = np.radians(ang)
    arcs = {"h": np.c_[np.sin(t), 0 * t, np.cos(t)], "v": np.c_[0 * t, np.sin(t), np.cos(t)]}

    def arc(which):
        solved = z[which + "_angles"].astype(float)
        idx = np.array([int(np.argmin(np.abs(solved - a))) for a in ang])
        return to_ours(z[which])[:, idx] if np.abs(solved[idx] - ang).max() < 1e-3 else fit.at(arcs[which])

    h, v = arc("h"), arc("v")
    nt, nph = balloon_grid_shape(cfg.solve.balloon_points("screen"))
    th, ph = np.meshgrid(np.linspace(0.0, 180.0, nt), np.arange(nph) * 360.0 / nph, indexing="ij")
    dirs = balloon_dirs_from_angles(th.ravel(), ph.ravel())
    ball = fit.at(dirs)
    imp = None
    if "impedance" in z.files and z["impedance"].size:
        imp = dialect.impedance_from_bl(z["impedance"][order], float(z["throat_area_m2"]), rho, c)
    return Response(f, ang, ang.copy(), spl_from_pressure(h), spl_from_pressure(v), dirs, spl_from_pressure(ball), imp,
                    h, v, ball, BACKEND, None,
                    {"balloon_grid": [nt, nph], "distance_m": float(meta["distance_m"]), "sphere_order": fit.order,
                     "sphere_error": float(fit.error.max()),
                     "boundary_lab": {k: meta.get(k) for k in ("engine", "app", "bl_run", "air", "symmetry", "alone")}}
                    ), float(fit.error.max())


def _take(resp: Response, idx, labels) -> Response:
    pick = lambda a: None if a is None else np.asarray(a)[idx]  # noqa: E731
    return Response(np.asarray(labels, float), resp.h_angles_deg, resp.v_angles_deg, pick(resp.spl_h_db), pick(resp.spl_v_db),
                    resp.balloon_dirs, pick(resp.spl_balloon_db), pick(resp.z_throat), pick(resp.p_h), pick(resp.p_v),
                    pick(resp.p_balloon), resp.backend, resp.n_dof, dict(resp.meta))


def _run_config(cfg, freqs, distance_m: float, name: str, about: str):
    """The horn's own run settings with only the solved frequencies, distance and name changed."""
    raw = copy.deepcopy(cfg.raw)
    raw["name"], raw["description"] = name, about
    if list(freqs) != list(config_mod.mode_freqs("screen", cfg)):
        raw["solve"].pop("freq_grid", None)
        raw["solve"]["screen_grid"] = {"freqs_hz": [float(x) for x in freqs]}
        for block in (raw, raw.get("brief") or {}):
            if isinstance(block.get("grid"), dict):
                block["grid"] = {k: v for k, v in block["grid"].items() if k != "screen_extra_hz"}
                if not block["grid"]:
                    del block["grid"]
        # Element size comes from elements per wavelength at the top frequency. Fewer frequencies must not change the mesh.
        top, was = max(float(x) for x in freqs), max(config_mod.mode_freqs("screen", cfg))
        size = float(cfg.mesh.epw) * float(was)
        raw["mesh"]["epw"] = next((e for k in (0, 1, -1) if (e := float(size / top + k * np.spacing(size / top))) * top == size), size / top)
    raw["solve"]["distance_m"] = float(distance_m)
    if str((raw.get("search") or {}).get("fitness") or "") == "speaker_v1":
        raw["search"].pop("fitness")                       # that score needs the box and woofer solved around the horn
        raw["search"].pop("speaker_placement", None)
    return _load_cfg(yaml.safe_dump(raw, sort_keys=False))


def _score(design, cfg, resp, run_dir, sha256, symmetry, seconds):
    cfg.solve.backend = BACKEND                            # in memory only: rows and hashes name the real solver
    ctx = ev_mod.make_context(cfg, None, ndjson=run_dir / "search.ndjson")
    ctx.known.clear()                                      # the same horn solved again is a new solve, not a repeat
    try:
        return ev_mod.evaluate(design, DesignSpace.from_config(cfg), cfg, "screen", run_dir, None,
                               _Delivered(resp, sha256, symmetry, seconds), ctx=ctx), ctx.n_rows - 1
    except MeshConsistencyError as exc:
        raise LinkRefusal("The horn in the panel is not the one that was solved, or the project's Symmetry was changed after it was "
                          "drawn. Press Generate, then Solve.") from exc


def _over_size(points, brief) -> str:
    """A plain line when a horn HornFab did score is over its goal's size. HornFab refuses only well past that, so the panel has to say it."""
    limit = [round(x) for x in config_mod.envelope_policy(brief).product_limits_mm]
    lo, hi = 1000 * np.asarray(points).min(0), 1000 * np.asarray(points).max(0)
    size = [round(float(hi[i] - lo[i] if lo[i] < -0.01 else 2 * hi[i])) for i in (0, 1)] + [round(float(hi[2] - lo[2]))]     # a mirrored mesh holds half
    slack = (1, 1, 15)                                     # the shell and the driver's face count in the depth, as in HornFab's own check
    over = [f"{s} mm {word}, the goal says {m}" for s, m, x, word in zip(size, limit, slack, ("wide", "high", "deep")) if s > m + x]
    return f"This horn is over the goal's size: {'; '.join(over)}." if over else ""


def _parent_score(run_dir: Path, design_hash: str, freqs) -> float | None:
    """The stored horn's score counting only ``freqs``, so both sides are judged on the same points."""
    cfg = config_mod.load_config(run_dir / "config.yaml")
    path = run_dir / "designs" / design_hash / "response.npz"
    if not path.is_file():
        return None
    resp = load_response(path)
    idx = _match(np.asarray(resp.freqs_hz, float), freqs)
    if (idx < 0).any():
        return None
    sub = _run_config(cfg, freqs, float(cfg.solve.distance_m), cfg.name, "")
    design = _read(run_dir / "designs" / design_hash / "design.json")
    with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
        mesh = run_dir / "designs" / design_hash / "mesh.msh"
        if not mesh.is_file():
            return None
        ev, _ = _score(Design(design["family"], design["params"]), sub, _take(resp, idx, freqs), Path(tmp), _sha256(mesh),
                       _symmetry(sub.mesh.quadrants), 0.0)
    return None if ev.error else float(ev.objective)


def _named(have, want, band_hi: float) -> np.ndarray:
    """Solved frequencies by the run's own name where they are the same (``FREQ_TOL``). Boundary Lab takes whole hertz only, and a goal
    that ends at 12699.21 Hz doesn't judge a band that ends at 12699."""
    near = np.asarray(want, float)[[int(np.argmin(np.abs(np.asarray(want, float) / h - 1.0))) for h in have]]
    return np.where(np.abs(near / have - 1.0) < FREQ_TOL, near, np.minimum(np.round(have, 2), band_hi))


def _held(m, f, target: dict) -> dict:
    """Each plane's angle and how far it wanders (rms), over the range where the goal judges that plane, not where it leaves it free."""
    lo, hi = float(target["band_lo_hz"]), float(target["band_hi_hz"])
    profile, wide, wander, judged = target.get("coverage_profile") or {}, [], [], []
    for plane, bw, f0 in (("h", m.bw_h_deg, target.get("f0_hz")), ("v", m.bw_v_deg, target.get("f0_v_hz") or target.get("f0_hz"))):
        points = [float(p["hz"]) for p in profile.get(plane) or []]
        a, b = (max(lo, min(points)), min(hi, max(points))) if points else (max(lo, float(f0 or lo)), hi)
        x = np.asarray(bw, float)[(f >= a * (1 - FREQ_TOL)) & (f <= b * (1 + FREQ_TOL))]
        ok = x.size > 0 and bool(np.isfinite(x).all())     # one missing width means the angle was not held there
        wide.append(float(x.mean()) if ok else None)
        wander.append(float(x.std()) if ok else None)
        judged.append([round(a), round(b)])
    di = np.asarray(m.di_db, float)[(f >= lo) & (f <= hi)]
    return {"width_deg": wide, "wander_deg": wander, "judged_hz": judged, "di_db": float(np.nanmean(di)) if np.isfinite(di).any() else None,
            "want_deg": [target.get("coverage_h_deg"), target.get("coverage_v_deg")]}


def _listing(hz) -> str:
    return ", ".join(f"{x:.0f}" for x in hz[:4]) + (f" and {len(hz) - 4} more" if len(hz) > 4 else "") + " Hz"


def file_solve(runs: Path, solve_path: Path) -> dict:
    """Score one delivered solve, file it as a normal run and say in plain words what it can be compared with."""
    runs, solve_path = Path(runs).resolve(), Path(solve_path)
    meta = _read(solve_path)
    log = folder(runs) / "results.ndjson"
    done = [r for r in ev_mod.read_ndjson(log)] if log.is_file() else []
    if meta is None:
        raise LinkRefusal("The solve file can't be read.")
    if meta.get("kind") == "speaker":
        from . import speaker
        return speaker.file_solve(speaker.ROOT, runs, solve_path, meta)
    again = next((r for r in done if r["bl_run"] == meta["bl_run"] and r["sha256"] == meta["mesh_sha256"]), None)
    if again:
        return again
    rec = meta["recipe"]
    if meta.get("scale", 1.0) != 1.0:
        raise LinkRefusal("The horn was resized in Boundary Lab. Set its scale back to 1 and use the sliders to change its size.")
    design, cfg, _space = horn_of(rec)
    alone, horn = bool(meta.get("alone")), rec["horn"]
    parent_dir = run_folder(runs, horn["run"], horn["design"]) if horn["run"] else None
    goal = rec.get("goal") or {"id": "", "name": _goal_of(cfg), "version": cfg.objective_version, "own": True}
    known = parent_dir is not None and goal["own"]         # the stored run was judged by this very goal
    with np.load(solve_path.with_suffix(".npz"), allow_pickle=False) as z:
        resp, sphere_error = _response(meta, z, cfg, _symmetry(cfg.mesh.quadrants) if alone else meta["symmetry"])

    notes, want = [], np.asarray(config_mod.mode_freqs("screen", cfg), float)
    band_lo, band_hi = (float(cfg.target_raw[k]) for k in ("band_lo_hz", "band_hi_hz"))
    have, idx = np.asarray(resp.freqs_hz, float), _match(np.asarray(resp.freqs_hz, float), want)
    scored = (want >= band_lo * (1 - FREQ_TOL)) & (want <= band_hi * (1 + FREQ_TOL))
    same_points = not (idx[scored] < 0).any()
    if same_points:
        resp = _take(resp, idx[idx >= 0], want[idx >= 0])
        if (idx < 0).any():
            notes.append(f"Not solved: {_listing(want[idx < 0])}. They sit below the scored range.")
    else:
        inside = have <= band_hi * (1 + FREQ_TOL)
        if inside.sum() < 3:
            raise LinkRefusal(f"Only {int(inside.sum())} of the solved frequencies are inside this horn's range, "
                              f"{band_lo:.0f} to {band_hi:.0f} Hz. Set Boundary Lab's range to that and solve again.")
        resp = _take(resp, np.flatnonzero(inside), _named(have[inside], want, band_hi))
        notes.append(f"Solved at {int(inside.sum())} evenly spaced frequencies, " + (f"the run used {len(want)} others, so the "
                     "scores are close but not the same test." if known else f"this goal asks for {len(want)} others."))
    if sphere_error > dialect.SPHERE_TOL:
        notes.append(f"The sphere samples are too coarse for the top of the range ({100 * sphere_error:.1f}% error). Use a "
                     f"finer balloon setting, {rec['solve']['sphere_step_deg']:g} degrees or less.")
    if not alone:
        notes.append("Solved with other parts in the project, so this is how the horn plays in place, not on its own.")
    if any(abs(float(x)) > 1e-6 for x in meta.get("offset_m") or [0]):
        notes.append("The horn was moved off centre in Boundary Lab, so the angles are measured from another point.")
    if known and abs(float(meta["distance_m"]) - float(cfg.solve.distance_m)) > 1e-6:      # without a run to match, any distance will do
        notes.append(f"Measured at {meta['distance_m']:g} m, the run used {cfg.solve.distance_m:g} m. "
                     "Set the observation distance to that in Boundary Lab, under Edit, Project Configuration.")
    if resp.z_throat is None:
        notes.append("Boundary Lab gives no throat load for this kind of solve, so any part of the score that reads it is missing.")
    if str(getattr(cfg.search, "fitness", "") or "") == "speaker_v1":
        notes.append("That run scores whole speakers. This is the horn's own score.")
    if same_points and not known:
        notes.insert(0, "Solved at this goal's own frequencies.")
    other_points = None if same_points and known else notes[0]
    clean = all(n.startswith("Not solved:") or n is other_points for n in notes)
    fair = same_points and known and clean

    engine = meta.get("engine") or {}
    key = hashlib.sha256(json.dumps([horn["run"] or horn["design"], [round(x, 2) for x in resp.freqs_hz], alone, meta["distance_m"], engine,
                                     *([] if known else [goal["id"], goal["version"]])],
                                    sort_keys=True).encode()).hexdigest()[:12]
    run_id = next((r["run"] for r in reversed(done) if r.get("group") == key and (runs / r["run"] / "run.json").is_file()), None)
    about = (f"Solved in Boundary Lab's window from {'run ' + horn['run'] if horn['run'] else 'the starting shape of ' + horn['name']}, "
             + ("the horn alone." if alone else "with the other parts of that project."))
    sub = _run_config(cfg, [float(x) for x in resp.freqs_hz], meta["distance_m"], f"{horn['name']} in Boundary Lab", about)
    run_dir = runs / run_id if run_id else rundir.new_run_dir(runs, "screen")
    if not run_id:
        rundir.write_config_snapshot(run_dir, sub)
        rundir.write_json_atomic(run_dir / "run.json", {
            "run_id": run_dir.name, "config_name": sub.name, "family": sub.family, "mode": "screen", "config": sub.raw,
            "config_sha": rundir.config_sha(sub.raw), "backend": BACKEND, "lib_shas": ev_mod.collect_lib_shas(),
            "envelope_policy": config_mod.envelope_policy(sub.brief).as_dict(), "status": "running",
            "started_utc": rundir.utc_now(), "boundary_lab": {"parent_run": horn["run"], "alone": alone, "engine": engine,
                                                              "app": meta.get("app"), "protocol": PROTOCOL}})
        rundir.write_run_provenance(run_dir, sub, event="boundary_lab")
    made = run_dir if not run_id else run_dir / "designs" / design.hash()
    fresh = not run_id or not made.exists()
    try:
        ev, n = _score(design, sub, resp, run_dir, meta["mesh_sha256"], meta["symmetry"], float(meta.get("seconds") or 0.0))
    except Exception:
        if fresh:                                          # a refused solve leaves nothing behind in the runs folder
            shutil.rmtree(made, ignore_errors=True)
        raise
    rundir.write_json_atomic(run_dir / "designs" / ev.design_hash / "boundary_lab.json",
                             {k: meta.get(k) for k in meta if k != "recipe"} | {"sphere_error": sphere_error})
    best = min((r for r in _rows(run_dir) if r.get("ok")), key=lambda r: r["objective"], default=None)
    terms = ev.terms or {}
    unread = bool(terms.get("fit_reason")) and float(terms.get("fit_raw") or 0.0) >= UNMEASURED_FITNESS    # 700 stands for "not measured"
    scored = not ev.error and not unread and float(terms.get("penalty") or 0.0) < PENALTY_FAILED
    if scored and best and best["n"] == n:
        rundir.write_best(run_dir, ev, "screen", n)
    rundir.update_run_json(run_dir, status="finished", finished_utc=rundir.utc_now(),
                           best=best and {"design_hash": best["design_hash"], "objective": best["objective"], "eval_no": best["n"]})

    parent = {"run": horn["run"], "design": horn["design"], "score": horn.get("score") if known else None, "same_points": None}
    if fair and parent_dir.is_dir():
        try:
            parent["same_points"] = _parent_score(parent_dir, horn["design"], [float(x) for x in resp.freqs_hz])
        except LinkRefusal:                                # its stored mesh came from an older mesher and can't be made again
            other_points, fair = "The stored horn was solved on a mesh from an older HornFab, so the scores are close but not the same test.", False
            notes.insert(0, other_points)
        if parent["same_points"] is not None and parent["score"] is not None and (idx < 0).any() \
                and abs(parent["same_points"] - parent["score"]) > SCORE_TOL:
            fair = False
            notes.append(f"On the same points the stored horn scores {parent['same_points']:.2f}. Compare with that number.")
    if other_points and clean and scored:
        # The stored solve can't be matched exactly, but two solves made here with the same settings are the same test.
        if design.hash() == horn["design"]:
            notes[0] += " Changes you solve here from now on are compared with this solve."
        else:
            here = next((r["score"] for r in reversed(done) if r.get("group") == key and r["design"] == horn["design"]
                         and r.get("score") is not None), None)
            if here is None:
                notes[0] += f" Solve the {'stored horn here' if known else 'horn unchanged'} once, and your changes can be compared with it."
            else:
                parent["same_points"], fair = here, True
                notes[0] = f"Both horns were solved here at the same {len(resp.freqs_hz)} frequencies, so they can be compared."
    out = {"ok": True, "bl_run": meta["bl_run"], "sha256": meta["mesh_sha256"], "group": key, "run": run_dir.name,
           "design": ev.design_hash, "edited": ev.design_hash != horn["design"], "alone": alone, "parent": parent, "goal": goal["name"],
           "objective_version": sub.objective_version, "score": float(ev.objective) if scored else None,
           "fair": bool(fair and scored), "notes": notes, "filed_utc": rundir.utc_now()}
    mesh = run_dir / "designs" / ev.design_hash / "mesh.msh"
    if scored and mesh.is_file() and (big := _over_size(mshio.read_msh(mesh).xyz, cfg.brief)):
        notes.append(big)
    if ev.error:
        why = str(ev.error).strip().splitlines()[0].split(": ", 1)[-1][:300]
        if "outside the exploration envelope" in why:      # the goal's own size limits, with the numbers in brackets
            why = "This horn is bigger than the goal allows " + re.sub(r"(\d+)\.\d+", r"\1", why[why.rindex("("):]) + "."
        out["refused"] = "No score. " + why
    elif not scored:
        why, s = "HornFab could not judge this horn from this solve.", rec["solve"]
        if resp.z_throat is None:
            why = "This run's score needs the throat load, and Boundary Lab doesn't give it when a box is solved with the horn."
        elif unread and not same_points:
            why = (f"The solve, {len(resp.freqs_hz)} frequencies from {resp.freqs_hz[0]:.0f} to {resp.freqs_hz[-1]:.0f} Hz, doesn't cover this goal. "
                   f"Solve {s['count']} from {s['min_hz']:g} to {s['max_hz']:g} Hz.")
        out["refused"] = "No score. " + why
        notes[:] = [x for x in notes if x is not other_points and not x.startswith("Boundary Lab gives no throat load")]
    if not ev.error:
        out |= _held(ev.metrics, np.asarray(resp.freqs_hz, float), cfg.target_raw)
    log.parent.mkdir(parents=True, exist_ok=True)
    ev_mod.append_ndjson(log, out)
    return out


# ------------------------------------------------------------------ the shared folder, HornFab's side


def panel_open(runs, now: float | None = None) -> bool:
    """The HornFab panel inside Boundary Lab touches ``panel.json`` every second while it is open."""
    try:
        return (time.time() if now is None else now) - (folder(runs) / "panel.json").stat().st_mtime < 5.0
    except OSError:
        return False


def hand_over(runs, rec: dict) -> Path:
    """Leave a horn for the panel. Every file has its own name, so neither side ever overwrites one in use."""
    box = folder(runs) / "to_bl"
    box.mkdir(parents=True, exist_ok=True)
    p = box / f"{time.time_ns()}.json"
    rundir.write_json_atomic(p, rec)
    return p


def hand_over_project(runs, path) -> Path:
    """Ask the open panel to load a whole project in its own window. A new window would start the solver cold, about 90 seconds."""
    return hand_over(runs, {"protocol": PROTOCOL, "open": str(path)})


def save_starter(runs, rec: dict) -> Path:
    p = folder(runs) / "projects" / f"{rec['horn']['design']}.blab.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    rundir.write_json_atomic(p, starter_project(rec))
    for old in (folder(runs) / "to_bl").glob("[0-9]*.json"):      # sent as a window was closing: this horn is the newer wish
        old.unlink(missing_ok=True)
    return p


def results(runs, limit: int = 50) -> list[dict]:
    log = folder(runs) / "results.ndjson"
    return ev_mod.read_ndjson(log)[-limit:] if log.is_file() else []


def main(argv: list[str] | None = None) -> int:
    """Run by the plugin. The answer is one JSON file beside the input, never the console: other libraries print there."""
    what, target = (sys.argv[1:] if argv is None else argv)[:2]
    target = Path(target).resolve()
    answer = {"mesh": target / "built.json", "library": target / "answer.json", "horn": target / "answer.json"}.get(
        what, target.with_name(target.stem + ".answer.json"))
    if what == "night":
        from . import nights
        got = nights.feed(target, only=next(iter((sys.argv[1:] if argv is None else argv)[2:]), None))
        print(f"{len(got['horns'])} horns of the night of {got['night']} are ready in Boundary Lab")
        return 0 if got["ok"] else 1
    try:
        if what == "mesh":
            build(_read(target / "recipe.json", {}), target)
            return 0
        if what in ("library", "horn"):                    # <runs>/.boundary_lab/ask/<one folder>
            from . import library
            runs = target.parents[2]
            if what == "library":
                library.draw(runs, *library.answer(runs, target))
            else:
                rundir.write_json_atomic(answer, library.horn(runs, _read(target / "ask.json", {})))
            return 0
        if what != "file":
            raise SystemExit(f"unknown command {what!r}")
        out = file_solve(target.parents[2], target)
    except (LinkRefusal, FileNotFoundError) as exc:
        rundir.write_json_atomic(answer, {"ok": False, "message": str(exc)})
        return 2
    rundir.write_json_atomic(answer, out)
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    raise SystemExit(main())
