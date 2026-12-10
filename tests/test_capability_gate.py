"""Capability-lane contract (owner rule 2026-12-09).

Reduced-capability lanes may skip an absent optional dependency. A fully provisioned integrated
validation lane sets ``HORNLAB_REQUIRE_CAPABILITIES=1`` and must FAIL, not skip, when a mandatory
capability is missing. These tests pin both behaviours without needing the optional package.
"""
from __future__ import annotations

import types

import pytest

from conftest import REQUIRE_CAPABILITIES_ENV, optional_capability

MISSING = "hornlab_optional_capability_that_does_not_exist"


def test_installed_capability_returns_the_module():
    module = optional_capability("numpy", capability="numpy")
    assert isinstance(module, types.ModuleType)
    assert module.__name__ == "numpy"


def test_missing_capability_skips_in_a_reduced_lane(monkeypatch):
    monkeypatch.delenv(REQUIRE_CAPABILITIES_ENV, raising=False)
    with pytest.raises(pytest.skip.Exception) as excinfo:
        optional_capability(MISSING, capability="demo qd")
    assert "demo qd" in str(excinfo.value)


def test_missing_capability_fails_the_required_validation_gate(monkeypatch):
    monkeypatch.setenv(REQUIRE_CAPABILITIES_ENV, "1")
    with pytest.raises(pytest.fail.Exception) as excinfo:
        optional_capability(MISSING, capability="demo qd")
    message = str(excinfo.value)
    assert "demo qd" in message
    assert REQUIRE_CAPABILITIES_ENV in message
    assert "reduced-capability" in message
