"""Agent A: InterventionPlan builder (stub frozen in DI0).

Owned by Agent A from Session 2 (rulebook 02 section 6, 01 section 4.6). Pure: returns the
``di-plan-v1`` DTO and writes nothing; ``approval.granted`` is always false.
"""

from __future__ import annotations


def build_plan(snap, root, diagnosis: dict, investigation: dict, *, doses=None,
               include_remesh_arm=None) -> dict:
    """Build the ``di-plan-v1`` DTO for one investigation (never launched)."""
    raise NotImplementedError("owned by Agent A")
