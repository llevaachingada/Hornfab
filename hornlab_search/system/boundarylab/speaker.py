"""A solved HornFab speaker as one Boundary Lab project: the horn, the ported box with its real woofer, and the solved crossover.

HornFab solves a speaker as one outside shape with two ideal stiff pistons, the horn's throat and the woofer's cone, and the port
shut. Boundary Lab adds the air in the box, the port and the motor. Same shapes, same position, so what differs is physics and not
bookkeeping. ``box_air=False`` builds the same project HornFab's way, to prove that.

What goes over is exact except for the position, which Boundary Lab stores in whole millimetres.

What comes back (:func:`file_solve`) is one sound field per driver, filed as a solved speaker of its own under ``system_runs/boundary_lab/``
and scored by ``system/speaker_score.py`` itself. The Speakers page lists it like any other.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from ...constants import C_AIR, RHO_AIR
from ...search import rundir
from . import dialect, link
from .motor_map import map_motor

ROOT = Path(__file__).resolve().parents[3]
#: The woofer each box was designed round (docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md).
WOOFERS = {"10in_28L": "faitalpro_10pr320", "12in": "faitalpro_12pr300"}
HORN, BOX = "hornfabhorn0", "hornfabbox00"
#: Boundary Lab moves an ideal source at constant velocity. A driver on constant voltage, HornFab's horn and the real woofer alike, has
#: constant acceleration above resonance. A first-order low-pass this low turns one into the other (0.2 degrees off at 300 Hz).
INTEGRATE_HZ = 1.0
#: Element sizes of the box in metres: cabinet, then cone and port. The whole speaker has to be solved without symmetry, because their
#: box plugin allows none, and with the air inside about 11,000 surface points is what 8 GB of graphics memory holds. HornFab's own
#: 14.3 and 6 mm run out of it. Checked in evidence E28: the sum stays within 0.2 dB of HornFab's finer solve.
BOX_MESH_M = (0.018, 0.012)
#: Boundary Lab's own air. The box brings it, and all air in a project must match.
AIR_BL = (1.21, 343.0)


@dataclass(frozen=True)
class Speaker:
    name: str
    case_dir: Path
    case: dict
    settings: dict                  # crossover name -> its solved values
    horn_run: str
    freqs: np.ndarray
    horn: np.ndarray                # (nf,) on-axis pressure per 1 m/s2, HornFab's sign turned round to exp(+iwt)
    woofer: np.ndarray


def find(root: Path, name: str, runs_root=None) -> Speaker:
    """A solved speaker by the name the Speakers page shows, from the solve its crossover was made on."""
    from ...gui.data_installed_directivity import crossover_settings
    from ...gui.data_installed_library import decode_ref
    from ...gui.data_speakers import speakers
    row = next((s for s in speakers(root, runs_root)["speakers"] if s["name"] == name), None)
    if row is None:
        raise link.LinkRefusal(f"There is no solved speaker called {name}.")
    if not row["crossovers"] or not row.get("horn_run"):
        raise link.LinkRefusal("This speaker has no solved crossover, or doesn't say which run its horn came from.")
    solve = max(row["solves"], key=lambda s: s["n_frequencies"] or 0)      # the finely spaced one, dense round the crossover
    case_dir = decode_ref(Path(root), solve["ref"], runs_root)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    if case["box"] not in WOOFERS or not case.get("box_parameters"):
        raise link.LinkRefusal("HornFab doesn't know which woofer belongs to this speaker's box.")
    with np.load(case_dir / "fields.npz", allow_pickle=False) as z:
        tags, mid = [int(t) for t in z["channel_tags"]], int(np.argmin(np.abs(z["angles_deg"])))
        on = np.conj(np.asarray(z["pressure"][:, :, 0, mid], dtype=complex))
        freqs = np.asarray(z["freqs_hz"], dtype=float)
    return Speaker(name, case_dir, case, crossover_settings(case_dir), row["horn_run"], freqs, on[:, tags.index(2)], on[:, tags.index(3)])


#: Horn mesh, elements per wavelength at the speaker's top frequency, coarsest first. The last one is what HornFab solved its speakers with.
#: Some wrapped horns can't be drawn coarsely, their thin wall would cut through itself, and the finer ones need more of the graphics card.
HORN_EPW = (6.0, 6.8, 8.0)


def horn_recipe(runs: Path, sp: Speaker, epw: float = HORN_EPW[0]) -> dict:
    """The speaker's own horn, meshed for the speaker's top frequency: the project has to be solved whole, not as a quarter."""
    rec = link.recipe(link.run_folder(runs, sp.horn_run, sp.case["design_hash"]), sp.horn_run, sp.case["design_hash"])
    raw = yaml.safe_load(rec["config"])
    raw["solve"].pop("freq_grid", None)
    raw["solve"]["screen_grid"] = {"freqs_hz": [float(f) for f in sp.freqs]}
    raw["solve"]["distance_m"] = float(sp.case["distance_m"])
    raw["mesh"]["epw"] = float(epw)
    rec["config"] = yaml.safe_dump(raw, sort_keys=False)
    if link.horn_of(rec)[0].hash() != sp.case["design_hash"]:
        raise link.LinkRefusal("The horn can't be drawn again exactly as it was in this speaker.")
    cfg = link._load_cfg(rec["config"])
    return {**rec, "solve": link.solve_plan(cfg, rec["solve"]["size_m"]), "whole": True}


def acceleration(motor: dict, area_m2: float, f_hz: float, volts: float = 2.83) -> float:
    """Cone acceleration of a real woofer well above its resonance, m/s2. Only sets the first guess of the horn's level."""
    w, a = 2 * np.pi * f_hz, np.sqrt(area_m2 / np.pi)
    mass = motor["mmd_kg"] + 2 * 8 / 3 * AIR_BL[0] * a ** 3
    zm = motor["rms_n_s_per_m"] + 1j * w * mass + 1 / (1j * w * motor["cms_m_per_n"])
    ze = motor["re_ohm"] + 1j * w * motor["le_h"]
    return float(abs(1j * w * volts * motor["bl_n_per_a"] / (ze * zm + motor["bl_n_per_a"] ** 2)))


