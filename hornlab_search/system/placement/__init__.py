"""Geometry-first horn/woofer placement (WP7a sections 2.3-2.5; close-out Phase 4).

Public surface:

* :mod:`.contract` -- policy v1 record, digest, ``PredicateResult``, ``placement_candidate_v1``;
* :mod:`.feasibility` -- F1-F4 predicates, solids (box / circumscribed prism), support/COM;
* :mod:`.frontier` -- deterministic coarse-to-fine geometry frontier and fixed-pose controls.

No solver, no BEM, no selection and no scalar winner.  The phase estimator and select /
admission entrypoints are later WP7a packages (7a-4/7a-5).
"""
from hornlab_search.system.placement.contract import (
    DEFAULT_POLICY,
    FIXED_POSE_POLICY_ID,
    FREESTANDING_POLICY_ID,
    PASS,
    PLACEMENT_POLICY_ID,
    UNPROVEN,
    VIOLATION,
    PlacementCandidateV1,
    PlacementPolicy,
    PlacementPolicyError,
    PredicateResult,
    freestanding_policy,
    policy_from_record,
)
from hornlab_search.system.placement.feasibility import (
    Cabinet,
    CompressionDriverGeometry,
    DriverGeometry,
    Prism,
    SupportGeometry,
    cone_sweep_prism,
    evaluate_f1,
    evaluate_f2,
    evaluate_f3,
    evaluate_f4,
    mesh_volume_and_centroid,
    prism_surface,
    projected_cone_shadow,
    worst_status,
)
from hornlab_search.system.placement.frontier import (
    FrontierRequest,
    FrontierResult,
    dz_bounds,
    fixed_pose_control,
    max_inradius_mm,
    run_frontier,
)

__all__ = [
    "DEFAULT_POLICY",
    "FIXED_POSE_POLICY_ID",
    "FREESTANDING_POLICY_ID",
    "PASS",
    "PLACEMENT_POLICY_ID",
    "UNPROVEN",
    "VIOLATION",
    "Cabinet",
    "CompressionDriverGeometry",
    "DriverGeometry",
    "FrontierRequest",
    "FrontierResult",
    "PlacementCandidateV1",
    "PlacementPolicy",
    "PlacementPolicyError",
    "PredicateResult",
    "Prism",
    "SupportGeometry",
    "cone_sweep_prism",
    "dz_bounds",
    "evaluate_f1",
    "evaluate_f2",
    "evaluate_f3",
    "evaluate_f4",
    "fixed_pose_control",
    "freestanding_policy",
    "policy_from_record",
    "max_inradius_mm",
    "mesh_volume_and_centroid",
    "prism_surface",
    "projected_cone_shadow",
    "run_frontier",
    "worst_status",
]
