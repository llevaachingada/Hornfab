# Directional geometry optimization program - state, ledger, handoff (2026-11-30)
Owner of this file: senior directional-program agent. Updated in place; newest facts win. Read 10, 11, 12 first.
**NIGHT 2026-11-30: the local orchestrator plan and decision rules are in [14_NIGHT_HANDOFF_ORCHESTRATOR_2026-11-30.md](14_NIGHT_HANDOFF_ORCHESTRATOR_2026-11-30.md); sections 1-4 below are historical (afternoon), sections 5-9 the ledger. The orchestrator writes section 10.**

## 1. Live GPU queue (detached, `HORNLAB_GPU_LOCK=refuse` via the queue)
| order | night | content | status |
|---|---|---|---|
| 1 | dt_A4_calib_2026-11-30 (+ _ts_) | V2/V3/V4 matched calibration + mesh ladder | DONE (runs/dt_A4_calib_2026-11-30/README.md) |
| 2 | dt_A4_e6_sobol_2026-11-30 | 32 scrambled-Sobol V4 E6 single evals (seed 31930; 1 generator refusal recorded) | DONE |
| 3 | dt_A4_e6_cma1_2026-11-30 | V4 E6 CMA s55, s56 (48 valid target) | s55 stopped at 30 by the bound-pin guard (crest radius at kernel floor 3.175 mm); s56 running |
| 4 | dt_A4_base_bld_2026-11-30 | parent baselines E6/L3/L4b (directional_parent_v1), V5 seeds s71-73, BLD L3/L4b CMA pilots 40 each | queued |
| 5 | dt_parent_fav_home700_2026-11-30 | FAV-001/008/010 best designs under the E6 campaign identity | queued |
| 6 | dt_A4_e6_cma2_2026-11-30 | s55 resume +18, s57, s58 (job pin_ignore crest radius only) | queued |
Controllers chain by -WaitPid; see runs/nights/queue_*.log. Never insert a job without re-reading the queue logs.

## 2. Decisions taken (with evidence)
- Mesh policy: EPW8 + rear 1.5 for V4/V5 8 kHz screens (calibration table); throat-only refinement not adopted.
- Pin guard on s55: genuine. The best 8 kHz designs want the sharpest crest the V4 kernel allows; the kernel floor
  cannot be widened, so only that knob is pin-ignored (2026-11-16 pin_ignore rule). All other pin guards stay.
- FAV J values in FAVORITES.yaml (2.07/2.27) are on the 900 Hz open115 brief at EPW6 - NOT comparable with the
  700 Hz directional lane. Matched re-evaluation queued (night 5). FAV-001 is on the same 700 brief (J 5.00 at
  its own mesh) vs ~7.0 for the best directional V2/V3 rows: if the matched baseline confirms ~2 J, the E6 parent
  is the wrong base for the home task, and constriction work should move to the better parents.
- V5 is a separate identity (doc 12). Variable fillet (owner request) = crest_growth exponent.

## 3. Data products
- Ledger: `python -m tools.analysis.dt_campaign_ledger` -> docs/evidence/directional_campaign_2026-11-30/
  (ledger.jsonl/csv, summary.md, descriptor_cache.json). Every attempt incl. refusals; realized geometry rebuilt
  from the saved recipe; HF gate = null unless measured.
- BO: B1 multi-config pooling (bo/config_pool.py, now schema v2 by a concurrent writer), study_cohort repeatable
  --config, A2_v2 cohort (5 configs, 169 unique rows; v1 proof -> rebuild under v2 before use).
- Offline validation: tools/analysis/metric_bo_loro.py (leave-one-CMA-run-out, scalar vs metric composite).

## 4. Next actions (in order)
1. Review CMA1/BLD/V5-seed/FAV baselines when done; ledger rebuild; per-parent improvement vs own baseline.
2. Stratified HF verification (12-20 designs across J quantiles and descriptor clusters incl. poor ones) via the
   gate-2 ladder/sweep route, exporting V4/V5 resolved grids as case dirs (rows.npz). HF labels separate from 8 kHz J.
3. If FAV-001 baseline confirms the gap: build the parent adapter for its construction (Crowe-X OSSE, its own
   resolver) and test V5-style true-waist constriction there with a matched control; same for FAV-008/010
   (sculpted_rosse_meridians_v1) on their own brief AND on the home700 identity, kept as separate tasks.
4. V5 CMA (40 valid) after the seed screen if competitive; V5 BO surface capability only after its own tests.
5. BO: rebuild A2_v2 cohort under config_pool v2, LORO result -> decide metric vs scalar arm for the V4 cohort.

## 5. Findings log (newest last)
- 15:50 Ledger first build (341 attempts; V2 cohort 169 unique = audit). V4 (100 CMA+Sobol rows):
  realized H-min radius = commanded - 2.43 mm median (range -4.56..0), realized station 15.4 mm upstream (range
  -24..-0.6). Spearman(J, commanded waist radius) +0.12 vs Spearman(J, REALIZED H-min) -0.76 and (J, V/H aspect at
  the realized waist) +0.75: the 8 kHz v11 J rewards LESS H constriction / a less slot-like throat, and the V4 knob
  is nearly uninformative about the geometry it produces -> train BO on realized descriptors or V5 coordinates; do
  not interpret V4 knob trends physically. Commanded crest R correlates +0.58 with J (sharper better; CMA pins the
  3.175 mm floor). The grid-measured transverse crest radius (1.9 deg azimuth sampling, at the realized waist, 15 mm
  from the circle station) is NOT a reliable crest measurement yet (rho -0.23); use the continuous model.
