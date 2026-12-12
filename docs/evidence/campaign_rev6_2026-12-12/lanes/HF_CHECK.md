STATE: WAITING

# High-frequency check: paused work that restarts by itself

Owner-approved 2026-12-12. Only Lane A changes the STATE line (first line of this file).
States: `WAITING` -> `OPEN` -> `DONE`, or `BLOCKED` with a reason below.

**What it is.** Step A10 of the HF speed project: do the top horns still hold their angle above 8 kHz? About 2 GPU hours.
Worktree: `C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hf-research`.
Instructions there: `docs/handoffs/HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md` (A10, A11).
Commands: `research_runs/hf_speed_2026-12-11/laneA/GPU_COMMANDS.md` (the HF agent keeps the A10 part current).

## When Lane A opens it

At the first job boundary after **either**:
1. the first two Queue 2 segments have finished; or
2. Queue 2 is still blocked and no approved Rev 6 GPU job is ready. An idle GPU should do this work.

It must also finish before any horn or speaker is called ready to build.

## How

1. Lane A pauses between jobs, confirms the GPU lock is free, sets `STATE: OPEN`, and adds the time below.
2. If the HF chat is alive, it sees OPEN, writes `CLAIMED <time>` below, and runs A10.
3. If nothing is claimed within 15 minutes, Lane A runs the A10 commands itself, in order.
4. Horns, in order: Home `e914a2d42736`, the best speaker from Queue 2, then the best new shapes.
5. Hard limit: 2.5 hours from OPEN. At the limit, start no new solve; let the current one finish.
6. Lane A then sets `STATE: DONE` (or `BLOCKED`), removes its PAUSE and confirms the queue resumed. It does this even if A10 failed.
7. Lane B reviews the result. A horn that fails above 8 kHz is not called ready to build. Results above about 11.6 kHz assume an ideal driver and must say so.

If the A10 commands are missing or fail twice, set `BLOCKED`, resume the queue, and write NEEDS_OWNER. Never hold the queue for it.
The remaining HF speed tests (A7 bench, A8 cross-check) wait until Rev 6 is finished. No push.

## Log

