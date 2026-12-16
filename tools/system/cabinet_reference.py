"""Matching-source independent cabinet reference for the 10in_28L component experiment.

CPU preflight is the default; ``--solve`` runs one bounded GPU solve through the existing
``solve.beat`` / ``solve.worker`` backend and GPU lock.  The mesh is the exact cabinet-only
exterior used by the installed reference case (``cabinet_mesh_sha256``), driven on source tags
3 (cone) and 4 (port) with the same prescribed unit axial acceleration, observation frame origin
and 51-frequency / 73-angle / 2048-balloon / 10 m grid as the installed case.  Tag 2 in the
cabinet-only mesh is the outer wall, never a throat source (the wrapper never requests it).

No new solver, mesher or scheduler; no campaign or production scoring change.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DEFAULT_CASE = (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
                / "40a696512195__10in_28L__spacing220_p80" / "case")
DEFAULT_OUT = REPO / "system_runs" / "cabinet_reference_10in_28L"
BOX = "10in_28L"
CONE_TAG = 3
PORT_TAG = 4
SOURCE_TAGS = (CONE_TAG, PORT_TAG)
SOURCE_MOTION = "axial"


def _sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _atomic_json(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def _tag_areas(points: np.ndarray, triangles: np.ndarray, tags: np.ndarray) -> dict[str, float]:
    tri = points[triangles]
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    out: dict[str, float] = {}
    for tag in sorted(set(int(t) for t in tags)):
        out[str(tag)] = float(area[tags == tag].sum())
    return out


def preflight(case_dir: Path, out_dir: Path) -> dict:
    from hornlab_search.system import speaker_solve as ss

    case = _json(case_dir / "case.json")
    if str(case.get("box")) != BOX:
        raise SystemExit(f"unexpected box {case.get('box')!r}; expected {BOX!r}")
    if str(case.get("status")) != "solved":
        raise SystemExit("source case is not solved")
    cabinet_src = Path(ss.cabinet_mesh(BOX))
    cabinet_sha = _sha_file(cabinet_src)
    expected_sha = str(case.get("cabinet_mesh_sha256") or "")
    if cabinet_sha != expected_sha:
        raise SystemExit(f"cabinet mesh sha mismatch: {cabinet_sha} != case {expected_sha}")
    if dict(ss.BOXES[BOX]) != dict(case.get("box_parameters") or {}):
        raise SystemExit("speaker_solve.BOXES['10in_28L'] disagrees with the case box_parameters")
    pts, tris, tags = ss.read_mesh(cabinet_src)
    tags_flat = np.asarray(tags).ravel()
    if set(int(t) for t in np.unique(tags_flat)) != {2, CONE_TAG, PORT_TAG}:
        raise SystemExit(f"cabinet mesh tags {sorted(set(int(t) for t in tags_flat))} unexpected")
    ss.check_closed(pts, tris, "cabinet_reference")
    if float(ss.signed_volume(pts, tris)) <= 0.0:
        raise SystemExit("cabinet mesh signed volume is not positive (orientation wrong)")
    areas = _tag_areas(pts, tris, tags_flat)
    case_areas = {str(k): float(v) for k, v in (case.get("tag_areas_m2") or {}).items()}
    for tag in (CONE_TAG, PORT_TAG):
        if tag != CONE_TAG and tag != PORT_TAG:
            continue
        key = str(tag)
        if key in case_areas and abs(areas[key] - case_areas[key]) > 1e-9 * max(1.0, case_areas[key]):
            raise SystemExit(f"tag {tag} area {areas[key]:.12g} != installed case {case_areas[key]:.12g}")
    source = (case.get("physical_inputs") or {}).get("source") or {}
    if str(source.get("source_motion")) != SOURCE_MOTION:
        raise SystemExit(f"source_motion {source.get('source_motion')!r} != {SOURCE_MOTION!r}")
    if int(case.get("n_frequencies") or 0) != 51:
        raise SystemExit("source case is not on the 51-frequency reference grid")
    freqs = [float(v) for v in (case.get("physical_inputs") or {}).get("numerical", {}).get("frequencies_hz", [])]
    if len(freqs) != 51:
        raise SystemExit("case physical_inputs.numerical.frequencies_hz is not 51 values")
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh_path = out_dir / "mesh.msh"
    if not mesh_path.is_file() or _sha_file(mesh_path) != cabinet_sha:
        shutil.copyfile(cabinet_src, mesh_path)
    meta = {"summary": {"tags": {str(t): int(np.sum(tags_flat == t)) for t in sorted(set(int(t) for t in tags_flat))},
                        "tag_areas_m2": areas},
            "source": str(cabinet_src), "cabinet_box": BOX}
    _atomic_json(out_dir / "mesh_meta.json", meta)
    record = {
        "schema": "hornfab-cabinet-reference-case-v1",
        "status": "built",
        "box": BOX,
        "box_parameters": dict(ss.BOXES[BOX]),
        "cabinet_mesh_source": str(cabinet_src),
        "cabinet_mesh_path": "mesh.msh",
        "cabinet_mesh_sha256": cabinet_sha,
        "case_reference": str(case_dir),
        "case_reference_physical_identity": case.get("physical_identity"),
        "frame_origin_m": [float(v) for v in case["frame_origin_m"]],
        "distance_m": float(case["distance_m"]),
        "grid_id": case.get("grid_id"),
        "frequencies_hz": freqs,
        "frequencies_sha256": (case.get("physical_inputs") or {}).get("numerical", {}).get("frequencies_sha256"),
        "angle_count": 73,
        "balloon_points": 2048,
        "source_tags": list(SOURCE_TAGS),
        "component_channel_tag": CONE_TAG,
        "port_channel_tag": PORT_TAG,
        "source_motion": SOURCE_MOTION,
        "termination": "rigid cabinet exterior with prescribed unit axial cone/port acceleration and no horn geometry",
        "drive": "one surface at a time, unit axial ACCELERATION (solver basis); multiply by -i*omega for unit velocity",
        "mesh": {"points": int(pts.shape[0]), "triangles": int(tris.shape[0]),
                 "tags": meta["summary"]["tags"], "tag_areas_m2": areas,
                 "bbox_m": [float(pts[:, i].min()) for i in range(3)] + [float(pts[:, i].max()) for i in range(3)],
                 "sha256": cabinet_sha},
        "producer": {"tool": "tools/system/cabinet_reference.py",
                     "solver": "existing hornlab_beat_bem via solve.beat", "mesh": "speaker_solve.cabinet_mesh"},
    }
    (out_dir / "case.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    preflight_checks = {
        "cabinet_mesh_sha_matches_case": True,
        "box_parameters_match_speaker_solve": True,
        "mesh_closed": True,
        "mesh_orientation_positive": True,
        "tag_areas_match_installed_cone_port": True,
        "source_tags_exclude_wall_tag_2": True,
        "source_motion_matches_installed": True,
        "grid_matches_installed_g51": True,
    }
    record["preflight"] = preflight_checks
    _atomic_json(out_dir / "case.json", record)
    return {"ok": all(preflight_checks.values()), "out_dir": str(out_dir),
            "mesh_sha256": cabinet_sha, "tags": meta["summary"]["tags"],
            "tag_areas_m2": areas, "box_parameters": record["box_parameters"],
            "frame_origin_m": record["frame_origin_m"], "distance_m": record["distance_m"],
            "n_frequencies": len(freqs), "source_tags": list(SOURCE_TAGS),
            "source_motion": SOURCE_MOTION, "preflight": preflight_checks}


def solve(out_dir: Path, *, authorized_by: str) -> dict:
    from hornlab_search.search.gpulock import gpu_lock
    from hornlab_search.solve import worker
    from hornlab_search.solve.base import get_backend
    from hornlab_search.solve.beat import _to_response
    from hornlab_search.types import MeshResult, ObservationSpec, SolveSpec

    if not authorized_by.strip():
        raise SystemExit("--authorized-by is required for the GPU solve")
    case_dir = out_dir
    record = _json(case_dir / "case.json")
    if record.get("status") == "solved" and (case_dir / "fields.npz").is_file():
        raise SystemExit("cabinet reference already solved; reuse the existing fields.npz")
    mesh_path = case_dir / "mesh.msh"
    pts_bbox = record["mesh"]["bbox_m"]
    mesh = MeshResult(path=str(mesh_path.resolve()), n_triangles=int(record["mesh"]["triangles"]),
                      n_dof=int(record["mesh"]["points"]), quadrants="1234", symmetry_plane=None,
                      res_mm={}, bbox_m=tuple(float(v) for v in pts_bbox), seconds=0.0)
    freqs = tuple(float(v) for v in record["frequencies_hz"])
    spec = SolveSpec(mode="final", freqs_hz=freqs, backend="beat_cuda",
                     observation=ObservationSpec(distance_m=float(record["distance_m"]),
                                                 angle_count=int(record["angle_count"]),
                                                 balloon=True,
                                                 balloon_points=int(record["balloon_points"])),
                     gmres_tol=1e-5,
                     extra={"source_tags": list(SOURCE_TAGS), "source_motion": SOURCE_MOTION,
                            "cuda_fused": True})
    root = REPO / "runs"
    with gpu_lock("component cabinet reference 10in_28L", runs_root=root, policy="refuse"):
        worker.install_handlers()
        backend = get_backend("beat_cuda", timeout_s=7200.0, cuda_fused=True)
        worker.warm(backend)
        started = time.perf_counter()
        try:
            raw = backend.solve_raw(mesh, spec, frame_origin_m=record["frame_origin_m"])
        finally:
            worker.detach()
        response = _to_response(raw, spec, mesh)
        seconds = time.perf_counter() - started
    if response.channel_pressure is None or response.channel_sphere_pressure is None:
        raise RuntimeError("cabinet solve returned no per-tag complex fields")
    if tuple(int(t) for t in response.channel_tags) != SOURCE_TAGS:
        raise RuntimeError(f"channel tags {response.channel_tags} != {SOURCE_TAGS}")
    tmp = case_dir / "fields.partial.npz"
    np.savez_compressed(
        tmp,
        freqs_hz=response.freqs_hz,
        angles_deg=response.h_angles_deg,
        channel_tags=np.asarray(response.channel_tags),
        pressure=response.channel_pressure.astype(np.complex64),
        balloon_dirs=response.balloon_dirs,
        balloon_pressure=response.channel_sphere_pressure.astype(np.complex64),
        impedance=response.impedance_matrix,
        meta=np.array(json.dumps({k: response.meta.get(k) for k in
                                  ("cuda_fused", "source_motion", "spl_reference",
                                   "angle_convention", "balloon_layout")})),
    )
    tmp.replace(case_dir / "fields.npz")
    record.update({
        "status": "solved",
        "seconds": round(float(seconds), 2),
        "dofs": int(response.n_dof or 0),
        "n_frequencies": int(len(response.freqs_hz)),
        "fields_sha256": _sha_file(case_dir / "fields.npz"),
        "tag_areas_m2": {str(k): float(v) for k, v in (response.tag_areas_m2 or {}).items()},
        "solver_meta": {k: response.meta.get(k) for k in
                        ("cuda_fused", "source_motion", "spl_reference", "angle_convention",
                         "balloon_layout")},
        "authorized_by": authorized_by,
    })
    _atomic_json(case_dir / "case.json", record)
    return {"ok": True, "case_dir": str(case_dir), "seconds": round(float(seconds), 2),
            "dofs": int(response.n_dof or 0), "n_frequencies": int(len(response.freqs_hz)),
            "fields_sha256": record["fields_sha256"], "channel_tags": list(SOURCE_TAGS)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case-dir", default=str(DEFAULT_CASE), help="solved installed reference case")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="cabinet-only reference directory")
    ap.add_argument("--solve", action="store_true", help="run the one bounded GPU solve")
    ap.add_argument("--authorized-by", default="")
    args = ap.parse_args(argv)
    pre = preflight(Path(args.case_dir), Path(args.out))
    if not pre["ok"]:
        print(json.dumps(pre, indent=1))
        return 2
    if not args.solve:
        print(json.dumps({"preflight": pre, "solved": False}, indent=1))
        return 0
    result = solve(Path(args.out), authorized_by=args.authorized_by)
    print(json.dumps({"preflight": pre, "solve": result}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
