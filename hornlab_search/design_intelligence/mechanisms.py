"""Agent A: symptom -> candidate mechanism table (di-rules-v1).

The table is the frozen rulebook table (docs/plan/design_intelligence_2026-12-02/02_SCIENCE_RULEBOOK.md
section 2), encoded verbatim as data. ``candidate_support`` / ``candidate_contrary`` are CANDIDATE
links taken from that table; each one still has to be verified against the claim file or card before
it is attached as evidence (brief step 4). Until verification a hypothesis carries NO evidence items
and ``applicability`` stays ``unknown`` - never a guess, never a likelihood.

Matching rules (rulebook section 2):
- A mechanism appears only if its typical symptom matches the finding code and position.
- Every hypothesis list also carries ``MECH_UNKNOWN``; HF findings on a screen-tier horn also carry
  ``MECH_NUMERICAL_DISCRETIZATION`` (both attached by ``diagnose``, which knows the tier, the goal
  band and the source-limit context; see ``diagnose._hypotheses``).
- ``MECH_SOURCE_MODAL_LIMIT`` is attached by ``diagnose`` when the SOURCE_MODE_LIMIT condition holds
  (finding band reaches >= 0.9 x f_c) - the table row's trigger is the caveat, not a code.
- Hypotheses are never ranked by likelihood: order is applies, unknown, does_not_apply; inside a
  group by reviewed-supporting-item count, then id (with no evidence yet: plain id order).
"""

from __future__ import annotations

# Position vocabulary is the finding ``position`` vocabulary (01 section 4.3).
_POSITIONS = ("band_bottom", "band_top", "whole_band", "interior")
_ANY = None  # no position restriction

#: Observed findings with these codes are method notes / trade-offs (rulebook R-BASIS, R-SIZE):
#: they never make the report findings_present and never drive an intervention. Shared here so
#: diagnose, recommend and evidence read one tuple.
NOT_COUNTED_CODES = ("WIDTH_BASIS_DIVERGENCE", "SIZE_OVER_ENVELOPE")

_COV_CODES = ("COV_H_NARROW", "COV_H_WIDE", "COV_V_NARROW", "COV_V_WIDE")
_COV_H = ("COV_H_NARROW", "COV_H_WIDE")
_COV_V = ("COV_V_NARROW", "COV_V_WIDE")
_COV_NARROW = ("COV_H_NARROW", "COV_V_NARROW")
_COV_WIDE = ("COV_H_WIDE", "COV_V_WIDE")
_LOBES = ("LOBE_DETACHED_H", "LOBE_DETACHED_V")

