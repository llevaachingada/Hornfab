# Six horns for a two-way with a 10- or 12-inch woofer

**Status 2026-12-29 18:30 ET: the ranking below is overtaken.** Everything here was compared near 833 Hz. With crossover, slopes and EQ free, every speaker is best at 400 to 600 Hz and two other horns win, **B1 and the long throat, over the 12-inch at 450 to 500 Hz**: [everything in the DSP free](../../evidence/free_dsp_2026-12-29/README.md). Use `system_best.py` and `place.py`. Steps 1 to 4 were done by 16:12 ET. Written 2026-12-29. Owner's question: which 5 or 6 horns get the wall-tuning method next, and how are they chosen and solved?
**Parent integrator:** the agent thread that takes this over. It alone commits and pushes. Branch: `claude/eloquent-mendel-inyaoo`.
Simulation only. Labels: **M** measured in our own solves, **P** predicted, not solved.

> **Correction, owner, 2026-12-29 11:57 ET: judge a horn by how well it matches the spread of the woofer it is used with, side to side and up and down.**
> The loss columns below cannot see that, and `home_w1_12k7_v1` (the J that `hornlab-search run` prints) works against it: it holds one side-to-side angle from 900 Hz.
> Rank with `scripts/match.py` (`two_way_match_r1`): `home_handoff_12k7_r3v50` of 16 December, with the match taken against the woofer actually used and in both planes.
> Report measure of this handoff, not project scoring. Never rank it against J, F, L or r3v50.

**No access to the owner's PC?** All solve data is in the repo: [restore it with one command](../../evidence/two_way_solves_2026-12-29/README.md).

## Result of step 4: the three picks tuned toward the 12-inch

![Before and after](figures/tune_maps.png)

| | Match score, before and after | At 12.7 kHz | Throat resistance at 830 Hz | Look at |
|---|---|---|---|---|
| **W2** (`tune_w2_1`) | 2.74 to **1.96** | 70 x 48 to 75 x 54 deg | 0.28 to 0.43 | Best of the three. Corners repaired. Two soft folds in the lower half |
| **W1** (`tune_w1_3h`) | 2.92 to **2.17** | 73 x 49 to 73 x 53 deg | 0.26 to 0.41 | Smoothest shape |
| **W3** (`tune_w3_2`) | 4.26 to **2.63** | 52 x 39 to 67 x 51 deg | 0.38 to 0.39 | Still 1.4 dB too narrow side to side near the crossover, set by its mouth |

- Hand-over in both planes: [before and after](figures/tune_pairs.png). How it was done, and what failed: [ledger L41 to L43](../../evidence/field_first_2026-12-29/LEDGER.md).
- W2 was also solved on a finer mesh: every width within 1 degree.
- **Not improved:** up and down all three still miss their woofer by about 3 dB below 1 kHz.
- **Decided, owner, 2026-12-29:** the nearly straight throat of 20 mm is fine. W1 and W2 get their loading from it. Without it W1 (`w1_a`) holds 77 to 79 deg to the top, with resistance 0.27.
- **The null up and down** comes from 250 mm spacing and from the crossover search, not from the wall: [cause, fixes and check](../../evidence/vertical_null_2026-12-29/README.md).
- **New crossovers, same horns, no solve** (17:30 ET): the hole in the up-and-down map shrinks from 7.6 to 2.0 % (W1) and from 9.6 to 2.0 % (W2), on-axis ripple gets no worse. [Maps](figures/crossover40_maps.png). Use `crossover40.py`, not December's search, for new speakers.
- **W3 closer** (`tune_w3_2S220`, `tune_w3_2T190`): the best up-and-down map of all is W3 with the 10-inch at 190 mm, crossed at 686 Hz. It matches its woofer worse.
- **Next, waiting for the owner:** a [low, wide 1.4-inch horn](../low_wide_horn_2026-12-29/README.md) 185 mm from the 12-inch. Proposal, nothing solved.

## Result of step 2: eleven speakers solved, three picks

![The three picks](figures/step2_picks.png)

| | Pick | Match score | Why | What tuning must fix |
|---|---|---:|---|---|
| 1 | **W1_12w** | 2.91 | Follows the 12-inch within 0.4 dB side to side. Clean shape. Best top octave of the openers: 73 x 49 deg at 12.7 kHz | Loading 0.26. Too wide up and down below 950 Hz |
| 2 | **W2_12w** | 2.74 | Lowest score, 0.5 dB side to side, 70 x 48 deg at 12.7 kHz | Corners 18 mm ahead of the top (shape rule). Loading 0.28 |
| 3 | **W3_12w** | 4.26 | Best loading of the horns that open up, 0.38. 1.4 dB side to side | Beam closes above 8 kHz: 52 x 39 deg at 12.7 kHz. 7 deg wobble |