def channels(sp: Speaker, setting: str, woofer_m_s2: float | None) -> dict:
    """HornFab's solved crossover in Boundary Lab's two channels.

    HornFab sets both drivers to the same on-axis level at ``ref_hz``, then adds the horn's gain. ``woofer_m_s2`` is what the real
    woofer's cone does there at the channel's voltage, and the horn then gets ``INTEGRATE_HZ``. None means both are ideal sources at
    1 m/s: their sum is HornFab's times one factor of frequency, the same for both.
    """
    s = sp.settings[setting]
    n = int(np.argmin(np.abs(sp.freqs - s["ref_hz"])))
    level = s["horn_gain_db"] + 20 * np.log10(abs(sp.woofer[n]) / abs(sp.horn[n]))
    slow = None
    if woofer_m_s2 is not None:                            # 1 m/s through the low-pass is an acceleration of 2 pi INTEGRATE_HZ
        level += 20 * np.log10(woofer_m_s2 / (2 * np.pi * INTEGRATE_HZ))
        slow = {"type": "lowpass", "filter": "butterworth", "order": 1, "frequency_hz": INTEGRATE_HZ}
    late = float(s["delay_ms"])                            # above zero HornFab delays the woofer, below zero the horn
    lr = lambda kind, slope, hz: {"type": kind, "filter": "linkwitz_riley", "order": int(slope.removeprefix("LR")), "frequency_hz": float(hz)}  # noqa: E731
    base = {"voltage_v": 2.83, "polarity": 1, "peq": [], "hpf": None, "lpf": None}
    return {"horn": {**base, "level_db": round(float(level), 3), "delay_ms": max(0.0, -late), "hpf": lr("highpass", s["horn_slope"], s["horn_hz"]), "lpf": slow},
            "woofer": {**base, "level_db": 0.0, "polarity": int(s["polarity"]), "delay_ms": max(0.0, late),
                       "lpf": lr("lowpass", s["woofer_slope"], s["woofer_hz"])}}


def places(case: dict) -> tuple[list[int], list[int]]:
    """(horn, box) positions in whole millimetres, seen from the point HornFab measures from. The gap between the two comes first."""
    origin = np.asarray(case["frame_origin_m"], float) * 1000
    box = np.round(-origin)
    return [int(x) for x in np.round(box + np.asarray(case["horn_translation_m"], float) * 1000)], [int(x) for x in box]


