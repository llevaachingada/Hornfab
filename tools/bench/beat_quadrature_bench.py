"""BEAT regular-quadrature bench (WP-S1, HF18K §13.4).  GPU measurement, no production change.

For one or more saved HF band meshes (the ``bands/<name>/`` directories written by
``tools/hf/hf_band_audit.py``) this tool:

* rebuilds the exact ``SolveSpec`` from ``band_meta.json``;
* takes the ``SolveConfig`` from ``BeatBackend.make_config(mesh, spec)`` and replaces ONLY
  ``quadrature_order`` (the library's own field, values 1/2/4);
* calls ``hornlab_beat_bem.solve_frequencies`` directly, per frequency on CUDA and in one call
  on CPU (the adapter's own grouping), recording the assembly/solve/field split from the
  library timings and the per-frequency native diagnostics;
* compares the HF18K §5.6 6M metrics against the order-4 reference (first-connected -6 dB width
  H/V, on-axis dB, balloon DI, normalized Re z, relative complex L2 on the cuts);
* records a far-pair geometric split and an explicitly-labelled aggregate entry-effect proxy.

Far-pair entry error: the installed public API returns no assembled matrix entries, so a true
per-entry quadrature error cannot be read here.  Pairs are classified geometrically (triangle
centroid distance > 4 x the larger triangle's mean edge) and the measured field difference to
order 4 is reported as the aggregate effect of changing the regular rule.  The block says so in
``method``/``limitation``; it is never presented as a matrix-entry measurement.

``--dry-run`` lists the bands/orders and writes ``bench_plan.json``; it never probes the device
and never calls the solver.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
TOOLS_HF = REPO_ROOT / "tools" / "hf"
if str(TOOLS_HF) not in sys.path:
    sys.path.insert(0, str(TOOLS_HF))

import research_env  # noqa: E402

from hornlab_search.constants import C_AIR, REF_P, RHO_AIR  # noqa: E402
from hornlab_search.mesh.build import read_msh_summary  # noqa: E402
from hornlab_search.mesh.sizing import SYMMETRY_PLANE  # noqa: E402
from hornlab_search.metrics.di import di_from_balloon, sin_theta_weights  # noqa: E402
from hornlab_search.metrics.polar import beamwidth_deg  # noqa: E402
from hornlab_search.types import MeshResult, ObservationSpec, SolveSpec  # noqa: E402

TOOL = "beat_quadrature_bench"
SCHEMA = "beat_quadrature_bench_v1"
SUPPORTED_ORDERS = (1, 2, 4)
REFERENCE_ORDER = 4
FAR_PAIR_EDGES = 4.0

#: HF18K §5.6 screening bars (per design/frequency).  Constants of the gate, not new thresholds.
MAX_ABS_BW_DEG = 2.0
MEDIAN_ABS_BW_DEG = 0.75
MAX_ABS_DI_DB = 0.3
MAX_ABS_ON_AXIS_DB = 0.5
MAX_ABS_RE_Z = 0.03
ON_AXIS_REL_MEDIAN_DB = 20.0


# ------------------------------------------------------------------ pure helpers


def parse_orders(text: str) -> list[int]:
    """Parse ``--orders``; require the order-4 reference and the library's supported set."""
    values = []
    for part in str(text).split(","):
        part = part.strip()
        if not part:
            continue
        try:
            order = int(part)
        except ValueError:
            raise ValueError(f"--orders entry {part!r} is not an integer") from None
        if order not in SUPPORTED_ORDERS:
            raise ValueError(
                f"--orders {order} is not one of the library's supported orders "
                f"{list(SUPPORTED_ORDERS)}")
        if order not in values:
            values.append(order)
    if not values:
        raise ValueError("--orders is empty")
    if REFERENCE_ORDER not in values:
        raise ValueError(f"--orders must include {REFERENCE_ORDER} (the reference)")
    return values


