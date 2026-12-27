# Scoring review: how to judge a one-surface speaker

**Research and arithmetic only, 2026-12-27. Today's scoring stays in force. Nothing was changed.** Part of [the plan](03_PLAN.md).

> **Correction, 2026-12-27, after step A1.** The horns on the best line in the chart below were never checked against your shape rules. The one I checked, `0523bad3409d`, breaks them. Most of the others on that line come from the same family. So read "the first 0.3 dB is nearly free" and "1 degree per dB" as true for any shape, and **not yet shown for shapes you would accept**. The 1 dB limit stays a starting point, to be judged on real horns in step B7.

## In one minute

- **Stop adding everything into one number.** Set limits for the things that only need to be good enough, then spend the search on what you hear most: a steady beam.
- **Loading becomes a limit:** lose no more than 1 dB at the crossover. In our archive that costs about 0.1 degree of beam wobble, as little as the solver's own noise.
- **A price per dB is the wrong tool.** A low price does nothing. A slightly higher one flips the search to a different horn with 1.4 degrees more wobble.
- **The speaker score (`L_spk`) becomes a fault detector, not a judge.** It cannot tell two good speakers apart.
- **So you don't need to name a price.** You pick a dot on a curve, looking at real horns.

## What our own horns say

I replayed all nine shards of stored solves on the CPU: 32,442 distinct horns, 3,505 of them inside your angle windows. The chart shows the 1,862 with a 36 mm throat that fit your size.

![Beam wobble against crossover loading for stored horns](loading_trade.png)

| Horn | Wobble | Loading | Resistance at 841 Hz |
|---|---:|---:|---:|
| Steadiest beam, `4086770a3c43` | 1.9 | -1.3 dB | .66 |
| At the proposed limit, `0318e857e0bf` | 2.0 | -1.0 dB | .70 |
| First pick as host, `0523bad3409d` (fails the shape rules) | 2.4 | -0.7 dB | .82 |
| Best loaded under 4 degrees, `dcaf5d21fb60` | 3.4 | +0.6 dB | 1.17 |
| *FAV-013 as it was* | *see L24* | *about -1.0 dB* | *.69* |
| *FAV-013 tuned* | *see L24* | *about -2.0 dB* | *.43* |

**Loading** here means driver output from 660 to 1320 Hz against a perfect load on a 36 mm throat, using inferred drivers. **Wobble** is the worse of H and V, 900-8000 Hz.

What this shows:

1. **Beam and loading hardly fight across the archive** (rank match -0.2, the friendly direction). They only trade at the very edge.
2. **At that edge, the first 0.3 dB is nearly free. After that, about 1 degree per dB.** That is the exchange rate I asked you for, read from your own horns instead of guessed.
3. **The loss on FAV-013 was a slow slide, not proof of a fair trade.** Its loading cost fell from 0.03 to 0 while the crossover lost about 1 dB. The score could not see it.
4. **Differences this small are real.** The same shape solved twice differs by 0.11 dB and 0.08 degrees in the middle case, 0.14 dB and 0.4 degrees at the 90 % mark (53 shapes).

What each kind of score would pick from those 1,862 horns:

| Score | Winner's wobble | Winner's loading | Comment |
|---|---:|---:|---|
| Today | 1.9 | -1.25 dB | Same winner as with no loading term at all |
| Reflection, weight 1 / 2 / 8 | 1.9 / 2.0 / 2.4 | -1.25 / -1.0 / -0.7 | Works, but the weight has no meaning you can judge |
| Average resistance, 0.1 / 0.25 per dB | 2.0 / 3.4 | -1.0 / +0.4 | Tips over: 1.4 dB bought with 1.4 degrees |
| Output loss, no credit above perfect, 0.25 / 0.5 / 1.0 per dB | 2.0 / 2.4 / 3.4 | -1.0 / -0.7 / +0.6 | Better, still jumps |
| **Limit at -1.2 / -1.0 / -0.8 dB (pick)** | **1.9 / 2.0 / 2.3** | **-1.2 / -1.0 / -0.8** | Moves in small steps, in plain dB |

## What the papers say

