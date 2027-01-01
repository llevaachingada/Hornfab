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


# --------------------------------------------------------------------------- joint spacing/XO/delay map (opt-in)

JOINT_MAP_ID = "alignment_joint_map_v1"
C_AIR_MPS = 343.0
_SLOPE_ORDERS: dict[str, int] = {"LR2": 2, "LR4": 4, "LR8": 8}
#: (high-pass slope, low-pass slope) pairs searched in joint_map when nothing is locked.
JOINT_SLOPE_PAIRS: tuple[tuple[str, str], ...] = (
    ("LR2", "LR2"), ("LR2", "LR4"), ("LR4", "LR2"),
    ("LR4", "LR4"), ("LR4", "LR8"), ("LR8", "LR4"),
    ("LR2", "LR8"), ("LR8", "LR2"), ("LR8", "LR8"),
)


def _minphase_rad(freqs_hz: np.ndarray, mag: np.ndarray) -> np.ndarray:
    """Minimum-phase response (radians, causal exp(+jwt)) of a magnitude curve via real cepstrum.

    Flat extrapolation below ``freqs_hz[0]`` and log-slope continuation above ``freqs_hz[-1]``.
    Truncated grids starting near 300 Hz carry ~10 deg low-end error; 40 Hz grids sit under 1 deg.
    """
    f = np.asarray(freqs_hz, dtype=float)
    m = np.maximum(np.asarray(mag, dtype=float), 1.0e-30)
    n_fft, fs = 1 << 16, 192000.0
    grid = np.fft.rfftfreq(n_fft, 1.0 / fs)
    db = 20.0 * np.log10(m)
    hi_mask = f >= f[-1] / 2.0
    slope_hi = float(np.polyfit(np.log2(f[hi_mask]), db[hi_mask], 1)[0]) if hi_mask.sum() >= 2 else 0.0
    curve = np.interp(np.log(np.maximum(grid, 1.0)), np.log(f), db)
    above = grid > f[-1]
    curve[above] = db[-1] + slope_hi * np.log2(grid[above] / f[-1])
    cep = np.fft.irfft(curve / (20.0 / math.log(10.0)), n_fft)
    win = np.zeros(n_fft, dtype=float)
    win[0] = win[n_fft // 2] = 1.0
    win[1:n_fft // 2] = 2.0
    return np.interp(f, grid, np.fft.rfft(cep * win).imag)


def _causal_lr(freqs_hz: np.ndarray, fc_hz: float, order: int, kind: str) -> np.ndarray:
    """Causal Linkwitz-Riley filter in ``exp(+j omega t)`` (squared Butterworth)."""
    m = order // 2
    s = 1j * np.asarray(freqs_hz, dtype=float) / float(fc_hz)
    k = np.arange(1, m + 1)
    poles = np.exp(1j * np.pi * (2 * k + m - 1) / (2 * m))
    denom = np.prod(s[:, None] - poles[None, :], axis=1)
    num = s ** m if kind == "hp" else np.ones_like(s)
    return (num / denom) ** 2


def minphase_excess_delay(freqs_hz, p_on_axis, distance_m: float, *,
                          fit_band_hz: tuple[float, float] = (500.0, 2000.0)) -> dict:
    """Pure travel delay (ms, causal) left after removing ``distance_m`` and minimum-phase response.

    Input ``p_on_axis`` is in the stored ``exp(-i w t)`` convention. Positive ``delay_ms`` means
    the source arrives *after* the ``t = distance_m / c`` reference (e.g., throat behind baffle).
    """
    f = np.asarray(freqs_hz, dtype=float)
    p_stored = np.asarray(p_on_axis, dtype=np.complex128)
    # Remove stored exp(+i k r) air propagation, then conjugate exp(-iwt) -> causal exp(+jwt).
    p_causal = np.conj(p_stored * np.exp(-2j * np.pi * f * float(distance_m) / C_AIR_MPS))
    mp = _minphase_rad(f, np.abs(p_causal))
    excess = np.unwrap(np.angle(p_causal)) - mp
    lo, hi = float(fit_band_hz[0]), float(fit_band_hz[1])
    band = (f >= lo) & (f <= hi)
    if int(np.count_nonzero(band)) < 3:
        raise ValueError(f"need >= 3 samples in {lo:g}-{hi:g} Hz for excess delay fit")
    ek = excess[band] - 2.0 * math.pi * round(float(excess[band][0]) / (2.0 * math.pi))
    slope_basis = -2.0 * math.pi * f[band] / 1000.0
    delay_ms = float((slope_basis @ ek) / (slope_basis @ slope_basis))
    resid_deg = float(np.degrees(np.max(np.abs(ek - slope_basis * delay_ms))))
    return {
        "delay_ms": delay_ms,
        "max_residual_deg": resid_deg,
        "fmin_hz": float(f[0]),
        "minphase_at_f_rad": mp,
        "truncated_low_end": bool(f[0] > 100.0),
    }


def reconcile_delay(freqs_hz, p_horn_on_axis, p_woofer_on_axis, *,
                    distance_m: float, fc_hz: float,
                    horn_z_m: float | None = None, cone_z_m: float | None = None,
                    fit_band_hz: tuple[float, float] = (500.0, 2000.0)) -> dict:
    """Compare raw ``speaker_score.phase_delay_tau`` against minimum-phase-stripped & geometric delay.

    Explains the apparent 0.25 ms vs 0.51 ms discrepancy: ``phase_delay_tau`` reads raw un-equalized
    sources and therefore absorbs ``(minphase_w - minphase_h) / (2*pi*fc)``. After EQ flattens each
    channel (minimum phase), the woofer must be delayed by ``minphase_woofer_delay_ms``.
    """
    f = np.asarray(freqs_hz, dtype=float)
    h_raw = np.asarray(p_horn_on_axis, dtype=np.complex128)
    w_raw = np.asarray(p_woofer_on_axis, dtype=np.complex128)
    mh = minphase_excess_delay(f, h_raw, distance_m, fit_band_hz=fit_band_hz)
    mw = minphase_excess_delay(f, w_raw, distance_m, fit_band_hz=fit_band_hz)
    mp_gap_ms = mh["delay_ms"] - mw["delay_ms"]
    raw_info = ss.phase_delay_tau(f, h_raw, w_raw, float(fc_hz))
    j_fc = int(np.argmin(np.abs(f - float(raw_info["sample_hz"]))))
    mp_diff_rad = float(mw["minphase_at_f_rad"][j_fc] - mh["minphase_at_f_rad"][j_fc])
    mp_bias_ms = float(math.atan2(math.sin(mp_diff_rad), math.cos(mp_diff_rad))
                       / (2.0 * math.pi * float(raw_info["sample_hz"])) * 1000.0)
    geom_ms = None if (horn_z_m is None or cone_z_m is None) else float((cone_z_m - horn_z_m) / C_AIR_MPS * 1000.0)
    cycle_ms = 1000.0 / float(raw_info["sample_hz"])
    raw_diff = (mp_gap_ms + mp_bias_ms) - float(raw_info["tau_ms"])
    reconciled_diff_ms = float(raw_diff - cycle_ms * round(raw_diff / cycle_ms))
    return {
        "fc_hz": float(fc_hz),
        "minphase_woofer_delay_ms": float(mp_gap_ms),
        "horn_excess_ms": float(mh["delay_ms"]),
        "woofer_excess_ms": float(mw["delay_ms"]),
        "max_residual_deg": float(max(mh["max_residual_deg"], mw["max_residual_deg"])),
        "truncated_low_end": bool(mh["truncated_low_end"] or mw["truncated_low_end"]),
        "geom_woofer_delay_ms": geom_ms,
        "raw_phase_delay_tau_ms": float(raw_info["tau_ms"]),
        "raw_tau_fit_ms": float(raw_info["tau_fit_ms"]),
        "raw_sample_hz": float(raw_info["sample_hz"]),
        "minphase_bias_at_fc_ms": mp_bias_ms,
        "reconciled_diff_ms": reconciled_diff_ms,
    }


def effective_spacing_mm(freqs_hz, angles_deg, p_horn_v, p_woofer_v, *,
                         max_deg: float = 20.0, f_lo_hz: float = 500.0,
                         f_hi_hz: float = 1600.0) -> dict:
    """Apparent vertical acoustic-centre separation (mm) from ``d(phase)/d(sin theta)``.

    Inputs ``p_horn_v`` and ``p_woofer_v`` are ``(nf, na)`` vertical-cut pressures in ``exp(-iwt)``.
    In causal ``exp(+jwt)`` convention, a source displaced upward by ``+y`` has phase
    ``+k y sin(theta)``, so ``y = slope / k``.
    """
    f = np.asarray(freqs_hz, dtype=float)
    a = np.asarray(angles_deg, dtype=float)
    ak = np.abs(a) <= float(max_deg) + 0.01
    s_th = np.sin(np.radians(a[ak]))
    fk = (f >= float(f_lo_hz) - 1e-6) & (f <= float(f_hi_hz) + 1e-6)
    hv = np.conj(np.asarray(p_horn_v, dtype=np.complex128))
    wv = np.conj(np.asarray(p_woofer_v, dtype=np.complex128))
    freqs_out, y_h, y_w, sep = [], [], [], []
    for idx in np.flatnonzero(fk):
        k = 2.0 * math.pi * f[idx] / C_AIR_MPS
        ph_h = np.unwrap(np.angle(hv[idx, ak]))
        ph_w = np.unwrap(np.angle(wv[idx, ak]))
        yh = float(np.polyfit(s_th, ph_h, 1)[0] / k * 1000.0)
        yw = float(np.polyfit(s_th, ph_w, 1)[0] / k * 1000.0)
        freqs_out.append(float(f[idx]))
        y_h.append(yh)
        y_w.append(yw)
        sep.append(yh - yw)
    return {"freqs_hz": freqs_out, "horn_y_mm": y_h, "woofer_y_mm": y_w, "spacing_mm": sep}


def _interp_complex_logf(f_src: np.ndarray, p_src: np.ndarray, f_dst: np.ndarray) -> np.ndarray:
    if f_src.size == f_dst.size and np.allclose(f_src, f_dst):
        return p_src
    i0 = p_src.shape[1] // 2
    ph0 = np.unwrap(np.angle(p_src[:, i0]))
    slope = float(np.polyfit(f_src, ph0, 1)[0])
    q = p_src * np.exp(-1j * slope * f_src)[:, None]
    mag = np.log(np.maximum(np.abs(q), 1.0e-30))
    ang = np.unwrap(np.angle(q), axis=0)
    ls, ld = np.log(f_src), np.log(f_dst)
    out = np.empty((f_dst.size, p_src.shape[1]), dtype=np.complex128)
    for j in range(p_src.shape[1]):
        out[:, j] = np.exp(np.interp(ld, ls, mag[:, j]) + 1j * np.interp(ld, ls, ang[:, j]))
    return out * np.exp(1j * slope * f_dst)[:, None]


def _beam_edges_deg(angles_deg: np.ndarray, rel_db: np.ndarray, drop_db: float = 6.0) -> tuple[np.ndarray, np.ndarray]:
    """(lower_deg, upper_deg) positive distances from 0 deg to the first ``-drop_db`` crossing."""
    a = np.asarray(angles_deg, dtype=float)
    out = []
    for side in (-1.0, 1.0):
        idx = np.flatnonzero(a * side >= -1.0e-9)
        idx = idx[np.argsort(np.abs(a[idx]))]
        x = np.abs(a[idx])
        y = rel_db[:, idx]
        hit = y <= -drop_db
        j = np.where(hit.any(axis=1), hit.argmax(axis=1), 0)
        rows = np.arange(rel_db.shape[0])
        j_prev = np.maximum(j - 1, 0)
        y0, y1 = y[rows, j_prev], y[rows, j]
        dy = np.where(np.abs(y0 - y1) < 1.0e-9, 1.0e-9, y0 - y1)
        t = np.where(j > 0, (y0 + drop_db) / dy, 0.0)
        edge = np.where(j > 0, x[j_prev] + t * (x[j] - x[j_prev]), float(x[-1]))
        out.append(edge)
    return out[0], out[1]


def _load_installed_fields(case_dir: str | Path) -> dict:
    p = Path(case_dir)
    if (p / "case" / "fields.npz").is_file():
        p = p / "case"
    case = json.loads((p / "case.json").read_text(encoding="utf-8"))
    with np.load(p / "fields.npz") as z:
        freqs = np.asarray(z["freqs_hz"], dtype=float)
        angles = np.asarray(z["angles_deg"], dtype=float)
        pressure = np.asarray(z["pressure"], dtype=np.complex128)
        tags = [int(t) for t in np.asarray(z["channel_tags"]).ravel()]
    ih, iw = tags.index(ss.HORN_TAG), tags.index(ss.WOOFER_TAG)
    i0 = int(np.argmin(np.abs(angles)))
    ht = np.asarray(case["horn_translation_m"], dtype=float)
    cc = np.asarray(case["cone_center_m"], dtype=float)
    bb = (case.get("pose") or {}).get("horn_bbox_mm")
    depth_front = float(bb[1][2] if isinstance(bb[0], list) else bb[5]) if bb else 0.0
    overhang_mm = float(ht[2] * 1000.0 + depth_front - cc[2] * 1000.0)
    return {
        "case_dir": p, "case": case, "freqs": freqs, "angles": angles, "i0": i0,
        "H_raw": pressure[:, ih], "W_raw": pressure[:, iw],
        "distance_m": float(case["distance_m"]),
        "spacing_mm": float((ht[1] - cc[1]) * 1000.0),
        "horn_z_m": float(ht[2]), "cone_z_m": float(cc[2]),
        "overhang_mm": overhang_mm,
        "box": case.get("box"),
        "design_hash": case.get("design_hash"),
    }


def _confidence_tier(abs_ds_mm: float, abs_dz_mm: float, overhang_mm: float) -> tuple[str, str]:
    """Validation-grounded trust label from the 2026-12-15 R1 & 2026-12-31 same-horn tests."""
    moved_overhang = overhang_mm > 5.0 and (abs_ds_mm > 0.5 or abs_dz_mm > 0.5)
    if abs_ds_mm <= 10.0 and abs_dz_mm <= 10.0:
        return "GREEN", "within 10 mm of donor solve (V-map RMS ~0.7-0.9 dB measured)"
    if moved_overhang and (abs_ds_mm > 25.0 or abs_dz_mm > 25.0):
        return "RED", "large move on overhanging donor (V-map RMS ~2.2-2.6 dB; solve required)"
    if abs_ds_mm <= 25.0 and abs_dz_mm <= 25.0:
        return "YELLOW", "moderate move (V-map RMS ~1.0-1.5 dB measured; solve finalists)"
    return "RED", "extrapolated >25 mm from donor solve (screening only; solve required)"


def _map_metrics(P_h: np.ndarray, P_w: np.ndarray, freqs: np.ndarray, angles: np.ndarray, i0: int,
                 ref_h: np.ndarray, ref_v: np.ndarray, fc_hz: float, *,
                 f_lo_hz: float = 500.0, f_hi_hz: float = 4000.0,
                 target_v_deg: float | None = None, target_h_deg: float | None = None,
                 floor_db: float = -20.0) -> dict:
    """Whole-map H and V diagnostics from ``f_lo_hz`` to ``f_hi_hz`` (never one hidden number)."""
    tot_h = P_h[:, 0] + P_w[:, 0]
    tot_v = P_h[:, 1] + P_w[:, 1]
    lev_h = 20.0 * np.log10(np.maximum(np.abs(tot_h) / np.maximum(np.abs(tot_h[:, [i0]]), 1.0e-30), 1.0e-10))
    lev_v = 20.0 * np.log10(np.maximum(np.abs(tot_v) / np.maximum(np.abs(tot_v[:, [i0]]), 1.0e-30), 1.0e-10))
    lh_edge, uh_edge = _beam_edges_deg(angles, lev_h, 6.0)
    lv_edge, uv_edge = _beam_edges_deg(angles, lev_v, 6.0)
    w_h = lh_edge + uh_edge
    w_v = lv_edge + uv_edge

    z60 = np.abs(angles) <= 60.01
    z20 = np.abs(angles) <= 20.01
    z_refl = (np.abs(angles) >= 30.0 - 0.01) & (np.abs(angles) <= 60.01)
    z_lobe = np.abs(angles) >= 40.0 - 0.01
    b_full = (freqs >= f_lo_hz - 1e-6) & (freqs <= f_hi_hz + 1e-6)
    b_xo = (freqs >= f_lo_hz - 1e-6) & (freqs <= 2000.0 + 1e-6)
    b_up = (freqs >= max(f_lo_hz, fc_hz) * 0.999) & (freqs <= f_hi_hz + 1e-6)
    b_low = (freqs >= f_lo_hz - 1e-6) & (freqs < fc_hz * 0.999)
    b_band = (freqs >= fc_hz * 2.0 ** -0.5) & (freqs <= fc_hz * 2.0 ** 0.5)

    eh_full = np.sqrt(np.mean((np.maximum(lev_h[np.ix_(b_full, z60)], floor_db) - ref_h[z60]) ** 2))
    ev_full = np.sqrt(np.mean((np.maximum(lev_v[np.ix_(b_full, z60)], floor_db) - ref_v[z60]) ** 2))
    eh_xo = np.sqrt(np.mean((np.maximum(lev_h[np.ix_(b_xo, z60)], floor_db) - ref_h[z60]) ** 2))
    ev_xo = np.sqrt(np.mean((np.maximum(lev_v[np.ix_(b_xo, z60)], floor_db) - ref_v[z60]) ** 2))

    # Direct-sound window (+-20 deg, fc/sqrt2 .. fc*sqrt2) and reflection zone (+-30..+-60, 500-2000 Hz)
    drop20_db = float(-lev_v[np.ix_(b_band, z20)].min()) if b_band.any() else float("nan")
    refl_dip_db = float((ref_v[z_refl][None, :] - lev_v[np.ix_(b_xo, z_refl)]).max()) if (b_xo.any() and z_refl.any()) else float("nan")
    refl_min_db = float(lev_v[np.ix_(b_xo, z_refl)].min()) if (b_xo.any() and z_refl.any()) else float("nan")
    refl_lobe_db = float(lev_v[np.ix_(b_xo, z_lobe)].max()) if (b_xo.any() and z_lobe.any()) else float("nan")
    b_near_lobe = (freqs >= max(f_lo_hz, fc_hz * 0.75) - 1e-6) & (freqs <= min(2000.0, fc_hz * 1.65) + 1e-6)
    xo_lobe_db = float(lev_v[np.ix_(b_near_lobe, z_lobe)].max()) if (b_near_lobe.any() and z_lobe.any()) else float("nan")
    tilt_rms_deg = float(np.sqrt(np.mean(((uv_edge - lv_edge)[b_xo] / 2.0) ** 2))) if b_xo.any() else float("nan")

    on_h, on_w = P_h[:, 0, i0], P_w[:, 0, i0]
    on_tot = on_h + on_w
    on_db = 20.0 * np.log10(np.maximum(np.abs(on_tot), 1.0e-30))
    axis_ripple_db = float(np.ptp(on_db[b_band])) if b_band.any() else float("nan")
    b_near = (freqs >= fc_hz * 0.6) & (freqs <= fc_hz * 1.7)
    axis_loss_db = float((20.0 * np.log10((np.abs(on_h) + np.abs(on_w)) / np.maximum(np.abs(on_tot), 1.0e-30)))[b_near].max()) if b_near.any() else float("nan")

    # Actual acoustic crossing & phase tracking where branches are within 6 dB (and 12 dB reported).
    ratio_db = 20.0 * np.log10(np.maximum(np.abs(on_h), 1.0e-30) / np.maximum(np.abs(on_w), 1.0e-30))
    cross_idx = np.flatnonzero((ratio_db[:-1] < 0.0) & (ratio_db[1:] >= 0.0))
    if cross_idx.size:
        lf = np.log2(freqs)
        cands = [2.0 ** (lf[k] - ratio_db[k] * (lf[k + 1] - lf[k]) / (ratio_db[k + 1] - ratio_db[k]))
                 for k in cross_idx]
        fx_actual = float(min(cands, key=lambda x: abs(math.log2(x / fc_hz))))
    else:
        fx_actual = float("nan")
    ov12 = np.abs(ratio_db) <= 12.0
    ov6 = np.abs(ratio_db) <= 6.0
    max_phase_deg = float(np.max(np.abs(np.degrees(np.angle(on_w[ov12] / on_h[ov12]))))) if ov12.any() else 180.0
    core_phase_deg = float(np.max(np.abs(np.degrees(np.angle(on_w[ov6] / on_h[ov6]))))) if ov6.any() else 180.0
    v_mean = float(w_v[b_up].mean()) if b_up.any() else float("nan")
    v_wobble = float(w_v[b_up].std()) if b_up.any() else float("nan")
    h_mean = float(w_h[b_up].mean()) if b_up.any() else float("nan")
    h_wobble = float(w_h[b_up].std()) if b_up.any() else float("nan")
    v_low_max = float(w_v[b_low].max()) if b_low.any() else float("nan")

    # Transparent screening cost (report-only, NOT a score_id or production objective).
    tgt_pen = 0.0
    if target_v_deg is not None and math.isfinite(v_mean):
        tgt_pen += 0.2 * max(0.0, abs(v_mean - target_v_deg) - 5.0)
    if target_h_deg is not None and math.isfinite(h_mean):
        tgt_pen += 0.2 * max(0.0, abs(h_mean - target_h_deg) - 5.0)
    sum_cost = (
        1.0 * float(ev_xo)
        + 0.4 * float(eh_xo)
        + 0.15 * (v_wobble if math.isfinite(v_wobble) else 10.0)
        + 0.10 * (h_wobble if math.isfinite(h_wobble) else 10.0)
        + 0.08 * (tilt_rms_deg if math.isfinite(tilt_rms_deg) else 10.0)
        + 0.5 * max(0.0, drop20_db - 6.0 if math.isfinite(drop20_db) else 10.0)
        + 0.4 * max(0.0, xo_lobe_db + 6.0 if math.isfinite(xo_lobe_db) else 0.0)
        + 0.08 * max(0.0, refl_dip_db - 10.0 if math.isfinite(refl_dip_db) else 0.0)
        + 1.5 * max(0.0, axis_loss_db - 2.0 if math.isfinite(axis_loss_db) else 10.0)
        + 1.0 * max(0.0, axis_ripple_db - 3.0 if math.isfinite(axis_ripple_db) else 10.0)
        + 0.015 * max(0.0, core_phase_deg - 20.0)
        + tgt_pen
    )
    return {
        "sum_cost": float(sum_cost),
        "v_map_rms_db": float(ev_full), "h_map_rms_db": float(eh_full),
        "v_xo_rms_db": float(ev_xo), "h_xo_rms_db": float(eh_xo),
        "v_beam_mean_deg": v_mean, "v_beam_wobble_deg": v_wobble,
        "h_beam_mean_deg": h_mean, "h_beam_wobble_deg": h_wobble,
        "v_low_max_deg": v_low_max,
        "drop20_db": drop20_db,
        "refl_dip_db": refl_dip_db, "refl_min_db": refl_min_db,
        "refl_lobe_db": refl_lobe_db, "xo_lobe_db": xo_lobe_db,
        "tilt_rms_deg": tilt_rms_deg,
        "axis_ripple_db": axis_ripple_db, "axis_loss_db": axis_loss_db,
        "fx_actual_hz": fx_actual, "n_crossings": int(cross_idx.size),
        "max_phase_apart_deg": max_phase_deg, "core_phase_apart_deg": core_phase_deg,
    }


def _driver_rating_note(fc_hz: float) -> str:
    """Published maker crossover floors for reference compression drivers in this repo."""
    if fc_hz >= 1000.0:
        return "BMS 4552ND (1000 Hz) / BMS 4550 (800 Hz) / HF1440 (700 Hz)"
    if fc_hz >= 800.0:
        return "BMS 4550 (800 Hz) / HF1440 (700 Hz); below 4552ND (1000 Hz)"
    if fc_hz >= 700.0:
        return "HF1440 (700 Hz); below BMS 4550 (800 Hz)"
    return "below HF1440 (700 Hz); needs lower-rated driver (e.g. DCX464 mid)"


def joint_map(
    case_dir: str | Path,
    *,
    spacings_mm: Sequence[float] = (200.0, 220.0, 240.0, 265.0, 290.0, 320.0),
    fcs_hz: Sequence[float] = (650.0, 750.0, 800.0, 850.0, 900.0, 1000.0, 1100.0),
    dz_mm: float = 0.0,
    horn_response: str | Path | None = None,
    slope_pairs: Sequence[tuple[str, str]] = JOINT_SLOPE_PAIRS,
    polarities: Sequence[float] = (1.0, -1.0),
    corner_ratios: Sequence[float] = (0.8, 0.9, 1.0, 1.1, 1.25),
    gains_db: Sequence[float] = (-2.0, -1.0, 0.0, 1.0, 2.0),
    delay_offsets_ms: Sequence[float] = (-0.24, -0.12, -0.06, -0.03, 0.0, 0.03, 0.06, 0.12, 0.24),
    max_phase_apart_deg: float = 45.0,
    f_lo_hz: float = 500.0,
    f_hi_hz: float = 4000.0,
    s_min_legal_mm: float | None = None,
    target_v_deg: float | None = None,
    target_h_deg: float | None = None,
    keep_top_fields: int = 0,
) -> dict:
    """Fast joint ``(spacing, crossover)`` screening map with free DSP at every point.

    Unlike ``crossover_map.py`` (2026-12-14), nothing in the DSP is locked (independent HP/LP
    corners and slopes, polarity, delay, gain), delay is reconciled to the physical excess arrival
    after minimum-phase EQ (with raw ``phase_delay_tau`` reported beside it), and every cell is
    judged on the full H and V beam maps from ``f_lo_hz`` to ``f_hi_hz`` (including ±30..±60 deg
    holes/lobes and vertical tilt). Report-only screening guide — never a solver pass badge or a
    replacement for an installed BEM solve.
    """
    data = _load_installed_fields(case_dir)
    f = data["freqs"]
    a = data["angles"]
    i0 = data["i0"]
    dist = data["distance_m"]
    S0 = data["spacing_mm"]
    ov0 = data["overhang_mm"]

    # Optional standalone horn replacement (flush horn-swap mode, like December estimate.py).
    H_raw = data["H_raw"]
    if horn_response is not None:
        hp = Path(horn_response)
        resp_path = hp / "response.npz" if hp.is_dir() else hp
        with np.load(resp_path) as sz:
            sf = np.asarray(sz["freqs_hz"], dtype=float)
            meta = json.loads(str(sz["meta"]))
            d_ref = float(meta.get("distance_m", 10.0))
            ks = 2.0 * math.pi * sf / C_AIR_MPS
            strip = np.exp(-1j * ks * d_ref)[:, None]
            P_st = np.empty((sf.size, 2, a.size), dtype=np.complex128)
            for ci, (ak, pk) in enumerate((("h_angles_deg", "p_h"), ("v_angles_deg", "p_v"))):
                ang_s = np.asarray(sz[ak], dtype=float)
                idx = [int(np.argmin(np.abs(ang_s - x))) for x in a]
                P_st[:, ci] = np.asarray(sz[pk], dtype=np.complex128)[:, idx] * strip
        H_raw = np.stack([_interp_complex_logf(sf, P_st[:, c], f) for c in (0, 1)], axis=1)
        # Re-apply receiver propagation at donor horn translation in exp(-iwt).
        fo = np.asarray(data["case"].get("frame_origin_m") or (0.0, 0.0, 0.0), dtype=float)
        ht = np.asarray(data["case"]["horn_translation_m"], dtype=float)
        th = np.radians(a)
        k = 2.0 * math.pi * f / C_AIR_MPS
        path0 = dist - (ht[2] - fo[2]) * np.cos(th)
        path1 = path0 - (ht[1] - fo[1]) * np.sin(th)
        H_raw[:, 0] *= np.exp(1j * k[:, None] * path0[None, :])
        H_raw[:, 1] *= np.exp(1j * k[:, None] * path1[None, :])

    # Delay reconciliation at 900 Hz reference before moving.
    d_ref_900 = reconcile_delay(
        f, H_raw[:, 0, i0], data["W_raw"][:, 0, i0],
        distance_m=dist, fc_hz=REFERENCE_FC_HZ,
        horn_z_m=data["horn_z_m"], cone_z_m=data["cone_z_m"],
    )
    # Base causal exp(+jwt) fields with 10 m propagation stripped once and minimum-phase EQ on axis.
    k_vec = 2.0 * math.pi * f / C_AIR_MPS
    strip_r = np.exp(-1j * k_vec * dist)[:, None, None]
    H_c = np.conj(H_raw * strip_r)
    W_c = np.conj(data["W_raw"] * strip_r)
    mp_h = _minphase_rad(f, np.abs(H_c[:, 0, i0]))
    mp_w = _minphase_rad(f, np.abs(W_c[:, 0, i0]))
    H_eq = H_c / np.maximum(np.abs(H_c[:, 0, [i0]])[:, None, :], 1.0e-30) * np.exp(-1j * mp_h)[:, None, None]
    W_eq = W_c / np.maximum(np.abs(W_c[:, 0, [i0]])[:, None, :], 1.0e-30) * np.exp(-1j * mp_w)[:, None, None]
    # Remove base excess delay of each channel so residual relative delay in filter search is ~0 ms!
    tau_h0 = d_ref_900["horn_excess_ms"]
    tau_w0 = d_ref_900["woofer_excess_ms"]
    # Physical woofer delay needed after moving the horn by dz_mm (+dz = forward, -dz = back):
    # Moving horn back (-dz) makes horn later -> woofer must wait (-dz_mm)/343 ms more.
    gap_ms = (tau_h0 - tau_w0) - float(dz_mm) / C_AIR_MPS

    # Reference steady beam of the horn (2-4 kHz mean, symmetrized).
    b_ref = (f >= 2000.0 - 1e-6) & (f <= max(2100.0, f_hi_hz) + 1e-6)
    def _steady(cut_idx: int) -> np.ndarray:
        lv = 20.0 * np.log10(np.maximum(np.abs(H_eq[:, cut_idx]) / np.maximum(np.abs(H_eq[:, cut_idx, [i0]]), 1.0e-30), 1.0e-10))
        m = lv[b_ref].mean(axis=0)
        return np.maximum(0.5 * (m + np.interp(-a, a, m)), -20.0)
    ref_h, ref_v = _steady(0), _steady(1)

    # Effective spacing diagnostic from donor's vertical phase.
    eff_S = effective_spacing_mm(f, a, H_raw[:, 1], data["W_raw"][:, 1], max_deg=20.0, f_lo_hz=500.0, f_hi_hz=1600.0)

    # Pre-shift by dz_mm (causal exp(+jwt): moving horn by dz makes horn closer by dz*cos(th) -> phase +k*dz*cos(th)).
    th = np.radians(a)
    cos_shift = np.exp(+1j * k_vec[:, None] * (float(dz_mm) * 1.0e-3 * np.cos(th))[None, :])
    H_z = H_eq * cos_shift[:, None, :]
    # Align base fields to t_woofer = gap_ms reference so filter delay offset d_off=0 is exact time alignment.
    # For woofer, multiplying by exp(-j 2 pi f gap_ms/1e3) delays it by gap_ms.
    base_delay = np.exp(-2j * math.pi * f * (gap_ms * 1.0e-3))[:, None, None]
    W_base = W_eq * base_delay

    # Precompute screening index masks for fast vectorized inner search.
    z60 = np.abs(a) <= 60.01
    z20 = np.abs(a) <= 20.01
    b_xo = (f >= f_lo_hz - 1e-6) & (f <= 2000.0 + 1e-6)
    z_lobe = np.abs(a) >= 40.0 - 0.01
    f_xo = f[b_xo]
    H_xo_v = H_z[np.ix_(b_xo, [1], np.flatnonzero(z60))][:, 0, :]
    H_xo_h = H_z[np.ix_(b_xo, [0], np.flatnonzero(z60))][:, 0, :]
    on_h_all = H_z[:, 0, i0]
    on_w_all = W_base[:, 0, i0]
    i0_60 = int(np.argmin(np.abs(a[z60])))
    ref_v_60 = ref_v[z60]
    ref_h_60 = ref_h[z60]
    z20_in_60 = np.abs(a[z60]) <= 20.01
    z_lobe_in_60 = np.abs(a[z60]) >= 40.0 - 0.01
    gains_lin = np.array([10.0 ** (g / 20.0) for g in gains_db], dtype=float)
    d_offs = np.asarray(delay_offsets_ms, dtype=float)
    delay_phase_xo = np.exp(-2j * math.pi * f_xo[None, :] * (d_offs[:, None] * 1.0e-3))  # (nd, nf_xo)
    delay_phase_all = np.exp(-2j * math.pi * f[None, :] * (d_offs[:, None] * 1.0e-3))    # (nd, nf)

    cells: list[dict] = []
    top_fields: list[dict] = []

    for S in spacings_mm:
        S_f = float(S)
        dS_m = (S_f - S0) * 1.0e-3
        # Move woofer vertically by -dS_m relative to horn (in causal exp(+jwt): phase -k dS sin(th)).
        W_sv = W_base[:, 1] * np.exp(-1j * k_vec[:, None] * (dS_m * np.sin(th))[None, :])
        W_sh = W_base[:, 0]
        W_pair = np.stack([W_sh, W_sv], axis=1)
        W_xo_v = W_sv[np.ix_(b_xo, np.flatnonzero(z60))]
        W_xo_h = W_sh[np.ix_(b_xo, np.flatnonzero(z60))]
        conf, conf_reason = _confidence_tier(abs(S_f - S0), abs(float(dz_mm)), ov0)
        legal = None if s_min_legal_mm is None else bool(S_f >= float(s_min_legal_mm) - 1.0e-6)

        for fc in fcs_hz:
            fc_f = float(fc)
            b_band_xo = (f_xo >= fc_f * 2.0 ** -0.5) & (f_xo <= fc_f * 2.0 ** 0.5)
            # Precompute filter shapes at this fc for each ratio.
            hp_cache = {(_SLOPE_ORDERS[sh], r): _causal_lr(f, fc_f * r, _SLOPE_ORDERS[sh], "hp")
                        for sh, _ in slope_pairs for r in corner_ratios}
            lp_cache = {(_SLOPE_ORDERS[sw], r): _causal_lr(f, fc_f * r, _SLOPE_ORDERS[sw], "lp")
                        for _, sw in slope_pairs for r in corner_ratios}

            # Textbook baseline: LR4/LR4, same corner, +1 polarity, 0 dB gain, exact reconciled delay.
            hp_tb = _causal_lr(f, fc_f, 4, "hp")
            lp_tb = _causal_lr(f, fc_f, 4, "lp")
            tb_m = _map_metrics(
                H_z * hp_tb[:, None, None], W_pair * lp_tb[:, None, None],
                f, a, i0, ref_h, ref_v, fc_f,
                f_lo_hz=f_lo_hz, f_hi_hz=f_hi_hz,
                target_v_deg=target_v_deg, target_h_deg=target_h_deg,
            )

            # Free-DSP coarse vectorized screen across independent corners, slopes, polarity, gain, delay.
            best_coarse = (tb_m["sum_cost"] + 1e-9, dict(
                sh="LR4", sw="LR4", fh=fc_f, fw=fc_f, pol=1.0, gain_db=0.0,
                delay_offset_ms=0.0, woofer_delay_ms=gap_ms,
            ))
            # Collect top candidates for exact _map_metrics scoring (full metrics + wobble + tilt + crossings).
            cand_heap: list[tuple[float, dict]] = [(best_coarse[0], best_coarse[1])]

            for sh, sw in slope_pairs:
                nh, nw = _SLOPE_ORDERS[sh], _SLOPE_ORDERS[sw]
                for rh in corner_ratios:
                    hp_all = hp_cache[(nh, rh)]
                    hp_xo = hp_all[b_xo]
                    h_on = on_h_all * hp_all
                    h_on_xo = h_on[b_xo]
                    hv_scaled = H_xo_v * hp_xo[:, None]
                    hh_scaled = H_xo_h * hp_xo[:, None]
                    for rw in corner_ratios:
                        lp_all = lp_cache[(nw, rw)]
                        lp_xo = lp_all[b_xo]
                        w_on = on_w_all * lp_all
                        # Skip obviously wrong crossing frequencies quickly using gain range.
                        j_fc = int(np.argmin(np.abs(f - fc_f)))
                        ratio_at_fc = 20.0 * math.log10(max(abs(h_on[j_fc]), 1e-30) / max(abs(w_on[j_fc]), 1e-30))
                        if ratio_at_fc + max(gains_db) < -3.0 or ratio_at_fc + min(gains_db) > 3.0:
                            continue
                        w_on_xo = w_on[b_xo]
                        wv_base = W_xo_v * lp_xo[:, None]
                        for pol in polarities:
                            pol_f = float(pol)
                            for g_db, g_lin in zip(gains_db, gains_lin):
                                # Quick acoustic crossing check at fc (within ~10%).
                                if abs(ratio_at_fc + g_db) > 2.2:
                                    continue
                                # Check phase tracking across core +-6 dB overlap so unequal slopes stay eligible.
                                ov_mask = np.abs(20.0 * np.log10(np.maximum(np.abs(h_on * g_lin), 1e-30)
                                                                 / np.maximum(np.abs(w_on), 1e-30))) <= 6.0
                                if not ov_mask.any():
                                    continue
                                r_ov = (pol_f * w_on[ov_mask][None, :] * delay_phase_all[:, ov_mask]) / (h_on[ov_mask][None, :] * g_lin)
                                max_apart = np.degrees(np.max(np.abs(np.angle(r_ov)), axis=1))
                                # Vectorized V-cut error over delays that satisfy soft phase tracking.
                                ok_d = np.flatnonzero(max_apart <= max_phase_apart_deg + 20.0)
                                if not ok_d.size:
                                    ok_d = np.array([int(np.argmin(max_apart))])
                                hv_g = hv_scaled * g_lin
                                b_lobe_xo = (f_xo >= max(f_lo_hz, fc_f * 0.75) - 1e-6) & (f_xo <= min(2000.0, fc_f * 1.65) + 1e-6)
                                for di in ok_d:
                                    d_off = float(d_offs[di])
                                    ph_d = pol_f * delay_phase_xo[di]
                                    tv = hv_g + wv_base * ph_d[:, None]
                                    on_mag = np.maximum(np.abs(tv[:, [i0_60]]), 1.0e-30)
                                    lv = np.maximum(20.0 * np.log10(np.maximum(np.abs(tv) / on_mag, 1.0e-10)), -20.0)
                                    ev = float(np.sqrt(np.mean((lv - ref_v_60[None, :]) ** 2)))
                                    d20 = float(-lv[b_band_xo][:, z20_in_60].min()) if b_band_xo.any() else 0.0
                                    lobe = float(lv[b_lobe_xo][:, z_lobe_in_60].max()) if b_lobe_xo.any() else -20.0
                                    ax_loss = float((20.0 * np.log10((np.abs(h_on_xo * g_lin) + np.abs(w_on_xo))
                                                                     / np.maximum(np.abs(h_on_xo * g_lin + w_on_xo * ph_d), 1.0e-30))).max())
                                    fast_score = (
                                        ev
                                        + 0.5 * max(0.0, d20 - 6.0)
                                        + 0.4 * max(0.0, lobe + 6.0)
                                        + 1.5 * max(0.0, ax_loss - 2.0)
                                        + 0.015 * max(0.0, float(max_apart[di]) - 20.0)
                                    )
                                    if fast_score < cand_heap[-1][0] or len(cand_heap) < 8:
                                        cfg = dict(
                                            sh=sh, sw=sw, fh=float(fc_f * rh), fw=float(fc_f * rw),
                                            pol=pol_f, gain_db=float(g_db),
                                            delay_offset_ms=d_off, woofer_delay_ms=float(gap_ms + d_off),
                                        )
                                        cand_heap.append((fast_score, cfg))
                                        cand_heap.sort(key=lambda x: x[0])
                                        if len(cand_heap) > 8:
                                            cand_heap.pop()

            # Re-evaluate top 6 + textbook using exact full-map metrics (both H and V, 500-4000 Hz).
            best_m, best_cfg = tb_m, dict(
                sh="LR4", sw="LR4", fh=fc_f, fw=fc_f, pol=1.0, gain_db=0.0,
                delay_offset_ms=0.0, woofer_delay_ms=float(gap_ms),
            )
            for _, cfg in cand_heap:
                hp_c = _causal_lr(f, cfg["fh"], _SLOPE_ORDERS[cfg["sh"]], "hp") * 10.0 ** (cfg["gain_db"] / 20.0)
                lp_c = _causal_lr(f, cfg["fw"], _SLOPE_ORDERS[cfg["sw"]], "lp") * cfg["pol"] * np.exp(-2j * math.pi * f * (cfg["delay_offset_ms"] * 1.0e-3))
                m = _map_metrics(
                    H_z * hp_c[:, None, None], W_pair * lp_c[:, None, None],
                    f, a, i0, ref_h, ref_v, fc_f,
                    f_lo_hz=f_lo_hz, f_hi_hz=f_hi_hz,
                    target_v_deg=target_v_deg, target_h_deg=target_h_deg,
                )
                if m["fx_actual_hz"] == m["fx_actual_hz"] and abs(math.log2(m["fx_actual_hz"] / fc_f)) <= 0.12:
                    if m["sum_cost"] < best_m["sum_cost"]:
                        best_m, best_cfg = m, cfg

            cell = {
                "spacing_mm": S_f,
                "fc_hz": fc_f,
                "wavelengths": float(S_f * fc_f / (C_AIR_MPS * 1000.0)),
                "dz_mm": float(dz_mm),
                "legal": legal,
                "confidence": conf,
                "confidence_reason": conf_reason,
                "driver_note": _driver_rating_note(fc_f),
                "dsp": best_cfg,
                "metrics": best_m,
                "textbook_lr4": tb_m,
            }
            cells.append(cell)

            if keep_top_fields > 0:
                hp_c = _causal_lr(f, best_cfg["fh"], _SLOPE_ORDERS[best_cfg["sh"]], "hp") * 10.0 ** (best_cfg["gain_db"] / 20.0)
                lp_c = _causal_lr(f, best_cfg["fw"], _SLOPE_ORDERS[best_cfg["sw"]], "lp") * best_cfg["pol"] * np.exp(-2j * math.pi * f * (best_cfg["delay_offset_ms"] * 1.0e-3))
                top_fields.append({
                    "cell": cell,
                    "H": H_z * hp_c[:, None, None],
                    "W": W_pair * lp_c[:, None, None],
                    "H_alone": H_z,
                    "W_alone": W_pair,
                })

    ranked = sorted(
        [c for c in cells if c["legal"] is not False],
        key=lambda c: c["metrics"]["sum_cost"],
    )
    out = {
        "map_id": JOINT_MAP_ID,
        "case": data["case_dir"].name,
        "design_hash": data["design_hash"],
        "box": data["box"],
        "donor_spacing_mm": S0,
        "donor_overhang_mm": ov0,
        "dz_mm": float(dz_mm),
        "s_min_legal_mm": s_min_legal_mm,
        "band_hz": [float(f_lo_hz), float(f_hi_hz)],
        "delay_reconciliation_900hz": d_ref_900,
        "physical_base_woofer_delay_ms": float(gap_ms),
        "effective_spacing": eff_S,
        "cost_weights": {
            "v_xo_rms_db": 1.0, "h_xo_rms_db": 0.4, "v_wobble_deg": 0.15, "h_wobble_deg": 0.10,
            "tilt_rms_deg": 0.08, "drop20_over_6db": 0.5, "refl_lobe_over_m6db": 0.4,
            "refl_dip_over_10db": 0.08, "axis_loss_over_2db": 1.5, "axis_ripple_over_3db": 1.0,
        },
        "n_cells": len(cells),
        "cells": cells,
        "shortlist": ranked[:3],
    }
    if keep_top_fields > 0:
        top_fields.sort(key=lambda x: (x["cell"]["legal"] is False, x["cell"]["metrics"]["sum_cost"]))
        out["_top_fields"] = top_fields[:keep_top_fields]
        out["_freqs_hz"] = f
        out["_angles_deg"] = a
        out["_i0"] = i0
    return out


def _cli(argv: Sequence[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hornlab_search.system.alignment_study")
    sub = ap.add_subparsers(dest="cmd", required=True)
    jm = sub.add_parser("joint-map", help="Sweep spacing x crossover with free DSP and reconciled delay")
    jm.add_argument("case_dir", help="Stored installed case directory (contains fields.npz and case.json)")
    jm.add_argument("--spacings", default="200,220,240,265,290,320", help="Comma-separated spacing values in mm")
    jm.add_argument("--fcs", default="650,750,800,850,900,1000,1100", help="Comma-separated crossover targets in Hz")
    jm.add_argument("--dz-mm", type=float, default=0.0, help="Horn fore/aft move in mm (negative = move mouth back)")
    jm.add_argument("--horn-response", default=None, help="Optional standalone response.npz for flush horn swap")
    jm.add_argument("--s-min-legal", type=float, default=None, help="Buildable minimum spacing in mm (0%% cone tuck)")
    jm.add_argument("--target-v", type=float, default=None, help="Optional vertical beam target in degrees")
    jm.add_argument("--target-h", type=float, default=None, help="Optional horizontal beam target in degrees")
    jm.add_argument("--out-json", default=None, help="Optional path to write full JSON map")
    args = ap.parse_args(argv)
    if args.cmd == "joint-map":
        res = joint_map(
            args.case_dir,
            spacings_mm=[float(x) for x in args.spacings.split(",")],
            fcs_hz=[float(x) for x in args.fcs.split(",")],
            dz_mm=args.dz_mm,
            horn_response=args.horn_response,
            s_min_legal_mm=args.s_min_legal,
            target_v_deg=args.target_v,
            target_h_deg=args.target_h,
        )
        dr = res["delay_reconciliation_900hz"]
        print(f"Case: {res['case']} (donor S={res['donor_spacing_mm']:.0f} mm, overhang={res['donor_overhang_mm']:.0f} mm, dz={res['dz_mm']:+.0f} mm)")
        print(f"Delay @ 900 Hz: min-phase EQ = {dr['minphase_woofer_delay_ms']:.3f} ms (base after dz = {res['physical_base_woofer_delay_ms']:.3f} ms), "
              f"geom = {dr['geom_woofer_delay_ms']:.3f} ms, raw phase_delay_tau = {dr['raw_phase_delay_tau_ms']:.3f} ms "
              f"(min-phase bias {dr['minphase_bias_at_fc_ms']:+.3f} ms)")
        print(f"{'S_mm':>5s} {'fc':>5s} {'S/λ':>4s} {'leg':>3s} {'conf':>6s} | {'cost':>5s} {'Vxo':>4s} {'Hxo':>4s} {'Vw':>4s} {'d20':>4s} {'xlob':>5s} {'tilt':>4s} | {'delay':>5s} {'DSP'}")
        for c in res["cells"]:
            m, d = c["metrics"], c["dsp"]
            leg = "-" if c["legal"] is None else ("Y" if c["legal"] else "N")
            print(f"{c['spacing_mm']:5.0f} {c['fc_hz']:5.0f} {c['wavelengths']:4.2f} {leg:>3s} {c['confidence']:>6s} | "
                  f"{m['sum_cost']:5.2f} {m['v_xo_rms_db']:4.2f} {m['h_xo_rms_db']:4.2f} {m['v_beam_wobble_deg']:4.1f} "
                  f"{m['drop20_db']:4.1f} {m['xo_lobe_db']:+5.1f} {m['tilt_rms_deg']:4.1f} | "
                  f"{d['woofer_delay_ms']:5.2f} {d['sh']}@{d['fh']:.0f}/{d['sw']}@{d['fw']:.0f} {d['gain_db']:+.0f}dB p{d['pol']:+.0f}")
        print("\nTop 3 legal layouts to solve:")
        for i, c in enumerate(res["shortlist"], 1):
            print(f"  {i}. S={c['spacing_mm']:.0f} mm, fc={c['fc_hz']:.0f} Hz ({c['wavelengths']:.2f} λ), "
                  f"delay={c['dsp']['woofer_delay_ms']:.2f} ms, cost={c['metrics']['sum_cost']:.2f} [{c['confidence']}] — {c['driver_note']}")
        if args.out_json:
            Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())