def _band_meta_paths(raw: str) -> list[Path]:
    """Expand ``--mesh-dir``: a design dir, a root of design dirs, or one band dir."""
    out: list[Path] = []
    for piece in str(raw).split(","):
        piece = piece.strip()
        if not piece:
            continue
        root = Path(piece).resolve()
        if not root.exists():
            raise FileNotFoundError(f"--mesh-dir {piece!r} does not exist")
        if (root / "band_meta.json").is_file() and (root / "mesh.msh").is_file():
            out.append(root / "band_meta.json")
            continue
        if (root / "bands").is_dir():
            out.extend(sorted((root / "bands").glob("*/band_meta.json")))
            continue
        out.extend(sorted(root.glob("*/bands/*/band_meta.json")))
    unique = []
    seen = set()
    for path in out:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            unique.append(path)
    if not unique:
        raise FileNotFoundError(
            f"--mesh-dir {raw!r} holds no bands/*/band_meta.json "
            "(run hf_band_audit.py first)")
    return unique


def load_band(meta_path: Path) -> dict:
    """Read one ``band_meta.json`` and rebuild its spec/mesh geometry (no solver)."""
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    spec_raw = meta.get("solve_spec")
    if not isinstance(spec_raw, dict):
        raise ValueError(f"{meta_path}: no solve_spec block (was it written by hf_band_audit?)")
    obs_raw = spec_raw.get("observation") or {}
    obs = ObservationSpec(
        distance_m=float(obs_raw["distance_m"]),
        angle_count=int(obs_raw["angle_count"]),
        balloon=bool(obs_raw["balloon"]),
        balloon_points=int(obs_raw["balloon_points"]),
    )
    spec = SolveSpec(
        mode=str(spec_raw["mode"]),
        freqs_hz=tuple(float(f) for f in spec_raw["freqs_hz"]),
        backend=str(spec_raw.get("backend") or "beat_cuda"),
        observation=obs,
        gmres_tol=float(spec_raw.get("gmres_tol", 1e-5)),
        extra=dict(spec_raw.get("extra") or {}),
    )
    mesh_path = meta.get("mesh_path") or str(Path(meta_path).parent / "mesh.msh")
    mesh_path = Path(mesh_path)
    if not mesh_path.is_file():
        raise FileNotFoundError(f"{meta_path}: mesh file {mesh_path} is missing")
    quadrants = str(meta.get("quadrants") or "1")
    plane = meta.get("symmetry_plane") or SYMMETRY_PLANE.get(quadrants)
    if plane is None:
        raise ValueError(f"{meta_path}: quadrants {quadrants!r} has no symmetry plane")
    mesh = MeshResult(
        path=str(mesh_path), n_triangles=int(meta.get("n_triangles") or 0),
        n_dof=None if meta.get("n_dof") is None else int(meta["n_dof"]),
        quadrants=quadrants, symmetry_plane=str(plane),
        res_mm=dict(meta.get("res_mm") or {}),
        bbox_m=tuple(float(v) for v in (meta.get("bbox_m") or (0.0,) * 6)),
        seconds=0.0,
    )
    return {
        "meta_path": str(Path(meta_path).resolve()),
        "band": str(meta.get("band") or Path(meta_path).parent.name),
        "design_hash": str(meta.get("design_hash") or ""),
        "status": str(meta.get("final_status") or meta.get("status") or ""),
        "freqs_hz": [float(f) for f in spec.freqs_hz],
        "f_max_hz": float(meta.get("f_max_hz") or 0.0),
        "epw": float(meta.get("epw") or 0.0),
        "n_dof": mesh.n_dof if mesh.n_dof is not None else meta.get("n_dof"),
        "mesh": mesh,
        "solve_spec": spec,
    }


