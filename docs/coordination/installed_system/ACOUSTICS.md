# ACOUSTICS lane status (Claude)

**State: ACTIVE**
**Last updated:** 2026-12-15 09:17 ET (record v7, section A2 is current)

Owned by the acoustics lane only. Engineering owns `ENGINEERING.md` and `DECISIONS.md`; Components owns `COMPONENTS.md`. This lane's requests are `REQUESTS/ACOUSTICS_*.md`. CPU only: no GPU, Git, shared-code edits, purchases or fabrication.

## Assignment

A defensible shortlist of complete compact active two-way speakers (DSP, external sub near 80 Hz, bass reflex preferred) and the smallest experiments that separate them. Size is a preference, not a gate; 8-, 10- and 12-inch stay open.

## Files this lane owns

- `docs/coordination/installed_system/ACOUSTICS.md`, `REQUESTS/ACOUSTICS_*.md`
- `docs/evidence/reference_speaker_2026-12-14/` (single decision record `DECISION_RECORD.md`, snapshots v1-v3, `data/`, `scripts/`, `configs/`, `figures/`)
- `docs/evidence/crowex_1in_system_2026-12-14/`, `crowex_1in_loading_2026-12-14/`, `acoustic_audit_senior_review_2026-12-14/`
- Earlier shared-code hunks are Engineering's now; this lane does not edit them.

## Session 2026-12-15 morning — checkpoint 09:17 ET
| Deliverable | Where | State |
|---|---|---|
| **R1 verdict:** robust at 800 (4.63) / 850 (5.42), not 900; estimator fails for overhang because the woofer field changes 3.01 dB rms; horn translation holds (0.32 dB) | record A2.1; `scripts/r1_verify.py`, `r1_decompose.py`, `data/r1_verification/` | done |
| **R6 verdict:** robust at 800 only (5.63, found by refinement, not the coarse grid); frozen prediction held | record A2.1; `scripts/r6_analyze.py`, `r6_refined.py`, `x04_r1_bracket.py`, `data/r6/`, `data/x04_r1/` | done |
| T0055 appendix (1000 Hz at the R1-like pose) **withdrawn** | `REQUESTS/ACOUSTICS_2026-12-15T0916_r1_r6_verdicts_and_220_challenger.md` | published |
| **Frozen 220 mm prediction** for X04 on `10in_28L`: robust 800/900 at +80 and +120; 1000 undecided (4.9 with the woofer unchanged, none with an R1-size change) | `data/pose220/bounds_frozen_2026-12-15T0916.csv` (read-only), sha256 `726e0a8e…8072` | frozen before the solves |
| X04 band B 62.3 x 40.6 at 16 kHz (prediction failed); X06 H mean 84.7 (prediction failed); coverage is about 2.0 x wall angle | record A2.2; `scripts/x06_compare.py`, `figures/onein_throat_trade.png` | done |
| **Short challenger X08** (fast throat, 481 x 305 x 193 mm) preferred over V24 / L185 / 886f / 77e5 | `crowex_1in_loading_2026-12-14/configs/X08_kv1_ah39p6_av25_L190.yaml`; same request | requested, not solved |
| 12C / 10C top three each: no robust setting at 800-900 Hz [28-pt] | `data/queue2/robust_12C_10C.csv` | done |

## Session 2026-12-14 night (owner autonomous brief, 22:42 ET) — checkpoint 23:10 ET