- Area: in every V2/V4 design the minimum section area is the source plane (ratio 1.0): the directional
  "constriction" is an area-non-decreasing reshaping (H narrows, V/diagonals widen), never an area pinch. Descriptor
  degenerate on this cohort; next: area relative to the parent at the same z.
- Consequence for the program: within the 8 kHz-topped J the constriction pays no dividend on E6; its purpose
  (H pattern control / oblique-sector behaviour above 8 kHz) can only be judged by HF evidence. Stratified HF
  verification (incl. weak/strong constriction and sharp/round crests) is therefore the highest-value GPU work after
  the queued baselines - more than additional 8 kHz CMA on E6.

## 6. CONTINUATION BLOCK (written 15:56 EST for context compaction; read this first)
**Queue chain (detached controllers, each waits on the previous):**
cma1 (runner pid 59472; s55 done=30 rows pin-stopped, s56 running `runs/20261130T202744Z-screen-222771`)
-> ctrl 50220 `dt_A4_base_bld_2026-11-30` (parent baselines E6/L3/L4b via directional_parent_v1; V5 seeds s71-73;
   BLD L3 s61 + L4b s62 CMA 40 each) -> ctrl 57724 `dt_parent_fav_home700_2026-11-30` + `dt_A4_e6_cma2_2026-11-30`
   (s55 resume +18, s57, s58; pin_ignore crest radius) -> ctrl 46956 `dt_hf_v4_sweep_2026-11-30` (15 gate-2 sweeps).
Logs: runs/nights/queue_*.log, runs/nights/<night>/summary.jsonl. Status: `.venv\Scripts\python.exe tools/night_status.py`.
**When a night finishes:**
1. Rebuild ledger: `.venv\Scripts\python.exe -B -m tools.analysis.dt_campaign_ledger` (cached by design hash).
2. Baselines: compare each parent's CMA best vs its own `dt_parent_*` row (same identity). FAV-001/008/010 home700
   baselines decide whether the E6 lane parent is the wrong base (FAV-001 was J 5.0 on the same brief at its own mesh).
3. HF gate: `.venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate sweep --dir runs/dt_hf_bank_2026-11-30_ladder_hf_sweep`;
   join gate results to ledger rows by design_hash (case id `hf_v4_<design_hash>`); analyse HF vs realized
   descriptors (h_min, aspect, crest R) - the key question is whether constriction/rounding buys anything above 8 kHz.
4. V5: if seeds s71-73 competitive vs E6 baseline -> `tools/search_preflight.py <cfg> --samples 64`, then a V5 CMA
   night (40 valid). L3 V5 seed config ready: examples/typologies/directional_throat_2026-11-30_true_waist/dt_A5_bld_l3_s81.yaml.
**CPU jobs that were running at 15:56 (output buffered until exit):**
- LORO metric-vs-scalar validation: bayes-venv `-m tools.analysis.metric_bo_loro --cohort runs/dt_bo_cohorts_2026-11-30/a2v2
  --config examples/typologies/directional_throat_2026-11-29/dt_A2v2_s21.yaml --out runs/dt_bo_cohorts_2026-11-30/a2v2_loro`
  -> loro.json. NOTE cohort proof is config_pool v1; the LORO tool does not use the proof, but the formal intake must be
  rebuilt under config_pool v2 (`python -m tools.analysis.study_cohort --config <s17..s21> --dataset dataset --out ...`).
- build_native_training_set probe on the same cohort (expected to now fail-closed on the v1 proof: OK).
**Files created/changed this session (none committed; no git ops by this agent):** tools/analysis/{throat_res_arm,
dt_calibration_compare,dt_campaign_ledger,metric_bo_loro}.py; tools/geometry/{sobol_seed_configs,directional_throat_v5_config,
dt_hf_export}.py; hornlab_search/design/generators/{_directional_throat_v5,directional_throat_v5_family,
directional_parent_family,directional_throat_v5g_family}.py (+ family_registry `_added` append); hornlab_search/bo/config_pool.py
(now v2, edited by another writer); bo/data.py + tools/analysis/study_cohort.py (B1 multi-config); tests
test_directional_throat_v5.py, test_bo_config_pool.py (+ registry tuple); configs under examples/typologies/
directional_throat_2026-11-30_{true_waist,parents,finite_arc/sobol_e6}; docs 12, 13; ACTIVE_STATE; NOTES_FOR_SENIOR.
Tests: V5/V4/registry/pool/BO-cohort suites pass (86 + 36). Needs INDEX/CODE_MAP lines + CONTINUITY/ISSUES on commit.
**Key findings so far:** EPW8+rear1.5 OK for V4 (calibration). V4 knobs != realized geometry (waist -2.4 mm, -15 mm
upstream); 8 kHz J prefers weaker H constriction + sharper crest; no design pinches area. V5 = exact true waist,
parent-relative depth, variable fillet (crest_growth), cond ~29. V5/V5g apply to H-minor slot parents (E6, BLD); FAV-001
is H-major everywhere -> needs a different (lobe-controlled) construction.
- 16:00 Matched baselines (home700 v11, EPW8, rear 1.5, canonical route): E6 parent 7.975; BLD L3 parent 14.33;
  L4b parent 11.45. Improvement vs own parent: V2 best 7.017 (-0.96), V4 best 7.575 (-0.40, s55), V5 seeds
  s72 7.936 (-0.04; shallow depth .10, R 4, gamma 0), s71 8.755, s73 9.307 (deep/round). BLD parents start ~3.5-6.4 J
  behind E6 on this brief: their BLD-like H slot (aspect 4.5:1 at z 40) is strongly penalised by the 8 kHz home700 J.
