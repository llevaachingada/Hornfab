"""Phase 3.2 / D-15: path-free brief content identity, additive to the legacy score identity.

Contract under test:
* ``brief_content_hash`` is the fully resolved brief content, independent of filesystem location
  (relative vs absolute spelling, identical copies in different directories), stable under mapping
  key order, and sensitive to target / weights / objective / envelope / inherited ``extends``.
* ``Brief.brief_hash`` (legacy score identity) is unchanged and still path-inclusive.
* The legacy 12-char catalog hashes in ``design.generated`` / ``research.sources`` are unchanged.
* ``campaign_size_policy.describe`` adds the content identity and source provenance beside the
  legacy ``resolved_brief_sha256`` without changing any existing field.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from hornlab_search.design.generated import brief_hash as generated_brief_hash
from hornlab_search.objective.replay import (
    BRIEF_CONTENT_SCHEMA,
    brief_content_hash,
    brief_source_provenance,
    load_brief_context,
)
from hornlab_search.research.sources import brief_hash as sources_brief_hash

ROOT = Path(__file__).resolve().parents[1]
LEGACY_BRIEF = (ROOT / "examples/briefs/home_goal_2026-12-08"
                / "home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml")
#: Relative-path spelling pinned by NOTES_FOR_SENIOR 2026-12-09 (legacy identity, must not move).
LEGACY_RELATIVE_PREFIX = "ce69cabf8c99eff4"


def _raw() -> dict:
    return yaml.safe_load(LEGACY_BRIEF.read_text(encoding="utf-8"))


def test_content_identity_ignores_path_spelling_and_location(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    rel = str(LEGACY_BRIEF.relative_to(ROOT))
    a = load_brief_context(rel)
    b = load_brief_context(LEGACY_BRIEF)
    copy_path = tmp_path / "elsewhere" / "renamed_brief.yaml"
    copy_path.parent.mkdir(parents=True)
    copy_path.write_bytes(LEGACY_BRIEF.read_bytes())
    c = load_brief_context(copy_path)

    assert brief_content_hash(a) == brief_content_hash(b) == brief_content_hash(c)
    # Legacy score identity is deliberately path-inclusive; pin that contract, do not "fix" it.
    assert a.brief_hash() != b.brief_hash()


@pytest.mark.skipif(os.sep != "\\", reason="the frozen legacy hash is of the Windows path spelling")
def test_legacy_relative_identity_is_frozen(monkeypatch):
    monkeypatch.chdir(ROOT)
    a = load_brief_context(str(LEGACY_BRIEF.relative_to(ROOT)))
    assert a.brief_hash().startswith(LEGACY_RELATIVE_PREFIX)


@pytest.mark.parametrize("path", [
    ("target", "band_hi_hz"),
    ("weights", "flat"),
    ("envelope", "max_mouth_w_mm"),
])
def test_content_identity_tracks_resolved_fields(path):
    left = _raw()
    right = copy.deepcopy(left)
    node = right
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = float(node[path[-1]]) + 1.0
    assert brief_content_hash(left) != brief_content_hash(right)


def test_content_identity_tracks_objective_block():
    left = _raw()
    right = copy.deepcopy(left)
    right["objective"]["tolerances"]["cov_profile"] += 0.5
    assert brief_content_hash(left) != brief_content_hash(right)


def test_content_identity_tracks_inherited_extends_content(tmp_path):
    base = _raw()
    base_path = tmp_path / "base.yaml"
    base_path.write_text(yaml.safe_dump(base), encoding="utf-8")
    child_path = tmp_path / "child.yaml"
    child_path.write_text(yaml.safe_dump({"extends": "base.yaml", "name": base["name"]}),
                          encoding="utf-8")

    before = brief_content_hash(load_brief_context(child_path))
    base["target"]["band_hi_hz"] = float(base["target"]["band_hi_hz"]) + 500.0
    base_path.write_text(yaml.safe_dump(base), encoding="utf-8")
    after = brief_content_hash(load_brief_context(child_path))
    assert before != after


def test_content_identity_is_stable_under_key_order():
    raw = _raw()
    reordered = {key: raw[key] for key in reversed(list(raw))}
    assert list(raw) != list(reordered)
    assert brief_content_hash(raw) == brief_content_hash(reordered)


def test_same_name_different_content_is_distinguishable():
    left = _raw()
    right = copy.deepcopy(left)
    right["weights"]["load"] = float(right["weights"]["load"]) + 0.25
    assert left["name"] == right["name"]
    assert brief_content_hash(left) != brief_content_hash(right)


def test_legacy_identities_stay_intact():
    raw = _raw()
    legacy = generated_brief_hash(raw)
    assert legacy == sources_brief_hash(raw)
    assert len(legacy) == 12
    # Both legacy helpers ignore only ``path``; the new helper is a separate, longer identity.
    assert brief_content_hash(raw) != legacy
    assert len(brief_content_hash(raw)) == 64
    assert BRIEF_CONTENT_SCHEMA == "brief-content-v1"


def test_source_provenance_is_separate_from_content(tmp_path):
    raw = _raw()
    copy_path = tmp_path / "copy.yaml"
    copy_path.write_bytes(LEGACY_BRIEF.read_bytes())
    a = brief_source_provenance(dict(raw, path=str(LEGACY_BRIEF)))
    b = brief_source_provenance(dict(raw, path=str(copy_path)))
    assert a["path"] != b["path"]
    assert a["sha256"] == b["sha256"]  # same source bytes, different location
    assert a["sha256"].startswith("b0ec74f9")
    assert brief_content_hash(raw) == brief_content_hash(dict(raw, path=str(copy_path)))


def test_size_policy_describe_adds_content_identity_additively(monkeypatch):
    from hornlab_search.search.campaign_size_policy import describe

    monkeypatch.chdir(ROOT)
    rel = str(LEGACY_BRIEF.relative_to(ROOT))
    rel_cfg = SimpleNamespace(brief=load_brief_context(rel).raw, objective_version=11)
    abs_cfg = SimpleNamespace(brief=load_brief_context(LEGACY_BRIEF).raw, objective_version=11)
    a, b = describe(rel_cfg), describe(abs_cfg)

    assert a["admission_id"] == b["admission_id"]
    assert a["brief_content_hash"] == b["brief_content_hash"]
    assert a["brief_content_hash_schema"] == BRIEF_CONTENT_SCHEMA
    assert a["brief_source_path"] != b["brief_source_path"]
    assert a["brief_source_sha256"] == b["brief_source_sha256"]
    # Legacy diagnostic field is preserved bit-for-bit, including its path sensitivity.
    assert a["resolved_brief_sha256"] != b["resolved_brief_sha256"]
    assert a["resolved_brief_sha256_schema"] == "legacy-path-inclusive-v1"

def test_brief_object_and_raw_dict_hash_identically(monkeypatch):
    """A resolved Brief and its resolved raw dict are one content identity (Phase 3.2 follow-up)."""
    from hornlab_search.objective.replay import brief_content_payload

    monkeypatch.chdir(ROOT)
    rel = str(LEGACY_BRIEF.relative_to(ROOT))
    ctx = load_brief_context(rel)
    assert brief_content_hash(ctx) == brief_content_hash(ctx.raw)
    payload = brief_content_payload(ctx.raw)
    assert payload["version"] == 11  # extracted from the resolved objective block
    assert payload["name"] == ctx.name
    cfg_brief = load_brief_context(rel).raw  # production shape: Config.brief is a dict
    assert brief_content_hash(cfg_brief) == brief_content_hash(ctx)


def test_blockless_brief_defaults_version_one_for_both_inputs(tmp_path):
    """No objective block: load_brief's default version (1) must agree for Brief and dict."""
    raw = _raw()
    raw.pop("objective", None)
    path = tmp_path / "no_objective.yaml"
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    ctx = load_brief_context(path)
    assert ctx.objective_version == 1
    assert brief_content_hash(ctx) == brief_content_hash(ctx.raw)
    assert brief_content_hash(ctx) == brief_content_hash(dict(raw, path=str(path)))