| Deliverable | Where | State |
|---|---|---|
| R7 superseded: **3 designs** `f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6` (cc281 has A10 EPW8 A+B; 9dbd and dd78 removed); R5 stop rule reconciled (fault check ≤ 2 kHz only) | `REQUESTS/ACOUSTICS_2026-12-14T2250_R7_superseding_and_R5_reconciliation.md` (with 22:58 amendment) | published |
| Queue 2 robust analysis (28-pt screen, 12-inch control box): 10/12 leaders robust at 800 Hz only, all LR4, worst 5.7-6.0 dB; screen's LR2 picks not robust; L_spk 2.56 → ~2.9 at a robust setting. Queue 2 = one tight v2p FAV-010 lineage | `reference_speaker.../data/queue2/` | done |
| HF inventory pinned (full.csv sha `b41f5e9e8281372d`; 2,544 HF observations, 610 hashes, 97 with native 16 kHz) | `data/hf16k/hf_inventory*.csv` | done |
| HF mechanism on 99 existing designs: v2p / Crowe-X / rolled all 36-44 deg at 16 kHz; `directional_parent_v4` 52-57 deg (slow H start + early V opening + H waist at z≈40); V16 vs V wall angle at 20 mm Spearman +0.77 (cross-family, hypothesis) | `data/hf16k/hf16k_existing.*` | done |
| HF16K calibration cohort: 9 designs, one per mechanism, manifest + ledger, frozen predictions | `REQUESTS/ACOUSTICS_2026-12-14T2300_HF16K_calibration_cohort.md`, `hf16k/cohort_hf16k_calibration_v1.json` | published |
| R4 explicit half-span geometry: N, E1_D40/80/120, F_dav±5, T_beakv±15 arrays from the production generator, oracle 4e-13 mm; matrix A-G with falsifiers | `geometry_e1/`, `REQUESTS/ACOUSTICS_2026-12-14T2308_R4_explicit_geometry_and_matrix.md` | published |
| R1 verifier ready (`scripts/r1_verify.py`; refuses if frozen digest changes; dry run passed); `predict_pose.py` guarded; frozen file read-only, sha `eeb348d0…a37b` intact | `scripts/` | ready |
| R6 matched spec: dd78/10PR320, 420x620x420 control vs 300x470x320, identical horn pose relative to top/baffle, same DSP then robust refit, frozen prediction | `REQUESTS/ACOUSTICS_2026-12-14T2310_R6_compact_box_matched_comparison.md` | published |
| HF16K aperture test added to cohort: `2e92fec2ee09` run `310ddd` (25.4 mm exit) band B only; identity warning (same hash under 36 mm runs `e27674`/`64a9fb`) | cohort request amendment 23:25; `data/hf16k/IDENTITY_NOTE.md` | published |
| HF coverage deficit vs own plateau (50 designs): **H collapse at 16 kHz in every family** (best H ≈ 55 vs 84 plateau); V can be held (`directional_parent`) | `data/hf16k/hf16k_deficit.txt` | done |
| Smallest matched HF mechanism pair: `g_k_v` 0.5 / 1.5 on S00 body (H byte-identical), shape-checked, frozen prediction + falsifier | `REQUESTS/ACOUSTICS_2026-12-14T2317_HF_mechanism_kv_pair.md`, `configs/hf_mech/` | published |
| Driver adjudication: Route L (1.4" at 800-850, consistent with all solved installed results) vs Route H (affordable 1" at 1.0-1.2 kHz, needs spacing reduction not yet shown); BMS 4550 data gap | `DRIVER_ADJUDICATION.md`, `REQUESTS/ACOUSTICS_2026-12-14T2313_components_driver_data.md` | published |
| F_dav-5 legal-placement arithmetic: +8.6 mm lowering where the body binds; large only with a pocketed cabinet top | `geometry_e1/README.md` | done |
| R5 effects script ready (reconciled stop rule built in); signed-vertical diagnostics tool | `scripts/r5_analyze.py`, `scripts/signed_v.py` | ready |
| Decision record **v5** (§A0 night results, updated complete-speaker table, 8/10/12-inch implications, seeds) | `DECISION_RECORD.md` (snapshot v4.1 kept) | published |
| Request file names corrected to real clock times (2300-2317); older 2200-2250 names kept because Engineering already cites them | `REQUESTS/` | done |
| **R1 cone-zone adjudication A** (moving-sweep + frame gates pass by ≥ 12 mm; 1.83 mm sliver is the static margin annulus) → R1 may run as built | `REQUESTS/ACOUSTICS_2026-12-14T2340_R1_cone_zone_adjudication_A.md` | published |
| Sparse HF calibration on 72 dense records: 2-point screens hide V collapses (25/72); ext A+B 7-point minimum (V misses 12/72) → dense confirmation for finalists | `data/hf16k/sparse_calibration.*`; cohort amendment 23:30 | done |
| **HF16K full selection**: pool 8,318 → preselect 582 → descriptors → 48 farthest-first → curated 28 (15 groups, 27 runs); tranche 2 manifest (18) + full ledger + gallery | `REQUESTS/ACOUSTICS_2026-12-14T2345_HF16K_full_selection_tranche2.md`, `data/hf16k/final_selection_v1.*`, `hf16k/cohort_hf16k_tranche2_v1.json` | published |
| Signed-V baselines: 10-inch woofer V beam 126-140 deg at 750-1270 Hz vs horn 115-132 at 750-900 (close match at 800-900) | `data/signed_v_dd78_10in_control.txt` | done |

