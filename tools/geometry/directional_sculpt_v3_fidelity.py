"""CPU-only classified meridian audit of saved directional-sculpt meshes.

Uses Gmsh physical tags for the source and classifies wall sections against the
inner, outer, rim, and rear references. Operates on archived geometry without
starting Gmsh, evaluating fields, or changing existing evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import meshio
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.mesh.throat_check import SOURCE_TAG, fits_exit, throat_shape

WALL_TAG = 1
CLASS_MARGIN_MM = 0.08
EPS = 1e-8


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plane_segments(triangles, psi, offset=0.0):
    """Return (s,z) segments in a meridian plane, including symmetry edges."""
    u = np.array([np.cos(psi), np.sin(psi), 0.0])
    n = np.array([-u[1], u[0], 0.0])
    d = triangles @ n - offset
    use = (d.min(1) <= EPS) & (d.max(1) >= -EPS) & (np.abs(d).max(1) > EPS)
    t, d = triangles[use], d[use]
    d[np.abs(d) < EPS] = 0
    on = d == 0
    points = [np.where(on[:, k, None], t[:, k], np.nan) for k in range(3)]
    for a, b in ((0, 1), (1, 2), (2, 0)):
        with np.errstate(divide="ignore", invalid="ignore"):
            fraction = np.where(d[:, a] * d[:, b] < 0.0, d[:, a] / (d[:, a] - d[:, b]), np.nan)
        points.append(t[:, a] + fraction[:, None] * (t[:, b] - t[:, a]))
    p = np.stack(points, axis=1)
    present = np.isfinite(p[..., 0])
    segments = p[present & (present.sum(1) == 2)[:, None]].reshape(-1, 2, 3)
    projected = np.stack([segments @ u, segments[..., 2]], axis=-1)
    return projected[projected[..., 0].min(1) > EPS]


def segments(line):
    return np.stack([line[:-1], line[1:]], axis=1)


def distance(points, lines):
    """Exact nearest segment normal distance for each point in the cut."""
    if not len(lines):
        return np.full(len(points), np.inf)
    a = lines[:, 0]
    direction = lines[:, 1] - a
    denom = np.einsum("ij,ij->i", direction, direction)
    denom = np.maximum(denom, EPS ** 2)
    result = []
    for start in range(0, len(points), 256):
        v = points[start:start + 256, None, :] - a
        u = np.clip(np.einsum("pij,ij->pi", v, direction) / denom, 0.0, 1.0)
        result.extend(np.sqrt(np.min(np.sum((v - u[..., None] * direction) ** 2, axis=-1), axis=1)))
    return np.asarray(result)


def classify(distances, names):
    order = np.argsort(distances, axis=1)
    gap = np.take_along_axis(distances, order[:, :2], axis=1)
    label = np.asarray(names, dtype="<U16")[order[:, 0]]
    label[gap[:, 1] - gap[:, 0] <= CLASS_MARGIN_MM] = "ambiguous"
    return label


def sample_segments(lines, step):
    if not len(lines):
        return np.empty((0, 2))
    lengths = np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1)
    return np.concatenate([
        np.linspace(a, b, max(2, int(np.ceil(length / step)) + 1))
        for (a, b), length in zip(lines, lengths)
    ])


def profile(grid, phis, phi):
    right = min(int(np.searchsorted(phis, phi, side="right")), len(phis) - 1)
    left = max(0, right - 1)
    frac = (phi - phis[left]) / (phis[right] - phis[left])
    a = np.column_stack([np.linalg.norm(grid[..., :2], axis=2)[[left, right]].T,
                         grid[[left, right], :, 2].T])
    return (1 - frac) * a[:, [0, 2]] + frac * a[:, [1, 3]]


def row_reference(directory, case, output_angles):
    """Dense replay of verified v2 inputs or dense v3 forward snapshot."""
    saved = directory / "dense_forward.npz"
    if saved.exists():
        with np.load(saved) as d:
            result = []
            for phi in output_angles:
                j = int(np.argmin(np.abs(d["psi_rad"] - phi)))
                if abs(d["psi_rad"][j] - phi) > EPS:
                    result.append(None)
                    continue
                ok = np.isfinite(d["z_mm"][j]) & np.isfinite(d["r_mm"][j])
                result.append(np.column_stack([d["r_mm"][j][ok], d["z_mm"][j][ok]]))
        return result, "saved_dense_forward", sha(saved)
    from hornlab_search.design.generators import _directional_sculpt_v2 as kernel

    digest = case.get("implementation_sha256")
    if not digest or not kernel.implementation_digest().startswith(digest):
        return [None] * len(output_angles), "dense_reference_unavailable", None
    spec = case["resolved_spec"]
    if spec.get("return", {}).get("native"):
        rows = []
        for phi in output_angles:
            _, z, r = kernel._rosse_dense(kernel.row_params(spec["laws"], phi, spec["r0"]))
            rows.append(np.column_stack([r, z]))
        return rows, "v2_native_dense_replay", kernel.implementation_digest()

    # The front plane "max" is defined on the original angular grid.
    _, _, info, _ = kernel.build_rows(spec, spec["r0"])
    if spec.get("front_plane") == "max":
        spec = dict(spec, front_plane=info[0]["join_z_mm"])
    replay = dict(spec, n_phi=len(output_angles))
    _, _, records, _ = kernel.build_rows(replay, spec["r0"])
    full = []
    for record in records:
        z, r = record["dense_forward"]
        theta = kernel._wall_angle(z, r)
        curvature = np.gradient(np.radians(theta), kernel._arc(z, r))
        ret = spec["return"]
        zr, rr, _ = kernel.return_arc(z[-1], r[-1], theta[-1], float(np.mean(curvature[-15:])),
                                     record["rho_mm"], ret.get("end_deg", 200.), ret.get("blend_mm", 12.))
        full.append(np.column_stack([np.r_[r, rr[1:]], np.r_[z, zr[1:]]]))
    return full, "v2_dense_replay_forward_and_return", kernel.implementation_digest()


def references(inner, outer):
    # The rear cap itself is not the source; this reference only serves to
    # separate the rear closure from the two wall sheets near the throat.
    return {"inner": segments(inner), "outer": segments(outer),
            "rim": np.array([[inner[-1], outer[-1]]]),
            "rear": np.array([[inner[0], outer[0]], [outer[0], [0.0, outer[0, 1]]]])}


def classify_section(section, ref):
    labels = classify(np.column_stack([distance(section.mean(1), v) for v in ref.values()]), list(ref))
    return labels


def radial_samples(lines, z, *, min_hit=False):
    """Intersections with axial stations. Multiple hits are explicitly counted."""
    a, b = lines[:, 0], lines[:, 1]
    dz = b[:, 1] - a[:, 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        fraction = (z[:, None] - a[None, :, 1]) / dz
    # Half-open intersections prevent duplicate hits at ordinary vertices.
    lo = np.minimum(a[:, 1], b[:, 1])
    hi = np.maximum(a[:, 1], b[:, 1])
    valid = np.isfinite(fraction) & (z[:, None] >= lo) & (z[:, None] < hi)
    with np.errstate(invalid="ignore"):
        radius = np.where(valid, a[None, :, 0] + fraction * (b[:, 0] - a[:, 0]), np.inf)
    count = valid.sum(1)
    rr = radius.min(1, initial=np.inf)
    rr[(count == 0) | ((not min_hit) & (count > 1))] = np.nan
    return rr, count


def summarize(error, locations, *, signed=False):
    ok = np.isfinite(error)
    if not ok.any():
        return {"n": 0}
    es, loc = error[ok], locations[ok]
    imax = np.argmax(np.abs(es))
    result = {"n": len(es), "rms_mm": float(np.sqrt(np.mean(es ** 2))),
              "p95_abs_mm": float(np.quantile(np.abs(es), 0.95)),
              "max_abs_mm": float(abs(es[imax])),
              "worst_at": dict(zip(("psi_deg", "radius_mm", "z_mm"), loc[imax].tolist()))}
    if signed:
        result.update(min_mm=float(es.min()), max_mm=float(es.max()), bias_mm=float(es.mean()))
    return result


def points_with_angle(points, psi):
    return np.column_stack([np.full(len(points), np.degrees(psi)), points])


def add_distance(out, key, points, lines, phi, keep=None):
    err = distance(points, lines)
    if keep is not None:
        err, points = err[keep], points[keep]
    out.setdefault(key, []).append((err, points_with_angle(points, phi)))


def aggregate(data):
    return {key: summarize(np.concatenate([v[0] for v in rows]),
                           np.concatenate([v[1] for v in rows]))
            for key, rows in data.items()}


def dense_cloud(grid):
    # Densify both coordinates of the emitted structured grid for centroid
    # region identity only. Distances and sectional clearance use segments.
    shape = grid.shape[:2]
    i, j = np.meshgrid(np.linspace(0, shape[0]-1, (shape[0]-1)*6+1),
                       np.linspace(0, shape[1]-1, (shape[1]-1)*3+1), indexing="ij")
    return np.column_stack([map_coordinates(grid[..., k], (i, j), order=1).ravel()
                            for k in range(3)])


def stats_edges(triangles, labels):
    edge = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2)
    high = edge.max(axis=1)
    reports = {}
    for region in np.unique(labels):
        e = high[labels == region]
        q = np.quantile(e, [0.5, 0.95, 1.0])
        reports[region] = {"triangles": len(e), "p50_p95_max_longest_edge_mm": q.tolist(),
                           "epw_from_longest_edge_8_12_16khz": (343000 / np.array([8000,12000,16000]) / q[-1]).tolist()}
    return reports


def wall_triangle_labels(wall, inner, outer, join):
    centers = wall.mean(1)
    centers[:, 1] = np.abs(centers[:, 1])
    centers[:, 0] = np.abs(centers[:, 0])
    a = cKDTree(dense_cloud(inner))
    b = cKDTree(dense_cloud(outer))
    rim = np.stack([np.linspace(i, o, 17) for i, o in zip(inner[:, -1], outer[:, -1])])
    rear = np.stack([np.concatenate([np.linspace([0, 0, o[2]], o, 101),
                                     np.linspace(o, i, 21)[1:]])
                     for i, o in zip(inner[:, 0], outer[:, 0])])
    names = ["inner", "outer", "rim_closure", "rear"]
    d = np.column_stack([tree.query(centers)[0]
                         for tree in (a, b, cKDTree(dense_cloud(rim)), cKDTree(dense_cloud(rear)))])
    labels = classify(d, names)
    if join is not None:
        # Label return along the inner wall by closest regular-grid station.
        ix = a.query(centers)[1] % ((inner.shape[1] - 1) * 3 + 1)
        labels[(labels == "inner") & (ix > join * 3)] = "inner_return"
    return labels


def topology(points, tri, symmetry_axes):
    e = np.reshape(tri[:, [[0, 1], [1, 2], [2, 0]]], (-1, 2))
    undirected, ids, counts = np.unique(np.sort(e, axis=1), axis=0, return_inverse=True, return_counts=True)
    direction = np.bincount(ids, weights=np.where(e[:, 0] < e[:, 1], 1, -1))
    boundary = points[undirected[counts == 1]]
    on_plane = np.zeros(len(boundary), bool)
    for axis in symmetry_axes:
        on_plane |= (np.abs(boundary[..., axis]) < EPS).all(1)
    area2 = np.linalg.norm(np.cross(points[tri[:, 1]] - points[tri[:, 0]],
                                    points[tri[:, 2]] - points[tri[:, 0]]), axis=1)
    return {"boundary_edges": len(boundary), "boundary_edges_off_symmetry": int((~on_plane).sum()),
            "orientation_conflicts": int(((counts == 2) & (direction != 0)).sum()),
            "non_manifold_edges": int((counts > 2).sum()), "degenerate_triangles": int((area2 < EPS).sum())}


def geometry_metrics(radii, angles, z):
    area_ok = np.isfinite(radii).all(axis=0)
    area = np.full(len(z), np.nan)
    area[area_ok] = 2.0 * np.trapezoid(radii[:, area_ok] ** 2, angles, axis=0)
    if not np.isfinite(radii).any():
        raise ValueError("no finite forward radius samples")
    a, i = np.unravel_index(np.nanargmin(radii), radii.shape)
    j = np.nanargmin(area) if area_ok.any() else None
    return {"waist_radius_mm": float(radii[a, i]), "waist_z_mm": float(z[i]),
            "waist_psi_deg": float(np.degrees(angles[a])),
            "min_area_mm2": float(area[j]) if j is not None else None,
            "min_area_z_mm": float(z[j]) if j is not None else None,
            "area_sections_complete": int(area_ok.sum()), "area_sections_attempted": len(z)}

def seam_profile(dense, join_point):
    """One-sided tangent and curvature at an actual saved analytic seam."""
    j = int(np.argmin(np.linalg.norm(dense - join_point, axis=1)))
    if j < 5 or j + 5 >= len(dense) or np.linalg.norm(dense[j]-join_point) > 1e-4:
        return None
    measurements = []
    for subset in (dense[j-5:j+1], dense[j:j+6]):
        s = np.r_[0., np.cumsum(np.linalg.norm(np.diff(subset, axis=0), axis=1))]
        s -= s[-1] if np.array_equal(subset[-1], dense[j]) else 0.
        dr, dz = [np.polynomial.polynomial.polyfit(s, c, 3) for c in subset.T]
        angle = np.degrees(np.arctan2(dr[1], dz[1]))
        curvature = 2.0 * (dz[1]*dr[2] - dr[1]*dz[2]) / np.hypot(dr[1], dz[1])**3
        measurements.append([float(angle), float(curvature)])
    return {"core_tangent_curvature": measurements[0], "return_tangent_curvature": measurements[1],
            "jump_deg_invmm": (np.array(measurements[1]) - measurements[0]).tolist()}


def section_clearance(inner, outer):
    """Section endpoints to the opposite piecewise-linear sheet (mm).

    This is the segment minimum for nonintersecting cuts, and becomes an
    upper bound if crossings occur between segment endpoints.
    """
    if not len(inner) or not len(outer):
        return None
    ia, ib = inner[:, 0], inner[:, 1]
    oa, ob = outer[:, 0], outer[:, 1]

    def side(p, a, b):
        return ((b-a)[..., 0] * (p-a)[..., 1] - (b-a)[..., 1] * (p-a)[..., 0])

    u = side(ia[:, None], oa, ob) * side(ib[:, None], oa, ob)
    v = side(oa, ia[:, None], ib[:, None]) * side(ob, ia[:, None], ib[:, None])
    crossings = int(((u < -EPS) & (v < -EPS)).sum())
    d = min(distance(inner.reshape(-1, 2), outer).min(), distance(outer.reshape(-1, 2), inner).min())
    return {"min_section_gap_mm": float(d if not crossings else 0.), "proper_crossings": crossings}


def analyze(directory, angles_count, step_mm):
    case_path = directory / "case.json"
    rows_path = directory / "rows.npz"
    mesh_path = directory / "mesh" / "mesh.msh"
    case = json.loads(case_path.read_text(encoding="utf-8-sig"))
    with np.load(rows_path) as d:
        inner, outer = d["inner"], d["outer"]
    phis = np.arctan2(inner[:, 0, 1], inner[:, 0, 0])
    input_spec = case.get("resolved_spec", {})
    native = input_spec.get("return", {}).get("native")
    join = case.get("core_join_station", input_spec.get("n_core") if not native else None)
    if join is not None:
        if not 0 < join < inner.shape[1] - 1:
            raise ValueError(f"invalid core join station {join}")
        for rec in case.get("rows_info", []):
            cut = profile(inner, phis, np.radians(rec["psi_deg"]))
            if not np.allclose(cut[join], [rec["join_r_mm"], rec["join_z_mm"]], atol=1e-5, rtol=0):
                raise ValueError("recorded core join coordinates disagree with saved grid")
    model_end = "core_join" if join is not None else "native_or_historical_max_depth"
    forward_idx = join if join is not None else np.argmax(inner[..., 2], axis=1)
    max_z = float(np.min(inner[np.arange(len(phis)), forward_idx, 2]))
    desc = case["descriptors"]
    r0 = desc["r0_mm"]
    actual_mesh_sha = sha(mesh_path)
    if not actual_mesh_sha.startswith(case.get("mesh_sha16") or actual_mesh_sha):
        raise ValueError("saved mesh hash disagrees with case manifest")
    mesh = meshio.read(mesh_path)
    tri = mesh.cells_dict["triangle"]
    tags = mesh.cell_data_dict["gmsh:physical"]["triangle"]
    xyz = 1000 * mesh.points
    wall = xyz[tri[tags == WALL_TAG]]
    source = xyz[tri[tags == SOURCE_TAG]]
    if not len(source) or not len(wall):
        raise ValueError("mesh lacks source or wall physical tag")
    symmetry_axes = [axis for axis in (0, 1) if xyz[:, axis].min() >= -EPS]
    if not symmetry_axes or xyz[:, 0].min() < -EPS:
        raise ValueError("expected a quarter or x-positive half model")
    region = wall_triangle_labels(wall, inner, outer, join)
    labels = np.r_[region, np.full(len(source), "source")]
    edge_report = stats_edges(np.concatenate([wall, source]), labels)
    local = np.isin(region, ("inner", "inner_return")) & (wall.mean(1)[:, 2] < 8 * r0)
    edge_report.update(stats_edges(wall[local], np.full(local.sum(), "inner_z_lt_4d")))
    angles = np.linspace(0., np.pi / 2, angles_count)
    # Dense waist resolution where needed, plus full-depth signed profile.
    z = np.unique(np.r_[np.arange(.5, min(4*r0, max_z), .15),
                        np.arange(min(4*r0, max_z), max_z, .50)])
    dense, model_source, model_sha = row_reference(directory, case, angles)
    model_rows, grid_rows, mesh_rows, per_angle, clouds = [], [], [], {}, {}
    sampled_waist = np.inf
    for phi, dr in zip(angles, dense):
        ig, og = profile(inner, phis, phi), profile(outer, phis, phi)
        sec = plane_segments(wall, phi)
        ref = references(ig, og)
        kinds = classify_section(sec, ref)
        ms = sec[kinds == "inner"]
        branch_idx = join if join is not None else int(np.argmax(ig[:, 1]))
        gf = ig[:branch_idx+1]
        dr = np.empty((0, 2)) if dr is None else dr
        dense_idx = (int(np.argmin(np.linalg.norm(dr - gf[-1], axis=1))) if join is not None
                     else (int(np.argmax(dr[:, 1])) if len(dr) else 0)) if len(dr) else 0
        df = dr[:dense_idx+1]
        if len(df):
            sampled_waist = min(sampled_waist, float(df[:, 0].min()))
        core = segments(gf)
        rt = segments(ig[branch_idx:])
        body = sample_segments(core, step_mm)
        all_mesh_samples = sample_segments(ms, step_mm)
        on_forward = distance(all_mesh_samples, core) <= distance(all_mesh_samples, rt)
        m_samples = all_mesh_samples[on_forward]
        local_cloud = {}
        add_distance(local_cloud, "grid_to_mesh_forward", body, ms, phi)
        add_distance(local_cloud, "grid_to_mesh_within_4d", body, ms, phi, body[:, 1] < 8*r0)
        add_distance(local_cloud, "mesh_to_grid_forward", m_samples, core, phi)
        if join is not None:
            return_samples = all_mesh_samples[~on_forward]
            add_distance(local_cloud, "grid_to_mesh_return", sample_segments(rt, step_mm), ms, phi)
            add_distance(local_cloud, "mesh_to_grid_return", return_samples, rt, phi)
        if len(df) > 1:
            ab = df[::2]
            add_distance(local_cloud, "dense_to_grid_forward", ab, core, phi)
            add_distance(local_cloud, "dense_to_mesh_forward", ab, ms, phi)
            add_distance(local_cloud, "mesh_to_dense_forward", m_samples, segments(df), phi)
            if join is not None and len(dr) > dense_idx+2:
                ar = dr[dense_idx::4]
                add_distance(local_cloud, "dense_to_grid_return", ar, rt, phi)
                add_distance(local_cloud, "dense_to_mesh_return", ar, ms, phi)
                add_distance(local_cloud, "mesh_to_dense_return", return_samples, segments(dr[dense_idx:]), phi)
        for key, values in local_cloud.items():
            clouds.setdefault(key, []).extend(values)
        gm, _ = radial_samples(core, z)
        mm, count = radial_samples(ms, z, min_hit=True)
        dm, _ = radial_samples(segments(df), z)
        grid_rows.append(gm)
        mesh_rows.append(mm)
        model_rows.append(dm)
        cuts = {"section_segments": {kind: int(sum(kinds == kind)) for kind in np.unique(kinds)},
                "mesh_missing_radius_count": int((count == 0).sum()),
                "mesh_multiple_radius_count": int((count > 1).sum()),
                "mesh_minus_grid_signed_radial": summarize(mm-gm,
                    points_with_angle(np.c_[gm, z], phi), signed=True),
                "classified_shell_clearance": section_clearance(ms, sec[kinds == "outer"]),
                "distance": aggregate(local_cloud)}
        if join is not None and len(dr):
            cuts["dense_seam"] = seam_profile(dr, ig[join])
        if any(abs(np.degrees(phi) - x) < EPS for x in (0., 22.5, 45., 67.5, 90.)):
            # Apply the original method's parallel plane offsets, then compare
            # radii projected into the central plane at equal axial positions.
            offset = .25 if phi == 0.0 else (-.25 if abs(phi-np.pi/2) < EPS else .05)
            os = plane_segments(wall, phi, offset=offset)
            os = os[classify_section(os, ref) == "inner"]
            om, _ = radial_samples(os, z, min_hit=True)
            cuts["uncorrected_offset_minus_exact_radius"] = summarize(
                om-mm, points_with_angle(np.c_[mm, z], phi), signed=True)
            cuts["offset_mm"] = offset
        per_angle[f"{np.degrees(phi):.6f}"] = cuts
    m_radius, g_radius, d_radius = map(np.asarray, (mesh_rows, grid_rows, model_rows))
    grid_metrics = geometry_metrics(g_radius, angles, z)
    mesh_metrics = geometry_metrics(m_radius, angles, z)
    c = wall.mean(1)
    by_psi = np.degrees(np.arctan2(np.abs(c[:, 1]), np.abs(c[:, 0])))
    near_waist = (np.isin(region, ("inner", "inner_return"))
                  & (abs(c[:, 2] - mesh_metrics["waist_z_mm"]) < max(5., .3*r0))
                  & (abs(by_psi - mesh_metrics["waist_psi_deg"]) < 20.))
    if near_waist.any():
        zoned = stats_edges(wall[near_waist], np.full(near_waist.sum(), "inner_near_waist"))
        metrics = zoned["inner_near_waist"]
        metrics["min_diametral_chord_over_longest_edge"] = (
            2 * mesh_metrics["waist_radius_mm"] / metrics["p50_p95_max_longest_edge_mm"][-1])
        edge_report.update(zoned)
    totals = aggregate(clouds)
    signed_points = np.column_stack([np.repeat(np.degrees(angles), len(z)), g_radius.ravel(),
                                    np.tile(z, len(angles))])
    src = throat_shape(mesh_path)
    fit, reason = fits_exit(src, r0 * 2)
    cross = np.cross(source[:, 1]-source[:, 0], source[:, 2]-source[:, 0])
    meta_path = directory / case.get("mesh_sidecar", "mesh/mesh_meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig")) if meta_path.exists() else {}
    aperture_idx = np.argmax(inner[..., 2], axis=1)
    nz = cross[:, 2] / np.linalg.norm(cross, axis=1)
    source_rows = {"geometry": src, "fit": fit, "fit_detail": reason,
                   "mesh_cap_z_mm": [float(source[..., 2].min()), float(source[..., 2].max())],
                   "normal_z_signed_range": [float(nz.min()), float(nz.max())]}
    output = {"mesh_sha256": actual_mesh_sha, "casespec_sha256": sha(case_path), "rows_sha256": sha(rows_path),
              "model_source": model_source, "model_sha256": model_sha, "core_join_station": join,
              "forward_end_class": model_end, "maximum_depth_aperture_z_mm": inner[np.arange(len(phis)), aperture_idx, 2].tolist(),
              "mesh_fidelity_inputs": {key: case.get(key) for key in
                                    ("mesh_epw", "mesh_f_max_hz", "throat_res_scale", "throat_res_refused")},
              "mesh_source": source_rows, "topology": topology(xyz, tri, symmetry_axes),
              "mesh_grid_metadata": meta.get("grid", {}).get("meta", {}),
              "geometry_metrics": {"emitted_grid": grid_metrics, "mesh": mesh_metrics,
                                   "dense_common_z": geometry_metrics(d_radius, angles, z)
                                   if np.isfinite(d_radius).any() else None,
                                   "dense_waist_sample_min_mm": float(sampled_waist) if np.isfinite(sampled_waist) else None},
              "mesh_minus_grid_signed_radial": summarize((m_radius-g_radius).ravel(), signed_points, signed=True),
              "signed_radial_map": {"psi_deg": np.degrees(angles).tolist(), "z_mm": z.tolist(),
                                    "mesh_minus_grid_mm": [[float(x) if np.isfinite(x) else None for x in row]
                                                           for row in m_radius-g_radius]},
              "distance": totals, "per_meridian": per_angle, "longest_edge_stats": edge_report}
    return output


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bank", type=Path)
    ap.add_argument("--only", nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--angles", type=int, default=17)
    ap.add_argument("--step-mm", type=float, default=.35)
    args = ap.parse_args()
    if args.angles < 5 or (args.angles - 1) % 4 or not args.step_mm > 0:
        ap.error("--angles must be 4k+1 and --step-mm must be positive")
    if args.out.exists():
        ap.error("output already exists; use a new evidence identity")
    output = {"method": "exact planar wall intersections, geometric wall class; bidirectional within slices",
              "units": "mm", "semantics": "grid, optional dense reference, and triangulation; no standalone spline stage",
              "angles": args.angles, "sample_step_mm": args.step_mm, "bank": str(args.bank), "cases": {}}
    failed = False
    for cid in args.only:
        try:
            result = analyze(args.bank / cid, args.angles, args.step_mm)
            output["cases"][cid] = result
            dist = result["distance"]
            w = result["geometry_metrics"]
            print(f"{cid}: forward grid->mesh max {dist['grid_to_mesh_forward'].get('max_abs_mm', float('nan')):.4f} mm; "
                  f"near 4d {dist['grid_to_mesh_within_4d'].get('max_abs_mm', float('nan')):.4f} mm; "
                  f"return {dist.get('grid_to_mesh_return', {}).get('max_abs_mm', float('nan')):.4f} mm; "
                  f"waist mesh {w['mesh']['waist_radius_mm']:.4f} vs grid {w['emitted_grid']['waist_radius_mm']:.4f} mm; "
                  f"source fit {result['mesh_source']['fit']}; topology {result['topology']}", flush=True)
        except (OSError, KeyError, ValueError) as exc:
            failed = True
            output["cases"][cid] = {"error": f"{type(exc).__name__}: {exc}"}
            print(f"{cid}: {output['cases'][cid]['error']}", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, indent=1, allow_nan=False)
        stream.write("\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())