- 16:00 CMA s56 stopped by the bound-pin guard at 39 valid: 3/6 top at the HIGH limit of g_dt4_waist_radius_mm (16 mm,
  weakest constriction). With s55 pinning the sharpest crest, both runs say the 8 kHz-J optimum on E6 is LESS sculpt
  (but more than none: V4/V2 beat the bare parent). Not widened: it would walk back toward the parent; the decisive
  question is HF (night dt_hf_v4_sweep). s57/s58 (CMA2) will probably pin similarly; their rows are still useful BO data.
- 16:00 Formal intake: build_native_training_set on the pooled A2_v2 cohort returned status ok, 169 observations,
  0 refused, 5 configs (s17-s21) - it did NOT fail-closed on the v1 proof as expected; check whether bo/data.py
  still validates via the old pool path (another writer's v2 validate_cohort_pool not yet wired). Runtime 43 min.
- 16:05 LORO (leave-one-CMA-run-out, A2_v2, 169 rows, runs/dt_bo_cohorts_2026-11-30/a2v2_loro/loro.json): both
  arms predict held-out runs well (pooled Spearman scalar 0.982 / metric 0.983, MAE 0.045 / 0.045). Metric
  composite: better top-decile recall (0.76 vs 0.65) but worse 95% coverage (0.88 vs 0.92; overconfident,
  weakest component offaxis_smooth 0.89). Both put the true best in the predicted top 10% in every fold.
  Decision: no clear winner; metric arm only with a coverage fix (recalibrate / inflate offaxis_smooth noise);
  scalar remains the default arm. Neither surrogate is the bottleneck on V2 - the E6 V2 landscape is easy.

## 7. Directivity review and program redirect (16:30, owner: improve V control to 1 kHz, off-axis, overall directivity; 80x50 baseline)
Evidence: docs/evidence/directivity_review_2026-11-30/{isobars.png,beamwidth.png,beamwidth.json} (tools/analysis/isobar_compare.py).
-6 dB V beamwidth at 1065 Hz (target 50): E6 parent / V2 / V4 100 deg (identical below 3 kHz - the throat sculpt does not act
there); BLD L3 112; FAV-010 matched 59; FAV-008 matched 58; OSSE ext-throat 59; R3_6 (verify) ~62. Mouth height: E6 292 mm,
BLD 290, FAV-008/010 436-443 (brief max 480). Keele (d = 25000/(theta f), m/deg/Hz): 50 deg at 1 kHz needs ~500 mm;
292 mm controls 50 deg only down to ~1.7 kHz - exactly where E6 V reaches ~52. The E6/BLD parents physically cannot meet
the V target below ~1.7 kHz; the directional throat lane cannot fix that.
Matched home700 baselines (same identity): FAV-010 4.07, FAV-008 4.20 vs E6 7.98. Other families on this brief reach
3.1 (OSSE ext throat, screen) / 2.69 (R3_6 verify).
Remaining defects on the good parents: H waistband (FAV H 60-64 deg at 0.8-1.1 kHz vs 80 target; classic midrange
narrowing of a CD horn below its mouth limit) and a V pinch/rebound (44 at 1.7 kHz -> 57 at 2.3 kHz).
Decision: E6 throat CMA stops after the already-queued batch; directivity work moves to the R-OSSE meridian family
(FAV-008/010: per-meridian angle, rollback/finish, height up to 480, width up to 600) on the home700 identity. Levers per
literature: mouth height (V low limit), mouth flare / rollback (Keele hybrid secondary flare, Geddes OS termination)
for waistband and off-axis ripple; throat shaping only for >3 kHz behaviour (pending HF sweep).
- 16:35 New family `sculpted_rosse_dir_v2` (hornlab_search/design/generators/sculpted_rosse_dir_v2_family.py; v1 untouched,
  separate identity): 11 physical knobs on the same R-OSSE kernel - height/width, H/V/D opening angle, section exponent,
  k, q, tmax (rollback), apex radius/shift (lip). Envelope enforced pre-mesh. Seed = FAV-010 effective body, reproduces
  the parent grid byte-identically (tests/test_sculpted_rosse_dir_v2.py). FAV-008 not reproducible (its parent uses the K
  finish set) -> not used. Box: tools/geometry/rosse_dir_v2_config.py. Sobol 32 valid of 48 draws (refusals: 7 lip
  branch, 5 degenerate wall, 4 over depth 480). Preflight meshed 16: 9 valid.
  Night `rd2_fav010_2026-11-30` (32 Sobol + CMA s91, s93 x 40 valid) queued, controller pid 78480 waits on the HF
  sweep controller 46956. Compare every row with the matched FAV-010 parent (J 4.07, runs/20261130T211356Z-screen-2a9be1).
- 16:35 CMA2 note: s55 resume refused by the strict-resume guard (budget 18 < cumulative cap 48; my config error, not
  re-queued - E6 is deprioritised). s57 stopped by watchdog at 32 valid (best 8.13). s58 running.
- BLD pilots: L3 s61 best 13.45 (parent 14.33, -0.88, watchdog stop at 31); L4b s62 best 10.67 (parent 11.45, -0.78,
  33 ok / 9 refused). Both still ~3-6 J behind E6 and ~7-9 behind FAV-010 on this brief (290 mm mouth height).
- 16:50 CORRECTION (owner, size policy): the product box must never be a search refusal; oversize designs are solved
  and pay the soft J cost (objective/size_penalty.py, ((u-1)/0.05)^2, hard compute guard only at 1.30x). My v2 family
  had added its own envelope refusal and the campaign used the CLOSED home700 brief (enforce default true). Fixed:
  refusal removed from sculpted_rosse_dir_v2; new brief examples/briefs/cd_v11_2026-11-20/
  room_landscape_80x50_700_hf1440_v11cd_size5_2026-11-30.yaml (acoustics identical to the closed brief; envelope
  enforce false, max_utilization 1.3, soft_penalty 1.0/0.05; NEW identity); v2 box height to 560, width to 690.
  Configs: examples/typologies/directivity_rosse_v2_2026-11-30/size5/ (the earlier rd2_* closed-brief configs in the
  parent folder are superseded - not run; owner may delete). Sobol 32 valid / 16 geometric refusals (0 envelope);
  utilization of valid points 0.87-1.53 (23 over the box, 1 past the 1.30 guard). Night rd2_fav010_2026-11-30 rewritten:
  matched FAV-010 parent under size5 + 32 Sobol + CMA s91/s93 (40). Earlier E6/BLD/V4/V5 rows: closed brief, but
  every design sat well inside the box (0 invalid_envelope outcomes), so no row was lost to the box there.
- 16:55 Owner: 560x690 is far too large for home hi-fi. size5 brief hard guard 1.30 -> 1.10 (soft cost unchanged: 5 % over
  = +1 J); v2 box height <= 500, width <= 624. Configs examples/typologies/directivity_rosse_v2_2026-11-30/size5_home/
  (size5/ superseded, not run). Sobol 32 valid / 12 geometric refusals; utilization median 0.97, 12 over the box, 1 past
  1.10; width is the binding axis in 19/32. Night rd2_fav010 rewritten (parent + 32 Sobol + CMA s91/s93).
  Consequence: 50 deg V at 1 kHz needs ~508 mm (Keele); at <= 480-500 mm expect ~52-55 deg at 1 kHz at best.

## 8. Compact home redirect (owner 2026-11-30 17:19 / 17:23) - focused continuation of section 7, R-OSSE v2 kept
Goal: compact home hi-fi two-way (10-12 in woofer below the horn). Standalone 50 deg V at 1 kHz is not the target;
crossover interference narrows the combined vertical pattern anyway. Compare two experimental briefs by CPU replay first:
- A `room_landscape_80x50_700_hf1440_v11cd_home400A` (examples/briefs/cd_v11_2026-11-20/..._home400A_2026-11-30.yaml):
  V corridor 40-60 (pref 50), V onset 1500 Hz (Keele 25400/(50*1500) = 339 mm).
- B `room_landscape_80x60_700_hf1440_v11cd_home400B` (..._home400B_2026-11-30.yaml): V 50-70 (pref 60), onset 1250 Hz
  (Keele 339 mm).
- Both: production v11 scorer unchanged; H corridor 60-90 from 700 Hz, 700 Hz loading, CD block, HF verification as the
  80x50 v11cd brief; first V anchor + f0_v_hz = onset; cov_below_f0 one_sided (existing). Product box 400 x 340 x 250,
  size5 soft cost ((u-1)/0.05)^2, hard ceiling 1.10x = owner-approved exception to the 1.30 baseline (pass via
  size_policy_exception on launch). H: 80 deg at 700 Hz needs ~454 mm (Keele) > 400: expect H control from ~800 Hz.
- Superseded (kept, never run): compact450 brief (80x60, 450x350x280, 17:19 instruction), size5 / size5_home configs.
- HELD: night rd2_fav010_2026-11-30 (`pause: true`; it had also been refused at launch by the 1.30 admission guard -
  nothing ran). FAV-010 stays the large acoustic reference (567 x 436 x 413, u = 1.42 / 1.28 / 1.65 vs the 400 box;
  never forced into the box, geometry unchanged).
- v2 geometry facts (CPU probe, 256 Sobol in W 280-440, H 230-374): realized outer W and H EQUAL the width/height knobs
  (rolled termination and wall already inside: |dW|, |dH| <= 0.2 mm). Depth is not a knob: driven by apex radius (rho
  -0.69), diagonal angle (-0.45), apex shift (+0.35). Compact FAV-010 descendants (W 400, H 300-330, apex radius
  0.5-0.8, V half-angle 19-25 deg) are 150-252 mm deep, inside the box.
- Term audit (code): cov_profile honours the V onset. cd_di_std and cd_nacc use the CD band 700-8000; dislope /
  di_roughness / distd / diag use f >= f0_hz (700). So V widening between 700 Hz and the V onset can still be charged
  indirectly. Quantified by tools/analysis/v_onset_term_audit.py (counterfactual from stored responses; results below).
- Tools: tools/analysis/compact_replay.py (replay + size measured vs the brief's own box; replay itself reuses the
  stored size record of the original box - do not read its size_utilization), tools/analysis/v_onset_term_audit.py.
- 17:40 A/B CPU replay (no solve; docs/evidence/compact_home_2026-11-30/{replay_A,replay_B,AB_compare.md}): 3329 stored
  home700 v11cd responses (closed/open/size5 identities, same physical solve), all exact_complete under both briefs.
  J_ac(B)-J_ac(A) median +0.037 (p10 -0.003, p90 +0.147), rank agreement 0.999: the stored designs (optimized for 80x50)
  barely separate A from B. NO stored design is both compact and good: everything inside 1.10x of 400x340x250 is the
  E6/BLD lineage (best J_ac 6.85 A / 6.94 B, E6 shell 411x292x209, u 1.03); the 3.1-4.2 J families are 1.23-1.8x the box
  (OSSE ext-throat 708x475x408 J_ac 3.10/3.14; FAV-010 567x436x413 4.07/4.09). Caveat: osse_rollback rows have no
  mesh_meta bbox -> size unmeasured there (not assumed). Compact seeds therefore cannot come from replay: they must be solved.
- 17:40 Term audit (tools/analysis/v_onset_term_audit.py; term_audit_{A,B}.json, 300 best-J_ac designs): counterfactual
  "V held at its onset width below the onset" (DI corrected by 10 log10(bw_v/bw_v(onset)); NACC V pairs below onset
  dropped; dislope through the production term). J currently charged for V widening below the onset:
  A median 0.15 (p10 0.62, max 1.17); B median 0.14 (p10 0.49, max 0.79), split cd_di_std > dislope > cd_nacc.
  These designs hold V to 700 Hz; a compact horn that widens below 1.25-1.5 kHz will pay more -> the v11 CD/DI terms
  bias toward larger apertures, against the owner intent. NOT changed (production objective frozen): a fix needs a new
  objective version with per-plane DI/NACC onset masking (proposal only). Until then: read cd_di_std/dislope/cd_nacc of
  compact rows with this bias in mind; the audit tool reports it per design.
- 17:40 Brief decision: B (80x60, V 50-70 from 1250 Hz) for the single limited campaign. Reasons: (1) replay does not
  discriminate (rank 0.999); (2) DI match at the crossover: a 12 in (10 in) piston's -6 dB beamwidth at 1.2 kHz is
  ~2 asin(1.6/ka) ~ 68 deg (84 deg), much closer to a 60 deg horn than to 50; (3) smaller onset-to-crossover gap (1250
  vs 1500) and a smaller indirect DI penalty (median 0.14 vs 0.15, p10 0.49 vs 0.62). A stays available by replay of
  every B row (same responses).
- 17:42 Night rd2c_home400B_2026-11-30 RUNNING (controller 55852): 4 compact FAV-010 v2 descendants (W 380-400, H
  300-330, apex radius 0.5-0.8, V half-angle 25-27; D 163-216; all u <= 1.0) + 16 Sobol (seed 9140; first 16 generator-
  valid points inside the 1.10x ceiling, 8 not used, examples/typologies/directivity_rosse_v2_2026-11-30/home400B/sobol/
  selection.json; v2 box W 280-440, H 230-374, V half-angle 16-36). size_policy_exception recorded on every job.
  NEXT: review, pick the seed, then ONE CMA (40 valid); a second CMA only if the first shows meaningful improvement.
- 17:57 Night rd2c_home400B (brief B, 19 solved + 1 refused): docs/evidence/compact_home_2026-11-30/night1_{A,B}/ and
  term_audit_night1_B.json. Best J_total (= J_ac, size cost separate): Sobol k02 7.25 (338x276x238, inside the box), desc3
  7.54 (FAV-010 shape at 400x300x205), k03 7.57 (7.44 + size 0.13), desc1 7.63; larger apex radius (shallower lip) clearly
  worse (desc2 10.1, k04 17.0 at 109 mm deep). k05 refused post-mesh by the 1.10x ceiling (mesh depth 276.1 > 275; the
  generator grid read 273: the mesh adds ~3 mm depth - pre-selection must allow for it). A/B on the same rows: J_ac A-B
  within +-0.4, same order.
  Gap to FAV-010 (J_ac 4.09 on B, 567x436x416): load 1.7-2.5 vs 1.14 (lfp50 730-900 vs 785 Hz), dislope 1-4 vs 0.12,
  cd_di_std 1.0-1.6 vs 0.40, flat 1.3 vs 0.88, offaxis_smooth 1.3 vs 0.54; cov_profile ~0. V -6 dB width at 1.2 kHz is
  73-92 deg (target 50-70): V control is NOT yet reached at the 1250 Hz onset except k10 (68 deg; 431x336x210, u 1.08).
  Audit on these rows: the onset-blind DI/NACC terms charge them median 0.57 J (p10 1.47, max 1.98) for V widening below
  1250 Hz - much more than for the large horns (0.14). Even without it ~2.5 J of physics gap remains (loading, flatness,
  off-axis) - expected for a mouth ~0.6x FAV-010's area.
- 18:00 ONE CMA launched: night rd2c_home400B_cma_2026-11-30 (controller 74740), rd2c_B_cma_s97, 40 valid, sigma 0.15,
  seed = Sobol k02. Second CMA only if this improves meaningfully (> ~0.3 J vs 7.25) or finds a distinct region.
- 18:05 CAVEAT (replay parity): replay_run_dir(..., brief=<brief file>) flags target_changed=True even for rows solved under
  that SAME brief (k02: stored/native J 7.375, brief-file replay 7.245; cov_profile 0.18 vs 0.03, rip 0.115 vs 0.154) and
  regenerates beamwidth metrics from the response arrays, which differ slightly from the solve-time metrics. All numbers in
  replay_A/B, night1_A/B and AB_compare come from that same regenerated path (internally consistent, FAV-010 included), but
  NATIVE stored J is authoritative for search decisions: CMA s97 seed baseline = 7.375 (native). Root cause (which Target
  field normalizes differently) not yet traced - log in ISSUES on commit.
- 18:05 Night-1 beamwidth (docs/evidence/compact_home_2026-11-30/isobars_night1/): k02 has NO H waistband (H 88/70/70/80 at
  1.07/1.37/1.76/2.27 kHz - the dip moved up to 1.4-1.8 kHz) and no V rebound, but V control only from ~1.8 kHz (100/82/63 at
  1.07/1.37/1.76) and V narrows to 48-50 above 6 kHz (B floor 50). desc3 (FAV-010 shape): H 74-91 (no waist), V 67 at 1.37
  kHz but the 1.7-2.3 kHz pinch/rebound persists (58 -> 73) and V 63-72 above 2.3 kHz. k10: V 62 at 1.37 then 78 at 2.3 kHz.
- HF gate (V4, 15 cases, running on CPU, docs/evidence/directional_campaign_2026-11-30/hf_gate_v4_sweep.txt): 8/15 read;
  2 CANDIDATE (48c97d108a59 = V4 s55 best, 4a10d495da36), others fail G2 (no 5-7.5 kHz H widening) and/or G3/G4.

## 9. FAV-010 midrange narrowing + compact CMA follow-up (owner 18:29 / 18:52)
- FAV-010 H waistband: -6 dB H width 64 deg at 0.83-1.07 kHz (level at 40 deg -8.6 dB at 828 Hz); mouth 567 mm already
  exceeds Keele's 80 deg / 700 Hz need (~454 mm), so this is the classic midrange narrowing just above the mouth intercept
  (Keele 1975 / Kolbrek 2008 via RETURNED_LIP_CD_BACKBONE_WEB_REPORT_2026-11-25.md): fix = secondary mouth flare (reduce
  effective source size in the narrowing band) / avoid an oversized mouth; Manta-Ray: non-radial walls + mouth flare.
  R-OSSE mapping: mouth width, horizontal angle, q (late mouth-dominated flare = secondary-flare analogue), apex shift /
  apex radius / tmax (earlier, larger, stronger rollback).
- Night fav010_mrn_2026-11-30 RUNNING (controller 70316), size5 80x50 brief (600x480x480, 1.10x exception), one factor each
  from FAV-010 (native J 4.073): mrn01 W520, 02 W480, 03 angle_h 40.5, 04 angle_h 43, 05 q 4.5, 06 q 6, 07 apex_shift .80,
  08 .75, 09 apex_radius .40, 10 tmax .93, 11 W500+angle_h 40.5, 12 q5+apex_shift .80. All valid, u <= 0.95.
- Compact CMA s97 (brief B): 31 valid, native J 7.375 -> 6.443 (a85476587cc4, 382x324 mm, u 0.965, size cost 0), stopped
  by the bound-pin watchdog (3/6 top at g_exponent low limit 3 = roundest section). Gain 0.93 J > 0.3 -> second CMA
  AUTHORIZED: rd2c_B_cma_s98 from that design, g_exponent lower bound 2 (kernel floor), pin_ignore g_exponent only;
  night rd2c_home400B_cma2 chained after the mrn night (controller 29412).
- HF gate V4 (15 cases, done): 2 CANDIDATE (48c97d108a59 = s55 best; 4a10d495da36), 13 fail, mostly G2 (no 5.3-7.5 kHz
  H widening >= +2 deg vs E6), 5 also G3/G4 (new beaming / DI). Sharper crests did not buy HF width in most designs.
- 19:25 Mechanism found (mrn01-09 read): apex_shift 0.75 (earlier rollback = Keele secondary mouth flare) removes the FAV-010
  H waistband (H 64/63 -> 77/82 deg at 828/1065 Hz) but also widens V below ~1.3 kHz (88/75) -> J 4.49 on the 80x50 brief.
  apex_shift 0.80: H 70/72, V pinch gone (52/53), J 4.076. q 4.5 removes the V pinch (49/51), J 4.057 (best J so far).
  Wider H angle fixes 1065 only and over-widens HF; narrower mouth shifts the dip up (J worse). apex radius 0.40: H 76 @1065.
  Research basis: Keele 1975 / Kolbrek 2008 (repo web report), Geddes diyAudio (dip before loss of control = mouth
  single-slit diffraction; mouth flare ~lambda/4-lambda/2), Manta-Ray (non-radial walls + mouth flare).
- 19:25 New identities (v1/v2 unchanged; registry + tests): `sculpted_rosse_dir_v2f` (v2 + kernel mouth Finish as knobs:
  H setback, V projection, roundover, finish start; zero finish = FAV-010 within 2.4e-4 mm; positive roundover refused by
  the existing secondary-turn check) and `sculpted_rosse_dir_v2p` (per-plane lip apex shift/radius, H vs V, 45 = mean;
  control = FAV-010 exactly). Appended LIVE to night fav010_mrn: v2f mrnf02-12 (setback 20/40/60, roundover -8/-5,
  V projection 20, combos with apex .80/.75 + q 4.5) and v2p mrnp01-08 (H-only early rollback, H .72/.75 with V .80-.88,
  + q 4.5, + apex radius). Night = 31 jobs.
- Compact best a85476587cc4 has a milder waistband moved up (H 71, V 73 at 1.37 kHz). The queued compact CMA s98 (not
  started) was switched to v2p (13 knobs, per-plane lip) from the same seed.

## 10. Night log (local orchestrator; newest last; morning summary at the top of this section)
_(empty at 19:35 EST hand-off)_
- 20:15 (senior agent, continuing in place of the local orchestrator) fav010_mrn finished (31 rows, 0 failures).
  RESULT: per-plane lip (v2p) removes the FAV-010 midrange narrowing AND improves J. mrnp01 (H apex shift 0.75, V lip
  unchanged): native J **3.907** vs FAV-010 4.073 (-0.166); H 76/80/83 at 828/1065/1370 Hz (was 64/63/79); V 81/62/53/47
  at 828/1065/1370/1763 (pinch 47 -> 50 rebound, was 44 -> 57). mrnp06 (H 0.78 + apex radius 0.40) 3.951; mrnp05
  (H .75, V .88) 4.032; mrnp03 (V .80) 4.086; mrnp02 (H .72) 4.087 (H over-widens to 95 at 643). H-only rollback + q 4.5
  (mrnp04/07/08) worse (4.36-4.70): q 4.5 narrows HF H to 73 - the q and lip effects are NOT additive.
  v2f mouth finish: REFUTED as a fix (all 11 worse than FAV-010, 4.20-5.59): setback/projection/negative roundover move or
  deepen the dip; finish knobs not pursued further. One-factor v2 tail: mrn11 (W500+aH40.5) 4.79, mrn12 (q5+apex .80) 4.61.
  Plots: docs/evidence/fav010_mrn_2026-11-30/leaders/.
- 20:15 Compact CMA s98 (v2p, 40/48 valid, finished 19:51): native J 6.443 -> **5.713** (0af34bfddc64, 371 x 344 x ~231 mm,
  u 1.013, size cost 0.06; next 41e3ffaf0137 5.899 at u 1.006). CMA moved the V lip EARLIER (0.76) than H (0.78): on brief
  B wider V below 1250 Hz is free, consistent with the per-plane mechanism. Remaining: H dip 66 deg at 1.37-1.76 kHz.
- 20:13 Night night2_xfer_cma_2026-11-30 RUNNING (controller 63912): 8 compact one-factor transfers from 0af34bfddc64
  (H apex .74/.70, apex radius .42, q 3.0, angle_h 36.5, combos, height 330 = in-box variants) + FAV-010 v2p reduced-subspace
  CMA s99 (30 valid; only apex shift/radius H+V, q, angle_h free; body fixed) = 3rd and last CMA tonight.
- 20:30 **BUG (mine) found and fixed: compact "brief B" GPU runs were scored with the 80x50 V target.**
  `tools/geometry/rosse_dir_v2_config.py --brief` replaced only the inline `brief:` block; `config.load` treats an inline
  brief as already merged and takes `target`/`weights` from the config's top-level blocks, which still held the FAV-010
  parent's 80x50 target. The B box/envelope WAS applied (size costs are right). Affected: home400B night 1 (desc/Sobol),
  CMA s97, CMA s98, transfer xc01/xc02. Not affected: FAV-010 size5 work (same 80x50 target), V2-V5. This is also the
  root cause of the "replay parity" caveat (18:05): replay under the B file correctly saw a changed target - NOT a replay bug.
  Fix: writer now copies target/weights/objective/grid with the brief and drops the stale feasibility block;
  `tests/test_inline_brief_target_consistency.py` guards new configs + the writer. Unstarted wrong-target jobs xc03-08 removed.
  Impact check (CPU rescore under the TRUE briefs, docs/evidence/compact_home_2026-11-30/truebrief_{A,B}/): ranking unchanged.
  True-B J_total: s98 best 0af34bfddc64 **5.671** (J_ac 5.608 + size 0.06; native-80x50 5.713), 41e3ffaf0137 5.816,
  cd014f9b1602 5.866, c9bf3b58c9ee 5.890; s97 best a85476587cc4 6.379. Under A: 5.659 (same order). So the CMA decisions
  stand; native J of those rows is the 80x50-target identity and must be labelled so.
- 20:30 Compact transfer of the FAV-010 fix FAILS: H-only earlier rollback on the compact best (xc01 apex .74 -> true-B 6.05,
  xc02 .70 -> 6.38). The compact horn's H problem is different (66 deg at 1.37-1.76 kHz and 63 above 6 kHz, i.e. too narrow,
  not a mouth-diffraction dip below the intercept): the lever is H angle / diagonal / flare, not the lip.
