# ACTIVE_STATE: what is true now

One page. **Written 2026-12-31.** A pointer, not proof: check with the commands below. History: [CONTINUITY](CONTINUITY.md).

## In one minute

- **Goal:** build speakers. Complete two-way speakers are the main line. Horn-only searches feed them.
- **How we work:** [Boundary Lab](guides/BOUNDARY_LAB_LINK.md) is the main window and HornFab is the panel inside it. The browser app stays. Working on the owner's PC since 2026-12-26.
- **Best complete speaker:** `wrap051`, speaker score 2.03 (lower is better). [Results](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md).
- **One place since 31 December:** pull requests 95, 96, 97 and 98 are combined with 99. If you read this on `main`, everything recent is here. Older branch names in documents are history.
- **Simulation only.** No horn has been printed and measured yet.

## Running or open

| Work | State | Open first |
|---|---|---|
| **How to choose spacing, crossover and delay together** | **First job for the next agent, before any two-way solve.** A December map does most of it (126 of 134 verdicts right), but no list named it. Audit, research, one workflow, then agent files and skill | **[Assignment](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)** |
| **One-surface speaker**: horn, cabinet and woofer as one shape | **Owner picked configurations 6 and 7** (31 December): mouth level with the woofer, 12-inch at 265 mm or 10-inch at 240 mm, 850 to 900 Hz. Drawn and meshed, not solved. **Open: the up-and-down beam map and the centre-to-centre distance.** Do not start the [older PC run sheet](handoffs/one_surface_gpu_2026-12-29/README.md): it tunes tucked bodies | **[Handoff, start here](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md)** |
| **Waveshaper and rippled plates** (Celestion type, 80 x 50, over a 12-inch) | **GO from the owner, 2026-12-31: next agent optimizes it and sets it up as a two-way.** Whole assembly drawn: driver, waveshaper, slot, plates, mouth, over the 12-inch at 330 mm, horn edge flush with the box, woofer delay about 0.65 ms. Not solved as a whole. First pass of our waveshaper: 10.7 dB of unevenness at the slot becomes 3.5, up to 16 kHz, 4 mm gap, simulation. The makers' own simulated device holds to 12 to 13 kHz. Nose, seam and driver load near 700 Hz unsolved | **[Two-way workflow](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md)**, [assumptions](handoffs/waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md), [plan](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md), [verify or continue](handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md), [theory](research/typologies/lensguide_1p_2026-12-30/README.md) |
| **Shape tuning roadmap**: one method, one surface, multiple entry | Study and proposal of 2026-12-31. No solve, nothing built | [Roadmap](handoffs/shape_tuning_roadmap_2026-12-31/README.md) |
| **Spline handles**: tune a finished horn with smooth wall and front-edge handles | Best result: FAV-013, 2.92 to 0.76, shape rules met. Its throat load fell to 0.43 at 841 Hz (was 0.69). Not yet solved with a woofer, a box or a real driver. Wider limits gave only 0.71 (L26), so the handles are used up on this horn. New layout proposed, not built: limits and spacing grow with distance from the driver, diagonal on the corner ([pictures](evidence/spline_handles_2026-12-26/research/handle_scaling.md), [line guide](knowledge/typologies/handle_lines_guide.md)) | [Ledger L24, L26](evidence/spline_handles_2026-12-26/LEDGER.md) |
| **Adjoint shape optimization** ("wave first, wall second"): send the wanted beam back into the horn, read where to push the wall | **Works in simulation.** Working FAV-013 0.755 to 0.439 in 6 solves, diagonal +-4.8 to +-1.9, loading back over 0.5, dents near the driver half as deep, shape rules met. One solve serves any number of handles. **Confirmed on the GPU:** 0.463 against 0.762. **Wrapped speaker horn (CPU, GPU check to come):** complete speaker 1.80 by December's score, `wrap051` 2.03; or a long-throat version with resistance 0.39 instead of 0.16 at 826 Hz ([page](evidence/field_first_2026-12-29/WRAPPED_HORN.md)). Scratch code | [Method and decision tree](knowledge/ADJOINT_METHOD.md), [findings](evidence/field_first_2026-12-29/FINDINGS.md), [plan](evidence/field_first_2026-12-29/PLAN.md) |
| **Two-way with a separate horn, ranking of 29 December** | **Yardstick only:** all these horns hang 60 to 130 mm in front of the woofer, ruled out on 31 December, and the score behind 400 to 600 Hz does not see the vertical angle near the crossover. Crossover, slopes and EQ are free, hardware is compared at each speaker's own best. Every speaker is best at 400 to 600 Hz. Finalists: **B1 and the long-throat horn, 12-inch at 280 mm, 450 to 500 Hz**, with a 1.4-inch coaxial driver. W1, W2, W3 only led at a fixed 833 Hz. [Result](evidence/free_dsp_2026-12-29/README.md). [Solve data in the repo](evidence/two_way_solves_2026-12-29/README.md) | [Handoff](handoffs/two_way_six_2026-12-29/README.md) |
| **Multiple-entry horns** (SAWMOD, Solana, JMOD) | **Research open since 31 December, design waits for the owner's route.** Next agent: understand first, with a check that has to be passed. His four designs are measured, the back of the cones is handled differently in each. The idea that the two-wave map explains his ripples is a hypothesis with a four-solve first test | **[Assignment](handoffs/meh_research_2026-12-31/README.md)**, skill `hornlab-meh` |
| **SAWMOD Rev 1.03** (JW Sound) as a reference speaker | Built and checked on a cloud machine. Next: one command on the owner's PC, then a graphics card solve | [Plan and PC steps](handoffs/sawmod_2026-12-27/README.md) |
| **Boundary Lab link** | Built and merged. Final gate 87 of 87 | [Guide](guides/BOUNDARY_LAB_LINK.md) |
| **Browser app refresh** | Built and merged | [What changed](evidence/gui_refresh_2026-12-24/README.md) |
| **Rev 6.2 campaign, Lane A** | Idle on the campaign queue; waits for Lane B (a wider `g_k` range for `spk12h`, a decision on `spk12l`). HF audit complete: distance 10 vs 23 m PASS (max |dH| 0.5 deg, |dV| 0.3 deg). No pending Lane A GPU work; `main` is up to date (another lane pushed the check-in commits; Lane A did not push) | [Plan](plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md) |
| **Throat-loading score** | Planned. **Today's scoring stays in force** until a validated change is promoted. Today's loading cost is zero on 85 % of the horns checked, and the planned formula misses what drivers feel ([evidence](handoffs/one_surface_speaker_2026-12-27/01_THROAT_LOADING.md)) | [Handoff](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) |
| **Diverse shortlists (QD v2) in the app** | Mapped, not built | [Map](handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md) |

