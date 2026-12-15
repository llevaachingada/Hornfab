"""The installed session must consume a pose exactly, refuse it clearly, and key reuse by it."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.search import speaker_fitness as sf
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_solve as ss


# --------------------------------------------------------------------------- pose arithmetic


def _horn_points():
    """A synthetic raw horn: throat at z = 0, mouth 200 mm forward, 150 mm above the axis."""
    return np.array([[0.0, 0.000, 0.000],
                     [0.100, 0.150, 0.200],
                     [-0.100, 0.150, 0.200]])


def test_the_assembly_frame_is_converted_to_the_solver_frame_exactly():
    """assembly dz = 0 must reproduce the solver's own nominal, not a second convention."""
    points = _horn_points()
    pose = {"kind": "horn_cabinet_pose_v1", "legal": True,
            "clearance": {"status": "PASS"},
            "translation_mm": [0.0, 0.0, 0.0], "dx_mm": 0.0, "dy_mm": 0.0, "dz_mm": 0.0}
    delta = ss.pose_offset_from_assembly(pose, points, "12in")
    nominal = ss.nominal_translation_m(points, "12in")
    # the applied shift is the nominal shift, so the mouth keeps the assembly's own z_max
    assert nominal[2] + delta[2] / 1e3 == pytest.approx(0.0, abs=1e-12)
    assert points[:, 2].max() + (nominal[2] + delta[2] / 1e3) == pytest.approx(points[:, 2].max())


def test_a_forward_assembly_offset_moves_the_mouth_by_that_much():
    points = _horn_points()
    base = ss.nominal_translation_m(points, "12in")
    pose = {"kind": "horn_cabinet_pose_v1", "legal": True, "clearance": {"status": "PASS"},
            "translation_mm": [0.0, 0.0, 60.0], "dx_mm": 0.0, "dy_mm": 0.0, "dz_mm": 60.0}
    delta = ss.pose_offset_from_assembly(pose, points, "12in")
    mouth = points[:, 2].max() + (base[2] + delta[2] / 1e3)
    assert mouth == pytest.approx(points[:, 2].max() + 0.060)
    assert (base[2] + delta[2] / 1e3) == pytest.approx(0.060)


def test_a_lower_assembly_offset_moves_the_horn_down_by_that_much():
    points = _horn_points()
    base = ss.nominal_translation_m(points, "12in")
    pose = {"kind": "horn_cabinet_pose_v1", "legal": True, "clearance": {"status": "PASS"},
            "translation_mm": [0.0, base[1] * 1e3 - 120.0, 0.0],
            "dx_mm": 0.0, "dy_mm": base[1] * 1e3 - 120.0, "dz_mm": 0.0}
    delta = ss.pose_offset_from_assembly(pose, points, "12in")
    assert delta[1] == pytest.approx(-120.0)


def test_an_illegal_pose_is_never_converted():
    points = _horn_points()
    pose = {"kind": "horn_cabinet_pose_v1", "legal": False,
            "clearance": {"status": "VIOLATION"}, "translation_mm": [0.0, 0.0, 0.0]}
    with pytest.raises(ss.DesignResolutionError, match="not legal"):
        ss.pose_offset_from_assembly(pose, points, "12in")


def test_a_pose_without_pass_clearance_is_never_converted():
    points = _horn_points()
    pose = {"kind": "horn_cabinet_pose_v1", "legal": True,
            "clearance": {"status": "UNPROVEN"}, "translation_mm": [0.0, 0.0, 0.0]}
    with pytest.raises(ss.DesignResolutionError, match="PASS clearance"):
        ss.pose_offset_from_assembly(pose, points, "12in")


# --------------------------------------------------------------------------- offset vocabulary


def test_the_historical_two_value_offset_means_no_depth_change():
    assert ss.normalise_pose_offset([25.0, -50.0]) == (25.0, -50.0, 0.0)
    assert ss.normalise_pose_offset(None) == (0.0, 0.0, 0.0)


