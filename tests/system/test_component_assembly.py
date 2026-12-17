"""G0 CPU contract tests for reusable acoustic components and assembly preview.

Synthetic except for one gated real-data Boundary Lab import check.  No solver, mesher or job is
ever invoked.  Pinned properties:

* exact per-receiver propagation from each component origin (never ``R`` instead of ``d``), with
  component-origin phase, and stored samples returned bitwise at the reference sphere;
* the analytic two-isotropic-source interference pattern (first null at ``sin(theta) = c/(2 d f)``
  in the far field) including polarity, level and translation **sign**;
* hard angular-support refusal (a 5-direction woofer cannot fill a 19-direction grid) and no
  balloon synthesis from cuts;
* cuts-only observations carry the installed H/V metrics and report the balloon as unavailable;
* per-input basis preservation with explicit ``relative_at_fc`` / ``calibrated`` level modes,
  including when ``combine.combine`` is and is not used;
* ``preview_for_case`` pose from the declared component origin kind (baffle vs driver centre),
  exact occurrence binding/ambiguity refusal, and a strictly JSON-serialisable result;
* Boundary Lab import of a genuine isolated cabinet result and refusal of an assembled one.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hornlab_search.system import component_assembly as ca  # noqa: E402
from hornlab_search.system import dsp as sys_dsp  # noqa: E402
from hornlab_search.system import installed_replay as replay  # noqa: E402

C_AIR = 343.0
BALLOON_LAYOUT = ("theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; "
                  "NOT equal-area: weight by sin(theta)")


@pytest.fixture(autouse=True)
def _clean_cache():
    ca.clear_cache()
    yield
    ca.clear_cache()


# --------------------------------------------------------------------------- synthetic helpers


def _angles(step: float = 5.0, lo: float = -90.0, hi: float = 90.0) -> np.ndarray:
    return np.arange(lo, hi + 0.5 * step, step)


def _balloon(n_theta: int = 9, n_phi: int = 16) -> np.ndarray:
    theta = np.linspace(0.0, np.pi, n_theta)
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)
    dirs = []
    for t in theta:
        for p in phi:
            dirs.append([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)])
    return np.asarray(dirs, dtype=float)


def _cut_dirs(angles: np.ndarray, plane: str) -> np.ndarray:
    a = np.radians(np.asarray(angles, dtype=float))
    if plane == "h":
        return np.column_stack([np.sin(a), np.zeros_like(a), np.cos(a)])
    return np.column_stack([np.zeros_like(a), np.sin(a), np.cos(a)])


def _parts(angles: np.ndarray, balloon: np.ndarray | None) -> dict:
    balloon_dirs = None if balloon is None else np.asarray(balloon, dtype=float)
    dirs = [_cut_dirs(angles, "h"), _cut_dirs(angles, "v")]
    if balloon_dirs is not None:
        dirs.append(balloon_dirs)
    return {"dirs_xyz": np.vstack(dirs), "h_angles_deg": angles, "v_angles_deg": angles,
            "balloon_dirs": balloon_dirs, "balloon_layout":
                BALLOON_LAYOUT if balloon_dirs is not None else None,
            "h_n": int(angles.size), "v_n": int(angles.size),
            "balloon_n": 0 if balloon_dirs is None else int(balloon_dirs.shape[0])}


def _fibonacci(n: int) -> np.ndarray:
    i = np.arange(n, dtype=float)
    z = 1.0 - (2.0 * i + 1.0) / n
    r = np.sqrt(np.clip(1.0 - z * z, 0.0, None))
    phi = i * np.pi * (3.0 - math.sqrt(5.0))
    dirs = np.column_stack([r * np.cos(phi), r * np.sin(phi), z])
    return dirs / np.linalg.norm(dirs, axis=1, keepdims=True)


def _isotropic(freqs: np.ndarray, dirs: np.ndarray, amplitude: complex = 1.0) -> np.ndarray:
    return np.full((freqs.size, dirs.shape[0]), amplitude, dtype=np.complex128)


def _cabinet_identity(box: str = "10in_28L", *, driver_id: str | None = None,
                      n_frequencies: int | None = None,
                      frequency_grid_sha256: str | None = None,
                      grid_id: str = "synthetic_g11") -> dict:
    """The test artifact's cabinet identity, derived from the authoritative box definition."""
    definition = ca.box_definition(box) or {}
    params = definition.get("box_parameters") or {}
    mesh_sha = definition.get("cabinet_mesh_sha256")
    identity = {
        "box": box,
        "box_parameters": params,
        "driver_id": driver_id,
        "cabinet_mesh_sha256": mesh_sha,
        "cabinet_geometry_recipe": None,
        "source_tags": [2, 3, 4],
        "component_channel_tag": 3,
        "port_channel_tag": 4,
        "throat_channel_tag": 2,
        "source_motion": "axial",
        "termination": ca.CABINET_TERMINATION_PRESCRIBED,
        "grid_id": grid_id,
        "n_frequencies": int(n_frequencies if n_frequencies is not None
                             else SYNTH_FREQS.size),
        "frequency_grid_sha256": (frequency_grid_sha256
                                  if frequency_grid_sha256
                                  else _sha(SYNTH_FREQS)),
        "observation": {"distance_m": 10.0, "n_angles": 37, "balloon_n": 312},
        "frame_origin_policy": "frozen_nominal",
    }
    if mesh_sha is None:
        # No canonical library mesh in this checkout: prove the box by the canonical recipe.
        identity["cabinet_geometry_recipe"] = {
            "recipe_id": ca.cabinet_geometry_id(box=box, box_parameters=params),
            "box_parameters": params,
            "closure_audit": {"status": "PASS", "closed": True, "outward_orientation": True},
        }
    return identity


def _sha(array: np.ndarray) -> str:
    import hashlib
    return hashlib.sha256(np.ascontiguousarray(np.asarray(array)).tobytes()).hexdigest()


def _component(role: str, freqs: np.ndarray, dirs: np.ndarray, pressure: np.ndarray, *,
               distance: float = 1.0, per_input: str = "normal_velocity_mps",
               reference: dict | None = None, origin_kind: str | None = None,
               parts: dict | None = None, box: str | None = None,
               driver_id: str | None = None, geometry: str | None = None) -> dict:
    kwargs = {}
    if parts is not None:
        kwargs = {"h_angles_deg": parts["h_angles_deg"], "v_angles_deg": parts["v_angles_deg"],
                  "balloon_dirs": parts["balloon_dirs"],
                  "balloon_layout": parts["balloon_layout"]}
    return ca.component_from_fields(
        role=role, freqs_hz=freqs, dirs_xyz=dirs, pressure_pa=pressure, distance_m=distance,
        per_input=per_input, reference=reference, origin_kind=origin_kind,
        geometry_digest=geometry or f"{role}-geometry", design_hash=f"{role}-design",
        box=box, driver_id=driver_id, **kwargs)


def _evaluate(components, poses=None, *, observation, freqs_hz=None, point=None,
              detail="preview", frame_origin=(0.0, 0.0, 0.0), radius=1.0,
              allow_interpolation=True, level_mode="relative_at_fc", include_fields=True,
              max_interpolation_gap_oct=ca.MAX_INTERPOLATION_GAP_OCT):
    return ca.evaluate_components(
        components, poses if poses is not None else {"horn": {}, "woofer": {}},
        frame_origin_m=frame_origin, observation_distance_m=radius,
        point=point if point is not None else replay.default_point(), detail=detail,
        observation=observation, freqs_hz=freqs_hz,
        allow_frequency_interpolation=allow_interpolation, level_mode=level_mode,
        include_fields=include_fields, max_interpolation_gap_oct=max_interpolation_gap_oct)


def _point(freq: float = 1000.0, *, slope: str = "LR4", delay_ms: float = 0.0,
           horn_gain_db: float = 0.0, polarity: float = 1.0,
           delay_channel: str = "woofer") -> "replay.ReplayPoint":
    return replay.point_from_dict({"xo_hz": freq, "slope": slope, "delay_channel": delay_channel,
                                   "delay_ms": delay_ms, "horn_gain_db": horn_gain_db,
                                   "woofer_polarity": polarity})


# --------------------------------------------------------------------------- exact propagation


