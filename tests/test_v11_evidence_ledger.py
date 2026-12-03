"""P0 V11 evidence ledger helpers (tools/analysis/v11_evidence_ledger.py): offline, synthetic inputs only.

Pins the handoff corrections: per-brief corridors (not fixed 50-70), declared symmetry before the bbox heuristic,
missing dims never become zero, physical (not design-hash) dedup, label parity catching the 2026-11-30 inline-brief
bug, and grades that never promote incompatible or incomplete rows.
"""
from pathlib import Path

import json

import numpy as np
import pytest

from tools.analysis import v11_evidence_ledger as L

ROOT = Path(__file__).resolve().parents[1]
QUARTER_BB = [0.0, 0.0, -0.003, 0.2, 0.15, 0.247]  # quarter model: x, y start on the mirror planes


def test_declared_symmetry_wins_over_bbox_heuristic():
    # Declared: only the yz plane mirrors (half model), although y also starts at 0.
    dims, src = L.dims_from_meta({"result": {"bbox_m": QUARTER_BB, "symmetry_plane": "yz"}}, None)
    assert src == "declared_symmetry"
    assert dims == pytest.approx((400.0, 150.0, 250.0))
    dims_h, src_h = L.dims_from_meta({"summary": {"bbox_m": QUARTER_BB}}, None)
    assert src_h == "bbox_sign_heuristic" and dims_h == pytest.approx((400.0, 300.0, 250.0))


def test_declared_no_symmetry_is_full_model():
    dims, src = L.dims_from_meta({"result": {"bbox_m": [-0.2, -0.15, 0.0, 0.2, 0.15, 0.25], "symmetry_plane": None}},
                                 None)
    assert src == "declared_symmetry" and dims == pytest.approx((400.0, 300.0, 250.0))


def test_stored_size_record_used_when_no_mesh_meta():
    rec = {"status": "mesh_measured", "width_mm": 371.0, "height_mm": 330.0, "depth_mm": 250.0}
    dims, src = L.dims_from_meta(None, rec)
    assert src == "stored_size_record" and dims == (371.0, 330.0, 250.0)


@pytest.mark.parametrize("meta,rec", [(None, None), ({}, {"status": "geometry_unmeasured"}),
                                      (None, {"status": "mesh_measured", "width_mm": None, "height_mm": 1,
                                              "depth_mm": 1})])
def test_missing_dims_are_none_never_zero(meta, rec):
    dims, src = L.dims_from_meta(meta, rec)
    assert dims is None and src == "missing"
    assert L.size_cost(dims, (400.0, 340.0, 250.0), {"weight": 1.0, "tolerance": 0.05}) == (None, None)


def test_size_cost_formula():
    u, c = L.size_cost((420.0, 300.0, 200.0), (400.0, 340.0, 250.0), {"weight": 1.0, "tolerance": 0.05})
    assert u == pytest.approx(1.05) and c == pytest.approx(1.0)
    u, c = L.size_cost((380.0, 300.0, 200.0), (400.0, 340.0, 250.0), {"weight": 1.0, "tolerance": 0.05})
    assert c == 0.0


def _cov(vlo, vhi, vhz):
    return {"h": [{"hz": 700, "min_deg": 60, "max_deg": 90, "preferred_deg": 80},
                  {"hz": 8000, "min_deg": 60, "max_deg": 90, "preferred_deg": 80}],
            "v": [{"hz": 8000, "min_deg": vlo, "max_deg": vhi}, {"hz": vhz, "min_deg": vlo, "max_deg": vhi}]}


def test_corridor_features_follow_the_brief():
    f = [700.0, 1000.0, 1250.0, 1500.0, 2000.0, 4000.0, 8000.0]
    m = {"freqs_hz": f, "bw_h_deg": [85, 80, 75, 72, 70, 70, 70], "bw_v_deg": [90, 75, 65, 55, 52, 48, 45]}
    canon = L.corridor_features(m, _cov(40, 60, 1000))
    b = L.corridor_features(m, _cov(50, 70, 1250))
    assert canon["v_corridor"] == [40.0, 60.0, 1000.0] and b["v_corridor"] == [50.0, 70.0, 1250.0]
    assert canon["v_onset_hz"] == 1500.0          # 55, 52, 48, 45 all inside 40-60
    assert b["v_onset_hz"] is None                # 48 and 45 fall below 50: never settles in B's corridor
    assert canon["h_onset_hz"] == 700.0
    assert b["v_in_corridor_frac_from_anchor"] == pytest.approx(3 / 5)