- 20:19 Night night3_compact_fixed_2026-11-30 chained after night 2 (controller 43380): corrected-target control
  (0af34bfddc64 re-evaluated under the B identity) + 10 one-factor: angle_h 36.5/38.5, angle_d 32/25, q 3.0, apex radius .42,
  apex shift .83, k 3.0, height 330 (smaller, in-box), angle_h 36.5 + height 330.
- 20:21 Queue chain (each waits on the previous controller): night2 (63912: FAV-010 v2p reduced CMA s99, 30 valid; xc01/02
  done) -> night3_compact_fixed (43380: corrected-target control + 10 one-factor) -> night4_osse_ext_compact (63012: W5
  typology probe, OSSE ext-throat bounded toward the compact box under brief B, 16 Sobol written directly - the Sobol tool
  supports generated families only; L 110-210, ext 20-90) -> night5_meshcheck (55696: W7.1 v2-family EPW8 vs EPW12 on
  FAV-010 v2p control (also a route check vs native 4.073), mrnp01, compact s98 best; private runs/cache/dataset under
  runs/rosse_v2_meshcheck_2026-11-30/).
- 20:21 W6 written: 15_PROPOSAL_ONSET_AWARE_CD_TERMS.md (owner decision O1/O2/O3; nothing implemented).
- 20:49 FAV-010 v2p reduced CMA s99 (runs/20261201T011511Z-screen-bfbb2a): 31 valid / 33, NO improvement over its seed
  mrnp01 (3.907); next 3.991 (H .788 / V .867, r .318/.21, q 3.28, aH 35.2), 4.033, 4.069. mrnp01 is a sharp optimum in
  the lip/flare/H-angle subspace at sigma 0.15 -> confirmed, not improved. CMA cap (3) reached for tonight.
