"""Bounded browser for ``system.crossover_study_v1`` reports (read-only).

The study JSON is 3–4 MB per case (465 DSP points, per-point metrics, per-label curves and the full
markdown report).  A GUI page cannot fetch that, so this module serves three bounded views of the
same stored reports:

* ``hw_studies`` — a summary row per report (case, band, calibration quality, best point, Pareto
  size).  Enough to choose a comparison; no curves.
* ``hw_study_detail`` — one report with the ranking scalars the GUI needs, a compact Pareto table
  and per-point metrics for a bounded selection (at most ``MAX_DETAIL_POINTS``).  Full
  ``curves_db_rel`` arrays are served only for explicitly requested points (at most
  ``MAX_CURVE_POINTS``), because that is the only part that is large.
* ``hw_study_compare`` — two to four reports against one another, with an explicit compatibility
  verdict.  A band, domain, frame, unit or quality mismatch is refused with its reason instead of
  being plotted together.

Every reported number is copied from the stored report.  Nothing is recomputed, no scalar is
derived from a missing value, and an absent metric stays absent.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import data_hw_assembly as ASM

#: Ranking keys the GUI renders.  ``report`` (the whole markdown body) is deliberately excluded:
#: it is megabytes, and the CLI already prints it.
RANKING_KEYS = (
    "axes", "axes_omitted", "directions", "display_axes", "constraints", "top_k", "top_k_policy",
    "best_point", "best_status", "winner", "winner_is", "winner_status", "admissible_winner",
    "admissible_rows", "gain_edge", "required_level_offsets", "null_handling",
    "system_objective_version", "identities",
)

#: Validity keys carried to the GUI (everything except the bulky ``curves`` list, which is
#: summarised separately).
VALIDITY_SKIP = ("curves",)
CURVE_FIELDS = ("label", "domain_id", "azimuth_deg", "elevation_deg", "per_input",
                "calibration_id", "angular_frame", "sum_basis")
PARETO_AXES = ("xo_ripple_db", "xo_ripple_null_masked", "vertical_cancel_p90_db",
               "vertical_cancel_worst_db", "seat_variation_db", "eq_max_boost_db",
               "directivity_step_abs_db")

MAX_DETAIL_POINTS = 24
MAX_CURVE_POINTS = 4
MAX_PARETO_ROWS = 200
MAX_COMPARE_STUDIES = 4


class StudyBrowseError(ValueError):
    """A study request that cannot be answered honestly (unknown file, too many curves, ...)."""


def _read(path: Path) -> dict[str, Any]:
    data = ASM.cached_study_json(path)
    if not isinstance(data, Mapping) or "ranking" not in data or "validity" not in data:
        raise StudyBrowseError(f"{path.name} is not a system.crossover_study_v1 report")
    return dict(data)


def _resolve(store: str | Path, file: str) -> Path:
    """The stored report named by a store-relative path, or a refusal."""
    text = str(file or "").strip().replace("\\", "/")
    if not text or text.startswith("/") or ".." in Path(text).parts:
        raise StudyBrowseError(f"study file {file!r} must be store-relative")
    root = Path(store).resolve()
    candidate = (root / text).resolve()
    if root not in candidate.parents or not candidate.is_file() or candidate.suffix != ".json":
        raise StudyBrowseError(f"no study report at {text!r} inside the store")
    return candidate


def _iter_reports(store: str | Path) -> list[Path]:
    out: list[Path] = []
    for path in ASM._iter_json(store, ASM.STUDY_GLOBS, ASM.STUDY_MAX_BYTES):
        data = ASM.cached_study_json(path)
        if isinstance(data, Mapping) and "ranking" in data and "validity" in data:
            out.append(path)
    return out


def _summary(store: str | Path, path: Path, data: Mapping[str, Any]) -> dict[str, Any]:
    validity = data.get("validity") if isinstance(data.get("validity"), Mapping) else {}
    ranking = data.get("ranking") if isinstance(data.get("ranking"), Mapping) else {}
    points = data.get("points") or ()
    schema = (data.get("metrics_schema")
              or (validity.get("metrics_schema") if isinstance(validity, Mapping) else None)
              or "crossover_metrics_v1")
    return {
        "file": ASM._rel(store, path),
        "schema": data.get("schema"),
        "metrics_schema": str(schema),
        "is_v2": str(schema) == "crossover_metrics_v2",
        "study_revision": data.get("study_revision"),
        "case_key": validity.get("case_key"),
        "candidate_id": validity.get("candidate_id") or data.get("candidate_id"),
        "plan_id": validity.get("plan_id") or data.get("plan_id"),
        "calibration_id": validity.get("calibration_id") or data.get("calibration_id"),
        "calibration_quality": validity.get("calibration_quality"),
        "calibration_state": validity.get("calibration_state"),
        "band_hz": validity.get("band_hz"),
        "angular_window_deg": validity.get("angular_window_deg"),
        "on_axis_label": validity.get("on_axis_label"),
        "observation_labels": list(data.get("observation_labels") or ()),
        "model_fidelity": validity.get("model_fidelity"),
        "best_point": ranking.get("best_point"),
        "best_status": ranking.get("best_status"),
        "winner": ranking.get("winner"),
        "winner_status": ranking.get("winner_status"),
        "admissible_winner": ranking.get("admissible_winner"),
        "points": len(points),
        "pareto": len(ranking.get("pareto_frontier") or ()),
        "frequencies": len(data.get("frequencies_hz") or ()),
        "gain_range_db": validity.get("gain_range_db"),
        "headroom_excursion": validity.get("headroom_excursion"),
        "sound_power": validity.get("sound_power"),
        "numerical_confidence": validity.get("numerical_confidence"),
        "null_handling": validity.get("null_handling") or ranking.get("null_handling"),
        "admissible_rows": len(ranking.get("admissible_rows") or ()),
    }


def _point_view(point: Mapping[str, Any], *, curves: bool) -> dict[str, Any]:
    out = {
        "point_id": point.get("point_id"),
        "fc_hz": point.get("fc_hz"),
        "order": point.get("order"),
        "polarity_woofer": point.get("polarity_woofer"),
        "gain_db_horn": point.get("gain_db_horn"),
        "relative_delay_ms": point.get("relative_delay_ms"),
        "axis_status": point.get("axis_status"),
        "metrics": point.get("metrics"),
    }
    if curves:
        out["curves_db_rel"] = point.get("curves_db_rel")
    return out


def _pareto_rows(points: Mapping[str, Mapping[str, Any]], ids: Iterable[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for point_id in list(ids)[:MAX_PARETO_ROWS]:
        point = points.get(str(point_id))
        if not isinstance(point, Mapping):
            continue
        metrics = point.get("metrics") if isinstance(point.get("metrics"), Mapping) else {}
        row = {"point_id": point_id}
        for axis in PARETO_AXES:
            row[axis] = metrics.get(axis)
        rows.append(row)
    return rows


def hw_studies(root: str | Path, store: str | Path) -> dict[str, Any]:
    """One summary row per stored crossover-study report."""
    rows: list[dict[str, Any]] = []
    skipped: list[str] = []
    for path in _iter_reports(store):
        try:
            data = _read(path)
        except (OSError, ValueError, StudyBrowseError) as exc:
            skipped.append(f"{ASM._rel(store, path)}: {type(exc).__name__}: {exc}")
            continue
        rows.append(_summary(store, path, data))
    rows.sort(key=lambda r: (str(r.get("case_key") or ""), r["file"]))
    # One study per case: a v2 revision supersedes the historic v1 report for DISPLAY purposes, but
    # the v1 file is still listed so the supersession is visible rather than hidden.
    by_case: dict[str, dict[str, Any]] = {}
    superseded: dict[str, list[str]] = {}
    for row in rows:
        case = str(row.get("case_key") or row["file"])
        current = by_case.get(case)
        if current is None or (row.get("is_v2") and not current.get("is_v2")):
            if current is not None:
                superseded.setdefault(case, []).append(str(current["file"]))
            by_case[case] = row
        else:
            superseded.setdefault(case, []).append(str(row["file"]))
    primary = list(by_case.values())
    for row in primary:
        row["superseded_files"] = superseded.get(str(row.get("case_key") or row["file"]), [])
    primary.sort(key=lambda r: (not r.get("is_v2"), str(r.get("case_key") or "")))
    notes = [
        "a study report is a CPU crossover analysis of already-solved fields; it is not a "
        "speaker ranking and not a measurement",
        "reports are read from system/crossover_study_*/crossover_study_*.json only",
    ]
    if any(r.get("is_v2") for r in primary):
        notes.append(
            "crossover_metrics_v2 reports are shown in place of their historic v1 file; the v1 file "
            "stays on disk, byte-identical, and is listed under 'superseded'")
    return {
        "studies": primary,
        "count": len(primary),
        "superseded_count": sum(len(v) for v in superseded.values()),
        "skipped": skipped,
        "notes": notes,
    }


def _metrics_v2(point: Mapping[str, Any]) -> dict[str, Any] | None:
    """The corrected, raw-first metric block for one point (``crossover_metrics_v2``), or None.

    Field names come from ``docs/evidence/horn_woofer_correction_2026-12-01/API_lane_b.md``. Every
    value is copied; nothing is recomputed and an absent value stays absent. ``masked`` is returned
    as a diagnostic only and is never labelled primary.
    """
    metrics = point.get("metrics") if isinstance(point.get("metrics"), Mapping) else {}
    if str(metrics.get("metrics_schema") or "") != "crossover_metrics_v2":
        return None
    def block(name: str) -> Mapping[str, Any]:
        value = metrics.get(name)
        return value if isinstance(value, Mapping) else {}
    xo = block("xo_ripple")
    common = block("common_band_ripple")
    adm = block("admissibility")
    slopes = block("branch_slopes")
    legacy = block("acoustic_slopes")
    direct = block("directivity")
    seat = block("seat_variation")
    eq = block("eq_demand")
    null_flag = block("null_flag")
    return {
        "schema": "crossover_metrics_v2",
        "raw_db": metrics.get("xo_ripple_raw_db"),
        "masked_db": metrics.get("xo_ripple_masked_db", metrics.get("xo_ripple_db")),
        "primary": metrics.get("xo_ripple_primary"),
        "common_band_raw_db": metrics.get("common_band_ripple_raw_db"),
        "common_band_masked_db": metrics.get("common_band_ripple_masked_db"),
        "xo_band_hz": metrics.get("xo_band_hz"),
        "comparison_band_hz": metrics.get("comparison_band_hz"),
        "window": {
            "n_samples": xo.get("n_samples"), "n_kept": xo.get("n_kept"),
            "coverage_fraction": xo.get("coverage_fraction"),
            "max_gap_oct": xo.get("max_gap_oct"),
            "nearest_sample_oct": xo.get("nearest_sample_oct"),
            "n_below_fc": xo.get("n_below_fc"), "n_above_fc": xo.get("n_above_fc"),
            "masked_hz": xo.get("masked_hz"), "mask_reason": xo.get("mask_reason"),
            "status": xo.get("status"),
        },
        "common_window": {
            "n_samples": common.get("n_samples"), "n_kept": common.get("n_kept"),
            "coverage_fraction": common.get("coverage_fraction"),
            "max_gap_oct": common.get("max_gap_oct"), "status": common.get("status"),
        },
        "admissibility": {
            "status": adm.get("status"), "tokens": list(adm.get("tokens") or ()),
            "claim": adm.get("claim"), "primary_metric": adm.get("primary_metric"),
            "masked_is_not_an_admission_criterion": adm.get("masked_is_not_an_admission_criterion"),
        },
        "branch_slopes": {
            "horn_highpass_db_oct": slopes.get("horn_highpass_db_oct"),
            "woofer_lowpass_db_oct": slopes.get("woofer_lowpass_db_oct"),
            "sum_tilt_highpass_db_oct": slopes.get("sum_tilt_highpass_db_oct"),
            "sum_tilt_lowpass_db_oct": slopes.get("sum_tilt_lowpass_db_oct"),
            "status": slopes.get("status"), "label": slopes.get("label"),
            "is_measurement": slopes.get("is_measurement"),
            "reasons": {k: (slopes.get(k) or {}).get("reason")
                        for k in ("horn_highpass", "woofer_lowpass") if isinstance(slopes.get(k), Mapping)},
        },
        "sum_tilt_legacy_db_oct": {
            "highpass": legacy.get("highpass_db_oct"), "lowpass": legacy.get("lowpass_db_oct"),
            "meaning": legacy.get("meaning"), "superseded_by": legacy.get("superseded_by"),
        },
        "directivity": {
            "status": direct.get("status"),
            "normalized_transition_db": direct.get("normalized_transition_db"),
            "transition_abs_db": direct.get("transition_abs_db"),
            "reference_label": direct.get("reference_label"),
            "reason": direct.get("reason"),
            "legacy_abs_db": metrics.get("directivity_step_legacy_abs_db"),
            "method": direct.get("method"),
        },
        "seat_variation": {
            "worst_db": seat.get("worst_db"), "p50_db": seat.get("p50_db"),
            "p90_db": seat.get("p90_db"), "p95_db": seat.get("p95_db"),
            "worst_freq_hz": seat.get("worst_freq_hz"), "n_samples": seat.get("n_samples"),
            "coverage_loss_db": seat.get("coverage_loss_db"),
            "worst_angle_deg": seat.get("worst_angle_deg"),
        },
        "eq_demand": {
            "uncapped_max_boost_db": eq.get("uncapped_max_boost_db"),
            "feasible_max_boost_db": eq.get("feasible_max_boost_db"),
            "cap_db": eq.get("cap_db"), "residual_after_cap_db": eq.get("residual_after_cap_db"),
            "clipped": eq.get("clipped"), "status": eq.get("status"),
        },
        "null_flag": {
            "status": null_flag.get("status"), "worst_direction": null_flag.get("worst_direction"),
            "worst_dip_db": null_flag.get("worst_dip_db"),
            "worst_freq_hz": null_flag.get("worst_freq_hz"),
            "n_samples": null_flag.get("n_samples"), "sparse": null_flag.get("sparse"),
            "proves_absence": null_flag.get("proves_absence"),
            "sign_convention": null_flag.get("sign_convention"),
        },
        "axis_status": point.get("axis_status"),
    }


def hw_study_detail(root: str | Path, store: str | Path, file: str,
                    *, points: Iterable[str] = ()) -> dict[str, Any]:
    """One report, bounded: ranking scalars, a Pareto table and a small selected set of points."""
    path = _resolve(store, file)
    data = _read(path)
    validity = data.get("validity") if isinstance(data.get("validity"), Mapping) else {}
    ranking = data.get("ranking") if isinstance(data.get("ranking"), Mapping) else {}
    raw_points = data.get("points") or ()
    by_id: dict[str, Mapping[str, Any]] = {}
    for point in raw_points:
        if isinstance(point, Mapping) and point.get("point_id"):
            by_id[str(point["point_id"])] = point

    requested = [str(p) for p in points][:MAX_CURVE_POINTS]
    unknown = [pid for pid in requested if pid not in by_id]
    best = ranking.get("best_point")
    admissible = ranking.get("admissible_winner")
    selected: list[str] = []
    for point_id in ([best] if best else []) + ([admissible] if admissible else []) + requested:
        if point_id and point_id in by_id and point_id not in selected:
            selected.append(point_id)
    if not selected:
        # A v2 report with no winner still has exploratory rows; show the top one so the page has
        # something real to render, clearly labelled by admissibility rather than as a best point.
        for point_id in (ranking.get("top_k") or [])[:1]:
            if point_id in by_id:
                selected.append(str(point_id))
        if not selected and by_id:
            selected.append(next(iter(by_id)))
    selected = selected[:MAX_DETAIL_POINTS]

    detail_points: dict[str, Any] = {}
    for point_id in selected:
        detail_points[point_id] = _point_view(by_id[point_id], curves=point_id in requested)

    # v2 metrics for the same selected points, raw-first. Absent for a v1 report.
    metrics_v2: dict[str, Any] = {}
    for point_id in selected:
        block = _metrics_v2(by_id[point_id])
        if block is not None:
            metrics_v2[point_id] = block

    trimmed_validity = {k: v for k, v in validity.items() if k not in VALIDITY_SKIP}
    trimmed_validity["curves"] = [
        {field: entry.get(field) for field in CURVE_FIELDS}
        for entry in (validity.get("curves") or ())
        if isinstance(entry, Mapping)
    ]
    trimmed_ranking = {k: ranking.get(k) for k in RANKING_KEYS}
    trimmed_ranking["pareto_frontier"] = list(ranking.get("pareto_frontier") or ())[:MAX_PARETO_ROWS]
    trimmed_ranking["pareto_rows"] = _pareto_rows(by_id, ranking.get("pareto_frontier") or ())

    return {
        "file": ASM._rel(store, path),
        "summary": _summary(store, path, data),
        "frequencies_hz": [float(f) for f in (data.get("frequencies_hz") or ())],
        "observation_labels": list(data.get("observation_labels") or ()),
        "ranking": trimmed_ranking,
        "validity": trimmed_validity,
        "points": detail_points,
        "metrics_v2": metrics_v2,
        "selected_point_ids": selected,
        "curves_served_for": [pid for pid in requested if pid in detail_points],
        "unknown_point_ids": unknown,
        "requested_curve_points": requested,
        "limits": {"max_detail_points": MAX_DETAIL_POINTS, "max_curve_points": MAX_CURVE_POINTS,
                   "max_pareto_rows": MAX_PARETO_ROWS},
        "counts": {"points": len(raw_points), "pareto": len(ranking.get("pareto_frontier") or ())},
        "notes": [
            "curves_db_rel is relative to each study's own on-axis reference; two studies' "
            "absolute levels are not comparable from these arrays",
            "the markdown report body is not sent here; the CLI prints it",
        ],
    }


def _comparison_point(data: Mapping[str, Any]) -> Mapping[str, Any] | None:
    validity = data.get("validity") if isinstance(data.get("validity"), Mapping) else {}
    point = validity.get("comparison_point")
    return point if isinstance(point, Mapping) else None


def hw_study_compare(root: str | Path, store: str | Path,
                     files: Iterable[str]) -> dict[str, Any]:
    """Two to four reports side by side, with an explicit compatibility verdict.

    ``compatible`` is false when the reports do not share a band, an observation domain set, a
    per-input basis, a calibration quality class or a frequency grid.  The GUI must show the refusal
    rather than plot the pair: a silent overlay would compare different questions.
    """
    wanted = [str(f) for f in files if str(f or "").strip()]
    if len(wanted) > MAX_COMPARE_STUDIES:
        raise StudyBrowseError(f"at most {MAX_COMPARE_STUDIES} studies can be compared at once")
    if len(wanted) < 2:
        raise StudyBrowseError("a study comparison needs at least two reports")

    entries: list[dict[str, Any]] = []
    for file in wanted:
        path = _resolve(store, file)
        data = _read(path)
        validity = data.get("validity") if isinstance(data.get("validity"), Mapping) else {}
        entries.append({
            "file": ASM._rel(store, path),
            "summary": _summary(store, path, data),
            "band_hz": validity.get("band_hz"),
            "domain": validity.get("study_domain"),
            "metrics_schema": str(validity.get("metrics_schema")
                                  or data.get("metrics_schema") or "crossover_metrics_v1"),
            "on_axis_label": validity.get("on_axis_label"),
            "observation_labels": list(data.get("observation_labels") or ()),
            "per_input": validity.get("calibration_per_input"),
            "calibration_quality": validity.get("calibration_quality"),
            "angular_window_deg": validity.get("angular_window_deg"),
            "distance_m": {c.get("label"): c.get("distance_m")
                           for c in (validity.get("curves") or ()) if isinstance(c, Mapping)},
            "comparison_point": _comparison_point(data),
            "frequencies_hz": [float(f) for f in (data.get("frequencies_hz") or ())],
        })

    reasons: list[str] = []
    bands = {tuple(round(float(v), 3) for v in (e["band_hz"] or ())) for e in entries}
    if len(bands) > 1:
        reasons.append("the reports declare different valid bands: "
                       + ", ".join(sorted(str(e["band_hz"]) for e in entries)))
    domains = {str(e["domain"]) for e in entries}
    if len(domains) > 1:
        reasons.append(f"different study domains: {sorted(domains)}")
    qualities = {str(e["calibration_quality"]) for e in entries}
    if len(qualities) > 1:
        reasons.append(
            "different calibration quality classes "
            f"{sorted(qualities)}; a DRIVER_INFORMED and an APPROXIMATION result are not the same "
            "claim and must not be overlaid as if they were")
    inputs = {json.dumps(e["per_input"], sort_keys=True) for e in entries}
    if len(inputs) > 1:
        reasons.append("different per-input calibration bases")
    grids = {tuple(round(float(v), 3) for v in e["frequencies_hz"]) for e in entries}
    if len(grids) > 1:
        reasons.append("the reports were solved on different frequency grids; no interpolation is "
                       "performed to reconcile them")
    schemas = {str(e.get("metrics_schema")) for e in entries}
    if len(schemas) > 1:
        reasons.append(
            "the reports use different metric schemas "
            f"{sorted(schemas)}; a v1 report's ripple is not the same quantity as a v2 report's "
            "raw ripple and they must not be ranked together")
    labels = {tuple(sorted(e["observation_labels"])) for e in entries}
    if len(labels) > 1:
        reasons.append("the reports observe different label sets: "
                       + " | ".join(sorted(",".join(x) for x in labels)))

    common: list[float] = []
    grids_list = [e["frequencies_hz"] for e in entries]
    if grids_list and all(grids_list):
        common = [f for f in grids_list[0]
                  if all(any(abs(f - g) <= 1e-6 for g in other) for other in grids_list[1:])]

    return {
        "files": [e["file"] for e in entries],
        "studies": entries,
        "compatible": not reasons,
        "reasons": reasons,
        "common_frequencies_hz": common,
        "notes": [
            "compatibility is a shared band, domain, per-input basis, calibration quality class and "
            "frequency grid — not a shared name",
            "curves are served by hw_study_detail for one report at a time",
            "an incompatible pair is shown with its refusal; it is never ranked together",
        ],
    }
