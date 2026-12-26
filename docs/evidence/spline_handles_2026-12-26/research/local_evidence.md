# local_evidence (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

Yes, local handles have real, near-linear authority. But on converged leader 04d3561b8b20, mid-body handles are close to exhausted, and no local edit measured here can deliver 12.7 kHz on a 36 mm exit.

**Where a mm buys most (widest effect first)**
- H throat wall, z 14-50 mm: about 2-2.8 deg of H per mm at 5-8 kHz, inward = wider. Almost nothing below 3.5 kHz.
- V wall, z 14-90/180 mm: 1.6-2.1 deg of H per mm at 8-10 kHz, although the H wall is untouched.
- Mid-body H, V or diagonal: 0.6-1.0 deg/mm at 2.5-4.5 kHz; H also -0.5 to -0.65 deg/mm at 1.2-1.8 kHz.
- Lip and termination: no win found.
- V width at 1.4-1.8 kHz: 0.12 deg/mm or less from any body handle on the leader. That band holds about 39% of its V wobble variance.

**Did edits beat parents?**
- On leaders A and B: 0 of 36 body edits beat the parent on worst-plane wobble (W1).
- 633722def7dc is worse than its parent on W1 (2.31 vs 2.14 deg). Its J gain is only 0.036.
- Wins came on hosts missing a freedom: finish parent (3.39 to 2.82 deg), compact R-OSSE with a throat waist, and X08 with a top/bottom pinch.

**Noise floor**
- Re-solve: about 0 deg. Mesh: 0.12 deg beamwidth or less.
- Frequency grid: about 0.1 deg W1. Frozen Home threshold: 0.11 deg.
- I would require 0.25 deg W1, confirmed on a denser grid.

**12.7 kHz:** the leader's H is 73 / 55 / 48 deg at 8 / 10 / 12.7 kHz. It needs about +28 deg.

## Report

# Lane B: what local shape edits have already taught us

**Labels.** [M] = simulated BEM result recorded in the repo. [M*] = my CPU re-read of stored responses and grids (no solve). [I] = inferred. All results use an ideal source; none is a physical measurement. "Out" = radius increased. W1 = worst-plane beamwidth RMS, H 900-8000 Hz and V 1600-8000 Hz. My beamwidth integrator reads 0.1-0.3 deg below the audited W1, so use my numbers for differences only.

## 1. Sensitivity map: deg of -6 dB width per mm of outward movement

I rebuilt the grids and measured the real radial change at constant z. Negative means moving **in** widens the beam.

| Wall region (support; peak) | Host | Dose | Largest effect | Elsewhere |
|---|---|---|---|---|
| **H throat** (z 14-50; peak z 31) | v04, compact | -4.1 mm | H **-2.8** at 6-8 kHz | -0.75 at 10-16 kHz; V small |
| same | d22f9a6d46cd (cma_a lineage, before leader A) | -4.5 mm | H **-2.1/-2.2** at 5-6.5 / 6.5-8 kHz | ≤0.12 below 3.5 kHz |
| same | 292200a5570a | -4.8 mm | H -2.2/-1.7, same bands | V +0.7 at 6.5-8 kHz |
| **V wall, near** (z 14-90; peak z 47) | v04+waist | -4.2 mm | H **-2.1**, V -1.5 at 8-10 kHz | H **+1.25** at 4-6 kHz (cost); -0.9 at 10-12.7 kHz |
| **V wall, long** (z 14-180; peak z 84) | v04+waist | ±4.7 to 10 mm | H -1.6 to -1.9 at 8-10 kHz | V sign flips above 11 kHz |
| V wall, far (z 60-180; peak z 110) | v04+waist | -7 mm | H -0.8 at 4-6 kHz | V +0.8 at 12.7-16 kHz |
| V window z 90±20 | Track C pinched body | +2/4/6 mm | H +1.2 to +1.35, V +0.9 to +1.1 at 10-12.7 kHz | V too wide at 4-8 kHz |
| **H body** (z 53-141; peak z 97) | leader A | ±3/6 mm | H **+0.8 to +0.9** at 2.9-3.8 kHz | H **-0.5 to -0.64** at 1.2-1.8 kHz |
| **V body** (z 72-190; peak z 131) | leader A | ±3/6 mm | H **-0.8 to -1.0** and V -0.7 to -0.8 at 2.9-4.3 kHz | V +0.35 at 6-8 kHz |
| **Diagonal body** (z 85-229; peak z 155) | leader A | ±6/12 mm | V -0.9 at 2.9-3.3 kHz; H and V +0.6 to +0.8 at 5.5-8 kHz | under 0.1 below 1.5 kHz |
| H mid-body bulge (peak z 91) | v04+waist | -5/-7.6 mm | H -0.73 at 1.65-2.3 kHz, +0.72 at 3.5-5 kHz | -0.13 at 1.3-1.65 kHz |
| Mouth width | v04+waist | +14.5 mm/side | about +0.14/mm at 1.26-1.6 kHz | J 6.249 -> 5.674 |

