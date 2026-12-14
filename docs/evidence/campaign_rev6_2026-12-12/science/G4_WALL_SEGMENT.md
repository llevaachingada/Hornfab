# G4 wall-correction family - first segment read-out (27 of 260)

Lane B, 2026-12-13. `g4_v2p_wall_seed` (my new family,
`hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py`) ran in `rev6_queue1c` for
20.8 min and was **stopped with the night** at 12:22:58 ET (the `STOP` file and the queue `stopped`
state carry the same second; the job's `exit 1`/`exit_nonzero_no_cause` is that stop, not an internal
crash - the log has no traceback, all 27 rows are `ok`, no `speaker`/GPU failure).

Run `runs/20261212T170210Z-screen-b615db`: 27 valid rows, 0 refusals, 21 searched controls
(13 v2p body + 8 wall amplitudes), budget 260, fitness `home_w1_v1`.

## Result so far

| rank | n | design | F | J_v11 | H mean/rms | V mean/rms | worst | W x H x D (mm) |
|---:|---:|---|---:|---:|---|---|---:|---|
| 1 | 0 | `20247d07ab7e` (seed) | **0.68485** | 2.0026 | 77.47 / 1.77 | 50.84 / 2.14 | **2.143** | 479.2 x 317.1 x 274.7 |
| 2 | 9 | `42d35227eefe` | 0.77399 | 2.2742 | 77.78 / 2.43 | 51.63 / 1.96 | 2.434 | 472.5 x 333.0 x 286.3 |
| 3 | 16 | `ab2186bdfc07` | 0.77534 | 2.3270 | 77.49 / 2.39 | 49.41 / 2.14 | 2.386 | 478.0 x 317.8 x 290.6 |
| 4 | 19 | `f1e30ba51f71` | 0.78459 | 2.4163 | 78.84 / 2.13 | 50.87 / 2.42 | 2.425 | 481.1 x 324.6 x 276.6 |

- 23 of 27 rows are W1-eligible; the seed is inside both corridors and inside the product box.
- **The seed is still the best.** The zero-correction parent (all eight `g_wall_*` exactly 0.0) beats
  all 26 wall-modified candidates tried so far; the best wall candidate is 0.089 F worse and 0.29 deg
  wobblier. With 26 of 260 proposals that is not a verdict, but it is the honest reading.
- No bound is pinned in the top 6; the wall amplitudes in the contenders span the full +-1.8 range
  with no sign pattern (e.g. `42d35227eefe`: h 0.32 / -0.58 / 0.28 / -0.92, v -1.34 / -1.06 / 0.51 /
  -0.54), so the search is exploring, not pressing a limit.
- Rule 2 with 13/14 rows is not meaningful (best F 0.685 -> 0.775, i.e. no gain yet); the A.9
  checkpoint correctly says **STOP - segment 60 not reached**.

## What the first 27 rows do establish

1. The family builds and scores real horns: 27/27 `ok`, all with official W1 terms, sizes inside the
   Home envelope (472-486 x 311-333 x 275-297 mm), no geometry refusals.
2. Zero correction reproduces the parent bit-for-bit (the pre-registered parity test), and the search
   can move all eight wall amplitudes without breaking the envelope.
3. No evidence yet that a 4-station C2 wall bump helps: the parent is best. This is the same pattern
   the campaign saw on other body add-ons, and it is why the search must continue before anyone calls
   the family a win or a loss.

## Next step

**Resume the same run to the full 260** when the GPU is free: `search --resume <run> --budget 260`
(no re-bound, no config change; the STOP was the night, not the search). Do not add a second G4
config and do not change sigma0 or the wall bound on 27 rows. If it ends with the seed still best at
260, G4 is a negative result worth recording, not a family to promote.

## Not tested

- 26 of 287 proposes; no verify-class solve; no installed speaker solve.
- Whether the wall family can help a *different* parent (the search only sees one).
- The seed's own A.9 checkpoint uses the Home delta 0.11 and stopped for segment size, not for lack
  of gain.
