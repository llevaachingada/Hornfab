# Does the score weigh throat loading enough?

**2026-12-27. Answer: no, but a bigger weight is the wrong fix.** The scoring rule itself misses what a driver feels at crossover. Proposed direction: score **dB of crossover output and cone travel**, softly, next to directivity. Nothing is changed or promoted here.

## What is wrong with today's number

`home_w1_12k7_v1` adds a loading cost from 900 to 5600 Hz. It is zero once resistance R is above 0.5 ([code](../../../hornlab_search/search/home_fitness.py)).

| Problem | Evidence |
|---|---|
| **It is usually zero** | 85 % of 3,845 stored horns pay nothing [measured, one data shard] |
| **It had no say in recent wins** | On `04d3` and both FAV-013 searches the best horns pay 0. On X08 it is 34 % of the final score, yet loading got slightly worse while the score improved [measured] |
| **It starts above the crossover** | The band starts at 900 Hz. The crossover target is 700-900 Hz |
| **It lets loading drain away** | FAV-013: R at 841 Hz went .69, .52, .43 while the score went 2.92, 1.03, 0.76. Cost: about 1.8 dB of output, or 27 % more cone travel for the same output [calculated] |
| **The speaker score has no loading term** | Best speaker `wrap051` comes from a horn with R .12 at 830 Hz. A wrapped sister has .13 |

![Loading cost against crossover output for stored horns](loading_vs_output.png)

## The planned replacement is better, but also aimed wrong

The [December handoff](../THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) scores the reflection, `|(z-1)/(z+1)|^2`. It always counts, which is good. But it treats loads as equal that a driver does not:

| Load at 841 Hz | Output against ideal | Cone travel, same output | Planned cost |
|---|---:|---:|---:|
| R 2.0 | **+1.9 dB** | x0.71 | 0.111 |
| R 0.69 | -1.2 dB | x1.20 | 0.034 |
| R 0.69 with X 1.0 | -1.3 dB | x1.20 | **0.284** |
| R 0.50 | **-2.4 dB** | x1.41 | 0.111 |
| R 0.43 | -3.0 dB | x1.52 | 0.159 |
| R 0.22 with X 0.7 | -5.7 dB | x2.13 | 0.555 |
| R 0.12 with X 0.5 | -8.2 dB | x2.89 | 0.681 |

- R 2.0 and R 0.5 cost the same, though they differ by 4.3 dB.
- Reactance X costs a lot in the score and almost nothing at the driver.

How well each number ranks horns by crossover output, 800-1400 Hz (1.0 is perfect):

| Number | Rank match |
|---|---:|
| Today's cost | 0.59 |
| Planned reflection cost | 0.68 |
| Average resistance in dB, near crossover | **0.998** |

The last one is not a surprise. For these drivers, output follows R almost alone. That makes it cheap: no driver model is needed inside the search, only as a check.

## What speaks against more weight

- **Published designs trade loading for pattern on purpose.** Kolbrek: most modern horns give directivity control at the expense of driver loading. Noreland et al.: in earlier work on round horns, controlling directivity cost a "serious penalty" in transmission.
- **A working horn designer accepts far less.** Ath's Gen2 page lists the frequency where resistance reaches 20 % of its final value.
- **DSP restores level. It does not restore cone travel, and it cannot fix pattern.** So loading matters most for loud playback and a low crossover.
- **More loading is not always less distortion.** Nexo's 1995 paper: in the horn's air, distortion rises with frequency above cutoff, so a slow flare can hurt higher up. JBL's notes point the same way.
- **Audibility is not shown.** One blind test with three compression drivers found response differences audible, level-related distortion not (abstract only).
- **No published weight was found.** Whoever sets it chooses it.

## Options

| | What | For | Against |
|---|---|---|---|
| A | Raise today's weight | One number | 85 % of horns still pay zero. Does not solve it |
| B | Planned reflection score | Continuous, standard in the literature | Charges X and high R for nothing. One test cost 6 to 7 degrees of coverage |
| **C, recommended to test** | **Crossover output in dB** from average R, about 0.8 to 1.6 times the crossover, soft, no gate. Load swing as its own small term | Means something to a builder. Uses data every solve already has. Matches output 0.998 | New score name, new test. The band and weight must be chosen. Built on inferred drivers |

