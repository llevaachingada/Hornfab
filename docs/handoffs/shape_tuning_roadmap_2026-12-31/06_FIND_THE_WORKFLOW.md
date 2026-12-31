# 06 Assignment: find the right way to choose spacing, crossover and delay together

**For the next agent. This comes before any solve of configurations 6 and 7.** Written 2026-12-31. Investigate, research, then propose. Nothing here is settled except the owner's words.

## What the owner wants

Dictated, lightly cleaned up:

> "Agents are kind of locking crossover settings instead of dynamically selecting or trying different spacing settings, and crossover settings, to get whatever is going to provide the best combined response between the horn and the woofer."

> "We should pretty easily, rapidly be able to test, figure out what the different spacing option should be based on different crossovers and delay settings, and then make informed decisions on what to actually solve instead of shooting in the dark."

> "I want the next agent to investigate what you and the other agents were doing, as well as our existing tools, and then do research and figure out what is the right path to do this, what the workflow should be, and how we should integrate this in terms of agent files or skills."

**Four deliverables:**

- [ ] **1. Audit.** What the recent sessions did, what the existing tools do, which of both is valid.
- [ ] **2. Research.** How people who design such speakers choose spacing, crossover and delay together.
- [ ] **3. Workflow.** One path from "horn plus woofer" to "these two or three layouts are worth a solve", fast, with a picture the owner can decide on.
- [ ] **4. Integration.** Agent files, skill, start page, tools list, maybe the app, so that the next agents really use it. Show the owner the proposal before you rewrite rules.

## Start here: the closest thing we already have

**[`crossover_map.py`](../../evidence/crowex_1in_system_2026-12-14/scripts/crossover_map.py), 14 December.** It takes horn, box, spacing, forward position and crossover together, searches slope, delay and level at every point, and writes one map. Nobody used it again, and no list names it. I first wrote that nothing like it exists. That was wrong.

| | |
|---|---|
| How it works | [`estimate.py`](../../evidence/crowex_1in_system_2026-12-14/scripts/estimate.py) moves a separately solved horn to a new place over a solved woofer. [`poses.py`](../../evidence/crowex_1in_system_2026-12-14/scripts/poses.py) finds the lowest legal places first |
| How well it predicts | **126 of 134 pass or fail verdicts match real solves**, 31 speakers. Vertical dip within 0.3 to 0.8 dB. The misses sit near the limit, most of them at 900 Hz ([data](../../evidence/crowex_1in_system_2026-12-14/data/cross_validation.csv), [page](../../evidence/crowex_1in_system_2026-12-14/README.md)) |
| Where it was checked | Horns with the mouth **flush**, which is what the owner wants, plus one raised position. Forward positions were never checked |
| What limits it | Same corner for both filters. Fixed list of 800, 900, 1000, 1100, 1200 Hz. Judges the dip within +-20 degrees, not the whole map. Ignores the shadow of a horn over the woofer. No one-surface body yet |
| To run it | Needs the solved cases in `system_runs/` on the owner's PC. Not run in the cloud |

**First candidate to extend.** Neighbours worth reading: `predict_pose.py` (prediction frozen before the solve), `r6_spacing_estimate.py` and `spacing_sweep.py` (same estimate, finer spacing), `xo220.py`, `best220.py`, `overall220.py` (free corners, slopes, delay, level, checked at 25 tolerance points), `sizing.py` (start sizes for a one-surface speaker from horn, woofer and crossover).

## What went wrong, in my own sessions too

| What we did | What we should have done |
|---|---|
| Fixed the spacing (250, 280, 310, 265 mm), then looked at the crossover | Vary both, plus delay, slopes, level and polarity, in one go |
| Tried four crossovers by hand, or one fixed 833 Hz for a whole day | Let the crossover come out as a result |
| Wrote about ten new scripts for one question, across three sessions | Look for the existing tool first (`hornlab-find` skill) |
| Rediscovered the time-direction trap on 31 December | `alignment_study.py` has explained it since 14 December |
| Judged by one number from 800 Hz up | Judge the whole map from 500 Hz up, both planes |
| Called a spacing sweep a decision, with 265 mm already drawn | Sweep first, draw second |

