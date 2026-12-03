"""Agent B: shared geometry descriptors with cache (stub frozen in DI0).

Owned by Agent B from Session 2. Wraps ``geometry.record.record_for_design`` +
``geometry.sensitivity.shared_descriptors`` with a versioned cache; a record refusal is a typed
``refused`` with the code, never a fallback to a generic shell.
"""

from __future__ import annotations

DESCRIPTOR_VERSION = "desc-v1.0"


def descriptors_for(root, design_hash: str, cfg, design) -> dict:
    """Shared descriptors for one design (typed refusal on ``RecordRefusal``)."""
    raise NotImplementedError("owned by Agent B")
