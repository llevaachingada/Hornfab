"""What the panel in Boundary Lab can pick from: stored horns, horn types to start from, and goals to be judged by.

Three commands of the link (``link.py``), each with one folder holding ``ask.json`` and later ``answer.json``:

    library   the three lists, then a small picture for every horn and type that has none yet
    horn      the recipe for one stored horn, one type's own starting shape, or the horn in the panel under another goal

Nothing here scores or solves. A goal is one of the briefs in ``examples/briefs`` that asks for one steady angle per plane
(``objective.constancy``, the owner's rule in AGENTS.md), and a horn can always go back to the goal its own run used.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

from ... import config as config_mod
from ...compare import mshio
from ...design.space import DesignSpace
from ...search import rundir
from ...search.home_fitness import UNMEASURED_FITNESS
from ...types import GeometryInvalidError
from . import link

ROOT = Path(__file__).resolve().parents[3]
BRIEFS = ROOT / "examples" / "briefs"
CATALOG = ROOT / "hornlab_search" / "gui" / "static" / "param-catalog.v1.json"

#: Mesh points allowed for a horn judged by a goal picked in the panel: HornFab's production cap, which the 8 GB card holds with room to
#: spare (docs/evidence/SPEED_ADOPTION_2026-11-14.md).
MOST_POINTS = 12000

#: The browser app's own names for its groups of horn types (``TYP_GROUP`` in app.js), in its order.
GROUPS = {"home": "Home horns, wider than high", "classical": "Classical horns", "hybrid": "Hybrids", "organic": "Organic, rolled-back mouths",
          "magnus": "Magnus's own families", "cone": "Horns for a cone driver", "meh": "Several drivers in one horn",
          "legacy": "For tests", "uncatalogued": "Not sorted yet"}

#: What a person calls each type. The catalogue's own text is written for agents.
NAMES = {
    "ath_core": "ATH Core with a morphed mouth, 2-inch", "ath_twinray_380": "TwinRay 380", "biradial_keele": "Keele Bi-Radial",
    "blend_conical_exponential": "Conical and exponential, blended", "blend_osse_tractrix": "OSSE and tractrix, blended",
    "cone_plughorn_2sh": "Evo 2SH style, 8-inch cone", "cone_plughorn_7sh": "Evo 7SH style, 10-inch cone",
    "cone_plughorn_morph_10in": "Evo 7SH style, free shape, 10-inch cone", "cone_plughorn_morph_12in": "Evo 7SH style, free shape, 12-inch cone",
    "cone_plughorn_morph_8in": "Evo 2SH style, free shape, 8-inch cone", "conical": "Conical", "exponential": "Exponential",
    "freeform_hv": "Free curve, width and height apart", "freeform_sculpt": "Free curve, sculpted by points", "grid_ellipse": "Elliptical mouth",
    "grid_ellipse_mod": "Elliptical mouth, shaped edge", "hl__ath_core_petal_hvlaw_v7": "ATH Core with soft petals",
    "hl__biradial_es_style_v7": "Bi-Radial with an ES-450 style mouth", "hl__crowe_es_biradial_rr_v7": "Crowe ES style Bi-Radial, rounded rectangle",
    "hl__crowe_panel_home_v7": "Crowe ES-600 panels", "hl__crowe_x_osse_cd_v7": "Crowe X on an OSSE throat", "hl__crowe_x_square_v7": "Crowe X, nearly square",
    "hl__es_style_rollback_v7": "Crowe ES style, deep rollback", "hl__ext_throat_hvlaw_v7": "OSSE with a longer throat",
    "hl__lecleach_iwata_ar_landscape_v7": "Le Cleac'h to Iwata, wide mouth", "hl__osse_rrect_morph_v7": "OSSE with a rounded-rectangle mouth",
    "hl__rolled_es_spiral_v7": "Crowe ES spiral, rolled rectangle", "hl__rosse_rect_cd_v7": "R-OSSE with a rolled rectangle",
    "hyb_osse_h_hypex_v": "OSSE sideways, hypex up and down", "hyb_osse_h_tractrix_v": "OSSE sideways, tractrix up and down", "hypex": "Hypex (Salmon)",
    "icw_rollback": "ICW with rollback", "icw_termination": "ICW for a flat baffle", "k01_geometry_only": "Klangfilm style", "l01_geometry_only": "Le Cleac'h, width and height apart",
    "lecleach_asym_odd": "Le Cleac'h, lopsided", "lecleach_f90": "Le Cleac'h", "lecleach_iwata_ar": "Le Cleac'h to Iwata", "lecleach_rollback": "Le Cleac'h with rollback",
    "lecleach_toroidal": "Le Cleac'h with a round lip", "meh_t1_search": "Multi-entry horn T1", "meh_t2a_search": "Multi-entry horn T2", "multicell_3x3": "Multicell, 3 by 3",
    "osse_axi": "OSSE, round", "osse_axi_fusedcuda": "OSSE, round (speed test copy)", "osse_baseline": "OSSE", "perturbed_osse_hv": "OSSE with free bumps",
    "perturbed_osse_hv_fusedcuda": "OSSE with free bumps (speed test copy)", "perturbed_tractrix": "Tractrix with free bumps", "qtw_waveguide": "Quadratic throat (Peavey)",
    "rf__rect_radial_wide_v7": "Rolled rectangle with a soft waist", "rf__section_axial_home_v7": "Rolled rectangle with a puckered rim",
    "rf__section_axial_strong_v7": "Rolled rectangle, strong pucker", "rosse_baseline": "R-OSSE", "salmon_elliptical": "Salmon, elliptical", "salmon_ripple12": "Salmon with 12 pleats",
    "salmon_saddle": "Salmon with a saddle mouth", "salmon_x_shape": "Salmon with an X crease", "salmon_x_signed": "Salmon with an X crease, either way",
    "sawmod_control_osse": "Sawmod control, OSSE", "sawmod_knuckle_osse": "Sawmod with a knuckle", "sawmod_meh_lr2": "Sawmod multi-entry horn", "sawmod_v103_waveguide": "Sawmod Rev 1.03 horn", "search_smoke": "OSSE (quick test copy)",
    "solana_meh": "Solana multi-entry horn", "solana_meh_search": "Solana multi-entry horn, free layout", "solana_meh_wg": "Solana multi-entry horn, waveguide only",
    "solana_osse": "Solana OSSE", "solana_osse_meh_sf": "Solana with shaped mouth", "solana_osse_meh_sf_cma1000": "Solana with shaped mouth (1,000 tries copy)",
    "solana_osse_meh_sf_cma300": "Solana with shaped mouth (300 tries copy)", "solana_osse_sf_search": "Solana control with shaped mouth",
    "spherical_salmon": "Spherical wave", "splice_osse_tractrix": "OSSE throat, tractrix mouth", "throat_adapter": "OSSE with a throat adapter",
    "throatblend_hypex": "Hypex with a smooth throat", "tractrix": "Tractrix"}


def catalog() -> dict:
    return (link._read(CATALOG, {}) or {}).get("typologies") or {}


def pictures(runs) -> Path:
    return link.folder(runs) / "pictures"


# ------------------------------------------------------------------ the three lists


def goal_words(brief: dict) -> str:
    """A goal in one line, from its own numbers: ``80 x 50°, 900 Hz to 8 kHz, up to 500 mm wide``."""
    t, e = brief["target"], brief.get("envelope") or {}
    hz = lambda f: f"{f / 1000:.3g} kHz" if f >= 1000 else f"{f:g} Hz"  # noqa: E731
    lo = max(float(t["band_lo_hz"]), float(t.get("f0_hz") or 0.0))
    words = f"{t['coverage_h_deg']:g} × {t['coverage_v_deg']:g}°, {hz(lo)} to {hz(float(t['band_hi_hz']))}"
    return words + (f", up to {e['max_mouth_w_mm']:g} mm wide" if e.get("max_mouth_w_mm") else "")


def _version(brief: dict) -> int:
    return int((brief.get("objective") or {}).get("version") or 1)


def goals() -> list[dict]:
    """Every goal that asks for one steady angle per plane, newest first. Two that read the same also get their own name.

    A goal HornFab's own settings check turns down today is left out, so nobody can pick one that then fails.
    """
    found, same, plain = [], {}, yaml.safe_load(_type_recipe("conical")["config"])
    for path in sorted(BRIEFS.rglob("*.yaml"), key=lambda p: (len(p.parts), p.as_posix())):
        try:
            if "constancy:" not in path.read_text(encoding="utf-8"):
                continue
            brief = config_mod.load_brief(path)
        except (OSError, ValueError, KeyError, yaml.YAMLError):
            continue
        judged = json.dumps([brief.get(k) for k in ("target", "weights", "objective", "envelope", "grid")], sort_keys=True, default=str)
        if (brief.get("objective") or {}).get("constancy") and not brief.get("meh") and judged not in same and _loads(plain, brief):
            same[judged] = path                            # the horn keeps its own driver, so briefs that differ only there are one goal
            found.append({"id": path.relative_to(BRIEFS).as_posix(), "words": goal_words(brief), "own_name": str(brief["name"]).replace("_", " "),
                          "version": _version(brief)})
    said = [g["words"] for g in found]
    for g in found:
        g["name"] = g["words"] if said.count(g["words"]) == 1 else f"{g['words']} ({g['own_name']})"
    return sorted(found, key=lambda g: (g["id"].split("/")[0][-10:], g["id"]), reverse=True)


def _loads(raw: dict, brief: dict) -> bool:
    try:
        link._load_cfg(yaml.safe_dump(_judged_by(raw, brief), sort_keys=False))
    except ValueError:                                     # ConfigError is one
        return False
    return True


def types() -> list[dict]:
    order = list(GROUPS)
    rows = [{"id": k, "name": NAMES.get(k) or k.replace("_", " ").strip(), "group": GROUPS.get(t.get("group"), GROUPS["uncatalogued"]),
             "place": order.index(t["group"]) if t.get("group") in order else len(order)} for k, t in catalog().items()]
    return sorted(rows, key=lambda r: (r["place"], r["name"].lower()))


def horns(runs: Path) -> list[dict]:
    """The best horn of every run, newest first, each with its run's goal. Read the way the browser app reads its run list."""
    from ...gui import data, favorites
    stars = set()
    try:
        stars = {str(f["design_hash"])[:12] for f in (favorites.load_favorites(ROOT).get("favorites") or []) if f.get("status", "active") == "active"}
    except Exception:  # noqa: BLE001 - only the star is lost
        pass
    out, seen, back = [], set(), " in Boundary Lab"
    rows = sorted(data.list_runs(runs), key=lambda s: str(s.get("last") or s.get("started") or ""), reverse=True)
    own = {s.get("best_hash") for s in rows if not str(s.get("name") or "").endswith(back)}
    for s in rows:
        h = s.get("best_hash")
        if h in own and str(s.get("name") or "").endswith(back):
            continue                                       # solved again over there: the run it came from is the line to show
        if not h or h in seen or not s.get("n_ok"):
            continue
        seen.add(h)                                        # the same horn solved again is one line, its newest run's
        held, size = s.get("hold") or {}, s.get("dims") or {}
        out.append({"run": s["id"], "design": h, "name": s.get("name") or h, "goal": str(s.get("brief") or "").replace("_", " "),
                    "score": s["best_j"] if s.get("best_j") is not None and s["best_j"] < UNMEASURED_FITNESS else None, "version": s.get("objective_version"), "day": str(s.get("last") or s.get("started") or "")[:10],
                    "tries": s.get("n_ok"), "star": h in stars,
                    "held": [round(float(held[k]), 1) for k in ("h_deg", "h_wobble", "v_deg", "v_wobble")] if held.get("h_deg") else None,
                    "size_mm": [round(float(size[k])) for k in ("mouth_w_mm", "mouth_h_mm", "depth_mm")] if size.get("depth_mm") else None})
    return out


