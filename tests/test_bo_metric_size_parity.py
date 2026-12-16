"""C1 measured size-aware composite parity adapter (synthetic, CPU only)."""
from __future__ import annotations

import math

import pytest

from hornlab_search.bo.metric_contracts import (
    NAN_TERM_FILL,
    V11_COMPONENT_NAMES,
    V11_SCHEMA_HASH,
    component_names,
)
from hornlab_search.bo.metric_size_parity import (
    POLICY_LABEL,
    REASON_ACOUSTIC_PARITY,
    REASON_COMPONENT,
    REASON_OBJECTIVE_VERSION,
    REASON_REPLAY_PARITY,
    REASON_SIZE_AUTHORITY,
    REASON_SIZE_POLICY,
    REASON_SIZE_TERM_MISMATCH,
    REASON_SIZE_UNEXPECTED,
    REASON_SIZE_UTILIZATION_MISMATCH,
    REASON_TOTAL_PARITY,
    REASON_UNSUPPORTED_SCORE,
    build_size_parity_row,
    count_new_training_rows,
    recompute_size_cost,
)
from hornlab_search.bo.metric_training import extract_v11_contributions
from hornlab_search.config import EnvelopePolicy
from hornlab_search.design.size import (
    full_bbox_extents_mm,
    mesh_dimensions_mm,
    size_feasibility_record,
)
from hornlab_search.objective.scalar_v11 import CD_STATUS_BALLOON, V11Params, resolve_v11_weights

ONES = {k: 1.0 for k in ("cov_profile", "rip", "flat", "load", "dislope", "di_roughness",
                         "flat_cv")}
WEIGHTS = {"cov_profile": 1.0, "rip": 0.5, "flat": 0.5, "load": 1.0, "dislope": 0.5,
           "di_roughness": 0.5, "flat_cv": 0.5}
SOFT = {"weight": 1.0, "tolerance": 0.05}


def _cd_block(**over):
    block = {
        "band_hz": [700.0, 8000.0],
        "window_h_deg": 30.0,
        "window_v_deg": 10.0,
        "lw": {"weight": 1.5, "tolerance_db": 1.5},
        "di_std": {"weight": 0.75, "tolerance_db": 1.0},
        "nacc": {"weight": 0.75, "tolerance": 0.02},
        "offaxis": {"weight": 1.0, "tolerance_db": 1.0, "reference": "band_mean",
                    "band_hz": [2500.0, 8000.0],
                    "angles_h_deg": [-40, -30, 30, 40],
                    "angles_v_deg": [-25, -10, 10, 25]},
        "report": {"omega": True, "contour": False},
    }
    block.update(over)
    return block


def _params():
    return V11Params.from_block({"version": 11, "tolerances": dict(ONES),
                                 "ripple_region": "preferred_edge", "cd": _cd_block()})


def _terms():
    params = _params()
    raw = {k: 0.02 for k in params.weighted_keys()}
    raw.update({"load": 0.2, "cov_profile": 0.1, "rip": 0.05})
    raw.update({"cd_lw": 0.3, "cd_di_std": 0.1, "cd_nacc": 0.05, "offaxis_smooth": 0.1,
                "cd_omega_2pi": 0.6, "cd_status_code": CD_STATUS_BALLOON, "penalty": 0.0,
                "n_nan": 0, "di_estimated": 0.0})
    w = resolve_v11_weights(WEIGHTS, params)
    acoustic = (
        w["load"] * (raw["load"] * ONES["load"]) / ONES["load"]
        + math.fsum(w[k] * (raw[k] * ONES[k]) / ONES[k]
                    for k in params.weighted_keys() if k != "load")
        + w["cd_lw"] * raw["cd_lw"] + w["cd_di_std"] * raw["cd_di_std"]
        + w["cd_nacc"] * raw["cd_nacc"] + w["offaxis_smooth"] * raw["offaxis_smooth"]
    )
    raw["total"] = acoustic
    return raw, params, acoustic


def _size_record(u, *, width=500.0, height=400.0, depth=300.0, policy_id="envelope-v1-test",
                 source="solved_mesh_bbox", status="mesh_measured"):
    return {"status": status, "source": source, "accuracy": "mesh_bounds",
            "policy_id": policy_id, "width_mm": width, "height_mm": height, "depth_mm": depth,
            "max_utilization": u}


