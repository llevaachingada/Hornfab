"""DI0 contract-freeze tests (parent-owned; runbook section 3 step 0.6)."""

from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from hornlab_search.design_intelligence import contracts as C

EXAMPLES = Path(__file__).parent / "data" / "di" / "contract_examples"

_BUILDERS = {
    "observation_ref": C.make_observation_ref,
    "goal_ref": C.make_goal_ref,
    "diagnosis": C.make_diagnosis,
    "finding": C.make_finding,
    "investigations": C.make_investigations,
    "precedents": C.make_precedents,
    "history": C.make_history,
    "plan": C.make_plan,
    "capabilities": C.make_capabilities,
    "index_manifest": C.make_index_manifest,
    "census": C.make_census,
    "outcome": C.make_outcome,
    "preview": C.make_preview,
}


def _load(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(_BUILDERS))
def test_example_round_trips_byte_identically(name: str) -> None:
    """builder(example) is byte-identical to the stored example (the example was built)."""
    builder = _BUILDERS[name]
    example = _load(name)
    rebuilt = builder(copy.deepcopy(example))
    assert C.canon(rebuilt) == C.canon(example)
    assert json.loads(json.dumps(rebuilt)) == example


def test_canon_is_stable_across_dict_insertion_orders() -> None:
    a = {"x": 1.0, "y": "s", "z": [3, 2, 1]}
    b = {"z": [3, 2, 1], "y": "s", "x": 1.0}
    assert C.canon(a) == C.canon(b)


def test_digest_ignores_created_utc_and_id() -> None:
    base = {"a": 1, "b": [1.5, 2.5], "digest": "x", "id": "F-x", "created_utc": "2026-01-01T00:00:00Z"}
    other = {"a": 1, "b": [1.5, 2.5], "digest": "y", "id": "F-y", "created_utc": "2027-01-01T00:00:00Z"}
    assert C.digest(base) == C.digest(other)


def test_short_truncates_to_16() -> None:
    d = "0123456789abcdef0123456789abcdef"
    assert C.short(d) == "0123456789abcdef"
    assert len(C.short(C.digest({"k": 1}))) == 16


@pytest.mark.parametrize("name", sorted(_BUILDERS))
def test_nan_is_refused(name: str) -> None:
    builder = _BUILDERS[name]
    example = _load(name)

    def first_float_path(obj, path=()):
        if isinstance(obj, float):
            return path
        if isinstance(obj, dict):
            for k, v in obj.items():
                p = first_float_path(v, path + (k,))
                if p:
                    return p
        if isinstance(obj, list):
            for i, v in enumerate(obj):
                p = first_float_path(v, path + (i,))
                if p:
                    return p
        return None

    nan = copy.deepcopy(example)
    path = first_float_path(nan)
    if path:
        ref = nan
        for k in path[:-1]:
            ref = ref[k]
        ref[path[-1]] = float("nan")
    else:
        # no float exists: probe inside an existing nested dict (top-level keys are frozen)
        nested = [(k, v) for k, v in nan.items() if isinstance(v, dict) and v]
        assert nested, f"{name}: nothing to probe"
        nested[0][1]["nan_probe"] = float("nan")
    with pytest.raises(C.DIError) as err:
        builder(nan)
    assert err.value.code == "nonfinite"


def test_unknown_status_is_refused() -> None:
    finding = _load("finding")
    finding["status"] = "healthy"
    with pytest.raises(C.DIError) as err:
        C.make_finding(finding)
    assert err.value.code == "bad_value"
    diagnosis = _load("diagnosis")
    diagnosis["status"] = "good"
    with pytest.raises(C.DIError):
        C.make_diagnosis(diagnosis)


def test_unknown_top_level_key_is_refused() -> None:
    obs = _load("observation_ref")
    obs["confidence"] = 0.9
    with pytest.raises(C.DIError) as err:
        C.make_observation_ref(obs)
    assert err.value.code == "unknown_field"


def test_plan_cannot_be_approved_or_launchable() -> None:
    plan = _load("plan")
    assert plan["approval"]["granted"] is False
    assert plan["launch"] == "never_from_this_object"
    plan2 = copy.deepcopy(plan)
    plan2["approval"] = {"required": "owner", "granted": True}
    with pytest.raises(C.DIError):
        C.make_plan(plan2)
    plan3 = copy.deepcopy(plan)
    plan3["launch"] = "run_now"
    with pytest.raises(C.DIError):
        C.make_plan(plan3)


def test_di_error_codes_are_frozen() -> None:
    assert set(C.DI_ERROR_CODES) == {
        "unknown_field", "bad_value", "nonfinite", "too_large", "unknown_key", "unknown_goal",
        "unknown_investigation", "unknown_operator", "stale_plan", "path_outside_root",
        "unsupported_route",
    }
    e = C.DIError("unknown_key", "no observation 4140768780f0")
    assert isinstance(e, ValueError)
    assert str(e) == "unknown_key: no observation 4140768780f0"


def test_rulebook_and_schema_versions_frozen() -> None:
    assert C.RULEBOOK_VERSION == "di-rules-v1"
    assert C.SCHEMAS["diagnosis"] == "di-diagnosis-v1"
    assert C.SCHEMAS["capabilities"] == "di-capabilities-v1"
    assert C.SCHEMAS["census"] == "di-census-v1"


def test_di_imports_no_solver() -> None:
    """Importing design_intelligence.http must load no solver/mesher/gmsh/Julia module."""
    code = (
        "import sys;"
        "from hornlab_search.design_intelligence import http;"
        "bad=[m for m in sys.modules if m.split('.')[0].startswith("
        "('hornlab_beat_bem','hornlab_bempp_bem','hornlab_mesher','gmsh','julia'))];"
        "print('BAD:' + ','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=300, check=True)
    line = [l for l in out.stdout.splitlines() if l.startswith("BAD:")]
    assert line and line[0] == "BAD:", f"solver modules leaked: {out.stdout}"
