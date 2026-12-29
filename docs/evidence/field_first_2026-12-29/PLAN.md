# Plan: put "send the wave back" to work

**Status, 2026-12-29: stage 0 done, PASS (0.463 on the GPU, [ledger L28](LEDGER.md)). Stages 1 to 4 wait for the owner's yes.** Why: [FINDINGS.md](FINDINGS.md). What was done: [LEDGER.md](LEDGER.md).

**Parent integrator:** the cloud Claude Code session that started this lane, branch `claude/eloquent-mendel-inyaoo`, draft PR 97. If it stops, the next agent that reads the ledger takes over and says so there. Only the parent integrator commits and pushes.

## The stages

| Stage | What | Who or where | Solves | Go on only if |
|---|---|---|---:|---|
| **0** | GPU solver confirms the new horn | Owner's PC, one command | 2 | score within 0.15 of 0.439 and clearly better than L24 (0.762), 45 degrees at 3 or less |
| **1** | One new source type in the GPU solver: a point source at a listening position | Solver fork, one agent | about 5 | reciprocity within 2 % of the loudest angle at all 23 frequencies, old results byte-identical |
| **2** | Wall-map module in the project | This repo, same agent | about 6 | the blind test below passes on the GPU solver |
| **3** | Free-wall search with 60 or more fields | Same | 3 to 6 per horn | real gain at least half of the predicted gain |
| **4** | New families overnight, then the whole speaker | Owner's PC | owner decides over 60 | |

**Simplest way to use it before stages 1 to 3 exist:** this cloud session runs the scratch code, 4.5 minutes per solve on 4 CPU cores, and hands finished horns to stage 0. Nothing in the project changes.

## Stage 0: confirm on the GPU (done, PASS)

**Easiest:** paste this into a Claude session on the PC that has the GPU.

```text
Fetch branch claude/eloquent-mendel-inyaoo and do stage 0 of docs/evidence/field_first_2026-12-29/PLAN.md: solve ff_w29 and ff_w29_dense on the GPU, compare with the dense solve of the working horn, and write score, H, V, 45 degrees and lowest throat resistance into LEDGER.md in that folder. Do not start while another GPU job runs.
```

**By hand:**

- [ ] Pull this branch. Check that no other GPU job runs.
- [ ] Solve the horn at the search frequencies:

```powershell
.venv\Scripts\hornlab-search.exe run --config docs\evidence\field_first_2026-12-29\configs\ff_w29.yaml --mode screen
```

- [ ] Then the fine check, 55 frequencies and a finer mesh:

```powershell
.venv\Scripts\hornlab-search.exe run --config docs\evidence\field_first_2026-12-29\configs\ff_w29_dense.yaml --mode screen
```

- [ ] Compare with the dense solve of the old working horn (spline ledger L24):

```powershell
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\field_check.py runs\20261227T020256Z-screen-a3004d\designs\e3f715270e27 NEW_DESIGN_FOLDER
```

- [ ] `hornlab-search gpu-clean`, then write score, H, V, 45 degrees and lowest resistance into the ledger.

If "GPU busy" and exit code 3 appears: stop and wait, do not retry in a loop.

## Stage 1: the listening source in the solver

**Try the cheaper way first (2026-12-29):** a small pulsating ball in the mesh does the same job with today's solver. Pilot: job `map_pilot` in the [GPU batch](../../handoffs/gpu_runs_2026-12-29/README.md). If it passes, this stage is not needed.

- **Where:** the project's fork `hornlab-beat-bem`, new branch from the pinned commit. Rules: [FORKS.md](../../guides/FORKS.md).
- **What:** for each listening point add one right-hand side made from a point source there. Same matrix, same factorization. Return the wall pressure for each point. Off by default.
- **Already there:** wall pressure output (`surface_traces=True`), several sources with one factorization (`velocity_sources`, up to 8), driver pressure. So this is a small addition, not a new solver.
- **Gates:** driver to listener equals listener to driver within 2 % of the loudest angle on two horns. Default results byte-identical. Fork test suite green.
- **If it fails:** use the pinned Bempp check solver on CPU, where it works today (about six times slower than the scratch assembly).

