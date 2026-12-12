"""Far-field evaluation from the unfolded Kirchhoff box (BEM side, plan §4).

Calls ``hornlab_bempp_bem.evaluate_exterior_from_traces`` -- the canonical solver's own
representation formula -- at 10 m on the HornFab H/V cut angles.  No Green's function is
written here.

Conventions (``01_CONTRACTS.md`` §3, verified in ``hornlab_search.solve.base``):

* H cut: ``(R sin a, 0, R cos a)``; V cut: ``(0, R sin a, R cos a)``; ``+a`` is +X on H
  and +Y on V; the axis is +Z; the angle grid is ``arc_angles_deg(n)`` (ascending,
  ``-90..+90``, exact 0);
* the complex pressure returned by ``evaluate_exterior_from_traces`` is in the solver's
  ``e^{-i omega t}`` convention; the box traces were built in that same convention.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

_TOOLS = Path(__file__).resolve().parents[1]
for _p in (str(Path(__file__).resolve().parent), str(_TOOLS / "hf")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kirchhoff_box  # noqa: E402

__all__ = ["FAR_FIELD_SCHEMA", "DEFAULT_DISTANCE_M", "DEFAULT_ANGLE_COUNT",
           "arc_angles_deg", "hv_cut_points", "evaluate_arrays", "evaluate_box", "main"]

FAR_FIELD_SCHEMA = "fdtd_far_field_v1"
DEFAULT_DISTANCE_M = 10.0
DEFAULT_ANGLE_COUNT = 73


def arc_angles_deg(angle_count: int) -> np.ndarray:
    """Ascending ``-90..+90`` inclusive with an exact 0 (``solve.base.arc_angles_deg``)."""
    n = int(angle_count)
    if n != angle_count or n % 2 == 0 or n < 3:
        raise ValueError("far_field: angle_count must be an odd integer >= 3")
    out = np.linspace(-90.0, 90.0, n)
    out[0], out[-1] = -90.0, 90.0
    out[(n - 1) // 2] = 0.0
    if abs(out[(n - 1) // 2]) > 0.0 or not np.all(np.diff(out) > 0):
        raise AssertionError("far_field: angle grid construction failed")
    return out


def hv_cut_points(distance_m: float, angle_count: int = DEFAULT_ANGLE_COUNT):
    """H and V cut points in metres, plus the shared angle grid."""
    r = float(distance_m)
    if not (np.isfinite(r) and r > 0.0):
        raise ValueError("far_field: distance_m must be finite and positive")
    angles = arc_angles_deg(angle_count)
    a = np.radians(angles)
    h = np.column_stack([r * np.sin(a), np.zeros_like(a), r * np.cos(a)])
    v = np.column_stack([np.zeros_like(a), r * np.sin(a), r * np.cos(a)])
    return h, v, angles


def _grid_from_arrays(vertices_m, elements):
    import bempp_cl.api as bempp_api

    v = np.asarray(vertices_m, dtype=np.float64)
    e = np.asarray(elements, dtype=np.int64)
    if v.ndim != 2 or v.shape[1] != 3 or e.ndim != 2 or e.shape[1] != 3:
        raise ValueError("far_field: vertices/elements must be (n, 3) arrays")
    grid = bempp_api.Grid(np.ascontiguousarray(v.T), np.ascontiguousarray(e.T))
    if grid.number_of_elements != len(e):
        raise AssertionError("far_field: bempp grid element count changed")
    p1 = bempp_api.function_space(grid, "P", 1)
    dp0 = bempp_api.function_space(grid, "DP", 0)
    if p1.global_dof_count != len(v) or dp0.global_dof_count != len(e):
        raise AssertionError(
            "far_field: bempp DOF counts do not match the trace ordering "
            f"(P1 {p1.global_dof_count} vs {len(v)}, DP0 {dp0.global_dof_count} vs {len(e)})")
    return grid


def evaluate_arrays(vertices_m, elements, freqs_hz, pressure_p1, dpdn_dp0, *,
                    c_air: float = 343.0, distance_m: float = DEFAULT_DISTANCE_M,
                    angle_count: int = DEFAULT_ANGLE_COUNT,
                    assembly_backend: str = "auto", precision: str = "double") -> dict:
    """Evaluate the complex H/V cuts from full-box P1/DP0 traces.

    The grid is rebuilt from the *same* vertex and element arrays (and in the same order)
    that produced the traces; the contract requires that ordering.
    """
    import hornlab_bempp_bem

    v = np.asarray(vertices_m, dtype=np.float64)
    e = np.asarray(elements, dtype=np.int64)
    freqs = np.asarray(freqs_hz, dtype=float).reshape(-1)
    p1 = np.asarray(pressure_p1, dtype=np.complex128)
    dp0 = np.asarray(dpdn_dp0, dtype=np.complex128)
    if p1.shape != (freqs.size, len(v)) or dp0.shape != (freqs.size, len(e)):
        raise ValueError(
            "far_field: trace shapes do not match (n_freq, n_vert)/(n_freq, n_elem); got "
            f"{p1.shape}, {dp0.shape} for {freqs.size} frequencies")
    if not (np.isfinite(c_air) and c_air > 0.0):
        raise ValueError("far_field: c_air must be finite and positive")
    grid = _grid_from_arrays(v, e)
    pts_h, pts_v, angles = hv_cut_points(distance_m, angle_count)
    p_h = np.empty((freqs.size, angles.size), dtype=np.complex128)
    p_v = np.empty((freqs.size, angles.size), dtype=np.complex128)
    for i, f in enumerate(freqs):
        if not (np.isfinite(f) and f > 0.0):
            raise ValueError(f"far_field: bad frequency {f!r}")
        k = 2.0 * np.pi * float(f) / float(c_air)
        p_h[i] = hornlab_bempp_bem.evaluate_exterior_from_traces(
            grid, float(f), k, p1[i], dp0[i], pts_h,
            assembly_backend=assembly_backend, precision=precision)
        p_v[i] = hornlab_bempp_bem.evaluate_exterior_from_traces(
            grid, float(f), k, p1[i], dp0[i], pts_v,
            assembly_backend=assembly_backend, precision=precision)
    return {
        "schema": FAR_FIELD_SCHEMA,
        "freqs_hz": freqs,
        "h_angles_deg": angles,
        "v_angles_deg": angles.copy(),
        "p_h": p_h,
        "p_v": p_v,
        "distance_m": float(distance_m),
        "c_air": float(c_air),
        "convention": "e^{-i omega t} complex pressure, hornlab_bempp_bem representation formula",
        "n_vertices": int(len(v)),
        "n_elements": int(len(e)),
    }


def evaluate_box(box_npz, *, c_air: float | None = None,
                 distance_m: float = DEFAULT_DISTANCE_M,
                 angle_count: int = DEFAULT_ANGLE_COUNT,
                 assembly_backend: str = "auto", precision: str = "double") -> dict:
    """Load a ``kirchhoff_box`` npz and evaluate its H/V cuts."""
    data = np.load(Path(box_npz), allow_pickle=False)
    c = float(data["c_air"] if c_air is None else c_air)
    return evaluate_arrays(
        data["vertices_m"], data["elements"], data["freqs_hz"],
        data["pressure_p1"], data["dpdn_dp0"], c_air=c, distance_m=distance_m,
        angle_count=angle_count, assembly_backend=assembly_backend, precision=precision)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Far field from the unfolded box traces")
    parser.add_argument("--box", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--distance-m", type=float, default=DEFAULT_DISTANCE_M)
    parser.add_argument("--angle-count", type=int, default=DEFAULT_ANGLE_COUNT)
    parser.add_argument("--c", type=float, default=343.0, dest="c_air")
    parser.add_argument("--assembly-backend", default="auto")
    parser.add_argument("--precision", choices=("single", "double"), default="double")
    args = parser.parse_args(argv)
    result = evaluate_box(args.box, c_air=args.c_air, distance_m=args.distance_m,
                          angle_count=args.angle_count,
                          assembly_backend=args.assembly_backend,
                          precision=args.precision)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {k: v for k, v in result.items() if k != "convention"}
    np.savez_compressed(out, **payload, convention=np.array(result["convention"]))
    try:
        from research_env import write_provenance
        write_provenance(out.parent, cmd=f"far_field box={args.box} out={out}",
                         extra={"box": str(args.box), "distance_m": args.distance_m,
                                "angle_count": args.angle_count, "c_air": args.c_air})
    except Exception as exc:  # noqa: BLE001 - provenance must not lose the result
        print(f"WARN_FAR_FIELD provenance not written: {exc!r}", file=sys.stderr)
    print(f"RESULT_FAR_FIELD status=ok n_freqs={result['freqs_hz'].size} "
          f"n_angles={result['h_angles_deg'].size} distance_m={result['distance_m']:g} "
          f"out={out}")
    print(f"RESULT_FAR_FIELD max_abs_p_h={np.abs(result['p_h']).max():.6g} "
          f"max_abs_p_v={np.abs(result['p_v']).max():.6g} "
          f"finite={bool(np.isfinite(result['p_h']).all() and np.isfinite(result['p_v']).all())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
