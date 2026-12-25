# HornFab and Boundary Lab: review and plan (2026-12-25)

**Status: RESEARCH DONE, NOTHING BUILT, WAITING ON OWNER DECISIONS.** Docs and evidence only. No product code changed.

**Answer:** Boundary Lab is the test bench. HornFab is the designer and the memory. They give the same acoustic answers, and they already run
together. So don't fork Boundary Lab and don't pour HornFab into it. Put a HornFab panel on top, use their engine underneath, and pass one
speaker file between them.

## What was proven

On a small Linux machine without a GPU, 2026-12-25 (UTC). Details and logs: [evidence](../../evidence/boundary_lab_integration_2026-12-25/README.md).

| Test | Result |
|---|---|
| 11 horn types, our engine against theirs | Identical to four decimals of a dB (E1) |
| Our real search, solved by a Boundary Lab server | Scores within 0.003 (E5) |
| A HornFab search running inside the Boundary Lab window | Works. 4 tries in 61 seconds, score 14.0 to 8.7 (E9) |
| A whole speaker, our horn on their ported box, air inside included | Solved, about 7 s per frequency (E12) |
| Opening it in their app from a command | About 6 seconds (E13) |

**Not proven:** anything on the RTX 4060, anything on Windows, anything against a microphone.

## Decisions for the owner

| # | Decision | Recommended |
|---|---|---|
| 1 | Partner with Boundary Lab, no fork. Un-parks the plugin idea | Yes |
| 2 | Send the message to JW Sound (questions in 01, draft on your private page) | Yes, before building a panel |
| 3 | One GPU test of their engine on the 4060, capped at one hour, when no night is running | Yes |
| 4 | If it passes, new engine work goes upstream and our fork is frozen, not deleted | Yes |
| 5 | The thin panel and adapter may be GPL-3.0-or-later | Yes |

## Files

| File | For | What it is |
|---|---|---|
| [01_VISION_AND_OPTIONS.md](01_VISION_AND_OPTIONS.md) | Owner | The picture, five ways to do it, ideas, questions for JW Sound |
| [02_WHAT_EACH_TOOL_HAS.md](02_WHAT_EACH_TOOL_HAS.md) | Both | What we lack, what we add, what is built twice, every Boundary Lab function |
| [03_ARCHITECTURE_AND_CONTRACTS.md](03_ARCHITECTURE_AND_CONTRACTS.md) | Agents | Process layout, doors, unit conversions, identity, where each module goes, traps |
| [04_WORK_PACKAGES.md](04_WORK_PACKAGES.md) | Agents | Ordered packages with gates and stop rules, research questions, first hour |

## For the next orchestrator

Start with the "First hour" list at the end of [04_WORK_PACKAGES.md](04_WORK_PACKAGES.md). If no decision above is answered, stop and ask the owner.
Parent integrator for this packet: the cloud session on branch `claude/happy-mccarthy-hhbfgp`. For the work itself: the session the owner starts.