## Stage 2: the wall map in the project

- **What:** a module that takes `p`, `q` and any wall movement and returns the change of every angle and of the throat impedance. Port `scripts/three_d/map3.py` (the sharper reading) and `Carry3` from `flex.py`.
- **Do not port** `fast3.py`. It is a scratch assembly, and hard rule 2 forbids an own solver in the project.
- **Gates**

| Test | Pass |
|---|---|
| 12 archived handle probes of `h12_fav13` from one solve | correlation at least 0.98, slope 0.9 to 1.1 |
| Five really moved walls, 8 kHz | at most 5 % |
| The same at 12.7 kHz | at most 8 % |
| Throat impedance, same walls, up to 4 kHz | at most 5 % |

- **Trap:** with 6 elements per wavelength the plain formula is 7 to 40 % off at 8 kHz and up to 67 % at 12.7 kHz. Use the sharper reading or the gates will fail.

## Stage 3: free-wall search

- **Each step:** solve, read the table, choose the best step with the rules inside, freeze the new wall as a point grid with all handles at zero (`gpu_config.py` does this), mesh, solve.
- **Settings that worked:** 12 places x 5 around + 3 front edge. At most 3 to 4 mm per step. From a raw start 2.5 mm at the driver, growing to 10 % of the distance from it. Loading asked up to 0.7 from 826 Hz, weight 1.5. Listen at H, V, 45 and the corner direction (35). **Better: every 10 degrees around the axis.** With only these four the wobble moved to 20 degrees (ledger L27).
- **Rules inside:** centre bulge at most 8 %, corners at most 1 mm ahead in the fit (2 mm is the limit), wobble at 45 and 35 degrees at most 2.5, no dent deeper than 3 mm anywhere in a slice (string rule, `step4.py --hull`), H 75 to 85, V 45 to 55, smooth wall.
- **All 23 frequencies in every step.** Fewer let the top octave slip (ledger L18).
- **Stop when:** the real gain is under half of the predicted gain twice in a row, or under 0.02.
- **Always:** dense check of the winner. The map is a compass. No predicted score goes into a results table without the word "predicted".

## Stage 4: where it pays most

1. **New families overnight.** Ten textbook or archive starts x 6 solves = 60 solves, about 50 minutes at the 45 to 50 seconds per solve measured on the owner's PC. More than 60 in one search needs the owner.
2. **`wrap051`,** the horn in the best complete speaker. **Done on its parent, on CPU** ([WRAPPED_HORN.md](WRAPPED_HORN.md)): two versions, GPU check to come.
3. **One-surface speaker.** The map already covers a horn on its box with the woofer and the crossover. Next test: let the cabinet edge move too, 3 moved walls, same gates as stage 2.

## Decisions for the owner

| # | Question | Recommendation |
|---|---|---|
| 1 | Allow the listening source in the solver fork (stage 1)? | Yes |
| 2 | How much loading is worth how much beam? | Hold resistance at 0.5 or more from 826 Hz. It cost 0.02 in score on this horn |
| 3 | Which wrapped horn leads: A (short, best December score) or B (long throat, loaded)? | B |
| 5 | Report a second speaker score with the horn channel on its own EQ? | Yes, next to the December number |
| 4 | Is the look of the slices right ([picture](figures/working_horn_sections.png))? The pinch is half as deep, but from 80 to 150 mm there are more shallow dips | Confirm the sound first. If the look bothers you, limit the number of dips in the next step. The price is not known yet |

## Before handing back

- [ ] Ledger entry for every result, good or bad. New files listed in the README.
- [ ] `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit.
- [ ] `python tools/agent/docs_health.py` shows no problems.
- [ ] Commit, push, compare the remote SHA with the local one.
- [ ] `git status`: nothing left over, or name what is left and why.
