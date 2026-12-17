# HornFab unified discovery and co-optimization | Master implementation plan

**Version 1.1 · 14 December 2026 · Unified architecture and dispatch plan · Review checkpoint**

The approved amendments below supersede the original dispatch order and historical reservations.
See [implementation evidence](#10-implementation-and-self-review) for the tested scope. No new
GPU allocation, live deployment, objective changes, physical promotion or fabrication.

## Executive decision

Build **one fixed-horn evaluator** and make archive discovery a change of input scope. Keep standalone horn discovery productive in parallel. Spend the next *new* GPU allocation only on an uncertainty that changes which design advances. The first such question is whether an installed source model can predict compatible complex pressure and power for a known assembly. The present evidence cannot support a physical winner.

|Priority|Outcome|Dependency and decision|
|---|---|---|
|0|Preserve active work, freeze the study, distinguish unknown from infeasible|Parent owns the boundary. Approve only CPU and dry-run work first.|
|1A|Choose a saved horn and get legal cabinet, driver, pose and crossover hypotheses, or a useful empty result|Correct geometry before ranking. No S3, measurements, archive scan or new BEM dependency.|
|1B|Prove installed identity, source units, field reuse and replay refusal|Run alongside 1A on existing evidence. No real worker. Treat the low-frequency finding below as a blocker for coupled output.|
|2|Automatic archive discovery and offline DSP comparisons|Archive consumes 1A. DSP fixtures consume 1B. Neither waits for the other or for a physical prototype.|
|3|Matched installed reference, geometry sensitivity and selection challenge|Requires explicit allocation, backend and numerical gates. Stop early on unresolved physics.|
|4|Conditional horn refinement, measurement and release|Campaign S3 governs in-loop search. Low-level measurement can start earlier by separate approval. Physical claims and build have independent gates.|

**What changed the decision.** The legacy full grid retained 784 rows and all missed the requested height range. A larger optimizer would search an invalid domain. The 49 non-repeat installed cases reproduced 42 SYS-18 failures and seven inconclusive screens. This review also found 305 negative minimum resistance eigenvalues in 2,499 case-frequency samples under a *trial* area conversion. All were at or below 158.74 Hz. The stored pressure average is not generally power-conjugate to the axial drive. This is a reason to test the conversion and solver together, not a finding of physical gain. Frozen v2 does not use that matrix for port coupling.

**Approved sequence.** Parent owns integration. Discovery owns A1a → A1b → A1c, then A2.
Installed science owns B1 in parallel and can proceed with dry B2 and isolated D controls.
An independent reviewer challenges the evidence without writing. With the parent and both leads
writing there are no further writer slots. Transfer a released slot to UI. The read-only fixed
preview can ship once A1c and isolated UI tests pass. Installed integration, archive and physical
claims have separate gates.

## Orchestrator start here

Use **one parent orchestrator, two implementation leads and one independent read-only scientific reviewer**.
The [fixed-horn plan](FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md) supplies the first product and its
admission rules. The [discovery and co-optimization proposal](../handoffs/HORNFAB_FULL_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_SENIOR_RESEARCH_2026-12-13.md)
supplies the archive, conditional optimization and experimental controls. **This document replaces both
execution queues.** The originals remain evidence. Do not start a separate coordinator for each document.

The shared decision is whether a particular installed system deserves the next validation hour.
Fixed and archive differ only in how observations enter. Each horn carries the same supported-frequency
and placement evidence to one shortlist. A validated installed response can then support many terminal
DSP trials. Change hardware only if residual errors survive that cheaper test. Standalone campaign
progress remains independent. The only later join with horn optimization is a matched conditional
challenge to the best validated fixed assembly.

### Release and ownership at the 14 December checkpoint

|Order|Owner and work|Exit and downstream consumer|
|---|---|---|
|0 · Now|Parent freezes exact dirty inputs and reconciles reservations with A/S/B. R independently reads §10. Zero additional writers presumed available until checked.|Return an accept, revise or hold decision per slice. Preserve the local pilots. No code or deployment during plan review.|
|1 · Parallel when released|Discovery reviews A1a, A1b, A1c then fixed UI. Installed reviews B1 then B2 dry evidence and D controls. Local pilots exist for all. See §10.|Discovery hands exact observation, geometry, support and refusal fixtures to Installed and R. Installed returns capability limits to Discovery and R. A failed physical check blocks the affected claim only.|
|2 · Two independent branches|Discovery finishes A2 comparable global selection on frozen samples. Installed finishes fail-closed B2 with campaign S as sole live-cache owner, then constrained D experiments with matching support.|Discovery can finish without B2. A1c plus UI parity releases the read-only feature independently. B2 plus D and R allow a priced validation request only.|
|3 · Gated|Campaign A/S/B retain S3. V/X uses a separately approved reference and convergence budget. M owners handle hardware, protection and measurement.|X3 reference → X4 fixed geometry → X5 selection challenge. Only confirmed controls and signed S3 can enter H. No spend or production changes in this release.|

**Writer allocation.** Count other active workspace writers first. With three free slots both leads each
own one and the parent holds one for integration. With two, the parent stays read-only until one lead
yields. With one, serialize the two lead packets. With zero, run R and read-only reconciliation only.
UI uses the Discovery slot. D uses the Installed slot. A lead may delegate a bounded read-only check or hand off its
slot to one writer, never expand the pool. Prefer Terra for inventory, fixtures and repeatable checks.
Reserve senior reasoning for scientific contracts, architecture and adjudication. No nested orchestrators,
new queue, worktrees or locks. Parent alone accepts changes. R never signs a change it authored.

**Handoff rule.** Use this table and §10 for current state, §6 for scoped instructions and §7 for
acceptance. Existing dirty work is an input to assess. Reproduce before extending it. Every lead returns
base HEAD, initial and final file digests, exact files and commands, counts, worst counterexample, costs,
remaining unknowns and rollback. A changed input invalidates only dependent receipts. Parent checks each
diff against its initial bytes, runs the affected tests, takes R's disposition, and releases one slice at
a time. Keep historical identifiers and campaign results readable. Never blanket-reset a dirty checkout.

### Copy the following block to the parent orchestrator

```text
Parent orchestrator | GPT-6 high | canonical C:/Users/hunte/Hrns/hornlab-search
Read AGENTS.md and docs/plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13.md
as the sole dispatch plan. Start with the review checkpoint. No code changes until the owner resumes
implementation. Refresh HEAD, the tracked AND untracked scoped files, current lane reservations,
latest Rev6 check-in, controller state and GPU lock without modifying them. Resolve conflicts before
assigning a writer. Use the §9 environment and §6 packets with the following overrides.

1. Send R now, read-only. Independently challenge the §10 numbers and test a missing alias, equal
   geometry with different response, translated prism, one-sided XO, late Pareto winner, inverted
   source sign and incomplete case. Require separate code, numerical, physical and UI decisions.
2. After release assign Discovery and Installed in parallel where slots
   permit. Discovery owns A1a/b/c acceptance, fixed UI, then A2. Installed owns B1 acceptance,
   B2 integrity then D. Parent alone owns server.py, shared index edits and final integration.
   Transfer preview_identity.py and test_preview_identity.py to Installed after A1c acceptance.
   Discovery then reads them only. Freeze the lookup API. Recheck A1c parity after every B2 edit.
3. Do not reimplement the fixed pilot or the shared case locator. Re-run focused controls and fix
   only reproducible gaps inside the assigned packet. Preserve legacy replay. Require R before a
   merge. A1c + isolated UI can release locally even while installed physics is blocked.
4. Stop at any ownership collision, unresolved schema, missing evidence, budget boundary or request
   for additional compute. Report the independent work that can continue. No live server restart,
   GPU or native solve, campaign dispatch, production objective edits, physical promotion or fabrication.
5. Return one decision table showing accepted changes, outstanding scientific gates, capped costs,
   hashes, exact replay commands and the smallest next experiment. No second plan.
```

### Copy-ready lead assignments for the next authorized wave

```text
Discovery lead | Terra high, senior review for geometric discrepancies | one writer slot
Canonical checkout C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md plus §§3, 4, 6, 7, 9 and 10
of docs/plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13.md.
Review only until parent releases the files. Own only A1a/b/c paths in §6, then fixed UI JS and
its lifecycle test, then A2. Use the §9 thread caps. No campaign files, job routes, solves or
historical identifier edits. Treat existing changes as unaccepted pilots. First obtain a matched
Home 80×50 control and the deliberately mismatched 80×60 control. Report support, geometry, counts,
depth-policy refusals and time separately. Require independent confirmation of translated prism
distances. Stop a dependent slice on a contrary witness. Hand the exact observation, box, pose,
support, code SHA and refusal fixtures to parent and Installed. Release both identity files.
With parent-owned server routes test fixed preview in isolation and send R a release receipt.
Then complete A2 on 12 and 24 explicit observations using the same evaluator. Prove batch, order,
tie and interruption invariance. Return controls and coverage before any truncation. Budgets are
X1 ≤60 s quick, ≤15 min deep, UI ≤30 CPU min, A2 ≤15 CPU min per pilot. No full archive launch.
```

```text
Installed lead | GPT-6 high | one writer slot
Canonical checkout C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md plus §§3–7, 9 and 10 of
docs/plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13.md.
Review only until parent releases the files. Use §9 caps. Start B1 independently of Discovery.
Own system/installed_work_audit.py and tests/system/test_installed_basis_audit.py for B1.
Reproduce the 49-case and FAV-009 controls. Require a complex two-source off-diagonal energy
check, mixed direction support refusal and a projected-area sensitivity check. Record missing
power-conjugate receiver evidence. Stop physical reuse there. Do not patch the solver.
After the A1c identity handoff, run B2 on the three stored stage packets, compare full digests
and producer metadata and demonstrate zero dispatch on malformed data, missing fields or replay
miss. S owns the existing live case locator and solve boundary. Send S failing controls only.
Use the existing §6 D functions next, matching the 49 frozen scores, choices and grids before
any analytic DSP extension. Reject angle-dependent filters and separate port control. Report
unsupported cases explicitly. If identity ownership is unavailable, run isolated D first.
Ceilings B1 10, B2 15, D 10 CPU minutes. No stage call, objective change, GPU or live service.
Return R a field capability table and the minimum discriminating experiment with cost and stops.
```

## 1. Audit and provenance

Canonical C:/Users/hunte/Hrns/hornlab-search, task/rev55-sci-2026-12-11, HEAD **549ee53fa272b7982939901fdfed51e993f83c5f**, 29 ahead at inspection. The change since [the prior CPU adjudication](FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md) was a campaign check-in. [Assignment](../handoffs/ASTRA_FULL_SYSTEM_SENIOR_ADJUDICATION_AND_ORCHESTRATION_HANDOFF_2026-12-13.md), [original and integrated audit](../handoffs/HORN_WOOFER_READINESS_SENIOR_REAUDIT_2026-12-13.md), [discovery report](../handoffs/HORNFAB_FULL_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_SENIOR_RESEARCH_2026-12-13.md), [research addendum](../handoffs/HORNFAB_FULL_SYSTEM_FULLTEXT_RESEARCH_ADDENDUM_2026-12-13.md). Exact input hashes and reproducible probes are at the end. This is the proposed execution order across those documents. Earlier evidence and owner decisions remain intact.

**Scope of verification.** Direct code checks, previous same-session CPU runs, fresh offline tests and independent paper checks are distinguished below. The review used targeted searches for long documents under the repository reading rule, including the frozen contract and Rev 6, bounded excerpts of living logs and specialist reviews. It did not independently reproduce every historical run, inspect every reference in the older bibliographies or establish every historical claim. No new meshing, solve, full archive rescore, browser session, physical measurement, package install, runtime access or Git mutation.

### Operational constraints

**Superseding checkpoint.** HEAD moved to `b5bdeea5` during review. The original snapshot below is
historical. See the [14 December check-in and 01:36 addendum](../evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-14_0130.md)
and [shared case change](../evidence/campaign_rev6_2026-12-12/speaker/S3_REPLAY_ROOT_CAUSE_2026-12-13.md).
Commit `b07ffe42` already passes the shared cache root. In `search/speaker_fitness.py:291–355,484–503`
the existing locator and checks cover the mesh, model, grid, score and angle metadata. A miss can
still reach the solve branch. Keep this locator. S owns enforcing a replay-only refusal before that
branch and binding field bytes to trusted evidence. New helpers in §10 do not retrofit the live path.
Commit `b06bccf2` repaired the campaign chain. The check-in reports a relaunch. The listed PIDs were
absent at recheck, which proves neither success nor available capacity. Require current receipts and
B signoff. Never restart the chain from this plan.

- [AGENTS](../../AGENTS.md), [orchestrator](00_ORCHESTRATOR.md), [frozen contracts](01_CONTRACTS.md), [Rev 6 §§3,5,11](HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md) and [lane protocol](../evidence/campaign_rev6_2026-12-12/lanes/PROTOCOL.md) govern. Existing approvals stay with their owners. This plan cannot spend them. The live HF handoff supersedes the old idle assumption. At inspection tools/night_status.py showed a live lock held by PID 11324 despite no controller job. GPU sample 100%, 84°C. [19:31 check-in](../evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-13_1931.md) reserves the Roll V2 retry and following 20-job night. Rev6c stopped 16/31, 15 pending. Preserve STOP, retries, queue, workers and existing GUI. Never clean a live host.
- **Reservations, not inferred people.** A owns queue, Git, CMA and shared logs. S owns installed speaker files, speaker fitness and evaluator dispatch. B owns campaign science, geometry and signoff. HF has a live compute claim. GUI exact-selection repair, generator changes, family registry, skills, favorites, status and shared docs are dirty. No reliable active editor count follows from Git. Three read-only reviewers here wrote no files. **Zero additional writer slots confirmed**. Parent verifies reservations via existing lane signals and current diffs before any writer starts. No second registry. Available slots = max(0, 3 − confirmed concurrent writers), with unknown reservations held. Count the parent when writing. If full, read only. If one, serialize 0 → A1 → B1 → A2 → B2. With two, pair A1/B1 then A2/B2. A third slot is optional for tests or product, after fixture freeze. Parent integrates one change at a time through A while campaign ownership persists. No active campaign edits to GUI, combine, dsp, objective, BO or existing families. No new worktrees.
- Recheck night status, lock, process and thermal state before any allocation. No queue edits, commits or push by these packets. [Active state](../ACTIVE_STATE.md) is a pointer. Follow the latest actual lane evidence and owner changes.

### Findings that affect implementation

Paths below omit hornlab_search/ unless explicitly rooted. PASS means only the stated check. R denotes recorded results, C code inspection, T fresh CPU evidence, U untested.

|Evidence|Audit result and consequence|
|---|---|
|T/C · archive|explorer/build.py:74–143 joins overlay rows to artifacts. The default Nov 30 ledger has 10,856 lines, 10,726 distinct design hashes, 8,318 replayed, 2,516 not replayed and 22 unloadable. It is neither the current archive nor an eligibility census. system/portfolio.py:54–97,114–137 uses k=6, scan 60, requires p_balloon, collapses geometry and limits overflow reporting. Preserve as a control.|
|C · identity|system/horn_assets.py:377–386,476,622–645 uses physical ID preferentially and collects aliases. horn_import.py:225–244 and woofer_seed.py:1730–1745 can still miss a selected old run. ISSUES.md:700 reports curve collisions. Verify response, mesh, source and solver identity before collapsing. Same compressed NPZ hash is sufficient for byte equality only. A different digest requires validation or separate records.|
|R/C · rectangular fit FAIL|tools/bassbox.py:507–523 sets internal W=H=frame+20 mm. system/bass_reference.py:166–264 rejects by that depth before sampling. woofer_seed.py:690–741,1043–1090,1532–1542 applies F3, samples extremes, hashes partial geometry and can substitute zero for missing excursion. Prior 19-driver run 64→245 limit took 1.737→9.252 s, 266→3,237 evaluations, 84→784 retained, 76→524 nondominated. All 784 heights 371–372 mm vs 470–850. 768 high port ratios and 692 negative excursion margins are different per-driver AES-derived drives, not common-level failures.|
|T · crossover export|[Home study §2.2](../research/home_system_synthesis_2026-12-11/HornFab_Crossover_System_Optimization_Opus_Handoff_2026-12-11.md) describes 720 trials. [CSV](../evidence/home_system_synthesis_2026-12-11/crossover_audit_60horns.csv) contains 360 rows, 60 horns × 3 sizes × baseline/selected. At 900 Hz 10/12/15-inch median H mismatch 2.5/1.0/1.2 dB, worst ±25° medians −14.15/−15.8/−22.0 dB. Better matching can coincide with worse vertical dips. The export cannot prove an exhaustive failure or a causal size effect.|
|R/T · installed|[S2](../evidence/campaign_rev6_2026-12-12/speaker/S2_readout_v2.md) prior score_case replay matched all 49 with max loss delta 0 and zero status changes. EPW6 17 FAIL + 5 SCREEN_ONLY, EPW8 25 + 2. Repeats, related poses and lineages are dependent. Current saved arrays all have 51 samples from 39.685 to 4031.747 Hz. Report curves have 55/57/61 bins due to the standalone splice. A 2 m vs 10 m incompatible case remains excluded.|
|T/C · policy correction|Rev 6:110–130 and system/speaker_score.py:20–48,81–100,182–185 set **five** selectable frequencies 800, 900, 1000, 1100, 1200 Hz × LR2/4/8, 700 diagnostic. The earlier shorthand 800/900 is a comparison, not the search space. Stored choices 38 at 800, ten at 900 using 897.97, one at 1000 using 1007.937 Hz. Phase at the nearest sample is not exact nominal alignment. Shared ±6 dB EQ depends on the spliced high band even for the installed-only decomposition. Retain frozen v2 as a control.|
|C · join FAIL for authority|system/boundarylab/stage.py:394–410 keeps BL inputs clean. funnel.py:390–408,451,965 reads adapter seed and sorts by mechanical reach. gui/data_hw_assembly.py:343–359 can select the first pose/diameter/port match. crossover_study.py:547–585 includes paths and candidate_id, which itself includes XO. Thus separate screen rows may represent identical fields. Neither plan labels nor existing crossover IDs are sufficient physical keys.|
|R/C · S3 FAIL|[Checker review](../evidence/campaign_rev6_2026-12-12/science/S3_CHECKER_REVIEW.md#L92) requires fresh success. [Chain](../evidence/campaign_rev6_2026-12-12/queue/smoke_v1c_chain_2026-12-12.out#L144) shows 15 solved, one angle refusal producing five complaints, two untouched snapshot directories and another 15 missing replay designs. Final FAIL (20 problems). Lock contention confounds replay. search/speaker_fitness.py:265–315,421–437 looks under the current run. outcomes.py:88–98 lets missing status through that check. Fix provenance and replay before another GPU smoke.|
|U · physical and UI|No validated production Pa/V ranking, common protected level, numerically resolved system winner or new workflow browser pass. [S5](../evidence/campaign_rev6_2026-12-12/speaker/S5_woofer_waveguide_feasibility.md) says current geometry cannot support the proposed waveguide. Conditional OD-15 does not clear this blocker.|

## 2. Scope decisions and crosswalk

|Priority and prior IDs|Disposition and alternative|Decision owner and evidence|
|---|---|---|
|0 · D-A, H1, H8, G0, P0, A6, B1|Adopt one evaluation boundary and separate horn quality, spatial integration and protected output. Separate product readiness from research. Reject a common scalar across intents.|Parent, owner for policy. C/T identity gaps.|
|1 · D-B, G1–2, P1–4, B2–6, R2/3/7/15/16/17, H2/H6|Modify to enumerate compatible assets globally after fixed parity. Correct sizing before pruning, actual pose before fit and level before protection. Retain favorites, random and poor-proxy controls instead of proxy vetoes.|Discovery lead, independent reviewer. T/R grid failure and selected CSV.|
|1 · D-C, G3, P5/V, A3, B8, R4/9/10/11/13/14, H4|Adopt common plan and verified artifacts. Keep BL coupled and fast rigid paths distinct. Use BL alone where fast path fails. Reject a new cache service, blanket trace capture and implicit grants.|Installed lead with S and A. C/T basis risk.|
|1 · D-D, G4, M/Q, A2/5, B7, R1/5/6/8, H3/5/7|Freeze v2 and separately test constrained spatial DSP against a matched oracle. No physical comparison until calibrated, converged and protected. Reject free port gain and per-angle filters.|Science reviewer, owner for objectives. T/R zero positive cases.|
|2 · D-E, G7, P6–7, R12, B9|Ship opt-in research preview after backend parity and isolated UI proof. Delay solve control. Preserve old CLI/manual path. No second viewer.|Parent and released UI owner. C/U integration incomplete.|
|3 · D-G, G5, V/Q, H6|Start with paired geometry controls and bounded polling. Defer multiobjective BO, learned rejection, large CMA and new solver contest pending measured need.|Parent with A. U marginal benefit.|
|4 · D-F, G6, S, A1/4/7/8, H9|Keep standalone and S3 work alive. Conditional horn search only after signed smoke and verified baseline. No simultaneous mixed search. Alternate topology only after a diagnosed limiting mechanism.|A/S/B and owner. R campaign gates.|

**Readiness dispositions by risk.** R1 mandatory calibration, R2 frame and moving shape separate, R3 protected LF evaluation, R4 matched motor control, R5 measured observation policy, R6 reopen convergence, R7 proxy diagnostic only, R8 analog control plus realized gate, R9 precision sentinel, R10 pin and artifact identity, R11 opt-in real smoke only, R12 regenerate quotes and metrics, R13 one compatibility test matrix with adapter checks retained, R14 manual preview until scoped authority, R15 exact variant provenance, R16 F1–F4 plus service and structural inspection, R17 acoustic neck vs physical lips. Historical experiment closures stand. No new permanent scheduler, authorization server or replacement risk database.

### Dispatch index for original work

Packet names in §6 are assignments. The IDs here refer to the earlier reports only. In particular the discovery lead's A1 packet does not own campaign risk A1.

|Packet|Inherited decisions, experiments and risks|Exit evidence|
|---|---|---|
|0 and R|P0, G0, H1, H8, A6|Frozen supported scope, capability and reservation record|
|A1|P1 identity, P2 LF, P3 angular support, P4 placement, G1, H2, B1 exact observation, B2 catalog, B3 fit, B4 coverage, B5 fingerprint, B6 frontier|Fixed parity, admissible rectangle and negative controls|
|A2|G2, P6 archive subset, H6|Batch-invariant global results and measured coverage|
|B1 and B2|P5, V dry run, G3, H4, A3, B8|Power basis audit, exact plan and fail-closed replay|
|D|M and Q offline, G4, H3, H5, A2, B7|Raw support and realizable vs relaxed bounds|
|UI and parent|P6 fixed and archive product, P7, G7, B9|Isolated end-to-end parity and no dispatch|
|S3 and H|S, G6, A1 smoke, A4 conditional optimization, A7 HF|B signature, matched control and verified gain per hour|
|V/X and M|V and Q validation, G5, H7, H9, A5 measurements, A8 alternate topology|Independent grid, reference and measurement decisions|

The first named controls for a later authorized comparison are FAV-009 and FAV-011 for compact spacing, FAV-006 for angular matching and 0523bad3409d for loading. Resolve exact compatible observations before use. Include a nonfavorite lineage and a known poor case. If the chosen controls differ in horn, center and motor, call the comparison descriptive and add a one-variable matched pair before attributing a mechanism. New additions to the active five-day queue under this plan are zero.

## 3. One computational path

```text
0 --> A1a enclosure --> A1b placement --> A1c fixed screen --> isolated UI --> CPU preview
                                            |    |
                                            |    +--> A2 global selection --> archive UI
                                            v
0 --> B1 source and evidence audit -------> B2 dry join ------+
       |                                                     |
       +--> D terminal DSP and stored-data controls ----------+--> V/X3 (separate grant)
                                                                   |
                          A2 + X4 fixed geometry <------------------+
                                      |
                                 X5 challenge
                                      |
independent S3 with B signature ----> H conditional comparison (separate grant)
                                      |
M measured anchors + protection --> independent confirmation --> owner release decision
```

UI fixed needs A1c and preview fixtures, archive UI additionally A2. V does not need UI or A2. D analytic work begins after 0, real-data comparisons after B1. Measurement inventory begins after 0, acquisition needs separate permission. H can run as a synthetic research comparison before M, never as physical endorsement. Existing campaigns retain their own gate order.

### Interfaces to freeze before coding

Use existing Python types and identifiers. Names below describe calls and responsibilities, not new public configuration. Keep V1 parsers strict. Do not add keys to [01_CONTRACTS](01_CONTRACTS.md).

1. **Scope → observations.** Resolve SystemSpecV1 (system/contracts.py:498–550) in fixed_horn or horn_portfolio mode, screen_only for preview. Snapshot exact selected run/design/tier/asset/mesh/response, resolved brief and source, field support, recipe digest, solver and catalog evidence. Build from Explorer artifact occurrences plus horn_assets.inventory_run, accounting for both CPU and GPU archives and exclusions. Never select by geometry hash, newest run or trace presence. Use a contained path resolver and verify hashes again at execution. No per-keystroke scans.
2. **Observation → retained rows.** The shared entry in system/fixed_preview.py reuses woofer_seed and consumes a resolved HornAsset, ordered DriverEntry sequence and resolved spec, with bounded work and deterministic checkpoint boundaries. Both fixed and portfolio callers use it. Yield full retained and refusal rows before display truncation using existing seed evidence conventions. Do not chain the old square prefilter. Keep run_seed_screen and optimize.run_pilot defaults for historical replay. Reuse existing status tokens and separately display eligibility reasons. One-horn archive and fixed mode must match sorted candidate evidence, excluding request metadata.
3. **Candidate → stage.** Use BoxPoint, AssemblyPoint, AssemblyPose.to_dict, placement policy and verified frontier candidate. At the stage boundary construct StagePlanV1 with stage_spec_id, check plan_id on round trip, source group, full mesh SHA, pose_geometry_id, units, driver evidence, area-equivalent flag and overrides. No silent substitution of a preset or real geometry. A plan incapable of representing a trial returns unsupported. Both adapters read this packet. A plan alone never spawns a worker.
4. **Fields → analysis.** Preserve raw Response, channel order and solver metadata. Convert through horn_import/calibration and SourceBasis only on established evidence. Pass a compatible SystemResponse to system/combine.py, the sole summation path. Use crossover_study.run_crossover_study for analysis and speaker_score.score_case for exact v2 reproduction. No third DSP implementation. Restrict hardware selection to one filter per terminal, shape (nf,) or (nf,1), even though combine.py:116–131 also accepts observation-dependent arrays.
5. **Review → promotion.** Reuse funnel.build_ledger and pairing_funnel to show progression after selection. Verify the manifest trace, source bytes, plan and physics digests together. Conflicting seed and manifest or two possible cases stay unjoined. Never inject provenance into adapter_spec.json. Load only validated results, never infer from GUI job success.

|Identity in system/contracts.py:731–783|Inclusion and reuse|
|---|---|
|system_study_id|Spec hash, exact inventory and catalog snapshot, policy, budgets, seeds, implementation and constraints. Keep run alias as provenance. Separate restart key from display label.|
|assembly_geometry_id|Exact horn and transformed cabinet, external and moving surfaces, layout, port, support, mesh inputs and persistent geometry provenance. Preserve old candidate_id only for legacy linkage.|
|system_physics_id|Assembly, actual meshed bytes, medium, solver build and numerical settings, boundary conditions, drive profiles, tags, symmetry, frame, observation coordinates/radii, frequency arrays and precision. Full content SHA for case, fields, mesh and raw grids in addition to short hashes. No reliance on rounded floats for exact identity.|
|system_analysis_id|Verified field identity, complex conversion, calibration, passive network if entirely postprocessed, DSP, active support, level, observation weighting and method.|
|system_score_id and system_objective_id|Analysis, sanctioned objective version, profile, weights, constraints and gates. No cross-version ordering. v2 and speaker_v1 remain immutable.|

**Proposed amendment for owner review.** Permit an additive versioned study manifest beside existing artifacts for resolved observation locators and hashes, eligibility and evidence reasons, hard vs advisory intent, target level/distance/crest and protection, immutable completion and scoped authority references. Use existing manifest slots wherever lossless. V1 has no explicit SPL/distance/hardware or arbitrary edge/pose policy. No invented V1 keys, new public CLI spellings or silently changed score weights. Separate amendment required if the backend needs new geometry fields, per-source generalized loads/traces or new objective semantics. Without approval use existing objects in memory and fixtures, preview only, no durable recommendation. Dispatch needs the existing authority plus verifiable actor, purpose, case/request digests, resource, backend, grid, budget, expiry, revocation and atomic consumption. Where no such authority is available, export a dry request only. reference.py:1071 and gui/data_hw_stage.py:819 accept nonempty text, insufficient for unattended use.

## 4. Engineering decisions and falsification tests

### Discovery, eligibility and workflow

Use [Home 80×50](../../examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml), brief d5f27c726b67 and W1 816cb3e56efdf5dd only where matched. One stable angle per plane, H 75–85° over 900–8000 Hz and V 45–55° over 1600–8000 Hz with equal priority. Report angle and RMS wobble separately, all crossings and disconnected lobes. Respect below-knee widening toward the actual woofer, the brief's lower limit, loading from 0.7 fc where supported, and high-band integrity. Preserve sanctioned search angle refusal, stricter promotion in both windows, worst wobble ≤3° Home or ≤4° Compact and full-model check. Home 0.11° minimum meaningful wobble change does not set Compact's delta. Measure that separately. Keep 80×60, Compact 345×350×260 horn and other intents separate. [Size policy](../knowledge/SIZE_POLICY.md) remains soft for new scored horn searches. Cabinet installation limits can be explicitly hard. No universal Keele rule across [families](../knowledge/FAMILY_LAWS.md).

- **Mechanics first.** For each exact impedance variant, enumerate Vb, Fb and area. Compute port effective length and physical neck via bass_reference and tools/bassbox.py. StagePlanV1 physical total includes both lips. Never count end corrections as occupied tube. Derive internal D = 10⁶ × gross litres / (internal W × H) in mm. Gross = net + actual internal displacement of basket, port, bracing and other parts counted once. Intersect W,H and area product with admissible depth before evaluating the legacy rear/neck tests. Check lip clearance, actual round-port exits, seals, support, motor and service access. Missing displacement means bounded scenarios or unknown. Refuse slot and unmodeled flare claims. Test CAD volume independently before manufacture.
- **LF and support.** Compute reusable LF response once per driver, losses, box and drive. Report natural F3, tuning, impedance extrema, peak cone travel and port velocity across the requested protected band including between legacy 40/63 Hz probes. Report common terminal voltage separately from equal SPL at declared distance and crest factor. Unspecified drive prevents output claims. Do not borrow the 55 Hz standalone condition for a sub-assisted design or relax it for standalone. T/S only → LF hypothesis. Sd only → piston diagnostic. Frame dimensions → partial fit. Valid measured samples → only supported directions. Missing phase → shape and bounds only. No invented phase or angular support.
- **Pose.** Restrict initially to one separate horn over one round-vented woofer. Compare assembly_pose plus placement/frontier.fixed_pose_control and run_frontier on actual surfaces. Evaluate F1 exact clearance, F2 aperture/port keep-outs, F3 support/COM and F4 motion safety. Retain overhang separately. Record xyz, frame and tolerances, true center spacing and setback. Center distance is not an acoustic phase center. Use 10PR320 and 12PR300 as matched controls, 12PR320 separately after exact evidence. No default size winner.
- **Archive.** Cache per-observation support and H/V fingerprints and per-driver LF separately. No archive-wide horn × box × DSP materialization. Stream compact candidate rows in existing study files grouped by intent, evidence tier and exact support. Flush sorted chunks and reduce over their union. Exact dominance within complete comparable vectors only. Retain separate unsupported and rejected ledgers. Local dominance may discard from the global Pareto calculation only under the same transitive rule, never from controls or diversity strata. Skip premature truncation. Verify against the in-memory union on shuffled partitions, ties, late better rows and resumed partials.
- **Selection rule for pilot.** First retain required controls. Within each comparable group compute Pareto layers on equal-plane mismatch (report both, use max for the ordering), actual spacing, LF extension for the stated duty and footprint. No new production score. Rotate sorted lineage × driver strata by seeded deterministic order. Within each layer take alternating extrema on those axes, then immutable key. Show up to six distinct hypotheses per group, separately flag truncated groups. Pilot six installed requests at most comprise two archive representatives, two historical/standalone controls, one random legal and one adverse-proxy legal draw. Record inclusion and overlap. Do not treat a winner among six as an archive estimate. Unknown support never silently wins or loses.
- **What the owner sees.** Explorer exact selection or automatic archive scope → intent and driver constraints → coverage and cancellation → alternatives with why retained/excluded, raw H/V, support, LF, dimensions, pose and cost → stage preview → separate approved installed comparison → optional conditional refinement → export/reimport. One manual route stays. Label raw vs smoothed vs EQ, finite seat vs cuts, modeled vs measured, real vs proxy and no-result causes. Reuse current geometry and pressure views. No field solve for browsing, no automatic dispatch on open, finish, refresh, failure or resume.

### Physical model and compute reuse

Installed BEAT pin 38e5b1f8ca840ebf6351c54611a08fedb1a0750f matched pyproject.toml:21 and installed direct_url.json. Below, package files are read-only under .venv/Lib/site-packages/hornlab_beat_bem/. Do not change an installed package. Use the [fork process](../guides/FORKS.md) only after a separately approved gap.

|Change|Recompute|Proof and guard|
|---|---|---|
|Horn, outer cabinet, spacing, edge, cone shape, altered mesh, frequency, medium, symmetry, ground, impedance boundary in operator|A and affected RHS, fields and scores|system/speaker_solve.py:593–665 still derives top, centers and frame from BOXES despite cabinet_path. Build actual installation. Moving a body changes scattering for both sources.|
|Independent motion distribution or drive at unchanged operator|New RHS unless in verified span. Linear combinations of saved columns need only postprocessing.|BeatEngineDriver.jl:772–799,1894–1925,1987–1996 assembles fused CUDA matrix and additional RHS together. BeatEngineCudaBurtonMiller.jl:644–653 releases LU. No cross-call or cross-frequency factor cache assumed.|
|New directions or radius at identical solution|Evaluate observation operator from sufficient traces or solve if unavailable|Stored balloon only supplies its samples. solve/traces.py:1–38 gives P1 pressure, DP0 normal derivative. Julia driver:2028–2119,2239–2240 exports mixed traces. Cannot recover arbitrary new source weights from this mixture.|
|Filter, delay, polarity, level, downstream calibration or validated lumped termination outside unchanged exterior|Recombine stored compatible source fields through the network and rescore|A changed physical boundary, source mode outside span, altered port geometry or unvalidated partition invalidates reuse. No port gain knob.|

**Field retention.** Retain raw per-source cuts, sphere, tag order, loads, drives, areas, axes, exact frequencies and checksums for promoted cases. Keep trace capture off by default. Only request independent traces if observation demand and retained storage justify it. [Acoustic Fields audit](../handoffs/ACOUSTIC_FIELDS_PERFORMANCE_AND_UX_REAUDIT_2026-12-13.md) is relevant for geometry, browsing and replay only. Public capabilities.py:337 still matters more than an internal coupled_solver.jl:3265/3334 worker. Require supported versioned adapter, mesh order/winding, P1/DP0, source, precision, sign, symmetry, ground and near-wall exclusion checks. Compare actual saved observation points and withheld direct evaluations before enabling arbitrary observations. Prefer existing CPU path or saved arrays. No new CUDA context or field UI project.

**Source conversion is the first discriminating test.** solve/beat.py:703–775 sets 1 m/s source inputs, mesh_scale=1 and axial motion in the installed call. Julia applies normal projection n·z. sweep.py:441–474,506–545,561–585 converts to unit acceleration via 1/(−jω), unpacks receiver i and drive j, and divides receiver force by actual tag area with symmetry handling. The result called impedance is an area-mean pressure per acceleration. For exp(+jωt) convert Pᵥ = conj((−jω)Pₐ) after sign and orientation checks. Voltage needs the complex measured or validated velocity per terminal RMS volt. No extra translation for already global installed fields. For an isolated far-field shift r the positive-time correction is exp(+jk n·r). At finite distance use true paths. Do not normalize away sensitivity in the voltage path.

For a uniform breathing patch, U = v S and meh/network.py:96–135 divides by full drive area. For axial profile φ = n·z use U = v ∫φ dS and conjugate generalized force ∫conj(φ)p dS. For complex profiles use the corresponding conjugate pairing consistently. The simple area mean in BeatEngineDriver.jl:1348–1368 cannot in general recover this integral. Correct symmetry-reduced integrals once. **Do not repair the matrix just by replacing drive area, transposing, clipping eigenvalues or averaging it with its transpose.** First use an analytic flat radiator, a curved control and a known signed translation. Compare direct complex work, inward/outward flux, integrated radiated power and declared losses. For RMS average power use Re(Uᴴp), with peak basis use half. Test transpose reciprocity only where justified by coordinates and medium. Test Hermitian resistance against precision and discretization uncertainty, not a convenient fixed floor.

**New adverse control.** On FAV-009__10in the saved cone triangles give 0.0391137651 m² surface and 0.0345967348 m² projected, n·z from 0.62424 to 1. The port is planar. Naively applying the breathing-patch conversion to the 49 cases yields median relative transpose discrepancy 0.001012 but 305 negative minimum Hermitian eigenvalues. All 49 show the issue at 39.685–100 Hz, 47 at 125.992, 13 at 158.74, zero at 600–1600. Worst min/max ratio −0.348 at 39.685 Hz on that control. Small skew does not establish passivity. Separate projection mismatch, finite precision, low-frequency conditioning and mesh error using matched flat/curved tests, frequency and precision sentinels and actual receiver work. Without the required receiver evidence, block impedance network reuse and fall back to validated BL or measured terminal transfers. Do not discard the independent spatial field diagnostic.

### DSP and physical acceptance

1. Use CalibrationRecord, validate_calibration and apply_calibration with actual installed asset, motor, source, mesh, phase, temperature, frame, reference level and valid band. No extrapolation. Model both cone and port from one woofer drive with chamber continuity, port losses and mutual loading. Do not add radiation twice. Verify open/blocked port and sealed limit analytically where applicable. BL needs its own parity and measurement controls.
2. Compare reproducible analog v2, bounded conventional filters, then a spatially tuned realizable alternative only on eligible fields. Preserve LR2 reversed, LR4/8 positive, nearest in-phase cycle from group-delay fit, no free delay in campaign fitness. Report selected sample and nominal fc. Keep v2's omission of port and standalone splice explicitly limited. No Olive rating. Hardware trial requires actual sample rate, stable prewarped SOS, delay quantization and causal common offset, polarity, limiter, gain/boost, phase, acoustic slopes and latency. No FIR work unless a gap survives conventional tuning.
3. Diagnostic oracle uses terminal transfer P after passive coupling, nonnegative weights W, one q per terminal at each frequency and a declared delayed complex target t. Solve weighted least squares by QR/SVD with rank reporting. Unregularized residual is a lower bound only for the identical linear objective and support. A regularized solution bounds only that same penalized problem. Verify G=PᴴWP and qᴴGq against explicit energy. Do not infer impossibility for magnitude, DI, spatial minima or another target. Freeze fitting angles/frequencies separately from held-out observations. If oracle and conventional are indistinguishable within uncertainty, stop DSP expansion. If both miss the same compatible target, test geometry. If oracle wins and realization fails, report the implementation gap.
4. Report raw before common EQ and after realizable DSP, axis and seat response, worst and percentile dips, lobe location/asymmetry, branch phase and slopes, H/V steadiness, power and DI, LF, loading, excursion and drive. Passive port and branch pressures combine complexly once. Without phase only the interval [||H|−|W||, |H|+|W|] is known. With complex error radii eᵢ, bound magnitude by max(0, |Σp|−Σeᵢ) through |Σp|+Σeᵢ. A 5° phase mismatch at equal cancellation gives −27.2 dB relative to coherent sum. Censor below-floor depth and retain failures. Masked curves never pass a raw gate.
5. Distinguish seed ±30° H/±15° V, Home ±30°/±10°, stress ±60°/±40°, axis cuts, actual 2D seats and full sphere. Normalize solid angle weights and average linear power. Double quadrature and refine around nulls independently of frequency and mesh. No DI from cuts for promotion. No CTA/AES compliance claim. Keep the installed and standalone HF responses separate outside frozen v2. Installed broadband needs verified overlap and matched motion, mounting and frame.

## 5. Decisions per GPU-hour

**Primary decision rule.** Freeze one use case, incumbent, feasible gates, common grid and uncertainty before seeing trial results. Measure the number of distinct independently confirmed feasible improvements per charged GPU-hour, and time to first one. A system improvement must clear every gate, improve a declared primary raw worst-seat margin beyond the paired uncertainty interval, and show no material regression in H/V, loading, protected output or installation constraints. For standalone use worst-plane W1 improvement beyond both uncertainty and the Home 0.11° floor with high-band and angle guards. Report breadth and unresolved trade-offs separately. When there is no feasible incumbent, report time to first feasible case and blocker reductions. No success is a valid result. Never divide cached replay gains by zero or count repeated poses as independent wins.

Charge actual occupied GPU seconds including setup, failed solves, repeats, retries, worker/transfer time and verification. Log CPU time, queue wait, engineering hours, memory, DOFs, RHS count, observations, frequencies and cache hits separately. Equalize time caps, common seed budget, distinct assembly count and DSP effort. If costs differ report matched prefixes and equal-time trajectories. Every screen has a representative and a disfavored control. Estimate held-out top-quartile recall, false negatives, rank and margin errors by lineage and held-out driver/cabinet groups. No SYS-18 positive recall is identifiable now. Even a one-sided 95% lower bound of 90% needs 29 independent successes with zero misses under a simple Bernoulli model. Six deliberately chosen cases cannot validate pruning.

|Experiment and proposed cap|Decisive comparison and stopping rule|
|---|---|
|X0/X1 CPU|Single capped worker. Quick 19 × 64 × 4 ≤4,864 aspect trials, 60 s/2 GiB. Deep 19 × 7 × 7 × 5 = 4,655 LF tuples total ×9 shapes ≤41,895. Max 40 frontier calls with 3×3 y/z starts plus fixed control. 15 min/4 GiB. Test one then four first. On cap report partial.|
|X0 archive|12 stratified observations then 24 including old, missing support, distinct mounts and held-out families. 15 min/4 GiB per pilot. Forecast full census from measured per-stage hit rates, p95 work, disk and refusal counts. Require projection and approved batch budget before full processing. No bulk rescore.|
|X2 stored DSP|10 CPU min per cohort. Historical v2 first. Fit profiles with fixed common effort. Do not compare a 28-bin result with a 51-bin result.|
|S3 separate existing lane|Zero new hours. If separately reserved, suggest 45 min ceiling against ~106–129 s per solved row in the old chain. Count population overrun. Replay must execute zero new solves.|
|X3a reference|After authorization, 3-frequency BL smoke on one free lane ≤15 min. One fast installed case ≤5 exact frequencies, ≤15 GPU min within X3b. Include a failing LF probe, a nearby nonfailing probe, selected XO and observed notch shoulders. Use real supported samples. Price first before continuing.|
|X3b numerical|Two matched geometries, benign and deep-null, 3 mesh levels × 5 probes × 2 = 30 geometry-frequency points, normally 90 source RHS. ≤2 GPU-h including pilot, any extra precision/symmetry checks and retries. If a precision path is unsupported on CUDA, use an authorized matched CPU reference or hold. These probes diagnose, never rank.|
|X4 geometry|Only after X3. Within a separately priced six-assembly ×51-frequency ceiling (306 points, typically 918 RHS), compare fixed control, spacing, width at fixed net volume/tuning, setback and one edge treatment if representable. Reserve one confirmation. Depth changes with width must be logged as a confound. Hold unsupported variants.|
|X5 selection|Separate grant, do not silently spend another six. Use the six-case sampling rule above with same DSP and mesh. Favor the cheaper control unless a prospective advantage survives verification. If no wins, revisit geometry or eligibility.|
|X6 conditional search|After signed S3, X3 and supported baseline. Start with at most two cost-matched blocks, each arm at most one complete configured population per block and same time cap. Quote before launch. Stop after two blocks without credible improvement or immediately on gate failure. No automatic 100/300/1000-call study.|
|X7 measurement|One exact assembly, low-level repeat and withheld level, then a second assembly. Separate owner limits. Stop on unsafe or unresolved mismatch before raising drive.|

Set quotes per case from pilot setup + measured frequency-specific assembly/factorization + RHS + observation and transfer + validation, include 25% reserve and measured memory. Enforce the first of count, time or resource cap. One machine-wide lease, existing worker lifecycle, HORNLAB_GPU_LOCK=refuse, approved idle preflight only. Log idle and peak dedicated/shared memory, thermal flags, clock, power and RSS. Decline before launch if peak plus margin cannot fit available dedicated memory. Stop issuing work on spill, throttling, unexpected contention, lost provenance, incomplete solve or exhausted authority. Never change a hardware limit. A retry requires remaining budget and a diagnosed cause. Two identical failures stop that line. Preserve the campaign's separate three-consecutive-error breaker. No automatic fallback to lower quality.

### Standalone and conditional geometry

Keep current standalone campaigns and validated family generators. Use the [rolled construction dossier](../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md) only for its own construction. Preserve driver exit, mounting, print envelope reporting, shell and throat continuity. Screen measured headroom, parent digest, active dimensions, boundary pinning and seed round trip. Before proposing a new arm, validate resolved size policy and active bounds, use tools/search_preflight.py to demonstrate reachable improvement and a viable basin hit rate. Retain existing limits on sigma. Use frozen seed, paired control, same family, grids and actual spend. No covariance transfer across changing variables.

Test nominal spacing analytically with c=343 m/s. A 350 mm equal in-phase pair predicts first far-field null near 33° at 900 Hz or 37.8° at 800 Hz. This is a test fixture. Loading, acoustic slopes, motion and output can reverse the choice. First vary legal vertical spacing, setback and width. Test edge radius only if geometry can represent it, then depth/interior modes, then horn mouth and flare under standalone guards. Distinguish actual emitted beamwidth and multi-crossing lobes from smooth proxies. Do not equate geometric closeness with acoustic alignment.

Compare corrected grid against 64 scrambled Sobol proposals per driver per seed, three fixed seeds, equal accepted-call and time limits, then one-coordinate polls. Retain the simpler method on ties. Activate CMA only for supported continuous dimensions and enough valid population. For a local proxy compare actual/predicted reduction only when the denominator exceeds uncertainty. Wrong sign invalidates that direction. Refit or return to direct evaluations. Keep categorical driver enumeration. No new BO, surrogate veto, QD archive or mixed optimizer in the critical path.

[WCGO proposal](../handoffs/HORNFAB_WCGO_REV55_SENIOR_ARCHITECTURE_ADDENDUM_2026-12-11.md) becomes a matched experiment. Compare a frozen horn and common DSP, a standalone-optimized challenger rescored on the same installation and existing speaker_v1 with the same fixed cabinet/driver. Add proxy-conditioned selection only after X5. Alternate the best local box/pose block with the horn block. Authorize small joint refinement only when the four crossed combinations of old/new horn and old/new box show an interaction larger than combined uncertainty. Stop if a simpler arm wins. If a verified separated system repeatedly misses a specific spacing/protection constraint, test a closer package first. Sub-assisted intent, shallow waveguide, coax, MEH and dual woofers require separate topology and coupling evidence.

[Broadband dossier](HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md) is a fallback. Reuse current HF checks before increasing band, tolerances or training cohort. If the reference cannot meet the authorized band/memory envelope, price a single existing supported full-wave challenger on two matched shapes including a known HF failure, overlap at 4/8 kHz and only approved higher anchors. Require independent discretization and source parity, high-tail failures and median of three warm runs. Consider adoption only with credible ≥2× end-to-end gain at matched accuracy or reference-only access to an otherwise inaccessible band. No blind 18/20 kHz tier, new solver, external dependency, FDTD/FMM program or learned HF substitution. Escalate band and license choices before spending.

## 6. Copy-ready work packets

Use the canonical checkout. Each packet assumes explicit authorization for its scope. Models are recommendations for this environment. S/A/B denote existing campaign roles, not the two new leads. Each handoff includes exact commands, exit codes, stdout, version and input hashes, timings, failures, and PASS/FAIL/NOT TESTED for code, numerical, physical and UI separately. Store in an approved task evidence directory, never under a live run. Parent verifies the diff and receipts. Paths beginning system/, search/, gui/ are under hornlab_search/. Other paths are repo-relative. Estimated caps below are proposed. All unlisted files read-only.

```text
0 · Parent integrator · GPT-6 high · first
Read AGENTS.md, this plan §§1–5, current check-in and lane signals. Own the reservation and
fixture receipt only. Freeze the sample digests, use case, supported axes and hard/soft policy.
Use examples/systems/two_way_80x50_700_research.yaml as legacy control. The Roll V2 run
20261212T181331Z-screen-fe7b79 / cc2df68522be / 70596d3c97ddad4d is an 80×60 mismatch test.
Provide a matched Home control, old alias, distinct same-hash response, feasible rectangle,
impossible volume and FAV-009__10in. Verify counts and stop on intent, ownership or schema conflict.
No source edits. Output fixture and permission matrix. ≤10 CPU min, zero solves.
```

```text
A1a · Discovery lead · Terra high · after 0 · X1 CPU only
Own system/bass_reference.py and tests/system/test_rectangular_enclosure.py. Use the existing
bassbox model and actual outer frame. Derive H from the intersection of volume and depth bounds
before square pruning. Check gross/net accounting, known rescue, impossible volume, neck and
rear clearance, exact limits and stable 8/14/64/full prefixes. Return trial and truncation
counts. Stop on dimensional inconsistencies. Preserve the original square evaluator.
```

```text
A1b · Discovery lead · GPT-6 high · after A1a · X1 CPU only
Own system/placement/{preview,feasibility}.py and tests/system/placement/test_preview.py. Check
signed offsets, frame, wall, lip and rear dimensions. Separate envelope controls from surface
frontier. Exercise translated prisms, entry and exit in both directions, distance witnesses,
fixed controls, overhang and F1–F4. Record any unproven solid. Stop on a contradictory witness.
```

```text
A1c · Discovery lead · GPT-6 high · after A1a and A1b · X1 CPU only
Own system/{fixed_preview,preview_identity}.py and tests/system/test_{fixed_preview,preview_identity}.py.
Resolve one exact observation, catalog bytes and recipe. Factor LF and angular samples. Require
both windows, supported bands and no synthetic phase. Verify stale aliases, bad YAML identity,
empty results, partial support, repeatability and one/four/all-driver budgets. Preserve all
accepted combinations and refusal counts. Release read-only UI independently on isolated tests.
Refuse a changed input, unsupported schema or request to stage.
```

```text
B1 · Installed lead · GPT-6 high · after 0, parallel with A1
Read §§3–4, system/contracts.py, meh/network.py, solve/beat.py and pinned sweep and Julia source.
Own tests/system/test_installed_basis_audit.py (new offline fixtures) and tests/test_meh_network_drivers.py.
Reproduce the area and eigenvalue probes below. Distinguish breathing, axial, half-domain area,
receiver work, phasor sign and RMS. Test flat and curved analytic cases, angle-independent drive,
no passive port control, G quadratic energy and a deliberate incorrect sign. Test incompatible
raw fields stay refused. No solver imports that start workers, package or production edits.
Own system/installed_work_audit.py. Compare provisional receiver work against the coherent
sphere pressure Gram matrix. Test quadrature, radius, RMS, source projection, channel order,
raw and Gram condition numbers and additional rounding. Distinguish stored-field sensitivity
from solve precision. Require true receiver work before a solver diagnosis. ≤10 CPU min.
Stop coupled reuse on unavailable projection or unexplained energy. Keep A1 independent.
```

```text
R · Independent science reviewer · GPT-6.1 Terra high · after 0 and each gate
Read §§1,4,5 and reviewed packet receipts. No writes. Independently attempt a counterexample to
alias collapse, admissibility, partition invariance, angular support, source power and promotion.
Use the replay block and rerun only the relevant offline tests after writers finish. Check the
worst row and controls, not just summary medians. Return a line-anchored decision and numerical
counterexample or evidence of agreement to the parent. ≤10 CPU min per review. No dispatch.
Veto dependent promotion on mismatch. Do not block unrelated work.
```

```text
A2 · Discovery lead · GPT-6.1 Terra high · after A1c
Read A1 receipt and explorer/build.py:74–143. Own system/portfolio.py, system/cli.py screen
integration after parent reservation, tests/system/test_portfolio.py and new tests/system/test_archive_screen.py.
Extend portfolio.preview_archive on a frozen occurrence stream. Keep chunks in memory until a
durable format is approved. Exercise global controls, parity, stale source, alias, disfavored winner,
partition sizes 1/3/all, 12→24 observations, interruption, malformed chunk and exact resume.
No GUI, ledger rewrites or local top-k. Report count reconciliation and projected full cost.
15 CPU min per pilot. Stop before unbounded discovery or any acoustic launch.
```

```text
B2 · Installed lead · GPT-6 high · after B1 and A1 resolved fixtures
Read §§3–4. Own system/{preview_identity,stage_plan,funnel,reference}.py after A1c handoff and
system/boundarylab/{stage,motor_map}.py after reservation, tests/system/test_{stage_plan,funnel,bl_stage}.py.
Map one verified plan to capability-checked dry runs. Preserve strict V1, legacy adapter bytes and
separate full field hashes. Never use the first diameter/port match. Mock all execution boundaries.
Test stale mesh, pose, grid, source, precision, calibration-only and DSP-only reuse, same geometry
but different motor termination, wrong grant, changed request, denied replay miss and partial cache.
No search, GUI, package or speaker edits. Hand S preset/variable geometry parity fixture and field
requirements. Output exact join ledger and blockers. ≤15 CPU min, zero stage/solve calls.
```

```text
D · Installed lead or released third test slot · GPT-6 high · after B1
Read §4 and frozen v2. Own system/{calibration,crossover_study,screen_calibration}.py and
tests/system/test_{calibration,crossover_study,screen_calibration,dsp_complex}.py. Do not edit
combine.py, dsp.py, speaker_score.py or campaign objectives. Enforce terminal-only filters in the
new caller. Use existing summation, calibration and analog controls. Test sign, cancellation,
common delay, unknown phase interval, power, link to port, realization and holdout direction.
Replay v2 offline. Keep unapproved comparisons as isolated fixtures. Output raw, EQ and oracle
residuals with identical support and uncertainty, or explicit refusal. X2 cap. No physical claims.
```

```text
UI · Product lead · GPT-6.1 Terra high · fixed preview after A1c, installed after B2, archive after A2
Read §4 workflow and accepted CLI fixtures. For fixed preview own only gui/static/hw_new.js and
tests/gui_hw_lifecycle.mjs. Parent owns gui/server.py. Preserve manual 16/64 request guards.
Use a bounded server snapshot for all eligible drivers. Handle cancellation, old deep link,
zero results and busy lane. Defer export/reload, plan conflicts and job or stage edits to the
separate installed integration gate. Test isolated port at 390/768/1440 and assert zero launches. No live
restart. Return screenshots, commands and exact selection parity. ≤30 CPU min, stop on stale joins.
```

```text
S3 · Campaign owners only · GPT-6 high · independent
Read the current checker, chain and §1. S owns search/speaker_fitness.py, its dispatch line in
search/evaluate.py and tests/test_rev6_speaker_fitness.py. A reserves search/{outcomes,cma,cma_me}.py,
tests/test_search_outcomes.py and smoke driver. B independently signs. Sequence edits within slots.
Require solved status, finite score and matching artifacts. Preserve finite penalties without
counting them as valid solves. Simulate fresh-directory prior-case lookup, changed bytes, replay
miss with solve forbidden, snapshot untouched and resumable breaker. Angle rejection stays a
refusal. Keep checker strict. Predeclare full-population accounting before running. Return mock
proof ≤15 CPU min. Real ten-good-row smoke, kill/resume and exact cache-hit replay need campaign
allocation and B approval. No Queue 2 on a checker-tool pass.
```

```text
V/X · Installed lead with S and A · GPT-6 high · B2 + D + separate signed allocation
Read §§4–5 and campaign ownership. S alone maps accepted plan in system/speaker_solve.py and
tools/system/two_way_library.py, tests/test_rev6_speaker_{solve,parity_compare}.py. Installed lead
uses existing tools/system/real_bl_lane.py and tests/system/test_real_bl_lane.py after release.
A owns execution. Validate BOXES parity, actual translated centers, tags, mesh scale, simultaneous
vs independent excitation, receiver work and coupling, full/half, grid and precision. Deliver X3
cost and parity packet. Stop at each ceiling. X4 then X5 require independent review and repricing.
No production admission from coarse data. No competitor worker, new mesher or automatic retry.
```

```text
H/M · Parent with campaign and measurement owners · GPT-6 high · separate decisions
Read §§4–5 and acceptance table. For H require B-signed S3 and X3/X4 evidence, keep existing S/A
ownership and test files. Use search/speaker_fitness.py through existing dispatch and freeze κ.
For M reserve system/calibration.py and tests/system/test_calibration_driver_bridge.py only after D.
No joint edits. Run X6 only within grant. M independently verifies X7 common timing and protected
level, withheld assembly and residuals after hardware permission. Return paired effects, failures,
actual spend, uncertainty and signed disposition. Stop on unsafe drive, gate drift or unresolved
ranking. No purchases, default promotion, deployment or build under this packet.
```

## 7. Verification, migration and owner decisions

|Gate|Evidence required|Fail action|
|---|---|---|
|Code and data|Targeted offline tests, then repository standard non-native matrix at idle. Legacy IDs, result bytes where deterministic, all hard limits satisfied, no lost records or phase invention. One-shot, resumed and partitioned results agree. Unknown remains unknown.|Hold route, preserve failing fixture. Optional missing capabilities are not an integrated pass.|
|UI preview|Exact selection through worker, reasoned shortlist or empty, same CLI output, verified plan, export and re-import. Isolated browser plus lifecycle test. Zero non-CPU launches.|Keep manual path and CLI. No live restart.|
|Research execution|Verified input bytes, resolved supported geometry, verified authority, resource stop and traceability. Analytical translation, known null, linear superposition, passive network, impedance and source checks. BL and fast models matched only on equivalent conditions.|Dry run only or label restricted rigid-field experiment.|
|Numerical comparison|Two controls. Three meshes e.g. EPW6/8/12 with local throat/lip/port refinement. Check actual element quality, residuals and higher precision independently. Compare matched exact frequencies then denser withheld samples, 5° → 1° or finer around lobes, radius 2/5/10/20 m after propagation removal, sphere weights and density separately. Reflect geometry, sources and observations for half symmetry, full model for asymmetry.|No extrapolation through oscillatory refinement, no cutoff inferred from 6 EPW. Retain unmatched and censored points.|
|Proposed engineering limits|Two finest meshes axis RMS ≤0.5 dB, worst ≤1 dB above noise floor, reliable phase ≤5°, DI ≤0.5 dB, resolvable null location ≤2° and depth ≤3 dB. S1 full/half axis ≤0.3 dB, RMS60 ≤0.5 dB, width ≤1.5° and complex/load parity. Stricter existing gates prevail. Require shrinking discrepancies, stable outcomes and improvement larger than combined uncertainty.|Limits prompt investigation, never override SYS-18. Unresolved ties remain ties. Do not choose the most flattering mesh.|
|Measured claim|Actual CD and impedance variant, cone/surround/cap and installed geometry, calibrated terminal voltage and microphone, common timing loopback, other driver mounted with same termination. Impedance/Fb, near-field cone and port phase and area, independent gated far-field overlap, repeated off-axis and diagonal positions, temperature, low-level fit and withheld angles, level and assembly. Preregister combined repeatability, calibration, manufacture and numerical intervals before fitting.|No arbitrary LF seam, extrapolation or absolute output. Repair systematic residuals before increasing level.|
|Physical ranking and release|Raw supported SYS-18 pass, reviewed seat and stress targets, protected output, distortion, thermal compression, port noise, loading, impedance, stable realized filters, headroom, measured transfer and independent validation. Build separately requires HF gate DONE, structural modes, CAD tolerances, support, service and explicit owner release.|No build, DSP export or recommendation. A measurement prototype has its own approval.|

**Migration.** Read legacy v1 and v2 unchanged. Add opt-in adapters and shadow reports, never relabel raw historical artifacts. Publish attempt-scoped temporary outputs after digest validation and completion manifest last. Resume matching units only. Preserve incomplete attempts for inspection. Recompute derived analyses after calibration or policy changes and invalidate physical fields only for physical incompatibility. Disable the opt-in route on drift, return to prior readers and manual flow, quarantine new outputs and retain evidence. No shared rollback, old ID overwrite, new git worktree or revocation reversal.

**Owner queue, in order**

1. Initial CPU work approved. The read-only fixed preview has its own release gate. No hard installation envelope or level assumed.
2. Before durable release approve a narrowly additive manifest if needed and select first product intent. Recommend Home 80×50, single separate round-vented two-way for the initial screen. Keep Compact and sub-supported variants separate. Supply installation limits, output/distance, crest, protection and DSP hardware only before claiming those capabilities.
3. Review X3 measured quote and authorize case-specific resource scope only after offline evidence. Decide later expansions separately. Existing A/S/B and HF rights persist. Resolve the 15 stopped items with A independently.
4. Approve prototype and measurement budget separately from physical ranking, production scoring or final build. No algorithm selection or external solver purchase is needed now.

## 8. Research adjudication

Full-text access here means relevant methods or results checked, not every page. The local literature index was stale (29 changed paths) and the doctor warning did not certify claims. No matching primary PDF found in tracked docs. Public copies were inspected through the web, with accessible PDF byte hashes below from transient reads. No articles added to the checkout. A web-rendered text is not a canonical PDF byte stream.

|Text and edition|Decision-changing evidence and limit|
|---|---|
|[F1 Dong, Doc & Félix, JASA 155 (2024)](https://www.researchgate.net/publication/379342409_Directivity_of_horns_mounted_in_finite_enclosures_A_multimodal_formulation) §III.D, IV, author-uploaded article|Finite-cylinder diffraction can produce nonmonotonic crossings. Test baffle width and lobe continuity. No universal octave gain. Web text readable, direct HTTP 403.|
|[F2 Shaiek & Boucher (2010)](https://link.springer.com/article/10.1155/2010/928439) §§2–3 and conclusion|Complex weighting trades off patterns and response on a coaxial example. Use shared terminal weights and held-out directions. No guarantee of implementable separated-driver correction.|
|[F3 Bokhari et al., Scientific Reports 13 (2023)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10692115/) Acoustic modeling|Hybrid modules compared to full 3D under stiff-diaphragm small-signal assumptions. A partition needs an interface proof. No general validation of disconnected fields.|
|[F4 Schmidt et al., SIAM JSC 38 (2016)](https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf) B932, Fig. 5|The reported 57,248 CPU-hours includes parallel overhead. Reflection optimization is a different target. No near-term adjoint program.|
|[F5 Salvatti et al., JAES 50 (2002)](https://pearl-hifi.com/06_Lit_Archive/15_Mfrs_Publications/Harman_Int%27l/AES-Other_Publications/Maximizing_Performance_from_LS_Ports.pdf) pp. 43–44|Port ends, symmetry and level affect losses and distortion. Compare matched tuning and drive, never maximize flare by default.|
|[F6 Klippel, conference text](https://www.klippel.de/fileadmin/_migrated/content_uploads/Loudspeaker_Nonlinearities%E2%80%93Causes_Parameters_Symptoms_01.pdf) §3.1.2, PDF indices 48–51|Drive-dependent behavior can change output and compression. Measure protected level. Journal pagination differs.|
|[F7 Toole, JAES (1986), Parts 1–2](https://pearl-hifi.com/06_Lit_Archive/15_Mfrs_Publications/Harman_Int%27l/AES-Other_Publications/LS_Measurements_Listener_Prefs.pdf) Part 2 closing discussion|Multiple directions matter under the studied conditions. Validate with level-matched blinded repeated listening after engineering release. No universal taste predictor.|
|[F8 Kirkup (2019)](https://www.mdpi.com/2076-3417/9/8/1642) §§6.1–6.2|Direct and iterative economics depend on formulation. Only local code establishes actual multi-RHS reuse. Direct HTTP 403, web text available.|
|[F9 Keele, JAES 22 (1974)](https://pearl-hifi.com/06_Lit_Archive/14_Books_Tech_Papers/Keele_D_B/LF_Near-field_Measurement.pdf) pp.154–155,160|Low-frequency piston assumptions and low vent turbulence limit near-field conversion. Require phase, geometry and verified overlap.|
|[F10 Parsonage & Maddock (2023)](https://www.frontiersin.org/journals/aerospace-engineering/articles/10.3389/fpace.2023.1046177/full) §7.3 and Fig.14|Sensitivity-focused sampling can lose important variables elsewhere. Recheck installed directions. Aerospace results are methodological only.|
|[L1 Andersen et al., DTU accepted manuscript (2022)](https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf) §8.3, Figs.13–15|Reviewer obtained text. Minimax improved parts of the band while losing at 3–5 kHz relative to summed loss. Retain both worst and average controls.|
|[L2 Bokhari et al., author manuscript (2021)](https://people.cs.umu.se/martinb/downloads/Papers/BoBeNoWa20acc.pdf) Fig.2 and hybrid model|Reviewer obtained text. Low-frequency 2D–3D coupling relies on specific interfaces. Not transferable as arbitrary horn superposition.|
|[L3 Gu, You & Shen, JAES 74 (2026)](https://aes.org/publications/elibrary/elibrary-page/?id=23139) pp.326–335|Publisher abstract only after access attempts. No accessible author copy verified. No transferred rectangular-horn coefficients.|
|[L5 March & Willcox (2012)](https://kiwi.oden.utexas.edu/papers/Multifidelity-optimization-March-Willcox.pdf) §§II–IV|Reviewer obtained indexed full text. Poised continuous models underpin the convergence argument. Mixed discrete rejection breaks that inference. Direct byte request timed out.|
|[Independent counterexample, robust equalization](https://ieeexplore.ieee.org/document/4517627/) abstract|Some excess-phase zeros may be spatially stable while inverse filters can ring elsewhere. Test robust correction on held-out seats before either rejecting or deploying it.|

L4 and L6–8 remain leads only. Do not use their numbers as acceptance thresholds. Use [three-grid reasoning](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) cautiously, [Sobol base-2 sampling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html) before rejection and [bilinear warping guidance](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.bilinear.html) for implementation. No outside paper authorizes a solver or objective change.

Public PDF SHA-256, with the source paths in the matching links above.

```text
F4 0609ee5d8b4a5264ec7c1997ee52e00d80551f23770fb227411c31994e5a4842
F5 9ae14d4cd06159241cd65c4b1bea42e5d37709ddf8301fb4217fa29036fda3f6
F6 121287d7dd8f7762afc0741534b4790cebc4694e6c249f30946b9c0a125c1bc0
F7 feea0033463227468ed55198e515494c40a37b278dd8b8602f9e9283dd7adbdc
F9 0f1c8ecc3c5aeb08343dd9111ad679fcba1b46671e2ff00157e13b2324e31f36
L1 c1e0b3423feec8870b5d17b8d3c62952896bcc0c50c34c505a377f4f9b46293b
L2 9ecad2317c6d5f078084cb68510088ab1b6e8a435398df8d32ebbad9da4a02de
```

## 9. Reproducibility and evidence receipts

Canonical .venv/Scripts/python.exe, imported hornlab_search from this checkout. Run from repository root. No live BL, solver, worker or mesher required. The geometry probe reads an existing mesh. The eigenvalue calculation deliberately tests an unproven conversion. Do not use as calibration.

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'; $py='.\.venv\Scripts\python.exe';
git status -sb
git rev-parse HEAD
& $py tools/night_status.py
& $py -c "import sys,hornlab_search;print(sys.executable,hornlab_search.__file__)"
& $py -m pytest -o addopts="" -q -p no:cacheprovider -m "not native and not gpu and not slow and not crosscheck" tests/system/test_portfolio.py tests/system/test_angular_match.py tests/system/test_crossover_study.py tests/system/test_gui_hw_assembly.py tests/system/test_gui_hw_stage.py tests/test_meh_network_drivers.py tests/test_solve_traces.py tests/test_driver_catalog.py
if ($LASTEXITCODE) {throw "offline gate"}
@'
from pathlib import Path
import json,numpy as np,collections
stats=[]; grids=collections.Counter(); chosen=collections.Counter()
for f in sorted(Path('docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2').glob('*.json')):
 d=json.loads(f.read_text())
 if d['cohort']=='REPEAT':continue
 p=Path(d['case']); c=json.loads((p/'case.json').read_text())
 with np.load(p/'fields.npz') as a:
  freq=a['freqs_hz']; im=a['impedance']; tags=a['channel_tags']
  area=np.array([c['tag_areas_m2'][str(t)] for t in tags])
  z=np.conj(im*(-2j*np.pi*freq[:,None,None])/area)
  skew=np.linalg.norm(z-z.transpose(0,2,1),axis=(1,2))/np.linalg.norm(z,axis=(1,2))
  ev=np.linalg.eigvalsh((z+z.conj().transpose(0,2,1))/2)
  stats.extend((p.name,fr,lo,hi,k) for fr,(lo,_,hi),k in zip(freq,ev,skew))
  grids[(len(freq),min(freq),max(freq),len(d['freqs_hz']))]+=1
  chosen[(d['choice']['xo_hz'],d['choice']['phase_sample_hz'])]+=1
print(grids,chosen)
neg=[r for r in stats if r[2]<0];print(len(neg),len(set(r[0] for r in neg)),collections.Counter(float(r[1]) for r in neg))
print('worst relative',min(neg,key=lambda r:r[2]/r[3]))
print('worst absolute',min(neg,key=lambda r:r[2]))
print('600-1600',sum(600<=r[1]<=1600 for r in neg), 'hi<=0',sum(r[3]<=0 for r in stats))
from hornlab_search.system.speaker_solve import read_mesh
from pathlib import Path
import numpy as np
p,t,g=read_mesh(Path("system_runs/two_way_library/cases/FAV-009__10in/mesh.msh"))
a,b,c=p[t].transpose(1,0,2); vec=np.cross(b-a,c-a)/2
for tag in (2,3,4):
 v=vec[g==tag]; s=np.linalg.norm(v,axis=1); print(tag,s.sum(),v[:,2].sum(),(v[:,2]/s).min(),(v[:,2]/s).max())
'@ | & $py -
if ($LASTEXITCODE) {throw "inspection failed"}
```

Observed terminal excerpts, exit 0. No new performance benchmark inferred from unit tests.

```text
202 passed, 3 deselected in 15.47s
305 49 Counter({39.685: 49, 50.0: 49, 62.996: 49, 79.37: 49, 100.0: 49, 125.992: 47, 158.74: 13})
600-1600 0 hi<=0 0
3 0.039113765108784115 0.03459673475978907 0.6242370199681049 1.0
```

Earlier [two scoped batches and grid replay](FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md#reproduction) passed 221 and 198 tests, seven deselected. These are separate receipts. Use those commands for the legacy regression and stored field replay with no writes to campaign evidence. Add packet tests to the same marker filter and run node tests/gui_hw_lifecycle.mjs for UI. Before release run the exact AGENTS offline matrix and separately authorized native gates, recording capability failures. Do not edit marker selection to rescue a failure.

**Working input hashes** (SHA-256, checkout-relative). Includes directly relevant uncommitted files and protected owners' status at inspection. Other dirty files remain out of scope. Rehash before implementation. Historical ledger SHA-256 84c5234004f6e37468d1647dc310ef2eb4f941906b0a0a93c855c183d9dab40d.

```text
4b7f64c136931337ef47dc15cf8c2f4362730ee29b2c215b67b7dc394f31f227 AGENTS.md
d17adbdcc3028772b2154ab9b0d3b520e4051be99e8eb0428f4fc9ccc9b602c4 docs/ACTIVE_STATE.md
522ee78c7e4937bd78e48b6a06793d0420cad50cdbef24e050308c5caf3c319c docs/START_HERE.md
5724cffb5ef09fc1b3075592095732ba71a377df210948c71f111efbaca92385 docs/plan/00_ORCHESTRATOR.md
5fd8fe2fffd605d012f3c4c2a4a2d0e5c974537bbde6195e5aec33d9144e316f docs/plan/01_CONTRACTS.md
7e829ed0af8ece1401cbfdd4d21327468ee92ff2c41f5f4944bd855f805f6399 TOOLCHAIN.md
3326e63406f5a34cb67654d062fecc4c29253d0c26e2a52a3588893d6c7c7a4f docs/handoffs/HORN_WOOFER_READINESS_SENIOR_REAUDIT_2026-12-13.md
201926c729c871833a5acbc3fd20cb193354c64958859f8001f0b53848e2c4ae docs/plan/FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md
67d59d8c2b6dc976573856ea770ad59fcecad36a3d20a36423043095a956e5ef docs/handoffs/HORNFAB_FULL_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_SENIOR_RESEARCH_2026-12-13.md
17974db43ef899e5ea5eb323225deabd094ae6ab0be92b8d871b21cbb81eb551 docs/handoffs/HORNFAB_FULL_SYSTEM_FULLTEXT_RESEARCH_ADDENDUM_2026-12-13.md
b26442224df587a5826f78e0e5d6f9c8a0a568e449b5a4fec8be0014f1c1172e docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md
7a35b21822871b69959447be5dfe20c7eca5b3a76d987b931e26a3daed8af46a docs/handoffs/HORNFAB_WCGO_REV55_SENIOR_ARCHITECTURE_ADDENDUM_2026-12-11.md
a97cc73af566441cc5d73758b2b129e58927e25c17664de51cafaaa32fd64ba9 docs/plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md
44532351e57a3ad82f7f5fb1a4e80ac3815817e5ef082dc2d0e35ff9fa7a3b19 docs/research/home_system_synthesis_2026-12-11/HornFab_Crossover_System_Optimization_Opus_Handoff_2026-12-11.md
237f83e21331d95a18b6067733f5640006e42eb4e5ddea95bc983b6bd0be8733 docs/handoffs/ACOUSTIC_FIELDS_PERFORMANCE_AND_UX_REAUDIT_2026-12-13.md
b4ab8354010e2285db4555225041d17fed814f981c0f9d44ebf89601d4a3787a docs/handoffs/ASTRA_FULL_SYSTEM_SENIOR_ADJUDICATION_AND_ORCHESTRATION_HANDOFF_2026-12-13.md
8ebb016c57fc84ac1945d6678f97b0eb7027bb4d50d7fa0d802992d1f528a6f9 docs/evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-13_1931.md
a87c37bef848067b6352f01477c6d96e8fba8a3af010021d0b7a002cc7dde30d docs/evidence/campaign_rev6_2026-12-12/queue/smoke_v1c_chain_2026-12-12.out
5bc2b2846d908bb025233972a96c1a45526b30e9b63e1eb0d2221626a7dc6bd8 docs/evidence/home_system_synthesis_2026-12-11/crossover_audit_60horns.csv
550c97eeb690be04cb8e5486e72d03030ca432b5b198b8493b3315375ed6e4e3 hornlab_search/system/horn_assets.py
734935b47d1152d696512991c133a0c316f765ada1426ff27aa0467b3e9600db hornlab_search/gui/data_hw_new.py
e614d65c580cfe4a0d03690d6148ab7533eadc3db2533537f916c3442daa4d54 hornlab_search/gui/static/hw_new.js
197a8babcea2f7fb35cd904a1a2109f4f81cc37327c3923b7f1c26a5e56e4f3f tests/system/test_gui_hw_new.py
7916d331f96a1c6608812bd85bafa0da6fa563951b5136eedbd630cd2e4792ce tests/system/test_horn_assets.py
28d959607af151be8238467251612d27b4fb1563addd95d98f544b28ece732d3 hornlab_search/design/generators/family_registry.py
9ffe4b9e97f4ed16bba09289d72a83950b2d1b5f9c8b3c9b337d296927a05ac5 docs/evidence/campaign_rev6_2026-12-12/lanes/HF_CHECK.md
39912421e61253b77d4050c0e9fab6cdc2c59a08cbc3b3c6453d422ff74fbc1d docs/evidence/campaign_rev6_2026-12-12/queue/STATUS_A.md
b8da7574a3765f81a321ea62390e31884a2fe956ff65d11a29b3d7d4d9fe2f37 hornlab_search/search/speaker_fitness.py
83334fabbc557339b3a659d3f482f1ddf209becb74e0aaf7681c2fa2b2496809 hornlab_search/system/speaker_score.py
2ff972d55abf2f1507900def395a65cc7750deac16d815cec38f56eb0cb6aee2 hornlab_search/system/speaker_solve.py
82f88504bc793718e0a2cc1220631bad020cc473a225c6ec65e8094b89e82bc5 .venv/Lib/site-packages/hornlab_beat_bem/sweep.py
5dc8ed9a29c80a92fcf3b7a58b66bd71b98047925d7604b82c7313d019f44800 .venv/Lib/site-packages/hornlab_beat_bem/julia/BeatEngineDriver.jl
```

The following receipt records the approved CPU implementation separately from the planning baseline.


## 10. Implementation and self-review

**Status at handoff, 14 December.** Local, uncommitted implementation trials exist. Their presence
does not imply review acceptance, deployment or production adoption. The parent coordinated two leads
and a read-only reviewer. The parent completed integration and later checks after the lead sessions
reached capacity. R should independently review those later changes, particularly the shared prism
correction, the archive reducer, B2 checks and terminal-filter gate. Review existing changes first.
A work package is complete only after its exit test and independent disposition.
The paused implementation leaves the manual workflow, historical files and running services in place.

|Slice and files under hornlab_search/|What the local evidence establishes|Next action and stop|
|---|---|---|
|A1a · system/bass_reference.py|Rectangular sizing uses the existing LF model. Quick grid 4×4×4 LF by 2×2 aspects. Deep grid 7×7×5 by 3×3. The two grids have separate stable prefixes. Gross volume includes a displacement estimate and the straight physical neck once.|Challenge end corrections and actual cabinet displacement against known controls. Flare, braces, exit clearance and protected output remain open. No safe-output conclusion from the two AES probes.|
|A1b · system/placement/{preview,feasibility}.py|The broad screen records signed depth, true vertical spacing and a depth-policy flag. The optional mesh check uses the existing fixed pose and frontier. An actual translated prism exposed a coordinate-frame error, reversed entering/exiting bounds and invalid parallel clipping. New tests cover translation, reversal, crossings and witness distance.|Quarantine old derived prism verdicts pending recomputation. Keep geometry and historical IDs. Require independent analytic and mesh checks before accepting the shared correction. Reject any contradiction between distance and witnesses.|
|A1c · system/{fixed_preview,preview_identity}.py|An exact occurrence, catalog snapshot, method digest and spec feed one factorized box × XO screen. Both planes, actual listening support, band coverage and samples on either side of XO are required. The 9 dB² screen is advisory. Unknown phase stays unknown.|Supply a matched Home fixture in addition to the mismatch control. Verify sparse and asymmetric support, rejected catalog entries, truncation and all retained axes. Complete per-candidate refusal trace before using this as a selection study.|
|UI · gui/server.py and gui/static/hw_new.js|Read-only exact-link fallback and preview, including unsaved edits and all 19 drivers. Existing manual request limits remain. Old-link fallback is preview-only. Cancellation discards the response while bounded CPU work may finish.|Parent owns the two HTTP routes. Product owns JS and tests/gui_hw_lifecycle.mjs. Check isolated real-server round trip, refresh, keyboard navigation, busy and error cases. No live restart. A2, B2 and measured calibration are outside this release gate.|
|A2 · system/portfolio.py|In-memory 12→24 pilot reuses the fixed evaluator and LF work. Exact support groups, first global front, distinct occurrence evidence and checksummed process-local resume exist.|Complete diversity and mandatory controls, shared archive occurrence inventory, measured p95, disk projection, rejection ledger and held-out lineage. No durable checkpoint schema, full census or automatic launch.|
|B1 · system/installed_work_audit.py|49-case sphere vs trial work audit, analytic controls, projection and rounding sensitivities. Diagnostic pass only.|Require receiver work with actual velocity weighting, verified sign, symmetry, medium, radius and independent precision/convergence evidence. No coupled-network use or solver defect finding.|
|B2 · system/preview_identity.py and campaign-owned search/speaker_fitness.py|Separate SHA-256 evidence keys leave historical IDs untouched. The dry inspector read three prior StagePlanV1 packets and refused dispatch. Installed keys check mesh, independent field digest, array consistency and explicit physical discriminants. These are separate from the live path.|Verify declarations against producer evidence. Complete backend-specific dry joins, source map, full grid and permission checks. Route cache-miss refusal through S. A checksum supplied by the same untrusted artifact cannot establish provenance.|
|D · system/crossover_study.py|One terminal filter per excitation with explicit calibration scenario, existing calibration and combine. Cancellation and common delay controls passed. Standalone port control refused. Frozen v2 reproduced.|Require validated terminal transfers that already include passive effects, realizable DSP, held-out angles and identical support for oracle comparison. A separate port basis remains unsupported without a validated upstream model.|
|V/X/H/M · owners in §6|No new physical, numerical convergence, GPU or fabrication acceptance.|Quote the smallest decision-changing reference test after B2/D. Archive efficiency alone cannot open H. Do not add a campaign job.|

### Decision-changing controls

- **The 80×60 mismatch trap.** Roll V2 `20261212T181331Z-screen-fe7b79 / cc2df68522be` with
  the 80×50 example, all 19 drivers, quick limit 64. In about one second on this checkout,
  2,316 aspect trials yielded 1,216 sampled boxes, 797 LF/fit passes, 438 conservative panel
  placements and 1,752 supported box/XO pairs. **Zero met the default frontier depth policy**.
  The mouth projects about 211.245 mm even at the most rearward allowed translation. Treat the
  whole set as diagnostic. Do not silently expand the envelope or present the 19 examples as winners.
- **Budget sensitivity.** Deep controls 10PR320 and 12PR300 at 8, 14, 64 and all sampled boxes
  per driver produced 24, 36, 216 and 4,008 pairs respectively. Full means all 2,318 admissible
  rectangles on this finite control grid. No continuous optimum or rank stability inferred.
- **One deliberate counterfactual.** A separate in-memory 10PR320 check at −292 mm translation
  exercised the mirrored, closed saved mesh. Its 356.510 mm vertical spacing and 10 mm cabinet
  gap were consistent. The old frame result of 0.116 mm contradicted its own witnesses. Correcting
  the prism returned 31.023 mm. F1 through F4 remain unproven. Never substitute this counterfactual
  for the requested ±80 mm range. If the old calculation is restored, disable the affected claim.
- **Archive.** With two drivers at limit 14, 12 observations yielded 280 pairs and 140 first-front
  rows, 24 yielded 464 and 136 across 17 support groups. About 0.91 s first batch and 1.02 s
  incremental with in-memory checkpoints. The second sample included 22 FREEFORM and two OSSE.
  This is a throughput and reduction check only. It does not establish coverage, preference or
  full-archive cost. Ordered input SHA-256 `b512f00a952fe95a258924aae97adc7233a64d9058e79715a8fd814380ca38fe`.
- **Installed evidence.** All 49 non-repeat v2 choices and frequency vectors matched. Maximum
  absolute score delta 0.0. Combined replay and audit about 66.5 s. For RMS velocity, use the
  Hermitian part of area-weighted receiver pressure and compare to
  `G = 4πr² Pᴴ W P / (ρc)` with directions by source, normalized spherical weights and the same
  phasor conversion on both sides. This compares two observables from the same solves. A positive
  semidefinite Gram matrix is algebraic and supplies no independent solver validation.
- **The key scientific distinction.** Of 2,499 matrices, 305 had a negative provisional minimum
  eigenvalue. Median Frobenius discrepancy relative to G was 9.634% (p95 16.097%). Replacing
  surface area by signed projected area reduced the median to 0.877% (p95 2.736%). That substitution
  still lacks pressure weighted by the local velocity. At 50 Hz on FAV-009__10in the discrepancy
  changed from 14.95% to 0.082%. Prioritize exporting the conjugate receiver integral on a flat and
  curved control before buying a broad refinement sweep. Gram condition peaked at 4.34 million,
  compared with 162 for the provisional work matrix. Neither measures the BEM system condition.
  Additional complex64 rounding changed the work matrix by at most 6.50×10⁻⁸ relative to G.
  The sphere was stored at complex64 already. Original solve error and lost precision remain unknown.
- **UI and tests.** 375 focused offline tests passed, three real Boundary Lab staging tests gated off.
  Node lifecycle passed. Isolated Edge checks using intercepted routes and real CPU payloads at
  390, 768 and 1440 px showed zero job POSTs, JS errors or horizontal overflow. Unsaved width
  341 mm, missing recent inventory, depth warnings and HTTP error handling were exercised.
  Artifacts are local under `scratch/fixed_preview_browser_2026-12-13/`. No claim of a live HTTP
  integration run or full-suite pass. No new GPU work.

### Reproduce only after reserving the CPU slot

```powershell
Set-Location C:/Users/hunte/Hrns/hornlab-search
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'
$env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'
$py='.\.venv\Scripts\python.exe'
& $py -m pytest -o addopts="" -q -rs -p no:cacheprovider -m "not native and not gpu and not slow and not crosscheck" tests/system/test_fixed_preview.py tests/system/test_preview_identity.py tests/system/test_rectangular_enclosure.py tests/system/test_installed_basis_audit.py tests/system/test_bass_reference.py tests/system/test_woofer_seed.py tests/system/test_compatibility.py tests/system/test_gui_hw_new.py tests/test_gui_hw_lifecycle.py tests/system/test_angular_match.py tests/system/test_stage_plan.py tests/system/test_bl_stage.py tests/system/test_crossover_study.py tests/system/test_dsp_complex.py tests/system/test_funnel.py tests/system/test_portfolio.py tests/system/test_calibration.py tests/test_rev6_speaker_score.py tests/test_metrics_acoustic_v2.py tests/system/placement tests/system/test_horn_assets.py
if ($LASTEXITCODE) { throw "Offline regression failed" }
node tests/gui_hw_lifecycle.mjs
if ($LASTEXITCODE) { throw "UI lifecycle failed" }
& $py -m hornlab_search.system.fixed_preview --run 20261212T181331Z-screen-fe7b79 --design cc2df68522be --spec examples/systems/two_way_80x50_700_research.yaml
& $py -m hornlab_search.system.installed_work_audit system_runs/two_way_library/cases/FAV-009__10in
```

**Rollback and handoff.** Keep all local changes uncommitted until ownership and integration review.
Withdraw the two preview routes and their wizard controls together if parity fails. The prior manual
workflow remains available. Drop the in-memory pilot checkpoints on code, source, policy or support
changes. Do not migrate old scores, replace legacy identifiers or delete a campaign cache. Treat the
shared prism fix as its own reviewable diff. A failed R check blocks use of dependent placements.
No automatic transition from review to GPU, live deployment, production or hardware.