- **The four W1 and W2 versions with a 12-inch (2.74 to 2.91) are a tie.** The wrapped ones were preferred because they hold about 6 deg more side to side and 5 to 7 deg more up and down at 12.7 kHz. The plain ones cross over slightly better (loss 1.34 and 1.39 against 1.46 and 1.54).
- **B1_12p scores better than W3 (3.98) and was still left out.** It is the steadiest and loads best (0.53), but it is 4.2 dB too narrow side to side and 6.1 dB up and down. Its 460 mm mouth decides that; a few millimetres of wall cannot.
- **W3's top octave can probably be won back (inferred).** B1 has the same 36 mm exit and holds 70 deg. The long-throat wrapped horn went from 52 to 70 deg at 12.7 kHz in three wall steps ([ledger L31 to L36](../../evidence/field_first_2026-12-29/LEDGER.md)).
- **Up and down, no horn follows its woofer** closer than 2.9 dB. At the crossover the speaker's own up-and-down beam is set by the spacing of the two drivers: a deep null about 30 deg below the axis.
- Every plot, both planes: [12-inch](figures/step2_12inch.png), [10-inch](figures/step2_10inch.png). Full table: [data/step2.md](data/step2.md).

## Answer (as written before step 2)

1. **Solve these six as complete speakers first, tune the best three after.** Tuning moves the wall a few millimetres. It cannot turn a horn that stays narrow into one that opens up toward the woofer; mouth width decides that.
2. **The horns that open up are the best lead.** They hand over to the woofer in one smooth line, and with the horn on its own EQ they lose least: 1.34 to 1.50 near 850 Hz, against 1.57 for `wrap051` and 1.77 for `wrap027` (M).
3. **Their weak spot is loading.** W3 is the one horn that opens up *and* loads well. It has never been solved with a woofer. Solve it first.

![Hand-over](figures/handover.png)

*Grey band: the 75 to 85 degree target. "Step in the hand-over": how far the blue line strays from one smooth curve, 600 Hz to 2 kHz.*

## The six

| | Horn | Why it is in | Weak spot | Outer size W x H x D, mm | Throat resistance at 830 Hz |
|---|---|---|---|---|---:|
| **W1** | `59e439151221` (from `88a8041e88b8`) | Opens up, clean shape, smooth hand-over with both woofers | Light loading, 66 deg at 12.7 kHz | 247 x 227 x 174 | 0.25 |
| **W2** | `be3333a6bd3b` (from `0c3b7f992827`) | Closest match to a 12-inch | **Breaks the shape rules:** corners 18 mm ahead, 21 % bulge. The tuning has to repair that | 266 x 231 x 204 | 0.25 |
| **W3** | `7e305d5ec4c2`, 36 mm exit | Opens to 100 deg at 900 Hz and loads well, clean shape | Solved to 8 kHz only, never with a woofer | 332 x 269 x 209 | 0.35 |
| **B1** | `ff_w29`, 36 mm exit | Steadiest beam and best loading we have, already tuned | Stays at 78 deg, does not open up. Never with a woofer | 466 x 311 x 244 | 0.53 |
| **A1** | `wrap051` family, not symmetric | Lower lip wrapped round a 10-inch. Its two tuned successors are waiting in the [GPU batch](../gpu_runs_2026-12-29/README.md) | Beam drops to 58 deg at 1.1 kHz and comes back | 472 x 298 x 192 | 0.13, long throat 0.39 |
| **A2** | `wrap027`, not symmetric | Best one wrapped round a 12-inch | Same drop, 65 deg | 469 x 297 x 196 | 0.12 |

