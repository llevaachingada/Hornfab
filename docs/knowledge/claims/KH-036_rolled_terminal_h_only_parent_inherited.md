---
id: KH-036
short_title: rolled_family_rect_term_v1 inherits the rolled CD recipe and adds an H-only terminal C-return
status: supported_with_scope
kind: implementation_behavior
statement: >
  `rolled_family_rect_term_v1` (`rolled_terminal_family.py`, schema `rolled-family-term-v1`) delegates the
  parent surface and the CD wall-angle law to `rolled_cd_family` (PARENT_KIND, :29) and applies the
  versioned H-only terminal deformation on top; `g_tm_roll_frac == 0` returns the delegated result object
  unchanged (:133-138 with `_rolled_rect_terminal_v1.is_neutral`, kernel :43-44), and the azimuthal blend
  is exactly zero at and beyond 40 deg from H (kernel `AZI_ZERO_DEG`, :38-40), so the V cut, throat and
  depth are untouched by construction.
scope:
  families: [rolled_family_rect_term_v1, rolled_family_rect_cd_v1, rolled_family_rect_v1]
  body: "any rolled CD parent plus a declared mode; parent recipe is delegated, not copied"
  sources: [rolled_terminal_law]
  mounting: [free_standing]
  band_hz: []
  units: "fraction (roll/lip frac), mm (drops), degrees (lip angle)"
  conditions:
    - "quarter symmetry only (:101-102); explicit mode required from rolled_cd_family.MODES (:73-79)"
    - "the digest binds this adapter, the terminal kernel, the CD family, the CD kernel, rolled_family and _rolled_rect_v1 (:41-48)"
    - "H-only by construction: rows at or above AZI_ZERO_DEG are left untouched"
does_not_apply_when:
  families: [beak_v1, canonical_record_v2, klangfilm_lame_hv_core]
  contexts:
    - "quoting a coverage change in V or a depth change as an effect of this family"
    - "citing a terminal-C screen J as a validated acoustic result"
    - "using the rolled_family_rect_v1 'width 500 neutral' run as this family's control (it is a different kind)"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/rolled_terminal_family.py
    locator: ":1-10 docstring (H-only; C2 smoothstep exactly zero at and beyond 40 deg; g_tm_roll_frac == 0 returns the delegated object); :27-33 KIND / PARENT_KIND / SCHEMA / TM_KNOB_KEYS; :41-48 digest; :133-138 neutral"
    note: "delegation + neutrality are explicit in code"
  - relation: supports
    ref: hornlab_search/design/generators/_rolled_rect_terminal_v1.py
    locator: ":30-33 TM_KEYS; :38-40 AZI_ZERO_DEG = 40.0 'exactly 0 at V'; :43-44 is_neutral"
    note: "the H-only bound is a constant of the law, not a knob"
  - relation: qualifies
    ref: docs/handoffs/HANDOFF_ROLLED_TERMINAL_2026-11-20.md
    locator: "sec. 4 measured table (sharp C 9.6015, soft lip C 9.5780, width 500 neutral 9.0033; v10 screen, balloon DI); sec. 5 'The critical H-cut mismatch'; sec. 9 run ids"
    note: "[measured-here, single screen solves] the table is the authors' own reading; the arrow width change and the H-cut mismatch are flagged there"
  - relation: qualifies
    ref: runs/20261120T165805Z-screen-01eebe/search.ndjson
    locator: "single row n=0, rows.type rolled_family_rect_term_v1, mode hybrid, objective_version 10, J 9.6015, dof 5760"
    note: "[measured-here, one candidate] active terminal knobs; no neutral arm of the SAME kind in this run"
  - relation: qualifies
    ref: runs/20261120T165651Z-screen-6a36c3/search.ndjson
    locator: "single row n=0, rows.type rolled_family_rect_v1, mode hybrid, J 9.0033, dof 4036"
    note: "[measured-here] the handoff's 'width 500 neutral' is a DIFFERENT kind from the term family, so it is not this family's control"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/rolled_terminal_family.py, symbol: "KIND / PARENT_KIND / SCHEMA / TM_KNOB_KEYS / _check_recipe / resolve_grid"}
  - {path: hornlab_search/design/generators/_rolled_rect_terminal_v1.py, symbol: "TM_KEYS / AZI_ZERO_DEG / is_neutral / validate_tm / apply_to_inner"}
  - {path: hornlab_search/design/generators/rolled_cd_family.py, symbol: "KIND / MODES / SCHEMA / implementation_digest"}
supersedes: []
---

# KH-036: the rolled-terminal family is an H-only addition to a rolled CD parent

The family is a *decorator*: it resolves the parent rolled-CD design through `rolled_cd_family` and
then adds a terminal roll-onset / C-return on the H meridian only. The claim is about that
plumbing, plus an honest account of what has actually been solved.

## What is decidable from code

| Fact | Anchor |
|---|---|
| Parent surface + CD wall law come from `rolled_cd_family` | `:29`, `:115` (`design_params`), `:136` (`resolve_grid`) |
| Neutral is the delegated parent object, untouched | `:133-138`, kernel `is_neutral` `:43-44` |
| The law is H-only: zero at and beyond 40 deg azimuth | kernel `AZI_ZERO_DEG = 40.0` `:38-40` |
| Saved recipes carry the parent digest chain | `:41-48` (`rolled_cd_family`, `_rolled_rect_cd_v1`, `rolled_family`, `_rolled_rect_v1`) |
| Quarter symmetry only; explicit mode required | `:101-102`; `:73-79` |

Because the neutral gate is `g_tm_roll_frac == 0` (not "every terminal knob zero"), a recipe can be
"neutral" while other terminal knobs carry values. They are then inert. That is a real trap for a
dose experiment: pin the other knobs or the neutral arm is not a clean control.

## What has been measured, and how little it settles

The 2026-11-20 handoff reports **single screen solves** at v10, 500 mm width:

| Arm | Run | J | dof |
|---|---|---:|---:|
| width 500 "neutral" (`rolled_family_rect_v1`, mode hybrid) | `20261120T165651Z-screen-6a36c3` | 9.0033 | 4036 |
| sharp C (`rolled_family_rect_term_v1`) | `20261120T165805Z-screen-01eebe` | 9.6015 | 5760 |
| soft lip C (`rolled_family_rect_term_v1`) | `20261120T182453Z-screen-63c7f7` | 9.5780 | 5273 |

Three facts limit what can be read:

1. **The "neutral" arm is a different kind.** `rolled_family_rect_v1` mode hybrid is not
   `rolled_family_rect_term_v1`; no neutral row of the *term* kind exists in the runs found here. The
   comparison is a development sequence, not a controlled A/B of the terminal law.
2. **The mesh differs** (4036 vs 5760 / 5273 dof) because the added lip changes the surface, so the
   screen identity is not held fixed.
3. **The handoff's own section 5 documents an H-cut mismatch** against the parent, and sections 7
   and 11 ask for the C to be re-anchored before any further solve. Section 11 also says: "Do not
   queue a search."

There is no verify run, no predeclared pass rule and no dose experiment for the terminal knobs.

## Forbidden inferences

- "the terminal C widened H by 0.6 J of improvement" — J moved, the geometry also changed shape and
  dof, and no control of the same kind exists.
- "V is unchanged, therefore nothing in V changed" — that is true by construction, and it is exactly
  why a V-side claim cannot come from this family at all.
- "the rolled-terminal result transfers to beak_v1" — different edit, different parent set, different
  digest chain.
