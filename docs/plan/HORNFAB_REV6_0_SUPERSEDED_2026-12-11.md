# HornFab Integrated Research & Product Development Master Plan — Rev 6

> **Replaced, do not follow.** By Rev 6.2. Status checked 2026-12-26: [register](../handoffs/README.md).

Date: 2026-12-11 (evening ET). Author role: senior architect / applied-mathematics reviewer / acoustic R&D planner.
Assignment: `docs/handoffs/HORNFAB_REV6_OPUS_INTEGRATION_HANDOFF_2026-12-11.md`.
Status: **PLAN ONLY.** No code, queue, lock, config, Git or GPU action was taken while writing it. R4 stays held.
Implementation and every GPU launch need separate authorization (owner decisions §7.3, then parent-integrator admission §5).

This is the single governing plan for the two technical orchestrators:
- **Orchestrator A**: Compact355/Home500 product development, campaigns, system integration, and parent integration authority.
- **Orchestrator B**: Scientific AI, mechanisms, hybridisation, throat/slot work, discovery.

It supersedes the sequencing (not the evidence) of:
- the Compact amendment (`docs/handoffs/HornFab_Compact_Home_and_Rolling_Campaign_Handoff_2026-12-11.md`, SHA256 `eabc18c8…a299`, verified);
- the Rev 5.5 review (`scratch/scientific_ai_rev5_5_2026-12-11/99_review/REVIEW_2026-12-11.md`);
- `docs/plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV5_2_2026-12-11.md`;
- the queue-audit senior plan and senior review (`docs/evidence/queue_audit_2026-12-11/`).

It does **not** supersede `AGENTS.md`, `docs/plan/00_ORCHESTRATOR.md`, the frozen `docs/plan/01_CONTRACTS.md`, or any owner amendment.

The controlling test for every task (handoff §7): *does it produce a better verified horn, a meaningful scientific result, or
remove a demonstrated release blocker?* Every work order below carries a one-word answer (**HORN / SCIENCE / BLOCKER**).
Anything that fails the test is in §7.1 (deferred).

---

## 0. Start here (one screen)

1. **Owner:** answer the decisions in §7.3. OD-1, OD-5 and OD-10 are needed before any Rev 6 GPU job; the rest gate later tranches only.
2. **Orchestrator A, CPU, now:** WO-A0 (state reconciliation) → WO-R1…R5 (five minimal runtime fixes) → WO-A1 (canonical W1
   replay + shortlist) → WO-A2/A3 (compact briefs and lineage configs) → WO-A7 (campaign manifest) → admission gates G0–G4.
3. **Orchestrator B, CPU, now, in parallel:**
   - WO-B1 (official W1 science dataset)
   - WO-B2 (split-plane parity)
   - WO-B3 (Composition C math fixes: research only, registration HELD)
   - WO-B5 (mechanism preregistrations)
   - WO-B8 (report-only GP/PySR diagnostics)
4. **First GPU tranche T0 (≤12 charged hours, §5.4):** canaries, controls, the Home installed A/B and factorial, and 60-valid compact pilot
   segments. **It does not wait for** Composition C, GP tooling, GUI work, broadband research or alternate-angle briefs.
5. **Continuous:** segments of 100 valid evaluations, typed checkpoint receipts, review every 6–12 h, backlog replenished below 48 h.

---

## 1. Executive decision, goals, state, sources, conflicts

### 1.1 Executive decision

1. **Two co-equal product programs, one evidence system.**
   - *Compact355*: the external horn shell is at most 355.6 mm wide.
   - *Home500*: continue the 80×50 / 900 Hz Home goal.

   Both use the owner rule: **one steady angle per plane** inside the permitted mean window, H and V equally important, no corridor
   wandering. Every report gives each plane's angle and its wobble.
2. **The first compact program is C12-80×50 under the existing Home measurement (HOME_POLICY_V1).** The angle target
   and measurement are unchanged; only the envelope differs. It needs one owner approval (OD-1).
   - The alternate-angle matrix (80×60, 90×60, 90×70, 100×70 with shifted onsets) starts as a **CPU replay study** on stored
     responses.
   - It becomes GPU optimisation only per separately owner-approved brief (OD-2) and an owner-sanctioned way to search it (OD-3).
   - Physics says the alternates are where *small* (C8/C10) horns belong (§1.6). They are not dropped; they are gated.
3. **Persistent lineages, not restarts.**
   - Exact CMA resume where bounds, generator, brief, fitness and source are unchanged.
   - An explicit child warm start, from physical knobs, where any of them change.
   - Segments of 100 valid evaluations, initial cumulative cap 300 per lineage, extension to 600 and then 1000 on verified evidence (§5.6).
4. **Science feeds product through preregistered, matched-aperture interventions on compact and Home parents.** Composition C
   registration stays **HELD** until the Rev 5.5 review defects are fixed. It is not on the campaign's critical path.
5. **Runtime: five minimal fixes only** (WO-R1…R5). No scheduler redesign, no GUI work, no new optimizer, no new objective version.
6. **The system lane is report-first.** It uses existing installed-solve, piston and angular-match tooling; E_level is research and
   E_slope report-only. A baffle-aware system finalist may outrank the horn-only W1 leader (handoff §3E).
7. **Budget: 120 charged GPU-lane hours** (OD-5 recommends active lane time, not elapsed).
   - Planned: 96 h of conditional backlog across four category ceilings.
   - Reserve: 24 h, held centrally and released only at checkpoints.
   - One ledger (§5.2). Measured throughput is about twice what the amendment assumed (§5.3).

### 1.2 Product and physics goals (binding definitions)

