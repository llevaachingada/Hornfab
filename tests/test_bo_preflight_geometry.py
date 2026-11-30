"""Clean-checkout tests for the bounded, opt-in BO capability probe."""
from types import SimpleNamespace

import pytest

from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from tools.bo_compare import preflight_geometry as preflight
from tools.bo_compare.preflight_geometry import probe, provider_route


def config(kind, **kwargs):
    return SimpleNamespace(name="fixture", generator={"name": "grid", "rows": {"type": kind}},
                           seed_params={}, mounting=kwargs.get("mounting"))


def test_unsupported_is_refused_before_any_seed_or_pool(monkeypatch):
    def forbidden(*a, **k):
        pytest.fail("unsupported route must not materialize any geometry")
    monkeypatch.setattr(DesignSpace, "from_config", forbidden)
    monkeypatch.setattr(preflight, "_closed_surface_supported", lambda block: False)
    for kind in ("directional_throat_v2", "directional_throat_v3", "synthetic_unknown"):
        row = probe(config(kind))
        assert row["status"] == "unsupported"
        assert row["pool_generated"] == 0
        assert row["seed_status"] == "untested"


def test_registered_and_legacy_are_not_claimed_ready(monkeypatch):
    monkeypatch.setattr(preflight, "_closed_surface_supported",
                        lambda block: block["rows"]["type"] == "directional_throat_v4")
    assert provider_route(config("directional_throat_v4"))[0] == "closed_surface"
    assert provider_route(config("rolled_family_rect_v1"))[0] == "legacy_rolled"
    assert provider_route(config("directional_throat_v4", mounting={}))[0] == "unsupported"


def test_native_uses_real_probe():
    cfg = load_config("examples/typologies/campaign_2026-10-26_v4/native__ath_core_v4.yaml")
    result = probe(cfg, n=2)
    assert result["status"] == "cheap_checks_passed", result
    assert result["pool_generated"] == 2
    assert result["study_lifecycle"] == result["acoustics"] == "untested"


def test_resolver_failure_is_not_unsupported(monkeypatch):
    from hornlab_search.bo import data
    cfg = load_config("examples/typologies/campaign_2026-10-26_v4/native__ath_core_v4.yaml")
    def fail(*a, **k):
        raise data.UnsupportedGeometryError("ambiguous resolver failure")
    monkeypatch.setattr(data, "materialize_geometry", fail)
    result = probe(cfg, n=0)
    assert result["status"] == "probe_failed"
    assert result["failed_stage"] == "surface"
    assert result["pool_generated"] == 0


def test_legacy_rolled_identity_and_mixed_pool(monkeypatch):
    from hornlab_search.bo import data
    cfg = load_config("examples/typologies/rolled_family_2026-11-15/rf__rect_radial_v7.yaml")
    original = data.materialize_geometry
    calls = 0

    def reject_one(design, config, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise data.UnsupportedGeometryError("fixture: one refused pool candidate")
        return original(design, config, **kwargs)

    monkeypatch.setattr(data, "materialize_geometry", reject_one)
    result = probe(cfg, n=2)
    assert result["status"] == "cheap_checks_passed", result
    assert result["design_hash"] == "ea245183b4da"
    assert result["surface_hash"] == "b1fa0b3ab558d48c3fde"
    assert result["pool_generated"] == 2
    assert result["pool_counts"]["geometry_rejected"] == 1
    assert result["pool_counts"]["novel"] == 1


def test_seed_geometric_refusal_is_not_unsupported(monkeypatch):
    from hornlab_search.bo import data
    cfg = load_config("examples/typologies/campaign_2026-10-26_v4/native__ath_core_v4.yaml")
    monkeypatch.setattr(data, "geometry_checks", lambda *a, **k: ({}, False, True))
    result = probe(cfg, n=2)
    assert result["status"] == "geometry_refused"
    assert result["pool_generated"] == 0
    assert result["seed_status"] == "geometry_refused"


def test_older_checkout_without_closed_surface_contract(monkeypatch):
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda name: None)
    assert provider_route(config("directional_throat_v4"))[0] == "unsupported"
    assert provider_route(config("rolled_family_rect_v1"))[0] == "legacy_rolled"
