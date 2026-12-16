---
name: hornlab-directional-sculpt
description: Continue the RX-style directional-sculpt throat lane in hornlab-search - build throat-combination banks on the frozen E6 parent, queue and launch hash-pinned GPU screen / HF-sweep nights, apply the predeclared gates (neck node, H gain, beaming, DI, axis), and propose the next wave by coordinate pattern search. Use when asked to continue, screen, sweep, optimize or report on the directional sculpt / RX / photo-throat / H-pinch / V-channel horns, or when a wave night finished. Not for production optimizer campaigns or dispatch registration (owner-gated).
---

# hornlab directional sculpt (throat waves)

Orchestrator kickoff, commit plan and sub-agent work packages: `docs/handoffs/directional_sculpt_2026-11-29/` (start with 00_ORCHESTRATOR_KICKOFF.md).

What to do next = the ticket list (section 8) of `docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md` (owner brief: `docs/research/typologies/rx_freestanding_2026-11-28/07_OWNER_PROGRAM_BRIEF_2026-11-29.md`).
The runbook is the procedure: `docs/research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md`.
Background and results: `docs/knowledge/typologies/directional_sculpt_rx.md` (read its wave log first).

## The loop (every step is a command in the runbook, sections 3A-3I)
1. Wave YAML: `python -m tools.geometry.directional_wave_next --bank runs/<bank>... --wave N --out ...` (do not hand-pick values)
2. Build CPU: `python -m tools.geometry.directional_sculpt_throat_bank <yaml> --out runs/<bank>`
3. Queue: `python -m tools.geometry.directional_wave_queue screen --bank runs/<bank> --night <name>`; launch detached with
   `tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights <name> -Log runs\nights\queue_<name>.log"`
4. Gate 1: `python -m tools.analysis.directional_wave_gate screen --dir runs/<bank>_screen`
5. Ladder (promoted only): `python -m tools.geometry.directional_convergence_meshes --out runs/<bank>_ladder --epw 10 --throat-scale 0.75 --case ID=runs/<bank>/ID ...`
6. Sweep night: `directional_wave_queue ladder-sweep --bank runs/<bank>_ladder --night <name>`; launch
7. Gate 2: `python -m tools.analysis.directional_wave_gate sweep --dir runs/<bank>_ladder_hf_sweep`
8. Record the wave README + card wave log, then back to 1.
(`python` = `.venv\Scripts\python.exe -B`.)

## Production CMA -> metric BO (runbook sections 12-14)
- Registered family `directional_throat_v1` (knobs `g_dst_*`). Configs only via
  `python -m tools.geometry.directional_throat_cma_config <campaign> --seed N --start <name> --budget 40 --out ...`;
  then `tools\shape_check.py`; then a hand-written `kind: search` night (template in runbook section 12).
- After every tranche: `python -m tools.geometry.directional_cma_to_wave <runs> --top 4 --wave cmaA<k> --out ...`
  -> wave loop -> gate 2. CMA/BO J is 8 kHz-topped: only gate 2 makes a CANDIDATE.
- Metric BO only at >= 100 valid rows of task `dt_A_honly__home700_v11cd`, via the BAYESIAN_STUDIES_RUNBOOK and the
  bayes-venv; a refusal = record + STOP AND ASK.

## Hard rules
- Read `docs/knowledge/typologies/throat_constriction.md` and `docs/knowledge/GEOMETRY_LOG.md` before a wave; log each wave's choices and results there.
- One GPU job at a time; `HORNLAB_GPU_LOCK=refuse` (the queue tool sets it); launch from PowerShell, never Git Bash.
- Never re-solve E6_replay; never solve a duplicate mesh; never hand-copy hashes (the queue tool reads them).
- V-side constrictions only as study-only arms (owner D-1): id prefix `STUDY_`, never an incumbent or RX candidate.
- Never change a gate threshold, brief, scorer, mesher guard, `.venv` or the outward-only V guard. No git.
- An 8 kHz screen gain is not a result: only the sweep gates (G1-G5) decide `CANDIDATE`.
- STOP AND ASK the owner: a CANDIDATE passed convergence (runbook section 7), the search printed STOP, 4 waves without a
  CANDIDATE, all variants refused, `route_mismatch`, or anything needing a policy change (runbook section 9).
