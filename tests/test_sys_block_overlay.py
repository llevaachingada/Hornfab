"""CPU tests for the sys-block complex-field overlay (conversion, frame, raw sum, refusals).

Synthetic fixtures only: no GPU, mesher or native marker. Real-library numbers are produced by the
separate pre-registered diagnostic, not by this test module.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "docs" / "evidence" / "sys_block_2026-12-11"))

import library_overlay as O  # noqa: E402
from hornlab_search.compare.hornfab_side import accel_to_canonical  # noqa: E402
from hornlab_search.metrics import acoustic_v2  # noqa: E402
from hornlab_search.system import contracts  # noqa: E402
from hornlab_search.solve.base import arc_angles_deg  # noqa: E402

FREQS = np.array([400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1200.0, 1600.0])
ANGLES = arc_angles_deg(73)


def _theta_phi_dirs(n_theta: int = 5, n_phi: int = 8) -> np.ndarray:
    theta = np.linspace(0.0, np.pi, n_theta)
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)
    th, ph = np.meshgrid(theta, phi, indexing="ij")
    return np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)],
                    axis=-1).reshape(-1, 3)


def _cone_pattern(angle_deg: np.ndarray, width_deg: float) -> np.ndarray:
    return np.exp(-(np.asarray(angle_deg, dtype=float) / float(width_deg)) ** 2)


def _make_case(tmp_path: Path, name: str, *, design_hash: str = "abcdef012345",
               cone_pressure: np.ndarray | None = None,
               cone_pressure_v: np.ndarray | None = None,
               horn_pressure: np.ndarray | None = None,
               magnitude_only: bool = False, balloon_complex: bool = True,
               mesh_bytes: bytes = b"synthetic-mesh",
               mesh_bbox: list[float] | None = None,
               horn_mouth_center_m: list[float] | None = None) -> Path:
    case_dir = tmp_path / "cases" / name
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "mesh.msh").write_bytes(mesh_bytes)
    mesh_sha = hashlib.sha256(mesh_bytes).hexdigest()
    nf, na = FREQS.size, ANGLES.size
    horn = np.ones((nf, na), dtype=complex) if horn_pressure is None else horn_pressure
    cone = (np.ones((nf, na), dtype=complex) if cone_pressure is None else cone_pressure)
    pressure = np.zeros((nf, 3, 2, na), dtype=complex)
    pressure[:, 0, :, :] = horn[:, None, :]
    pressure[:, 1, :, :] = cone[:, None, :]
    if cone_pressure_v is not None:
        pressure[:, 1, 1, :] = np.asarray(cone_pressure_v, dtype=complex)
    pressure[:, 2, :, :] = 0.1 + 0.0j
    if magnitude_only:
        pressure = np.abs(pressure).astype(np.float64)
    dirs = _theta_phi_dirs()
    balloon = np.zeros((nf, 3, dirs.shape[0]), dtype=complex)
    balloon[:, 0, :] = horn[:, :1]
    balloon[:, 1, :] = cone[:, :1]
    balloon[:, 2, :] = 0.1
    if not balloon_complex:
        balloon = np.abs(balloon).astype(np.float64)
    np.savez_compressed(
        case_dir / "fields.npz", freqs_hz=FREQS, angles_deg=ANGLES,
        channel_tags=np.array([2, 3, 4]), pressure=pressure,
        balloon_dirs=dirs, balloon_pressure=balloon,
    )
    box = "10in" if name.endswith("__10in") else "12in"
    record: dict[str, object] = {
        "schema": O.CASE_SCHEMA, "status": "solved", "horn": name.split("__")[0],
        "design_hash": design_hash, "box": box, "distance_m": 10.0,
        "frequencies": int(nf), "elements_per_wavelength": 6.0,
        "frame_origin_m": [0.0, 0.5, 0.0],
        "box_parameters": {
            "height_m": 0.62,
            "driver_diameter_m": (0.21019374919894776 if box == "10in"
                                  else 0.26050655986823856),
            "driver_y_m": 0.179 if box == "10in" else 0.14,
        },
        "mesh": {"sha256": mesh_sha, "triangles": 1000, "points": 500},
    }
    if mesh_bbox is not None:
        record["mesh"]["bbox_m"] = list(mesh_bbox)  # type: ignore[index]
    if horn_mouth_center_m is not None:
        record["horn_mouth_center_m"] = list(horn_mouth_center_m)
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    return case_dir


# --------------------------------------------------------------------------- conversion / basis

def test_conversion_is_applied_once_and_matches_the_canonical_function(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "T__12in")
    case = O.load_case(case_dir)
    converted = O.canonical_pressure(case)
    expected = accel_to_canonical(case.pressure_accel, case.freqs_hz)
    np.testing.assert_allclose(converted, expected, rtol=0.0, atol=0.0)
    # A second conversion is visibly different: the adapter's single conversion is not idempotent.
    double = accel_to_canonical(converted, case.freqs_hz)
    assert not np.allclose(double, converted)
    response = O.system_response(case, plane=O.PLANE_H)
    np.testing.assert_allclose(response.p_by_excitation["horn"],
                               converted[:, 0, O.PLANE_H, :], rtol=0.0, atol=0.0)
    np.testing.assert_allclose(response.p_by_excitation["woofer"],
                               converted[:, 1, O.PLANE_H, :], rtol=0.0, atol=0.0)


def test_system_response_declares_one_shared_frame_and_basis(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "T__12in")
    case = O.load_case(case_dir)
    response = O.system_response(case, plane=O.PLANE_V)
    horn_basis = response.excitation_bases["horn"]
    woofer_basis = response.excitation_bases["woofer"]
    ok, reason = horn_basis.compatible_for_sum_with(woofer_basis)
    assert ok, reason
    assert horn_basis.per_input == "normal_velocity_mps"
    assert horn_basis.distance_m == 10.0
    assert horn_basis.origin_xyz_m == (0.0, 0.5, 0.0)
    assert horn_basis.source_geometry_hash == woofer_basis.source_geometry_hash
    assert response.observation_directions is not None
    np.testing.assert_allclose(np.linalg.norm(response.observation_directions, axis=1), 1.0)
    # V plane: y is the sine component.
    assert response.observation_directions[0, 0] == pytest.approx(0.0)
    assert response.observation_directions[0, 1] == pytest.approx(-1.0)


# --------------------------------------------------------------------------- phase / raw sum

def test_two_source_first_null_matches_the_asin_oracle(tmp_path: Path) -> None:
    c = 343.0
    d = 0.2
    f = 900.0
    k = 2.0 * math.pi * f / c
    theta = np.deg2rad(ANGLES)
    phase = np.exp(-1j * k * d * np.sin(theta))[None, :]
    cone = np.ones((FREQS.size, ANGLES.size), dtype=complex)
    # Only the 900 Hz row carries the two-source geometry; other rows are equal in phase.
    cone[FREQS == f, :] = phase
    case_dir = _make_case(tmp_path, "T__12in", cone_pressure=cone)
    case = O.load_case(case_dir)
    response, declaration, _point, _levels = O.combine_plane(case, plane=O.PLANE_H)
    assert declaration["v_cone_mps"] == pytest.approx(1.0)
    total = response.p_total
    assert total is not None
    row = total[FREQS == f, :][0]
    index = int(np.argmin(np.abs(row)))
    predicted = math.degrees(math.asin(c / (2.0 * d * f)))
    step = ANGLES[1] - ANGLES[0]
    # The two-source null is symmetric about 0 deg; argmin may land on either side.
    assert abs(abs(float(ANGLES[index])) - predicted) <= step
    assert abs(row[index]) < 0.02 * abs(row[ANGLES == 0.0][0])


def test_raw_sum_matches_a_manual_filter_bank_and_never_masks(tmp_path: Path) -> None:
    rng = np.random.default_rng(7)
    nf, na = FREQS.size, ANGLES.size
    horn = rng.normal(size=(nf, na)) + 1j * rng.normal(size=(nf, na))
    cone = rng.normal(size=(nf, na)) + 1j * rng.normal(size=(nf, na))
    case_dir = _make_case(tmp_path, "T__12in", horn_pressure=horn, cone_pressure=cone)
    case = O.load_case(case_dir)
    result = O.raw_sum(case, polarity=1.0)
    v = result["declared_cone_velocity"]["v_cone_mps"]
    point = O._dsp_point(1.0)
    response = O.system_response(case, plane=O.PLANE_H)
    bank = O.sys_dsp.filter_bank(point, response.frequencies_hz)
    canonical = O.canonical_pressure(case)
    ia = O.on_axis_index(case.angles_deg)
    total_on_axis = (canonical[:, 0, O.PLANE_H, ia] * bank["horn"]
                     + canonical[:, 1, O.PLANE_H, ia] * bank["woofer"] * v)
    band = (FREQS >= 900.0 / math.sqrt(2.0)) & (FREQS <= 900.0 * math.sqrt(2.0))
    manual_db = 20.0 * np.log10(np.maximum(np.abs(total_on_axis[band]), 1e-30))
    assert result["raw_on_axis_ripple_db"] == pytest.approx(float(np.ptp(manual_db)), abs=1e-12)
    assert result["n_ripple_samples"] == int(np.count_nonzero(band))
    assert result["masking"].startswith("none")
    assert "not a speaker" in result["sum_basis"]
    assert result["balloon_di"]["quadrature"] == "theta_trapz_sin_from_actual_dirs"
    assert result["balloon_di"]["not_equal_area_weights"] is True
    assert result["balloon_di"]["weight_sum"] == pytest.approx(1.0)


# --------------------------------------------------------------------------- refusals

def test_magnitude_only_cut_field_is_refused_with_phase_unavailable(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "T__12in", magnitude_only=True)
    with pytest.raises(contracts.PhaseUnavailable) as exc:
        O.load_case(case_dir)
    message = str(exc.value)
    assert "MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE" in message


def test_missing_or_magnitude_only_balloon_is_refused_for_the_balloon_row(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "T__12in", balloon_complex=False)
    case = O.load_case(case_dir)
    result = O.balloon_di(case)
    assert result["status"] == "PHASE_UNAVAILABLE"
    assert "MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE" in result["detail"]
    # The cut-based raw sum still stands.
    assert O.raw_sum(case)["raw_on_axis_ripple_db"] is not None


def test_identity_mismatch_is_refused(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "T__12in")
    record = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    record["mesh"]["sha256"] = "0" * 64
    (case_dir / "case.json").write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(O.CaseIdentityError, match="MESH_SHA_MISMATCH"):
        O.load_case(case_dir)


def test_sparse_frequency_request_refuses_instead_of_interpolating() -> None:
    with pytest.raises(O.OverlayRefusal) as exc:
        O.nearest_frequency(np.array([700.0, 2000.0]), 900.0)
    assert exc.value.token == "SPARSE"


# --------------------------------------------------------------------------- matched 10/12 shapes

def test_narrower_cone_has_a_larger_level_mismatch_and_a_smaller_width(tmp_path: Path) -> None:
    angle = ANGLES
    narrow = np.broadcast_to(_cone_pattern(angle, 20.0), (FREQS.size, ANGLES.size))
    wide = np.broadcast_to(_cone_pattern(angle, 35.0), (FREQS.size, ANGLES.size))
    case10 = O.load_case(_make_case(tmp_path, "FAV-X__10in", cone_pressure=narrow))
    case12 = O.load_case(_make_case(tmp_path, "FAV-X__12in", cone_pressure=wide,
                                   design_hash="abcdef012345"))
    result = O.e_level(case10, case12, tag=O.CONE_TAG, plane=O.PLANE_H)
    assert result.accepted, result.reasons
    assert result.e_level_db is not None and result.e_level_db > 0.0
    reverse = O.e_level(case12, case10, tag=O.CONE_TAG, plane=O.PLANE_H)
    assert reverse.e_level_db == pytest.approx(result.e_level_db, rel=0.0, abs=1e-12)
    width10 = O.width_row(case10, 900.0, plane=O.PLANE_H)
    width12 = O.width_row(case12, 900.0, plane=O.PLANE_H)
    assert width10["width_deg"] < width12["width_deg"]
    assert width10["evaluated_hz"] == 900.0
    assert width10["status"] == "valid"
    self_control = O.e_level(case10, case10)
    assert self_control.e_level_db == pytest.approx(0.0, abs=1e-12)


# --------------------------------------------------------------------------- balloon weights

def test_balloon_weights_are_derived_from_the_actual_sin_theta_rings() -> None:
    # A finer ring grid makes the exact ring solid angle and the theta-trapezoid reference agree
    # to ~0.04 %, so the comparison is a real check rather than a quadrature-formula difference.
    dirs = _theta_phi_dirs(33, 64)
    weights = O.balloon_solid_angle_weights(dirs)
    assert weights.shape == (33 * 64,)
    assert float(weights.sum()) == pytest.approx(1.0, abs=1e-12)
    expected = acoustic_v2.sphere_weights((33, 64))
    # Interior rings agree with the theta-trapezoid reference. The exact ring solid angle keeps a
    # finite cap weight at the poles; the trapezoid reference sets sin(0)=sin(pi)=0 there. That is
    # the known quadrature difference, not an error in the dir-derived weights.
    np.testing.assert_allclose(weights[64:-64], expected[64:-64], rtol=2e-3, atol=1e-15)
    # The exact-ring weight is constant within every ring; the small residual offset from the
    # theta-trapezoid reference is the known quadrature-formula difference, not a ring artefact.
    ratio = weights[64:-64] / expected[64:-64]
    assert float(np.ptp(ratio)) < 1e-12
    assert float(ratio[0]) == pytest.approx(1.0, abs=2e-3)
    pole_expected = (1.0 - math.cos(math.pi / 64.0)) / 128.0
    np.testing.assert_allclose(weights[:64], pole_expected, rtol=1e-12, atol=1e-18)
    np.testing.assert_allclose(weights[-64:], pole_expected, rtol=1e-12, atol=1e-18)
    assert np.all(expected[:64] == 0.0)
    assert np.all(weights > 0.0)


def test_free_10_12_report_labels_every_row_and_writes_the_markdown(tmp_path: Path) -> None:
    angle = ANGLES
    narrow = np.broadcast_to(_cone_pattern(angle, 20.0), (FREQS.size, ANGLES.size))
    wide = np.broadcast_to(_cone_pattern(angle, 35.0), (FREQS.size, ANGLES.size))
    _make_case(tmp_path, "FAV-001__10in", cone_pressure=narrow)
    _make_case(tmp_path, "FAV-001__12in", cone_pressure=wide)
    out = tmp_path / "out"
    payload = O.free_matched_10_12(tmp_path, out)
    assert len(payload["widths"]) == 12
    assert len(payload["e_level"]) == 4
    assert len(payload["on_axis_delta"]) == 3
    assert len(payload["raw_sum"]) == 4
    for group in ("widths", "e_level", "on_axis_delta", "raw_sum"):
        for row in payload[group]:
            assert row["case_class"] == "fixed_pose_control"
            assert row["absolute_spl"] is False
            assert row["diagnostic"] == "D-20"
            assert row["system_objective_version"] == 1
    assert any("CASE_RECORD_MISSING" in str(r["detail"]) for r in payload["refusals"])
    text = (out / "FREE_MATCHED_10_12.md").read_text(encoding="utf-8")
    assert "fixed_pose_control" in text and "absolute_spl=false" in text
    assert "D-20 diagnostic only" in text
    assert "no winner" in text.lower()


def _v_plane_two_source_cone(d_m: float = 0.51) -> np.ndarray:
    k = 2.0 * math.pi * 900.0 / 343.0
    phase = np.exp(-1j * k * d_m * np.sin(np.deg2rad(ANGLES)))[None, :]
    cone_v = np.ones((FREQS.size, ANGLES.size), dtype=complex)
    cone_v[FREQS == 900.0, :] = phase
    return cone_v


def test_readout_writes_j8_and_compares_the_null_with_the_oracle(tmp_path: Path) -> None:
    case_dir = _make_case(
        tmp_path, "LEAD-T__12in", cone_pressure_v=_v_plane_two_source_cone(),
        horn_mouth_center_m=[0.0, 0.65, 0.0],
        mesh_bbox=[-0.3, -0.31, -0.42, 0.3, 0.8, 0.0])
    out = tmp_path / "readout"
    payload = O.readout([case_dir], out)
    assert (out / "readout.md").is_file()
    assert (out / "readout.json").is_file()
    assert len(payload["j8"]) == 2
    resolved = [row for row in payload["j8"] if row["status"] == "RESOLVED"]
    assert resolved, [row["status"] for row in payload["j8"]]
    for row in resolved:
        assert row["null_angle_deg"] is not None
        assert row["oracle_angle_deg"] is not None
        assert abs(row["difference_deg"]) <= 2.5
        assert row["d_m"] == pytest.approx(0.51)
        assert row["case_class"] == "fixed_pose_control"
        assert row["absolute_spl"] is False
        assert row["diagnostic"] == "D-20"
    # Polarity -1 cancels exactly on axis at the LR4 crossover; that row is an honest typed
    # refusal rather than an imputed null angle.
    assert any(row["status"] == "REFUSED" and row["token"] == "ON_AXIS_ZERO"
               for row in payload["j8"])
    assert len(payload["piston"]) == 2
    assert all(row["reference"] == "ANALYTIC_PISTON" for row in payload["piston"])
    assert payload["winner"] is None
    assert payload["ranking"] is None


def test_readout_records_a_magnitude_only_case_as_a_typed_refusal(tmp_path: Path) -> None:
    case_dir = _make_case(tmp_path, "BAD__12in", magnitude_only=True)
    payload = O.readout([case_dir], tmp_path / "readout")
    assert payload["j8"] == []
    assert any("MAGNITUDE_ONLY / PHASE_ALIGNMENT_UNAVAILABLE" in str(r["detail"])
               for r in payload["refusals"])
    assert (tmp_path / "readout" / "readout.md").is_file()


def test_readout_refuses_the_oracle_when_the_separation_is_not_stored(tmp_path: Path) -> None:
    # No horn_mouth_center_m, no horn_mesh_path, and no mesh bbox: the oracle d cannot be made.
    case_dir = _make_case(tmp_path, "NO-ORACLE__12in")
    payload = O.readout([case_dir], tmp_path / "readout")
    assert len(payload["j8"]) == 2
    positive = [row for row in payload["j8"] if row["polarity"] > 0]
    assert positive and positive[0]["status"] == "REFUSED"
    assert positive[0]["token"] == "ORACLE_SEPARATION_UNAVAILABLE"
    assert all(row["raw_on_axis_ripple_db"] is not None for row in payload["j8"])


def test_readout_runs_the_shared_matched_pair_diagnostic(tmp_path: Path) -> None:
    angle = ANGLES
    narrow = np.broadcast_to(_cone_pattern(angle, 20.0), (FREQS.size, ANGLES.size))
    wide = np.broadcast_to(_cone_pattern(angle, 35.0), (FREQS.size, ANGLES.size))
    d10 = _make_case(tmp_path, "PAIR-X__10in", design_hash="abcdef012345",
                     cone_pressure=narrow)
    d12 = _make_case(tmp_path, "PAIR-X__12in", design_hash="abcdef012345",
                     cone_pressure=wide)
    payload = O.readout([d10, d12], tmp_path / "readout")
    assert len(payload["matched_pairs"]["widths"]) == 12
    assert len(payload["matched_pairs"]["e_level"]) == 4
    assert len(payload["matched_pairs"]["on_axis_delta"]) == 3
    assert len(payload["matched_pairs"]["raw_sum"]) == 4
    for group in ("widths", "e_level", "on_axis_delta", "raw_sum"):
        for row in payload["matched_pairs"][group]:
            assert row["case_class"] == "fixed_pose_control"
            assert row["absolute_spl"] is False
            assert row["diagnostic"] == "D-20"
    assert payload["winner"] is None


def test_equal_area_fibonacci_dirs_are_refused_not_silently_weighted() -> None:
    n = 64
    i = np.arange(n) + 0.5
    phi = np.pi * (1.0 + 5.0 ** 0.5) * i
    z = 1.0 - 2.0 * i / n
    r = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    dirs = np.stack([r * np.cos(phi), r * np.sin(phi), z], axis=1)
    with pytest.raises(ValueError, match="uniform theta/phi ring grid"):
        O.balloon_solid_angle_weights(dirs)
