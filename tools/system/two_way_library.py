"""Horn + woofer library: one full-range GPU solve per horn, cabinet and cone size.

The horn, the cabinet and the cone are one closed-surface exterior model, solved on the same fused
CUDA path as the horn searches. Three surfaces are driven one at a time: horn throat (tag 2), woofer
cone (tag 3) and port mouth (tag 4). The solve stores each one's complex far field and the 3 x 3
impedance matrix, so any woofer motor with that cone size and any box volume or tuning can be
computed afterwards without another solve.

What it does not contain: the air inside the box, cone breakup, the surround, or a compression driver.

    python tools/system/two_way_library.py build  --horn FAV-001 --box 12in
    python tools/system/two_way_library.py solve  --horn FAV-001 --box 12in
    python tools/system/two_way_library.py compare-bl --bl-case <assembled Boundary Lab case>

Output: ``system_runs/two_way_library/cases/<horn>__<box>/{mesh.msh, mesh_meta.json, fields.npz, case.json}``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

SCHEMA = "hornlab-two-way-library-v1"
LIBRARY = ROOT / "system_runs" / "two_way_library"
THROAT, CONE, PORT = 2, 3, 4
F_MAX_HZ, EPW, C_AIR = 4000.0, 6.0, 343.0
DISTANCE_M = 10.0           # far field; a nearer listener is a delay per source, applied afterwards
GAP_M = 0.020               # horn rim above the cabinet top; more than one element, so quadrature stays clean

_BOX = dict(cap_diameter_m=0.05, cone_depth_m=0.04, depth_m=0.42, height_m=0.62, width_m=0.42, wall_m=0.018,
            port_area_m2=0.002827433388, port_length_m=0.22, port_nfr=0.12, port_roundover_m=0.008,
            port_wall_m=0.003, port_y_m=-0.13, surround_width_m=0.012)
#: Cone diameters are the Sd-equivalent circles of the FaitalPRO 12PR300 and 10PR320.
BOXES = {"12in": dict(_BOX, driver_diameter_m=0.26050655986823856, driver_y_m=0.14),
         "10in": dict(_BOX, driver_diameter_m=0.21019374919894776, driver_y_m=0.179)}


def frequencies() -> np.ndarray:
    """40 Hz-4 kHz: third octaves to 400 Hz, twelfth octaves above."""
    low = 400.0 * 2.0 ** (np.arange(-10, 0) / 3.0)
    high = 400.0 * 2.0 ** (np.arange(0, 41) / 12.0)
    return np.round(np.concatenate([low, high[high <= F_MAX_HZ * 1.01]]), 3)


def favorites() -> dict[str, dict]:
    import yaml
    raw = yaml.safe_load((ROOT / "docs/favorites/FAVORITES.yaml").read_text(encoding="utf-8"))
    return {e["id"]: e for e in raw["favorites"] if e.get("status") == "active"}


def read_mesh(path: Path):
    import meshio
    m = meshio.read(path)
    tris = np.concatenate([c.data for c in m.cells if c.type == "triangle"])
    tags = np.concatenate([t for c, t in zip(m.cells, m.cell_data["gmsh:physical"]) if c.type == "triangle"])
    return np.asarray(m.points, float), tris.astype(int), tags.astype(int)


def write_mesh(path: Path, points, tris, tags) -> None:
    import meshio
    path.parent.mkdir(parents=True, exist_ok=True)
    tags = np.asarray(tags, np.int32)
    meshio.write(path, meshio.Mesh(points, [("triangle", tris)], cell_data={"gmsh:physical": [tags], "gmsh:geometrical": [tags]}),
                 file_format="gmsh22", binary=False)


def signed_volume(points, tris) -> float:
    a, b, c = (points[tris[:, i]] for i in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def check_closed(points, tris, name: str) -> None:
    """Every edge is used once in each direction, and the normals point outward."""
    edges = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    directed = set(map(tuple, edges.tolist()))
    if len(directed) != len(edges) or any((b, a) not in directed for a, b in directed):
        raise ValueError(f"{name}: the surface is not closed and consistently oriented")
    if signed_volume(points, tris) <= 0:
        raise ValueError(f"{name}: normals point inward")


def merge(horn: Path, cabinet: Path, translation_m, out: Path) -> dict:
    """Two disjoint closed surfaces in one mesh file. Cabinet tags: 2 wall, 3 driver, 4 port mouth."""
    hp, ht, hg = read_mesh(horn)
    cp, ct, cg = read_mesh(cabinet)
    hp = hp + np.asarray(translation_m, float)
    check_closed(hp, ht, "horn")
    check_closed(cp, ct, "cabinet")
    tags = np.concatenate([hg, np.where(cg == 2, 1, cg)])
    points, tris = np.concatenate([hp, cp]), np.concatenate([ht, ct + len(hp)])
    if set(np.unique(tags)) != {1, THROAT, CONE, PORT}:
        raise ValueError(f"unexpected surface tags {sorted(set(tags.tolist()))}")
    write_mesh(out, points, tris, tags)
    counts = {str(t): int((tags == t).sum()) for t in np.unique(tags)}
    out.with_name("mesh_meta.json").write_text(json.dumps({"summary": {"tags": counts}}), encoding="utf-8")
    lengths = np.linalg.norm(points[tris] - points[np.roll(tris, 1, axis=1)], axis=2)
    return {"points": len(points), "triangles": len(tris), "tags": counts,
            "edge_mm": {"median": round(float(np.median(lengths)) * 1e3, 2), "p99": round(float(np.quantile(lengths, .99)) * 1e3, 2),
                        "max": round(float(lengths.max()) * 1e3, 2)},
            "bbox_m": [*points.min(0).round(5).tolist(), *points.max(0).round(5).tolist()],
            "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}


def mirror_quarter(points, tris, tags):
    """The whole horn from its x >= 0, y >= 0 quarter. Nodes on a symmetry plane are shared, not copied."""
    for axis in (0, 1):
        on_plane = np.abs(points[:, axis]) < 1e-9
        index = np.where(on_plane, np.arange(len(points)), len(points) + np.cumsum(~on_plane) - 1)
        flip = np.ones(3)
        flip[axis] = -1.0
        tris = np.concatenate([tris, index[tris][:, ::-1]])          # reversed: a mirror flips orientation
        points = np.concatenate([points, points[~on_plane] * flip])
        tags = np.concatenate([tags, tags])
    return points, tris, tags


def horn_mesh(fav: dict) -> Path:
    """The saved design's own quarter mesh rebuilt for F_MAX_HZ by the normal mesher, then mirrored."""
    import dataclasses
    from hornlab_search.config import load_config, mesh_spec
    from hornlab_search.mesh.build import build_mesh
    from hornlab_search.system.horn_full_domain import discover_asset
    folder = LIBRARY / "horns" / f"{fav['id']}_{fav['design_hash']}"
    path = folder / "mesh.msh"
    if path.is_file():
        return path
    run = fav["runs"]["screen"]["run_dir"].replace(chr(92), "/").rstrip("/").rsplit("/", 1)[-1]
    asset = discover_asset(ROOT / "runs", run, fav["design_hash"])          # checks the recipe against its hash
    cfg = load_config(asset.config_path)
    spec = dataclasses.replace(mesh_spec("screen", cfg), epw=EPW, f_max_hz=F_MAX_HZ, quadrants="1")
    built = build_mesh(asset.design, spec, cfg, folder / "quarter", mode="screen")
    stored, rebuilt = read_mesh(asset.mesh_path)[0], read_mesh(Path(built.path))[0]
    moved = float(max(np.abs(stored.min(0) - rebuilt.min(0)).max(), np.abs(stored.max(0) - rebuilt.max(0)).max()))
    if moved > 0.002:
        raise ValueError(f"the rebuilt horn's size differs from the stored one by {moved * 1e3:.2f} mm")
    write_mesh(path, *mirror_quarter(*read_mesh(Path(built.path))))
    return path


