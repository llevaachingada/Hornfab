# Mechanism link verification (Agent A, brief step 4.2)

One line per candidate evidence link of the rulebook table (02 section 2), verified against the
claim file / card / law / evidence record on 2026-12-03. Kept links are the only ones
`evidence_for` attaches; dropped links were removed from `mechanisms.py`, not softened.

| Mechanism | Link | Verdict | Why (<= 15 words) |
|---|---|---|---|
| MECH_WALL_ANGLE_PLANE | KH-006 (claim, support) | DROPPED | v11 CD-term identity claim; says nothing about wall angle. |
| MECH_WALL_ANGLE_PLANE | biradial (family_card, support) | KEPT | Card: flare behaviour and transitions shape coverage. |
| MECH_WALL_ANGLE_PLANE | osse_ath (family_card, support) | KEPT | Card: oblique spherical profile controls the expanding guide. |
| MECH_WALL_ANGLE_PLANE | KH-009 (claim, contrary) | DROPPED | Construction-sign claim; its own Limit disclaims beamwidth. |
| MECH_MOUTH_APERTURE | biradial (family_card, support) | KEPT | Card: coverage depends on complete geometry and aperture. |
| MECH_MOUTH_APERTURE | KH-001 (claim, contrary) | KEPT | Keele relation is empirical and scoped, never a universal gate. |
| MECH_MOUTH_APERTURE | KH-015 (claim, contrary) | KEPT (context) | Size is a soft objective; limits mouth-size actions, not physics. |
| MECH_THROAT_ENTRY | osse_ath (family_card, support) | KEPT | Card principle covers the guide incl. throat-to-flare transition. |
| MECH_THROAT_ENTRY | FAMILY_LAWS section 4 (family_law, support) | KEPT | Throat-coupling locks reshape the throat itself (rho coupling). |
| MECH_THROAT_ENTRY | KH-028 (claim, contrary) | KEPT | Flat-cap entry gain is a source artefact, not a geometry effect. |
| MECH_TERMINATION | osse_ath (family_card, support) | KEPT | Card names mouth morph and freestanding rollback termination. |
| MECH_TERMINATION | experimental_morphs (family_card, support) | KEPT | Card: rolled mouths explore aperture transitions and radiation. |
| MECH_TERMINATION | KH-032 (claim, support) | KEPT | beak_v1 is a mouth-lip re-offset over a resolved parent. |
| MECH_TERMINATION | KH-036 (claim, support) | KEPT | rolled_term_v1 applies a versioned H-only terminal deformation. |
| MECH_TERMINATION | termination overlay README (experiment, contrary) | KEPT | Overlay edits moved outer shell and source patch: confounded comparison. |
| MECH_WAIST_POSITION | KH-042 (claim, support) | KEPT | Late waist is the mechanical driver of 8-16 kHz H miss. |
| MECH_WAIST_POSITION | KH-024 (claim, support) | DROPPED | Realised-width relation; says nothing about waist position. |
| MECH_WAIST_POSITION | KH-043 (claim, contrary) | KEPT (context) | Downstream V window trades V for H; limits the position fix. |
| MECH_WAIST_WIDTH | KH-024 (claim, support) | KEPT | H width falls monotonically with realised waist width. |
| MECH_WAIST_WIDTH | KH-009 (claim, support) | KEPT (context) | Defines the H-inward / V-outward control signs; no beamwidth claim. |
| MECH_WAIST_WIDTH | KH-016 (claim, contrary) | KEPT (context) | H widening trades loading at the 896 Hz bin; one rolled body. |
| MECH_DOWNSTREAM_V_DOSE | KH-043 (claim, support) | KEPT | Downstream V window has a monotone V-for-H dose response. |
| MECH_DOWNSTREAM_V_DOSE | KH-026 (claim, support) | KEPT | V-only entry change moves all planes; odd, near-linear in dV. |
| MECH_DOWNSTREAM_V_DOSE | KH-029 (claim, support) | KEPT | V slowdown is a clean HF lever on one body, body-dependent. |
| MECH_DOWNSTREAM_V_DOSE | KH-027 (claim, contrary) | KEPT (context) | Entry V-anchor cannot restore deep-waist area; motivates downstream term. |
| MECH_CROSS_PLANE_EVENT | KH-025 (claim, support) | KEPT | Narrow-band 9.5-12 kHz event at deep H waist, geometric onset. |
| MECH_CROSS_PLANE_EVENT | KH-026 (claim, support) | KEPT | Cross-plane V-dose coupling creates coupled width excursions. |
| MECH_SOURCE_MODAL_LIMIT | KH-044 (claim, support) | KEPT | (0,1) cut-on 11 620.7 Hz at R = 18 mm, c = 343 m/s. |
| MECH_SOURCE_MODAL_LIMIT | KH-018 (claim, support) | KEPT | Round-exit modal bracket: plane plus (0,n) modes only. |
| MECH_SOURCE_MODAL_LIMIT | KH-017 (claim, support) | KEPT | Uniform-piston source mispredicts real directivity above transition. |
| MECH_FLARE_LOADING | KH-031 (claim, support) | KEPT | Pinch raises 1-2 kHz resistance, costs 2-4 kHz; Track C body. |
| MECH_FLARE_LOADING | KH-031 duplicate contrary (scope note) | DROPPED | Scope enforced by applicability tri-state, not a second item. |
| MECH_FLARE_LOADING | KH-016 (claim, support) | KEPT | Widening blend loses loading at the 896.28 Hz grid bin. |
| MECH_MOUNTING | KH-039 (claim, support) | KEPT | Infinite-baffle mode closes the mouth: capped solves are not baffled horns. |
| MECH_MOUNTING | KH-013 (claim, support) | DROPPED | Radiator taxonomy and linear-BEM limits; not a mounting claim. |
| MECH_NUMERICAL_DISCRETIZATION | KH-014 (claim, support) | KEPT | EPW states a budget; derived ceiling is a mesh statement. |
| MECH_NUMERICAL_DISCRETIZATION | verify-tier agreement (experiment, contrary) | DROPPED | Needs the companion index; not verifiable read-only this session. |

Counts: 31 kept (23 supports, 5 context/limiting, 3 contradicts), 6 dropped. Every kept claim
link was read via `research.literature.load_claims` (44 claims parsed, 2 legacy-label problems,
both about KH-001's pre-vocabulary labels) plus the raw claim files for KH-006, KH-009, KH-013;
cards `typologies/{biradial,osse_ath,experimental_morphs}.md`; `FAMILY_LAWS.md` section 4; and
`docs/evidence/termination_overlay_2026-11-20/README.md`.
