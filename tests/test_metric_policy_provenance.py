"""Metric-policy provenance survives a scoring-source digest change (2026-12-09).

Three bounded claims, CPU-only and hermetic (numpy only; no Torch, no solver, no network):

1. Historical evidence payloads in ``docs/evidence/bo_study_2026-11-12/b2_metrics/`` self-verify:
   their stored ``metric_spec_hash`` is reproducible from the payload bytes alone, exactly as
   ``hornlab_search.bo.metrics._policy_hash`` encodes them.  No current scoring source is read, so
   a later ``scalar_v8.py`` source-digest change cannot invalidate them.
2. A freshly frozen v4 policy stays a *valid* frozen payload when its recorded
   ``code_sha256["scalar_v8"]`` is replaced by a stale sentinel (64 zeros): the wrapper hash is
   recomputed from the substituted bytes, verifies, and ``measure_metrics`` still produces the
   same observation.  The gate therefore depends only on the payload bytes, not on whether the
   recorded source digest matches today's file.
3. A tampered payload carrying a stale wrapper hash is refused as a typed
   ``capability_missing`` observation ("metric policy hash mismatch"), never an exception.

Hash reconstruction detail (pinned by the first two tests): the evidence files are the
``MetricPolicy.as_dict()`` form, which is the *hashed* freeze payload plus three annotation keys
(``reasons``, ``restriction_name``, ``metric_spec_hash``) and minus the two identity labels the
freeze payload carries (``schema``, ``kind``).  Recomputation therefore restores ``schema`` and
``kind`` from the stable ``METRIC_SCHEMA`` identity constant and drops the three annotations;
anything else is a byte-level mismatch.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from hornlab_search.bo.metrics import (
    METRIC_SCHEMA,
    FrozenSupport,
    MetricObservation,
    freeze_metric_policy,
    measure_metrics,
)
from hornlab_search.objective.replay import Brief
from hornlab_search.objective.scalar_v4 import V4_WEIGHTED_KEYS
from hornlab_search.targets.spec import Target

EVIDENCE = (Path(__file__).resolve().parents[1]
            / "docs" / "evidence" / "bo_study_2026-11-12" / "b2_metrics")

#: Keys ``MetricPolicy.as_dict()`` adds on top of the hashed freeze payload.
_ANNOTATION_KEYS = ("metric_spec_hash", "reasons", "restriction_name")


def _policy_hash(payload: dict) -> str:
    """Byte-for-byte the encoding ``bo/metrics.py::_policy_hash`` uses."""
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_evidence(name: str) -> dict:
    with (EVIDENCE / name).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _evidence_payload(document: dict) -> dict:
    """Rebuild the exact hashed payload from an evidence document (no current source read)."""
    body = {k: v for k, v in document.items() if k not in _ANNOTATION_KEYS}
    return {"schema": METRIC_SCHEMA, "kind": "metric_policy", **body}


# ------------------------------------------------------------------ 1) historical payloads


@pytest.mark.parametrize("name", ["metric_policy.json", "legacy_ripple_policy.json"])
def test_historical_evidence_payload_self_verifies(name):
    doc = _load_evidence(name)
    stored = doc["metric_spec_hash"]
    payload = _evidence_payload(doc)

    assert _policy_hash(payload) == stored, (
        f"{name} does not self-verify from its own payload bytes")
    # The annotations really are outside the identity: including them must not reproduce it.
    assert _policy_hash({k: v for k, v in doc.items() if k != "metric_spec_hash"}) != stored


def test_historical_evidence_payloads_are_distinct_identities():
    full = _load_evidence("metric_policy.json")
    legacy = _load_evidence("legacy_ripple_policy.json")
    assert full["metric_spec_hash"] != legacy["metric_spec_hash"]
    assert full["ripple"] == "response_detrended_required" and full["status"] == "complete"
    assert legacy["ripple"] == "legacy_stored_ripple_partial" and legacy["status"] == "partial"
    # Same brief/support, different metric identity: never pooled.
    for key in ("brief_hash", "frequency_hz", "masks", "frequency_weights"):
        assert full[key] == legacy[key]


# ------------------------------------------------------------------ frozen v4 fixture


def _brief() -> Brief:
    """The minimum resolved v4 replay Brief ``freeze_metric_policy`` accepts."""
    target = Target(50, 50, 300, 4000, None, f0_hz=1000, f0_v_hz=2000,
                    freq_weights={"band_hz": [[2000, 4000, 2]]})
    block = {"version": 4, "tolerances": {k: 1 for k in V4_WEIGHTED_KEYS},
             "cov_narrow_ratio": 2, "cov_below_f0": "mask", "diag_reference": "round"}
    return Brief("fixture", target, {}, 4, block, None)


def _support() -> np.ndarray:
    return np.array([500.0, 1000.0, 2000.0, 4000.0])


def _measurement_inputs():
    f = _support()
    ang = np.array([-30.0, -20.0, -15.0, -10.0, 0.0, 10.0, 15.0, 20.0, 30.0])
    cuts = np.tile(-0.01 * ang ** 2, (4, 1))
    response = SimpleNamespace(h_angles_deg=ang, v_angles_deg=ang,
                               spl_h_db=cuts, spl_v_db=cuts, axis_index=4,
                               balloon_dirs=None, spl_balloon_db=None)
    metrics = SimpleNamespace(freqs_hz=f, bw_h_deg=np.full(4, 40.0), bw_v_deg=np.full(4, 60.0),
                              di_db=np.full(4, 6.0), on_axis_db=np.zeros(4),
                              ripple_h_db=np.ones(4), ripple_v_db=np.ones(4))
    return metrics, response


# ------------------------------------------------------------------ 2) payload independence


def test_frozen_policy_verifies_with_stale_scalar_v8_digest():
    policy = freeze_metric_policy(_brief(), _support())
    payload = policy.payload
    # ``code_sha256`` is keyed by each module's fully qualified ``__name__``.
    assert "hornlab_search.objective.scalar_v8" in payload["code_sha256"]
    stale = {name: ("0" * 64 if name == "hornlab_search.objective.scalar_v8" else digest)
             for name, digest in payload["code_sha256"].items()}
    assert stale["hornlab_search.objective.scalar_v8"] == "0" * 64
    assert stale != payload["code_sha256"]

    aged_payload = dict(payload, code_sha256=stale)
    aged_json = json.dumps(aged_payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    aged = FrozenSupport(aged_json, _policy_hash(aged_payload))

    # The aged wrapper verifies: an old source digest is still a legitimate frozen payload.
    assert hashlib.sha256(aged.payload_json.encode()).hexdigest() == \
        aged.physical_metric_spec_hash
    assert aged.physical_metric_spec_hash != policy.physical_metric_spec_hash

    metrics, response = _measurement_inputs()
    fresh_obs = measure_metrics(policy, metrics, response)
    aged_obs = measure_metrics(aged, metrics, response)
    assert fresh_obs.status == "complete", fresh_obs.reason
    assert aged_obs.status == "complete", aged_obs.reason
    assert aged_obs.physical_metric_spec_hash == aged.physical_metric_spec_hash
    # A stale source digest does not perturb the observation: the gate is bytes, not source.
    assert aged_obs.coverage_deg == pytest.approx(fresh_obs.coverage_deg, rel=1e-12)
    assert aged_obs.ripple_db == pytest.approx(fresh_obs.ripple_db, rel=1e-12)


# ------------------------------------------------------------------ 3) typed refusal


def test_tampered_payload_with_stale_hash_is_typed_refusal():
    policy = freeze_metric_policy(_brief(), _support())
    tampered_json = policy.payload_json.replace('"cov_narrow_ratio":2',
                                                '"cov_narrow_ratio":4')
    assert tampered_json != policy.payload_json

    # Old wrapper hash, tampered bytes.  The gate runs first, so inputs may be absent.
    refuse = measure_metrics(FrozenSupport(tampered_json, policy.physical_metric_spec_hash),
                             None, None)
    assert isinstance(refuse, MetricObservation)                 # typed, not an exception
    assert refuse.status == "capability_missing"
    assert refuse.reason == "metric policy hash mismatch"
    assert refuse.physical_metric_spec_hash == policy.physical_metric_spec_hash
    assert refuse.coverage_deg is None and refuse.ripple_db is None

    # Control: the untouched payload with the same wrapper hash measures normally.
    metrics, response = _measurement_inputs()
    assert measure_metrics(policy, metrics, response).status == "complete"