Sources: fold study runs via `docs/evidence/fold_study_2026-12-10/audit.json`; `docs/evidence/{v04_hthroat,hf16k_entry,hf16k_trackA,hf16k_wp3_v4,midbody}_2026-12-01`; `ig_pair_*` runs `20261210T0722..0735Z`; `docs/evidence/sixh_night_2026-12-02/README.md`.

**What the map says**
- **Position along the wall sets the frequency.** Throat acts at 5-10 kHz, mid-body at 2-5 kHz. Mouth size acts below 2 kHz.
- **Planes are coupled.** V-wall edits move H as much as or more than V. A per-plane handle search that scores only its own plane will mislead. KH-026 records the same coupling.
- **H and V slowed together gives almost no H gain** (Track A finding 3: 8-12.7 kHz H miss 13.2 -> 11.5). The H-V difference is the useful handle.
- **Response is close to linear and additive [M*].** On leader A, the 6 mm odd response differs from twice the 3 mm response by 0.15 deg rms out of 3.0. H+V superposition error is 0.06-0.16 deg at 3 mm and 0.2-0.5 deg at 6 mm. Curvature is about 11% of the linear term at 3 mm and 21% at 6 mm.
- [I] So a ±3 mm Jacobian (2 solves per handle) plus a quadratic model should need far fewer solves than CMA.

Discrepancy: the v04 waist is documented as a "~2.3 mm" cut (handoff doc 19 §4.2). At constant z I measure 4.1 mm at z 31.

## 2. Did the edits beat their parent?

| Experiment | Edit | Result | Beat parent? |
|---|---|---|---|
| Fold study, A `04d3561b8b20` | 18 body arms | Best modified W1 2.309 vs 2.143 | **No** (J 1.989 -> 1.953 for V out3) |
| Fold study, B `8cebebf89fe7` | 18 arms | 2.519 vs 2.487 | **No** |
| Fold study, rollover | 18 arms | 3.357 vs 3.278 | **No** |
| Fold study, finish `34888304cc02` | V out3 | 3.394 -> **2.821**; H 75.7, V 50.1 | **Yes**, screen only |
| Fold study, beak | H/V in6 | J 7.04 -> 6.32; W1 -0.046 | J only; H mean outside window |
| G4: 4 H + 4 V wall stations plus 13 body knobs | rms about 0.9 mm, max 2.7 mm | Seed F 0.685; best of 26 is 0.774 | **No**, but stopped at 27 of 260 |
| Gentle H waist on v04 | z22/e50/r17.5 | J 6.356 -> 6.249; H at 6.3/8 kHz 70/71 -> 81/81 | **Yes** below 8 kHz |
| Same type of waist on d22f / 2922 | -4.5/-4.8 mm | Worst RMS 2.10 -> 3.04; 2.62 -> 3.69 | **No**: H overshoots |
| H mid-body angle | ±4 to 12 deg | Dip core moves 1-4 deg | **No**, 0 of 7 accepted |
| V entry ±6/±12 deg | V only | Up to ±20 deg at 8-9 kHz | Trade, not a win |
| Downstream V +2/4/6 mm | | Corridor miss 2.5 -> 2.7/3.0/4.0 | **No** |
| H termination (apex shift/radius) at 400 mm | | 5.674 -> 6.18-8.75 | **No** |
| Record V-timing + V-lip beak (WP4.4 type) | 30 evals each | Gain 0.029 and 0.227 J vs 0.468 bar | **No** |
| Bi-Radial V terminal (vt) search | 42 evals | 0.015 J | **No** |
| vt 460 single (WP4.3) | V mouth height | V +32 deg at 1.1-2.5 kHz, J **+2.30** | Authority, not benefit |
| WP4.3 steer early/late, diagonal pull, top/bottom terminal | | All under 3 deg | Inert by its rule |
| X08 top/bottom centreline in 15% | mid-depth | J 2.56 -> 2.22; H wobble 5.3 -> 3.0 | **Yes**; best speakers of the later search used 12-16% |
| X08 side pinch 20% near throat | | J 2.95, H wobble 9.4 | **No** |
| RX E6 H waist with wider angular law | 9 knobs | 8 of 8 finalists pass gates, H +11.6 deg best | **Yes** |