## Waiting for the owner

1. Next step for spline handles: build and try the distance-scaled layout with the diagonal on the corner (L27, L28)? The new FAV-013 has a strongly waisted throat 37 to 65 mm from the driver: does it look right, and can it be built? Still open: handles on `wrap051`, which need a half-model version.
2. Run nights on Boundary Lab's engine (WP6)? Measured equal ([E27](evidence/boundary_lab_integration_2026-12-25/README.md)). It needs a change to the frozen contracts.
3. Let a night write its five Boundary Lab files as its last step?
4. Contact JW Sound, and GPL-3.0-or-later for the plugin, before the plugin is shared.
5. Three questions on [throat resonances](research/THROAT_RESONANCE_2026-12-24.md): fine sweeps, a soft score term, two extra frequencies in new goals.
6. QD v2: review the shortlist, and allow the priced check solves or not.
7. Lane A checks in every 6 hours and has had nothing to report since 2026-12-24. Pause it?
8. [One surface](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md#waiting-for-the-owner): solve 6 and 7, change the old run sheet, fix the seven scripts that only look in `runs/2026*`.
9. Multiple entry: [which of three routes](handoffs/meh_method_2026-12-27/README.md#5-making-it-smaller-what-the-owner-asked-for) for the small speaker, after the research. And can you [save the blocked pages](handoffs/meh_research_2026-12-31/03_SOURCES.md#blocked-for-agents-the-owner-can-open-these-in-a-browser), Hinson's first?
10. Waveshaper and plates (work goes on with these leans): slot curved to 50 degrees, "no plates" if beam and driver load are as good, driver with a round exit.

## Rules that catch people out

- **The woofer is never tucked, the horn's mouth never in front of it.** Both sources time-aligned ([owner rule](../AGENTS.md)).
- **Spacing goes with the crossover:** never lock one and tune the other ([assignment](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)). Rule of thumb, not settled: 0.6 to 0.7 of a wavelength, 330 mm at 700 Hz, 240 to 265 at 850.
- **Does the score fit the horn's job?** Consider it, or ask the owner ([table](knowledge/SCORING_REFERENCE.md#which-score-fits-the-job)). A horn over a 12-inch should match it near the crossover, H and V.
- A horn holds **one** constant angle. "Within 5 degrees" is where that angle may sit.
- Never compare `J` between goals or score versions. A Boundary Lab speaker score includes box air, HornFab's does not. Never rank one against the other.
- New v11+ searches need the [size policy](knowledge/SIZE_POLICY.md). Mesh: `rear_res_factor` 3 and a 5, 4 or 3 mm wall, whichever does not fold.
- Handle searches run with `--bulge 8`, `--diag` and `--diag-max 5`. The score alone does not see 45 degrees.
- One GPU job at a time. Never delete `runs/.gpu.lock`.

## Check it yourself

```powershell
.venv\Scripts\python.exe tools/agent/repo_health.py --fetch
.venv\Scripts\python.exe tools/night_status.py --since-hours 48
```

## Where the rest is

[Task to first file](START_HERE.md) · [Every plan and handoff, with its status](handoffs/README.md) · [Open issues](ISSUES.md) · [Backlog](NEXT_DEV_PRIORITIES.md) · [Docs by topic](INDEX.md) · [Code map](CODE_MAP.md) · [Tools](TOOLS.md)

## Keeping this page useful

- **Replace lines, do not stack entries.** Stay under 90 lines; `tools/agent/docs_health.py` checks it. The story goes in CONTINUITY.
- A check-in that changed nothing adds nothing here.
- Older versions: [December 2026](history/ACTIVE_STATE_2026-12-11_2026-12-26.md), [November 2026](history/ACTIVE_STATE_history_2026-11.md).
