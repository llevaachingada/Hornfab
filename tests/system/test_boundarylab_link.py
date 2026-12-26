"""The Boundary Lab link: a stored horn goes out, a solve comes back, and the score is the one HornFab gives itself.

The sound field is a formula (a small array of point sources), written down once in each program's own convention. HornFab
scores it its normal way, then the same field is delivered the way the Boundary Lab panel delivers a solve. No mesher, no
solver, no GPU and no Boundary Lab needed.
"""
from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from conftest import fibonacci_sphere  # noqa: E402
from hornlab_search import config as config_mod  # noqa: E402
from hornlab_search.compare import mshio  # noqa: E402
from hornlab_search.constants import C_AIR, RHO_AIR  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.gui import boundary_lab as page  # noqa: E402
from hornlab_search.gui.server import App  # noqa: E402
from hornlab_search.mesh import sizing  # noqa: E402
from hornlab_search.search import evaluate as ev_mod  # noqa: E402
from hornlab_search.search import rundir  # noqa: E402
from hornlab_search.solve.base import (arc_angles_deg, balloon_dirs_from_angles, balloon_grid_shape,  # noqa: E402
                                       spl_from_pressure)
from hornlab_search.system.boundarylab import dialect, library, link  # noqa: E402
from hornlab_search.types import MeshResult, Response, SolveOutcome  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "integrations" / "boundary_lab" / "hornfab"
D, AREA, RHO_BL = 2.0, 5e-4, 1.21

# ------------------------------------------------------------------ one sound field, two conventions

_X, _Y = (g.ravel() for g in np.meshgrid(np.linspace(-0.11, 0.11, 7), np.linspace(-0.08, 0.08, 7)))
_W = np.exp(-((_X / 0.08) ** 2 + (_Y / 0.07) ** 2))


def _distances(points):
    return np.linalg.norm(np.asarray(points)[:, None, :] - np.c_[_X, _Y, 0 * _X][None], axis=2)


def ours(points, f):
    """HornFab: exp(-iwt), unit acceleration, its own air."""
    r, k = _distances(points), 2 * np.pi * np.asarray(f, float) / C_AIR
    return np.array([(RHO_AIR * np.exp(1j * q * r) / (4 * np.pi * r)) @ _W for q in k])


def theirs(points, f):
    """Boundary Lab: exp(+iwt), unit velocity, 1.21 kg/m3. Written from its formula, not converted from ``ours``."""
    r, w = _distances(points), 2 * np.pi * np.asarray(f, float)
    return np.array([(1j * q * RHO_BL * np.exp(-1j * q / C_AIR * r) / (4 * np.pi * r)) @ _W for q in w])


def _arc(angles, plane):
    t = np.radians(angles)
    return D * (np.c_[np.sin(t), 0 * t, np.cos(t)] if plane == "h" else np.c_[0 * t, np.sin(t), np.cos(t)])


# ------------------------------------------------------------------ a stored run to start from


def _mesh(design, spec, cfg, out_dir, *, mode=None, cache_dir=None):
    """Three triangles in one quarter whose size follows the design and the element size, so two different meshes never pass for one."""
    a = 0.001 * float(design.params["a_deg"]) + 1e-6 * sizing.res_mm_for(spec.epw, spec.f_max_hz)["mouth"]
    xyz = np.array([[0, 0, 0], [a, 0, 0], [0, a, 0], [a, a, a]], float)
    path = mshio.write_msh(mshio.Mesh(xyz, np.array([[0, 1, 2], [1, 3, 2], [0, 1, 3]]), np.array([1, 2, 2]),
                                      {1: "SD1D1001", 2: "SD1G0"}), Path(out_dir) / "mesh.msh")
    (Path(out_dir) / "mesh_meta.json").write_text(json.dumps({"key": "k", "summary": {"area_m2": 0.1}, "mesher_config": {"mesh": {}}}))
    return MeshResult(path=str(path), n_triangles=3, n_dof=None, quadrants=spec.quadrants, symmetry_plane="yz+xz",
                      res_mm={"throat": 3.0, "mouth": 6.0, "rear": 6.0}, bbox_m=(0, 0, 0, 0.12, 0.1, 0.1), seconds=0.0)


class _HornFabSolver:
    name = "formula"

    def solve(self, mesh, spec):
        o, f = spec.observation, np.asarray(spec.freqs_hz, float)
        ang = arc_angles_deg(o.angle_count)
        nt, nph = balloon_grid_shape(o.balloon_points)
        th, ph = np.meshgrid(np.linspace(0, 180, nt), np.arange(nph) * 360 / nph, indexing="ij")
        dirs = balloon_dirs_from_angles(th.ravel(), ph.ravel())
        h, v, b = ours(_arc(ang, "h"), f), ours(_arc(ang, "v"), f), ours(D * dirs, f)
        z = np.full(len(f), 0.8 - 0.2j)
        return SolveOutcome(True, Response(f, ang, ang.copy(), spl_from_pressure(h), spl_from_pressure(v), dirs,
                                           spl_from_pressure(b), z, h, v, b, "formula", None, {"balloon_grid": [nt, nph]}), 0.1, None, "")


@pytest.fixture
def stored(tmp_path, monkeypatch):
    """(runs folder, run id, design hash) of one horn found by a HornFab search."""
    monkeypatch.setattr(ev_mod, "build_mesh", _mesh)
    monkeypatch.setattr(link, "build_mesh", _mesh)
    raw = yaml.safe_load((ROOT / "examples" / "osse_baseline.yaml").read_text(encoding="utf-8"))
    raw["solve"]["distance_m"] = D
    raw["solve"]["screen_grid"] = {"freqs_hz": [float(x) for x in np.geomspace(600, 3000, 6)]}
    raw["target"] = {**raw["target"], "band_lo_hz": 700.0, "band_hi_hz": 3000.0}
    cfg = link._load_cfg(yaml.safe_dump(raw))
    runs = tmp_path / "runs"
    run = rundir.new_run_dir(runs, "screen")
    rundir.write_config_snapshot(run, cfg)
    rundir.write_json_atomic(run / "run.json", {"run_id": run.name, "config_name": cfg.name, "family": cfg.family, "mode": "screen",
                                                "config": cfg.raw, "status": "finished"})
    space = DesignSpace.from_config(cfg)
    ev = ev_mod.evaluate(space.seed, space, cfg, "screen", run, None, _HornFabSolver(),
                         ctx=ev_mod.make_context(cfg, None, ndjson=run / "search.ndjson"))
    assert not ev.error, ev.error
    return runs, run.name, ev.design_hash


