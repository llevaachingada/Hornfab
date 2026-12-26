# HornFab and Boundary Lab: review and plan (2026-12-25)

**Status: STEPS 1 TO 4 ARE BUILT AND TESTED ON THE OWNER'S PC (2026-12-25).** The link, the panel, whole speakers and last night's horns. The Progress table in
**[05 The local run](05_LOCAL_RUN.md)** has the proof for each. Waiting for the owner: merging the pull request, and the decisions below.
[How to install and use it](../../guides/BOUNDARY_LAB_LINK.md).

**Owner direction, 2026-12-25:** Boundary Lab is the base software and the main window. HornFab extends it. The browser app may stay.

**Answer:** a HornFab plugin inside Boundary Lab, no fork. Horns go in with one click, Boundary Lab solves them, solves come back scored. HornFab keeps
running in the background as library, goals, scoring and night runs.

## What was proven

On a small Linux machine without a GPU, 2026-12-25 (UTC). Details and logs: [evidence](../../evidence/boundary_lab_integration_2026-12-25/README.md).

| Test | Result |
|---|---|
| Horn from the browser app into the open Boundary Lab window | Drawn 2.9 s after the click (E14) |
| Solved with their button, back to HornFab with a score | Works, and so does an edit made there (E14) |
| Our horn and their ported box in one project, saved and reopened | Works, both tabs live (E15) |
| A solve HornFab already had, opened there with its plots drawn | Works for one horn (E16) |
| **The finished link:** three horn types and one changed horn, there and back | Same mesh, score within 0.001, beams within 0.001 dB (E18) |
| 11 horn types, our engine against theirs | Identical to four decimals of a dB (E1) |
| The browser app inside their window | **Crashed here.** It stays in the normal browser (E17) |

On the owner's Windows PC and RTX 4060, the same day:

| Test | Result |
|---|---|
| The link's gate | 29 of 29 lines, beams within 0.0005 dB, scores within 0.0001 (E26) |
| Boundary Lab's engine against ours | Same answers and memory, a whole candidate in 0.77 to 1.08 times our time (E27) |
| Horn list, types and goals in the panel | 60 of 76 types usable, 15 goals (E28) |
| December's best speaker with its crossover | Summed response within 0.099 dB with box air off (E29) |
| Last night's five best horns | Open in about a second each, plots drawn (E30) |

**Not proven:** anything against a microphone, a packaged Boundary Lab, a box with lining.

## Decisions for the owner

| # | Decision | Recommended | Needed |
|---|---|---|---|
| 1 | Go ahead and build the link (WP1) | **Answered: yes, and built** | Done |
| 2 | Send the message to JW Sound (questions in 01, draft on your private page) | Yes | Before a search goes into the panel |
| 3 | One GPU test of their engine on the 4060, capped at one hour, when no night is running. If it passes, our engine copy is frozen, not deleted | Yes | **Done: it passed** |
| 5 | Let nights use their engine (WP6). It needs an amendment to the frozen contract | Yes, after a short side-by-side night | Any time |
| 6 | Let a night write its five best horns for Boundary Lab as its last step. One command, no solving | Yes | Any time |
| 4 | The thin plugin may be GPL-3.0-or-later | Yes | Before it is shared |

## Files

| File | For | What it is |
|---|---|---|
| [01_THE_PATH.md](01_THE_PATH.md) | Owner | The picture, what you do, four steps, limits, ideas, questions for JW Sound |
| [02_WHAT_EACH_TOOL_HAS.md](02_WHAT_EACH_TOOL_HAS.md) | Both | What we lack, what we add, what is built twice, every Boundary Lab function |
| [03_ARCHITECTURE_AND_CONTRACTS.md](03_ARCHITECTURE_AND_CONTRACTS.md) | Agents | Process layout, doors, the link, unit conversions, identity, where each module goes, traps |
| [04_WORK_PACKAGES.md](04_WORK_PACKAGES.md) | Agents | Ordered packages with gates and stop rules, research questions, first hour |
| **[05_LOCAL_RUN.md](05_LOCAL_RUN.md)** | The local session | Stages, commands, pass lines, what never to do, progress |

## For the next orchestrator

[05_LOCAL_RUN.md](05_LOCAL_RUN.md) is done; its table has the state of every stage. What is left is in [04](04_WORK_PACKAGES.md), and none of it is authorised yet. The parent integrator of the local run
was the local Claude Code session on branch `claude/happy-mccarthy-hhbfgp`.