def test_an_offset_mapping_uses_the_declared_keys():
    assert ss.normalise_pose_offset({"dx_mm": 1.0, "dy_mm": 2.0, "dz_mm": 3.0}) == (1.0, 2.0, 3.0)
    with pytest.raises(ss.DesignResolutionError, match="lacks"):
        ss.normalise_pose_offset({"dx_mm": 1.0, "dy_mm": 2.0})


@pytest.mark.parametrize("bad", [[1.0], [1.0, 2.0, 3.0, 4.0], [1.0, float("nan"), 0.0],
                                 [1.0, 2.0, "up"], [9000.0, 0.0, 0.0]])
def test_a_bad_offset_is_refused(bad):
    with pytest.raises(ss.DesignResolutionError):
        ss.normalise_pose_offset(bad)


def test_a_saturated_clearance_reads_as_a_lower_bound():
    reading = S.clearance_reading({"achieved_clearance_mm": 50.0, "clearance": {"status": "PASS"}})
    assert reading["status"] == "at_least" and reading["saturated"] is True
    measured = S.clearance_reading({"achieved_clearance_mm": 3.4})
    assert measured["status"] == "measured" and measured["saturated"] is False
    assert S.clearance_reading({})["status"] == "unmeasured"


# --------------------------------------------------------------------------- cache identity


def test_the_nominal_placement_keeps_the_pre_pose_identity():
    """A default physical input may not add a key, or every stored record changes identity."""
    assert sf.speaker_identity("12in", "full") == sf.speaker_identity(
        "12in", "full", pose_offset_mm=(0.0, 0.0, 0.0))
    assert sf.speaker_identity("12in", "half") == sf.speaker_identity(
        "12in", "half", pose_offset_mm=None)


def test_two_poses_never_share_a_case_directory():
    a = sf.speaker_identity("12in", "full", pose_offset_mm=(0.0, 0.0, 0.0))
    b = sf.speaker_identity("12in", "full", pose_offset_mm=(0.0, -17.0, 271.127))
    assert a != b
    assert sf.speaker_case_dir("cache", "abcdefabcdef", box="12in", model="full") != \
        sf.speaker_case_dir("cache", "abcdefabcdef", box="12in", model="full",
                            pose_offset_mm=(0.0, -17.0, 271.127))


def test_the_verified_request_names_the_pose_only_when_it_is_not_nominal():
    nominal = sf.verified_cache_request("abcdefabcdef", "12in", "full")
    assert "pose_offset_mm" not in nominal
    posed = sf.verified_cache_request("abcdefabcdef", "12in", "full",
                                      pose_offset_mm=(0.0, -17.0, 271.127))
    assert posed["pose_offset_mm"] == [0.0, -17.0, 271.127]
    assert posed != nominal


def test_a_stored_posed_case_never_satisfies_a_nominal_request(tmp_path):
    """The stored mesh sha cannot prove the placement, so the offset is compared directly."""
    case = tmp_path / "case"
    case.mkdir()
    freqs = ss.installed_frequencies()
    angles = np.linspace(-90.0, 90.0, 73)
    np.savez_compressed(
        case / "fields.npz", freqs_hz=freqs, angles_deg=angles,
        channel_tags=np.array([2, 3, 4]),
        pressure=np.zeros((freqs.size, 3, 2, angles.size), dtype=np.complex64),
        balloon_dirs=np.tile(np.array([0.0, 0.0, 1.0]), (8, 1)),
        balloon_pressure=np.zeros((freqs.size, 3, 8), dtype=np.complex64))
    (case / "mesh.msh").write_bytes(b"m")
    (case / "case.json").write_text(json.dumps({"solver_meta": {
        "angle_convention": "horizontal x, vertical y"}}), encoding="utf-8")
    import hashlib
    record = {"cache_schema": sf.LEGACY_CACHE_SCHEMA, "score_id": sf.SCORE_ID,
              "design_hash": "abcdefabcdef", "box": "12in", "model": "full",
              "n_frequencies": int(ss.installed_frequencies().size),
              "grid_id": ss.installed_grid_id(),
              "mesh_sha256": hashlib.sha256(b"m").hexdigest(),
              "pose_offset_mm": [0.0, -17.0, 271.127]}
    (case / "score.json").write_text(json.dumps(record), encoding="utf-8")
    assert sf._cache_is_current(case, "abcdefabcdef", "12in", "full",
                                pose_offset_mm=(0.0, -17.0, 271.127), legacy=True) is not None
    assert sf._cache_is_current(case, "abcdefabcdef", "12in", "full", legacy=True) is None


