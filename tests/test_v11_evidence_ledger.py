"""P0 V11 evidence ledger helpers (tools/analysis/v11_evidence_ledger.py): offline, synthetic inputs only.

Pins the handoff corrections: per-brief corridors (not fixed 50-70), declared symmetry before the bbox heuristic,
missing dims never become zero, physical (not design-hash) dedup, label parity catching the 2026-11-30 inline-brief
bug, and grades that never promote incompatible or incomplete rows.
"""
from pathlib import Path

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