W1, W2, W3 and B1 are left-right **and** top-bottom symmetric today. Step 2 also solves each of them **with the lower lip wrapped round the woofer**, so the asymmetric idea is tested on all six.
Reserves: `112940720ff8` (best at a crossover above 1 kHz, breaks shape rules), `9a43381972b6` (relative of the owner's FAV-009), `wrap054` (twin of `wrap051`).

## Finished speakers, rescored today (M)

| Speaker | Loss near 833 / 882 / 980 Hz, December way | Same, horn on its own EQ | Step in the hand-over, deg |
|---|---:|---:|---:|
| W1 + 10-inch | 1.74 / 1.74 / 1.76 | **1.37 / 1.40 / 1.52** | **3 to 4** |
| W1 + 12-inch | 2.00 / 1.96 / 2.53 | **1.34 / 1.38 / 2.19** | **3 to 5** |
| W2 + 10-inch | 1.84 / 1.82 / 1.88 | 1.50 / 1.52 / 1.64 | 4 to 5 |
| W2 + 12-inch | 1.73 / 1.78 / 2.37 | **1.39 / 1.44 / 1.95** | **2 to 4** |
| `wrap051` + 10-inch | 1.44 / 1.62 / 2.07 | 1.57 / 1.73 / 2.22 | 16 to 21 |
| `wrap027` + 12-inch | 1.74 / 1.99 / 3.78 | 1.77 / 2.16 / 4.07 | 7 to 10 |

- Lower is better. Real crossovers differ by up to about 35 Hz from the column heads; `scripts/two_way_set.py table` prints them.
- **Why two scores.** December's allows one shared EQ of +-6 dB, so it counts good loading as an error ([ledger L33](../../evidence/field_first_2026-12-29/LEDGER.md)). An active speaker has EQ per way. The second score is a scratch measure, not project scoring.
- **What the second score hides:** EQ can lift a lightly loaded horn, but the diaphragm then travels further. Always read it next to throat resistance.
- These are losses only. The beam penalty that is part of J 2.03 for `wrap051` is not in this table.

## How they were chosen

1. **Every stored horn, 42,169 of them, judged on the band it was solved in.** None was dropped for a missing top octave (owner's rule). A 36 mm horn was also read as its exact 1-inch copy.
2. **Sorted on two traits:** mouth height (how close it gets to the woofer) and beam width at 900 Hz (how well it meets it). Best horn kept per cell: `data/archive_elites.csv`.
3. **Then by hand:** shape rules, a legal place above the woofer, results as a complete speaker, and different types on purpose.

| Outer mouth width, mm | Beam at 900 Hz, deg | Mismatch to a 12-inch, dB | Loading, dB |
|---|---:|---:|---:|
| 200 to 260 | 116 | 0.8 | -3.6 |
| 260 to 300 | 108 | 1.3 | -3.2 |
| 300 to 340 | 100 | 2.0 | -2.9 |
| 340 to 380 | 99 | 2.2 | -1.2 |
| 420 to 500 | 78 to 80 | 3.5 | +0.2 |

Medians of 5,497 good horns (M). Narrow mouths open up but load lightly. That is the trade to beat.

**Target for the beam with a 12-inch:** 75 to 85 deg from 1.5 kHz up, then about 91 at 1,345 Hz, 114 at 1,070 and 115 to 140 at 900.

## CMA-ME: yes for choosing, no for driving solves

CMA-ME keeps the best design in every cell of a map instead of one winner.

| Use | Verdict |
|---|---|
| Pick different horns from the archive | **Yes.** The map above is the same idea and needs no solve |
| Make a menu from one tuned horn, on the fast linear model | **Yes, tested.** 16 stored solves, 12,000 model calls, 43 s, 47 of 64 cells filled (P) |
| Drive real 45-second solves or 4-minute speakers | **No.** It needs hundreds; our limit is 60 per search |

The test also proved point 1 of the answer: on FAV-013 the handles could move the beam at 1 kHz only between 72 and 76 deg. To try it: `scripts/menu_cma_me.py h15_fav13_wide`.

## Run it

Read `AGENTS.md`, "GPU / Julia hygiene", and skill `hornlab-gpu-job` first. One GPU job at a time. "GPU busy" means stop and wait.

**Step 1. The [GPU batch of 23 runs](../gpu_runs_2026-12-29/README.md) goes first.** It checks the two tuned wrapped horns (A1) and, with `map_pilot`, whether this PC can build the wall map itself. If its gate fails, stop and report. When it is done, take its speakers into this table:

```powershell
.venv\Scripts\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py adopt spk_long_throat spk_short
```

**Step 2. Eleven new speakers, nothing tuned yet.** `p` is plain, `w` is wrapped. Check without the GPU, then solve. About an hour in total (estimated from 4 minutes each in December). Each solve also takes the horn alone to 12.7 kHz, which closes W3's gap.

```powershell
.venv\Scripts\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py check
```
```powershell
.venv\Scripts\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py solve W3_12p
```

Look at that first one before going on: a sane loss and a horn response up to 12.7 kHz. Then:

```powershell
.venv\Scripts\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py solve W3_12w W3_10p W3_10w W1_12w W1_10w W2_12w B1_12p B1_12w B1_10p B1_10w
```
```powershell
.venv\Scripts\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py table
```

**Step 3. Pick three to tune.** At least one opens up, at least one is wrapped. **Rank by the match score** (`scripts/match.py`, then `scripts/step2.py` for table and plots), 12-inch speakers first. The loss with the horn on its own EQ only shows that the crossover works. Between horns that are close:

- step in the hand-over 5 deg or less
- throat resistance at 830 Hz, higher is better, 0.35 is good
- shape rules met, or repairable
- H 75 to 85 and V 45 to 55, steady to 12.7 kHz

These guide, they do not block. Show the owner the beam plots before tuning.

**Step 4. Tune them.**

| `map_pilot` | Route | Solves per horn |
|---|---|---:|
| Pass | Wall map: solve, read the map, one step of 1 mm near the driver, solve again (3 mm failed on W1) | 3 to 6 |
| Fail, symmetric horn | [Corner handles](../../knowledge/typologies/handle_lines_guide.md), `record_handles_corner_v1` | about 45 |
| Fail, wrapped horn | No route on this PC. The cloud session has the half model on its CPU | 3 to 6 |

**Update 2026-12-29 16:12 ET, step 4 is done, see the result at the top:** all three are built into `scripts/tune12.py` and proven on W1 ([ledger L41](../../evidence/field_first_2026-12-29/LEDGER.md)). Keep steps at 1 mm near the driver, solve half and full step, and check the winner with `sweep` ([ledger L42](../../evidence/field_first_2026-12-29/LEDGER.md)).

Three things were **not ready** and belong to this step:

- **The target.** Both routes aim at 80 deg from 900 Hz, which would *close* W1, W2 and W3 again. Aim at the woofer below 1.5 kHz. The target exists as `home_handoff_12k7_r3v50` in `docs/evidence/reference_speaker_2026-12-14/scripts/handoff_cma.py`; neither route is wired to it.
- **The listening angles.** `gpu_map.py` listens at 35 to 40 deg to the side. A horn that is 110 deg wide needs points at 50 to 60 as well.
- **The step chooser.** `sstep.py` and `hstep.py` in `docs/evidence/field_first_2026-12-29/scripts/wrap/` still contain folder names of the cloud machine. Do not port `fast3.py`: the project may not have its own solver (hard rule 2).

**Step 5. Prove the winner.** Solve it again as a complete speaker, then a fine check of the horn alone. Compare with its own untuned version from step 2.

## Traps

- Never rank J of one score against another, or `quality` in the CSV against anything.
- W3 has no data above 8 kHz yet. "Not solved" is not "bad".
- W1 and W2 numbers are at true 1-inch size. Their parents were solved enlarged by 18/12.7.
- The dry run may announce hours for models above 10,000 unknowns. That table is old: stored horns of 10,000 to 23,000 unknowns took about 2 to 9 minutes.
- At most 60 solves per search without the owner. No change to scoring, briefs, queues or digest-bound generator files.

## Checked, and not checked

| Checked today, CPU only | Result |
|---|---|
| All 11 new speakers: position, clearance, solver input | pass; one shape warning, W2 |
| Horn-alone dry runs, all 11 | pass, 4,832 to 12,524 unknowns, limit 24,000 |
| Scoring step on a finished speaker | gives back 1.73 / 1.78 / 2.37 |
| Losses of `wrap051` against December | same: 1.44 / 1.62 / 2.07 |

**Not checked:** `solve` has never run on the GPU, and `adopt` has not read a real batch result. No real driver, box air, print or measurement.

## For the owner

| Question | Recommendation |
|---|---|
| 10-inch or 12-inch first? | 12-inch. The horns that open up match it best |
| Driver exit | Keep both. 36 mm loads better, 1-inch gives the small mouths |
| Is a smooth hand-over worth less loading? | Decide after step 2, with W3 on the table |

## Hand back

- [x] `table` output and `data/handover.json`, new figures (`scripts/step2.py`, `scripts/picks.py`), the three picks with reasons
- [x] Status here and in the [register](../README.md), `docs/ACTIVE_STATE.md`, `docs/CONTINUITY.md`, `docs/ISSUES.md`
- [x] `tools/agent/docs_health.py` clean, commit, push, remote SHA compared, no leftover files of yours

| File | What |
|---|---|
| `scripts/two_way_set.py` | the six horns and 11 new speakers: list, check, solve, adopt, table |
| `scripts/archive_map.py` | the choice from the archive, CPU only |
| `scripts/menu_cma_me.py` | the CMA-ME menu |
| `scripts/match.py` | match with the 10- or 12-inch in both planes, for every solved speaker |
| `scripts/step2.py` | result table and hand-over plots, both planes |
| `scripts/picks.py` | sheet of the picks: shape and dispersion maps of the whole speaker |
| `scripts/figure.py` | the picture above |
| `data/` | archive map and hand-over curves |