# ------------------------------------------------------------------ one recipe


def _type_recipe(type_id: str) -> dict:
    """A horn type's own starting shape, with the settings and the goal of its own file."""
    t = catalog().get(type_id)
    if t is None:
        raise link.LinkRefusal("HornFab has no horn type by that name any more. Press Refresh.")
    if not t.get("knobs"):
        raise link.LinkRefusal("This type is drawn in a CAD step the link can't do yet. Use it in HornFab.")
    cfg = config_mod.load_config(ROOT / t["config_path"])
    raw = json.loads(json.dumps(rundir.to_jsonable(cfg.raw)))
    raw.pop("brief_file", None)
    text, space = yaml.safe_dump(raw, sort_keys=False), DesignSpace.from_config(cfg)
    seed = space.seed
    knobs = dict(space.seed_knobs) if cfg.generator else {}
    name = NAMES.get(type_id) or type_id.replace("_", " ")
    rec = link.recipe_of(cfg, text, seed.family, seed.params, knobs, {"run": "", "design": "", "from": type_id, "type": name, "name": name, "score": None})
    rec["horn"]["design"] = link.horn_of(rec)[0].hash()
    return rec


def _throat(rec: dict) -> dict | None:
    """The driver exit of a horn whose settings name no goal file, from its own throat. None when it isn't written there either."""
    p = rec["params"]
    for part in (p, p.get("icw_seed") if isinstance(p.get("icw_seed"), dict) else {}):
        if isinstance(part.get("r0_mm"), (int, float)):
            return {"exit_radius_mm": float(part["r0_mm"]), "exit_angle_deg": float(part.get("a0_deg") or 0.0)}
    for curve in (p.get("profileH"),):
        points = (curve or {}).get("points") if isinstance(curve, dict) else None
        if points:
            return {"exit_radius_mm": float(points[0][1]), "exit_angle_deg": float(curve.get("throatAngleDeg") or 0.0)}
    return None