| Finding | What it means for us | Read |
|---|---|---|
| **Olive's preference model**, the base of `L_spk`, was built on 70 speakers and misses real ratings by 0.8 points. An earlier version fell from 99 % of the variance explained to a correlation of 0.70 on new speakers | Our good speakers differ by about 0.08 points. Ranking by that is noise. It has no term of its own for directivity, up/down lobing or loading | Patent text |
| **Geddes, Lee and Magalotti 2005:** 27 listeners, double blind, three compression drivers at three drive levels. Response differences were heard, drive level was not | At home levels, loading buys headroom and safety, not better sound. It deserves a limit, not the top spot | Abstract |
| **Lee and Geddes 2006:** 34 listeners. Small delayed echoes get more audible as it gets louder. Edge diffraction is that kind of error [my reading] | Smooth edges and a steady beam come first | Full paper |
| **Noreland and others 2010:** on round horns, beam control by flare comes "at the expense of a serious penalty on the transmission efficiency". Real 3D shapes are the likely way out | Loading and beam do trade. More freedom in the shape helps, which is the point of one surface | Full paper |
| **Udawalpola and Berggren 2008:** good loading alone also steadied the beam. Pushing the beam further cost a lot of efficiency | Same picture as our archive: friendly first, then a trade | Abstract |
| **Schmidt and others 2016:** they fixed the horn length, because longer is an easy way to load better | Length is the honest lever for loading. Size must stay in the score | Methods part |
| **Hipperson and others 2026:** one combined score for H and V on a 70 x 50 horn. V got wider but leaked more outside the window | One sum hides trades. Always show H, V and 45 degrees apart | Full paper |
| **Jakob and Blume 2014:** limits plus weights suit slow simulations when you already know the region you want. A full trade map gets very expensive beyond about five goals | This is our case, and the method I pick | Full paper |
| **Marler and Arora 2010:** weights only hold near the place they were set | Why a weight tuned on one horn misfires on the next | Abstract |
| **Vanderkooy and Lipshitz 1986:** the filter type changes total sound output at crossover | Judge horn and filter together, never the horn alone | Abstract |
| **Evans 2013, thesis:** directivity does affect preference | No paper gives "one degree equals so many points". That stays our judgement | Abstract |

## The proposed score

Working name `one_surface_v1`. Not built. It would never be ranked against any older score.

**1. Make this as small as possible: beam wobble of the whole speaker, in degrees**

| Part | Range | Note |
|---|---|---|
| Horizontal | 1.2-12.7 kHz | Below that it may only widen smoothly toward the woofer, as you asked in December |
| Vertical | 1.6-12.7 kHz | Same weight as horizontal |
| 45 degrees | 1.6-12.7 kHz | Lower weight. Without it, searches hide trouble there |

**2. While staying inside these limits**

| Limit | Start value | Why this value |
|---|---|---|
| Beam angle | H 75-85, V 45-55 | Your rule |
| Crossover handover | Drop within 20 degrees up or down no more than 6 dB, also with small delay and level errors | December's rule |
| **Crossover loading** | **No more than 1 dB lost, 0.8 to 1.6 x crossover** | Knee of the curve above, and what FAV-013 had before tuning |
| Load evenness | No sharp peak, value from the fine sweep | Stops a resonance from passing as good loading |
| Size | 500 x 950 x 420 mm | Your answer |
| Shape rules, build | As today | Your rules |

The limits are **soft**. Inside, they cost nothing. Outside, the cost grows smoothly: 1 dB of missing loading costs about as much as 1 degree of wobble. No horn is thrown out for its loading, so this respects the "no hard loading gate" rule.

**3. Shown next to it, never added in:** `L_spk`, diaphragm travel at 110 dB, box-air check, resistance curve.

Two details that matter:

- **No credit above a perfect load.** Averaging resistance alone would score a peak of 3.4 falling to 0.3 better than an even 0.9 [calculated].
- **Missing load data costs the maximum.** The old score did the opposite.