Locators: fold README §3; `G4_WALL_SEGMENT.md`; `PRIORITY10_QUEUE_2026-11-19.md` §9 and §11; `wp43_b2_authority/README.md`; `home_integrated_2026-12-10/READOUT.md`; KH-051; `directional_sculpt_rx.md` wave log.

**Pattern [I].** Local edits pay when the host lacks a freedom the edit supplies. They do not pay when the host is already converged in that direction under the same score.

## 3. The example horn

- **633722def7dc is not an improved start.** W1 2.31 vs 2.14 for its parent, and J better by only 0.036 (fold README §3: "no promotion"). Start from 04d3561b8b20 and treat the bump as one handle value.
- **Mid-body headroom is about nil [M*, model].** A quadratic model fitted to the solved arms puts the best H/V/diagonal mix at -0.4/+0.6/+0.3 mm, with worst RMS 1.97 -> 1.95. The same model on the finish parent predicts about 3.1 -> 2.3 at V +5 mm.
- **V is the limiting plane, and its worst part is out of reach.** About 39% of V variance sits at 1.6-1.8 kHz, where V is still 53-58 deg. No body mode moves V there by more than 0.12 deg/mm. Working mouth height is the associated lever (KH-050: 21 deg tighter at 2 kHz for 155 -> 216 mm, 1-inch scale, association only).
- **A small H throat cut is the best untested handle [I].** Transferring the d22f response linearly, -1 mm gives H RMS 1.55 -> 1.19, but V, the worst plane, goes 1.97 -> 2.02. So it would not lower W1 by itself.
- **12.7 kHz fails badly [M*].** Leader A reads H 73.4 / 54.6 / 47.6 and V 46.8 / 35.5 / 42.1 deg at 8 / 10.1 / 12.7 kHz (hf-research worktree, `A7/6d/m1_A_epw10`). Holding about 76 deg needs roughly +28 deg.
  - The best local slopes at 10-12.7 kHz are about 0.75-1.35 deg/mm, and they trade against other bands.
  - On one Crowe-X body, going from a 36 to a 25.4 mm exit moved H at 12.7 kHz from 63 to 75 deg, at a loading cost (ADJUDICATION §9).
  - X08 at 1 inch already holds H 75-79 from 3.8 to 12.7 kHz (`wide_horn_design_rules.md`).

## 4. Settled negatives a handle search must not repeat

1. **Large body bumps on A or B.** ±6 mm and above is worse on W1 in every arm.
2. **H mid-body bulge to fix the 1.26-1.6 kHz dip on the 371 mm body.** The core barely moves. Scope matters: on the 479 mm leader a wider window gives -0.5 to -0.64 deg/mm there.
3. **H lip sharpening or a larger H lip radius** on the compact R-OSSE.
4. **V-lip beak and V timing** on hosts whose cost is DI slope or loading.
5. **Outward V channel at z 4-36 mm on E6.** It carries an on-axis node at 8482 Hz.
6. **Deep early H waist.** V collapses then balloons at 9.5-12 kHz (KH-025). At equal depth, z 39 is much worse than z 56 (KH-042).
7. **Strong waist on R-OSSE** (z 30-35, span to 75): H 90-98 deg at 4-5 kHz.
8. **Flare delay or slot:** S-bend of 16.95 deg/mm, rejected by the owner.
9. **cos 2phi squeeze as a "pinch":** V wall bulges, then stalls. Mirrored Gaussian lobes leave a crease.
10. **Axially squeezing corners back** (`front`=1): H 92-138 deg at 3-6 kHz.
11. **Free corner angle or signed side opening without a section check.** Scores improved while sections became plus-shaped; no score term sees shape.
12. **V-slowing as a portable knob.** It helps v04+waist and harms the pinched Track C body (KH-029).
13. **Entry-tangent gains with a flat source cap.** They were a source artefact (Track D).
14. **V5gd X-section on FAV-001:** 8-12.7 kHz H miss 3.7 -> 17.7.

**Loading.** Inward body edits raised minimum Re(z) in 45 of 45 pairs, while outward edits improved diagonal consistency in 41 of 45 (KH-045). Expect a trade. Throat length is the stronger loading lever: +30 mm took Re(z) at 830 Hz from 0.22 to 0.60, costing 6 deg of H at 12.7 kHz.

## 5. Noise floor