def _judged_by(raw: dict, goal: dict, driver: dict | None = None) -> dict:
    """A horn's settings with the goal's target, weights, scoring, size box and frequencies in place of its own."""
    raw = copy.deepcopy(raw)
    own = {"driver": driver, "symmetry": "hv", **(raw.get("brief") or {})}
    if not own["driver"]:
        raise link.LinkRefusal("This horn's own settings don't say which driver it is for, so it can't be judged by another goal yet.")
    keep = {k: copy.deepcopy(own[k]) for k in ("driver", "source", "symmetry", "mounting") if k in own}
    raw["brief"] = {k: v for k, v in goal.items() if k not in ("path", "driver", "source", "symmetry", "mounting", "gates", "verify_only")} | keep
    raw["target"], raw["weights"] = dict(goal["target"]), dict(goal["weights"])
    for k in ("objective", "grid"):
        raw.pop(k, None)
        if goal.get(k):
            raw[k] = copy.deepcopy(goal[k])
    for k in ("screen_grid", "freq_grid"):                 # the goal brings its own frequencies
        raw["solve"].pop(k, None)
    # A goal with a higher top needs a finer mesh than the type's own file allows for. The cap only refuses, it never shapes the mesh.
    raw["mesh"]["dof_cap_screen"] = max(int(raw["mesh"]["dof_cap_screen"]), MOST_POINTS)
    for k in ("fitness", "speaker_placement"):             # campaign scores belong to the run's own goal
        (raw.get("search") or {}).pop(k, None)
    return raw