def _deliver(runs, rec, name="bl1", freqs=None, points=900, rough=0.0, drop=(), **over):
    """What the panel leaves in the shared folder after a solve: float32 frequencies, any order, the panel's own angles."""
    s = rec["solve"]
    f = np.geomspace(s["min_hz"], s["max_hz"], s["count"]) if freqs is None else np.asarray(freqs, float)
    f = np.random.default_rng(1).permutation(f).astype(np.float32)
    ang, dirs = np.arange(-180, 180.1, s["angle_step_deg"]), D * fibonacci_sphere(points)
    arrays = {"f": f, "h": theirs(_arc(ang, "h"), f), "h_angles": ang, "h_points": _arc(ang, "h"),
              "v": theirs(_arc(ang, "v"), f), "v_angles": ang, "v_points": _arc(ang, "v"),
              "sphere": theirs(dirs, f) * (1 + rough * np.sin(40 * dirs[:, 0])), "sphere_points": dirs, "throat_area_m2": AREA,
              "impedance": np.full(len(f), (0.8 + 0.2j) * RHO_BL * C_AIR * AREA)}
    box = link.folder(runs) / "from_bl"
    box.mkdir(parents=True, exist_ok=True)
    built = link.build(rec, box.parent / ("built_" + name))
    meta = {"protocol": link.PROTOCOL, "bl_run": name, "recipe": rec, "mesh_sha256": built["sha256"]["reduced"], "scale": 1.0,
            "offset_m": [0, 0, 0], "alone": True, "air": [RHO_BL, 343.0], "symmetry": "xy", "distance_m": D, "seconds": 1.0,
            "engine": {"name": "BEAT Engine", "version": "0.15.0"}, "app": {"name": "Boundary Lab"}, **over}
    np.savez(box / f"{name}.npz", **{k: v for k, v in arrays.items() if k not in drop})
    (box / f"{name}.json").write_text(json.dumps(meta))
    return box / f"{name}.json"


# ------------------------------------------------------------------ out


def test_a_recipe_gives_back_the_same_horn_and_boundary_labs_list_lands_on_its_frequencies(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    assert link.horn_of(rec)[0].hash() == h and rec["horn"]["score"] is not None
    assert "locked" not in rec and {s["key"] for s in rec["sliders"]} == set(rec["knobs"])
    assert rec["solve"]["exact"] and rec["solve"]["distance_m"] == D
    built = link.build(rec, runs / "out")
    assert built["design"] == h and built["symmetry"] == "xy"
    assert built["sha256"]["reduced"] == link._sha256(runs / run / "designs" / h / "mesh.msh")
    assert len(mshio.read_msh(runs / "out" / "full.msh").tri) == 12        # four quarters of three triangles


def test_every_slider_has_words_even_when_the_catalogue_has_none():
    assert link._spelled("g_angle_h_deg") == ("Angle horizontal", "°") and link._spelled("g_apex_shift_v") == ("Apex shift vertical", "")
    _kind, names = link._labels("FREEFORM", {"g_angle_d_deg": 1.0, "g_width_mm": 1.0})
    assert names == {"g_angle_d_deg": ("Angle diagonal", "°"), "g_width_mm": ("Mouth width", "mm")}


def test_a_list_with_odd_extra_points_says_it_is_not_exact():
    assert link.frequency_plan([500, 1000, 2000, 4000], 500)["exact"]
    below = link.frequency_plan([330, 500, 1000, 2000, 4000], 500)          # the odd one is not scored, so it is let go
    assert below == {"min_hz": 500, "max_hz": 4000, "count": 4, "exact": True}
    assert not link.frequency_plan([500, 730, 1000, 1111, 2000, 4000], 500)["exact"]


def test_the_starter_project_opens_with_the_runs_own_settings(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    p = json.loads(link.save_starter(runs, rec).read_text())
    doc, pref = p["generator_documents"][0], p["project_preferences"]
    assert doc["provider_id"] == json.loads((PLUGIN / "provider.json").read_text())["id"] and doc["source"]["draw_on_open"]
    assert p["symmetry"] == "off" and p["active_generator_document_id"] == doc["id"]
    assert (pref["freq_min_hz"], pref["freq_max_hz"], pref["freq_count"]) == (600, 3000, rec["solve"]["count"])
    assert pref["spherical_sampling_enabled"] and pref["polar_observation_distance_m"] == D


# ------------------------------------------------------------------ and back


def test_the_same_field_scores_the_same_in_both_programs(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    out = link.file_solve(runs, _deliver(runs, rec))
    assert out["score"] == pytest.approx(rec["horn"]["score"], abs=2e-3)
    assert out["fair"] and out["notes"] == [] and not out["edited"] and out["design"] == h
    assert out["parent"]["same_points"] == pytest.approx(rec["horn"]["score"], abs=1e-6)
    filed = json.loads((runs / out["run"] / "run.json").read_text())
    assert filed["backend"] == "boundary_lab" and filed["boundary_lab"]["parent_run"] == run and filed["status"] == "finished"
    assert filed["best"]["design_hash"] == h and link.results(runs) == [out]
    got, was = (link.load_response(runs / r / "designs" / h / "response.npz") for r in (out["run"], run))
    np.testing.assert_allclose(got.p_h, was.p_h, rtol=2e-4)                 # level and phase, not only shape
    np.testing.assert_allclose(got.p_balloon, was.p_balloon, atol=2e-3 * np.abs(was.p_balloon).max())
    np.testing.assert_allclose(got.z_throat, was.z_throat, rtol=1e-5)


def test_the_same_solve_filed_twice_is_one_result(stored):
    runs, run, h = stored
    p = _deliver(runs, link.recipe(runs / run, run, h))
    assert link.file_solve(runs, p) == link.file_solve(runs, p) and len(link.results(runs)) == 1


def test_a_changed_horn_is_a_new_design_beside_the_first(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    first = link.file_solve(runs, _deliver(runs, rec, "a"))
    rec["knobs"]["a_deg"] += 2.0
    second = link.file_solve(runs, _deliver(runs, rec, "b"))
    assert second["edited"] and second["design"] != h and second["run"] == first["run"]
    assert len(list((runs / first["run"] / "designs").iterdir())) == 2


@pytest.mark.parametrize("over, drop, says", [
    ({"mesh_sha256": "0" * 64}, (), "not the one that was solved"),
    ({"symmetry": "off"}, (), "Symmetry was changed"),                       # a quarter horn solved without its mirrors
    ({"air": [1.21, 340.0]}, (), "sound speed of 340"),
    ({"scale": 1.1}, (), "resized in Boundary Lab"),
    ({}, ("sphere", "sphere_points"), "spherical sampling"),
    ({"points": 60}, (), "only 60 sphere samples"),
])
def test_a_solve_that_cannot_be_judged_is_refused_in_plain_words_and_files_no_score(stored, over, drop, says):
    runs, run, h = stored
    with pytest.raises(link.LinkRefusal, match=says):
        link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h), drop=drop, **over))
    assert link.results(runs) == [] and len(list(runs.glob("2*"))) == 1


def test_a_project_from_someone_else_cannot_point_outside_the_runs_folder(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    rec["horn"]["run"] = "..~..~secret"
    with pytest.raises(link.LinkRefusal, match="does not name a HornFab run"):
        link.file_solve(runs, _deliver(runs, rec))


@pytest.mark.parametrize("over, says", [
    ({"alone": False}, "with other parts"), ({"offset_m": [0, 0.1, 0]}, "moved off centre"), ({"rough": 0.02}, "too coarse")])
def test_a_solve_of_something_else_is_scored_but_never_called_the_same_test(stored, over, says):
    runs, run, h = stored
    out = link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h), **over))
    assert not out["fair"] and any(says in n for n in out["notes"])


