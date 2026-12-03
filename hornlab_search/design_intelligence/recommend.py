"""Agent A: ranked investigations (stub frozen in DI0).

Owned by Agent A from Session 2 (rulebook 02 section 6). Ranking is the explicit lexicographic
key (evidence, precedent grade, authority, route, contrary count, cost class) - never a scalar.
"""

from __future__ import annotations


def investigations(snap, root, diagnosis: dict, *, operators_fn, precedents_fn) -> dict:
    """The ``di-investigations-v1`` DTO for one diagnosis."""
    raise NotImplementedError("owned by Agent A")