**Why agents miss the tools:** on 31 December the start page and the tools list named **none** of the tools below for this job. One skill mentions three of them, as a preview closeout, not as a step to take.

## Existing tools, checked on 2026-12-31

**In the project** (`hornlab_search/system/`):

| Tool | What it can do | What it does not do | Tested in the cloud |
|---|---|---|---|
| `component_assembly.py`, commands `assembly-preview`, `assembly-fit`, also in the app | Fits crossover, slope, delay, level at a given position, from separately solved horn and box. Accepts a moved horn | Does not try positions by itself | **Refuses** our speakers: `REFUSED_MISSING_SOURCE`. The installed case carries design hash `bd126c15aabd`, its horn-alone solve `1f281e82bf3e`. It also wants a box solved without the horn |
| `alignment_study.py` | Compares alignment rules, finds where the sum cancels, explains the phase trap | One position | **Runs** if you pass the horn-alone folder. Gives 0.25 ms woofer delay at 900 Hz where geometry and flattened phase give 0.51. It reads the raw ideal sources, not made flat first. **Reconcile before trusting either** |
| `alignment_refinement.py` | Fine search of delay and level, 25 tolerance points | One position | **Unsupported**, same missing link |
| `crossover_study.py` | Bounded grid of crossovers on calibrated channels | One position, no moves | Not run |
| `quick_two_way.py`, page "Quick two-way" in the app | Pairing check in under a second | Says itself: no sum, no delay | Not run |
| `placement/frontier.py` | Which positions fit mechanically | No sound | Not run |
| `search/speaker_fitness.py`, `gui/data_installed_plan.py` | Place a horn at a wanted spacing | Default 220 mm, one value | Not run |

**In evidence and handoff folders:**

| Script | What it can do | Watch out |
|---|---|---|
| `docs/evidence/one_surface_2026-12-27/scripts/proportions.py` | Spacing against mouth height on paper | Ideal filter per frequency. One layout checked by a real solve: 1.82 against 1.83 dB |
| `docs/evidence/one_surface_2026-12-27/scripts/blend.py` | Free filter search, good words for the goal: one angle above the crossover, opening smoothly below | Position fixed |
| `docs/handoffs/two_way_six_2026-12-29/scripts/system_best.py` | Everything in the DSP free, also a sweep over the crossover | Position fixed. Vertical term is the horn alone from 2 kHz up. Needs files on the PC |
| `.../two_way_six_2026-12-29/scripts/place.py` | Legal positions, solve at any position | Solves need the graphics card |
| `.../two_way_six_2026-12-29/scripts/crossover40.py` | Looks for holes within +-40 degrees | Position fixed |
| `docs/evidence/reference_speaker_2026-12-14/scripts/speaker_loop.py`, `spacing_sweep.py`, `r6_spacing_estimate.py` | Shape and position searched together, December | Crossover locked at 833, 882, 980 Hz |
| `docs/handoffs/waveshaper_and_plates_2026-12-30/scripts/spacing_sweep.py`, `delay_check.py` | Spacing at 700 Hz, delay rule | One horn, horn not wrapped |
| `scripts/spacing_check.py`, `time_align.py`, `crossover_free.py` here | Spacing by four crossovers, delay from geometry, free filter search | Mine, one day old. Four fixed crossovers, one filter type in the spacing table |

**What is still missing:** the December map with free corners and a free crossover, judged on the whole beam map from 500 Hz up, for one-surface bodies, runnable without the PC, and known to every agent.

## What is probably valid, and what is not