def test_zero_pose_returns_stored_samples_bitwise() -> None:
    rng = np.random.default_rng(11)
    dirs = rng.normal(size=(37, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    freqs = np.array([500.0, 1000.0, 2000.0])
    pressure = rng.normal(size=(3, 37)) + 1j * rng.normal(size=(3, 37))
    horn = _component("horn", freqs, dirs, pressure, distance=2.0)
    woofer = _component("woofer", freqs, dirs, pressure * 0.5, distance=2.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       radius=2.0)
    np.testing.assert_array_equal(
        np.asarray(result["fields"]["p_by_excitation"]["horn"]), pressure)
    np.testing.assert_array_equal(
        np.asarray(result["fields"]["p_by_excitation"]["woofer"]), pressure * 0.5)


def test_receiver_distance_is_exact_not_the_sphere_radius() -> None:
    rng = np.random.default_rng(3)
    dirs = np.array([[0.0, 0.0, 1.0], [math.sin(0.5), 0.0, math.cos(0.5)]])
    freqs = np.array([1000.0])
    pressure = rng.normal(size=(1, 2)) + 1j * rng.normal(size=(1, 2))
    horn = _component("horn", freqs, dirs, pressure, distance=1.0)
    woofer = _component("woofer", freqs, dirs, pressure, distance=1.0)
    frame = np.array([0.0, 0.3, 0.0])
    radius, r_ref = 10.0, 1.0
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       radius=radius, frame_origin=frame, freqs_hz=[1000.0])
    stored = np.asarray(horn["dirs_xyz"])
    points = frame[None, :] + radius * stored
    distance = np.linalg.norm(points, axis=1)
    k = 2.0 * math.pi * 1000.0 / C_AIR
    expected = pressure[0] * (r_ref / distance) * np.exp(-1j * k * (distance - r_ref))
    np.testing.assert_allclose(
        np.asarray(result["fields"]["p_by_excitation"]["horn"])[0], expected,
        rtol=0.0, atol=1e-15)
    # Using the sphere radius R in place of d would be wrong by ~1 % here.
    wrong = pressure[0] * (r_ref / radius) * np.exp(-1j * k * (radius - r_ref))
    assert float(np.max(np.abs(wrong - expected))) > 0.05 * float(np.max(np.abs(expected)))


def test_component_origin_shifts_the_receiver_distance() -> None:
    """The verifier repro: a 1 m origin offset must change the phase and the 1/d amplitude."""
    dirs = np.array([[0.0, 0.0, 1.0], [0.0, 0.5, math.sqrt(0.75)]])
    freqs = np.array([1000.0])
    pressure = np.full((1, 2), 2.0 + 1.0j, dtype=np.complex128)
    # A component whose local origin sits 1 m above the frame origin.
    offset = _component("horn", freqs, dirs, pressure, distance=1.0,
                        origin_kind=ca.ORIGIN_KIND_PROJECT)
    offset["origin_xyz_m"] = (0.0, 0.0, 1.0)
    frame = np.zeros(3)
    radius = 10.0
    result = _evaluate({"horn": offset, "woofer": offset}, observation={"dirs_xyz": dirs},
                       radius=radius, frame_origin=frame, freqs_hz=[1000.0])
    stored = np.asarray(offset["dirs_xyz"])
    points = radius * stored
    distance = np.linalg.norm(points - np.array([0.0, 0.0, 1.0]), axis=1)
    k = 2.0 * math.pi * 1000.0 / C_AIR
    expected = pressure[0] * (1.0 / distance) * np.exp(-1j * k * (distance - 1.0))
    np.testing.assert_allclose(
        np.asarray(result["fields"]["p_by_excitation"]["horn"])[0], expected,
        rtol=0.0, atol=1e-15)
    # A zero-origin implementation would give the 10 m result, not the 9 m one.
    zero_origin = pressure[0] * (1.0 / radius) * np.exp(-1j * k * (radius - 1.0))
    assert float(np.max(np.abs(result["fields"]["p_by_excitation"]["horn"][0]
                               - zero_origin))) > 0.05


def test_rotation_moves_the_local_direction_not_just_the_phase() -> None:
    dirs = _fibonacci(1200)
    freqs = np.array([1000.0])
    horn = _component("horn", freqs, dirs, np.full((1, 1200), 1e-9, dtype=complex), distance=1.0)
    cardioid = np.clip(dirs[:, 2], 0.0, None)[None, :].astype(complex)
    woofer = _component("woofer", freqs, dirs, cardioid, distance=1.0)
    rotation = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
    result = _evaluate({"horn": horn, "woofer": woofer},
                       {"horn": {}, "woofer": {"rotation_matrix": rotation.tolist()}},
                       observation={"dirs_xyz": dirs})
    field = np.asarray(result["fields"]["p_by_excitation"]["woofer"])[0]
    best = dirs[int(np.argmax(np.abs(field)))]
    assert best[0] > 0.9 and abs(best[1]) < 0.2 and abs(best[2]) < 0.2
    assert np.max(np.abs(field[dirs[:, 0] < -0.5])) < 1e-12


def test_rotation_vector_matches_the_equivalent_matrix() -> None:
    dirs = _fibonacci(1200)
    freqs = np.array([800.0, 1200.0])
    cardioid = np.clip(dirs[:, 2], 0.0, None)[None, :] * np.ones((2, 1), dtype=complex)
    horn = _component("horn", freqs, dirs, cardioid, distance=1.0)
    woofer = _component("woofer", freqs, dirs, cardioid, distance=1.0)
    matrix = np.array([[math.cos(0.4), 0.0, math.sin(0.4)], [0.0, 1.0, 0.0],
                       [-math.sin(0.4), 0.0, math.cos(0.4)]])
    as_matrix = _evaluate({"horn": horn, "woofer": woofer},
                          {"horn": {"rotation_matrix": matrix.tolist()}, "woofer": {}},
                          observation={"dirs_xyz": dirs})
    as_vector = _evaluate({"horn": horn, "woofer": woofer},
                          {"horn": {"rotation_vector": [0.0, 0.4, 0.0]}, "woofer": {}},
                          observation={"dirs_xyz": dirs})
    np.testing.assert_allclose(np.asarray(as_matrix["fields"]["p_by_excitation"]["horn"]),
                               np.asarray(as_vector["fields"]["p_by_excitation"]["horn"]),
                               rtol=0.0, atol=1e-15)


def test_improper_rotation_and_unknown_pose_keys_are_refused() -> None:
    dirs = _cut_dirs(np.array([0.0, 30.0]), "h")
    freqs = np.array([1000.0])
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn},
                  {"horn": {"rotation_matrix": np.diag([1.0, 1.0, -1.0]).tolist()},
                   "woofer": {}}, observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_POSE" and "right-handed" in exc.value.message
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn},
                  {"horn": {"translation": [0.0, 0.0, 0.0]}, "woofer": {}},
                  observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_POSE"


# --------------------------------------------------------------------------- analytic interference

RADIUS = 500.0    # far field: the analytic sin(theta)=c/(2 d f) formula is accurate to <1e-5
R_REF = 1.0


def _two_source_expected(angles: np.ndarray, separation: float, freq: float, *,
                         polarity: float = 1.0, horn_gain_db: float = 0.0,
                         amplitude: complex = 1.0) -> np.ndarray:
    """Exact closed-form total for two isotropic sources under the installed level policy."""
    dirs = _cut_dirs(angles, "h")
    points = RADIUS * dirs
    distance_horn = np.linalg.norm(points, axis=1)
    distance_woofer = np.linalg.norm(points - np.array([separation, 0.0, 0.0]), axis=1)
    k = 2.0 * math.pi * freq / C_AIR
    horn = amplitude * (R_REF / distance_horn) * np.exp(-1j * k * (distance_horn - R_REF))
    woofer = amplitude * (R_REF / distance_woofer) * np.exp(-1j * k * (distance_woofer - R_REF))
    j0 = int(np.argmin(np.abs(angles)))
    horn = horn / abs(horn[j0])
    woofer = woofer / abs(woofer[j0])
    bank = sys_dsp.filter_bank(replay._dsp_point(_point(freq)), np.array([freq]))
    level_horn = 10.0 ** (horn_gain_db / 20.0)
    return (horn * bank["horn"][0] * level_horn
            + woofer * bank["woofer"][0] * polarity)


def _interference(separation: float = 0.2, *, polarity: float = 1.0, horn_gain_db: float = 0.0,
                  freq: float = 1000.0, step: float = 0.1):
    angles = np.arange(-89.9, 89.9 + 0.5 * step, step)
    dirs = _cut_dirs(angles, "h")
    freqs = np.array([freq])
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=R_REF)
    woofer = _component("woofer", freqs, dirs, _isotropic(freqs, dirs), distance=R_REF)
    result = _evaluate(
        {"horn": horn, "woofer": woofer},
        {"horn": {}, "woofer": {"translation_m": [separation, 0.0, 0.0]}},
        observation={"dirs_xyz": dirs}, freqs_hz=freqs,
        point=_point(freq, polarity=polarity, horn_gain_db=horn_gain_db), radius=RADIUS)
    return angles, np.asarray(result["fields"]["p_total"])[0]


def test_two_isotropic_sources_match_the_exact_interference_pattern() -> None:
    angles, total = _interference()
    expected = _two_source_expected(angles, 0.2, 1000.0)
    np.testing.assert_allclose(total, expected, rtol=1e-9, atol=1e-12)
    predicted = math.degrees(math.asin(C_AIR / (2.0 * 0.2 * 1000.0)))
    index = int(np.argmin(np.abs(total)))
    step = float(np.mean(np.diff(angles)))
    assert abs(abs(angles[index]) - predicted) <= 3.0 * step
    assert abs(total[index]) < 2e-3 * abs(total[int(np.argmin(np.abs(angles)))])


def test_translation_sign_is_carried_by_the_complex_phase() -> None:
    angles, total_plus = _interference(separation=0.2)
    _, total_minus = _interference(separation=-0.2)
    expected_plus = _two_source_expected(angles, 0.2, 1000.0)
    expected_minus = _two_source_expected(angles, -0.2, 1000.0)
    np.testing.assert_allclose(total_plus, expected_plus, rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(total_minus, expected_minus, rtol=1e-9, atol=1e-12)
    # A sign slip would make the two identical; the exact patterns differ in phase.
    assert float(np.max(np.abs(total_plus - total_minus))) > 0.5
    off_axis = int(np.argmin(np.abs(angles - 30.0)))
    assert float(np.angle(total_plus[off_axis] / total_minus[off_axis])) != 0.0


def test_opposite_polarity_moves_the_null_on_axis() -> None:
    angles, total = _interference(polarity=-1.0)
    expected = _two_source_expected(angles, 0.2, 1000.0, polarity=-1.0)
    np.testing.assert_allclose(total, expected, rtol=1e-9, atol=1e-12)
    on_axis = abs(total[int(np.argmin(np.abs(angles)))])
    assert on_axis < 1e-3 * float(np.max(np.abs(total)))
    assert int(np.argmin(np.abs(total))) == int(np.argmin(np.abs(angles)))


def test_unequal_level_gives_the_predicted_partial_null_depth() -> None:
    angles, total = _interference(horn_gain_db=20.0 * math.log10(0.5))
    expected = _two_source_expected(angles, 0.2, 1000.0, horn_gain_db=20.0 * math.log10(0.5))
    np.testing.assert_allclose(total, expected, rtol=1e-9, atol=1e-12)
    predicted = math.degrees(math.asin(C_AIR / (2.0 * 0.2 * 1000.0)))
    index = int(np.argmin(np.abs(angles - predicted)))
    on_axis = abs(total[int(np.argmin(np.abs(angles)))])
    assert 20.0 * math.log10(abs(total[index]) / on_axis) == pytest.approx(
        20.0 * math.log10(0.5 / 1.5), abs=0.02)


# --------------------------------------------------------------------------- angular support


def test_angular_support_refusal_for_a_sparse_component() -> None:
    angles = _angles(10.0)
    dirs = _cut_dirs(angles, "h")
    freqs = np.array([500.0, 1000.0, 2000.0])
    dense = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0)
    # A five-direction woofer cannot fill a 19-direction front cut.
    coarse_dirs = _cut_dirs(np.array([-40.0, -20.0, 0.0, 20.0, 40.0]), "h")
    coarse = _component("woofer", freqs, coarse_dirs, np.ones((3, 5), dtype=complex),
                        distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": dense, "woofer": coarse}, observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_ANGULAR_SUPPORT"
    assert "woofer" in exc.value.message


def test_balloon_request_with_a_cuts_only_component_is_refused() -> None:
    angles = _angles(10.0)
    balloon = _balloon(5, 8)
    parts = _parts(angles, balloon)
    freqs = np.array([500.0, 1000.0, 2000.0])
    horn = _component("horn", freqs, parts["dirs_xyz"], _isotropic(freqs, parts["dirs_xyz"]),
                      distance=1.0, parts=parts)
    cut_parts = _parts(angles, None)
    woofer = _component("woofer", freqs, cut_parts["dirs_xyz"],
                        _isotropic(freqs, cut_parts["dirs_xyz"]), distance=1.0,
                        parts=cut_parts)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": woofer}, observation=parts)
    assert exc.value.code == "REFUSED_ANGULAR_SUPPORT"
    assert "balloon" in exc.value.message


def test_cuts_only_observation_carries_the_hv_metrics() -> None:
    angles = _angles(5.0)
    parts = _parts(angles, None)
    freqs = np.geomspace(300.0, 3000.0, 17)
    rng = np.random.default_rng(31)
    shape = (freqs.size, parts["dirs_xyz"].shape[0])
    horn = _component("horn", freqs, parts["dirs_xyz"],
                      rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                      parts=parts)
    woofer = _component("woofer", freqs, parts["dirs_xyz"],
                        rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                        parts=parts)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation=parts,
                       point=_point(1000.0))
    assert result["observation"]["balloon_available"] is False
    assert result["observation"]["replay_grid"] is True
    assert result["metrics"]["seated_loss"]["value_db"] is not None
    assert result["metrics"]["on_axis_ripple"]["value_db"] is not None
    assert result["gate"]["verdict"] in ("PASS", "FAIL", "INSUFFICIENT_SUPPORT",
                                        "NOT_APPLICABLE")
    assert result["series"]["on_axis"]["total_db"]
    assert any("DI / sound-power / balloon" in w for w in result["warnings"])


