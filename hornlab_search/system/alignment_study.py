"""Crossover alignment comparison on stored installed fields (owner decisions D2-D4, 2026-12-14).

Report-only sidecar over :mod:`speaker_score`. It changes no score id, selection rule or stored
result, calls no solver and is not a product selector. It answers three questions about one case:

1. **Where is the sum cancelling?** :func:`cancellation_db` is ``20 log10 |Ph+Pw| / (|Ph|+|Pw|)``
   of the filtered branches. 0 dB is fully coherent, -3 dB is equal levels 90 degrees apart. A
   direction that is merely outside a driver's coverage does not read as a null.
2. **Where does that matter?** :data:`ZONES` keeps the seated window, the SYS-18 contract window,
   the coverage edge and the reflection region apart. Nothing outside the window is discarded.
3. **How much does the alignment rule matter?** :func:`compare_modes` evaluates

   ``fixed``        the v2 on-axis in-phase rule, unchanged (the historical control);
   ``constrained``  fc, slope, delay and horn gain searched, but only where the seated window keeps
                    at least :data:`WINDOW_FLOOR_DB` of coherence and the on-axis crossover ripple is
                    no worse than :data:`ON_AXIS_RIPPLE_MAX_DB` (the SYS-18 smoothness limit);
   ``free``         the same grid without the constraint: a lower bound, never a selection.

Phase convention
----------------
Stored fields are ``exp(-i w t)`` (``solve/phasor.py``); ``system/dsp.py`` filters are
``exp(+j w t)``. ``speaker_score`` applies the second to the first. With polarity-corrected
Linkwitz-Riley branches the HP/LP ratio is real, so conjugating the fields and negating the delay
gives the same magnitudes: ``L_spk`` is unaffected, but the **sign of the stored horn delay is
inverted**. A stored ``relative_delay_ms = +0.53`` is physically a 0.53 ms delay of the *woofer*,
which is what a throat sitting behind the cone needs. Results here therefore report
``woofer_delay_ms``. :func:`propagation_sign_check` tests the convention against geometry. The
equality fails as soon as a filter's branch ratio is complex (PEQ, unequal slopes): conjugate first.

The drive is unit acceleration on ideal surfaces. Delays are relative research values, not hardware
settings.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from . import dsp
from . import speaker_score as ss
from . import speaker_solve as solver
from . import support_gate as sg
from .score import flag_off_axis_cancellation

STUDY_ID = "alignment_study_v1"
FCS_HZ: tuple[float, ...] = ss.XO_FREQS_HZ            # 800-1200 Hz (D2)
REFERENCE_FC_HZ = 900.0                               # D2: the reference for horn comparisons
DELAY_SPAN_MS = 0.65                                  # about half a cycle at 800 Hz, either side
DELAY_STEP_MS = 0.05
HORN_GAINS_DB: tuple[float, ...] = (-2.0, 0.0, 2.0)
WINDOW_FLOOR_DB = -3.0
OVERLAP_OCT = 1.0
ON_AXIS_RIPPLE_MAX_DB = 3.0                           # same limit and half-octave band as SYS-18

#: (horizontal angles, vertical angles) in degrees.
ZONES: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {
    "seated": ((0, -10, 10, -20, 20, -30, 30), (-10, 10)),
    "sys18_contract": ((), (-20, -15, -10, 10, 15, 20)),
    "coverage_edge": ((), (-25, 25)),
    "reflection": ((), (-60, -50, -40, -30, 30, 40, 50, 60)),
}


def cancellation_db(p_horn, p_woofer) -> np.ndarray:
    """Coherence of two filtered branch pressures; -inf is avoided with a -200 dB floor."""
    h, w = np.asarray(p_horn, dtype=complex), np.asarray(p_woofer, dtype=complex)
    top = np.abs(h) + np.abs(w)
    if not np.all(np.isfinite(top)) or np.any(top <= 0.0):
        raise ValueError("cancellation needs finite, non-zero branch pressures")
    return 20.0 * np.log10(np.maximum(np.abs(h + w) / top, 1.0e-10))


def propagation_sign_check(ctx: Mapping[str, Any]) -> dict:
    """Does the woofer's vertical phase travel the way ``exp(-i w t)`` says it must?

    The cone sits below the frame origin, so an upward direction is farther from it. The phase
    between V+10 and V-10 has a known size and sign, which separates the two conventions without
    using any label in the file. Median absolute wrapped error in degrees for each convention.
    """
    inst, case = ctx["inst"], ctx["case"]
    f, ang = np.asarray(inst["freqs"], float), np.asarray(inst["angles"], float)
    v = np.asarray(inst["obs"].vertical)
    up, dn = (v[int(np.argmin(np.abs(ang - a)))] for a in (10.0, -10.0))
    y = float(case["cone_center_m"][1]) - float((case.get("frame_origin_m") or (0, 0, 0))[1])
    s = (f >= 300.0) & (f <= 900.0)
    p = np.asarray(inst["p_woofer"])
    got = np.angle(p[s, up] * np.conj(p[s, dn]))
    path = -2.0 * y * math.sin(math.radians(10.0))            # extra distance to the upper point
    want = 2.0 * np.pi * f[s] / 343.0 * path
    err = lambda sign: float(np.degrees(np.median(np.abs(np.angle(np.exp(1j * (got - sign * want)))))))
    return {"err_deg_exp_minus_iwt": err(+1.0), "err_deg_exp_plus_iwt": err(-1.0)}


def _indices(inst, zone: str) -> list[int]:
    ang = np.asarray(inst["angles"], float)
    out: list[int] = []
    for wanted, cut in zip(ZONES[zone], (inst["obs"].horizontal, inst["obs"].vertical)):
        for a in wanted:
            j = int(np.argmin(np.abs(ang - a)))
            if abs(ang[j] - a) > 0.51:
                raise ss.UnsupportedCurve(f"no stored sample at {a:g} deg for zone {zone}")
            out.append(int(np.asarray(cut)[j]))
    return out


def _branches(ctx, point, level_h, level_w) -> tuple[np.ndarray, np.ndarray]:
    inst = ctx["inst"]
    bank = dsp.filter_bank(point, inst["freqs"])
    return (np.asarray(inst["p_horn"]) * bank["horn"][:, None] * level_h,
            np.asarray(inst["p_woofer"]) * bank["woofer"][:, None] * level_w)


def _zone_floor(ctx, h, w, fc: float) -> dict[str, float]:
    f = np.asarray(ctx["inst"]["freqs"], float)
    s = (f >= fc * 2.0 ** -OVERLAP_OCT) & (f <= fc * 2.0 ** OVERLAP_OCT)
    return {z: float(cancellation_db(h[np.ix_(s, idx)], w[np.ix_(s, idx)]).min())
            for z, idx in ((z, _indices(ctx["inst"], z)) for z in ZONES)}


def on_axis_ripple_db(ctx, p_total, fc: float) -> float:
    inst = ctx["inst"]
    f = np.asarray(inst["freqs"], float)
    s = (f >= fc * 2.0 ** -0.5) & (f <= fc * 2.0 ** 0.5)
    return float(np.ptp(20.0 * np.log10(np.abs(p_total[s, np.asarray(inst["obs"].horizontal)[int(inst["i0"])]]))))


def sys18(ctx, p_total, fc: float, max_deg: float) -> dict:
    """The unmodified SYS-18 detector over every stored vertical angle up to ``max_deg``."""
    inst = ctx["inst"]
    ang, v = np.asarray(inst["angles"], float), np.asarray(inst["obs"].vertical)
    db = 20.0 * np.log10(np.maximum(np.abs(p_total) / 2.0e-5, 1.0e-30))
    resp = {"on_axis": db[:, np.asarray(inst["obs"].horizontal)[int(inst["i0"])]]}
    resp.update({f"v{a:+g}": db[:, v[j]] for j, a in enumerate(ang) if 0.0 < abs(a) <= max_deg + 1e-9})
    r = flag_off_axis_cancellation(resp, on_axis_key="on_axis",
                                   off_axis_keys=[k for k in resp if k != "on_axis"],
                                   freqs_hz=np.asarray(inst["freqs"], float), xo_hz=float(fc),
                                   max_off_axis_deg=float(max_deg))
    return {k: r[k] for k in ("status", "worst_drop_db", "worst_direction", "on_axis_ripple_db")}


def _sys18_direction_columns(inst, max_deg: float) -> list[tuple[str, int]]:
    """The detector's exact direction map: on-axis plus every stored vertical angle within max_deg."""
    ang = np.asarray(inst["angles"], float)
    h = np.asarray(inst["obs"].horizontal)
    v = np.asarray(inst["obs"].vertical)
    cols: list[tuple[str, int]] = [("on_axis", int(h[int(inst["i0"])]))]
    for j, a in enumerate(ang):
        if 0.0 < abs(float(a)) <= float(max_deg) + 1e-9:
            cols.append((f"v{float(a):+g}", int(v[j])))
    return cols


