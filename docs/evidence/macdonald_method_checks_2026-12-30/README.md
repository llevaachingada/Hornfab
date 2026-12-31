# MacDonald's method, rebuilt and tried at our size: CPU checks, 2026-12-30

**In one line:** his published curves come out again from an independent rebuild, and one pass of his recipe takes our first waveshaper from 10.7 dB to about 3 dB of unevenness at the slot, up to 16 kHz. That is as good as his own part.

Simulation only. No GPU, no project solver, no driver, no print, no measurement. Belongs to the [waveshaper and plates handoff](../../handoffs/waveshaper_and_plates_2026-12-30/README.md).
Source: L. MacDonald, *Metric-based optimisation of acoustic lenses and waveguides*, University of Salford, 2022, [record](https://salford-repository.worktribe.com/output/1319650/metric-based-optimisation-of-acoustic-lenses-and-waveguides). Read in full. The PDF is not in the repo.

![The rebuild against his charts](figures/his_vs_ours.png)

## Results

| # | Question | Answer | File |
|---|---|---|---|
| 1 | Does his method come out again? Four shapes, bare, rippled, rippled with gap trim | **Yes.** Median difference to his charts 0.1 to 0.9 dB over twelve curves. One single peak of his is missing here: 11 dB at 3 kHz, ripples only, ring to slot | [his_shapes](results/his_shapes.txt), [his points](data/his_chart_points.csv) |
| 2 | And his ring-to-slot part in real 3D, 1.5 mm gap? | **Yes.** 16 dB bare, 3.7 dB at worst corrected, at 11.8 kHz. He reports 3 dB "around 11kHz". Without the gap trim 4.2 dB | [his_part_in_3d](results/his_part_in_3d.txt) |
| 3 | Gap trim from the smooth or from the rippled sheet? | **From the smooth one.** It gives his 0.91 to 1.25 range (his Figure 86) and near zero error below 5 kHz. Taken from the rippled sheet it does little | README text, [his_shapes](results/his_shapes.txt) |
| 4 | Does a ripple in a real gap add the path it shows on paper? | **Less.** About `1 - 2.2 x (gap / ripple length)^2` of it at low frequency. Gap 5.4 mm with 20 mm ripples: 85 %. Above a quarter wavelength of gap it changes with frequency | [thick_ripple](results/thick_ripple.txt) |
| 5 | Our waveshaper, thin sheet, one pass: ring 40, slot 95 mm on a 50 degree arc, depth 85 | 4 to 6 ripples: at most 1.9 dB and 1.3 mm of path error to 20 kHz. **3 ripples: a 7.7 dB peak** | [export_waveshaper](scripts/export_waveshaper.py) |
| 6 | The same with a real gap, in 3D, to 16 kHz | Bare 10.7 dB and 5.9 mm at worst. **5 ripples, 4 mm gap: 3.1 dB and 1.5 mm, under 0.2 dB at half of all frequencies.** 5 ripples at 3 mm: 2.8. 6 at 3 mm: 2.9. 4 ripples: 4.8 to 4.9 dB at any gap, one narrow peak at 11.1 kHz. 10 % taller ripples: 2.7 | [our_waveshaper_3d](results/our_waveshaper_3d.txt) |
| 7 | Flat slot instead of curved? | Slightly easier: 5.5 dB bare, 2.5 dB with 4 ripples. But it needs a fat belly of 15 mm and does not spread the sound up and down | same |
| 8 | Do even ripples reflect? | **Yes, like a grating.** The load at the ring drops to 0.64 where half a wave fits one ripple: 8 kHz with 4 ripples, 10 with 5, 12 with 6. Uneven spacing lifts it to 0.66 to 0.72 and costs about half a dB of evenness | same |
| 9 | How much can the smooth shape do before any ripple? | A lot for a flat slot, little for our curved one. At Celestion's size (ring 40, slot 165 flat, depth 90) the search **grew a 36 mm belly by itself**, like the fat teal core in the photo | [start shapes](results/waveshaper_start_shapes.txt) |
| 10 | How wide may the slot be before plates are needed for 80 degrees? | **Up to about 15 mm, plain walls do as well as rippled plates to 18 kHz.** From 20 mm to about 15 kHz, from 30 mm to 10 | [plate_channel](results/plate_channel.txt) |

![How wide the beam stays for different slots](figures/slot_width.png)
![The sizing example](figures/first_pass.png)

## How sure is this?

- **3D step:** a straight box gives 0.00 dB and a load of exactly 1. A smooth ring-to-slot part gives 13.99 dB at 7 kHz in 3D and 13.99 on the sheet.
- **Grid:** the wedge changes by less than 0.1 dB with twice the grid and a finer mesh.
- **Slot width against yesterday's 3D runs:** without plates and with a 30 mm opening, the [stored runs](../../handoffs/waveshaper_and_plates_2026-12-30/data/beam_runs.csv) gave 55, 45 and 31 degrees at 12.7, 16 and 18 kHz. This flat model gives 56, 46 and 43.
- **Sizes of his shapes** were read off his drawings, he does not list them all. Ripple count of his ring-to-slot part is my count from the picture, about 10.

- **Frequency grid:** the 3D runs use 40 frequencies. An earlier round with ten missed the peak at 11.1 kHz. Peaks narrower than 6 % of the frequency can still hide.

## What these checks leave out

- The driver, its nose cone and any wave that is not even at the ring. Losses. The horn after the slot: every part ends in a plain `rho c` load, as in his work.
- The **seam** at the top and bottom of the waveshaper. Ripples push the two halves into each other there. The model treats each half as walled off, a real part needs an answer. His model has the same gap.
- Check 10 is one flat plane with an ideal, even slot wave. No height, no fan, no mouth.
- Level at the outlet is his score. Phase is mine, he does not report it.
- One pass only, nothing here was optimized.

## Run it again

```
python -m venv env && env/bin/pip install numpy scipy matplotlib scikit-fem
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/run_all.py     # 52 runs, 4 minutes on 4 cores
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/figures.py
env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/export_waveshaper.py ws.npz 12.7
python docs/evidence/macdonald_method_checks_2026-12-30/scripts/render_waveshaper.py ws.npz OUTDIR   # needs pyvista
```

Used here: Python 3.13.18, numpy 2.6.0, scipy 1.18.1, scikit-fem 13.1.0. The method is in [sheet.py](scripts/sheet.py), 140 lines.

**Hard rule 2 still holds.** The scripts state equations and let the public scikit-fem library assemble them. They are the record of a study. Do not import them into `hornlab_search/` and do not add scikit-fem to `.venv` without the owner.
`data/his_chart_points.csv` holds numbers read off his Figures 79, 88, 90 and 100 by colour. In Figure 100 the two corrected curves are taken the other way round than its legend says, see [findings](../../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md#where-his-text-formula-and-charts-disagree).
