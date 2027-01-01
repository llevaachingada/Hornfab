# Docs index: topic catalog

**A catalog, not a feed.** Add a new document to its topic below, not to the top. Plans and handoffs go in [their register](handoffs/README.md), evidence folders in
[the evidence catalog](evidence/CATALOG.md). For what is true now, open [ACTIVE_STATE](ACTIVE_STATE.md).

## December 2026 work, by topic

**Boundary Lab, the main window**

- [Use the link](guides/BOUNDARY_LAB_LINK.md) - install, use, messages, contract. **CURRENT**
- [Proof, E1 to E31](evidence/boundary_lab_integration_2026-12-25/README.md) and [why it is built this way](handoffs/boundary_lab_integration_2026-12-25/README.md). **REFERENCE**

**Browser app**

- [GUI refresh, 2026-12-24](evidence/gui_refresh_2026-12-24/README.md) - what changed on every page, checks, limits. **CURRENT**
- [Explorer live index](evidence/explorer_live_2026-12-08/README.md) and its [hardening](evidence/explorer_live_2026-12-08/HARDENING_2026-12-09.md); [GUI freeze fix](evidence/gui_freeze_2026-12-08/README.md). **REFERENCE**
- [Project site](index.html), served from `docs/` on `main`.

**Complete speakers**

- [One-surface speaker: run sheet for the PC](handoffs/one_surface_gpu_2026-12-29/README.md) - GPU runs in order, predictions, stop rules. **CURRENT**
- [One-surface speaker: basis](handoffs/one_surface_gpu_2026-12-29/01_BASIS.md) - how horn, woofer guide and cabinet couple, set-up options compared, design rules with sources. **CURRENT**
- [One-surface speaker: tuned bodies](evidence/one_surface_tuning_2026-12-29/README.md) - wall map on the whole front, layouts before and after tuning. **CURRENT**
- [One-surface speaker: next session](handoffs/one_surface_speaker_2026-12-27/06_NEXT_SESSION.md) - research lanes with sources. Replaced by the run sheet.
- [One-surface speaker: report](handoffs/one_surface_speaker_2026-12-27/05_REPORT.md) - why the first six fronts did not blend up and down, spacing against mouth height. First round, corrected on 2026-12-29.
- [One-surface speaker: results](evidence/one_surface_2026-12-27/README.md) - eight shapes, six solved as speakers, woofer waveguide sizes, a Boundary Lab project to open. **CURRENT**
- [One-surface speaker: first plan](handoffs/one_surface_speaker_2026-12-27/03_PLAN.md) - zones, routes, shape test. Stopped, replaced by the next-session handoff.
- [Queue review and speaker results, 2026-12-17](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md) - `wrap051` leads. **CURRENT**
- [Decision record of the reference speaker](evidence/reference_speaker_2026-12-14/DECISION_RECORD.md), [status 2026-12-16](evidence/reference_speaker_2026-12-14/STATUS_2026-12-16_1905.md). **REFERENCE**
- [Component assembly preview](evidence/component_assembly_2026-12-16/README.md) - research only, not for ranking. **REFERENCE**
- [Component library](evidence/component_library_2026-12-14/README.md), [compression driver measurements](research/compression_driver_measurements_2026-12-14/README.md), [woofer measurements](research/woofer_measurements_2026-12-08), [1.4-inch drivers for 700 to 900 Hz](evidence/driver_crossover_2026-12-08/README.md). **REFERENCE**

**Horn shape and high frequencies**

- [Wave first, wall second](evidence/field_first_2026-12-29/README.md) - send the wanted beam back into the horn and read where to push the wall; one solve for any number of handles, [findings and options](evidence/field_first_2026-12-29/FINDINGS.md), [runbook](evidence/field_first_2026-12-29/PLAN.md), [wrapped speaker horn](evidence/field_first_2026-12-29/WRAPPED_HORN.md). First horn confirmed on the GPU, wrapped horn on CPU
- **[Everything in the DSP free](evidence/free_dsp_2026-12-29/README.md)** - best complete two-way: every speaker with its own best crossover. 400 to 600 Hz for all, B1 and the long throat over the 12-inch win. **Read this before ranking horns for a speaker**
- [Null up and down at the crossover](evidence/vertical_null_2026-12-29/README.md) - lobing between horn and woofer: cause, spacing against crossover frequency, new crossover search, W3 solved at 220 and 190 mm
- [Low, wide horn for the 12-inch](handoffs/low_wide_horn_2026-12-29/README.md) - set aside: 350 x 195 mm, 1.4-inch driver, 185 mm spacing, 750 Hz
- [Two-way speaker solve data](evidence/two_way_solves_2026-12-29/README.md) - fields, meshes and shapes of 37 speakers and their horns, wall maps of the tuned ones, checksummed, one command to restore. **Start here to work on the two-way without the owner's PC**
- [SAWMOD Rev 1.03: plan and PC steps](handoffs/sawmod_2026-12-27/README.md), [research](research/typologies/SAWMOD_REV103_2026-12-27.md), [evidence](evidence/sawmod_rev103_2026-12-27/README.md) - JW Sound's current design in HornFab and Boundary Lab. **CURRENT**
- [How SAWMOD, multiple-entry horns (MEH) and Boundary Lab work](handoffs/meh_method_2026-12-27/README.md) - air spaces, ports, coupling, design order, stop signs. **CURRENT**
- [Spline handles on finished horns](evidence/spline_handles_2026-12-26/README.md) - plan, ledger, findings. **CURRENT**
- [Waveshaper and plates, handoff](handoffs/waveshaper_and_plates_2026-12-30/README.md) - a Celestion-type waveguide over a 12-inch: **[two-way baseline, tools and workflow](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md)**, [every assumption with a test](handoffs/waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md), [plan for its two parts](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md), [what MacDonald's dissertation gives us](handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md), [Celestion's 2023 paper](handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md), [the method rebuilt](evidence/macdonald_method_checks_2026-12-30/README.md), [how to verify and continue](handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md), what was tried, reading list. **CURRENT**
- [Lensguide and thin-channel wave shaping](research/typologies/lensguide_1p_2026-12-30/README.md) - why the top octave narrows, what corrugated channels do, what fits us; [checks](evidence/lensguide_checks_2026-12-30/README.md). **CURRENT**
- [Throat resonances](research/THROAT_RESONANCE_2026-12-24.md) - shown in the app, scoring proposed only; [numbers](evidence/throat_resonance_2026-12-24/README.md). **CURRENT**
- [Directional throat expansion](evidence/throat_archive_learning_2026-12-16/README.md) - 2,217 stored horns. **REFERENCE**
- [HF speed lane A](evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md), [lane B](evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md), [HELIOS study](research/HELIOS_SENIOR_STUDY_2026-12-11.md). **REFERENCE**
- [Printable favourites](evidence/printable_horns_2026-12-08/README.md) - STEP and STL. **REFERENCE**
- [Radial variants geometry review](evidence/geom_review_2026-12-12/GEOMETRY_EVIDENCE.md), [signed body sculpting](evidence/fold_study_2026-12-10/README.md). **REFERENCE**

**Goals and scoring**

- [Scoring review for a whole speaker, 2026-12-27](handoffs/one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md) - papers and 32,442 stored horns; proposes limits plus one beam goal. A proposal, not in force. **CURRENT**
- [Home goal, one constant angle](evidence/home_goal_2026-12-08/README.md) and its [brief and rules](evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md). **CURRENT**
- [Product size policy](knowledge/SIZE_POLICY.md). **CURRENT**
- [Loading score experiment](evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md) - not the default. **REFERENCE**
- [Archive rescoring audit](evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md). **REFERENCE**

