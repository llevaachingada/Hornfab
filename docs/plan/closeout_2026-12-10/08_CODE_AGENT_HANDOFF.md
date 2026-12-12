# 08 - Handoff to the code agent (2026-12-10, 19:10 ET)

**SUPERSEDED EXECUTION ORDER:** Start with `10_SENIOR_QUEUE_RELEASE_AND_V12_VERIFICATION.md` (bounded queue release, three parallel lanes). This file is historical context; do not repeat completed phases or dispatch full V12/placement work. Governing owner decisions and contracts remain binding.

You run the **code phases** of this plan. A second agent (the queue agent) keeps working on the
GPU campaign in the **same checkout** at the same time. Read this page first, then `00_README.md`,
`AGENTS.md`, and only the runbook phases you take.

## Start state

- Checkout `C:/Users/hunte/Hrns/hornlab-search`, branch `task/closeout-scorer-queue-2026-12-10`
  (pushed). It contains the close-out plan, Phase S (upgraded Home scorer, D-21) and the AGENTS.md
  amendment for `search.fitness` / `mounting.aperture_blend_mm`.
- Phase S status: S.1 implemented, S.2 CPU gates done (`docs/evidence/closeout_scorer_2026-12-10/`),
  targeted tests 335 passed / 0 failed / 0 skipped (`runs/junit/closeout_phase_s_targeted.xml`).
  **S.3 (full offline suite) is yours and is the first thing to do.**
- `.opencode/oh-my-opencode-slim.json` is dirty and belongs to the owner (D-13). Never stage it.

## Your work, in order

**Queue-critical first (the GPU campaign waits on these; tell the owner when each lands):**
- Q1. S.3 full offline suite (below, item 1).
- Q2. Runbook 1.5 run-provenance sidecar (`provenance.json`), so the campaign records its code state.
- Q3. Runbook 5.1 / D-17: make both TuRBO failure modes refuse at dry-run (no TuRBO arm is queued until then).
Everything else (Phases 0-6) follows in runbook order. Keep each change small and tested; no edits to
imported `hornlab_search/` code once the owner launches the night.

1. **S.3** full offline suite: `.venv\Scripts\python.exe tools/agent/test_runner.py --full --junit runs\junit\closeout_S3_full.xml`;
   compare failing IDs with `runs/junit/baseline_2026-12-01.xml`. 0 new failures required. A new
   failure in `search/home_fitness.py`, `config.py` or `evaluate.py` is yours to fix (tests first).
2. Phase 0 steps 0.2, 0.5 (0.3 is done; 0.4 is the owner's).
3. Phases 1, 2, 3, 4, 5, 6 of `02_RUNBOOK.md` with the agent briefs in `04_AGENT_BRIEFS.md`
   (P, B, R, V, M, S, G, O, F). Phase 7.2 and `07_GPU_QUEUE_REFILL.md` are **not** yours.

## File ownership (both agents in one checkout)

| Owner | Paths |
|---|---|
| Queue agent (do not edit) | `docs/plan/closeout_2026-12-10/07_GPU_QUEUE_REFILL.md`, `docs/evidence/campaign_home_2026-12-11/**`, `docs/evidence/refill_home_2026-12-11/**`, `examples/typologies/home_refill_2026-12-11/**`, `examples/typologies/campaign_home_2026-12-11/**`, `examples/briefs/home_w400_2026-12-11/**`, `runs/nights/campaign_home_2026-12-11*`, `scratch/closeout_queue_2026-12-10/**` |
| Code agent | Everything the runbook phases 0-6 name, plus the plan files `00`-`06` and `08` |
| Shared, append-only | `docs/CONTINUITY.md`, `docs/ISSUES.md`, `NOTES_FOR_SENIOR.md` (add your own dated entry at the top; never rewrite the other agent's) |
| Ask first | `hornlab_search/search/home_fitness.py` (the queue depends on its exact behaviour; a change moves every fitness value) |

## Git rules for two agents in one checkout (owner-authorised exception, 2026-12-10)

- Stay on `task/closeout-scorer-queue-2026-12-10` until the owner says otherwise. **No branch
  switch, checkout, stash, rebase, reset, clean or `git add -A`/`.`** - each would move the other
  agent's files.
- Stage explicit paths only (`git add <your files>`), commit, `git pull --rebase` is NOT allowed;
  use `git push` and, if rejected, stop and tell the owner.
- Every pushed commit touches CONTINUITY and ISSUES (push rule).

## The one hard coupling: no runtime edits while a night runs

The night imports `hornlab_search` from this working tree. Before launch the queue agent will tell
the owner the night is starting. **From launch until `tools/night_status.py` shows no running job:**
do not edit any file under `hornlab_search/` that a search imports (search, solve, objective,
metrics, mesh, design, config) and do not run the full suite (RAM). Tests-only and docs work is
fine. This is the 2026-12-09 lesson: a mid-night edit created a mixed-implementation cohort.
Phase 1.5 (run provenance sidecar) should land **before** launch if possible so the night records
dirty state; tell the queue agent when it is merged.

## Stop rules

Same as the runbook: blocked twice on the same error -> stop that line, dated block in
`NOTES_FOR_SENIOR.md`, continue with an independent phase. Owner-reserved actions stay reserved
(deletion, merge to `main`, installs, uploads, production defaults, GPU launch, preset choice).
