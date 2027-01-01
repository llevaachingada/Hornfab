# Family map: every horn type in the code, and what to read first

Find the type you are about to touch, read its card and source, then [FAMILY_LAWS.md](FAMILY_LAWS.md) for joint limits.
This page is an index. It proves nothing about acoustics, and a card for a group does not mean every member was tested.
`tests/test_family_map.py` fails if a registered type is missing here.

## Working on a horn type

| I want to… | Do this, in order |
|---|---|
| Understand a type | this map → its card → its source. Use `hornlab-acoustic-grounding`; add `hornlab-research-routing` if sources disagree |
| Change knob values or bounds | card + [FAMILY_LAWS.md](FAMILY_LAWS.md) → `hornlab-shape-check` → `hornlab-search-economy` |
| Add a shape feature to a type | check the source for **settled negatives** first → `hornlab-typology-research` → `hornlab-generator-family` (new module, never edit the old one) → `hornlab-shape-check` |
| Create a new type | `hornlab-typology-research` (dossier or citation) → `hornlab-generator-family` → register → add its row here, its card entry and its laws in the same change |
| Choose which knobs to search | [lean parameters](typologies/lean_parameters.md): what each knob does, from 1,873 solved horns; limits are score costs, not refusals |
| Design a wide 80 x 50-60 horn | [design rules from solved horns](typologies/wide_horn_design_rules.md): working mouth, top and bottom lead, side flare |
| Change a throat, or make a hybrid | [throat constriction guide](typologies/throat_constriction.md) → [geometry log](GEOMETRY_LOG.md) (what was tried, what happened) → shape checks and renders → **add your own log entry**, and update it when the solve returns |
| Improve a solved horn of any type | [adjoint method](ADJOINT_METHOD.md): decision tree first. It keeps the type and moves the whole wall a few millimetres |
| Choose search seeds | `hornlab-archive-selection`; score alone is not a reason |

**OpenCode:** `horn-geometry` builds, `horn-research` finds sources, `horn-verifier` checks. **Claude Code:** agents with the same names in `.claude/agents/`.

## Registered types

Source of truth: `hornlab_search/design/generators/family_registry.py`. Almost all are our own hypothesis shapes; do not give them a published name.

