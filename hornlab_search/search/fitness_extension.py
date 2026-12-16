"""Extension interface for a future approved soft loading objective (C10).

The current Home fitness ``home_w1_v1`` / ``home_w1_12k7_v1`` formulas and identities are
frozen.  A separate lane is researching a broadband continuous impedance-mismatch objective;
this module defines only the plug-in contract so an approved soft loading component can be
modelled without rewriting the BO lifecycle.

* ``extensions=None`` returns the canonical base fitness and terms byte-for-byte.
* A research extension can be evaluated explicitly with ``allow_research=True``; it is never
  admitted by default, never a hard gate and never changes a stored identity.
* Only an extension spec with ``status == "approved"`` and a matching policy/version may be
  composed in production; none exists in this checkout.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from . import home_fitness as hf

STATUS_APPROVED = "approved"
STATUS_RESEARCH = "research_only"


@dataclass(frozen=True)
class FitnessExtensionSpec:
    extension_id: str
    version: str
    component_name: str
    source: str
    authority: str
    status: str = STATUS_RESEARCH
    soft_only: bool = True
    hard_gate: bool = False
    notes: str = ""

    def to_dict(self) -> dict:
        return {"extension_id": self.extension_id, "version": self.version,
                "component_name": self.component_name, "source": self.source,
                "authority": self.authority, "status": self.status,
                "soft_only": self.soft_only, "hard_gate": self.hard_gate,
                "notes": self.notes}


@dataclass(frozen=True)
class ExtensionComponentResult:
    status: str
    value: float | None = None
    terms: dict = field(default_factory=dict)
    reason: str = ""


def compose_home_fitness_with_extensions(
        base_fitness: float, base_terms: Mapping, *, extensions: Sequence[tuple[FitnessExtensionSpec,
                                                                               Callable[[Mapping], ExtensionComponentResult]]] | None = None,
        allow_research: bool = False, cap: float = hf.FITNESS_CAP) -> dict:
    """Return base F unchanged, or compose explicitly labelled soft extension components."""
    terms = dict(base_terms)
    if not extensions:
        return {"fitness": float(base_fitness), "terms": terms, "extensions": [],
                "capped": False, "changed": False}
    total = float(base_fitness)
    applied = []
    for spec, fn in extensions:
        if spec.hard_gate:
            raise ValueError(f"{spec.extension_id}: hard_gate extensions are not permitted")
        if not spec.soft_only:
            raise ValueError(f"{spec.extension_id}: only soft_only extensions are supported")
        if spec.status != STATUS_APPROVED and not allow_research:
            raise PermissionError(
                f"{spec.extension_id}: status {spec.status!r} requires allow_research=True; "
                "no production loading objective is approved")
        result = fn(base_terms)
        if result.status != "ok" or result.value is None:
            raise ValueError(f"{spec.extension_id}: component unavailable: {result.reason}")
        total += float(result.value)
        applied.append({"spec": spec.to_dict(), "value": float(result.value),
                        "terms": dict(result.terms)})
        terms[f"ext_{spec.component_name}"] = float(result.value)
        terms[f"ext_{spec.component_name}_id"] = f"{spec.extension_id}:{spec.version}"
    capped = total > cap
    fitness = min(total, cap)
    terms["fit_base"] = float(base_fitness)
    terms["fit_extensions_total"] = float(total - base_fitness)
    terms["fit_raw_with_extensions"] = float(total)
    terms["fit_saturated_with_extensions"] = bool(capped)
    return {"fitness": float(fitness), "terms": terms, "extensions": applied,
            "capped": bool(capped), "changed": True}


__all__ = [
    "STATUS_APPROVED", "STATUS_RESEARCH", "FitnessExtensionSpec",
    "ExtensionComponentResult", "compose_home_fitness_with_extensions",
]
