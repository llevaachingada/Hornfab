# STATUS_B - Lane B science review and new geometry

Lane B, 2026-12-12. Evidence paths are under `docs/evidence/campaign_rev6_2026-12-12/`.

## SIGNALS

```
CONFIGS: READY v2 - Arm D screens (G1) + the G4 wall-correction family; all CPU checks PASS.
  G1 ten fav008_roll_v2 screens:
    Existing four: examples/typologies/rev55_append_2026-12-11/c1x_{A,B}_hx{0.300,0.490}_ve0.395.yaml
    New six: examples/typologies/campaign_rev6_2026-12-12/fav008_star/fav008_{A,B}_{centre,ve030,ve049}_*.yaml
    Registry: none (fav008_roll_v2 registered). One screen solve each, budget 1.
  G4 new family + search config:
    Module: hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py
    Tests: tests/test_v2p_wall_family.py (7 passed)
    Config: examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml
      (13 v2p body knobs + 8 wall amplitudes, 21 dims, budget 260, ~208 min)
    Registry line A must add: family_registry.py `_added()` import + tuple append of
      sculpted_rosse_dir_v2p_wall_family. No digest-covered file changes.
  Brief for all: examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml
  (content sha16 f289e93c4d5e76ea).
  Files A may commit for this signal (all Lane B, untracked):
    hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py
    tests/test_v2p_wall_family.py
    tools/analysis/{rev6_fav008_star,rev6_g2_census,rev6_g4_wall_parity}.py
    examples/typologies/campaign_rev6_2026-12-12/{g3,g4,fav008_star,seedcheck}/**.yaml
    examples/typologies/campaign_rev6_2026-12-12/fav008_star/MANIFEST.json
    docs/evidence/campaign_rev6_2026-12-12/science/** (Lane B evidence, incl. this file)
    docs/evidence/campaign_rev6_2026-12-12/selection/COMPACT_SEED_CHECK.md
GPU_REQUEST: G3 + G4 READY v1 - one new osse_rollback search, one biradial resume, one G4 search.
  1) osse_rollback: examples/typologies/campaign_rev6_2026-12-12/g3/g3_osse_rollback_wideh_narrowv.yaml
     budget 160, ~126 min.
  2) biradial resume: runs/20261211T162622Z-screen-d7304f with
     examples/typologies/campaign_home_2026-12-11/biradial_home_fit.yaml --budget 160, ~65 min.
  3) G4 wall family: examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml
     budget 260, ~208 min; needs A's registry line and a new proven runtime copy first.
  Details: science/G3_NEW_SEARCHES.md and science/G4_PREREG.md.
S1: PENDING v1 - science/S1_S2_S3_REVIEW.md; speaker/parity/*.json (all_pass=false, cause not isolated).
S2: PENDING v1 - science/S2_REVIEW.md (v2 review done); GRID is not READY, so no PASS.
S3: FAIL v1 - science/S1_S2_S3_REVIEW.md; kappa now frozen but no smoke/kill-resume evidence.
```

## RESUME

If this chat is lost: re-read `lanes/PROTOCOL.md`, this file, then (1) check A's acknowledgement of
`CONFIGS`/`GPU_REQUEST` and whether the Arm D screens, G3 and G4 jobs were queued; (2) wait for S's
`GRID`, the identical-frequency parity rerun and the smoke/kill-resume, then run the ten-point
S-ready gate against `speaker/STATUS_S.md` and `speaker/S2_readout_v2.md` and re-review
`science/S2_REVIEW.md`; (3) review S1 on the new parity and S3 on the smoke evidence; (4) after each
segment, check the top designs and supply the next config (PROTOCOL §4). G2, G3 and G4 are done on
CPU. Wait with `wait_lanes.py --lane B --timeout 1500` whenever no listed work is ready.

## DECISIONS

- 2026-12-12, G1 Arm D: the four existing c1x configs are the h_exit axial points at centre
  v_entry (0.395) for parents A and B. The six new configs complete a 5-point star per parent
  (centre 0.395/0.395 plus the v_entry bracket 0.300/0.490 at h_exit 0.395). The full 2x2
  interaction in §8.4 would need four more cells (14 screens) and is deferred; the owner's
  ten-screen count in PROTOCOL §4a governs.