def test_brief_from_config_matches_the_config_brief_content():
    """The replay resolver wraps the brief as {config,brief}; the content identity must unwrap it."""
    from hornlab_search.config import load_config
    from hornlab_search.objective.replay import brief_from_config

    cfg_path = (ROOT / "examples" / "typologies" / "home_landscape_2026-11-15"
                / "hl__crowe_x_osse_cd_v7.yaml")
    cfg = load_config(cfg_path)
    ctx = brief_from_config(cfg_path)
    assert brief_content_hash(ctx) == brief_content_hash(cfg.brief)
    assert brief_source_provenance(ctx)["sha256"] == brief_source_provenance(cfg.brief)["sha256"]

def test_version_falls_back_to_objective_version_then_int():
    """Explicit objective_version is used when no objective block is present; values are ints."""
    from hornlab_search.objective.replay import brief_content_payload

    raw = _raw()
    raw.pop("objective", None)
    raw["objective_version"] = "11"
    assert brief_content_payload(raw)["version"] == 11

def test_inline_brief_source_is_not_the_config_file():
    """An inline brief has no source file; never report the config YAML as its source."""
    import dataclasses

    ctx = load_brief_context(LEGACY_BRIEF)
    inline = dataclasses.replace(
        ctx, raw={"config": "cfg.yaml", "brief": {"name": ctx.name}}, source_path="cfg.yaml")
    prov = brief_source_provenance(inline)
    assert prov["path"] is None
    assert prov["sha256"] is None
    assert "inline" in prov["reason"]