# --------------------------------------------------------------------------- persistence


def test_a_session_round_trips_and_refuses_an_unknown_schema(tmp_path):
    doc = {"kind": S.SESSION_SCHEMA, "claim": S.CLAIM, "n": 1}
    path = S.save_session(doc, tmp_path / "s.json")
    assert S.open_session(path)["n"] == 1
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"kind": "something-else"}), encoding="utf-8")
    with pytest.raises(S.SessionRefusal) as exc:
        S.open_session(bad)
    assert exc.value.code == S.REFUSED_STALE
    assert exc.value.remedy


def test_every_refusal_code_is_stable_and_documented():
    assert S.SessionRefusal(S.REFUSED_POSE_ILLEGAL, "m", "r").as_dict() == {
        "code": S.REFUSED_POSE_ILLEGAL, "message": "m", "remedy": "r"}
    assert S.STALE_EVIDENCE_CODES == (S.REFUSED_STALE,)


# --------------------------------------------------------------------------- session run / reuse / compare

REPO = Path(__file__).resolve().parents[2]
CONTROL_DIR = (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
               / "7432736f593c__12in")
CONTROL = CONTROL_DIR / "case.json"


def _stored_control_response_and_record():
    from types import SimpleNamespace

    payload = json.loads(CONTROL.read_text(encoding="utf-8"))
    with np.load(CONTROL_DIR / "fields.npz") as z:
        arrays = {k: z[k] for k in z.files}
    response = SimpleNamespace(
        freqs_hz=arrays["freqs_hz"], h_angles_deg=arrays["angles_deg"],
        channel_tags=arrays["channel_tags"], channel_pressure=arrays["pressure"],
        balloon_dirs=arrays["balloon_dirs"],
        channel_sphere_pressure=arrays["balloon_pressure"],
        impedance_matrix=arrays["impedance"], n_dof=12345,
        tag_areas_m2={int(k): float(v) for k, v in payload["tag_areas_m2"].items()},
        meta=dict(payload["solver_meta"]))
    return response, payload


def _mock_control_installation(monkeypatch):
    """CPU-only build/solve doubles that write the stored control's own mesh and field."""
    import shutil
    from types import SimpleNamespace

    response, payload = _stored_control_response_and_record()
    counts = {"build": 0, "solve": 0, "build_kwargs": []}

    def build(design, cfg, box, case_dir, *, half=True, label=None, **kw):
        counts["build"] += 1
        counts["build_kwargs"].append(dict(kw))
        case_dir = Path(case_dir)
        case_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CONTROL_DIR / "mesh.msh", case_dir / "mesh.msh")
        record = dict(payload)
        record.update({
            "design_hash": design.hash() if hasattr(design, "hash") else payload["design_hash"],
            "box": str(box), "half": bool(half), "status": "built",
            "pose_offset_mm": [float(v) for v in (kw.get("pose_offset_mm") or (0.0, 0.0, 0.0))]})
        (case_dir / "case.json").write_text(json.dumps(record, default=str), encoding="utf-8")
        return SimpleNamespace(record=record, mesh_path=case_dir / "mesh.msh",
                               info={"points": 10},
                               frame_origin_m=tuple(record["frame_origin_m"]))

    def solve(mesh_path, info, freqs, frame_origin, distance, **kw):
        counts["solve"] += 1
        want = np.asarray(freqs, dtype=float)
        assert response.freqs_hz.shape == want.shape
        assert np.allclose(response.freqs_hz, want, rtol=0.0, atol=1e-6)
        return response, 17.25

    monkeypatch.setattr(ss, "build_installed", build)
    monkeypatch.setattr(ss, "solve_installed", solve)
    return counts