| Source | Size | Locator |
|---|---|---|
| Same surface, native vs record route | 0.000 deg; balloon 0.00006 dB | fold README §1; [M*] |
| Mesh EPW 8 vs 12, to 8 kHz | ≤0.12 deg H, ≤0.09 deg V; J 0.004-0.017 | `p2_v11_finalists` §A |
| Leader A, EPW 6 vs 10, 8-12.7 kHz | ≤0.08 deg | [M*] A7/6m |
| Re-stationed neutral (throat pilot) | 0.0105 J; under 0.02 J unresolved | `MATCHED_ACOUSTIC_PILOT.md` |
| Per-design mesh effect on J | up to 0.025 | `b1_mesh_2026-11-18` |
| Same surface, 29 vs 54 bins | W1 2.21 vs 2.10 | `READOUT_home_extension` |
| Screen vs verify, Home | SD 0.055 deg; frozen threshold **0.11** | `E_V2_COMPACT_DELTA.md` |
| Screen vs verify, compact | SD 0.044, bias -0.10; threshold **0.10** | same |
| J floor from frequency grid | 0.13 (v7), 0.47 (v10) | `b1_mesh` WP 2.3 |

- **Mesh is not the limit; sparse frequency sampling is.** The "verify" tier uses the same mesh as the screen, so it is not a mesh check (ADJUDICATION §3.1 region).
- **Use for a proof of concept:** same grid and mesh for control and arms. Ignore W1 changes under 0.11 deg. Require at least 0.25 deg to claim a win (proposed in RESEARCH_AND_NEXT §5, not adopted), then confirm on a denser grid to 12.7 kHz.
- The 633722 J gain (0.036) is only just above the per-design mesh effect.

## 6. Implications for the architecture

- **The record-host route is sound.** Zero-edit parity passed on 5 of 5 hosts.
- **The existing record knobs are the wrong ones** for these defects: they act on V timing and the lip.
- **Suggested first handles [I]:** H throat z 14-50; V early wall z 14-90; H, V and diagonal body; V working-mouth height. Start the waist at z ≥14 mm, or the outer source ring moves.
- **Use ±2-3 mm steps** and measure a Jacobian before any search.
- **Host choice decides the outcome.** Leader A tests the method but offers little gain and cannot reach 12.7 kHz. The finish parent has measured headroom to 8 kHz. X08 already meets the 12.7 kHz need and has responded to a local pinch.

## Key claims

- (measured) No body edit beat leader A (04d3561b8b20) or B on worst-plane wobble. The example horn 633722def7dc (V out 3 mm) is worse than its parent: W1 2.31 vs 2.14 deg, with J only 0.036 better.
  - docs/evidence/fold_study_2026-12-10/README.md:31-41 (sections 3); audit.json arms fold_a_native and fold_a_v_out3 (J 1.989 vs 1.953; V rms 2.14 vs 2.31)
- (measured) The H throat wall at z 14-50 mm is the strongest and most frequency-local place to move metal: about 1.7-2.8 deg of H width per mm at 5-8 kHz (inward widens), and at most about 0.12 deg/mm below 2.3 kHz for the plain waist arms.
  - CPU re-read of runs/20261201T053351Z-screen-de360f vs 20261201T070243Z-screen-227625 (v04), and ig_pair runs 20261210T072234Z-a27aaa vs 072505Z-a8a958, 073013Z-b43c36 vs 073257Z-4c4e09; peak cuts 4.1, 4.5 and 4.8 mm at z 30-31
- (measured) V-wall edits near the throat move H strongly although the H wall is unchanged: about 1.6-2.1 deg of H per mm at 8-10 kHz. Handles must be judged on all planes.
  - docs/evidence/hf16k_entry_2026-12-01/README.md result tables; KH-026; CPU re-read of runs 36465f, 26ae8e, 3d949b, 9952a3, cdf8fe against 227625
- (measured) Mid-body response is nearly linear and additive at 3 mm. On leader A the 6 mm odd response differs from twice the 3 mm response by 0.15 deg rms out of 3.0; H+V superposition error is 0.06-0.16 deg across five hosts. A plus/minus Jacobian should therefore work.
  - CPU re-read of the 100 stored fold-study responses listed in docs/evidence/fold_study_2026-12-10/audit.json, 900-8000 Hz
- (inferred) Mid-body H/V/diagonal handles have almost no headroom left on leader A: modelled best mix is under 1 mm each, worst RMS 1.97 to 1.95 deg. The finish parent has real headroom, about 3.1 to 2.3 deg.
  - Quadratic model fitted in-sample to the fold-study arms; consistent with solved finish V out3 3.394 to 2.821 (fold README section 3). Not solved at the predicted optimum
