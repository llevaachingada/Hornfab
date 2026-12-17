"""S1 acceptance: half-model installed solve vs the stored full solve, one fresh process per case.

For each case the script does, in order and in ONE Python process:

1. resolve the stored case (``case.json`` -> Design + Config; no favourites-only shortcut);
2. CPU identity: rebuild the FULL model through :func:`build_installed(half=False)` and require
   the stored ``mesh.msh`` sha256 exactly (this is the full-model byte-identity gate);
3. CPU audit: build the HALF model, print node/triangle counts, min triangle quality, area error,
   free-edge/non-manifold checks, and the dof ratio;
4. one GPU solve of the half model **at the stored full solve's own frequencies** with the stored
   solve's observation (10 m, 73 angles, 2048-point balloon, tags 2/3/4, fused CUDA);
5. compare **sample to sample** against the stored full-solve fields, per driver and plane:
   on-axis <= 0.3 dB, RMS within +-60 deg <= 0.5 dB, -6 dB beamwidth <= 1.5 deg;
6. score BOTH fields with the current speaker score and report the half-model error as
   ``dL_spk``, ``d_fc`` and ``d_slope`` — that is the number the campaign's tie margin uses.

Why the frequencies are not resampled
-------------------------------------
The earlier version solved the half model on the 28-point installed grid and interpolated the
stored 51-point complex pressure onto it. Phase moves up to about 180 degrees between adjacent
stored samples, so complex interpolation between them is meaningless: at the shared 400 Hz and
1600 Hz samples half and full agreed within 0.01 dB, while the interpolated points disagreed by
2+ dB. The comparison is therefore sample-to-sample at identical frequencies, and
:func:`compare_half_to_stored` REFUSES two grids that are not identical. The regression test
``tests/test_rev6_speaker_parity_compare.py`` pins that refusal and the fast-phase fact.

The script refuses to solve unless ``HORNLAB_GPU_LOCK=refuse`` is set.  It launches no more than
one GPU solve, then shuts its own Julia host down and exits; run it once per case:

    $env:HORNLAB_GPU_LOCK="refuse"
    .venv\\Scripts\\python.exe tools/system/speaker_solve_parity.py plan
    .venv\\Scripts\\python.exe tools/system/speaker_solve_parity.py run --case FAV-001__12in
    .venv\\Scripts\\python.exe tools/system/speaker_solve_parity.py run --case LEAD-500__12in

Expected GPU time: the stored full solves took 435 s (FAV-001) and 391 s (LEAD-500) for 51
frequencies at ~16k dofs.  The half model is ~8.2k/8.0k dofs at the SAME 51 frequencies; the
measured ``seconds``/``dof_ratio``/``time_ratio`` are reported by the run, not assumed here.

The summary JSON defaults to ``docs/evidence/campaign_rev6_2026-12-12/speaker/parity/<case>.json``;
meshes and fields go to a temp work directory (printed) so no large binaries enter the evidence
tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hornlab_search.metrics.polar import beamwidth_deg
from hornlab_search.system import speaker_solve as ss

PARITY_SCHEMA = "hornlab.speaker_solve.parity.v2"
SUMMARY_DIR = ROOT / "docs" / "evidence" / "campaign_rev6_2026-12-12" / "speaker" / "parity"

#: The pinned S1 acceptance thresholds (plan section 6.S row S1).  Not derived from the data.
ON_AXIS_MAX_DB = 0.3
RMS60_MAX_DB = 0.5
BEAMWIDTH_MAX_DEG = 1.5
#: The pinned acceptance band.  The stored grid brackets it at 317.480/3805.463 Hz.
BAND_HZ = (300.0, 4000.0)

CASES: dict[str, dict] = {
    "FAV-001__12in": {
        "case_json": ROOT / "system_runs" / "two_way_library" / "cases" / "FAV-001__12in" / "case.json",
        "box": "12in",
        "policy": "horn EPW 6.0 / cabinet EPW 6.0 (stored library full model)",
    },
    "LEAD-500__12in": {
        "case_json": ROOT / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases" / "LEAD-500__12in" / "case.json",
        "box": "12in",
        "policy": "horn EPW 8.0 / cabinet EPW 6.0 (stored mixed-EPW campaign full model)",
    },
}


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _db(pressure: np.ndarray) -> np.ndarray:
    return 20.0 * np.log10(np.maximum(np.abs(pressure), 1e-12))


def _width(angles: np.ndarray, level_db: np.ndarray) -> float:
    width, _ = beamwidth_deg(angles, level_db)
    return float(width)


def _require_same_grid(half_freqs: np.ndarray, stored_freqs: np.ndarray) -> None:
    """Sample-to-sample equality is the only allowed comparison (fast-phase rule)."""
    h = np.asarray(half_freqs, float)
    s = np.asarray(stored_freqs, float)
    if h.shape != s.shape or not np.allclose(h, s, rtol=0.0, atol=1e-6):
        raise ValueError(
            "half and stored frequency grids differ; refusing to interpolate complex pressure "
            f"(half n={h.size}, stored n={s.size}). Solve the half model at the stored "
            "frequencies instead.")


def compare_half_to_stored(half_fields: dict, stored: dict) -> dict:
    """Per driver/plane accuracy metrics at identical frequencies; every worst value is kept."""
    s_freqs = np.asarray(stored["freqs_hz"], float)
    h_freqs = np.asarray(half_fields["freqs_hz"], float)
    _require_same_grid(h_freqs, s_freqs)
    angles = np.asarray(stored["angles_deg"], float)
    s_tags = tuple(int(t) for t in stored["channel_tags"])
    h_tags = tuple(int(t) for t in half_fields["channel_tags"])
    if s_tags != h_tags:
        raise ValueError(f"channel tags differ: stored {s_tags}, half {h_tags}")
    if len(angles) != 73 or not np.any(np.abs(angles) < 1e-12):
        raise ValueError(f"stored angle grid is not the 73-point -90..+90 grid with 0: {angles.shape}")
    stored_p = np.asarray(stored["pressure"], complex)
    half_p = np.asarray(half_fields["pressure"], complex)
    if stored_p.shape != half_p.shape:
        raise ValueError(f"pressure shapes differ: half {half_p.shape}, stored {stored_p.shape}")
    if stored_p.shape[0] != len(s_freqs) or stored_p.shape[-1] != len(angles):
        raise ValueError(f"stored pressure shape {stored_p.shape} disagrees with axes")

    h_db, s_db = _db(half_p), _db(stored_p)
    i0 = int(np.argmin(np.abs(angles)))
    mask = np.abs(angles) <= 60.0
    band = (s_freqs >= BAND_HZ[0] - 1e-9) & (s_freqs <= BAND_HZ[1] + 1e-9)
    if not band.any():
        raise ValueError("no stored frequency lies inside the acceptance band")
    planes = ("h", "v")
    channels: dict[str, dict] = {}
    all_pass = True
    for c, tag in enumerate(h_tags):
        channels[str(tag)] = {}
        for p, plane in enumerate(planes):
            delta = h_db[:, c, p, :] - s_db[:, c, p, :]
            on_axis = np.abs(delta[:, i0])
            rms60 = np.sqrt(np.mean(delta[:, mask] ** 2, axis=1))
            bw_h = np.array([_width(angles, h_db[k, c, p]) for k in range(len(s_freqs))])
            bw_s = np.array([_width(angles, s_db[k, c, p]) for k in range(len(s_freqs))])
            bw_delta = np.abs(bw_h - bw_s)
            band_idx = np.where(band)[0]
            i_on = int(band_idx[np.argmax(on_axis[band])])
            i_rms = int(band_idx[np.argmax(rms60[band])])
            i_bw = int(band_idx[np.argmax(bw_delta[band])])
            entry = {
                "on_axis_max_abs_db": float(on_axis[i_on]),
                "on_axis_worst_hz": float(s_freqs[i_on]),
                "rms60_max_db": float(rms60[i_rms]),
                "rms60_worst_hz": float(s_freqs[i_rms]),
                "rms60_aggregate_db": float(np.sqrt(np.mean(delta[band][:, mask] ** 2))),
                "beamwidth_max_deg": float(bw_delta[i_bw]),
                "beamwidth_worst_hz": float(s_freqs[i_bw]),
                "beamwidth_half_worst_hz_deg": float(bw_h[i_bw]),
                "beamwidth_stored_worst_hz_deg": float(bw_s[i_bw]),
                "all_samples": {
                    "on_axis_max_abs_db": float(on_axis.max()),
                    "rms60_max_db": float(rms60.max()),
                    "beamwidth_max_deg": float(bw_delta.max()),
                    "n_samples": int(len(s_freqs)),
                },
                "band_hz": [float(s_freqs[band].min()), float(s_freqs[band].max())],
                "frequencies": {
                    "on_axis_abs_db": {str(float(f)): float(v) for f, v in zip(s_freqs, on_axis)},
                    "rms60_db": {str(float(f)): float(v) for f, v in zip(s_freqs, rms60)},
                    "beamwidth_deg": {str(float(f)): float(v) for f, v in zip(s_freqs, bw_delta)},
                },
                "pass": {
                    "on_axis": bool(float(on_axis[i_on]) <= ON_AXIS_MAX_DB),
                    "rms60": bool(float(rms60[i_rms]) <= RMS60_MAX_DB),
                    "beamwidth": bool(float(bw_delta[i_bw]) <= BEAMWIDTH_MAX_DEG),
                },
            }
            all_pass = all_pass and all(entry["pass"].values())
            channels[str(tag)][plane] = entry
    return {
        "thresholds": {"on_axis_abs_db": ON_AXIS_MAX_DB, "rms60_db": RMS60_MAX_DB,
                       "beamwidth_deg": BEAMWIDTH_MAX_DEG},
        "reference_grid_points": int(len(s_freqs)),
        "half_grid_points": int(len(h_freqs)),
        "interpolated_reference": False,
        "sample_to_sample": True,
        "channels": channels,
        "all_pass": bool(all_pass),
    }


def _case_record(entry: dict) -> dict:
    path = Path(entry["case_json"])
    if not path.is_file():
        raise FileNotFoundError(f"stored case record missing: {path}")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("status") != "solved":
        raise ValueError(f"{path} is not a solved case record")
    if not (path.parent / "fields.npz").is_file():
        raise FileNotFoundError(f"stored full-solve fields missing next to {path}")
    return record


def score_pair(stored_case_dir: Path, half_case_dir: Path, horn_design_dir: Path) -> dict:
    """Score the stored full field and the half field with the CURRENT score; report both.

    ``dL_spk = L_half - L_full`` is the measured half-model error (lower is optimistic).  No
    solver is called: both sides are scored from stored complex fields.
    """
    from hornlab_search.system import speaker_score

    full = speaker_score.score_case(stored_case_dir)
    half = speaker_score.score_case(half_case_dir, horn_response=horn_design_dir)
    return {
        "score_id": speaker_score.SPEAKER_SCORE_ID,
        "l_spk_full": float(full.l_spk),
        "l_spk_half": float(half.l_spk),
        "dL_spk_half_minus_full": float(half.l_spk) - float(full.l_spk),
        "abs_dL_spk": abs(float(half.l_spk) - float(full.l_spk)),
        "full_choice": {"xo_hz": float(full.choice.xo_hz),
                        "crossover_type": str(full.choice.crossover_type),
                        "delay_ms": float(full.choice.relative_delay_ms)},
        "half_choice": {"xo_hz": float(half.choice.xo_hz),
                        "crossover_type": str(half.choice.crossover_type),
                        "delay_ms": float(half.choice.relative_delay_ms)},
        "d_fc_hz": float(half.choice.xo_hz) - float(full.choice.xo_hz),
        "same_slope": bool(str(half.choice.crossover_type) == str(full.choice.crossover_type)),
        "l_spk_installed_only_full": float(full.terms.get("l_spk_installed_only", float("nan"))),
        "l_spk_installed_only_half": float(half.terms.get("l_spk_installed_only", float("nan"))),
    }


def run_case(name: str, *, work_dir: Path, do_full_rebuild: bool = True,
             summary_path: Path | None = None, do_score: bool = True) -> dict:
    entry = CASES[name]
    case_json = Path(entry["case_json"])
    box = str(entry["box"])
    record = _case_record(entry)
    resolved = ss.resolve_case(case_json, box)
    if resolved.design_hash != str(record["design_hash"]):
        raise ValueError(f"resolved design hash {resolved.design_hash} != case {record['design_hash']}")
    if not os.environ.get("HORNLAB_GPU_LOCK") == "refuse":
        raise SystemExit("refusing to start a GPU solve without HORNLAB_GPU_LOCK=refuse")
    work_dir.mkdir(parents=True, exist_ok=True)
    stored_mesh = case_json.parent / "mesh.msh"
    stored = dict(np.load(case_json.parent / "fields.npz"))
    freqs = np.asarray(stored["freqs_hz"], float)
    summary: dict = {
        "schema": PARITY_SCHEMA,
        "case": name,
        "started_utc": _utc_now(),
        "policy": entry["policy"],
        "identity": {
            "design_hash": resolved.design_hash,
            "run_name": resolved.run_name,
            "box": box,
            "horn_epw": float(resolved.cfg.mesh.epw),
            "stored_mesh_sha256": _sha(stored_mesh),
            "stored_mesh_points": int(record["mesh"]["points"]),
            "stored_mesh_triangles": int(record["mesh"]["triangles"]),
            "stored_solve_seconds": record.get("seconds"),
            "stored_solve_dofs": record.get("dofs"),
            "stored_solve_frequencies": record.get("frequencies"),
        },
    }
    print(f"[{name}] resolved {resolved.run_name}/{resolved.design_hash}, horn EPW "
          f"{float(resolved.cfg.mesh.epw):g}", flush=True)

    if do_full_rebuild:
        full = ss.build_installed(resolved.design, resolved.cfg, box, work_dir / "full", half=False,
                                  reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                                  cabinet_path=resolved.cabinet_mesh, label=resolved.label)
        full_sha = str(full.info["sha256"])
        summary["identity"].update({"rebuilt_full_sha256": full_sha,
                                    "full_sha_match": bool(full_sha == summary["identity"]["stored_mesh_sha256"]),
                                    "rebuilt_full_points": int(full.info["points"]),
                                    "rebuilt_full_triangles": int(full.info["triangles"])})
        print(f"[{name}] full rebuild sha {full_sha[:16]} vs stored "
              f"{summary['identity']['stored_mesh_sha256'][:16]} -> "
              f"{'MATCH' if summary['identity']['full_sha_match'] else 'MISMATCH'}", flush=True)
        if not summary["identity"]["full_sha_match"]:
            raise SystemExit(f"[{name}] full-model mesh identity failed; refusing to use the half model")
    else:
        summary["identity"]["full_sha_match"] = None

    half = ss.build_installed(resolved.design, resolved.cfg, box, work_dir / "half", half=True,
                              reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                              cabinet_path=resolved.cabinet_mesh, label=resolved.label)
    cabinet_audit = dict(half.info.get("cabinet_audit", {}))
    horn_audit = dict(half.info.get("horn_audit", {}))
    summary["half"] = {
        "points": int(half.info["points"]),
        "triangles": int(half.info["triangles"]),
        "quadrants": half.quadrants,
        "symmetry_plane": half.symmetry_plane,
        "mesh_sha256": str(half.info["sha256"]),
        "cabinet_audit": cabinet_audit,
        "horn_audit": horn_audit,
        "dof_ratio_full_over_half": float(record["dofs"]) / float(half.info["points"]),
        "triangle_ratio_full_over_half": float(record["mesh"]["triangles"]) / float(half.info["triangles"]),
        "frequency_ratio_full_over_half": float(len(freqs)) / float(len(freqs)),
    }
    print(f"[{name}] half {half.info['points']} nodes / {half.info['triangles']} tris, "
          f"quadrants {half.quadrants} symmetry {half.symmetry_plane}; "
          f"cabinet min quality {cabinet_audit.get('min_quality'):.4f}, "
          f"area error {cabinet_audit.get('area_error_pct'):.6f} %, "
          f"free edges {cabinet_audit.get('free_edges')} all on x=0 "
          f"({cabinet_audit.get('free_edge_max_abs_x')}), "
          f"non-manifold {cabinet_audit.get('non_manifold_edges')}", flush=True)

    started = time.perf_counter()
    try:
        response, seconds = ss.solve_installed(half.mesh_path, half.info, freqs, half.frame_origin_m,
                                               ss.DISTANCE_M, angle_count=73, balloon=2048)
    finally:
        # One measurement per fresh process: leave no Julia host holding VRAM behind it.
        from hornlab_search.solve import worker
        try:
            worker.shutdown()
        except Exception as exc:  # noqa: BLE001 - never mask the measurement result
            print(f"[{name}] worker shutdown warning: {exc}", flush=True)
    wall = time.perf_counter() - started
    half_fields_path = work_dir / "fields_half.npz"
    np.savez_compressed(
        half_fields_path,
        freqs_hz=response.freqs_hz,
        angles_deg=response.h_angles_deg,
        channel_tags=np.array(response.channel_tags),
        pressure=np.asarray(response.channel_pressure),
        balloon_dirs=np.asarray(response.balloon_dirs),
        balloon_pressure=np.asarray(response.channel_sphere_pressure),
        impedance=np.asarray(response.impedance_matrix),
    )
    summary["solve"] = {
        "seconds": round(float(seconds), 3),
        "process_wall_seconds": round(float(wall), 3),
        "n_dof": int(response.n_dof),
        "n_frequencies": int(len(response.freqs_hz)),
        "seconds_per_candidate_at_this_grid": round(float(seconds), 3),
        "dof_ratio_full_over_half": float(record["dofs"]) / float(response.n_dof),
        "time_ratio_full_over_half": (None if record.get("seconds") in (None, 0)
                                      else float(record["seconds"]) / float(seconds)),
        "time_ratio_per_frequency": (None if record.get("seconds") in (None, 0)
                                     else (float(record["seconds"]) / float(record["frequencies"]))
                                     / (float(seconds) / float(len(response.freqs_hz)))),
        "fields_npz": str(half_fields_path),
        "balloon_saved": bool(response.channel_sphere_pressure is not None
                              and response.balloon_dirs is not None),
        "tag_areas_m2": {str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
        "solver_meta": {k: response.meta.get(k) for k in
                        ("cuda_fused", "source_motion", "spl_reference", "angle_convention", "balloon_layout")},
    }
    print(f"[{name}] half solve {seconds:.1f} s ({len(response.freqs_hz)} freqs, "
          f"{response.n_dof} dofs); dof ratio {summary['solve']['dof_ratio_full_over_half']:.2f}x, "
          f"time ratio {summary['solve']['time_ratio_full_over_half']}", flush=True)

    half_fields = dict(np.load(half_fields_path))
    comparison = compare_half_to_stored(half_fields, stored)
    summary["comparison"] = comparison

    if do_score:
        half_case = work_dir / "case_half"
        half_case.mkdir(parents=True, exist_ok=True)
        half_record = dict(record)
        half_record.update({"variant": "half_parity", "status": "solved",
                            "dofs": int(response.n_dof),
                            "frequencies": int(len(response.freqs_hz)),
                            "half": True, "quadrants": half.quadrants,
                            "symmetry_plane": half.symmetry_plane})
        (half_case / "case.json").write_text(json.dumps(half_record, indent=1, default=str),
                                            encoding="utf-8")
        shutil.copyfile(half_fields_path, half_case / "fields.npz")
        try:
            summary["score"] = score_pair(case_json.parent, half_case, resolved.design_dir)
        except Exception as exc:  # noqa: BLE001 - scoring is the point; report, do not hide
            summary["score"] = {"error": f"{type(exc).__name__}: {exc}"}
        print(f"[{name}] score full {summary['score'].get('l_spk_full')} vs half "
              f"{summary['score'].get('l_spk_half')} -> dL_spk "
              f"{summary['score'].get('dL_spk_half_minus_full')}", flush=True)

    summary["finished_utc"] = _utc_now()
    out = Path(summary_path) if summary_path is not None else SUMMARY_DIR / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    summary["summary_path"] = str(out)
    print(f"[{name}] comparison all_pass={comparison['all_pass']}; summary {out}", flush=True)
    for tag, planes in comparison["channels"].items():
        for plane, e in planes.items():
            print(f"  tag {tag} {plane}: on-axis {e['on_axis_max_abs_db']:.3f} dB "
                  f"(@{e['on_axis_worst_hz']:.1f} Hz), RMS60 {e['rms60_max_db']:.3f} dB "
                  f"(@{e['rms60_worst_hz']:.1f} Hz), beamwidth {e['beamwidth_max_deg']:.3f} deg "
                  f"(@{e['beamwidth_worst_hz']:.1f} Hz) -> {e['pass']}", flush=True)
    return summary


def _cmd_plan(args: argparse.Namespace) -> int:
    for name, entry in CASES.items():
        case_json = Path(entry["case_json"])
        record = _case_record(entry) if case_json.is_file() else None
        row = {"case": name, "box": entry["box"], "policy": entry["policy"],
               "case_json": str(case_json), "case_present": case_json.is_file()}
        if record is not None:
            resolved = ss.resolve_case(case_json, entry["box"])
            stored = dict(np.load(case_json.parent / "fields.npz"))
            row.update({"design_hash": resolved.design_hash, "run_name": resolved.run_name,
                        "horn_epw": float(resolved.cfg.mesh.epw),
                        "stored_points": record["mesh"]["points"],
                        "stored_seconds": record.get("seconds"),
                        "solve_frequencies": [float(f) for f in stored["freqs_hz"]]})
        print(json.dumps(row, indent=1, sort_keys=True))
    print("installed_frequencies_for_search:", len(ss.installed_frequencies()),
          [float(f) for f in ss.installed_frequencies()])
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    if not os.environ.get("HORNLAB_GPU_LOCK") == "refuse":
        print("refusing to start a GPU solve without HORNLAB_GPU_LOCK=refuse", file=sys.stderr)
        return 2
    work = Path(args.work_dir) if args.work_dir else Path(tempfile.mkdtemp(prefix="speaker_solve_parity_"))
    print(f"[work] {work}", flush=True)
    run_case(args.case, work_dir=work, do_full_rebuild=not args.skip_full_rebuild,
             summary_path=Path(args.summary) if args.summary else None,
             do_score=not args.skip_score)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="action", required=True)
    p_plan = sub.add_parser("plan", help="CPU only: show the two cases and the stored frequency grid")
    p_plan.set_defaults(func=_cmd_plan)
    p_run = sub.add_parser("run", help="one case: CPU identity + audit, ONE GPU half solve, parity + score")
    p_run.add_argument("--case", required=True, choices=sorted(CASES))
    p_run.add_argument("--work-dir", help="where meshes/fields are written (default: a fresh temp dir)")
    p_run.add_argument("--summary", help="summary JSON path (default: the evidence parity directory)")
    p_run.add_argument("--skip-full-rebuild", action="store_true",
                       help="skip the full-model sha gate (only for a rerun after it passed)")
    p_run.add_argument("--skip-score", action="store_true",
                       help="skip the full-vs-half L_spk comparison (CPU only, but slow)")
    p_run.set_defaults(func=_cmd_run)
    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