def _row(u, *, weight=1.0, tolerance=0.05, objective=None, terms_extra=None, **over):
    terms, params, acoustic = _terms()
    block = {"weight": weight, "tolerance": tolerance}
    if u is None:
        size_cost = weight * NAN_TERM_FILL
        size_rec = None
        terms_extra = {
            "size_penalty": size_cost, "size_utilization": -1.0, **(terms_extra or {})}
    else:
        over_ = max(0.0, u - 1.0) / tolerance
        size_cost = weight * over_ * over_
        size_rec = _size_record(u, policy_id=over.pop("policy_id", "envelope-v1-test"))
        terms_extra = {"size_penalty": size_cost, "size_utilization": u, **(terms_extra or {})}
    terms = {**terms, **(terms_extra or {}), "J_acoustic": acoustic, "J_total": None}
    terms.pop("J_total")
    total = acoustic + size_cost if objective is None else objective
    row = {"terms": terms, "objective": total, "objective_version": 11,
           "size_feasibility": size_rec, "design_hash": "d" * 12, "mesh_hash": "m" * 12,
           "solve_hash": "s" * 12, "obs-1": True}
    row.pop("obs-1")
    row.update(over)
    return row, block, params, acoustic, size_cost


@pytest.mark.parametrize("u,expected", [(1.0, 0.0), (1.05, 1.0), (1.10, 4.0), (1.20, 16.0),
                                        (1.30, 36.0)])
def test_measured_row_recomputes_0_1_4_16_36(u, expected):
    row, block, params, acoustic, _ = _row(u)
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params,
                                observation_id="obs-1")
    assert res.ok and res.status == "ok"
    assert res.policy_label == POLICY_LABEL
    assert res.size_cost == pytest.approx(expected, abs=1e-12)
    assert res.size_utilization == pytest.approx(u)
    assert res.j_total_expected == pytest.approx(acoustic + expected, abs=1e-12)
    assert res.j_total_stored == pytest.approx(row["objective"])
    assert res.total_parity_abs == pytest.approx(0.0, abs=1e-12)
    assert res.training_eligible is True
    assert res.size_authority == "solved_mesh_bbox"
    assert res.size_cost_authority == "solved_mesh_bbox_recomputed"


def test_different_weight_and_tolerance():
    block = {"weight": 2.0, "tolerance": 0.10}
    row, _, params, acoustic, size_cost = _row(1.10, weight=2.0, tolerance=0.10)
    assert size_cost == pytest.approx(2.0)
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params,
                                observation_id="obs-1")
    assert res.ok and res.size_cost == pytest.approx(2.0)
    row2, _, params2, acoustic2, cost2 = _row(1.30, weight=2.0, tolerance=0.10)
    assert cost2 == pytest.approx(18.0)
    assert build_size_parity_row(row2, soft_penalty=block, weights=WEIGHTS, params=params2).ok


def test_recompute_cost_formula_and_unknown_sentinel():
    assert recompute_size_cost(None, SOFT) == pytest.approx(NAN_TERM_FILL)
    assert recompute_size_cost(0.9, SOFT) == 0.0
    assert recompute_size_cost(1.0 + 0.05 * 3, SOFT) == pytest.approx(9.0)
    assert recompute_size_cost(1.2, None) == 0.0


def test_components_match_canonical_extraction_unchanged():
    row, block, params, acoustic, _ = _row(1.1)
    base = extract_v11_contributions(_terms()[0], weights=WEIGHTS, params=params)
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.ok
    assert res.component_names == component_names(11) == V11_COMPONENT_NAMES
    assert res.component_schema_hash == V11_SCHEMA_HASH
    assert res.acoustic_components == pytest.approx(tuple(base.components), abs=1e-15)
    assert res.acoustic_j == pytest.approx(acoustic, abs=1e-12)
    assert res.acoustic_parity_abs is not None and res.acoustic_parity_abs <= 1e-12


