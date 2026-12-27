# Reseed the horn families with the correct scoring (2026-12-08)

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

For a separate orchestrator. **Task:** review horn searches since about Nov 20, find the ones scored with the old rule, pick the
best seeds, and queue new CMA and Bayesian (BO) solves under the owner's real goal.

## The problem

The owner wants a horn that holds **one constant angle**, anywhere in H 75-85 and V 45-55. Most v11 briefs use a wide corridor (often
H 60-90, V 40-60) with no `objective.constancy`, so beam width can wander inside it with no coverage penalty. Their J values and "best"
horns do not answer the owner's question.

**Read first:** `AGENTS.md`, the [home goal](../evidence/home_goal_2026-12-08/README.md), `docs/knowledge/SIZE_POLICY.md`, and the skills
`hornlab-night-queue`, `hornlab-search-economy`, `hornlab-shape-check` and `hornlab-acoustic-grounding`.

**Brief:** `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml`. H and V equal, 500 x 390 x 300 mm, crossover
900 Hz, V scored from 1600 Hz. It is for 1.4-inch horns. Make a sibling for 2-inch or 1-inch; change only the driver and throat fields.

**Known limit:** steadiness is still modest. A random 45-55 beam costs about 0.5 J per plane. The scorer refuses a weight/tolerance ratio of
8 or more, because a horn with no measurable data could then score too close to a refused one. Raising it needs a reviewed
scorer change under a new version. Until then, **choose winners by measured wobble, not J alone.**

## Steps

1. **Audit.** List every search since Nov 20: family, brief, corridor, constancy (yes or no), valid solves, best size, and each plane's
   angle and wobble. Save it to `docs/evidence/reseed_2026-12-08/`.
2. **Rescore stored solves, no GPU.** Use Explorer's `home_fit_deg` with `one_per=kind` for every family, including horns up to 600 mm that could
   shrink. Rescore the top ones with the new brief through `objective.replay`. Report rows whose grid cannot be scored.
3. **Pick 6-10 seeds** from different families. Weigh wobble, angle, size, loading at 800-1100 Hz and the owner's favorites. Look at
   each shape; J alone has misled this project. Start with:
   - FAV-008 roll: `9df2eed7d038`, `521ba24f0c73` (500 x 390)
   - R-OSSE: `48a606bb82e8` (400 x 330), `770578deb98f` (360 x 337)
   - FAV-010 and FAV-009 relatives, narrowed to 500 mm
   - FAV-004: the steadiest favorite, but about 63 degrees wide and a 2-inch throat
4. **Build configs** with new names. Widen the knobs that control angle; an old optimum's tight box will not reach a new angle.
   `sigma0` about 0.1-0.2. Run `shape_check` and `search_preflight` on each.
5. **CMA first:** 100 valid solves per seed, about 35-80 minutes each. Use the exploration watchdog preset. Two CMA seeds for the best two families.
6. **BO second.** A BO study needs 100 or more solves of the *same task under the new brief*, so old solves cannot train it. After each
   family's CMA run, start TuRBO from that run's data with an equal budget. The studies route refuses unregistered v11 tasks
   (build lane package C). Register the task, or use the TuRBO arm in `tools/analysis/optimizer_benchmark.py`, which needs no admission.
7. **Verify** the top 3 per family on the finer grid. Wobble hides between screen points.

## Queue rules

- The live night is `runs/nights/audit_library_2026-12-08.yaml`. Its remaining searches already use the new brief: FAV-008 (CMA, TuRBO, random)
  and Crowe-X (same). Do not repeat them; add other families.
- **Write a new night file** and start it after the live one ends, with `queue.ps1 -WaitPid <runner pid> -WaitMatch audit_library`. Dry-run it first. One GPU
  job at a time, `HORNLAB_GPU_LOCK=refuse`.
- Do not edit search, solve, objective, bo, mesh or design code while a night runs. New configs and briefs are fine.
- Plan about 12-15 hours, best seeds first. Stop a family if 100 solves do not reduce wobble by at least 0.5 degrees.

**Done means:** the audit table, the seed list with reasons, a running queue, and a short report of the best horn per family with size, angle,
wobble and verify result. Target: both planes within 3 degrees at 500 mm or less; nothing stored does that today.

## Prompt

```text
You are the orchestrator for HornFab's reseed campaign. Read C:/Users/hunte/Hrns/hornlab-search/AGENTS.md, then
docs/handoffs/RESEED_CORRECT_SCORING_HANDOFF_2026-12-08.md in that folder, and carry it out. I approve new configs and briefs, about 12-15
hours of GPU solves queued after the current night ends, committing and pushing your configs and evidence to a new branch, a draft PR,
and up to two Sonnet subagents at medium effort. Do not stop or change the running night. Score for one constant angle within 5
degrees of 80 x 50, not for anything inside a range.
```
