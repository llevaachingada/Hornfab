# Freestanding archive pilot (2026-12-14)

Reproducible CPU pilot of `portfolio.preview_archive` under the new freestanding
placement profile (owner 2026-12-14 default for new requests), run after the P0
stage-packet verification corrections. Tool: `tools/system/freestanding_archive_pilot.py`.
Numbers: `measurements.json`. No solves, no staging, no dispatch.

## Setup

- Explicit observation list: two synthetic fixture assets (distinct response
  digests), one duplicate occurrence, one missing run (refused).
- Spec: `two_way_80x50_700_research.yaml` bytes as `horn_portfolio`,
  driver `faitalpro_10pr320`, limit 8 quick enclosure samples.
- Profile: archive default resolves to `freestanding`; a legacy_flush control
  run on the same observation is recorded separately in `measurements.json`
  (distinct `request_sha256`).

## Results

| Quantity | Value |
|---|---|
| Evidence observations | 2 |
| Duplicate observations | 1 |
| Refused | 1 (missing run) |
| Group pairs (XO × assemblies) | 108 |
| Pareto front rows | 36 |
| Unique assemblies (all boxes) | 9 (3 enclosures × 3 placement variants) |
| Unique front assemblies | 3 |
| Reproducible under order permutation | yes (evidence keys, groups, counts identical) |

These are fixture counts for identity/reproducibility verification, not acoustic
results: fronts vs support strata are reported as pair/front counts only.
Historical 12→280/140-style counts remain NOT REPRODUCIBLE (no retained ordered
input) and are not chased; this pilot supersedes them as the reproducible baseline.
Excursion/support remain UNPROVEN throughout; nothing here is promoted.
