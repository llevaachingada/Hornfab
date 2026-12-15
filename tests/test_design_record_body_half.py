"""Optional ``row_span`` on ``canonical_record_v2``: quarter bytes and explicit half records.

The half record is the existing generic grid representation (phi -90..+90, x >= 0, both
endpoint rows on x = 0, quadrants "14"), not a new shape law.  These tests pin the two
boundaries that matter: the historical quarter path is unchanged, and a declared half is
digest-gated and refused when its endpoint rows leave x = 0.
"""
from __future__ import annotations

import numpy as np
import pytest

from hornlab_search.design.generators import grid as G
from hornlab_search.design.generators import record_body as RB
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.geometry import record as R

WALL_MM = 3.0
ANGLE_DEG = 10.0


def _frustum_quarter(n_phi: int = 7, n_pts: int = 6,
                     r0: float = 18.0, r1: float = 120.0, length: float = 100.0) -> np.ndarray:
    """A simple quarter conical frustum: phi 0..90, x >= 0, last row on x = 0."""
    phi = np.linspace(0.0, 0.5 * np.pi, n_phi)
    s = np.linspace(0.0, 1.0, n_pts)
    radius = r0 + (r1 - r0) * s
    z = length * s
    points = np.empty((n_phi, n_pts, 3), dtype=float)
    for i, p in enumerate(phi):
        points[i, :, 0] = radius * np.cos(p)
        points[i, :, 1] = radius * np.sin(p)
        points[i, :, 2] = z
    points[0, :, 1] = 0.0       # phi = 0: H plane, y = 0
    points[-1, :, 0] = 0.0      # phi = 90: V plane, x = 0
    return points


def _half_from_quarter(quarter: np.ndarray) -> np.ndarray:
    """Mirror phi 0..90 into phi -90..+90, sharing the phi = 0 row."""
    negative = quarter[::-1][:-1] * np.array([1.0, -1.0, 1.0])
    return np.concatenate([negative, quarter], axis=0)


def _record(inner: np.ndarray) -> R.SurfaceRecord:
    inner = np.asarray(inner, dtype=float)
    return R.SurfaceRecord(inner=inner, arc_length_mm=np.zeros(inner.shape[:2]),
                           route="test", wall_thickness_mm=WALL_MM)


def test_quarter_without_row_span_keeps_the_old_bytes_and_meta():
    inner = _frustum_quarter()
    rec = _record(inner)
    old_digest = RB.points_digest(inner, rec.sampler_version)

    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG)
    assert "row_span" not in spec["rows"]
    assert spec["n_s"] == inner.shape[1]                 # historical record convention
    assert spec["rows"]["implementation_sha256"] == old_digest == rec.digest()

    out = RB.resolve_grid(spec, {})
    assert np.array_equal(out["inner_points"], inner)
    assert np.array_equal(out["outer_points"], G.grid_outer_points(inner, WALL_MM))
    assert set(out["meta"]) == {
        "quarter", "row_span", "source_auto_angle_deg", "mouth_w_mm", "mouth_h_mm",
        "x_span_mm", "record_digest", "host_digest", "edit", "knobs"}
    assert out["meta"]["quarter"] is True
    assert out["meta"]["row_span"] == "quarter"
    assert out["meta"]["record_digest"] == old_digest
    assert out["meta"]["host_digest"] == old_digest


def test_half_record_resolves_with_half_meta_and_endpoint_rows_on_x0():
    quarter = _frustum_quarter()
    half = _half_from_quarter(quarter)
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")

    assert spec["rows"]["row_span"] == "half"
    assert spec["n_s"] == half.shape[1] - 1              # grid convention: n_s + 1 stations
    assert spec["rows"]["implementation_sha256"] == RB.points_digest(
        half, rec.sampler_version, row_span="half")

    out = RB.resolve_grid(spec, {})
    meta = out["meta"]
    assert np.array_equal(out["inner_points"], half)
    assert meta["quarter"] is False
    assert meta["row_span"] == "half"
    assert meta["half_model"] is True
    assert meta["symmetry_plane"] == "yz"
    assert meta["quadrants"] == "14"
    assert meta["n_phi"] == half.shape[0]
    assert meta["n_phi_quarter"] == (half.shape[0] + 1) // 2
    assert meta["n_s"] == half.shape[1] - 1

    outer = out["outer_points"]
    assert np.array_equal(outer, G.grid_outer_points(half, WALL_MM, half=True))
    assert np.all(outer[0, :, 0] == 0.0)
    assert np.all(outer[-1, :, 0] == 0.0)
    assert np.all(outer[:, :, 0] >= -1e-9)
    RB.validate_grid_params(spec)