**Diverse shortlists, Bayesian search, data**

- [QD v2 report](evidence/qd_archive_elites_2026-12-16/V2_REPORT.md) - waits for owner review. **CURRENT**
- [Metric Bayesian search](evidence/metric_bo_restore_2026-12-16/README.md) - held, no GPU release; [admission for v11](evidence/bayes_admission_2026-12-09/README.md). **REFERENCE**
- [Knobs that hit their limits](evidence/parameter_bounds_census_2026-12-16/README.md). **REFERENCE**
- [Hugging Face refresh, 2026-12-24](evidence/HF_UPLOAD_2026-12-24.md). **CURRENT**

**Campaigns**

- [Rev 6.2 state](evidence/campaign_rev6_2026-12-12/STATE_W0.md), [runtime proof](evidence/campaign_rev6_2026-12-12/REV6_RUNTIME_PROOF.md), check-ins in [queue/](evidence/campaign_rev6_2026-12-12/queue). **REFERENCE**
- [Home campaign](evidence/campaign_home_2026-12-11/MANIFEST.md), [its successor](evidence/campaign_home_2026-12-11/SUCCESSOR_MANIFEST_2026-12-11.md), [queue audit](evidence/queue_audit_2026-12-11/SENIOR_PLAN_2026-12-11.md), [close-out](evidence/closeout_2026-12-10/). Finished. **HISTORICAL**

## Start

- [START_HERE.md](START_HERE.md) — task, then the first file to open. **CURRENT**
- [ACTIVE_STATE.md](ACTIVE_STATE.md) - one page: what is true now, what waits for the owner. **CURRENT**
- [../AGENTS.md](../AGENTS.md) — binding rules for every agent, precedence and routing. **CURRENT**
- [../CONTRIBUTING.md](../CONTRIBUTING.md) — commit and PR rules. **CURRENT**
- [CODE_MAP.md](CODE_MAP.md) — module and config-folder map. **CURRENT**
- [CONTINUITY.md](CONTINUITY.md) — living log, newest entry first (read the first 60–80 lines only). **CURRENT**
- [ISSUES.md](ISSUES.md) — open work, newest first (read the first 60–80 lines only). **CURRENT**
- [NEXT_DEV_PRIORITIES.md](NEXT_DEV_PRIORITIES.md) - backlog: wanted, not running. **CURRENT**
- [../NOTES_FOR_SENIOR.md](../NOTES_FOR_SENIOR.md) — append-only senior notes (read the last 60 lines only). **CURRENT**

## Acoustic knowledge

- [knowledge/README.md](knowledge/README.md) — canonical navigation and applicability guidance for acoustic, geometry, scoring and optimization decisions. **CURRENT**
- [knowledge/ADJOINT_METHOD.md](knowledge/ADJOINT_METHOD.md) - adjoint shape optimization ("send the wave back"): decision tree against search and handles, math, rules, limits, sources. **CURRENT**, scratch code
- [knowledge/typologies/handle_lines_guide.md](knowledge/typologies/handle_lines_guide.md) - how many lines a horn needs for shape handles and at which angles, for every symmetry; calculator `tools/handle_lines.py`. **PROVISIONAL**
- [knowledge/typologies/throat_constriction.md](knowledge/typologies/throat_constriction.md) - how to build a true throat constriction, known wrong builds, evidence so far. **PROVISIONAL**
- [knowledge/typologies/wide_horn_design_rules.md](knowledge/typologies/wide_horn_design_rules.md) - wide 80 x 50-60 horns: rules learned from 755 solved horns and Keele. **PROVISIONAL**
- [knowledge/typologies/lean_parameters.md](knowledge/typologies/lean_parameters.md) - which knobs matter for wide R-OSSE horns, from 1,873 solves, and the ten-knob formula. **PROVISIONAL**
- [knowledge/GEOMETRY_LOG.md](knowledge/GEOMETRY_LOG.md) - running log of horn shape choices and results; every geometry agent reads and adds to it. **CURRENT**
- [knowledge/SOURCES.md](knowledge/SOURCES.md) — source catalog. **CURRENT**
- [knowledge/sources.yaml](knowledge/sources.yaml) - source metadata. **CURRENT**
- [knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md](knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md) - research-basis schema freeze: work records, claims, concepts, routes, retrieval CLI. **CURRENT**
- [knowledge/vocabulary.yaml](knowledge/vocabulary.yaml) - concept vocabulary: aliases, provenance and forbidden equivalences. **CURRENT**
- [knowledge/metrics.yaml](knowledge/metrics.yaml) - metric identity map (code symbol, objective versions, role, failure mode; linkage only). **CURRENT**
- [knowledge/research_routes.yaml](knowledge/research_routes.yaml) - applicability routes: required/contrary sources, code anchors, uncovered gaps. **CURRENT**
- [knowledge/claims/KH-001_keele_mouth_heuristic.md](knowledge/claims/KH-001_keele_mouth_heuristic.md) — Keele mouth sizing is not universal. **CURRENT**
- [knowledge/contracts/README.md](knowledge/contracts/README.md) — scientific construction contracts (WP-K0 drafts, 2026-11-18). **REFERENCE**
- [knowledge/THROAT_HV_CONTROL_AUDIT_2026-11-18.md](knowledge/THROAT_HV_CONTROL_AUDIT_2026-11-18.md) — throat-region H/V control audit (read-only), 2026-11-18. **REFERENCE**
- [knowledge/AGENT_BENCHMARK_SPEC_2026-11-18.md](knowledge/AGENT_BENCHMARK_SPEC_2026-11-18.md) — agent science benchmark: specification (WP-K1, draft 2026-11-18). **REFERENCE**
- [knowledge/AGENT_SMOKE_SET_2026-12-02.md](knowledge/AGENT_SMOKE_SET_2026-12-02.md) — nine independently authored specialist-dispatch smoke cases; authored, not run. **REFERENCE**
- [tests/fixtures/runs_minimal/README.md](../tests/fixtures/runs_minimal/README.md) — hash-locked minimal `runs/` fixture bundle (100 files, 21.77 MiB) for offline tests and fresh clones; root `conftest.py` installs it only when absent. **CURRENT**
- [tests/agent_bench/research_blind_v1.README.md](../tests/agent_bench/research_blind_v1.README.md) — blind retrieval benchmark v1 protocol, frozen key; run once 2026-12-02 and FAILED the predeclared recall floor, pilot burned — never re-run v1 as blind. **REFERENCE**
- [handoffs/research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md](handoffs/research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md) — Phase 3 implementation, exact validation and the negative blind result, with independent-review disposition. **CURRENT**
- [research/source_acquisition_2026-12-01/SOURCE_ACQUISITION.md](research/source_acquisition_2026-12-01/SOURCE_ACQUISITION.md) — legally acquired primary sources: hashes, rights, access level and reviewed scope. **CURRENT**
- [knowledge/derived/DERIVED_CORRECTIONS.yaml](knowledge/derived/DERIVED_CORRECTIONS.yaml) — label corrections derived from immutable artifacts (`min_re_z_from_900` floor 880 Hz, realised 896.28 Hz). **CURRENT**
- [knowledge/imported/HornFab_Research_Knowledge_Base_2026-11-16.md](knowledge/imported/HornFab_Research_Knowledge_Base_2026-11-16.md) — HornFab: consolidated horn research and source library (imported verbatim). **REFERENCE**
- [knowledge/templates/typology.md](knowledge/templates/typology.md) — family-card template. **REFERENCE**
- [knowledge/templates/claim.md](knowledge/templates/claim.md) — claim template. **REFERENCE**

## Scoring & briefs