| Amendments after D-ENG-12..15: R6 woofer 141 mm below top (≥ 10 mm frame land; R6 = box + 10 mm spacing, spacing part estimated on CPU); `b8675` must not be excluded by a 340 mm knob bound; HF run order once `tools/hf` is canonical (R7 → aperture → calibration → k_v → tranche 2) | `REQUESTS/ACOUSTICS_2026-12-14T2350_amendments_R6land_b8675_HFtool.md` | published |
| R6 spacing estimate (dd78 +10 mm on control fields, robust search 800-950) | `scripts/r6_spacing_estimate.py` → `data/r6/` | done: +10 mm → 800 Hz worst 5.40→5.70 dB, 850 Hz robustness lost [estimate] |

| **Spacing sweep [estimate]:** 10" dd78 robust at 900 Hz from ~30 mm lower; 1.0-1.1 kHz never robust to -60 mm on 10"/12"; 12" 7432 robust at 800 only from -30 mm. Affordable 1" route → 900 Hz on 10" with pocketed top, or 8" at 1.2-1.6 kHz | `data/r6/spacing_sweep.*`, `DRIVER_ADJUDICATION.md` §6 | done |


## Session 2026-12-15 00:34 ET amendment (senior review: aperture lead) — checkpoint 01:05 ET
| Deliverable | Where | State |
|---|---|---|
| Interpreted R5 (wall +9/+7, curved cap -14/-11 at 12.7 kHz; no meshing fault), Stage A (all four inside frozen predictions; X04 = matched k_v pair), R7 (3 at 42.6-43.0 x 41.6-41.8 at 16 kHz), calibration (5 ok, 4 unresolved) | record v6 §A1, `data/hf_results/`, `data/r5/` | done |
| **Matched aperture:** 25.4 vs 36 mm at 16 kHz 69.3 x 55.8 vs 43.3 x 44.6; DI flat 11.6-12.8 dB; no axial dip; Re z 900/1200 0.16/0.30 vs 0.36/0.62. Similarity 4f95 collapses V (35 at 16 kHz-equiv) → superseded by the actual 1" Crowe-X | `figures/aperture_matched_polars.png` | done |
| Next 1" arms: X04 band B; X06 = X04 + a_h 42 (config + shape check); X05 band B conditional; tranche 2 deferred | `REQUESTS/ACOUSTICS_2026-12-15T0055_one_inch_route_requests.md`, `crowex_1in_loading.../configs/X06_kv3_ah42.yaml` | published |
| Components: 1" drivers' distortion/compression at 900-1200 Hz into low loading; source geometry | `REQUESTS/ACOUSTICS_2026-12-15T0050_components_one_inch_low_band.md` | published |
| Asymmetric arrays on the 1" body (X04): N, E1, F, T; X04 lower extent 17 mm smaller than 7432; F-5 another 12 mm | `geometry_e1_1in/` | done |
| Installed 1" estimate (7432 / 310ddd / X05 on 12" and 10" fields; flush, R1, -30 mm) | `scripts/onein_installed_estimate.py` → `data/hf_results/onein_installed_estimate.*` | done: exit-independent within 0.35 dB; **10" at R1-like pose robust to 1000 Hz** [estimate]; smallest solve requested (T0055 appendix) |
| dd78 10" evidence independently confirmed (2.546322475481575 under fixed 800 LR2 SCREEN_ONLY); 800/850 LR4 robustness retained separately | record | noted |

## NEXT (resume here after any compaction)
1. X04 220 mm cases (`system_runs/campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__spacing220_p80` / `_p120`, control `…__control_nominal`): check identity and the frozen sha, compare the woofer
   and horn fields separately (as `r1_decompose.py`), same DSP then refined robust refit at 800/850/900/1000 (`x04_r1_bracket.fine`), signed V (`signed_v.py`).
2. X08 standalone + bands A/B: compare with the prediction in T0916 section 6; pass → installed at 220 mm / +80.
3. If woofer scattering blocks 1000 Hz: specify E1_D80 on the same body, pose and throat axis.
4. Components: 1-inch driver evidence at 900-1000 Hz and body clearance at 220 mm.

