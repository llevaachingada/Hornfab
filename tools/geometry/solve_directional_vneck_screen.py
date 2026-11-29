"""Run one fixed RX-style quarter-mesh screening case on the admitted GPU lane.

``--check`` reads saved artifacts and validates admission without taking a lock.
Run from the checkout as ``python -m tools.geometry.solve_directional_vneck_screen``.

The admission is relative to ONE control case (``control_dir``/``control_sha``): its archived ``case.json`` supplies
the r0, the source cap and the achieved resolution a variant must match, and its mesh is the source-tessellation
reference. Defaults are the lane control E6_replay, so the relief/photo wrappers and every E6 job are unchanged.
A parent whose r0 is not the brief's driver exit radius is refused here with a message naming the parent: it needs its
own brief (owner decision), not a loosened guard.

Note: ``source_tessellation`` keeps the historical key names ``connectivity_matches_E6`` /
``area_delta_from_E6_mm2``; both are measured against the CONTROL mesh, which is E6 unless overridden.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import shutil

import numpy as np
from scipy.spatial import cKDTree

from hornlab_search.cli import _backend
from hornlab_search.config import load_config, solve_spec
from hornlab_search.mesh.build import read_msh_summary
from hornlab_search.mesh.throat_check import throat_shape
from hornlab_search.objective.replay import _dispatch, load_brief_context
from hornlab_search.objective.scalar_v11 import CD_STATUS_CODES, V11_CD_TERM_KEYS
from hornlab_search.search import rundir
from hornlab_search.search.evaluate import collect_lib_shas, metrics_from_response, metrics_to_json
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock
from hornlab_search.solve import worker
from hornlab_search.solve.cache import save_response
from hornlab_search.solve.traces import package_traces
from tools.geometry.sculpted_roll_probe import source
from tools.geometry.solve_sculpted_v11 import CONFIG, digest, physical_mesh

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml"
BRIEF_SHA = "dbd37f9c1c18c1ddbe92895102212092d74a0d28f0cff215f527ec74c9d71bde"
SOLVE_HASH = "ca3243f60c10"
CONTROL = "E6_replay"
CONTROL_DIR = RUNS / "directional_sculpt_v3_2026-11-28_r2" / CONTROL
CONTROL_SHA = "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a"
VARIANTS = RUNS / "directional_sculpt_vneck_2026-11-28"
OUTPUT = RUNS / "directional_sculpt_vneck_screen_2026-11-28"
DOF_CAP = 5000
MESH_HASHES = {
    CONTROL: CONTROL_SHA,
    "V21": "2e35273405eb1103452ce5b33dff75eb949ebdfba492b79143c7d9db6fd0eba2",
    "V14": "6e132a4d95f65a84d84296c4c9c21210ef7b6c8f42f7d2ecb95b43f5a5cc6898",
    "V26": "69184645ce509850b306fa23b83b82dec5586108fbb7a052dbf886738f92b95b",
}


def _source_connectivity(faces):
    return sorted(map(tuple, np.sort(faces, axis=1)))


def admission(case, cfg, *, variant_root=VARIANTS, mesh_hashes=MESH_HASHES, control=CONTROL,
              control_dir=CONTROL_DIR, control_sha=CONTROL_SHA):
    control_dir = Path(control_dir)
    parent = json.loads((control_dir / "case.json").read_text(encoding="utf-8"))
    directory = control_dir if case == control else variant_root / case
    manifest = directory / "case.json"
    row = json.loads(manifest.read_text(encoding="utf-8"))
    ctrl_r0 = float(parent["resolved_spec"]["r0"])
    ctrl_angle = float(parent["source_auto_angle_deg"])
    driver_r = float(cfg.brief["driver"]["exit_radius_mm"])
    if abs(ctrl_r0 - driver_r) > 1e-9:
        raise ValueError(f"{case}: parent {control} has r0 {ctrl_r0:g} mm but the brief's driver exit radius is "
                         f"{driver_r:g} mm; this parent needs a matching driver brief (owner decision)")
    if (row["id"] != case or row["status"] != "meshed" or row["mesh_sha256"] != mesh_hashes[case]
            or (row["mesh_f_max_hz"], row["mesh_epw"], row["throat_res_scale"]) != (8000.0, 6.0, 0.5)
            or row["achieved_res_mm"] != parent["achieved_res_mm"]):
        raise ValueError(f"{case}: expected the pinned {control} 8 kHz EPW6 scale 0.5 mesh")
    if (row["resolved_spec"]["r0"] != parent["resolved_spec"]["r0"]
            or row["source_auto_angle_deg"] != ctrl_angle
            or row["source_cap"] != parent["source_cap"] or row["source_cap"]["cap"] != "auto"
            or row["source_cap"]["auto_angle_deg"] != ctrl_angle):
        raise ValueError(f"{case}: source cap or r0 does not match the {control} reference")
    if case != control and (not row["source_grid_equal"] or row["control"] != control
                            or row["parent_rows_sha256"] != parent["rows_sha256"]):
        raise ValueError(f"{case}: missing matched source geometry and {control} design lineage")

    path = directory / "mesh/mesh.msh"
    mesh = physical_mesh(path, row, cfg)
    info = read_msh_summary(path)
    if set(info["tags"]) != {1, 2} or info["n_nodes_used"] > DOF_CAP:
        raise ValueError(f"{case}: unexpected mesh tags or more than {DOF_CAP} screen P1 nodes")
    mesh.res_mm = row["achieved_res_mm"]
    control_mesh = control_dir / "mesh/mesh.msh"
    if digest(control_mesh) != control_sha:
        raise ValueError(f"reference mesh differs from the pinned {control} source mesh")
    ref_nodes, ref_faces = source(control_mesh)
    nodes, faces = source(path)
    distances, index = cKDTree(ref_nodes).query(nodes)
    reverse_distances, _ = cKDTree(nodes).query(ref_nodes)
    same = (len(nodes) == len(ref_nodes) and len(set(index)) == len(nodes)
            and _source_connectivity(index[faces]) == _source_connectivity(ref_faces))
    cap = throat_shape(path)
    cap.update(n_triangles=info["tags"][2], connectivity_matches_E6=same,
               symmetric_node_sampling_gap_mm=1000.0 * max(distances.max(), reverse_distances.max()),
               area_delta_from_E6_mm2=cap["area_mm2"] - throat_shape(control_mesh)["area_mm2"])
    return mesh, {"input_manifest": str(manifest), "input_manifest_sha256": digest(manifest),
                  "input_mesh_sha256": mesh_hashes[case], "mesh_f_max_hz": row["mesh_f_max_hz"],
                  "mesh_epw": row["mesh_epw"], "throat_res_scale": row["throat_res_scale"],
                  "mesh_summary": info, "source_cap": row["source_cap"], "source_tessellation": cap}


def main(*, variant_root=VARIANTS, output=OUTPUT, mesh_hashes=MESH_HASHES, freqs_hz=None, score=True,
         control=None, control_dir=None, control_sha=None):
    """``freqs_hz`` replaces ONLY the screen frequency list (new solve hash, recorded); ``score=False`` writes the
    response and traces as a report-only sweep without a v11 J (v11 is defined on the brief band only).
    ``control``/``control_dir``/``control_sha`` select a non-E6 parent's admission; omitted = the lane control."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=tuple(mesh_hashes))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    control = control or CONTROL
    if control_dir is None:
        if control != CONTROL:
            raise SystemExit(f"control {control!r} needs an explicit control_dir (its archived case directory)")
        control_dir = CONTROL_DIR
    control_dir = Path(control_dir)
    control_sha = control_sha or mesh_hashes.get(control) or MESH_HASHES[control]
    ctl = ({} if (control, control_dir, control_sha) == (CONTROL, CONTROL_DIR, MESH_HASHES[CONTROL])
           else {"control": control, "control_dir": control_dir, "control_sha": control_sha})
    cfg = load_config(CONFIG, brief=BRIEF)
    spec = solve_spec("screen", cfg)
    if cfg.objective_version != 11 or digest(BRIEF) != BRIEF_SHA or spec.hash() != SOLVE_HASH:
        raise ValueError("resolved Home-700 v11 brief or screen solve identity changed")
    if freqs_hz is not None:
        from dataclasses import replace
        spec = replace(spec, freqs_hz=tuple(round(float(f), 2) for f in freqs_hz))
    mesh, record = admission(args.case, cfg, variant_root=variant_root, mesh_hashes=mesh_hashes, **ctl)
    print(f"{args.case}: P1 {record['mesh_summary']['n_nodes_used']}, source {record['source_tessellation']}, "
          f"solve {spec.hash()}, {len(spec.freqs_hz)} frequencies", flush=True)
    if args.check:
        return 0

    try:
        with gpu_lock(f"{output.name} {args.case}", runs_root=RUNS, policy="refuse"):
            dest = output / args.case
            dest.mkdir(parents=True, exist_ok=False)
            shutil.copyfile(mesh.path, dest / "mesh.msh")
            mesh.path = str(dest / "mesh.msh")
            if digest(Path(mesh.path)) != record["input_mesh_sha256"]:
                raise ValueError("copied mesh hash differs from the admitted mesh")
            record.update(case=args.case, status="running", objective_version=11, brief=str(BRIEF),
                          brief_sha256=BRIEF_SHA, solve_hash=spec.hash(), solve_spec=asdict(spec),
                          lib_shas=collect_lib_shas(), tier="screening_only", started_utc=rundir.utc_now())
            rundir.write_json_atomic(dest / "result.json", record)
            try:
                worker.install_handlers()
                try:
                    outcome, raw_traces = _backend(cfg).solve_traced(mesh, spec)
                finally:
                    worker.shutdown(verify=True)
                if not outcome.ok or outcome.response is None:
                    raise RuntimeError(outcome.message)
                response = outcome.response
                mesh.n_dof = response.n_dof
                save_response(dest / "response.npz", response)
                if (response.backend != "beat_cuda" or response.n_dof != record["mesh_summary"]["n_nodes_used"]
                        or not np.array_equal(response.freqs_hz, spec.freqs_hz)
                        or response.meta["balloon_grid"] != [16, 32]
                        or response.meta["symmetry_plane"] != "yz+xz"
                        or any(getattr(response, field) is None for field in ("p_h", "p_v", "p_balloon", "z_throat"))):
                    raise ValueError("backend, mesh, symmetry or full complex observation does not match admission")
                if raw_traces is None:
                    raise ValueError("the traced solve returned no raw boundary traces")
                traces = package_traces(mesh, spec, raw_traces)
                if not np.isfinite(traces["pressure"]).all() or not np.isfinite(traces["neumann"]).all():
                    raise ValueError("nonfinite boundary traces")
                np.savez_compressed(dest / "traces.npz", **traces)
                if not score:
                    record.update(status="ok", tier="hf_sweep_report_only", base_screen_solve_hash=SOLVE_HASH,
                                  solve_s=outcome.seconds, response_sha256=digest(dest / "response.npz"),
                                  traces_sha256=digest(dest / "traces.npz"), finished_utc=rundir.utc_now())
                    rundir.write_json_atomic(dest / "result.json", record)
                    print(f"{args.case}: report-only sweep; wrote {dest}", flush=True)
                    return 0
                brief = load_brief_context(BRIEF)
                metrics = metrics_from_response(response, brief.target, mesh=mesh)
                score, terms = _dispatch(11, metrics, response, brief.target, brief.weights, brief.objective_params)
                if (metrics.di_source != "balloon" or terms.get("cd_status_code") != CD_STATUS_CODES["balloon"]
                        or not math.isfinite(score) or not all(math.isfinite(terms[k]) for k in V11_CD_TERM_KEYS)):
                    raise ValueError("v11 score requires finite terms and the full-balloon route")
                rundir.write_json_atomic(dest / "metrics.json", metrics_to_json(metrics))
                record.update(status="ok", J_v11=score, terms=terms, solve_s=outcome.seconds,
                              response_sha256=digest(dest / "response.npz"),
                              traces_sha256=digest(dest / "traces.npz"), finished_utc=rundir.utc_now())
                rundir.write_json_atomic(dest / "result.json", record)
                print(f"{args.case}: J={score:.12f}; wrote {dest}", flush=True)
            except Exception as exc:
                record.update(status="failed", error=f"{type(exc).__name__}: {exc}", finished_utc=rundir.utc_now())
                rundir.write_json_atomic(dest / "result.json", record)
                raise
    except GpuBusyError as exc:
        print(f"GPU busy: {exc}", flush=True)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