def _build(installed: dict, spec: dict) -> dict:
    """Boundary Lab's own code draws the parts and writes the project. ``{"ok": False, "message": ...}`` when it can't."""
    with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
        ask = Path(tmp) / "spec.json"
        ask.write_text(json.dumps(spec), encoding="utf-8")
        done = subprocess.run([installed["command"][0], str(Path(__file__).with_name("runner_tabs.py")), str(ask)], cwd=installed["cwd"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = next((x for x in done.stdout.splitlines() if x.startswith("ANSWER ")), None)
    return json.loads(line[7:]) if line else {"ok": False, "message": (done.stderr or done.stdout).strip()[-400:]}


def project(root: Path, runs: Path, name: str, setting: str = "", *, box_air: bool = True, damping: float = 0.0, out: Path | None = None,
            installed: dict | None = None) -> dict:
    """Write the project. ``{"project": path, "setting": name, "channels": {...}, ...}``.

    The box is bare inside, as their plugin draws it. ``damping`` is Boundary Lab's bulk loss factor for that air, a stand-in for lining
    and an assumption, not a measured one: 0.2 leaves its standing waves a Q of about 5.
    """
    installed = installed or link._read(link.folder(runs) / "install.json")
    if not installed:
        raise link.LinkRefusal("Boundary Lab isn't connected yet. Run the plugin installer first.")
    sp = find(root, name)
    setting = setting or min(sp.settings, key=lambda k: abs(sp.settings[k]["crossing_hz"] - 900.0))
    if setting not in sp.settings:
        raise link.LinkRefusal(f"{name} has no crossover called {setting}.")
    motor = map_motor(ROOT / "examples" / "systems" / "driver_ts" / f"{WOOFERS[sp.case['box']]}.yaml").parameters
    s, b = sp.settings[setting], sp.case["box_parameters"]
    real = acceleration(motor, np.pi * b["driver_diameter_m"] ** 2 / 4, s["ref_hz"]) if box_air else None
    horn_at, box_at = places(sp.case)
    piston = {"motion_profile": "rigid_translation", "motion_axis": [0, 0, 1]}
    lo, hi = float(sp.freqs[0]), float(sp.freqs[-1])
    corner = np.abs(np.asarray(box_at)) / 1000 + [b["width_m"] / 2, b["height_m"] / 2, b["depth_m"]]
    out = Path(out) if out else link.folder(runs) / "projects" / f"{name}{'' if box_air else '_no_box_air'}.blab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    chan = channels(sp, setting, real)
    for epw in HORN_EPW:
        rec = horn_recipe(runs, sp, epw) | {"speaker": {"name": name, "setting": setting, "box": BOX, "box_air": box_air}}
        got = _build(installed, {
            "out": str(out), "folder": str(out.with_suffix("").with_suffix("")) + "_parts", "plugins": str(Path(installed["plugin"]).parent), "box": BOX, "box_air": box_air,
            "tabs": [{"id": BOX, "name": "Box and woofer", "provider_id": "blab.vented_enclosure", "translation_mm": box_at,
                      "source": {**b, "mesh_size_m": BOX_MESH_M[0], "detail_size_m": BOX_MESH_M[1]}},
                     {"id": HORN, "name": "HornFab horn", "provider_id": link.PROVIDER_ID, "translation_mm": horn_at, "source": rec}],
            "channels": chan, "component_channels": {HORN + "/source": "horn", BOX + "/driver": "woofer"},
            "component_parameters": {BOX + "/driver": motor}, "sources": {HORN + "/source": piston},
            "region_loss": {BOX + "/interior": {"model": "air", "bulk_loss_factor": float(damping)}} if damping else {},
            "preferences": {"freq_min_hz": int(round(lo)), "freq_max_hz": int(round(hi)), "freq_count": len(sp.freqs), "polar_angle_step_deg": 2.5,
                            "polar_observation_distance_m": float(sp.case["distance_m"]), "normalized_channel_correction": False,
                            "spherical_sampling_enabled": True, "balloon_angle_precision_deg": dialect.sphere_step_deg(float(np.linalg.norm(corner)), hi, "x"),
                            "horizontal_normalization_angle": 0.0, "vertical_normalization_angle": 0.0}})
        if got["ok"] or "can't draw this shape" not in got["message"]:
            break
    if not got["ok"]:
        raise link.LinkRefusal(f"Boundary Lab could not build this speaker: {got['message']}")
    about = {**got, "speaker": name, "setting": setting, "channels": copy.deepcopy(chan), "woofer": WOOFERS[sp.case["box"]], "box_air": box_air, "damping": damping, "horn_epw": epw,
             "horn_mm": horn_at, "box_mm": box_at, "case": str(sp.case_dir)}
    rundir.write_json_atomic(out.with_name(out.name.replace(".blab.json", ".about.json")), about)
    return about


# ------------------------------------------------------------------ the solve, back


def _score(case_dir: Path, horn_response: Path) -> dict:
    from .. import speaker_score
    got = speaker_score.score_case(case_dir, horn_response=horn_response)
    c = got.choice
    return {"score": float(got.l_spk), "crossover_hz": float(c.xo_hz), "slope": str(c.crossover_type), "id": speaker_score.SPEAKER_SCORE_ID}


def file_solve(root: Path, runs: Path, solve_path: Path, meta: dict) -> dict:
    """File one speaker Boundary Lab solved: a sound field per driver, HornFab's own speaker score, and what it can be compared with."""
    log = link.folder(runs) / "speakers.ndjson"
    done = link.ev_mod.read_ndjson(log) if log.is_file() else []
    again = next((r for r in done if r["bl_run"] == meta["bl_run"]), None)
    if again:
        return again
    said = meta["recipe"]["speaker"]
    if not re.fullmatch(r"[\w.+-]+", str(said["name"])):
        raise link.LinkRefusal("This project does not name a HornFab speaker.")
    sp = find(root, said["name"])
    horn = next((i for i, p in enumerate(meta["ports"]) if p["component"].startswith(HORN + "/")), None)
    woofer = next((i for i, p in enumerate(meta["ports"]) if p["component"].startswith(said["box"] + "/")), None)
    if horn is None or woofer is None or len(meta["ports"]) != 2:
        raise link.LinkRefusal("This solve is not the horn and the woofer of one speaker any more, so it has no speaker score.")
    rho, c = (float(x) for x in meta["air"])
    if abs(c - C_AIR) > 0.05:
        raise link.LinkRefusal(f"This solve used a sound speed of {c:g} m/s. Set the air in Boundary Lab to {C_AIR:g} m/s and solve again.")
    with np.load(solve_path.with_suffix(".npz"), allow_pickle=False) as z, np.load(sp.case_dir / "fields.npz", allow_pickle=False) as own:
        order = np.argsort(z["f"])
        f = np.round(z["f"][order].astype(float), 2)
        if f.size < 5 or f[0] > 620 or f[-1] < 1600:
            raise link.LinkRefusal(f"A speaker score needs the crossover in the solve. Solve {len(sp.freqs)} frequencies from {sp.freqs[0]:.0f} to {sp.freqs[-1]:.0f} Hz.")
        if "sphere" not in z.files or not z["sphere"].size:
            raise link.LinkRefusal("This solve has no sphere samples, so there is no score. In Boundary Lab open Edit, Project Configuration, turn on "
                                   "3D balloon samples, and solve again.")
        ang, dirs, solved = own["angles_deg"], own["balloon_dirs"], z["h_angles"].astype(float)
        at = [int(np.argmin(np.abs(solved - a))) for a in ang]
        if np.abs(solved[at] - ang).max() > 1e-3:
            raise link.LinkRefusal("The angles were changed. In Boundary Lab open Edit, Project Configuration, set the polar angle step to 2.5 degrees, and solve again.")
        unit = lambda p: p / np.linalg.norm(p, axis=1, keepdims=True)  # noqa: E731
        arcs, balloon, error = [], [], 0.0
        for port in (horn, woofer):                        # the horn per 1 m/s2 as HornFab keeps it, the woofer as its voltage drives it
            turn = (lambda p: dialect.pressure_from_bl(p[order], f, rho)) if meta["ports"][port]["kind"] == "normal_velocity" else (
                lambda p: np.conj(p[order]).astype(complex) * (RHO_AIR / rho))
            h, v, s = (turn(z[k][:, port]) for k in ("h", "v", "sphere"))
            # No mirror is assumed: the mesh of the air in the box isn't even left to right, and above 2 kHz the woofer's field shows it (E29).
            fit = dialect.sphere_fit(unit(z["sphere_points"]), s, "off", unit(np.vstack([z["h_points"], z["v_points"]])), np.hstack([h, v]))
            arcs.append(np.stack([h[:, at], v[:, at]], 1))
            balloon.append(fit.at(dirs))
            error = max(error, float(fit.error.max()))
        name = f"{sp.name}_{'air' if said['box_air'] else 'no_air'}_{meta['bl_run'][:6]}"
        case_dir = Path(root) / "system_runs" / "boundary_lab" / "cases" / name / "case"
        case_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(case_dir / "fields.npz", freqs_hz=f, angles_deg=ang, channel_tags=np.array([2, 3]), pressure=np.stack(arcs, 1).astype(np.complex64),
                            balloon_dirs=dirs, balloon_pressure=np.stack(balloon, 1).astype(np.complex64), impedance=np.full((f.size, 2, 2), np.nan, complex), meta=str(own["meta"]))
    for file in ("mesh.msh", "mesh_meta.json"):            # the shape on screen is HornFab's own model of the same speaker
        shutil.copyfile(sp.case_dir / file, case_dir / file)
    about = link._read(link.folder(runs) / "projects" / f"{sp.name}{'' if said['box_air'] else '_no_box_air'}.about.json") or {}
    sent = {link._sha256(p) for p in (about.get("meshes") or {}).values() if Path(p).is_file()}
    same = {m["sha256"] for m in meta["meshes"]} <= sent if sent else None
    record = {k: v for k, v in sp.case.items() if k not in ("seconds", "created_utc", "solved_utc", "date")} | {
        "frequencies": int(f.size), "n_frequencies": int(f.size), "grid_id": f"bl{f.size}_{f[0]:.0f}_{f[-1]:.0f}", "title": f"{sp.name}, solved in Boundary Lab",
        "seconds": meta.get("seconds"), "created_utc": rundir.utc_now(),
        "boundary_lab": {"parent_case": str(sp.case_dir.relative_to(Path(root).resolve())), "setting": said["setting"], "box_air": said["box_air"], "as_sent": same, "sphere_error": error,
                         "ports": meta["ports"], "meshes": meta["meshes"], "engine": meta.get("engine"), "app": meta.get("app"), "bl_run": meta["bl_run"], "woofer": WOOFERS[sp.case["box"]]}}
    rundir.write_json_atomic(case_dir / "case.json", record)
    crossed = link._read(sp.case_dir.parent / "crossovers.json") or {}
    crossed.pop("summary", None)                           # that score belongs to the other solve, and so do the losses
    crossed["settings"] = [{**x, "loss": None} for x in crossed.get("settings") or []]
    rundir.write_json_atomic(case_dir.parent / "crossovers.json", crossed)
    horn_response = link.run_folder(runs, sp.horn_run, sp.case["design_hash"]) / "designs" / sp.case["design_hash"]
    try:
        here = _score(case_dir, horn_response)
    except Exception:
        shutil.rmtree(case_dir.parent, ignore_errors=True)
        raise
    own_score = _score(sp.case_dir, horn_response)
    notes = ["Above 4 kHz the score uses the horn on its own, as HornFab's does."]
    if said["box_air"]:
        notes.insert(0, "With the real woofer, the port and the air in a bare box. HornFab's own solve leaves those out, so most of the gap between the two is what they do.")
    if f.size != sp.freqs.size or not np.allclose(f, sp.freqs, rtol=link.FREQ_TOL):
        notes.append("Boundary Lab spaces its frequencies evenly, HornFab packs them round the crossover. That alone moves this score by about 0.1, and more with a bare box.")
    if same is False:
        notes.append("The horn or the box was changed in Boundary Lab after it was sent.")
    if error > 10 * dialect.SPHERE_TOL:
        notes.append(f"The sphere samples are coarse for this size ({100 * error:.0f}% error). Use a finer balloon setting.")
    out = {"ok": True, "kind": "speaker", "bl_run": meta["bl_run"], "speaker": sp.name, "setting": said["setting"], "box_air": said["box_air"], "filed": name,
           "score": here["score"], "score_id": here["id"], "crossover_hz": here["crossover_hz"], "slope": here["slope"], "own_score": own_score["score"],
           "notes": notes, "filed_utc": rundir.utc_now()}
    log.parent.mkdir(parents=True, exist_ok=True)
    link.ev_mod.append_ndjson(log, out)
    return out