def test_a_score_that_needs_the_throat_load_says_so_instead_of_showing_a_penalty(stored, monkeypatch):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    real = ev_mod.evaluate

    def needs_load(*a, **k):
        ev = real(*a, **k)
        return dataclasses.replace(ev, objective=1000.0, terms={**ev.terms, "penalty": 1000.0})

    p = _deliver(runs, rec, drop=("impedance", "throat_area_m2"), alone=False)
    monkeypatch.setattr(ev_mod, "evaluate", needs_load)
    out = link.file_solve(runs, p)
    assert out["score"] is None and "needs the throat load" in out["refused"] and out["width_deg"][0] > 0 and not out["fair"]


def test_the_placeholder_for_not_measured_is_never_shown_as_a_score(stored, monkeypatch):
    """Newer runs answer 700 when the solve doesn't reach the goal's whole band. That is not a score."""
    runs, run, h = stored
    real = ev_mod.evaluate

    def too_narrow(*a, **k):
        ev = real(*a, **k)
        return dataclasses.replace(ev, objective=700.0, terms={**ev.terms, "fit_raw": 700.0, "fit_reason": "h: stored grid does not bracket"})

    p = _deliver(runs, link.recipe(runs / run, run, h), freqs=np.geomspace(700, 1500, 4))
    monkeypatch.setattr(ev_mod, "evaluate", too_narrow)
    out = link.file_solve(runs, p)
    assert out["score"] is None and not out["fair"] and "doesn't cover this goal. Solve 6 from 600 to 3000 Hz" in out["refused"]


def test_other_frequencies_are_never_called_the_same_test(stored):
    runs, run, h = stored
    out = link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h), freqs=np.geomspace(700, 2800, 7)))
    assert not out["fair"] and "not the same test" in " ".join(out["notes"])
    with pytest.raises(link.LinkRefusal, match="inside this horn's range"):
        link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h), "high", freqs=[4000, 5000, 6000]))


def test_a_stored_mesh_that_can_no_longer_be_made_is_scored_but_never_called_the_same_test(stored):
    """The run is from an older mesher: its archived mesh isn't the one this HornFab draws, which is the one that was solved."""
    runs, run, h = stored
    old = runs / run / "designs" / h / "mesh.msh"
    old.write_bytes(old.read_bytes().replace(b"SD1G0", b"SD1G9"))
    out = link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h)))
    assert not out["fair"] and out["score"] is not None and "older HornFab" in out["notes"][0]


@pytest.mark.parametrize("setting, says", [({"source_motion": "axial"}, "stiff piston"), ({"near_correction": True}, "close-surface"),
                                           ({"source_profile_alpha": 0.3}, "louder in the middle")])
def test_a_horn_solved_with_settings_boundary_lab_would_leave_out_is_refused_by_name(stored, setting, says):
    runs, run, h = stored
    path = runs / run / "config.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["solve"].update(setting, backend="beat_cpu")
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(link.LinkRefusal, match=says):
        link.recipe(runs / run, run, h)


def test_with_other_frequencies_a_change_is_compared_with_the_stored_horn_solved_the_same_way(stored):
    runs, run, h = stored
    rec, f = link.recipe(runs / run, run, h), np.geomspace(700, 2800, 7)
    changed = json.loads(json.dumps(rec))
    changed["knobs"]["a_deg"] += 2.0
    early = link.file_solve(runs, _deliver(runs, changed, "early", freqs=f))
    assert not early["fair"] and "Solve the stored horn here once" in early["notes"][0]
    base = link.file_solve(runs, _deliver(runs, rec, "base", freqs=f))
    assert not base["fair"] and "compared with this solve" in base["notes"][0]
    changed["knobs"]["a_deg"] += 1.0
    late = link.file_solve(runs, _deliver(runs, changed, "late", freqs=f))
    assert late["fair"] and late["parent"]["same_points"] == base["score"] and late["parent"]["score"] == rec["horn"]["score"]
    coarse = link.file_solve(runs, _deliver(runs, changed, "coarse", freqs=f, rough=0.02))
    assert not coarse["fair"]                                                # a doubtful solve is never compared