- 2026-12-12, statuses set by the owner: S1 PENDING, S2 PENDING, S3 FAIL. The earlier cache-mesh
  and unmeasured-angle FAIL items are fixed in S's current build; S3 stays FAIL on kappa evidence
  (now frozen, unverified independently), smoke and kill/resume.

## Work-order status (owner-set)

| Item | Status | Evidence |
|---|---|---|
| S1 fast installed half model | **PENDING** | `science/S1_S2_S3_REVIEW.md`; `speaker/parity/*.json` (CPU parity PASS; GPU parity landed `all_pass=false`, cause not isolated; 116-129 s/candidate) |
| S2 speaker score | **PENDING** | `science/S1_S2_S3_REVIEW.md`, `science/S2_REVIEW.md`; `speaker/S2_readout_v2.md` reviewed but `GRID` is not READY |
| S3 in-loop `speaker_v1` | **FAIL** | `science/S1_S2_S3_REVIEW.md`; kappa frozen 2026-12-12 but not independently verified; no smoke / kill-resume evidence |

Notes fixed by the owner on 2026-12-12:

- The wider-delay recommendation in `S1_S2_S3_REVIEW.md` is **withdrawn**. S is locking the delay
  to on-axis phase alignment at `fc`; the delay-grid finding is recorded as the reason for that
  change, not as a recommendation to widen the grid.
- The F-predicts-speaker statement is **withdrawn as a conclusion**: n = 6, one horn counted
  twice, provisional pre-re-score `L_spk`. It is repeated on the v2 scores in `S2_REVIEW.md`.
- M-B (H-only throat waist at the pinned dose) is **closed**, no r15 substitute.
- M-A is approved; its depth change (aperture matched, path length moves) is a confound and must
  be reported with every arm.

## S-ready gate (owner list, to run when S says ready)

Read `docs/evidence/campaign_rev6_2026-12-12/speaker/STATUS_S.md`, then check with evidence:

1. phase error at fc (the new alignment target and its measured residual);
2. cycle choice (which delay/LR branch is selected per case, and that it is not a boundary);
3. pre-EQ dip (crossover-null status before the common EQ);
4. all re-scored results (same stored cases, old vs new `L_spk`, identity unchanged);
5. kappa cohort (one case per independent horn+box, cohort and sha recorded);
6. angle refusal (gated horns get `UNSOLVED_VALUE`, no installed solve);
7. mesh sha in the cache key (installed mesh identity, not only design hash + box);
8. parity (S1 half-vs-full, two stored cases, one per mesh policy);
9. smoke run (10 candidates, real GPU, finishes);
10. kill/resume (interrupt mid-lineage, resume, no re-solve of stored fields).

## G1 - Arm D ten fav008_roll_v2 screens (CONFIGS READY)

All ten configs pass `tools/shape_check.py`, `run --dry-run`, and
`campaign_size_policy --config` (exit 0). Checks run 2026-12-12 from the main checkout.

| config | parent | h_exit | v_entry | dofs / 8900 | mouth W x H | depth | source |
|---|---|---:|---:|---:|---|---:|---|
| c1x_A_hx0.300_ve0.395 | A | 0.300 | 0.395 | 5508 | 500 x 390 | 274 | existing |
| c1x_A_hx0.490_ve0.395 | A | 0.490 | 0.395 | 5434 | 500 x 390 | 274 | existing |
| c1x_B_hx0.300_ve0.395 | B | 0.300 | 0.395 | 5406 | 500 x 390 | 265 | existing |
| c1x_B_hx0.490_ve0.395 | B | 0.490 | 0.395 | 5350 | 500 x 390 | 265 | existing |
| fav008_A_centre_hx0.395_ve0.395 | A | 0.395 | 0.395 | 5476 | 500 x 390 | 274 | new |
| fav008_A_ve030_hx0.395_ve0.300 | A | 0.395 | 0.300 | 5522 | 500 x 390 | 274 | new |
| fav008_A_ve049_hx0.395_ve0.490 | A | 0.395 | 0.490 | 5462 | 500 x 390 | 274 | new |
| fav008_B_centre_hx0.395_ve0.395 | B | 0.395 | 0.395 | 5398 | 500 x 390 | 265 | new |
| fav008_B_ve030_hx0.395_ve0.300 | B | 0.395 | 0.300 | 5405 | 500 x 390 | 265 | new |
| fav008_B_ve049_hx0.395_ve0.490 | B | 0.395 | 0.490 | 5330 | 500 x 390 | 265 | new |