def test_full_grid_session_solves_once_reuses_and_recombines_with_compare(tmp_path, monkeypatch):
    counts = _mock_control_installation(monkeypatch)
    selection = S.select_assembly(CONTROL, box="12in", model="full")
    out = tmp_path / "session"
    first = S.run_installed_session(
        selection, out_dir=out, source=CONTROL, mode="auto", grid="full",
        horn_epw=8.0, authorized_by="test:phase2-session", backend=None)
    assert first["status"] == "solved" and first["reused"] is False
    assert first["grid"] == "full" and first["grid_id"] == "g51_a7aba877"
    assert first["n_frequencies"] == 51
    assert first["pose_offset_mm"] == [0.0, 0.0, 0.0]
    assert first["leader_run"]
    assert counts["build"] == 1 and counts["solve"] == 1

    resolved = ss.resolve_case(CONTROL, "12in", allow_nested=True)
    manifest = sf.resolved_physical_inputs(
        resolved.design, resolved.cfg, box="12in", model="full",
        design_hash=resolved.design_hash, grid="full", horn_epw=8.0, f_max_hz=4000.0)
    assert manifest["numerical"]["grid_id"] == "g51_a7aba877"
    assert first["physical_identity"] == sf.physical_identity_digest(manifest)

    case_dir = Path(first["case_dir"])
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    assert case["producer_manifest"]["schema"] == sf.PRODUCER_MANIFEST_SCHEMA
    assert case["physical_identity"] == first["physical_identity"]
    assert case["grid_id"] == "g51_a7aba877" and case["n_frequencies"] == 51
    with np.load(case_dir / "fields.npz") as z:
        assert np.allclose(z["freqs_hz"], ss.installed_grid_frequencies("full"),
                           rtol=0.0, atol=1e-6)
    fields_before = (case_dir / "fields.npz").read_bytes()

    session_doc = {"kind": S.SESSION_SCHEMA, "claim": S.CLAIM,
                   "selection": selection.to_dict(), "result": first}
    saved = S.save_session(session_doc, tmp_path / "session.json")
    reopened = S.open_session(saved)
    assert reopened["result"]["grid_id"] == "g51_a7aba877"
    assert reopened["selection"]["pose_offset_mm"] == [0.0, 0.0, 0.0]

    second = S.run_installed_session(
        selection, out_dir=out, source=CONTROL, mode="reuse", grid="full",
        horn_epw=8.0, backend=None)
    assert second["status"] == "reused" and second["reused"] is True
    assert second["grid_id"] == "g51_a7aba877" and second["n_frequencies"] == 51
    assert second["score_present"] is False
    assert counts["build"] == 1 and counts["solve"] == 1
    assert (case_dir / "fields.npz").read_bytes() == fields_before

    compared = S.compare_alignment(case_dir, case_dir, fcs=[900.0])
    assert counts["build"] == 1 and counts["solve"] == 1
    assert compared["compatibility"]["compatible"] is True
    assert compared["compatibility"]["grid_id"] == "g51_a7aba877"
    row = compared["control"]["fixed_at_900"]
    assert row["support_gate"]["gate_id"] == "installed_support_gate_v2"
    assert row["sys18_20"]["status"].startswith("FAIL")
    assert row["support_gate"]["sys18_20"]["verdict"]["verdict"] == "FAIL"
    assert row["support_gate"]["sys18_20"]["support"]["overall"] == "SUPPORTED"
    assert compared["delta"]["fixed"]["l_spk"] == 0.0


def test_unknown_grid_unauthorized_miss_and_empty_reuse_are_refused(tmp_path, monkeypatch):
    counts = _mock_control_installation(monkeypatch)
    selection = S.select_assembly(CONTROL, box="12in", model="full")
    out = tmp_path / "session"
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="auto",
                                grid="bogus", horn_epw=8.0, authorized_by="test:x")
    assert exc.value.code == S.REFUSED_GRID
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="auto",
                                grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_UNAUTHORIZED
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="auto",
                                grid="full", horn_epw=8.0, authorized_by="   ")
    assert exc.value.code == S.REFUSED_UNAUTHORIZED
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="reuse",
                                grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_STALE
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=None, mode="auto",
                                grid="full", horn_epw=8.0, authorized_by="test:x")
    assert exc.value.code == S.REFUSED_DESIGN
    assert counts["build"] == 0 and counts["solve"] == 0
    assert not (out / "case").exists()