# ------------------------------------------------------------------ the browser app's side


def test_an_open_panel_gets_the_horn_and_a_closed_one_is_started_with_it(stored, tmp_path, monkeypatch):
    runs, run, h = stored
    app, body = App(tmp_path, runs=runs), {"run": run, "design": h}
    with pytest.raises(ValueError, match="isn't connected yet"):
        app.post("/api/boundary-lab/send", body)
    fake = tmp_path / "bl.exe"
    fake.touch()
    link.folder(runs).mkdir(exist_ok=True)
    (link.folder(runs) / "install.json").write_text(json.dumps({"command": [str(fake)], "cwd": str(tmp_path)}))
    (tmp_path / "boundary_lab_gpu_choice.txt").write_text("GPU-abc\n")
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    started = []
    monkeypatch.setattr(page.subprocess, "Popen", lambda argv, **kw: started.append((argv, kw)))
    assert app.post("/api/boundary-lab/send", body)["sent"] == "opening"
    (argv, kw), = started
    assert argv[0] == str(fake) and json.loads(Path(argv[1]).read_text())["schema_version"] == 10
    assert kw["env"]["CUDA_VISIBLE_DEVICES"] == "GPU-abc"
    assert app.post("/api/boundary-lab/send", body)["sent"] == "starting" and len(started) == 1     # an impatient second click
    for waiting in (link.folder(runs) / "to_bl").iterdir():
        waiting.unlink()
    (link.folder(runs) / "panel.json").touch()
    assert app.post("/api/boundary-lab/send", body)["sent"] == "panel" and len(started) == 1
    sent, = (link.folder(runs) / "to_bl").iterdir()
    assert json.loads(sent.read_text())["horn"]["design"] == h
    link.save_starter(runs, link.recipe(runs / run, run, h))                 # a horn nobody picked up never beats a newer one
    assert not list((link.folder(runs) / "to_bl").iterdir())
    assert app.get("/api/boundary-lab", {}) == {"installed": True, "open": True, "results": [], "speakers": []}
    assert not any(p.name.startswith(".") for p in runs.glob("2*"))          # the shared folder is not a run


@pytest.mark.parametrize("body", [{}, {"run": "../..", "design": "0" * 12}, {"run": "20260101T000000Z-screen-000000", "design": "x/../y"}])
def test_a_bad_address_is_refused(stored, tmp_path, body):
    with pytest.raises((ValueError, FileNotFoundError)):
        App(tmp_path, runs=stored[0]).post("/api/boundary-lab/send", body)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_the_result_line_in_the_browser_code():
    done = subprocess.run([shutil.which("node"), str(ROOT / "tests/boundary_lab.mjs")], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-3000:]


# ------------------------------------------------------------------ horns, types and goals to pick from


GOAL = "home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"


def test_only_goals_with_one_steady_angle_that_load_today_are_offered():
    got = library.goals()
    assert GOAL in [g["id"] for g in got] and len({g["name"] for g in got}) == len(got)
    for g in got:
        assert config_mod.load_brief(library.BRIEFS / g["id"])["objective"]["constancy"]
    assert not any("steady_2026-12-08.yaml" in g["id"] for g in got)         # the settings check turns that one down
    assert next(g for g in got if g["id"] == GOAL)["name"].startswith("80 × 50°, 900 Hz to 8 kHz, up to 500 mm wide")


def test_every_horn_type_has_a_name_and_a_group():
    kinds = library.types()
    assert len(kinds) == len(library.catalog()) and set(library.NAMES) == set(library.catalog())
    assert {k["group"] for k in kinds} <= set(library.GROUPS.values()) and len({k["name"] for k in kinds}) == len(kinds)


@pytest.mark.parametrize("kind", ["osse_baseline", "conical", "rosse_baseline", "icw_rollback", "freeform_hv", "salmon_elliptical"])
def test_a_type_starts_from_its_own_shape_and_a_goal_never_changes_the_horn(tmp_path, kind):
    got = library.horn(tmp_path, {"type": kind})
    rec = got["recipe"]
    assert rec["horn"]["run"] == "" and rec["horn"]["score"] is None and rec["goal"]["own"] and rec["sliders"]
    design = link.horn_of(rec)[0]
    assert design.hash() == rec["horn"]["design"]
    judged = library.horn(tmp_path, {"recipe": rec, "goal": GOAL})["recipe"]
    assert judged["goal"] == {"id": GOAL, "name": "80 × 50°, 900 Hz to 8 kHz, up to 500 mm wide", "version": 11, "own": False}
    assert link.horn_of(judged)[0].hash() == design.hash()
    cfg = link._load_cfg(judged["config"])
    assert cfg.objective_version == 11 and cfg.target_raw["coverage_v_deg"] == 50.0
    back = library.horn(tmp_path, {"recipe": judged, "goal": ""})["recipe"]
    assert back["config"] == rec["config"] and back["goal"]["own"]


def test_a_moved_slider_survives_a_change_of_goal(tmp_path):
    rec = library.horn(tmp_path, {"type": "osse_baseline"})["recipe"]
    moved = json.loads(json.dumps(rec))
    moved["knobs"]["a_deg"] += 1.5
    got = library.horn(tmp_path, {"recipe": moved, "goal": GOAL})
    assert got["recipe"]["knobs"] == moved["knobs"] and got["stored_knobs"] == rec["knobs"] and got["own_goal"] == rec["goal"]


def test_a_type_that_cannot_be_used_says_why(tmp_path):
    with pytest.raises(link.LinkRefusal, match="several drivers"):
        library.horn(tmp_path, {"type": "meh_t1_search"})
    with pytest.raises(link.LinkRefusal, match="CAD"):
        library.horn(tmp_path, {"type": "multicell_3x3"})
    with pytest.raises(link.LinkRefusal, match="doesn't fit the limits of that goal"):
        library.horn(tmp_path, {"type": "cone_plughorn_7sh", "goal": GOAL})
    with pytest.raises(link.LinkRefusal, match="no goal by that name"):
        library.horn(tmp_path, {"type": "conical", "goal": "../../pyproject.toml"})
    with pytest.raises(link.LinkRefusal, match="does not name a HornFab run"):
        library.horn(tmp_path, {"run": "../..", "design": "0" * 12})