| Item | Definition used everywhere in this plan |
|---|---|
| Home target | Brief content `d5f27c726b67` (`home_two_way_80x50_xo900_w500_steady`, v11, constancy weight 1.0 / tol 0.165, band 350–8000). Search fitness F = `home_w1_v1` (AGENTS.md D-21); native J in `terms.J_v11`; W1 = `metrics.home_measurement` HOME_POLICY_V1, profile `816cb3e56efdf5dd` (H 900–8000 Hz window 75–85°, V 1600–8000 Hz window 45–55°, first connected −6 dB width, log-frequency trapezoid mean/RMS about the horn's own angle). |
| Do **not** conflate | `752322463e35` = `home_two_way_80x50_xo900_w500_steady_2026-12-08` (constancy 2.0 / tol 0.0625, band 900–8000, f0_v 1600), recorded in CONTINUITY 2026-12-10 as failing size5 search admission. `7d952879710c` = W400 J brief (held by W400 handoff D-21). These are three distinct identities. Never rank across them. |
| Compact355 | Product filter: outside shell width ≤ 355.6 mm, measured on the **solved outer surface** (WO-A1.4). It is a post-hoc product filter, not a score key and not a size5 change. The preferred comfortable fit is ≤ 345.6 mm (10 mm margin). Cabinet width is a separate, unresolved owner requirement (OD-4). |
| One angle | Per plane: mean inside the window, wobble = RMS about the plane's own mean. A constant 47° equals a constant 50°. |
| Milestones (research objectives, not admission) | Home500: verified W1 worst-plane ≤ 1.80° (stretch ≤ 1.60°). Compact C12-80×50: verified worst-plane ≤ 4.0° (stretch ≤ 3.0°), justified in §1.6. |
| Loading | Report Re z_throat over 500–900 Hz and the brief's load band separately. **A missing impedance or band is "unsupported", never zero deficit**. `load_deficit` returns `(0, None)` for missing data (`home_fitness.py:54-65`); every reader must check the second element. |
| System | Loading onset, pattern onset, crossover and real driver output are four separate claims. Linear BEM gives no SPL, distortion or compression guarantee. Stored levels are per unit **acceleration** (`meta.spl_reference`); add 20·log10(ω) before any velocity-referenced level. |
| Woofer-following V | Owner requirement 5 (`docs/evidence/home_goal_2026-12-08/README.md`): below the V knee, V widens toward the woofer through the crossover. It is **unscored today**. This plan reports it (E_level, installed widths) and does not score it (§3, WO-A6.3). WP4 (woofer-matched objective) stays blocked pending predictive validation (08 adjudication). |
| Portfolio aspiration (not a quota) | 12–20 distinct compact roots explored; 6–10 verified compact candidates across the approved product lanes; 2–4 installed system finalists if qualified; Home500 leaders; a scientific claim ledger with negative results; 1–2 prints for real impedance/phase/FR/polar measurements later. If none qualify, the report says so; thresholds are never lowered. |

### 1.3 Implemented / verified / held / blocked (checked this session)

| Capability | State | Evidence (checked 2026-12-11) |
|---|---|---|
| W1 measurement `home_measurement` with parameterised `HomePolicy` / `PlanePolicy` | **Implemented.** Alternate profiles derive their own profile ID automatically. | `hornlab_search/metrics/home_measurement.py:84-142` |
| `home_w1_v1` fitness | **Implemented** but **hard-wired to HOME_POLICY_V1** (80×50). Re-computation on `4086770a3c43` verify reproduces F 0.6289 exactly. | `search/home_fitness.py`; queue-audit senior review §1 |
| CMA exact resume + budget extension | **Implemented** ("caps persist unless explicitly extended", `cma.py:868`). Strict continuity proven on four r2 runs (ISSUES 2026-12-11). Restarts IPOP/BIPOP supported. | `search/cma.py:1-20, 585-880` |
| CMA-ME with W1 descriptors | **Implemented** (`cma-me-archive-v4-w1`, 1° cells over H 75–85 × V 45–55). **Sanctioned descriptors are only** `mean_bw_h_deg`, `mean_bw_v_deg`, `w1_h_mean_deg`, `w1_v_mean_deg` (`config.py:56`). Width/height/depth descriptors **do not exist** (they would need a new key: owner hold OD-9). | `search/cma_me.py:20-35, 98-106` |
| CMA / CMA-ME seed logging with `home_w1_v1` | **DEFECT, unfixed.** `round(v,4)` over string terms at `cma_me.py:1440`; same at `cma.py:1089`, reached when `strict_active(cfg)` is false. | read this session |
| GRID wall analysis (`narrow`/`--widen`) | **DEFECT, unfixed.** `families.param_get('FREEFORM', params, 'g_width_mm')` raises KeyError, swallowed at `pin_from_cma.py:319-330`. Grid knobs are silently skipped. | reproduced in the senior review |
| TuRBO `turbo_pool_v1` + strict cohort | **Implemented.** `MIN_COHORT_ROWS = 100` (admission floor), training cap `n_max` 256 (elite + maximin subset, `bo/data.py:29,299-306`). The campaign adapter `turbo_follow.py` uses F as target; the r2 failure (BRIEF=None) was fixed in the tool. **The intake floor is not a blocker for lineages of 300+ rows.** | `bo/turbo.py`, `bo/cohort.py:188`, ISSUES 2026-12-11 |
| Night controller reload | **Implemented** (`_reload_plan`, `run_campaign_night.py:1829`) but **accepts any change**, including edits to done/running job definitions. There is no append-only guard. | read this session |
| Stale-runner reporting | **DEFECT.** `night_status.py` reports p1 job `n420_2964_fit_c1` "running", 627 min stale; lock free; no BEM/Julia process. | run this session |
| Existing mechanism families (registered) | `sculpted_rosse_dir_v2p` (+ `_throat` H-only waist, `_entry` per-plane entry angle, `_midbody` H wall-angle mode), `sculpted_rosse_dir_v2f` (finish knobs; **meridian guard refuses every `g_roundover_mm`>0** on `d029476d576b`, CONTINUITY 2026-12-10), `directional_parent_v4`, `directional_throat_v5gd`, `cd_backbone_rows` (`rows_bb_v1`), `throat_sculpt_v1`, `fav008_roll_v2/v3`, osse_rollback (Crowe-X) | `hornlab_search/design/generators/` |
| Mechanism evidence | H mid-body wall-angle **does not move** the 1.26–1.6 kHz compact H dip core (`docs/evidence/midbody_2026-12-01/README.md`); every V-channel throat arm carries the 8482 Hz neck node, while `H_only_r10p5` is node-free (wave 1); HF16K p60/p65 are provisional, with H robust to 10.7 kHz under ideal source (08 checkpoint); signed body sculpt: outward V finish helped one parent, inward/throat pinch worsened steadiness (`fold_study_2026-12-10`, PROVISIONAL); Rev 5.5: rows_bb h065/h100 verify J 7.923/6.744 on a legacy brief, v2p rollback dose closed, Crowe (n,s) separate, FAV008 h_exit closed | cited files |
| Installed system tooling | `system/angular_match.py`, `explorer/target_profile.py` (WP1/WP2 accepted as research), `system/piston.py`, `system/crossover_study.py`, `tools/analysis/xo_loading_report.py`, `metrics/spinorama.py`, system8 case configs. **No 8 in woofer data** (10PR320/12PR300 only in `examples/systems/driver_*`). | listed paths |
| GPU / lock / disk at inspection | Lock **free**. No Julia or BEM. `nvidia-smi` showed **1503 MiB used, 36 % util, 50 °C** (not idle: GUI/desktop). C: **80 GB free** (92 % used). A CPU k-Wave/FDTD research process runs from **worktree** `.claude/worktrees/hf-research` (branch `research/hf-speed-2026-12-11`); this plan does not own it. | run this session |
| Branch / commits | Checkout on `task/rev55-sci-2026-12-11` @ `1118023c`. ACTIVE_STATE still cites `task/closeout-scorer-queue-2026-12-10`. `1118023c` lacks CONTINUITY/ISSUES (push-rule FAIL). `88da1776` INDEX link points to the wrong folder (Rev 5.5 review). **Push HOLD.** Additional worktrees exist (`git worktree list`: build-lane, cleanup, explorer, hf-research, hungry-sinoussi). 72 dirty paths, including the **live GUI lane** (`hornlab_search/gui/**`, `explorer/live.py`, untracked `gui/run_union.py`, `gui/study_monitor.py`). | `git status`, `git worktree list` |

### 1.4 Source registry (what each input is allowed to establish)

| ID | Source | Status | Used for |
|---|---|---|---|
| S1 | Compact amendment (verbatim, SHA verified) | proposal | product framing, compact matrix (as study design), seeds, budget categories |
| S2 | Rev 5.5 independent review | review; statuses literal | science holds, defects, governance, measurement rules |
| S3 | Queue-audit senior plan + senior review 2026-12-11 | review + CPU evidence | Home500 basin, trio tie, crossover reframing, defects, factorial E2 |
| S4 | Rev 5.5 RESULTS + status/ship | measured screen/verify receipts (screen tier; legacy briefs where noted) | mechanism dispositions |
| S5 | Rev 5.2 architecture | controlling science plan to date | CPU/model policy, PySR/TabPFN gating |
| S6 | Broadband dossier | research proposal | bounded interfaces only (§3, WO-B9) |
| S7 | Home goal README; woofer-matched plan + 08 adjudication | owner goal; accepted research | requirement 5, E_level, WP4 blocked |
| S8 | `midbody_2026-12-01`, wave-1 throat bank, HF16K 08 checkpoint, fold study, freeform portfolio | measured, scoped | mechanism priors |
| S9 | Live code reads and receipts this session (§1.3, §6) | verified this session | state, defects, throughput, disk |
| S10 | Literature: KH-001 (Keele patent, A≈0.9B); Batík OS-SE/R-OSSE author pages; Gu/You/Shen (abstracts); Toole/Olive (abstracts); CTA-2034-B (metadata) | access levels per `docs/knowledge/sources.yaml` | sizing heuristics (family-calibrated, never gates), mounted-analysis rationale |

### 1.5 Conflict decision ledger

| # | Conflict | Decision | Basis |
|---|---|---|---|
| X1 | S1 budget "60/30/18/12" vs "96 backlog + 24 reserve within 120" | Category **ceilings** sum to 120. Planned backlog is 80 % of each (48/24/14.4/9.6 = 96). The unplanned 20 % (12/6/3.6/2.4 = 24) is pooled as the central reserve. Verification charges only to Verification/System. | avoids double-booking (§5.2) |
| X2 | S1 throughput 60/90 s/eval vs receipts | Use measured: 29.4–30.0 s/valid eval job-inclusive for 500-class v2p (r2 `n420_d5f6_fit_c2` 4726 s/161; r3 hyb_ba 4527 s/151), 13.6 s for 373 mm biradial, 28–33 s for freeform. Plan at p90 = 2× p50. | S9 |
| X3 | S1 "height 160–280 first" for compact | **Rejected for 80×50 under HOME_POLICY_V1.** 50° V at 1600 Hz needs ≈ 330–350 mm height in the v2p family (§1.6). 160–280 mm is correct only for 60–70° V targets (C8/C10 alternates). | family-calibrated Keele, S3 |
| X4 | S1 compact canaries "across C8/C10/C12" in 0–12 h | GPU canaries run under the approved 80×50 target only. Alternate-angle results come from **CPU replay of the same responses** (one response → many measurement profiles). Alternate GPU lineages wait for OD-2/OD-3. | owner rule: alternates need separately approved briefs |
| X5 | S1 QD descriptors "width/height or depth/transition" | Not sanctioned in code. QD uses `w1_h_mean_deg`/`w1_v_mean_deg` only, which maps steady horns at **different constant angles**, exactly the owner's notion of diversity. Size descriptors: OD-9. | `config.py:56` |
| X6 | S3 named `4086770a3c43` as "best verified" | It is a **three-way tie** with `5f97d52b0b2d` and `7b8c0a55d1f3` (verify W1 1.891/1.903/1.912 inside the measured screen→verify spread −0.071…+0.056°). `7b8c` dominates on native J, crossover match and loading, so it is the default Home build/system candidate. | S3 |
| X7 | S2 vs S4 on rows_bb h100 "session's best construction" | h100 has the lower J only. h065 is better on ripple, flat, DI roughness and lfp50. Keep both, plus h082. No product claim: legacy v11cd brief with an unapproved hard/unpenalized envelope exception (OD-6). | S2 §3 P1 H8 |
| X8 | S4 "Crowe quartic tail real; n dimension CLOSED" | **Close local dose spending only.** Keep `g_n`/`g_s` as separate axes; quartic is not unique; validate on a third independent root (WO-B6). | S2 §3 P1 H5 |
| X9 | S4 "FAV008 interaction PASS" | Centre vs corners is **curvature**, not interaction. FAV008 h_exit program CLOSED for spending; no product claim. | S2 |
| X10 | S4 "split-path not a no-op (+38 DOF)" | Not established as a discretisation effect. Run the CPU array-parity test first (WO-B2). Absent, neutral and dosed are separate identities until proven equivalent. Do not edit digest-bound `grid.py`. | S2 §2A |
| X11 | S1 "ActiveProjection and existing wall/continuation reports first" vs the defect in wall analysis | Fix WO-R2 first. Until then, wall evidence comes from direct top-decile knob histograms (as in S3), not `narrow`. | S9 |
| X12 | Rev 5.5 "detached conditional launcher" vs controller | Do **not** canonise `runs/nights/rev55_wait_launch.ps1`. Use the existing controller plus WO-R4 append-only reload guard. | S2 H7 |
| X13 | S3 suggested CMA-ME descriptors "H width @900, depth" | Withdrawn (X5). | — |
| X14 | Verify-class grids (300–8000, 29 bins, 24000 cap) vs frozen contract (16000 cap, 300–16000/25 baseline) | Label verify-class results "**verify-class 8 kHz subband**", never full-band certification. Dense finalist checks (E-V3) state their actual band. | S2 P0 H2 |
| X15 | Rev 5.2 "scratch research may continue" vs dirty shared tree | Scratch research continues under B in `scratch/scientific_ai_rev6_2026-12-12/`. Nothing scratch-only feeds a production decision without a tracked replay script and checksummed inputs. | S2 governance |
| X16 | Concurrent HF/FDTD worktree vs "no worktrees" | Record it, do not interfere. Its outputs are **research inputs to WO-B9 only**. Owner to confirm whether it was authorized (OD-12). | AGENTS.md one-checkout rule |

### 1.6 Physics grounding for the product matrix (calculations; labelled inference)

Family-calibrated Keele relation. KH-001 patent form `θ ≈ 25e6 / (0.9 · x · f)` (x in mm, θ in degrees, f in Hz). On six verified
`sculpted_rosse_dir_v2p` designs it predicts below-knee **V** width to a median 0.99–1.07× (n = 8 frequencies each; queue-audit
senior review §3.2), and H to 0.92–0.96×. It is a **family-local estimator, not a gate**. KH-001 lists R-OSSE as out of scope for gating.

| Quantity | Result (patent form) | Consequence |
|---|---|---|
| H 80° pattern-control frequency at W = 345 / 325 / 300 / 285 / 265 / 220 mm | 1006 / 1068 / 1157 / 1218 / 1310 / 1578 Hz | At W = 345 the predicted H at 900 Hz is 89.5° (82–86° after the 0.92–0.96 H calibration). A compact 80×50 judged from 900 Hz sits **at** the 85° window edge, so expect elevated H wobble. Milestone ≤ 4°, stretch ≤ 3°. |
| H 90° / 100° at W = 345 / 285 / 220 | 90°: 895 / 1083 / 1403; 100°: 805 / 975 / 1263 | Wider H targets fit smaller widths. This is the physical basis of the C8/C10 alternates. |
| V height for 50° at 1600 Hz; 60° at 1800; 60° at 2000; 70° at 2000; 70° at 1800 | 347; 257; 231; 198; 220 mm | Compact **80×50 needs a 330–350 mm tall mouth** (predicted V at 1600 Hz: 62.0° at 280 mm, 52.6° at 330, 50.3° at 345). Short horns (180–260 mm) are 60–70° V horns. |
| Point-source first vertical null `sin θ = c/(2 f d)` (sanity oracle only), d = h/2 + frame/2 + 10 mm | C12 (h 340, frame 315): 34.4° at 900 Hz, 27.5° at 1100; C10 (h 300, frame 262): 27.0° at 1300; C8 (h 220, frame 210): 30.5° at 1500, 23.7° at 1900 | Smaller horns buy spacing. Each crossover choice puts the null at a comparable angle. The full complex sum with both polarities is mandatory (system8: −1 polarity gave 3.5–5.0 dB raw ripple on every case, +1 gave 19.5–33.4 dB). |
| Ideal-piston −6 dB matches (S1 table, from `system/piston.py` conventions) | 12 in first crossing 927 Hz; 10 in 1149 Hz | At 900 Hz the woofer width is **censored**; never invent a number. Horn-vs-woofer match at 900 is E_level only (08 adjudication). |

---

## 2. Architecture and responsibility matrix

### 2.1 Roles

| Role | Holder | Authority | Not allowed |
|---|---|---|---|
| **Parent integrator** | Orchestrator A | Git mutations, queue/manifest admission, campaign accounting, schedule conflicts with B, CONTINUITY/ISSUES/INDEX/ACTIVE_STATE writes, integration windows | Overruling a verifier FAIL. Waiving evidence gates. A human may replace A, but there are never two integrators. |
| Product orchestrator | A (same) | Compact/Home lineages, selection, system pairing, finalists | Inventing horn laws, scoring or optimizer methods beyond this plan |
| Science orchestrator | B | Scientific evidence ledger (`docs/evidence/rev6_science_2026-12-12/LEDGER.md`), mechanism preregistrations, B's GPU tranche **requests** (A admits them) | Its own production queue; editing A-owned files; registering families without A's integration window |
| Independent verifier | review role (fresh agent or human) | PASS/FAIL/NOT TESTED on gates G0–G7 and claims | Implementing; being the author of what it verifies |
| Owner | human | §7.3 decisions, launch authorization, push authorization | — |

Concurrency: at most **3 concurrent writers** (AGENTS.md). One GPU solve machine-wide. One checkout (no new worktrees). B's subagents
analyse saved data on CPU without limit on readers.

### 2.2 Shared implementation lanes: exactly one owner and one reviewer each

| Lane | Owner (exclusive writer) | Reviewer | Exclusive paths (writes) | Read-only for everyone else |
|---|---|---|---|---|
| L1 Selection / measurement / replay | A-selector subagent | B-models | `docs/evidence/campaign_rev6_2026-12-12/selection/**` (new), `tools/analysis/rev6_w1_replay.py` (new) | `metrics/home_measurement.py` (**no edits needed**), `explorer/**` (GUI lane owns) |
| L2 Optimizer / queue / runtime | A-runtime subagent | independent verifier | `hornlab_search/search/cma.py`, `search/cma_me.py`, `search/pin_from_cma.py`, `tools/night_status.py`, `tools/run_campaign_night.py`, `tools/night_queue/*.py`, new tests `tests/test_rev6_runtime_*.py` | `bo/**` (frozen for Rev 6, no edits planned) |
| L3 Generator geometry | B-geometry subagent | A-selector | **new** versioned modules only, under `hornlab_search/design/generators/` (named in WO-B3/B4), `tests/test_rev6_geom_*.py`, `tests/fixtures/rev6/**` | every existing digest-bound family file, `grid.py`, `rows_bb_v1_replay_allowlist.json` |
| L4 Installed system / driver | A-system subagent | B-models | `docs/evidence/campaign_rev6_2026-12-12/system/**`, `examples/systems/driver_ts/faitalpro_8pr200.yaml`, `examples/systems/driver_geometry/faitalpro_8pr200.yaml` (new data files, existing schema) | `hornlab_search/system/**` (no edits planned) |
| L5 Scientific models | B-models subagent | A-selector | `scratch/scientific_ai_rev6_2026-12-12/**`, `docs/evidence/rev6_science_2026-12-12/**` | production `.venv`, `bayes-venv` (no installs) |
| L6 Validation / evidence / logs | A (parent) | independent verifier | `docs/CONTINUITY.md`, `docs/ISSUES.md`, `docs/INDEX.md`, `docs/ACTIVE_STATE.md`, `docs/evidence/campaign_rev6_2026-12-12/READOUT_*.md`, `runs/nights/rev6_*.yaml` | `NOTES_FOR_SENIOR.md` is append-only for all |

**Excluded from Rev 6 writes:**
- The live GUI lane (`hornlab_search/gui/**`, `explorer/live.py`, untracked `gui/run_union.py`, `gui/study_monitor.py`);
- the hf-research worktree;
- `bo/**`;
- every existing generator family file;
- `docs/plan/01_CONTRACTS.md`;
- installed packages.

Collisions are recorded in `NOTES_FOR_SENIOR.md` and resolved by A at an integration window.

### 2.3 Interfaces and artifacts (one physical response identity)

| Artifact | Producer | Consumer | Identity fields (all mandatory) |
|---|---|---|---|
| `selection/shortlist.jsonl` | L1 | A lineages, B mechanisms | design_hash, physical_id (mesh+solve), run_id, family, generator kind + implementation digest, actual evaluated knobs, parent/root, brief_content_hash, source, mount, fidelity, freq grid hash, W1 profile id, per-plane mean/RMS/status, censor flags, outer-shell W×H×D, render path |
| `selection/w1_official.parquet` (or jsonl) | L1 | L5, A | as above plus `w1_*` from `measure_home` on raw cuts; never legacy `bw_*` arithmetic |
| Lineage configs `examples/typologies/campaign_rev6_2026-12-12/*.yaml` | A | controller | config SHA, seed_params, bounds, search block, brief content hash |
| Night manifests `runs/nights/rev6_t*.yaml` | A | controller | night name, lane, job ids (immutable once started) |
| Checkpoint receipts `docs/evidence/campaign_rev6_2026-12-12/gate_receipts.jsonl` | gate script (CPU) | A, verifier | lineage, segment, valid rows, best screen W1, best verified W1, coverage cells, refusal rate, decision |
| Mechanism preregistrations `docs/evidence/rev6_science_2026-12-12/PREREG_*.md` | B | A admission, verifier | hypothesis, parents, fixed/varied knobs, neutral, matched-aperture rule, predicted sign/size, stop rule |
| Science ledger | B | A, owner | claim, status (PASS/FAIL/NOT TESTED/HOLD), evidence path |

**Design Intelligence is advisory.** No job is created or launched from a `draft_unapproved` DI plan. DI may nominate a candidate for
WO-A1's shortlist, where it competes under the same deterministic rules. Explorer/DI/launchpad are used read-only for selection and
explanation.

**No duplicate BEM:** before admitting any job, A checks the solve cache by physical_id. Shared observations are referenced, never re-solved, unless
a determinism re-solve is the explicit purpose (labelled).

### 2.4 Sequencing: CPU implementation vs GPU freeze

1. **Window W0 (now → T0 launch):** all of WO-R1…R5, A0–A3, A7, B1–B3, B5, B8 run on CPU. Imported code (`hornlab_search/**`) may change
   only through L2/L3 owners with tests. The GUI lane continues on its own files.
2. **Freeze F1 (T0 launch):** while any Rev 6 night runs, `hornlab_search/**`, campaign configs, the brief files in use, and the controller
   code are **frozen**. CPU work continues on non-imported paths: evidence, scratch, `tools/analysis/rev6_*`, new data files not yet
   referenced by a queued job.
3. **Integration windows I1, I2, …:** at T0→T1 (≈12 charged h) and then every 24 charged h, or at owner request.
   - A writes `runs/nights/<night>/PAUSE`, waits for the running job to finish (never kill), and lands reviewed changes.
   - A runs the targeted tests (§6) and the full offline suite once per window, updates ACTIVE_STATE, CONTINUITY and ISSUES, and resumes.
   - Composition C registration (if ever approved) lands only in a window.
4. **Fail-closed identity:** every job's run provenance (search SHA, BEAT SHA, mesher SHA, brief content hash, generator digest) must
   equal the manifest's frozen identity for that tranche; mismatch → typed refusal (WO-R4).

### 2.5 Review gates

| Gate | When | Checks | Who signs |
|---|---|---|---|
| G0 State | before T0 | lock free, no BEAT/Julia host, controller absent, stale statuses reconciled (WO-R3), C: ≥ 45 GB free, GPU baseline recorded (`nvidia-smi` + Shared GPU memory counter), branch/commit recorded | A + verifier |
| G1 Runtime | before T0 | WO-R1…R5 tests PASS; resume/extension simulation receipts | verifier |
| G2 Measurement | before T0 | WO-A1 canonical W1 replay reproduces 4 known verify values to 1e-6 (4086/5f97/7b8c/d18619), shortlist identity complete | verifier |
| G3 Admission | per job | `campaign_size_policy --config`, `search_preflight` (sigma sweep), `shape_check`, `bo_compare/preflight_geometry --pool-size 2` for grid families, dry-run exit 0, brief content hash pinned | A (gate script) |
| G4 Owner | before T0 | OD-1, OD-5, OD-10 answered | owner |
| G5 Checkpoint | each segment end | §5.6 rules computed from receipts | gate script; A decides; verifier audits each 24 h |
| G6 Promotion | verify / installed / dense | same brief+measurement+fidelity only; δ rule §5.6 | A; verifier |
| G7 Claim | any scientific or product claim | evidence path + reproducible command + scope | verifier |

---

## 3. Work packages

Format: **ID — title (owner, test-of-value).** Schema/keys, formula/algorithm, entry point, bounded change, tests (commands, invariants,
expected receipts), blockers, fallback. Environment for every command:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"
```

### 3.A Orchestrator A

**WO-A0 — State reconciliation and freeze protocol (A, BLOCKER).**
1. Record:
   - `git branch --show-current`, `git rev-parse HEAD`, `git status --porcelain | Measure-Object`, `git worktree list`;
   - `tools/night_status.py --since-hours 48`;
   - lock files;
   - `Get-Process julia` (read-only);
   - `nvidia-smi --query-gpu=memory.used,utilization.gpu,temperature.gpu,clocks_throttle_reasons.hw_thermal_slowdown --format=csv`;
   - `\GPU Process Memory(*)\Shared Usage`;
   - free disk.
2. Reconcile the branch: ACTIVE_STATE cites `task/closeout-scorer-queue-2026-12-10` but the checkout is `task/rev55-sci-2026-12-11`. Do not switch branches with
   72 dirty paths. Decide the Rev 6 integration branch with the owner (OD-7), recorded in ACTIVE_STATE at I1.
3. Do not touch the GUI lane or the hf-research process.
4. Output: `docs/evidence/campaign_rev6_2026-12-12/STATE_W0.md`.
5. Fallback: if a BEAT host is alive with no controller, record it in NOTES_FOR_SENIOR and stop. Never kill indiscriminately.

**WO-A1 — Canonical W1 replay and 24–40 shortlist (L1, HORN).**
1. **Replay.** For every candidate response (all verify-tier responses plus screen responses from the compact census, ≤ 355.6 mm solve bbox and ≥ 5/4 H/V bins):
   - call `home_measurement.measure_home` on the raw `spl_h_db`/`spl_v_db` cuts with HOME_POLICY_V1;
   - additionally, **report-only**, call five alternate `HomePolicy` profiles (§4.4) on the same arrays;
   - record `measurement_profile_id`, status, support/censor per plane;
   - legacy `bw_*` arithmetic is forbidden.
2. **Identity.** Join on design_hash **and** physical_id. Record:
   - actual evaluated generator knobs (not seed);
   - generator kind and implementation digest;
   - brief_content_hash, source/mount/fidelity/grid;
   - parent and root ancestry from the recipe `parent_id`/config lineage;
   - verify siblings under `runs/*/verify/designs/*` (recover them explicitly; Explorer does not index them).
3. **Product geometry (WO-A1.4).**
   - Outer-shell W×H×D comes from the solved mesh nodes of the outer surface (full width = 2·max|y| for quarter meshes after mirroring). The solve-domain bbox is **not** accepted as the product size.
   - The geometry render (front/side) comes from the existing render skill.
   - Test against `4086770a3c43`: outer width ≥ g_width_mm + 2·wall (3 mm). If the existing readout's "W" equals g_width, record that the readout is inner-mouth width.
4. **Selection algorithm (deterministic):**
   1. Eligible pool = W1-valid both planes.
   2. Group by root lineage.
   3. Within each root, keep the best worst-plane RMS among designs with mean inside the window. Plus one "near-miss" per root (mean outside by ≤ 3°) when the root has no in-window design.
   4. Rank roots by worst-plane RMS.
   5. Take one design per root until 24.
   6. Fill to ≤ 40 with diversity picks: maximin over (outer W, outer H, depth, family) among the remaining roots.
   7. Always include the S1 seed list (`a6b3a35c9367`, `05fe12484ab9`, `3670f43bb8b7`, `1cf0c85ed4ce`, `63975bdb0e55`, `608eef092639`, `ffef21b39989`), the Home trio, and owner favourites with a hash.
   8. Report denominators (pool sizes per filter).
5. **Replay validity:** each shortlisted recipe must rebuild under current code to the archived arrays (generator replay parity; rows_bb via `tools/geometry/rows_bb_replay_parity.py` without `--write-allowlist`). A failed parity → listed as `replay_failed`, never admitted as a seed.
6. **Tests:**
   - `tools/analysis/rev6_w1_replay.py --selftest` reproduces verify W1 worst-plane 1.8907 (4086), 1.9026 (5f97), 1.9116 (7b8c) and the r2 d18619 value to |Δ| ≤ 1e-6;
   - malformed fixture (missing cut, NaN, censored) yields typed statuses, not numbers;
   - the shortlist file has zero rows with missing identity fields.
7. **Receipt:** counts per filter, shortlist with renders.
8. **Blocker:** none.
9. **Fallback:** if outer-shell extraction fails for a family, use the recipe's analytic outer offset and label it `outer_from_recipe`.

**WO-A2 — Compact brief identities (A, HORN; requires OD-1).**
1. Create `examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml` as a **copy of the d5f27 brief** with only these existing keys changed:
   - `name`, `description`;
   - `envelope.max_mouth_w_mm: 345.0`, `envelope.max_mouth_h_mm: 350.0`, `envelope.max_depth_mm: 260.0`;
   - `enforce: false`, `max_utilization: 1.30`, `sanity_max_mm: 1200.0`, `soft_penalty {weight 1.0, tolerance 0.05}` (size5 default, unchanged policy).
2. Targets, coverage_profile, objective, cd block, **grid block** and weights stay byte-identical. The grid must be identical so a geometry solved under either brief has the same solve spec (verify in step 4).
3. Validate with `campaign_size_policy --config` on a resolved config.
4. **Test:** solve-spec equality between a d5f27 config and a compact config for the same geometry, i.e. `config.solve_spec(mode, cfg)` hash equal. NOT TESTED today; if unequal, record why and accept separate physical ids (no hack).
5. Alternate briefs (OD-2) are **not** created until approved. Their YAML drafts may be written to `docs/evidence/campaign_rev6_2026-12-12/proposed_briefs/` and are never referenced by a job.

**WO-A3 — Lineage configs (A, HORN).** Exact recipes in §4.2/§4.3.
1. Each config copies its family block and generator digest from the seed run's `config.yaml`, sets `seed_policy: explicit` with the seed's **evaluated** knobs, and uses the search block template in §4.1.
2. Bounds rule: the seed run's bounds intersected with the product limits in §4.2. Width upper bound ≤ 345 for compact. Exponent/tmax are fixed unless the lineage spec frees them.
3. Run the `search_preflight` sigma sweep, picking sigma0 for ≈ ≥ 20 % in-basin. sigma0 < 0.25; ≤ 8 free keys for any sigma0 ≥ 0.25 (AGENTS.md).
4. Tests: dry-run exit 0; preflight 64/64 geometry; `shape_check` PASS; parity seed rebuild.

**WO-A4 — Home500 lineages and experiments (A, HORN).** E-H1…E-H5 (§4.3). Uses existing runs and configs. No code.

**WO-A5 — Verification and portfolio (A + L6, HORN).**
1. Promotion jobs use the existing verify mode on the lineage's own brief.
2. Dense finalist checks (E-V3) use an explicitly labelled verify-class configuration: 45×91 balloon, verify grid plus 1/12-octave 4–12 kHz with an insert at 8482 Hz, actual band reported. No full-band claim beyond the solved band.
3. **Portfolio file** `docs/evidence/campaign_rev6_2026-12-12/PORTFOLIO.md`:
   - per product lane, verified candidates with per-plane mean/RMS, outer size, family/root, loading, E_level vs 8/10/12 in pistons (supported bands only), render;
   - near ties and negative evidence kept.

**WO-A6 — System lane (L4, HORN).**
1. **E-S1 installed A/B.** Run `7b8c0a55d1f3` and `4086770a3c43` through the exact system8 `W1-3__12in` case configuration (cabinet, pose, 12 in proxy, LR4 900 declaration; `docs/evidence/sys_block_2026-12-11/`). The seed `cd7f1fa3199c` case already exists.
   - Report raw ripple for both polarities, vertical p90, null angle vs oracle, E_level by plane, installed widths at 700/900/1200 Hz.
   - Report the DI step against the woofer channel, from balloon-supported directions only.
2. **8 in driver data (data only).**
   - Add `faitalpro_8pr200` T/S and geometry files using the existing schemas of `examples/systems/driver_ts/faitalpro_10pr320.yaml` and `driver_geometry/faitalpro_10pr320.yaml`. Fill only published datasheet fields; any field not on the datasheet is `null` with a reason.
   - Test: the existing loaders accept it; the derived Sd-equivalent radius = sqrt(Sd/π) matches the datasheet Sd (S1 quotes 209 cm²; use the datasheet value read at the time).
3. **WO-A6.3, report-only crossover block** in the Rev 6 readout (no score):
   - bw H/V at 700/782/896/1028/1178 Hz (supported bins only);
   - balloon DI and DI step vs declared 8/10/12 in ideal pistons;
   - `angular_match.level_mismatch` 700–1150 Hz;
   - Re z 500–900 Hz;
   - listening window/SPDI via `metrics/spinorama.py`;
   - `tools/analysis/xo_loading_report.py` output.

   Implemented as a new analysis script `tools/analysis/rev6_xo_block.py` (L4-owned, report-only, not imported by production).
4. **Compact cabinet proxies (E-S3):** build C8/C10/C12 box cases only through the existing case-key/installed tooling (`system/assembly_pose.py`, `system/stage_plan.py`, `installed_campaign.py`).
   - Mounting identities: free-standing seated-overhang and flush/rounded are **separate identities**; no raked/asymmetric geometry.
   - Woofer/cabinet-only responses are reused only where the assembly approximation was validated against a coupled solve on the same case.
5. **CPU crossover scans** on stored complex fields:
   - LR2/LR4/LR8; relative polarity ±1; delay bracket ±1.5 ms at 0.02 ms (CPU-only grid; not the 0.5 ms contract default);
   - per-driver gain and two bounded PEQ (≤ +3 dB) as in `DspPoint`.
   - Report raw primary, masked as diagnostic. No SPL, distortion or excursion claim.

**WO-A7 — Campaign manifest (L6/L2, BLOCKER).** Design in §5.
1. Night files `runs/nights/rev6_t0_2026-12-12.yaml`, then successors `rev6_t1…`. Each is created fresh, validated (dry-run), and admitted only at a checkpoint.
2. Continuation segments are **new jobs appended** (WO-R4 guard).
3. The gate script `docs/evidence/campaign_rev6_2026-12-12/gate.py` reuses `docs/evidence/campaign_home_2026-12-11/gate.py`, `readout.py`, `resume_latest.py` and `selection.py` **by import with explicit arguments**. No copy-and-fork.

### 3.R Shared lane L2: the five minimal runtime fixes (BLOCKER; all before T0)

**WO-R1 — Typed seed logging.**
1. At `search/cma.py:1089` and `search/cma_me.py:1440`, replace the dict comprehension with a helper `_loggable_terms(terms)`:
   - numeric finite → `round(v, 4)`;
   - numeric non-finite → the string `"nan"`/`"inf"`;
   - str/bool/None → unchanged;
   - anything else → `repr`.
2. **Logging only**; the stored terms are untouched.
3. Tests `tests/test_rev6_runtime_logging.py`:
   - (a) a terms dict with `fitness_id`, `w1_status` (str), NaN and floats logs without raising, for both call sites (unit-test the helper, plus a monkeypatched seed path for cma and cma_me);
   - (b) the stored `run.json`/ndjson terms are byte-identical to the input.
4. **Invariant:** no change to any objective, archive, or resume key.

**WO-R2 — GRID wall analysis.**
1. In `search/pin_from_cma.py::wall_analysis`, resolve knob values for grid families from `row["params"]["grid"]["knobs"]` (the actual evaluated values), then fall back to `families.param_get`.
2. Replace the blanket `except Exception` with explicit handling. A knob whose value cannot be resolved is reported as `{"status": "unsupported", "reason": ...}` in `knobs[key]`, never silently omitted.
3. Tests `tests/test_rev6_runtime_walls.py`:
   - (a) a synthetic grid run whose top decile sits at the width upper bound reports `wall_hi_frac_top ≥ 0.5`;
   - (b) a real fixture of 20 rows copied from `runs/20261211T022459Z-screen-c0ec91/search.ndjson` (top decile 11/16 ≥ 418.2 mm in a 360–420 box) reports `g_width_mm` walled; with `--widen`, the proposed bound change is non-empty;
   - (c) an OSSE (non-grid) fixture is unchanged (regression).

**WO-R3 — Stale-runner truth in `night_status`.** A lane's "running job" is reported as running only if **all** hold:
- the queue log has START without END;
- the night's `queue_state.json` names it `running`;
- the lane lock is held and its PID is alive.

Otherwise it is reported `STALE (reason)` and never counted as running. No process is killed and no lock deleted.

Test: a fixture night with START-only log, no lock and dead PID reports STALE; the live-lock case still reports running.

**WO-R4 — Append-only reload guard and identity pin.**
1. In `_reload_plan` (`run_campaign_night.py:1829`), refuse (keep the previous plan, write a `RELOAD REFUSED` line) any reload in which a job id in `done ∪ {running}`:
   - changed its definition (dict equality of the job spec);
   - was removed;
   - or was reordered before a pending job.

   Pending jobs may be appended, or edited if not started.
2. Operators write night files atomically (write `.tmp`, validate with the runner's `--dry-run`, then `Move-Item -Force` rename). This is documented in the night README; no new YAML key.
3. **Identity pin:** the night's first gate job writes `identity_pin.json` (search SHA from `git rev-parse HEAD` plus a dirty-tree digest of `hornlab_search/**`, BEAT and mesher SHAs from the toolchain probe). Every later gate compares and fails closed on mismatch. This reuses the existing typed gate receipts mechanism (`docs/evidence/campaign_home_2026-12-11/gate.py`).
4. Nonzero exit propagation is already typed (0/75/124). Additionally, classify `verify` exit 2 "no eligible design" as `refused_no_eligible`, not `failed`, in the readout (no controller behaviour change).
5. Tests: mocked plans covering append OK; edit-done refused; remove-running refused; malformed file keeps the old plan; dead-PID restart reads `queue_state.json` and does not re-run done jobs.

**WO-R5 — Resume/extension receipts (test only, no code unless a defect appears).**
1. Use the existing `search/selftest.py` / mocked backend if available; otherwise a tiny CPU fake evaluator.
2. Prove for CMA:
   - (a) kill after a partial generation, resume with the same config → zero re-solves of done rows, identical pending vectors, `generation` not double-advanced;
   - (b) extend budget 60 → 160 via the supported path → the continuation equals an uninterrupted 160 run's candidate sequence;
   - (c) changed bounds → refusal of exact resume, and the child warm-start path records `warm_start` with physical knobs;
   - (d) CMA-ME W1 archive resume refuses a descriptor-pair mismatch.
3. If (b) fails, that is a demonstrated blocker. Fix it only in `cma.py` with a test, otherwise run fixed-cap lineages as new child segments (fallback).

**L2 regression receipt (G1).** Run with the env block above. Paste the full output; the expected result is exit 0 with 0 failures.
The existing files are the regression set; the `test_rev6_runtime_*` files are new.

```powershell
.venv\Scripts\python.exe -m pytest tests/test_rev6_runtime_logging.py tests/test_rev6_runtime_walls.py tests/test_rev6_runtime_status.py tests/test_rev6_runtime_reload.py tests/test_rev6_runtime_resume.py tests/test_search_cma.py tests/test_search_cma_me.py tests/test_search_cma_me_w1.py tests/test_search_strict_resume.py tests/test_cma_resume_real_checkpoint.py tests/test_pin_from_cma.py tests/test_tools_analysis_walls.py tests/test_night_status_truth.py tests/test_night_runner_restart_and_stop_truth.py tests/test_night_runner_live.py tests/test_night_admission_gate.py tests/test_campaign_gate.py tests/test_campaign_readout.py tests/test_home_fitness.py tests/test_home_fitness_support.py -p no:cacheprovider -q
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider
```

The second command is the full offline suite, run once per integration window. Rule 7 applies: no skip, no loosened tolerance, no widened assertion.

### 3.B Orchestrator B

**WO-B1 — Official W1 science dataset (L5, SCIENCE).**
1. Rebuild the v2p discovery dataset (1263 obs / 1243 hashes / 11 arms) **and** the Crowe/FAV008 cohorts with `measure_home` (profile `816cb3e56efdf5dd`), consuming L1's `w1_official` output. Never recompute width arithmetic independently.
2. Selection by brief_content_hash, not name.
3. Explicit `ok`, fidelity=screen filter, no `zip` truncation (assert equal lengths), NaN/censor typed, hidden fixed controls (bend, collar, source) recorded as columns.
4. Group keys: root lineage and physical response identity.
5. Keep the old discovery dataset as `discovery_legacy`, labelled.
6. Tests: the five Rev 5.5 sampled rows reproduce their knobs; legacy vs official differences reported per row; zero silent drops (count ledger).

**WO-B2 — Split-plane neutral parity (L3 CPU, SCIENCE/BLOCKER for s_v claims).**
1. Build the Crowe-X parent `a9d9616a788a` three ways:
   - absent key;
   - `g_s_v = g_s` (neutral);
   - neutral via a second independent call.
2. Compare inner and outer arrays (max |Δ|, max ULP), topology, station z, point-grid hash, mesh parameters, then mesher determinism (two meshings of the same arrays).
3. Outcomes:
   - (i) bit-identical arrays but different meshes → mesher non-determinism; record it and request a matched re-solve;
   - (ii) different arrays → the split path is a different law/discretisation; it stays a separate identity and any equality fast path goes in a **new** version, never `grid.py`;
   - (iii) identical arrays and meshes → the 0.324 vs 0.396 gap is a cohort difference (brief/source/grid); compare `c4_gap_n_only` (0.324133) only after identity checks.
4. No GPU unless outcome (i) requires one matched control (≤ 2 solves, charged to Science).

**WO-B3 — Composition C: corrected mathematics (L3 research, SCIENCE; registration HELD).**

The fixed definition implementers must use. No alternatives without B's written change.

1. **Parent and reference length.** Parent = an immutable tracked fixture in `tests/fixtures/rev6/v2p_leader_04d3561b8b20.json`: 13 knobs, bend, collar, source, parent body, sampling (49×96 quarter), units mm, implementation digest, run/design ids. `L_ref` [mm] = the axial (z) extent of the **unmodified parent inner surface**, from the throat plane to max z over all meridians and all native samples t ∈ [0, t_max]. Computed once and stored in the recipe; never per-meridian.
2. **Native coordinate.** t is the native kernel parametric coordinate (`_sculpted_rosse_v1.py`), not the sample index. Onset per plane t_on,H, t_on,V ∈ (0, t_max); azimuthal blend `t_on(φ) = t_on,H cos²φ + t_on,V sin²φ` (the convention already used for `a(φ)` in `grid.py`; derivative zero at φ = 0, π/2). Local coordinate `τ = (t − t_on(φ)) / (t_max − t_on(φ))` for t ≥ t_on, else τ = 0.
3. **Term (applied exactly once).** `F(τ) = 1 − (1 − (q_t τ)^n)^(1/n)`, defined only for `q_t τ ≤ 1`, with `q_t = 0.996` (named `q_term`, distinct from native `g_q`). Radial overlay `Δr(φ, t) = s(φ) · L_ref · F(τ)`, with `s(φ) = s_H cos²φ + s_V sin²φ` (dimensionless amplitude, **not** Crowe's mouth driver). There is no extra 1/q and no L/0.996 factor.
4. **Domain.**
   - Since τ ≤ 1 and q_t < 1, `q_t τ ≤ 0.996` and F is finite.
   - **Require n > 2** for C² at onset: near τ = 0, F ≈ (q_t τ)^n / n, so F″ → 0 iff n > 2.
   - Parameters outside the domain are **refused** (GeneratorError), never clipped.
5. **Derivative bound (test).** `F′(τ) = q_t (q_t τ)^(n−1) (1 − (q_t τ)^n)^(1/n − 1)`. At τ = 1 it is finite for q_t < 1. The test asserts finite F, F′, F″ on a 10⁴-point τ grid for every (n, q_t) corner of the exploratory box, and reports the max slope.
6. **Required tests before any GPU:**
   - neutral (s_H = s_V = 0) byte parity of inner **and** outer arrays vs the native family called independently;
   - analytic oracle Δr at three τ points;
   - zero before onset;
   - φ symmetry;
   - Jacobian > 0, no self-intersection, valid outward normal, wall clearance ≥ the family's existing guard;
   - all meridians (not samples);
   - two sampling densities;
   - stress at s = 0.20 (exploratory, not a registered bound).
7. **Registration** as a new family `sculpted_rosse_dir_v2p_cterm_v1` only at an integration window, after verifier PASS and owner OD-13. Until then: scratch module + tests in scratch, no GPU.
8. **Acoustic test** (when registered): neutral vs dose at matched outer aperture (a matched-size non-overlay control built by widening g_width to the dosed aperture), two parents (§4.5 M-C).

**WO-B4 — Per-plane roll timing and matched-aperture secondary flare (L3 config-only, SCIENCE→HORN).**
1. Uses **existing native knobs** of `sculpted_rosse_dir_v2p`: `g_apex_shift` (H), `g_apex_shift_v` (V), with `g_width_mm`/`g_height_mm` fixed (matched aperture). The v2p docstring records that earlier H rollback removes the 0.8–1.1 kHz H waistband on FAV-010. This is the Keele-style secondary flare at fixed mouth size with independent plane timing.
2. No new code. Design in §4.5 M-A.

**WO-B5 — Mechanism preregistrations (B, SCIENCE).** One PREREG file per mechanism M-A…M-F (§4.5) before admission. Each states:
- hypothesis;
- parents (≥ 2 independent roots; one compact, one Home500 where transfer is the question);
- neutral, fixed and varied knobs with values;
- the predicted sign on H RMS and V RMS separately;
- the stop rule (§4.5);
- cost.

**WO-B6 — Crowe (n,s) third-root validation (B, SCIENCE).**
1. Select (CPU) a third Crowe-X root with no shared ancestry with `a9d9616a788a`, or the two prior roots (recipe ancestry check).
2. Design a 2×2 in (g_n, g_s) at that root's own values ± the predeclared step (Δn = 0.3, Δs = 0.06, inside archived bounds), plus centre: 5 solves.
3. Prediction: separate main effects with the same signs as Rev 5.5 (higher n lowers the load deficit; s effect not collapsible into the gap).
4. Compare inverse-gap, quartic, monotone spline and main-effects models **by predeclared prediction error on these 5 new points**.
5. No production reparameterisation.

**WO-B7 — rows_bb backbone on the Home brief and one compact parent (B + L3, SCIENCE→HORN).**
1. CPU: W1 replay of the h065/h100 verify responses (legacy brief: report only; identity mismatch stated).
2. GPU (after OD-6 decision or under size5 default): on a compact `lecleach_ar` parent recipe whose mouth width ≤ 345 mm (built by the family's own L/mouth knobs, **not scaled**), solve control, `g_bb_h ∈ {0.65, 0.82, 1.00}` with `g_bb_v = 0`, plus the Rev 5.5 throat/rollin fractions `g_bb_throat_frac`/`g_bb_rollin_frac` copied from `examples/typologies/rev55_append_2026-12-11/lcar_bb_h100_v000_t25_r30.yaml`. That is 4 solves under the compact C12 brief.

**WO-B8 — Report-only model diagnostics (L5, SCIENCE).**
1. On WO-B1 data, compare exact GP (unit cube inputs from stored transforms, standardized outputs; isotropic Matérn vs ARD; 1 vs 5 restarts) against local quadratic, nearest neighbour, ExtraTrees and the existing TabPFN comparator (only if already installed and licensed; no new install).
2. Report:
   - lengthscale saturation fraction, condition warnings, posterior variance vs distance, tied acquisition rate;
   - arm-held-out **and** root-held-out errors, forward-time and out-of-basin tests;
   - top-k regret and calibrated interval coverage.
3. PySR: explanatory only, on one target (Crowe load deficit or V RMS), in the existing isolated venv, within the active-work cap.
4. **No acquisition-policy change, no autonomous selection.** Model-disagreement picks enter the campaign only as ≤ 10 % of a mechanism tranche after prospective calibration (OD-14).

**WO-B9 — Broadband bounded interface (L5, SCIENCE; CONDITIONAL).**
1. CPU P0 inventory per the broadband dossier §6 P0: archived responses ≥ 8 kHz, replayability, support, cost, failures.
2. Within the Verification budget: dense 4–12 kHz checks of finalists (E-V3) with an 8482 Hz insert and a source-sensitivity bracket where WP4's radial basis applies.
3. The FDTD worktree results are inputs only.
4. Solver contest, MMM, JAX-BEM, FMM: **DEFER** (not on the release path; owner window needed).

---

## 4. Experiment catalog

### 4.1 Common templates

**Search block (CMA lineage, product).** Existing keys only, copied from the r3 `hyb_ba` config:

```yaml
search:
  algorithm: cma
  popsize: null
  budget: 60            # first segment; later segments extend via the supported resume path (WO-R5)
  budget_counts: valid
  max_attempts: 180     # 3x budget for compact (refusal-prone), 2.8x for Home (r3 used 460/165)
  sigma0: <from search_preflight sweep, ≥20 % in-basin, < 0.25>
  seed: <unique per lineage, recorded>
  tolfun: 0.0
  infeasible_penalty: resample_strict
  error_policy: retry_same_then_stop
  fitness: home_w1_v1
```

**QD block** (CMA-ME, same lineage seed): `algorithm: cma_me`, `qd: {descriptor_h: w1_h_mean_deg, descriptor_v: w1_v_mean_deg, bins_h: 10, bins_v: 10}`, `infeasible_penalty: flat`.

**Solve/mesh:** inherit from the seed run; do not change EPW, balloon, distance or caps inside a lineage (identity).

**Fidelity identities:** screen = seed run's screen tier; verify = verify mode; dense = §3 WO-A5.

### 4.2 Compact355 lineages (product; brief `compact355_80x50_xo900_c12_v1`, pending OD-1)

Product limits for every compact lineage: `g_width_mm` hi ≤ 345 (product ≤ 355.6 outside shell); height and depth below. A lineage is
admitted only after WO-A1 replay parity and a G3 pass. CL-2 is admitted **only if** WO-A1 shows a root independent of CL-1. Otherwise it is
replaced by CL-3.

| ID | Seed (hash, run) | Family | Free knobs and bounds | Fixed | Hypothesis |
|---|---|---|---|---|---|
| CL-1 | `ffef21b39989`, `runs/20261209T204746Z-screen-fad467` (353×345×253) | `sculpted_rosse_dir_v2p` | `g_width_mm` 300–345; `g_height_mm` 300–355; `g_angle_h/v/d_deg`, `g_apex_radius(_v)`, `g_apex_shift(_v)`, `g_k`, `g_q`: seed-run bounds | `g_exponent`, `g_tmax` at seed | Near-square ~345×340 v2p at the H-window edge reaches ≤ 4° worst-plane |
| CL-2 | `05fe12484ab9`, `runs/20261201T060740Z-screen-8cf3c4` (353×349×259) | v2p | as CL-1 | as CL-1 | Independent-root replication of CL-1 |
| CL-3 | `a6b3a35c9367`, `runs/20261130T224602Z-screen-e9a52b` (338×276×238), **ported v2→v2p** with `_v` knobs = H knobs | v2p | as CL-1, height 270–355 | as CL-1 | Shallower start; tests whether height growth recovers V 50° at 1600 (§1.6 predicts it must) |
| CL-4 | Home trio parent `7b8c0a55d1f3` **rebuilt at width 345** (same throat, generator re-solve; not scaling) | v2p | as CL-1 | exponent/tmax at seed | Transfer: does the Home basin hold when width-capped? **CONDITIONAL**: the handoff disfavours downsized 500 mm clones as compact seeds, so CL-4 runs only if fewer than 3 independent compact roots pass WO-A1 replay. Otherwise its slot goes to the next-ranked divergent shortlisted root. |
| CL-5 | `63975bdb0e55`, `runs/20261030T064105Z-screen-1206a5` (283×191×110), typology H-OSSE/V-Hypex | typology | `L_mm` 86–260, `h_a_deg` 30–50, `h_s` 0–1.0, `v_rm_mm` 90–175, `v_T` 0–1 | mouth ellipse, anchors | **Canary only** under 80×50 (expected V too wide: h 191 mm). CMA lineage held for an approved 90×70/100×70 brief (OD-2). |
| CL-6 | `608eef092639`, `runs/20261027T051600Z-screen-ed1da9` (OSSE gcurve 340×292×144) | OSSE | **canary only** | — | Alternate 90×70 candidate (OD-2) |

The v2→v2p port (CL-3) requires a parity test: the v2p docstring states that *_v equal to the H values reproduces v2 exactly. WO-A3 asserts
byte-identical inner/outer arrays against the v2 recipe. If it fails, CL-3 runs in its native v2 family with the same bounds rule.

### 4.3 Home500 lineages and experiments (brief `d5f27c726b67`)

| ID | Kind | Recipe | Count (unique solves) | p50 / p90 h | Hypothesis / purpose | Stop / promote |
|---|---|---|---|---|---|---|
| E-H1 | **exact resume** of `runs/20261211T144842Z-screen-f95f7c` (hyb_ba) | same config; extend budget in segments of 100 valid via the WO-R5 path; first confirm WO-R2 wall report shows no walled knob | 100 per segment | 0.8 / 1.7 | persistent lineage from 151 valid | §5.6 |
| E-H2 | **child warm start** | seed `7b8c0a55d1f3` knobs; free `g_exponent` 4.2–5.2, `g_tmax` 0.93–0.99 (previously frozen); `g_width_mm` 430–495; `g_height_mm` 295–330; other knobs: hyb_ba bounds | 60 then 100s | 0.5 / 1.0 first | section/termination lever never searched | §5.6 |
| E-H3 | factorial (single-design, verify fidelity) | width {420, 456.78} × V-package {4086: angle_v 24.7476, apex_shift_v 0.79458; r2: 25.80, 0.76562}, plus `w420_h288.5`. The (456.78, 4086) cell exists at verify; one determinism re-solve | 5 | 0.1 / 0.2 | preregistered (queue-audit review §5): `w420` → H RMS +0.44±0.2, W1 +0.25; `v_r2` → V RMS +0.15±0.1, H −0.1; interaction \|Δ\| < 0.1 | Diagnostic; informs E-H2 bounds |
| E-H4 | CMA-ME W1 map | seed `5f97d52b0b2d`, hyb_ba bounds, QD block §4.1 | 100–150 | 1.0 / 2.5 | steady horns at different constant angles (the owner's diversity) | Admitted after WO-R1 |
| E-H5 | TuRBO matched pilot | `turbo_follow.py turbo` on the E-H1 cohort (same identity, ≥ 100 rows), F target, bayes-venv; 100 unique evaluations vs E-H1's next 100 | 100 | 1.0 / 2.0 | CMA vs TuRBO at equal unique evaluations and wall time | Report only; no autonomous switch |

### 4.4 Report-only alternate-target replay (CPU, no GPU; L1)

Profiles applied to **every** compact response, original measurement untouched. Each profile's ID is derived automatically by
`measurement_profile_id`. Profiles (H band lo/hi, window; V band lo/hi, window):

| Profile | H | V | Purpose |
|---|---|---|---|
| P0 = HOME_POLICY_V1 | 900–8000, 75–85 | 1600–8000, 45–55 | official |
| P1 matched-band 80×60 | 900–8000, 75–85 | 1600–8000, 55–65 | **target change at the same onsets** (handoff: same-band contrast first) |
| P2 80×60 onset | 1200–8000, 75–85 | 1800–8000, 55–65 | onset effect at fixed angle |
| P3 90×60 | 1200–8000, 85–95 | 1800–8000, 55–65 | C10/C8 |
| P4 90×70 | 1400–8000, 85–95 | 2000–8000, 65–75 | C8 |
| P5 100×70 | 1400–8000, 95–105 | 2000–8000, 65–75 | C8 |

Analysis:
- For each profile: count of W1-valid in-window designs, worst-plane RMS distribution, by outer width class (≤ 285, 285–325, 325–355.6).
- Report support/censor counts.
- Contrasts: P1 vs P0 is the pure angle effect; P2 vs P1 is the onset effect.
- **No causal claim across bands.**

Output: the evidence for OD-2 (which alternate briefs deserve GPU).

### 4.5 Mechanism tranche (B; Science category; preregistered)

Every mechanism arm has:
- a neutral control on the **same** parent, brief, grid, source and mesh policy;
- matched outer aperture unless aperture is the variable;
- per-plane mean/RMS, Re z, ripple, diagonal and detached-lobe flags, and HF neck checks (4–12 kHz where supported).

Stop rule: an arm stops when its effect on the targeted plane is below the measured screen→verify spread (δ, §5.6) in the predicted
direction, **or** when it worsens the other plane by > δ.

| ID | Mechanism | Parents (≥ 2 roots) | Design | New solves |
|---|---|---|---|---|
| M-A | Per-plane roll timing / Keele secondary flare at matched aperture (WO-B4) | compact CL-1 seed (or its best checkpoint design), Home `7b8c` | 2×2 + centre in (`g_apex_shift`, `g_apex_shift_v`) = seed ± 0.04 (inside 0.70–0.89), width/height fixed | 10 |
| M-B | H-only throat waist (`sculpted_rosse_dir_v2p_throat`) on compact parents | CL-1 best, CL-3 best | neutral (waist off) vs mild dose = `H_only_r10p5` radius (10.5 mm) with the curvature and extension values copied from `docs/evidence/directional_sculpt_throat_bank_2026-11-29_wave1/` | 4 |
| M-C | Composition C (only if WO-B3 PASS + OD-13) | leader `04d3561b8b20`, compact CL-1 best | neutral, matched-size non-overlay control, 2 doses | 8 (HELD) |
| M-D | Signed outward V finish (fold-study association) on compact parent | CL-1 best, CL-3 best | **only via an existing registered construction**. If none exists without editing a digest-bound family, HOLD (no new family for one association) | 0–4 |
| M-E | rows_bb backbone compact transfer (WO-B7) | compact lecleach_ar parent | control + 3 doses | 4 |
| M-F | Crowe (n,s) third root (WO-B6) | third root | 2×2 + centre | 5 |
| M-G | Downstream directional waist (HF16K p60/p65 class) via `directional_throat_v5gd`, a generic quarter-rows adapter, on compact parents | CL-1 best, CL-3 best | neutral vs the p65-class mild/downstream dose; values copied from `docs/evidence/hf16k_wp3_v4_2026-12-01/` configs. **CONDITIONAL** on the v5gd adapter accepting the compact v2p parent at geometry preflight (64/64) with neutral parity. Area-compensation variants (free/partial/full, Q2) are HELD until implemented and parity-tested. No flat-cap/depth-only/V-channel arms. | 4 |
| Controls | split-path matched control (WO-B2 outcome i only), h082 verify, mesh/frequency pairing | — | as needed | ≤ 6 |

**Controls, not lineages:** Crowe-X (`osse_rollback`), Keele biradial and ATH appear in the WO-A1 shortlist and T0 canaries as
reference controls only. Their compact seeds failed the corridor in r3/freeform. A lineage needs a re-bounded seed that passes a one-solve
corridor check, plus an H mouth-flare lever (queue-audit senior review C10). No exact proprietary Crowe/AudioHorn/ATH replication is
claimed.

Total new mechanism solves: 33–45 (M-C held → 25–37), inside the Science category (≈ 0.7–1.1 h at single-design cost). The rest of the
Science ceiling funds:
- **mechanism-transfer CMA arms:** ≤ 3 arms × 60 valid on the winning mechanism's knobs on a compact parent, admitted only after the arm beats neutral by > δ;
- the WO-B9 dense checks (charged to Verification).

Closed and not re-run without a new mechanism hypothesis:
- v2p rollback-depth dose (Composition A);
- FAV008 h_exit;
- local Crowe n dose;
- V-channel throat (8482 Hz node);
- flat-cap / depth-only / neck-node variants;
- H mid-body wall-angle mode for the 1.3 kHz dip core.

### 4.6 Verification / system experiments (V/S category)

| ID | Kind | Count | p50 / p90 h |
|---|---|---|---|
| E-V1 | verify top-2 + ≤ 2 diverse near-ties per lineage per 200 valid | ≈ 40 jobs × 4 designs | 2.0 / 3.6 |
| E-V2 | determinism and fidelity controls (re-solve of a verified design per lineage class; screen→verify spread estimate for compact) | 8 | 0.2 / 0.4 |
| E-V3 | dense finalist checks (45×91 balloon; 1/12-oct 4–12 kHz + 8482 Hz) | 12–20 designs | 1.5 / 3.0 |
| E-S1 | installed A/B Home (`7b8c`, `4086` in W1-3 case) | 2 | 0.3 / 0.5 |
| E-S2 | installed Home finalists (12 in and 10 in, two mounting identities) | 6–8 | 1.0 / 2.0 |
| E-S3 | compact cabinet proxies C12/C10 (C8 after OD-2/8 in data) × top compact finalists | 8–12 | 1.5 / 3.0 |
| E-S4 | CPU crossover scans on stored complex fields | CPU | 0 |

Installed case cost is planned at 8 min p50 / 15 min p90, from system8 (11 jobs in 1 h 28 including CPU readout).

---

## 5. Rolling campaign manifest design

### 5.1 Principles

- One controller, one GPU lane, `HORNLAB_GPU_LOCK=refuse`, existing `tools/run_campaign_night.py` plus WO-R4.
- Successor nights are created only at checkpoints, as new files, validated, and admitted by A. They are never edited while running.
- PAUSE between jobs via `runs/nights/<night>/PAUSE`. Never kill solves; never delete locks; `gpu-clean` only after an interrupted solve, per AGENTS.md.
- Backlog states: **READY** (all gates passed, owner-authorized), **CONDITIONAL** (named predicate on receipts), **HELD** (needs code or an owner decision).

### 5.2 Budget ledger (charged GPU-lane hours; one ledger)

| Category | Ceiling | Planned (80 %) | Reserve share (pooled) | Main contents |
|---|---:|---:|---:|---|
| Compact355 | 60 | 48 | 12 | CL-1…CL-4 lineages, compact canaries, compact QD (T2), compact TuRBO pilot (T2, conditional) |
| Home500 | 30 | 24 | 6 | E-H1, E-H2, E-H3, E-H4, E-H5 |
| Verification / system | 18 | 14.4 | 3.6 | E-V1–V3, E-S1–S3 |
| Science / broadband | 12 | 9.6 | 2.4 | M-A…M-F, controls, transfer arms |
| **Total** | **120** | **96** | **24** | reserve released only at G5 checkpoints by A, logged |

Charged time is the sum of `seconds` over job receipts in `runs/nights/rev6_*/summary.jsonl`, gates included. Calendar elapsed time is
recorded separately. At ~20 charged h per calendar day (review pauses, integration windows), the 120 h campaign spans **≈ 6–7 calendar days**.
OD-5 confirms the accounting unit.

### 5.3 Throughput model (measured; recompute after T0)

| Job type | p50 | p90 (planning) | Source |
|---|---|---|---|
| 500-class v2p valid eval, job-inclusive | 30 s | 60 s | r2/r3 receipts (4726 s/161; 4527 s/151) |
| compact valid eval (≤ 355 mm) | 20 s (inference: biradial 373 mm 13.6 s; freeform 28 s) | 45 s | r3/freeform receipts |
| single-design job | 45 s | 80 s | Rev 5.5 receipts 37–76 s |
| verify job (4 designs) | 150 s | 200 s | r2/r3 125–172 s |
| installed case | 8 min | 15 min | system8 |

At the planning p90, 48 compact hours buy ≈ 3800 valid evaluations, and ≈ 8600 at p50. The amendment's 2400–3600 estimate was conservative.
No solve count is promised. Allocation is by charged time.

**Disk:** 1.1 MB/valid eval (v2p), up to 2.75 MB (typology/biradial). The full campaign is ≈ 8–25 GB. Gate thresholds:
- warn < 45 GB free;
- **stop admitting new jobs < 30 GB free** (the disk gate already exists in night YAMLs as `g_*_disk`; set its threshold to 30 GB);
- free at inspection: 80 GB.

**Thermal:** after each job, record `clocks_throttle_reasons.hw_thermal_slowdown`. Two consecutive jobs reporting `Active` → PAUSE and
owner notification. AC power, no sleep, ventilation per OEM guidance.

### 5.4 Staged 96 h backlog (within 120). Hours are charged and cumulative.

**T0, 0–12 h (canaries and controls).** All READY once G0–G4 pass. Order within the tranche:

| # | Job | Cat. | p50 / p90 h | State |
|---|---|---|---|---|
| T0.1 | gates: disk, identity pin, lock | — | 0.01 | READY |
| T0.2 | E-H3 factorial (5) | Home | 0.1 / 0.2 | READY |
| T0.3 | E-S1 installed A/B (2) | V/S | 0.3 / 0.5 | READY |
| T0.4 | compact canaries: every shortlisted compact seed (24–40) as `budget: 1` under the C12 brief, plus 4 Home controls | Compact | 0.5 / 0.9 | READY (OD-1) |
| T0.5 | science controls (≤ 6) + M-A on Home `7b8c` (5) | Science | 0.15 / 0.3 | READY |
| T0.6 | CL-1…CL-4 first segments, 60 valid each | Compact | 1.3 / 3.0 | READY (OD-1) |
| T0.7 | E-H1 resume segment +100 | Home | 0.8 / 1.7 | READY |
| T0.8 | E-H2 first segment 60 | Home | 0.5 / 1.0 | READY |
| T0.9 | E-V2 compact screen→verify spread: verify the 4 best canaries | V/S | 0.05 / 0.1 | CONDITIONAL (≥ 4 W1-valid canaries) |
| T0.10 | M-A compact (5) + M-B (4) | Science | 0.1 / 0.2 | CONDITIONAL (T0.6 CL-1 produced a W1-valid design) |
| T0.11 | readout + checkpoint receipts | CPU | — | READY |

T0 total: p50 ≈ 3.8 h, p90 ≈ 7.9 h. The remainder of 12 h is a buffer.

**T1, 12–36 h (persistent searches).** CONDITIONAL on the I1 window and T0 receipts.
- CL lineages: survivors per §5.6 continue in 100-valid segments to 200–300 cumulative (≈ 8–14 h p90 for 4 lineages).
- E-H1 to 400 cumulative; E-H2 to 250.
- E-V1 promotions at each 200-valid boundary.
- M-E, M-F (9 solves); M-G (4) if its preflight condition passes.
- Fallback if a CL lineage stops: start the next-ranked shortlisted root (from WO-A1) as a new lineage.

**T2, 36–72 h (continuation, QD, TuRBO, alternates if approved):**
- best 3–5 compact lineages to 400–600 cumulative;
- E-H4 CMA-ME (Home), and one compact CMA-ME on the best compact lineage seed;
- E-H5 TuRBO pilot plus a compact TuRBO pilot if a compact cohort has ≥ 100 same-identity rows;
- E-S2/E-S3 installed;
- **if OD-2/OD-3 are approved:** C10/C8 alternate lineages from P3/P4/P5 replay winners (CL-5/CL-6 seeds become lineages);
- mechanism-transfer arms if any M arm passed.

**T3, 72–96 h (refinement and validation):**
- promising lineages to 600–1000 cumulative (each extension past 600 needs A's checkpoint note citing verified gain);
- E-V3 dense finalists; E-S2/E-S3 pairings with 8/10/12 in;
- source bracket on 2–4 finalists where WP4's radial basis applies.

**T4, 96–120 h (reserve):** portfolio deficits (an empty product lane, missing installed finalists, a failed dense check), decided by A at the 96 h checkpoint.

**Replenishment:** at each checkpoint A recomputes READY + CONDITIONAL hours. If that is < 48 h, A drafts the next tranche (new night file)
from receipts. **No automated config mutation**: every new job is a reviewed config or a supported resume segment.

### 5.5 Explicit READY job list for the first night file `runs/nights/rev6_t0_2026-12-12.yaml`

Job ids:
`g_rev6_disk`, `g_rev6_identity`, `eh3_w456_det`, `eh3_w420`, `eh3_w420_h288p5`, `eh3_vr2`, `eh3_w420_vr2`, `es1_7b8c_w13`, `es1_4086_w13`,
`cc_<hash>` × N (compact canaries), `ctl_<hash>` × 4, `sci_ctl_*`, `ma_home_{pp,pm,mp,mm,c}`, `cl1_s1`, `cl2_s1` (or `cl3_s1`), `cl3_s1`,
`cl4_s1`, `eh1_s1`, `eh2_s1`, `readout_rev6_t0`.

Every config path is under `examples/typologies/campaign_rev6_2026-12-12/`. Every job has:
- `timeout_s` = 3 × p90;
- env thread caps;
- `HORNLAB_GPU_LOCK: refuse`;
- the watchdog: `no_gain_valid: 0` (no-gain is judged at checkpoints, not by the watchdog), stall/refusal/resource watchdogs **enabled at their existing defaults**.

Fallback jobs (pre-validated, HELD unless a READY job is refused at G3): the next three shortlisted compact roots as `budget: 1` canaries.

### 5.6 Checkpoint, continuation, promotion and stop rules (predeclared)

δ (minimum meaningful W1 change):
- `δ = max(0.10°, 2·SD_sv)`, where SD_sv is the screen→verify standard deviation of worst-plane W1 measured on the lineage's product class (Home: n = 4 hyb_ba, deltas −0.071…+0.056 → SD ≈ 0.055°, so δ_Home = 0.11°).
- Compact δ comes from E-V2 at T0. It is frozen in the ledger before T1 and never lowered afterwards.

At each **segment end** (100 valid; 60 for first segments) the gate script computes, per lineage:
1. Δbest = improvement of best screen worst-plane W1 over the last two segments.
2. New W1 cells: in-window designs occupying previously empty 1°×1° (H mean, V mean) cells.
3. Pareto gain on (worst-plane W1, outer width) for compact lineages.
4. Refusal fraction = (attempts − valid)/attempts.
5. Sigma (from CMA state).

Decisions:
- **CONTINUE** if (Δbest ≥ δ **or** new cells ≥ 2 **or** Pareto gain) **and** refusal fraction < 0.5 **and** identity pin OK.
- **RESTART (IPOP, same lineage, supported `search.restarts`)** if there is no CONTINUE criterion for 2 segments, sigma < 0.01, and lineage best is within 3δ of its product-lane best.
- **STOP** otherwise. The hours return to the category pool. Bound flags alone are never a stop reason; a walled knob is reported (WO-R2) and A decides whether a child warm start with widened bounds is justified.
- **PROMOTE (E-V1)** at every 200-valid boundary: top-2 by screen worst-plane W1 among in-window designs, plus ≤ 2 near-ties within δ of best that differ by ≥ 10 % normalized knob distance or come from another root.
- **Extension past 300:** requires a verified improvement ≥ δ within the lineage, or a verified design new to the product lane's portfolio.
- **Extension past 600:** additionally, A's written checkpoint note.
- **Past 1000:** owner.
- **Stop the campaign category** when 2–3 consecutive tranches give no verified Pareto gain and no new coverage.

Verify promotion compares only same brief, measurement and fidelity. **Never lower δ to manufacture success.**

### 5.7 Emergency pause and recovery

| Event | Action |
|---|---|
| Disk < 30 GB | Gate refuses the next job; owner notified; A prunes nothing automatically (raw responses are preserved) |
| Thermal throttle ×2 | PAUSE; record; resume after owner check |
| Identity mismatch | Gate refuses; A investigates; no resume until the pin matches or a new tranche identity is declared |
| Job crash/OOM | Controller records the typed exit. A crash counts only after a clean reproduction (`hornlab-gpu-job` skill); `gpu-clean` before the next measurement |
| Stale status | WO-R3 view; reconcile against lock/PID/summary; never kill or delete |
| Owner pause | PAUSE file; the running job completes; resume by deleting PAUSE (the owner's own action) |

---

## 6. Risk and acceptance ledger

### 6.1 Status of claims and capabilities at plan time

| Item | Status | Reproduce / scope |
|---|---|---|
| `4086` verify W1 / F recomputation | **PASS** | queue-audit `review_scripts/xo_dir.py`; exact |
| Screen→verify spread (Home hyb_ba, n = 4) | **PASS** (measured −0.071…+0.056) | senior review §2 C4 |
| Defects R1 (`cma.py:1089`, `cma_me.py:1440`) | **FAIL** (present) | read lines |
| Defect R2 (`pin_from_cma.py:319-330`) | **FAIL** (present) | `python -c` param_get KeyError reproduction |
| Stale-runner reporting | **FAIL** | `tools/night_status.py --since-hours 30` |
| Reload append-only guard | **FAIL** (absent) | `run_campaign_night.py:1829-1852` |
| CMA strict resume (four r2 runs) | **PASS** (recorded by close-out) | ISSUES 2026-12-11 |
| CMA budget extension end-to-end | **NOT TESTED** | WO-R5(b) |
| Cross-brief solve-spec equality (compact vs Home) | **NOT TESTED** | WO-A2 step 4 |
| Outer-shell product width extraction | **NOT TESTED** | WO-A1.4 |
| v2→v2p port parity | **NOT TESTED** | WO-A3 |
| Archive seed replay under current digests | **NOT TESTED** | WO-A1 step 5 |
| Composition C registration readiness | **FAIL** (Rev 5.5) | WO-B3 |
| Split-path neutral equivalence | **NOT TESTED** | WO-B2 |
| lcar exception owner approval | **NOT TESTED** | OD-6 |
| Push compliance `1118023c` | **FAIL** | `git show --stat 1118023c` |
| INDEX link `88da1776` | **FAIL** | Rev 5.5 review |
| GPU idle | **NOT IDLE at inspection** (1503 MiB, 36 %); recheck at G0 | `nvidia-smi` |
| Disk headroom | **PASS** (80 GB free) | `df` |
| Installed-system confidence | **LOW** (no measured driver/phase; ideal-source horn) | system8 readout |

### 6.2 Risks

| Risk | Control |
|---|---|
| W1 vs discovery confusion | Only `measure_home` outputs carry the W1 label; legacy arithmetic is labelled `discovery_legacy` |
| Brief / source / mount / fidelity mixing | All rankings keyed by (brief_content_hash, measurement profile, fidelity, source, mount); the readout refuses mixed tables |
| Missing / censored data | Typed statuses; missing load ≠ 0; censored width is a lower bound, never a number |
| Geometry/digest parity | Replay parity before seeding; no allowlist hand-edits; new families only in integration windows |
| Cross-lineage leakage (science) | Root-held-out splits; physical-response dedup before splits |
| Code freeze breach | Identity pin fails closed; L2/L3 owners only |
| Concurrent lanes (GUI, hf-research) | Excluded paths; their outputs read-only |
| Backup / restore | Before T0: copy `runs/nights/*/summary.jsonl`, `search.ndjson` of active lineages and the evidence dirs to a dated backup folder outside `runs/` (the existing `consolidation-backup-*` convention, umbrella level). Restore test: rebuild one lineage's resume state from the backup in a temp root (CPU, dry-run) |
| Numerical uncertainty | δ from measured spread; dense checks on finalists; band stated |
| Installed-system over-claim | Raw-primary, both polarities, no SPL/distortion claims; confidence labels per §1.2 |

---

## 7. Exclusions, owner decisions, dispatch

### 7.1 Deferred (fails the test-of-value for this campaign)

| Item | Status |
|---|---|
| GUI/Studies redesign | DEFER. Read-only queue truth via WO-R3 and readouts is enough |
| New optimizer or objective version | excluded |
| Full broadband solver contest; MMM; FMM; JAX-BEM | DEFER (WO-B9 P0 inventory only) |
| ShinkaEvolve, TabICL, OpenEvolve, Co-Scientist | excluded/stopped |
| SALib on optimizer history | excluded (biased sampling) |
| New CAD system | excluded |
| V12 weighting changes | excluded |
| Broad watchdog redesign | excluded |
| Dome / MEH programs | separate future research |
| W400-J successor | held by the W400 handoff (D-21); not part of Rev 6 |
| QD size descriptors | OD-9 |
| r4 | held, to be retired by OD-10 |

### 7.2 INCLUDE / CONDITIONAL / DEFER decisions for the handoff's §4 additions

| # | Addition | Decision | Where |
|---|---|---|---|
| 1 | Persistent search and stop logic | **INCLUDE** | §4.1, §5.6, WO-R2, WO-R5, E-H1, E-H5 |
| 2 | HF economics | **CONDITIONAL** (finalist dense checks only; contest deferred) | WO-B9, E-V3 |
| 3 | GUI/DI campaign truth | **INCLUDE minimal / DEFER redesign** | WO-R3; DI advisory only |
| 4 | Scientific intelligence report-only | **INCLUDE** | WO-B1, B8 |
| 5 | Physical portfolio and archive | **INCLUDE** | WO-A5, §6.2 backup |
| 6 | Pending integration dependencies | **CHECK** | WO-A1 step 5 (rows_bb parity), WO-A3 (seed routing W400/W500 by brief hash), WO-R5 (zero-active-dimension seed = `budget: 1` single run, not CMA) |

### 7.3 Owner decisions (only genuinely unresolved choices)

| ID | Decision | Recommendation | Gates |
|---|---|---|---|
| **OD-1** | Approve brief `compact355_80x50_xo900_c12_v1` (envelope-only copy of d5f27: W 345, H 350, D 260, size5 soft) | **Approve** | T0.4, T0.6 |
| OD-2 | Approve alternate-target briefs for GPU (80×60 / 90×60 / 90×70 / 100×70 with onsets per §4.4) | Decide after §4.4 replay (T0 + CPU) | T2 alternates |
| OD-3 | How to search alternates: native J on the approved brief, or a sanctioned parameterised W1 fitness (`home_w1_v1` math with the brief's windows/bands as a new fitness ID) | Parameterised fitness, keeping v1 byte-identical | T2 alternates |
| OD-4 | Must the cabinet also be ≤ 355.6 mm wide? | State it; it decides 12 in viability | E-S3 |
| **OD-5** | 120 h = charged lane time (recommended) or elapsed | Charged | ledger |
| OD-6 | lcar legacy hard/unpenalized envelope exception: approve, or re-run under size5 | Re-run under size5 for anything product-facing | WO-B7 |
| OD-7 | Git: integration branch for Rev 6; repair of `1118023c` (exception vs follow-up commit; no history rewrite) | Follow-up commit plus explicit exception note | push |
| OD-8 | HF16K half-model tier / ≥ 12 kHz verify for finalists | Defer to after T3 unless a finalist shows an HF anomaly | E-V3 |
| OD-9 | New QD descriptor keys (width, height, depth) | Defer; W1 descriptors first | — |
| **OD-10** | Authorize the Rev 6 campaign (T0) and retire r4 | Authorize T0 after G0–G3 | T0 |
| OD-11 | Confirm that requirement 5 (V follows woofer) governs crossover interpretation (report-only now) | Confirm | readouts |
| OD-12 | Was the hf-research worktree / FDTD lane authorized? | Owner states | WO-B9 |
| OD-13 | Composition C registration after WO-B3 PASS | Decide after the test receipt | M-C |
| OD-14 | Allow ≤ 10 % model-disagreement picks in mechanism tranches after calibration | Defer to the B8 result | — |

### 7.4 Dispatch: Orchestrator A (paste-ready)

> You are Orchestrator A (product + parent integrator) for HornFab Rev 6. Governing plan:
> `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`. Read §0, §1.2–1.5, §2, §3.A, §3.R, §4.2–4.4, §4.6, §5 in full;
> AGENTS.md wins on conflict.
> 1. Do WO-A0 first and write `docs/evidence/campaign_rev6_2026-12-12/STATE_W0.md`.
> 2. Assign L2 to one runtime subagent for WO-R1…R5 (tests named in §3.R; paste outputs).
> 3. Assign L1 to one selector subagent for WO-A1 (canonical `measure_home` only).
> 4. Assign L4 to one system subagent for WO-A6 (data/report-only).
> 5. Max 3 concurrent writers. Do not touch `hornlab_search/gui/**`, `explorer/live.py`, `bo/**`, existing generator families, `01_CONTRACTS.md`, or the hf-research worktree.
> 6. Create configs per §4.1–4.3 only from existing keys. Validate each (`campaign_size_policy`, `search_preflight` sigma sweep, `shape_check`, geometry preflight, dry-run).
> 7. Build `runs/nights/rev6_t0_2026-12-12.yaml` per §5.5. Do **not** launch until G0–G4 are signed and the owner has answered OD-1, OD-5, OD-10.
> 8. During any night: imported code frozen; land changes only in integration windows (§2.4). Admit B's mechanism jobs only with a PREREG file.
> 9. Every pushed commit updates CONTINUITY and ISSUES; push only with owner authorization (OD-7).
> 10. Report at each checkpoint: charged hours by category, lineage decisions (§5.6), verified gains, portfolio deltas, refusals.

### 7.5 Dispatch: Orchestrator B (paste-ready)

> You are Orchestrator B (science) for HornFab Rev 6. Governing plan:
> `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`. Read §1.2–1.6, §2, §3.B, §4.4–4.5, §5.6, §6.
> 1. You own the science ledger `docs/evidence/rev6_science_2026-12-12/LEDGER.md`, scratch root `scratch/scientific_ai_rev6_2026-12-12/`, and new versioned generator modules/tests only (L3).
> 2. You have no production queue: submit GPU requests as PREREG files to Orchestrator A.
> 3. Start now on CPU:
>    - WO-B1 (official W1 dataset, consuming L1 outputs);
>    - WO-B2 (split-path parity);
>    - WO-B3 (Composition C, exact math in §3.B; registration HELD; no GPU);
>    - WO-B5 (PREREG M-A, M-B, M-E, M-F);
>    - WO-B8 (report-only diagnostics);
>    - WO-B9 P0 inventory.
> 4. Never invent horn laws or ranges beyond §3.B/§4.5. Copy dose values from the cited evidence files. Statuses are PASS/FAIL/NOT TESTED/HOLD, literally.
> 5. No installs, no new production dependencies, no edits to digest-bound families, `grid.py`, allowlists, `bo/**`, the GUI lane, or the hf-research worktree.
> 6. Closed mechanisms (§4.5) stay closed without a new hypothesis.
> 7. Report negative results with the same prominence as positive ones.

---

## 8. Senior adversarial self-review

**Gaps I could not close in planning (they are work orders, not assumptions):**
1. Compact screen→verify spread is unmeasured. δ_compact is set at T0 (E-V2). If the spread is larger than Home's, T1 decisions will be slower. That is honest.
2. Outer-shell product width is not yet extracted from meshes (WO-A1.4). Until it is, "≤ 355.6" is unverified for every candidate.
3. Cross-brief solve-spec equality is assumed only as a goal (WO-A2 step 4). If false, compact and Home solves are separate physical identities and the "one response, many profiles" economy still holds **within** each brief (the alternate profiles are CPU replays of the same response either way).
4. Budget-extension behaviour end-to-end is NOT TESTED (WO-R5b). The fallback (fixed-cap child segments) loses exact CMA continuity, so lineages would become warm-started chains. That is acceptable, but it must be labelled.
5. The archive seeds' current-digest replay is unknown. Some October/November seeds may fail parity; WO-A1 replaces them with next-ranked roots.

**Contradictions checked:**
- Compact height. The amendment asked for 160–280 mm first; I overruled it for 80×50 using a family-calibrated estimator from n = 6 designs of one family. If a compact v2p horn holds 50° V at 1600 Hz with < 300 mm height, X3 is falsified. CL-3 (starting at 276 mm) is the falsification test.
- Alternate targets are gated on OD-2/OD-3 while the amendment wanted them in 0–12 h. The CPU replay delivers the same information without violating the owner rule.
- r3's `no_gain_valid: 0` watchdog means lineages rely on checkpoint rules. §5.6 is therefore load-bearing and must be implemented in the gate script before T1.

**Resource double-counting check:**
- Verification is charged only to V/S, mechanism solves only to Science, and lineage segments only to their product category.
- Reserve is the pooled 20 %, not extra hours.
- Installed cases are in V/S.
- E-H3 is in Home (diagnostic of the Home basin).
- Sum check: 48 + 24 + 14.4 + 9.6 + 24 = 120.

**Unattested assumptions:**
- Compact eval cost of 20 s p50 is an inference from biradial/freeform timings; recompute after T0.
- Thermal behaviour over multi-day runs is unmeasured on this laptop.
- The bayes-venv for TuRBO lives at `C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv` (from the r2 night file), outside the canonical checkout. Confirm it is still the sanctioned interpreter (AGENTS.md capability lanes) before E-H5.

**Missing tests I deliberately did not add:** none that a work order needs. The full offline suite runs once per integration window, plus targeted tests per WO. Native tests (mesher/CAD) run before any new family registration.

**Failure recovery:** covered in §5.7. The one unrecoverable class is an identity drift discovered after several segments (a silent code change). WO-R4's identity pin is therefore G1-blocking, not optional.

**Owner approvals still required before any GPU:** OD-1, OD-5, OD-10. Before T2 alternates: OD-2, OD-3. Before M-C: OD-13. Before a product-facing rows_bb claim: OD-6. Before push: OD-7.

**Does every task pass the test?**
- Runtime R1–R5 remove demonstrated blockers (R1 crashed CMA-ME in r2; R2 hid an active bound; R3 shows phantom jobs; R4 protects a multi-day rolling manifest; R5 guarantees lineage persistence).
- A1–A6 and E-* produce verified horns or system evidence.
- B1–B9 produce scientific results or unblock product mechanisms.

Nothing else is in scope. **No GPU launch is authorized by this document.**