def test_cuts_only_observation_accepts_a_full_polar_angle_span() -> None:
    """Boundary Lab polar planes run -180..180; the cuts grid must not require -90..90."""
    angles = _angles(5.0, -180.0, 180.0)
    parts = _parts(angles, None)
    freqs = np.geomspace(300.0, 3000.0, 17)
    shape = (freqs.size, parts["dirs_xyz"].shape[0])
    rng = np.random.default_rng(41)
    horn = _component("horn", freqs, parts["dirs_xyz"],
                      rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                      parts=parts)
    woofer = _component("woofer", freqs, parts["dirs_xyz"],
                        rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                        parts=parts)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation=parts,
                       point=_point(1000.0), detail="check")
    assert result["observation"]["balloon_available"] is False
    assert result["metrics"]["seated_loss"]["value_db"] is not None
    assert result["tolerance"]["status"] in ("pass", "known_failed", "undetermined")
    assert result["series"]["angles_deg"]
    assert int(result["observation"]["n_directions"]) == 2 * angles.size


def test_balloon_observation_reports_balloon_available() -> None:
    angles = _angles(5.0)
    parts = _parts(angles, _balloon(9, 16))
    freqs = np.geomspace(300.0, 3000.0, 13)
    shape = (freqs.size, parts["dirs_xyz"].shape[0])
    rng = np.random.default_rng(37)
    horn = _component("horn", freqs, parts["dirs_xyz"],
                      rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                      parts=parts)
    woofer = _component("woofer", freqs, parts["dirs_xyz"],
                        rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                        parts=parts)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation=parts,
                       point=_point(1000.0))
    assert result["observation"]["balloon_available"] is True
    assert result["observation"]["balloon_n"] > 0


# --------------------------------------------------------------------------- frequency handling


def test_native_intersection_is_used_by_default() -> None:
    dirs = _cut_dirs(np.array([0.0, 20.0, 40.0]), "h")
    horn = _component("horn", np.array([250.0, 500.0, 1000.0, 2000.0]), dirs,
                      np.ones((4, 3), dtype=complex), distance=1.0)
    woofer = _component("woofer", np.array([1000.0, 2000.0, 4000.0]), dirs,
                        np.ones((3, 3), dtype=complex), distance=1.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs})
    assert result["frequency"]["mode"] == "native_intersection"
    assert result["frequency"]["interpolation_id"] is None
    np.testing.assert_array_equal(np.asarray(result["fields"]["frequencies_hz"]),
                                  np.array([1000.0, 2000.0]))


def test_delay_compensated_interpolation_is_exact_at_knots() -> None:
    dirs = _cut_dirs(np.array([0.0, 25.0]), "h")
    p_h = np.array([[1.0 + 2.0j, -0.5 + 0.25j], [3.0 - 1.0j, 0.2 + 0.4j]])
    horn = _component("horn", np.array([800.0, 1000.0]), dirs, p_h, distance=2.0)
    woofer = _component("woofer", np.array([500.0, 900.0, 1100.0, 1500.0]), dirs,
                        np.ones((4, 2), dtype=complex), distance=2.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       freqs_hz=[900.0, 1000.0], radius=2.0)
    assert result["frequency"]["mode"] == ca.FREQUENCY_INTERPOLATION_ID
    assert result["frequency"]["continuous_certified"] is False
    assert result["frequency"]["native_support_qualified"] is False
    assert result["metrics"] is None
    assert result["gate"]["verdict"] == "NOT_APPLICABLE"
    assert result["tolerance"]["status"] == "not_evaluated"
    field = np.asarray(result["fields"]["p_by_excitation"]["horn"])
    np.testing.assert_array_equal(field[1], p_h[1])
    mix = (900.0 - 800.0) / (1000.0 - 800.0)
    phase = 2j * math.pi * (2.0 / C_AIR)
    expected = ((1 - mix) * p_h[0] * np.exp(phase * (800.0 - 900.0))
                + mix * p_h[1] * np.exp(phase * (1000.0 - 900.0)))
    np.testing.assert_allclose(field[0], expected, rtol=0.0, atol=1e-15)


def test_requested_frequency_outside_the_band_is_refused() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    freqs = np.array([500.0, 1000.0])
    horn = _component("horn", freqs, dirs, np.ones((2, 2), dtype=complex), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs},
                  freqs_hz=[500.0, 1500.0])
    assert exc.value.code == "REFUSED_FREQUENCY_BAND"


def test_disabled_interpolation_refuses_a_non_native_request() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    horn = _component("horn", np.array([500.0, 1000.0, 2000.0]), dirs,
                      np.ones((3, 2), dtype=complex), distance=1.0)
    woofer = _component("woofer", np.array([500.0, 750.0, 1000.0, 2000.0]), dirs,
                        np.ones((4, 2), dtype=complex), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                  freqs_hz=[600.0, 1000.0], allow_interpolation=False)
    assert exc.value.code == "REFUSED_FREQUENCY_GRID"


# --------------------------------------------------------------------------- per-input / levels


def _mixed_pair(*, references: tuple[dict | None, dict | None] = (None, None)):
    dirs = _cut_dirs(np.array([0.0, 10.0, 20.0]), "h")
    freqs = np.array([500.0, 1000.0, 2000.0])
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                      reference=references[0])
    woofer = _component("woofer", freqs, dirs, 0.5 * _isotropic(freqs, dirs), distance=1.0,
                        per_input="V_rms",
                        reference=references[1] or {
                            "per_input": "V_rms", "value": 2.83, "unit": "V",
                            "declaration": "2.83 V RMS"})
    return {"horn": horn, "woofer": woofer}, {"dirs_xyz": dirs}, freqs


def test_mixed_per_input_relative_mode_reports_no_combine() -> None:
    components, observation, freqs = _mixed_pair()
    result = _evaluate(components, observation=observation, freqs_hz=freqs)
    assert result["level"]["mode"] == "relative_at_fc"
    assert result["level"]["calibrated"] is False
    assert result["level"]["same_per_input"] is False
    assert result["level"]["combine_used"] is False
    assert "mixed_per_input" in result["level"]["combine_reason"]
    assert result["provenance"]["reused"]["combine_module"] is None
    assert result["level"]["per_input_by_role"] == {"horn": "normal_velocity_mps",
                                                    "woofer": "V_rms"}
    assert any("mixed per-input" in w for w in result["warnings"])
    # The sum is the normalised branch sum, not a physical cross-basis combine.
    fields = result["fields"]
    np.testing.assert_allclose(np.asarray(fields["p_total"]),
                               np.asarray(fields["p_horn_dsp"])
                               + np.asarray(fields["p_woofer_dsp"]), rtol=0.0, atol=1e-15)


def test_calibrated_mode_refuses_mixed_per_input() -> None:
    components, observation, freqs = _mixed_pair()
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate(components, observation=observation, freqs_hz=freqs, level_mode="calibrated")
    assert exc.value.code == "REFUSED_INCOMPATIBLE_PER_INPUT"


def test_calibrated_mode_refuses_different_references() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    freqs = np.array([500.0, 1000.0])
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                      per_input="V_rms",
                      reference={"per_input": "V_rms", "value": 2.83, "unit": "V"})
    woofer = _component("woofer", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                        per_input="V_rms",
                        reference={"per_input": "V_rms", "value": 1.0, "unit": "V"})
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                  freqs_hz=freqs, level_mode="calibrated")
    assert exc.value.code == "REFUSED_INCOMPATIBLE_PER_INPUT"


def test_calibrated_mode_refuses_an_undeclared_voltage_reference() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    freqs = np.array([500.0, 1000.0])
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                   per_input="V_rms")
    assert exc.value.code == "REFUSED_INCOMPATIBLE_PER_INPUT"
    assert "voltage reference" in exc.value.message
    # A declared reference is accepted; a non-positive or wrong-unit one is refused.
    _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
               per_input="V_rms",
               reference={"per_input": "V_rms", "value": 2.83, "unit": "V"})
    for bad in ({"per_input": "V_rms", "value": 0.0, "unit": "V"},
                {"per_input": "V_rms", "value": -1.0, "unit": "V"},
                {"per_input": "V_rms", "value": 2.83, "unit": "m/s"}):
        with pytest.raises(ca.AssemblyRefusal):
            _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                       per_input="V_rms", reference=bad)


def test_calibrated_mode_uses_combine_with_unit_levels(monkeypatch) -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0, 20.0]), "h")
    freqs = np.array([500.0, 1000.0, 2000.0])
    reference = {"per_input": "V_rms", "value": 2.83, "unit": "V"}
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                      per_input="V_rms", reference=reference)
    woofer = _component("woofer", freqs, dirs, 0.5 * _isotropic(freqs, dirs), distance=1.0,
                        per_input="V_rms", reference=reference)
    from hornlab_search.system import combine as sys_combine
    calls: list[int] = []
    real = sys_combine.combine

    def counting(response, bank, levels):
        calls.append(1)
        assert levels == {"horn": 1.0, "woofer": 1.0}
        return real(response, bank, levels)

    monkeypatch.setattr(ca.sys_combine, "combine", counting)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       freqs_hz=freqs, level_mode="calibrated")
    assert calls, "combine.combine must be the calibrated summer"
    assert result["level"]["combine_used"] is True
    assert result["level"]["calibrated"] is True
    assert result["provenance"]["reused"]["combine_module"] == \
        "hornlab_search.system.combine"
    assert "calibrated_absolute_sum" in result["claims"]["allowed"]
    # The installed metrics normalise branches, so calibrated mode reports no metric values.
    assert result["metrics"] is None

    def boom(*args, **kwargs):
        raise AssertionError("combine.combine must not be used for a mixed-basis relative sum")

    monkeypatch.setattr(ca.sys_combine, "combine", boom)
    mixed, mixed_observation, mixed_freqs = _mixed_pair()
    mixed_result = _evaluate(mixed, observation=mixed_observation, freqs_hz=mixed_freqs)
    assert mixed_result["level"]["combine_used"] is False


# --------------------------------------------------------------------------- refusals


def test_magnitude_only_component_is_refused_not_imputed() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.component_from_fields(role="horn", freqs_hz=np.array([500.0, 1000.0]),
                                 dirs_xyz=dirs, pressure_pa=np.ones((2, 2)), distance_m=1.0)
    assert exc.value.code == "REFUSED_MAGNITUDE_ONLY"


def test_unknown_basis_and_per_input_are_refused() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    freqs = np.array([500.0, 1000.0])
    good = _component("horn", freqs, dirs, np.ones((2, 2), dtype=complex), distance=1.0)
    bad = dict(good)
    bad["artifact"] = dict(good["artifact"])
    bad["artifact"]["basis"] = dict(good["artifact"]["basis"],
                                    time_convention="exp(-i omega t)")
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": bad, "woofer": good}, observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_INCOMPATIBLE_BASIS"
    with pytest.raises(ca.AssemblyRefusal):
        ca.component_from_fields(role="horn", freqs_hz=freqs, dirs_xyz=dirs,
                                 pressure_pa=np.ones((2, 2), dtype=complex), distance_m=1.0,
                                 per_input="mV")


def test_missing_component_role_and_unknown_role_are_refused() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0]), "h")
    freqs = np.array([500.0, 1000.0])
    horn = _component("horn", freqs, dirs, np.ones((2, 2), dtype=complex), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn}, observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_MISSING_COMPONENT"
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn, "sub": horn}, observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_UNKNOWN_ROLE"


