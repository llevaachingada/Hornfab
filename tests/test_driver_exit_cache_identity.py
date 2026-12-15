"""Two driver exits must never share a mesh/solve key (cache collision found 2026-12-14)."""
from __future__ import annotations

from pathlib import Path

import pytest

from hornlab_search.config import load_config, mesh_spec
from hornlab_search.types import MeshSpec

REPO = Path(__file__).resolve().parents[1]
STUDY = REPO / "examples/typologies/home_hf12k7_2026-12-14/exit_study"


def _hash(tag):
    return mesh_spec("screen", load_config(STUDY / f"crowex_{tag}.yaml")).hash()


def test_each_exit_has_its_own_mesh_hash():
    tags = ("r12p7_a2", "r12p7_a7", "r18_a2", "r18_a7", "r18_a14p5")
    assert len({_hash(t) for t in tags}) == len(tags)


def test_the_legacy_exit_keeps_every_stored_hash():
    spec = mesh_spec("screen", load_config(STUDY / "crowex_r18_a2.yaml"))
    assert spec.driver_exit is None
    assert spec.hash() == "7403f9476bab"          # the key the 18 mm / 2 deg brief had before the fix


@pytest.mark.parametrize("mode", ["screen", "verify", "final"])
def test_every_mode_carries_the_exit(mode):
    assert mesh_spec(mode, load_config(STUDY / "crowex_r12p7_a7.yaml")).driver_exit == (12.7, 7.0)


def test_default_spec_hash_is_unchanged():
    a = MeshSpec(epw=8.0, f_max_hz=8000.0, quadrants="1", max_triangles=100)
    assert a.hash() == MeshSpec(epw=8.0, f_max_hz=8000.0, quadrants="1", max_triangles=100, driver_exit=None).hash()
