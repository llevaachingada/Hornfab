# Production geometry calibration v2 (G2 corrective)

Dated 2026-12-16. Outputs: `V2_geometry_fixtures.json`, `V2_geometry_real_pairs.json`;
script `scratch/qd_archive_2026-12-16_v2/geometry_calibration/run_calibration.py`.

## Production implementation changes

`hornlab_search/design_intelligence/qd_geometry.py` (`qd-geometry-v2`) now:
- records terminal-rim `terminal_width_mm`/`terminal_height_mm`/`terminal_area_mm2`/
  `terminal_aspect`/`terminal_shape_index` from the last canonical station (global max kept
  as separate diagnostic; scale group and CVT use terminal metrics);
- strict forward-prefix `_fixed_z_profile`: stop at first z reversal, no interpolation across
  rollback; targets beyond reversal are typed unsupported;
- stores span, symmetry, source exit radius+angle, construction label, parent_id, recipe_type,
  and refuses non-quarter span/unknown symmetry as `unsupported_scope`;
- `geometry_distance` adds source/span/asym groups; exact duplicate requires record digest +
  span + symmetry + source identity; distance uses terminal dimensions;
- `_relation` requires comparable + symmetry_ok + source_ok + span_ok for redundancy;
  collapse requires `distance < threshold - 1e-6`; exact threshold boundary is
  `indeterminate` and never collapses; missing groups never collapse;
- `_prep_reps` identity key includes span/symmetry/source, so same design/source-distinct
  observations are preserved and mirrors cannot vote twice.

## Fixtures (production functions, not a separate implementation)

`run_calibration.py` constructs `SurfaceRecord` fixtures and calls production
`record_descriptor`, `geometry_distance`, `qd_selection._relation`:
17/17 pass — exact identity, source radius/angle mismatch, symmetry mismatch, half-span
unsupported, same bbox different throat, same mouth different flare, H/V swap, scale 1.10,
rollback mismatch, strict forward branch no reversal interpolation, non-vacuous tapered-lip
terminal-rim semantics (global max exceeds terminal), global-max ignored in scale, partial
identical supported groups no collapse, distance boundary indeterminate, acoustic veto on
exact duplicate, A-B-C no single-chain chaining. Source identity now requires both radius and
angle known equal.

## Real-pair consistency/coverage check (NOT a human calibration)

`V2_geometry_real_pairs.json` (`evidence_class: consistency_check_not_human_calibration`):
1,586 pairs over **424 unique endpoints** from **12 contexts** (424 of 2,812 ok descriptors
sampled; nearest neighbours in frozen CVT projection + random pairs), split by **run** into
calibration (988 pairs) and holdout (598 pairs) with **0 endpoint overlap**.
Labels: 839 `hard_distinct_acoustic_veto`, 45 `identity_mismatch` (all also acoustic-veto),
65 `near_geometry_no_veto_p0`, 637 `indeterminate`.

**These zeros/counts are structural, not a measured false-merge/false-split rate:**
- acoustic veto and identity conditions are part of the production redundancy predicate, so
  hard-distinct/identity-mismatch pairs cannot collapse by construction; no non-vetoed
  identity-mismatch pair was found in this sample;
- `near_geometry_no_veto_p0` is defined by P0 distance ≤0.5, so P0/P1/P2 all predict collapse
  by construction;
- identity/span/source guards are exercised by the 17 production fixtures, not by these real
  pairs.

No Wilson bounds or false-merge-rate claims are made. **No human redundant/distinct labels
exist**, so G2 remains **BLOCKED / provisional / opt-in**; production promotion needs human
labels and an independent diverse near-pair set. v2 selected rows have no redundancy
violations within each portfolio (union of 63 has 9 intentional cross-portfolio near pairs).