| Type (`rows.type`) | Card | What it is | Read next |
|---|---|---|---|
| `sculpted_rosse_meridians_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | measured FAV-008/010 bodies; sweep, diagonal and scale only | [checkpoint](../evidence/sculpted_meridians_2026-11-20/README.md) |
| `sculpted_rosse_dir_v2` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v1 body with separate size, angle, flare, lip controls | module docstring |
| `sculpted_rosse_dir_v2f` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v2 plus mouth-finish controls (setback, projection, roundover) | module docstring |
| `sculpted_rosse_dir_v2p` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v2 with separate H and V lip radius and shift; the main Home body | [portfolio §2.1](../research/typologies/freeform_hybrid_portfolio_2026-12-11.md) |
| `sculpted_rosse_dir_v2p_throat_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | frozen v2p + H-only throat waist | [evidence](../evidence/v04_hthroat_2026-12-01/README.md) |
| `sculpted_rosse_dir_v2p_midbody_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | frozen v2p + one H mid-body bulge. **Settled negative** for the 1.26-1.6 kHz dip | [evidence](../evidence/midbody_2026-12-01/README.md) |
| `sculpted_rosse_dir_v2p_entry_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | frozen v2p + per-plane entry wall angle | [evidence](../evidence/hf16k_entry_2026-12-01/README.md) |
| `sculpted_rosse_dir_v2p_wall_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v2p body + smooth H/V wall corrections, searched together | [G4 prereg](../evidence/campaign_rev6_2026-12-12/science/G4_PREREG.md) |
| `sculpted_rosse_throat_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | FAV-008 body + H waist law | module docstring |
| `fav008_roll_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | FAV-008 compact rollover | [freeform portfolio §8.4](../research/typologies/freeform_hybrid_portfolio_2026-12-11.md) |
| `fav008_roll_v2` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v1 law with wider entry/exit caps | [six-hour night](../evidence/sixh_night_2026-12-02/README.md) |
| `fav008_roll_v3` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v2 with lower V-return radius and H join depth | [evidence](../evidence/fav008_v3_2026-12-03) |
| `fav008_roll_v4` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | v2 law with H/V return radius, wrap, wall angle, entry/exit, exponent and mouth axes opened; hard 500 mm width admission | [card §v4](typologies/sculpted_rosse_crowe.md#fav008-roll-v4-2026-12-12-provisional-construction-lane) |
| `crowe_hv_area_aspect_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | forward area/aspect law, no returned lip | [V2A addendum](../research/typologies/CROWE_V2A_THROAT_TRANSITION_ADDENDUM_2026-11-16.md) |
| `directional_parent_v1` | [directional sculpt](typologies/directional_sculpt_rx.md) | undeformed parent; matched control, no knobs | [program state](../research/typologies/rx_freestanding_2026-11-28/13_PROGRAM_STATE_2026-11-30.md) |
| `directional_parent_v4` | [directional sculpt](typologies/directional_sculpt_rx.md) | parent for the v4 downstream construction | [HF16K](../research/typologies/hf16k_throat_mechanisms_2026-12-01/02_COHORT_MANIFEST.md) |
| `directional_throat_v1` | [directional sculpt](typologies/directional_sculpt_rx.md) | first throat overlay | [RX start](../research/typologies/rx_freestanding_2026-11-28/START_HERE.md) |
| `directional_throat_v2` | [directional sculpt](typologies/directional_sculpt_rx.md) | overlay v2; V arms are study-only | [RX start](../research/typologies/rx_freestanding_2026-11-28/START_HERE.md) |
| `directional_throat_v3` | [directional sculpt](typologies/directional_sculpt_rx.md) | rounded-crest overlay | [V3](../research/typologies/rx_freestanding_2026-11-28/08_ROUNDED_CREST_V3_2026-11-30.md) |
| `directional_throat_v4` | [directional sculpt](typologies/directional_sculpt_rx.md) | finite-arc overlay; the only family with the closed-surface BO route | [V4](../research/typologies/rx_freestanding_2026-11-28/10_FINITE_ARC_V4_2026-11-30.md) |
| `directional_throat_v5` | [directional sculpt](typologies/directional_sculpt_rx.md) | true-waist throat | [V5](../research/typologies/rx_freestanding_2026-11-28/12_TRUE_WAIST_V5_2026-11-30.md) |
| `directional_throat_v5g` | [directional sculpt](typologies/directional_sculpt_rx.md) | V5 waist on any quarter rows parent | [V5](../research/typologies/rx_freestanding_2026-11-28/12_TRUE_WAIST_V5_2026-11-30.md) |
| `directional_throat_v5gd` | [directional sculpt](typologies/directional_sculpt_rx.md) | V5g with shape guards as diagnostics | [V5](../research/typologies/rx_freestanding_2026-11-28/12_TRUE_WAIST_V5_2026-11-30.md) |
| `rolled_family_rect_v1` | [rolled](typologies/rolled.md) | rolled rectangular mouth | [rolled master research](../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md) |
| `rolled_family_section_v1` | [rolled](typologies/rolled.md) | rolled section study | [rolled master research](../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md) |
| `rolled_family_rect_cd_v1` | [rolled](typologies/rolled.md) | rolled rectangle + CD wall-angle law | [wall-angle research](../research/typologies/ROLLED_CD_WALL_ANGLE_RESEARCH_2026-11-20.md) |
| `rolled_family_rect_v2` | [rolled](typologies/rolled.md) | v2 signed H/V radial relief, independent H/V terminal returns and depth | [geometry evidence](../evidence/geom_review_2026-12-12/GEOMETRY_EVIDENCE.md) |
| `rolled_family_section_v3` | [rolled](typologies/rolled.md) | v3 ES600-drawing swept panels + diagonal throat overlay | [geometry evidence](../evidence/geom_review_2026-12-12/GEOMETRY_EVIDENCE.md) |
| `rolled_family_rect_pinch_v1` | [rolled](typologies/rolled.md) | v5d true-waist H pinch over a rolled-rect v2 parent | [geometry evidence](../evidence/geom_review_2026-12-12/GEOMETRY_EVIDENCE.md) |
| `rolled_family_rect_term_v1` | [rolled](typologies/rolled.md) | H-only terminal roll onset and return | [rolled master research](../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md) |
| `rolled_family_rect_bb_v1` | [CD backbone](typologies/cd_backbone.md) | rolled CD parent + backbone under a returned lip | [backbone research](../research/typologies/RETURNED_LIP_CD_BACKBONE_RESEARCH_2026-11-25.md) |
| `klangfilm_lame_hv_bb_v1` | [CD backbone](typologies/cd_backbone.md) | Klangfilm parent + backbone | [backbone research](../research/typologies/RETURNED_LIP_CD_BACKBONE_RESEARCH_2026-11-25.md) |
| `rows_bb_v1` | [CD backbone](typologies/cd_backbone.md) | backbone over a Le Cleac'h / Iwata / Salmon parent; a CD hybrid, not the parent type | [variants](../evidence/cd_variants_2026-11-25) |
| `beak_v1` | [rim beak](typologies/rim_beak.md) | pulled-back or pushed-forward mouth rim | [ridge and beak](../research/typologies/FAV_SIDEWALL_RIDGE_BEAK_2026-11-28.md) |
| `klangfilm_lame_v1` | [Klangfilm](typologies/klangfilm_lame.md) | legacy Klangfilm-Lamé | [handoff](../research/typologies/KLANGFILM_ELLIPSE_HANDOFF_2026-11-16.md) |
| `klangfilm_lame_hv_cd` | [Klangfilm](typologies/klangfilm_lame.md) | H/V throat core, phase A | [dual Lamé](../research/typologies/DUAL_LAME_INTEGRATION_2026-11-16.md) |
| `klangfilm_lame_hv_core` | [Klangfilm](typologies/klangfilm_lame.md) | monotone H/V slope core, phase B | [contract](contracts/klangfilm_lame_hv.md) |
| `keele_sweep_v1` | [biradial](typologies/biradial.md) | Keele/JBL sweep construction. Not the same as `biradial` | [identity register](typologies/BIRADIAL_IDENTITY_2026-12-12.md) |
| `canonical_record_v2` | [record route](typologies/experimental_morphs.md) | replays a stored point body; optional `row_span: "half"` (x >= 0, phi -90..+90, quadrants "14", span-bearing digest) was added 2026-12-14; quarter bytes/digest unchanged; not a shape law and has no knobs | module docstring |
| `record_handles_v1` | [record route](typologies/experimental_morphs.md) | any finished quarter horn as a point grid plus 12 spline handles in mm (4 places along the wall x H / 45 / V, normal to the wall, driver ring and lip fixed); zero = host bit for bit | [plan and ledger](../evidence/spline_handles_2026-12-26/README.md) |
| `record_handles_lip_v1` | [record route](typologies/experimental_morphs.md) | `record_handles_v1` plus 3 knobs that move the front edge along the axis (H, 45, V; width kept, driver ring and entry angle fixed); zero = host bit for bit | [ledger L22](../evidence/spline_handles_2026-12-26/LEDGER.md) |
| `record_handles_corner_v1` | [record route](typologies/experimental_morphs.md) | 21 handles on any finished quarter horn: five places x side / corner / top along the normals, mouth edge forward / back and in / out; the diagonal follows the corner (`rows.corner_deg`); 1 unit = 1 real mm; zero = host bit for bit | [line guide](typologies/handle_lines_guide.md), [ledger L29](../evidence/spline_handles_2026-12-26/LEDGER.md) |

