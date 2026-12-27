# Plan and runbook: spline handles on finished horns

Read [LEDGER.md](LEDGER.md) first. Do the first step that has no result there.


## Handover note for anyone joining (2026-12-26 20:20)
- **Nothing is running** (2026-12-27 03:05). Working horn: `h15_fav13` n 40, LEDGER L24. A second search with more room (`h15_fav13_wide`, L26) gained only 0.76 -> 0.71: do not widen the limits again.
- **To go on from a finished handle horn** whose handles sit at their limits: `scripts/rebase_config.py` freezes it as the new host. Pass `grid` as the last argument if the outside skin folds (L25).
- **Read in this order:** LEDGER L21 (four horns, one table), L22 (front-edge handles and why), the newest entry, then the rules below.
- **Rebuild any horn without the `runs/` folder** (it is not in git): take `configs/NAME.yaml`, put the `x` of the wanted line of `data/NAME.jsonl` into `seed_params` in the order of `data/NAME.keys.json`. Best lines: `h12_04d3` lowest `F`, `h12_x08_guard` n 32 (config `h12_x08`), `h12_fav13` n 30, `h15_fav13` n 40, `h15_fav13_wide` n 17.
- **Free to take without colliding:** the roll `b2d354d3d0f6` (needs its run from the owner's PC to freeze it), the throat-length handle (design notes in L16, not built; the owner set it aside, so ask first), a half-model version for `wrap051` (ask first).
- **Do not edit** `record_handles_family.py`, `record_handles_lip_family.py` or `lame_shell.py`: saved recipes are bound to their exact bytes. Add a new module instead.

## Rules (do not break)
1. **Few tokens.** Work inline. At most one or two narrow agents. Do not repeat the research; it is in `research/`.
2. Interpreter `.venv\Scripts\python.exe`. Work on `main` in this one folder. Other lanes write here too: stage only your own files by name, never `git add -A`.
3. One GPU job at a time. Check with step 3 below. Never close the owner's programs. Exit code 3 means busy: stop and wait.
4. At most **60 solves per search** (this first one: 50, owner 2026-12-26). More needs the owner.
5. Score with `home_w1_12k7_v1` (lower is better). Never compare it with J or `home_w1_v1` numbers. Report angle **and** wobble for H and V, and load.
6. One constant angle per plane: H 75-85, V 45-55.
7. Accept a horn only on a real solve, never on the prediction.
8. Always compare with the host solved with the **same mesh, wall and frequencies**.
9. Do not edit `record_body.py`, `geometry/edits.py`, `grid.py` or any existing family. They carry recipe digests.
10. Slice and look at a winner before praising it (`tools/horn_sections.py`). The score cannot see shape.
11. Every step ends with a ledger entry: what, why, command, run path, numbers, verdict, next. Log failures too.
12. Always search with `--bulge 8 --diag --diag-max 5`, and run `field_check.py HOST_DIR BEST_DIR` on every winner. The score sees only H and V (ledger L13).
13. Every push also updates `docs/CONTINUITY.md` and `docs/ISSUES.md` (new entry on top).

## Design
- **Host:** `04d3561b8b20`, run `runs/20261210T081511Z-screen-cb8e6f`, family `sculpted_rosse_dir_v2p`, 49 x 97 quarter grid, 36 mm exit, shell mode `normal`.
- **12 handles:** 4 places along the wall x 3 directions (H wall, 45 degrees, V wall). Value = mm moved along the wall normal, + = outward (opens the horn).
- **Along the wall:** cubic B-splines in arc length, fraction 0 at the driver, 1 at the lip. Knots 0.045 | 0.07 0.12 0.21 0.34 0.52 0.74 | 0.93. Centres about 0.13, 0.22, 0.36, 0.53 (40, 67, 107, 160 mm). Value, slope and curvature are zero at both ends, so the driver ring and the lip stay put.
- **Around the wall:** H = c2 - q/2, 45 deg = q, V = s2 - q/2, with c2 = cos^2, s2 = sin^2, q = 4 c2 s2. Same law as the parent family.
- **Names:** `g_h1`..`g_h4`, `g_d1`..`g_d4`, `g_v1`..`g_v4`. 1 = nearest the driver. All zero = host, bit for bit.
- **Code:** `hornlab_search/design/generators/record_handles_family.py`, kind `record_handles_v1`, with its own code digest.

## Optimizer
Linear model of the on-axis-normalised complex pressure (H cut, V cut) and of the throat impedance.
1. Solve the host. Solve each handle once at +2 mm: 13 solves. That gives the Jacobian.
2. Minimise the real fitness on the model inside a box of +-r around the best horn (start r = 2 mm, limit 6 mm).
3. Solve that horn. Correct the Jacobian with Broyden. Better: move there; r x 1.5 if the prediction was good. Worse: r x 0.5.
4. Repeat to 50 solves. If r falls under 0.3 mm, measure the Jacobian again at the best horn if 13 solves remain, else stop.

## Steps
| # | Step | Done when |
|---|---|---|
| 1 | Save findings, plan, ledger | committed and pushed |
| 2 | Family module, registry, tests, map row, card, geometry log | tests below pass |
| 3 | GPU check | under about 1.5 GB used, no lock |
| 4 | Host config with mesh policy; shape check | meshes; sections looked at |
| 5 | 50-solve run | `runs/spline_handles_2026-12-26/<name>/ledger.jsonl` has 50 rows |
| 6 | Analysis: host against best; dense-grid check of both | table and plot in the ledger |
| 7 | Control: the parent's own formula knobs, same optimizer, same count | same table |
| 8 | Other horns, see below | one ledger entry each |

### Commands
```powershell
# 2
.venv\Scripts\python.exe -m pytest tests\test_record_handles_family.py tests\test_family_registry_and_directional_throat.py tests\test_family_map.py -q -p no:cacheprovider
# 3
nvidia-smi --query-gpu=memory.used --format=csv,noheader
Test-Path runs\.gpu.lock
# 4
.venv\Scripts\python.exe -m hornlab_search.search.campaign_size_policy --config CONFIG
.venv\Scripts\python.exe tools\shape_check.py CONFIG
.venv\Scripts\python.exe tools\horn_sections.py CONFIG --png OUT.png
# 5 (resumes by itself: solved points are read back from ledger.jsonl)
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\handle_search.py CONFIG --name NAME --solves 50 --bulge 8 --diag --diag-max 5
# 6
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\read_search.py NAME
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\dense_config.py NAME   # writes runs/spline_handles_2026-12-26/dense/NAME_{host,best}.yaml
.venv\Scripts\hornlab-search.exe run --config runs\spline_handles_2026-12-26\dense\NAME_best.yaml --mode screen   # then NAME_host
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\field_check.py HOST_DESIGN_DIR BEST_DESIGN_DIR
# after any solve session
.venv\Scripts\hornlab-search.exe gpu-clean
```
`gpu-clean` kills Julia solver hosts. If Boundary Lab is open, do not run it.

## Decisions after step 6
- **Best beats the host by 0.25 deg or more worst-plane wobble on the dense grid, and H at 12.7 kHz rises clearly:** do step 7, then step 8.
- **Fitness better, but only by trading H against V or by dips between frequencies:** not a win. Log it. Add the missed frequencies and re-measure once.
- **No gain, and the predictions were good:** the 36 mm exit is the limit, not the method. Skip step 7 and go to step 8 with X08.
- **No gain, and the predictions were bad:** use +1 mm steps, or fit the model below 10 kHz only. Try once, then log.

## Other horns (step 8), in this order
State 2026-12-26 16:20: X08 done (ledger L14, L16). Beak done (L18), weak parent. FAV-013 done (L20). Front-edge handles on FAV-013 done, 0.76 (L24). The roll is left.
1. **X08** `570524569ede`, `runs/20261216T020641Z-screen-3b8eca`: 25.4 mm exit, already holds H 75-79 to 12.7 kHz. Weak: V wobble 4.8, load. Shell mode `grid`. The speaker leader wrap051 is this horn wrapped round the woofer.
2. **Beak** `867787ea0441`, `runs/20261209T224138Z-screen-b9bc90`: simple edits already helped, so the method must win here. Shell mode `grid`, host grid only 15 x 33.
3. **FAV-013** `e914a2d42736`, `runs/20261211T144842Z-screen-f95f7c`: owner's star, wants better high-frequency directivity. Same family as the first host.
4. **Roll** `b2d354d3d0f6`, `runs/20261214T050951Z-screen-586226`: the formula search had stalled. Shell mode `normal`.

## Traps
- Freezing with the wrong shell mode moves the rear wall up to 2.3 mm. Use the mode listed above.
- `runs/20261214T173647Z-screen-bccf9f` is a cached 1-inch answer. Do not cite it.
- A 12.7 kHz score of 700 means the solve stopped below 12.7 kHz.
- `record_for_design` resamples the grid. Use the family's own `resolve_grid` points.
- The load term is zero while Re z stays over 0.5. Read the load yourself.
