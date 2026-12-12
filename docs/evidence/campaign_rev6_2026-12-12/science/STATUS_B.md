# STATUS_B - Lane B science review and new geometry

Lane B, 2026-12-12. Evidence paths are under `docs/evidence/campaign_rev6_2026-12-12/`.

## SIGNALS

```
CONFIGS: READY v3 - Arm D screens (G1) + the G4 wall-correction family + SPK-12H/12L lineage
  parents; all CPU checks PASS.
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
  SPK lineage parents (Queue 2, speaker_v1 opt-in, 60 valid each):
    examples/typologies/campaign_rev6_2026-12-12/spk12h_7b8c.yaml  (4468 dofs, 454x311x279)
    examples/typologies/campaign_rev6_2026-12-12/spk12l_0523.yaml  (4723 dofs, 470x306x303)
    Both shape-check / size-policy / dry-run PASS; `search.fitness: speaker_v1` is now allowed
    (A's CONFIG_ALLOWLIST). Box comes from HORNLAB_SPEAKER_BOX; 12in = 12PR300.
  Brief for all: examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml
  (content sha16 f289e93c4d5e76ea).
  Files A may commit for this signal (all Lane B, untracked):
    hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py
    tests/test_v2p_wall_family.py
    tools/analysis/{rev6_fav008_star,rev6_g2_census,rev6_g4_wall_parity}.py
    examples/typologies/campaign_rev6_2026-12-12/{g3,g4,fav008_star,seedcheck}/**.yaml
    examples/typologies/campaign_rev6_2026-12-12/fav008_star/MANIFEST.json
    examples/typologies/campaign_rev6_2026-12-12/spk12h_7b8c.yaml
    examples/typologies/campaign_rev6_2026-12-12/spk12l_0523.yaml
    docs/evidence/campaign_rev6_2026-12-12/science/** (Lane B evidence, incl. this file)
    docs/evidence/campaign_rev6_2026-12-12/selection/COMPACT_SEED_CHECK.md
A_ACTION: two stale refusals in STATUS_A v-latest, both fixed on B's side already -
  (1) G3 `g3_osse_rollback_wideh_narrowv` was REFUSED on `seed in box: NO - g_L_mm=220 outside
      [200, 215]`. The config on disk has `g_L_mm: {lo: 200.0, hi: 220.0}` and seed 220.0 (B raised
      the hi bound per its refusal). Re-run, both now clean:
        .venv\Scripts\python.exe tools/search_preflight.py <config>   -> "Result: ok", no WARN/HARD,
          seed_outside_box [], 10 free dims
        .venv\Scripts\python.exe -m hornlab_search.search.campaign_size_policy --config <config>
          -> rc=0, brief f289e93c4d5e76ea, envelope exploration 650/507/390
      So the osse_rollback search is READY to queue under GPU_REQUEST v1.
  (2) `spk12h_7b8c.yaml` / `spk12l_0523.yaml` ARE named in CONFIGS v3 (paths above); the earlier
      "no signal names them" read predates v3. Both are commit-ready.
GPU_REQUEST: G3 + G4 READY v1 - one new osse_rollback search, one biradial resume, one G4 search.
  1) osse_rollback: examples/typologies/campaign_rev6_2026-12-12/g3/g3_osse_rollback_wideh_narrowv.yaml
     budget 160, ~126 min.
  2) biradial resume: runs/20261211T162622Z-screen-d7304f with
     examples/typologies/campaign_home_2026-12-11/biradial_home_fit.yaml --budget 160, ~65 min.
  3) G4 wall family: examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml
     budget 260, ~208 min; needs A's registry line and a new proven runtime copy first.
  Details: science/G3_NEW_SEARCHES.md and science/G4_PREREG.md.
S1: **PASS v2** - half vs stored full, sample-to-sample at the 51 stored frequencies (no
  interpolation). FAV-001 0.010 dB on-axis / 0.019 RMS60 / 0.160 deg beamwidth; LEAD-500 0.009 /
  0.013 / 0.170; dL_spk 0.0000 / -0.0001, same fc+slope; full rebuild sha matches both. Lane B
  re-derived FAV-001 (0.009519 / 0.019466 / 0.1604). Speed: 214.8 / 189.9 s half solve at 51
  frequencies; the search model stays the 28-frequency half at 116-129 s/candidate. Evidence
  `speaker/parity/*.json` v2 + `science/S1_S2_S3_REVIEW.md`.
S2: **PASS v2** - `speaker_l_spk_v2`, grid `g28_5dd2b042`, kappa 0.49933954412631865 / digest
  2fbd08b5547c2a89. Reviewed in `science/S2_REVIEW.md`: phase/cycle/dip/identity re-derived, kappa
  re-derived, GRID checked, cache grid id verified, S's 25 fitness tests pass.
S3: **FAIL v3** - the first smoke run (`runs/smoke_speaker_v1/20261212T054310Z-screen-75010c`) is
  invalid: every candidate returned `score_failed "solver_meta.angle_convention does not declare
  the H/V planes"` because the in-loop case record omitted `solver_meta`. S fixed it after the run;
  the fix needs a land and a fresh smoke. The kill/resume mechanics ran (kill at rows=2, no partial
  fields, resume) but on an invalid score, so they are not S3 evidence. S3 stays FAIL until a valid
  10-candidate smoke finishes and one kill/resume re-scores the finished rows from cache.
BO_TOOL_REVIEW: **PASS v2** - tools/analysis/rev6_bo_follow.py sha c9561330da59775f (S's signalled
  file). Round-trip 5/5 types with zero error, none left on CMA; trigger refusal clear (exit 2);
  fit 1.468 s / propose 0.259 s on 40 rows, 5.0 % GPU idle at batch 1; no solve/mesh/GPU; resume
  and identity unit tests pass (12/12). Condition: A's 3-solve smoke and one real resume before the
  first arm. Evidence: science/BO_ADAPTER_REVIEW.md.
```

## RESUME

If this chat is lost: re-read `lanes/PROTOCOL.md` (including the new §4b), this file, then (1) check
A's acknowledgement of `CONFIGS`/`GPU_REQUEST` and whether the Arm D screens, G3 and G4 jobs were
queued; (2) when S signals `rev6_bo_follow.py` testable, review it per §4b (coordinate round-trip
for fav008_roll_v2/osse_rollback/biradial/v2p/native v2, trigger as min_rows, fit-time measurement,
refusal below trigger) before the first BO arm; (3) wait for S's `GRID: READY`, the
identical-frequency parity rerun and the smoke/kill-resume, then run the ten-point S-ready gate and
re-review `science/S2_REVIEW.md`; (4) review S1 on the new parity and S3 on the smoke evidence;
(5) after each segment, check the top designs and supply the next config (PROTOCOL §4). G2, G3 and
G4 are done on CPU. Wait with `wait_lanes.py --lane B --timeout 1500` whenever no listed work is
ready.

## DECISIONS

- 2026-12-12, G1 Arm D: the four existing c1x configs are the h_exit axial points at centre
  v_entry (0.395) for parents A and B. The six new configs complete a 5-point star per parent
  (centre 0.395/0.395 plus the v_entry bracket 0.300/0.490 at h_exit 0.395). The full 2x2
  interaction in §8.4 would need four more cells (14 screens) and is deferred; the owner's
  ten-screen count in PROTOCOL §4a governs.
- 2026-12-12, statuses set by the owner: S1 PENDING, S2 PENDING, S3 FAIL. The earlier cache-mesh
  and unmeasured-angle FAIL items are fixed in S's current build; S3 stays FAIL on kappa evidence
  (now frozen, unverified independently), smoke and kill/resume.
- 2026-12-12, S2 kappa: S re-froze kappa on the **search grid** (28 samples, id g28_5dd2b042) at
  0.49933954412631865 (digest 2fbd08b5547c2a89) because `speaker_v1` adds kappa*F to the search-grid
  L_spk. I re-derived IQR(L)=0.1501472259, IQR(F)=0.1503458194, the same kappa and LOO 0.3827-0.6661.
  The old 0.280991 (full grid) is superseded. GRID is now READY (keep 28, g28_5dd2b042) and the id is
  in the cache identity. S2 was held only on the `KAPPA_STATUS` display string (stale LOO range,
  no grid id); it is not digest-covered, so S's text fix did not move the freeze (next entry).
- 2026-12-12, S2 **PASS v2** for `speaker_l_spk_v2` on grid `g28_5dd2b042`, kappa
  0.49933954412631865 / digest `2fbd08b5547c2a89`. Verified: phase residual <=2 deg (0 at 800,
  0.008 rad at 897.97), cycle k=0/1 with the selected-point margins >=0.164 cycles, SYS-18 42 FAIL
  / 7 SCREEN_ONLY of 49 independent cases, identity unchanged for 42 common cases, kappa re-derived
  exactly, cache grid id = installed grid id, S's 25 fitness tests pass. S's KAPPA v3 fixes the
  stale status string with the digest unchanged. S1 and S3 remain open.
- 2026-12-12, S3 first smoke **invalid**: `runs/smoke_speaker_v1/20261212T054310Z-screen-75010c`
  scored every candidate `score_failed "solver_meta.angle_convention does not declare the H/V
  planes"` because the in-loop case record omitted `solver_meta`. S fixed it; the run is not read,
  its two cached cases re-solve, and a fresh 10-candidate smoke + one kill/resume is required.
  S3 stays FAIL. (The kill/resume mechanics in that pause ran; they are not evidence on an invalid
  score.)
- 2026-12-12, CL-1 segment check (`runs/20261212T033943Z-screen-e1d1be`, 200 valid): best J
  1.4512 vs seed 1.6982; 123 W1-eligible; best strictly eligible `0bd4e9795ca3` J 1.4569
  (H 79.66/4.35, V 54.54/4.17, 347.5 x 345.7 x 252.6). **CL-1 closed for horn-only polishing**
  under §4a rule 2: the last 100 solves moved J by only 0.020 and worst-plane wobble 4.2445 ->
  4.2748 (no gain); no searched knob is pinned. Compact speaker parents: `11f1bdb1a69f` (best J,
  V 55.07) and `0bd4e9795ca3` (best strict); both pass the speaker |mean-80/50|<=5 gate, neither
  passes the <=4 deg compact wobble gate. Evidence `science/SEGMENT_CL1.md`.
- 2026-12-12, BO adapter **PASS v2**: `tools/analysis/rev6_bo_follow.py` sha c9561330da59775f.
  Verified in the Bayesian interpreter: round-trip zero error for fav008_roll_v2/osse_rollback/
  biradial/v2p/native v2, trigger refusal exit 2, fit 1.468 s + propose 0.259 s (5.0 % GPU idle at
  batch 1), no solve/mesh/GPU, 12/12 tests including resume and identity refusals. A may land it
  with the pending `BRIEF is not None` fix and run the 3-solve smoke; the first arms are
  `biradial_home_fit` and `freeform_osse_home_fit` (EPW 8 only; never pool the EPW 6 `biradial_fit`).
- 2026-12-12, PROTOCOL §4b (new): B's G3 order is now BO follow-up first for `freeform_osse_home_fit`
  (40 solves), `biradial_home_fit` (40) and `biradial_fit` (120). The new osse_rollback CMA is held
  until S's `tools/analysis/rev6_bo_follow.py` is reviewed and its 3-solve smoke passes; if the tool
  is late or fails twice, CMA continues and the reason is recorded. A's queued biradial CMA resume is
  a resume, not a new run, so it proceeds while the tool is late.

## Work-order status (owner-set)

| Item | Status | Evidence |
|---|---|---|
| S1 fast installed half model | **PASS v2** | `science/S1_S2_S3_REVIEW.md`; `speaker/parity/*.json` v2 (all_pass true, sample-to-sample; FAV-001 0.010/0.019/0.160, LEAD-500 0.009/0.013/0.170) |
| S2 speaker score | **PASS v2** | `science/S2_REVIEW.md`; `speaker/S2_readout_v2.md`; grid `g28_5dd2b042`, kappa 0.4993395 / `2fbd08b5547c2a89` |
| S3 in-loop `speaker_v1` | **FAIL v3** | `speaker/STATUS_S.md`; first smoke invalid (`solver_meta.angle_convention` missing in the in-loop case), fixed but not re-run; no valid smoke / kill-resume evidence |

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

1. phase error at fc (the new alignment target and its measured residual); **verified - <=2 deg, S2 PASS**
2. cycle choice (which delay/LR branch is selected per case, and that it is not a boundary); **verified**
3. pre-EQ dip (crossover-null status before the common EQ); **verified - 42 FAIL / 7 SCREEN_ONLY**
4. all re-scored results (same stored cases, old vs new `L_spk`, identity unchanged); **verified**
5. kappa cohort (one case per independent horn+box, cohort and sha recorded); **verified, re-derived**
6. angle refusal (gated horns get `UNSOLVED_VALUE`, no installed solve); **code + 25 tests pass**
7. mesh sha in the cache key (installed mesh identity, not only design hash + box); **verified in code**
8. parity (S1 half-vs-full, two stored cases, one per mesh policy); **verified - v2 all_pass true, re-derived**
9. smoke run (10 candidates, real GPU, finishes); **invalid v1: every candidate score_failed on
   missing solver_meta.angle_convention; S fixed it, rerun pending**
10. kill/resume (interrupt mid-lineage, resume, no re-solve of stored fields). **mechanics ran in the
   same pause but on the invalid score; needs the valid rerun**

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
0.65-1.0, sf_amt 0-0.25, L 200-220; seed = the Home FAV-001 cousin). **v2 fix 2026-12-12:** A's
preflight refused v1 because the parent seed `g_L_mm=220` was outside the `L 200-215` box; the L
upper bound is now 220 (`search_preflight --samples 32`: 32/32 valid, seed in box, result ok).
The a_v range stays 20-28 because the archived V 54.2 designs use a_v 27.1 with the morph; the
owner's "narrower V" aim is implemented through the realised V, not a lower a_v. Biradial resumes
the same run with the same controls and bounds, budget 160 (rule 5: ~20 generations); A has queued
that resume.

**PROTOCOL §4b order:** for these two types the BO follow-up comes before a new CMA. A's
eligibility scan (2026-12-12) confirms the four past-trigger lineages and the identity split:
`biradial_fit` is EPW 6 (120 valid) and must never be pooled with the EPW 8 `biradial_home_fit` (40
+ the 120 queued); the first BO arms are `biradial_home_fit` and `freeform_osse_home_fit` (both
EPW 8, distinct types). The queued biradial CMA resume is the CMA arm, not a second one. B reviews
S's adapter, A runs a 3-solve smoke, then the 60 TuRBO/60 CMA comparison. The new osse_rollback CMA
config above is the fallback if the tool is late or fails twice (BO never blocks the queue).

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
