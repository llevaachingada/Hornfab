# Orchestrator handoff, 2026-12-08

> **Replaced, do not follow.** By the 2026-12-09 one, then the close-out package. Status checked 2026-12-26: [register](README.md).

For the agent that takes HornFab from here in a separate session. It covers two plans:

1. **Explorer:** [alignment plan](../plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08.md). Make it live over every solve and rank on what the owner wants.
2. **Build lane:** [parallel build plan](../plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md). Printable horns, drivers, Bayesian admission, GUI
   freeze, install check, data safety, small defects and repository cleanup.

**Read first:** `AGENTS.md`, then the [home two-way goal](../evidence/home_goal_2026-12-08/README.md). The goal is the owner's latest
word on what a good horn is, and it wins over any older plan or brief.

## The goal in four lines

- Each plane holds one **constant** angle. That angle may sit anywhere in H 75-85 and V 45-55 degrees.
- A beam that wanders inside the window must score far worse than a constant one. H and V count equally.
- About 500 mm wide at most, over a single 10-inch or 12-inch woofer, crossing near 900 Hz.
- Below the vertical knee, coverage widens smoothly and follows the woofer.

## Where things stand

| Item | State |
|---|---|
| Explorer opens on the goal, steadiness-first sort, near-copies folded | Done, `7188b223` |
| Explorer live over every solve | **Not started. First job** |
| Card pictures and horn-page charts | **Not done.** See "Explorer visuals" below |
| Horn + woofer library, 22 full-range GPU cases | Running overnight |
| Matched CMA / TuRBO / random benchmark | Running overnight |
| Design Intelligence | Works. Its steps are too small ([results](../evidence/di7b_larger_steps_2026-12-08/README.md)) |
| Build lane A-H | Not started |

**The overnight queue** `audit_library_2026-12-08` should end around 10:00 on Dec 9. Check with
`.venv\Scripts\python.exe tools/night_status.py --since-hours 24`. It imports code live from `C:/Users/hunte/Hrns/hornlab-search`, so do all work in
worktrees until it ends.

## Who does what

| | Orchestrator | Main session |
|---|---|---|
| Owns | `hornlab_search/explorer/`, `gui/server.py`, `gui/static/explorer*.js`, `examples/explorer_goals.yaml`, and everything the build plan lists | Night results, DI step sizes, horn + woofer analysis, optimizer benchmark, merging PRs |
| Leaves alone | The main-session files listed in build plan section 1 | The orchestrator's files and branches |

## Worktrees

| Folder | Branch | Work |
|---|---|---|
| `C:/Users/hunte/Hrns/hornfab-explorer` | `explorer-live-2026-12-08` | Explorer plan |
| `C:/Users/hunte/Hrns/hornfab-build-lane` | `build-lane-2026-12-08` | Build plan A-G |
| `C:/Users/hunte/Hrns/hornfab-cleanup` | `repo-cleanup-2026-12-08` | Build plan H |

Create each with the command in build plan section 2, starting from `origin/hornfab-all-2026-11-18`. One draft PR per branch. Merge order:
Explorer, build lane, cleanup last.

## Order

| Wave | Orchestrator | Workers |
|---|---|---|
| 1 | Explorer live index | A: buildable solid from FAV-001 · B: driver research · H 1-2: tag and inventory. Then Explorer visuals |
| 2 | Explorer goals and full scoring | A: the other horns, flange, split · D: GUI freeze · H 3-5 |
| 3 | Bayesian admission (C) | Explorer cards and driver-size lists · E: install check · H 6-7 |
| 4 | Horn + woofer library in Explorer, final checks | F: data safety · G: small defects · D: browser sweep |

This table replaces the one in the build plan. The plans hold the detail and acceptance tests. Three workers at a time, medium effort.
A is the hardest worker task: give it to your strongest allowed worker and check its geometry yourself.

## Explorer visuals (owner request, do in wave 1)

The owner called the card pictures and the isobar maps terrible. A small worker can do this. Files: `gui/static/` only.

