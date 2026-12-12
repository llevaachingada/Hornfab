"""k-Wave PSTD run for the Lane B spike (plan §4, B2).

FDTD-side module (``.venv-fdtd``): builds ``kWaveGrid``/``kWaveMedium`` from the voxel
model, applies the rigid mirror slabs, runs the k-Wave C++/CUDA binary, and records the
quarter Kirchhoff box.  It never writes a wave-update kernel; k-Wave solves.

Settled choices implemented here (plan §4):

* ``c = 343 m/s`` everywhere; ``rho = rho_air`` in air and ``rho_air * wall_rho_ratio``
  in the wall (density contrast only, so the CFL is unchanged).  ``BonA = 0`` (linear);
* velocity source ``source.u_mask`` on the throat-plane nodes inside the throat radius,
  driven in ``z`` by a Gaussian-modulated pulse whose amplitude spectrum is -20 dB at
  20 kHz relative to its own peak;
* PML outside the user grid (``pml_inside=False``) with ``pml_size`` per axis; the two
  mirror faces are shielded by the rigid slabs, so only the four open faces see fluid;
* Kirchhoff box two nodes inside the open faces plus the two mirror planes; ``p`` and the
  three velocity components are recorded.  The velocity is recorded as
  ``u_non_staggered`` (k-Wave's interpolated velocity on the pressure nodes): the raw
  staggered component sits half a cell off the face, which at PPW 4 is a 45 degree phase
  error in ``dp/dn``;
* CFL 0.3, a 25 ms record, and one random axial sub-cell translation per run (seed stored).

GPU runs go through :func:`tools.hf.research_env.gpu_job` (canonical lock, refuse policy).
The FDTD venv does not install PyYAML, so ``research_env.write_provenance`` cannot run
here; this module writes the same provenance schema locally and says so.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

# Make the sibling voxelizer and the shared research helper importable whether this file
# is executed as a script or imported by the engine test.
_TOOLS = Path(__file__).resolve().parents[1]
for _p in (str(Path(__file__).resolve().parent), str(_TOOLS / "hf")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import voxelize  # noqa: E402

from kwave.kgrid import kWaveGrid  # noqa: E402
from kwave.kmedium import kWaveMedium  # noqa: E402
from kwave.ksensor import kSensor  # noqa: E402
from kwave.ksource import kSource  # noqa: E402
from kwave.kspaceFirstOrder3D import kspaceFirstOrder3D  # noqa: E402
from kwave.options.simulation_execution_options import SimulationExecutionOptions  # noqa: E402
from kwave.options.simulation_options import SimulationOptions  # noqa: E402

__all__ = [
    "RUN_SCHEMA", "DEFAULT_RECORD_S", "DEFAULT_CFL", "DEFAULT_PML_SIZE",
    "PULSE_F0_HZ", "PULSE_MINUS20DB_HZ", "PULSE_AMPLITUDE_M_S",
    "SHARP_RHO0_REFUSAL", "gaussian_modulated_pulse", "box_sensor_mask",
    "fortran_source_permutation", "reorder_source_rows", "run_case", "build_and_run",
    "write_run_npz", "main",
]

RUN_SCHEMA = "fdtd_kwave_run_v1"
#: Typed refusal for the measured-unsupported sharp-density path (B3, 2026-12-11).
SHARP_RHO0_REFUSAL = (
    "kwave_run: smooth_rho0=False is numerically unstable at the tested contrasts "
    "(1000:1 and 100:1 slab/wall, with and without a one-node slab gap; measured "
    "1e32-1e34, B3 2026-12-11); the F-0 sharp-density reopen is closed; "
    "smooth_rho0=True is the only supported path")
DEFAULT_RECORD_S = 0.025
DEFAULT_CFL = 0.3
DEFAULT_PML_SIZE = 10
PULSE_F0_HZ = 10000.0
PULSE_MINUS20DB_HZ = 20000.0
PULSE_AMPLITUDE_M_S = 1.0e-3


def gaussian_modulated_pulse(t_s, *, f0_hz: float = PULSE_F0_HZ,
                             minus20db_hz: float = PULSE_MINUS20DB_HZ,
                             amplitude: float = PULSE_AMPLITUDE_M_S) -> np.ndarray:
    """Gaussian-modulated sine with amplitude -20 dB at ``minus20db_hz``.

    The positive-frequency envelope is ``exp(-2*pi**2*sigma**2*(f-f0)**2)``; requiring
    ``exp(-2*pi**2*sigma**2*(f20-f0)**2) = 0.1`` gives
    ``sigma = sqrt(ln 10) / (pi * sqrt(2) * (f20 - f0))``.  The pulse starts at ``4 sigma``
    so the record begins from (numerically) zero and its mean is zero.
    """
    t = np.asarray(t_s, dtype=float)
    df = float(minus20db_hz) - float(f0_hz)
    if not (np.isfinite(df) and df > 0.0):
        raise ValueError("kwave_run: minus20db_hz must exceed f0_hz")
    sigma = np.sqrt(np.log(10.0)) / (np.pi * np.sqrt(2.0) * df)
    t0 = 4.0 * sigma
    return float(amplitude) * np.exp(-0.5 * ((t - t0) / sigma) ** 2) * np.sin(
        2.0 * np.pi * float(f0_hz) * (t - t0))


def _pulse_metadata(t_s, f0_hz, minus20db_hz) -> dict:
    df = float(minus20db_hz) - float(f0_hz)
    sigma = float(np.sqrt(np.log(10.0)) / (np.pi * np.sqrt(2.0) * df))
    return {"model": "gaussian_modulated_sine", "f0_hz": float(f0_hz),
            "minus20db_hz": float(minus20db_hz), "sigma_s": sigma,
            "t0_s": 4.0 * sigma, "amplitude_m_s": PULSE_AMPLITUDE_M_S,
            "definition": ("envelope exp(-((t-t0)/sigma)^2/2) * sin(2*pi*f0*(t-t0)); "
                           "positive-frequency amplitude at minus20db_hz is 0.1 of the peak")}


def box_sensor_mask(shape, box) -> tuple[np.ndarray, dict]:
    """Six Kirchhoff faces of the box, plus per-face sensor-column lattices (F order)."""
    mask = np.zeros(shape, dtype=bool)
    i0, i1 = int(box["i0"]), int(box["i1"])
    j0, j1 = int(box["j0"]), int(box["j1"])
    k0, k1 = int(box["k0"]), int(box["k1"])
    mask[i0, j0:j1 + 1, k0:k1 + 1] = True
    mask[i1, j0:j1 + 1, k0:k1 + 1] = True
    mask[i0:i1 + 1, j0, k0:k1 + 1] = True
    mask[i0:i1 + 1, j1, k0:k1 + 1] = True
    mask[i0:i1 + 1, j0:j1 + 1, k0] = True
    mask[i0:i1 + 1, j0:j1 + 1, k1] = True
    # k-Wave's binary sensor order is Fortran order of the mask (x fastest).
    points = np.argwhere(mask)                       # C order (z fastest)
    order = np.lexsort((points[:, 0], points[:, 1], points[:, 2]))  # z, then y, then x
    points = points[order]
    index_of: dict[tuple[int, int, int], int] = {
        (int(i), int(j), int(k)): n for n, (i, j, k) in enumerate(points)}

    # Build explicit (na, nb) lattices; only the two axes vary per face.
    def face_ij(i_idx, j_idx, k_idx):
        arr = np.empty((len(i_idx), len(j_idx)), dtype=np.int32)
        for a, i in enumerate(i_idx):
            for b, j in enumerate(j_idx):
                arr[a, b] = index_of[(int(i), int(j), int(k_idx[0]))]
        return arr

    def face_ik(i_idx, j_val, k_idx):
        arr = np.empty((len(i_idx), len(k_idx)), dtype=np.int32)
        for a, i in enumerate(i_idx):
            for b, k in enumerate(k_idx):
                arr[a, b] = index_of[(int(i), int(j_val), int(k))]
        return arr

    def face_jk(i_val, j_idx, k_idx):
        arr = np.empty((len(j_idx), len(k_idx)), dtype=np.int32)
        for a, j in enumerate(j_idx):
            for b, k in enumerate(k_idx):
                arr[a, b] = index_of[(int(i_val), int(j), int(k))]
        return arr

    faces = {
        "x0": face_jk(i0, range(j0, j1 + 1), range(k0, k1 + 1)),
        "x1": face_jk(i1, range(j0, j1 + 1), range(k0, k1 + 1)),
        "y0": face_ik(range(i0, i1 + 1), j0, range(k0, k1 + 1)),
        "y1": face_ik(range(i0, i1 + 1), j1, range(k0, k1 + 1)),
        "z0": face_ij(range(i0, i1 + 1), range(j0, j1 + 1), [k0]),
        "z1": face_ij(range(i0, i1 + 1), range(j0, j1 + 1), [k1]),
    }
    return mask, {"points_ijk": points.astype(np.int32), "faces": faces,
                  "box": {"i0": i0, "i1": i1, "j0": j0, "j1": j1, "k0": k0, "k1": k1}}


def _density(model: dict) -> np.ndarray:
    solid = np.asarray(model["solid_mask"], dtype=bool)
    rho = float(model["rho_air"]) * (1.0 + (float(model["wall_rho_ratio"]) - 1.0) * solid)
    return rho.astype(np.float64)


def _engine_versions() -> dict:
    out = {"python": platform.python_version(), "platform": platform.platform()}
    try:
        import kwave
        out["kwave_python"] = str(kwave.__version__)
    except Exception:  # noqa: BLE001 - provenance is best effort
        out["kwave_python"] = "unknown"
    for name in ("trimesh", "numpy", "scipy", "h5py"):
        try:
            out[name] = __import__(name).__version__
        except Exception:  # noqa: BLE001
            out[name] = "unknown"
    binary_dir = Path(__file__).resolve().parents[2] / ".venv-fdtd" / "Lib" / "site-packages"
    binary_dir = binary_dir / "kwave" / "bin" / "windows"
    hashes = {}
    for exe in ("kspaceFirstOrder-omp.exe", "kspaceFirstOrder-cuda.exe"):
        path = binary_dir / exe
        if path.is_file():
            hashes[exe] = {"bytes": int(path.stat().st_size),
                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper()}
    out["kspace_binaries"] = hashes
    return out


def _write_provenance(out_dir: Path, cmd: str, extra: dict) -> Path:
    """Same ``hf_research_provenance_v1`` schema as ``tools/hf/research_env.py``.

    That helper imports ``hornlab_search.search.evaluate`` (and PyYAML), which the
    isolated FDTD venv does not install; this local writer records the same fields it
    can, plus the engine versions and binary hashes.  The note is explicit, not silent.
    """
    code_root = Path(__file__).resolve().parents[2]
    git_head = "unknown"
    dirty = "unknown"
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(code_root),
                              capture_output=True, timeout=30, check=False)
        if head.returncode == 0 and head.stdout.strip():
            git_head = head.stdout.decode("utf-8", "replace").strip()
        diff = subprocess.run(["git", "diff", "HEAD"], cwd=str(code_root),
                              capture_output=True, timeout=60, check=False)
        if diff.returncode == 0:
            dirty = hashlib.sha256(diff.stdout).hexdigest()
    except (OSError, subprocess.SubprocessError):
        pass
    payload = {
        "schema": "hf_research_provenance_v1",
        "command": cmd,
        "code_root": str(code_root),
        "git_head": git_head,
        "dirty_diff_sha256": dirty,
        "lib_shas": {"note": "BEM libraries are not installed in .venv-fdtd"},
        "engine_versions": _engine_versions(),
        "executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "blas_env": {name: os.environ.get(name) for name in (
            "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")},
        "kwave_force_cpu": os.environ.get("KWAVE_FORCE_CPU"),
        "argv": list(sys.argv),
        "started_utc": extra.pop("started_utc", None),
        "ended_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "provenance_note": (
            "tools/hf/research_env.write_provenance is not importable under .venv-fdtd "
            "because PyYAML is not installed there; this file records the same schema "
            "locally, including engine versions and k-Wave binary hashes"),
        "extra": extra,
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"provenance_kwave_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
                    encoding="utf-8")
    return path


def _source_direction(value, n_sources: int, name: str) -> np.ndarray:
    """Normalise a per-node source component to ``(1, 1)`` or ``(n_sources, 1)``.

    Accepted: a scalar, ``(1,)``, ``(1,1)`` or a single row (uniform direction), or
    ``(n_sources, 1)`` (one direction per source node).  A full time matrix is rejected
    here because the Gaussian is applied by the caller; silently accepting a wrong shape
    would drop components.
    """
    if value is None:
        rows = 1 if n_sources <= 1 else n_sources
        return np.zeros((rows, 1), dtype=float)
    arr = np.asarray(value, dtype=float)
    if arr.ndim == 0:
        arr = arr.reshape(1, 1)
    elif arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    if arr.ndim != 2 or arr.shape[1] != 1:
        raise ValueError(
            f"kwave_run: {name} must be (n_sources, 1) or a single uniform row; got "
            f"{arr.shape}")
    if arr.shape[0] == 1:
        return arr
    if arr.shape[0] != n_sources:
        raise ValueError(
            f"kwave_run: {name} has {arr.shape[0]} rows but the source mask has "
            f"{n_sources} nodes; expected (1, 1) or ({n_sources}, 1)")
    return arr


def fortran_source_permutation(mask) -> np.ndarray:
    """Return the C-order row index for each k-Wave (Fortran-order) source row.

    ``kWaveSimulation`` builds ``source_mask_index`` with
    ``np.where(mask.flatten(order="F") != 0)`` (``kwave.utils.matlab.matlab_find``), so the
    per-node source rows k-Wave consumes are in Fortran order (x fastest).  A model stores
    its per-node directions from ``np.argwhere`` (C order); this permutation maps the C
    order to the k-Wave order.  ``perm[m]`` is the C row of the m-th Fortran-order point.
    """
    mask = np.asarray(mask, dtype=bool)
    c_points = np.argwhere(mask)                     # C order, C-flat increasing
    c_flat = np.ravel_multi_index(c_points.T, mask.shape, order="C")
    f_flat = np.flatnonzero(mask.ravel(order="F"))   # k-Wave row order
    f_points = np.unravel_index(f_flat, mask.shape, order="F")
    f_cflat = np.ravel_multi_index(f_points, mask.shape, order="C")
    perm = np.searchsorted(c_flat, f_cflat)
    if not np.array_equal(c_flat[perm], f_cflat):
        raise RuntimeError("kwave_run: the Fortran source permutation is not a bijection")
    return perm


def reorder_source_rows(values, mask) -> np.ndarray:
    """Reorder per-node source rows from the model's C order to k-Wave's Fortran order.

    A ``(1, N)`` uniform direction is returned unchanged (the existing piston path); an
    ``(n, N)`` per-node matrix is reordered on its first axis.
    """
    arr = np.asarray(values)
    if arr.ndim == 1:
        arr = arr[:, None]
    if arr.shape[0] == 1:
        return arr
    perm = fortran_source_permutation(mask)
    if arr.shape[0] != len(perm):
        raise ValueError(
            f"kwave_run: source rows {arr.shape[0]} != mask nodes {len(perm)}")
    return arr[perm]


def run_case(model: dict, *, device: str = "cpu", record_seconds: float = DEFAULT_RECORD_S,
             cfl: float = DEFAULT_CFL, pml_size=DEFAULT_PML_SIZE,
             num_threads: int | None = None, data_path: str | Path | None = None,
             tag: str = "run", smooth_rho0: bool = True) -> dict:
    """Run one k-Wave case from a voxel model; return the npz payload (no I/O).

    ``smooth_rho0`` defaults to True (the historical path); set it False to remove the
    density smoothing that couples a 1000:1 slab/wall into adjacent source nodes.  The
    value is recorded in the payload.
    """
    if device not in ("cpu", "gpu"):
        raise ValueError("kwave_run: device must be 'cpu' or 'gpu'")
    if device == "gpu" and str(os.environ.get("KWAVE_FORCE_CPU", "")).strip() == "1":
        raise RuntimeError(
            "kwave_run: KWAVE_FORCE_CPU=1 forces the OMP binary; unset it before a GPU run")
    if not smooth_rho0:
        raise RuntimeError(SHARP_RHO0_REFUSAL)
    shape = tuple(int(v) for v in model["shape"])
    dx = float(model["dx_m"])
    c_air = float(model["c_air"])
    # Scalar sound speed: k-wave-python 0.6.2's heterogeneous-c source scaling path is
    # broken (`source_val.size[0]` on an int), and the medium is homogeneous anyway.
    rho = _density(model)
    kgrid = kWaveGrid(list(shape), [dx, dx, dx])
    kgrid.makeTime(c_air, cfl=float(cfl))
    dt = float(kgrid.dt)
    nt = int(np.ceil(float(record_seconds) / dt))
    if nt < 8:
        raise ValueError("kwave_run: record_seconds is too short for the chosen dx")
    kgrid.setTime(nt, dt)
    t = np.arange(nt, dtype=float) * dt

    source = kSource()
    source.u_mask = np.asarray(model["source_mask"], dtype=bool)
    n_sources = int(source.u_mask.sum())
    if n_sources == 0:
        raise ValueError("kwave_run: source_mask is empty")
    waveform = gaussian_modulated_pulse(t)
    per_node = any(model.get(k) is not None
                   for k in ("source_ux", "source_uy", "source_uz"))
    if per_node:
        # Model arrays are C order (np.argwhere); k-Wave consumes source rows in Fortran
        # order.  Reorder before multiplying by the Gaussian.
        ux_dir = reorder_source_rows(
            _source_direction(model.get("source_ux"), n_sources, "source_ux"),
            source.u_mask)
        uy_dir = reorder_source_rows(
            _source_direction(model.get("source_uy"), n_sources, "source_uy"),
            source.u_mask)
        uz_dir = reorder_source_rows(
            _source_direction(model.get("source_uz"), n_sources, "source_uz"),
            source.u_mask)
        # kSource accepts (n_sources, Nt) when the row count matches the mask nodes, or
        # (1, Nt) for a uniform direction.  The Gaussian is applied row-wise.
        source.ux = ux_dir * waveform[None, :]
        source.uy = uy_dir * waveform[None, :]
        source.uz = uz_dir * waveform[None, :]
        source_mode = "per_node"
    else:
        # Existing throat-piston path: a uniform (1, Nt) row, zero x/y components.
        # kSource.validate reads every u component once any of them is set.
        row = waveform.reshape(1, -1)
        source.ux = np.zeros_like(row)
        source.uy = np.zeros_like(row)
        source.uz = row
        source_mode = "uniform"
    source_component_shapes = {
        name: list(np.asarray(getattr(source, name)).shape)
        for name in ("ux", "uy", "uz")
    }

    sensor_mask, layout = box_sensor_mask(shape, model["box"])
    sensor = kSensor(mask=sensor_mask)
    sensor.record = ["p", "u_non_staggered"]

    if isinstance(pml_size, int):
        pml = [int(pml_size)] * 3
    else:
        pml = [int(v) for v in pml_size]
        if len(pml) != 3:
            raise ValueError("kwave_run: pml_size must be an int or a 3-sequence")
    data_path = Path(data_path) if data_path is not None else Path.cwd()
    data_path.mkdir(parents=True, exist_ok=True)
    sim_opts = SimulationOptions(
        pml_size=pml, pml_inside=False, save_to_disk=True, data_cast="single",
        create_log=False, smooth_p0=False, smooth_c0=False,
        # A 1000:1 density step is numerically unstable with the k-space correction
        # (measured: 1e33 blow-up without smoothing, finite with it).  The smoothing
        # spreads the transition over the k-Wave window; the asymptotic contrast is
        # unchanged and the F-0 100x/1000x comparison uses the same setting.
        smooth_rho0=bool(smooth_rho0),
        data_path=str(data_path),
        input_filename=f"{tag}_in.h5", output_filename=f"{tag}_out.h5",
    )
    exec_opts = SimulationExecutionOptions(
        is_gpu_simulation=(device == "gpu"),
        num_threads=None if num_threads is None else int(num_threads),
        verbose_level=1,
    )
    t0 = time.perf_counter()
    try:
        out = kspaceFirstOrder3D(
            kgrid=kgrid, medium=kWaveMedium(sound_speed=c_air, density=rho, BonA=None),
            source=source, sensor=sensor,
            simulation_options=sim_opts, execution_options=exec_opts)
    except (ValueError, TypeError, AssertionError) as exc:
        raise RuntimeError(
            "kwave_run: kSource rejected the source matrices "
            f"(mask={n_sources} nodes, ux={source_component_shapes['ux']}, "
            f"uy={source_component_shapes['uy']}, uz={source_component_shapes['uz']}); "
            f"kSource said: {exc}") from exc
    wall_s = time.perf_counter() - t0

    keys = ("p", "ux_non_staggered", "uy_non_staggered", "uz_non_staggered")
    missing = [k for k in keys if k not in out]
    if missing:
        raise RuntimeError(f"kwave_run: k-Wave output lacks {missing}; got {sorted(out)}")
    traces = {k: np.asarray(out[k], dtype=np.float32) for k in keys}
    n_sensor = int(layout["points_ijk"].shape[0])
    for k, arr in traces.items():
        if arr.shape != (nt, n_sensor):
            raise RuntimeError(f"kwave_run: {k} shape {arr.shape} != ({nt}, {n_sensor})")
    points = np.asarray(layout["points_ijk"], dtype=np.int32)
    origin = np.asarray(model["origin_m"], dtype=float)
    sensor_xyz = origin[None, :] + points.astype(float) * dx

    payload = {
        "schema": RUN_SCHEMA,
        "p": traces["p"], "ux": traces["ux_non_staggered"],
        "uy": traces["uy_non_staggered"], "uz": traces["uz_non_staggered"],
        "velocity_grid": "non_staggered",
        "dt_s": dt, "t_s": t, "nt": nt,
        "dx_m": dx, "origin_m": origin, "shape": shape,
        "sensor_points_ijk": points, "sensor_xyz_m": sensor_xyz,
        "box": layout["box"], "faces": layout["faces"],
        "source_plane_index": int(model["source_plane_index"]),
        "source_nodes": int(np.asarray(model["source_mask"]).sum()),
        "source_mode": source_mode,
        "source_row_order": ("model=C; kwave=fortran(F)" if source_mode == "per_node"
                             else "uniform"),
        "source_component_shapes": source_component_shapes,
        "source_kind": model.get("source_kind", "throat_piston"),
        "source_radius_m": float(model["source_radius_m"]),
        "source_z_m": float(model["source_z_m"]),
        "c_air": c_air, "rho_air": float(model["rho_air"]),
        "wall_rho_ratio": float(model["wall_rho_ratio"]),
        "ppw": model.get("ppw"), "fmax_hz": model.get("fmax_hz"),
        "seed": int(model.get("seed", 0)), "offset_m": model.get("offset_m"),
        "span": model.get("span", "quarter"),
        "i_sym": int(model["i_sym"]), "j_sym": int(model["j_sym"]),
        "device": device, "cfl": float(cfl), "record_seconds": float(record_seconds),
        "smooth_rho0": bool(smooth_rho0),
        "pml_size": pml, "wall_seconds": wall_s,
        "pulse": _pulse_metadata(t, PULSE_F0_HZ, PULSE_MINUS20DB_HZ),
        "mesh_path": model.get("mesh_path"),
        "fidelity": f"fdtd_kwave_ppw{model.get('ppw')}",
    }
    return payload


def write_run_npz(path, payload: dict) -> Path:
    """Write a ``run_case`` payload in the shared ``fdtd_kwave_run_v1`` npz schema.

    Dict-valued metadata (``box``, ``pulse``, ``source_component_shapes``, ``faces``,
    ``voxel_summary``) is stored as JSON and ``None`` as an empty string, so
    ``np.load(allow_pickle=False)`` works; the trace arrays stay float32.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    arrays = {}
    for key, value in payload.items():
        if key in ("faces", "voxel_summary"):
            continue
        if value is None:
            # An empty string keeps np.load(allow_pickle=False) usable; object
            # arrays (None, bare dicts) make the whole npz unreadable without pickle.
            arrays[key] = np.array("")
        elif isinstance(value, dict):
            arrays[key] = np.array(json.dumps(value, sort_keys=True, default=str))
        else:
            arrays[key] = value
    faces = payload.get("faces") or {}
    faces_json = json.dumps({k: np.asarray(v).tolist() for k, v in faces.items()},
                            sort_keys=True, default=str)
    summary = payload.get("voxel_summary") or {}
    np.savez_compressed(out, **arrays, faces=np.array(faces_json),
                        voxel_summary=np.array(json.dumps(summary, sort_keys=True,
                                                          default=str)))
    return out


