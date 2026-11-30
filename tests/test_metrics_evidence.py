"""WP1 evidence-contract tests: canonical JSON, deterministic ids, atomic sidecars."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.metrics.evidence import (
    artifact_id,
    canonical_json,
    write_sidecar,
)


def test_canonical_json_sorted_and_numpy_safe():
    payload = {
        "b": np.float64(1.5),
        "a": np.array([1, 2]),
        "c": (np.int64(3), np.bool_(True)),
        "d": {"z": np.array([np.float32(0.5)])},
    }
    text = canonical_json(payload)
    assert text == '{"a":[1,2],"b":1.5,"c":[3,true],"d":{"z":[0.5]}}'
    assert json.loads(text) == {"a": [1, 2], "b": 1.5, "c": [3, True], "d": {"z": [0.5]}}


def test_canonical_json_keeps_null_and_refuses_nan():
    assert canonical_json({"x": None}) == '{"x":null}'
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            canonical_json({"x": bad})


def test_canonical_json_rejects_complex_without_representation():
    with pytest.raises(TypeError):
        canonical_json({"z": 1.0 + 2.0j})


def test_artifact_id_deterministic_and_domain_separated():
    payload = {"thresholds": [0.2, 0.5], "r_min": 0.5}
    first = artifact_id("loading_measurement", payload)
    second = artifact_id("loading_measurement", dict(reversed(list(payload.items()))))
    assert first == second
    assert len(first) == 16
    assert all(ch in "0123456789abcdef" for ch in first)

    other_kind = artifact_id("source_port", payload)
    other_payload = artifact_id("loading_measurement", {"thresholds": [0.2, 0.7], "r_min": 0.5})
    assert first != other_kind
    assert first != other_payload


def test_write_sidecar_atomic_and_overwrites(tmp_path: Path):
    target = tmp_path / "nested" / "sidecar.json"
    payload = {"b": np.array([1.0, np.nan]), "a": 1}
    # NaN is refused, so use a finite payload for the successful path.
    payload = {"b": np.array([1.0, 2.0]), "a": 1}
    write_sidecar(target, payload)
    assert target.read_text(encoding="utf-8") == '{"a":1,"b":[1.0,2.0]}'
    leftovers = [p.name for p in target.parent.iterdir() if p.name != target.name]
    assert leftovers == []

    write_sidecar(target, {"a": 2})
    assert target.read_text(encoding="utf-8") == '{"a":2}'
    assert [p.name for p in target.parent.iterdir()] == [target.name]

    with pytest.raises(ValueError):
        write_sidecar(target, {"bad": float("nan")})
    # The failed write must not replace or corrupt the previous file.
    assert target.read_text(encoding="utf-8") == '{"a":2}'