def sys18_with_gate(ctx, p_total, fc: float, max_deg: float) -> dict:
    """Raw SYS-18 reading preserved beside the support gate for the same filtered sum.

    ``p_total`` is the actual filtered **complex** combined pressure for this crossover setting.
    The support counts use the detector's own inclusive frequency window (``fc * 2**+-0.5``) and
    its own direction map (on-axis + vertical angles within ``max_deg``) over |p_total| in the
    same dB scale.  A raw ``FAIL: ...`` is preserved by :func:`support_gate.gate_null_verdict`
    whatever the support; a PASS is never upgraded without adequate support.
    """
    inst = ctx["inst"]
    freqs = np.asarray(inst["freqs"], float)
    raw = sys18(ctx, p_total, fc, max_deg)
    cols = _sys18_direction_columns(inst, max_deg)
    db = 20.0 * np.log10(np.maximum(np.abs(p_total) / 2.0e-5, 1.0e-30))
    matrix = db[:, [c for _, c in cols]]
    halfwidth = 0.5                       # flag_off_axis_cancellation default octave_halfwidth
    band = [float(fc) * 2.0 ** -halfwidth, float(fc) * 2.0 ** halfwidth]
    names = [name for name, _ in cols]
    support = sg.angular_support(None, fc=float(fc), freqs_hz=freqs, values=matrix,
                                 direction_names=names, directions=names, band_hz=band)
    verdict = sg.gate_null_verdict(raw, support)
    return {"raw": raw, "support": support, "verdict": verdict,
            "direction_map": {name: int(col) for name, col in cols},
            "band_hz": band, "gate_id": sg.GATE_ID}