def cabinet_mesh(box: str) -> Path:
    """The cabinet surface from Boundary Lab's own generator."""
    done = LIBRARY / "cabinets" / box / "exterior.msh"
    if done.is_file():
        return done
    import shutil
    from hornlab_search.system.boundarylab.probe import probe_boundarylab
    from hornlab_search.system.boundarylab.stage import stage_reference_project
    size = C_AIR / (EPW * F_MAX_HZ)
    staged = stage_reference_project(probe_boundarylab().roots[0], {**BOXES[box], "mesh_size_m": size, "detail_size_m": 0.006},
                                     store_root=ROOT / "system_runs", experiment_id="two_way_library_cabinets", case_name=f"box_{box}")
    found = sorted(Path(staged.case_dir).glob("bl_output/*/exterior.msh"))
    if not found:
        raise RuntimeError(f"Boundary Lab made no cabinet surface: {staged}")
    done.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(found[0], done)
    return done


def build(horn_id: str, box: str) -> Path:
    fav = favorites()[horn_id]
    horn, cabinet = horn_mesh(fav), cabinet_mesh(box)
    points = read_mesh(horn)[0]
    top = BOXES[box]["height_m"] / 2.0
    # horn on top of the box, centred, with its front edge level with the baffle (z = 0)
    shift = [0.0, top + GAP_M - float(points[:, 1].min()), -float(points[:, 2].max())]
    case = LIBRARY / "cases" / f"{horn_id}__{box}"
    info = merge(horn, cabinet, shift, case / "mesh.msh")
    record = {"schema": SCHEMA, "horn": horn_id, "design_hash": fav["design_hash"], "title": fav["title"], "box": box,
              "box_parameters": BOXES[box], "horn_translation_m": shift, "frame_origin_m": [0.0, shift[1], 0.0],
              "cone_center_m": [0.0, BOXES[box]["driver_y_m"], 0.0], "port_center_m": [0.0, BOXES[box]["port_y_m"], 0.0],
              "mesh": info, "f_max_hz": F_MAX_HZ, "elements_per_wavelength": EPW, "status": "built"}
    (case / "case.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    return case


def solve_mesh(mesh_path: Path, info: dict, freqs, origin_m, distance_m: float, angle_count: int = 73, balloon: int = 2048):
    from hornlab_search.search.gpulock import gpu_lock
    from hornlab_search.solve import worker
    from hornlab_search.solve.base import get_backend
    from hornlab_search.solve.beat import _to_response
    from hornlab_search.types import MeshResult, ObservationSpec, SolveSpec
    mesh = MeshResult(path=str(mesh_path.resolve()), n_triangles=info["triangles"], n_dof=info["points"], quadrants="1234",
                      symmetry_plane=None, res_mm={}, bbox_m=tuple(info["bbox_m"]), seconds=0.0)
    spec = SolveSpec(mode="final", freqs_hz=tuple(float(f) for f in freqs), backend="beat_cuda",
                     observation=ObservationSpec(distance_m=distance_m, angle_count=angle_count, balloon=balloon > 0,
                                                 balloon_points=balloon),
                     gmres_tol=1e-5, extra={"source_tags": [THROAT, CONE, PORT], "source_motion": "axial", "cuda_fused": True})
    with gpu_lock(f"two_way_library {mesh_path.parent.name}", runs_root=ROOT / "runs", policy="refuse"):
        worker.install_handlers()
        backend = get_backend("beat_cuda", timeout_s=7200.0, cuda_fused=True)
        worker.warm(backend)
        start = time.perf_counter()
        response = _to_response(backend.solve_raw(mesh, spec, frame_origin_m=origin_m), spec, mesh)
        seconds = time.perf_counter() - start
        worker.detach()
    return response, seconds


def solve(horn_id: str, box: str) -> None:
    case = LIBRARY / "cases" / f"{horn_id}__{box}"
    if not (case / "case.json").is_file():
        build(horn_id, box)
    record = json.loads((case / "case.json").read_text(encoding="utf-8"))
    if record["status"] == "solved" and (case / "fields.npz").is_file():
        print(f"{case.name}: already solved")
        return
    r, seconds = solve_mesh(case / "mesh.msh", record["mesh"], frequencies(), record["frame_origin_m"], DISTANCE_M)
    tmp = case / "fields.partial.npz"
    np.savez_compressed(tmp, freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, channel_tags=np.array(r.channel_tags),
                        pressure=r.channel_pressure.astype(np.complex64), balloon_dirs=r.balloon_dirs,
                        balloon_pressure=r.channel_sphere_pressure.astype(np.complex64), impedance=r.impedance_matrix)
    tmp.replace(case / "fields.npz")
    record.update(status="solved", seconds=round(seconds, 1), distance_m=DISTANCE_M, dofs=r.n_dof,
                  tag_areas_m2={str(k): v for k, v in r.tag_areas_m2.items()}, frequencies=len(r.freqs_hz),
                  drive="one surface at a time, unit axial ACCELERATION (solver basis); multiply by -i*omega for unit velocity",
                  solver_meta={k: r.meta.get(k) for k in ("cuda_fused", "source_motion", "spl_reference", "angle_convention", "balloon_layout")})
    (case / "case.json").write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")
    print(f"{case.name}: {r.n_dof} unknowns, {len(r.freqs_hz)} frequencies, {seconds:.0f} s")


def compare_bl(bl_case: Path) -> dict:
    """Solve a stored Boundary Lab assembly's own two meshes here and compare the horn channel's pattern.

    The horn channel is the fair check: both tools drive the throat alone. Boundary Lab leaves the cone
    and port free to move, so a difference near the box tuning or a box resonance is expected.
    """
    from hornlab_search.system.boundarylab.bl_results import read_bl_headless_result
    spec = json.loads((bl_case / "adapter_spec.json").read_text(encoding="utf-8"))
    cabinet = next(bl_case.glob("bl_output/*/exterior.msh"))
    out = LIBRARY / "checks" / bl_case.name
    shift = np.asarray(spec["horn"]["translation_mm"], float) / 1e3
    info = merge(Path(spec["horn"]["mesh_path"]), cabinet, shift, out / "mesh.msh")
    stored = read_bl_headless_result(bl_case / "run")
    request = json.loads((bl_case / "run" / "request.json").read_text(encoding="utf-8"))
    # distance and origin of the stored horizontal polar, read by the report step
    r, seconds = solve_mesh(out / "mesh.msh", info, request["frequencies_hz"], [0.0, 0.0, 0.0], 2.0, angle_count=37, balloon=0)
    np.savez_compressed(out / "fields.npz", freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, pressure=r.channel_pressure,
                        impedance=r.impedance_matrix)
    return {"case": bl_case.name, "dofs": r.n_dof, "seconds": round(seconds, 1), "fields": str(out / "fields.npz"),
            "stored_type": type(stored).__name__}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("build", "solve", "compare-bl"))
    ap.add_argument("--horn")
    ap.add_argument("--box", choices=sorted(BOXES))
    ap.add_argument("--bl-case", type=Path)
    a = ap.parse_args()
    if a.action == "compare-bl":
        print(json.dumps(compare_bl(a.bl_case), indent=1))
    elif a.action == "build":
        print((build(a.horn, a.box) / "case.json").read_text(encoding="utf-8"))
    else:
        solve(a.horn, a.box)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
