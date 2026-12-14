STATE: DONE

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

OPEN 2026-12-13 18:52 ET — Lane A: rev6_queue1c finished 2026-12-12 12:23 exit 1; no queue controller; lock pid 39540 dead; no Julia host; GPU idle (VRAM 1065 MiB).
CLAIMED 2026-12-13 18:52 ET — HF chat.
DONE 2026-12-13 21:29 ET — A10 run. Home finalist `e914a2d42736`: **material failure** (H collapse, H rms 27.18°, V rms 9.57°). 21-design priority cohort: **21/21 material failures** (H rms 26.35–28.62°, V 9.23–11.79°, H collapse on every design). Dense audit at EPW_REF 8: 15/19 designs, **15/15 material failures**, 15/15 verdict agreement with ext, median Δrms −0.06° H / −0.18° V. Spend 2.56 GPU-h (+3.5 min over the 2.5 h limit: the design in flight at 21:22 finished 21:24:36), peak 4042 MiB, 0 spill, fused CUDA confirmed (`beat_cuda`, `cuda_fused`, `fused_cuda`, no fallback). Audit stopped at a design boundary on the owner's instruction; 4 designs remain (`A10/cohort_audit_remaining.json`, ~35 min, command in `GPU_COMMANDS.md` step 5). Not run: rough full-band / Gate R, A8, A7.7; results above ~11.6 kHz are ideal-source; EPW_REF 8 provisional. Receipt: `docs/evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md`.
HANDOFF 2026-12-13 21:29 ET — GPU free and clean: `gpu-clean` run, 0 `julia.exe`, no audit or memwatch process; `runs\.gpu.lock` still names dead pid 11324 and was left in place (never delete; dead holders are taken over). No PAUSE file exists for `rev6_queue1c`; the queue is **stopped** (`queue_state.json` state=stopped, 15 items pending: `seedcheck_*`, `seg_hl1_*`, `seg_hl3_*`, `q1c_identity_end`) because its controller exited 2026-12-12 12:23. Lane A must relaunch it — recipe in `A10_STATUS.md` §GPU handoff. Consequence for the gate's last build rule: **no horn from this cohort is ready to build on HF evidence**; all 21 fail above 8 kHz.
RESUMED 2026-12-13 21:31 ET — the queue lane took the GPU with a live `hornlab-search search --config examples/typologies/rolled_family_2026-12-12/roll_v2_80x60_cma32.yaml --mode screen --resume ...` (lock pid 30040, `julia.exe` host up). Not a Lane A process; Lane A left it untouched.