def _choice(fc, slope, delay):
    return ss.CrossoverChoice(float(fc), slope, float(delay), float(ss.WOOFER_POLARITY[slope]))


def evaluate(ctx, fc: float, slope: str, stored_delay_ms: float, horn_gain_db: float = 0.0,
             *, details: bool = True) -> dict:
    """One setting. ``stored_delay_ms`` uses the historical sign; the result reports the physical one."""
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    level_h = ss._level_at_fc(inst["p_horn"], f, fc, i0)[0] * 10.0 ** (horn_gain_db / 20.0)
    level_w = ss._level_at_fc(inst["p_woofer"], f, fc, i0)[0]
    point = ss._point(_choice(fc, slope, stored_delay_ms))
    h, w = _branches(ctx, point, level_h, level_w)
    row = {"fc_hz": float(fc), "slope": slope, "woofer_delay_ms": float(stored_delay_ms),
           "horn_gain_db": float(horn_gain_db), "cancellation_floor_db": _zone_floor(ctx, h, w, fc),
           "on_axis_ripple_db": on_axis_ripple_db(ctx, h + w, fc)}
    if details:
        row["l_spk"] = float(ss._evaluate_point(
            point=point, response=ctx["response"], inst=inst, obs_hi=ctx["obs_hi"], stand=ctx["stand"],
            level_horn=level_h, level_woofer=level_w, seam_idx=f.size - 1)[0])
        gates = {f"sys18_{a:g}": sys18_with_gate(ctx, h + w, fc, a) for a in (20.0, 40.0)}
        row["sys18_20"], row["sys18_40"] = (
            {k: gates[name]["raw"][k] for k in ("status", "worst_drop_db", "worst_direction",
                                                "on_axis_ripple_db")}
            for name in ("sys18_20", "sys18_40"))
        row["support_gate"] = {
            "gate_id": sg.GATE_ID,
            "sys18_20": {"verdict": gates["sys18_20"]["verdict"],
                         "support": gates["sys18_20"]["support"],
                         "direction_map": gates["sys18_20"]["direction_map"],
                         "band_hz": gates["sys18_20"]["band_hz"]},
            "sys18_40": {"verdict": gates["sys18_40"]["verdict"],
                         "support": gates["sys18_40"]["support"],
                         "direction_map": gates["sys18_40"]["direction_map"],
                         "band_hz": gates["sys18_40"]["band_hz"]},
        }
    return row


class IncompatibleFields(ValueError):
    """Two cases cannot be reported as matched differences: their physical fields differ."""