def test_existing_artifacts_are_refused_on_grid_mismatch_and_tamper(tmp_path, monkeypatch):
    counts = _mock_control_installation(monkeypatch)
    selection = S.select_assembly(CONTROL, box="12in", model="full")
    out = tmp_path / "session"
    first = S.run_installed_session(
        selection, out_dir=out, source=CONTROL, mode="auto", grid="full",
        horn_epw=8.0, authorized_by="test:phase2-session")
    case_dir = Path(first["case_dir"])
    case_bytes = (case_dir / "case.json").read_bytes()
    fields_bytes = (case_dir / "fields.npz").read_bytes()
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(
            selection, out_dir=out, source=CONTROL, mode="auto", grid="search",
            horn_epw=8.0, authorized_by="test:phase2-session")
    assert exc.value.code == S.REFUSED_STORAGE
    assert (case_dir / "case.json").read_bytes() == case_bytes
    assert (case_dir / "fields.npz").read_bytes() == fields_bytes
    assert counts["build"] == 1 and counts["solve"] == 1

    tampered = bytearray(fields_bytes)
    tampered[0] ^= 0x01
    (case_dir / "fields.npz").write_bytes(bytes(tampered))
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="reuse",
                                grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_STORAGE
    assert (case_dir / "fields.npz").read_bytes() == bytes(tampered)
    assert (case_dir / "case.json").read_bytes() == case_bytes
    assert counts["build"] == 1 and counts["solve"] == 1

    (case_dir / "fields.npz").write_bytes(fields_bytes)
    case = json.loads(case_bytes)
    case["physical_identity"] = "0" * 64
    tampered_case = json.dumps(case).encode()
    (case_dir / "case.json").write_bytes(tampered_case)
    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="reuse",
                                grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_STORAGE
    assert (case_dir / "case.json").read_bytes() == tampered_case
    assert counts["build"] == 1 and counts["solve"] == 1


def test_mode_build_records_the_verified_solver_input_and_never_solves(tmp_path, monkeypatch):
    counts = _mock_control_installation(monkeypatch)
    selection = S.select_assembly(CONTROL, box="12in", model="full")
    out = tmp_path / "session"
    built = S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="build",
                                    grid="full", horn_epw=8.0)
    assert built["status"] == "verified_solver_input"
    assert built["grid_id"] == "g51_a7aba877" and built["n_frequencies"] == 51
    assert built["next"]
    assert counts["build"] == 1 and counts["solve"] == 0
    case_dir = Path(built["case_dir"])
    assert not (case_dir / "fields.npz").exists()
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    assert case["physical_identity"] == built["physical_identity"]
    assert case["grid_id"] == "g51_a7aba877" and case["n_frequencies"] == 51

    with pytest.raises(S.SessionRefusal) as exc:
        S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="reuse",
                                grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_STALE
    rebuilt = S.run_installed_session(selection, out_dir=out, source=CONTROL, mode="build",
                                      grid="full", horn_epw=8.0)
    assert rebuilt["status"] == "verified_solver_input"
    assert counts["build"] == 2 and counts["solve"] == 0


