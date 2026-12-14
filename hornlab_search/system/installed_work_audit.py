"""Read-only diagnostic of stored installed-source work and sphere radiation.

The surface matrix is provisional: stored receiver pressure is an area mean, not
an axial-profile-weighted force. No passivity or physical validation is implied.

Cohort provenance (B1, 2026-12-14).
----------------------------------
The plan's section 10 figures -- 49 non-repeat installed cases, 2,499
case-frequency matrices, 305 negative minimum surface eigenvalues -- are
reproducible only for the stored v2 choice set pinned in
``V2_NON_REPEAT_COHORT`` below, not for every case in the tree.  An unfiltered
audit of ``system_runs`` covers, on 2026-12-14, 64 solved stored cases and 3,264
matrices of which 401 are negative, with median Frobenius discrepancy 9.652 %
(p95 16.099 %), projected-area 0.883 % (p95 2.745 %), maximum radiation Gram
condition 4.34e6 against 162.14 for the provisional work matrix, and maximum
complex64 surface change 6.818e-8.  Those whole-tree numbers are a current-tree
value; they are not the section 10 cohort and must not be substituted for it.

The 49-case cohort is 22 EPW6 cases (``system_runs/two_way_library``) plus 27
EPW8 cases (23 from ``system_runs/campaign_home_2026-12-11_epw8`` and four from
``system_runs/home_next_2026-12-09_epw8``).  It is the case list enumerated by
``docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2`` (49 non-repeat
entries plus one excluded repeat) and it matches the S2 v2 readout, which
records "EPW6 22, EPW8 27, repeat 1 (excluded)" and 42 FAIL + 7 SCREEN_ONLY =
49 cases.  Cohort membership is not carried by ``case.json``: the nearest
markers are the stale ``elements_per_wavelength: 6.0`` on the EPW8
``home_next`` cases (``horn_epw: 8.0`` is authoritative) and the pose flags,
which are set on all 38 staged campaign cases and are therefore not a cohort
key.  The cohort is pinned as an explicit list for that reason.
"""
from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path

import numpy as np

from hornlab_search.metrics.acoustic_v2 import sphere_weights
from hornlab_search.constants import RHO_AIR, C_AIR
from hornlab_search.system.speaker_solve import read_mesh


# Non-repeat v2 choice set, checkout-relative. Derived from the stored
# ``docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2`` enumeration
# (EPW6 22 + EPW8 27 = 49) and cross-checked against the S2 v2 readout's
# directory-based cohort counts. Membership cannot be recomputed from
# ``case.json`` alone; see the module docstring. The order here is
# documentation only; ``test_v2_cohort_manifest_is_pinned`` compares it against
# the tracked manifest as a multiset so the check is platform independent.
V2_NON_REPEAT_EPW6 = (
    "system_runs/two_way_library/cases/FAV-001__10in",
    "system_runs/two_way_library/cases/FAV-001__12in",
    "system_runs/two_way_library/cases/FAV-002__10in",
    "system_runs/two_way_library/cases/FAV-002__12in",
    "system_runs/two_way_library/cases/FAV-003__10in",
    "system_runs/two_way_library/cases/FAV-003__12in",
    "system_runs/two_way_library/cases/FAV-004__10in",
    "system_runs/two_way_library/cases/FAV-004__12in",
    "system_runs/two_way_library/cases/FAV-005__10in",
    "system_runs/two_way_library/cases/FAV-005__12in",
    "system_runs/two_way_library/cases/FAV-006__10in",
    "system_runs/two_way_library/cases/FAV-006__12in",
    "system_runs/two_way_library/cases/FAV-007__10in",
    "system_runs/two_way_library/cases/FAV-007__12in",
    "system_runs/two_way_library/cases/FAV-008__10in",
    "system_runs/two_way_library/cases/FAV-008__12in",
    "system_runs/two_way_library/cases/FAV-009__10in",
    "system_runs/two_way_library/cases/FAV-009__12in",
    "system_runs/two_way_library/cases/FAV-010__10in",
    "system_runs/two_way_library/cases/FAV-010__12in",
    "system_runs/two_way_library/cases/FAV-011__10in",
    "system_runs/two_way_library/cases/FAV-011__12in",
)
V2_NON_REPEAT_EPW8 = (
    "system_runs/campaign_home_2026-12-11_epw8/cases/0523bad3409d__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/05fe12484ab9__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/4086770a3c43__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/5f97d52b0b2d__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/7b8c0a55d1f3__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/8cebebf89fe7__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/9398657f75fe__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-420__10in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-420__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__10in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in__pose_x0_y50",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in__pose_x100_y0",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in__pose_x25_y0",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in__pose_x50_y0",
    "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-500__12in__pose_x50_y50",
    "system_runs/campaign_home_2026-12-11_epw8/cases/W1-2__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/W1-3__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/a6b3a35c9367__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/c0c68e441525__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/d18619ed243c__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/e3225da2241d__12in",
    "system_runs/campaign_home_2026-12-11_epw8/cases/ffef21b39989__12in",
    "system_runs/home_next_2026-12-09_epw8/cases/HOME-A__10in",
    "system_runs/home_next_2026-12-09_epw8/cases/HOME-A__12in",
    "system_runs/home_next_2026-12-09_epw8/cases/HOME-B__10in",
    "system_runs/home_next_2026-12-09_epw8/cases/HOME-B__12in",
)
# Re-solve of LEAD-500__12in, excluded from the cohort statistics as a repeat.
V2_EXCLUDED_REPEAT = ("system_runs/sys_block_2026-12-11/repeat/cases/LEAD-500__12in",)
V2_NON_REPEAT_COHORT = V2_NON_REPEAT_EPW6 + V2_NON_REPEAT_EPW8
COHORTS = {"v2": V2_NON_REPEAT_COHORT}


