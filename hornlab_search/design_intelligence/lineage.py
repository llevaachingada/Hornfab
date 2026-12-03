"""Agent B: reverse lineage and relationship typing (stub frozen in DI0).

Owned by Agent B from Session 2 (rulebook 02 section 5, 01 section 4.7). Inverts
``explorer.launchpad.lineage`` through the companion index; never re-scans runs/ for what the
snapshot already has.
"""

from __future__ import annotations


def history(snap, root, obs_ref: dict, index) -> dict:
    """The ``di-history-v1`` DTO: came_from, descendants, same_geometry, experiments."""
    raise NotImplementedError("owned by Agent B")
