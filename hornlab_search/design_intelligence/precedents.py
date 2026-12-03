"""Agent B: precedent retrieval and grading (stub frozen in DI0).

Owned by Agent B from Session 2 (rulebook 02 section 5). Mirrors, fidelity pairs, search
descendants and consecutive optimiser samples are never causal pairs; negative and
inconclusive precedents are always kept.
"""

from __future__ import annotations


def precedents_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str | None,
                   index) -> dict:
    """The ``di-precedents-v1`` DTO for one finding (and optional operator)."""
    raise NotImplementedError("owned by Agent B")


def summary_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str, index) -> dict:
    """The compact ``precedents.by_grade/by_direction`` summary used inside investigations."""
    raise NotImplementedError("owned by Agent B")