def test_half_span_metadata_reports_the_actual_asymmetric_vertical_span():
    """The owner's span rule: max(y) - min(y), signed extrema, centred envelope separate.

    A lower-half-only reduction is the F_dav-5 case: ``2 * max|y|`` cannot see it, while the
    actual span shrinks by exactly the reduction.
    """
    quarter = _frustum_quarter()
    half = _half_from_quarter(quarter)
    half[half.shape[0] // 2:, :, 1] *= 0.93          # lower half only (negative phi)
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")
    meta = RB.resolve_grid(spec, {})["meta"]
    outer_y = RB.resolve_grid(spec, {})["outer_points"][:, :, 1]
    y_min, y_max = float(np.min(outer_y)), float(np.max(outer_y))
    assert meta["mouth_y_min_mm"] == pytest.approx(y_min)
    assert meta["mouth_y_max_mm"] == pytest.approx(y_max)
    assert meta["mouth_h_mm"] == pytest.approx(y_max - y_min)
    assert meta["mouth_h_centered_mm"] == pytest.approx(2.0 * max(abs(y_min), abs(y_max)))
    assert y_max - y_min < 2.0 * max(abs(y_min), abs(y_max)) - 1.0   # the reduction is visible


@pytest.mark.parametrize("route", ["resolve", "validate"])
def test_half_record_with_tampered_digest_is_refused(route):
    half = _half_from_quarter(_frustum_quarter())
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")
    spec["rows"]["implementation_sha256"] = "0" * 64
    with pytest.raises(GeneratorError, match="digest"):
        if route == "resolve":
            RB.resolve_grid(spec, {})
        else:
            RB.validate_grid_params(spec)


@pytest.mark.parametrize("endpoint", [0, -1])
def test_half_record_endpoint_row_off_x0_is_refused(endpoint):
    half = _half_from_quarter(_frustum_quarter())
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")

    bad = np.asarray(spec["rows"]["points"], dtype=float)
    bad[endpoint, :, 0] = 1.0
    spec["rows"]["points"] = bad.tolist()
    spec["rows"]["implementation_sha256"] = RB.points_digest(
        bad, rec.sampler_version, row_span="half")

    with pytest.raises(GeneratorError, match="x = 0"):
        RB.resolve_grid(spec, {})
    with pytest.raises(GeneratorError, match="x = 0"):
        RB.validate_grid_params(spec)
    with pytest.raises(GeneratorError, match="x = 0"):
        RB.spec_from_record(_record(bad), wall_thickness_mm=WALL_MM,
                            source_auto_angle_deg=ANGLE_DEG, row_span="half")


def test_half_record_keeps_the_existing_record_edits_compatible():
    half = _half_from_quarter(_frustum_quarter())
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")
    host_height = RB.host_mouth_height_mm(half)
    edited = {**spec, "knobs": {"g_vt_mm": host_height + 20.0, "g_vt_hold": 0.0}}
    out = RB.resolve_grid(edited, {})
    assert out["meta"]["row_span"] == "half"
    assert RB.host_mouth_height_mm(out["inner_points"]) == pytest.approx(host_height + 20.0)
    assert np.all(out["outer_points"][0, :, 0] == 0.0)
    assert np.all(out["outer_points"][-1, :, 0] == 0.0)
    RB.validate_grid_params(edited)


def test_quarter_and_half_digests_do_not_collide_on_the_same_points():
    half = _half_from_quarter(_frustum_quarter())
    rec = _record(half)
    quarter_digest = RB.points_digest(half, rec.sampler_version, row_span="quarter")
    half_digest = RB.points_digest(half, rec.sampler_version, row_span="half")
    assert quarter_digest != half_digest
    assert RB.points_digest(half, rec.sampler_version) == quarter_digest == rec.digest()

    quarter_spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                                       source_auto_angle_deg=ANGLE_DEG, row_span="quarter")
    half_spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                                    source_auto_angle_deg=ANGLE_DEG, row_span="half")
    assert quarter_spec["rows"]["implementation_sha256"] != \
        half_spec["rows"]["implementation_sha256"]


def test_d0_half_from_quarter_preserves_the_quarter_surface():
    """The neutral D = 0 half must reproduce the parent quarter surface, not a new shape."""
    q = _frustum_quarter()
    h = _half_from_quarter(q)
    q_spec = RB.spec_from_record(_record(q), wall_thickness_mm=WALL_MM,
                                 source_auto_angle_deg=ANGLE_DEG)
    h_spec = RB.spec_from_record(_record(h), wall_thickness_mm=WALL_MM,
                                 source_auto_angle_deg=ANGLE_DEG, row_span="half")
    q_grid = RB.resolve_grid({"rows": q_spec["rows"], "wall_thickness_mm": WALL_MM}, {})
    h_grid = RB.resolve_grid({"rows": h_spec["rows"], "wall_thickness_mm": WALL_MM}, {})
    mid = q.shape[0] - 1
    assert np.allclose(h_grid["inner_points"][mid:], q_grid["inner_points"])
    assert np.allclose(h_grid["outer_points"][mid:], q_grid["outer_points"])
    mirror = q_grid["inner_points"][1:] * np.array([1.0, -1.0, 1.0])
    assert np.allclose(h_grid["inner_points"][:mid][::-1], mirror)
    assert h_grid["meta"]["quarter"] is False
    assert h_grid["meta"]["row_span"] == "half"
    assert h_grid["meta"]["quadrants"] == "14"
    assert q_grid["meta"]["quarter"] is True
    assert RB.points_digest(h, row_span="half") != RB.points_digest(q)


def test_unknown_row_span_is_refused():
    half = _half_from_quarter(_frustum_quarter())
    rec = _record(half)
    spec = RB.spec_from_record(rec, wall_thickness_mm=WALL_MM,
                               source_auto_angle_deg=ANGLE_DEG, row_span="half")
    for bad_span in ("full", None, "half_xz"):
        spec["rows"]["row_span"] = bad_span
        with pytest.raises(GeneratorError, match="row_span"):
            RB.resolve_grid(spec, {})
        with pytest.raises(GeneratorError, match="row_span"):
            RB.validate_grid_params(spec)