def test_historical_control_import_is_read_only_and_requires_the_matching_grid(tmp_path):
    import hashlib
    import shutil

    before = {name: hashlib.sha256((CONTROL_DIR / name).read_bytes()).hexdigest()
              for name in ("case.json", "fields.npz", "mesh.msh")}
    record = S.historical_field_record(CONTROL_DIR, source=CONTROL, box="12in",
                                       model="full", grid="full", horn_epw=8.0)
    assert record["historical"] is True
    assert record["grid_id"] == "g51_a7aba877" and record["n_frequencies"] == 51
    assert record["n_angles"] == 73
    assert record["mesh_sha256"].startswith("b00ad0d549ba538c")
    assert record["mesh_rebuild_verified"] is False and record["rebuilt_mesh_sha256"] is None
    verified = S.historical_field_record(CONTROL_DIR, source=CONTROL, box="12in",
                                         model="full", grid="full", horn_epw=8.0,
                                         rebuilt_mesh_sha256=record["mesh_sha256"])
    assert verified["mesh_rebuild_verified"] is True
    for name, digest in before.items():
        assert hashlib.sha256((CONTROL_DIR / name).read_bytes()).hexdigest() == digest

    with pytest.raises(S.SessionRefusal) as exc:
        S.historical_field_record(CONTROL_DIR, source=CONTROL, box="12in", model="full",
                                  grid="full", horn_epw=8.0,
                                  rebuilt_mesh_sha256="0" * 64)
    assert exc.value.code == S.REFUSED_SOURCE_DATA
    for kwargs in ({"grid": "search", "horn_epw": 8.0}, {"grid": "full", "horn_epw": 6.0}):
        with pytest.raises(S.SessionRefusal) as exc:
            S.historical_field_record(CONTROL_DIR, source=CONTROL, box="12in",
                                      model="full", **kwargs)
        assert exc.value.code == S.REFUSED_SOURCE_DATA
    with pytest.raises(S.SessionRefusal) as exc:
        S.historical_field_record(CONTROL_DIR, source=CONTROL, box="12in", model="full",
                                  grid="not-a-grid", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_GRID

    copy_dir = tmp_path / "historical_copy"
    shutil.copytree(CONTROL_DIR, copy_dir)
    mesh = bytearray((copy_dir / "mesh.msh").read_bytes())
    mesh[0] ^= 0xFF
    (copy_dir / "mesh.msh").write_bytes(bytes(mesh))
    with pytest.raises(S.SessionRefusal) as exc:
        S.historical_field_record(copy_dir, source=CONTROL, box="12in", model="full",
                                  grid="full", horn_epw=8.0)
    assert exc.value.code == S.REFUSED_SOURCE_DATA


def test_the_stored_control_is_a_historical_import_not_a_verified_cache_hit():
    resolved = ss.resolve_case(CONTROL, "12in", allow_nested=True)
    manifest = sf.resolved_physical_inputs(
        resolved.design, resolved.cfg, box="12in", model="full",
        design_hash=resolved.design_hash, grid="full", horn_epw=8.0, f_max_hz=4000.0)
    ident = sf.physical_identity_digest(manifest)
    assert sf.fields_case_record(CONTROL_DIR, resolved.design_hash, "12in", "full",
                                 pose_offset_mm=(0.0, 0.0, 0.0),
                                 expected_physical=manifest,
                                 expected_physical_identity=ident) is None


def test_compare_alignment_refuses_incompatible_fields_before_any_delta(tmp_path):
    import shutil

    variant = tmp_path / "variant"
    variant.mkdir()
    shutil.copyfile(CONTROL_DIR / "fields.npz", variant / "fields.npz")
    case = json.loads(CONTROL.read_text(encoding="utf-8"))
    case["frame_origin_m"] = [0.0, 0.6, 0.0]
    (variant / "case.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(S.SessionRefusal) as exc:
        S.compare_alignment(CONTROL_DIR, variant)
    assert exc.value.code == S.REFUSED_INCOMPARABLE
    assert "observation frame differs" in exc.value.message

    with np.load(CONTROL_DIR / "fields.npz") as z:
        data = {k: z[k] for k in z.files}
    data["freqs_hz"] = data["freqs_hz"] * (1.0 + 1e-4)
    np.savez_compressed(variant / "fields.npz", **data)
    (variant / "case.json").write_text(CONTROL.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(S.SessionRefusal) as exc:
        S.compare_alignment(CONTROL_DIR, variant)
    assert exc.value.code == S.REFUSED_INCOMPARABLE
    assert "frequency" in exc.value.message
