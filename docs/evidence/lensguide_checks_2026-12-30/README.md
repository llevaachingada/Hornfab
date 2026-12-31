# Thin-channel wave shaping: CPU checks, 2026-12-30

**In one line:** the published idea works in calculation, it explains our R5 source test, and it does not give us a cheap score for open horns.

Simulation only. No GPU, no project solver, no print, no measurement. Belongs to the [Lensguide dossier](../../research/typologies/lensguide_1p_2026-12-30/README.md).

![Same horn at 16 kHz: plain walls let the wave stay flat and beam, 12 corrugations make it follow the walls](figures/wave_fields_16k.png)

## Results

| # | Question | Answer | File |
|---|---|---|---|
| 1 | Are two wall quantities (path stretch, gap thickness) enough for a perfect wave in a horn with curved side walls? | **Yes.** 0.00 dB and 0.0 degrees across the front, 1 to 20 kHz | [lens](results/lens.txt), mode `ideal` |
| 2 | Does a real corrugated surface get close? 36 mm in, 65 degree outlet, 261 mm path | **Yes.** Worst level difference to 20 kHz: none 12.3 dB, 3 crests 4.2, 4 crests 3.4, 6 crests 2.0, 9 crests 1.3, 14 crests 0.8 | [count](results/corrugation_count.txt) |
| 3 | Does the patent's own bend example reproduce? | **Mostly.** Spread across the front: bare 18.6 dB (patent: up to 20), one tall crest 39.7 (patent: no better). Five crests: 1.3 dB rms. Patent says "of the order of a dB"; our worst single frequency is still 4.5 dB | [patent_corner](results/patent_corner.txt) |
| 4 | Is 180 degrees plausible? | **Yes, with enough crests.** 165 to 180 degrees from 2 to 12.7 kHz with 6 crests, but a 10 dB spike at 16 kHz. It shrinks to 4.3 dB with 10 crests and 2.9 with 14 | [lens](results/lens.txt), [convergence](results/convergence.txt) |
| 5 | Our R5 test found that a curved source narrows the beam at 12.7 kHz. Real, or a sign mistake? | **Real.** An independent round-horn model gives 63 / 49 / 71 / 60 degrees, R5 gave 63 / 48 / 72 / 58 | [r5_and_harman](results/r5_and_harman.txt) |
| 6 | Does a delay pattern at the driver exit behave like a curved cap? | **Yes, the same.** 6.5 mm of edge delay makes the 36 mm throat worse: 38 to 44 degrees at 12.7 kHz | [delay_source](results/delay_source.txt) |
| 7 | How far in must a fitted front be carried on the R5 side wall? | **20 to 30 mm.** 20 mm holds 80 degrees to 14 kHz, 30 mm to 18 kHz. 10 mm does not help at 12.7 kHz | [handover_station](results/handover_station.txt) |
| 8 | Can only the first part be corrugated? | **Partly.** Beam at 16 kHz for an 80 degree horn: none 33, then 50, 59, 72, 74, all of it 84 degrees. What counts is that the wall has finished turning inside the insert | [insert_length](results/insert_length.txt) |
| 9 | Do plates that fill the throat raise loading at the crossover? | **No.** Resistance at 900 Hz becomes 0.89 to 1.05 times what it was. A plain 20 mm longer throat gives 2.4 times | [loading_fill](results/loading_fill.txt) |
| 10 | Is "path debt" a better beam predictor for open horns than our release rule? | **No.** Same or lower correlation and more bias on 1,095 stored horns | [path_debt_pool](results/path_debt_pool.txt) |
| 11 | Can the round-horn model of check 5 rank our horns? | **No.** On 79 pinched and strongly shaped horns the correlation for H at 12.7 kHz is -0.28. It fits R5 because that throat is nearly round | [launch_proxy_summary](results/launch_proxy_summary.txt) |
| 12 | How much do thin gaps lose? | 5 mm gap: 0.5 dB per 100 mm at 10 kHz, 0.7 at 20 kHz. 2 mm gap: 1.3 and 1.8 | [losses_and_budget](results/losses_and_budget.txt) |

![R5: our 3D solve and the round-horn check agree](figures/r5_check.png)
![Beam against frequency for four hand-over depths](figures/handover_station.png)
![Worst level difference against number of corrugations](figures/corrugation_count.png)

## How sure is this?

- **Mesh:** four times the unknowns changes check 2 and 4 by less than 0.05 dB and the beam by about 1 degree, 2 at 8 kHz ([convergence](results/convergence.txt)).
- **Sign:** in a wide open exit the same model follows piston theory within 3 degrees from 10 kHz up, and a convex source is wider than a flat one ([sign_check](results/sign_check.txt)). The narrowing in check 5 comes from the throat.
- **Path debt formula:** within 5 % of the exact paths up to 100 degrees of coverage, 17 % too high at 180.

## What these checks leave out

- Checks 1 to 4 and 8 treat the gap as infinitely thin and average across it. Plate thickness, the edges where plates start and end, and cross waves inside a gap are not in them.
- Check 8 also treats the open part after the insert as a flat 2D horn.
- Checks 5 to 7 are round horns without mouth or lip. They stop at the wall angle, so "80 degrees" means "the wall allows no more".
- Check 7 assumes a perfect, evenly loud front. It is a ceiling, not a design.
- Check 9 uses flat fronts and a simple mouth.
- Every source is ideal. A real 1.4-inch driver stops being a flat piston near 13 to 14 kHz ([KH-017](../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md)).

## Run it again

```
python -m venv scratchenv
scratchenv/bin/pip install numpy scipy matplotlib scikit-fem
scratchenv/bin/python docs/evidence/lensguide_checks_2026-12-30/scripts/run_all.py .
scratchenv/bin/python docs/evidence/lensguide_checks_2026-12-30/scripts/figures.py .
```

72 runs, 187 s on 4 cores, no failures. Used here: Python 3.13.18, numpy 2.6.0, scipy 1.18.1, matplotlib 3.11.2, scikit-fem 13.1.0.

**Hard rule 2 still holds.** The scripts state equations and let the public scikit-fem library assemble them. They are the record of a test. Do not import them into `hornlab_search/` and do not add scikit-fem to `.venv` without the owner.

`results/` holds what each script printed, unedited, except that `losses_and_budget.txt` was printed again after its number formatting was cleaned up and the formula check was added.