**Protection is the filter's job first.** In our stored crossover cases a shallow horn filter let the diaphragm move up to 0.14 mm at 100 dB. A steep one typically kept it near 0.02-0.035 mm [calculated]. That gap is bigger than any loading difference here.

## Tests before any search uses it

All on the CPU, from stored solves:

- [ ] **Noise:** real horns must differ at least three times more than the same horn solved twice.
- [ ] **Known answers:** more wrap gives a better crossover and a worse beam. FAV-013 tuned gets flagged for its lost dB. `wrap051` gets flagged for weak loading.
- [ ] **Cheats:** a resonance peak, missing load data, a narrow top octave and an oversized horn must all lose.
- [ ] **Old speakers:** replay the 60 December wraps. Look at the top five by eye. If they look wrong, the score is wrong.
- [ ] **Limits moved** by 20 %: the winner should shift a little, not jump.

## The one GPU test

We already own half of it. The FAV-013 search of 2026-12-26 ran with today's score: 41 solves, loading slid by about 1 dB. **Run the same search again with only the loading limit switched on.** Same horn, same 15 handles, same guards, at most 41 solves plus one fine check, about 50 minutes.

| Result | Then |
|---|---|
| Holds the limit, wobble within 0.5 degree of the first run | Adopt the limit for one-surface work |
| Holds it, but costs more than 1 degree | Show you both horns. You choose |
| Cannot hold it | The handles cannot reach loading. Add throat length, 0 / 15 / 25 / 35 mm, 4 solves |

Before that, for free: the first 16 solves of that search already contain the throat load. A straight-line model from them can sketch the whole curve on the CPU.

## What could prove this wrong

- The archive holds horns alone, without woofer or cabinet. A cabinet front can change loading.
- Its wobble stops at 8 kHz. Only 78 horns in the angle windows reach 12.7 kHz.
- It is what we happened to search, not the full range of what is possible. "No fight" may partly mean "nobody pushed there".
- The drivers are inferred. One real impedance sweep beats all of this.
- One wobble number per plane is my reading of "one constant angle". It is not a listening result.

**How to repeat the replay.** No script is committed, since you asked for no code. Method: every distinct throat impedance in `solve-000` to `solve-008`, `home_w1_v1` for wobble, the driver model of `tools/analysis/xo_loading_report.py` with 8 of its 32 inferred drivers, exit size from each solve's own area (quarter models times four), sizes from the stored `load_scan.json`. Kept: inside the angle windows, under 12 degrees of wobble. Horns stored at scaled frequency (top 11,289 Hz) are left out.

## Sources

- Olive, Method for predicting loudspeaker preference: https://patents.google.com/patent/US8311232B2/en
- Geddes, Lee, Magalotti, Subjective Testing of Compression Drivers: https://www.aes.org/e-lib/browse.cfm?elib=13404
- Lee, Geddes, Audibility of Linear Distortion with Variations in Sound Pressure Level and Group Delay: https://www.dastereo.ru/uploads/short-url/33Kfy4MUOrgqeiLAbb2gTx4wzKC.pdf
- Noreland and others, An efficient loudspeaker horn designed by numerical optimization: https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf
- Udawalpola, Berggren, Optimization of an acoustic horn with respect to efficiency and directivity: https://zendy.io/title/10.1002/nme.2132
- Schmidt, Wadbro, Berggren, Large-scale three-dimensional acoustic horn optimization: https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf
- Hipperson, Hargreaves, Cox, JAX-BEM: https://arxiv.org/pdf/2604.21431
- Jakob, Blume, Pareto Optimization or Cascaded Weighted Sum: https://arxiv.org/pdf/2203.02697
- Marler, Arora, The weighted sum method for multi-objective optimization: https://link.springer.com/doi/10.1007/S00158-009-0460-7
- Vanderkooy, Lipshitz, Power Response of Loudspeakers with Noncoincident Drivers: https://www.aes.org/e-lib/browse.cfm?elib=5275
- Evans, The Influence of Loudspeaker Directivity upon listeners, PhD thesis record, University of Surrey: https://openresearch.surrey.ac.uk/esploro/outputs/doctoral/The-Influence-of-Loudspeaker-Directivity-upon/99511687202346