`lecleach_swept_hv.py` is also in the registry lists, but its own docstring says it is an experimental kernel and not a solver-ready generator. See [Le Cleac'h / Iwata](typologies/lecleach_iwata.md).

## Point-grid types inside `grid.py` (`ROWS_TYPES`)

| Type | Card |
|---|---|
| `osse_rollback` | [favL / osse_rollback](typologies/favl_canonical.md) |
| `lecleach`, `lecleach_ar`, `lecleach_asym`, `lecleach_mod`, `iwata_ar` | [Le Cleac'h / Iwata](typologies/lecleach_iwata.md) |
| `salmon_elliptical`, `salmon_axisym` | [Salmon](typologies/salmon.md) |
| `toroidal_rollback` | [experimental morphs](typologies/experimental_morphs.md) |

## Native and profile types

| Type | Card |
|---|---|
| OSSE, R-OSSE, ATH, `rosse_rect` | [OSSE / ATH](typologies/osse_ath.md) |
| `conical`, `exponential`, `hypex`, `tractrix` | [classical](typologies/classical.md) |
| `biradial` profile loft | [biradial](typologies/biradial.md) and its [identity register](typologies/BIRADIAL_IDENTITY_2026-12-12.md) |
| multicell | [multicell](typologies/multicell.md) |
| multiple-entry (MEH), also SAWMOD, Solana, JMOD | [MEH](typologies/meh.md), then the skill `hornlab-meh` |
| woofer waveguide and one-surface body (research scripts, not a registered horn type) | [woofer waveguide](typologies/woofer_waveguide.md) |
| throat sculpting in general | [throat constriction guide](typologies/throat_constriction.md) first, then [throat sculpt](typologies/throat_sculpt.md) |
| `directional_wall_v1` (research module, not registered in production) | [throat constriction guide](typologies/throat_constriction.md) |

## Known gaps

- `FAMILY_LAWS.md` covers only some types. If yours is missing, read the checks in its module; do not assume there are none.
- "module docstring" means no separate dossier was found for that type.
- BO: only `directional_throat_v4` has the closed-surface route. The campaign tool `tools/analysis/rev6_bo_follow.py` converts designs by another route; check it before saying a type cannot use BO.

### Local research adapter, 2026-12-16

| Type | Card | Evidence |
|---|---|---|
| **X08 wrapped round the woofer** (edits an `osse_rollback` parent; current reference-speaker lane) | [wide-horn rules](typologies/wide_horn_design_rules.md), [throat guide](typologies/throat_constriction.md) | knobs `t` wrap, `cut` lower curl, `u0` start, `S` spacing, `dp` forward, `lead`, `pin_tb`, `pin_s`: [wrap_speakers.py](../evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py), [pull_up.py](../evidence/reference_speaker_2026-12-14/scripts/pull_up.py), local only |
| **All `nest_hf_*` and `nest_wide_*` lean rows below: DROPPED by the owner, 2026-12-17** | [review](../evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md) | corners ahead of the top, centrelines bulging out; do not seed from their winners |
| `nest_hf_21d_v1`, `nest_wide_21d_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | the next row plus `g_r_delay_v`, top/bottom expansion alone: [hf_family_d.py](../evidence/reference_speaker_2026-12-14/scripts/hf_family_d.py), [wide_family_d.py](../evidence/reference_speaker_2026-12-14/scripts/wide_family_d.py), local registration only |
| `nest_hf_21c_v1`, `nest_wide_21c_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | the next row, but a 3 mm wall that still folds is kept and logged; wide `q` from 1.0: [hf_family_c.py](../evidence/reference_speaker_2026-12-14/scripts/hf_family_c.py), [wide_family_c.py](../evidence/reference_speaker_2026-12-14/scripts/wide_family_c.py), local registration only |
| `nest_hf_21b_v1`, `nest_wide_21b_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | the two below with a wall that cannot fold and wider `q` and corner limits: [hf_family_b.py](../evidence/reference_speaker_2026-12-14/scripts/hf_family_b.py), [wide_family_b.py](../evidence/reference_speaker_2026-12-14/scripts/wide_family_b.py), local registration only |
| `nest_hf_21_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | P3 body, 12 knobs, top-octave hold: [hf_family.py](../evidence/reference_speaker_2026-12-14/scripts/hf_family.py), local registration only |
| `nest_wide_21_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | P1 and X08 bodies with wide limits: [wide_family.py](../evidence/reference_speaker_2026-12-14/scripts/wide_family.py), local registration only |
| `p3_saddle_21_v1` | [sculpted R-OSSE](typologies/sculpted_rosse_crowe.md) | [P3 saddle](../evidence/reference_speaker_2026-12-14/DECISION_RECORD.md), local registration only |