def build_and_run(*, mesh_path, ppw: float, fmax_hz: float, seed: int, device: str,
                  span: str = "quarter", out_path=None, data_path=None,
                  record_seconds: float = DEFAULT_RECORD_S, cfl: float = DEFAULT_CFL,
                  pml_size=DEFAULT_PML_SIZE, wall_rho_ratio: float = 1000.0,
                  wall_seal_layers: int = 0, num_threads: int | None = None,
                  margin_m: float | None = None,
                  throat_radius_m: float | None = None,
                  throat_z_m: float | None = None,
                  smooth_rho0: bool = True) -> dict:
    """Voxelize, run and (when ``out_path`` is given) write the run npz + provenance."""
    dx = float(voxelize.DEFAULT_C_AIR) / (float(ppw) * float(fmax_hz))
    model = voxelize.build_model(
        mesh_path, dx=dx, seed=int(seed), span=span, margin_m=margin_m,
        wall_rho_ratio=float(wall_rho_ratio), wall_seal_layers=int(wall_seal_layers),
        throat_radius_m=throat_radius_m, throat_z_m=throat_z_m)
    model["ppw"] = float(ppw)
    model["fmax_hz"] = float(fmax_hz)
    out_dir = Path(out_path).parent if out_path is not None else Path.cwd()
    tag = f"{Path(mesh_path).stem}_ppw{ppw:g}_seed{int(seed)}"
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if device == "gpu":
        from research_env import gpu_job
        cmd = f"kwave_run device=gpu mesh={mesh_path} ppw={ppw:g} seed={seed}"
        with gpu_job(cmd):
            payload = run_case(model, device=device, record_seconds=record_seconds,
                               cfl=cfl, pml_size=pml_size, num_threads=num_threads,
                               data_path=data_path, tag=tag, smooth_rho0=smooth_rho0)
    else:
        payload = run_case(model, device=device, record_seconds=record_seconds, cfl=cfl,
                           pml_size=pml_size, num_threads=num_threads,
                           data_path=data_path, tag=tag, smooth_rho0=smooth_rho0)

    payload["voxel_summary"] = {k: model[k] for k in (
        "mesh_volume_m3", "voxel_solid_volume_m3", "volume_ratio_voxel_over_mesh",
        "volume_within_2pct", "thickening", "leak", "mouth_plane")}
    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        write_run_npz(out_path, payload)
        _write_provenance(out_dir, cmd=f"kwave_run out={out_path}",
                          extra={"mesh_path": str(mesh_path), "ppw": ppw,
                                 "fmax_hz": fmax_hz, "seed": seed, "device": device,
                                 "started_utc": started, "wall_seconds": payload["wall_seconds"],
                                 "voxel_leak": model["leak"]["status"]})
    print(f"RESULT_KWAVE status=ok device={device} grid={shape_text(payload['shape'])} "
          f"nt={payload['nt']} dt={payload['dt_s']:.6g} sensor_points="
          f"{payload['sensor_points_ijk'].shape[0]} wall_s={payload['wall_seconds']:.3f}")
    print(f"RESULT_KWAVE pulse_f0={PULSE_F0_HZ:g} minus20db={PULSE_MINUS20DB_HZ:g} "
          f"velocity_grid={payload['velocity_grid']}")
    return payload


