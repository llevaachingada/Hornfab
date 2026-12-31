# MacDonald's method, rebuilt and tried at our size: CPU checks, 2026-12-30

**In one line:** his published curves come out again from an independent rebuild, and one pass of his recipe takes our first waveshaper from 10.7 dB to 3.5 dB of unevenness at the slot, up to 16 kHz. That is about as good as his own part.

Simulation only. No GPU, no project solver, no driver, no print, no measurement. Belongs to the [waveshaper and plates handoff](../../handoffs/waveshaper_and_plates_2026-12-30/README.md).
Source: L. MacDonald, *Metric-based optimisation of acoustic lenses and waveguides*, University of Salford, 2022, [record](https://salford-repository.worktribe.com/output/1319650/metric-based-optimisation-of-acoustic-lenses-and-waveguides). Read in full, [PDF](../../handoffs/waveshaper_and_plates_2026-12-30/library/MacDonald_2022_Metric-based_optimisation_of_acoustic_lenses_and_waveguides.pdf). The repeat loop comes from the [2023 paper](../../handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md).

**Want to check this folder?** Run [verify.py](scripts/verify.py), then follow [06_VERIFY_AND_CONTINUE](../../handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md).

![The rebuild against his charts](figures/his_vs_ours.png)

## Results

| # | Question | Answer | File |
|---|---|---|---|
| 1 | Does his method come out again? Four shapes, bare, rippled, rippled with gap trim | **Yes.** Median difference to his charts 0.1 to 1.0 dB over twelve curves. One single peak of his is missing here: 11 dB at 3 kHz, ripples only, ring to slot | [his_shapes](results/his_shapes.txt), [his points](data/his_chart_points.csv) |
| 2 | And his ring-to-slot part in real 3D, 1.5 mm gap? | **Yes.** 16 dB bare, 3.7 dB at worst corrected, at 11.8 kHz. He reports 3 dB "around 11kHz". Without the gap trim 4.2 dB | [his_part_in_3d](results/his_part_in_3d.txt) |
| 3 | Gap trim from the smooth or from the rippled sheet? | **From the smooth one.** It gives his 0.91 to 1.25 range (his Figure 86) and near zero error below 5 kHz. Taken from the rippled sheet it does little | `verify.py gap` |
| 4 | Does a ripple in a real gap add the path it shows on paper? | **Less.** About `1 - 2.2 x (gap / ripple length)^2` of it at low frequency. Gap 5.4 mm with 20 mm ripples: 85 %. Above a quarter wavelength of gap it changes with frequency | [thick_ripple](results/thick_ripple.txt) |
| 5 | Our waveshaper, thin sheet, one pass: ring 40, slot 95 mm on a 50 degree arc, depth 85 | Worst of 60 frequencies to 20 kHz: 5 or 6 ripples 2.0 dB, 4 ripples 3.6, 3 ripples 6. **8 ripples: 0.7 dB to 16 kHz** | `verify.py sheet`, [repeat_loop](results/repeat_loop.txt) |
| 6 | The same with a real gap, in 3D, to 16 kHz | Bare 10.7 dB and 5.9 mm at worst. **5 ripples, 4 mm gap, 121 frequencies: 3.5 dB and 1.8 mm, a quarter dB at half of them.** Above 16 kHz it climbs, 4.1 at 16.2 and 4.8 to 20. The rest with 40 frequencies: 5 ripples at 3 mm: 2.8. 6 at 3 mm: 2.9. 4 ripples: 4.8 to 4.9 dB at any gap, one narrow peak at 11.1 kHz. 10 % taller ripples: 2.7 (3.1 without, on the same 40) | [our_waveshaper_3d](results/our_waveshaper_3d.txt) |
| 7 | Flat slot instead of curved? | Slightly easier: 5.5 dB bare, 2.5 dB with 4 ripples. But it needs a fat belly of 15 mm and does not spread the sound up and down | same |
| 8 | Do even ripples reflect? | **Yes, like a grating.** The load at the ring drops to 0.64 where half a wave fits one ripple: 8 kHz with 4 ripples, 10 with 5, 12 with 6. Uneven spacing lifts it to 0.66 to 0.72 and costs about half a dB of evenness | same |
| 9 | How much can the smooth shape do before any ripple? | A lot for a flat slot, little for our curved one. At Celestion's size (ring 40, slot 165 flat, depth 90) the search **grew a 36 mm belly by itself**, like the fat teal core in the photo | [start shapes](results/waveshaper_start_shapes.txt) |
| 10 | How wide may the slot be before plates are needed for 80 degrees? | **Up to about 15 mm, plain walls do as well as rippled plates to 18 kHz.** From 20 mm to about 15 kHz, from 30 mm to 10. **Beam only, the driver load is not in it** | [plate_channel](results/plate_channel.txt) |
| 11 | Does repeating the loop help? | **On his bend, yes:** the error of the way falls by 44 dB in round 3 and 59 in round 5 (his: 55 and 63). **On our shape, no:** it stalls after round 2, with or without straight ends. More, shorter ripples help, more rounds do not | [repeat_loop](results/repeat_loop.txt) |

![How wide the beam stays for different slots](figures/slot_width.png)
![The sizing example](figures/first_pass.png)

## How sure is this?

- **3D step:** a straight box gives 0.00 dB and a load of exactly 1. A smooth ring-to-slot part gives 13.99 dB at 7 kHz in 3D and 13.99 on the sheet.
- **Known answers:** a bend, a pure wedge, a straight box and a sine of known length all come out right (`verify.py known`). This check found an error of mine at the ends of the two bends, fixed on 2026-12-31. With it fixed, the S-bend with ripples and gap reads 0.7 dB at worst instead of 2.2, closer to his chart.
- **Mesh:** twice as fine changes the thin sheet by 0.003 dB. In 3D a finer mesh changes the worst spots by 0.1 dB (`verify.py mesh3d`).
- **Slot width against yesterday's 3D runs:** without plates and with a 30 mm opening, the [stored runs](../../handoffs/waveshaper_and_plates_2026-12-30/data/beam_runs.csv) gave 55, 45 and 31 degrees at 12.7, 16 and 18 kHz. This flat model gives 56, 46 and 43.
- **Sizes of his shapes** were read off his drawings, he does not list them all. Ripple count of his ring-to-slot part is my count from the picture, about 10.

- **Frequency grid:** the 3D runs use 40 frequencies, the main case 121. Ten had missed a 4.9 dB peak, 40 read 3.1 dB where 121 read 3.5. Use 120 before quoting a worst case.

## What these checks leave out

- The driver, its nose cone and any wave that is not even at the ring. Losses. The horn after the slot: every part ends in a plain `rho c` load, as in his work.
- The **seam** at the top and bottom of the waveshaper. Ripples push the two halves into each other there. The model treats each half as walled off, a real part needs an answer. His model has the same gap.
- Check 10 is one flat plane with an ideal, even slot wave. No height, no fan, no mouth.
- Level at the outlet is his score. Phase is mine, he does not report it.
- How the loop averages along a ripple is my choice. The paper does not say.
- Nothing here was optimized.

## Run it again

```
python -m venv env && env/bin/pip install numpy scipy matplotlib scikit-fem
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/verify.py      # 31 checks, half a minute
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/run_all.py     # 59 runs, 5 minutes on 4 cores
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/figures.py
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/export_waveshaper.py ws.npz 12.7
python docs/evidence/macdonald_method_checks_2026-12-30/scripts/render_waveshaper.py ws.npz OUTDIR   # needs pyvista
```

Used here: Python 3.13.18, numpy 2.6.0, scipy 1.18.1, scikit-fem 13.1.0. The method is in [sheet.py](scripts/sheet.py), 140 lines.
Tested on 2026-12-31 from a fresh clone and a fresh environment: every run passed, same numbers.

**Hard rule 2 still holds.** The scripts state equations and let the public scikit-fem library assemble them. They are the record of a study. Do not import them into `hornlab_search/` and do not add scikit-fem to `.venv` without the owner.
`data/his_chart_points.csv` holds numbers read off his Figures 79, 88, 90 and 100 by colour ([read_his_charts.py](scripts/read_his_charts.py), needs the PDF). In Figure 100 the two corrected curves are taken the other way round than its legend says, see [findings](../../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md#where-his-text-formula-and-charts-disagree).