- 20:56 Night 3 (corrected brief-B target): CONTROL 0af34bfddc64 native-B **5.671** = the CPU replay value exactly (confirms
  the config-bug diagnosis; replay is sound). One-factor: **angle_h 38.5 -> 5.594** (H 71-80 from 1.4 kHz up, 72 at 8 kHz
  instead of 63), apex_shift .83 (later rollback) 5.604, angle_h 36.5 5.614; in-box height 330: 5.820, + angle_h 36.5 ->
  **5.717 at u 0.97 (no size cost; best in-box)**. Worse: angle_d 32 6.21 / 25 6.90 (u 1.06), q 3.0 6.33, apex radius .42
  6.03, k 3.0 5.79. Compact remaining defect: H 66-68 at 1.37-1.76 kHz.
- 20:57 Night 6 (controller 70472, after night 5): 8 combinations (aH 40.5; aH 38.5 + apex .83; aH 40.5 + apex .83; aH 38.5 +
  H330; aH 38.5 + apex .83 + H330; q 2.0; aH 38.5 + q 2.0; aH 38.5 + apex .83 + W360).
- 21:03 W5 probe (night 4, OSSE ext-throat bounded toward the compact box, brief B): NEGATIVE, branch stopped. 10 valid /
  16 (6 invalid_envelope post-mesh: OSSE mouth size is not a knob; 1 mesh-build failure). Best s03 J 6.88 (J_ac 6.57, u 1.03,
  load 0.79, H 60 at 1.37 kHz); the rest 10.1-17.7 (V uncontrolled to 2 kHz, loading collapses at L 110-210). The family's
  80x50 strength needs its length (L ~300 + ext ~100 mm); it does not survive a 250 mm depth. R-OSSE v2p stays the compact track.