def cohort_paths(root, name="v2"):
    """Resolve a pinned cohort under ``root``; membership is never inferred."""
    return [Path(root) / relative for relative in COHORTS[name]]


def mesh_tag_areas(path, tags):
    """Source-tag triangle surface and signed axial projected areas, m²."""
    try:
        points, triangles, physical_tags = read_mesh(Path(path))
    except SystemExit as exc:
        # meshio terminates on some unreadable inputs; report unavailable instead.
        raise ValueError("mesh reader refused the file") from exc
    if (points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all()
            or triangles.ndim != 2 or triangles.shape[1] != 3
            or len(physical_tags) != len(triangles)
            or np.any(triangles < 0) or np.any(triangles >= len(points))):
        raise ValueError("invalid tagged triangle mesh")
    cross = np.cross(points[triangles[:, 1]] - points[triangles[:, 0]],
                     points[triangles[:, 2]] - points[triangles[:, 0]]) / 2
    areas = np.linalg.norm(cross, axis=1)
    if not np.isfinite(areas).all() or np.any(areas <= 0):
        raise ValueError("mesh has nonfinite or degenerate triangles")
    out = {}
    for tag in tags:
        selected = physical_tags == int(tag)
        if not np.any(selected):
            raise ValueError("mesh missing source triangles")
        surface = float(areas[selected].sum())
        projected = float(cross[selected, 2].sum())
        out[str(int(tag))] = {"surface_m2": surface, "signed_projected_m2": projected,
                              "surface_vs_signed_projection_relative": (surface - projected) / surface,
                              "triangles": int(selected.sum())}
    return out


def grid_weights(dirs, layout):
    """Validate full theta-major sphere and uniform azimuth before quadrature."""
    d = np.asarray(dirs, dtype=float)
    if d.ndim != 2 or d.shape[1] != 3 or not np.isfinite(d).all():
        raise ValueError("invalid balloon directions")
    if not all(x in str(layout).lower() for x in ("theta-major", "not equal-area", "sin(theta)")):
        raise ValueError("missing declared sphere layout")
    if not np.allclose(np.linalg.norm(d, axis=1), 1, atol=1e-6, rtol=0):
        raise ValueError("sphere directions must be unit vectors")
    theta = np.arccos(np.clip(d[:, 2], -1, 1))
    nt = len(np.unique(np.round(theta, 7)))
    if nt < 3 or len(d) % nt:
        raise ValueError("invalid theta grid")
    np_ = len(d) // nt
    if np_ < 3 or not np.allclose(theta, np.repeat(np.linspace(0, np.pi, nt), np_), atol=1e-6, rtol=0):
        raise ValueError("not a complete theta-major sphere")
    phi = np.unwrap(np.arctan2(d.reshape(nt, np_, 3)[1:-1, :, 1], d.reshape(nt, np_, 3)[1:-1, :, 0]), axis=1)
    if not np.allclose(np.diff(phi, axis=1), 2 * np.pi / np_, atol=1e-6, rtol=0):
        raise ValueError("azimuth spacing invalid")
    return sphere_weights((nt, np_))


