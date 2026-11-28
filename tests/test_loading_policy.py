"""WP4 loading-policy tests (CPU only, offline).

The three primary rows are replayed from the frozen run directories.  The legacy adapters must
match ``scalar_v7._load_v7`` and ``tools/rescore/gate_audit.gate_loading`` exactly; the research
profile must follow the plan's margin/coverage contract.  Nothing here solves or calibrates.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.metrics.evidence import canonical_json
from hornlab_search.metrics.loading import (
    LoadingResult,
    SourcePortSpec,
    SustainedOnsetResult,
    build_loading_result,
    first_crossing,
    LoadingMeasurementSpec,
)
from hornlab_search.objective.loading_policy import (
    GateOutcome,
    aggregate_outcomes,
    assert_gate_audit_parity,
    assert_v7_stored_parity,
    evaluate_loading_policy,
    legacy_bb_h_rule5_policy,
    legacy_gate_audit_policy,
    legacy_v7_policy,
    policy_fingerprint,
    research_bounded_policy,
)
from hornlab_search.objective.replay import (
    STATUS_EXACT_COMPLETE,
    _metrics_from_json,
    brief_from_config,
    replay_run_dir,
)
from hornlab_search.solve.cache import load_response

ROOT = Path(__file__).resolve().parents[1]

H065 = ("runs/20261125T131111Z-verify-1f727a", "aaccb6c1b730", 4.6755183089792665)
H065_TH025 = ("runs/20261125T153942Z-verify-eff909", "a155f19db56e", 4.678685677764932)
CONTROL = ("runs/rolled_lame_anchor_verify_2026-11-24/rolled", "fa5b207bca6d",
           8.120908895342117)
CONTROL_BRIEF_RUN = ROOT / "runs/20261125T131111Z-verify-1f727a/config.yaml"
V11_WINDOW_MIN_H065 = 0.9948894300149006
STUDY_MARGIN_H065 = 0.0270356888417324


def _gate_audit_module():
    path = ROOT / "tools" / "rescore" / "gate_audit.py"
    name = "wp4_test_gate_audit"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _load_row(run_rel: str, design_hash: str, expected_j: float, brief) -> dict:
    run_dir = ROOT / run_rel
    ddir = run_dir / "designs" / design_hash
    if not ddir.is_dir():
        ddir = run_dir / "verify" / "designs" / design_hash
    metrics = _metrics_from_json(json.loads((ddir / "metrics.json").read_text(encoding="utf-8")))
    resp = load_response(ddir / "response.npz")
    source = SourcePortSpec.from_response(resp)
    loading = build_loading_result(
        resp, source,
        LoadingMeasurementSpec(
            evaluation_band_hz=(float(resp.freqs_hz[0]), float(resp.freqs_hz[-1])),
            r_min=0.5,
            lfp_thresholds=(0.2, 0.5, 0.7),
        ),
    )
    replay = replay_run_dir(run_dir, design_hash, brief=brief)
    assert replay.status == STATUS_EXACT_COMPLETE, replay.reasons
    assert replay.j == expected_j
    return {
        "job": run_rel,
        "brief": brief,
        "metrics": metrics,
        "resp": resp,
        "loading": loading,
        "replay": replay,
    }


@pytest.fixture(scope="module")
def rows():
    matched = brief_from_config(CONTROL_BRIEF_RUN)
    h065 = brief_from_config(ROOT / H065[0] / "config.yaml")
    th025 = brief_from_config(ROOT / H065_TH025[0] / "config.yaml")
    return {
        "h065": _load_row(*H065, brief=h065),
        "h065_th025": _load_row(*H065_TH025, brief=th025),
        "control": _load_row(*CONTROL, brief=matched),
    }


@pytest.fixture(scope="module")
def gate_module():
    return _gate_audit_module()


def _synthetic_result(freqs, r) -> LoadingResult:
    f = np.asarray(freqs, dtype=float)
    values = np.asarray(r, dtype=float)
    crossings = {thr: first_crossing(f, values, thr) for thr in (0.2, 0.5, 0.7)}
    finite = np.isfinite(values)
    if finite.any():
        idx = int(np.flatnonzero(finite)[int(np.argmin(values[finite]))])
        min_r = {
            "min_re_z": float(values[idx]),
            "hz": float(f[idx]),
            "band_hz": (float(f[0]), float(f[-1])),
            "coverage_fraction": float(finite.sum() / f.size),
            "reason": None,
        }
    else:
        min_r = {"min_re_z": None, "hz": None, "band_hz": (float(f[0]), float(f[-1])),
                 "coverage_fraction": 0.0, "reason": "no finite Re(z)"}
    return LoadingResult(
        freqs_hz=f,
        z=values.astype(complex),
        r=values,
        x_eng=np.zeros_like(values),
        crossings=crossings,
        min_r=min_r,
        sustained_onset=SustainedOnsetResult(
            None, None, "missing", float(f[-1]), 0.5, 0.5, None, None
        ),
        first_contiguous_interval={"status": "not_reached", "onset_hz": None},
        duration_below_octaves=None,
        integrated_deficit=None,
        worst_deficit=None,
        quantile_deficit={},
        reflection_mismatch=None,
        accepted_power_proxy=None,
        power={},
        quality={},
        source_port_id="test-source",
        measurement_id="test-measurement",
        algorithm_version="test",
        evidence_grade="sampled",
        missing=(),
        warnings=(),
    )


# --------------------------------------------------------------------------- legacy parity


def test_exact_legacy_j_and_load_term(rows):
    for job, expected in (("h065", H065[2]), ("h065_th025", H065_TH025[2]),
                          ("control", CONTROL[2])):
        row = rows[job]
        assert row["replay"].j == expected
        assert float(row["replay"].terms["load"]) == 0.0


def test_exact_v7_load_parity_and_window_min(rows):
    for job, row in rows.items():
        brief = row["brief"]
        params = brief.objective_params.v10.v9
        policy = legacy_v7_policy(brief.target, params, row["metrics"])
        outcome = evaluate_loading_policy(row["loading"], policy)
        parity = assert_v7_stored_parity(
            row["metrics"], brief.target, params, row["loading"], policy
        )
        assert parity["reference"] == 0.0
        assert outcome.observed == 0.0
        assert outcome.status == "PASS"
    h065 = rows["h065"]
    policy = legacy_v7_policy(h065["brief"].target,
                              h065["brief"].objective_params.v10.v9,
                              h065["metrics"])
    outcome = evaluate_loading_policy(h065["loading"], policy)
    assert outcome.data_quality["rez_min_from_fx"] == V11_WINDOW_MIN_H065
    assert outcome.data_quality["loaded_hi_hz"] == 5600.0


def test_exact_gate_audit_parity(rows, gate_module):
    for job, row in rows.items():
        brief = row["brief"]
        metrics = row["metrics"]
        stored_f11 = (metrics.scalars or {}).get("f11_hz")
        f11 = gate_module.resolve_f11_hz(
            {"loaded_hi_hz": getattr(brief.target, "loaded_hi_hz", None),
             "driver_f11_hz": None},
            stored_f11,
        )
        band_hi = min(8000.0, float(brief.target.band_hi_hz))
        parity = assert_gate_audit_parity(
            gate_module, row["loading"].freqs_hz, row["loading"].r,
            float(brief.target.f0_effective_hz()), f11_hz=f11, band_hi=band_hi,
        )
        assert parity["gate_passed"] is True
        policy = legacy_gate_audit_policy(
            brief.target.f0_effective_hz(), brief.target.band_hi_hz, f11
        )
        outcome = evaluate_loading_policy(row["loading"], policy)
        assert outcome.status == "PASS"
        assert outcome.data_quality["lfp20_hz"] == parity["lfp20_hz"]
        assert outcome.data_quality["rez_min_from_fx"] == parity["rez_min_from_fx"]


def test_bb_h_rule5_h065_fails_and_th025_passes(rows):
    control = np.asarray(rows["control"]["loading"].r, dtype=float)
    f = np.asarray(rows["control"]["loading"].freqs_hz, dtype=float)
    control_min = float(control[f >= 880.0].min())
    policy = legacy_bb_h_rule5_policy(control_min)

    h065 = evaluate_loading_policy(rows["h065"]["loading"], policy)
    assert h065.status == "FAIL"
    # The plan prints the decimal rendering; the float64 rule result is the frozen arithmetic.
    observed = h065.observed
    assert observed is not None
    assert observed == control_min - 0.1 - 0.8638432119292511
    assert abs(observed - STUDY_MARGIN_H065) < 1e-15
    assert h065.binding_hz is not None
    assert abs(h065.binding_hz - 896.28) < 1e-9
    assert h065.data_quality["upper_cap_hz"] is None

    th025 = evaluate_loading_policy(rows["h065_th025"]["loading"], policy)
    assert th025.status == "PASS"
    assert th025.observed is not None and th025.observed < 0.0


def test_bb_h_rule5_has_no_upper_cap():
    freqs = np.array([300.0, 880.0, 900.0, 1200.0, 3000.0, 7900.0, 8000.0])
    r = np.array([0.9, 0.95, 0.96, 0.97, 0.60, 0.98, 0.99])
    result = _synthetic_result(freqs, r)
    outcome = evaluate_loading_policy(result, legacy_bb_h_rule5_policy(1.0))
    # floor 0.9, min 0.60 at 3000 Hz (well above 900): still a violation with no cap.
    assert outcome.status == "FAIL"
    assert outcome.binding_hz == 3000.0
    assert outcome.observed == pytest.approx(0.3)


# --------------------------------------------------------------------------- research contract


def test_boundary_small_miss_and_severe_miss():
    freqs = np.array([300.0, 900.0, 5000.0, 8000.0])

    def policy():
        return research_bounded_policy(
            900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
            onset_ratio=None, uncertainty={"common_band_hz": [900.0, 8000.0]}
        )

    boundary = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, 0.9, 0.5, 0.9]), policy()
    )
    assert boundary.status == "PASS"
    assert boundary.margin_hi == 0.0

    small = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, 0.9, 0.49, 0.9]), policy()
    )
    assert small.status == "FAIL"
    assert small.observed == pytest.approx(0.01)

    severe = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, 0.9, 0.2, 0.9]), policy()
    )
    assert severe.status == "FAIL"
    assert severe.observed == pytest.approx(0.3)


def test_uncertainty_straddle_is_unresolved():
    freqs = np.array([300.0, 900.0, 5000.0, 8000.0])
    spec = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None,
        uncertainty={"common_band_hz": [900.0, 8000.0], "margin_abs": 0.05},
    )
    outcome = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, 0.9, 0.49, 0.9]), spec
    )
    assert outcome.status == "UNRESOLVED"
    assert outcome.margin_lo is not None and outcome.margin_hi is not None
    assert outcome.margin_lo < 0.0 < outcome.margin_hi
    assert "uncertainty_straddles_zero" in outcome.reasons


def test_missing_data_is_unresolved_never_pass():
    freqs = np.array([300.0, 900.0, 5000.0, 8000.0])
    spec = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None, uncertainty={"common_band_hz": [900.0, 8000.0]},
    )
    missing_inside = evaluate_loading_policy(
        _synthetic_result(freqs, [np.nan, np.nan, np.nan, np.nan]), spec
    )
    assert missing_inside.status == "UNRESOLVED"
    assert missing_inside.margin_lo is None and missing_inside.margin_hi is None

    partial = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, np.nan, 0.9, 0.9]), spec
    )
    assert partial.status == "UNRESOLVED"
    assert "non_finite_re_z_in_band" in partial.reasons


def test_explicit_exclusion_is_not_applicable():
    freqs = np.array([300.0, 900.0, 5000.0, 8000.0])
    spec = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None,
        uncertainty={"common_band_hz": [900.0, 8000.0],
                     "excluded": "policy does not apply to this row"},
    )
    outcome = evaluate_loading_policy(
        _synthetic_result(freqs, [0.9, 0.9, 0.4, 0.9]), spec
    )
    assert outcome.status == "NOT_APPLICABLE"
    assert outcome.margin_lo is None and outcome.margin_hi is None


def test_aggregate_fail_plus_unknown_is_fail():
    fail = GateOutcome(
        status="FAIL", margin_lo=0.1, margin_hi=0.1, observed=0.1, threshold=0.0,
        unit="R", binding_hz=900.0, support="test", coverage={}, data_quality={},
        policy_id="fail", reasons=("positive_margin",),
    )
    unknown = replace(fail, status="UNRESOLVED", reasons=("coverage_below_required",))
    passed = replace(fail, status="PASS", margin_lo=-0.1, margin_hi=-0.1,
                     observed=-0.1, reasons=())
    assert aggregate_outcomes([fail, unknown]).status == "FAIL"
    assert aggregate_outcomes([unknown, passed]).status == "UNRESOLVED"
    assert aggregate_outcomes([passed, passed]).status == "PASS"


def test_lower_f11_is_not_a_better_common_band_result():
    freqs = np.array([300.0, 900.0, 2000.0, 5600.0, 7000.0, 8000.0])
    r = np.array([0.9, 0.9, 0.9, 0.9, 0.40, 0.9])
    result = _synthetic_result(freqs, r)
    high = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None, uncertainty={"common_band_hz": [900.0, 8000.0]},
        policy_id="high",
    )
    low = research_bounded_policy(
        900.0, 5600.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None, uncertainty={"common_band_hz": [900.0, 8000.0]},
        policy_id="low-f11",
    )
    high_out = evaluate_loading_policy(result, high)
    low_out = evaluate_loading_policy(result, low)
    assert high_out.status == "FAIL"
    assert low_out.status == "UNRESOLVED"
    assert "evaluation_band_narrower_than_common_band" in low_out.reasons
    assert low_out.data_quality["shorter_window_not_rewarded"] is True


def test_policy_hash_deterministic_and_thresholds_honored():
    base = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None,
    )
    same = research_bounded_policy(
        900.0, 8000.0, r_floor=0.5, onset_rule="none", lfp_threshold=None,
        onset_ratio=None,
    )
    changed = replace(base, r_floor=0.7)
    assert policy_fingerprint(base) == policy_fingerprint(same)
    assert policy_fingerprint(base) != policy_fingerprint(changed)
    assert len(policy_fingerprint(base)) == 16

    freqs = np.array([300.0, 900.0, 5000.0, 8000.0])
    result = _synthetic_result(freqs, [0.9, 0.9, 0.6, 0.9])
    assert evaluate_loading_policy(result, base).status == "PASS"
    assert evaluate_loading_policy(result, changed).status == "FAIL"


def test_gate_outcome_null_and_reason_serialization():
    outcome = GateOutcome(
        status="UNRESOLVED", margin_lo=None, margin_hi=None, observed=None,
        threshold=None, unit="R", binding_hz=None, support="missing",
        coverage={"reason": "no data"}, data_quality={"missing": ["z_throat"]},
        policy_id="missing", reasons=("missing_z_throat",),
    )
    text = canonical_json(outcome.to_dict())
    payload = json.loads(text)
    assert payload["margin_lo"] is None and payload["margin_hi"] is None
    assert payload["observed"] is None
    assert payload["reasons"] == ["missing_z_throat"]
    assert "NaN" not in text and "Infinity" not in text


def test_gate_audit_policy_band_is_capped_at_8000():
    policy = legacy_gate_audit_policy(900.0, 12000.0, 9000.0)
    assert policy.evaluation_band_hz == (900.0, 8000.0)
    assert policy.upper_bound_hz == 9000.0
    assert policy.upper_bound_policy == "driver_f11"