- 21:16 W7.1 mesh check (night 5, private runs/rosse_v2_meshcheck_2026-11-30/): route check v2p control EPW8 4.072963 vs
  FAV-010 native 4.072962 (exact). EPW8 -> EPW12: FAV-010 4.0730 -> 4.0691 (-0.004), mrnp01 3.9070 -> 3.8971 (-0.010),
  compact s98 best (true B) 5.6714 -> 5.6569 (-0.014). Max |dev| EPW8 vs EPW12 (500-8000 Hz; on-axis level-normalized):
  on-axis 0.009-0.017 dB, DI 0.007-0.017 dB, bwH 0.04-0.13 deg, bwV 0.04-0.08 deg, z_re 0.0011-0.0013 - all inside the
  frozen variable-mesh criteria (0.20 / 0.15 / 1.0 / 0.03). EPW8 rear 1.5 is VALID for the R-OSSE v2 family at 8 kHz; the
  mrnp01 gain over FAV-010 is mesh-robust (-0.166 EPW8, -0.172 EPW12). mrnp01 and the compact best = `candidate` (8 kHz
  screen tier). HF (4-12 kHz) still UNKNOWN for this family (no HF route yet; W7.2).
- 21:24 Night 6 (compact combos): none beats y02 (5.594). z04 aH 38.5 + H330 -> **5.711 at u 0.97 = best in-box** (vs y08
  5.717); z06 q 2.0 5.716; z02 aH 38.5 + apex .83 5.717; z01 aH 40.5 5.723 (H 74-84, over-wide); z03/z05/z07/z08 5.82-6.08.
  Effects are NOT additive (apex .83 and q interact with aH). Night 7 (controller 17300) RUNNING: 10 one-factor around y02 on
  untested knobs (exponent 2.6/4.2, tmax .96/.90, angle_v 25.5/21.5, angle_d 30.5/27, V lip radius .45, V lip shift .70).