def _start(stored, tmp_path):
    """The stored run's settings as a horn type would give them: a starting shape without a run."""
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    return runs, {**rec, "horn": {**rec["horn"], "run": "", "score": None}}


def test_a_starting_shape_is_filed_and_only_compared_with_itself(stored, tmp_path):
    runs, rec = _start(stored, tmp_path)
    first = link.file_solve(runs, _deliver(runs, rec, "t1"))
    assert first["score"] is not None and not first["fair"] and first["parent"]["score"] is None
    assert first["goal"] == rec["goal"]["name"] and "compared with this solve" in first["notes"][0]
    changed = json.loads(json.dumps(rec))
    changed["knobs"]["a_deg"] += 2.0
    second = link.file_solve(runs, _deliver(runs, changed, "t2"))
    assert second["fair"] and second["edited"] and second["parent"]["same_points"] == first["score"] and second["run"] == first["run"]


def test_a_starting_shape_can_be_tried_at_any_distance(stored, tmp_path):
    """A window keeps its own distance. A new type has no run to match, so its changes are still compared."""
    runs, rec = _start(stored, tmp_path)
    cfg = yaml.safe_load(rec["config"])
    cfg["solve"]["distance_m"] = 10.0
    rec["config"] = yaml.safe_dump(cfg)
    first = link.file_solve(runs, _deliver(runs, rec, "d1"))
    changed = json.loads(json.dumps(rec))
    changed["knobs"]["a_deg"] += 2.0
    assert not any("Measured at" in n for n in first["notes"]) and link.file_solve(runs, _deliver(runs, changed, "d2"))["fair"]


def test_scores_for_different_goals_are_never_compared(stored):
    runs, run, h = stored
    rec = link.recipe(runs / run, run, h)
    own = link.file_solve(runs, _deliver(runs, rec, "g1"))
    assert own["fair"] and own["parent"]["score"] is not None
    other = json.loads(json.dumps(rec))
    other["goal"] = {"id": "x.yaml", "name": "another goal", "version": rec["goal"]["version"], "own": False}
    changed = json.loads(json.dumps(other))
    changed["knobs"]["a_deg"] += 2.0
    out = link.file_solve(runs, _deliver(runs, changed, "g2"))
    assert not out["fair"] and out["parent"]["score"] is None and out["run"] != own["run"] and out["goal"] == "another goal"
    link.file_solve(runs, _deliver(runs, other, "g3"))
    again = link.file_solve(runs, _deliver(runs, changed, "g4"))
    assert again["fair"] and again["parent"]["same_points"] is not None


def test_whole_hertz_still_reach_the_end_of_a_goals_band():
    want = [250.0, 1000.0, 12699.21]
    got = link._named(np.array([250.0, 1234.567, 12699.0]), want, 12699.21)
    assert got.tolist() == [250.0, 1234.57, 12699.21]


def test_a_scored_horn_over_the_goals_size_says_so():
    brief = {"envelope": {"max_mouth_w_mm": 500, "max_mouth_h_mm": 390, "max_depth_mm": 300, "enforce": False, "max_utilization": 1.3}}
    quarter = np.array([[0, 0, -0.003], [0.28, 0.175, 0.255]])
    whole = np.array([[-0.28, -0.175, -0.003], [0.28, 0.175, 0.255]])
    assert link._over_size(quarter, brief) == link._over_size(whole, brief) == "This horn is over the goal's size: 560 mm wide, the goal says 500."
    assert link._over_size(quarter * [0.89, 1, 1.2], brief) == "" == link._over_size(quarter, {})


def test_an_angle_is_judged_only_where_the_goal_judges_it():
    from types import SimpleNamespace
    f = np.array([800.0, 1000.0, 1600.0, 4000.0, 8000.0])
    m = SimpleNamespace(bw_h_deg=np.array([120.0, 80, 80, 80, 80]), bw_v_deg=np.array([150.0, 110, 48, 50, 52]), di_db=np.array([5.0, 8, 9, 10, 11]))
    corridor = lambda lo: [{"hz": lo}, {"hz": 8000}]  # noqa: E731
    target = {"band_lo_hz": 900, "band_hi_hz": 8000, "coverage_h_deg": 80, "coverage_v_deg": 50, "coverage_profile": {"h": corridor(900), "v": corridor(1600)}}
    held = link._held(m, f, target)
    assert held["width_deg"] == [80.0, 50.0] and held["judged_hz"] == [[900, 8000], [1600, 8000]] and held["wander_deg"][0] == 0
    m.bw_v_deg[3] = np.nan
    assert link._held(m, f, target)["width_deg"] == [80.0, None]


def test_the_library_command_answers_with_the_three_lists_and_draws_pictures(stored, monkeypatch):
    runs, run, h = stored
    ask = link.folder(runs) / "ask" / "one"
    ask.mkdir(parents=True)
    drawn = []
    monkeypatch.setattr(library, "draw", lambda r, rows, kinds: drawn.append((rows, kinds)))
    assert link.main(["library", str(ask)]) == 0
    got = json.loads((ask / "answer.json").read_text(encoding="utf-8"))
    assert [(x["run"], x["design"]) for x in got["horns"]] == [(run, h)] and got["types"] and got["goals"] and len(drawn) == 1
    (ask / "ask.json").write_text(json.dumps({"run": run, "design": h}))
    assert link.main(["horn", str(ask)]) == 0
    assert json.loads((ask / "answer.json").read_text(encoding="utf-8"))["recipe"]["horn"]["design"] == h
    (ask / "ask.json").write_text(json.dumps({"type": "nothing like it"}))
    assert link.main(["horn", str(ask)]) == 2
    assert not json.loads((ask / "answer.json").read_text(encoding="utf-8"))["ok"]
    from PIL import Image
    out = library.picture(runs / run / "designs" / h / "mesh.msh", runs / "p.png")
    assert Image.open(out).size == (176, 176) and Image.open(out).getextrema()[3][1] == 255


