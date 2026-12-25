# HornFab and Boundary Lab: review and plan (2026-12-25)

**Status: STEP 1, THE LINK, IS BUILT (2026-12-25).** Next: one local session on the owner's PC tests it there and builds steps 2 to 4. It follows
**[05 The local run](05_LOCAL_RUN.md)**, whose Progress table is the current state.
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

**Not proven:** anything on the RTX 4060, anything on Windows, anything against a microphone.

## Decisions for the owner

| # | Decision | Recommended | Needed |
|---|---|---|---|
| 1 | Go ahead and build the link (WP1) | **Answered: yes, and built** | Done |
| 2 | Send the message to JW Sound (questions in 01, draft on your private page) | Yes | Before a search goes into the panel |
| 3 | One GPU test of their engine on the 4060, capped at one hour, when no night is running. If it passes, our engine copy is frozen, not deleted | Yes | **Given by starting the local run** |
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

Follow [05_LOCAL_RUN.md](05_LOCAL_RUN.md). Parent integrator: the local session the owner starts with it, from that moment on. Until then the cloud session on branch
`claude/happy-mccarthy-hhbfgp`, which stops pushing once the local one has started.
