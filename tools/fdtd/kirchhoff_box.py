"""Kirchhoff-box unfolding and P1/DP0 traces for the Lane B spike (BEM side, plan §4).

Pure numpy/scipy at import: this module runs under the canonical ``.venv`` with
``PYTHONPATH=<worktree>`` and does not import bempp.  It turns the quarter k-Wave box
records into a closed full-box triangulation with

* ``pressure_p1`` at the box vertices, and
* ``dpdn_dp0 = i * omega * rho * (u . n)`` per triangle, outward normal,

which is the ``e^{-i omega t}`` convention of ``hornlab_bempp_bem`` (the solver's own
convention; momentum ``u = grad(p)/(i*omega*rho)`` gives ``dp/dn = i*omega*rho*u_n``).

Unfolding rules across a symmetry plane (``x = 0`` or ``y = 0``): pressure is even, the
velocity component normal to the plane is odd, the two tangential components are even.
The quarter box's two mirror faces become interior planes of the full box and are
dropped; the four open faces are mirrored into a closed full box.  The full box is
watertight (every edge incident to two triangles) and outward oriented (signed volume
positive) -- both asserted.

The module never writes a Green's function; the far field is ``hornlab_bempp_bem``'s job.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

__all__ = [
    "TRACES_SCHEMA", "P_REF_PA", "fourier_coefficient", "build_quarter_unfold",
    "build_full_box_surface", "load_run_npz", "compute_box", "write_box_npz", "main",
]

TRACES_SCHEMA = "fdtd_box_traces_v1"
P_REF_PA = 20.0e-6


def fourier_coefficient(traces, dt_s: float, freqs_hz) -> np.ndarray:
    """Complex Fourier coefficient of a real trace at each requested frequency.

    With ``x(t) = Re{X e^{-i omega t}}`` and ``N`` samples, ``X = (2/N) sum x_n
    exp(-i 2 pi f n dt)``.  The factor is exact for a bin-centred tone and is the same for
    pressure and velocity, so the Kirchhoff ratio and the directivity are independent of
    it; the absolute level inherits the 2/N convention.  Chunking keeps the (Nt x
    n_sensor) trace and the (n_freq x Nt) kernel from materialising a huge temporary.
    """
    x = np.asarray(traces)
    if x.ndim != 2:
        raise ValueError(f"kirchhoff_box: traces must be 2-D (Nt, n), got {x.shape}")
    f = np.asarray(freqs_hz, dtype=float).reshape(-1)
    if f.size == 0 or not np.all(np.isfinite(f)):
        raise ValueError("kirchhoff_box: freqs_hz must be finite")
    dt = float(dt_s)
    if not (np.isfinite(dt) and dt > 0.0):
        raise ValueError("kirchhoff_box: dt_s must be finite and positive")
    n = x.shape[0]
    t = np.arange(n, dtype=np.float64) * dt
    out = np.empty((f.size, x.shape[1]), dtype=np.complex128)
    chunk = max(1, int(2_000_000 // max(1, n)))
    for lo in range(0, x.shape[1], chunk):
        hi = min(x.shape[1], lo + chunk)
        # The solver's complex amplitudes multiply e^{-i omega t}; a real trace is
        # Re{P e^{-i omega t}} and the projection onto e^{+i omega t} recovers P (the
        # e^{-i omega t} projection would return P*).  The synthetic-monopole test pins it.
        kernel = np.exp(+2j * np.pi * f[:, None] * t[None, :])    # (nf, Nt)
        out[:, lo:hi] = (2.0 / n) * (kernel @ np.asarray(x[:, lo:hi], dtype=np.float64))
    return out


# --------------------------------------------------------------------------- full box

def _vertex(vertices, index_map, records, xyz, qidx, signs):
    key = tuple(round(float(c), 12) for c in xyz)
    if key not in index_map:
        index_map[key] = len(vertices)
        vertices.append(tuple(float(c) for c in xyz))
        records.append((tuple(int(q) for q in qidx), tuple(int(s) for s in signs)))
    return index_map[key]


def _add_face(vertices, index_map, records, elements, face_normals,
              coord_fn, u_vals, v_vals, normal, q_map, s_map):
    """Add one structured face; ``normal`` is the outward normal (winding is fixed)."""
    ids = [[None] * len(v_vals) for _ in u_vals]
    for a, u in enumerate(u_vals):
        for b, v in enumerate(v_vals):
            xyz = coord_fn(u, v)
            qidx, signs = q_map(u, v), s_map(u, v)
            ids[a][b] = _vertex(vertices, index_map, records, xyz, qidx, signs)
    n = np.asarray(normal, dtype=float)
    for a in range(len(u_vals) - 1):
        for b in range(len(v_vals) - 1):
            va, vb = ids[a][b], ids[a + 1][b]
            vc, vd = ids[a + 1][b + 1], ids[a][b + 1]
            p0, p1, p2 = (np.asarray(vertices[va]), np.asarray(vertices[vb]),
                          np.asarray(vertices[vc]))
            if np.dot(np.cross(p1 - p0, p2 - p0), n) > 0.0:
                elements.extend([(va, vb, vc), (va, vc, vd)])
            else:
                elements.extend([(va, vc, vb), (va, vd, vc)])
            face_normals.extend([n, n])


def _assert_box(vertices, elements) -> float:
    v = np.asarray(vertices)
    e = np.asarray(elements, dtype=np.int64)
    edges = np.sort(np.concatenate([e[:, [0, 1]], e[:, [1, 2]], e[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    if not np.all(counts == 2):
        raise AssertionError("kirchhoff_box: the full box is not watertight")
    volume = float(np.einsum("ij,ij->i", v[e[:, 0]], np.cross(v[e[:, 1]], v[e[:, 2]])).sum() / 6.0)
    if not volume > 0.0:
        raise AssertionError(f"kirchhoff_box: the full box is not outward oriented (V={volume:g})")
    return volume


def build_quarter_unfold(box, origin, dx, *, span: str = "quarter") -> dict:
    """Build the unfolded closed box geometry and the quarter-to-full vertex map.

    ``box`` holds the quarter box index bounds.  For ``span='quarter'`` the full box is
    ``x in [-nx dx, nx dx]``, ``y in [-ny dx, ny dy]``, ``z`` unchanged; every full vertex
    maps to ``(i0 + |X|, j0 + |Y|, k0 + Z)`` with sign vector ``(sign X, sign Y, 1)``.  For
    ``span='full'`` the box is already the full closed box and the map is the identity
    with all-positive signs.
    """
    origin = np.asarray(origin, dtype=float)
    dx = float(dx)
    i0, i1 = int(box["i0"]), int(box["i1"])
    j0, j1 = int(box["j0"]), int(box["j1"])
    k0, k1 = int(box["k0"]), int(box["k1"])
    if span not in ("quarter", "full"):
        raise ValueError("kirchhoff_box: span must be 'quarter' or 'full'")
    vertices: list[tuple[float, float, float]] = []
    records: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = []
    index_map: dict[tuple[float, float, float], int] = {}
    elements: list[tuple[int, int, int]] = []
    normals: list[np.ndarray] = []

    if span == "quarter":
        nx, ny, nz = i1 - i0, j1 - j0, k1 - k0

        def coord_x(X, Y, Z):
            return (X * dx, Y * dx, origin[2] + (k0 + Z) * dx)

        def q_x(X, Y, Z):
            return (i0 + abs(X), j0 + abs(Y), k0 + Z)

        def s_x(X, Y, Z):
            return (-1 if X < 0 else 1, -1 if Y < 0 else 1, 1)

        x_vals = list(range(-nx, nx + 1))
        y_vals = list(range(-ny, ny + 1))
        z_vals = list(range(0, nz + 1))
        # X faces: u = Y, v = Z
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(-nx, u, v), y_vals, z_vals, (-1, 0, 0),
                  lambda u, v: q_x(-nx, u, v), lambda u, v: s_x(-nx, u, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(nx, u, v), y_vals, z_vals, (1, 0, 0),
                  lambda u, v: q_x(nx, u, v), lambda u, v: s_x(nx, u, v))
        # Y faces: u = X, v = Z
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(u, -ny, v), x_vals, z_vals, (0, -1, 0),
                  lambda u, v: q_x(u, -ny, v), lambda u, v: s_x(u, -ny, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(u, ny, v), x_vals, z_vals, (0, 1, 0),
                  lambda u, v: q_x(u, ny, v), lambda u, v: s_x(u, ny, v))
        # Z faces: u = X, v = Y
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(u, v, 0), x_vals, y_vals, (0, 0, -1),
                  lambda u, v: q_x(u, v, 0), lambda u, v: s_x(u, v, 0))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_x(u, v, nz), x_vals, y_vals, (0, 0, 1),
                  lambda u, v: q_x(u, v, nz), lambda u, v: s_x(u, v, nz))
    else:
        def coord_f(i, j, k):
            return (origin[0] + i * dx, origin[1] + j * dx, origin[2] + k * dx)

        x_vals = list(range(i0, i1 + 1))
        y_vals = list(range(j0, j1 + 1))
        z_vals = list(range(k0, k1 + 1))

        def q_f(i, j, k):
            return (i, j, k)

        def s_f(i, j, k):
            return (1, 1, 1)

        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(i0, u, v), y_vals, z_vals, (-1, 0, 0),
                  lambda u, v: q_f(i0, u, v), lambda u, v: s_f(i0, u, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(i1, u, v), y_vals, z_vals, (1, 0, 0),
                  lambda u, v: q_f(i1, u, v), lambda u, v: s_f(i1, u, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(u, j0, v), x_vals, z_vals, (0, -1, 0),
                  lambda u, v: q_f(u, j0, v), lambda u, v: s_f(u, j0, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(u, j1, v), x_vals, z_vals, (0, 1, 0),
                  lambda u, v: q_f(u, j1, v), lambda u, v: s_f(u, j1, v))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(u, v, k0), x_vals, y_vals, (0, 0, -1),
                  lambda u, v: q_f(u, v, k0), lambda u, v: s_f(u, v, k0))
        _add_face(vertices, index_map, records, elements, normals,
                  lambda u, v: coord_f(u, v, k1), x_vals, y_vals, (0, 0, 1),
                  lambda u, v: q_f(u, v, k1), lambda u, v: s_f(u, v, k1))

    volume = _assert_box(vertices, elements)
    rec = np.asarray(records, dtype=np.int64)
    return {
        "vertices_m": np.asarray(vertices, dtype=np.float64),
        "elements": np.asarray(elements, dtype=np.int64),
        "face_normals": np.asarray(normals, dtype=np.float64),
        "quarter_index": rec[:, 0, :],
        "signs": rec[:, 1, :],
        "box": {"i0": i0, "i1": i1, "j0": j0, "j1": j1, "k0": k0, "k1": k1},
        "span": span,
        "volume_m3": volume,
    }


def build_full_box_surface(box, origin, dx) -> dict:
    """Convenience alias for an already-full box (``span='full'``)."""
    return build_quarter_unfold(box, origin, dx, span="full")


# --------------------------------------------------------------------------- box traces

def _sensor_lookup(points_ijk) -> dict[tuple[int, int, int], int]:
    pts = np.asarray(points_ijk, dtype=np.int64)
    if pts.ndim != 2 or pts.shape[1] != 3:
        raise ValueError("kirchhoff_box: sensor_points_ijk must be (n, 3)")
    out: dict[tuple[int, int, int], int] = {}
    for n, (i, j, k) in enumerate(pts):
        key = (int(i), int(j), int(k))
        if key in out:
            raise ValueError(f"kirchhoff_box: duplicate sensor point {key}")
        out[key] = n
    return out


def compute_box(run: dict, freqs_hz, *, c_air: float, rho_air: float) -> dict:
    """FFT the quarter box records and build the full box P1/DP0 traces."""
    freqs = np.asarray(freqs_hz, dtype=float)
    if freqs.ndim != 1 or freqs.size == 0 or not np.all(np.isfinite(freqs)) or np.any(freqs <= 0):
        raise ValueError("kirchhoff_box: freqs_hz must be a non-empty finite positive 1-D array")
    dt = float(run["dt_s"])
    traces = {
        "p": fourier_coefficient(run["p"], dt, freqs),
        "ux": fourier_coefficient(run["ux"], dt, freqs),
        "uy": fourier_coefficient(run["uy"], dt, freqs),
        "uz": fourier_coefficient(run["uz"], dt, freqs),
    }
    lookup = _sensor_lookup(run["sensor_points_ijk"])
    geom = build_quarter_unfold(run["box"], run["origin_m"], run["dx_m"],
                                span=str(run.get("span", "quarter")))
    nf = freqs.size
    n_v = len(geom["vertices_m"])
    n_e = len(geom["elements"])
    p1 = np.empty((nf, n_v), dtype=np.complex128)
    dp0 = np.empty((nf, n_e), dtype=np.complex128)
    q = geom["quarter_index"]
    signs = geom["signs"]
    elems = geom["elements"]
    normals = geom["face_normals"]
    cols_all = np.empty((n_v,), dtype=np.int64)
    for v in range(n_v):
        key = (int(q[v, 0]), int(q[v, 1]), int(q[v, 2]))
        try:
            cols_all[v] = lookup[key]
        except KeyError:
            raise ValueError(
                "kirchhoff_box: the box record does not cover quarter node "
                f"{key}; the sensor mask and the box bounds disagree") from None
    for f in range(nf):
        p1[f] = traces["p"][f, cols_all]
        u = np.column_stack([
            signs[:, 0] * traces["ux"][f, cols_all],
            signs[:, 1] * traces["uy"][f, cols_all],
            signs[:, 2] * traces["uz"][f, cols_all],
        ])
        omega = 2.0 * np.pi * float(freqs[f])
        u_e = u[elems]                                      # (ne, 3, 3) vertex vectors
        u_mean = (u_e * normals[:, None, :]).sum(axis=(1, 2)) / 3.0
        dp0[f] = 1j * omega * float(rho_air) * u_mean
    return {
        "schema": TRACES_SCHEMA,
        "freqs_hz": freqs,
        "vertices_m": geom["vertices_m"],
        "elements": geom["elements"],
        "pressure_p1": p1,
        "dpdn_dp0": dp0,
        "face_normals": normals,
        "c_air": float(c_air),
        "rho_air": float(rho_air),
        "span": geom["span"],
        "box": geom["box"],
        "box_volume_m3": float(geom["volume_m3"]),
        "n_sensor_points": int(np.asarray(run["sensor_points_ijk"]).shape[0]),
        "sensor_points_ijk": np.asarray(run["sensor_points_ijk"], dtype=np.int32),
        "convention": "e^{-i omega t}; dp/dn = i omega rho (u . n), n outward",
    }


def load_run_npz(path: str | Path) -> dict:
    """Load a ``kwave_run`` npz, parsing its JSON metadata fields."""
    data = np.load(Path(path), allow_pickle=False)
    run = {k: data[k] for k in data.files}
    for key in ("faces", "box", "pulse", "voxel_summary", "source_component_shapes"):
        value = run.get(key)
        if isinstance(value, np.ndarray) and value.dtype.kind in "US":
            text = str(value.item())
            run[key] = json.loads(text) if text else None
    return run


def write_box_npz(path: str | Path, box: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {k: v for k, v in box.items() if k not in ("face_normals", "convention")}
    np.savez_compressed(path, **payload,
                        convention=np.array(box["convention"]))
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Unfold the quarter Kirchhoff box")
    parser.add_argument("--run", required=True, help="kwave_run output .npz")
    parser.add_argument("--freqs-hz", required=True,
                        help="comma-separated frequencies (Hz)")
    parser.add_argument("--c", type=float, default=343.0, dest="c_air")
    parser.add_argument("--rho", type=float, default=1.2, dest="rho_air")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    freqs = [float(x) for x in str(args.freqs_hz).replace(";", ",").split(",") if x.strip()]
    run = load_run_npz(args.run)
    box = compute_box(run, freqs, c_air=args.c_air, rho_air=args.rho_air)
    write_box_npz(args.out, box)
    print(f"RESULT_BOX status=ok n_freqs={box['freqs_hz'].size} n_vertices="
          f"{len(box['vertices_m'])} n_elements={len(box['elements'])} "
          f"volume={box['box_volume_m3']:.6e} out={args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
