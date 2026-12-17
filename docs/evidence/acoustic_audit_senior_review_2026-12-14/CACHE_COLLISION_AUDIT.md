# Cache Collision Audit — Driver Exit Missing from Cache Key
**Date:** 2026-12-14  
**Scope:** All runs under `runs/` with a `brief.driver` section in `config.yaml`  
**Bug period:** All time before 2026-12-14 12:37 ET  
**Auditor:** automated read-only scan (see `scripts/cache_collision_audit.py`)

---

## Headline numbers

| Metric | Count |
|---|---|
| Distinct cache keys checked | 52,228 |
| Keys with driver-exit collisions (any) | 21 |
| **Historical confirmed contaminated rows** | **15** |
| Historical false-positive rows (resolved on sha256 check) | 1 |
| Today's exit_crowex_* contaminated rows (excluded from headline) | 3 |
| Contaminated historical runs | 3 |
| Docs citing contaminated designs (by run name or design hash) | 0 confirmed reliant |

---

## Method

1. Walk `runs/` recursively. For each `config.yaml` with a `brief.driver` block, record `exit_radius_mm` and `exit_angle_deg`.
2. Read every `search.ndjson` in that run (2,224 runs with driver data found, 2,291 total). For the 64 runs without `search.ndjson`, fall back to `designs/*/status.json`.
3. Build a table of (key, run, driver, cached, created_utc). Group by key. A collision is any key with more than one distinct `(exit_radius_mm, exit_angle_deg)` pair.
4. For each cached row whose driver differs from the globally earliest uncached row for that key, flag as candidate-contaminated.
5. Verify by comparing `response.npz` sha256: if the cached row's response matches an uncached row with the same driver, it is a false positive (cached from same-driver run, not from different-driver run).
6. Cross-reference contaminated design hashes and run names against `docs/evidence/**/*.md`.

---

## Confirmed contaminated rows (historical)

All 15 rows are `cached=True` with a `response.npz` sha256 that matches a different-driver uncached reference run.

### Run 1: `20261026T020452Z-screen-03ede0` (name: `lecleach_rollback`)

Contaminated driver: r=12.7 mm, a=5.0°. Received response from driver r=17 mm, a=9°.  
This was a CMA optimisation run (budget 200). 6 of 133 evaluations were contaminated — seed designs from the reference run leaked through cache.

| design_hash | key |
|---|---|
| `bb6500570922` | `bb6500570922-eabfc73b6767-cfdb0910d126` |
| `bf5b1c7a8cc4` | `bf5b1c7a8cc4-eabfc73b6767-cfdb0910d126` |
| `92d36bdb5b30` | `92d36bdb5b30-eabfc73b6767-cfdb0910d126` |
| `ac64ccb63d60` | `ac64ccb63d60-eabfc73b6767-cfdb0910d126` |
| `c778c700d23e` | `c778c700d23e-eabfc73b6767-cfdb0910d126` |
| `d1bb0c19e7c3` | `d1bb0c19e7c3-eabfc73b6767-cfdb0910d126` |

Verification: sha256 of `response.npz` in contaminated run matches sha256 of `response.npz` in reference run `20261025T105416Z-screen-14aaea` (r=17 mm, a=9°), confirmed for all 6.

### Run 2: `20261025T191415Z-screen-335571` (name: `grid_ellipse_mod`)

Contaminated driver: r=17 mm, a=7°. Received response from driver r=25.4 mm, a=4°.  
CMA optimisation run (budget 200). 8 of 40 evaluations were contaminated.

| design_hash | key |
|---|---|
| `cf4c2e540c06` | `cf4c2e540c06-f2cd55e9a373-b7de9320be47` |
| `d05bb2ef2677` | `d05bb2ef2677-f2cd55e9a373-b7de9320be47` |
| `90ecdd19d5e3` | `90ecdd19d5e3-f2cd55e9a373-b7de9320be47` |
| `2ff86554586a` | `2ff86554586a-f2cd55e9a373-b7de9320be47` |
| `7040b9dd377a` | `7040b9dd377a-f2cd55e9a373-b7de9320be47` |
| `39758bace0f1` | `39758bace0f1-f2cd55e9a373-b7de9320be47` |
| `6a0576134b9e` | `6a0576134b9e-f2cd55e9a373-b7de9320be47` |
| `1c4a045e86b7` | `1c4a045e86b7-f2cd55e9a373-b7de9320be47` |

### Run 3: `20261121T031239Z-screen-5f5b94` (name: `favA9s__fav_plain`)

Contaminated driver: r=18.0 mm, a=9.0°. Received response from driver r=18.0 mm, a=2.0°.  
Single-evaluation run (1 total evaluation). The one design evaluated was contaminated.

| design_hash | key |
|---|---|
| `4140768780f0` | `4140768780f0-8e789cd0deef-ca3243f60c10` |

Note: design `4140768780f0` is the FAVORITES.yaml entry "Crowe-X on OS-SE CD (v11 completion best)". Its score of 4.9965 was computed correctly in the reference run `20261120T084006Z-screen-fc4e18` (`cd11c__crowe_x_osse_cd`, r=18.0 mm, a=2.0°). The contamination occurred in `favA9s__fav_plain`, which appears to be a sensitivity experiment for a=9°. That experiment returned the wrong (a=2°) response. `favA9s__fav_plain` is not cited in any evidence document.