def test_path_outside_the_approved_roots_is_refused(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    np.savez(outside / "response.npz", freqs_hz=np.array([1.0]))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.prepare_horn_component(response_path=outside / "response.npz",
                                  root=tmp_path / "root", runs_root=tmp_path / "runs")
    assert exc.value.code == "REFUSED_OUTSIDE_ROOT"


# --------------------------------------------------------------------------- standalone source

SYNTH_FREQS = np.array([400.0, 500.0, 630.0, 800.0, 1000.0, 1250.0, 1600.0, 2000.0,
                        2500.0, 3150.0, 4000.0])


def _write_standalone_response(directory: Path, *, with_origin: bool = False,
                              distance: float = 1.0, seed: int = 23) -> Path:
    from hornlab_search.solve import cache as solve_cache
    from hornlab_search.types import Response

    directory.mkdir(parents=True, exist_ok=True)
    freqs = SYNTH_FREQS.copy()
    angles = _angles(5.0)
    balloon = _balloon(13, 24)
    rng = np.random.default_rng(seed)
    p_h = rng.normal(size=(freqs.size, angles.size)) + \
        1j * rng.normal(size=(freqs.size, angles.size))
    p_v = rng.normal(size=(freqs.size, angles.size)) + \
        1j * rng.normal(size=(freqs.size, angles.size))
    p_b = rng.normal(size=(freqs.size, balloon.shape[0])) + \
        1j * rng.normal(size=(freqs.size, balloon.shape[0]))
    meta = {
        "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c)",
        "spl_reference": "absolute dB re 20 uPa for unit normal acceleration of tag 2",
        "distance_m": distance,
        "balloon_layout": BALLOON_LAYOUT,
        "balloon_grid": [13, 24],
        "angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
        "quadrants": "1",
        "source_motion": "axial",
    }
    if with_origin:
        meta["origin_xyz_m"] = [0.0, 0.4, 0.0]
    response = Response(freqs_hz=freqs, h_angles_deg=angles, v_angles_deg=angles,
                        spl_h_db=np.zeros_like(p_h.real), spl_v_db=np.zeros_like(p_v.real),
                        balloon_dirs=balloon, spl_balloon_db=np.zeros_like(p_b.real),
                        z_throat=np.ones(freqs.size, dtype=complex), p_h=p_h, p_v=p_v,
                        p_balloon=p_b, backend="synthetic", n_dof=42, meta=meta)
    path = directory / "response.npz"
    solve_cache.save_response(path, response)
    return path


def test_prepare_converts_acceleration_once_and_records_provenance(tmp_path: Path) -> None:
    from hornlab_search.compare.hornfab_side import accel_to_canonical

    runs = tmp_path / "runs"
    design = "abcdef123456"
    design_dir = runs / "run1" / "designs" / design
    _write_standalone_response(design_dir)
    horn = ca.prepare_horn_component(design_hash=design, root=tmp_path, runs_root=runs)
    with np.load(design_dir / "response.npz") as archive:
        stored_h = np.asarray(archive["p_h"])
        freqs = np.asarray(archive["freqs_hz"])
    np.testing.assert_allclose(np.asarray(horn["pressure_pa"])[:, :stored_h.shape[1]],
                               accel_to_canonical(stored_h, freqs), rtol=0.0, atol=0.0)
    artifact = horn["artifact"]
    assert artifact["conversion"]["via"].endswith("accel_to_canonical")
    assert artifact["conversion"]["applied_once"] is True
    assert artifact["origin_policy"] == ca.ORIGIN_POLICY_SOLO
    assert artifact["origin_kind"] == ca.ORIGIN_KIND_SOLO
    assert horn["per_input"] == "normal_velocity_mps"
    assert artifact["basis"]["reference"]["value"] == 1.0
    assert artifact["basis"]["source_geometry_hash"] == artifact["geometry_digest"]
    assert artifact["design_hash"] == design
    assert artifact["band_hz"] == [float(SYNTH_FREQS[0]), float(SYNTH_FREQS[-1])]
    assert artifact["medium"]["sound_speed_m_per_s"] == C_AIR


def test_meta_origin_is_used_when_declared(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456", with_origin=True)
    horn = ca.prepare_horn_component(design_hash="abcdef123456", root=tmp_path, runs_root=runs)
    assert horn["artifact"]["origin_policy"] == ca.ORIGIN_POLICY_META
    assert horn["artifact"]["basis"]["origin_xyz_m"] == [0.0, 0.4, 0.0]


def test_response_without_proven_meta_is_refused(tmp_path: Path) -> None:
    from hornlab_search.solve import cache as solve_cache
    from hornlab_search.types import Response

    design_dir = tmp_path / "runs" / "run1" / "designs" / "abcdef654321"
    design_dir.mkdir(parents=True)
    angles = _angles(10.0)
    balloon = _balloon(3, 4)
    response = Response(freqs_hz=np.array([500.0, 1000.0]), h_angles_deg=angles,
                        v_angles_deg=angles, spl_h_db=np.zeros((2, angles.size)),
                        spl_v_db=np.zeros((2, angles.size)), balloon_dirs=balloon,
                        spl_balloon_db=np.zeros((2, balloon.shape[0])),
                        z_throat=np.ones(2, dtype=complex),
                        p_h=np.ones((2, angles.size), dtype=complex),
                        p_v=np.ones((2, angles.size), dtype=complex),
                        p_balloon=np.ones((2, balloon.shape[0]), dtype=complex),
                        backend="synthetic", n_dof=1, meta={"distance_m": 1.0})
    solve_cache.save_response(design_dir / "response.npz", response)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.prepare_horn_component(design_hash="abcdef654321", root=tmp_path,
                                  runs_root=tmp_path / "runs")
    assert exc.value.code == "REFUSED_UNKNOWN_BASIS"
    assert "z_throat_convention" in exc.value.message


# --------------------------------------------------------------------------- artifacts


def _artifact_component(role: str = "woofer", *, box: str | None = "10in_28L",
                        origin_kind: str = ca.ORIGIN_KIND_DRIVER_CENTRE,
                        per_input: str = "normal_velocity_mps",
                        angles: np.ndarray | None = None,
                        balloon: np.ndarray | None = None,
                        driver_id: str | None = None,
                        origin_xyz_m: Sequence[float] = (0.0, 0.0, 0.0),
                        cabinet_identity: Mapping[str, Any] | None = None,
                        n_frequencies: int | None = None) -> tuple[Path, dict]:
    angles = _angles(10.0) if angles is None else angles
    balloon = _balloon(13, 24) if balloon is None else balloon
    parts = _parts(angles, balloon)
    freqs = SYNTH_FREQS.copy()
    pressure = np.ones((freqs.size, parts["dirs_xyz"].shape[0]),
                       dtype=complex) * (1.0 - 0.5j)
    reference = ({"per_input": "V_rms", "value": 2.83, "unit": "V"}
                 if per_input == "V_rms" else None)
    identity = dict(cabinet_identity) if cabinet_identity else (
        _cabinet_identity(box or "10in_28L", driver_id=driver_id,
                          n_frequencies=freqs.size, frequency_grid_sha256=_sha(freqs))
        if box is not None else None)
    component = ca.component_from_fields(
        role=role, freqs_hz=freqs, dirs_xyz=parts["dirs_xyz"], pressure_pa=pressure,
        distance_m=3.0, h_angles_deg=parts["h_angles_deg"], v_angles_deg=parts["v_angles_deg"],
        balloon_dirs=parts["balloon_dirs"], balloon_layout=parts["balloon_layout"],
        box=box, driver_id=driver_id, design_hash="deadbeef0001", geometry_digest="cab-geom",
        source={"kind": "test"}, origin_kind=origin_kind, per_input=per_input,
        reference=reference, origin_xyz_m=origin_xyz_m,
        independent_cabinet_field=box is not None, prototype=box is not None,
        cabinet_identity=identity)
    return component, parts


def _write_artifact(tmp_path: Path) -> tuple[Path, dict]:
    component, _ = _artifact_component()
    manifest = ca.write_component_artifact(tmp_path / "component_artifacts",
                                           component=component)
    return manifest, json.loads(manifest.read_text(encoding="utf-8"))


def test_artifact_roundtrip_preserves_basis_and_origin_kind(tmp_path: Path) -> None:
    manifest, manifest_json = _write_artifact(tmp_path)
    loaded = ca.load_component_artifact(manifest, root=tmp_path)
    assert loaded["role"] == "woofer"
    assert loaded["artifact"]["box"] == "10in_28L"
    assert loaded["artifact"]["origin_kind"] == ca.ORIGIN_KIND_DRIVER_CENTRE
    assert loaded["per_input"] == "normal_velocity_mps"
    assert loaded["balloon_n"] == 312
    with np.load(manifest.with_name("field.npz")) as archive:
        stored = np.asarray(archive["pressure_pa"])
    np.testing.assert_array_equal(np.asarray(loaded["pressure_pa"]), stored)
    assert manifest_json["schema"] == ca.ARTIFACT_SCHEMA
    assert len(loaded["component_id"]) == 16
    again = ca.load_component_artifact(manifest, root=tmp_path)
    assert again["component_id"] == loaded["component_id"]


def test_artifact_keeps_a_voltage_basis(tmp_path: Path) -> None:
    component, _ = _artifact_component(per_input="V_rms")
    manifest = ca.write_component_artifact(tmp_path / "component_artifacts",
                                           component=component)
    loaded = ca.load_component_artifact(manifest, root=tmp_path)
    assert loaded["per_input"] == "V_rms"
    assert loaded["artifact"]["basis"]["per_input"] == "V_rms"


def _tamper(manifest: Path, mutate) -> None:
    body = json.loads(manifest.read_text(encoding="utf-8"))
    mutate(body)
    manifest.write_text(json.dumps(body, indent=1), encoding="utf-8")


def test_malformed_artifacts_are_refused(tmp_path: Path) -> None:
    manifest, clean = _write_artifact(tmp_path)
    npz = manifest.with_name("field.npz")

    _tamper(manifest, lambda body: body["field"].__setitem__("sha256", "0" * 64))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_CHECKSUM"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    _tamper(manifest, lambda body: body["basis"].__setitem__("time_convention",
                                                             "exp(-i omega t)"))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_BASIS"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    _tamper(manifest, lambda body: body["medium"].__setitem__("sound_speed_m_per_s", 300.0))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_INCOMPATIBLE_MEDIUM"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    _tamper(manifest, lambda body: body["field"].__setitem__("file", "../field.npz"))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_PATH"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    _tamper(manifest, lambda body: body.__setitem__("surprise", 1))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_SCHEMA"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    _tamper(manifest, lambda body: body.__setitem__("origin_kind", "guess"))
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_SCHEMA"

    manifest.write_text(json.dumps(clean), encoding="utf-8")
    with np.load(npz) as archive:
        arrays = {name: np.asarray(archive[name]) for name in archive.files}
    arrays["extra_payload"] = np.zeros(3)
    np.savez(npz, **arrays)
    import hashlib
    body = json.loads(json.dumps(clean))
    body["field"]["sha256"] = hashlib.sha256(npz.read_bytes()).hexdigest()
    body["field"]["bytes"] = int(npz.stat().st_size)
    manifest.write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.load_component_artifact(manifest, root=tmp_path)
    assert exc.value.code == "REFUSED_ARTIFACT_MEMBER"


