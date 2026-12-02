# HF16K throat mechanisms program - START HERE (2026-12-01)

Owner mission: extend controlled directivity toward 16 kHz (smooth ~80 x 50 deg; progressive H targets ~75 @ 10 kHz,
~70 @ 12.7 kHz, ~65 @ 16 kHz) on a diverse cohort of our strongest horns via three distinct mechanisms - (1)
source-wavefront sensitivity, (2) continuous quadratic-style throat transformation, (3) controlled throat diffraction -
without giving up midband directivity or loading. **Excluded:** external shaping plugs, phase plugs, annular inserts,
multichannel passages, other compression-driver sizes, and mouth-termination research (separate workstream).
A round ~36 mm driver attachment is retained; since the 2026-12-01 owner amendment the HF1440 is a *reference*, not the
universal driver - exit tangent, adaptation throat and source cap become versioned interface variables (`05_...` sec. 5),
and the 700 Hz HF1440 task stays separate from 800-1000 Hz alternative-driver tasks. Production V11 / historical score identities are untouched; all
runs here are report-only diagnostics ("J NOT comparable").

**Continuing this work? Read `08_SENIOR_CYCLE_CHECKPOINT_2026-12-01.md` FIRST** (senior decisions D-1/Q2/Q3,
WP0 bracket replay + corrections, WP1 loading, WP2 kernel spec, WP3 pre-registration). The results table, run
identities, exact commands and pitfalls stay in `07_HANDOFF_2026-12-01_PM.md`. Then `05_SENIOR_PLAN_...md` sec. 8 (senior direction 2026-12-01 15:54:
80x50 to 16 kHz, 400x340x300 box, shape rules are diagnostics, Tracks A-D concurrent). `04_HANDOFF` is history.

## Files
| file | content | status |
|---|---|---|
| `01_RESEARCH_RECONCILIATION.md` | WP0: source table, driver-exit facts (Makarski/Behler), Psi01 cut-on table, QT construction, diffraction risks, corrections | done |
| `02_COHORT_MANIFEST.md` | WP1: frozen cohort, HF S0 control configs, dofs, meridians, incomparability flags | see handoff sec. 4 |
| `03_WP4_CONTROLLED_DIFFRACTION_DESIGN.md` | WP4: area-preserving H slot family design + aperture estimate | design only |
| `04_HANDOFF_2026-12-01.md` | program state, findings, run identities | history (superseded by 07) |
| `05_SENIOR_PLAN_DIRECTIONAL_CONSTRUCTION_AND_DRIVER_INTERFACE.md` | governing plan (sec. 8 = senior direction + execution log) | current |
| `06_PRIMARY_REFERENCES.md` | local-first reference reading: BLD conflict resolved, a0 convention, R-OSSE rev7, gaps | current |
| `07_HANDOFF_2026-12-01_PM.md` | results table, run identities, commands, pitfalls | current (results) |
| `08_SENIOR_CYCLE_CHECKPOINT_2026-12-01.md` | **START HERE**: senior decisions, WP0/WP1 results, WP2 spec, WP3 pre-registration | current |
| `sources/` | owner-supplied PDFs (Makarski thesis, AES 6097, AES 6188) | **gitignored - repo is PUBLIC, never commit** |

Evidence: `docs/evidence/hf16k_src_2026-12-01/` (WP2a), `docs/evidence/hf16k_entry_2026-12-01/` (WP3 batches 2-3, sign test),
`docs/evidence/hf16k_trackb_feasibility_2026-12-01/` (Track B CPU map), `docs/evidence/hf16k_trackb_screen_2026-12-01/` (Track B screens 1-2),
`docs/evidence/hf16k_section_diag_law_2026-12-01/` (V5gd, constant-z revisit of the 32 FAV-001 refusals, X-section acoustics),
`docs/evidence/hf16k_trackA_2026-12-01/` (V-entry dose/support, FAV-001 V5gd screen), `docs/evidence/hf16k_trackC_2026-12-01/`
(flare-onset delay + native pinch: the lead lineage, rounds b1-b3), `docs/evidence/hf16k_trackD_2026-12-01/` (entry tangent
F1/F2, closed), `docs/evidence/hf16k_symplane_mesh_2026-12-01/` (symmetry-plane mesh failures), `docs/evidence/hf16k_fb_dense_2026-12-01/`
(full-band 300-8000 Hz dense midband/loading check), `docs/evidence/hf16k_wp0_bracket_2026-12-01/` (bracket replay, identity audit),
`docs/evidence/hf16k_wp1_loading_2026-12-01/` (driver-coupled loading scenarios), `docs/evidence/hf16k_wp2_v4_kernel_2026-12-01/`
(v4 kernel, policies, D-1 vs clearance), `docs/evidence/hf16k_wp3_v4_2026-12-01/` (WP3 bounded solves), `docs/evidence/hf16k_wp4_radial_basis_2026-12-02/`
(radial modal basis, 11.62 kHz cut-on, angular-mode blocker).
Configs: `examples/typologies/hf16k_{trackA,trackb,trackC,trackD}_2026-12-01/`.
Claims: KH-017 (driver exit not a piston above its transition), KH-018 (Psi01 bracket for the 36 mm exit), KH-019
(US6059069 construction; correction of the "JBL / phase-plug" attribution), KH-020..023 (BLD a0 convention, CAD contraction,
r0 12.7 vs 18, pinch continuation), KH-024..029 (realised waist width sets 12.7-16 kHz H; waist cross-plane event;
V-rate cross-plane coupling; scalar V a0 cannot area-coordinate; KH-028 flat-cap entry-tangent artefact; KH-029 V-slowing
authority is body-dependent). Concepts: `opposite_plane_opening_rate`, `waist_cross_plane_event`.

## Sources (registered in `docs/knowledge/sources.yaml`)
| id | work | access |
|---|---|---|
| SRC-MAKARSKI-61507 | Makarski, *Tools for the Professional Development of Horn Loudspeakers*, RWTH Aachen diss., exam 2006 (Logos 2006) | relevant_sections_read (pp. 35-40, 51, 118-123) |
| SRC-AES-12743 | Behler & Makarski, *On the Velocity Distribution at the Interface of Horn Driver and Horn*, AES 116th Conv. Paper 6097 (2004) | full_text_read |
| SRC-AES-12845 | Makarski, *Do Higher Order Modes at the Horn Driver's Mouth Contribute to the Sound Field...?*, AES 117th Conv. Paper 6188 (2004) | full_text_read |
| SRC-HUGHES-US6059069A | Hughes / Peavey, *Loudspeaker waveguide design* (QT) | relevant_sections_read (Eq. images not read) |
(elib-id to paper mapping is inferred from the owner's links + uploads.)