def work_matrices(freq, impedance, balloon, areas, weights, distance, *, rho=RHO_AIR, c=C_AIR):
    """Matrices for unit RMS axial velocities; returned surface is provisional.

    Inputs are stored unit-acceleration phasors with exp(-iÏ‰t), receiver i,
    source j; convert both to exp(+iÏ‰t) unit-velocity via conj(-iÏ‰ x).
    Sphere integration uses far-field intensity approximation, not near-field flux.
    """
    f = np.asarray(freq, dtype=float); a = np.asarray(areas, dtype=float)
    z = np.asarray(impedance); p = np.asarray(balloon); w = np.asarray(weights, dtype=float)
    if not np.iscomplexobj(z) or not np.iscomplexobj(p):
        raise ValueError("impedance and sphere pressure must be complex")
    if f.ndim != 1 or not len(f) or not np.isfinite(f).all() or np.any(f <= 0) or np.any(np.diff(f) <= 0):
        raise ValueError("frequencies must be positive, finite, ascending")
    if a.ndim != 1 or not np.isfinite(a).all() or np.any(a <= 0):
        raise ValueError("areas must be positive and finite")
    if z.shape != (len(f), len(a), len(a)) or p.ndim != 3 or p.shape[:2] != (len(f), len(a)) or w.shape != (p.shape[2],):
        raise ValueError("incompatible matrix or field shapes")
    if not np.isfinite(z).all() or not np.isfinite(p).all() or not np.isfinite(w).all() or np.any(w < 0) or not np.isclose(w.sum(), 1):
        raise ValueError("nonfinite data or invalid sphere weights")
    if not all(np.isfinite(x) and x > 0 for x in (distance, rho, c)):
        raise ValueError("invalid radius or medium")
    z = z.astype(np.complex128); p = p.astype(np.complex128)
    factor = (-1j * 2 * np.pi * f)
    zv = np.conj(z * factor[:, None, None])
    pv = np.conj(p * factor[:, None, None])
    # Stored means are not generalized axial forces on curved surfaces.
    provisional = a[None, :, None] * zv
    surface = (provisional + provisional.conj().transpose(0, 2, 1)) / 2
    radiation = np.einsum("fip,fjp,p->fij", pv.conj(), pv, w) * (4 * np.pi * distance**2 / (rho * c))
    if not all(np.isfinite(x).all() for x in (provisional, surface, radiation)):
        raise ValueError("nonfinite derived work matrices")
    return provisional, surface, radiation


def _relative_norm(numerator, denominator):
    """Per-frequency Frobenius ratios, with undefined zero/nonfinite norms explicit."""
    result = []
    for n, d in zip(numerator, denominator):
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            top = float(np.linalg.norm(n)); bottom = float(np.linalg.norm(d))
            ratio = top / bottom if bottom > 0 else float("nan")
        result.append(ratio if np.isfinite(ratio) else None)
    return result


def _conditions(matrices):
    result = []
    for matrix in matrices:
        try:
            value = float(np.linalg.cond(matrix)) if np.isfinite(matrix).all() else float("nan")
        except np.linalg.LinAlgError:
            value = float("nan")
        result.append(value if np.isfinite(value) else None)
    return result