def _field_shapes(case_dir):
    case_dir = Path(case_dir)
    case_path = case_dir / "case.json"
    fields_path = case_dir / "fields.npz"
    if not case_path.is_file() or not fields_path.is_file():
        raise IncompatibleFields(f"{case_dir}: case.json and fields.npz are both required")
    try:
        case = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise IncompatibleFields(f"{case_dir}: unreadable case.json: {exc}") from None
    if not isinstance(case, dict):
        raise IncompatibleFields(f"{case_dir}: case.json is not an object")
    required = ("freqs_hz", "angles_deg", "channel_tags", "pressure", "balloon_dirs",
                "balloon_pressure")
    try:
        with np.load(fields_path) as z:
            missing = [k for k in required if k not in z.files]
            if missing:
                raise IncompatibleFields(f"{case_dir}: fields.npz lacks {missing}")
            data = {k: np.asarray(z[k]) for k in required}
    except IncompatibleFields:
        raise
    except Exception as exc:  # noqa: BLE001
        raise IncompatibleFields(f"{case_dir}: unreadable fields.npz: {exc}") from None
    return case, data


def _full_identity(case_dir) -> dict:
    case_dir = Path(case_dir)
    case, data = _field_shapes(case_dir)
    freqs = np.asarray(data["freqs_hz"], dtype=float)
    angles = np.asarray(data["angles_deg"], dtype=float)
    if freqs.ndim != 1 or freqs.size < 2 or not np.all(np.isfinite(freqs)) \
            or np.any(np.diff(freqs) <= 0):
        raise IncompatibleFields(f"{case_dir}: frequencies are not a strictly increasing vector")
    if angles.ndim != 1 or angles.size < 3 or not np.all(np.isfinite(angles)) \
            or np.any(np.diff(angles) <= 0):
        raise IncompatibleFields(f"{case_dir}: angles are not a strictly ascending grid")
    mesh = case.get("mesh") if isinstance(case.get("mesh"), Mapping) else {}
    frame = case.get("frame_origin_m")
    frame_t = tuple(float(v) for v in frame) if isinstance(frame, (list, tuple)) and len(frame) == 3 else None
    return {
        "case_dir": str(case_dir), "case": case_dir.name,
        "design_hash": case.get("design_hash"), "box": case.get("box"),
        "half": bool(case.get("half")), "quadrants": case.get("quadrants"),
        "symmetry_plane": case.get("symmetry_plane"),
        "freqs": freqs, "grid_id": solver.grid_id(freqs), "angles": angles,
        "frame_origin_m": frame_t,
        "distance_m": None if case.get("distance_m") is None else float(case["distance_m"]),
        "pressure_shape": tuple(int(v) for v in np.asarray(data["pressure"]).shape),
        "balloon_shape": tuple(int(v) for v in np.asarray(data["balloon_pressure"]).shape),
        "balloon_dirs": np.asarray(data["balloon_dirs"], dtype=float),
        "channel_tags": [int(t) for t in np.asarray(data["channel_tags"]).ravel()],
        "tag_areas_m2": {str(k): float(v) for k, v in (case.get("tag_areas_m2") or {}).items()},
        "solver_meta": {str(k): v for k, v in (case.get("solver_meta") or {}).items()},
        "drive": case.get("drive"),
        "elements_per_wavelength": (None if case.get("elements_per_wavelength") is None
                                    else float(case["elements_per_wavelength"])),
        "f_max_hz": None if case.get("f_max_hz") is None else float(case["f_max_hz"]),
        "cabinet_mesh_sha256": case.get("cabinet_mesh_sha256"),
        "box_parameters": case.get("box_parameters"),
        "mesh_points": mesh.get("points"), "mesh_triangles": mesh.get("triangles"),
        "dofs": case.get("dofs"), "pose_offset_mm": case.get("pose_offset_mm"),
    }


def case_field_identity(case_dir) -> dict:
    """JSON-friendly physical identity summary of one stored installed field case."""
    a = _full_identity(case_dir)
    return {
        "case": a["case"], "design_hash": a["design_hash"], "box": a["box"],
        "model": "half" if a["half"] else "full", "grid_id": a["grid_id"],
        "n_frequencies": int(a["freqs"].size), "n_angles": int(a["angles"].size),
        "frame_origin_m": None if a["frame_origin_m"] is None else list(a["frame_origin_m"]),
        "distance_m": a["distance_m"], "channel_tags": a["channel_tags"],
        "solver_meta": a["solver_meta"], "pose_offset_mm": a["pose_offset_mm"],
    }


