---
id: KH-021
short_title: BLD H-plane meridian genuinely contracts; section area stays ≥ A0 throughout
status: supported_with_scope
kind: empirical_result
statement: >
  In the ST260-BLD CAD (both STL ST260-BLD-mres.stl and STEP ST260-BLD-v1.step), the H-plane
  meridian radius genuinely decreases below the throat radius r0=12.7 mm: minimum r_H=4.80 mm at
  z=25.5 mm (contraction ratio 0.378), confirmed by R-OSSE formula evaluation to 0.082 mm RMS.
  Simultaneously, the section area never drops below A0 (monotone in area from z≈9 mm onward, with
  a small 0.97–0.99 × A0 near-throat dip while H and V exchange area). The ath_reference_benchmark
  doc-13 phrase "no actual radial contraction" refers to section-area behavior, not to individual
  meridian radii; both measurements are correct and non-contradictory.
scope:
  families: []
  sources: [SRC-BATIK-BLD]
  mounting: []
  band_hz: []
  units: "mm (meridian radius), mm² (section area)"
  conditions:
    - "r0=12.7 mm throat (1-inch driver)"
    - "BLD formula a0(ψ)=8−35·cos⁴(ψ), ψ=0 at H; in STL frame p=0 at V (a0=+8), p=90 at H (a0=−27)"
    - "inner bore isolated with r < 110 mm filter on STL"
does_not_apply_when:
  families: [directional_sculpt_bld_landscape]
  contexts:
    - "landscape rescale to r0=18 mm — changes all absolute radii; pinch ratio is preserved"
evidence:
  - relation: supports
    ref: "docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md"
    locator: "sec. 2.2: r(90°)=4.80 mm at z=25.5 mm; area ratio 0.97–0.99 through z≈7 mm; sec. 2.3: formula check 0.082 mm RMS; analytic waist 4.56 mm at z=26.5 mm"
    note: "[measured-here] from local ST260-BLD-mres.stl; throat frame r0=12.7 confirmed"
  - relation: supports
    ref: "docs/evidence/throat_sculpting_2026-11-25/bld_stl_summary.json"
    locator: "global_r_min_mm: 4.800559, global_r_min_z_mm: 25.5, global_pinch_ratio: 0.3779, global_r_min_phi_deg: 90.0"
    note: "[measured-here] computed from ST260-BLD-mres.stl with r<110 mm bore filter"
  - relation: qualifies
    ref: "docs/research/typologies/ath_reference_benchmark_2026-11-30/13_GEOMETRY_INTELLIGENCE_AND_NATIVE_TRANSFER.md"
    locator: "sec. 3: 'No reference ever decreases section area below the throat' and sec. 5B: 'no actual radial contraction'"
    note: "Area-level statement, not meridian-level; consistent with sec. 3 atlas data showing onset H=50.3 mm (H direction delays expansion for 50 mm while contracting) and aspect @0.4L=0.30"
  - relation: supports
    ref: "docs/research/typologies/sculpted_throat_2026-11-25/01_SOURCE_VERIFICATION.md"
    locator: "sec. 1 table: STL vs paper comparison; refit confirms BLD a0=8−35·sin⁴(p) [measured], not scalar a0=7.5 [paper ST260 example]"
    note: "Forum-claimed BLD recipe verified by CAD fit; paper example is for plain ST260 (scalar a0)"
review:
  by: inherited
  on: 2026-12-01
  level: not_independently_checked
code_anchors: []
supersedes: []
---

## Conflict resolution detail

Two sets of measurements were made on ST260-BLD CAD files and appeared to conflict:

| Source | File | Method | Finding |
|---|---|---|---|
| `throat_sculpting_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md` sec 2.2 | ST260-BLD-mres.stl | plane sections, r<110 mm bore filter | r(H)=4.80 mm at z=25.5 mm → genuine meridian contraction |
| `ath_reference_benchmark_2026-11-30/13_*` sec 5B | ST260-BLD-v1.step | import_cad_surface.py, full 360 deg section area | "no actual radial contraction"; section area monotone |

Both are correct. They measure different quantities. The area-based statement in doc-13 is consistent
with the meridian data: at z=25.5 mm, r(H)=4.80 mm while r(V)≈22 mm (see sec 2.2 table r(0°)=22.25),
so the section area is ~1.87×A0, well above A0. The H meridian contracts while V compensates.

The "throat ring 9.6" note in doc-13 sec 2 for the STEP likely refers to a structural adapter feature
in the CAD (not the acoustic bore radius); the atlas rH/rV=12.0/12.9 at the throat is consistent
with the formula wall angle at z≈1 mm: rH≈12.7−tan(27°)≈12.2 mm, rV≈12.7+tan(8°)≈12.8 mm.
