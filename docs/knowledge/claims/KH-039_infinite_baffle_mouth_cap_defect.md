---
id: KH-039
short_title: The mesher's infinite-baffle mode caps the mouth with a rigid surface, so an unbaffled shell solve is not an infinite-baffle result
status: supported_with_scope
kind: implementation_behavior
statement: >
  In this repository's mesher, infinite-baffle mode closes the mouth with a solid `mouth_aperture`
  surface (tag 12) and the solver makes every non-source tag a rigid Neumann face, so that mode
  produced CLOSED-CAVITY solves (axis SPL -24 to -41 dB) and must never be scored, ranked or reported
  as an infinite-baffle horn; removing the cap is refused ("exterior BEM surface is not closed/
  manifold"), so the only valid closed route today is a freestanding shell, whose ATH results are
  explicitly UNBAFFLED and are a derived mounting rather than the true infinite baffle.
scope:
  families: [ath_reference]
  body: "the ATH benchmark bodies X / S / F / M Rev2 / #488 re-solved as freestanding shells"
  sources: []
  mounting: [unbaffled_shell, infinite_baffle]
  band_hz: []
  units: "dB (axis SPL); tags (mesh surface identifiers)"
  conditions:
    - "the quarantine of the capped solves is in the bank's acoustic/invalid_mounting/ directory; those results are not evidence of any horn"
    - "true infinite baffle is BLOCKED pending Boundary Lab or a solver aperture boundary condition"
    - "do not rank across throat size or mounting; the shell is a different physical condition from an enclosure or a baffle"
does_not_apply_when:
  families: [rolled_family_rect_cd_v1, klangfilm_lame_hv_core]
  contexts:
    - "presenting an unbaffled shell solve as an infinite-baffle result"
    - "scoring or ranking the capped (closed-cavity) solves"
    - "comparing an unfbaffled shell against an in-enclosure result as if the mounting were equal"
    - "using the tag-12 cap as a wall, a baffle model or a mouth closure in a new mesh"
evidence:
  - relation: supports
    ref: docs/research/typologies/ath_reference_benchmark_2026-11-30/notes/HANDOFF_2026-12-01.md
    locator: "sec. 'Major developments' item 1 ('Infinite-baffle cap defect (critical)' - tag 12 rigid Neumann cap, axis SPL -24 to -41 dB, cap removal refused, closed freestanding shell is the valid route, shell results valid but unbaffled); item 5 (GUI now excludes tag 12); 'Lessons learned' items 1-2; 'Where we are' Blocked item"
    note: "[measured-here] the pass that hit the defect, with the quarantine path named in 'Key paths'"
  - relation: supports
    ref: docs/research/typologies/ath_reference_benchmark_2026-11-30/11_EXACT_REPLICATION_AND_ACOUSTIC_BENCHMARK.md
    locator: "parity + acoustic benchmark report for the same bank (shell re-solves, unbaffled mount)"
    note: "the longer report carries the same mounting statement"
  - relation: qualifies
    ref: docs/knowledge/research_routes.yaml
    locator: "internal_reflection_crossover, forbidden_equivalences: 'an in-enclosure solve == a freestanding solve'"
    note: "the mounting-equivalence ban is already a route rule; this claim is the concrete failure behind it"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/gui/data.py, symbol: "mesh_nodes_tris (tag 12 excluded so an open horn is not drawn as a closed plate)"}
  - {path: docs/research/typologies/ath_reference_benchmark_2026-11-30/notes/HANDOFF_2026-12-01.md, symbol: "infinite-baffle cap defect"}
supersedes: []
---

# KH-039: a mouth cap is not an infinite baffle

## Evidence class

[measured-here] by the ATH replication pass: BEM solves were run against meshes whose mouth was
closed by tag 12, and the resulting axis SPL was −24 to −41 dB — a closed cavity. The finding is
about the **mesher/solver mounting model**, not about any horn's acoustics. The capped solves are
quarantined.

## What went wrong

1. Infinite-baffle mode in the mesher closes the mouth with a solid `mouth_aperture` (tag 12).
2. The solver treats every non-source tag as a rigid Neumann face, so tag 12 is a **rigid cap**:
   the horn becomes a closed box with a source inside it.
3. Removing the cap is refused — the exterior BEM surface is no longer closed/manifold.
4. The workable closed route is a **freestanding shell** (inner wall + offset outer wall + rim),
   which the mesher builds when the script is freestanding. Those four shell re-solves are valid
   results, but they are **unbaffled**, i.e. a derived mounting, not an infinite baffle.
5. The GUI was changed to exclude tag 12 when drawing, so an open horn is not rendered as a plate.

## Consequences that must be carried

- **The true infinite baffle is still missing** for X / 2021 / #488. It needs Boundary Lab or an
  aperture boundary condition in the solver. Until then, "infinite baffle" is a *blocked* mounting.
- **Never score or rank a capped solve.** It is not a narrow-baffle horn and not a baffled horn; it
  is a cavity. Any number derived from it (including a favourable one) is an artifact.
- **Do not rank across mountings.** Unbaffled shell, enclosure and infinite baffle are three
  physical conditions; comparing them is a mounting change, not a geometry comparison.
- A parity result (mesh A vs mesh B) obtained on the shell says something about the meshes. It says
  nothing about the baffle.

## Forbidden inferences

- unbaffled shell == infinite baffle.
- a capped solve == a baffled horn, or "the horn is −30 dB on axis".
- shell results are the ATH author's baffled reference.
- tag 12 is a usable wall / mouth closure for a new model.
- ranking across throat size or mounting is a design comparison.