- 21:35 Senior research pass written: 16_SENIOR_RESEARCH_PASS_NEXT_ROUND_2026-11-30.md (peer-reviewed basis: Udawalpola &
  Berggren IJNME; Holland/Fahy/Morfey JAES 1991; Newell & Holland IOA 1990; Geddes JAES 1989; Kasolis et al. SMO 2012;
  Schmidt et al. SIAM 2016; JASA 2020 EL multimodal; Gu & You JASA 2025; Olive AES 2004) + first report-only LW/SPDI check.
- 21:45 Night 7 (one-factor around y02): **w08 angle_d 27 -> 5.448 (best compact; load term 0.93, best loading)**, w02 exponent 4.2
  5.552, w03 tmax .96 5.610, w06 angle_v 21.5 5.673, w04 tmax .90 5.694; worse: exponent 2.6 5.718, angle_v 25.5 5.778, V lip shift
  .70 5.818, angle_d 30.5 5.923, V lip radius .45 5.963. Narrower diagonal = better throat loading (doc 16 L1/L2) but deeper
  (y04 angle_d 25: J_ac 5.318, depth 263, size cost 1.58). Night 9 (after night 8): 8 combos around w08 trading depth back
  (height 325/330, apex radius .36) with exponent 4.2 / tmax .96 / angle_d 26.