def test_inventory_reports_horn_and_missing_cabinet(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs,
                                        design_hash="abcdef123456", box="10in_28L")
    assert inventory["solver_called"] is False
    assert inventory["horn"]["usable_for_coherent_sum"] is True
    assert inventory["cabinet"]["available"] is False
    assert inventory["cabinet"]["refusal"]["code"] == \
        ca.REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD
    assert inventory["piston_fallback"]["usable_for_coherent_sum"] is False
    _write_artifact(tmp_path)
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs,
                                        design_hash="abcdef123456", box="10in_28L")
    assert inventory["cabinet"]["available"] is True
    assert inventory["cabinet"]["matched"]["box"] == "10in_28L"
    assert inventory["cabinet"]["verification"] == "field_verified"
    assert inventory["cabinet"]["identity_findings"]["geometry_bound_by"] in (
        "cabinet_mesh_sha256", "cabinet_geometry_recipe")
    # A design-only inventory without a box cannot resolve the identity: never a wildcard match.
    blind = ca.inventory_components(root=tmp_path, runs_root=runs,
                                   design_hash="abcdef123456")
    assert blind["cabinet"]["available"] is False


def test_inventory_opens_only_the_selected_response(tmp_path: Path, monkeypatch) -> None:
    runs = tmp_path / "runs"
    for index, design in enumerate(("aaaaaaaaaaa1", "aaaaaaaaaaa2", "aaaaaaaaaaa3")):
        _write_standalone_response(runs / f"run{index}" / "designs" / design, seed=index)
    opened: list[str] = []
    real_load = ca.np.load

    def counting_load(path, *args, **kwargs):
        opened.append(str(path))
        return real_load(path, *args, **kwargs)

    monkeypatch.setattr(ca.np, "load", counting_load)
    ca.inventory_components(root=tmp_path, runs_root=runs, design_hash="aaaaaaaaaaa2")
    assert len(opened) == 1
    assert opened[0].replace("\\", "/").endswith("aaaaaaaaaaa2/response.npz")


# --------------------------------------------------------------------------- metrics reuse


def test_metrics_match_installed_replay_on_the_same_grid() -> None:
    angles = _angles(5.0)
    balloon = _balloon(9, 16)
    parts = _parts(angles, balloon)
    freqs = np.geomspace(200.0, 4000.0, 25)
    rng = np.random.default_rng(29)
    shape = (freqs.size, parts["dirs_xyz"].shape[0])
    p_h = rng.normal(size=shape) + 1j * rng.normal(size=shape)
    p_w = rng.normal(size=shape) + 1j * rng.normal(size=shape)
    horn = _component("horn", freqs, parts["dirs_xyz"], p_h, distance=1.0, parts=parts)
    woofer = _component("woofer", freqs, parts["dirs_xyz"], p_w, distance=1.0, parts=parts)
    point = _point(1000.0, delay_ms=0.1, horn_gain_db=1.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation=parts,
                       point=point, radius=1.0)
    assert result["observation"]["replay_grid"] is True
    from hornlab_search.system import speaker_score as ss
    obs = ss.ObservationSet.from_parts(
        parts["dirs_xyz"][:angles.size], parts["dirs_xyz"][angles.size:2 * angles.size],
        balloon, balloon_layout=BALLOON_LAYOUT)
    i0 = int(np.argmin(np.abs(angles)))
    ctx = {"case": {"frame_origin_m": [0.0, 0.0, 0.0]},
           "inst": {"freqs": freqs, "angles": angles, "obs": obs, "i0": i0},
           "freqs": freqs, "angles": angles, "on_col": int(np.asarray(obs.horizontal)[i0]),
           "H0": np.asarray(result["fields"]["p_by_excitation"]["horn"]),
           "W0": np.asarray(result["fields"]["p_by_excitation"]["woofer"]),
           "vert_angles": angles[np.abs(angles) <= 20.0 + 1e-9],
           "vert_cols": [int(np.asarray(obs.vertical)[j]) for j in
                         np.nonzero(np.abs(angles) <= 20.0 + 1e-9)[0]]}
    reference = replay.evaluate_point(ctx, point, detail="preview")
    assert result["metrics"] == reference["metrics"]
    assert result["series"] == reference["series"]
    assert result["vertical"] == reference["vertical"]
    assert result["gate"] == reference["gate"]
    np.testing.assert_allclose(np.asarray(result["fields"]["p_total"]),
                               replay._branches(ctx, point)[2], rtol=0.0, atol=1e-14)
    assert result["installed_pass_badge"] is False
    assert result["fidelity"] == ca.ASSEMBLY_PREVIEW_FIDELITY


def test_fit_search_runs_on_the_returned_component_context() -> None:
    angles = _angles(5.0)
    parts = _parts(angles, _balloon(9, 16))
    freqs = np.geomspace(200.0, 4000.0, 25)
    rng = np.random.default_rng(53)
    shape = (freqs.size, parts["dirs_xyz"].shape[0])
    horn = _component("horn", freqs, parts["dirs_xyz"],
                      rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                      parts=parts)
    woofer = _component("woofer", freqs, parts["dirs_xyz"],
                        rng.normal(size=shape) + 1j * rng.normal(size=shape), distance=1.0,
                        parts=parts)
    point = _point(1000.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation=parts, point=point)
    ctx = result["replay_context"]
    fit = replay.fit_search(ctx, point, budget=20)
    assert fit["policy_id"] == replay.REPLAY_ID
    assert fit["evaluated"] >= 1


def test_bare_direction_grid_has_no_metrics_but_a_complex_result() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0, 20.0]), "h")
    freqs = np.array([500.0, 1000.0, 2000.0])
    horn = _component("horn", freqs, dirs, np.ones((3, 3), dtype=complex), distance=1.0)
    result = _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs})
    assert result["metrics"] is None
    assert result["gate"]["verdict"] == "NOT_APPLICABLE"
    assert np.asarray(result["fields"]["p_total"]).shape == (3, 3)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs},
                  detail="check")
    assert exc.value.code == "REFUSED_METRIC_GRID"


# --------------------------------------------------------------------------- cache


def test_cache_hits_and_invalidates_on_pose_component_and_point() -> None:
    angles = _angles(5.0)
    parts = _parts(angles, _balloon(7, 12))
    dirs = parts["dirs_xyz"]
    freqs = np.array([500.0, 1000.0, 2000.0])
    horn = _component("horn", freqs, dirs, np.ones((3, dirs.shape[0]), dtype=complex),
                      distance=1.0, parts=parts)
    woofer = _component("woofer", freqs, dirs, 0.5 * np.ones((3, dirs.shape[0]),
                                                             dtype=complex),
                        distance=1.0, parts=parts)
    first = _evaluate({"horn": horn, "woofer": woofer}, observation=parts)
    assert first["cache"]["scene"] == "miss" and first["cache"]["variant"] == "miss"
    second = _evaluate({"horn": horn, "woofer": woofer}, observation=parts)
    assert second["cache"]["scene"] == "hit" and second["cache"]["variant"] == "hit"
    moved = _evaluate({"horn": horn, "woofer": woofer},
                      {"horn": {"translation_m": [0.001, 0.0, 0.0]}, "woofer": {}},
                      observation=parts)
    assert moved["cache"]["scene"] == "miss"
    assert moved["provenance"]["components"]["horn"]["pose_digest"] != \
        first["provenance"]["components"]["horn"]["pose_digest"]
    other = _component("horn", freqs, dirs, 2.0 * np.ones((3, dirs.shape[0]), dtype=complex),
                       distance=1.0, parts=parts)
    assert other["component_id"] != horn["component_id"]
    changed = _evaluate({"horn": other, "woofer": woofer}, observation=parts)
    assert changed["cache"]["scene"] == "miss"
    third = _evaluate({"horn": other, "woofer": woofer}, observation=parts,
                      point=_point(1100.0, slope="LR2", delay_ms=0.2, polarity=-1.0))
    assert third["cache"]["scene"] == "hit" and third["cache"]["variant"] == "miss"
    stats = ca.cache_stats()
    assert stats["variant"]["hits"] >= 1 and stats["scene"]["hits"] >= 1
    ca.clear_cache()
    assert ca.cache_stats()["variant"]["entries"] == 0
    assert ca.cache_stats()["scene"]["entries"] == 0


# --------------------------------------------------------------------------- no solver


def test_no_solver_mesher_or_job_is_called(tmp_path: Path, monkeypatch) -> None:
    from hornlab_search.system import speaker_solve

    def boom(*args, **kwargs):
        raise AssertionError("a solver/mesher/job was called on a CPU preview path")

    for name in ("solve_installed", "solve_mesh", "build_installed", "build", "horn_mesh",
                 "cabinet_mesh", "solve"):
        monkeypatch.setattr(speaker_solve, name, boom, raising=True)

    dirs = _cut_dirs(np.array([0.0, 20.0]), "h")
    freqs = np.array([500.0, 1000.0])
    horn = _component("horn", freqs, dirs, np.ones((2, 2), dtype=complex), distance=1.0)
    result = _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs})
    assert result["ok"] is True and result["solver_called"] is False

    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    assert ca.prepare_horn_component(design_hash="abcdef123456", root=tmp_path,
                                     runs_root=runs)["role"] == "horn"
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs,
                                        design_hash="abcdef123456")
    assert inventory["solver_called"] is False

    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "case.json").write_text(json.dumps({
        "design_hash": "abcdef123456", "box": "10in_28L", "status": "solved",
        "frame_origin_m": [0.0, 0.4, 0.0], "distance_m": 1.0,
        "horn_translation_m": [0.0, 0.3, -0.1]}), encoding="utf-8")
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is False
    assert preview["refusal"]["code"] == ca.REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD
    assert preview["solver_called"] is False
    assert preview["piston_fallback"]["usable_for_coherent_sum"] is False


# --------------------------------------------------------------------------- case preview


def _synthetic_case(root: Path, *, leader_run: bool = True, box: str = "10in_28L",
                    driver_id: str | None = None,
                    box_parameters: Mapping[str, Any] | None = None,
                    cabinet_mesh_sha256: str | None = None) -> Path:
    case_dir = root / ("case_leader" if leader_run else "case_noleader")
    case_dir.mkdir(parents=True, exist_ok=True)
    definition = ca.box_definition(box) or {}
    case = {
        "design_hash": "abcdef123456", "box": box, "status": "solved",
        "frame_origin_m": [0.0, 0.4159185199198483, 0.0],
        "cone_center_m": [0.0, 0.094, 0.0],
        "horn_translation_m": [0.0, 0.314, -0.1311799318866053],
        "distance_m": 10.0,
        "box_parameters": (dict(box_parameters) if box_parameters is not None
                           else definition.get("box_parameters")),
        "cabinet_mesh_sha256": (cabinet_mesh_sha256 if cabinet_mesh_sha256 is not None
                                else definition.get("cabinet_mesh_sha256")),
        "grid_id": "synthetic_g11", "n_frequencies": SYNTH_FREQS.size,
        "frame_origin_policy": "frozen_nominal",
        "physical_inputs": {
            "source": {"excitation_tags": [2, 3, 4], "source_motion": "axial"},
            "cabinet": {"box": box,
                        "box_parameters": (dict(box_parameters)
                                           if box_parameters is not None
                                           else definition.get("box_parameters")),
                        "cabinet_mesh_sha256": (cabinet_mesh_sha256
                                                if cabinet_mesh_sha256 is not None
                                                else definition.get("cabinet_mesh_sha256"))},
            "numerical": {"grid_id": "synthetic_g11",
                          "n_frequencies": int(SYNTH_FREQS.size),
                          "frequencies_sha256": _sha(SYNTH_FREQS)},
        },
    }
    if driver_id is not None:
        case["driver_id"] = driver_id
    if leader_run:
        case["leader_run"] = "run1"
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    return case_dir


