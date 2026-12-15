"""Read-only component library and compact-enclosure helpers for HornFab (2026-12-14).

The package is additive and never imported by the search, solver, scoring, campaign or GUI path.
It joins the **production** driver catalogs to dated economics/mechanics companion data and adds a
bounded CPU comparison for compact 80 Hz-supported two-way mains.

Modules:
    companions - ``hornfab_component_economics_v1`` / ``..._mechanical_v1`` strict loaders
    library    - joined immutable ``ComponentRecord`` view over production + extension records
    selection  - deterministic filters and Pareto reporting with explicit unknowns
    enclosure  - bounded vented/sealed NET-volume comparison on the production lumped model
"""
from .companions import (  # noqa: F401
    AVAILABILITY,
    DEFAULT_ECONOMICS_PATH,
    DEFAULT_MECHANICAL_PATH,
    ECONOMICS_SCHEMA,
    MECHANICAL_SCHEMA,
    PRICE_EVIDENCE,
    PRICE_TIERS,
    CompanionDataError,
    EconomicsRecord,
    MechanicalRecord,
    load_economics,
    load_mechanical,
    price_tier,
)
from .library import (  # noqa: F401
    CATALOG_EXTENSION_ROOT,
    COMPONENT_KINDS,
    COMPRESSION_EVIDENCE_ITEMS,
    WOOFER_EVIDENCE_ITEMS,
    CabinetGeometry,
    CalibrationStatus,
    ComponentLibrary,
    ComponentLibraryError,
    ComponentRecord,
    EvidenceReport,
    LowFrequencyAlignment,
    MechanicalInterface,
    SimulationSource,
    load_component_library,
    load_compression_library,
    load_woofer_library,
)
from .selection import (  # noqa: F401
    AXES,
    Exclusion,
    FilterSpec,
    Objective,
    ParetoResult,
    SelectionResult,
    axis_value,
    filter_components,
    pareto_front,
)
from .enclosure import (  # noqa: F401
    MAIN_SPEAKER_ASSUMPTIONS,
    SIZE_BANDS_NET_L,
    CompactAlignmentMetrics,
    CompactEnclosureSpec,
    CompactStudy,
    alignment_from_metrics,
    analyze_sealed,
    analyze_vented,
    compare_compact,
    sealed_alternatives,
    spec_for_size,
    vented_alternatives,
)