---

## False positive resolved

One row initially flagged as contaminated was resolved as a false positive:

- `20261025T114241Z-screen-877b4d` / design `2df56fcb6bcb` (run name: `salmon_saddle`, r=17 mm, a=9°)
- The cached response matches the uncached result from run `20261025T110253Z-screen-53594b` (also r=17 mm, a=9°), which ran 40 minutes earlier that day.
- Different mesh file sha256 (expected because of a timing or rebuild difference), but different response sha256 also. The cache served from a same-driver run. Not contaminated.

---

## Today's exit_crowex_* rows (excluded from headline)

These 3 rows are what exposed the bug. All contaminated from the first arm (r=12.7, a=2.0°).

| run_name | design_hash | contaminated driver | reference driver |
|---|---|---|---|
| `20261214T173611Z-screen-b2e150` | `2e92fec2ee09` | r=12.7 a=7° | r=12.7 a=2° |
| `20261214T173647Z-screen-bccf9f` | `2e92fec2ee09` | r=18.0 a=2° | r=12.7 a=2° |
| `20261214T173717Z-screen-6d66af` | `2e92fec2ee09` | r=18.0 a=7° | r=12.7 a=2° |

---

## Affected evidence documents

Docs were searched for all 15 contaminated run names (timestamp IDs and human names) and all 15 contaminated design hashes.

**No evidence documents rely on contaminated results** from runs 1 or 2 (`lecleach_rollback`, `grid_ellipse_mod`). The design hashes for those 14 contaminated entries do not appear in any `docs/evidence/**/*.md`.

Design hash `4140768780f0` (run 3) appears in 23 evidence documents (see list below), but every reference traces to the reference run `cd11c__crowe_x_osse_cd` (r=18.0 mm, a=2.0°) or its verify replay. FAVORITES.yaml also references this design from `cd11c__crowe_x_osse_cd`. No document cites `favA9s__fav_plain` or the contaminated evaluation.

Documents mentioning `4140768780f0`:
- `docs/evidence/acoustic_progress_audit_2026-12-14/data/historical_candidates.md`
- `docs/evidence/campaign_rev6_2026-12-12/queue/STATUS_A.md`
- `docs/evidence/campaign_rev6_2026-12-12/speaker/S1_HALF_MODEL_CPU.md`
- `docs/evidence/campaign_rev6_2026-12-12/speaker/S5_cabinet_width_variants.md`
- `docs/evidence/cd_v11_2026-11-20/COMPLETION.md`
- `docs/evidence/cd_v11_2026-11-20/VERIFY.md`
- `docs/evidence/design_intelligence_2026-12-02/CONTINUATION_2026-12-03.md`
- `docs/evidence/design_intelligence_2026-12-02/README.md`
- `docs/evidence/design_intelligence_2026-12-02/RUNLOG_DI0.md`
- `docs/evidence/design_intelligence_2026-12-02/census/census.md`
- `docs/evidence/di7_first_pairs_2026-12-08/PREREGISTRATION.md`
- `docs/evidence/di7b_larger_steps_2026-12-08/README.md`
- `docs/evidence/home_xo900_2026-11-20/README.md`
- `docs/evidence/printable_horns_2026-12-08/README.md`
- `docs/evidence/sculpted_meridians_2026-11-20/README.md`
- `docs/evidence/sys_block_2026-12-11/FREE_MATCHED_10_12.md`
- `docs/evidence/termination_overlay_2026-11-20/README.md`
- `docs/evidence/throat_loading_coupling_2026-11-27/VERIFICATION_PROPOSAL.md`
- `docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0/README.md`
- `docs/evidence/throat_sculpting_2026-11-25/GEOMETRY_ATLAS.md`
- `docs/evidence/throat_sculpting_2026-11-25/MATCHED_ACOUSTIC_PILOT.md`
- `docs/evidence/v11_common_ledger_2026-11-30/leaders.md`
- `docs/evidence/v11_common_ledger_2026-11-30/summary.md`

All 23 cite this design from the correct (uncontaminated) reference run. The contaminated `favA9s__fav_plain` evaluation of this design is not cited anywhere.

---

## What could not be checked

- 64 runs had a `config.yaml` with `brief.driver` but no `search.ndjson`. Their designs were read from `designs/*/status.json` which lacks `created_utc`; run-directory timestamps were used instead. If any such run had an earlier uncached evaluation that produced a collision, that collision may have been missed or mis-ordered.
- For families where the driver exit is part of the design parameters, `design_hash` changes and no collision exists by definition. This was confirmed as correct (no spurious collisions from those families were found).
- The scan excludes `verify/` subdirectories to avoid double-counting. Any standalone verify run with a different driver exit but same key would need a separate check; none were found in the collision set.
- The 21 total collision keys include 6 keys where all rows had `cached=False` or driver differences resolved to no contamination. Those 6 keys are not listed here but are present in the raw CSV (`category=historical_false_positive` or no contaminated rows).

---

## Data files

- `data/cache_collision_rows.csv` — all 19 candidate rows (confirmed, false positive, and crowex). Columns: `key, run_name, design_hash, mesh_hash, solve_hash, cached, created_utc, exit_radius_mm, exit_angle_deg, reference_exit_radius_mm, reference_exit_angle_deg, reference_created_utc, category, confirmed_contamination`.
- `scripts/cache_collision_audit.py` — the audit script.