Round driver coupling matches the 18 mm exit on every row; every row fits the exploration
envelope (soft penalty, `size_policy: report_only`). Estimate 79-88 s per screen from the dry-run
(TOOLCHAIN M3 estimate, not a measured time for these designs).

Prior evidence (already recorded, not repeated): the four c1x axial points lost to their parents
on screen J (rev55 `RESULTS_2026-12-11.md`, Group 1), and the D-package centre cell was never
solved. The ten screens answer the centre and v_entry questions; they are not a CMA search.

## G2 - official W1 replay of other horn types (done, CPU)

Tool `tools/analysis/rev6_g2_census.py`; outputs `science/G2_REPLAY.md` / `.json`. Pool: 8,555 stored occurrences (8,539 physical designs) from the Explorer DB, 80x50/compact briefs, outer
dimensions <= 520 x 420 x 350 mm, measured once with HOME_POLICY_V1.

| type | in window / unique | worst RMS median / p90 / min |
|---|---:|---|
| `sculpted_rosse_dir_v2p` | 1297 / 1701 | 2.89 / 4.16 / 1.79 |
| `fav008_roll_v2` | 238 / 782 | 4.04 / 7.58 / 3.08 |
| `sculpted_rosse_dir_v2f` | 97 / 279 | 3.17 / 4.23 / 2.58 |
| `osse_rollback` | 28 / 913 | 9.40 / 11.90 / 2.80 |
| `typology:biradial` | 0 / 160 | - (best near miss 6.21 at H 72.8 / V 55.2) |
| `v2p_throat_v1` add-on | 23 / 31 | 8.38 / 9.63 / 4.68 |
| `v2p_midbody_v1` add-on | 9 / 9 | 5.20 / 5.97 / 4.69 |

Reading: the archive's non-v2p types do not reach the v2p leader's 1.79-2.4 wobble. osse_rollback
has 2.0-2.8 deg designs that fail only the angle window (H 71.4-73.3 / V 55.1-60.2); the throat and
mid-body add-ons are not W1 wins. No promotion is made from this census.

## G3 - osse_rollback and biradial searches (READY, GPU_REQUEST above)

Full rationale, bounds table and preflight in `science/G3_NEW_SEARCHES.md`.
`osse_rollback` is a new identity (bounds changed: a_h 34-40, a_v 20-28, wrap 100-165, sf_ab
0.65-1.0, sf_amt 0-0.25, L 200-215; seed = the Home FAV-001 cousin). The a_v range stays 20-28
because the archived V 54.2 designs use a_v 27.1 with the morph; the owner's "narrower V" aim is
implemented through the realised V, not a lower a_v. Biradial resumes the same run with the same
controls and bounds, budget 160 (rule 5: ~20 generations).

## G4 - joint body + per-plane wall-correction family (READY, CPU proof done)

Family `sculpted_rosse_dir_v2p_wall_v1`; module
`hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py`, tests
`tests/test_v2p_wall_family.py` (7 passed), config
`examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml`. Full grounding, the
difference from the three settled negatives, construction math and acceptance in
`science/G4_PREREG.md`; parity receipt `science/G4_PARITY.json`.

- 13 v2p body knobs (leader seed) + 8 smooth radial wall amplitudes at u = 0.20/0.40/0.60/0.80,
  H and V separate (cos^2/sin^2 weights), bounds +/-6 mm, searched together (21 dims).
- Zero correction is bit-identical to the parent (inner and outer arrays); the parent is the Home
  leader 04d3561b8b20 (zero design: 479.169 x 317.080 x 274.657 mm, new family hash f1361970b235).
- Nonzero probe (+3 mm H / -2 mm V) meshes: source ring, lip and mouth unchanged, 4484 dofs.
- Preflight: 63/64 sampled designs valid (1 invalid_geometry), seed in box; size policy exit 0;
  dry-run OK, 4462 dofs, estimate 48 s/candidate, budget 260 ~208 min.
- A must add the one-line registry entry before the family can be queued (CONFIGS above).