def far_pair_stats(xyz: np.ndarray, triangles: np.ndarray, *, factor: float = FAR_PAIR_EDGES,
                   chunk: int = 256) -> dict:
    """Geometric far-pair split: centroid distance > factor x the larger mean edge.

    Pure geometry, no kernel and no matrix: this is the pair-space denominator S3 would move.
    """
    xyz = np.asarray(xyz, dtype=float)
    tri = np.asarray(triangles, dtype=np.int64)
    if tri.ndim != 2 or tri.shape[1] != 3 or tri.shape[0] < 2:
        raise ValueError(f"triangles must be (n>=2, 3), got {tri.shape}")
    p = xyz[tri]
    edges = np.stack([
        np.linalg.norm(p[:, 1] - p[:, 0], axis=1),
        np.linalg.norm(p[:, 2] - p[:, 1], axis=1),
        np.linalg.norm(p[:, 0] - p[:, 2], axis=1),
    ], axis=1)
    local = edges.mean(axis=1)
    centroids = p.mean(axis=1)
    n = tri.shape[0]
    n_pairs = n * (n - 1) // 2
    n_far = 0
    has_far = np.zeros(n, dtype=bool)
    idx = np.arange(n)
    for i0 in range(0, n, max(1, int(chunk))):
        i1 = min(n, i0 + max(1, int(chunk)))
        d = np.linalg.norm(centroids[i0:i1, None, :] - centroids[None, :, :], axis=2)
        threshold = float(factor) * np.maximum(local[i0:i1, None], local[None, :])
        far = d > threshold
        upper = idx[None, :] > idx[i0:i1, None]
        n_far += int(np.count_nonzero(far & upper))
        has_far[i0:i1] |= far.any(axis=1)
        has_far |= far.any(axis=0)
    return {
        "n_triangles": int(n),
        "n_pairs": int(n_pairs),
        "n_far_pairs": int(n_far),
        "far_pair_fraction": (float(n_far) / float(n_pairs)) if n_pairs else 0.0,
        "n_triangles_with_far_pair": int(np.count_nonzero(has_far)),
        "triangle_has_far_pair_fraction": float(np.mean(has_far)),
        "far_threshold_local_edges": float(factor),
        "local_edge": "mean of the triangle's three edge lengths; the pair uses the larger of "
                      "the two triangles' means",
    }