1. **Card pictures.** `paintHorn` in `explorer.js` shows every facet and shades inside and outside alike. Draw a smooth solid horn with a
   clear mouth, rim and dark throat: small software z-buffer, smooth normals with a crease split, supersampled. No WebGL per card.
   Under 25 ms per card, drawn near the screen only, cached. An unfinished, unreviewed draft is
   `docs/evidence/explorer_alignment_2026-12-08/draft_explorer_thumb.js.txt`; it failed on `OffscreenCanvas`.
2. **Isobars.** Replace the blocky maps (`explorer.js`, about lines 940-975) with the run page's `isobarMap` from `charts.js`, as `app.js` uses it
   (about lines 6640-6700). Rainbow 3 dB bands, thin hairline contours. Say how many frequencies were solved.
3. **Every other chart** the run page shows for its best horn (`viewRunDetail` in `app.js`), where stored data supports it: response, DI, throat
   impedance, polars, globe, wall section, score terms, 3D balloon. Reuse the code; do not show a curve twice.
4. **Keep it fast.** Isobars first, the rest on scroll, the balloon on click, one data request per horn. Time the page before and after.

**Accept:** screenshots of a screened, a verified and a study horn at 1440 and 390 px in both themes; no console errors; run page unchanged.

## Explorer plan: finish these

The Explorer planner was stopped for usage limits. Its plan text predates the owner's correction. These saved results have not been
independently checked (`docs/evidence/explorer_alignment_2026-12-08/`, files 08-13):

- **Mouth height sets the vertical knee:** median 1564 Hz at 280-320 mm, 1198 Hz at 380-400 mm, 1046 Hz at 430-455 mm.
- **Spacing pulls the other way:** first vertical null at 900 Hz, tight 12-inch layout: 37 degrees at 300 mm, 32 at 390, 29 at 450.
- **Installed 12-inch cone,** median of 10 cases: V 121 and H 106 degrees at 900 Hz, 73 and 74 at 1600. The box widens the horn's V by about 5 degrees at 900.
- **Vertical ripple comes mostly from spacing and phase,** not beam mismatch: 2.5 dB in the real sum, 0.5 dB with phase dropped.
- **A stronger steadiness weight barely changes the top 20 stored horns.** Better horns need new searches, not only new scoring.
- **Full scoring:** 14,400 of 33,175 rows done, then stopped; the partial files are local. `12_full_score.py` resumes (owner approved, 3 processes).

Still to write: the final brief (draft `proposed_home_two_way_steady.yaml`), the below-knee rule, the recommended mouth height, how driver size
reaches the index, and a preregistered search plan for 500 mm horns under 3 degrees of wobble.

## Traps

- **J is not comparable across briefs.** Never rank horns from different briefs on J.
- **Coarse grids hide wobble.** Screen solves have about 3 points per octave. A 1 degree difference is not a ranking.
- **Generator files fingerprint themselves.** Editing one can make saved horns refuse to load.
- **Develop the live index against a copy.** Write its database inside your worktree and read `runs/` from the main folder. Never
  move `runs/explorer/CURRENT` or delete a generation: Design Intelligence evidence pins one.
- **Workers with long contexts die.** Give short scopes and an output file to append to.

## Finish

Hand back in `docs/handoffs/PARALLEL_BUILD_LANE_HANDBACK.md`: what works, the command that proves it, what failed, PR links. Every
push updates `docs/CONTINUITY.md` and `docs/ISSUES.md`.

## Prompt to start the session

```text
You are the orchestrator for HornFab. Read C:/Users/hunte/Hrns/hornlab-search/AGENTS.md, then
docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-08.md in that folder and the two plans it links, and carry them out. I approve the three
worktrees and branches it describes, pushing those branches and the pre-cleanup tag, opening one draft PR per branch, and up to three
Sonnet subagents at a time at medium effort. On the cleanup branch you may remove or archive tracked files as work package H describes.
Make all edits in the worktrees: an overnight GPU queue is importing code from the main folder. No GPU work. Do not merge, and delete
nothing outside the worktrees. Use the recommended defaults for open questions and keep going through the waves without waiting for me
unless you hit a stop condition in a plan.
```