def test_preview_for_case_places_the_cabinet_at_the_declared_origin(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is True, preview.get("refusal")
    woofer_pose = preview["provenance"]["components"]["woofer"]["pose"]["translation_m"]
    assert woofer_pose == pytest.approx([0.0, 0.094, 0.0])
    horn_pose = preview["provenance"]["components"]["horn"]["pose"]["translation_m"]
    assert horn_pose == pytest.approx([0.0, 0.314, -0.1311799318866053])
    # 10in_28L spacing: the horn axis sits 220 mm above the cone centre, not 314 mm.
    assert (horn_pose[1] - woofer_pose[1]) * 1e3 == pytest.approx(220.0, abs=1e-3)
    assert preview["pose_policy"] == "driver_centre_at_case_cone_center_m"
    assert preview["installed_pass_badge"] is False
    assert preview["solver_called"] is False


def test_preview_for_case_baffle_origin_places_the_cabinet_at_zero(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_BAFFLE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is True, preview.get("refusal")
    assert preview["provenance"]["components"]["woofer"]["pose"]["translation_m"] == \
        [0.0, 0.0, 0.0]
    assert preview["pose_policy"] == "cabinet_baffle_origin_at_case_frame_origin"


def test_preview_for_case_refuses_an_unplaceable_origin_kind(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_PROJECT)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is False
    assert preview["refusal"]["code"] == "REFUSED_POSE"
    explicit = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs,
                                   cabinet_translation_m=[0.0, 0.0, 0.0])
    assert explicit["ok"] is True, explicit.get("refusal")
    assert explicit["pose_policy"] == "explicit_cabinet_translation_m"


def test_preview_for_case_refuses_an_ambiguous_response(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456", seed=1)
    _write_standalone_response(runs / "run2" / "designs" / "abcdef123456", seed=2)
    case_dir = _synthetic_case(tmp_path, leader_run=False)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is False
    assert preview["refusal"]["code"] == "REFUSED_AMBIGUOUS_COMPONENT"
    assert len(preview["candidates"]) == 2
    # With the case's own run record the same situation is pinned, not ambiguous.
    pinned = _synthetic_case(tmp_path)                     # writes case_leader
    ok = ca.preview_for_case(pinned, root=tmp_path, runs_root=runs)
    assert ok["ok"] is True, ok.get("refusal")


def test_preview_for_case_discloses_the_horn_mesh_lineage(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is True, preview.get("refusal")
    lineage = preview["component_binding"]["mesh_lineage"]
    assert lineage["standalone_quadrants"] == "1"
    assert lineage["same_mesh_identity"] is False
    assert lineage["disclosed_difference"]
    assert any("mesh lineage" in w and "NOT the installed reference's mesh" in w
               for w in preview["warnings"])


TEST_ROOT = Path(__file__).resolve().parents[2]
REAL_10IN = ("system_runs/campaign_home_2026-12-11_epw8/cases/"
             "40a696512195__10in_28L__spacing220_p80/case")


@pytest.mark.skipif(not (TEST_ROOT / REAL_10IN).is_dir(),
                    reason="local installed reference case not in this checkout")
def test_real_case_mesh_lineage_is_disclosed_not_claimed_exact() -> None:
    preview = ca.preview_for_case(TEST_ROOT / REAL_10IN, root=TEST_ROOT)
    binding = preview.get("component_binding") or {}
    lineage = binding.get("mesh_lineage") or {}
    assert binding.get("file_sha256"), "the response file must still be pinned exactly"
    assert lineage["standalone_mesh_digest"]
    assert lineage["case_horn_mesh_sha256"]
    assert lineage["same_mesh_identity"] is False
    assert lineage["disclosed_difference"]
    # A matching registered cabinet artifact makes this a positive preview on this checkout;
    # without one it is the typed refusal path.  The mesh-lineage disclosure is required either way.
    assert preview.get("ok") in (True, False)
    if preview.get("ok") is True:
        assert (preview.get("frequency") or {}).get("native_support_qualified") is False
        assert preview.get("metrics") is None
        assert (preview.get("gate") or {}).get("verdict") == "NOT_APPLICABLE"
    else:
        assert preview["refusal"]["code"] == ca.REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD


def test_preview_for_case_refuses_a_fields_hash_mismatch(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    case["fields_sha256"] = "0" * 64
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    arrays = {
        "angles_deg": np.arange(-90.0, 90.0 + 5.0, 5.0),
        "balloon_dirs": _balloon(5, 8),
        "freqs_hz": np.array([500.0, 1000.0, 2000.0]),
    }
    np.savez(case_dir / "fields.npz", **arrays)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    refused = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert refused["ok"] is False
    assert refused["refusal"]["code"] == "REFUSED_FIELDS_HASH_MISMATCH"
    assert "never substituted" in refused["refusal"]["remedy"]
    json.dumps(refused, allow_nan=False)


def test_preview_for_case_refuses_a_malformed_installed_grid(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    np.savez(case_dir / "fields.npz", freqs_hz=np.array([500.0, 1000.0]))   # no angles_deg
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    refused = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert refused["ok"] is False
    assert refused["refusal"]["code"] == "REFUSED_MALFORMED_FIELD"
    assert "horn grid is never substituted" in refused["refusal"]["remedy"]


def test_claims_never_contradict_each_other() -> None:
    components, observation, freqs = _mixed_pair()
    relative = _evaluate(components, observation=observation, freqs_hz=freqs)
    assert "absolute_spl" in relative["claims"]["refused"]
    assert "calibrated_absolute_sum" not in relative["claims"]["allowed"]
    reference = {"per_input": "V_rms", "value": 2.83, "unit": "V"}
    dirs = observation["dirs_xyz"]
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                      per_input="V_rms", reference=reference)
    woofer = _component("woofer", freqs, dirs, _isotropic(freqs, dirs), distance=1.0,
                        per_input="V_rms", reference=reference)
    calibrated = _evaluate({"horn": horn, "woofer": woofer}, observation=observation,
                           freqs_hz=freqs, level_mode="calibrated")
    assert "calibrated_absolute_sum" in calibrated["claims"]["allowed"]
    for result in (relative, calibrated):
        allowed = set(result["claims"]["allowed"])
        refused = set(result["claims"]["refused"])
        assert not (allowed & refused), sorted(allowed & refused)


def test_frame_basis_carries_the_assembly_frame_identity_only() -> None:
    components, observation, freqs = _mixed_pair()
    result = _evaluate(components, observation=observation, freqs_hz=freqs)
    carrier = result["frame"]["assembly_frame_carrier"]
    assert carrier["role"] == "assembly_frame_carrier"
    assert carrier["geometry_id"] == result["frame"]["geometry_id"]
    assert result["provenance"]["assembly_frame_carrier"] == carrier
    for role in ("horn", "woofer"):
        digest = result["provenance"]["components"][role]["geometry_digest"]
        assert digest and digest != carrier["geometry_id"]


# --------------------------------------------------------------------------- cabinet identity


def _write_named_artifact(tmp_path: Path, component: Mapping[str, Any],
                          name: str) -> Path:
    return ca.write_component_artifact(tmp_path / "component_artifacts", component=component,
                                       name=name)


def test_wrong_driver_never_matches_a_case_without_driver_id(tmp_path: Path) -> None:
    """The verifier repro: an artifact naming a driver must not match a case with no driver_id."""
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)                     # no driver_id
    component, _ = _artifact_component(driver_id="WRONG_DRIVER")
    _write_named_artifact(tmp_path, component, "field")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    assert inventory["cabinet"]["refusal"]["code"] == \
        ca.REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD
    assert inventory["cabinet"]["refusal"]["identity_code"] == "REFUSED_CABINET_IDENTITY"
    problems = inventory["cabinet"]["refusal"]["identity_mismatches"][0]["problems"]
    assert any("driver_id" in p and "no authoritative driver_id" in p for p in problems)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is False
    assert preview["refusal"]["identity_code"] == "REFUSED_CABINET_IDENTITY"
    json.dumps(preview, allow_nan=False)


def test_explicit_case_driver_requires_an_exact_match(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path, driver_id="10PR320")
    good, _ = _artifact_component(driver_id="10PR320")
    bad, _ = _artifact_component(driver_id="12PR300")
    _write_named_artifact(tmp_path, bad, "a_bad")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    _write_named_artifact(tmp_path, good, "b_good")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is True
    assert inventory["cabinet"]["matched"]["driver_id"] == "10PR320"


def test_same_label_wrong_physical_box_is_refused(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)                      # 10in_28L parameters
    other = ca.box_definition("12in")
    wrong, _ = _artifact_component(box="10in_28L")            # same label ...
    wrong["artifact"] = dict(wrong["artifact"])
    wrong["artifact"]["cabinet_identity"] = dict(wrong["artifact"]["cabinet_identity"])
    # ... but the declared physical box is a different one (same label).
    wrong["artifact"]["cabinet_identity"]["box_parameters"] = dict(other["box_parameters"])
    _write_named_artifact(tmp_path, wrong, "wrong_box")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    problems = inventory["cabinet"]["refusal"]["identity_mismatches"][0]["problems"]
    assert any("box_parameters differ" in p or "box_parameters keys differ" in p
               for p in problems)


def test_artifact_without_independent_cabinet_flag_is_not_a_cabinet(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component()
    component["artifact"]["independent_cabinet_field"] = False
    _write_named_artifact(tmp_path, component, "assembled_like")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    reasons = [row["reason"] for row in inventory["cabinet"]["refused_candidates"]]
    assert any("independent_cabinet_field" in r for r in reasons)


def test_duplicate_identity_candidates_are_ambiguous_until_exact_ref(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    first, _ = _artifact_component()
    second, _ = _artifact_component()
    second = dict(second)
    second["pressure_pa"] = np.asarray(second["pressure_pa"]) * 1.01
    second["component_id"] = "duplicate_but_different_field"
    _write_named_artifact(tmp_path, first, "a_first")
    _write_named_artifact(tmp_path, second, "b_second")
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    assert inventory["cabinet"]["refusal"]["code"] == "REFUSED_AMBIGUOUS_CABINET"
    assert len(inventory["cabinet"]["ambiguous_candidates"]) == 2
    # An exact reference resolves it without guessing.
    exact = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir,
                                    artifact_ref=str(tmp_path / "component_artifacts"
                                                     / "b_second.json"))
    assert exact["cabinet"]["available"] is True
    assert exact["cabinet"]["matched"]["field"]["file"] == "b_second.npz"


def test_manifest_only_availability_is_not_field_eligibility(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component()
    manifest = _write_named_artifact(tmp_path, component, "field")
    registry = ca.registry_manifests(tmp_path, verify_fields=False)
    row = registry["manifests"][0]
    assert row["verification"] == "manifest_only"
    assert row["usable_for_coherent_sum"] is False
    verified = ca.registry_manifests(tmp_path, verify_fields=True)["manifests"][0]
    assert verified["verification"] == "field_verified"
    assert verified["usable_for_coherent_sum"] is True
    # A changed field digest is not eligible and is never selected.
    npz_path = manifest.with_name("field.npz")
    arrays = dict(np.load(npz_path))
    arrays["pressure_pa"] = np.asarray(arrays["pressure_pa"]) * 1.5
    np.savez(npz_path, **arrays)
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir)
    assert inventory["cabinet"]["available"] is False
    reasons = [row["reason"] for row in inventory["cabinet"]["refused_candidates"]]
    assert any("field bytes not verified" in r for r in reasons)


def test_registry_truncation_refuses_instead_of_hiding_matches(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    wrong, _ = _artifact_component(box="12in")
    right, _ = _artifact_component()
    _write_named_artifact(tmp_path, wrong, "a_wrong")
    _write_named_artifact(tmp_path, right, "z_right")
    registry = ca.registry_manifests(tmp_path, limit=1, verify_fields=True)
    assert registry["total"] == 2 and registry["returned"] == 1 and registry["truncated"]
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir,
                                        registry_limit=1)
    assert inventory["cabinet"]["available"] is False
    assert inventory["cabinet"]["refusal"]["code"] == "REFUSED_REGISTRY_TRUNCATED"
    # The exact reference bypasses the bounded scan.
    exact = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir,
                                    registry_limit=1,
                                    artifact_ref=str(tmp_path / "component_artifacts"
                                                     / "z_right.json"))
    assert exact["cabinet"]["available"] is True


def test_conflicting_explicit_box_with_a_case_is_refused(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    inventory = ca.inventory_components(root=tmp_path, runs_root=runs, case_dir=case_dir,
                                        box="12in")
    assert inventory["cabinet"]["available"] is False
    assert any("conflicts with the installed case box" in p
               for p in inventory["cabinet"]["identity"]["problems"])


def test_stale_loaded_artifact_identity_is_revalidated(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component()
    manifest = _write_named_artifact(tmp_path, component, "field")
    loaded = ca.load_component_artifact(manifest, root=tmp_path)
    required = ca._case_cabinet_identity(
        json.loads((case_dir / "case.json").read_text(encoding="utf-8")))
    ca._verify_loaded_cabinet_identity(loaded, required)          # clean
    loaded["artifact"]["cabinet_identity"]["box_parameters"] = {
        **loaded["artifact"]["cabinet_identity"]["box_parameters"], "width_m": 0.42}
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca._verify_loaded_cabinet_identity(loaded, required)
    assert exc.value.code == "REFUSED_CABINET_IDENTITY"


def test_component_from_cabinet_fields_selects_the_cone_and_keeps_the_port() -> None:
    angles = _angles(5.0)
    freqs = SYNTH_FREQS.copy()
    balloon = _balloon(13, 24)
    rng = np.random.default_rng(61)
    shape = (freqs.size, angles.size)
    pressure = np.zeros((freqs.size, 3, 2, angles.size), dtype=complex)
    pressure[:, 0, :, :] = 0.1                      # throat tag 2 (unused)
    noise = rng.normal(size=shape) + 1j * rng.normal(size=shape)
    pressure[:, 1, 0, :] = noise                    # cone tag 3, H plane
    pressure[:, 1, 1, :] = noise * 0.5              # cone tag 3, V plane
    pressure[:, 2, :, :] = 100.0 + 0.0j             # port tag 4 (must not be mixed in)
    balloon_pressure = rng.normal(size=(freqs.size, 3, balloon.shape[0])) + \
        1j * rng.normal(size=(freqs.size, 3, balloon.shape[0]))
    definition = ca.box_definition("10in_28L")
    fields = {
        "freqs_hz": freqs, "angles_deg": angles, "channel_tags": [2, 3, 4],
        "pressure": pressure, "balloon_dirs": balloon,
        "balloon_pressure": balloon_pressure,
    }
    component = ca.component_from_cabinet_fields(
        fields=fields, box="10in_28L", box_parameters=definition["box_parameters"],
        cabinet_mesh_sha256=definition["cabinet_mesh_sha256"],
        distance_m=10.0, origin_xyz_m=(0.0, 0.4159185199198483, 0.0),
        origin_kind=ca.ORIGIN_KIND_ASSEMBLY, grid_id="g11",
        n_frequencies=freqs.size, frequency_grid_sha256=_sha(freqs))
    from hornlab_search.compare.hornfab_side import accel_to_canonical
    expected_h = accel_to_canonical(pressure[:, 1, 0, :], freqs)
    np.testing.assert_allclose(np.asarray(component["pressure_pa"])[:, :angles.size],
                               expected_h, rtol=0.0, atol=0.0)
    artifact = component["artifact"]
    assert artifact["independent_cabinet_field"] is True
    assert artifact["origin_kind"] == ca.ORIGIN_KIND_ASSEMBLY
    assert artifact["origin_policy_note"]
    assert artifact["cabinet_identity"]["component_channel_tag"] == 3
    assert artifact["cabinet_identity"]["port_channel_tag"] == 4
    assert artifact["producer"]["port_present"] is True
    assert "not added into the cone trace" in artifact["producer"]["port_note"]
    assert component["balloon_n"] == balloon.shape[0]
    # The imported field is a valid cabinet artifact for the same box identity.
    assert artifact["cabinet_identity"]["box_parameters"] == definition["box_parameters"]
    assert artifact["cabinet_identity"]["cabinet_mesh_sha256"] == \
        definition["cabinet_mesh_sha256"]


def test_assembly_frame_origin_places_the_cabinet_without_cone_offset(tmp_path: Path) -> None:
    """A cabinet-only field solved around the case frame origin is placed with translation 0."""
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    frame_origin = (0.0, 0.4159185199198483, 0.0)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_ASSEMBLY,
                                       origin_xyz_m=frame_origin)
    _write_named_artifact(tmp_path, component, "field")
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is True, preview.get("refusal")
    assert preview["pose_policy"] == "assembly_frame_origin_already_in_artifact"
    pose = preview["provenance"]["components"]["woofer"]["pose"]["translation_m"]
    assert pose == [0.0, 0.0, 0.0]
    origin = preview["provenance"]["components"]["woofer"]["basis"]["origin_xyz_m"]
    assert origin == pytest.approx(list(frame_origin))


# --------------------------------------------------------------------------- support gates


def test_a_sparse_interpolation_bracket_is_refused() -> None:
    dirs = _cut_dirs(np.array([0.0, 20.0]), "h")
    horn = _component("horn", np.array([500.0, 2000.0]), dirs,
                      np.ones((2, 2), dtype=complex), distance=1.0)
    woofer = _component("woofer", np.array([500.0, 2000.0]), dirs,
                        np.ones((2, 2), dtype=complex), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                  freqs_hz=[500.0, 1000.0, 2000.0])
    assert exc.value.code == "REFUSED_FREQUENCY_GAP"
    # An explicit wider allowance makes the same request evaluable, but never native-qualified.
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       freqs_hz=[500.0, 1000.0, 2000.0], max_interpolation_gap_oct=2.5)
    assert result["frequency"]["native_support_qualified"] is False
    assert result["metrics"] is None


def test_interpolation_uses_the_selected_per_direction_radius() -> None:
    """Unequal stored radii: the delay compensation and propagation use each direction's radius."""
    dirs = np.array([[0.0, 0.0, 1.0], [math.sqrt(0.5), 0.0, math.sqrt(0.5)]])
    radii = np.array([1.0, 2.0])
    freqs = np.array([800.0, 1000.0])
    rng = np.random.default_rng(67)
    p_h = rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2))
    horn = ca.component_from_fields(role="horn", freqs_hz=freqs, dirs_xyz=dirs,
                                    pressure_pa=p_h, distance_m=1.0, radii_m=radii)
    woofer = ca.component_from_fields(role="woofer", freqs_hz=np.array([800.0, 1100.0]),
                                      dirs_xyz=dirs,
                                      pressure_pa=np.ones((2, 2), dtype=complex), distance_m=1.0)
    result = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                       freqs_hz=[1000.0], radius=2.0)
    field = np.asarray(result["fields"]["p_by_excitation"]["horn"])[0]
    # 1000 Hz is a native knot of the horn field: exact stored sample * radial factor.
    target = 2.0 * dirs
    distance = np.linalg.norm(target, axis=1)
    k = 2.0 * math.pi * 1000.0 / C_AIR
    exact = np.abs(distance - radii) <= 1e-9 * np.maximum(1.0, radii)
    scale = np.where(exact, 1.0, radii / distance)
    phase = np.where(exact, 0.0, -k * (distance - radii))
    expected = p_h[1] * scale * np.exp(1j * phase)
    np.testing.assert_allclose(field, expected, rtol=0.0, atol=1e-14)
    # And the interpolated 950 Hz bracket differs per direction (no scalar stand-in).
    mixed = _evaluate({"horn": horn, "woofer": woofer}, observation={"dirs_xyz": dirs},
                      freqs_hz=[900.0], radius=2.0, max_interpolation_gap_oct=1.0)
    mixed_field = np.asarray(mixed["fields"]["p_by_excitation"]["horn"])[0]
    ratio = mixed_field / expected * (p_h[1] / p_h[1])
    assert abs(ratio[0] - ratio[1]) > 1e-6