| Claim | Status |
|---|---|
| Woofer delay = horn depth / 343 m/s, about 0.03 ms less | Two sessions found it independently, on three and five solved speakers, some of them the same. Simulation |
| Spacing 0.6 to 0.7 of a wavelength at the crossover | Two sessions, but both used paper moves and nearly the same measure |
| Moving a solved **horn** over a solved woofer on paper, mouth flush | **Good evidence:** 126 of 134 verdicts, see above. For the dip within +-20 degrees, not for lobes further out |
| Moving the **woofer** in a horn-plus-woofer solve, my method | **Weaker.** One layout matched to 0.01 dB, but B1 moved from 250 to 280 mm gave 2.22 dB where the solve says 1.90, at 1000 Hz 3.15 against 2.54. The December method is probably the better one. Compare them |
| Drawn distance = acoustic distance | **Doubtful.** 280 mm drawn acts like 253 to 287 near the crossover, 300 to 430 below 650 Hz ([numbers](spacing_check.txt)) |
| 265 and 240 mm for configurations 6 and 7 | **Start values only** |
| 400 to 600 Hz is best | From a score that does not see the vertical sum near the crossover |

## Suggested order. Change it if you find better

1. **Read** [05](05_NEXT_AGENT.md), the table above, and the owner's December rule on [spacing first](../../coordination/installed_system/REQUESTS/senior_2026-12-15_spacing_first.md).
2. **Test the paper move** against real solves of the same horn at different places. No new solve needed: 40 speakers are in `docs/evidence/two_way_solves_2026-12-29`, 29 of them with the horn alone.
3. **Reconcile the delay:** 0.25 ms from `alignment_study.py` against 0.51 ms. Same speaker, one right answer.
4. **Decide what "best combined response" means** before you search. Whole map from 500 Hz to 4 kHz, both planes, holes, lobes, tilt, on-axis level. Which existing score comes closest, what it misses.
5. **Research.** Questions: how do makers trade spacing against crossover? When does the acoustic centre leave the drawn centre? Which measure predicts what listeners hear from a vertical hole? Start from the sources in [04](04_SOURCES.md).
6. **Extend one existing tool, do not write an eleventh.** First candidate: `crossover_map.py`. Others: a position loop round `assembly-fit` or `blend.py`. Say why you chose it.
7. **Show the owner a map:** spacing across, crossover up, colour = quality of the whole map, delay written in, the buildable limit as a line. Then the beam maps of the best three.
8. **Only then propose solves,** and check afterwards how well the map predicted them.

**Good enough when:** a new horn and woofer go in, the map comes out in about a minute, nothing in the DSP is locked, it says which layouts to solve and how sure it is, and it has predicted at least three stored solves it had not seen.

## Branches and worktrees, checked on 2026-12-31

All 92 branches on GitHub, by file content. **Nothing about this job is missing from the combined branch.**

| Not merged, on purpose | What it is |
|---|---|
| `claude/system-v1-pass-a` (PR 77) | The one old branch with own code: case reader, job and permission layer. Closed on 8 December as replaced by the rebuilt system layer. No spacing or crossover tool in it |
| `claude/adoring-ramanujan-1m4b3g` (PR 75) | A horn profile checker, `meridian_sanity.py`, and pictures. Not about this job |
| About 20 others | Older versions of files we have, old plans, backups |

**Not visible from the cloud:** worktrees and unsaved files on the owner's PC, and `runs/` and `system_runs/`. One session noted untracked STEP files in `hornfab-build-lane`. On the PC, run `git worktree list` and `git status` in each before you call this complete.

## Integration: options to weigh, not decided

| Where | For | Against |
|---|---|---|
| Rule in `AGENTS.md`: no spacing, crossover or solve is proposed without the joint map | Every agent reads it | The file is long already |
| Skill `hornlab-system-integration`, or a new short one that runs the tool | Loads when the topic comes up, holds the commands | Only helps if it triggers |
| Row in `docs/START_HERE.md` and `docs/TOOLS.md` | First place agents look | Passive |
| Check in the tool: a solve plan without a map gets refused | Cannot be skipped | Needs code and care |
| Page in the app | The owner can play with it | More work, second step |

My lean, not a decision: one tool, one skill that runs it, one line in `AGENTS.md`, one row each in the two lists. Remove or mark the scripts it replaces.
