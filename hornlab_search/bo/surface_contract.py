"""Opt-in generated-surface capability for BO, schema v1.

The optimizer sees a normalized vector and recipe; a provider resolves a
deterministic physical surface. This contract does NOT claim equivalent CAD
and point-grid samples share a hash. Hashes identify the canonical sampled
closed boundary, including the outside shell. Legacy native/rolled hashes
are deliberately not migrated.
"""
from __future__ import annotations

import hashlib
import math
import numpy as np

SCHEMA = "bo-closed-surface-v1"

class SurfaceContractError(ValueError):
    """Invalid or unsupported capability; not an acoustic objective failure."""

def provider_for(spec):
    from hornlab_search.design.generators.family_registry import bo_surface_families
    return next((provider for provider in bo_surface_families() if provider.is_family_spec(spec)), None)

def supports(spec):
    return provider_for(spec) is not None

def resolve(design, config, *, resolution_mm=20.0):
    from hornlab_search.config import brief_for_envelope_adapter
    params=getattr(design,"params",None)
    block=params.get("grid") if isinstance(params,dict) else None
    provider=provider_for(block)
    if provider is None:
        raise SurfaceContractError("no registered closed-surface capability")
    brief=getattr(config,"brief",None)
    if not isinstance(brief,dict) or getattr(config,"mounting",None) is not None:
        raise SurfaceContractError("closed freestanding provider needs resolved unmounted brief")
    if block.get("span","quarter")!="quarter":
        raise SurfaceContractError("schema v1 only admits quarter symmetry")
    g=provider.resolve_grid(block,brief_for_envelope_adapter(brief))
    a=np.asarray(g["inner_points"],dtype=np.float64)
    b=np.asarray(g["outer_points"],dtype=np.float64)
    if (a.ndim!=3 or a.shape!=b.shape or a.shape[-1]!=3 or min(a.shape[:2])<2
            or not np.isfinite(a).all() or not np.isfinite(b).all()):
        raise SurfaceContractError("invalid canonical closed sheets")
    meta=dict(g.get("meta") or {})
    drv=brief.get("driver") or {}
    expected=float(drv["exit_radius_mm"]);angle=float(drv["exit_angle_deg"])
    actual=float(meta["source_auto_angle_deg"])
    # Check every sample, not just the average source radius.
    radii=np.hypot(a[:,0,0],a[:,0,1])
    if (not math.isfinite(expected) or expected<=0 or not math.isfinite(angle) or angle<=0
            or not np.allclose(radii,expected,atol=1e-6,rtol=0)
            or not np.allclose(a[:,0,2],a[0,0,2],atol=1e-8,rtol=0)
            or not math.isclose(actual,angle,abs_tol=1e-9,rel_tol=0)):
        raise SurfaceContractError("driver interface differs from resolved brief")
    # Exact quarter symmetry axes; full geometry remains in physical mm.
    for sheet in (a,b):
        if not (np.allclose(sheet[0,:,1],0,atol=1e-8,rtol=0)
                and np.allclose(sheet[-1,:,0],0,atol=1e-8,rtol=0)):
            raise SurfaceContractError("quarter symmetry boundary is not planar")
    meta.update(fixed_recipe_sampling=True,requested_resolution_mm=float(resolution_mm))
    return dict(inner_points=a,outer_points=b,formula=str(provider.KIND),mode="solid",
                quadrants="1",native_symmetry_plane="yz+xz",surface_fit=None,
                surface_contract=SCHEMA,sampling_metadata=meta,resolution_mm=float(resolution_mm),
                api=f"{provider.__name__}.resolve_grid")

def geometry_hash(mat):
    """Stable canonical sampled-boundary hash. No recipe labels or mesh tier."""
    if mat.get("surface_contract")!=SCHEMA:
        raise SurfaceContractError("unrecognized surface contract")
    h=hashlib.sha256((SCHEMA+"|mm|solid|yz+xz\0").encode())
    for key in ("inner_points","outer_points"):
        points=np.asarray(mat[key],dtype=np.float64)
        rounded=np.round(points,6)
        rounded[rounded==0]=0.0  # canonical signed zero
        h.update(str(tuple(rounded.shape)).encode())
        h.update(np.ascontiguousarray(rounded,dtype="<f8").tobytes())
    return h.hexdigest()[:20]


def requires_identity(params):
    """Only the explicit closed-surface opt-ins use the new lifecycle proof."""
    return isinstance(params, dict) and supports(params.get("grid"))


def valid_hash(value):
    return isinstance(value, str) and len(value) == 20 and all(c in "0123456789abcdef" for c in value)


def verified_hash(design, config, *, claimed=None, require_claim=False):
    """Resolve the saved recipe through the same authoritative surface API as the pool.

    Historical observations have no claim and are independently resolved. Proposals
    and resumed measurements must have a claim that matches; recipe hashes cannot
    substitute. Never use this for the legacy/native routes.
    """
    if not requires_identity(design.params):
        raise SurfaceContractError("design has no opted-in closed-surface provider")
    if require_claim and not valid_hash(claimed):
        raise SurfaceContractError("closed-surface identity missing")
    from .data import materialize_geometry, geometry_checks
    mat = materialize_geometry(design, config, resolution_mm=30.)
    if not geometry_checks(mat, config, design.params)[2]:
        raise SurfaceContractError("closed-surface throat check failed")
    value = geometry_hash(mat)
    if claimed is not None and claimed != value:
        raise SurfaceContractError("closed-surface identity mismatch")
    return value


def verify_proposal(design, config, candidate, *, encoding):
    """Fail before a backend call if any durable closed-surface proposal identity differs."""
    if not requires_identity(design.params):
        raise SurfaceContractError("closed-surface proposal recipe missing")
    if candidate.get("design_hash") != design.hash():
        raise SurfaceContractError("closed-surface proposal design hash mismatch")
    if encoding is None:
        raise SurfaceContractError("closed-surface proposal encoding missing")
    x = np.asarray(candidate.get("x"), dtype=np.float64)
    actual = encoding.normalize_design(design, verify_round_trip=True)
    if (x.shape != actual.shape or not np.isfinite(x).all()
            or np.max(np.abs(x - actual)) > 1e-6):
        raise SurfaceContractError("closed-surface proposal projection mismatch")
    return verified_hash(design, config, claimed=candidate.get("geometry_hash"), require_claim=True)