def test_near_field_requests_are_refused_and_the_model_is_labelled() -> None:
    dirs = _cut_dirs(np.array([0.0, 20.0]), "h")
    horn = _component("horn", np.array([500.0, 1000.0]), dirs,
                      np.ones((2, 2), dtype=complex), distance=10.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs}, radius=2.0)
    assert exc.value.code == "REFUSED_NEAR_FIELD"
    far = _evaluate({"horn": horn, "woofer": horn}, observation={"dirs_xyz": dirs}, radius=10.0)
    assert far["frame"]["propagation"]["model"] == ca.PROPAGATION_MODEL_ID
    assert far["frame"]["propagation"]["validated_domain_m"]["horn"]["min_receiver_distance_m"] \
        == pytest.approx(5.0)
    assert far["provenance"]["receivers"]["horn"]["min"] == pytest.approx(10.0)
    assert far["angular_sampling"]["error_by_topology"]["horn"]["directions"]["max_deg"] == 0.0


def test_observation_and_frequency_caps_are_typed_refusals() -> None:
    dirs = _fibonacci(ca.MAX_OBSERVATION_DIRECTIONS + 1)
    horn = ca.component_from_fields(role="horn", freqs_hz=np.array([500.0, 1000.0]),
                                    dirs_xyz=dirs, pressure_pa=np.ones((2, dirs.shape[0]),
                                                                       dtype=complex),
                                    distance_m=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.evaluate_components({"horn": horn, "woofer": horn}, {"horn": {}, "woofer": {}},
                               frame_origin_m=[0.0, 0.0, 0.0], observation_distance_m=1.0,
                               observation={"dirs_xyz": dirs})
    assert exc.value.code == "REFUSED_RANGE"
    small = _cut_dirs(np.array([0.0, 20.0]), "h")
    comp = _component("horn", np.array([500.0, 1000.0]), small,
                      np.ones((2, 2), dtype=complex), distance=1.0)
    with pytest.raises(ca.AssemblyRefusal) as exc:
        _evaluate({"horn": comp, "woofer": comp}, observation={"dirs_xyz": small},
                  freqs_hz=list(np.geomspace(100.0, 1000.0,
                                             ca.MAX_EVALUATION_FREQUENCIES + 1)))
    assert exc.value.code == "REFUSED_RANGE"


def test_bad_pose_types_are_typed_refusals() -> None:
    dirs = _cut_dirs(np.array([0.0, 20.0]), "h")
    horn = _component("horn", np.array([500.0, 1000.0]), dirs,
                      np.ones((2, 2), dtype=complex), distance=1.0)
    for pose in ({"translation_m": "abc"},
                 {"translation_m": [0.0, 0.0]},
                 {"rotation_matrix": "identity"},
                 {"rotation_vector": [0.0, 0.0, 0.0, 0.0]}):
        with pytest.raises(ca.AssemblyRefusal) as exc:
            _evaluate({"horn": horn, "woofer": horn},
                      {"horn": pose, "woofer": {}}, observation={"dirs_xyz": dirs})
        assert exc.value.code == "REFUSED_POSE"


def test_prescribed_motion_claims_stay_disjoint_and_uncalibrated() -> None:
    dirs = _cut_dirs(np.array([0.0, 10.0, 20.0]), "h")
    freqs = np.array([500.0, 1000.0, 2000.0])
    horn = _component("horn", freqs, dirs, _isotropic(freqs, dirs), distance=1.0)
    woofer = _component("woofer", freqs, dirs, _isotropic(freqs, dirs), distance=1.0)
    calibrated = _evaluate({"horn": horn, "woofer": woofer},
                           observation={"dirs_xyz": dirs}, freqs_hz=freqs,
                           level_mode="calibrated")
    assert "prescribed_motion_absolute_pressure" in calibrated["claims"]["allowed"]
    assert "calibrated_absolute_sum" not in calibrated["claims"]["allowed"]
    assert "absolute_spl" in calibrated["claims"]["refused"]
    assert not set(calibrated["claims"]["allowed"]) & set(calibrated["claims"]["refused"])


# --------------------------------------------------------------------------- draft preview


def _stub_resolution(monkeypatch, tmp_path: Path) -> None:
    """Stub the production resolvers so the draft pipeline is exercised without a real design."""
    from types import SimpleNamespace
    from hornlab_search.system import installed_session as S
    from hornlab_search.system import speaker_solve as ss

    mesh_file = tmp_path / "horn.msh"
    mesh_file.write_text("stub", encoding="utf-8")
    points = np.array([[0.0, 0.0, 0.0], [0.25, 0.16, 0.2]])
    resolved = SimpleNamespace(case_json=None, stored_mesh=str(mesh_file),
                               design_hash="abcdef123456", design=None,
                               cfg=SimpleNamespace(mesh=SimpleNamespace(quadrants="1")),
                               box="10in_28L")
    selection = SimpleNamespace(
        design_hash="abcdef123456", box="10in_28L", model="full",
        pose_offset_mm=(0.0, 0.0, 0.0), pose_source="nominal_flush", pose=None,
        to_dict=lambda: {"design_hash": "abcdef123456", "box": "10in_28L",
                         "model": "full", "pose_offset_mm": [0.0, 0.0, 0.0]})
    monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: resolved)
    monkeypatch.setattr(ss, "read_mesh", lambda path: (points, np.zeros((0, 3), int),
                                                      np.zeros(0, int)))
    monkeypatch.setattr(ss, "nominal_translation_m", lambda pts, box: (0.0, 0.4, -0.2))
    monkeypatch.setattr(S, "select_assembly", lambda *a, **k: selection)