## Completed in v4.1 (bounded closeout; no scoring work open)

| Work | Evidence |
|---|---|
| Directivity study corrected: LW per frequency, CTA-2034-A ER (rear from balloon), sound power, common-gain self-test. ER/SP DI ripple 0.1-0.2 dB at all RMS levels, no gain below 5 deg; coloration and abruptness grow modestly with RMS. v1 artifacts kept in `superseded/` | section 2.4, `data/directivity_returns_v2.*` |
| Scoring proposal and fitness-id request withdrawn (owner 22:07 ET) | `REQUESTS/ACOUSTICS_2026-12-14T2210_fitness_home_w1_dr_v1.md` (marked WITHDRAWN) |
| Record corrections: 25 tolerance points; 24 gated pairs = 17 cases; sub-handoff wording, boost as voltage/power; width-vs-height qualified; R5 is mechanism evidence on 7432; z_throat convention read from metadata | sections 1.2, 1.3, 2.1, 3.5, 5.1, A |
| **S1 (`dd78`) fails the 12.7 kHz gate** on stored HF bands (H 50 deg); R7 reduced to four horns | section A; R7 amendment |
| Shortlist directivity sheet (8 horns, 250 Hz-18 kHz) | `figures/shortlist_directivity.png` |

## Completed in v4

| Work | Evidence |
|---|---|
| **Shortlist S1-S5 + reference rig, with discriminating experiments** | decision record section A |
| Robust crossover v2, 33 cases, no prefilter: robust 16 / 5 / 2 / 1 at 800 / 850 / 900 / 950 Hz, none ≥ 1000 | `data/robust_v2.txt|csv` |
| Same, through support gate v2: 24/24 remain supported PASS, 0 demoted | `data/robust_v2_gated.txt|csv` |
| ~~Directivity diminishing returns (v1)~~ superseded in v4.1: listening-window bug | `superseded/` |
| Sub handoff complex sum: LR4 filter delay 5.627 ms confirmed; F3 > 80 Hz boxes workable with DSP | section 5.1, `data/sub_handoff.txt` |
| Driver modelling ladder L0-L3 (PWT scalar, two-port load correction using stored `z_throat`) | section 3.5 |
| Stale v2 claims struck (8-inch rejection, mouth-height minimum); E1 decoupled from R1 | sections 0, 4.2 |

Earlier: v1-v3 records, frozen R1 prediction (sha256 `eeb348d0...a37b`), 4-rule reconciliation, size portfolio and restriction audit, source 2 x 2 configs.

## Blockers

None for CPU work. Waiting: X04 220 mm cases (queued behind the 10C search), then X08.

## Required inputs

| From | Needed |
|---|---|
| Engineering | X04 220 mm cases; X08 standalone and bands; reference plane/area and complex source normalisation for L2 (`z_throat` convention itself is in response metadata) |
| Components | Driver PWT / impedance / distortion data in the order of request T2200; open woofer mechanical fields |

## Requests (priority R1, R5, R2, R7, R6, R4; R8 deferred)

- `ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`
- `ACOUSTICS_2026-12-14T2120_R4-R6_source2x2_halfspan_compactbox.md`
- `ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md` (resolved by gate v2; receipt in T2200)
- `ACOUSTICS_2026-12-14T2230_R7-R8_size_portfolio.md` (R8 now deferred)
- `ACOUSTICS_2026-12-14T2200_v4_priorities_and_driver_model.md`
- `ACOUSTICS_2026-12-14T2210_fitness_home_w1_dr_v1.md` (**WITHDRAWN**; do not implement)

## Next independent work

- On driver data: L1 scalar predictions for the shortlist horns; L2 sensitivity once `z_throat` convention is confirmed.
- Neutral half-span control specification for R4 (geometry only).
- HF mechanism first: the whole shortlist narrows above 8 kHz; on R5 results, decide exit-wall vs source work and design the next HF arm for S1/S4.
- Inspect the 40-80 deg vertical notches of `c9c87b86` and `b8675f98` (ceiling/floor angles) before promoting S4-alt or S5.

## Owner decisions pending

- Vertical control onset (1.6 or 2 kHz).
- Fixture drivers (no purchase implied).
