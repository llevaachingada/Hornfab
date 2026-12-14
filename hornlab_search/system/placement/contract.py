"""Placement policy v1 and placement records (WP7a sections 2.4-2.5, close-out D-06).

**One policy record.**  Every v1 placement value lives in :class:`PlacementPolicy`; no other
module in :mod:`hornlab_search.system.placement` defines a policy constant.  The policy
digest covers every field, so changing one produces a new ``placement_policy_id`` (the id
string is the human label ``geometry_first_placement_v1``; the digest is the identity).

Values are copied from close-out D-06 (owner-fixed; not reopened here):

* ``c_req`` 3.0 mm minimum solid clearance;
* cone keep-out cylinder of the woofer frame outer radius;
* port keep-out: ``none`` / ``rear`` only (a front port is UNPROVEN);
* forward projection ``P_fwd`` 0 mm (mouth flush or recessed);
* support: ``seated_contact`` or ``bracket_modeled`` only; everything else research-only;
* COM must project inside the contact polygon with >= 20 % of the half-width in X and Z;
* EPS margins / tie-break are not used until the same-case refinement study calibrates them;
* the woofer-seed default policy is unchanged.

Grid and tolerance defaults are WP7a section 2.3 (``dy`` 5 mm, coarse ``dz`` 10 mm, bisect
0.01 mm, refine 0.5 mm, monotonicity scan 0.25 mm).  ``rear_margin_mm`` is 0 because no
grounded rear margin exists (owner D1); it is a named digest field, not a hidden constant.
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field
from typing import Any, Mapping

from hornlab_search.system import contracts as C
from hornlab_search.system.boundarylab import collision

__all__ = [
    "PLACEMENT_POLICY_ID",
    "FREESTANDING_POLICY_ID",
    "FIXED_POSE_POLICY_ID",
    "PASS",
    "VIOLATION",
    "UNPROVEN",
    "PlacementPolicy",
    "DEFAULT_POLICY",
    "freestanding_policy",
    "policy_from_record",
    "PredicateResult",
    "PlacementCandidateV1",
    "PlacementPolicyError",
]

PLACEMENT_POLICY_ID = "geometry_first_placement_v1"
#: Owner amendment 2026-12-14 (FREESTANDING_PLACEMENT_EXECUTE_FIRST): a freestanding
#: horn may hang in front of / below the cabinet top and overlap the woofer cone in
#: front projection; only finite 3-D solid penetration / inadequate clearance /
#: moving-part interference refuses a pose.  Legacy flush policy above is preserved
#: byte-for-byte as the historical control.
FREESTANDING_POLICY_ID = "geometry_first_placement_freestanding_v1"
#: Historical fixed-pose label (WP7a section 5): 20 mm rim gap, mouth flush, no optimizer.
FIXED_POSE_POLICY_ID = "fixed_rim_gap_20mm_mouth_flush_v0"

PASS = collision.CLEARANCE_PASS
VIOLATION = collision.CLEARANCE_VIOLATION
UNPROVEN = collision.CLEARANCE_UNPROVEN

_STATUSES = (PASS, VIOLATION, UNPROVEN)


class PlacementPolicyError(C.DataQualityError):
    """A placement policy/record is malformed or a required value is missing."""


@dataclass(frozen=True)
class PlacementPolicy:
    """Policy v1 for geometry-first horn/woofer placement (D-06)."""

    # --- hard geometry predicates (D-06 table) -------------------------------------
    c_req_mm: float = 3.0
    cone_keepout_radius: str = "woofer_frame_outer_radius"
    cone_keepout_excursion_multiplier: float = 1.5
    port_positions_supported: tuple[str, ...] = ("none", "rear")
    forward_projection_mm: float = 0.0
    support_models_product_eligible: tuple[str, ...] = ("seated_contact", "bracket_modeled")
    com_margin_fraction: float = 0.20
    com_axes: tuple[str, ...] = ("x", "z")
    # A declared contact solid is allowed to touch the horn (contact, not clearance).
    support_solid_gap_mm: float = 0.0
    # --- deterministic coarse-to-fine frontier (WP7a section 2.3) -------------------
    y_w_step_mm: float = 5.0
    dz_coarse_step_mm: float = 10.0
    dy_bisect_tol_mm: float = 0.01
    dz_refine_tol_mm: float = 0.5
    dy_scan_step_mm: float = 0.25
    dy_confirm_offsets_mm: tuple[float, ...] = (0.1, 0.5, 1.0, 5.0)
    rear_margin_mm: float = 0.0
    # --- declared but not used until calibrated (D-06 OPEN) -------------------------
    eps_fidelity: float | None = None
    tiebreak_order: tuple[str, ...] | None = None
    delay_method_id: str | None = None
    # --- freestanding profile (owner 2026-12-14; legacy default is unchanged) -------
    # ``legacy_flush`` keeps the D-06 payload byte-identical (historical digests stay
    # valid).  ``freestanding`` takes finite translation bounds from the caller's
    # existing spec (e.g. AssemblyRanges horn_mounting_offset_z_mm_range); there is
    # no forced mouth flush (mouth_z <= 0) and no forced rear extent inside the
    # cabinet.  ``forward_projection_mm`` / ``rear_margin_mm`` are ignored under
    # the freestanding profile.
    profile: str = "legacy_flush"
    dz_bounds_mm: tuple[float, float] | None = None
    dy_bounds_mm: tuple[float, float] | None = None

    def __post_init__(self) -> None:
        if self.profile not in ("legacy_flush", "freestanding"):
            raise PlacementPolicyError(
                f"profile must be 'legacy_flush' or 'freestanding', got {self.profile!r}")
        if self.profile == "legacy_flush":
            if self.dz_bounds_mm is not None or self.dy_bounds_mm is not None:
                raise PlacementPolicyError(
                    "explicit dz/dy bounds are freestanding-only; the legacy flush "
                    "profile derives them from forward_projection_mm/rear_margin_mm")
        else:
            for name in ("dz_bounds_mm", "dy_bounds_mm"):
                bounds = getattr(self, name)
                if bounds is None:
                    raise PlacementPolicyError(
                        f"freestanding profile requires finite explicit {name} from "
                        "the caller's spec; it is never derived from cabinet depth "
                        "minus horn length")
                lo, hi = (float(bounds[0]), float(bounds[1]))
                if not (math.isfinite(lo) and math.isfinite(hi) and lo < hi):
                    raise PlacementPolicyError(
                        f"freestanding {name} must be finite lo < hi, got {bounds!r}")
        if not (self.c_req_mm > 0.0):
            raise PlacementPolicyError(f"c_req_mm must be > 0, got {self.c_req_mm!r}")
        if not (0.0 <= self.com_margin_fraction < 0.5):
            raise PlacementPolicyError(
                f"com_margin_fraction must be in [0, 0.5), got {self.com_margin_fraction!r}")
        if self.forward_projection_mm < 0.0:
            raise PlacementPolicyError("forward_projection_mm must be >= 0")
        for name in ("y_w_step_mm", "dz_coarse_step_mm", "dy_bisect_tol_mm",
                     "dz_refine_tol_mm", "dy_scan_step_mm"):
            value = getattr(self, name)
            if not (value > 0.0):
                raise PlacementPolicyError(f"{name} must be > 0, got {value!r}")
        if self.profile == "legacy_flush":
            if self.cone_keepout_radius != "woofer_frame_outer_radius":
                raise PlacementPolicyError(
                    "policy v1 supports only the woofer-frame outer-radius cone keep-out; "
                    f"got {self.cone_keepout_radius!r}")
        elif self.cone_keepout_radius not in ("woofer_frame_outer_radius",
                                              "moving_diameter"):
            raise PlacementPolicyError(
                "freestanding cone_keepout_radius must be "
                "'woofer_frame_outer_radius' or 'moving_diameter'; "
                f"got {self.cone_keepout_radius!r}")
        if set(self.com_axes) != {"x", "z"}:
            raise PlacementPolicyError(f"com_axes must be ('x','z'), got {self.com_axes!r}")

    def payload(self) -> dict[str, Any]:
        """Every digest-bearing field; ``None`` is explicit, not omitted.

        The legacy payload is byte-identical to v1 (historical digests/identities
        are preserved); freestanding fields are appended only for that profile.
        """
        payload = {
            "c_req_mm": float(self.c_req_mm),
            "cone_keepout_radius": self.cone_keepout_radius,
            "cone_keepout_excursion_multiplier": float(self.cone_keepout_excursion_multiplier),
            "port_positions_supported": list(self.port_positions_supported),
            "forward_projection_mm": float(self.forward_projection_mm),
            "support_models_product_eligible": list(self.support_models_product_eligible),
            "com_margin_fraction": float(self.com_margin_fraction),
            "com_axes": list(self.com_axes),
            "support_solid_gap_mm": float(self.support_solid_gap_mm),
            "y_w_step_mm": float(self.y_w_step_mm),
            "dz_coarse_step_mm": float(self.dz_coarse_step_mm),
            "dy_bisect_tol_mm": float(self.dy_bisect_tol_mm),
            "dz_refine_tol_mm": float(self.dz_refine_tol_mm),
            "dy_scan_step_mm": float(self.dy_scan_step_mm),
            "dy_confirm_offsets_mm": [float(v) for v in self.dy_confirm_offsets_mm],
            "rear_margin_mm": float(self.rear_margin_mm),
            "eps_fidelity": None if self.eps_fidelity is None else float(self.eps_fidelity),
            "tiebreak_order": None if self.tiebreak_order is None else list(self.tiebreak_order),
            "delay_method_id": self.delay_method_id,
        }
        if self.profile == "freestanding":
            payload.update({
                "profile": self.profile,
                "dz_bounds_mm": [float(v) for v in self.dz_bounds_mm],
                "dy_bounds_mm": [float(v) for v in self.dy_bounds_mm],
                # Front-projection overlap is a diagnostic only (owner 2026-12-14):
                # no percentage shadow limit may refuse a pose.
                "cone_shadow_limit_fraction": None,
                "visual_overlap_is_collision": False,
            })
        return payload

    @property
    def id(self) -> str:
        return FREESTANDING_POLICY_ID if self.profile == "freestanding" \
            else PLACEMENT_POLICY_ID

    def digest(self) -> str:
        return C.domain_sha16("system.placement_policy_v1", self.payload())

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "digest": self.digest(),
                "kind": ("placement_policy_freestanding_v1"
                         if self.profile == "freestanding" else "placement_policy_v1"),
                "values": self.payload()}


DEFAULT_POLICY = PlacementPolicy()


def freestanding_policy(*, dz_bounds_mm: tuple[float, float],
                        dy_bounds_mm: tuple[float, float], c_req_mm: float = 3.0,
                        cone_keepout_radius: str = "moving_diameter") -> PlacementPolicy:
    """Build the owner-2026-12-14 freestanding profile from explicit spec bounds.

    Bounds come from the caller's existing spec (never cabinet-depth-minus-horn
    length, never a larger magic projection number).  The legacy flush fields
    remain in the record for digest completeness but are ignored by the
    freestanding frontier/F2/F4 paths.
    """
    return PlacementPolicy(
        c_req_mm=float(c_req_mm), profile="freestanding",
        dz_bounds_mm=(float(dz_bounds_mm[0]), float(dz_bounds_mm[1])),
        dy_bounds_mm=(float(dy_bounds_mm[0]), float(dy_bounds_mm[1])),
        cone_keepout_radius=cone_keepout_radius)


_TUPLE_FIELDS = ("port_positions_supported", "com_axes",
                 "support_models_product_eligible", "dy_confirm_offsets_mm",
                 "dz_bounds_mm", "dy_bounds_mm")


def policy_from_record(record: Mapping[str, Any]) -> PlacementPolicy:
    """Reconstruct a :class:`PlacementPolicy` from its ``to_dict`` record and
    independently verify id + digest.

    This is the stage-inspector's policy check: a record whose values were
    altered (even with a recomputed outer packet seal) fails here unless the
    declared id/digest were also recomputed from the altered values -- in
    which case the geometry payload/policy identity in the pose no longer
    matches what was originally resolved.  Raises
    :class:`PlacementPolicyError` on any mismatch.
    """
    if not isinstance(record, Mapping):
        raise PlacementPolicyError("placement policy record must be a mapping")
    values = record.get("values")
    if not isinstance(values, Mapping):
        raise PlacementPolicyError("placement policy record lacks a values mapping")
    field_names = {f.name for f in dataclasses.fields(PlacementPolicy)}
    kwargs: dict[str, Any] = {}
    for key, value in values.items():
        if key not in field_names:
            continue  # freestanding diagnostic annotations are not fields
        if key in _TUPLE_FIELDS and value is not None:
            kwargs[key] = tuple(value)
        else:
            kwargs[key] = value
    try:
        policy = PlacementPolicy(**kwargs)
    except (PlacementPolicyError, TypeError, ValueError) as exc:
        raise PlacementPolicyError(f"placement policy record invalid: {exc}") from exc
    if str(record.get("id") or "") != policy.id:
        raise PlacementPolicyError(
            f"placement policy id mismatch: record {record.get('id')!r} "
            f"!= reconstructed {policy.id!r}")
    if str(record.get("digest") or "") != policy.digest():
        raise PlacementPolicyError(
            "placement policy digest mismatch: record values do not hash to "
            f"the declared digest {record.get('digest')!r} "
            f"(reconstructed {policy.digest()!r})")
    return policy


@dataclass(frozen=True)
class PredicateResult:
    """PASS / VIOLATION / UNPROVEN with a witness (R-12)."""

    predicate: str
    status: str
    measured: Mapping[str, Any] = field(default_factory=dict)
    witness: Mapping[str, Any] = field(default_factory=dict)
    detail: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in _STATUSES:
            raise PlacementPolicyError(
                f"{self.predicate}: status must be one of {_STATUSES}, got {self.status!r}")
        if not self.witness:
            raise PlacementPolicyError(f"{self.predicate}: every predicate needs a witness")

    @property
    def ok(self) -> bool:
        return self.status == PASS

    def to_dict(self) -> dict[str, Any]:
        return {"predicate": self.predicate, "status": self.status,
                "measured": dict(self.measured), "witness": dict(self.witness),
                "detail": dict(self.detail)}


@dataclass(frozen=True)
class PlacementCandidateV1:
    """One ``placement_candidate_v1`` row (WP7a section 2.4)."""

    pose_id: str
    placement_policy_id: str
    placement_policy_digest: str
    clearance_method: str
    support_model_id: str
    horn_mesh_sha256: str
    horn_design_hash: str
    cabinet_sha256: str
    driver_geometry_digest: str
    compression_driver_digest: str
    support_geometry_digest: str
    pose: Mapping[str, Any]
    clearance: Mapping[str, Any]
    keepouts: Mapping[str, Any]
    support: Mapping[str, Any]
    predicates: Mapping[str, Any]
    placement_status: str
    refusal_reasons: tuple[str, ...] = ()
    monotone_check: Mapping[str, Any] = field(default_factory=dict)
    frontier_refinement: Mapping[str, Any] = field(default_factory=dict)
    geometry_proxy: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "placement_candidate_v1",
            "pose_id": self.pose_id,
            "placement_policy_id": self.placement_policy_id,
            "placement_policy_digest": self.placement_policy_digest,
            "clearance_method": self.clearance_method,
            "support_model_id": self.support_model_id,
            "horn_mesh_sha256": self.horn_mesh_sha256,
            "horn_design_hash": self.horn_design_hash,
            "cabinet_sha256": self.cabinet_sha256,
            "driver_geometry_digest": self.driver_geometry_digest,
            "compression_driver_digest": self.compression_driver_digest,
            "support_geometry_digest": self.support_geometry_digest,
            "pose": dict(self.pose),
            "clearance": dict(self.clearance),
            "keepouts": dict(self.keepouts),
            "support": dict(self.support),
            "predicates": {k: v.to_dict() if isinstance(v, PredicateResult) else dict(v)
                           for k, v in self.predicates.items()},
            "placement_status": self.placement_status,
            "refusal_reasons": list(self.refusal_reasons),
            "monotone_check": dict(self.monotone_check),
            "frontier_refinement": dict(self.frontier_refinement),
            "geometry_proxy": list(self.geometry_proxy),
        }