def validate_comparable(control_case, variant_case) -> dict:
    """Refuse two cases whose fields are not matched before any delta is reported.

    Checks the frequency vector, angular sampling, observation frame/distance, model/numerical
    identity, source basis (tags, tag areas, balloon grid) and mesh topology.  Pose may differ
    (that is the variant); the design, box and every shared contract must not.  Raises
    :class:`IncompatibleFields` listing every mismatch.
    """
    a, b = _full_identity(control_case), _full_identity(variant_case)
    problems: list[str] = []

    def need(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    need(bool(a["design_hash"]) and a["design_hash"] == b["design_hash"],
         f"design_hash differs ({a['design_hash']!r} vs {b['design_hash']!r})")
    need(bool(a["box"]) and a["box"] == b["box"],
         f"box differs ({a['box']!r} vs {b['box']!r})")
    need(a["grid_id"] == b["grid_id"],
         f"frequency grid differs ({a['grid_id']} vs {b['grid_id']})")
    need(a["freqs"].shape == b["freqs"].shape and
         bool(np.array_equal(np.round(a["freqs"], 6), np.round(b["freqs"], 6))),
         "frequency vectors differ")
    need(a["angles"].shape == b["angles"].shape and
         bool(np.allclose(a["angles"], b["angles"], rtol=0.0, atol=1e-9)),
         "angular sampling differs")
    need(a["frame_origin_m"] is not None and b["frame_origin_m"] is not None and
         max(abs(x - y) for x, y in zip(a["frame_origin_m"], b["frame_origin_m"])) <= 1e-9,
         f"observation frame differs ({a['frame_origin_m']} vs {b['frame_origin_m']})")
    need(a["distance_m"] is not None and b["distance_m"] is not None and
         abs(a["distance_m"] - b["distance_m"]) <= 1e-12,
         f"observation distance differs ({a['distance_m']} vs {b['distance_m']})")
    need(a["half"] == b["half"],
         f"model symmetry differs (half {a['half']} vs {b['half']})")
    for key in ("quadrants", "symmetry_plane"):
        av, bv = a[key], b[key]
        if av is not None and bv is not None:
            need(av == bv, f"{key} differs ({av!r} vs {bv!r})")
        elif av is not None and not a["half"] and av != "1234":
            problems.append(f"{key} declared {av!r} on control but absent on variant")
        elif bv is not None and not b["half"] and bv != "1234":
            problems.append(f"{key} declared {bv!r} on variant but absent on control")
    need(a["mesh_points"] is None or b["mesh_points"] is None or a["mesh_points"] == b["mesh_points"],
         f"mesh vertex count differs ({a['mesh_points']} vs {b['mesh_points']})")
    need(a["mesh_triangles"] is None or b["mesh_triangles"] is None or
         a["mesh_triangles"] == b["mesh_triangles"],
         f"mesh triangle count differs ({a['mesh_triangles']} vs {b['mesh_triangles']})")
    need(a["dofs"] is None or b["dofs"] is None or a["dofs"] == b["dofs"],
         f"dofs differ ({a['dofs']} vs {b['dofs']})")
    need(bool(a["solver_meta"]) and a["solver_meta"] == b["solver_meta"],
         f"numerical solver_meta differs ({a['solver_meta']} vs {b['solver_meta']})")
    need(a["channel_tags"] == b["channel_tags"],
         f"channel tags differ ({a['channel_tags']} vs {b['channel_tags']})")
    need(bool(a["tag_areas_m2"]) and set(a["tag_areas_m2"]) == set(b["tag_areas_m2"]) and
         all(abs(a["tag_areas_m2"][k] - b["tag_areas_m2"][k]) <=
             1e-9 * max(1.0, abs(a["tag_areas_m2"][k]), abs(b["tag_areas_m2"][k]))
             for k in a["tag_areas_m2"]),
         f"source tag areas differ ({a['tag_areas_m2']} vs {b['tag_areas_m2']})")
    need(a["pressure_shape"] == b["pressure_shape"],
         f"pressure shape differs ({a['pressure_shape']} vs {b['pressure_shape']})")
    need(a["balloon_shape"] == b["balloon_shape"],
         f"balloon shape differs ({a['balloon_shape']} vs {b['balloon_shape']})")
    need(a["balloon_dirs"].shape == b["balloon_dirs"].shape and a["balloon_dirs"].size > 0 and
         bool(np.allclose(a["balloon_dirs"], b["balloon_dirs"], rtol=0.0, atol=1e-12)),
         "balloon direction grid differs")
    for key in ("drive", "elements_per_wavelength", "f_max_hz", "cabinet_mesh_sha256",
                "box_parameters"):
        av, bv = a[key], b[key]
        need(av is not None and bv is not None and av == bv,
             f"{key} differs ({av!r} vs {bv!r})")
    if problems:
        raise IncompatibleFields("cases are not comparable: " + "; ".join(problems))
    legacy_missing = sorted({key for key in ("quadrants", "symmetry_plane")
                             if a[key] is None or b[key] is None})
    return {
        "compatible": True, "design_hash": a["design_hash"], "box": a["box"],
        "grid_id": a["grid_id"], "n_frequencies": int(a["freqs"].size),
        "frequencies_hz": [float(v) for v in a["freqs"]],
        "n_angles": int(a["angles"].size), "frame_origin_m": list(a["frame_origin_m"]),
        "distance_m": a["distance_m"], "model": "half" if a["half"] else "full",
        "solver_meta": a["solver_meta"], "channel_tags": a["channel_tags"],
        "mesh_points": a["mesh_points"], "mesh_triangles": a["mesh_triangles"],
        "legacy_missing_declarations": legacy_missing,
    }


def compare_modes(case_dir, *, fcs: Sequence[float] = FCS_HZ, floor_db: float = WINDOW_FLOOR_DB,
                  horn_response=None) -> dict:
    """``fixed`` / ``constrained`` / ``free`` on one stored case, from one shared grid."""
    ctx = ss._prepare_case(case_dir, horn_response)
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    tau = {fc: ss.phase_delay_tau(f, np.asarray(inst["p_horn"])[:, i0],
                                  np.asarray(inst["p_woofer"])[:, i0], fc)["tau_ms"] for fc in fcs}
    key = lambda r: (r["l_spk"], r["fc_hz"], r["slope"], r["woofer_delay_ms"], r["horn_gain_db"])
    fixed = [evaluate(ctx, fc, s, tau[fc]) for fc in fcs for s in ss.CROSSOVER_TYPES]
    steps = np.arange(-DELAY_SPAN_MS, DELAY_SPAN_MS + 1e-9, DELAY_STEP_MS)
    grid = []
    for fc in fcs:
        for s in ss.CROSSOVER_TYPES:
            for g in HORN_GAINS_DB:
                grid.extend(_fast(ctx, fc, s, tau[fc] + d, g) for d in steps)
    ok = [r for r in grid if r["cancellation_floor_db"]["seated"] >= floor_db
          and r["on_axis_ripple_db"] <= ON_AXIS_RIPPLE_MAX_DB]
    redo = lambda r: evaluate(ctx, r["fc_hz"], r["slope"], r["woofer_delay_ms"], r["horn_gain_db"])
    ref = [r for r in fixed if r["fc_hz"] == REFERENCE_FC_HZ]
    return {
        "study_id": STUDY_ID, "case": ctx["case_dir"].name, "design_hash": ctx["case"].get("design_hash"),
        "box": ctx["case"].get("box"), "phase_check": propagation_sign_check(ctx), "floor_db": float(floor_db),
        "n_grid": len(grid), "n_admissible": len(ok),
        "fixed": min(fixed, key=key), "fixed_at_900": min(ref, key=key) if ref else None,
        "constrained": redo(min(ok, key=key)) if ok else None,
        "free": redo(min(grid, key=key)),
    }


def _fast(ctx, fc, slope, delay, gain) -> dict:
    """Grid row: score and zone floors, without the two SYS-18 tables."""
    inst = ctx["inst"]
    f, i0 = np.asarray(inst["freqs"], float), int(inst["i0"])
    level_h = ss._level_at_fc(inst["p_horn"], f, fc, i0)[0] * 10.0 ** (gain / 20.0)
    level_w = ss._level_at_fc(inst["p_woofer"], f, fc, i0)[0]
    row = evaluate(ctx, fc, slope, delay, gain, details=False)
    row["l_spk"] = float(ss._evaluate_point(
        point=ss._point(_choice(fc, slope, delay)), response=ctx["response"], inst=inst,
        obs_hi=ctx["obs_hi"], stand=ctx["stand"], level_horn=level_h, level_woofer=level_w,
        seam_idx=f.size - 1)[0])
    return row
