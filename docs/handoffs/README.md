# Plans and handoffs: which ones still count

Checked 2026-12-26 against the code, the evidence folders and the logs. Covers `docs/handoffs/` and [`docs/plan/`](../plan/README.md).
**A dated plan is never an instruction by itself.** What is true now: [ACTIVE_STATE](../ACTIVE_STATE.md).

| Status | Means |
|---|---|
| **LIVE** | Follow it. If it disagrees with ACTIVE_STATE, ACTIVE_STATE wins |
| **RULE** | Binding |
| **REFERENCE** | True and useful as background. Its to-do list and its status lines are not |
| **NOT STARTED** | A proposal. Needs the owner's yes |
| **ADVICE** | A review or idea. Never an instruction, and nobody checked that every point was taken up |
| **REPLACED** | Do not use. The line names what to use |
| **DONE** | Finished. History |

New plan or handoff: add its line here in the same commit. When it is finished or replaced, move the line. `tools/agent/docs_health.py` finds files without one.

## LIVE

| File | Note |
|---|---|
| [two_way_six_2026-12-29](two_way_six_2026-12-29/README.md) | **Six horns for a two-way with a 10- or 12-inch woofer**: 11 speakers solved and ranked on the match with the woofer, three picks tuned toward the 12-inch. **Overtaken 2026-12-29 evening:** with the crossover free the steady horns B1 and long throat win, at 450 to 500 Hz ([result](../evidence/free_dsp_2026-12-29/README.md)). [Solve data](../evidence/two_way_solves_2026-12-29/README.md) |
| [gpu_runs_2026-12-29](gpu_runs_2026-12-29/README.md) | **Done 2026-12-29**, 23 of 23, gate and `map_pilot` passed ([results](gpu_runs_2026-12-29/results/RESULTS.md)). 23 GPU jobs from the wall maps: confirm both wrapped horns, five new complete speakers, throat and mouth ladders, box positions, and a pilot that builds the wall map on the GPU |
| [shape_tuning_roadmap_2026-12-31](shape_tuning_roadmap_2026-12-31/README.md) | **Senior review complete (awaiting owner yes on binding diffs, throat 1" vs 1.4", & solves): [09 paper-grounded verdict & exact diffs](shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md)** (reviews [08](shape_tuning_roadmap_2026-12-31/08_SENIOR_REVIEW_SKILLS_AND_FIXES.md) & [07](shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md)). Workflow & evidence: [`alignment_study joint-map`](../evidence/two_way_workflow_2026-12-31/README.md) (follows [06](shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)). Active shapes: **[configurations 6 and 7](shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md)** (not solved; Ø25.4 mm 1" throat, `+4.6/+7.1 mm` flange OD clearance, partitioned `70 L` / `35 L` `bass_reference` boxes sized). No-tuck and mouth-level rules binding, see [AGENTS.md](../../AGENTS.md) |
| [waveshaper_and_plates_2026-12-30](waveshaper_and_plates_2026-12-30/README.md) | **GO from the owner, 2026-12-31: optimize it and set it up as a two-way with a 12-inch.** A Celestion-type waveguide for 80 x 50, waveshaper and rippled plates, whole assembly drawn, nothing optimized yet: **[two-way baseline and workflow](waveshaper_and_plates_2026-12-30/07_TWO_WAY.md)**, **[assumptions with tests](waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md)**, [plan](waveshaper_and_plates_2026-12-30/04_PLAN.md), [findings](waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md), [2023 paper](waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md), **[verify or continue](waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md)**, [what was tried](waveshaper_and_plates_2026-12-30/01_WHAT_WAS_TRIED.md), [research brief](waveshaper_and_plates_2026-12-30/02_RESEARCH_BRIEF.md) |
| [one_surface_gpu_2026-12-29](one_surface_gpu_2026-12-29/README.md) | **Do not start as written: its runs tune tucked woofers, ruled out on 31 December.** Replaced by [configurations 6 and 7](shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md). The launcher `pc.py` and the [theory and sources](one_surface_gpu_2026-12-29/01_BASIS.md) stay useful |
| [one_surface_speaker_2026-12-27/05_REPORT](one_surface_speaker_2026-12-27/05_REPORT.md) | Report of the first day: what was built, why it does not blend up and down, what to do first ([numbers](../evidence/one_surface_2026-12-27/README.md)) |
| [sawmod_2026-12-27](sawmod_2026-12-27/README.md) | JW Sound SAWMOD Rev 1.03 in HornFab and Boundary Lab. Built and checked here; the run on the owner's PC is next |
| [meh_method_2026-12-27](meh_method_2026-12-27/README.md) | **Read before any SAWMOD or multiple-entry horn work.** How the air spaces work, how Boundary Lab describes them, the method, scaling routes. Knowledge only: MEH design work needs the owner's go |
| [plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11](../plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md) | The governing plan, Rev 6.2: whole loudspeaker first. Lane A idle since mid December |
| [THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16](THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) | Planned scoring change. Not promoted, today's scoring stays. [New evidence of 2026-12-27](one_surface_speaker_2026-12-27/01_THROAT_LOADING.md) questions its formula. The [scoring review](one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md) proposes a limit in dB for one-surface work |
| [qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22](qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md) | Diverse shortlists in the app: mapped, not built, owner decisions open |

## RULE

| File | Note |
|---|---|
| [plan/01_CONTRACTS](../plan/01_CONTRACTS.md) | Frozen contracts |
| [plan/00_ORCHESTRATOR](../plan/00_ORCHESTRATOR.md) | How plans are run and published |
| [TEST_INFRA_OWNER_DECISIONS_2026-12-09](TEST_INFRA_OWNER_DECISIONS_2026-12-09.md) | Which Python to use, test lanes |
| [FREESTANDING_HORN_PLACEMENT_OWNER_CORRECTION_2026-12-14](FREESTANDING_HORN_PLACEMENT_OWNER_CORRECTION_2026-12-14.md) | Owner: a separate horn need not sit flush with the box front |
| [INSTALLED_SYSTEM_SIZE_POLICY_OWNER_ADDENDUM_2026-12-14](INSTALLED_SYSTEM_SIZE_POLICY_OWNER_ADDENDUM_2026-12-14.md) | Owner: size stays a soft cost |

## REFERENCE

| File | Note |
|---|---|
| [one_surface_speaker_2026-12-27/06_NEXT_SESSION](one_surface_speaker_2026-12-27/06_NEXT_SESSION.md) | Plan for a research session. Replaced by the run sheet of 2026-12-29. Its research lanes with sources stay useful |
| [one_surface_speaker_2026-12-27/03_PLAN](one_surface_speaker_2026-12-27/03_PLAN.md) | First plan for the one-surface speaker. Stopped after part A and six complete speakers. Its zones, routes and the owner's answers stay useful, its steps do not |
| [one_surface_speaker_2026-12-27/04_SCORING_REVIEW](one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md) | Limits plus one beam goal, loading as a 1 dB limit. A proposal, not in force |
| [one_surface_speaker_2026-12-27](one_surface_speaker_2026-12-27/README.md) | First kickoff, answered. With [loading evidence](one_surface_speaker_2026-12-27/01_THROAT_LOADING.md) and [research](one_surface_speaker_2026-12-27/02_ONE_SURFACE_RESEARCH.md) |
| [boundary_lab_integration_2026-12-25](boundary_lab_integration_2026-12-25/README.md) | Built and merged 2026-12-26. Use the [guide](../guides/BOUNDARY_LAB_LINK.md). Architecture and tool comparison stay useful |
| [COLLABORATOR_HANDOFF_2026-12-08](COLLABORATOR_HANDOFF_2026-12-08.md) | Setup and Design Intelligence walk-through. Its branch and status lines are old |
| [HORN_WOOFER_GUI_SENIOR_AUDIT_2026-12-16](HORN_WOOFER_GUI_SENIOR_AUDIT_2026-12-16.md) | Every speaker page and button, before the 2026-12-24 refresh |
| [INSTALLED_SESSION_INTERFACE_2026-12-14](INSTALLED_SESSION_INTERFACE_2026-12-14.md) | Call reference for installed sessions |
| [HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01](HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md) | Corrected crossover findings, used by a skill |
| [HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01](HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md) | Same, the audit behind it |
| [HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01](HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md) | Two-way architecture, used by a skill |
| [HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02](HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md) | Calculation part built. The installed experiment was never run |
| [HANDOFF_ROLLED_TERMINAL_2026-11-20](HANDOFF_ROLLED_TERMINAL_2026-11-20.md) | Rolled lip shapes the owner did not accept. Read before trying them again |
| [THROAT_ARCHIVE_EMPIRICAL_LEARNING_2026-12-16](THROAT_ARCHIVE_EMPIRICAL_LEARNING_2026-12-16.md) | Owner study of throat expansion over stored horns |
| [BIRADIAL_SENIOR_HANDOFF_2026-12-12](BIRADIAL_SENIOR_HANDOFF_2026-12-12/README.md) | What a true bi-radial is, and corrections |
| [universal_scoring_2026-12-02/06_ORCHESTRATOR_ADJUDICATION](universal_scoring_2026-12-02/06_ORCHESTRATOR_ADJUDICATION.md) | One comparison score over all horns. Waits for an owner choice, see the [backlog](../NEXT_DEV_PRIORITIES.md) |
| [directional_sculpt_2026-11-29/00_ORCHESTRATOR_KICKOFF](directional_sculpt_2026-11-29/00_ORCHESTRATOR_KICKOFF.md) | RX throat lane. Its last recorded runs are from early December. Do not follow its queue lines |
| [plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29](../plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md) | Plan of the same lane |
| [plan/10_TROUBLESHOOTING](../plan/10_TROUBLESHOOTING.md) | Symptom to cause |
| [plan/12_RESEARCH_BASIS](../plan/12_RESEARCH_BASIS.md) | Why the first design looks the way it does |
| [plan/13_ACOUSTIC_INTEGRITY_2026-11-27](../plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md) | Built. Still the definition of the integrity checks |
| [plan/HORN_EXPLORER_ADR_2026-12-01](../plan/HORN_EXPLORER_ADR_2026-12-01.md) | Explorer decisions. Section 10 wins over the earlier ones |
| [plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02](../plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md) | Design Intelligence specification. Shipped as a preview |
| [plan/design_intelligence_2026-12-02](../plan/design_intelligence_2026-12-02/README.md) | Its rulebook and contracts are read by the code |
| [plan/closeout_2026-12-10/00_README](../plan/closeout_2026-12-10/00_README.md) | Decisions D-01 to D-24, still cited. The runbook is finished |
| [plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14](../plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md) | Partly built. Its order of work is replaced by [ACTIVE_STATE](../ACTIVE_STATE.md) |
| [plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13](../plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13.md) | Partly built, see its section 10 |

## NOT STARTED

| File | Note |
|---|---|
| [low_wide_horn_2026-12-29](low_wide_horn_2026-12-29/README.md) | **Low, wide 1.4-inch horn 185 mm from a 12-inch**, crossover 750 Hz. Set aside the same evening: with a 450 Hz crossover the horn does not need to sit close |
| [plan/HF16K_TIER_PROPOSAL_2026-11-29](../plan/HF16K_TIER_PROPOSAL_2026-11-29.md) | Proposal for a 16 kHz tier in one lane. Never decided |
| [plan/HF_SCREEN_10K_PROPOSAL_2026-11-28](../plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md) | Proposal to search to 10 kHz. Never decided; later searches to 12.7 kHz use their own score names |
| [plan/HOME_500MM_WOBBLE_SEARCH_PREREGISTRATION_2026-12-08](../plan/HOME_500MM_WOBBLE_SEARCH_PREREGISTRATION_2026-12-08.md) | Written before a search that was not approved |
| [plan/11_PHASE2_SURROGATE](../plan/11_PHASE2_SURROGATE.md) | Fast prediction model. A first stage exists and failed its gates |

## ADVICE

| File | Note |
|---|---|
| [ACOUSTIC_FIELDS_PERFORMANCE_AND_UX_REAUDIT_2026-12-13](ACOUSTIC_FIELDS_PERFORMANCE_AND_UX_REAUDIT_2026-12-13.md) | Field viewer ideas |
| [HF16K_ARCHIVE_ENRICHMENT_OWNER_PROPOSAL_2026-12-14](HF16K_ARCHIVE_ENRICHMENT_OWNER_PROPOSAL_2026-12-14.md) | 16 kHz: which stored horns to extend |
| [HF16K_DIVERSE_ARCHIVE_SELECTION_2026-12-14](HF16K_DIVERSE_ARCHIVE_SELECTION_2026-12-14.md) | 16 kHz: choosing different horns |
| [HF16K_THROAT_SOURCE_DESIGN_ADJUDICATION_2026-12-14](HF16K_THROAT_SOURCE_DESIGN_ADJUDICATION_2026-12-14.md) | 16 kHz: throat and source |
| [HF16K_WOOFER_READY_GEOMETRY_OPUS_SENIOR_HANDOFF_2026-12-16](HF16K_WOOFER_READY_GEOMETRY_OPUS_SENIOR_HANDOFF_2026-12-16.md) | 16 kHz shapes that leave room for a woofer |
| [HF_ARCHIVE_DISCOVERY_SENIOR_REAUDIT_2026-12-16](HF_ARCHIVE_DISCOVERY_SENIOR_REAUDIT_2026-12-16.md) | Review of the three above. Read this one first |
| [HOME_HV_PROGRESSIVE_DIRECTIVITY_SENIOR_HANDOFF_2026-12-14](HOME_HV_PROGRESSIVE_DIRECTIVITY_SENIOR_HANDOFF_2026-12-14.md) | Widening toward the crossover |
| [HORNFAB_ASYMMETRIC_INTEGRATION_RESEARCH_ADDENDUM_2026-12-15](HORNFAB_ASYMMETRIC_INTEGRATION_RESEARCH_ADDENDUM_2026-12-15.md) | Asymmetric horns next to a woofer |
| [HORNFAB_FREESTANDING_ASYMMETRIC_WOOFER_CONDITIONED_RESEARCH_PACKET_2026-12-14](HORNFAB_FREESTANDING_ASYMMETRIC_WOOFER_CONDITIONED_RESEARCH_PACKET_2026-12-14.md) | Same subject, longer |
| [HORNFAB_FULL_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_SENIOR_RESEARCH_2026-12-13](HORNFAB_FULL_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_SENIOR_RESEARCH_2026-12-13.md) | Input to the unified plan |
| [HORNFAB_FULL_SYSTEM_FULLTEXT_RESEARCH_ADDENDUM_2026-12-13](HORNFAB_FULL_SYSTEM_FULLTEXT_RESEARCH_ADDENDUM_2026-12-13.md) | Input to the unified plan |
| [HORN_WOOFER_READINESS_SENIOR_REAUDIT_2026-12-13](HORN_WOOFER_READINESS_SENIOR_REAUDIT_2026-12-13.md) | Input to the fixed-horn plan |
| [HORN_GEOMETRY_REFINEMENT_OPUS_RESEARCH_NOTE_2026-12-16](HORN_GEOMETRY_REFINEMENT_OPUS_RESEARCH_NOTE_2026-12-16.md) | Point-grid refinement. Spline handles are the later work |
| [HORN_PARAMETER_BOUNDS_EMPIRICAL_ADDENDUM_2026-12-16](HORN_PARAMETER_BOUNDS_EMPIRICAL_ADDENDUM_2026-12-16.md) | Knobs that kept hitting their limits |
| [INSTALLED_SYSTEM_ACOUSTICS_INDEPENDENT_REVIEW_2026-12-14](INSTALLED_SYSTEM_ACOUSTICS_INDEPENDENT_REVIEW_2026-12-14.md) | Review of the installed evidence |
| [INSTALLED_SYSTEM_V4_SCORING_REPLAY_REVIEW_2026-12-14](INSTALLED_SYSTEM_V4_SCORING_REPLAY_REVIEW_2026-12-14.md) | Review of a scoring replay |
| [SYSTEM_OPEN_ITEMS_EXECUTION_REAUDIT_2026-12-14](SYSTEM_OPEN_ITEMS_EXECUTION_REAUDIT_2026-12-14.md) | Review of open items on 2026-12-14 |
| [acoustic_intelligence_2026-12-09](acoustic_intelligence_2026-12-09/README.md) | V12 score ideas and placement checks. A placement test and a V12 diagnostic were built from it |
| [plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11](../plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md) | Faster solving at high frequency |
| [plan/CPU_WORKFLOW_ACCELERATION_2026-12-10](../plan/CPU_WORKFLOW_ACCELERATION_2026-12-10.md) | Runbook for faster supporting tools. How much was built was not checked |
| [plan/FINDINGS_REMEDIATION_PLAN_2026-11-28](../plan/FINDINGS_REMEDIATION_PLAN_2026-11-28.md) | Reading of the Overview findings on one day |

## REPLACED

| File | Note |
|---|---|
| [COLLABORATOR_HANDOFF_2026-12-03](COLLABORATOR_HANDOFF_2026-12-03.md) | by the 2026-12-08 one |
| [HORNFAB_DI_WEEK_SPRINT_2026-12-07](HORNFAB_DI_WEEK_SPRINT_2026-12-07.md) | by COLLABORATOR_HANDOFF_2026-12-08 |
| [HORNFAB_PRODUCT_COMPLETION_ROADMAP_2026-12-07](HORNFAB_PRODUCT_COMPLETION_ROADMAP_2026-12-07.md) | by the [backlog](../NEXT_DEV_PRIORITIES.md) |
| [HORNFAB_DESIGN_NEIGHBORHOODS_PROVENANCE_PLAN_2026-12-02](HORNFAB_DESIGN_NEIGHBORHOODS_PROVENANCE_PLAN_2026-12-02.md) | by `plan/design_intelligence_2026-12-02/08_DESIGN_NEIGHBORHOODS_INTEGRATION.md` |
| [HORNFAB_COMPACT_HOME_AND_ROLLING_CAMPAIGN_HANDOFF_2026-12-11](HORNFAB_COMPACT_HOME_AND_ROLLING_CAMPAIGN_HANDOFF_2026-12-11.md) | by Rev 6.2 |
| [HORNFAB_WCGO_REV55_SENIOR_ARCHITECTURE_ADDENDUM_2026-12-11](HORNFAB_WCGO_REV55_SENIOR_ARCHITECTURE_ADDENDUM_2026-12-11.md) | by Rev 6.2 |
| [HORNFAB_HF18K_ORCHESTRATOR_HANDOFF_2026-12-11](HORNFAB_HF18K_ORCHESTRATOR_HANDOFF_2026-12-11.md) | by the two HF speed lanes |
| [HORN_WOOFER_GUI_INTEGRATION_2026-12-01](HORN_WOOFER_GUI_INTEGRATION_2026-12-01.md) | by HORN_WOOFER_GUI_CORRECTION, then the native redesign |
| [HORN_WOOFER_GUI_CORRECTION_2026-12-01](HORN_WOOFER_GUI_CORRECTION_2026-12-01.md) | by HORN_WOOFER_NATIVE_GUI_REDESIGN |
| [HORN_WOOFER_SYSTEM_HANDBOOK_2026-11-19](HORN_WOOFER_SYSTEM_HANDBOOK_2026-11-19.md) | State of 2026-11-19. Now: HORN_WOOFER_GUI_SENIOR_AUDIT and Rev 6.2 |
| [HANDOFF_SYSTEM_CLOSEOUT_2026-11-21](HANDOFF_SYSTEM_CLOSEOUT_2026-11-21.md) | State of 2026-11-21. Now: Rev 6.2 |
| [HORN_WOOFER_REMAINING_2026-12-02](HORN_WOOFER_REMAINING_2026-12-02.md) | by [ISSUES](../ISSUES.md) |
| [INTEGRATION_HANDOFF_2026-12-10](INTEGRATION_HANDOFF_2026-12-10.md) | by the close-out package |
| [ORCHESTRATOR_HANDOFF_2026-12-08](ORCHESTRATOR_HANDOFF_2026-12-08.md) | by the 2026-12-09 one, then the close-out package |
| [ORCHESTRATOR_HANDOFF_2026-12-09](ORCHESTRATOR_HANDOFF_2026-12-09.md) | by the close-out package |
| [plan/HORNFAB_REV6_0_SUPERSEDED_2026-12-11](../plan/HORNFAB_REV6_0_SUPERSEDED_2026-12-11.md) | by Rev 6.2 |
| [plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV4_2026-12-10](../plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV4_2026-12-10.md) | by Rev 5.2 |
| [plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11](../plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md) | Order of work replaced by the two-lane plan. The science stands |
| [plan/FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13](../plan/FIXED_HORN_SYSTEM_ADJUDICATION_2026-12-13.md) | by the unified plan |

## DONE

| File | Note |
|---|---|
| [ASTRA_FULL_SYSTEM_SENIOR_ADJUDICATION_AND_ORCHESTRATION_HANDOFF_2026-12-13](ASTRA_FULL_SYSTEM_SENIOR_ADJUDICATION_AND_ORCHESTRATION_HANDOFF_2026-12-13.md) | Result: the unified plan |
| [BO_RUNNER_HANDOFF_2026-12-13](BO_RUNNER_HANDOFF_2026-12-13.md) | Built in `72ad7a76`: `tools/analysis/rev6_bo_arm.py`. The file still says not implemented |
| [COMPONENT_ASSEMBLY_SENIOR_ACCEPTANCE_AND_CLOSEOUT_2026-12-16](COMPONENT_ASSEMBLY_SENIOR_ACCEPTANCE_AND_CLOSEOUT_2026-12-16.md) | [Evidence](../evidence/component_assembly_2026-12-16/README.md) |
| [REUSABLE_ACOUSTIC_COMPONENTS_BOUNDARY_LAB_GUI_IMPLEMENTATION_2026-12-16](REUSABLE_ACOUSTIC_COMPONENTS_BOUNDARY_LAB_GUI_IMPLEMENTATION_2026-12-16.md) | [Evidence](../evidence/component_assembly_2026-12-16/README.md) |
| [FREESTANDING_PLACEMENT_EXECUTE_FIRST_2026-12-14](FREESTANDING_PLACEMENT_EXECUTE_FIRST_2026-12-14.md) | The rule is in the owner correction above |
| [GIT_CONSOLIDATION_2026-12-16](GIT_CONSOLIDATION_2026-12-16.md) | Everything is on `main` now |
| [HANDBACK_CLOUD_2026-11-18](HANDBACK_CLOUD_2026-11-18.md) | Finished |
| [HANDBACK_LOCAL_2026-11-18](HANDBACK_LOCAL_2026-11-18.md) | Finished |
| [HANDOFF_2026-11-18](HANDOFF_2026-11-18.md) | Finished |
| [HANDOFF_COLLABORATOR_2026-11-14](HANDOFF_COLLABORATOR_2026-11-14.md) | Finished |
| [HF_NARROWING_DESIGN_REVIEW_HANDOFF_2026-12-14](HF_NARROWING_DESIGN_REVIEW_HANDOFF_2026-12-14.md) | [Evidence](../evidence/hf_narrowing_review_2026-12-14) |
| [HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11](HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md) | [Evidence](../evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md) |
| [HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11](HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11.md) | [Evidence](../evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md) |
| [HORNFAB_14_DAY_ACOUSTIC_PROGRESS_AND_PROTOTYPE_AUDIT_2026-12-14](HORNFAB_14_DAY_ACOUSTIC_PROGRESS_AND_PROTOTYPE_AUDIT_2026-12-14.md) | [Evidence](../evidence/acoustic_progress_audit_2026-12-14) |
| [HORNFAB_FINISH_AND_HANDOFF_PLAN_2026-12-08](HORNFAB_FINISH_AND_HANDOFF_PLAN_2026-12-08.md) | Finished |
| [HORNFAB_GUI_UNIFICATION_HANDOFF_2026-12-10](HORNFAB_GUI_UNIFICATION_HANDOFF_2026-12-10.md) | Stages 1 and 2 built. The 2026-12-24 refresh came after |
| [HORNFAB_QD_ARCHIVE_ELITE_SELECTION_ORCHESTRATOR_2026-12-16](HORNFAB_QD_ARCHIVE_ELITE_SELECTION_ORCHESTRATOR_2026-12-16.md) | Built as v2, waits for owner review. [Report](../evidence/qd_archive_elites_2026-12-16/V2_REPORT.md) |
| [HORNFAB_REV55_STATUS_AND_SHIP_2026-12-11](HORNFAB_REV55_STATUS_AND_SHIP_2026-12-11.md) | Finished |
| [HORNFAB_REV6_OPUS_INTEGRATION_HANDOFF_2026-12-11](HORNFAB_REV6_OPUS_INTEGRATION_HANDOFF_2026-12-11.md) | Result: Rev 6.2 |
| [HORNFAB_SCIENTIFIC_AI_COMPLETION_2026-12-11](HORNFAB_SCIENTIFIC_AI_COMPLETION_2026-12-11.md) | Finished |
| [HORNFAB_SCIENTIFIC_AI_REV53_2026-12-11](HORNFAB_SCIENTIFIC_AI_REV53_2026-12-11.md) | Research results |
| [HORNFAB_SPECIALIST_AGENTS_SENIOR_HANDOFF_2026-12-02](HORNFAB_SPECIALIST_AGENTS_SENIOR_HANDOFF_2026-12-02.md) | Finished |
| [HORNFAB_SYSTEM_DISCOVERY_SENIOR_CONTINUATION_2026-12-14](HORNFAB_SYSTEM_DISCOVERY_SENIOR_CONTINUATION_2026-12-14.md) | Result: the handback below |
| [SYSTEM_DISCOVERY_HANDBACK_2026-12-14](SYSTEM_DISCOVERY_HANDBACK_2026-12-14.md) | Finished |
| [SYSTEM_INTEGRATION_STATUS_2026-12-14](SYSTEM_INTEGRATION_STATUS_2026-12-14.md) | State of one day |
| [HORN_SIX_HOUR_DISCOVERY_NIGHT_2026-12-02](HORN_SIX_HOUR_DISCOVERY_NIGHT_2026-12-02.md) | [Evidence](../evidence/sixh_night_2026-12-02/README.md) |
| [HORN_WOOFER_INTERFACE_FREEZE_2026-11-30](HORN_WOOFER_INTERFACE_FREEZE_2026-11-30.md) | Finished |
| [HORN_WOOFER_NEXT_DAY_2026-11-30](HORN_WOOFER_NEXT_DAY_2026-11-30.md) | Finished |
| [HORN_WOOFER_NATIVE_GUI_REDESIGN_2026-12-01](HORN_WOOFER_NATIVE_GUI_REDESIGN_2026-12-01.md) | [Evidence](../evidence/hw_native_gui_redesign_2026-12-02/README.md) |
| [HornFab_Explorer_GUI_UX_Implementation_Handoff](HornFab_Explorer_GUI_UX_Implementation_Handoff.md) | The Explorer exists |
| [HornFab_Horn_Explorer_Opus_Implementation_Handoff_v4](HornFab_Horn_Explorer_Opus_Implementation_Handoff_v4.md) | The Explorer exists |
| [INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15](INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md) | Now the Crossover tuner and Solved speakers pages |
| [METRIC_BO_RESTORE_IMPLEMENTATION_2026-12-16](METRIC_BO_RESTORE_IMPLEMENTATION_2026-12-16.md) | Calculation part built and held, no GPU release. [Evidence](../evidence/metric_bo_restore_2026-12-16/README.md) |
| [PARALLEL_BUILD_LANE_HANDBACK](PARALLEL_BUILD_LANE_HANDBACK.md) | Finished |
| [REPO_FINDABILITY_HANDOFF_2026-11-25](REPO_FINDABILITY_HANDOFF_2026-11-25.md) | Made TOOLS, CATALOG and START_HERE |
| [RESEARCH_BASIS_ORCHESTRATOR_HANDOFF_2026-11-30](RESEARCH_BASIS_ORCHESTRATOR_HANDOFF_2026-11-30.md) | Result: `research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md` |
| [RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30](RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30.md) | Same |
| [research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01](research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md) | Search over the research notes. Advice only, it failed its own test |
| [RESEED_CORRECT_SCORING_HANDOFF_2026-12-08](RESEED_CORRECT_SCORING_HANDOFF_2026-12-08.md) | [Evidence](../evidence/reseed_2026-12-08/README.md) |
| [SENIOR_DECISION_PACKET_2026-12-10](SENIOR_DECISION_PACKET_2026-12-10.md) | Decided in the close-out package |
| [W400_CLOSEOUT_HANDOFF_2026-12-11](W400_CLOSEOUT_HANDOFF_2026-12-11.md) | Finished |
| [design_intelligence/HANDOFF_READINESS_2026-12-05](design_intelligence/HANDOFF_READINESS_2026-12-05.md) | The whole folder is session history |
| [plan/ACOUSTIC_FIELDS_GUI_HANDOFF_2026-11-29](../plan/ACOUSTIC_FIELDS_GUI_HANDOFF_2026-11-29.md) | Finished |
| [plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08](../plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08.md) | [Evidence](../evidence/explorer_live_2026-12-08/README.md) |
| [plan/HORNFAB_GUI_UNIFICATION_2026-12-10](../plan/HORNFAB_GUI_UNIFICATION_2026-12-10.md) | Stages 1 and 2 built. The 2026-12-24 refresh came after |
| [plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11](../plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md) | Results in the two HF speed lanes |
| [plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV5_2_2026-12-11](../plan/HORNFAB_SCIENTIFIC_AI_ARCHITECTURE_REV5_2_2026-12-11.md) | Results in REV53 |
| [plan/HORN_EXPLORER_PIPELINE_PLAN_2026-12-02](../plan/HORN_EXPLORER_PIPELINE_PLAN_2026-12-02.md) | Finished |
| [plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08](../plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md) | Its cleanup step was picked up again on 2026-12-26 |
| [plan/02_TASK_ENV](../plan/02_TASK_ENV.md) | Tasks 02 to 09 built the first version in October |

Also DONE: `plan/03_TASK_SCAFFOLD.md`, `04_TASK_DESIGN_MESH.md`, `05_TASK_SOLVE.md`, `06_TASK_METRICS.md`, `07_TASK_DATASET.md`, `08_TASK_PIPELINE.md`, `09_CHECKPOINTS.md` (the October build),
and the data folders `installed_speaker_gui_2026-12-15` and `repo_findability_2026-11-25`.