MECHANISMS: tuple[dict, ...] = (    {
        "id": "MECH_WALL_ANGLE_PLANE",
        "label": "Wall angle in a plane",
        "kind": "geometry",
        "symptoms": [(_COV_CODES, ("interior", "band_top", "whole_band"))],
        "families": ("OSSE", "R-OSSE", "BIRADIAL", "FREEFORM", "CD_BACKBONE"),
        "roles": ("wall_angle_h", "wall_angle_v", "wall_angle_diag"),
        # KH-006 dropped at verification: it is the v11 CD-term identity claim, not wall angle.
        "candidate_support": ({"ref": "biradial", "kind": "family_card", "stance": "supports"},
                              {"ref": "osse_ath", "kind": "family_card", "stance": "supports"}),
        "candidate_contrary": (),
    },
    {
        "id": "MECH_MOUTH_APERTURE",
        "label": "Mouth aperture against wavelength",
        "kind": "geometry",
        "symptoms": [(_COV_WIDE, ("band_bottom",)), (_COV_NARROW, ("interior",))],
        "families": ("BIRADIAL", "OSSE", "R-OSSE"),
        "roles": ("mouth_width", "mouth_height", "depth", "wall_angle_h", "wall_angle_v"),
        "candidate_support": ({"ref": "biradial", "kind": "family_card", "stance": "supports"},),
        # KH-001 kept (contradicts: the Keele relation is scoped, not a universal limit);
        # KH-015 kept (context: product size is a soft objective for new v11+ searches).
        "candidate_contrary": ({"ref": "KH-001", "kind": "claim", "stance": "contradicts"},
                               {"ref": "KH-015", "kind": "claim", "stance": "context"}),
    },
    {
        "id": "MECH_THROAT_ENTRY",
        "label": "Throat entry angle and rounding",
        "kind": "geometry",
        "symptoms": [(_COV_NARROW, ("band_top", "interior"))],
        "families": ("OSSE", "R-OSSE", "ATH", "FREEFORM"),
        "roles": ("throat_entry_angle", "throat_radius", "flare_shape"),
        "candidate_support": ({"ref": "osse_ath", "kind": "family_card", "stance": "supports"},
                              {"ref": "FAMILY_LAWS_section_4", "kind": "family_law",
                               "stance": "supports"}),
        # KH-028 kept (contradicts: the flat-cap entry gain is a source artefact, not geometry).
        "candidate_contrary": ({"ref": "KH-028", "kind": "claim", "stance": "contradicts"},),
    },
    {
        "id": "MECH_TERMINATION",
        "label": "Mouth termination and lip curvature",
        "kind": "geometry",
        "symptoms": [(_LOBES + ("REZ_RIPPLE",), _ANY), (_COV_CODES, ("interior",))],
        "families": ("OSSE", "R-OSSE", "ATH", "ROLLED", "RIM_BEAK"),
        "roles": ("termination_rollback", "lip_radius", "beak_projection"),
        "candidate_support": ({"ref": "osse_ath", "kind": "family_card", "stance": "supports"},
                              {"ref": "experimental_morphs", "kind": "family_card",
                               "stance": "supports"},
                              {"ref": "KH-032", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-036", "kind": "claim", "stance": "supports"}),
        # termination-overlay negative control kept (contradicts: edits moved the outer shell and
        # the source patch, so a lip-only acoustic comparison is confounded).
        "candidate_contrary": ({"ref": "docs/evidence/termination_overlay_2026-11-20/README.md",
                                "kind": "experiment", "stance": "contradicts"},),
    },
    {
        "id": "MECH_WAIST_POSITION",
        "label": "Waist position along the throat",
        "kind": "geometry",
        "symptoms": [(_COV_H, ("band_top",))],
        "families": ("DIRECTIONAL_THROAT_V4", "DIRECTIONAL_THROAT_V5", "DIRECTIONAL_SCULPT"),
        "roles": ("waist_position",),
        # KH-024 dropped at verification: it is the waist-WIDTH relation, not position.
        "candidate_support": ({"ref": "KH-042", "kind": "claim", "stance": "supports"},),
        "candidate_contrary": ({"ref": "KH-043", "kind": "claim", "stance": "context"},),
    },
    {
        "id": "MECH_WAIST_WIDTH",
        "label": "Realised waist width",
        "kind": "geometry",
        "symptoms": [(_COV_H, ("band_top",))],
        "families": ("DIRECTIONAL_THROAT", "PINCH_HOSTS"),
        "roles": ("waist_depth_h", "waist_depth_v"),
        # KH-009 kept as context: construction/sign of the two controls; its own Limit section
        # disclaims any beamwidth consequence.
        "candidate_support": ({"ref": "KH-024", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-009", "kind": "claim", "stance": "context"}),
        # KH-016 kept as context: H widening carries a loading trade (one rolled body, narrow scope).
        "candidate_contrary": ({"ref": "KH-016", "kind": "claim", "stance": "context"},),
    },
    {
        "id": "MECH_DOWNSTREAM_V_DOSE",
        "label": "Downstream V timing trades V for H",
        "kind": "geometry",
        "symptoms": [(_COV_V, ("band_top",)), (_COV_H, ("band_top",))],
        "families": ("DIRECTIONAL_THROAT_V5",),
        "roles": ("v_timing", "waist_depth_v"),
        "candidate_support": ({"ref": "KH-043", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-026", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-029", "kind": "claim", "stance": "supports"}),
        # KH-027 kept as context: the entry V-anchor cannot restore deep-waist area, which
        # motivates (and limits) the downstream V term.
        "candidate_contrary": ({"ref": "KH-027", "kind": "claim", "stance": "context"},),
    },
    {
        "id": "MECH_CROSS_PLANE_EVENT",
        "label": "Modal or cross-plane event",
        "kind": "geometry",
        # single-octave interior episodes 9-12 kHz (rulebook row, verbatim bounds)
        "symptoms": [(_COV_CODES, ("interior",))],
        "band_overlap_hz": (9000.0, 12000.0),
        "max_octave_span": 1.0,
        "families": ("DIRECTIONAL_THROAT", "DEEP_H_WAISTS"),
        "roles": ("waist_depth_h", "section_shape"),
        "candidate_support": ({"ref": "KH-025", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-026", "kind": "claim", "stance": "supports"}),
        "candidate_contrary": (),
    },
    {
        "id": "MECH_SOURCE_MODAL_LIMIT",
        "label": "Ideal-source (0,1) radial mode above cut-on",
        "kind": "setup",
        # attached by diagnose when the finding band reaches >= 0.9 x f_c (KH-044)
        "symptoms": [],
        "families": ("ALL_WITH_AXISYMMETRIC_UNIFORM_CAP",),
        "roles": (),
        "candidate_support": ({"ref": "KH-044", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-018", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-017", "kind": "claim", "stance": "supports"}),
        "candidate_contrary": (),
    },
    {
        "id": "MECH_FLARE_LOADING",
        "label": "Early flare rate and mouth area (loading onset)",
        "kind": "geometry",
        "symptoms": [(("LOAD_DEFICIT", "LOAD_ONSET_LATE"), _ANY)],
        "families": ("ANY_WITH_STORED_REZ",),
        "roles": ("flare_shape", "throat_radius", "depth", "waist_depth_h", "waist_depth_v"),
        "candidate_support": ({"ref": "KH-031", "kind": "claim", "stance": "supports"},
                              {"ref": "KH-016", "kind": "claim", "stance": "supports"}),
        # KH-031's pinch-hosts-only scope is enforced by the applicability tri-state, not by a
        # duplicate contrary item (dropped at verification).
        "candidate_contrary": (),
    },
    {
        "id": "MECH_MOUNTING",
        "label": "Mounting (freestanding versus baffled)",
        "kind": "setup",
        "symptoms": [(_COV_WIDE, ("band_bottom",)), (_LOBES, _ANY)],
        "families": ("ANY",),
        "roles": (),
        # KH-013 dropped at verification: it is the radiator-taxonomy claim, not a mounting one.
        "candidate_support": ({"ref": "KH-039", "kind": "claim", "stance": "supports"},),
        "candidate_contrary": (),
    },
    {
        "id": "MECH_NUMERICAL_DISCRETIZATION",
        "label": "Mesh element size at screen fidelity",
        "kind": "numerical",
        # attached by diagnose for HF findings on a screen-tier horn (rulebook section 2)
        "symptoms": [],
        "families": ("ANY",),
        "roles": (),
        "candidate_support": ({"ref": "KH-014", "kind": "claim", "stance": "supports"},),
        # the verify-tier-agreement contrary needs the companion index (not built this session):
        # dropped at verification, recorded in mechanisms_verification.md.
        "candidate_contrary": (),
    },
    {
        "id": "MECH_UNKNOWN",
        "label": "No mechanism has applicable evidence",
        "kind": "unknown",
        "symptoms": [],  # always attached
        "families": ("ANY",),
        "roles": (),
        "candidate_support": (),
        "candidate_contrary": (),
    },
)

_BY_ID: dict[str, dict] = {m["id"]: m for m in MECHANISMS}

_REQUIRED_TO_TEST = {
    "geometry": ("same-route control", "same source bracket", "verify-fidelity repeat"),
    "setup": ("same-route control", "same source bracket"),
    "numerical": ("verify-fidelity repeat",),
    "unknown": ("collect the missing arrays first",),
}

#: Fallback alternatives recorded on a geometry/setup hypothesis (the frozen example's list).
_ALTERNATIVES = ("MECH_NUMERICAL_DISCRETIZATION", "MECH_UNKNOWN")


def get(mechanism_id: str) -> dict:
    """One table entry by id; KeyError for an unknown id (a programming error, not user input)."""
    return _BY_ID[mechanism_id]


def _span_hz(finding: dict) -> tuple[float, float]:
    band = finding.get("band_hz") or [None, None]
    lo = band[0] if isinstance(band[0], (int, float)) else None
    hi = band[1] if isinstance(band[1], (int, float)) else None
    return lo, hi


def _overlap(a_lo, a_hi, b_lo, b_hi) -> bool:
    return a_lo is not None and a_hi is not None and b_lo is not None and b_hi is not None \
        and a_lo <= b_hi and b_lo <= a_hi


def _matches(entry: dict, finding: dict) -> bool:
    code = finding.get("code")
    position = finding.get("position")
    band_lo, band_hi = _span_hz(finding)
    measure = finding.get("measure") or {}
    for codes, positions in entry["symptoms"]:
        if code not in codes:
            continue
        if positions is not None and position not in positions:
            continue
        overlap = entry.get("band_overlap_hz")
        if overlap is not None:
            if not _overlap(band_lo, band_hi, overlap[0], overlap[1]):
                continue
            max_span = entry.get("max_octave_span")
            span = measure.get("octave_span")
            if max_span is not None and (span is None or span > max_span + 1e-9):
                continue
        return True
    return False


def mechanisms_for(finding: dict) -> list[str]:
    """Candidate mechanism ids for one finding, per the rulebook's symptom matching.

    Does NOT include the context-attached mechanisms (``MECH_NUMERICAL_DISCRETIZATION`` for
    screen-tier HF findings, ``MECH_SOURCE_MODAL_LIMIT`` for the source-limit condition) or the
    always-present ``MECH_UNKNOWN``; ``diagnose._hypotheses`` adds those.
    """
    return [m["id"] for m in MECHANISMS if m["symptoms"] and _matches(m, finding)]


def hypothesis(mechanism_id: str) -> dict:
    """One hypothesis dict for a matched mechanism, BEFORE evidence retrieval (brief step 4).

    ``applicability`` is ``unknown`` with an explicit reason and ``evidence`` is empty: the
    candidate links in the table are unverified candidates, and the rulebook forbids upgrading
    unknown to applies without a verified evidence item.
    """
    entry = _BY_ID[mechanism_id]
    return {
        "mechanism_id": mechanism_id,
        "label": entry["label"],
        "kind": "proposed_mechanism",
        "applicability": "unknown",
        "applicability_reason": "no verified evidence item yet (evidence retrieval pending)",
        "evidence": [],
        "contrary": [],
        "alternatives": list(_ALTERNATIVES) if entry["kind"] in ("geometry", "setup") else [],
        "required_to_test": list(_REQUIRED_TO_TEST[entry["kind"]]),
    }
