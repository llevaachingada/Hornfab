"""A solved HornFab speaker as one Boundary Lab project: the horn, the ported box with its real woofer, and the solved crossover.

HornFab solves a speaker as one outside shape with two ideal stiff pistons, the horn's throat and the woofer's cone, and the port
shut. Boundary Lab adds the air in the box, the port and the motor. Same shapes, same position, so what differs is physics and not
bookkeeping. ``box_air=False`` builds the same project HornFab's way, to prove that.

What goes over is exact except for the position, which Boundary Lab stores in whole millimetres.
"""
from __future__ import annotations

import copy
import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from ...search import rundir
from . import link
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


def horn_recipe(runs: Path, sp: Speaker) -> dict:
    """The speaker's own horn, meshed for the speaker's top frequency: the project has to be solved whole, not as a quarter."""
    rec = link.recipe(link.run_folder(runs, sp.horn_run, sp.case["design_hash"]), sp.horn_run, sp.case["design_hash"])
    from ..speaker_solve import EPW
    raw = yaml.safe_load(rec["config"])
    raw["solve"].pop("freq_grid", None)
    raw["solve"]["screen_grid"] = {"freqs_hz": [float(f) for f in sp.freqs]}
    raw["solve"]["distance_m"] = float(sp.case["distance_m"])
    raw["mesh"]["epw"] = float(EPW)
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
    rec = horn_recipe(runs, sp)
    piston = {"motion_profile": "rigid_translation", "motion_axis": [0, 0, 1]}
    lo, hi = float(sp.freqs[0]), float(sp.freqs[-1])
    out = Path(out) if out else link.folder(runs) / "projects" / f"{name}{'' if box_air else '_no_box_air'}.blab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    chan = channels(sp, setting, real)
    spec = {
        "out": str(out), "folder": str(out.with_suffix("").with_suffix("")) + "_parts", "plugins": str(Path(installed["plugin"]).parent), "box": BOX, "box_air": box_air,
        "tabs": [{"id": BOX, "name": "Box and woofer", "provider_id": "blab.vented_enclosure", "translation_mm": box_at,
                  "source": {**b, "mesh_size_m": BOX_MESH_M[0], "detail_size_m": BOX_MESH_M[1]}},
                 {"id": HORN, "name": "HornFab horn", "provider_id": link.PROVIDER_ID, "translation_mm": horn_at, "source": rec}],
        "channels": chan, "component_channels": {HORN + "/source": "horn", BOX + "/driver": "woofer"},
        "component_parameters": {BOX + "/driver": motor}, "sources": {HORN + "/source": piston},
        "region_loss": {BOX + "/interior": {"model": "air", "bulk_loss_factor": float(damping)}} if damping else {},
        "preferences": {"freq_min_hz": int(round(lo)), "freq_max_hz": int(round(hi)), "freq_count": len(sp.freqs), "polar_angle_step_deg": 2.5,
                        "polar_observation_distance_m": float(sp.case["distance_m"]), "normalized_channel_correction": False,
                        "horizontal_normalization_angle": 0.0, "vertical_normalization_angle": 0.0}}
    with tempfile.TemporaryDirectory(prefix="hornfab_link_") as tmp:
        ask = Path(tmp) / "spec.json"
        ask.write_text(json.dumps(spec), encoding="utf-8")
        done = subprocess.run([installed["command"][0], str(Path(__file__).with_name("runner_tabs.py")), str(ask)], cwd=installed["cwd"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = next((x for x in done.stdout.splitlines() if x.startswith("ANSWER ")), None)
    got = json.loads(line[7:]) if line else {"ok": False, "message": (done.stderr or done.stdout).strip()[-400:]}
    if not got["ok"]:
        raise link.LinkRefusal(f"Boundary Lab could not build this speaker: {got['message']}")
    about = {**got, "speaker": name, "setting": setting, "channels": copy.deepcopy(chan), "woofer": WOOFERS[sp.case["box"]], "box_air": box_air, "damping": damping,
             "horn_mm": horn_at, "box_mm": box_at, "case": str(sp.case_dir)}
    rundir.write_json_atomic(out.with_name(out.name.replace(".blab.json", ".about.json")), about)
    return about
