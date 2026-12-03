"""Agent B: explicit, atomic companion-index builder (stub frozen in DI0).

Owned by Agent B from Session 2 (01 section 7). CLI only, never on a GET path; publishes
``runs/explorer/di/<generation>/`` atomically under a single-writer lock.
"""

from __future__ import annotations


def build(root, generation: str, *, families=None, replace=False, workers=4) -> dict:
    """Build (or rebuild with ``--replace``) the companion index for one generation."""
    raise NotImplementedError("owned by Agent B")


def load(root, generation: str) -> "Index | None":
    """Load a published index, or ``None`` when absent (typed ``missing`` upstream)."""
    raise NotImplementedError("owned by Agent B")
