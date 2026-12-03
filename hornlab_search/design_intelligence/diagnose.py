"""Agent A: target-relative diagnosis on stored arrays (stub frozen in DI0).

Owned by Agent A from Session 2 (runbook section 4, brief 03_AGENT_A_BRIEF.md). The signature
below is the frozen interface; replacing this stub is Agent A's first task.
"""

from __future__ import annotations


def diagnose(snap, root, obs_ref: dict, goal: dict, *, options: dict | None = None) -> dict:
    """Diagnose one pinned observation against one resolved goal.

    Returns the ``di-diagnosis-v1`` DTO built by ``contracts.make_diagnosis``. Never raises on
    missing data: typed statuses instead.
    """
    raise NotImplementedError("owned by Agent A")
