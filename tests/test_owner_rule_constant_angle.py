"""OWNER RULE: one constant angle, never "anything inside the corridor". Do not delete or loosen this test."""
from pathlib import Path

import pytest

from hornlab_search.config import ConfigError, load_config
from hornlab_search.search import campaign_size_policy as policy

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "examples/typologies/cd_v11_2026-11-20/cd11__ext_throat_hvlaw.yaml"
STEADY = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"


def test_a_corridor_without_constancy_cannot_start_a_search(monkeypatch):
    monkeypatch.delenv(policy.CORRIDOR_OVERRIDE, raising=False)
    with pytest.raises(ConfigError, match="OWNER RULE"):
        policy.require_constant_angle(load_config(OLD))


def test_the_steady_brief_is_accepted():
    policy.require_constant_angle(load_config(OLD, brief=STEADY))


def test_the_rule_is_wired_into_search_and_written_down():
    assert "require_constant_angle(cfg)" in (ROOT / "hornlab_search/cli.py").read_text(encoding="utf-8")
    assert "require_constant_angle(cfg)" in (ROOT / "hornlab_search/search/campaign.py").read_text(encoding="utf-8")
    assert "OWNER RULE: one constant angle" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
