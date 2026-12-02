"""Frozen-key integrity for the blind research-retrieval benchmark (CPU-only, no retrieval).

The benchmark's answer key is committed so reviewers can see the protocol, but a silent edit to
either frozen file would void the blind claim. This test re-derives the bytes and fails loudly.
It is a lock, not a benchmark runner: it never imports the retrieval layer and never reads a case.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "agent_bench"

EXPECTED = {
    "research_blind_v1.yaml": "eda3176201cfa8f00dd7e5ea5e22499a4056dc145fd70311cf202fe4af61412f",
    "research_blind_v1.qrels.json": "4e28ea1229a306c1e9aaa5360ccf6091df9a7cad4917277043a1cd09a5749ea2",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("name,digest", sorted(EXPECTED.items()))
def test_frozen_blind_fixture_bytes(name: str, digest: str) -> None:
    assert _sha256(FIXTURE / name) == digest


def test_qrels_points_at_the_frozen_cases() -> None:
    qrels = json.loads((FIXTURE / "research_blind_v1.qrels.json").read_text())
    assert qrels["schema"] == "hornfab-research-retrieval-blind-v1-qrels"
    assert qrels["frozen_on"] == "2026-12-01"
    assert qrels["source_cases_sha256"] == EXPECTED["research_blind_v1.yaml"]