def with_goal(rec: dict, goal_id: str) -> dict:
    """The same horn judged by another goal. Only what the goal owns changes: target, weights, scoring, size box and frequencies."""
    path = (BRIEFS / goal_id).resolve()
    if not path.is_file() or not path.is_relative_to(BRIEFS.resolve()):
        raise link.LinkRefusal("HornFab has no goal by that name any more. Press Refresh.")
    goal = config_mod.load_brief(path)
    raw = _judged_by(yaml.safe_load(rec["config"]), goal, _throat(rec))
    out = {**rec, "config": yaml.safe_dump(raw, sort_keys=False)}
    try:
        cfg = link._load_cfg(out["config"])
        design = link.horn_of(out)[0]
    except link.LinkRefusal:
        raise
    except (ValueError, GeometryInvalidError) as exc:      # the goal's own limits turn this horn down before it is drawn
        raise link.LinkRefusal("This horn doesn't fit the limits of that goal, so the two can't be combined.") from exc
    if design.hash() != link.horn_of(rec)[0].hash():
        raise link.LinkRefusal("This goal would change the horn's throat, so the two can't be combined.")
    size = rec["solve"].get("size_m")
    return {**out, "solve": link.solve_plan(cfg, size), "good_to_hz": config_mod.mesh_spec("screen", cfg).f_max_hz,
            "goal": {"id": goal_id, "name": goal_words(goal), "version": _version(goal), "own": False},
            "horn": {**rec["horn"], "score": None, "objective_version": cfg.objective_version}}