def test_label_parity_flags_inline_brief_target_bug():
    t80x50 = {"coverage_v_deg": 50.0}
    t80x60 = {"coverage_v_deg": 60.0}
    declared = {"target": t80x60, "weights": {"load": 1.0}, "objective": None, "grid": None, "driver": None}
    resolved = dict(declared, target=t80x50)
    assert L.label_parity(resolved, declared) == {"status": "mismatch", "keys": ["target"]}
    assert L.label_parity(dict(declared), declared)["status"] == "match"
    assert L.label_parity(resolved, None)["status"] == "brief_file_unresolved"
    # int vs float spelling is not a mismatch
    assert L.label_parity(dict(declared, weights={"load": 1}), declared)["status"] == "match"


def test_objective_shorthand_normalises():
    blk = {"version": 11}
    assert L._obj_norm(None) is None and L._obj_norm(blk) is not None


def test_dedupe_is_by_physical_solve_not_hash():
    rows = [{"run": "runs/a", "design_hash": "h1", "physical_id": "P", "native": {"brief": "x"}},
            {"run": "runs/b", "design_hash": "h1", "physical_id": "Q", "native": {"brief": "x"}},  # same hash, new solve
            {"run": "runs/c", "design_hash": "h2", "physical_id": "P", "native": {"brief": "y"}},  # cache re-use
            {"run": "runs/d", "design_hash": "h3", "native": {"brief": "y"}}]                     # not replayed
    out = L.dedupe(rows)
    assert len(out) == 3
    p = next(r for r in out if r.get("physical_id") == "P")
    assert p["also_in"] == [{"run": "runs/c", "design_hash": "h2", "brief": "y"}]


def _row(**kw):
    base = {"compat_status": "compatible", "canonical": {"status": "exact_complete", "parity": "pass"},
            "native": {"label_parity": {"status": "match"}}, "dims_source": "declared_symmetry",
            "fidelity": {"tier": "screen"}}
    base.update(kw)
    return base


def test_grades():
    assert L.evidence_grade(_row()) == "E2"
    assert L.evidence_grade(_row(fidelity={"tier": "verify"})) == "E1"
    assert L.evidence_grade(_row(native={"label_parity": {"status": "mismatch"}})) == "E3"
    assert L.evidence_grade(_row(dims_source="bbox_sign_heuristic")) == "E3"
    assert L.evidence_grade(_row(canonical={"status": "exact_complete", "parity": "fail"})) == "E3"
    assert L.evidence_grade(_row(compat_status="incompatible")) == "E4"
    assert L.evidence_grade(_row(canonical={"status": "partial"})) == "E4"


def test_phys_diff_names_fields():
    ref = {k: None for k in L.PHYS_FIELDS} | {"driver_exit_radius_mm": 18.0, "balloon": True}
    other = dict(ref, driver_exit_radius_mm=25.4)
    assert L.phys_diff(other, ref) == ["driver_exit_radius_mm"]
    assert L.phys_diff(dict(ref, driver_exit_radius_mm=18), ref) == []


def test_grid_digest_stable():
    assert L.grid_digest([250, 315.0]) == L.grid_digest(np.array([250.0, 315.0]))
    assert L.grid_digest([250, 315]) != L.grid_digest([250, 316])


RX = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30"


def test_launch_check_refuses_known_wrong_target_config_and_passes_fixed_one(capsys):
    # rd2c_B_cma_s97 ran with the parent's 80x50 target under a home400B label (doc 13 sec 10): must be refused.
    assert L.check_config(RX / "home400B/rd2c_B_cma_s97.yaml") == 1
    assert L.check_config(RX / "home400B_xfer_fixed/rd2c_B_y00_control.yaml") == 0
    # a named legacy exception records the reason and does not hide the mismatch
    assert L.check_config(RX / "home400B/rd2c_B_cma_s97.yaml", legacy_exception="doc 13 sec 10") == 0
    assert '"status": "mismatch"' in capsys.readouterr().out


def test_canonical_brief_label_parity_with_itself():
    idx = L.brief_index()
    p = idx.get("room_landscape_80x50_700_hf1440_v11cd")
    assert p is not None
    v = L.declared_view(p)
    assert L.label_parity(v, L.declared_view(p))["status"] == "match"


# ------------------------------------------------------------------ H02: artifact identity

