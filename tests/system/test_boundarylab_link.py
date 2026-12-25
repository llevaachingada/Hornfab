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
from hornlab_search.system.boundarylab import dialect, link  # noqa: E402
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
    meta = {"protocol": 1, "bl_run": name, "recipe": rec, "mesh_sha256": built["sha256"]["reduced"], "scale": 1.0,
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
    assert app.get("/api/boundary-lab", {}) == {"installed": True, "open": True, "results": []}
    assert not any(p.name.startswith(".") for p in runs.glob("2*"))          # the shared folder is not a run


@pytest.mark.parametrize("body", [{}, {"run": "../..", "design": "0" * 12}, {"run": "20260101T000000Z-screen-000000", "design": "x/../y"}])
def test_a_bad_address_is_refused(stored, tmp_path, body):
    with pytest.raises((ValueError, FileNotFoundError)):
        App(tmp_path, runs=stored[0]).post("/api/boundary-lab/send", body)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_the_result_line_in_the_browser_code():
    done = subprocess.run([shutil.which("node"), str(ROOT / "tests/boundary_lab.mjs")], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-3000:]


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