## Suggested order

1. **Now, no scoring change:** show crossover output loss and cone travel beside every result.
2. **Replay** B and C on stored horns. See which winners change. Replay cannot choose the weight ([why](../../evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md)).
3. **Owner sets the exchange rate:** how many degrees of wobble is 1 dB worth?
4. **One matched pair:** same horn, same start, weight 0 against the chosen weight.
5. Promote only with the owner's yes. Until then today's score stays, and scores of different versions are never ranked together.

Levers that raise R, from our own tests: 25 mm more throat length took R at 830 Hz from .22 to .60-.92 (45 mm was resonant), slower top and bottom opening, earlier wall opening. A score can only reward what the shape may change, so a throat-length handle belongs in the test.

## How this was calculated

[`scripts/loading_vs_output.py`](scripts/loading_vs_output.py), about 30 seconds, output in [`loading_vs_output.txt`](loading_vs_output.txt). It streams one of nine solve shards from the published dataset.

- The drivers are the repo's 32 **inferred** 1.4-inch drivers on a 36 mm throat, not measured ones. Output is at fixed voltage, linear, stiff diaphragm.
- Cone travel for equal output is exact physics: it goes with 1 over the square root of R.
- One shard is not a random sample of all horns.
- The nine loads in the table are single points, chosen to match our horns.
- Across all 32 drivers, R 2.0 beats R 0.5 by 2.8 to 5.2 dB, and adding X 1.0 at R 0.69 changes output by at most 0.5 dB. A real driver may still differ.

## Sources

Read means the relevant pages were read. Abstract means only that. All opened 2026-12-27.

- Noreland et al. 2010, reflection-only horn optimization (read): https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf
- Schmidt, Wadbro, Berggren 2016, suggests maximizing coupled driver-horn power (read): https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf
- Kolbrek 2008, part 1 (read): https://audioXpress.com/assets/upload/files/kolbrek2884.pdf
- Kolbrek 2008, part 2 (read): https://audioXpress.com/assets/upload/files/kolbrek2885.pdf
- Makarski dissertation, throat impedance plus driver data predicts response (read in part): https://audioroundtable.com/misc/Horn_Loudspeaker_Tools_Makarski.pdf
- Robineau and Vaucher 1995, distortion in compression drivers (read): https://www.nexo-sa.com/wp-content/uploads/Robineau-Vaucher-1995-Analysis-of-Non-Linear-Distrortion-in-Compression-Drivers.pdf
- JBL Technical Note 1:8 (read): https://www.rsp-italy.it/Electronics/Audio%20Schematics/JBL/_contents/JBL%20Technical%20Note%20-%20Vol.1,%20No.8.pdf
- JBL Technical Note 1:21 (read): https://www.rsp-italy.it/Electronics/Audio%20Schematics/JBL/_contents/JBL%20Technical%20Note%20-%20Vol.1,%20No.21.pdf
- Ath Gen2, 20 % loading frequency (read): https://www.at-horns.eu/gen2.html
- R-OSSE paper, throat expansion against directivity (read): https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf
- Dong et al. 2020, reflection plus directivity (abstract): https://doi.org/10.1121/10.0001037
- Dong et al. 2021 (abstract): https://doi.org/10.1121/10.0003568
- Udawalpola and Berggren 2008 (abstract): https://doi.org/10.1002/nme.2132
- Plach 1953, matching a driver to its horn (abstract): https://aes2.org/publications/elibrary-page/?id=89
- Geddes, Lee, Magalotti 2005, audibility of compression driver distortion (abstract): https://aes2.org/publications/elibrary-page/?id=13404

Not found: the weights Dong and Udawalpola used, measured driver distortion against R at 700-900 Hz, any blind test of throat ripple. diyAudio blocks automated reading, so forum views were left out.