V11_TYPOLOGY = ROOT / "examples/typologies/cd_v11_2026-11-20/cd11__osse_morph.yaml"
CANON_BRIEF = ROOT / L.CANON
TWO_M_CONFIG = ROOT / "examples/osse_baseline.yaml"


def _touch(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_enumerate_artifacts_names_the_three_modes(tmp_path):
    run = tmp_path / "run"
    _touch(run / "designs" / "h_screen" / "status.json", b'{"ok": true, "mode": "screen"}')
    _touch(run / "designs" / "h_verify" / "status.json", b'{"ok": true, "mode": "verify"}')
    _touch(run / "verify" / "designs" / "h_nested" / "status.json", b'{"ok": true, "mode": "verify"}')
    modes = {d.name: m for d, m in L.enumerate_artifacts(run)}
    assert modes == {"h_screen": "screen", "h_verify": "verify", "h_nested": "nested_verify"}


def test_artifact_records_carry_bytes_not_paths(tmp_path):
    run = tmp_path / "run"
    a = run / "designs" / "h1"
    _touch(a / "response.npz", b"bytes-A")
    b = run / "verify" / "designs" / "h1"
    _touch(b / "response.npz", b"bytes-B")
    rec_a = L.artifact_records(run, a, "screen")
    rec_b = L.artifact_records(run, b, "nested_verify")
    assert rec_a["response_sha256"] == L.file_sha256(a / "response.npz")
    assert rec_a["response_sha256"] != rec_b["response_sha256"]
    assert Path(rec_a["artifact"]).name == "h1"
    assert Path(rec_a["artifact"]).parent.name == "designs"
    assert rec_a["artifact_mode"] == "screen"
    assert L.file_sha256(run / "missing.npz") is None


def _write_ledger_artifact(run: Path, sub: str, mode: str, *, tighten: float = 0.0) -> Path:
    """Write one stored design dir (response + metrics + design/status) for the canonical brief."""
    import json as _json

    from conftest import make_fake_response
    from hornlab_search.metrics.compute import compute_metrics
    from hornlab_search.objective.replay import load_brief_context
    from hornlab_search.solve.cache import save_response

    ddir = run / sub / "design-1"
    ddir.mkdir(parents=True)
    resp = make_fake_response()
    if tighten:
        for name, angles in (("spl_h_db", resp.h_angles_deg), ("spl_v_db", resp.v_angles_deg)):
            lift = tighten * (1.0 - np.cos(np.radians(np.abs(np.asarray(angles, float)))))[None, :]
            setattr(resp, name, np.asarray(getattr(resp, name), float) - lift)
    save_response(ddir / "response.npz", resp)
    m = compute_metrics(resp, load_brief_context(CANON_BRIEF).target)
    (ddir / "metrics.json").write_text(_json.dumps({
        "freqs_hz": list(np.asarray(resp.freqs_hz, float)),
        "bw_h_deg": list(m.bw_h_deg), "bw_v_deg": list(m.bw_v_deg), "di_db": list(m.di_db),
        "di_source": "balloon", "ripple_h_db": list(m.ripple_h_db),
        "ripple_v_db": list(m.ripple_v_db), "on_axis_db": list(m.on_axis_db),
        "z_throat_real": list(np.real(np.asarray(resp.z_throat, complex))),
        "scalars": dict(m.scalars)}), encoding="utf-8")
    (ddir / "design.json").write_text(_json.dumps({"design_hash": "design-1", "family": "OSSE"}), encoding="utf-8")
    (ddir / "status.json").write_text(_json.dumps({"ok": True, "mode": mode}), encoding="utf-8")
    return ddir


def _synthetic_run(tmp_path, *, tighten_verify: float = 8.0) -> Path:
    """A run whose config points at the canonical v11 brief, with screen and nested verify bytes."""
    from hornlab_search.config import load_config

    run = tmp_path / "runs" / "synthetic_v11"
    run.mkdir(parents=True)
    (run / "config.yaml").write_text(
        f"extends: {V11_TYPOLOGY.as_posix()}\nbrief_file: {CANON_BRIEF.as_posix()}\n", encoding="utf-8")
    _write_ledger_artifact(run, "designs", "screen")
    _write_ledger_artifact(run, "verify/designs", "verify", tighten=tighten_verify)
    assert load_config(run / "config.yaml").objective_version == 11
    return run


def test_process_run_replays_each_artifact_from_its_own_bytes(tmp_path):
    run = _synthetic_run(tmp_path)
    from hornlab_search.config import load_config
    ref = L.phys_key(L.resolved_view(load_config(run / "config.yaml")))
    rows = L.process_run(str(run / "config.yaml"), ref, {"canonical": L._brief_ctx(L.CANON)},
                         L.brief_index(), L.registry_lookup())
    assert len(rows) == 2
    by_mode = {r["artifact_mode"]: r for r in rows}
    assert set(by_mode) == {"screen", "nested_verify"}
    assert Path(by_mode["screen"]["artifact"]).parts[-2:] == ("designs", "design-1")
    assert Path(by_mode["nested_verify"]["artifact"]).parts[-3:] == ("verify", "designs", "design-1")
    assert by_mode["screen"]["response_sha256"] != by_mode["nested_verify"]["response_sha256"]
    js = {m: r["canonical"]["j_acoustic"] for m, r in by_mode.items()}
    assert js["screen"] is not None and js["nested_verify"] is not None
    assert js["screen"] != pytest.approx(js["nested_verify"])
    # H04: the new canonical column is regenerated explicitly and every row says so.
    assert {r["metric_source"] for r in rows} == {"regenerated"}
    assert {r["canonical"]["metric_source"] for r in rows} == {"regenerated"}
    # H03: the derived comparison identity is separate from the immutable replay score_id.
    assert all(r["comparison_id"].startswith("cmp_") for r in rows)
    assert {r["comparison_id_status"] for r in rows} == {"native_brief"}
    assert by_mode["screen"]["canonical"]["score_id"] != by_mode["nested_verify"]["canonical"]["score_id"]


# ------------------------------------------------------------------ H03: deterministic occurrence accounting

def _occ_row(run, h, *, phys=None, tier="screen", sha=None, brief="b"):
    r = {"run": run, "design_hash": h, "native": {"brief": brief}, "fidelity": {"tier": tier},
         "artifact": f"{run}/{tier}/{h}", "artifact_mode": tier}
    if phys:
        r["physical_id"] = phys
    if sha:
        r["response_sha256"] = sha
    return r


def _bytes(rows):
    return "\n".join(json.dumps(r, sort_keys=True, default=str) for r in rows)


def test_dedupe_is_order_independent_and_repeatable():
    rows = [
        _occ_row("runs/a", "h1", phys="P", sha="s1", brief="x"),
        _occ_row("runs/b", "h2", phys="P", sha="s1", brief="x"),          # cache re-use of the same bytes
        _occ_row("runs/c", "h3", sha="s3"),                                # not replayed
        _occ_row("runs/c", "h3", tier="nested_verify", sha="s3"),          # same hash, other tier
        _occ_row("runs/d", "h4", sha="s4", brief="y"),
    ]
    forward = L.dedupe(rows)
    reverse = L.dedupe(list(reversed(rows)))
    assert _bytes(forward) == _bytes(reverse)          # worker completion order cannot change the ledger
    assert _bytes(L.dedupe(rows)) == _bytes(forward)   # repeated build identical
    p = next(r for r in forward if r.get("physical_id") == "P")
    assert p["run"] == "runs/a" and p["also_in"] == [{"run": "runs/b", "design_hash": "h2", "brief": "x"}]
    assert p["identity_status"] == "verified"
    assert sorted(p["occurrences"][i]["run"] for i in range(2)) == ["runs/a", "runs/b"]


def test_dedupe_keeps_same_run_and_hash_in_two_tiers():
    rows = [_occ_row("runs/a", "h1", tier="screen", sha="s1"),
            _occ_row("runs/a", "h1", tier="nested_verify", sha="s2")]
    out = L.dedupe(rows)
    assert len(out) == 2
    assert {r["artifact_mode"] for r in out} == {"screen", "nested_verify"}
    assert all(r["occurrences"][0]["tier"] == r["artifact_mode"] for r in out)


def test_dedupe_keeps_conflicting_response_variants_of_one_physical_id():
    rows = [_occ_row("runs/a", "h1", phys="P", sha="phase-A", tier="screen"),
            _occ_row("runs/b", "h1", phys="P", sha="phase-B", tier="nested_verify")]
    out = L.dedupe(rows)
    assert len(out) == 2                      # a physical_id collision is not a merge
    assert {r["identity_status"] for r in out} == {"variant_conflict"}
    assert all(sorted(r["identity_variants"]) == ["phase-A", "phase-B"] for r in out)
    assert {r["response_sha256"] for r in out} == {"phase-A", "phase-B"}
    # Same physical id, same bytes, different tier: grouped but every occurrence's tier is retained.
    merged = L.dedupe([_occ_row("runs/a", "h1", phys="P", sha="same", tier="screen"),
                       _occ_row("runs/b", "h2", phys="P", sha="same", tier="nested_verify")])
    assert len(merged) == 1
    assert {o["tier"] for o in merged[0]["occurrences"]} == {"nested_verify", "screen"}
    assert merged[0]["n_occurrences"] == 2
    assert merged[0]["artifact_mode"] == "nested_verify"   # strongest artifact is the representative


def test_dedupe_never_claims_unverified_equality():
    # A physical id with no response digest is the weaker historical identity: grouped, but labelled.
    out = L.dedupe([{"run": "runs/a", "design_hash": "h1", "physical_id": "P", "native": {"brief": "x"}},
                    {"run": "runs/b", "design_hash": "h2", "physical_id": "P", "native": {"brief": "x"}}])
    assert len(out) == 1
    assert out[0]["identity_status"] == "solve_unverified"
    # Distinct runs/hashes without any identity are never fused.
    assert len(L.dedupe([{"run": "runs/a", "design_hash": "h1", "native": {"brief": "x"}},
                         {"run": "runs/b", "design_hash": "h2", "native": {"brief": "x"}}])) == 2


def test_comparison_identity_is_derived_not_guessed():
    import types
    base = dict(target_raw={"coverage_h_deg": 80.0, "coverage_v_deg": 50.0, "band_lo_hz": 350.0,
                            "band_hi_hz": 8000.0, "di_target_db": None, "di_slope_target": 0.0},
                weights={"cov_profile": 1.0}, objective_params={"version": 11, "tolerances": {}},
                objective_version=11, grid=None, mounting=None,
                brief={"target": {}, "envelope": {"max_mouth_w_mm": 600.0, "max_mouth_h_mm": 480.0,
                                                  "max_depth_mm": 480.0}})
    inline = types.SimpleNamespace(**base)
    cid, status, reasons = L.comparison_identity(inline)
    assert cid and cid.startswith("cmp_") and status == "resolved_inline" and reasons == []
    # Weights change -> different comparison contract (not the same identity).
    other = types.SimpleNamespace(**dict(base, weights={"cov_profile": 2.0}))
    assert L.comparison_identity(other)[0] != cid
    # Missing parts are unresolved, never hashed.
    broken = types.SimpleNamespace(**dict(base, weights=None))
    cid2, status2, reasons2 = L.comparison_identity(broken)
    assert cid2 is None and status2 == "unresolved" and "no_weights" in reasons2
    assert L.comparison_identity(types.SimpleNamespace(**dict(base, target_raw=None)))[1] == "unresolved"


# ------------------------------------------------------------------ H01: explicit comparison cohort

def test_cohort_spec_absent_keeps_the_legacy_requirement():
    # Absent --cohort-spec the historical derivation is untouched: no native runs is a hard stop.
    with pytest.raises(SystemExit) as err:
        L.reference_phys(L.CANON, [])
    assert "no native canonical runs found" in str(err.value)
    assert L.reference_phys.__defaults__ == (None,)


def _cohort(**over):
    base = {"name": "two_m", "distance_m": 2.0, "angle_count": 73, "balloon": True,
            "source_motion": "normal", "driver_exit_radius_mm": None, "driver_exit_angle_deg": None,
            "source_cap": None, "mounting": None}
    base.update(over)
    return base


def test_cohort_spec_accepts_a_2m_reference_without_native_runs():
    ref, meta = L.reference_phys(L.CANON, [], cohort_spec=_cohort())
    assert ref["distance_m"] == 2.0
    assert meta["mode"] == "explicit_cohort_spec" and meta["native_brief_required"] is False
    assert meta["observed_count"] == 0 and meta["n_census_setups"] == 0
    # With a census, the cohort must be an OBSERVED setup (examples/osse_baseline.yaml solves at 2 m).
    from hornlab_search.config import load_config
    observed = L.phys_key(L.resolved_view(load_config(TWO_M_CONFIG)))
    ref2, meta2 = L.reference_phys(L.CANON, [TWO_M_CONFIG], cohort_spec=_cohort(**{k: observed[k] for k in L.PHYS_FIELDS}))
    assert ref2 == observed and meta2["observed_count"] == 1
    # An unobserved cohort is refused instead of trusted.
    spec = {**observed, "distance_m": 3.0}
    with pytest.raises(SystemExit) as err:
        L.reference_phys(L.CANON, [TWO_M_CONFIG], cohort_spec=_cohort(**spec))
    assert "not observed in the census" in str(err.value)


def test_cohort_spec_mismatched_row_has_an_explicit_reason():
    ref, _meta = L.reference_phys(L.CANON, [], cohort_spec=_cohort())
    status, reason = L.phys_compat(dict(ref, distance_m=10.0), ref, "cohort two_m")
    assert status == "incompatible"
    assert reason == "physical setup differs from cohort two_m: distance_m=10.0 (ref 2.0)"
    assert L.phys_compat(dict(ref), ref, "cohort two_m") == ("compatible", None)


def test_cohort_spec_validation_refuses_guesses_and_driver_changes(tmp_path):
    with pytest.raises(ValueError) as err:
        L.validate_cohort_spec({k: v for k, v in _cohort().items() if k != "distance_m"})
    assert "missing field(s)" in str(err.value) and "distance_m" in str(err.value)
    with pytest.raises(ValueError) as err2:
        L.validate_cohort_spec(_cohort(distance_m=-1.0))
    assert "invalid cohort spec value" in str(err2.value)
    with pytest.raises(ValueError) as err3:
        L.validate_cohort_spec(_cohort(tolerance=0.1))
    assert "unknown field" in str(err3.value)
    # A changed driver pin is a different physical experiment: the cohort may not override it.
    with pytest.raises(SystemExit) as err4:
        L.reference_phys(L.CANON, [], cohort_spec=_cohort(driver_exit_radius_mm=25.4))
    assert "conflicts with the requested brief's driver pin" in str(err4.value)
    # The CLI loader is typed and never invents a reference from a broken file.
    spec = _write_spec(tmp_path, _cohort())
    assert L.load_cohort_spec(spec)["distance_m"] == 2.0
    with pytest.raises(SystemExit):
        L.load_cohort_spec(tmp_path / "absent.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit):
        L.load_cohort_spec(bad)


def _write_spec(tmp_path, payload) -> Path:
    p = tmp_path / "cohort.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


# ------------------------------------------------------------------ CHANGE 1: contract vs stratum

def _brief_variant(tmp_path, name: str, mutate) -> Path:
    """A copy of the canonical brief with one block mutated (same target/weights unless mutated)."""
    import yaml

    raw = yaml.safe_load(CANON_BRIEF.read_text(encoding="utf-8"))
    raw["name"] = name
    mutate(raw)
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return p


def _config_for_brief(tmp_path, tag: str, brief_path: Path) -> Path:
    # bounds.r0_mm is not pinned so either driver radius is a legal design space (bounds never enter
    # a score identity); everything else is the v11 typology.
    cfg = tmp_path / f"cfg_{tag}.yaml"
    cfg.write_text(
        f"extends: {V11_TYPOLOGY.as_posix()}\nbrief_file: {brief_path.as_posix()}\n"
        "bounds:\n  r0_mm: {lo: 12.7, hi: 25.4, search: true}\n", encoding="utf-8")
    return cfg


def test_driver_block_moves_the_stratum_not_the_comparison(tmp_path):
    """The 2026-12-02 finding: a brief driver change leaves j and metric_id alone (score_id moves only
    through the brief hash). comparison_id must follow the SCORE, stratum_id the physical setup."""
    from hornlab_search.config import load_config
    from hornlab_search.objective import replay
    from hornlab_search.objective.replay import load_brief_context

    assert CANON_BRIEF.is_file()

    def twelve_seven(raw):
        raw["driver"]["exit_radius_mm"] = 12.7
        raw["driver"]["exit_angle_deg"] = 5.0

    def twentyfive_four(raw):
        raw["driver"]["exit_radius_mm"] = 25.4
        raw["driver"]["exit_angle_deg"] = 1.2

    brief_a = _brief_variant(tmp_path, "cohort_driver_a", twelve_seven)
    brief_b = _brief_variant(tmp_path, "cohort_driver_b", twentyfive_four)
    cfg_a = _config_for_brief(tmp_path, "a", brief_a)
    cfg_b = _config_for_brief(tmp_path, "b", brief_b)

    # Scoring contract: identical (driver is not a v11 scoring input).
    assert L.comparison_identity(load_config(cfg_a)) == L.comparison_identity(load_config(cfg_b))
    assert L.comparison_identity(load_config(cfg_a))[0].startswith("cmp_")
    # Stratum: different, because the driver pin IS part of the physical setup.
    st_a = L.stratum_identity(L.resolved_view(load_config(cfg_a)))
    st_b = L.stratum_identity(L.resolved_view(load_config(cfg_b)))
    assert st_a[1] == st_b[1] == "resolved"
    assert st_a[0] != st_b[0]

    # And the score itself is verified inert, which is why the split is the honest one.
    run = _synthetic_run(tmp_path)
    ddir = run / "designs" / "design-1"
    res_a = replay.replay_run_dir(run, "design-1", brief=load_brief_context(brief_a), artifact_dir=ddir)
    res_b = replay.replay_run_dir(run, "design-1", brief=load_brief_context(brief_b), artifact_dir=ddir)
    assert res_a.j == pytest.approx(res_b.j)
    assert res_a.metric_id == res_b.metric_id
    assert res_a.score_id != res_b.score_id          # the score_id trap comparison_id must not repeat


def test_stratum_identity_marks_an_unverifiable_setup_unresolved():
    assert L.stratum_identity(None)[1] == "unresolved"
    cid, status, reasons = L.stratum_identity({k: None for k in L.PHYS_FIELDS})
    assert cid is None and status == "unresolved"
    assert "missing:distance_m" in reasons and "missing:angle_count" in reasons


def test_comparison_identity_separates_weights(tmp_path):
    from hornlab_search.config import load_config

    base = _brief_variant(tmp_path, "cohort_w0", lambda raw: None)
    heavier = _brief_variant(tmp_path, "cohort_w1", lambda raw: raw["weights"].update(rip=0.9))
    a = L.comparison_identity(load_config(_config_for_brief(tmp_path, "w0", base)))
    b = L.comparison_identity(load_config(_config_for_brief(tmp_path, "w1", heavier)))
    assert a[0] is not None and b[0] is not None
    assert a[0] != b[0]


def test_comparison_identity_keeps_the_driver_for_the_versions_that_score_it():
    """v7/v8 objectives read the driver-exit radius (driver-exit cross-mode). For those contracts the
    radius stays in comparison_id; for v9+ it is inert and lives only in stratum_id."""
    import types
    target = {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0, "band_lo_hz": 350.0,
              "band_hi_hz": 8000.0, "di_target_db": None, "di_slope_target": 0.0,
              "driver_exit_radius_mm": 18.0}
    common = dict(target_raw=target, weights={"cov": 1.0}, objective_params={"version": 7, "tolerances": {}},
                  grid=None, mounting=None, brief={"target": {}, "envelope": {}})
    v7 = types.SimpleNamespace(**dict(common, objective_version=7))
    wide = types.SimpleNamespace(**dict(common, objective_version=7,
                                        target_raw={**target, "driver_exit_radius_mm": 25.4}))
    assert L.comparison_identity(v7)[0] != L.comparison_identity(wide)[0]
    v11 = types.SimpleNamespace(**dict(common, objective_version=11))
    v11_wide = types.SimpleNamespace(**dict(common, objective_version=11,
                                            target_raw={**target, "driver_exit_radius_mm": 25.4}))
    assert L.comparison_identity(v11)[0] == L.comparison_identity(v11_wide)[0]


# ------------------------------------------------------------------ CHANGE 2: other-native coverage

def _gate_row(run, h, *, ov=11, status="replayed", compat="compatible", cid="cmp_x",
              cid_status="native_brief"):
    return {"run": run, "design_hash": h, "row_status": status, "compat_status": compat,
            "native": {"objective_version": ov}, "comparison_id": cid,
            "comparison_id_status": cid_status, "score_id": "s" * 64}


def test_default_gate_is_the_historical_filter():
    rows = [_gate_row("runs/a", "h1"), _gate_row("runs/b", "h2", ov=3), _gate_row("runs/c", "h3", ov=1)]
    rows.append({"run": "runs/d", "design_hash": "h4", "row_status": "config_unloadable"})
    kept = L.keep_rows(rows)
    assert [r["run"] for r in kept] == ["runs/a", "runs/d"]
    # byte-identical to the literal historical expression
    legacy = [r for r in rows if r.get("native", {}).get("objective_version", 11) >= 11
              or r.get("row_status") == "config_unloadable"]
    assert json.dumps(kept, sort_keys=True) == json.dumps(legacy, sort_keys=True)
    # and the returned rows are untouched (no flag => no marking)
    assert "native_status" not in kept[0]


def test_include_other_native_keeps_marks_and_never_claims_native():
    rows = [_gate_row("runs/a", "h1"), _gate_row("runs/b", "h2", ov=3),
            _gate_row("runs/c", "h3", ov=8)]                   # v8 is not in the supported registry
    kept = L.keep_rows(rows, include_other_native=True)
    assert [r["run"] for r in kept] == ["runs/a", "runs/b"]
    native_row, other = kept
    assert native_row["native_status"] == "native" and native_row["score_scope"] == "native"
    assert native_row["compat_status"] == "compatible"
    assert other["native_status"] == "replayed_other_native"
    assert other["score_scope"] == "comparison_only"
    assert other["compat_status"] == "replayed_other_native" and other["phys_compat"] == "compatible"
    assert other["native"]["objective_version"] == 3               # provenance kept


def test_include_other_native_retains_an_unresolved_contract():
    # A pre-v11 run with no derivable native contract (the 272 no-brief tiers): dropped by default,
    # retained + explicitly unresolved when the flag asks for the wider coverage.
    rows = [_gate_row("runs/x", "hx", ov=3, cid=None, cid_status="unresolved")]
    rows[0]["comparison_id_reasons"] = ["no_weights"]
    assert L.keep_rows(rows) == []                       # dropped by the historical gate
    kept = L.keep_rows(rows, include_other_native=True)
    assert len(kept) == 1
    assert kept[0]["native_status"] == "replayed_other_native"
    assert kept[0]["score_scope"] == "comparison_only"
    assert kept[0]["comparison_id"] is None
    assert kept[0]["comparison_id_status"] == "unresolved"


def test_include_other_native_widens_discovery(tmp_path, monkeypatch):
    """A v1/v3-native config never mentions v11, so the default text pre-filter cannot see it at all:
    the flag must widen discovery, not only the row gate."""
    for name, body in (("old", "objective:\n  version: 3\n"), ("new", "objective:\n  version: 11\n")):
        d = tmp_path / "runs" / name
        d.mkdir(parents=True)
        (d / "config.yaml").write_text(body, encoding="utf-8")
    monkeypatch.setattr(L, "ROOT", tmp_path)
    assert [p.parent.name for p in L.discover()] == ["new"]
    assert [p.parent.name for p in L.discover(include_other_native=True)] == ["new", "old"]


def test_include_other_native_replays_a_v1_run_under_the_comparison_brief(tmp_path):
    """R-OSSE/ICW-style coverage: a v1-native run is replayed, marked and kept only when asked."""
    from hornlab_search.config import load_config

    run = tmp_path / "runs" / "synthetic_v1"
    run.mkdir(parents=True)
    (run / "config.yaml").write_text(f"extends: {TWO_M_CONFIG.as_posix()}\n", encoding="utf-8")
    _write_ledger_artifact(run, "designs", "screen")
    cfg = load_config(run / "config.yaml")
    assert cfg.objective_version == 1 and not cfg.brief
    ref = L.phys_key(L.resolved_view(cfg))
    rows = L.process_run(str(run / "config.yaml"), ref, {"canonical": L._brief_ctx(L.CANON)},
                         L.brief_index(), L.registry_lookup())
    assert len(rows) == 1 and rows[0]["row_status"] == "replayed"
    assert rows[0]["comparison_id_status"] == "resolved_inline"     # derived, not a guessed brief name
    assert rows[0]["comparison_id"].startswith("cmp_")
    assert rows[0]["stratum_id"].startswith("str_")
    assert rows[0]["canonical"]["j_acoustic"] is not None

    assert L.keep_rows(rows) == []                                   # historical gate drops it
    kept = L.keep_rows(rows, include_other_native=True)
    assert len(kept) == 1
    r = kept[0]
    assert r["native"]["objective_version"] == 1                     # provenance
    assert r["native_status"] == "replayed_other_native"
    assert r["score_scope"] == "comparison_only"
    assert r["compat_status"] == "replayed_other_native"
    assert r["phys_compat"] == "compatible"
    # The replayed contract is the comparison brief's, and it is flagged, never presented as native.
    assert r["canonical"]["metric_source"] == "regenerated"
    assert L.evidence_grade(r) == "E3"                               # never E1/E2 for a cross-version replay