def test_preview_for_draft_validates_the_draft(tmp_path: Path) -> None:
    base = ca.preview_for_draft(root=tmp_path, draft={})
    assert base["ok"] is False and base["refusal"]["code"] == "REFUSED_RANGE"
    bad_box = ca.preview_for_draft(root=tmp_path, draft={"design_hash": "abcdef123456",
                                                         "box": "nope_box"})
    assert bad_box["refusal"]["code"] == "REFUSED_DESIGN"
    no_source = ca.preview_for_draft(root=tmp_path, draft={"box": "10in_28L"})
    assert no_source["refusal"]["code"] == "REFUSED_MISSING_SOURCE"
    outside = tmp_path.parent / "outside_case"
    outside.mkdir(exist_ok=True)
    external = ca.preview_for_draft(root=tmp_path,
                                    draft={"clone_ref": str(outside), "box": "10in_28L"})
    assert external["refusal"]["code"] == "REFUSED_OUTSIDE_ROOT"
    json.dumps(base, allow_nan=False)


def test_preview_for_draft_end_to_end_with_stubbed_resolution(tmp_path: Path,
                                                              monkeypatch) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    _write_named_artifact(tmp_path, component, "field")
    _stub_resolution(monkeypatch, tmp_path)
    draft = {"design_hash": "abcdef123456", "box": "10in_28L",
             "placement": {"kind": "flush"}}
    result = ca.preview_for_draft(root=tmp_path, draft=draft, runs_root=runs)
    assert result["ok"] is True, result.get("refusal")
    assert result["draft_provider"] == "component_preview_draft"
    assert result["solver_called"] is False and result["json_safe"] is True
    assert result["identity"]["draft_digest"] == result["draft_digest"]
    assert result["identity"]["scene_digest"] == result["scene_digest"]
    assert result["identity"]["horn_file_sha256"]
    assert result["identity"]["cabinet_file_sha256"]
    assert result["pose"]["pose_source"] == "nominal_flush"
    assert result["pose"]["translation_mm"] == pytest.approx([0.0, 400.0, -200.0])
    assert result["frame_origin_m"] == pytest.approx([0.0, 0.4, 0.0])
    json.dumps(result, allow_nan=False)
    stale = ca.preview_for_draft(root=tmp_path, draft=draft, runs_root=runs,
                                 expected={"draft_digest": "0" * 16})
    assert stale["ok"] is False and stale["refusal"]["code"] == "REFUSED_STALE"
    # A matching expected digest passes.
    same = ca.preview_for_draft(root=tmp_path, draft=draft, runs_root=runs,
                                expected={"draft_digest": result["draft_digest"],
                                          "scene_digest": result["scene_digest"]})
    assert same["ok"] is True


def test_inventory_box_filter_prevents_a_wrong_box_match(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    component, _ = _artifact_component(box="12in")
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    mismatched = ca.inventory_components(root=tmp_path, runs_root=runs,
                                         design_hash="abcdef123456", box="10in_28L")
    assert mismatched["cabinet"]["available"] is False
    assert mismatched["cabinet"]["refusal"]["code"] == \
        ca.REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD
    matched = ca.inventory_components(root=tmp_path, runs_root=runs,
                                      design_hash="abcdef123456", box="12in")
    assert matched["cabinet"]["available"] is True
    assert matched["cabinet"]["matched"]["box"] == "12in"


def test_fit_preview_for_case_returns_a_json_safe_fit(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    fit = ca.fit_preview_for_case(case_dir, budget=10, root=tmp_path, runs_root=runs)
    assert fit["ok"] is True, fit.get("refusal")
    assert fit["provider"] == "component_preview_fit"
    assert fit["fit"]["policy_id"] == replay.REPLAY_ID
    assert fit["installed_pass_badge"] is False and fit["solver_called"] is False
    assert fit["mesh_lineage"]["disclosed_difference"]
    json.dumps(fit, allow_nan=False)


def test_preview_for_case_is_strictly_json_safe(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    _write_standalone_response(runs / "run1" / "designs" / "abcdef123456")
    case_dir = _synthetic_case(tmp_path)
    refusal = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert refusal["ok"] is False
    json.dumps(refusal, allow_nan=False)                   # must not raise

    component, _ = _artifact_component(origin_kind=ca.ORIGIN_KIND_DRIVER_CENTRE)
    ca.write_component_artifact(tmp_path / "component_artifacts", component=component)
    preview = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs)
    assert preview["ok"] is True, preview.get("refusal")
    text = json.dumps(preview, allow_nan=False)
    assert "fields" not in preview and "replay_context" not in preview
    restored = json.loads(text)
    assert restored["metrics"]["seated_loss"]["value_db"] == \
        preview["metrics"]["seated_loss"]["value_db"]
    assert isinstance(restored["metrics"]["seated_loss"]["value_db"], float)
    assert math.isfinite(restored["metrics"]["seated_loss"]["value_db"])
    assert restored["summary"]["seated_loss_db"] == preview["metrics"]["seated_loss"]["value_db"]
    assert restored["case"]["box"] == "10in_28L"
    # The Python-only raw handle is opt-in and does carry the arrays.
    raw = ca.preview_for_case(case_dir, root=tmp_path, runs_root=runs, include_fields=True)
    assert np.asarray(raw["fields"]["p_total"]).ndim == 2


# --------------------------------------------------------------------------- Boundary Lab import

BL_WIDE = ("system_runs/system/ev_wide_default_real/"
           "20261120T051740Z-wide_200_2500-46632-3de4e1d9/run")
BL_ASSEMBLED = ("system_runs/system/ev_assembled_motor_real/"
                "20261120T150709Z-wide_assembled-01612-383da940/run")


@pytest.mark.skipif(not (Path(__file__).resolve().parents[2] / BL_WIDE).is_dir(),
                    reason="local Boundary Lab reference result not in this checkout")
def test_bl_import_loads_an_isolated_cabinet_result() -> None:
    root = Path(__file__).resolve().parents[2]
    cabinet = ca.component_from_bl_headless(root / BL_WIDE, root=root)
    artifact = cabinet["artifact"]
    assert artifact["independent_cabinet_field"] is True
    assert artifact["prototype"] is True
    assert cabinet["per_input"] == "V_rms"
    assert artifact["basis"]["reference"]["value"] == pytest.approx(2.83)
    assert artifact["basis"]["reference"]["unit"] == "V"
    assert cabinet["balloon_n"] == 0
    assert cabinet["h_n"] == 37 and cabinet["v_n"] == 37
    assert artifact["band_hz"] == [200.0, 2500.0]
    assert artifact["distance_m"] == pytest.approx(2.0)
    assert np.allclose(np.asarray(cabinet["radii_m"]), 2.0)
    assert artifact["box"].startswith("bl_vented_")
    assert artifact["geometry_digest"]
    assert artifact["basis"]["source_geometry_hash"] == artifact["geometry_digest"]
    producer = artifact["producer"]
    assert producer["bl_result"]["bl_install_commit"]
    assert producer["data_quality"]["transducer_reference_voltage_v"] == pytest.approx(2.83)


@pytest.mark.skipif(not (Path(__file__).resolve().parents[2] / BL_ASSEMBLED).is_dir(),
                    reason="local Boundary Lab assembled result not in this checkout")
def test_bl_import_refuses_an_assembled_result() -> None:
    root = Path(__file__).resolve().parents[2]
    with pytest.raises(ca.AssemblyRefusal) as exc:
        ca.component_from_bl_headless(root / BL_ASSEMBLED, root=root)
    assert exc.value.code == "REFUSED_NOT_INDEPENDENT_CABINET"
    assert "horn" in exc.value.message.lower()