def _spl(pressure: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        return 20.0 * np.log10(np.abs(np.asarray(pressure, dtype=complex)) / REF_P)


def metrics_for_frequency(raw, index: int) -> dict:
    """The HF18K §5.6 6M metrics for one frequency of one raw ``SolveResult``."""
    freq = float(raw.frequencies_hz[index])
    angles = np.asarray(raw.observation_angles_deg, dtype=float)
    spl = np.asarray(raw.spl_db, dtype=float)
    axis = int(np.argmin(np.abs(angles)))
    if abs(float(angles[axis])) > 1e-9:
        raise ValueError("the solver angle grid has no exact 0 deg sample")
    spl_h = spl[index, 0]
    spl_v = spl[index, 1]
    bw_h, _ = beamwidth_deg(angles, spl_h)
    bw_v, _ = beamwidth_deg(angles, spl_v)
    on_axis = float(spl_h[axis])
    imp = getattr(raw, "impedance", None)
    re_z = None
    if imp is not None:
        value = np.asarray(imp, dtype=complex)[index]
        if np.isfinite(value.real) and np.isfinite(value.imag):
            re_z = float((value * (-1j * 2.0 * math.pi * freq) / (RHO_AIR * C_AIR)).real)
    di = None
    if getattr(raw, "sphere_pressure_complex", None) is not None \
            and getattr(raw, "sphere_theta_deg", None) is not None:
        try:
            theta = np.asarray(raw.sphere_theta_deg, dtype=float)
            phi = np.asarray(raw.sphere_phi_deg, dtype=float)
            balloon = _spl(raw.sphere_pressure_complex[index, 0])
            weights = np.repeat(sin_theta_weights(theta), max(1, phi.size))
            if balloon.size == weights.size:
                di = float(di_from_balloon(balloon, on_axis, weights=weights))
        except Exception:  # noqa: BLE001 - DI is optional provenance here, never invented
            di = None
    # Complex cut pressures (present on the BEAT path); used for the relative L2 comparison.
    pressure = np.asarray(raw.pressure_complex, dtype=complex)
    return {
        "freq_hz": freq,
        "bw_h_deg": float(bw_h),
        "bw_v_deg": float(bw_v),
        "on_axis_db": on_axis,
        "di_db": di,
        "re_z": re_z,
        "p_h": pressure[index, 0],
        "p_v": pressure[index, 1],
    }


def _rel_l2(other: np.ndarray, ref: np.ndarray) -> float:
    ref = np.asarray(ref, dtype=complex)
    other = np.asarray(other, dtype=complex)
    norm = float(np.linalg.norm(ref))
    return float(np.linalg.norm(other - ref) / norm) if norm > 0 else float("nan")


def compare_metrics(rows: dict[int, list[dict]]) -> dict[int, list[dict]]:
    """Per-frequency deltas vs the order-4 reference, with the §5.6 screening verdict."""
    ref_rows = {row["freq_hz"]: row for row in rows[REFERENCE_ORDER]}
    ref_on_axis = np.asarray([r["on_axis_db"] for r in rows[REFERENCE_ORDER]], dtype=float)
    median_on_axis = float(np.median(ref_on_axis)) if ref_on_axis.size else float("nan")
    out: dict[int, list[dict]] = {}
    for order, order_rows in rows.items():
        compared = []
        for row in order_rows:
            ref = ref_rows.get(row["freq_hz"])
            if ref is None:
                raise ValueError(f"order {order}: frequency {row['freq_hz']:g} has no order-4 "
                                 "reference")
            checks = {}
            deltas = {
                "abs_bw_h_deg": abs(row["bw_h_deg"] - ref["bw_h_deg"]),
                "abs_bw_v_deg": abs(row["bw_v_deg"] - ref["bw_v_deg"]),
                "on_axis_delta_db": row["on_axis_db"] - ref["on_axis_db"],
                "di_delta_db": (None if row["di_db"] is None or ref["di_db"] is None
                                else row["di_db"] - ref["di_db"]),
                "re_z_delta": (None if row["re_z"] is None or ref["re_z"] is None
                               else row["re_z"] - ref["re_z"]),
                "rel_l2_h": _rel_l2(row["p_h"], ref["p_h"]),
                "rel_l2_v": _rel_l2(row["p_v"], ref["p_v"]),
            }
            checks["bw"] = max(deltas["abs_bw_h_deg"], deltas["abs_bw_v_deg"]) <= MAX_ABS_BW_DEG
            checks["on_axis"] = (
                abs(deltas["on_axis_delta_db"]) <= MAX_ABS_ON_AXIS_DB
                if ref["on_axis_db"] >= median_on_axis - ON_AXIS_REL_MEDIAN_DB else None)
            checks["di"] = (None if deltas["di_delta_db"] is None
                            else abs(deltas["di_delta_db"]) <= MAX_ABS_DI_DB)
            checks["re_z"] = (None if deltas["re_z_delta"] is None
                              else abs(deltas["re_z_delta"]) <= MAX_ABS_RE_Z)
            applicable = [v for v in checks.values() if v is not None]
            compared.append({
                "freq_hz": row["freq_hz"],
                **{k: (None if v is None else float(v)) for k, v in deltas.items()},
                "max_abs_bw_deg": float(max(deltas["abs_bw_h_deg"], deltas["abs_bw_v_deg"])),
                "checks": checks,
                "pass": bool(all(applicable)),
            })
        out[order] = compared
    return out


def order_summary(order: int, compared: list[dict]) -> dict:
    """Per-band summary against the §5.6 bars (max and median of the per-frequency max width)."""
    if not compared:
        return {"order": order, "n_freqs": 0, "screening_pass": False,
                "reason": "no compared frequencies"}
    widths = np.asarray([r["max_abs_bw_deg"] for r in compared], dtype=float)
    max_width = float(widths.max())
    med_width = float(np.median(widths))
    di = [r["di_delta_db"] for r in compared if r["di_delta_db"] is not None]
    on_axis = [r["on_axis_delta_db"] for r in compared if r["checks"]["on_axis"] is not None]
    checks = {
        "max_abs_bw": bool(max_width <= MAX_ABS_BW_DEG),
        "median_abs_bw": bool(med_width <= MEDIAN_ABS_BW_DEG),
        "max_abs_di": (None if not di else bool(max(abs(v) for v in di) <= MAX_ABS_DI_DB)),
        "max_abs_on_axis": (None if not on_axis else
                            bool(max(abs(v) for v in on_axis) <= MAX_ABS_ON_AXIS_DB)),
        "max_abs_re_z": (None if all(r["re_z_delta"] is None for r in compared) else
                         bool(max(abs(r["re_z_delta"]) for r in compared
                                  if r["re_z_delta"] is not None) <= MAX_ABS_RE_Z)),
        "all_frequency_pass": bool(all(r["pass"] for r in compared)),
    }
    applicable = [v for v in checks.values() if v is not None]
    return {
        "order": order,
        "n_freqs": len(compared),
        "max_abs_bw_deg": max_width,
        "median_abs_bw_deg": med_width,
        "screening_pass": bool(all(applicable)),
        "checks": checks,
        "di_checked": bool(di),
        "bars": {
            "max_abs_bw_deg": MAX_ABS_BW_DEG, "median_abs_bw_deg": MEDIAN_ABS_BW_DEG,
            "max_abs_di_db": MAX_ABS_DI_DB, "max_abs_on_axis_db": MAX_ABS_ON_AXIS_DB,
            "max_abs_re_z": MAX_ABS_RE_Z,
        },
    }


# ------------------------------------------------------------------ solver


def _frequency_groups(freqs) -> list[list[float]]:
    """One frequency per library call: the production CUDA grouping, and a clean timing split."""
    from hornlab_search.solve.beat import frequency_groups

    return frequency_groups(freqs, True, None)


def solve_order(backend, band: dict, order: int, *, timeout_s: float | None = None) -> dict:
    """Solve one band at one quadrature order, calling the library directly."""
    import hornlab_beat_bem as beat

    mesh = band["mesh"]
    spec = dataclasses.replace(band["solve_spec"], backend=backend.name)
    config = backend.make_config(mesh, spec)
    config = dataclasses.replace(config, quadrature_order=int(order))
    freqs = [float(f) for f in spec.freqs_hz]
    groups = _frequency_groups(freqs)
    deadline = None if timeout_s is None else time.perf_counter() + float(timeout_s)
    timings = {"assembly_s": 0.0, "solve_s": 0.0, "field_s": 0.0, "total_s": 0.0}
    raws = []
    wall0 = time.perf_counter()
    for group in groups:
        if deadline is not None and time.perf_counter() > deadline:
            raise TimeoutError(f"orders bench exceeded timeout_s={timeout_s} after "
                               f"{len(raws)}/{len(groups)} calls")
        raw = beat.solve_frequencies(mesh.path, group, config)
        raws.append(raw)
        for key in timings:
            timings[key] += float((raw.timings or {}).get(key, 0.0))
    wall = time.perf_counter() - wall0
    rows = []
    diagnostics = []
    for raw in raws:
        n = int(np.asarray(raw.frequencies_hz).size)
        if n != len(raw.solver_log):
            raise RuntimeError("solve_frequencies returned a solver_log of a different length")
        for i in range(n):
            diag = raw.solver_log[i].get("native_diagnostics") or {}
            got = diag.get("regular_quadrature_order")
            if got is not None and int(got) != int(order):
                raise RuntimeError(
                    f"requested quadrature_order={order} but the solver reports "
                    f"regular_quadrature_order={got} (regular_quadrature_mode is not 'fixed'?)")
            diagnostics.append({
                "frequency_hz": float(raw.frequencies_hz[i]),
                "regular_quadrature_order": None if got is None else int(got),
                "assembly_path": diag.get("assembly_path"),
                "backend": diag.get("backend"),
                "per_frequency_timings": raw.solver_log[i].get("timings"),
            })
            rows.append(metrics_for_frequency(raw, i))
    rows.sort(key=lambda r: r["freq_hz"])
    return {"order": int(order), "wall_s": float(wall), "timings": timings,
            "rows": rows, "diagnostics": diagnostics, "n_calls": len(groups)}


def _bench_band(backend, band: dict, orders: list[int], *, timeout_s=None) -> dict:
    per_order: dict[int, dict] = {}
    for order in orders:
        per_order[order] = solve_order(backend, band, order, timeout_s=timeout_s)
    rows = {order: data["rows"] for order, data in per_order.items()}
    compared = compare_metrics(rows)
    summary = {order: order_summary(order, compared[order]) for order in orders}
    geometry = None
    try:
        _summary, xyz, tri = read_msh_summary(band["mesh"].path, return_arrays=True)
        geometry = far_pair_stats(xyz, tri)
    except Exception as exc:  # noqa: BLE001 - geometry stats are auxiliary, reported
        geometry = {"error": f"{type(exc).__name__}: {exc}"}
    estimates = {}
    for order in orders:
        rel_h = [r["rel_l2_h"] for r in compared[order]]
        rel_v = [r["rel_l2_v"] for r in compared[order]]
        estimates[order] = {
            "order": order,
            "far_threshold_local_edges": FAR_PAIR_EDGES,
            "far_pair_fraction": None if geometry is None else geometry.get("far_pair_fraction"),
            "triangle_has_far_pair_fraction": (
                None if geometry is None else geometry.get("triangle_has_far_pair_fraction")),
            "measured_field_rel_l2_vs_order4_h": (
                None if not rel_h else float(np.nanmax(rel_h))),
            "measured_field_rel_l2_vs_order4_v": (
                None if not rel_v else float(np.nanmax(rel_v))),
            "method": (
                "Far pairs are triangle pairs whose centroid distance exceeds 4x the larger "
                "triangle mean edge (pure geometry). The installed hornlab_beat_bem public API "
                "returns no assembled matrix entries, so no per-entry quadrature error is read. "
                "The measured H/V complex field difference to order 4 is the aggregate effect of "
                "changing the regular rule; it bounds, it does not attribute, the far-pair "
                "entry error."),
            "limitation": (
                "Not a matrix-entry measurement. S3's far-pair-only bar must be assessed from "
                "this proxy plus the order-4 reference, never presented as per-entry data."),
        }
    return {
        "design_hash": band["design_hash"],
        "band": band["band"],
        "mesh_path": band["mesh"].path,
        "source_backend": str(band["solve_spec"].backend),
        "freqs_hz": band["freqs_hz"],
        "f_max_hz": band["f_max_hz"],
        "epw": band["epw"],
        "n_dof": band["n_dof"],
        "orders": [{
            "order": order,
            "wall_s": per_order[order]["wall_s"],
            "timings": per_order[order]["timings"],
            "n_calls": per_order[order]["n_calls"],
            "diagnostics": per_order[order]["diagnostics"],
        } for order in orders],
        "metrics": {str(order): per_order[order]["rows"] for order in orders},
        "comparisons": {str(order): compared[order] for order in orders},
        "summary": {str(order): summary[order] for order in orders},
        "far_pair_stats": geometry,
        "far_pair_entry_error_estimate": {str(order): estimates[order] for order in orders},
    }


# ------------------------------------------------------------------ CLI


def _backend_for(args, bands: list[dict]):
    """Construct the BEAT backend matching the bands' production fused-CUDA setting.

    ``cuda_fused`` is an environment switch set in ``BeatBackend.__init__`` before the worker
    starts; choosing it from the recorded ``solve_spec.extra`` makes the bench measure the same
    assembly path the audit used.  Mixed settings cannot coexist in one worker.
    """
    from hornlab_search.solve.beat import BeatBackend
    from hornlab_search.types import BackendUnavailableError

    device = "cuda" if args.backend == "beat_cuda" else "cpu"
    flags = {bool(b["solve_spec"].extra.get("cuda_fused")) for b in bands} if device == "cuda" \
        else {False}
    if len(flags) > 1:
        raise ValueError(
            "the selected bands mix cuda_fused true/false; run separate bench invocations "
            "(the fused switch is process-wide and must be set before the worker starts)")
    be = BeatBackend(device, timeout_s=args.timeout_s, cuda_fused=bool(next(iter(flags))))
    ok, why = be.available()
    if not ok:
        raise BackendUnavailableError(f"backend {args.backend!r} is not available: {why}")
    return be


def _plan(bands: list[dict], orders: list[int]) -> dict:
    return {
        "schema": SCHEMA,
        "tool": TOOL,
        "orders": orders,
        "reference_order": REFERENCE_ORDER,
        "bands": [{
            "band": b["band"], "design_hash": b["design_hash"], "status": b["status"],
            "mesh_path": b["mesh"].path, "freqs_hz": b["freqs_hz"],
            "f_max_hz": b["f_max_hz"], "epw": b["epw"], "n_dof": b["n_dof"],
            "meta_path": b["meta_path"],
        } for b in bands],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--mesh-dir", required=True,
                    help="design output dir(s) from hf_band_audit, comma separated")
    ap.add_argument("--orders", default="1,2,4", help="quadrature orders (must include 4)")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--backend", choices=("beat_cuda", "beat_cpu"), default="beat_cuda",
                    help="BEAT device (default beat_cuda; beat_cpu for a CPU smoke run)")
    ap.add_argument("--runs-root", default=str(research_env.canonical_roots()["runs"]),
                    help="canonical runs root for the GPU lock")
    ap.add_argument("--cache-dir", default=str(research_env.canonical_roots()["cache"]))
    ap.add_argument("--timeout-s", type=float, default=None)
    ap.add_argument("--dry-run", action="store_true",
                    help="list bands/orders; no device probe and no solver")
    args = ap.parse_args(argv)
    try:
        orders = parse_orders(args.orders)
    except ValueError as exc:
        print(f"{TOOL} FAILED: {exc}", file=sys.stderr)
        return 2
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    try:
        meta_paths = _band_meta_paths(args.mesh_dir)
    except (OSError, ValueError) as exc:
        print(f"{TOOL} FAILED: {exc}", file=sys.stderr)
        return 2
    bands = [load_band(p) for p in meta_paths]
    eligible = [b for b in bands if b["status"] == "hf_ok"]
    skipped = [b for b in bands if b["status"] != "hf_ok"]
    plan = _plan(eligible, orders)
    plan["skipped"] = [{"band": b["band"], "design_hash": b["design_hash"],
                        "status": b["status"]} for b in skipped]
    (out / "bench_plan.json").write_text(json.dumps(plan, indent=1, sort_keys=True, default=str)
                                         + "\n", encoding="utf-8")
    if args.dry_run:
        print(f"{TOOL} DRY-RUN: {len(eligible)} eligible band(s), {len(skipped)} skipped, "
              f"orders {orders}; plan {out / 'bench_plan.json'}", flush=True)
        return 0
    if not eligible:
        print(f"{TOOL} FAILED: no hf_ok band to measure", file=sys.stderr)
        return 2
    import contextlib
    import datetime as _dt

    started = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    cmd = " ".join([sys.executable, *sys.argv]) if sys.argv else TOOL
    results = []
    backend = None
    try:
        with contextlib.ExitStack() as stack:
            if args.backend == "beat_cuda":
                try:
                    stack.enter_context(research_env.gpu_job(
                        cmd, runs_root=Path(args.runs_root)))
                except RuntimeError as exc:
                    print(f"{TOOL} FAILED: {exc}", file=sys.stderr)
                    return 1
            try:
                backend = _backend_for(args, eligible)
            except Exception as exc:  # noqa: BLE001 - clean backend refusal
                print(f"{TOOL} FAILED: {exc}", file=sys.stderr)
                return 1
            from hornlab_search.solve import worker

            worker.warm(backend)
            for band in eligible:
                print(f"{TOOL}: {band['design_hash']}/{band['band']} "
                      f"({len(band['freqs_hz'])} freqs, n_dof={band['n_dof']})", flush=True)
                try:
                    results.append(_bench_band(backend, band, orders,
                                               timeout_s=args.timeout_s))
                except Exception as exc:  # noqa: BLE001 - one band's failure is a typed row
                    results.append({
                        "design_hash": band["design_hash"], "band": band["band"],
                        "mesh_path": band["mesh"].path,
                        "source_backend": str(band["solve_spec"].backend),
                        "freqs_hz": band["freqs_hz"], "f_max_hz": band["f_max_hz"],
                        "epw": band["epw"], "n_dof": band["n_dof"],
                        "error": f"{type(exc).__name__}: {exc}", "orders": [],
                        "metrics": {}, "comparisons": {}, "summary": {},
                        "far_pair_stats": None, "far_pair_entry_error_estimate": {},
                    })
    finally:
        if backend is not None:
            try:
                backend.release()
            except Exception as exc:  # noqa: BLE001
                print(f"{TOOL}: backend release warning: {exc}", flush=True)
        try:
            research_env.write_provenance(out, cmd, extra={
                "tool": TOOL, "orders": orders, "backend": args.backend,
                "mesh_dir": args.mesh_dir, "dry_run": False,
                "bands": [b["band"] for b in eligible],
                "designs": [b["design_hash"] for b in eligible],
                "runs_root": str(Path(args.runs_root).resolve()),
                "started_utc": started,
            })
        except Exception as exc:  # noqa: BLE001
            print(f"{TOOL}: provenance warning: {exc}", flush=True)
    payload = {"schema": SCHEMA, "tool": TOOL, "orders": orders,
               "reference_order": REFERENCE_ORDER, "bands": results,
               "skipped": plan["skipped"], "started_utc": started}
    (out / "quadrature_bench.json").write_text(
        json.dumps(payload, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    _write_csv(out / "QUADRATURE_BENCH.csv", results, orders)
    errored = [b for b in results if b.get("error")]
    failures = [b for b in results if not b.get("error") and any(
        not b["summary"][str(o)]["screening_pass"] for o in orders if o != 4)]
    print(f"{TOOL}: {len(results)} band(s), {len(errored)} failed, "
          f"{len(failures)} with a non-reference order outside the 6M bars; "
          f"output {out}", flush=True)
    return 1 if errored else 0


def _write_csv(path: Path, results: list[dict], orders: list[int]) -> None:
    columns = [
        "design", "band", "order", "freq_hz", "bw_h_deg", "bw_v_deg", "on_axis_db",
        "di_db", "re_z", "abs_bw_h_deg", "abs_bw_v_deg", "max_abs_bw_deg",
        "on_axis_delta_db", "di_delta_db", "re_z_delta", "rel_l2_h", "rel_l2_v", "pass",
        "wall_s", "assembly_s", "solve_s", "field_s",
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for band in results:
            if band.get("error"):
                continue
            timings = {o["order"]: o for o in band["orders"]}
            ref_rows = {r["freq_hz"]: r for r in band["metrics"][str(REFERENCE_ORDER)]}
            for order in orders:
                row = {"design": band["design_hash"], "band": band["band"], "order": order,
                       "wall_s": timings[order]["wall_s"],
                       "assembly_s": timings[order]["timings"].get("assembly_s"),
                       "solve_s": timings[order]["timings"].get("solve_s"),
                       "field_s": timings[order]["timings"].get("field_s")}
                by_freq = {r["freq_hz"]: r for r in band["metrics"][str(order)]}
                for comp in band["comparisons"][str(order)]:
                    m = by_freq[comp["freq_hz"]]
                    writer.writerow({**row, **{
                        "freq_hz": comp["freq_hz"], "bw_h_deg": m["bw_h_deg"],
                        "bw_v_deg": m["bw_v_deg"], "on_axis_db": m["on_axis_db"],
                        "di_db": m["di_db"], "re_z": m["re_z"],
                        "abs_bw_h_deg": comp["abs_bw_h_deg"],
                        "abs_bw_v_deg": comp["abs_bw_v_deg"],
                        "max_abs_bw_deg": comp["max_abs_bw_deg"],
                        "on_axis_delta_db": comp["on_axis_delta_db"],
                        "di_delta_db": comp["di_delta_db"],
                        "re_z_delta": comp["re_z_delta"],
                        "rel_l2_h": comp["rel_l2_h"], "rel_l2_v": comp["rel_l2_v"],
                        "pass": comp["pass"],
                    }})


if __name__ == "__main__":
    raise SystemExit(main())