def test_a_project_saved_by_the_first_panel_still_opens(stored):
    runs, run, h = stored
    old = link.recipe(runs / run, run, h)
    del old["goal"]
    old["protocol"] = 1
    assert link.file_solve(runs, _deliver(runs, old))["fair"]


# ------------------------------------------------------------------ the plugin


def test_the_plugin_never_imports_hornfab_and_agrees_on_the_version():
    text = {p.name: p.read_text(encoding="utf-8") for p in (PLUGIN / "panel").glob("*.py")}
    assert not any(re.search(r"^\s*(import|from)\s+hornlab", t, re.M) for t in text.values())
    assert f"PROTOCOL = {link.PROTOCOL}\n" in text["shared.py"]
    assert f'MODULE = "{link.__name__}"' in text["shared.py"] and f'"{link.FOLDER}"' in text["shared.py"]


def test_a_file_held_by_another_program_for_a_moment_is_waited_for(tmp_path, monkeypatch):
    """Windows refuses to replace a file someone is reading. The panel must not lose a solve over that."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("panel_shared", PLUGIN / "panel" / "shared.py")
    shared = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shared)
    real, tries = shared.os.replace, []

    def held_twice(a, b):
        tries.append(a)
        if len(tries) < 3:
            raise PermissionError("in use")
        return real(a, b)
    monkeypatch.setattr(shared.os, "replace", held_twice)
    shared.write(tmp_path / "x.json", {"a": 1})
    assert json.loads((tmp_path / "x.json").read_text()) == {"a": 1} and len(tries) == 3


def test_the_installer_adds_one_folder_and_will_not_replace_a_strangers(tmp_path):
    sys.path.insert(0, str(PLUGIN.parent))
    try:
        import install
    finally:
        sys.path.pop(0)
    bl, runs = tmp_path / "bl", tmp_path / "runs"
    (bl / "src" / "blab").mkdir(parents=True)
    with pytest.raises(SystemExit, match="is not a Boundary Lab that can start"):
        install.install(bl, runs)
    (bl / ".venv" / "Scripts").mkdir(parents=True)
    (bl / ".venv" / "Scripts" / "python.exe").touch()
    (bl / "src" / "blab" / "gui.py").write_text("def main(argv): del argv")
    with pytest.raises(SystemExit, match="older than release 0.5.1"):
        install.install(bl, runs)
    assert not (bl / "geometry_providers").exists()
    (bl / "src" / "blab" / "gui.py").write_text('arg.lower().endswith((".blab", ".blab.json"))')
    for _ in range(2):                                                       # the second time replaces our own copy
        target = install.install(bl, runs, Path(sys.executable))
    assert target == bl / "geometry_providers" / "hornfab" and (target / "panel" / "editor.py").is_file()
    kept = json.loads((target / "hornfab.json").read_text())
    assert kept["runs"] == str(runs) and all(k.upper() == "PATH" or k.upper().startswith("JULIA_") for k in kept["env"])
    assert json.loads((runs / ".boundary_lab" / "install.json").read_text())["command"][1:] == ["-m", "blab.cli", "gui"]
    (target / "provider.json").write_text('{"id": "someone.else"}')
    with pytest.raises(SystemExit, match="Nothing was changed"):
        install.install(bl, runs)
    app = tmp_path / "app"
    app.mkdir()
    (app / "Boundary Lab.exe").touch()
    assert install.places(app) == (app / "resources" / "geometry_providers", [str(app / "Boundary Lab.exe")])


# ------------------------------------------------------------------ the conversions on their own


@pytest.mark.parametrize("symmetry", ["xy", "x", "off"])
def test_a_rebuilt_sphere_knows_its_own_error(symmetry):
    f, seen, fresh = np.array([800.0, 3000.0]), fibonacci_sphere(900), fibonacci_sphere(331)
    check = fibonacci_sphere(75)
    fit = dialect.sphere_fit(seen, ours(D * seen, f), symmetry, check, ours(D * check, f))
    off = np.abs(fit.at(fresh) - ours(D * fresh, f)).max() / np.abs(ours(D * fresh, f)).max()
    assert off < 1e-4 and fit.error.max() < 1e-4


def test_conversions_undo_each_other():
    f, p = np.array([500.0, 5000.0]), np.array([[1 + 2j], [3 - 1j]])
    np.testing.assert_allclose(dialect.pressure_to_bl(dialect.pressure_from_bl(p, f, 1.21), f, 1.21), p)
    np.testing.assert_allclose(dialect.impedance_to_bl(dialect.impedance_from_bl(p[:, 0], AREA, 1.21), AREA, 1.21), p[:, 0])


def test_the_frozen_config_reader_accepts_a_filed_run(stored):
    runs, run, h = stored
    out = link.file_solve(runs, _deliver(runs, link.recipe(runs / run, run, h)))
    cfg = config_mod.load_config(runs / out["run"] / "config.yaml")
    assert cfg.name.endswith("in Boundary Lab") and DesignSpace.from_config(cfg).keys()


# ------------------------------------------------------------------ whole speakers and nights


def _speaker(**over):
    from hornlab_search.system.boundarylab import speaker as sp
    f = np.geomspace(300, 4000, 28)
    s = {"name": "882 Hz", "ref_hz": 900.0, "crossing_hz": 882.0, "horn_hz": 958.6, "woofer_hz": 1133.4, "horn_slope": "LR2", "woofer_slope": "LR8", "delay_ms": 0.146,
         "horn_gain_db": 5.8, "polarity": 1.0, "loss": 1.6, **over}
    phase = np.exp(-1j * f / 700)
    return sp, sp.Speaker("x", Path("."), {"box": "10in_28L"}, {"882 Hz": s}, "run", f, (0.8 + f / 9000) * phase, 1.7 / (1 + (f / 2500) ** 2) * phase ** 2)


def _their_channel(c, f, volts=2.83):
    """Boundary Lab's own channel formula (blab/channel_synthesis.py, exp(+iwt)), written out here from its source."""
    from scipy import signal
    out = 10 ** (c["level_db"] / 20) * c["polarity"] * np.exp(-2j * np.pi * f * c["delay_ms"] / 1000)
    for x in (c["hpf"], c["lpf"]):
        if x:
            order = x["order"] // 2 if x["filter"] == "linkwitz_riley" else x["order"]
            h = signal.freqs(*signal.butter(order, 2 * np.pi * x["frequency_hz"], x["type"], analog=True), worN=2 * np.pi * f)[1]
            out = out * (h * h if x["filter"] == "linkwitz_riley" else h)
    return out