- [knowledge/SCORING_REFERENCE.md](knowledge/SCORING_REFERENCE.md) — scoring reference (objective v1–v11). **CURRENT**
- [Research: scoring, objectives and acoustic truth](research/README.md#scoring-objectives-and-acoustic-truth) — scoring, objectives and acoustic truth. **CURRENT**
- [TOOLS: re-score and replay](TOOLS.md#re-score-and-replay) — re-score and replay stored designs without a solver. **CURRENT**
- [TOOLS: check a config or shape](TOOLS.md#check-a-config-or-shape) — check a config or shape before spending GPU time. **CURRENT**

## Families

- [knowledge/FAMILY_MAP.md](knowledge/FAMILY_MAP.md): every horn type in the code, its card, its source and the steps to change it. **CURRENT**
- [knowledge/FAMILY_LAWS.md](knowledge/FAMILY_LAWS.md) — FAMILY_LAWS — joint validity laws across generator families. **CURRENT**
- [biradial.md](knowledge/typologies/biradial.md) — Biradial. **REFERENCE**
 - [BIRADIAL_IDENTITY_2026-12-12.md](knowledge/typologies/BIRADIAL_IDENTITY_2026-12-12.md) - Biradial identity register: construction test, approved aliases, rejected claims. **CURRENT**
- [cd_backbone.md](knowledge/typologies/cd_backbone.md) — CD wall-angle backbone (returned-lip hybrids). **CURRENT**
- [classical.md](knowledge/typologies/classical.md) — Classical profiles: conical, exponential, tractrix. **REFERENCE**
- [experimental_morphs.md](knowledge/typologies/experimental_morphs.md) — Experimental morphs and reconstructions. **REFERENCE**
- [favl_canonical.md](knowledge/typologies/favl_canonical.md) — favL / `osse_rollback` (FAV-001 canonical). **CURRENT**
- [klangfilm_lame.md](knowledge/typologies/klangfilm_lame.md) — Klangfilm–Lamé. **CURRENT**
- [lecleach_iwata.md](knowledge/typologies/lecleach_iwata.md) — Le Cléac'h / JMLC and Iwata: provisional family note. **REFERENCE**
- [woofer_waveguide.md](knowledge/typologies/woofer_waveguide.md) - Waveguide round a 10-15 inch woofer: sizes, rules, traps. With [raw research](research/typologies/WOOFER_WAVEGUIDE_RESEARCH_2026-12-27.md). **PROVISIONAL**
- [meh.md](knowledge/typologies/meh.md) — Multiple-entry horns (MEH). **REFERENCE**
- [multicell.md](knowledge/typologies/multicell.md) — Multicell. **REFERENCE**
- [osse_ath.md](knowledge/typologies/osse_ath.md) — OS-SE / ATH. **REFERENCE**
- [rim_beak.md](knowledge/typologies/rim_beak.md) — Rim beak (freestanding mouth). **CURRENT**
- [rolled.md](knowledge/typologies/rolled.md) — Rolled family (rolled rectangle / Crowe-section relief). **CURRENT**
- [salmon.md](knowledge/typologies/salmon.md) — Salmon / hyperbolic expansion. **REFERENCE**
- [sculpted_rosse_crowe.md](knowledge/typologies/sculpted_rosse_crowe.md) — Sculpted R-OSSE meridians / Crowe-inspired sections. **CURRENT**
- [throat_sculpt.md](knowledge/typologies/throat_sculpt.md) — Throat sculpt (directional throat constriction / angular slot). **REFERENCE**
- [directional_sculpt_rx.md](knowledge/typologies/directional_sculpt_rx.md) — RX-style free-standing directional sculpt (per-azimuth R-OSSE laws, outward V relief, rounded return): construction, matched screens, mesh convergence, 4–12 kHz sweep, lessons for HF throat sculpts. **REFERENCE**
- [Sculpted R-OSSE OS-SE termination term research](research/typologies/SCULPTED_ROSSE_OSSE_TERM_RESEARCH_2026-12-11.md) — Rev 5.5 prepared composition (v2p body + per-plane OS-SE rollout term): source table, construction math, checkable prototype properties, registration plan. **PREPARED (not registered)**
- [BLD-landscape parents (T1)](evidence/directional_sculpt_bld_landscape_2026-11-29/README.md) — L0–L4 BLD parent bank + authority report (L0 = R4_entry byte-identical; coupled constriction–coverage law is the missing element). **CURRENT**
- [Throat wave 1](evidence/directional_sculpt_throat_bank_2026-11-29_wave1/README.md) — 8 variants: all V-channel arms carry the 8482 Hz neck node (fail G1,G3,G4,G5); `H_only_r10p5` node-free, fails only G3 by 0.1°; 0 CANDIDATE. **CURRENT**
- [Directional parent baselines](../examples/typologies/directional_parents_2026-11-29/parents.yaml) — P1 E6_replay / P5 RX10c / P6 RX28_E6 parent baseline bank (multi-parent infra, `tests/test_directional_multiparent.py`). **CURRENT**
- [Directional-throat BO readiness](evidence/directional_throat_bo_readiness_2026-11-29/README.md) — CMA→BO intake gates on saved rows; blockers B1 (config-scoped cohort) + B2 (no family pool sampler), minimal fixes proposed. **CURRENT**
- [16 kHz tier proposal](plan/HF16K_TIER_PROPOSAL_2026-11-29.md) — owner decision: DOF cap, solve identity and the 8–16 kHz 1/12-octave list for a half-model 16 kHz tier; CPU mesh table incl. refusals (`scratch/hf16k_tier_2026-11-29/`). **CURRENT**

## Search & BO

- [TOOLS: plan a search](TOOLS.md#plan-a-search) — plan a search, check headroom and run CMA-ES. **CURRENT**
- [TOOLS: BO identity, encoding and metric-BO](TOOLS.md#bo-identity-encoding-and-metric-bo) — BO identity, encoding and metric-BO. **CURRENT**
- [Research: search math, optimizers and refusals](research/README.md#search-math-optimizers-and-refusals) — search math, optimizers and refusals. **CURRENT**
- [Research: BO studies and the BoTorch GUI](research/README.md#bo-studies-and-the-botorch-gui) — BO studies and the BoTorch GUI. **CURRENT**
- [.claude/skills/hornlab-search-economy/SKILL.md](../.claude/skills/hornlab-search-economy/SKILL.md) — prove a run has somewhere to go before spending GPU time; BO identity and snapped starts. **CURRENT**
- [.claude/skills/hornlab-generator-family/SKILL.md](../.claude/skills/hornlab-generator-family/SKILL.md) — generator identity: implementation digest, new-module registration, CRLF byte edits. **CURRENT**

## Nights/GPU

- [queue/README.md](queue/README.md) — nights and the queue directory: live vs committed copies, splice, operating rules. **CURRENT**
- [TOOLS: queue and monitor a night](TOOLS.md#queue-and-monitor-a-night) — queue and monitor a night. **CURRENT**
- [Evidence: campaigns, nights and artifacts](evidence/CATALOG.md#campaigns-nights-and-artifacts) — campaigns, nights and artifacts. **CURRENT**
- [.claude/skills/hornlab-night-queue/SKILL.md](../.claude/skills/hornlab-night-queue/SKILL.md) — unattended GPU solve queues: watchdog keys, exit 75, live-night splice. **CURRENT**
- [.claude/skills/hornlab-gpu-job/SKILL.md](../.claude/skills/hornlab-gpu-job/SKILL.md) — single GPU job mechanics: hygiene, log capture, verified shutdown. **CURRENT**

## Agent routing & specialist skills

Project-scoped specialists live in `.opencode/oh-my-opencode-slim.json` (`horn-acoustics`,
`horn-geometry`, `horn-optimization`, `horn-systems`, `horn-research`, `horn-verifier`); the installed
plugin's `doctor` must exit 0 or the whole project layer is ignored.

- [.claude/skills/hornlab-research-routing/SKILL.md](../.claude/skills/hornlab-research-routing/SKILL.md) — task-triggered grounding: canonical IDs, routes, claims, contrary evidence; retrieval is advisory. **CURRENT**
- [.claude/skills/hornlab-acoustic-integrity/SKILL.md](../.claude/skills/hornlab-acoustic-integrity/SKILL.md) — source/units/mesh/sampling/censoring integrity before trusting a number. **CURRENT**
- [.claude/skills/hornlab-system-integration/SKILL.md](../.claude/skills/hornlab-system-integration/SKILL.md) — driver/cabinet/crossover/phase and installed-vs-isolated system claims. **CURRENT**
- [.claude/skills/hornlab-archive-selection/SKILL.md](../.claude/skills/hornlab-archive-selection/SKILL.md) — archive ranking, identity/digests and cross-version refusal. **CURRENT**
- [.claude/skills/hornlab-test-targeting/SKILL.md](../.claude/skills/hornlab-test-targeting/SKILL.md) — focused changed-path tests, category markers, no weakened gates. **CURRENT**

## Tools

- [TOOLS.md](TOOLS.md) — tools — a task-first catalog of every live entry point. **CURRENT**
- [TOOLS: check a config or shape](TOOLS.md#check-a-config-or-shape) — check a config or shape. **CURRENT**
- [TOOLS: analyse a cohort](TOOLS.md#analyse-a-cohort) — analyse a cohort: knob effects, sensitivity, convergence. **CURRENT**
- [TOOLS: verify and compare](TOOLS.md#verify-and-compare) — verify and compare. **CURRENT**
- [TOOLS: render and report](TOOLS.md#render-and-report) — render and report. **CURRENT**
- [TOOLS: data and archive](TOOLS.md#data-and-archive) — data and archive exports. **CURRENT**
- [TOOLS: historical tools](TOOLS.md#historical-tools) — dead and one-off tools kept for provenance. **HISTORICAL**

## Evidence by family

- HF16K (2026-12-01): [Track B screen 1](evidence/hf16k_trackb_screen_2026-12-01/README.md) (aperture law; 9.5-12 kHz waist event), [Track B CPU map](evidence/hf16k_trackb_feasibility_2026-12-01/README.md), [V5gd / constant-z revisit](evidence/hf16k_section_diag_law_2026-12-01/README.md), [entry sign test](evidence/hf16k_entry_2026-12-01/README.md), [source bracket WP2a](evidence/hf16k_src_2026-12-01/README.md), [Track A V-entry](evidence/hf16k_trackA_2026-12-01/README.md), [Track C lead](evidence/hf16k_trackC_2026-12-01/README.md), [Track D entry tangent (closed)](evidence/hf16k_trackD_2026-12-01/README.md), [symmetry-plane mesh failures](evidence/hf16k_symplane_mesh_2026-12-01/README.md), [full-band dense midband/loading check](evidence/hf16k_fb_dense_2026-12-01/README.md), [WP0 bracket replay + identity audit](evidence/hf16k_wp0_bracket_2026-12-01/README.md), [WP1 loading consequences](evidence/hf16k_wp1_loading_2026-12-01/README.md), [WP2 v4 kernel + policies](evidence/hf16k_wp2_v4_kernel_2026-12-01/README.md), [WP3 bounded solves](evidence/hf16k_wp3_v4_2026-12-01/README.md), [WP4 radial modal basis](evidence/hf16k_wp4_radial_basis_2026-12-02/README.md). **CURRENT**

- [evidence/CATALOG.md](evidence/CATALOG.md) — one line per evidence folder, evidence document and committed queue copy. **CURRENT**
- [Horn + woofer research-mode workflow](evidence/horn_woofer_system_2026-11-30/README.md) — historical v1 record (calibration adapter, two staged assembly packets, crossover study); headline is the null-masked diagnostic and is corrected in [the closeout](handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md). **SUPERSEDED** (interface freeze: [2026-11-30](handoffs/HORN_WOOFER_INTERFACE_FREEZE_2026-11-30.md)).
- [HornFab native GUI redesign](evidence/hw_native_gui_redesign_2026-12-02/README.md) — G1 cabinet-bbox fix + regression, mesh role groups, complex polar payload, native role 3D, locked task-mode request builder; browser workflow evidence. **CURRENT**
- [HW Directivity first paint](evidence/hw_directivity_fix_2026-12-03/README.md) — study-row stamp cache, shared BL parse, parallel polar fetches; 5.5-6.1 s -> 1.15 s warm, 30/30 browser combinations, 0 new full-suite failing ids. **CURRENT**
- [Acoustic integrity: throat loading and driver coupling](evidence/throat_loading_coupling_2026-11-27/README.md) — WP0–WP4 + WP6 R0 evidence, 2026-11-27. **CURRENT**
- [CD backbone](evidence/CATALOG.md#cd-backbone) — CD backbone. **CURRENT**
- [Coverage, constancy and room fit](evidence/CATALOG.md#coverage-constancy-and-room-fit) — Coverage, constancy and room fit. **CURRENT**
- [Compact 400, favL and size policy](evidence/CATALOG.md#compact-400-favl-and-size-policy) — Compact 400, favL and size policy. **CURRENT**
- [BO studies and GUI](evidence/CATALOG.md#bo-studies-and-gui) — BO studies and GUI. **CURRENT**
- [Rolled and Klangfilm-Lame families](evidence/CATALOG.md#rolled-and-klangfilm-lame-families) — Rolled and Klangfilm-Lame families. **CURRENT**
- [Sculpted / R-OSSE, ripple and HF](evidence/CATALOG.md#sculpted--rosse-ripple-and-hf) — Sculpted / R-OSSE, ripple and HF. **CURRENT**
- [System, mounting, measurement and MEH](evidence/CATALOG.md#system-mounting-measurement-and-meh) — System, mounting, measurement and MEH. **CURRENT**
- [Mesh, frequency and termination policy](evidence/CATALOG.md#mesh-frequency-and-termination-policy) — Mesh, frequency and termination policy. **CURRENT**
- [Scoring and objective versions](evidence/CATALOG.md#scoring-and-objective-versions) — Scoring and objective versions. **CURRENT**
- [Search, cohorts and verification](evidence/CATALOG.md#search-cohorts-and-verification) — Search, cohorts and verification. **CURRENT**
- [Typologies and geometry authority](evidence/CATALOG.md#typologies-and-geometry-authority) — Typologies and geometry authority. **CURRENT**
- [Crowe typology and geometry truth](evidence/CATALOG.md#crowe-typology-and-geometry-truth) — Crowe typology and geometry truth. **CURRENT**
- [Solver, compute and benchmarking](evidence/CATALOG.md#solver-compute-and-benchmarking) — Solver, compute and benchmarking. **CURRENT**
- [Committed queue configs](evidence/CATALOG.md#committed-queue-configs) — Committed queue configs. **CURRENT**

## Research by topic

- [research/README.md](research/README.md) — research by topic: current dossier first, superseded and negative results after. **CURRENT**
- [Scoring, objectives and acoustic truth](research/README.md#scoring-objectives-and-acoustic-truth) — Scoring, objectives and acoustic truth. **CURRENT**
- [Search math, optimizers and refusals](research/README.md#search-math-optimizers-and-refusals) — Search math, optimizers and refusals. **CURRENT**
- [BO studies and the BoTorch GUI](research/README.md#bo-studies-and-the-botorch-gui) — BO studies and the BoTorch GUI. **CURRENT**
- [Data, GA and compute allocation](research/README.md#data-ga-and-compute-allocation) — Data, GA and compute allocation. **CURRENT**
- [Queue planning, campaigns and evidence indexes](research/README.md#queue-planning-campaigns-and-evidence-indexes) — Queue planning, campaigns and evidence indexes. **CURRENT**
- [Typologies, geometry and published seeds](research/README.md#typologies-geometry-and-published-seeds) — Typologies, geometry and published seeds. **CURRENT**
- [Drivers and source modelling](research/README.md#drivers-and-source-modelling) — Drivers and source modelling. **CURRENT**
- [Solver, compute and test suite](research/README.md#solver-compute-and-test-suite) — Solver, compute and test suite. **CURRENT**
- [Acoustic physics, room and system](research/README.md#acoustic-physics-room-and-system) — Acoustic physics, room and system. **CURRENT**
- [Integration and research indexes](research/README.md#integration-and-research-indexes) — Integration and research indexes. **CURRENT**
- [research_view_2026-11-27/README.md](research/research_view_2026-11-27/README.md) — M1 read-only research snapshot (frozen manifest, cohort inventory, score attribution, findings); ADR + handback. **CURRENT**

## Guides

- [AGENT_BOOTSTRAP_CONTAINER.md](guides/AGENT_BOOTSTRAP_CONTAINER.md) — Agent bootstrap for the `Hrns` umbrella workspace. **CURRENT**
- [BAYESIAN_STUDIES_RUNBOOK.md](guides/BAYESIAN_STUDIES_RUNBOOK.md) — Bayesian design studies. **CURRENT**
- [BETA_QUICKSTART.md](guides/BETA_QUICKSTART.md) — Beta quickstart: from a target to a printable horn. **REFERENCE**
- [BOUNDARY_LAB_LINK.md](guides/BOUNDARY_LAB_LINK.md) - Work in Boundary Lab with HornFab inside it: horns, types, goals, whole speakers, last night's best. Install, use, messages, contract (2026-12-25). **CURRENT**
- [BRIEF_AND_SCORING_GUIDE_2026-10-25.md](guides/BRIEF_AND_SCORING_GUIDE_2026-10-25.md) — Brief and scoring guide — the S1a driver pass (2026-10-25). **REFERENCE**
- [CLOUD_GPU_RUNBOOK.md](guides/CLOUD_GPU_RUNBOOK.md) — Cloud GPU runbook (RunPod-first). **CURRENT**
- [COLLABORATOR_PULL_RUNBOOK_2026-11-02.md](guides/COLLABORATOR_PULL_RUNBOOK_2026-11-02.md) — Runbook: pull the campaign solves (agent-executable, 2026-11-02). **CURRENT**
- [HF_UPLOAD_2026-12-24.md](evidence/HF_UPLOAD_2026-12-24.md) - HF dataset refresh record: 20 shards / 37.2 GB (text, solve, dataset, new systems group), root + labs trees verified sha256-identical to `stage_hashes_20261224.json`; collaborator pull commands and operational lessons. **CURRENT**
- [DRIVER_MODEL.md](guides/DRIVER_MODEL.md) — Horn loudness and the compression-driver model (P12, 2026-10-27). **CURRENT**
- [FORKS.md](guides/FORKS.md) — Forks of Magnus's packages: how we change the solver or mesher. **CURRENT**

## Plans and handoffs

- [handoffs/README.md](handoffs/README.md) - **every plan and handoff with its status**: live, rule, reference, advice, replaced or done. **CURRENT**

## GUI

- [TOOLS: render and report](TOOLS.md#render-and-report) — render and report, including `hornlab-search gui`. **CURRENT**
- [Evidence: BO studies and GUI](evidence/CATALOG.md#bo-studies-and-gui) — BO studies and GUI. **CURRENT**
- [CODE_MAP.md](CODE_MAP.md) — module map, including the GUI and system UI modules. **CURRENT**

## Data/archive

- [top_designs/README.md](top_designs/README.md) — top GPU-solved designs, by typology and score set. **CURRENT**
- [system_data/README.md](system_data/README.md) — system data export (HORN + VENTED-WOOFER). **CURRENT**
- [history/manifest.json](history/manifest.json) — rotation manifest: archived CONTINUITY/ISSUES sources, entry counts and sha256. **CURRENT**
- [archive/2026-12/ARCHIVE_MANIFEST.md](archive/2026-12/ARCHIVE_MANIFEST.md) — 2026-12 bulk-data/cache archive manifest (bytes + SHA-256; files retained locally, targeted ignores). **REFERENCE**
- [Evidence: infrastructure, provenance and releases](evidence/CATALOG.md#infrastructure-provenance-and-releases) — infrastructure, provenance and releases. **CURRENT**



## Historical

- [history/README.md](history/README.md) - how to read the archived logs. **HISTORICAL**
- [NEXT_DEV_PRIORITIES through 2026-12-08](history/NEXT_DEV_PRIORITIES_through_2026-12-08.md), [ACTIVE_STATE December 2026](history/ACTIVE_STATE_2026-12-11_2026-12-26.md), [CONTINUITY 2026-12-01 to 12-15](history/CONTINUITY_2026-12-01_2026-12-15.md), [ISSUES 2026-12-01 to 12-15](history/ISSUES_2026-12-01_2026-12-15.md), [the old top of this index](history/INDEX_feed_2026-11-26_2026-12-26.md). **HISTORICAL**

- [history/INDEX_feed_through_2026-11-25.md](history/INDEX_feed_through_2026-11-25.md) — Docs index (the pre-rewrite newest-first feed, copied verbatim). **HISTORICAL**
- [CONTINUITY_2026-10-12_2026-10-22.md](history/CONTINUITY_2026-10-12_2026-10-22.md) — CONTINUITY 2026-10-12 to 2026-10-22. **HISTORICAL**
- [CONTINUITY_2026-10-23_2026-10-31.md](history/CONTINUITY_2026-10-23_2026-10-31.md) — CONTINUITY 2026-10-23 to 2026-10-31. **HISTORICAL**
- [ISSUES_closed.md](history/ISSUES_closed.md) — Closed GitHub issues (#1-#11). **HISTORICAL**
- [NOTES_FOR_SENIOR_resolved.md](history/NOTES_FOR_SENIOR_resolved.md) — NOTES FOR SENIOR - resolved blocks. **HISTORICAL**
- [AGENTS_historical_2026-11.md](history/AGENTS_historical_2026-11.md) — AGENTS / CLAUDE historical material (moved 2026-11-25). **HISTORICAL**
- [ACTIVE_STATE_history_2026-11.md](history/ACTIVE_STATE_history_2026-11.md) — ACTIVE_STATE — current pointer. **HISTORICAL**

**Archive 2026-10** — superseded plans, handoffs and reports (23 files).

- [BETA_SESSION_PLAN.md](archive/2026-10/BETA_SESSION_PLAN.md) — Beta session plan (2026-10-23, refreshed for the GUI). **HISTORICAL**
- [BL_LEARNINGS_IMPLEMENTATION.md](archive/2026-10/BL_LEARNINGS_IMPLEMENTATION.md) — Learning from Boundary Lab 0.5.0: implemented items and plan for the rest. **HISTORICAL**
- [BOUNDARY_LAB_0.5_RESEARCH.md](archive/2026-10/BOUNDARY_LAB_0.5_RESEARCH.md) — Boundary Lab 0.5.0: research findings for hornlab-search. **REFERENCE**
- [BOUNDARY_LAB_INTEGRATION_PLAN.md](archive/2026-10/BOUNDARY_LAB_INTEGRATION_PLAN.md) — Boundary Lab 0.5.0 integration plan for hornlab-search. **REFERENCE**
- [CLOUD_GPU_REPORT.md](archive/2026-10/CLOUD_GPU_REPORT.md) — Cloud GPU rental for hornlab-search: research and analysis. **REFERENCE**
- [CONE_SOURCE_MODEL_PLAN_2026-10-29.md](archive/2026-10/CONE_SOURCE_MODEL_PLAN_2026-10-29.md) — Cone source model plan — non-uniform cone velocity for the `cone_plughorn` mid. **HISTORICAL**
- [DATA_CONSOLIDATION_PLAN_2026-10-29.md](archive/2026-10/DATA_CONSOLIDATION_PLAN_2026-10-29.md) — Data consolidation plan — 2026-10-29. **HISTORICAL**
- [DATA_CONSOLIDATION_RESULT_2026-10-30.md](archive/2026-10/DATA_CONSOLIDATION_RESULT_2026-10-30.md) — Data consolidation — result, 2026-10-30. **HISTORICAL**
- [GUI_CONTRAST_PLAN.md](archive/2026-10/GUI_CONTRAST_PLAN.md) — GUI contrast & form-visibility plan (proposed, 2026-10-24). **HISTORICAL**
- [GUI_INTEGRATION_PLAN_2026-10-25.md](archive/2026-10/GUI_INTEGRATION_PLAN_2026-10-25.md) — GUI integration plan — planning pass (proposed, 2026-10-25). **HISTORICAL**
- [GUI_PLAN.md](archive/2026-10/GUI_PLAN.md) — Local web GUI for hornlab-search (plan, 2026-10-23). **HISTORICAL**
- [HANDOFF_BETA.md](archive/2026-10/HANDOFF_BETA.md) — HANDOFF: hornlab-search beta-readiness pass. **HISTORICAL**
- [HANDOFF_BRIEF_DESIGN_2026-10-24.md](archive/2026-10/HANDOFF_BRIEF_DESIGN_2026-10-24.md) — HANDOFF — Brief design & baseline-settings pass (owner goals → real briefs). **HISTORICAL**
- [HANDOFF_COLLABORATOR_2026-10-27.md](archive/2026-10/HANDOFF_COLLABORATOR_2026-10-27.md) — Handoff for the collaborator: pulling the repo and finding the optimization data. **SUPERSEDED**
- [HANDOFF_NEXT_RUNS_2026-10-30.md](archive/2026-10/HANDOFF_NEXT_RUNS_2026-10-30.md) — Handoff: next runs after the 2026-10-30 coverage atlas. **SUPERSEDED**
- [HIGH_FREQUENCY_OPTIONS.md](archive/2026-10/HIGH_FREQUENCY_OPTIONS.md) — Reaching 12 kHz on the 8 GB card: options and evidence. **REFERENCE**
- [IMPLEMENTATION_PLAN_2026-10-27.md](archive/2026-10/IMPLEMENTATION_PLAN_2026-10-27.md) — Implementation plan, 2026-10-27: after the campaign smoke night. **HISTORICAL**
- [SENIOR_ARCHITECTURE_REPORT_2026-10-22.md](archive/2026-10/SENIOR_ARCHITECTURE_REPORT_2026-10-22.md) — Senior architecture report, 2026-10-22: where hornlab-search sits, and what to do next. **HISTORICAL**
- [SENIOR_REVIEW_2026-10-14.md](archive/2026-10/SENIOR_REVIEW_2026-10-14.md) — Senior review, 2026-10-14: PR #12 (`claude/wave-3-implementation-review-2dk4qe`). **HISTORICAL**
- [SOLVE_CAMPAIGN_PLAN_2026-10-26.md](archive/2026-10/SOLVE_CAMPAIGN_PLAN_2026-10-26.md) — Solve campaign plan v2 — 2026-10-26 (hardened rewrite). **HISTORICAL**
- [SWARM_PLAN_2026-10-30.md](archive/2026-10/SWARM_PLAN_2026-10-30.md) — Swarm implementation plan — 2026-10-30 (runs while night `n2_gapfill_2026-10-30` is live). **HISTORICAL**
- [TYPOLOGY_BASELINE_SETTINGS_2026-10-25.md](archive/2026-10/TYPOLOGY_BASELINE_SETTINGS_2026-10-25.md) — Per-typology baseline settings (Phase D) — 2026-10-25. **REFERENCE**
- [TYPOLOGY_PLAN.md](archive/2026-10/TYPOLOGY_PLAN.md) — Typology plan v2: classical horns, Magnus's families, hybrids, and family selection. **HISTORICAL**

**Archive 2026-11** — superseded plans, handoffs and reports (13 files).

- [AGENT_ORCHESTRATION_REVIEW_2026-11-16.md](archive/2026-11/AGENT_ORCHESTRATION_REVIEW_2026-11-16.md) — Hornlab/HornFab — Agent Orchestration Performance Review. **HISTORICAL**
- [GUI_HANDOFF_2026-11-12.md](archive/2026-11/GUI_HANDOFF_2026-11-12.md) — GUI verify-view + UX pass: handoff (2026-11-12, 16:00 EST). **HISTORICAL**
- [GUI_UX_PASS_2026-11-14.md](archive/2026-11/GUI_UX_PASS_2026-11-14.md) — GUI / data-viz pass — 2026-11-14. **HISTORICAL**
- [GUI_VERIFY_ACCEPTANCE_2026-11-12.md](archive/2026-11/GUI_VERIFY_ACCEPTANCE_2026-11-12.md) — GUI verify-view + UX pass — live acceptance (2026-11-12). **HISTORICAL**
- [GUI_VERIFY_VIEW_PLAN_2026-11-12.md](archive/2026-11/GUI_VERIFY_VIEW_PLAN_2026-11-12.md) — GUI verify view + whole-GUI UX hardening — implementation plan (2026-11-12, v2). **HISTORICAL**
- [HANDOFF_ANALYSIS_PAGE_2026-11-12.md](archive/2026-11/HANDOFF_ANALYSIS_PAGE_2026-11-12.md) — Work order — make the GUI Analysis page a real visual report (2026-11-12). **HISTORICAL**
- [HANDOFF_S8_S7_GUI_2026-11-13.md](archive/2026-11/HANDOFF_S8_S7_GUI_2026-11-13.md) — Handoff — GUI architecture and planning for the S8 discovery and S7 surrogate-validation tools (2026-11-13). **HISTORICAL**
- [HORNFAB_SENIOR_DECISION_2026-11-19.md](archive/2026-11/HORNFAB_SENIOR_DECISION_2026-11-19.md) — HornFab — Senior Engineering Decision and Next-Stage Plan. **REFERENCE**
- [IMPLEMENTATION_PLAN_2026-11-12_DAY.md](archive/2026-11/IMPLEMENTATION_PLAN_2026-11-12_DAY.md) — Implementation plan, 2026-11-12 day: hardening and search improvements while the GPU + CPU lanes run. **HISTORICAL**
- [LOCAL_AGENT_PROMPT_2026-11-18.md](archive/2026-11/LOCAL_AGENT_PROMPT_2026-11-18.md) — LOCAL AGENT PROMPT — finish the Fable plan (written by the cloud senior, 2026-11-18). **HISTORICAL**
- [LOG_ARCHIVAL_PROPOSAL_2026-11-17.md](archive/2026-11/LOG_ARCHIVAL_PROPOSAL_2026-11-17.md) — Proposal — bounded living logs (rotation + manifest). **REFERENCE**
- [OPENCODE_HANDOFF_2026-11-12.md](archive/2026-11/OPENCODE_HANDOFF_2026-11-12.md) — OpenCode orchestrator handoff, night of 2026-11-12. **HISTORICAL**
- [SENIOR_PLAN_2026-11-12.md](archive/2026-11/SENIOR_PLAN_2026-11-12.md) — Senior plan, 2026-11-12: one main, one truth, then speed and the GUI. **HISTORICAL**

- [archive/2026-11-14/README.md](archive/2026-11-14/README.md) — batch not moved; these files now live under docs/guides, docs/handoffs, docs/archive/2026-10 and docs/archive/2026-11. **HISTORICAL**

## Filed by date, December 2026

Words like "governing" and "current" below are from the day of the entry. For plans, [the register](handoffs/README.md) decides.

### Integration additions 2026-12-02

- Generator families added this pass: `directional_parent{,_v4}_family`, `directional_throat_v{3,4,5,5g,5gd}_family`, `fav008_roll_family`, `sculpted_rosse_dir_v2{,_v2f,_v2p_entry,_v2p_midbody,_v2p_throat}_family`, `sculpted_rosse_throat_family`; registry and digest handling in `hornlab_search/design/generators/family_registry.py`.
- Additive search contracts (documentation addendum required, frozen contract unchanged): `hornlab_search/bo/surface_contract.py`, `config_pool.py`, `tools/bo_compare/preflight_geometry.py`, `tools/analysis/study_cohort.py`.
- New brief/typology generations under `examples/briefs/**` and `examples/typologies/**` are experimental; 453/515 new v11 configs are refused by `campaign_size_policy` and require an owner-recorded exception before launch. See `docs/ISSUES.md` 2026-12-02 geometry/BO entry.
- [handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md](handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md) — governing plan for woofer-matched directivity and installed-system optimization (WP0-WP4); CPU-only until an owner GO. **CURRENT**
- [evidence/woofer_matched_directivity_2026-12-02/README.md](evidence/woofer_matched_directivity_2026-12-02/README.md) — CPU evidence bundle: archive-support census, raw identity/replay, `E_level`/`E_slope` study (indeterminate), target-profile compiler, one-request WP3 pre-registration. **CURRENT**
- [archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md](archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md) — the 73-case December 2 inventory, grouped by root cause with owner decisions and verification gate. **CLOSED 2026-12-09** (all 73 removed; retained as history).
- [guides/TEST_TARGETING_2026-12-01.md](guides/TEST_TARGETING_2026-12-01.md) — targeted/offline/native test modes, changed-path mapping, full-suite lock and pending owner amendment. **CURRENT**

### Integration additions 2026-12-03

- [evidence/horn_woofer_correction_2026-12-01/API_lane_a.md](evidence/horn_woofer_correction_2026-12-01/API_lane_a.md) — Lane A calibration scenarios: `RAW` refuses a sum, `spl_policy`/absolute-SPL policy, installed-asset identity tokens, scenario sensitivity; additive, legacy ids unchanged. **CURRENT**
- [evidence/horn_woofer_correction_2026-12-01/API_lane_b.md](evidence/horn_woofer_correction_2026-12-01/API_lane_b.md) — Lane B `crossover_metrics_v2`: raw primary vs masked diagnostic, branch slopes, normalized directivity, admissibility tokens, new revision files beside untouched v1 reports. **CURRENT**
- [evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md](evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md) — Lane C read-only geometry/evidence audit: stage packets, candidate↔case joins, geometric centres/axes, piston benchmark, driver A/B confound, mesh control, one bounded next experiment. **CURRENT**
- [handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md](handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md) — authoritative correction: the 0.377 dB headline was null-masked (raw 21.76 dB), no case currently supports a winner. **CURRENT**
- [handoffs/HORN_WOOFER_REMAINING_2026-12-02.md](handoffs/HORN_WOOFER_REMAINING_2026-12-02.md) — remaining integration gaps, product/science issues and the validation baseline the next agent must preserve. **CURRENT**
- GUI modules (registered in `CODE_MAP.md`): `gui/data_hw_design.py` (design-first rows from recorded state only), `gui/data_hw_study.py` (bounded crossover-study browser/comparison), `gui/data_hw_calibration.py` (store-scoped calibration-record catalog, never the authority). **CURRENT**
- Tests (hermetic, no solver/GPU): `tests/system/test_gui_hw_assembly.py`, `test_gui_hw_calibration.py`, `test_gui_hw_study.py`, `test_calibration_scenarios.py`, `test_crossover_metrics.py`. **CURRENT**

### Test-infrastructure decisions 2026-12-09

- [handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md](handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md) — owner decisions for interpreter provisioning, BOM, v8 diagnostic, dependency pins, solve-design cancel, grid memory and native/CI policy, with external evidence and exact commands; updated with the 2026-12-09/10 P0 revert, capability lanes, wheel hashes and provenance proof. **CURRENT**
- [handoffs/acoustic_intelligence_2026-12-09/TEST_INFRA_REGRESSION_REVIEW_2026-12-10.md](handoffs/acoustic_intelligence_2026-12-09/TEST_INFRA_REGRESSION_REVIEW_2026-12-10.md) — read-only reconciliation of the infrastructure adjudication with the Rev 2 dossier and the Nov 29/Dec 2/Bayesian-freeze decisions. **CURRENT**
- [guides/BAYESIAN_STUDIES_RUNBOOK.md](guides/BAYESIAN_STUDIES_RUNBOOK.md) — interpreter environment, `.[bayes,qd,dev]` validation option and the fused-kernel notes. **CURRENT**

[**Orchestrator handoff 2026-12-09**](handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md) - successor plan: verified state of all three lanes, exact verification commands, remaining work packages with their acceptance tests (WP3/WP4/WP5/WP6, C, F, H 3-7, E dispatch), expand/harden list, four-wave parallel plan, owner decisions, skill table and start prompt. **CURRENT**.

[Small verified defects](evidence/small_defects_2026-12-08/README.md) - 2026-12-09: five confirmed defects fixed with one test each (evidence identity, opt-in lq model refusing penalty rows, on-axis notch guard, required vs achieved clearance, BOM handling); default CMA unchanged; packages pinned before the BOM fix refuse as "execution code changed". **CURRENT**.

[Printable favourite horns](evidence/printable_horns_2026-12-08/README.md) - 2026-12-09: all 11 favourites plus the 500 mm home horn export as buildable STEP/STL (valid, watertight, open throat, flange, bed-sized sections; inner surface p95 <= 0.028 mm vs the solved mesh); `mesh/export_solid.py`, `export-step` grid branch; 124 STL committed, STEP B-reps regenerate in about two minutes. **CURRENT**.

[GUI freeze fix](evidence/gui_freeze_2026-12-08/README.md) - 2026-12-09: seed-shape check moved to one single-flight child (`gui/seed_check.py`), additive `seed_check` keys, `/api/status` under 1 s while it runs, crashed child retryable; 92/92 pages swept at 1440/390 in both themes. **CURRENT**.

[Repository cleanup inventory](evidence/repo_cleanup_2026-12-08/SUMMARY.md) - 2026-12-09: all 8,896 tracked files sorted into current / history / remove before any move (1,152 rows); removes are only `scratch/` and root `scratch_*.json`; 4 move-first fixture rows name `tests/test_gui_views_analysis_m1.py:23`; `verify_inventory.py` re-checks coverage. **CURRENT**.

### Integration additions 2026-12-11/12

- [plan/HORNFAB_GUI_UNIFICATION_2026-12-10.md](plan/HORNFAB_GUI_UNIFICATION_2026-12-10.md) and [handoffs/HORNFAB_GUI_UNIFICATION_HANDOFF_2026-12-10.md](handoffs/HORNFAB_GUI_UNIFICATION_HANDOFF_2026-12-10.md) - GUI unification (studies / study-results / live surfaces); evidence [gui_unification_s1](evidence/gui_unification_s1_2026-12-10/README.md), [gui_unification_s2](evidence/gui_unification_s2_2026-12-11/README.md). **CURRENT**
- 2026-12-10/11 plan set catalogued by the integrator sweep: [CPU workflow acceleration](plan/CPU_WORKFLOW_ACCELERATION_2026-12-10.md), [broadband solver + search architecture research](plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md), [Scientific AI architecture Rev 4](plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV4_2026-12-10.md) and [Rev 5.2](plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV5_2_2026-12-11.md) (superseded by the Rev 5.5 ship handoff), [Rev 6.0 superseded plan](plan/HORNFAB_REV6_0_SUPERSEDED_2026-12-11.md) (read Rev 6.2 instead), plus untracked-until-sweep handoffs [compact home + rolling campaign](handoffs/HORNFAB_COMPACT_HOME_AND_ROLLING_CAMPAIGN_HANDOFF_2026-12-11.md), [Rev6 Opus integration](handoffs/HORNFAB_REV6_OPUS_INTEGRATION_HANDOFF_2026-12-11.md) and [WCGO Rev5.5 senior addendum](handoffs/HORNFAB_WCGO_REV55_SENIOR_ARCHITECTURE_ADDENDUM_2026-12-11.md). Proposals/runbooks - none carries launch authority. **CURRENT**

- [Fixed-horn system adjudication (2026-12-13)](plan/FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md) — CPU baseline, staged validation and release criteria. Planning only.

- [HF band-audit tool integration (2026-12-14)](evidence/installed_integration_2026-12-14/HF_TOOL_INTEGRATION.md) - provenance, reviewed imports, 119+13 tests, the R7/HF16K E0 dry-run receipts and the limits.
- [R1 recovery: identity path fix (2026-12-15)](evidence/installed_integration_2026-12-14/R1_RECOVERY_2026-12-15.md) - the rev6h REFUSED_STORAGE cause, the normalization fix, and the fresh _r1b receipt.
- [R6 final compact 10PR320 box (2026-12-15)](evidence/installed_integration_2026-12-14/R6_BOX_FINAL_2026-12-15.md) - 29.74 L, 10.5 mm land, round-equivalent port, full-model case/identity.
- [HF16K integrity: 560560 and the band-B refusals (2026-12-15)](evidence/installed_integration_2026-12-14/HF16K_INTEGRITY_2026-12-15.md) - the grid-rows/config route, same-EPW larger-mesh pricing and per-design acceptance counts.
- [R7, one-inch aperture and HF16K integrity (2026-12-15)](evidence/installed_integration_2026-12-14/HF_R7_APERTURE_2026-12-15.md) - the 16 kHz R7 results, the 2e92 band-B aperture, the c9c87 decision and the HF16K typed refusals/pricing.
- [dd78 10-inch installed evidence (2026-12-15)](evidence/installed_integration_2026-12-14/DD78_10IN_EVIDENCE_2026-12-15.md) - the real full 51-freq case, L_spk and SCREEN_ONLY, separate from the 12-inch v2 cache.
- [R4 half-span record route preparation (2026-12-14)](evidence/installed_integration_2026-12-14/R4_HALF_SPAN_ROUTE_PREP.md) - existing half support, the quarter-only record gap and the bounded digest-gated route.
- [R1 posed placement qualification (2026-12-14)](evidence/installed_integration_2026-12-14/R1_QUALIFICATION.md) - exact posed build, separated-solid 10/25 mm checks, and the cone-zone surface hold.
- [Installed-identity audit and repair (2026-12-14)](evidence/identity_audit_2026-12-14/README.md) - two independent audits, the grid-integrity and reverse legacy-v2 defects, and the fix with negative regressions.
- [Historical installed-identity exposure (2026-12-14)](evidence/identity_exposure_2026-12-14/README.md) - bounded read-only inventory: 66 + 72 fields agree with their grids, every installed producer is on the legacy exit, empty recomputation list.
- [Four-case cohort closure (2026-12-14)](evidence/cohort_closure_2026-12-14/README.md) - the four installed cases outside the 33-case cohort scored with the existing reconcile/guarded rules on the identical 51-point grid.
[Component library and compact enclosure evidence (2026-12-14)](evidence/component_library_2026-12-14/README.md) - **ADDITIVE, SCREEN-ONLY**: joined read-only component records (18 production + 6 extension compression drivers, 6 woofers), dated US economics and body-mechanics companions, bounded 8/10/12-inch NET-volume trade study at an 80 Hz LR4 reporting view, deterministic filters/Pareto, 53 dedicated tests; no shared code, GPU, queue or contract change.
- [One-inch Crowe-X installed system study (2026-12-14)](evidence/crowex_1in_system_2026-12-14/README.md) - Stage A packet for the 1-inch horn in the box: X04 preferred over the near-equivalent `e_cx25_hv3`, horn position (forward and down) outweighs horn choice for the vertical null, 900 Hz retained because 1.0-1.2 kHz needs about 220-250 mm spacing; Stage A held, no solve.
- [Directional throat expansion, 2026-12-16](evidence/throat_archive_learning_2026-12-16/README.md) - archive study of 2,217 horns (slower top/bottom against slower sides) and the 1-inch check to 12.7 kHz; [full report](handoffs/THROAT_ARCHIVE_EMPIRICAL_LEARNING_2026-12-16.md).
- [Queue review and change of course, 2026-12-17](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md) - sections of every queued horn, what Keele, Altec and Krix patents say about pinch and wall length, complete-speaker plan.
- [Throat-loading score experiment, 2026-12-16](evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md) - complex impedance mismatch in the live CMA searches: formula, weight, replay, two test searches, limits.
- [Reference speaker status, 2026-12-16 19:05](evidence/reference_speaker_2026-12-14/STATUS_2026-12-16_1905.md) - live searches, high-frequency narrowing, mesh policy, corrections, what is left.
- [Reference speaker decision record and screening evidence (2026-12-14/15)](evidence/reference_speaker_2026-12-14/DECISION_RECORD.md) - **RESEARCH RECORD**: v1-v7 acoustic decision record for the compact two-way (driver adjudication, directivity returns, robust-v2 selection grid, HF16K selection tranches, the 220 mm spacing study) with its configs, data and scripts. Entry point `DECISION_RECORD.md`; no folder README.

- [P3 saddle and rollback sections](evidence/reference_speaker_2026-12-14/DECISION_RECORD.md) A12. Local scripts in [reference speaker](evidence/reference_speaker_2026-12-14/scripts/) include nest21, nest21_pockets, render_nest21, rollback_sections, p3_saddle, p3_cma21, p3_dispatch, replay_signed_hf, replay_x08_fixed and recover_variants.
- [Two-way spacing, crossover & delay senior review (2027-01-01)](handoffs/shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md) — primary-paper & PDF datasheet audit (`04_SOURCES.md`, `MECHANICAL_INPUTS.md`, `KH-068`), stress-test of [08](handoffs/shape_tuning_roadmap_2026-12-31/08_SENIOR_REVIEW_SKILLS_AND_FIXES.md) & [07](handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md), answers to all 7 adversarial questions, partitioned `bass_reference` enclosure designs for Config 6/7, and exact binding diffs awaiting owner approval ([workflow evidence](evidence/two_way_workflow_2026-12-31/README.md)).

