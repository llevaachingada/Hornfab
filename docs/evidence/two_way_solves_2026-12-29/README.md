# Solve data of the two-way speakers

Everything an agent without the owner's PC needs to read, rescore and continue the [six-horn work](../../handoffs/two_way_six_2026-12-29/README.md). 106 MB, 55 zips, one per speaker or horn. Simulation only, ideal driver.

## Start

```
python docs/evidence/two_way_solves_2026-12-29/solves.py restore
```

This puts the files where the scripts look for them (`runs/`, `system_runs/`, both ignored by git), checks every checksum, and never overwrites a file that differs. Then, with the project environment:

```
python -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py table
python -B docs/handoffs/two_way_six_2026-12-29/scripts/match.py
python -B docs/handoffs/two_way_six_2026-12-29/scripts/step2.py
python -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py check W1_12w      # builds new solver input, CPU
```

**Read first:** [which score fits the job](../../knowledge/SCORING_REFERENCE.md#which-score-fits-the-job). These horns are judged on their match with the woofer, H and V, not on the J a run prints.

## What is inside

| Folder | Contents |
|---|---|
| `step2/` | The eleven speakers of 2026-12-29. `W1_12w` = horn W1, 12-inch, `w` wrapped round the woofer, `p` plain. Speaker solve, horn alone to 12.7 kHz, shape, meshes, settings |
| `tune/` | Tuning toward the 12-inch: eight tuned speakers (`w2_1`, `w1_3h`, `w3_2` are the results; `w3_2S220` is W3 220 mm above the 12-inch, `w3_2T190` W3 190 mm above the 10-inch; `w1_1` failed, `w1_2` closes at the top, `w3_1` pinches in the throat), and `shapes_w1`, `shapes_w2`, `shapes_w3` with every shape tried: `wall.npy`, `meta.json` (what was asked, prediction), `curves.npz` (horn alone, both cuts and throat impedance; `curves_fine.npz` with the fine sweep), and `map.npz`, the wall map, where one was made. A map lets you price new steps without a GPU: `tune12.py price w2L15 "mm=1,rel=.01,lip=1.5,wlead=6"`. [How to use them](../../handoffs/two_way_six_2026-12-29/scripts/tune12.py) |
| `place/` | Finalists of [everything in the DSP free](../free_dsp_2026-12-29/README.md) on the dense grid: 51 frequencies from 40 Hz. The name says horn, woofer, spacing, mm further ahead |
| `december/` | The seven older speakers they are compared with |
| `step1/` | The 23-run GPU batch: 11 speakers (`spk_`) and 18 horn-alone solves (`horn_`). Wrapped 10-inch horns shaped for one angle from 900 Hz |
| `horns/` | The six original horns W1, W2, W3, B1, A1, A2 as first solved |
| `shared/` | Crossover searches of all speakers (`results.ndjson`), December's position table, the 10- and 12-inch cabinet meshes |

| File | Contents |
|---|---|
| `case/fields.npz` | Complete speaker, 28 frequencies, 300 Hz to 4 kHz. `pressure[frequency, source, cut, angle]`, complex; source 0 horn, 1 woofer, 2 port; cut 0 side to side, 1 up and down; angles -90 to 90, positive is up. Each source alone at unit normal acceleration, 10 m, no crossover applied. `balloon_pressure` is the full sphere |
| `case/case.json` | Position, box, mesh facts, clearances |
| `designs/<id>/response.npz` | Horn alone, 28 frequencies to 12.7 kHz: levels and complex pressure in both cuts, sphere, throat impedance `z_throat` (real part 1 = fully loaded) |
| `designs/<id>/design.json` | The exact inner wall as points in mm |
| `*.msh` | Gmsh meshes in metres. Tag 1 wall, 2 driver, 3 woofer cone, 4 port |

## Checked on 2026-12-29

Unpacked into a clean copy without the PC's folders: 351 of 351 files match, all scores and hand-over numbers identical to the PC, nothing read from outside the copy, solver input builds for four speakers, one crossover search gives the stored loss (1.99982). **Not checked:** Linux. The scripts are plain Python, but this ran on Windows.

**Added 16:10 ET:** the `tune/` folder.

## Not included

The archive of 42,169 horns (only its [best per cell](../../handoffs/two_way_six_2026-12-29/data/archive_elites.csv)), solver logs, and wall pressures. The wall map of the long-throat horn is in [`map_pilot.npz`](../../handoffs/gpu_runs_2026-12-29/results/map_pilot.json).

New speakers: add them on the PC, run `solves.py pack`, commit. Machine paths are stored as `@REPO@` and filled in on restore.
