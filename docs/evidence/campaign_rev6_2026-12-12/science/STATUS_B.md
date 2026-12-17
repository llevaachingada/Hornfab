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
    tools/analysis/rev6_segment_check.py  (CPU segment check: seed/best, eligibility, top rows,
      rule-2 first-half/last-half, bound pinning; reproduces SEGMENT_CL1.md exactly)
    tools/analysis/rev6_predicted_curves.py  (CPU export of on-axis / H,V beamwidth / balloon DI
      from a design's response.npz, used for build/PREDICTED_CURVES.md)
    examples/typologies/campaign_rev6_2026-12-12/g3/g3_biradial_widehmouth.yaml (new G3 box)
    examples/typologies/campaign_rev6_2026-12-12/g1/g1_follow_A_hvexit.yaml (G1 follow-up search)
    examples/typologies/campaign_rev6_2026-12-12/{g3,g4,fav008_star,seedcheck}/**.yaml
    examples/typologies/campaign_rev6_2026-12-12/fav008_star/MANIFEST.json
    examples/typologies/campaign_rev6_2026-12-12/spk12h_7b8c.yaml
    examples/typologies/campaign_rev6_2026-12-12/spk12l_0523.yaml
    docs/evidence/campaign_rev6_2026-12-12/science/** (Lane B evidence, incl. this file)
    docs/evidence/campaign_rev6_2026-12-12/build/** (finalist review, geometry packages,
      measurement plan, predicted curves + curves/*.csv)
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
S3: **PASS v5** - smoke v1c (`runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b`) is the
  first valid one: 16 rows, **15 `speaker_status: solved`** with real `l_spk` 2.826-2.931 and a
  `speaker/<hash>/{case.json,score.json,fields.npz}` each, one `angle_gate_failed` (the gate doing its
  job). Accounting is honest (`attempts 4, valid 3, speaker_invalid 1` on the resumed invocation).
  **Kill/resume proof PASSES** with the v4 checker: the pre-kill snapshot (`speaker/pre_kill.json`,
  2 rows / 2 solved case dirs) is byte-identical afterwards (same case.json mtime and seconds) and
  rows after the kill are n 2..15 with no candidate re-emitted. **Cross-run replay NOT TESTED**: the
  fresh-dir replay hit `GpuBusyError` because it ran while G4 held the GPU (the lock refused
  correctly); it costs one 2-minute run on an idle GPU and is a cost proof, not a correctness gate.
  Nits for S: `angle_gate_failed` should not count in `speaker_invalid`, and the checker scores that
  row FAIL when a gate refusal is an accepted outcome. **Queue 2 is unblocked.** Evidence
  `science/S1_S2_S3_REVIEW.md` S3 section.

BO_TOOL_REVIEW: **PASS v2** - tools/analysis/rev6_bo_follow.py sha c9561330da59775f (S's signalled
  file). Round-trip 5/5 types with zero error, none left on CMA; trigger refusal clear (exit 2);
  fit 1.468 s / propose 0.259 s on 40 rows, 5.0 % GPU idle at batch 1; no solve/mesh/GPU; resume
  and identity unit tests pass (12/12). Condition: A's 3-solve smoke and one real resume before the
  first arm. Evidence: science/BO_ADAPTER_REVIEW.md.
TO S (speaker_v1 validity accounting): the 07:32 smoke exposes a defect that the response.npz fix does
  not touch. 18 of 19 rows carry `ok: true` with `objective 1000.0`, `budget_counts` reports "valid,
  10 valid of 10 budget" and the CLI prints `search OK`. `hornlab_search/search/cma.py:budget_count`
  increments `n_valid` whenever `ev.error` is empty, and `speaker_fitness` returns
  `UNSOLVED_VALUE` as a value, so any systematic speaker failure (missing cabinet, wrong box, gate
  mismatch) burns the whole `budget_counts: valid` budget and reports a clean finish. Please give the
  failure a signal the counter sees (an error kind such as `speaker_refused`, or count
  `speaker_value >= UNSOLVED_VALUE` rows as `speaker_invalid` in `budget_counts`) and print
  `speaker_failed: N of M` in the summary line. The fitness stays 1000 for a failed speaker; only the
  accounting/reporting is wrong. Queue 2 should not launch until this and the response.npz fix are
  landed and a fresh `runs/smoke_speaker_v1c` is clean.
TO S (smoke acceptance checker): **ACCEPTED v4** - Findings 4 and 5 resolved and re-run by Lane B.
  v4 now matches the runner: the `snapshot` mode records only `status == "solved"` cases (it skips the
  in-flight `2dc2160a9f84` on the real run), the resume proof requires every pre-kill case byte
  identical (mtime_ns + seconds), and the cache-hit claim is a fresh-dir `--replay` that also compares
  `(config_name, config_sha, cma_seed)` from both `run.json` files. Selftest PASS (PASS / rewritten /
  solved twice / replay hit / replay re-solve / different seed), positive control 8/8 FAIL, 32
  problems, exit 1, snapshot on the real run `8 rows, 8 solved case dirs`, resume proof all
  `untouched`. This is the S3 gate; S3 itself stays FAIL v4 until the fresh smoke and kill/resume
  exist. Evidence `science/S3_CHECKER_REVIEW.md`.
NAMING (for A): every `home_w1_v1` run's optimized value is the search fitness **F** (the row's
  `objective`), not `J_v11`; `J_v11` sits in the same row and is never ranked against F. B's
  SEGMENT_CL1/CL3 notes and STATUS_B are corrected. A's `queue/segment_top4.json` labels the W1
  value as "J" (values 0.5896... for HL rows) - it should say F, and its numbers are not comparable
  with the CL-1/CL-3 F values (different briefs). Also FYI: J_v11 is not monotone with F - CL-3's
  best-F row has J_v11 4.9863 while `62222434dc22` (F 1.657) has J_v11 4.9652, so a J_v11 ranking
  would pick a different design.
NEEDS_OWNER: **two calls, both about GPU time, not about B's evidence.** (1) The 15 stopped
  `rev6c` items: A's 19:31 check-in asks you to "prune or deliberately revive" them. B's
  recommendation is to revive exactly three - `g4_v2p_wall_seed` resume to 260 (B's read of the 27
  rows says the seed still wins, so it is not yet a negative result), `e_v2`-adjacent nothing, and the
  `seedcheck_*` six - and prune the eight `seg_*` installed solves if Queue 2 is about to run, because
  they would spend GPU on horns that Queue 2 will re-solve installed anyway. (2) The GPU is currently
  held by the external HF audit (A's 19:31 check-in: 5107 MiB, 100 %, since 19:12), so nothing Rev 6.2
  can run this minute.
  B's own remaining items are queued behind the GPU and are small: the 2-minute S3 cross-run replay,
  the G4 resume, and the compact BO arm once A lands `rev6_bo_follow.py` + its 3-solve smoke.
G1: **DONE v1** - ten screens ran (`rev6_queue1c` `g1_*`, exit 0). The ten are NOT one score identity:
  the four `rev55_append/c1x_*` configs do not set `search.fitness: home_w1_v1` (their rows are v11 J,
  5.57-10.49), so their `best_J` cannot be ranked with the six new F values. Lane B recomputed W1
  offline from every stored `response.npz` (same 24-bin 250-8000 Hz grid, all planes valid). Result:
  parent A dominates B (mean worst-plane 4.49 vs 5.14); h_exit 0.395->0.490 flips sign between parents
  (A +1.98 deg worse, B 0.58 better), so the deferred 2x2 is the only way to resolve it; V is the
  problem (56.3-63.0 vs corridor 45-55) and the best usable point is `A/ve0.300` (V 53.65, worst 4.24).
  No promotion candidate. A should add the fitness key to the four c1x configs before any further
  comparison. **Follow-up config validated:** `examples/typologies/campaign_rev6_2026-12-12/g1/g1_follow_A_hvexit.yaml`
  (parent A, seed A/centre, h_exit/v_entry free across the screens' own bounds, budget 100, ~2.3 h at
  84 s/candidate; size rc=0, preflight ok, shape_check 5476/8900, dry-run OK). It searches the
  interaction continuously instead of ten more screens. Evidence `science/G1_STAR.md`.
The plan's compact delta is now **frozen at 0.10 deg** (`science/E_V2_COMPACT_DELTA.md`: verify run
  `e_v2_compact`, d_i -0.031/-0.123/-0.115/-0.118, SD 0.044, 2*SD 0.088 -> floor binds). Both A.9
  checkpoints ran with it: **CL-1 CONTINUE** (delta_best 0.0514, 1 new W1 cell) and **CL-3 CONTINUE**
  (delta_best 0.0000, 4 new W1 cells). A.9 CONTINUE does not reopen CL-1 for polishing under §4a.
GPU_REQUEST_EV2: **DONE v1** - E-V2 compact delta ran (verify run
  `rev6c/runs/20261212T033943Z-screen-e1d1be/verify`, 4 designs, exit 0). Lane B computed
  d_i = -0.0307 / -0.1226 / -0.1152 / -0.1176, SD 0.0440, 2*SD 0.0880, and **froze
  `delta_compact = 0.10 deg`** (the 0.10 floor binds). Both A.9 checkpoints were then run:
  **CL-1 CONTINUE** (delta_best 0.0514, 1 new W1 cell) and **CL-3 CONTINUE** (delta_best 0.0000,
  4 new W1 cells). Spec, estimator and the result: `science/E_V2_COMPACT_DELTA.md`.
BUILD: **HORN-SIDE DRAFTED v1** - plan 7.4 build packages, B's part:
  `build/FINALIST_REVIEW.md` (seven finalists reviewed against the promotion rule at plan line 125:
  Home `e914a2d42736` wobble 1.791 PASSES the <=3.0 gate; NO compact design passes the <=4.0 gate
  - best 4.275/4.352, CL-3 5.022 - so a compact package cannot be finalised from CL-1/CL-3),
  `build/GEOMETRY_PACKAGES.md` (three designs; CAD route = the existing `export_solid.py`,
  B-spline -> 3 mm offset -> 8 mm/118 mm OD flange -> mirror -> sections at `--bed-mm`; split
  4 quarters (compact) / 2 halves (Home) at bed 330; export NOT yet run; record defects listed),
  `build/MEASUREMENT_PLAN.md` (first-prototype bench plan, on-axis phase alignment at fc, polar/DI
  caveats, crossover/null check, repeatability), `build/PREDICTED_CURVES.md` + `build/curves/*.csv`
  (on-axis relative, H/V -6 dB beamwidth, balloon DI at 24 frequencies for the Home leader and both
  compact candidates; screen-class, no crossover/EQ/installed model). Cabinet drawing, BOM and
  crossover starting settings stay OPEN until Queue 2 produces an installed result; nothing here is a
  speaker claim.
G3_BIRADIAL: **SEGMENT READ v1, next box READY** - `g3_biradial_resume` ended at **116 valid of 160,
  stop `strict_draw_cap`** (config `max_attempts: 120` from the old 40-budget run, attempts 117/120;
  operational finding for A). Best F 2.8654 (`08ab973b5fff`, H 73.69/6.71 V 56.45/6.06, worst 6.706);
  **0 corridor hits, 0 speaker-gate rows**; not converged (F 3.89 -> 2.87 in the last 60). The top 10
  pin `h_rm_mm` at hi 7/10, `v_rm_mm` at lo 4/10, `h_a_deg` at hi 3/10 - the box is binding. New
  config `examples/typologies/campaign_rev6_2026-12-12/g3/g3_biradial_widehmouth.yaml` (new run,
  h_rm 190-235, h_a 33-40, v_rm 136-185, h_n/v_n 3.5-7, seed = incumbent, budget 100, attempts 300;
  c>=0 checked at every corner; size rc=0, preflight ok, shape_check 3772 dofs, dry-run 68 s/cand).
  Recommended order: seed 1 solve then the 4b TuRBO arm (old rows lie inside the new box), else CMA
  100; if it again ends with 0 corridor hits, close biradial for Home. Evidence
  `science/G3_BIRADIAL_SEGMENT.md`.
G4_WALL: **SEGMENT READ v1 (27 of 260), resume recommended** - `g4_v2p_wall_seed` ran 20.8 min in
  `runs/20261212T170210Z-screen-b615db` (27 valid, 0 refusals, 21 controls) and was **stopped with the
  night** at 12:22:58 ET (`STOP` file, exit 1 = that stop, no traceback). Seed `20247d07ab7e` is
  still best: F 0.68485, H 77.47/1.77, V 50.84/2.14, worst **2.143**, 479.2 x 317.1 x 274.7 mm; the
  best wall-modified candidate is 0.089 F worse. No bound pinned; wall amplitudes explore +-1.8 with
  no sign pattern. Zero correction still wins, but 26/260 is not a verdict. Next: resume the same run
  to 260 when the GPU frees; no re-bound, no second config. Evidence `science/G4_WALL_SEGMENT.md`.
SEGMENTS: **CL-1 closed (converged), CL-3 open (not converged)** - CL-3 `cl3_a6b3` finished 200/200
  valid, best F 1.64856 (`284dd1a741e9`, H 77.81/5.02 V 54.44/4.64, worst 5.022, 346.3x279.2x213.2),
  84 W1-eligible, no pinned control; last-100 rule-2 test says still improving (-0.030 F, -0.447 deg
  worst-plane). Next: §4b pair (60 TuRBO + 60 CMA resume to 260) or a strict resume at 260.
  Evidence `science/SEGMENT_CL3.md`; CL-1 in `science/SEGMENT_CL1.md`.
BO_ARMS: **READY v1** - the section 4b order is pinned with exact commands in science/BO_ARM_PLAN.md.
  Trigger = max(20, 3 x searched controls); all three arms already clear it:
    freeform_osse_home_fit  runs/20261211T160728Z-screen-b0a825  EPW 8  8 controls  24 needed  40 valid
    biradial_home_fit      runs/20261211T162622Z-screen-d7304f  EPW 8  7 controls  21 needed  40 valid
    biradial_fit           runs/20261211T142129Z-screen-fcaaa2  EPW 6  8 controls  24 needed 120 valid
  Budgets: 60 TuRBO solves per arm, matched by 60 CMA solves from the same set and score (section 4b
  "What runs"); the 40/40/120 in that paragraph are the existing training sets, not budgets. The one
  3-solve smoke goes on arm 1, then a real resume with no new solve. `biradial_fit` (EPW 6) never
  appears in an EPW 8 arm's `--run` list.
  Conflict recorded, not silently resolved: A's G3 biradial resume (`--budget 160`, +120 solves) is
  already queued, so arm 2's CMA side would be 120. Either trim it to 60 (60/60) or run 120 TuRBO
  (120/120); B recommends 120/120 to avoid a strict-resume mismatch. A/owner picks.
  A names the runtime copy, sets PYTHONPATH to it, passes the run dirs as absolute paths, and the
  tool writes `<COPY>/runs/bo_follow/<run_id>/`. BO arms are CPU proposals and never block the queue.
```

## RESUME

If this chat is lost: re-read `lanes/PROTOCOL.md` (including §4b), this file, then:

1. **State as of 2026-12-13 22:40 ET.** S1 **PASS v2**, S2 **PASS v2**, S3 **PASS v5** (smoke v1c + kill/resume; replay gap named)
   the smoke at 01:05 ET; the fix is in S's tree, needs A's second land, then a FRESH
   `runs\smoke_speaker_v1b` + one kill/resume; accept with `speaker/smoke_check.py` v4, reviewed and
   accepted in `science/S3_CHECKER_REVIEW.md`). BO tool PASS v2 and its arms pinned in
   `science/BO_ARM_PLAN.md` (60 TuRBO per arm; arm 2 may be 120/120 if the queued 120-solve CMA resume
   stands). CL-1 closed (converged); CL-3 open (not converged, next = §4b pair or resume to 260). Queue
   rev6_queue1b ended (identity gate PASS); `rev6_queue1c` is staged but paused on its `PAUSE` file and the GPU
   is idle. G1 ten screens, G3 biradial resume and G4 are in 1c; `g3_osse_rollback_wideh_narrowv` is
   NOT in 1c and is ready to queue now that its preflight passes.
2. **Next checks when work lands:** (a) S3 on a valid smoke with the v4 checker (snapshot before the
   kill, `--replay` after); (b) A's landing of `rev6_bo_follow.py` + 3-solve smoke + one resume;
   (c) after each G1/G3/G4 job, the top designs and the next config (PROTOCOL §4) with
   `tools/analysis/rev6_segment_check.py`.
3. **Never:** rank F against J_v11; pool `biradial_fit` (EPW 6) with EPW 8 rows; treat the `J` column
   in `queue/segment_top4.json` as a v11 J (it is F); re-bound a search whose knobs are not pinned.
4. Wait with `wait_lanes.py --lane B --timeout 1500` whenever no listed work is ready.

## B FINAL STATE (2026-12-13 22:45 ET)

Done and evidenced:

| item | evidence |
|---|---|
| S1 review | **PASS v2**, re-derived by B (`S1_S2_S3_REVIEW.md`, `speaker/parity/*.json`) |
| S2 review | **PASS v2** (`S2_REVIEW.md`, kappa 0.4993395 / grid `g28_5dd2b042`) |
| S3 review | **PASS v5** - smoke v1c: 15 solved rows with real fields, kill/resume snapshot proof, honest accounting; cross-run replay NOT TESTED (GpuBusy) |
| S3 acceptance checker | checker v4 reviewed and accepted (`S3_CHECKER_REVIEW.md`) |
| G1 star | ten screens read out; W1 recomputed offline because four configs carry the v11 J, not F (`G1_STAR.md`) |
| CL-1 | converged, closed for polishing; compact parents named (`SEGMENT_CL1.md`) |
| CL-3 | not converged; next = 4b pair or resume to 260 (`SEGMENT_CL3.md`) |
| G3 biradial | segment read; box is binding; new config validated (`G3_BIRADIAL_SEGMENT.md`) |
| BO arms | tool PASS; four arms pinned with exact commands (`BO_ARM_PLAN.md`) |
| E-V2 | **DONE** - verify run `e_v2_compact`: SD 0.044, 2xSD 0.088 -> **delta_compact frozen at 0.10**; both A.9 checkpoints run (CL-1 CONTINUE, CL-3 CONTINUE) (`E_V2_COMPACT_DELTA.md`) |
| G4 wall family | 27 of 260 rows, stopped with the night; seed still best (F 0.685, worst 2.143); resume recommended (`G4_WALL_SEGMENT.md`) |
| build packages | finalist review + geometry/CAD split + measurement plan + predicted curves (`build/*.md`, `build/curves/*.csv`); cabinet/BOM/crossover open until an installed result exists |

Remaining, all small and GPU-bound (see NEEDS_OWNER): the 2-minute S3 cross-run replay, the G4
resume to 260, and the 4b BO arm once A lands the tool. The final two build packages (cabinet, BOM,
crossover settings) need Queue 2 installed results; Queue 2 is **no longer gated by S3**.

Not B's to do: git, queue mutations, GPU launch, any threshold or acceptance-limit change.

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
- 2026-12-12, S3 acceptance checker `speaker/smoke_check.py` reviewed across v1-v4 and accepted at v4.
  v1 `--expect-hit` only required one hit (weaker than its docstring); v2 fixed that but required
  pre-kill designs to re-appear with `speaker_cache: "hit"`, which the real `--resume` never does (A's
  run: n 0..7 unique, all `solved`, 8 distinct cases, pre-kill case mtimes unchanged); v4 adopts the
  snapshot-and-compare proof (pre-kill `case.json` mtime_ns + seconds must be identical) plus a
  fresh-dir `--replay` for the genuine cache hit. v4 snapshots only `status == "solved"` cases, so a
  candidate killed mid-solve (the real run has one: `2dc2160a9f84`) is not counted as solved evidence.
  Lane B re-ran: selftest PASS, positive control 8/8 FAIL / 32 problems / exit 1, snapshot
  `8 rows, 8 solved case dirs`. A resumed good run can no longer be failed by the checker, and a
  re-solve can no longer pass it. Evidence `science/S3_CHECKER_REVIEW.md`.
- 2026-12-12, G3 biradial resume identity checked by Lane B against the run (CPU, read-only):
  `runs/20261211T162622Z-screen-d7304f/run.json` vs
  `examples/typologies/campaign_home_2026-12-11/biradial_home_fit.yaml` - all 10 bounds identical
  (no bound changed, no lo==hi flip), `mesh`, `source`, `fidelity`, `search` (fitness `home_w1_v1`,
  sigma0 0.1), `generator`, `symmetry`, `driver`, `mounting` and `brief_path` all equal; the only
  differences are resolved-vs-declared representation (`run.json` carries the brief and the `cd`
  objective inline, the YAML declares `objective: null`). So the queued 120-solve resume is the same
  search, as A stated, and the 40 stored rows stay in the same cohort.
- 2026-12-12, S3 **FAIL v4** on the 07:32 fresh smoke `runs/smoke_speaker_v1b/20261212T123200Z-screen-a734ae`:
  19 rows = 9 cross-run horn-cache hits + 10 new solves; the seed row is solved (`l_spk` 2.9141) and
  18 of the 19 rows `score_failed "no standalone horn response (response.npz + metrics.json) for
  design <hash>"` (in-loop `designs/<hash>/response.npz` was written after the speaker score; S's v7
  fix writes it first), with one `angle_gate_failed`. Separate
  runner defect found by B in the same run: **18 of 19 rows are `ok: true` with objective 1000.0,
  `budget_counts` "10 valid of 10", CLI `search OK`** - `cma.budget_count` counts `n_valid` from
  `ev.error`, and `speaker_fitness` returns `UNSOLVED_VALUE` as a value, so a speaker search can
  consume its whole budget on penalties and report success. Queue 2 needs a speaker-failure signal
  the counter sees and a `speaker_failed: N of M` summary line (accounting only; no threshold change).
  Evidence `science/S1_S2_S3_REVIEW.md` S3 section.
- 2026-12-12, naming correction (owner vocabulary F vs J): CL-1/CL-3 are `home_w1_v1` searches, so
  the optimized number is **F** (row `objective`), and `J_v11` is a separate value in the same row.
  B had called F "J" in `SEGMENT_CL1.md`, `SEGMENT_CL3.md` and the entries below; corrected in place
  with the `J_v11` of each quoted design (CL-1 best 4.9987, CL-3 best 4.9863). The two are not
  monotone (CL-3's `62222434dc22` has a better `J_v11` 4.9652 at a worse F 1.657), which is itself a
  reason never to rank one against the other. A's `segment_top4.json` has the same label issue.
- 2026-12-12, CL-3 segment check (`runs/20261212T060645Z-screen-54599b`, 200 valid, 0 refusals,
  18.5 s/candidate): seed F 1.93586 -> **best F 1.64856** (`284dd1a741e9`, n=178, J_v11 4.9863), 84 W1-eligible; the
  best row is also the best strictly eligible (H 77.81/5.02, V 54.44/4.64, worst **5.022**,
  346.3 x 279.2 x 213.2 mm). No free control pinned. **Not converged** under §4a rule 2: last 100
  moved F by -0.030 and worst-plane 5.4690 -> 5.0217 (-0.447 deg). Next for this lineage is the §4b
  matched pair (60 TuRBO + 60 CMA resume to 260), else a strict resume at 260; no re-bound. CL-3 is
  not a speaker parent (wobble 5.02). Evidence `science/SEGMENT_CL3.md`, tool
  `tools/analysis/rev6_segment_check.py`.
- 2026-12-12, CL-1 segment check (`runs/20261212T033943Z-screen-e1d1be`, 200 valid): best F
  1.4512 (J_v11 4.9987) vs seed F 1.6982; 123 W1-eligible; best strictly eligible `0bd4e9795ca3` F 1.4569
  (H 79.66/4.35, V 54.54/4.17, 347.5 x 345.7 x 252.6). **CL-1 closed for horn-only polishing**
  under §4a rule 2: the last 100 solves moved F by only 0.020 and worst-plane wobble 4.2445 ->
  4.2748 (no gain); no searched knob is pinned. Compact speaker parents: `11f1bdb1a69f` (best F,
  V 55.07) and `0bd4e9795ca3` (best strict); both pass the speaker |mean-80/50|<=5 gate, neither
  passes the <=4 deg compact wobble gate. Evidence `science/SEGMENT_CL1.md`.
- 2026-12-12, BO adapter **PASS v2**: `tools/analysis/rev6_bo_follow.py` sha c9561330da59775f.
  Verified in the Bayesian interpreter: round-trip zero error for fav008_roll_v2/osse_rollback/
  biradial/v2p/native v2, trigger refusal exit 2, fit 1.468 s + propose 0.259 s (5.0 % GPU idle at
  batch 1), no solve/mesh/GPU, 12/12 tests including resume and identity refusals. A may land it
  with the pending `BRIEF is not None` fix and run the 3-solve smoke; the first arms are
  `biradial_home_fit` and `freeform_osse_home_fit` (EPW 8 only; never pool the EPW 6 `biradial_fit`).
- 2026-12-12, PROTOCOL §4b (new): B's G3 order is now BO follow-up first for `freeform_osse_home_fit`
  (40 stored), `biradial_home_fit` (40) and `biradial_fit` (120) - those three numbers are the
  existing training sets in the Order paragraph, **not** arm budgets; each arm's budget is the "What
  runs" rule of 60 TuRBO + 60 CMA from the same set and score. The new osse_rollback CMA is held
  until S's `tools/analysis/rev6_bo_follow.py` is reviewed and its 3-solve smoke passes; if the tool
  is late or fails twice, CMA continues and the reason is recorded. A's queued biradial CMA resume is
  a resume, not a new run, so it proceeds while the tool is late. Budget conflict recorded in
  `science/BO_ARM_PLAN.md`: the queued resume adds 120 solves, so arm 2's matched pair is either
  60/60 (trim the resume) or 120/120; B recommends 120/120 to avoid a strict-resume mismatch, and
  A/owner picks.
- 2026-12-12, section 4b arms pinned (`science/BO_ARM_PLAN.md`): trigger `max(20, 3 x controls)` is
  already cleared by all three lineages (40 ≥ 24, 40 ≥ 21, 120 ≥ 24); free-control counts read from
  each run's `config.yaml` bounds with `lo < hi` are 8 / 7 / 8; `biradial_fit` is EPW 6 and is trained
  alone. The first 3-solve smoke and the resume-with-no-new-solve go on `freeform_osse_home_fit`.
- 2026-12-12, G3 osse_rollback config re-validated after A's preflight refusal: `g_L_mm` bound hi is
  220.0 with the seed at 220.0, `search_preflight` -> `Result: ok` with no WARN/HARD and
  `seed_outside_box: []`, `campaign_size_policy` rc=0 (brief `f289e93c4d5e76ea`, 650/507/390
  exploration). The refusal read an older 215 hi; the search is ready to queue.

## Work-order status (owner-set)

| Item | Status | Evidence |
|---|---|---|
| S1 fast installed half model | **PASS v2** | `science/S1_S2_S3_REVIEW.md`; `speaker/parity/*.json` v2 (all_pass true, sample-to-sample; FAV-001 0.010/0.019/0.160, LEAD-500 0.009/0.013/0.170) |
| S2 speaker score | **PASS v2** | `science/S2_REVIEW.md`; `speaker/S2_readout_v2.md`; grid `g28_5dd2b042`, kappa 0.4993395 / `2fbd08b5547c2a89` |
| S3 in-loop `speaker_v1` | **PASS v5** | smoke v1c: 15 solved, kill/resume snapshot proof, accounting fixed; cross-run replay NOT TESTED (GpuBusy) |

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

## G1 - Arm D ten fav008_roll_v2 screens (RUN; read-out in G1_STAR.md)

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

## G3 - osse_rollback and biradial searches

Biradial: resumed and read (116 valid of 160, `strict_draw_cap`; new box config validated; see
`G3_BIRADIAL_SEGMENT.md`). osse_rollback: config re-validated after A's stale refusal (preflight
`Result: ok`, size rc=0) and **not queued** - it is absent from `rev6_queue1c`.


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
