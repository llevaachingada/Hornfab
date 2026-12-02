---
id: KH-034
short_title: Klangfilm-Lame H/V core is a geometry-only planar-section law with no BEM run and no wavefront-area claim
status: supported_with_scope
kind: implementation_behavior
statement: >
  `klangfilm_lame_hv_core` (`klangfilm_lame_hv_core_family.py`) is a CPU geometry interface with two
  mutually exclusive geometry classes selected by a FIXED `cd_core_blend` (0 = the legacy v1
  spherical-wave horn, 1 = the monotone integrated-slope H/V core; the blend must be pinned, :168-171),
  the adapter states in its own docstring that it makes "no acoustic readiness claim, and no BEM has
  been run for this family" (:5-8), and the core's sections are planar Lame sections normal to z with
  no modelled wavefront station (contract lines 42, 21), which is not a Le Cleac'h wavefront-area law.
scope:
  families: [klangfilm_lame_hv_core, klangfilm_lame_v1, klangfilm_lame_hv_cd]
  body: "the monotone integrated-slope H/V core (cd_core_blend 1) and the bit-identical legacy class (cd_core_blend 0)"
  sources: [geometry_only_interface]
  mounting: [free_standing]
  band_hz: []
  units: "mm (radii, wall, envelope extents), degrees (exit_angle_deg, p-expression angles)"
  conditions:
    - "each geometry class is searched separately; searching the blend is refused (:168-171)"
    - "in legacy mode the core keys are inert and must be fixed; in hv_core mode the parent keys are inert (:39-42, :172-177)"
    - "the digest binds adapter + core kernel + legacy parent kernel + cap math + shell + numpy/scipy versions (:49-57)"
does_not_apply_when:
  families: [klangfilm_lame_hv_bb_v1, rolled_family_rect_bb_v1, beak_v1]
  contexts:
    - "any claim that this family is BEM-ready, solved, verified or acoustically characterised"
    - "quoting a coverage angle for this family"
    - "transferring the Lamé backbone dose result onto this class"
    - "calling its planar section a Le Cleac'h wavefront area"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/klangfilm_lame_hv_core_family.py
    locator: ":1-16 docstring (two geometry classes; 'CPU geometry interface only: no acoustic readiness claim, and no BEM has been run for this family'); :168-171 cd_core_blend must be fixed; :49-57 digest"
    note: "the no-BEM statement is the adapter's own, not an inference"
  - relation: supports
    ref: docs/knowledge/contracts/klangfilm_lame_hv.md
    locator: ":42 'every station is a planar Lame section normal to z (no section-normal spine; no returning lip). Wavefront station: none modelled in KL-HV-B.'; :21 planar-section area preserved, curved wavefront not; :39 p(z) own gate, a=r_H, b=r_V"
    note: "what the class is geometrically, and what it explicitly does not model"
  - relation: qualifies
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/lame/runs/control (rule 2 already fails: H 61.5-69.5 deg across 2037-4037 Hz), #/lame/runs/lame_bb_h100_m040 (H 46.8-54.9 at 2037-3070 Hz; min Re(z) 0.4872), #/lame/checks/lame_bb_h100_m040"
    note: "the solved Lamé body under the CD-backbone BLEND adapter fails predeclared rules 2 and 5 at every dose; that is a body limit of the parent, and it does not transfer to the core class either way"
  - relation: qualifies
    ref: docs/knowledge/research_routes.yaml
    locator: "family_coverage: family klangfilm_lame_hv_core, status gap"
    note: "the knowledge layer already records this as an explicit gap"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/klangfilm_lame_hv_core_family.py, symbol: "KIND / SCHEMA / _shape / resolve_grid / validate_search_config (cd_core_blend pinned)"}
  - {path: hornlab_search/design/generators/_klangfilm_lame_hv_core_v1.py, symbol: "KIND / CORE_KEYS / SHAPE_KEYS / make_grid"}
  - {path: hornlab_search/design/generators/_lame_cap_v1.py, symbol: "_lame_cap_v1 (p=2 ellipsoid-cap limit; planar Lame area)"}
supersedes: []
---

# KH-034: the Klangfilm-Lamé H/V core is geometry only

This family is a *core law* with a versioned adapter and an unusually complete digest, and it is
still not an acoustic claim. Two things have to be held apart:

1. **What it computes**: a monotone integrated-slope H/V core built from planar Lamé sections
   normal to z, per station, with `a = r_H(z)`, `b = r_V(z)` and its own `p(z)` gate (contract
   :39, :42). The legacy class (`cd_core_blend` 0) reproduces `klangfilm_lame_v1` bit-for-bit
   (`klangfilm_lame_hv_core_family.py:11`).
2. **What has been measured**: nothing. The adapter's own docstring: "CPU geometry interface only:
   no acoustic readiness claim, and no BEM has been run for this family" (`:5-8`).

The two classes are incompatible by construction, so the blend is not a search knob: a searched
`g_cd_core_blend` raises (`:168-171`), and the inert keys of the inactive class must be fixed at
their seed (`:39-42`, `:172-177`). That is the mechanism that stops a cohort from "optimising" a
gene that does nothing.

## Planar Lamé is not wavefront area

The Lamé area identity in this repository (`C(p)ab`, with `C = 4 Γ(1+1/p)² / Γ(1+2/p)`) is a
**planar** section area; the contract uses it as a report inside KL-HV-B and states that the
separate Le Cleac'h-linked prototype preserves "planar section area ... curved wavefront not"
(`contracts/klangfilm_lame_hv.md:20-21`). KL-HV-B models **no** wavefront station at all (`:42`).
An area law is therefore not a wavefront-preserving law here, and no coverage prediction follows
from it.

## Why the solved Lamé body does not settle this

The CD-backbone experiment solved the **Lamé body under the `klangfilm_lame_hv_bb_v1` blend
adapter**, and it failed predeclared rules 2 and 5 at every dose (`results.json#/lame/...`). That is
evidence of a body limit (mouth/roll-on budget and depth) for that adapter on that body. It is
neither a clearance nor a condemnation of the core class, which is a different geometry class. Treat
the Lamé evidence as a warning that the body is hard, not as a result about KL-HV-B.

## Forbidden inferences

- "it resolves, so it is BEM-ready" — the adapter says the opposite in its docstring.
- "the core slope gives 60×40 coverage" — no solve, no width, no verification.
- "the Lamé backbone failure proves the core is bad" (or good) — different class, different body.
- "planar section area = wavefront area" — the section is planar; the wavefront is not modelled.
