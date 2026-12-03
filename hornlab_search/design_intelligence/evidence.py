"""Agent A: hybrid evidence retrieval (stub frozen in DI0).

Owned by Agent A from Session 2 (rulebook 02 section 3). Retrieval is a UNION (exact claim
ids + research packet + lexical passages + negative experiments + family cards/laws), never an
exclusive router; applicability is tri-state and never upgraded from ``unknown`` to ``applies``.
"""

from __future__ import annotations


def evidence_for(finding: dict, mechanism_id: str, *, root, family: str,
                 precedents: list) -> list[dict]:
    """Evidence items (claim/source/passage/experiment/card/law/anchor) for one mechanism."""
    raise NotImplementedError("owned by Agent A")
