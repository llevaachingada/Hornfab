# ACTIVE_STATE: what is true now

One page. **Written 2026-12-29.** A pointer, not proof: check with the commands below. History: [CONTINUITY](CONTINUITY.md).

## In one minute

- **Goal:** build speakers. Complete two-way speakers are the main line. Horn-only searches feed them.
- **How we work:** [Boundary Lab](guides/BOUNDARY_LAB_LINK.md) is the main window and HornFab is the panel inside it. The browser app stays. Working on the owner's PC since 2026-12-26.
- **Best complete speaker:** `wrap051`, speaker score 2.03 (lower is better). [Results](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md).
- **Everything is on `main`.** Old branch names in older documents are history.
- **Simulation only.** No horn has been printed and measured yet.

## Running or open

| Work | State | Open first |
|---|---|---|
| **One-surface speaker**: horn, cabinet and woofer as one shape | Owner's new direction. Kickoff written, plan is next, nothing built | [Kickoff](handoffs/one_surface_speaker_2026-12-27/README.md) |
| **Spline handles**: tune a finished horn with smooth wall and front-edge handles | Best result: FAV-013, 2.92 to 0.76, shape rules met. Its throat load fell to 0.43 at 841 Hz (was 0.69). Not yet solved with a woofer, a box or a real driver. Wider limits gave only 0.71 (L26), so the handles are used up on this horn. New layout proposed, not built: limits and spacing grow with distance from the driver, diagonal on the corner ([pictures](evidence/spline_handles_2026-12-26/research/handle_scaling.md), [line guide](knowledge/typologies/handle_lines_guide.md)) | [Ledger L24, L26](evidence/spline_handles_2026-12-26/LEDGER.md) |
| **Adjoint shape optimization** ("wave first, wall second"): send the wanted beam back into the horn, read where to push the wall | **Works in simulation.** Working FAV-013 0.755 to 0.439 in 6 solves, diagonal +-4.8 to +-1.9, loading back over 0.5, dents near the driver half as deep, shape rules met. One solve serves any number of handles. **Confirmed on the GPU:** 0.463 against 0.762. **Wrapped speaker horn (CPU, GPU check to come):** complete speaker 1.80 by December's score, `wrap051` 2.03; or a long-throat version with resistance 0.39 instead of 0.16 at 826 Hz ([page](evidence/field_first_2026-12-29/WRAPPED_HORN.md)). Scratch code | [Method and decision tree](knowledge/ADJOINT_METHOD.md), [findings](evidence/field_first_2026-12-29/FINDINGS.md), [plan](evidence/field_first_2026-12-29/PLAN.md) |
| **Six horns for a two-way** | Chosen from all 42,169 stored horns. Small horns that open up toward the woofer hand over smoothest. 11 speakers solved, ranked on the match with the woofer, H and V. Picks: W1, W2, W3, each wrapped round a 12-inch. All three tuned toward the 12-inch: W2 2.74 to 1.96, W1 2.92 to 2.17, W3 4.26 to 2.63. New crossovers shrink the up-and-down hole of W1 and W2 from 8 to 10 % to 2 %; W3 solved at 220 mm and, with a 10-inch, at 190 mm ([result](evidence/vertical_null_2026-12-29/README.md)). Next, owner decides: a [low, wide horn](handoffs/low_wide_horn_2026-12-29/README.md). [Solve data in the repo](evidence/two_way_solves_2026-12-29/README.md) | [Handoff](handoffs/two_way_six_2026-12-29/README.md) |
| **Boundary Lab link** | Built and merged. Final gate 87 of 87 | [Guide](guides/BOUNDARY_LAB_LINK.md) |
| **Browser app refresh** | Built and merged | [What changed](evidence/gui_refresh_2026-12-24/README.md) |
| **Rev 6.2 campaign, Lane A** | Idle on the campaign queue; waits for Lane B (a wider `g_k` range for `spk12h`, a decision on `spk12l`). HF audit complete: distance 10 vs 23 m PASS (max |dH| 0.5 deg, |dV| 0.3 deg). No pending Lane A GPU work | [Plan](plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md) |
| **Throat-loading score** | Planned. **Today's scoring stays in force** until a validated change is promoted. Today's loading cost is zero on 85 % of the horns checked, and the planned formula misses what drivers feel ([evidence](handoffs/one_surface_speaker_2026-12-27/01_THROAT_LOADING.md)) | [Handoff](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) |
| **Diverse shortlists (QD v2) in the app** | Mapped, not built | [Map](handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md) |

## Waiting for the owner

1. Wave first: the [23 GPU runs are done](handoffs/gpu_runs_2026-12-29/README.md), all as predicted, and this PC can build the wall map without a solver change. Report a second speaker score with the horn channel on its own EQ, because today's punishes loading? Which wrapped horn leads, short or long throat? [Plan](evidence/field_first_2026-12-29/PLAN.md), [page](evidence/field_first_2026-12-29/WRAPPED_HORN.md).
2. Next step for spline handles: build and try the distance-scaled layout with the diagonal on the corner (L27, L28)? The new FAV-013 has a strongly waisted throat 37 to 65 mm from the driver: does it look right, and can it be built? Still open: handles on `wrap051`, which need a half-model version.
3. Run nights on Boundary Lab's engine (WP6)? Measured equal ([E27](evidence/boundary_lab_integration_2026-12-25/README.md)). It needs a change to the frozen contracts.
4. Let a night write its five Boundary Lab files as its last step?
5. Contact JW Sound, and GPL-3.0-or-later for the plugin, before the plugin is shared.
6. Three questions on [throat resonances](research/THROAT_RESONANCE_2026-12-24.md): fine sweeps, a soft score term, two extra frequencies in new goals.
7. QD v2: review the shortlist, and allow the priced check solves or not.
8. Lane A checks in every 6 hours and has had nothing to report since 2026-12-24. Pause it?

## Rules that catch people out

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