- (measured) Leader A does not hold its angle to 12.7 kHz: H 73.4 / 54.6 / 47.6 deg at 8 / 10.1 / 12.7 kHz. It needs roughly +28 deg, while the best measured local slopes at 10-12.7 kHz are about 0.75-1.35 deg/mm with trades elsewhere.
  - .claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A7/6d/m1_A_epw10/04d3561b8b20/bands/A/response.npz; same worktree docs/evidence/hf_speed_2026-12-11/laneA/A7_STATUS.md:32 (M1 H and V collapse). That the gap cannot be closed locally is inferred from the slopes
- (measured) Exit size is a stronger 12.7 kHz lever than wall edits: on one Crowe-X body a 25.4 mm exit gave H 75 deg at 12.7 kHz against 63 for 36 mm, at a cost in low-end loading.
  - docs/evidence/acoustic_audit_senior_review_2026-12-14/ADJUDICATION.md section 9 (one body, one solve each, ideal source)
- (measured) Leader A's limiting plane is V, and about 39% of its V wobble variance lies at 1.6-1.8 kHz, where no tested body handle moves V by more than about 0.12 deg/mm. Mouth height, not a wall bump, is the likely lever.
  - CPU re-read of the fold_a arms; KH-050 (working height 155 to 216 mm goes with 21 deg tighter V at 2 kHz, association only)
- (measured) The noise floor is set by frequency sampling, not mesh or re-solve. Re-solve is 0.000 deg, mesh at most 0.12 deg beamwidth, screen-to-verify W1 SD 0.055 deg, frozen Home threshold 0.11 deg.
  - fold README section 1; docs/evidence/p2_v11_finalists_2026-12-01/README.md results A; docs/evidence/campaign_rev6_2026-12-12/science/E_V2_COMPACT_DELTA.md:10-20
- (measured) The nearest prior version of the proposed idea (G4: four H and four V smooth wall stations searched with 13 body knobs from leader A) did not beat its seed: F 0.685 vs best 0.774. It stopped at 27 of 260, so it is not a verdict.
  - docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md; runs/20261212T170210Z-screen-b615db/search.ndjson (27 rows)
- (measured) The searchable record knobs that exist today (V timing, V-lip beak) gained only 0.029 and 0.227 J in 30 evaluations each, below the 0.468 bar. Whole-family reshaping gained 6.24 J on the rolled host.
  - docs/evidence/PRIORITY10_QUEUE_2026-11-19.md sections 9 and 11
- (measured) Local edits did win where the host lacked that freedom: X08 top/bottom centreline pinch of 15% cut J 2.56 to 2.22 and H wobble 5.3 to 3.0 deg, and the best speakers of the following 60-speaker search used 12-16% pinch.
  - docs/evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md (first results; overnight result); KH-051. One solve per matched case

## Gaps

- No fold-study data above 8 kHz. Mid-body sensitivities at 8-12.7 kHz on leader A are unknown; the HF slopes come from other hosts (v04, Track C).
- The H throat sensitivity for leader A is transferred from an earlier design in the same cma_a search (d22f9a6d46cd) at -4.5 mm. Linearity at 1 mm and transfer to 04d3561b8b20 are not solved.
- Fold-study handles use one broad window per plane, so there is no measured split of early, middle and late body on leader A. G4 has four stations but mixes them with 13 body knobs.
- No isolated, matched acoustic test of lip-only axial movement was found. The termination overlay study stopped at the geometry gate, and the finish family was searched jointly with body knobs.
- G4 was never resumed past 27 of 260 as far as my searches show. The OSSE termination-term composition has no solve that I could find.
- The delay21 top/bottom delay tests were closed without a solve (docs/ISSUES.md:221), so that lever is untested at 1-inch scale.
- Midbody grids were rebuilt with the current code because the saved recipe digests no longer match; the mm values for those arms could differ slightly from the solved surfaces.
- My beamwidth integrator reads 0.1-0.3 deg below audited W1 (for example 1.97 vs 2.14 on leader A). Variance shares and modelled gains are estimates.
- The X08 pinch is recorded as 15% of local height; I did not convert it to mm.
- Only partly read: directional sculpt v2, v3 and V-neck folders (used the family card and wave log), Track B screen 2, the A10 status file, THROAT_HV_CONTROL_AUDIT, KLANGFILM_HV_THROAT_AUDIT, and the large CONTINUITY and ISSUES logs (grep only). No web sources were opened in this lane.
- Most KH claims cited (KH-042 to KH-051) are marked unreviewed in the repo, and most matched tests are one solve per arm.
- Process note: two of my shell commands called bare python by mistake and hung; I stopped only those two tasks. Helper scripts are in the session scratchpad (fold_sens.py, geo_hf.py, s3.py to s8.py). No repo files, runs or GPU were touched.