def test_unknown_size_pays_sentinel_and_is_ineligible():
    row, block, params, acoustic, cost = _row(None)
    assert cost == pytest.approx(NAN_TERM_FILL)
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.ok
    assert res.size_authority == "unknown"
    assert res.size_cost == pytest.approx(NAN_TERM_FILL)
    assert res.size_cost_authority == "unknown_canonical_sentinel"
    assert res.training_eligible is False
    assert "size_unknown" in res.exclusion_reasons
    assert res.j_total_expected == pytest.approx(acoustic + NAN_TERM_FILL)


def test_unknown_size_never_assumed_zero():
    row, block, params, acoustic, _ = _row(None, objective=None)
    # pretending the size was free is refused
    bad = dict(row, objective=acoustic)
    res = build_size_parity_row(bad, soft_penalty=block, weights=WEIGHTS, params=params)
    assert not res.ok and res.reason == REASON_TOTAL_PARITY


def test_size_measurement_from_unmeasured_record_is_unknown():
    row, block, params, acoustic, _ = _row(None)
    row["size_feasibility"] = {"status": "geometry_unmeasured",
                               "policy_id": "envelope-v1-test"}
    row["terms"] = {**row["terms"], "size_penalty": NAN_TERM_FILL,
                    "size_utilization": -1.0}
    row["objective"] = acoustic + NAN_TERM_FILL
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.ok and res.size_authority == "unknown" and not res.training_eligible


