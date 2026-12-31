# GPU batch: 23 runs from the wall maps

**Status: DONE 2026-12-29 12:28 ET.** 23 of 23 solved, gate and `map_pilot` passed: [results](results/RESULTS.md), [ledger L39](../../evidence/field_first_2026-12-29/LEDGER.md). These horns were shaped for one angle from 900 Hz, not for the woofer match ([why that matters](../../knowledge/SCORING_REFERENCE.md#which-score-fits-the-job)). Written 2026-12-29 for the Claude session on the owner's PC. The owner asked for these runs to be executed on the GPU.
**Parent integrator:** the session on the PC that runs this batch. It is the only one that commits results. Branch: `claude/eloquent-mendel-inyaoo`, pull request [97](https://github.com/llevaachingada/Hornfab/pull/97).

![New shapes](shapes.png)

## What it answers

| Jobs | Question | Why it matters |
|---|---|---|
| 1. `spk_long_throat`, `spk_short`, two fine checks | Does the GPU agree with the CPU on the two finished wrapped horns? | Nothing after this counts if it does not |
| 2. `spk_lt_vert`, `_lt_xo`, `_lt_load`, `_lt_big`, `spk_sh_score` | Which wish gives the best complete speaker? | Five new horns, each one wall step from a solved one |
| 3. `lt_round`, `sh_beam`, `fa_load`, `fa_beam` | Same, horn alone. `fa_` is the working FAV-013 | Can FAV-013 get loading 0.62 instead of 0.51 and stay under 0.5? |
| 4. `map_pilot` | Can this GPU build the wall map itself, with no solver change? | If yes, the whole method runs on the PC |
| 5. `len_`, `top_` ladders | What does each millimetre of throat length or mouth height buy? | Needed for the one-surface speaker |
| 6. `spk_long_S230`, `S240`, `back10`, `fwd15` | Where should the long throat sit on the box? | December only had the short horn in this position |

Each design is a fixed horn, not a search. 16 horns, 11 speaker positions, 23 jobs, about 3 hours (**inferred** from 3.9 s per frequency at 8,800 unknowns and about 4 minutes per speaker; not measured for this batch).

## Run it

From the repo root on the PC. Read `AGENTS.md`, "GPU / Julia hygiene", first.

1. Get the branch. Commit or stash nothing that is not yours; if the tree is dirty, stop and tell the owner.

```powershell
git fetch origin claude/eloquent-mendel-inyaoo
```
```powershell
git switch claude/eloquent-mendel-inyaoo
```
```powershell
git merge --ff-only FETCH_HEAD
```

2. Write and check the configs. No GPU. Must end with `ALL OK`.

```powershell
.venv\Scripts\python.exe -B docs\handoffs\gpu_runs_2026-12-29\make_configs.py --check
```

3. Put the night file in place and dry-run it. Must list 23 jobs and no `MISSING`.

```powershell
Copy-Item docs\handoffs\gpu_runs_2026-12-29\night.yaml runs\nights\gpu_runs_2026-12-29.yaml
```
```powershell
.venv\Scripts\python.exe tools\run_campaign_night.py --night runs\nights\gpu_runs_2026-12-29.yaml --dry-run
```

4. Check that no other GPU job or night runner is alive (skill `hornlab-gpu-job`). If one is, wait for it. Then launch detached:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights gpu_runs_2026-12-29 -Log runs\nights\queue_gpu_runs_2026-12-29.log"
```

5. **Gate after the first two jobs.** Open `results/spk_long_throat.json` and `results/spk_short.json`.

| | December score | Horn on its own EQ | Throat resistance at 826 Hz |
|---|---:|---:|---:|
| Long throat, expected | 2.48 | 1.92 | 0.39 |
| Short horn, expected | 1.80 | 1.98 | 0.12 |
| Pass | within 0.10 | within 0.10 | long throat above 0.35 |

If one is outside, create the empty file `runs\nights\gpu_runs_2026-12-29\STOP`, let the running job finish, and report. Do not tune anything to make it fit.

6. When the queue is done, collect everything. No GPU.

```powershell
.venv\Scripts\python.exe -B docs\handoffs\gpu_runs_2026-12-29\report.py
```

A single failed job does not stop the others. Read its log in `runs\nights\gpu_runs_2026-12-29\`, fix the cause if it is in this folder, and run it again under a new id. Rerunning a job that is `blocked` by a busy GPU is fine once the GPU is free.

## Hand back

- [x] `results/` (`RESULTS.md`, `results.json`, one file per speaker, `map_pilot.json` and `.npz`)
- [x] `runs\wrap_speakers_2026-12-17\spec\wrap051.json` copied to `docs/evidence/field_first_2026-12-29/data/`, plus `wrap051.done.json` if it is there. That horn is not in the repo yet
- [x] One new entry in the [ledger](../../evidence/field_first_2026-12-29/LEDGER.md) (next free number), one in `docs/CONTINUITY.md`, `docs/ISSUES.md` updated, status here and in the [register](../README.md)
- [x] `python tools/agent/docs_health.py` clean, commit, push to the same branch, check the remote SHA, no leftover files of yours
- [x] Baseline and peak VRAM from the night summary next to the times

Do not change scoring, queues, briefs or project code for this batch. Do not merge the pull request.

## How to read the result

| If | Then |
|---|---|
| Predictions within 0.10 (home score) and 0.05 (speaker on its own EQ) | One wall step can be trusted without a solve in between |
| Best speaker | Lowest score with the horn on its own EQ among horns with resistance of 0.35 or more. Within 0.05 of each other: take the better loaded one. Report December's score next to it |
| `map_pilot` PASS | Next batch: solve, map, step, solve, all on the PC. No new source type is needed in the solver |
| `map_pilot` FAIL below 7 kHz | Send `map_pilot.npz` back, the cloud session compares it frequency by frequency |
| Ladders | Plot resistance at 826 Hz and width at 12.7 kHz against throat length, up-and-down width at 1 to 2 kHz against mouth height |
| A position beats 220 mm spacing by more than 0.05 | Use it for the next wall step, the woofer then hears a different horn |

## What is predicted

All values are in `plan.json`; `report.py` prints them next to the results. **CPU solve** = solved, **map** = predicted from the wall map, not solved.

| Horn | Home score | R at 826 Hz | December score | Own EQ | Basis |
|---|---:|---:|---:|---:|---|
| `wr_long_throat` | 0.98 | 0.39 | 2.48 | 1.92 | CPU solve |
| `wr_short` | 1.60 | 0.12 | 1.80 | 1.98 | CPU solve |
| `lt_vert` | 0.87 | 0.39 | 2.52 | 1.90 | map |
| `lt_big` | 0.91 | 0.43 | 2.59 | 1.90 | map |
| `lt_load` | 1.00 | 0.48 | 2.71 | 1.95 | map |
| `lt_xo` | 1.03 | 0.40 | 2.45 | 1.88 | map |
| `lt_round` | 0.99 | 0.39 | 2.60 | 1.93 | map |
| `sh_score` | 1.56 | 0.12 | 1.73 | 1.92 | map |
| `sh_beam` | 1.46 | 0.12 | 1.80 | 1.95 | map |
| `fa_beam` | 0.37 | 0.51 |  |  | map |
| `fa_load` | 0.48 | 0.62 |  |  | map |

The ladders and positions have no prediction. Expect more loading and a narrower top octave with a longer throat (about 0.6 degrees per mm at 12.7 kHz, [ledger L31](../../evidence/field_first_2026-12-29/LEDGER.md)). **That did not come true, see [L40](../../evidence/field_first_2026-12-29/LEDGER.md).** They are raw: the wall was not refitted, so their beam scores will be worse on purpose.

## Checked here, without a GPU

| Check | Result |
|---|---|
| All 16 horns: size policy, shape, solver mesh | pass, 20,605 to 22,699 triangles (`fa_`: 10,547 and 11,525), cap 24,000 unknowns |
| All 11 speaker positions | at least 12.4 mm to the box (limit 11.5) and 33.3 mm in front of the cone (limit 31.5) |
| Night file | dry run lists 23 jobs, nothing missing |
| `gpu_map.py`, whole route, with the CPU solver in place of the GPU | slopes within 0.5 % of the known map at 900 Hz, 2.3 and 4.8 kHz, 2.0 % at 10 kHz |
| `gpu_map.py`, real solver package and settings, fake solve | runs to the end, the gate fails on fake numbers as it should |
| `speaker.py`, up to the solve | geometry, position and mesh fine; stops at the cabinet mesh, which is only on the PC |
| `speaker.py`, scoring part on a solved speaker | 2.479 and 1.915, equal to the known values |
| `report.py` on known responses | gives back 0.983 / 0.39 and 1.599 / 0.12 |

**Not checked:** anything on a GPU. The two scripts have never run through a real GPU solve.

`fa_load`: the mesher notes that the outer shell gets tight (0.74 mm wanted on 3 of 95 rings). It meshes and passes the shape check; look at the outside of the throat before printing it.

## Files

| File | What |
|---|---|
| `plan.json`, `horns.npz` | the 16 horns (points in mm), positions, predictions |
| `make_configs.py` | writes normal project configs to `runs/gpu_batch_2026-12-29/configs/` |
| `night.yaml` | the job list, most useful first |
| `speaker.py` | one complete speaker, December's own solve and score, then the second view with the horn channel on its own EQ (not an official score) |
| `gpu_map.py` | the wall-map pilot: a 20 mm ball at 10 m plays back into the horn. Scratch test, not project solver code |
| `map_reference.npz` | the CPU map it is compared with |
| `report.py` | collects results next to predictions |