def horn(runs: Path, ask: dict) -> dict:
    """``{run, design}`` or ``{type}`` or ``{recipe}``, each with an optional ``goal``. ``goal: ""`` is the horn's own goal."""
    now = ask.get("recipe") or {}
    h = now.get("horn") or {}
    run_id, design, kind = ask.get("run") or h.get("run"), ask.get("design") or h.get("design"), ask.get("type") or h.get("from")
    if run_id:
        run_dir = link.run_folder(runs, run_id, design)
        rec = link.recipe(run_dir, run_id, design)
    elif kind:
        rec = _type_recipe(str(kind))
    else:
        raise link.LinkRefusal("No horn yet. Pick one under My horns or New horn.")
    stored, own_goal = rec["knobs"], rec["goal"]
    if now.get("knobs") and rec["sliders"]:
        rec = {**rec, "knobs": {**stored, **{s["key"]: now["knobs"][s["key"]] for s in rec["sliders"] if s["key"] in now["knobs"]}}}
    if ask.get("goal"):
        rec = with_goal({**rec, "knobs": stored}, str(ask["goal"])) | {"knobs": rec["knobs"]}
    return {"ok": True, "recipe": rec, "stored_knobs": stored, "own_goal": own_goal}


# ------------------------------------------------------------------ small pictures