def audit_case(case_dir):
    path = Path(case_dir); case = json.loads((path / "case.json").read_text(encoding="utf-8"))
    if case.get("status") != "solved":
        raise ValueError("case not solved")
    meta = case.get("solver_meta") or {}
    if meta.get("source_motion") != "axial" or "unit axial ACCELERATION" not in str(case.get("drive", "")):
        raise ValueError("unproven source convention")
    with np.load(path / "fields.npz", allow_pickle=False) as data:
        freq = data["freqs_hz"]; tags = data["channel_tags"]; p = data["balloon_pressure"]; z = data["impedance"]
        dirs = data["balloon_dirs"]; precision = {"impedance": str(z.dtype), "balloon_pressure": str(p.dtype)}
        if tags.ndim != 1 or tags.dtype.kind not in "iu" or not len(tags) or len(set(map(int, tags))) != len(tags):
            raise ValueError("invalid or repeated channel tags")
        if type(case.get("frequencies")) is not int or case["frequencies"] != len(freq):
            raise ValueError("case frequency count mismatch")
        areas = np.array([case["tag_areas_m2"][str(int(t))] for t in tags], dtype=float)
        weights = grid_weights(dirs, meta.get("balloon_layout"))
        mesh_path = path / "mesh.msh"
        expected_sha = (case.get("mesh") or {}).get("sha256")
        actual_sha = hashlib.sha256(mesh_path.read_bytes()).hexdigest()
        if not expected_sha or expected_sha != actual_sha:
            raise ValueError("mesh identity missing or mismatched")
        geom = mesh_tag_areas(mesh_path, tags)
        for tag, area in zip(tags, areas):
            entry = geom[str(int(tag))]
            entry["recorded_to_mesh_area_ratio"] = float(area / entry["surface_m2"])
            entry["recorded_vs_mesh_relative"] = float((area - entry["surface_m2"]) / entry["surface_m2"])
        raw, surf, rad = work_matrices(freq, z, p, areas, weights, float(case["distance_m"]))
        # Round stored data to complex64 and back before double arithmetic. This
        # measures an additional storage quantization, not error already present.
        with np.errstate(over="ignore", invalid="ignore"):
            z_round = z.astype(np.complex64).astype(np.complex128)
            p_round = p.astype(np.complex64).astype(np.complex128)
        try:
            _, surf_q, rad_q = work_matrices(freq, z_round, p_round, areas, weights, float(case["distance_m"]))
            quant_surface = _relative_norm(surf_q - surf, rad)
            quant_radiation = _relative_norm(rad_q - rad, rad)
        except ValueError:
            quant_surface = quant_radiation = [None] * len(freq)
        projected = np.array([geom[str(int(t))]["signed_projected_m2"] for t in tags])
        projected_raw = raw * (projected / areas)[None, :, None]
        projected_surface = (projected_raw + projected_raw.conj().transpose(0, 2, 1)) / 2
    discrepancy = _relative_norm(surf - rad, rad)
    eig = np.linalg.eigvalsh(surf)
    skew = _relative_norm(raw - raw.transpose(0, 2, 1), raw)
    projection_change = _relative_norm(projected_surface - surf, rad)
    projection_discrepancy = _relative_norm(projected_surface - rad, rad)
    return {"case": str(path), "status": "diagnostic_only", "tags": list(map(int, tags)), "n_frequencies": len(freq),
            "precision": precision, "mesh_sha256": actual_sha, "medium_assumption": {"rho_kg_m3": RHO_AIR, "c_m_s": C_AIR}, "areas": geom, "recorded_areas_m2": dict(zip(map(str, tags), areas.tolist())),
            "frequencies_hz": freq.tolist(), "minimum_surface_eigenvalue": eig[:, 0].tolist(),
            "surface_relative_skew": skew, "radiation_relative_discrepancy": discrepancy,
            "raw_work_condition": _conditions(raw), "radiation_condition": _conditions(rad),
            "quantization_surface_change_over_radiation": quant_surface,
            "quantization_radiation_change_over_radiation": quant_radiation,
            "projection_surface_change_over_radiation": projection_change,
            "projection_radiation_relative_discrepancy": projection_discrepancy,
            "limitations": ["area-mean receiver pressure is not axial weighted work", "sphere power uses far-field approximation and sampled quadrature", "RMS velocity basis; peak power is half", "mesh symmetry multiplier and source winding require independent verification", "loss, source-weighted receiver work and near-field flux unavailable", "medium values assumed, not proven by case metadata", "projection substitution is sensitivity only, not weighted receiver work or a correction", "quantization detects additional rounding only, not prior stored precision error", "raw and radiation conditions are matrix conditions, not system conditioning", "not a passivity or solver verdict"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", type=Path, nargs="?",
                    help="case directory or tree of cases; required unless --cohort is given")
    ap.add_argument("--cohort", choices=sorted(COHORTS),
                    help="pinned non-repeat case cohort to audit instead of a path")
    args = ap.parse_args(argv)
    if args.cohort:
        paths = cohort_paths(Path(__file__).resolve().parents[2], args.cohort)
    elif args.path is None:
        ap.error("a path or --cohort is required")
    elif (args.path / "case.json").is_file():
        paths = [args.path]
    else:
        paths = sorted(p.parent for p in args.path.rglob("case.json"))
    results = []
    for path in paths:
        try:
            results.append(audit_case(path))
        except (ValueError, OSError, KeyError, IndexError, TypeError, np.linalg.LinAlgError) as exc:
            results.append({"case": str(path), "status": "unavailable", "reason": str(exc)})
    payload = {"cases": results, "count": len(results), "diagnostic_only": True}
    s = json.dumps(payload, indent=2, allow_nan=False)
    print(s)
    return 0 if paths and all(x["status"] != "unavailable" for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