@pytest.mark.parametrize("over", [{}, {"delay_ms": -0.39, "polarity": -1.0, "horn_slope": "LR4"}])
@pytest.mark.parametrize("real_woofer", [False, True])
def test_the_solved_crossover_sums_the_same_in_boundary_labs_channels(over, real_woofer):
    from hornlab_search.gui.data_installed_directivity import _solved_branches
    sp, s = _speaker(**over)
    f, setting = s.freqs, s.settings["882 Hz"]
    h, w = _solved_branches({"freqs": f, "on_col": 0, "H0": s.horn[:, None], "W0": s.woofer[:, None]}, setting)
    ours = (h + w)[:, 0]
    push = 240.0                                                             # the real cone's acceleration at the channel's voltage
    c = sp.channels(s, "882 Hz", push if real_woofer else None)
    iw = 2j * np.pi * f
    theirs = s.horn * iw * _their_channel(c["horn"], f) + s.woofer * (push if real_woofer else iw) * _their_channel(c["woofer"], f)
    theirs = theirs if real_woofer else theirs / iw
    gap = 20 * np.log10(np.abs(theirs / ours))
    assert np.ptp(gap) < 0.02 and all(x["delay_ms"] >= 0 for x in c.values())


def test_positions_are_whole_millimetres_and_keep_the_gap():
    from hornlab_search.system.boundarylab import speaker as sp
    horn, box = sp.places({"frame_origin_m": [0, 0.39636, 0], "horn_translation_m": [0, 0.31074, -0.11404]})
    assert box == [0, -396, 0] and horn == [0, -85, -114]


def test_a_speakers_horn_that_cannot_be_drawn_coarsely_is_drawn_finer(tmp_path, monkeypatch):
    from hornlab_search.system.boundarylab import speaker as sp
    _, s = _speaker()
    s.case.update(box_parameters={"driver_diameter_m": 0.21, "width_m": 0.3, "height_m": 0.47, "depth_m": 0.32}, frame_origin_m=[0, 0.4, 0],
                  horn_translation_m=[0, 0.3, -0.1], distance_m=10.0)
    asked, says = [], "ValueError: HornFab can't draw this shape: the wall cuts through itself"
    monkeypatch.setattr(sp, "find", lambda *_: s)
    monkeypatch.setattr(sp, "horn_recipe", lambda _runs, _sp, epw: {"epw": epw})
    build = lambda good: lambda _i, spec: asked.append(spec["tabs"][1]["source"]["epw"]) or ({"ok": asked[-1] >= good, "message": says, "project": "p"})  # noqa: E731
    go = lambda: sp.project(tmp_path, tmp_path, "x", out=tmp_path / "x.blab.json", installed={"plugin": str(tmp_path / "p" / "hornfab")})  # noqa: E731
    monkeypatch.setattr(sp, "_build", build(6.8))
    assert go()["horn_epw"] == 6.8 and asked == [6.0, 6.8]
    asked.clear()
    monkeypatch.setattr(sp, "_build", build(99))
    with pytest.raises(link.LinkRefusal, match="can't draw this shape"):
        go()
    assert asked == list(sp.HORN_EPW)
    asked.clear()
    says = "ValueError: something else"
    with pytest.raises(link.LinkRefusal, match="something else"):
        go()
    assert asked == [6.0]                                  # another fault is not hidden behind a finer mesh


def test_a_night_runs_from_noon_to_noon():
    import datetime as dt

    from hornlab_search.system.boundarylab import nights
    local = lambda *a: dt.datetime(*a).astimezone().astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    assert nights.night_of(local(2026, 12, 17, 4, 7)) == nights.night_of(local(2026, 12, 16, 23, 0)) == "2026-12-16"
    assert nights.night_of(local(2026, 12, 17, 13, 0)) == "2026-12-17"


def test_last_nights_horns_are_ranked_only_within_one_goal(stored, monkeypatch):
    from hornlab_search.gui import data
    from hornlab_search.system.boundarylab import nights
    runs, run, h = stored
    mine = {**next(s for s in data.list_runs(runs) if s["id"] == run), "active": False}
    other = {**mine, "id": "other", "brief": "another goal", "best_j": -99.0, "n_ok": 0}
    monkeypatch.setattr(data, "list_runs", lambda _runs: [mine, other])
    real = data._resolve_run
    monkeypatch.setattr(data, "_resolve_run", lambda r, i: real(r, run))
    night, rows = nights.pick(runs, best=1)
    assert [(r["run"], r["design"]) for r in rows] == [(run, h)] and night == nights.night_of(mine.get("last") or mine["started"])
    s = rows[0]["solve"]
    back = dialect.pressure_from_bl(s["h"], s["f"], 1.21)
    np.testing.assert_allclose(back, np.load(runs / run / "designs" / h / "response.npz")["p_h"], rtol=1e-5)
    with pytest.raises(link.LinkRefusal, match="No night"):
        nights.pick(runs, best=2)
    monkeypatch.setattr(data, "list_runs", lambda _runs: [{**mine, "active": True}])
    with pytest.raises(link.LinkRefusal, match="No night"):                  # a night that is still running is left alone
        nights.pick(runs, best=1)