def shape_text(shape) -> str:
    return "x".join(str(int(v)) for v in shape)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the Lane B k-Wave PSTD case")
    parser.add_argument("--mesh", required=True)
    parser.add_argument("--ppw", type=float, required=True)
    parser.add_argument("--fmax", type=float, default=18000.0, dest="fmax_hz")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    parser.add_argument("--span", choices=("quarter", "full"), default="quarter")
    parser.add_argument("--out", required=True)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--record-seconds", type=float, default=DEFAULT_RECORD_S)
    parser.add_argument("--cfl", type=float, default=DEFAULT_CFL)
    parser.add_argument("--pml-size", type=int, default=DEFAULT_PML_SIZE)
    parser.add_argument("--wall-rho-ratio", type=float, default=1000.0)
    parser.add_argument("--wall-seal-layers", type=int, default=0)
    parser.add_argument("--num-threads", type=int, default=None)
    parser.add_argument("--margin-m", type=float, default=None)
    parser.add_argument("--throat-radius-mm", type=float, default=None)
    parser.add_argument("--throat-z-mm", type=float, default=None)
    parser.add_argument("--no-smooth-rho0", dest="smooth_rho0", action="store_false",
                        help="disable k-Wave density smoothing (sharp slab/wall)")
    parser.set_defaults(smooth_rho0=True)
    args = parser.parse_args(argv)
    build_and_run(
        mesh_path=args.mesh, ppw=args.ppw, fmax_hz=args.fmax_hz, seed=args.seed,
        device=args.device, span=args.span, out_path=args.out,
        data_path=args.data_dir, record_seconds=args.record_seconds, cfl=args.cfl,
        pml_size=args.pml_size, wall_rho_ratio=args.wall_rho_ratio,
        wall_seal_layers=args.wall_seal_layers, num_threads=args.num_threads,
        margin_m=args.margin_m,
        throat_radius_m=None if args.throat_radius_mm is None else args.throat_radius_mm * 1e-3,
        throat_z_m=None if args.throat_z_mm is None else args.throat_z_mm * 1e-3,
        smooth_rho0=args.smooth_rho0)
    return 0


if __name__ == "__main__":
    sys.exit(main())


