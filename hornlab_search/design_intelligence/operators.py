"""Agent B: registered operator catalog, knob roles, authority, feasibility (stub frozen in DI0).

Owned by Agent B from Session 2 (rulebook 02 section 4). Geometric authority at the parent
point is NOT acoustic sensitivity; roles are assigned only from catalog labels, summaries or
generator docstrings, never from the knob name alone.
"""

from __future__ import annotations


def operators_for(snap, root, obs_ref: dict, roles: list[str]) -> list[dict]:
    """Registered operators (``op-v1`` catalog) that carry any of the requested roles."""
    raise NotImplementedError("owned by Agent B")


def authority(snap, root, obs_ref: dict, operator_id: str) -> dict:
    """Geometric authority of one operator at the parent point (active/conditional/weak/...)."""
    raise NotImplementedError("owned by Agent B")