def test_invalid_rows_refused_not_repaired():
    row, block, params, acoustic, _ = _row(1.1)
    bad = dict(row, objective=float("nan"))
    res = build_size_parity_row(bad, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.reason == "nonfinite_stored_total"
    missing = {k: v for k, v in row.items() if k != "terms"}
    assert build_size_parity_row(missing, soft_penalty=block, weights=WEIGHTS,
                                 params=params).reason == "invalid_row"
    broken_terms = dict(row["terms"])
    broken_terms.pop("cd_nacc")
    res = build_size_parity_row(dict(row, terms=broken_terms), soft_penalty=block,
                                weights=WEIGHTS, params=params)
    assert res.reason == REASON_COMPONENT
    failure = dict(row, terms={**row["terms"], "penalty": 5.0})
    assert build_size_parity_row(failure, soft_penalty=block, weights=WEIGHTS,
                                 params=params).reason == REASON_COMPONENT
    # an unmeasurable sentinel term is not a valid acoustic row
    bad_term = dict(row, terms={**row["terms"], "cd_lw": NAN_TERM_FILL})
    assert build_size_parity_row(bad_term, soft_penalty=block, weights=WEIGHTS,
                                 params=params).reason == REASON_COMPONENT


def test_double_count_is_refused():
    row, block, params, acoustic, cost = _row(1.1)
    doubled = dict(row, objective=acoustic + 2.0 * cost)
    res = build_size_parity_row(doubled, soft_penalty=block, weights=WEIGHTS, params=params)
    assert not res.ok and res.reason == REASON_TOTAL_PARITY
    doubled_term = dict(row, terms={**row["terms"], "size_penalty": 2.0 * cost})
    res = build_size_parity_row(doubled_term, soft_penalty=block, weights=WEIGHTS, params=params)
    assert not res.ok and res.reason == REASON_SIZE_TERM_MISMATCH


def test_stored_size_utilization_and_term_mismatch_refused():
    row, block, params, _, cost = _row(1.2)
    bad_u = dict(row, terms={**row["terms"], "size_utilization": 1.25})
    assert (build_size_parity_row(bad_u, soft_penalty=block, weights=WEIGHTS,
                                  params=params).reason == REASON_SIZE_UTILIZATION_MISMATCH)
    bad_term = dict(row, terms={**row["terms"], "size_penalty": cost + 0.5})
    assert (build_size_parity_row(bad_term, soft_penalty=block, weights=WEIGHTS,
                                  params=params).reason == REASON_SIZE_TERM_MISMATCH)


def test_terms_total_vs_evaluation_objective_are_not_aliases():
    row, block, params, acoustic, _ = _row(1.1)
    # terms.total is the acoustic scorer total; the evaluation objective includes size
    assert row["terms"]["total"] == pytest.approx(acoustic, abs=1e-12)
    assert row["objective"] > row["terms"]["total"]
    # passing terms.total as the stored objective is refused
    wrong = dict(row, objective=row["terms"]["total"])
    res = build_size_parity_row(wrong, soft_penalty=block, weights=WEIGHTS, params=params)
    assert not res.ok and res.reason == REASON_TOTAL_PARITY


def test_j_acoustic_term_mismatch_refused():
    row, block, params, acoustic, _ = _row(1.1)
    bad = dict(row, terms={**row["terms"], "J_acoustic": acoustic + 0.1})
    res = build_size_parity_row(bad, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.reason == REASON_ACOUSTIC_PARITY


def test_v10_f_and_speaker_scores_are_refused():
    row, block, params, _, _ = _row(1.1)
    assert build_size_parity_row(dict(row, objective_version=10), soft_penalty=block,
                                 weights=WEIGHTS, params=params).reason == REASON_OBJECTIVE_VERSION
    f_row = dict(row, terms={**row["terms"], "fitness_id": "home_w1_v1", "fit_raw": 3.2,
                             "F": 3.2, "J_v11": row["objective"]})
    assert build_size_parity_row(f_row, soft_penalty=block, weights=WEIGHTS,
                                 params=params).reason == REASON_UNSUPPORTED_SCORE
    spk_row = dict(row, terms={**row["terms"], "speaker_value": 12.0, "fitness_id": "speaker_v1"})
    assert build_size_parity_row(spk_row, soft_penalty=block, weights=WEIGHTS,
                                 params=params).reason == REASON_UNSUPPORTED_SCORE


def test_no_soft_penalty_old_row_regression():
    terms, params, acoustic = _terms()
    row = {"terms": terms, "objective": acoustic, "objective_version": 11}
    res = build_size_parity_row(row, soft_penalty=None, weights=WEIGHTS, params=params,
                                observation_id="old")
    assert res.ok
    assert res.size_cost == 0.0
    assert res.size_authority == "none"
    assert res.j_total_expected == pytest.approx(acoustic, abs=1e-15)
    assert res.size_measurement_status == "not_applicable"
    # a stored size term without a resolved soft block is refused
    row2 = {"terms": {**terms, "size_penalty": 1.0, "size_utilization": 1.05},
            "objective": acoustic + 1.0, "objective_version": 11}
    assert build_size_parity_row(row2, soft_penalty=None, weights=WEIGHTS,
                                 params=params).reason == REASON_SIZE_UNEXPECTED


def test_replay_target_parity():
    row, block, params, _, _ = _row(1.1)
    ok_row = dict(row, replay_j=row["objective"] + 1e-14)
    res = build_size_parity_row(ok_row, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.ok and res.replay_parity_abs is not None and res.replay_parity_abs < 1e-12
    bad_row = dict(row, replay_j=row["objective"] + 1e-6)
    res = build_size_parity_row(bad_row, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.reason == REASON_REPLAY_PARITY


def test_size_policy_id_and_measurement_source_checks():
    row, block, params, _, _ = _row(1.1, policy_id="envelope-v1-other")
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params,
                                boundary_policy_id="envelope-v1-resolved")
    assert res.reason == REASON_SIZE_POLICY
    sampled = dict(row, size_feasibility=_size_record(
        1.1, policy_id="envelope-v1-test", source="sampled_surface_descriptor"))
    res = build_size_parity_row(sampled, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.reason == REASON_SIZE_AUTHORITY


def test_utilization_recomputed_against_product_limits():
    row, block, params, acoustic, cost = _row(1.1)
    row["size_feasibility"] = _size_record(1.1, width=550.0, height=400.0, depth=300.0)
    # limits 500/400/300 -> u = max(1.1, 1.0, 1.0)
    res = build_size_parity_row(row, soft_penalty=block, weights=WEIGHTS, params=params,
                                product_limits_mm=(500.0, 400.0, 300.0))
    assert res.ok
    bad = dict(row, size_feasibility=_size_record(1.2, width=550.0, height=400.0, depth=300.0))
    res = build_size_parity_row(bad, soft_penalty=block, weights=WEIGHTS, params=params,
                                product_limits_mm=(500.0, 400.0, 300.0))
    assert res.reason == REASON_SIZE_UTILIZATION_MISMATCH


class _Mesh:
    def __init__(self, bbox_m, symmetry_plane):
        self.bbox_m = bbox_m
        self.symmetry_plane = symmetry_plane
        self.terminal_rim_wh_mm = None
        self.n_dof = 1000


def test_symmetry_uses_full_extents_from_one_source():
    mesh = _Mesh((-0.3, -0.4, 0.0, 0.3, 0.4, 0.5), "yz+xz")
    assert full_bbox_extents_mm(mesh.bbox_m, "yz+xz") == pytest.approx((600.0, 800.0, 500.0))
    assert mesh_dimensions_mm(mesh) == pytest.approx((600.0, 800.0, 500.0))
    policy = EnvelopePolicy("exploration", (400.0, 600.0, 500.0), (520.0, 780.0, 650.0),
                            1200.0, 1.30)
    record = size_feasibility_record(mesh, policy, design_hash="d" * 12, mesh_hash="m" * 12,
                                     mounted=False)
    assert record["status"] == "mesh_measured"
    assert record["max_utilization"] == pytest.approx(max(600.0 / 400.0, 800.0 / 600.0, 1.0))
    assert record["product_fit"] == "outside"
    terms, params, acoustic = _terms()
    cost = recompute_size_cost(record["max_utilization"], SOFT)
    row = {"terms": {**terms, "size_penalty": cost,
                     "size_utilization": record["max_utilization"], "J_acoustic": acoustic},
           "objective": acoustic + cost, "objective_version": 11,
           "size_feasibility": record}
    res = build_size_parity_row(row, soft_penalty=SOFT, weights=WEIGHTS, params=params,
                                product_limits_mm=policy.product_limits_mm,
                                boundary_policy_id=policy.policy_id)
    assert res.ok
    assert res.width_mm == pytest.approx(600.0)
    assert res.height_mm == pytest.approx(800.0)
    assert res.depth_mm == pytest.approx(500.0)
    assert res.size_cost == pytest.approx(100.0)  # u = 1.5, (0.5/0.05)^2 = 100


def test_roundoff_tolerance_is_separate_from_geometry():
    row, block, params, _, _ = _row(1.1)
    tiny = dict(row, objective=row["objective"] + 5e-13)
    res = build_size_parity_row(tiny, soft_penalty=block, weights=WEIGHTS, params=params)
    assert res.ok and res.total_parity_abs is not None and 0 < res.total_parity_abs < 1e-12


def test_count_new_training_rows_excludes_verify_cached_and_conflicts():
    row, block, params, _, _ = _row(1.1)
    ok = build_size_parity_row(dict(row, physical_id="p1"), soft_penalty=block,
                               weights=WEIGHTS, params=params, observation_id="p1").to_dict()
    verify = build_size_parity_row(dict(row, mode="verify", physical_id="p2"),
                                   soft_penalty=block, weights=WEIGHTS,
                                   params=params, observation_id="p2").to_dict()
    cached = build_size_parity_row(dict(row, cached=True, physical_id="p3"),
                                   soft_penalty=block, weights=WEIGHTS,
                                   params=params, observation_id="p3").to_dict()
    unknown = build_size_parity_row(
        _row(None, physical_id="p4")[0], soft_penalty=block, weights=WEIGHTS,
        params=params, observation_id="p4").to_dict()
    duplicate = dict(ok)
    conflict = dict(ok)
    conflict["j_total_expected"] = 999.0
    conflict["acoustic_components"] = [v + 1.0 for v in ok["acoustic_components"]]
    count = count_new_training_rows([ok, duplicate, verify, cached, unknown, conflict])
    assert verify["training_eligible"] is False
    assert "verify_row" in verify["exclusion_reasons"]
    assert cached["training_eligible"] is False
    assert "cached_row" in cached["exclusion_reasons"]
    assert unknown["training_eligible"] is False
    assert count.conflicting_observations == ("p1",)
    assert count.eligible == 0
    assert "p2" not in count.unique_eligible_ids
    cleaner = count_new_training_rows([ok, duplicate, verify, cached, unknown])
    assert cleaner.eligible == 1
    assert cleaner.unique_eligible_ids == ("p1",)
    assert cleaner.duplicate_observations == ("p1",)
    assert cleaner.excluded.get("verify_row") == 1
    assert cleaner.excluded.get("cached_row") == 1
    assert cleaner.excluded.get("size_unknown") == 1