def test_the_app_hands_over_a_speaker_with_the_picked_crossover(tmp_path, monkeypatch):
    from hornlab_search.system.boundarylab import speaker as sp
    runs, asked, started = tmp_path / "runs", [], []
    link.folder(runs).mkdir(parents=True)
    fake = tmp_path / "python.exe"
    fake.touch()
    app = App(tmp_path, runs=runs)
    with pytest.raises(ValueError, match="isn't connected yet"):
        app.post("/api/boundary-lab/speaker", {"name": "wrap051"})
    (link.folder(runs) / "install.json").write_text(json.dumps({"command": [str(fake)], "cwd": str(tmp_path), "plugin": str(tmp_path / "p" / "hornfab")}))
    monkeypatch.setattr(sp, "project", lambda root, r, name, setting, installed: asked.append((name, setting)) or {"project": str(tmp_path / "s.blab.json"), "speaker": name, "setting": setting})
    monkeypatch.setattr(page.subprocess, "Popen", lambda argv, **kw: started.append(argv))
    got = app.post("/api/boundary-lab/speaker", {"name": "wrap051", "setting": "980 Hz"})
    assert asked == [("wrap051", "980 Hz")] and started == [[str(fake), str(tmp_path / "s.blab.json")]] and "980 Hz crossover" in got["note"]
    monkeypatch.setattr(link, "panel_open", lambda _runs: True)              # an open window loads it itself, and its solver stays warm
    got = app.post("/api/boundary-lab/speaker", {"name": "wrap051"})
    sent = [json.loads(p.read_text()) for p in (link.folder(runs) / "to_bl").glob("*.json")]
    assert got["sent"] == "panel" and len(started) == 1 and sent == [{"protocol": link.PROTOCOL, "open": str(tmp_path / "s.blab.json")}]


@pytest.mark.parametrize("box_air", [False, True])
def test_a_solved_speaker_comes_back_as_one_field_per_driver(tmp_path, monkeypatch, box_air):
    """The same formula field stands in for both drivers. What HornFab files must be what it would have solved itself."""
    from hornlab_search.system.boundarylab import speaker as sp
    root, runs, f = tmp_path, tmp_path / "runs", np.geomspace(300, 3000, 8)
    ang = arc_angles_deg(73)
    th, ph = np.meshgrid(np.linspace(0, 180, 12), np.arange(24) * 15.0, indexing="ij")
    dirs = balloon_dirs_from_angles(th.ravel(), ph.ravel())
    parent = root / "system_runs" / "x" / "case"
    parent.mkdir(parents=True)
    np.savez(parent / "fields.npz", angles_deg=ang, balloon_dirs=dirs, meta="{}")
    (parent / "mesh.msh").write_text("m")
    (parent / "mesh_meta.json").write_text("{}")
    (parent.parent / "crossovers.json").write_text(json.dumps({"schema": "s", "settings": [{"name": "882 Hz", "loss": 1.6}], "summary": {"score": 2.0}}))
    one = sp.Speaker("wrap9", parent, {"box": "10in_28L", "design_hash": "0" * 12, "status": "solved", "seconds": 9}, {}, "20260101T000000Z-screen-000000", f, f, f)
    monkeypatch.setattr(sp, "find", lambda _root, _name: one)
    monkeypatch.setattr(sp, "_score", lambda case, _horn: {"score": 1.5 if case == parent else 2.5, "crossover_hz": 900.0, "slope": "LR4", "id": "speaker_l_spk_v2"})
    all_round, sphere = np.arange(-180, 180.1, 2.5), D * fibonacci_sphere(900)
    volt = 3.0 / (2j * np.pi * f[:, None])                                   # a woofer on a voltage: constant acceleration, not constant velocity
    both = lambda pts: np.stack([theirs(pts, f), theirs(pts, f) * (volt if box_air else 1)], 1)  # noqa: E731
    box = link.folder(runs) / "from_bl"
    box.mkdir(parents=True)
    np.savez(box / "s1.npz", f=f, h=both(_arc(all_round, "h")), v=both(_arc(all_round, "v")), h_angles=all_round, h_points=_arc(all_round, "h"),
             v_points=_arc(all_round, "v"), sphere=both(sphere), sphere_points=sphere)
    kind = "voltage" if box_air else "normal_velocity"
    meta = {"kind": "speaker", "bl_run": "s1", "air": [RHO_BL, 343.0], "meshes": [{"id": "m", "sha256": "0", "offset_m": [0, 0, 0]}], "seconds": 2.0,
            "recipe": {"speaker": {"name": "wrap9", "setting": "882 Hz", "box": sp.BOX, "box_air": box_air}},
            "ports": [{"id": "a", "component": sp.HORN + "/source", "kind": "normal_velocity"}, {"id": "b", "component": sp.BOX + "/driver", "kind": kind}]}
    (box / "s1.json").write_text(json.dumps(meta))
    monkeypatch.setattr(sp, "ROOT", root)
    out = link.file_solve(runs, box / "s1.json")
    assert out["score"] == 2.5 and out["own_score"] == 1.5 and any("bare box" in n for n in out["notes"]) == box_air
    case = root / "system_runs" / "boundary_lab" / "cases" / out["filed"] / "case"
    with np.load(case / "fields.npz") as z:
        want = ours(_arc(ang, "h"), f)
        np.testing.assert_allclose(z["pressure"][:, 0, 0], want, rtol=2e-3)
        np.testing.assert_allclose(z["balloon_pressure"][:, 0], ours(D * dirs, f), atol=2e-3 * np.abs(want).max())
        ratio = z["pressure"][:, 1, 0] / want                                # the woofer: the same field, times its drive
        np.testing.assert_allclose(ratio, 3.0 if box_air else 1.0, rtol=2e-3)
        assert z["channel_tags"].tolist() == [2, 3]
    kept = json.loads((case / "case.json").read_text())
    assert kept["status"] == "solved" and kept["boundary_lab"]["box_air"] is box_air
    assert json.loads((case.parent / "crossovers.json").read_text()) == {"schema": "s", "settings": [{"name": "882 Hz", "loss": None}]}
    assert link.file_solve(runs, box / "s1.json") == out                     # the same solve again is not filed twice
    meta["bl_run"], meta["ports"] = "s2", meta["ports"][:1]
    (box / "s2.json").write_text(json.dumps(meta))
    shutil.copyfile(box / "s1.npz", box / "s2.npz")
    with pytest.raises(link.LinkRefusal, match="not the horn and the woofer"):
        link.file_solve(runs, box / "s2.json")
