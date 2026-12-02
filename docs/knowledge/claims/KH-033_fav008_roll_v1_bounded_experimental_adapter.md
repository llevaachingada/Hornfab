---
id: KH-033
short_title: fav008_roll_v1 is a bounded experimental v1 adapter whose only surface authority is a sampled record
status: supported_with_scope
kind: implementation_behavior
statement: >
  `fav008_roll_v1` (`fav008_roll_family.py`, docstring line 1: "FAV008 compact rollover search adapter,
  experimental v1") is a bounded adapter with no parent recipe and no neutral-returns-parent branch: it
  enforces eight knob ranges (`KNOBS`, :12), fixed sampling/span/shell/size policy
  (`("quarter", 3.0, 73, 257, "report_only")`, :25), hashes the kernel, the sculpt parent, the shell and
  `geometry.record` into its digest (:18-21), and takes its only surface authority from
  `sample_record(...)` over the kernel's points (:40-41), so a resolved design is a *sampled record of a
  v1 law*, not a validated, measured or acoustically analysed horn.
scope:
  families: [fav008_roll_v1]
  body: "the FAV008 kernel points sampled by geometry.record.sample_record at n_phi 73 / n_s 257"
  sources: [experimental_v1_adapter]
  mounting: [free_standing]
  band_hz: []
  units: "mm (rho_v, join H/V/D), fraction (entry/exit), degrees (v_angle)"
  conditions:
    - "knob ranges are the only free space; every value is validated against KNOBS at :31"
    - "size_policy is pinned to report_only and n_phi/n_s/span/wall are pinned at :25"
    - "the digest includes third-party parent modules, so changing any of them changes the identity"
does_not_apply_when:
  families: [rolled_family_rect_v1, rolled_family_rect_cd_v1, sculpted_rosse_meridians_v1]
  contexts:
    - "any acoustic claim about the roll law, directivity or loading"
    - "describing the family as carded, sourced or reviewed"
    - "citing a screen J from the fav008 run as an acoustic result"
    - "treating 'v1' as a settled or published construction"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/fav008_roll_family.py
    locator: ":1 docstring; :10-13 KIND/SCHEMA/KNOBS/SPEC_KEYS; :16-21 digest inputs; :22-34 _validate; :35-47 resolve_grid with sample_record at :40; :47 size_policy report_only"
    note: "bounded v1 adapter, record-sampled surface, no parent delegation"
  - relation: supports
    ref: hornlab_search/design/generators/_fav008_roll_v1.py
    locator: ":1 'Experimental FAV008 independent roll/body law'; :36 def build(rhoH, rhoV, joinH, joinV, joinD, exponent, ...)"
    note: "the kernel is the law; the adapter only bounds and samples it"
  - relation: supports
    ref: docs/knowledge/research_routes.yaml
    locator: "family_coverage: family fav008_roll_v1, status gap, reason 'Experimental v1 adapter only ... no typology card, no source, no route and no local acoustic evidence'"
    note: "the knowledge layer already records this as an explicit gap; this claim names the code identity behind that row"
  - relation: qualifies
    ref: runs/20261130T131616Z-screen-333db9/search.ndjson
    locator: "36 rows, rows.type fav008_roll_v1, objective_version 11, 36 distinct design hashes, best n=35"
    note: "[measured-here, unanalysed] a v11 screen exists; there is no verify run, no analysis artifact and no typology card to read it against"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/fav008_roll_family.py, symbol: "KIND / KNOBS / SPEC_KEYS / implementation_digest / resolve_grid"}
  - {path: hornlab_search/design/generators/_fav008_roll_v1.py, symbol: "build"}
  - {path: hornlab_search/geometry/record.py, symbol: "sample_record / SurfaceRecord.digest"}
supersedes: []
---

# KH-033: `fav008_roll_v1` is a bounded v1 adapter

The module says what it is: an **experimental v1** search adapter. That is the whole claim. It
bounds a kernel, samples it through the geometry record machinery, and hands the sampler a
`report_only` size policy.

## What is decidable from code

| Fact | Anchor |
|---|---|
| Eight knobs, each with a hard numeric range | `KNOBS` `:12`, enforced `:31` |
| Span, wall, sampling and size policy are pinned | `:25` (`quarter`, `3.0`, `73`, `257`, `report_only`) |
| Recipe digest covers adapter, kernel, kernel's kernel, sculpt parent, shell and `geometry.record` | `:16-21` |
| Surface is a sampled record, not a parent result | `resolve_grid` `:38-41` |
| No neutral-returns-parent branch exists | the module has no `is_neutral` and no parent module import |

`report_only` is not decoration: `_validate` refuses any other size policy, so an enlarged envelope
cannot be searched under this identity (`:25`).

## Explicit gap

There is **no** typology card, **no** source id, **no** research route and **no** analysed acoustic
evidence for this family. `research_routes.yaml` already carries it as `family_coverage: gap`. One
v11 screen of 36 rows exists locally (`runs/20261130T131616Z-screen-333db9/`), which is enough to say
the geometry resolves and scores, and not enough to say anything about its acoustics: no verify, no
control arm, no analysis, no card.

## Forbidden inferences

- "the FAV008 roll improves HF directivity" — no matched analysis exists.
- "best J 4.55 in the fav008 screen" is a statement about *that* brief and mesh only, and the brief
  identity of the screen is not compared here.
- "v1 means a stable law" — the docstring's own word is *experimental*; the digest is pinned so a
  changed law refuses old recipes, which is versioning, not validation.
