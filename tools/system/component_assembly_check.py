"""CPU-only validation and census for the reusable-component assembly preview (2026-12-16).

Runs four bounded checks against data that already exists in this checkout.  It never solves,
meshes, queues a job, touches the GPU or writes anywhere except ``--out``.

A. **Zero-pose parity** on one solved installed case.  The stored horn and woofer channel fields
   are turned into two synthetic components at the zero pose on the installed observation grid and
   evaluated through :func:`hornlab_search.system.component_assembly.evaluate_components`.  The
   complex total and every metric must agree with
   :func:`hornlab_search.system.installed_replay.evaluate_point` (the identical arithmetic path).
   Columns whose stored direction is duplicated in the stored grid (the H/V cuts share 0 and
   +/-90 deg, and the balloon polar rows repeat one ray) are reported separately: the stored
   duplicates differ by solver noise, so the honest "exact" figure is the unambiguous-column one.

B. **Paired pose-shift validation** on existing solved poses, no new solve.  For a design whose
   base and target cases are both solved on the same grid, the base installed channels are held
   fixed as the components at the base pose and the horn component is translated by
   ``target_translation - base_translation`` (both cases keep the same frozen frame origin).  The
   preview at the target pose is compared with the real target installed case: complex relative
   error in the crossover band, seated-loss/ripple/vertical-drop deltas and gate/threshold flips.
   The same run is repeated with the translation sign reversed and with no translation at all
   (static base pose), which proves the sign and shows whether the pose adds information.

   This is a **validation A/B diagnostic with installed channel bases**, NOT production independent
   components and not a claim of installation accuracy.

C. **Census** of solved installed cases, unique design hashes, standalone-response and trace
   availability, independent complex cabinet fields (internal registry + Boundary Lab headless
   results), assembled BL results that are *not* independent, and any Boundary Lab package
   prototype on disk with the reason it is not a drop-in cabinet field.

D. **Boundary Lab 12" paired validation** (no new solve).  The isolated cabinet is the genuine
   Boundary Lab **cabinet-only** result ``ev_wide_default_real`` (one ``vented/voltage`` excitation,
   no horn); the horn is the standalone HornFab solve ``9e02db06ecc3``; the reference is the
   existing **assembled** BL result ``ev_assembled_motor_real`` (same 25-frequency grid and H/V
   polar cuts, both ``vented/voltage`` and ``excitation:horn``).  The horn pose is the BL project's
   own declared imported-mesh translation.  Identical LR4 / relative-at-fc DSP points are compared
   on common front H/V cuts: complex relative RMS/max, on-axis dB error, seated/ripple/drop deltas
   and verdict flips, plus a separate horn-branch and woofer-branch level/shape table.  There is no
   balloon, DI or sound-power claim, and the mesh/frequency/box lineage differences are reported.

Exit code 0 always (a report is a result); a validation failure is reported, not raised.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.system import component_assembly as ca  # noqa: E402
from hornlab_search.system import installed_replay as replay  # noqa: E402
from hornlab_search.system import speaker_score as ss  # noqa: E402
from hornlab_search.system import speaker_solve  # noqa: E402
from hornlab_search.system.boundarylab import bl_results as bl  # noqa: E402

SCHEMA = "hornfab-component-assembly-check-v1"
DEFAULT_CASE = ("system_runs/campaign_home_2026-12-11_epw8/cases/"
                "40a696512195__10in_28L__spacing220_p80/case")
DEFAULT_PAIRS = (
    ("40a696512195__10in_28L__spacing220_p80", "40a696512195__10in_28L__spacing220_p120"),
    ("570524569ede__10in_28L__spacing220_p70", "570524569ede__10in_28L__spacing220_p80"),
    ("570524569ede__10in_28L__spacing220_p80", "570524569ede__10in_28L__spacing220_p90"),
)
BL_WIDE = ("system_runs/system/ev_wide_default_real/"
           "20261120T051740Z-wide_200_2500-46632-3de4e1d9/run")
BL_ASSEMBLED = ("system_runs/system/ev_assembled_motor_real/"
                "20261120T150709Z-wide_assembled-01612-383da940/run")
BL_HORN_STANDALONE = "runs/20261118T200653Z-screen-31495a/designs/9e02db06ecc3/response.npz"
LIMITATIONS = (
    "A/B use installed channel fields as synthetic components: they already include the full "
    "installed geometry's mutual interaction, so they validate the assembly arithmetic and the "
    "pose/propagation convention, not independent-component accuracy.",
    "A paired pose shift compares one changed geometry against a different installed solve; the "
    "difference includes real installation physics (scattering, loading) that isolated-component "
    "superposition does not model. It is a diagnostic, never an accuracy claim.",
    "D compares an isolated cabinet-only BL result + a standalone quarter-mesh HornFab horn "
    "against a BL assembled solve of the same nominal design. Mesh lineage (quarter vs full), "
    "frequency grids (12 vs 25) and the horn source normalisation differ; the branch table reports "
    "those differences rather than explaining them away.",
    "No new solver, mesher, job, GPU or network call is made. No file under runs/ or system_runs/ "
    "is modified.",
    "The preview fidelity stays SCREEN_COMPLEX_APPROX with no installed pass badge; cuts-only "
    "fields carry no DI, sound-power or balloon claim.",
)


# --------------------------------------------------------------------------- no-solver guard


class SolverGuard:
    """Replace every solve/mesh/build/subprocess entry point with a raising stub."""

    NAMES = ("solve_installed", "solve_mesh", "build_installed", "build", "horn_mesh",
             "cabinet_mesh", "solve")

    def __init__(self) -> None:
        self.patched: list[str] = []
        self._saved: list[tuple[object, str, object]] = []

    @staticmethod
    def _boom(*args, **kwargs):
        raise AssertionError("solver/mesher/job/subprocess called on a CPU-only check path")

    def __enter__(self) -> "SolverGuard":
        for name in self.NAMES:
            if hasattr(speaker_solve, name):
                self._saved.append((speaker_solve, name, getattr(speaker_solve, name)))
                setattr(speaker_solve, name, self._boom)
                self.patched.append(f"speaker_solve.{name}")
        for module, name in ((subprocess, "Popen"), (subprocess, "run")):
            self._saved.append((module, name, getattr(module, name)))
            setattr(module, name, self._boom)
            self.patched.append(f"subprocess.{name}")
        return self

    def __exit__(self, *exc_info) -> None:
        for module, name, original in reversed(self._saved):
            setattr(module, name, original)
        self._saved.clear()


# --------------------------------------------------------------------------- helpers


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def _case_name(path: Path) -> str:
    resolved = Path(path)
    return resolved.parent.name if resolved.name == "case" else resolved.name


def _case_dirs(root: Path, limit: int = 400) -> list[Path]:
    """Solved installed cases with fields.npz, newest run first, bounded."""
    rows: list[tuple[float, Path]] = []
    for case_dir in ss.find_cases(root / "system_runs"):
        if not (case_dir / "fields.npz").is_file():
            continue
        try:
            rows.append(((case_dir / "case.json").stat().st_mtime, case_dir))
        except OSError:
            continue
    rows.sort(key=lambda item: (-item[0], str(item[1])))
    return [path for _, path in rows[:limit]]


def _find_case(root: Path, name: str) -> Path | None:
    for case_dir in ss.find_cases(root / "system_runs"):
        if case_dir.name == name and (case_dir / "fields.npz").is_file():
            return case_dir
        if (case_dir.name == "case" and case_dir.parent.name == name
                and (case_dir / "fields.npz").is_file()):
            return case_dir
    return None


def _angle_columns(obs, angles: np.ndarray) -> tuple[list[int], int]:
    """Direction columns used by the metrics: on-axis + vertical angles within 20 deg."""
    i0 = int(np.argmin(np.abs(angles)))
    cols = [int(obs.horizontal[i0])] + [int(obs.vertical[j]) for j, a in enumerate(angles)
                                        if 0.0 < abs(float(a)) <= 20.0 + 1e-9]
    return cols, i0


def _duplicate_columns(dirs: np.ndarray) -> np.ndarray:
    dots = np.asarray(dirs, float) @ np.asarray(dirs, float).T
    np.fill_diagonal(dots, -1.0)
    return (dots > 1.0 - 1e-12).any(axis=1)


def _band_mask(freqs: np.ndarray, fc: float, half_oct: float = 0.5) -> np.ndarray:
    return (freqs >= fc * 2.0 ** -half_oct) & (freqs <= fc * 2.0 ** half_oct)


def _complex_errors(preview: np.ndarray, reference: np.ndarray, cols: list[int],
                    band: np.ndarray) -> dict:
    scale = float(np.max(np.abs(reference))) or 1.0
    delta = np.abs(preview - reference)
    on_axis = float(np.max(delta[np.ix_(band, [cols[0]])])) if band.any() else float("nan")
    band_delta = delta[np.ix_(band, cols)] if band.any() else delta
    band_ref = np.abs(reference[np.ix_(band, cols)]) if band.any() else np.abs(reference)
    rms = float(np.sqrt(np.mean(band_delta ** 2))) if band_delta.size else float("nan")
    ref_rms = float(np.sqrt(np.mean(band_ref ** 2))) if band_ref.size else float("nan")
    return {"max_abs": float(np.max(delta)), "max_rel": float(np.max(delta)) / scale,
            "band_max_rel": float(np.max(band_delta)) / scale if band_delta.size else float("nan"),
            "band_rms_rel": (rms / ref_rms) if ref_rms else float("nan"),
            "on_axis_max_rel": on_axis / scale, "scale": scale}


def _metric_rows(metrics: dict | None) -> dict:
    if not metrics:
        return {}
    return {name: (None if metrics[name]["value_db"] is None else float(metrics[name]["value_db"]))
            for name in ("seated_loss", "on_axis_ripple", "vertical_drop")}


def _metric_deltas(preview: dict | None, reference: dict | None) -> dict:
    out: dict = {}
    if not preview or not reference:
        return out
    for name in ("seated_loss", "on_axis_ripple", "vertical_drop"):
        a = preview[name]["value_db"]
        b = reference[name]["value_db"]
        out[name] = None if (a is None or b is None) else float(a - b)
    return out


def _threshold_flips(preview: dict | None, reference: dict | None) -> list[dict]:
    if not preview or not reference:
        return []
    flips = []
    for name in ("seated_loss", "on_axis_ripple", "vertical_drop"):
        row, ref = preview[name], reference[name]
        if row["value_db"] is None or ref["value_db"] is None:
            continue
        passed_here = float(row["value_db"]) <= float(row["limit_db"])
        passed_ref = float(ref["value_db"]) <= float(ref["limit_db"])
        if passed_here != passed_ref:
            flips.append({"metric": name, "preview_pass": bool(passed_here),
                          "installed_pass": bool(passed_ref),
                          "preview_db": float(row["value_db"]),
                          "installed_db": float(ref["value_db"]),
                          "limit_db": float(row["limit_db"])})
    return flips


def _installed_point(case_dir: Path, point: dict | None = None) -> tuple[dict, replay.ReplayPoint]:
    ctx = replay.prepare_case(case_dir)
    raw = replay.default_point() if point is None else point
    return ctx, replay.point_from_dict(raw)


def _front_cut_observation(angles: np.ndarray) -> dict:
    """H/V front cuts at one shared angle vector (no balloon)."""
    a = np.radians(angles)
    h = np.column_stack([np.sin(a), np.zeros_like(a), np.cos(a)])
    v = np.column_stack([np.zeros_like(a), np.sin(a), np.cos(a)])
    return {"source": "boundary_lab_front_cuts", "dirs_xyz": np.vstack([h, v]),
            "h_angles_deg": angles, "v_angles_deg": angles,
            "h_n": int(angles.size), "v_n": int(angles.size), "balloon_n": 0}


# --------------------------------------------------------------------------- A: zero-pose parity


def zero_pose_parity(case_dir: Path) -> dict:
    ctx, point = _installed_point(case_dir)
    case = ctx["case"]
    components = ca._component_from_case_channels(case_dir)
    observations = {
        "dirs_xyz": np.asarray(ctx["inst"]["obs"].dirs, dtype=float),
        "h_angles_deg": np.asarray(ctx["inst"]["angles"], dtype=float),
        "v_angles_deg": np.asarray(ctx["inst"]["angles"], dtype=float),
        "balloon_dirs": np.asarray(ctx["inst"]["obs"].dirs)[np.asarray(ctx["inst"]["obs"].balloon)],
        "balloon_layout": ctx["inst"].get("layout"),
        "h_n": int(np.asarray(ctx["inst"]["obs"].horizontal).size),
        "v_n": int(np.asarray(ctx["inst"]["obs"].vertical).size),
        "balloon_n": int(np.asarray(ctx["inst"]["obs"].balloon).size),
    }
    started = time.perf_counter()
    origin = [float(v) for v in case["frame_origin_m"]]
    preview = ca.evaluate_components(
        components, {"horn": {"translation_m": origin}, "woofer": {"translation_m": origin}},
        frame_origin_m=origin,
        observation_distance_m=float(case["distance_m"]),
        point=point, detail="check", observation=observations)
    elapsed_ms = (time.perf_counter() - started) * 1e3
    reference = replay.evaluate_point(ctx, point, detail="check")
    horn, woofer, total, _ = replay._branches(ctx, point)
    angles = np.asarray(ctx["inst"]["angles"], dtype=float)
    cols, _i0 = _angle_columns(ctx["inst"]["obs"], angles)
    band = _band_mask(np.asarray(ctx["freqs"], dtype=float), float(point.xo_hz))

    field_horn = np.asarray(preview["fields"]["p_by_excitation"]["horn"])
    field_woofer = np.asarray(preview["fields"]["p_by_excitation"]["woofer"])
    dup = _duplicate_columns(np.asarray(ctx["inst"]["obs"].dirs))
    errors = _complex_errors(np.asarray(preview["fields"]["p_total"]), total, cols, band)
    delta = np.abs(np.asarray(preview["fields"]["p_total"]) - total) / errors["scale"]
    metrics_preview = preview["metrics"]
    metrics_reference = reference["metrics"]
    series_delta = None
    if preview.get("series") and reference.get("series"):
        a = np.asarray(preview["series"]["on_axis"]["total_db"], dtype=float)
        b = np.asarray(reference["series"]["on_axis"]["total_db"], dtype=float)
        series_delta = float(np.max(np.abs(a - b)))
    vertical_delta = None
    if preview.get("vertical") and reference.get("vertical"):
        a = np.asarray(preview["vertical"]["nominal_envelope_db"], dtype=float)
        b = np.asarray(reference["vertical"]["nominal_envelope_db"], dtype=float)
        vertical_delta = float(np.max(np.abs(a - b)))
    result = {
        "case": _rel(case_dir), "design_hash": case.get("design_hash"), "box": case.get("box"),
        "point": replay.point_to_dict(point), "detail": "check",
        "n_frequencies": int(np.asarray(ctx["freqs"]).size),
        "n_directions": int(np.asarray(ctx["inst"]["obs"].dirs).shape[0]),
        "frame_origin_m": origin,
        "observation_distance_m": float(case["distance_m"]),
        "frequency_mode": preview["frequency"]["mode"],
        "angular_support": preview["angular_sampling"],
        "channel_max_abs_diff": {
            "horn": float(np.max(np.abs(field_horn[:, ~dup] - ctx["H0"][:, ~dup]))),
            "woofer": float(np.max(np.abs(field_woofer[:, ~dup] - ctx["W0"][:, ~dup]))),
        },
        "channel_max_abs_diff_duplicated_columns": {
            "horn": (float(np.max(np.abs(field_horn[:, dup] - ctx["H0"][:, dup])))
                     if dup.any() else None),
            "woofer": (float(np.max(np.abs(field_woofer[:, dup] - ctx["W0"][:, dup])))
                       if dup.any() else None),
        },
        "complex": errors,
        "duplicate_direction_columns": int(np.count_nonzero(dup)),
        "complex_max_rel_unambiguous": float(np.max(delta[:, ~dup])) if (~dup).any() else None,
        "complex_max_rel_duplicated": float(np.max(delta[:, dup])) if dup.any() else None,
        "metrics_preview": _metric_rows(metrics_preview),
        "metrics_installed": _metric_rows(metrics_reference),
        "metric_deltas_db": _metric_deltas(metrics_preview, metrics_reference),
        "threshold_flips": _threshold_flips(metrics_preview, metrics_reference),
        "gate_verdict": {"preview": preview["gate"]["verdict"],
                         "installed": reference["gate"]["verdict"]},
        "tolerance": {"preview": preview["tolerance"]["status"],
                      "installed": reference["tolerance"]["status"]},
        "series_max_abs_diff_db": series_delta,
        "vertical_max_abs_diff_db": vertical_delta,
        "installed_pass_badge": preview["installed_pass_badge"],
        "provider": preview["provider"],
        "fidelity": preview["fidelity"],
        "pose_policy": ("installed channel fields are expressed in the case frame, so both "
                        "component origins (0,0,0) are placed at the case frame origin"),
        "timing_ms": {"evaluate": round(elapsed_ms, 1)},
    }
    metric_ok = all(abs(v) <= 1e-12 for v in result["metric_deltas_db"].values()
                    if v is not None)
    result["parity_pass"] = bool(
        result["channel_max_abs_diff"]["horn"] <= 1e-12
        and result["channel_max_abs_diff"]["woofer"] <= 1e-12
        and errors["max_rel"] <= 2e-7
        and (result["complex_max_rel_unambiguous"] or 0.0) <= 1e-12
        and metric_ok
        and not result["threshold_flips"]
        and result["gate_verdict"]["preview"] == result["gate_verdict"]["installed"]
        and result["tolerance"]["preview"] == result["tolerance"]["installed"])
    result["note"] = (
        "the only non-zero complex difference comes from stored duplicate directions (the H/V "
        "cuts share 0/+/-90 deg and the balloon polar rows repeat one ray); those stored copies "
        "differ by solver noise and the nearest-direction rule picks one deterministically, so "
        "the unambiguous-column figure is the exactness measure")
    return result


# --------------------------------------------------------------------------- B: paired poses


def _pose_shift(base_case: dict, target_case: dict) -> np.ndarray:
    a = np.asarray(base_case["horn_translation_m"], dtype=float)
    b = np.asarray(target_case["horn_translation_m"], dtype=float)
    return b - a


def paired_pose_shift(base_dir: Path, target_dir: Path, *, point_mode: str = "default") -> dict:
    base_ctx, _ = _installed_point(base_dir)
    target_ctx, target_point = _installed_point(target_dir)
    base_case, target_case = base_ctx["case"], target_ctx["case"]
    freqs_base = np.asarray(base_ctx["freqs"], dtype=float)
    freqs_target = np.asarray(target_ctx["freqs"], dtype=float)
    angles_base = np.asarray(base_ctx["inst"]["angles"], dtype=float)
    angles_target = np.asarray(target_ctx["inst"]["angles"], dtype=float)
    row: dict = {
        "base": _rel(base_dir), "target": _rel(target_dir),
        "design_hash": target_case.get("design_hash"), "box": target_case.get("box"),
    }
    if freqs_base.shape != freqs_target.shape or not np.allclose(freqs_base, freqs_target,
                                                                rtol=0.0, atol=1e-9):
        row["skipped"] = "base and target native frequency grids differ"
        return row
    if angles_base.shape != angles_target.shape or not np.allclose(angles_base, angles_target,
                                                                  rtol=0.0, atol=1e-9):
        row["skipped"] = "base and target angular grids differ"
        return row
    origin_base = np.asarray(base_case["frame_origin_m"], dtype=float)
    origin_target = np.asarray(target_case["frame_origin_m"], dtype=float)
    if float(np.max(np.abs(origin_base - origin_target))) > 1e-9:
        row["skipped"] = "base and target frame origins differ; the poses are not one frame"
        return row
    shift = _pose_shift(base_case, target_case)
    row["horn_translation_shift_m"] = [float(v) for v in shift]
    row["shift_mm"] = [round(float(v) * 1e3, 3) for v in shift]
    row["frame_origin_m"] = [float(v) for v in origin_base]

    components = ca._component_from_case_channels(base_dir)
    observations = {
        "dirs_xyz": np.asarray(base_ctx["inst"]["obs"].dirs, dtype=float),
        "h_angles_deg": angles_base, "v_angles_deg": angles_base,
        "balloon_dirs": np.asarray(base_ctx["inst"]["obs"].dirs)[
            np.asarray(base_ctx["inst"]["obs"].balloon)],
        "balloon_layout": base_ctx["inst"].get("layout"),
        "h_n": int(np.asarray(base_ctx["inst"]["obs"].horizontal).size),
        "v_n": int(np.asarray(base_ctx["inst"]["obs"].vertical).size),
        "balloon_n": int(np.asarray(base_ctx["inst"]["obs"].balloon).size),
    }
    if point_mode == "aligned_to_target":
        point = replay.align_phase_point(target_ctx, target_point)
    else:
        point = target_point
    cols, _i0 = _angle_columns(target_ctx["inst"]["obs"], angles_target)
    band = _band_mask(freqs_target, float(point.xo_hz))
    reference = replay.evaluate_point(target_ctx, point, detail="preview")
    _h, _w, total_target, _ = replay._branches(target_ctx, point)

    def run_pose(translation: np.ndarray) -> dict:
        started = time.perf_counter()
        preview = ca.evaluate_components(
            components,
            {"horn": {"translation_m": [float(v) for v in translation]},
             "woofer": {"translation_m": [float(v) for v in origin_base]}},
            frame_origin_m=origin_base, observation_distance_m=float(target_case["distance_m"]),
            point=point, detail="preview", observation=observations)
        elapsed = (time.perf_counter() - started) * 1e3
        errors = _complex_errors(np.asarray(preview["fields"]["p_total"]), total_target, cols, band)
        metrics = preview["metrics"]
        reference_metrics = reference["metrics"]
        return {
            "complex": errors,
            "metrics": _metric_rows(metrics),
            "metric_deltas_db": _metric_deltas(metrics, reference_metrics),
            "threshold_flips": _threshold_flips(metrics, reference_metrics),
            "gate_verdict": {"preview": preview["gate"]["verdict"],
                             "installed": reference["gate"]["verdict"]},
            "tolerance_status": {"preview": preview["tolerance"]["status"],
                                 "installed": reference["tolerance"]["status"]},
            "timing_ms": round(elapsed, 1),
        }

    correct = run_pose(origin_base + shift)
    reversed_pose = run_pose(origin_base - shift)
    static_base = run_pose(origin_base)
    row["point"] = replay.point_to_dict(point)
    row["point_mode"] = point_mode
    row["crossover_band_hz"] = [float(point.xo_hz * 2.0 ** -0.5),
                                float(point.xo_hz * 2.0 ** 0.5)]
    row["correct_pose"] = correct
    row["reversed_pose"] = reversed_pose
    row["static_base_pose"] = static_base
    row["installed_reference"] = {
        "metrics": _metric_rows(reference["metrics"]),
        "gate_verdict": reference["gate"]["verdict"],
        "tolerance_status": reference["tolerance"]["status"],
    }
    row["sign_check"] = {
        "correct_band_max_rel": correct["complex"]["band_max_rel"],
        "reversed_band_max_rel": reversed_pose["complex"]["band_max_rel"],
        "correct_is_better": bool(correct["complex"]["band_max_rel"]
                                  < reversed_pose["complex"]["band_max_rel"]),
        "ratio": (correct["complex"]["band_max_rel"] / reversed_pose["complex"]["band_max_rel"]
                  if reversed_pose["complex"]["band_max_rel"] else None),
    }
    row["pose_moves_toward_target"] = {
        "static_base_band_max_rel": static_base["complex"]["band_max_rel"],
        "correct_band_max_rel": correct["complex"]["band_max_rel"],
        "pose_improves": bool(correct["complex"]["band_max_rel"]
                              < static_base["complex"]["band_max_rel"]),
        "gain_ratio": (static_base["complex"]["band_max_rel"]
                       / correct["complex"]["band_max_rel"]
                       if correct["complex"]["band_max_rel"] else None),
    }
    row["note"] = ("validation A/B diagnostic with installed channel bases; not production "
                   "independent components and not a claim of installation accuracy")
    return row


# --------------------------------------------------------------------------- C: census


def _bl_prototypes(root: Path, limit: int = 12) -> list[dict]:
    rows: list[dict] = []
    for base in (root / "runs" / "ab_bl", root / "system_runs" / "system"):
        if not base.is_dir():
            continue
        try:
            candidates = sorted(p for p in base.rglob("*.blab*.json") if p.is_file())
        except OSError:
            continue
        for path in candidates[: max(0, limit - len(rows))]:
            try:
                size = int(path.stat().st_size)
            except OSError:
                continue
            rows.append({
                "path": _rel(path), "bytes": size,
                "kind": "boundary_lab_handoff_or_snapshot",
                "usable_as_independent_cabinet_field": False,
                "reason": ("a Boundary Lab handoff/speaker package describes the sources of one "
                           "solved assembly; it is not an isolated cabinet/woofer field, is not "
                           "the 10in_28L cabinet mesh, and this checkout has no BL Level-1 "
                           "pattern importer (GPL-3.0 interop not implemented)"),
            })
    return rows


def census(root: Path) -> dict:
    case_dirs = _case_dirs(root)
    cases: list[dict] = []
    for case_dir in case_dirs:
        try:
            cases.append(json.loads((case_dir / "case.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            cases.append({})
    designs = sorted({str(case.get("design_hash")) for case in cases if case.get("design_hash")})
    without_hash = sum(1 for case in cases if not case.get("design_hash"))
    grids: dict[str, int] = {}
    for case in cases:
        key = str(case.get("grid_id"))
        grids[key] = grids.get(key, 0) + 1

    response_dirs: dict[str, Path] = {}
    trace_count = 0
    for run_dir in sorted(p for p in (root / "runs").iterdir() if p.is_dir()):
        for pattern in ("traces.npz", "*/traces.npz", "designs/*/traces.npz",
                        "verify/designs/*/traces.npz"):
            try:
                trace_count += sum(1 for path in run_dir.glob(pattern) if path.is_file())
            except OSError:
                continue
        for pattern in ("designs/*", "verify/designs/*"):
            for design_dir in run_dir.glob(pattern):
                if not (design_dir / "response.npz").is_file():
                    continue
                response_dirs.setdefault(design_dir.name, design_dir)
    with_response = [d for d in designs if d in response_dirs]
    missing = [d for d in designs if d not in response_dirs]

    registry = ca.registry_manifests(root)
    cabinet_rows = [row for row in registry["manifests"]
                    if row.get("ok") and row.get("role") in ("woofer", "cabinet_woofer")]
    bl_discovery = ca.discover_bl_results(root)
    prototypes = _bl_prototypes(root)
    return {
        "solved_installed_cases": len(case_dirs),
        "unique_design_hashes": len(designs),
        "cases_without_design_hash": without_hash,
        "installed_grid_ids": grids,
        "standalone_response_available": {
            "designs_with_response": len(with_response),
            "designs_missing_response": len(missing),
            "missing_design_hashes": missing[:20],
            "design_dirs_scanned": len(response_dirs),
        },
        "trace_availability": {
            "traces_npz_files": trace_count,
            "note": "count is over runs/<run>/ and its immediate designs/* and verify/designs/* "
                    "children; traces exist only for selected historic solves and are not "
                    "required by the preview",
        },
        "independent_complex_cabinet_fields": {
            "registry_dirs": registry["registry_dirs"],
            "manifests_scanned": registry["scanned"],
            "eligible_structural_matches": len(cabinet_rows),
            "rows": cabinet_rows[:10],
            "boundary_lab_headless": bl_discovery["independent"],
            "note": ("an installed case's woofer channel is a horn-present excitation; it is NOT "
                     "an independent cabinet field and its horn content cannot be removed by "
                     "subtracting SPL"),
        },
        "boundary_lab_results": {
            "scanned": bl_discovery["scanned"],
            "independent_cabinet_results": len(bl_discovery["independent"]),
            "assembled_results_not_independent": len(bl_discovery["assembled"]),
            "assembled_paths": [row.get("path") for row in bl_discovery["assembled"]][:10],
            "note": ("a BL result with a horn excitation/component is an assembled solve; it is "
                     "never usable as an independent cabinet field"),
        },
        "boundary_lab_prototypes": {
            "found": len(prototypes),
            "rows": prototypes,
            "why_not_a_drop_in": ("a BL speaker package is a whole-speaker export of one solved "
                                  "assembly; it is neither an isolated box field nor an importer "
                                  "this module implements"),
        },
        "piston_fallback": {
            "id": "ideal_piston_magnitude_screen_v1",
            "usable_for_coherent_sum": False,
            "module": "hornlab_search.system.piston",
            "note": "labelled SCREEN_MAGNITUDE fallback; no phase, no coherent sum",
        },
        "solver_called": False,
    }


# --------------------------------------------------------------------------- D: Boundary Lab pair


def _bl_channel(asm: bl.BLHeadlessResult, domain: str, excitation: str,
                front: np.ndarray) -> np.ndarray:
    field = next((f for f in asm.fields_for(domain) if f.excitation_id == excitation), None)
    if field is None:
        raise LookupError(f"{excitation} has no field in {domain}")
    angles = field.observation.angles_deg
    mask = (angles >= front[0] - 1e-9) & (angles <= front[-1] + 1e-9)
    return np.asarray(field.p_pa)[:, mask]


def _resample_cuts(field: np.ndarray, source_angles: np.ndarray,
                   target_angles: np.ndarray) -> np.ndarray:
    """Nearest stored direction per target angle (the preview's own angular rule)."""
    index = np.abs(source_angles[None, :] - target_angles[:, None]).argmin(axis=1)
    return field[:, index]


def boundary_lab_pair(root: Path, *, wide: Path = None, assembled: Path = None,
                      horn_response: Path = None) -> dict:
    wide = root / (wide or BL_WIDE)
    assembled = root / (assembled or BL_ASSEMBLED)
    horn_response = root / (horn_response or BL_HORN_STANDALONE)
    row: dict = {"cabinet_result": _rel(wide), "assembled_reference": _rel(assembled),
                 "horn_standalone": _rel(horn_response)}
    if not (wide.is_dir() and assembled.is_dir() and horn_response.is_file()):
        row["skipped"] = "one of the three BL/HornFab inputs is missing"
        return row
    cabinet = ca.component_from_bl_headless(wide, root=root)
    horn = ca.prepare_horn_component(response_path=horn_response, root=root,
                                     runs_root=root / "runs")
    asm = bl.read_bl_headless_result(assembled)
    # The horn pose in the BL project frame is the *assembled* project's declared imported-mesh
    # transform; the cabinet-only result has no imported horn.
    placement = ca._bl_horn_source_translation(ca._bl_project_snapshot(assembled),
                                               design_hash="9e02db06ecc3")
    if not placement:
        placement = cabinet.get("bl_horn_source_placement")
    if not placement:
        row["skipped"] = ("the assembled BL project snapshot declares no single imported-horn "
                          "translation; the horn pose mapping is not proven")
        return row
    translation = list(placement["translation_m"])
    row["horn_pose"] = {"translation_m": translation,
                        "source": "BL project snapshot imported_meshes[horn].translation_mm",
                        "source_file": placement.get("source_file"),
                        "scale_factor": placement.get("scale_factor")}
    domain_h = "observation:horizontal-polar"
    domain_v = "observation:vertical-polar"
    all_angles = np.asarray(asm.fields_for(domain_h)[0].observation.angles_deg, dtype=float)
    native_front = all_angles[(all_angles >= -90.0) & (all_angles <= 90.0)]
    metric_front = np.arange(-90.0, 90.0 + 2.5, 5.0)
    row["grids"] = {
        "native_front_angles_deg": [float(v) for v in native_front],
        "native_front_count": int(native_front.size),
        "metric_front_angles_deg": [float(v) for v in metric_front],
        "metric_front_count": int(metric_front.size),
        "metric_grid_note": ("the installed metric definitions need +/-10/15/20/25/30 deg "
                             "samples, absent from the native 10 deg BL grid, so both the "
                             "preview and the reference are nearest-direction resampled on a "
                             "5 deg front grid for the metric part only"),
    }
    freqs_wide = np.asarray(cabinet["freqs_hz"], dtype=float)
    requested = [float(f) for f in freqs_wide if 500.0 <= f <= 2500.0]
    row["frequencies"] = {
        "requested_hz": requested,
        "requested_count": len(requested),
        "horn_native_count": int(np.asarray(horn["freqs_hz"]).size),
        "cabinet_native_count": int(freqs_wide.size),
        "reference_native": True,
        "horn_interpolation_id": ca.FREQUENCY_INTERPOLATION_ID,
        "continuous_certified": False,
        "note": ("the HornFab standalone horn grid shares no point with the BL 25-frequency grid "
                 "above 500 Hz, so the horn is delay-compensated interpolated while the installed "
                 "reference stays on its native samples; continuous_certified=false"),
    }
    if len(requested) < 2:
        row["skipped"] = "no shared 500-2500 Hz evaluation frequencies"
        return row

    # ---- reference fields on the two grids
    asm_freqs = np.asarray(asm.frequencies_hz, dtype=float)
    requested_array = np.asarray(requested, dtype=float)
    requested_rows = np.array([int(np.argmin(np.abs(asm_freqs - f))) for f in requested],
                              dtype=int)
    if not np.allclose(asm_freqs[requested_rows], requested_array, rtol=0.0, atol=1e-9):
        row["skipped"] = "the requested frequencies are not Boundary Lab native samples"
        return row

    def reference_ctx(front_angles: np.ndarray, native: bool) -> dict:
        def channel(plane_domain: str, excitation: str) -> np.ndarray:
            if native:
                field = _bl_channel(asm, plane_domain, excitation, front_angles)
            else:
                field = _resample_cuts(_bl_channel(asm, plane_domain, excitation, native_front),
                                       native_front, front_angles)
            return field[requested_rows]

        horn_field = np.concatenate([channel(domain_h, "excitation:horn"),
                                     channel(domain_v, "excitation:horn")], axis=1)
        woofer_field = np.concatenate([channel(domain_h, "vented/voltage"),
                                       channel(domain_v, "vented/voltage")], axis=1)
        a = np.radians(front_angles)
        h_dirs = np.column_stack([np.sin(a), np.zeros_like(a), np.cos(a)])
        v_dirs = np.column_stack([np.zeros_like(a), np.sin(a), np.cos(a)])
        obs = ca._CutObservation(dirs=np.vstack([h_dirs, v_dirs]),
                                 horizontal=np.arange(front_angles.size),
                                 vertical=np.arange(front_angles.size, 2 * front_angles.size),
                                 balloon=np.array([], dtype=int),
                                 balloon_weights=np.array([], dtype=float))
        i0 = int(np.argmin(np.abs(front_angles)))
        return {"case": {"frame_origin_m": [0.0, 0.0, 0.0]},
                "inst": {"freqs": requested_array, "angles": front_angles, "obs": obs, "i0": i0},
                "freqs": requested_array, "angles": front_angles,
                "on_col": int(np.asarray(obs.horizontal)[i0]),
                "H0": horn_field, "W0": woofer_field,
                "vert_angles": front_angles[np.abs(front_angles) <= 20.0 + 1e-9],
                "vert_cols": [int(np.asarray(obs.vertical)[j]) for j in
                              np.nonzero(np.abs(front_angles) <= 20.0 + 1e-9)[0]]}

    points = []
    for xo in (700.0, 900.0, 1100.0):
        for polarity in (1.0, -1.0):
            for delay in (0.0, 0.1):
                points.append(replay.point_from_dict({
                    "xo_hz": xo, "slope": "LR4",
                    "delay_channel": "woofer" if delay > 0 else "horn",
                    "delay_ms": delay, "horn_gain_db": 0.0, "woofer_polarity": polarity}))

    observations = {
        "native": _front_cut_observation(native_front),
        "metric": _front_cut_observation(metric_front),
    }
    rows = []
    for point in points:
        native_ctx = reference_ctx(native_front, native=True)
        metric_ctx = reference_ctx(metric_front, native=False)
        metric_ref = replay.evaluate_point(metric_ctx, point, detail="preview")
        _h, _w, native_total, _ = replay._branches(native_ctx, point)
        preview_native = ca.evaluate_components(
            {"horn": horn, "woofer": cabinet},
            {"horn": {"translation_m": translation}, "woofer": {}},
            frame_origin_m=[0.0, 0.0, 0.0], observation_distance_m=2.0,
            observation=observations["native"], freqs_hz=requested, point=point)
        preview_metric = ca.evaluate_components(
            {"horn": horn, "woofer": cabinet},
            {"horn": {"translation_m": translation}, "woofer": {}},
            frame_origin_m=[0.0, 0.0, 0.0], observation_distance_m=2.0,
            observation=observations["metric"], freqs_hz=requested, point=point)
        cols, i0 = _angle_columns(native_ctx["inst"]["obs"], native_front)
        band = _band_mask(requested_array, float(point.xo_hz))
        errors = _complex_errors(np.asarray(preview_native["fields"]["p_total"]), native_total,
                                 cols, band)
        on_axis_hz = requested_array[int(np.argmin(np.abs(requested_array - point.xo_hz)))]
        on_axis_band = _band_mask(requested_array, float(point.xo_hz))
        ref_db = 20.0 * np.log10(np.maximum(np.abs(native_total[on_axis_band, i0]), 1e-30))
        prev_db = 20.0 * np.log10(np.maximum(np.abs(
            np.asarray(preview_native["fields"]["p_total"])[on_axis_band, i0]), 1e-30))
        rows.append({
            "point": replay.point_to_dict(point),
            "complex": errors,
            "on_axis_band_db_error": {
                "max_abs_db": float(np.max(np.abs(prev_db - ref_db))),
                "mean_abs_db": float(np.mean(np.abs(prev_db - ref_db))),
                "reference_sample_hz": float(on_axis_hz),
            },
            "native_support_qualified": bool(
                preview_native["frequency"].get("native_support_qualified")),
            "metrics_preview": _metric_rows(preview_metric["metrics"]),
            "metrics_reference": _metric_rows(metric_ref["metrics"]),
            "metrics_note": ("the installed metrics are reported only when native frequency "
                             "support is qualified; an interpolated branch never produces a "
                             "metric value here"
                             if preview_metric.get("metrics") is None else None),
            "metrics_unavailable_reason": preview_metric.get("metrics_unavailable_reason"),
            "metric_deltas_db": _metric_deltas(preview_metric["metrics"], metric_ref["metrics"]),
            "threshold_flips": _threshold_flips(preview_metric["metrics"], metric_ref["metrics"]),
            "gate_verdict": {"preview": preview_metric["gate"]["verdict"],
                             "reference": metric_ref["gate"]["verdict"]},
            "level": preview_native["level"],
            "observation": {"balloon_available": preview_native["observation"]["balloon_available"],
                            "replay_grid": preview_native["observation"]["replay_grid"]},
            "angular_sampling": preview_native["angular_sampling"],
        })
    # ---- branch table at one representative point (xo 900, default polarity)
    representative = points[1] if len(points) > 1 else points[0]
    native_ctx = reference_ctx(native_front, native=True)
    preview_native = ca.evaluate_components(
        {"horn": horn, "woofer": cabinet},
        {"horn": {"translation_m": translation}, "woofer": {}},
        frame_origin_m=[0.0, 0.0, 0.0], observation_distance_m=2.0,
        observation=observations["native"], freqs_hz=requested, point=representative)
    cols, i0 = _angle_columns(native_ctx["inst"]["obs"], native_front)
    band = _band_mask(requested_array, float(representative.xo_hz))
    idx = int(np.argmin(np.abs(requested_array - representative.xo_hz)))
    branches = {}
    h_count = native_front.size
    for role, excitation in (("horn", "excitation:horn"), ("woofer", "vented/voltage")):
        preview_field = np.asarray(preview_native["fields"]["p_by_excitation"][role])[:, :h_count]
        inst_field = _bl_channel(asm, domain_h, excitation, native_front)[requested_rows]
        ref_on = complex(inst_field[idx, i0])
        prev_on = complex(preview_field[idx, i0])
        scale = abs(ref_on) / abs(prev_on) if abs(prev_on) else float("nan")
        plane = np.arange(h_count)
        shape = np.abs(preview_field[np.ix_(band, plane)] * scale
                       - inst_field[np.ix_(band, plane)])
        ref_band = np.abs(inst_field[np.ix_(band, plane)])
        branches[role] = {
            "installed_excitation": excitation,
            "level_ratio_db": float(20.0 * np.log10(abs(ref_on / prev_on))) if prev_on else None,
            "on_axis_phase_diff_deg": float(np.degrees(np.angle(ref_on / prev_on)))
            if prev_on else None,
            "level_matched_shape_max_rel": float(np.max(shape)) / float(np.max(ref_band)),
            "level_matched_shape_rms_rel": (float(np.sqrt(np.mean(shape ** 2)))
                                            / float(np.sqrt(np.mean(ref_band ** 2)))),
            "note": ("a level offset is reported, not corrected: the two sides are different "
                     "solves (isolated vs assembled, quarter vs full horn mesh)"),
        }
    horn_mesh = None
    try:
        manifest_path = assembled / "manifest.json"
        if manifest_path.is_file():
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            horn_mesh = next((m for m in payload.get("meshes", [])
                              if m.get("id") == "mesh:horn"), None)
    except (OSError, ValueError):
        horn_mesh = None
    row.update({
        "evaluations": rows,
        "branches_at_xo_900": branches,
        "branch_point": replay.point_to_dict(representative),
        "lineage": {
            "horn_preview": {
                "design_hash": horn["artifact"].get("design_hash"),
                "quadrants": (horn["artifact"].get("symmetry") or {}).get("quadrants"),
                "n_freqs": int(np.asarray(horn["freqs_hz"]).size),
                "balloon_n": int(horn["balloon_n"]),
                "distance_m": float(horn["distance_m"]),
                "mesh_digest": horn["artifact"].get("geometry_digest"),
            },
            "horn_installed_reference": {
                "mesh_sha256": None if not horn_mesh else horn_mesh.get("sha256"),
                "mesh_size_bytes": None if not horn_mesh else horn_mesh.get("size_bytes"),
                "note": "full mesher output imported into the BL project; the preview horn is "
                        "the quarter-mesh standalone solve",
            },
            "cabinet_preview": {
                "box": cabinet["artifact"].get("box"),
                "per_input": cabinet["per_input"],
                "reference": cabinet["artifact"]["basis"].get("reference"),
                "geometry_digest": cabinet["artifact"].get("geometry_digest"),
                "excitations": cabinet["artifact"]["producer"].get("excitation_ids"),
                "cuts_only": cabinet["balloon_n"] == 0,
            },
            "box_is_not_10in_28L": cabinet["artifact"].get("box") != "10in_28L",
            "per_input_mismatch": {"horn": horn["per_input"],
                                   "cabinet": cabinet["per_input"]},
        },
        "claims": {
            "balloon": False, "di": False, "sound_power": False,
            "installed_pass_badge": False, "calibrated_sum": False,
            "note": ("cuts-only comparison at a relative level match; the mixed per-input bases "
                     "mean combine.combine is not the summer (reported per evaluation)"),
        },
        "interpretation": (
            "The cabinet branch quantifies the missing installation physics for the cabinet "
            "alone; the horn branch additionally carries a source-model/level/mesh-lineage "
            "difference (measured, not corrected), so the combined error is dominated by the "
            "horn substitution rather than by the cabinet superposition. No accuracy claim."),
    })
    return row


# --------------------------------------------------------------------------- main


def _summary(report: dict) -> list[str]:
    def fmt(value) -> str:
        return "n/a" if value is None else f"{value:+.3f}"

    lines: list[str] = []
    parity = report["zero_pose_parity"]
    if "error" in parity:
        lines.append(f"[A] zero-pose parity: ERROR {parity['error']}")
    else:
        c = parity["complex"]
        d = parity["metric_deltas_db"]
        lines.append(
            f"[A] zero-pose parity {_case_name(Path(parity['case']))}: "
            f"max|dp|/max|p| = {c['max_rel']:.3e} (unambiguous "
            f"{parity['complex_max_rel_unambiguous']:.3e}, "
            f"{parity['duplicate_direction_columns']} duplicate-dir columns), "
            f"d_seated {fmt(d['seated_loss'])} dB, d_ripple {fmt(d['on_axis_ripple'])} dB, "
            f"d_drop {fmt(d['vertical_drop'])} dB -> "
            f"{'PASS' if parity['parity_pass'] else 'FAIL'}")
    for row in report["paired_pose"]:
        name = f"{_case_name(Path(row['base']))} -> {_case_name(Path(row['target']))}" \
            if "base" in row and "target" in row else "?"
        if "skipped" in row:
            lines.append(f"[B] {name}: SKIPPED ({row['skipped']})")
            continue
        if "error" in row:
            lines.append(f"[B] {name} @ {row.get('point_mode')}: ERROR {row['error']}")
            continue
        correct = row["correct_pose"]
        rev = row["reversed_pose"]
        d = correct["metric_deltas_db"]
        lines.append(
            f"[B] {name} @ {row['point_mode']} (xo {row['point']['xo_hz']:g} Hz, "
            f"shift {row['shift_mm']} mm): band max rel correct "
            f"{correct['complex']['band_max_rel']:.3e} vs static-base "
            f"{row['static_base_pose']['complex']['band_max_rel']:.3e} vs reversed "
            f"{rev['complex']['band_max_rel']:.3e} | d_seated {fmt(d['seated_loss'])} dB, "
            f"d_ripple {fmt(d['on_axis_ripple'])} dB, d_drop {fmt(d['vertical_drop'])} dB, "
            f"flips {len(correct['threshold_flips'])}, sign "
            f"{'OK' if row['sign_check']['correct_is_better'] else 'WRONG'}")
    c = report["census"]
    if c.get("skipped"):
        lines.append("[C] census: SKIPPED")
    elif "error" in c:
        lines.append(f"[C] census: ERROR {c['error']}")
    else:
        lines.append(
            f"[C] census: {c['solved_installed_cases']} solved cases, "
            f"{c['unique_design_hashes']} designs, "
            f"{c['standalone_response_available']['designs_with_response']} with a standalone "
            f"response ({c['standalone_response_available']['designs_missing_response']} missing), "
            f"{c['trace_availability']['traces_npz_files']} traces.npz files")
        lines.append(
            f"    BL: {c['boundary_lab_results']['independent_cabinet_results']} independent "
            f"cabinet result(s), "
            f"{c['boundary_lab_results']['assembled_results_not_independent']} assembled "
            f"(not independent), {c['boundary_lab_prototypes']['found']} package prototype "
            f"file(s); internal registry: "
            f"{c['independent_complex_cabinet_fields']['eligible_structural_matches']}")
    pair = report.get("boundary_lab_pair", {})
    if "skipped" in pair:
        lines.append(f"[D] BL 12in pair: SKIPPED ({pair['skipped']})")
    elif "error" in pair:
        lines.append(f"[D] BL 12in pair: ERROR {pair['error']}")
    else:
        evals = pair.get("evaluations") or []
        flips = sum(len(row["threshold_flips"]) for row in evals)
        worst = max((row["complex"]["band_max_rel"] for row in evals), default=float("nan"))
        best = min((row["complex"]["band_max_rel"] for row in evals), default=float("nan"))
        branch = pair.get("branches_at_xo_900", {})
        native_ok = all(row.get("native_support_qualified") for row in evals)
        lines.append(
            f"[D] BL 12in pair ({len(evals)} LR4 points, {pair['frequencies']['requested_count']} "
            f"freqs 500-2500 Hz, cuts-only): band max rel {best:.3f}..{worst:.3f}, "
            f"threshold flips {flips}, native frequency support "
            f"{'qualified' if native_ok else 'NOT qualified (horn interpolated: metrics unavailable)'}")
        for role, row in branch.items():
            lines.append(
                f"    {role}: level {fmt(row['level_ratio_db'])} dB vs installed, "
                f"on-axis phase {fmt(row['on_axis_phase_diff_deg'])} deg, "
                f"level-matched shape rms {row['level_matched_shape_rms_rel']:.3f}")
    lines.append(f"[guard] solver_called={report['no_solver']['solver_called']}, "
                 f"patched={len(report['no_solver']['patched'])} entry points")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(REPO), help="project root (approved root)")
    parser.add_argument("--out",
                        default=str(REPO / "system_runs" / "component_assembly_check"
                                    / "component_assembly_check_2026-12-16.json"),
                        help="JSON report path (the only file written; copy it into "
                             "docs/evidence from the owning lane)")
    parser.add_argument("--case", default=None,
                        help="installed case dir for the zero-pose parity (default: the 10in_28L "
                             "spacing220_p80 case)")
    parser.add_argument("--pair", action="append", default=None,
                        help="BASE=TARGET case directory names for the paired pose check "
                             "(repeatable; default: the three 220 mm spacing pairs)")
    parser.add_argument("--point-mode", choices=("default", "aligned_to_target", "both"),
                        default="both", help="DSP point used for the paired comparison")
    parser.add_argument("--skip-census", action="store_true")
    parser.add_argument("--skip-bl-pair", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    out_path = Path(args.out)
    started = time.perf_counter()
    report: dict = {
        "schema": SCHEMA,
        "policy_id": ca.ASSEMBLY_PREVIEW_POLICY_ID,
        "fidelity": ca.ASSEMBLY_PREVIEW_FIDELITY,
        "root": str(root),
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "limitations": list(LIMITATIONS),
        "cache_stats_before": ca.cache_stats(),
    }
    guard = SolverGuard()
    with guard:
        report["no_solver"] = {"patched": list(guard.patched), "solver_called": False}

        # ---- A
        case_dir = Path(args.case) if args.case else root / DEFAULT_CASE
        if not (case_dir / "case.json").is_file():
            report["zero_pose_parity"] = {"error": f"case not found: {case_dir}"}
        else:
            try:
                report["zero_pose_parity"] = zero_pose_parity(case_dir)
            except Exception as exc:                     # noqa: BLE001 - report, do not crash
                report["zero_pose_parity"] = {"error": f"{type(exc).__name__}: {exc}"}

        # ---- B
        pairs = []
        if args.pair:
            for spec in args.pair:
                base_name, _, target_name = spec.partition("=")
                pairs.append((base_name.strip(), target_name.strip()))
        else:
            pairs = list(DEFAULT_PAIRS)
        rows: list[dict] = []
        for base_name, target_name in pairs:
            base_dir = _find_case(root, base_name)
            target_dir = _find_case(root, target_name)
            if base_dir is None or target_dir is None:
                rows.append({"base": base_name, "target": target_name,
                             "skipped": f"case not found ({base_dir is None}, "
                                        f"{target_dir is None})"})
                continue
            modes = ("default", "aligned_to_target") if args.point_mode == "both" \
                else (args.point_mode,)
            for mode in modes:
                try:
                    rows.append(paired_pose_shift(base_dir, target_dir, point_mode=mode))
                except Exception as exc:                 # noqa: BLE001
                    rows.append({"base": _rel(base_dir), "target": _rel(target_dir),
                                 "point_mode": mode,
                                 "error": f"{type(exc).__name__}: {exc}"})
        report["paired_pose"] = rows

        # ---- C
        if args.skip_census:
            report["census"] = {"skipped": True}
        else:
            try:
                report["census"] = census(root)
            except Exception as exc:                     # noqa: BLE001
                report["census"] = {"error": f"{type(exc).__name__}: {exc}"}

        # ---- D
        if args.skip_bl_pair:
            report["boundary_lab_pair"] = {"skipped": True}
        else:
            try:
                report["boundary_lab_pair"] = boundary_lab_pair(root)
            except Exception as exc:                     # noqa: BLE001
                report["boundary_lab_pair"] = {"error": f"{type(exc).__name__}: {exc}"}

    report["cache_stats_after"] = ca.cache_stats()
    report["no_solver"]["wall_seconds"] = round(time.perf_counter() - started, 1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ca._jsonable(report), indent=1, sort_keys=True,
                                   allow_nan=False) + "\n", encoding="utf-8")
    for line in _summary(report):
        print(line)
    print(f"report: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
