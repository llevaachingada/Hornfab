"""``rev6_installed --run`` must reach runs nested below ``runs/`` without loosening the default."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


inst = _load("docs/evidence/campaign_rev6_2026-12-12/queue/rev6_installed.py", "_rev6_installed_t")
leaders = _load("docs/evidence/sys_block_2026-12-11/library_leaders.py", "_library_leaders_t")
HASH = "0123456789ab"


def _design(root: Path, run: str) -> None:
    d = root / run / "designs" / HASH
    d.mkdir(parents=True)
    (d / "design.json").write_text(json.dumps({"design_hash": HASH}), encoding="utf-8")


@pytest.mark.parametrize("hint,want", [
    ("run-a", "run-a"), ("runs/run-a", "run-a"), ("runs\\\\run-a".replace("\\\\", "\\"), "run-a"),
    ("runs/group/rep/run-a/", "group/rep/run-a"),
])
def test_hint_keeps_parents(tmp_path, hint, want):
    assert inst.run_hint_under_runs(hint, tmp_path / "runs") == want


def test_absolute_hint_is_relativised(tmp_path):
    root = tmp_path / "runs"
    assert inst.run_hint_under_runs(str(root / "g" / "run-a"), root) == "g/run-a"


def test_nested_run_needs_the_opt_in(tmp_path):
    _design(tmp_path, "group/run-a")
    with pytest.raises(leaders.DesignResolutionError):
        leaders.resolve_run_design(tmp_path, "group/run-a", HASH)
    got = leaders.resolve_run_design(tmp_path, "group/run-a", HASH, allow_nested=True)
    assert got.run_dir == tmp_path / "group/run-a" and got.run_name == "group/run-a"


@pytest.mark.parametrize("bad", ["", "..", "a/../b", "/abs", "C:/x", "a//b", "a/*", "a\\b"])
def test_nested_opt_in_still_refuses_escapes(tmp_path, bad):
    with pytest.raises(leaders.DesignResolutionError):
        leaders.resolve_run_design(tmp_path, bad, HASH, allow_nested=True)
