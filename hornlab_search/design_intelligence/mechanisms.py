"""Agent A: symptom -> candidate mechanism table (stub frozen in DI0).

Owned by Agent A from Session 2 (rulebook 02 section 2). Versioned, evidence-linked table;
a link that does not survive claim verification is removed, never softened.
"""

from __future__ import annotations


def mechanisms_for(finding: dict) -> list[dict]:
    """Candidate mechanisms (``hypotheses`` items) for one finding, per 02 section 2."""
    raise NotImplementedError("owned by Agent A")
