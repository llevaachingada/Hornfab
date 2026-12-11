"""WP-S1: offline tests for tools/bench/beat_quadrature_bench.py.

Pins the pure parts (orders, band-meta round trip, far-pair geometry, 6M comparison/screening)
and proves ``--dry-run`` never probes or calls the backend.  No GPU, no solver.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "bench" / "beat_quadrature_bench.py"

_spec = importlib.util.spec_from_file_location("beat_quadrature_bench", TOOL)
bench = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("beat_quadrature_bench", bench)
_spec.loader.exec_module(bench)

from hornlab_search.search.selftest import icosphere, write_sphere_msh  # noqa: E402
from hornlab_search.solve.base import arc_angles_deg  # noqa: E402


def _band_dir(root: Path, *, status: str = "hf_ok") -> Path:
    bdir = root / "designs" / "abc123" / "bands" / "A"
    bdir.mkdir(parents=True)
    pts, tris = icosphere(0.1, 0)
    mesh = bdir / "mesh.msh"
    write_sphere_msh(pts, tris, mesh)
    meta = {
        "schema": "hf_band_meta_v1", "band": "A", "design_hash": "abc123",
        "mode": "screen", "status": status,
        "freqs_hz": [8000.0, 12699.21], "f_max_hz": 12699.21, "epw": 6.0,
        "n_dof": 12, "n_triangles": 20, "quadrants": "1", "symmetry_plane": "yz+xz",
        "res_mm": {"throat": 2.0, "mouth": 8.0, "rear": 9.0},
        "bbox_m": [0.0, 0.0, 0.0, 0.2, 0.2, 0.2],
        "mesh_path": str(mesh),
        "solve_spec": {
            "mode": "screen", "freqs_hz": [8000.0, 12699.21], "backend": "beat_cuda",
            "gmres_tol": 1e-5, "extra": {"cuda_fused": True},
            "observation": {"distance_m": 10.0, "angle_count": 73, "balloon": True,
                            "balloon_points": 256},
        },
    }
    (bdir / "band_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return root / "designs" / "abc123"


def test_parse_orders_requires_the_reference_and_supported_values():
    assert bench.parse_orders("4,2,1,2") == [4, 2, 1]
    with pytest.raises(ValueError, match="include 4"):
        bench.parse_orders("1,2")
    with pytest.raises(ValueError, match="supported orders"):
        bench.parse_orders("3,4")


def test_band_meta_round_trip_rebuilds_spec_and_mesh(tmp_path):
    design_dir = _band_dir(tmp_path)
    paths = bench._band_meta_paths(str(design_dir))
    assert len(paths) == 1
    band = bench.load_band(paths[0])
    assert band["band"] == "A" and band["design_hash"] == "abc123"
    assert band["solve_spec"].freqs_hz == (8000.0, 12699.21)
    assert band["solve_spec"].observation.angle_count == 73
    assert band["solve_spec"].extra["cuda_fused"] is True
    assert band["mesh"].quadrants == "1"
    assert band["mesh"].symmetry_plane == "yz+xz"
    assert band["n_dof"] == 12


def test_band_meta_without_solve_spec_is_refused(tmp_path):
    design_dir = _band_dir(tmp_path)
    path = next((design_dir / "bands" / "A").glob("band_meta.json"))
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta.pop("solve_spec")
    path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(ValueError, match="solve_spec"):
        bench.load_band(path)


def test_dry_run_never_touches_the_backend(tmp_path, monkeypatch):
    design_dir = _band_dir(tmp_path)
    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise AssertionError("dry-run must not construct a backend")

    monkeypatch.setattr(bench, "_backend_for", boom)
    out = tmp_path / "bench"
    rc = bench.main(["--mesh-dir", str(design_dir), "--out", str(out), "--orders", "1,2,4",
                     "--dry-run"])
    assert rc == 0
    assert calls == []
    plan = json.loads((out / "bench_plan.json").read_text(encoding="utf-8"))
    assert plan["orders"] == [1, 2, 4]
    assert plan["reference_order"] == 4
    assert [b["band"] for b in plan["bands"]] == ["A"]
    assert plan["skipped"] == []


def test_far_pair_geometry_classifies_near_and_far():
    # T0/T1 are large and 10 m apart; T2/T3 are tiny and next to T0.
    xyz = np.asarray([
        [0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0],      # T0
        [10.0, 0.0, 0.0], [11.0, 0.0, 0.0], [10.0, 1.0, 0.0],   # T1
        [0.0, 0.001, 0.0], [0.001, 0.001, 0.0], [0.0, 0.002, 0.0],  # T2
        [0.0, 0.003, 0.0], [0.001, 0.003, 0.0], [0.0, 0.004, 0.0],  # T3
    ], dtype=float)
    tris = np.asarray([[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11]], dtype=np.int64)
    stats = bench.far_pair_stats(xyz, tris)
    assert stats["n_triangles"] == 4
    assert stats["n_pairs"] == 6
    # far: T0-T1, T1-T2, T1-T3
    assert stats["n_far_pairs"] == 3
    assert stats["far_pair_fraction"] == pytest.approx(0.5)
    # Far pairs: T0-T1, T1-T2, T1-T3.  Every triangle participates (T2/T3 via their T1 pairs).
    assert stats["n_triangles_with_far_pair"] == 4


def _metric_row(freq, bw_h=80.0, bw_v=50.0, on_axis=94.0, di=10.0, re_z=0.5, p_level=1.0):
    ang = arc_angles_deg(5)
    p = p_level * np.exp(1j * np.radians(ang))
    return {"freq_hz": freq, "bw_h_deg": bw_h, "bw_v_deg": bw_v, "on_axis_db": on_axis,
            "di_db": di, "re_z": re_z, "p_h": p, "p_v": p}


def test_compare_and_screening_bars():
    freqs = [8000.0, 12699.21]
    ref = [_metric_row(f) for f in freqs]
    same = [_metric_row(f) for f in freqs]
    worse = [_metric_row(f, bw_h=83.0) for f in freqs]
    compared = bench.compare_metrics({4: ref, 2: same, 1: worse})
    assert all(r["pass"] for r in compared[4])
    assert all(r["pass"] for r in compared[2])
    assert not any(r["pass"] for r in compared[1])
    assert bench.order_summary(2, compared[2])["screening_pass"] is True
    s2 = bench.order_summary(1, compared[1])
    assert s2["screening_pass"] is False
    assert s2["max_abs_bw_deg"] == pytest.approx(3.0)
    assert s2["checks"]["max_abs_bw"] is False


def test_compare_marks_a_small_on_axis_change_pass_and_a_large_one_fail():
    freqs = [8000.0, 12699.21]
    ref = [_metric_row(f, on_axis=94.0) for f in freqs]
    small = [_metric_row(f, on_axis=94.3) for f in freqs]
    large = [_metric_row(f, on_axis=96.0) for f in freqs]
    compared = bench.compare_metrics({4: ref, 2: small, 1: large})
    assert all(r["pass"] for r in compared[2])
    assert not any(r["pass"] for r in compared[1])


def test_metrics_for_frequency_reads_library_arrays():
    ang = arc_angles_deg(73)
    spl = 94.0 - (np.abs(ang) / 10.0) ** 2 * 6.0
    raw = SimpleNamespace(
        frequencies_hz=np.asarray([8000.0]),
        observation_angles_deg=ang,
        spl_db=np.stack([spl, spl], axis=0)[None, :, :],
        pressure_complex=np.stack([np.exp(1j * np.radians(ang)),
                                   np.exp(1j * np.radians(ang))], axis=0)[None, :, :],
        impedance=np.asarray([0.5 + 0.1j]),
        sphere_pressure_complex=None, sphere_theta_deg=None, sphere_phi_deg=None,
    )
    row = bench.metrics_for_frequency(raw, 0)
    assert row["freq_hz"] == 8000.0
    assert row["on_axis_db"] == pytest.approx(94.0)
    assert row["bw_h_deg"] == pytest.approx(row["bw_v_deg"])
    assert row["di_db"] is None
    # z = Z * (-i w)/(rho c); for Z = a + bi the real part is b*w/(rho c)
    assert row["re_z"] == pytest.approx(0.1 * 2.0 * np.pi * 8000.0
                                        / (bench.RHO_AIR * bench.C_AIR))
