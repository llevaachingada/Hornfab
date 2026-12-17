# Fixed-horn loudspeaker design | Architecture decision and implementation plan v1

13 December 2026 · Planning only · [Complete input including §8](../handoffs/HORN_WOOFER_READINESS_SENIOR_REAUDIT_2026-12-13.md) · [Reproduction and evidence](#reproduction)

**Proceed with an opt-in CPU screen that can return zero eligible designs. Hold physical ranking, build release, new solves and Queue 2.** The first useful result from selecting a saved horn is a reproducible list of feasible cabinet and placement hypotheses for each supported driver, with the crossover samples that actually exist. A filtered, calibrated speaker recommendation comes later. No new production default or spend is implied.

## What changed after checking the report

At 122b8f5641661d5afc5728f4004d2211211a9848 on task/rev55-sci-2026-12-11, 28 ahead, the live tree differed from HEAD. The exact-link fixes in system/horn_assets.py, gui/data_hw_new.py, gui/static/hw_new.js and two tests are local. Other work includes rolled generators, registry/tests, agent instructions, shared docs and Rev 6 evidence. Integrate against the owners' accepted versions. Do not reset, stage or edit their ongoing work. Paths below under system, gui and search are relative to hornlab_search/. See [project rules](../../AGENTS.md), [frozen contract](01_CONTRACTS.md), [rolled card](../knowledge/typologies/rolled.md), [construction correction](../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md) and [family limits](../knowledge/FAMILY_LAWS.md). The local literature index warned of 29 changed paths. The construction does not establish installed directivity.

**New CPU replay.** Same real asset 70596d3c97ddad4d, selected run 20261212T181331Z-screen-fe7b79, design cc2df68522be. Legacy system objective 1, screen only, 19 drivers, same 800–1100 Hz override. The selected Roll V2 run is 80×60. The example screen requests 80×50. This is an intentional mismatch control only. No profile transfer or Home ranking.

| Per-driver limit | Study | Evaluated after legacy sizing | Demo panel rejects | Retained | Outside dimensions | Port ratio >1 | Negative excursion margin | Pareto | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|64|ece345fea1d51479|266|133|84|84|84|80|76|1.737|
|245|363a6ccb5df5f6f8|3,237|2,438|784|784|768|692|524|9.252|

Single calls excluding inventory, startup and serialization, six surviving drivers in each. Full grid means all 19 × 7 × 7 × 5 = 4,655 nominal LF tuples before cuts, 196 retained driver-box rows before XO/pose expansion. **All retained heights were 371, 371.2 or 372 mm against 470–850 mm.** tools/bassbox.py::box_dimensions_mm sets both internal dimensions to frame + 20 mm, then derives depth. system/bass_reference.py::feasible_boxes already discards neck/rear-depth conflicts with that square before sampling. Post-filtering or reshaping survivors loses valid alternatives. Generate dimensions *before* those cuts. The 16 full-grid rows under or at the port limit disprove a universal port failure. Neither proxy is a requirement at all levels. _fits and lf_report_row use √(P_AES Re) per driver, excursion at 40 Hz and peak port speed at 40/63 Hz against 17 m/s. Different drives and two probes cannot establish comparative protected output. Also stop converting missing excursion to zero in the new path.

**The orchestration gap is more than a missing button.**

- horn_import.find_asset still searches bounded newest runs. Alias-aware inventory can succeed while execution later fails. Bind the selected observation through worker execution and verify bytes again.
- woofer_seed._candidate_id includes XO and dz but omits driver bytes, full pose and mesh. stage_plan.stage_spec_id covers driver mapping and geometry, not necessarily the bytes behind paths. StagePlanV1 is a strict packet. Its constructor tests do not prove automatic production of valid plans.
- boundarylab/stage.py deliberately keeps trace IDs out of adapter_spec.json. funnel._case_row (look for seed_candidate_id) consumes adapter seed, whereas GUI stage passes manifest trace. gui/data_hw_assembly.py checks mesh allow-list separately, then picks the first case matching pose ID, diameter and port area. These joins cannot authorize reuse. pairing_funnel orders by mechanical reach and can collapse distinct configurations with identical legacy keys. Use it for trace and control reporting **after** scientific selection.
- speaker_solve.build_installed still takes BOXES height and centers even with cabinet_path. Its 12in proxy represents 12PR300, not 12PR320. speaker_score documents native acceleration, declares velocity and omits port radiation. A common frequency-dependent factor can cancel in angular ratios and still change spectral shape after normalization at fc. Freeze historical v2. Require an explicit conversion fixture before any physical use.
- [S2](../evidence/campaign_rev6_2026-12-12/speaker/S2_readout_v2.md) has 22 EPW6 and 27 EPW8 non-repeat cases. These share horns and poses. **49 cases are not 49 independent validation units.** No SYS-18 pass, so positive-class recall cannot be estimated here. Raw dips are magnitude evidence, not proof of a particular cancellation mechanism. A matched 10/12 test also changes centers and radiating area. No categorical winner.
- [Active state](../ACTIVE_STATE.md) and [latest check-in](../evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-13_1845.md) supersede the out-of-order STATUS_A tail. During inspection night_status showed no controller job but a live GPU lock PID 11324, HF audit confirmed by process and GPU at 100%. Rev6c stopped 16/31, Roll V2 retry pending and the subsequent night already has priority. A free lock later is not an allocation. Leave locks, workers, GUI, retries, STOP files and runtime trees alone.

## Decisions and boundaries

|Question|Decision and reason|Revisit when|
|---|---|---|
|Entry and scope|Compose run_seed_screen helpers in one opt-in path through woofer_seed.main and tools/system/gui_system_job.py screen. Keep optimize.run_pilot, portfolio and quick_two_way as controls. No new service, queue, browser optimizer or archive rescore.|Extract a plain helper module only if shared code merits it.|
|D1 driver|Enumerate the actual catalog, keep 10PR320 and 12PR300 matched historical anchors, add exact-impedance 12PR320 as a distinct study. T/S permits LF, Sd permits a labelled piston, frame permits partial clearance, measurements permit only their supported axes.|Acquire actual moving profile and CD data for finalists. No purchase implied.|
|D2 enclosure|Round vented, separate above, one woofer first. Search within explicit external ranges for the new restricted study. Keep legacy advisory behavior. Widths 420/500 and heights 560/620 are controls only where feasible. No new horn size gate.|Owner selects installation limits vs preferences, standalone vs sub duty, level, distance and high-pass. Separate profiles and rankings.|
|D3 calibration|Reuse CalibrationRecord and SourceBasis. Permit normalized research with explicit limitations. A synthetic record, catalogue sensitivity or complex array alone cannot establish Pa/V.|Independent measurement and held-out model agreement.|
|D4 filters|Keep analog and selected profile's filter set. Rev 6 retains 800/900, LR2 reversed, LR4/8 positive and nearest group-delay cycle. No free-delay selection, wider sweep, FIR or automatic export.|Digital realization only after protected level and hardware are specified.|
|D5 observation|Use the stored frame and radius within a cohort. Verify far-field stability. 10 m is a test distance. Keep seed ±30° H/±15° V, Home ±30°/±10° and stress ±60°/±40° separate. Cuts do not cover window corners.|Sample actual 2D windows and sphere before spatial claims. No CTA claim.|
|D6 execution|New path ends at preview. Existing manual dispatch authority remains separate. A nonempty authorized_by string is an audit note. No new signing infrastructure for screening.|Scoped authorization verified at dispatch before enabling unattended execution.|
|Optimization|Corrected deterministic grid plus placement refinement first. Keep Pareto vectors, explicit constraints and diverse controls. With 524/784 nondominated, front membership alone barely selects. Defer NSGA-II, BO, mixed search, new scalar weights, MEH, dual woofer and cabinet waveguide.|Only equal-cost held-out gains warrant more search. WCGO varies a different object and stays with Rev 6.|

**Profile policy.** Use a resolved, explicitly selected compatible study. When no unique mapping exists, show an intent choice or diagnostic-only output. Preserve Home one constant angle H 75–85°, V 45–55°, equal importance, angle and wobble separately. Do not treat every in-corridor sample as equally good or impose Home on other intents. Keep horn high-band, XO transition and LF handoff separate. The example F3 ≤55 Hz applies only where requested. Never relax it to populate a list. Apply [size policy](../knowledge/SIZE_POLICY.md) to new scored horn campaigns. No alteration of a fixed horn.

## Delivery graph and agent packets

Each block is an independent assignment. Read canonical AGENTS.md and this plan before execution. Use the canonical .venv, capped CPU commands below and disjoint ownership. Maximum three writers including any existing writers. Parent handles integration and Git. Proposed internal changes require review before implementation. No new schema keys, tags, command flags or objective IDs are authorized here. Record gaps for the owner under project rules. Exit 0 plus evidence is required for each test gate. A blocked dependency leaves descendants held.

**Order** — P0 → (P1, P2, P3 in parallel) → P4 → (P5, P6 in parallel) → P7. S runs independently with the campaign owners. M can start data inventory after P0. V needs P5, P7 and allocation. Q needs M and V. P6 can ship as CPU preview without V, S or Q.

```text
P0 | GPT-6 high | parent integrator | first, CPU only
Freeze HEAD, working diff hashes for inputs, interpreter, exact selected run/design/response/mesh,
catalog bytes, example and replay below. Confirm active writers and lock. Define a field-by-field
policy for the resolved spec and a fixture with a known feasible box plus an impossible one.
Use system/contracts.py unchanged. Separate policy/version in existing study provenance from
system_objective_version. Require an owner-sanctioned additive route if current contracts cannot
carry a discriminator. Preserve legacy defaults. Test same request replay and intent mismatch.
Deliver a reviewed fixture list, input hashes and file reservations. Stop on unowned dirty files.
```

```text
P1 | GPT-6.1 Terra high | identity and inventory | after P0
Own system/horn_assets.py after GUI handoff, horn_import.py and drivers.py plus their tests.
Resolve the exact allowed run with inventory_run before bounded inventory. Validate containment,
design, physical solve, response and mesh hashes, quality, band and recipe availability. Preserve
proven aliases. Refuse ambiguous, missing, changed or path-escaping inputs at preview and execution.
Inventory the union of catalog stems, report each missing/invalid partner and impedance, source,
units, digest and evidence tier. Do not discard usable LF data for missing polar evidence.
Test old run outside limit, duplicate solve, same hash different solve, stale bytes, bad suffix,
one broken YAML among valid entries and absent phase. Hand P4 a deterministic ordered snapshot.
```

```text
P2 | GPT-6 high | enclosure and LF | after P0
Own system/bass_reference.py, geometry/rules.py and tests/system/test_bass_reference.py. Reuse
tools/bassbox.py unchanged. Factor raw Vb/Fb/area enumeration before legacy square pruning.
Keep feasible_boxes replay exact. For new studies derive effective length, neck, lips and displaced
volume once. Choose external W,H within bounds including frame/wall minima. Derive D from gross
volume. Intersect admissible internal W×H with gross volume divided by allowed internal depth,
then apply actual rear, port termination, wall, brace and panel constraints. Avoid clipping.
Use consistent mm and litres. Verify (W-2t)(H-2t)(D-2t)/1e6 minus displaced litres equals net Vb.
Account for internal port, basket and brace volumes exactly once. Mark approximations and bound
unknown displacement. Refuse invalid neck or slot. Do not treat ignored flare as solved geometry.
Cache LF by driver bytes, LF parameters, loss assumptions and drive. Use evaluate and max_spl.
Report natural F3 and, separately, protected excursion and peak flow across the declared band
including Fb and between probes. No common level means no comparative headroom gate.
Test square-rejected but rectangular-feasible, impossible volume, wall extremes, litre/m³ conversion,
end correction round trip, rear collision, Fb excursion minimum, voltage scaling and unknown inputs.
```

```text
P3 | GPT-6.1 Terra high | angular support | after P0
Own system/compatibility.py, angular_match.py, screen_calibration.py and dedicated tests.
Cache fingerprints by field digest, frame, grid, reference, window and tier. Use actual shared
frequencies and directions, both planes equally. Keep censored widths and insufficient support
explicit. Preserve E_shape as diagnostic, E_level redundant and E_slope exploratory. Do not use
a 9 dB² cut to prune. Keep measured partial data apart from piston and installed cohorts.
Test sparse frequency, missing V, wrong distance, asymmetric angles, empty overlap and an H/V
swap. Reject fabricated phase, extrapolated crossings and display interpolation as evidence.
Return supported XO samples and evidence gaps per driver, not a continuous optimum.
```

```text
P4 | GPT-6 high | CPU integration | after P1–P3
Own system/woofer_seed.py, placement/frontier.py, placement/feasibility.py, assembly_pose.py,
tests/system/test_woofer_seed.py and tests/system/placement. Compose the reviewed route.
For each driver enumerate LF once, try bounded aspect samples, apply real frame and port layout,
then retain diverse geometry seeds before crossing with XO. Replace demo-panel veto in this path
only. Do not call legacy feasibility first. Use fixed_pose_control and run_frontier on actual horn
surfaces with explicit allowable y and z. Preserve F1–F4, search ledger, tolerances, overhang,
support, geometry_id and actual center coordinates. Unknown motor, service access or surface
precludes exact fit. Verify minimum separation and contact at staging. Report axis spacing, depth
offset and true center distance separately from acoustic phase center.
Construct a deterministic nested sample order with boundaries and interiors. Record requested,
unique, rejected by reason, retained and truncated counts. Compare within common fidelity and
intent only. Keep distinct-driver representatives, spacing and LF extremes and near-boundary
controls. Missing evidence cannot become numeric zero. Keep all raw rows and rejection reasons.
Test 8/14/64/full coverage, deterministic order across batches, zero-result explanation, offset,
rotation, coplanar and mirrored collision, overhang vs contact, fixed-control inclusion, interrupted
resume and unchanged legacy IDs. Publish the corrected benchmark before raising default budgets.
```

```text
P5 | GPT-6 high | trace and preview | after P4
Own system/stage_plan.py, funnel.py, gui/data_hw_assembly.py and tests/system/test_stage_plan.py,
test_funnel.py, test_gui_hw_assembly.py. Build StagePlanV1 only from a fully resolved supported
candidate. Round-trip plan_id, stage_spec_id, source, mesh, pose, driver bytes and cabinet.
Use the existing recorded manifest trace and verified evidence linkage. Leave BL adapter bytes
clean. Cross-check legacy seed when present. Conflicting, missing or multiple matches must remain
unjoined. Replace first-match GUI association with the same verified join. Group XO/DSP siblings
by actual solve inputs. Do not collapse distinct poses or changed driver files in pairing_funnel.
Test two plans with identical diameter/area but different source, changed mesh byte, moved pose,
same fields with two XO choices, one stale case and manifest/seed disagreement. No staging or solve.
```

```text
P6 | GPT-6.1 Terra high | product surface | after P4, merge with P5 at P7
Own gui/data_hw_new.py, gui/static/hw_new.js after handoff, gui/jobs.py, tools/system/gui_system_job.py,
tests/system/test_gui_hw_new.py, test_gui_hw_screen.py and tests/gui_hw_lifecycle.mjs.
Use the same Python screen from CLI and GUI. Resolve all eligible drivers server-side from P1's
bounded snapshot, preserve manual 16/64 guards, batch internally and merge retained raw results
before global selection. Never merge local top lists. Refuse unexpected catalog growth past budget.
Show exact source, profile conflicts, unsupported fields, actual coverage, proxy assumptions,
dimensions, pose, H/V, LF, drive and raw evidence with reasons. Expose preview, cancel/resume,
comparison and export. Keep manual workflow. Disable solve from this path. Browser-check isolated
fixtures at 390/768/1440, stale deep link, partial batch failure, no feasible result, refresh and
busy lane. Ensure no load, retry or CPU completion dispatches BL or GPU work.
```

```text
P7 | GPT-6 high | parent | after P5 and P6
Run both focused commands below, GUI stage and assembly tests, node tests/gui_hw_lifecycle.mjs,
then the standard offline matrix per AGENTS.md when idle. Prove Explorer selection to preview,
export and re-import yields identical verified joins via CLI and browser. Verify cancellation
leaves no published partial result. Run tools/system/verify_evidence_quotes.py per its CLI and
recompute cited metrics from raw artifacts. Surface the last tested commit, input hashes, backend,
time, code/test/physical/UI status and blockers beside the historical readiness.yaml. Preserve it.
Ship opt-in CPU preview only if all acceptance fixtures pass. Roll back by removing its routing.
```

### Independent campaign and science work

```text
S | GPT-6 high | existing Rev 6 A/S/B owners only | independent, CPU diagnosis first
Read science/S3_CHECKER_REVIEW.md, queue/smoke_v1c_chain.ps1 and its .out, speaker/smoke_check.py
under docs/evidence/campaign_rev6_2026-12-12. Inspect search/outcomes.py, speaker_fitness.py,
evaluate.py, cma.py and cma_me.py. Test missing status, score ID, penalty, refused angle and
pipeline failures in tests/test_search_outcomes.py and test_rev6_speaker_fitness.py. Require
explicit solved evidence for new speaker outcomes. Preserve historical records as unverified.
Prove fresh-dir replay with mock solves forbidden. Check the actual case lookup across run roots.
Prefer an explicitly verified read-only prior case source if approved. Never manufacture hits by
copying output blindly. Validate fields and case bytes, mesh, model, backend and grid. Cache miss
in replay must refuse before solve. Test snapshot immutability, exact resume, deterministic replay,
three consecutive pipeline errors stopping resumably and refusal accounting in both optimizers.
B retains the ten-good-row smoke requirement. Predeclare population completion and treatment
of extra rows before a new run. No checker relaxation, queue change or launch here.
```

[Chain output](../evidence/campaign_rev6_2026-12-12/queue/smoke_v1c_chain_2026-12-12.out) shows 15 solved rows and n=15 angle_gate_failed causing all five primary complaints. Two snapshot directories survived. Final checker **FAIL (20 problems)** includes 15 missing replay designs under lock contention. The run-local speaker_case_dir and fresh replay directory make a cache hit doubtful even when idle. outcomes.py accepts None through its speaker-specific branch, although the live evaluator normally assigns a status. This is a classification gap, not evidence of another corrupt run. S3 governs Queue 2 and the in-loop search, not this screen or separately authorized offline field analysis.

```text
M | GPT-6 high + measurement owner | inventory after P0, hardware after separate approval
Own system/horn_import.py after P1, calibration.py, combine.py, bl_results.py, reference.py
compatibility wrapper, crossover_study.py and dsp.py. Reuse calibration tiers and adapter guards.
Build a common compatibility test matrix before factoring identical checks. Require analytic
reinforcement, cancellation, delay sign, RMS/peak, no extrapolation, frame mismatch, invalid
calibration band and no double propagation. Hold out a level, angles and another assembly.
Acquire exact driver, cabinet, port and CD geometry plus synchronized transfer data per protocol
below. Report residuals and uncertainty before release. No synthetic record may pass as measured.
```

```text
V | GPT-6 high + existing solver owner | after P5/P7, separate allocation for any real job
Own system/reference.py dispatch after M handoff, boundarylab/stage.py, boundarylab/motor_map.py,
speaker_solve.py, tools/system/two_way_library.py, tools/system/real_bl_lane.py and relevant tests.
Map a validated plan to supported BL overrides first. Validate dimensions, source tags, areas,
orientation, centers, rigid boundaries, units and actual generated mesh against plan. Refuse
unexpressible cases. For the fast path require parity on existing BOXES before deriving every
origin, shift, radiator and symmetry choice from the same resolved geometry. No path-only override.
Use existing launch authority. Verify immutable request and approval scope at worker start with
atomic budget reservation, expiry, revocation and restart accounting. Test altered case/grid,
replay, busy lock, partial output and exhausted budget. Stop at dry run unless separately authorized.
```

```text
Q | GPT-6 high + independent science reviewer | after M and V
Own system/speaker_score.py after S handoff, balloon_metrics.py and screen_calibration.py after P3.
Replay frozen results first. Evaluate the same DSP policy on supported compatible installed fields.
Keep raw SYS-18 and unmasked window minima, lobe direction, branch slopes, power, loading and LF
protection separate. Compare frozen pose to frontier, paired drivers and holdouts under the same
sampling, calibration and uncertainty protocol. Test analog and realized digital responses and
independent predictions below. Publish unresolved ties and refusals. No physical order, build or
WCGO dispatch on incomplete evidence. Preserve v2 and never rank speaker_v1 against J or F.
```

## Budgets and stopping rules

Proposed ceilings for approval, not runtime promises. Single CPU worker with math threads capped. Stop on cap, persist coverage, flag incomplete and resume only under identical inputs. A timeout is never an acoustic rejection.

|Step|Bound and decision|
|---|---|
|P0–P4 quick|19 × up to 64 distinct LF trials × up to 4 aspect pairs = 4,864 sizing trials. Count raw enumeration separately. 60 s screen target, 2 GiB worker ceiling. No CAD or real mesher.|
|P4 deep|4,655 LF tuples × up to 9 aspect pairs = 41,895 sizing trials. Cache once per LF tuple. At most 2 geometries per driver plus 2 controls = 40 frontier requests. Start with 1 fixture, then 4. Limit each to 3×3 y/z seeds plus fixed control, record bisection and actual predicate calls. 15 min total, 4 GiB. Stop early if projected over.|
|P4 refinement experiment|Only after grid acceptance. Compare deterministic refinement against 64 scrambled Sobol proposals per driver per seed over 3 fixed seeds at equal evaluation and time caps. Use feasible coordinates and log duplicate/refusal rates. Retain refinement only for repeatable extra feasible diversity or non-dominated improvement exceeding numerical uncertainty on held-out horns without loss of controls. No new optimizer dependency.|
|M and P7|Replay saved fields first, cap 10 CPU minutes per cohort. Measurement pilot one exact pair, two levels for fit and an independent third within approved limits, then one held-out assembly. No equipment purchase or build assumed.|
|S|0 new GPU hours now. Observed ~106–129 s for example solved rows means ~18–22 min for ten before overhead. If separately allocated, propose 45 min including population overrun and resume, zero solve replay, stop on first replay miss. B signoff mandatory.|
|V pilot|0 now. Separate opt-in real BL smoke at 3 frequencies, one idle authorized lane, 15 min stop. For GPU request first one matched case at five exact XO/null probes, ≤15 min. Then at most 2 cases × 3 meshes × 5 frequencies = 30 geometry-frequency points including pilot, ≤2 GPU-h total. Count every excitation, precision check and retry. Reprice after first result.|
|Q expansion|Only after V acceptance and new grant. At most 6 distinct assemblies including controls × 51 supported frequencies = 306 geometry-frequency points for the first cohort. Estimate wall time separately for each mesh/backend from measured setup + per-frequency time × frequencies plus observation cost, reserve 25% overhead. Submit measured hours and memory before launch. Additional holdouts, full-grid repeats and WCGO require another decision.|

Log host, process, solver revision, mesh elements/DOFs, requested/unique samples, failures, CPU/GPU seconds, cache hits, peak dedicated/shared memory, and cost per supported assembly. Follow GPU hygiene in AGENTS.md only on an assigned idle lane, fresh process, lock refuse, one machine-wide solve. Do not clean a busy host. No automation added. [SciPy Sobol documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html) motivates powers of two for the original sequence. Rejection and projection do not preserve a guaranteed balanced feasible sample.

## Scientific release protocol

1. **Screen retention.** One exact horn, explicit intent, all catalog outcomes accounted for, no hard constraint violations in eligible rows. Report enforced, optimized, advisory and unsupported axes. Validate computed volume closure within floating-point tolerance against hand fixtures and independently compare net CAD volume against declared component tolerances. Fail a contradicted hard limit, separate unknowns, keep proxy-only controls visible. No fabricated phase or conversion of a missing axis to a pass. An unsupported requested dimension, topology or level must be visible before launch.
2. **Installed research.** A complete plan, verified backend capability and resolved physical identity permit a request. Solve success alone confers no quality status. Compare matched full models before allowing half symmetry. Mirror geometry, sources and observations must agree. Use coarse points only for diagnosis. Confirm full exact study grid, then independently refine frequencies around crossings/nulls and angles from 5° to 1° or finer. Compare 2/5/10/20 m where supported after removing propagation and 1/r with the declared sign, same origin. Preserve finite-distance seat responses. Integrate weighted linear power over a complete sphere and double quadrature density before DI. H/V cuts support cuts only.
3. **Numerical uncertainty.** Preregister a deep-null and a benign control, identical geometry, material, excitation and observations. Start EPW 6/8/12 with actual local sizes, residuals and quality. Include a float32/64 sentinel, distance and angular checks separately. Proposed investigation limits for the two finest meshes are axis RMS ≤0.5 dB and worst ≤1 dB outside the predeclared noise floor, reliable phase ≤5°, DI ≤0.5 dB, null location ≤2° and resolvable depth ≤3 dB. Require shrinking discrepancies or additional refinement. Below the floor keep raw observations and censor depth/phase claims. These limits flag failures, **they cannot certify a close ranking**. Require unchanged gate outcomes and non-overlapping score uncertainty intervals across numerical and calibration perturbations, otherwise tie or hold. No extrapolation from oscillatory data. [NASA grid convergence guidance](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) informs the three-grid check, not these BEM thresholds.
4. **Physical transfer.** At the import boundary verify native sign with an analytic fixture. For negative-time unit acceleration to positive-time unit velocity check conjugation and +jω scaling including normal orientation. For common-frame installed fields sum p_c C_c H_c exactly once. C maps declared input to terminal RMS voltage reference, H includes signed delay/polarity. Couple port and cone to the same drive, never adjust the port freely. Validate port contribution through XO and impedance, Fb, excursion minimum and near-field cone/port phase in the LF overlap. Do not splice if overlap lacks support or exceeds uncertainty. Bind CalibrationRecord to actual horn, motor variant, mount, mesh, frame, voltage, frequency and evidence. Measure complex on/off-axis transfer, terminal voltage, impedance, repeatability, microphone calibration, timing, temperature and gating. Compare unseen angles, levels and assembly against a preregistered combined measurement/model uncertainty budget. Without that budget or with unexplained systematic residuals, hold. Linear agreement cannot prove compression or thermal limits.
5. **Proxy validation.** Select representative, borderline and disfavored physically legal controls before seeing installed results. Sample beyond the shortlist with known inclusion probabilities or exhaust a small eligible cohort. Split by horn lineage and driver/cabinet group, keep poses and repeats together. Compare piston, partial measurements and coverage-only baseline on identical support. Report installed top-quartile recall at fixed spend, false negatives, rank correlation, absolute errors and clustered intervals. Six cases are a pilot. No proxy veto until the lower 95% confidence bound on recall reaches a reviewed target (proposed 90%) on independent positives with adequate group coverage. Even with zero misses, a one-sided exact binomial bound needs 29 independent positives for 90%. Correlated poses cannot supply them. Keep SYS-18 pass prediction separate from relative ranking.
6. **Physical ranking and build.** Require raw SYS-18 pass at full support, acceptable unmasked seat/stress response under predeclared limits, convergence, validated geometry and calibration, protected LF and CD loading at the intended level. Report raw pre-EQ and realized post-filter minima separately. Retain analog controls. Validate hardware sample rate, stable SOS, polarity, quantized delay, gain/PEQ, complex error, group delay, clipping and voltage limits. [SciPy bilinear](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.bilinear.html) does no prewarping. Hold export until realized filters retain all margins. Build separately needs HF verification, CAD fit and tolerances, support/service, thermal and structural review and owner release. No broadband inference from the installed XO band.

Only after S and scientific gates revisit variable-horn work. First compare frozen horn + common DSP against existing speaker_v1 with the same driver, cabinet, grid, kappa, seeds and installed budget. Add standalone and proxy-conditioned arms only if answering a remaining question with equal-cost controls. Do not spend a four-arm budget to validate the fixed-horn UI.

## Identity, migration and rollback

Use existing domain hashes, study artifacts, job logs, StagePlanV1 and backend manifests. These are logical boundaries within those artifacts, not five new stores.

|Boundary|What changes identity|Reuse rule|
|---|---|---|
|Request|Exact run/design/asset, resolved spec including dimensions, pose ranges, target and intent, selected catalog byte hashes, policy, budgets, implementation revision|A GUI label is a locator. Recheck source bytes at execution. Legacy study payload omits several ranges.|
|Candidate|Physical horn and mesh, driver variant and geometry bytes, resolved cabinet, pose, evidence tier and screening hypothesis|Keep old candidate_id for lineage. Disambiguate with the verified study and resolved configuration. Never join on design hash alone.|
|Installed fields|All actual solver inputs including source model, excitation, transforms, mesh bytes/scale, symmetry, backend and dependencies, precision, grids, directions, radius, origin, time and normalization|Rebuild on physical change. A changed coupled motor requires a new solve. DSP-only variants may reuse immutable independent fields.|
|Analysis|Raw field hashes, conversion, calibration, active band, frame, filtering and level|A calibration applied solely in postprocessing invalidates analysis and scores. Preserve raw data.|
|Score|Analysis, profile, support, objective version, gate implementation and weights|No mixed cohorts, changed semantics under an old ID or cross-version resume.|

Write a unique job attempt to temporary paths. Validate checksums and counts, then publish a completion manifest last by atomic replacement. Resume only matching completed units. Quarantine incomplete attempts and log causes. Keep historical JSON/YAML/CSV and caches readable, label incomplete lineage as legacy and never backfill inferred links. Compare old/new in shadow on frozen inputs before opt-in. On drift disable the new route, stop its own pending attempts, restore prior reader/default selection and retain failed artifacts. A revoked authorization stays revoked. Do not roll back over another lane or relax a scientific gate. Reverting a model never relabels its outputs.

## Evidence matrix

Snapshot above. C = inspected code or capability, N = numerical/operational evidence, P = physical validation, U = UI. **Y** means the narrow named check passed, **F** a failed check or demonstrated mismatch, **p** partial, **r** prior record only, **–** not established in this review. UI tests are partial without a live walkthrough. No physical campaign was performed. This crosswalk supersedes no historical closure.

|Item and scope|C|N|P|U|Owner|
|---|---|---|---|---|---|
|R1 common basis|p|p|–|–|M|
|R2 moving geometry|p|–|–|–|P1/V|
|R3 LF screen vs protected system|p|p|–|–|P2/M|
|R4 motor controls|p|r|–|–|V|
|R5 sphere and distance|p|p|–|–|Q|
|R6 convergence|p|F (record)|–|–|V|
|R7 predictive proxy|p|–|–|–|P3/Q|
|R8 realized DSP|p|p|–|–|M/Q|
|R9 precision sentinel|p|r|–|–|V|
|R10 backend identity|p|–|–|–|V|
|R11 real BL tool|Y|–|–|–|V|
|R12 quote helper|Y|Y|–|–|P7|
|R13 compatibility guards|p|p|–|–|M|
|R14 scoped launch authority|F|–|–|–|V|
|R15 catalog load|Y|Y|–|p|P1|
|R16 clearance predicates|Y|p|–|–|P4|
|R17 length mapping|p|r|–|–|P2/V|
|A1 S3 smoke|p|F|–|–|S|
|A2 fitness as promotion|p|F|–|–|Q|
|A3 backend and trace parity|p|–|–|p|P5/V|
|A4 installed evaluator|Y|p|–|–|S|
|A5 independent transfer|p|–|–|–|M|
|A6 complete workflow|p|p|–|p|P6/P7|
|A7 HF and build|p|–|–|–|Q|
|A8 alternate layouts|–|–|–|–|Deferred|
|B1 exact aliases|p|Y|–|p|P1|
|B2 all catalog|p|Y|–|F (cap)|P1/P6|
|B3 dimension admission|F|F|–|–|P2|
|B4 budget coverage|F|F|–|–|P4|
|B5 fingerprint support|p|p|–|–|P3|
|B6 frontier in seed|F|p|–|–|P4|
|B7 spatial promotion|p|F|–|–|Q|
|B8 variable installed box|p|–|–|–|V|
|B9 automatic end to end|p|–|–|–|P7|

## Reproduction

Snapshot digests for the matrix use SHA-256 of compact sorted JSON mapping repository-relative POSIX paths to lowercase file SHA-256, with no trailing newline. They identify live inputs independently of Git.

|Input group|Files|SHA-256|
|---|---:|---|
|Catalog and spec|39|a1523d36a41fb2a32535a07a05d84df2b0d0c35547b3c0b1c4dc232839150a71|
|Selected horn|3|30925d4063b7daeb3c96e74c950e70a9e14abbe2f1c1f9f7eacc2c14bdd577d9|
|Installed replay|98|7c634afae5fe22712b59e8f561dcdeb26ff94f6d788a8a550c6323fb2de14a6e|
|System code and UI|64|1a3cacce6b0742495e981874f46490d3c79d16375ef23ba71059a00bef808159|

Groups cover the driver_ts and driver_geometry YAMLs plus the original example, selected mesh/response/config, non-repeat case.json and fields.npz, and all system Python plus gui/data_hw*.py, gui/static/hw_new.js, gui/jobs.py, tools/bassbox.py and tools/system/gui_system_job.py respectively.

Canonical checkout C:\Users\hunte\Hrns\hornlab-search, interpreter .venv\Scripts\python.exe, imported hornlab_search\__init__.py there. Input report SHA-256 3326e63406f5a34cb67654d062fecc4c29253d0c26e2a52a3588893d6c7c7a4f. Chain log SHA-256 a87c37bef848067b6352f01477c6d96e8fba8a3af010021d0b7a002cc7dde30d. Prior TEMP JSON hash matched 11c96916da0061e88fc9afd7a81c4287689fd50dfd4736feeaf70bfa95dfc2e1. Tests, grid and field replay exited 0. Neither full suite nor native, live browser, BL or new BEM runs are claimed.

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'; $py='.\.venv\Scripts\python.exe';
& $py -m pytest -o addopts="" -q -p no:cacheprovider -m "not native and not gpu and not slow and not crosscheck" tests/system/test_calibration.py tests/system/test_combine.py tests/system/test_clearance.py tests/system/test_dsp_complex.py tests/system/test_verify_evidence_quotes.py tests/system/test_screen_calibration.py tests/system/test_balloon_metrics.py tests/system/test_woofer_seed.py tests/system/test_real_bl_lane.py tests/system/test_horn_assets.py tests/system/test_gui_hw_new.py tests/system/test_gui_hw_screen.py tests/test_gui_hw_lifecycle.py
if ($LASTEXITCODE) {throw "screen regression"}
& $py -m pytest -o addopts="" -q -p no:cacheprovider -m "not native and not gpu and not slow and not crosscheck" tests/system/test_bass_reference.py tests/system/test_assembly_pose.py tests/system/test_stage_plan.py tests/system/test_funnel.py tests/system/placement tests/test_rev6_speaker_fitness.py tests/test_rev6_speaker_score.py tests/test_rev6_speaker_solve.py tests/test_search_outcomes.py
if ($LASTEXITCODE) {throw "integration regression"}
# Original used the TEMP spec from §8.4. Reconstruct in memory for portability.
@'
import yaml,json,os,time,hashlib
from pathlib import Path
from hornlab_search.system import contracts as C,horn_assets as H,woofer_seed as W
p=Path('examples/systems/two_way_80x50_700_research.yaml')
s=C.parse_system_spec_dict(yaml.safe_load(p.read_text(encoding='utf-8-sig').replace('xo_hz_range: [700, 1300]','xo_hz_range: [800, 1100]')))
a=next(x for x in H.inventory_run('runs/20261212T181331Z-screen-fe7b79') if x.asset_id=='70596d3c97ddad4d')
c=W.load_driver_catalog(sorted(x.stem for x in Path('examples/systems/driver_ts').glob('*.yaml')))
for n in (64,245):
 t=time.perf_counter()
 r=W.run_seed_screen(a,c,cabinet=s.cabinet,assembly=s.assembly,target=s.target,xo_range_hz=s.dsp.xo_hz_range,limit_boxes=n,shortlist_size=20)
 elapsed=time.perf_counter()-t
 d=json.loads(r.to_json())
 rows=d['kept_rows']
 print(n,round(elapsed,3),d['study_id'],d['system_objective_version'],d['counts'])
 print('outside,port>1,x<0,drivers,ids_sha256',sum(any(not lo<=i['box']['external_'+k+'_mm']<=hi for k,lo,hi in [('width',340,510),('height',470,850),('depth',260,570)]) for i in rows),sum(i['numeric_axes']['port_velocity_ratio']>1 for i in rows),sum(i['numeric_axes']['excursion_margin_db']<0 for i in rows),len(set(i['driver_id'] for i in rows)),hashlib.sha256(json.dumps(sorted(i['candidate_id'] for i in rows)).encode()).hexdigest())
 print('height',sorted(set(i['box']['external_height_mm'] for i in rows)))
'@ | & $py -
if ($LASTEXITCODE) {throw "grid replay"}
@'
import json,collections,hashlib
from pathlib import Path
from hornlab_search.system import speaker_score as S
counts=collections.Counter()
rows=[]
for f in sorted(Path('docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2').glob('*.json')):
 d=json.loads(f.read_text())
 if d['cohort']=='REPEAT': continue
 q=Path(d['case'])
 if not (q/'fields.npz').exists(): print('missing',q);continue
 r=S.score_case(q)
 st=r.diagnostics['crossover_dips']['status']
 counts[d['cohort'],'FAIL' if st.startswith('FAIL') else st]+=1
 rows.append((abs(r.l_spk-d['l_spk']),st!=d['diagnostics']['crossover_dips']['status']))
print(S.SPEAKER_SCORE_ID,len(rows),counts,'max delta',max(x[0] for x in rows),'status changes',sum(x[1] for x in rows))
assert len(rows)==49 and not any(x or y for x,y in rows)
'@ | & $py -
if ($LASTEXITCODE) {throw "stored score replay"}
```

Selected terminal lines, times dependent on host load. Sorted candidate ID digests check membership only.

```text
221 passed in 3.17s
198 passed, 7 deselected in 97.23s (0:01:37)
64 1.737 ece345fea1d51479 1 {'bl_panel_fit_rejected': 133, 'boxes_considered': 266, 'boxes_rejected': 245, 'candidates_kept': 84, 'drivers_loaded': 19, 'drivers_rejected': 0, 'pareto_front_rows': 76, 'placements_considered': 126, 'placements_rejected': 42, 'shortlist_rows': 20, 'xo_hypotheses': 42, 'xo_rejected': 0}
outside,port>1,x<0,drivers,ids_sha256 84 84 80 6 12e02de12eec52eb3954cc84d17f4c49aef1b7595a57327cb295cc3d681c9c6f
height [371.0, 371.2, 372.0]
245 9.252 363a6ccb5df5f6f8 1 {'bl_panel_fit_rejected': 2438, 'boxes_considered': 3237, 'boxes_rejected': 3041, 'candidates_kept': 784, 'drivers_loaded': 19, 'drivers_rejected': 0, 'pareto_front_rows': 524, 'placements_considered': 1176, 'placements_rejected': 392, 'shortlist_rows': 20, 'xo_hypotheses': 392, 'xo_rejected': 0}
outside,port>1,x<0,drivers,ids_sha256 784 768 692 6 d569e4e450b44cb7bf00c87c67dd7736fdbd765b035095a8f548c7b65df3a08c
height [371.0, 371.2, 372.0]
speaker_l_spk_v2 49 Counter({('EPW8', 'FAIL'): 25, ('EPW6', 'FAIL'): 17, ('EPW6', 'SCREEN_ONLY'): 5, ('EPW8', 'SCREEN_ONLY'): 2}) max delta 0.0 status changes 0
```