def picture(mesh_path, out: Path, px: int = 176) -> Path:
    """The whole horn seen from the front, a little to the side and above, shaded by how each triangle faces the light."""
    from PIL import Image, ImageDraw
    m = mshio.read_msh(mesh_path)
    quadrants = {(0, 0): "1234", (1, 0): "14", (1, 1): "1", (0, 1): "12"}[tuple(int(m.xyz[:, i].min() > -1e-6) for i in (0, 1))]
    m = mshio.mirror_to_full(m, quadrants)
    a, b = np.radians(32.0), np.radians(20.0)
    side = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    up = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    p = m.xyz @ (up @ side).T
    tri = p[m.tri]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    light = np.abs(n @ (np.array([-0.45, 0.55, 0.70]) / 0.998))
    tone = (70 + 165 * light).astype(int)
    lo, hi, big = p[:, :2].min(0), p[:, :2].max(0), 3 * px
    scale = 0.92 * big / float((hi - lo).max())
    xy = (tri[:, :, :2] - (lo + hi) / 2) * scale * [1, -1] + big / 2
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for i in np.argsort(tri[:, :, 2].mean(1)):             # far ones first, near ones over them
        draw.polygon([tuple(v) for v in xy[i]], fill=(int(tone[i] * 0.80), int(tone[i] * 0.92), int(tone[i]), 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(f".{os.getpid()}.tmp")
    img.resize((px, px), Image.LANCZOS).save(tmp, "PNG")
    os.replace(tmp, out)
    return out


def _type_stamp(type_id: str) -> str:
    """Changes when the type's own file or the generator code does, so an old picture or refusal is not kept for ever."""
    return hashlib.sha256((ROOT / catalog()[type_id]["config_path"]).read_bytes()).hexdigest()[:8]


def draw_type(job) -> None:
    """One type's picture, or the reason it can't be used here, kept beside the pictures."""
    type_id, folder = job
    import tempfile
    stamp, said = _type_stamp(type_id), folder / f"type_{type_id}.json"
    try:
        with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
            rec = _type_recipe(type_id)
            link.build(rec, Path(tmp))
            picture(Path(tmp) / "full.msh", folder / f"type_{type_id}.png")
        why = None
    except Exception as exc:  # noqa: BLE001 - shown to the person as the reason
        why = (str(exc).strip().splitlines() or [type(exc).__name__])[0][:240]
        if not isinstance(exc, link.LinkRefusal):
            print(f"{type_id}: {why}", file=sys.stderr)    # the log keeps the real words
            why = "This type has a drawing tool of its own in HornFab. The link can't use it yet."
    rundir.write_json_atomic(said, {"stamp": stamp, "why": why})


def draw_horn(job) -> None:
    mesh, out = job
    try:
        picture(mesh, out)
    except Exception:  # noqa: BLE001 - a horn without a picture is still in the list
        pass


def _below_normal() -> None:
    """Pictures never get in the way of a solve or a night."""
    if os.name == "nt":
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)
    else:
        os.nice(10)


def draw(runs: Path, rows: list[dict], kinds: list[dict], seconds: float = 240.0) -> None:
    """Draw what is missing, newest horns first, for at most ``seconds``. What is left is drawn the next time."""
    folder, end = pictures(runs), time.time() + seconds
    folder.mkdir(parents=True, exist_ok=True)
    todo = [(draw_type, (t["id"], folder)) for t in kinds if (link._read(folder / f"type_{t['id']}.json") or {}).get("stamp") != _type_stamp(t["id"])]
    for r in rows:
        mesh = Path(runs).joinpath(*r["run"].split("~")) / "designs" / r["design"] / "mesh.msh"
        if not (folder / f"{r['design']}.png").is_file() and mesh.is_file():
            todo.append((draw_horn, (mesh, folder / f"{r['design']}.png")))
    if not todo:
        return
    with ProcessPoolExecutor(max_workers=3, initializer=_below_normal) as pool:
        waiting = []
        for work, job in todo:
            waiting.append(pool.submit(work, job))
            if len(waiting) >= 24:
                waiting.pop(0).result()
            if time.time() > end:
                break


def _night(runs: Path) -> dict | None:
    """What ``nights.py`` left ready, as long as its files are still there."""
    got = link._read(link.folder(runs) / "nights" / "latest.json") or {}
    kept = [h for h in got.get("horns") or [] if Path(h["file"]).is_file()]
    return {**got, "horns": kept} if kept else None


def answer(runs: Path, folder: Path) -> list[dict]:
    """Write the lists at once; the pictures come after, so the panel never waits for them."""
    kinds, rows, seen = types(), horns(runs), pictures(runs)
    for t in kinds:
        t["why"] = (link._read(seen / f"type_{t['id']}.json") or {}).get("why")
    rundir.write_json_atomic(folder / "answer.json", {"ok": True, "horns": rows, "types": kinds, "goals": goals(), "pictures": str(seen),
                                                    "night": _night(runs)})
    return [rows, kinds]
