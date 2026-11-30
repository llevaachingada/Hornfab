"""CPU-only replay of archived complex cuts at their recorded observation points."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import json
import sys
from pathlib import Path

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.solve import traces as trace_api
from hornlab_search.solve.cache import load_response


def observation_distance(meta, requested=None):
    """Use archived response metadata, or require a caller-supplied distance."""
    stored = meta.get("distance_m")
    if stored is None and requested is None:
        raise ValueError("response has no observation distance; supply --distance-m")
    distance = float(stored if stored is not None else requested)
    if not np.isfinite(distance) or distance <= 0:
        raise ValueError("observation distance must be positive and finite")
    if stored is not None and requested is not None and requested != distance:
        raise ValueError(f"requested distance {requested:g} m disagrees with archived {distance:g} m")
    return distance, "response.meta.distance_m" if stored is not None else "explicit CLI value"


def exact_indices(grid, requested, label):
    grid = np.asarray(grid)
    requested = np.asarray(requested)
    if (grid.ndim != 1 or requested.ndim != 1 or requested.size == 0
            or not np.isfinite(grid).all() or not np.isfinite(requested).all()
            or (requested <= 0).any() or (grid <= 0).any()
            or np.unique(grid).size != grid.size or np.unique(requested).size != requested.size):
        raise ValueError(f"invalid or duplicate frequencies in {label}")
    matches = grid[None, :] == requested[:, None]
    if not matches.any(axis=1).all():
        missing = requested[~matches.any(axis=1)].tolist()
        raise ValueError(f"exact frequencies missing from {label}: {missing}")
    return np.argmax(matches, axis=1)


def cut_inputs(trace, response, freqs, distance):
    exact_indices(trace["freqs_hz"], freqs, "trace")
    indices = exact_indices(response.freqs_hz, freqs, "response")
    points = []
    pressures = []
    for plane, angles, pressure in (
        ("horizontal", response.h_angles_deg, response.p_h),
        ("vertical", response.v_angles_deg, response.p_v),
    ):
        if (angles is None or angles.ndim != 1 or angles.size == 0
                or not np.isfinite(angles).all()):
            raise ValueError(f"missing or invalid {plane} observation angles")
        if (pressure is None or pressure.shape != (len(response.freqs_hz), len(angles))
                or not np.iscomplexobj(pressure) or not np.isfinite(pressure).all()):
            raise ValueError(f"missing or invalid {plane} complex pressure")
        points.append(trace_api.cut_points(angles, distance, plane))
        pressures.append(pressure[indices])
    return np.vstack(points), np.concatenate(pressures, axis=1)


def parity_rows(freqs, actual, reference):
    if actual.shape != reference.shape or not np.isfinite(actual).all():
        raise ValueError("invalid recovered complex pressure")
    magnitude = np.abs(reference)
    peak = magnitude.max(axis=1, keepdims=True)
    if (peak == 0).any():
        raise ValueError("archived response has an all-zero pressure row")
    # Mask phase below -30 dB relative to the strongest saved cut sample.
    phase_valid = magnitude > peak * 10 ** (-30 / 20)
    phase_valid &= np.abs(actual) > 0
    errors = np.abs(20 * np.log10(np.maximum(np.abs(actual), 1e-30))
                    - 20 * np.log10(np.maximum(magnitude, 1e-30)))
    rows = []
    for index, frequency in enumerate(freqs):
        valid = phase_valid[index]
        angle = np.angle(actual[index, valid] / reference[index, valid], deg=True)
        max_db = float(errors[index].max())
        max_deg = float(np.max(np.abs(angle))) if angle.size else None
        rows.append({
            "f_hz": float(frequency),
            "max_ddb": max_db,
            "max_dphase_deg_away_from_nulls": max_deg,
            "phase_samples": int(valid.sum()),
            "pass": max_db < 0.1 and max_deg is not None and max_deg < 1.0,
        })
    return rows


def require_closed_oriented_faces(faces):
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    unique, group, counts = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    net = np.bincount(group, weights=np.where(edges[:, 0] < edges[:, 1], 1, -1))
    if np.any(unique[:, 0] == unique[:, 1]) or np.any(counts != 2) or np.any(net != 0):
        raise ValueError("extinction requires a closed, consistently oriented surface")


def winding_number(point, triangles):
    """Sum the signed triangle solid angles, divided by the full sphere angle."""
    a, b, c = np.moveaxis(triangles - point, 1, 0)
    la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
    abc = np.einsum("ij,ij->i", a, np.cross(b, c))
    ab = np.einsum("ij,ij->i", a, b)
    bc = np.einsum("ij,ij->i", b, c)
    ca = np.einsum("ij,ij->i", c, a)
    return float(np.arctan2(abc, la * lb * lc + ab * lc + bc * la + ca * lb).sum() / (2 * np.pi))


def classify_offset_pairs(centres, normals, offsets_m, triangles, candidates):
    """Accept only pairs with one verified exterior and one verified enclosed point."""
    groups = []
    for offset in offsets_m:
        plus = centres[candidates] + offset * normals[candidates]
        minus = centres[candidates] - offset * normals[candidates]
        plus_w = np.array([winding_number(p, triangles) for p in plus])
        minus_w = np.array([winding_number(p, triangles) for p in minus])
        valid = np.isclose(plus_w, 0.0, atol=1e-6) & np.isclose(minus_w, 1.0, atol=1e-6)
        reversed_pair = np.isclose(plus_w, 1.0, atol=1e-6) & np.isclose(minus_w, 0.0, atol=1e-6)
        if reversed_pair.any():
            raise ValueError("winding classification disagrees with outward mesh normals")
        groups.append((candidates[valid], plus[valid], minus[valid]))
    return groups


def mesh_inputs(path, trace, response):
    import meshio

    mesh = meshio.read(path)
    nodes, faces = trace_api.read_msh_geometry(path)
    tags = mesh.get_cell_data("gmsh:physical", "triangle")
    if not (np.array_equal(mesh.points, nodes)
            and np.array_equal(mesh.get_cells_type("triangle"), faces)):
        raise ValueError("physical tags could not be mapped to trace mesh triangle order")
    triangles = nodes[faces]
    cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    if (twice_area <= 0).any():
        raise ValueError("degenerate triangles in trace mesh")
    normals = cross / twice_area[:, None]
    centres = triangles.mean(axis=1)
    if not (np.allclose(nodes, trace["points"], atol=1e-12, rtol=0)
            and np.allclose(centres, trace["face_centroids"], atol=1e-12, rtol=0)
            and np.allclose(normals, trace["face_normals"], atol=1e-12, rtol=0)):
        raise ValueError("trace geometry disagrees with archived mesh")
    if response.meta.get("symmetry_plane") != trace.get("symmetry_plane"):
        raise ValueError("symmetry disagrees between trace and archived response")
    if response.meta.get("mesh_scale", 1.0) != 1.0:
        raise ValueError("the trace evaluator requires a mesh in metres")
    if response.meta.get("n_triangles") != len(faces) or response.n_dof != len(nodes):
        raise ValueError("mesh counts disagree with archived response")
    areas = {str(tag): float(twice_area[tags == tag].sum() / 2) for tag in np.unique(tags)}
    stored_areas = response.meta.get("physical_tag_areas_m2")
    if stored_areas is not None and (
        areas.keys() != stored_areas.keys()
        or any(not np.isclose(area, stored_areas[tag], atol=1e-10, rtol=1e-7)
               for tag, area in areas.items())
    ):
        raise ValueError("mesh tag areas disagree with archived response")
    return nodes, faces, tags, triangles, centres, normals, areas


def file_identity(path):
    with path.open("rb") as handle:
        return {"path": path.as_posix(), "sha256": hashlib.file_digest(handle, "sha256").hexdigest()}


def installed_identity(package):
    dist = metadata.distribution(package)
    direct = json.loads(dist.read_text("direct_url.json") or "{}")
    return {"version": dist.version, "vcs_commit": direct.get("vcs_info", {}).get("commit_id")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", type=Path)
    parser.add_argument("--response", required=True, type=Path)
    parser.add_argument("--mesh", type=Path, help="relocated mesh with matching ordered geometry")
    parser.add_argument("--distance-m", type=float, help="required when absent from response metadata")
    parser.add_argument("--frequency-hz", nargs="+", type=float, required=True,
                        help="exact captured frequencies, with no nearest-frequency substitution")
    parser.add_argument("--shell-wall-mm", type=float,
                        help="opt into mid-body extinction control for a known free-standing shell")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    raw_path = args.out.with_suffix(".npz")
    if args.out.suffix != ".json" or args.out.exists() or raw_path.exists():
        parser.error("--out must name a new JSON file with a new companion NPZ path")
    wall_mm = args.shell_wall_mm
    if wall_mm is not None and (not np.isfinite(wall_mm) or wall_mm <= 0):
        parser.error("--shell-wall-mm must be positive and finite")
    with np.load(args.traces, allow_pickle=False) as archive:
        trace = {key: archive[key] for key in archive.files}
    trace = {key: (value.item() if value.ndim == 0 else value) for key, value in trace.items()}
    recorded_mesh_path = trace["mesh_path"]
    path = args.mesh or Path(recorded_mesh_path)
    trace["mesh_path"] = str(path)
    response = load_response(args.response)
    distance, distance_source = observation_distance(response.meta, args.distance_m)
    freqs = np.asarray(args.frequency_hz)
    points, expected = cut_inputs(trace, response, freqs, distance)
    nodes, faces, tags, triangles, centres, normals, tag_area = mesh_inputs(path, trace, response)
    out = {
        "response": file_identity(args.response),
        "traces": file_identity(args.traces),
        "mesh": file_identity(path),
        "trace_mesh_path_as_recorded": recorded_mesh_path,
        "symmetry_plane": trace.get("symmetry_plane"),
        "trace_ordering": trace["ordering"],
        "freqs_hz": freqs.tolist(),
        "observation": {
            "distance_m": distance, "distance_source": distance_source,
            "h_angles_deg": response.h_angles_deg.tolist(), "v_angles_deg": response.v_angles_deg.tolist(),
            "xyz_m": points.tolist(), "order": "horizontal then vertical, matching saved angle order",
        },
        "capture": {"backend": response.backend, "solver_version": response.meta.get("solver_version"),
                    "source_motion": response.meta.get("source_motion"),
                    "reduced_physical_tag_area_m2": tag_area,
                    "convention": "unit normal acceleration, exp(-i omega t); metres"},
        "replay_packages": {name: installed_identity(name) for name in (
            "hornlab-bempp-bem", "bempp-cl", "numpy")},
    }
    recovered = trace_api.field_from_traces(trace, points, freqs)
    out["finite_radius_observation_parity"] = parity_rows(freqs, recovered, expected)
    raw = {"freqs_hz": freqs, "observation_xyz_m": points, "p_reference": expected, "p_recovered": recovered}
    if wall_mm is not None:
        result, extinction_raw = extinction(trace, nodes, faces, tags, triangles, centres, normals, freqs, wall_mm)
        out["extinction_inside_enclosed_boundary"] = result
        raw.update(extinction_raw)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with raw_path.open("xb") as handle:
        np.savez_compressed(handle, **raw)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(out, handle, indent=2, allow_nan=False)
        handle.write("\n")
    for row in out["finite_radius_observation_parity"]:
        print(f"{row['f_hz']:g} Hz @ {distance:g} m | {row['max_ddb']:.8g} dB | "
              f"{row['max_dphase_deg_away_from_nulls']} deg | {'PASS' if row['pass'] else 'FAIL'}")
    return 0 if all(row["pass"] for row in out["finite_radius_observation_parity"]) else 1


def extinction(trace, nodes, faces, tags, triangles, centres, normals, freqs, wall_mm):
    from hornlab_bempp_bem.symmetry import expand_symmetry_mesh

    full = expand_symmetry_mesh(nodes, faces, tags, trace.get("symmetry_plane"))
    require_closed_oriented_faces(full.triangles_nx3)
    full_tris = full.vertices_nx3[full.triangles_nx3]
    # Archive control uses the central 40% of physical depth to exclude rear and rim.
    # Contract tag 1 is rigid wall. Source patches never enter the samples.
    z_min, z_max = nodes[:, 2].min(), nodes[:, 2].max()
    depth = z_max - z_min
    axial_fraction = (centres[:, 2] - z_min) / depth
    eligible = np.flatnonzero((tags == 1) & (axial_fraction > 0.30) & (axial_fraction < 0.70))
    if not eligible.size:
        raise ValueError("no central-depth rigid faces available for extinction control")
    candidates = np.random.default_rng(0).choice(eligible, size=min(32, len(eligible)), replace=False)
    offsets = wall_mm * np.array([2 / 15, 4 / 15, 2 / 5, 1 / 2])
    groups = classify_offset_pairs(centres, normals, offsets * 1e-3, full_tris, candidates)
    longest_edges = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2).max(axis=1)
    points = np.concatenate([np.vstack((air, inside)) for _, air, inside in groups])
    if len(points) == 0:
        raise ValueError("no centroid offset pairs passed geometry classification")
    recovered = trace_api.field_from_traces(trace, points, freqs)
    rows = []
    raw = {"extinction_xyz_m": points, "p_extinction": recovered}
    start = 0
    for offset, (indices, _, _) in zip(offsets, groups, strict=True):
        n = len(indices)
        air = np.abs(recovered[:, start:start + n])
        inside = np.abs(recovered[:, start + n:start + 2 * n])
        usable = (air > 1e-30) & np.isfinite(air) & np.isfinite(inside)
        ratio = np.divide(inside, air, out=np.zeros_like(air), where=usable)
        rows.append({
            "nominal_normal_offset_mm": float(offset), "archive_face_indices": indices.tolist(),
            "accepted_pairs": n, "rejected_pairs": len(candidates) - n,
            "npz_air_start": start, "npz_enclosed_start": start + n,
            "nominal_offset_over_median_longest_face_edge":
                float(offset * 1e-3 / np.median(longest_edges[indices])) if n else None,
            "errors": [{
                "f_hz": float(f), "usable_pairs": int(mask.sum()),
                "median_ratio": float(np.median(r[mask])) if mask.any() else None,
                "p90_ratio": float(np.percentile(r[mask], 90)) if mask.any() else None,
                "max_ratio": float(r[mask].max()) if mask.any() else None,
            } for f, mask, r in zip(freqs, usable, ratio, strict=True)],
        })
        start += 2 * n
    return {"method": "closed oriented mirrored mesh winding number; +normal air, -normal enclosed",
            "declared_wall_mm": wall_mm, "face_sample_size": len(candidates), "offset_rows": rows}, raw


if __name__ == "__main__":
    raise SystemExit(main())
